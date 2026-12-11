"""Public projection for settled radar issues. Original records stay on the local reader."""
import datetime as dt
import ipaddress
import json
import re
from urllib.parse import urlsplit

PRIMARY = "https://oubacareer.com"
LICENSE = {"scope": "AI职场雷达原创编排、分析和说明；第三方材料沿用原权利人的条件",
           "name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/",
           "attribution": "AI职场雷达 · 欧八同学", "source": PRIMARY + "/radar/"}
LOCAL_ONLY_BOARDS = {"weride", "duolingo", "mongodb", "appier"}
RESTRICTED = re.compile(r"careers\.duolingo\.com|mongodb\.com/careers|(?:greenhouse\.io|lever\.co)/(?:appier|weride|mongodb|duolingo)|jobs\.ashbyhq\.com/(?:appier|weride)",re.I)
NOISE = re.compile(r"金麒麟分析师研报|本文由\s*AI\s*翻译|扫码看视频|â€|Â|新闻谷歌跳转|news\.google\.com/rss/articles/",re.I)
CONTACT = re.compile(r"[\w.%+-]+@[\w.-]+\.[a-zA-Z]{2,}|(?<!\d)1[3-9]\d{9}(?!\d)")
FOREIGN_JOB = re.compile(r"USA? only|UK only|Canada only|anywhere in Europe|without requiring sponsorship", re.I)

def clean(value, limit=240):
    s = " ".join(str(value or "").split())
    if NOISE.search(s):
        return ""
    return CONTACT.sub("〔已隐去联系方式〕", s)[:limit]

def public_url(url):
    if not isinstance(url,str) or RESTRICTED.search(url) or NOISE.search(url):
        return ""
    try:
        p = urlsplit(url)
        if p.scheme not in {"http","https"} or not p.hostname or "." not in p.hostname or p.username or p.password or any(c.isspace() or ord(c)<32 for c in url):
            return ""
        if p.hostname.endswith((".local",".localhost",".internal")) or p.hostname == "localhost": return ""
        try:
            if not ipaddress.ip_address(p.hostname).is_global: return ""
        except ValueError: pass
    except ValueError: return ""
    return url

def source_link(row):
    if row.get("sourceId") in LOCAL_ONLY_BOARDS: return None
    title, url = clean(row.get("title"),140), public_url(row.get("url"))
    if title and url:
        return {"title":title,"url":url,"source":clean(row.get("evidence_attribution") or row.get("credit") or row.get("source"),80)}

def cards(hot):
    result, seen, clusters = [], set(), {}
    for r in hot.get("readings", []):
        lead = r.get("lead") or {}
        title = clean(r.get("headline"),140)
        if not (r.get("passed") and r.get("scoreStatus") == "double_scored" and title and re.search(r"[\u4e00-\u9fff]",title)): continue
        if lead.get("sourceId") in LOCAL_ONLY_BOARDS or RESTRICTED.search(str(lead.get("url",""))): continue
        if lead.get("sourceId") in {"arbeitnow","arbeitnow-jobs","weworkremotely-jobs","remoteok-jobs"} or FOREIGN_JOB.search(str(lead.get("title",""))+" "+str(lead.get("excerpt",""))): continue
        evidence = {}
        for material in r.get("evidence",[]):
            link = source_link(material)
            if link: evidence.setdefault(link["url"],link)
        main = source_link(lead) or next(iter(evidence.values()),None)
        if not main: continue
        related = set(evidence)
        # Same article in two clusters is not a second independent story.
        cluster = r.get("cluster")
        prior = clusters.get(cluster) or next((c for c in result if main["url"] in {e["url"] for e in c["evidence"]} or c["url"] in related),None)
        if prior:
            evidence.setdefault(main["url"],main)
            for k,v in evidence.items():
                if k not in {e["url"] for e in prior["evidence"]}: prior["evidence"].append(v)
            continue
        if main["url"] in seen or title in seen: continue
        seen.update((main["url"],title))
        result.append({**main,"title":title,"topic":clean(lead.get("topic"),60) or "职场动态",
                       "published_at":lead.get("published_at") or "", "excerpt":clean(r.get("whySelected") or r.get("note")),
                       "score":r["selectionScore"],"score1":r["score1"],"score2":r["score2"],
                       "independent_sources":r.get("independentSources"),"roles":[clean(v,40) for v in r.get("affectedRoles",[])],
                       "domestic_relevance":clean(r.get("domesticRelevance")),"evidence":list(evidence.values())})
        if cluster: clusters[cluster] = result[-1]
    return result

def settled_day(fetch, api):
    today = fetch(api,"/api/career/v1/radar/briefs?day=today")
    for day in sorted(set([today["day"], *today.get("availableDays",[])]),reverse=True):
        dt.date.fromisoformat(day)
        brief = today if day == today["day"] else fetch(api,"/api/career/v1/radar/briefs?day="+day)
        if not brief.get("top20Events") or not brief.get("synthesis") or brief["synthesis"].get("isFallback"): continue
        revision = int(brief["editionRevision"])
        hot = fetch(api,f"/api/career/v1/radar/hot?day={day}&revision={revision}")
        if hot.get("day") != day or hot.get("editionRevision") != revision: continue
        selected = cards(hot)
        if len(selected)>=8 and "事件为空" not in str(brief["synthesis"]["overallTrend"]):
            return brief, hot, selected
    raise ValueError("无通过公开校验的已结算日报，保留线上版")

def issue_record(edition):
    """Older observation editions predate double scoring. Keep their own period and public sources."""
    links = {}
    for row in [*(v.get("lead") or {} for v in edition.get("readings",[])), *edition.get("news",[])]:
        if not re.search(r"[\u4e00-\u9fff]",str(row.get("title",""))): continue
        link = source_link(row)
        if link: links.setdefault(link["url"],link)
        if len(links)>=8:break
    board_counts=[{"name":clean(b["name"],70),"count":len(b["items"]) if "items" in b else b["n"]} for b in edition.get("boards",[]) if b["id"] not in LOCAL_ONLY_BOARDS]
    if not links and not any(b["count"] for b in board_counts): return None
    return {"date":edition["start"],"kind":edition["kind"],"through":edition["through"],"partial":bool(edition.get("partial")),
            "revision":edition.get("version") or 1,"boards":board_counts,"links":list(links.values())}

def job_changes(edition):
    result=[]
    for b in edition.get("boards",[]):
        if b["id"] in LOCAL_ONLY_BOARDS: continue
        jobs={i.get("key"):i for i in b.get("items",[])}
        for c in b.get("changes",[]):
            link=source_link(c)
            if link:
                job=jobs.get(c.get("key"),{})
                result.append({**link,"state":clean(c.get("state"),30),"board":b["name"],"employer":clean(job.get("employer") or "",80),"observed":b.get("observed","")})
    for c in (edition.get("comparison") or {}).get("changes",[]):
        a=c.get("after") or {}
        link=source_link(a)
        if link:result.append({**link,"state":clean(c["kind"],30),"board":clean(a.get("source"),70),"employer":"","observed":a.get("observed",""),"detail":clean(c["detail"])})
    return result

def creator_topics(brief, allowed):
    result=[]
    for t in brief["synthesis"].get("multiAngleTopics",[]):
        refs=t.get("evidenceRefs",[])
        if not refs or not all(r.get("url") in allowed and public_url(r["url"]) for r in refs): continue
        result.append({"title":clean(t["title"],140),"angle":clean(t["angleTag"],50),"thesis":clean(t["coreThesis"]),
                       "audience":clean(t.get("targetAudience"),100),"evidence":[{"title":clean(r["label"],100),"url":r["url"]} for r in refs]})
    return result

def vet_snapshot(snap, restricted_items):
    if len(snap["hot_readings"])<8 or sum(b["count"] for b in snap["market_summary"]["salary_bands"]) != snap["market_summary"]["jobs_with_salary"]:
        raise ValueError("精选卡数量或薪资分母未通过校验")
    blob=json.dumps(snap,ensure_ascii=False)
    if any(str(i.get("url")) in blob for i in restricted_items if i.get("url")) or RESTRICTED.search(blob) or NOISE.search(blob) or "事件为空" in blob:
        raise ValueError("公开快照含受限链接、空期或来源噪音")
    if any(b["items"] for b in snap["boards"] if b["local_only"]): raise ValueError("受限招聘板包含岗位详情")
