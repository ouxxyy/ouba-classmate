"""Keep unverified warnings and closed listings out of the public job sample.

This is a publication filter. It never edits source records in the local reader.
Use the same eligible population for salary bins, details and distributions.
"""
from bisect import bisect_right
from statistics import median
from urllib.parse import urlsplit
import json
import re

from radar_salary import SECTORS, group_stats, monthly, label_job

_FLAG = re.compile(r"公开警示|涉嫌?海外灰产|用户举报[，,：:]|(?:^|[【(（\[\s])(?:已招满|已停招|停止招聘|招聘已结束|职位已关闭|已下架|已截止|已过期|招聘结束|closed|filled)(?=$|[】)）\]\s，,！!：:])",re.I)
_PLACE = re.compile(r'偶尔.{0,4}线下|需(?:要)?.{0,7}(?:到岗|坐班|线下|现场|在北京|在上海)|每周.{0,6}到场|混合办公|半远程')
_REMOTE = re.compile(r'全(?:职[+ ]?|程|天候)?远程|完全远程|纯远程|长期远程|fully remote|100%\s*远程',re.I)


def excluded(job):
    return any(_FLAG.search(str(job.get(k) or "")) for k in ("title","employer"))


def eligible_editions(*editions):
    """Exclude by ID as well as by title, including a previously unflagged copy."""
    blocked={i.get("url") for e in editions for b in e.get("boards",[]) for i in b.get("items",[]) if excluded(i)}
    blocked.discard(None)
    for edition in editions:
        for b in edition.get("boards",[]):
            if "items" not in b:
                continue
            rows=b["items"]
            removed=[j for j in rows if excluded(j) or j.get("url") in blocked]
            if removed:
                removed_keys={j.get('key') for j in removed if j.get('key')}
                b["items"]=[j for j in rows if j not in removed]
                b["flow"]={**(b.get("flow") or {}),"stock":len(b["items"])}
                b["bands"]=[]
                b["changes"]=[c for c in b.get("changes",[]) if c.get("key") not in removed_keys]
            b["changes"]=[c for c in b.get("changes",[]) if not excluded(c) and c.get("url") not in blocked]
        comp=edition.get("comparison") or {}
        if "changes" in comp:
            comp["changes"]=[c for c in comp["changes"] if not any(excluded(c.get(k) or {}) or (c.get(k) or {}).get("url") in blocked for k in ("before","after"))]
    return blocked


def annotate(job, board_id):
    domain=(urlsplit(job["url"]).hostname or "").lower()
    if board_id=="eleduck-jobs" or domain.endswith(".eleduck.com") or domain=="eleduck.com":
        job["source_kind"]="志愿者转发" if "志愿者发布" in job["title"] or "志愿者发布" in job["employer"] else "社区发帖，发布身份待核"
        text=" ".join(job[k] for k in ("title","excerpt"))
        job["work_mode"]=("有线下或地点要求" if _PLACE.search(text) else
                          "原帖注明远程" if _REMOTE.search(text) else "到场要求待核")
    elif board_id in {"ncss-regional-jobs","iguopin-national-jobs"}:
        job["source_kind"]="招聘平台"
    else:
        job["source_kind"]="雇主招聘板"


def recount(summary,weekly,format_salary):
    # Private boards contribute totals only. Never copy sample titles to sector_stats.
    rows=[]
    for b in weekly["boards"]:
        for raw in b.get("items",[]):
            row={"title":raw.get("title") or "", "location":raw.get("location") or raw.get("location_raw") or "",
                 "salary":format_salary(raw),"monthly_cny":monthly(raw.get("salary")),
                 "name":str(raw.get("employer") or raw.get("evidence_attribution") or b["name"]).strip()}
            label_job(row)
            rows.append(row)
    if not rows:
        raise ValueError("No eligible jobs in weekly snapshot")
    salaries=[x["monthly_cny"] for x in rows if x["monthly_cny"] is not None]
    bins=[0]*6
    for x in rows:
        if x["monthly_cny"] is not None:
            bins[bisect_right((8000,15000,25000,40000),x["monthly_cny"])]+=1
        elif x["salary"]:
            bins[5]+=1
    labels=("8k 以下/月","8k–15k/月","15k–25k/月","25k–40k/月","40k 以上/月","日薪、时薪、外币或周期待核")
    sectors=group_stats(rows,"sector",{n:s for n,s,_ in SECTORS})
    summary.update(total_jobs=len(rows),jobs_with_salary=sum(bins),monthly_samples=len(salaries),
        distinct_employers=len({x["name"] for x in rows if x["name"] and not re.match(r'电鸭雇主|志愿者发布|未披露',x["name"])}),
        overall_median_monthly_cny=round(median(salaries)) if salaries else None,
        salary_bands=[{"label":key,"count":n} for key,n in zip(labels,bins)],
        sector_stats=[{k:v for k,v in g.items() if k not in ("sample_roles",)} for g in sectors])


def validate_sample(snapshot,blocked):
    text=json.dumps(snapshot,ensure_ascii=False)
    jobs=[j for b in snapshot["boards"] for j in b["items"]]
    if any(url and url in text for url in blocked) or any(excluded(j) for j in jobs):
        raise ValueError("Excluded listing present in public payload")
    m=snapshot["market_summary"]
    if m["total_jobs"]!=sum(b["stock"] for b in snapshot["boards"]) or m["monthly_samples"]!=sum(x["count"] for x in m["salary_bands"][:5]):
        raise ValueError("Inconsistent radar populations")
    if sum(g["jobs"] for g in m["sector_stats_public"])!=len(jobs):
        raise ValueError("Published jobs and sector denominators disagree")
