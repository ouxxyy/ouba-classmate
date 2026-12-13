"""Render the settled issue, its permanent archives and public read-only feeds."""
import datetime as dt
import json
import re
from collections import Counter, defaultdict
from email.utils import format_datetime
from html import escape, unescape
from xml.etree import ElementTree as ET

from radar_public_data import LICENSE, PRIMARY
from radar_salary import slug

def a(url,title,event=""):
    tag=f' data-umami-event="{escape(event)}"' if event else ""
    return f'<a href="{escape(unescape(str(url)),quote=True)}"{tag}>{escape(str(title))}</a>'

def li(lines):
    return "<ul>"+"".join("<li>"+line+"</li>" for line in lines)+"</ul>"

def source_links(rows):
    return li(a(i["url"],i["title"],"radar-source")+" · "+escape(i.get("source","")) for i in rows)

def evidence_list(c):
    return f'<details><summary>核对依据与适用岗位</summary><p>{escape("、".join(c["roles"]))} · 双评 {c["score1"]} / {c["score2"]}</p><p>{escape(c["domestic_relevance"])}</p>{source_links(c["evidence"])}</details>'

def home(s, archive):
    preferred, secondary, subjects = [], [], set()
    for rank, card in enumerate(s["hot_readings"],1):
        title = card["title"].removeprefix("报道称")
        match = re.match(r"^(.{2,14}?)(?:整合|调整|成立|重组|招聘|推出|发布|宣布|启动)",title)
        subject = match[1] if match else ""
        if (subject and subject in subjects) or (title != card["title"] and "与" in title and "先后" in title):
            secondary.append((rank,card))
        else:
            preferred.append((rank,card))
            if subject: subjects.add(subject)
    events=(preferred+secondary)[:8]
    day=s["date"]
    dates={v["date"] for v in archive if v["kind"]=="daily" and v["date"]<=day}
    end=dt.date.fromisoformat(day)
    streak=0
    while (end-dt.timedelta(days=streak)).isoformat() in dates:streak+=1
    first_rank,first=events[0]
    others="".join(f'<li>{a("/radar/daily/"+day+"/#event-"+str(n),c["title"],"radar-open-story")}</li>' for n,c in events[1:])
    counts=Counter(i["state"] for i in s["job_changes"])
    changes=" · ".join(f'{escape(k)} {v}' for k,v in counts.most_common(3)) or "本期没有可公开的岗位异动"
    return f'''<section class="radar-front" aria-labelledby="hero-heading">
      <div class="radar-mast"><span class="radar-mast-pill"><span class="status-dot" aria-hidden="true"></span>欧八同学 / 职场情报</span><span>{day} 期 · 连续归档 {streak} 天</span></div>
      <h1 id="hero-heading">AI职场雷达</h1>
      <div class="radar-front-grid"><article class="radar-front-lead"><p class="radar-label">本期头条</p>
      <h2>{a("/radar/daily/"+day+"/#event-"+str(first_rank),first["title"],"radar-open-story")}</h2>
      <p>{escape(first["excerpt"])}</p><small>双评 {first["score1"]} / {first["score2"]} · {escape(first["source"])}</small>
      <div class="action-bar"><a class="btn-pill is-gold" href="/radar/daily/{day}/" data-umami-event="radar-open-edition">阅读本期日报 →</a><a class="btn-pill" href="#core-tools">浏览动态项目卡片 ↓</a></div></article>
      <section aria-label="本期其他精选"><p class="radar-label">同期选读</p><ul>{others}</ul></section></div>
      <div class="radar-changes"><span class="radar-changes-tag"><span class="status-dot" aria-hidden="true"></span>招聘板异动</span>{a("/radar/jobs-diff/",changes,"radar-open-changes")}</div>
      <nav class="radar-shortcuts" aria-label="雷达工具">{' '.join(a(url,label,"radar-navigation") for url,label in NAV)}</nav><details class="wechat-qr-details"><summary>🎁 关注公众号「欧八同学」· 领《大厂产品 AI 经验编程 200 套》</summary><div class="wechat-qr-panel"><img loading="lazy" src="/assets/wechat-qr.jpg" width="164" height="164" alt="欧八同学微信公众号二维码"><div class="wechat-qr-copy"><strong>微信扫码关注「欧八同学」</strong><p>9 年网易、搜狐大厂产品经理｜跳槽换行 7 次、涨薪 10 倍。关注即可免费领取 AI 案例与开源求职 Skill 合集更新推送。</p></div></div></details></section>'''

NAV=[("/radar/topics/","主题频道"),("/radar/archive/","历史期刊"),("/radar/salary/","查明薪"),("/radar/employers/","查雇主"),("/radar/creator-topics/","找选题"),("/radar/policies/","看政策"),("/radar/feed.xml","订阅 RSS"),("/radar/agent/","Agent 接入")]

def load_archive(root):
    return [json.loads(p.read_text()) for p in sorted((root/"data/radar_editions").glob("*.json"))]

def render(add,root,out,s,site,interview,main):
    day=s["date"]
    archive=load_archive(root)
    generated = set()
    def page(path,title,summary,body,method="数据来自该期可公开的观测。招聘状态、工作地点和薪酬请以原发布方为准。",date=None):
        generated.add("radar/"+path+"/index.html")
        date=date or day
        body=(f'<article class="card"><h1>{escape(title)}</h1><div class="quotable-summary"><strong>{escape(date)}</strong><p>{escape(summary)}</p></div>'
              +body+f'<details><summary>数据口径与使用边界</summary><p>{escape(method)}</p></details></article>')
        add("radar/"+path,"radar-"+path.replace("/","-"),title+"｜AI职场雷达",summary,body,
            {"@context":"https://schema.org","@type":"CollectionPage","name":title,"dateModified":date,"url":PRIMARY+"/radar/"+path+"/"},og_img="og-radar.png")
    def issue_path(issue):
        return f'/radar/{issue["kind"]}/{issue["date"]}/'
    for kind,name in (("daily","日报"),("weekly","周报")):
        issues=[i for i in archive if i["kind"]==kind]
        for n,i in enumerate(issues):
            dest=issue_path(i); date=i["date"]
            events=i.get("events",[])
            sources=source_links(i["links"]) if i["links"] else ""
            cards="".join(
                f'<section id="event-{k}" class="issue-event-card">'
                f'<div class="issue-event-head"><span class="issue-event-num">EVENT {k:02d}</span>'
                f'<a class="issue-source-link" href="{escape(unescape(str(c["url"])), quote=True)}" data-umami-event="radar-source">{escape(c["source"])} · 原始报道 ↗</a></div>'
                f'<h2>{escape(c["title"])}</h2><p>{escape(c["excerpt"])}</p>{evidence_list(c)}</section>'
                for k,c in enumerate(events,1)
            )
            board=li(f'{escape(b["name"])} · {b["count"]} 条岗位记录' for b in i["boards"])
            nav_items=[f'<a class="btn-pill" href="{escape(issue_path(issues[j]), quote=True)}">{escape(issues[j]["date"]+label)}</a>' for j,label in [(n-1," · 上一期"),(n+1," · 下一期")] if 0<=j<len(issues)]
            nav_items.append('<a class="btn-pill is-gold" href="/radar/archive/">所有期号</a>')
            nav='<div class="pager-bar">'+"".join(nav_items)+'</div>'
            page(f"{kind}/{date}",f"{date} 职场{name}",f'{date} {name}，观测截至 {i["through"][:10]}（UTC 日期），收录 {len(i["links"])} 条公开出处，含 {len(i["boards"])} 个可展示明细的招聘板。',cards+"<h2>当期来源</h2>"+sources+"<h2>招聘板样本</h2>"+board+nav,date=date)
    archive_links=lambda k: li(a(issue_path(i),i["date"]+" "+("职场日报" if k=="daily" else "职场周报")) for i in reversed(archive) if i["kind"]==k)
    page("archive","职场雷达历史期刊",f"已归档 {len(archive)} 份公开刊物。日报按观测日、周报按周起始日保存。","<h2>日报</h2>"+archive_links("daily")+"<h2>周报</h2>"+archive_links("weekly"))
    jobs=[j for b in s["boards"] for j in b["items"]]
    changes=s["job_changes"]
    cd=s.get("changes_through","")[:10]
    def job_list(rows):
        return li(a(j["url"],j["title"],"radar-job-source")+" · "+escape(" / ".join(v for v in (j["employer"],j["location"],j["salary"]) if v)) for j in rows)
    def changes_list(rows):
        return li(escape(c["state"])+" · "+a(c["url"],c["title"],"radar-job-source")+" · "+escape(c.get("board","")) for c in rows)
    page("jobs-diff","招聘板岗位异动",f"本轮比对记录 {len(changes)} 条变化。首次见到、首次缺席、连续缺席均相对于本雷达采样。",changes_list(changes),date=cd)
    market=s["market_summary"]
    observation_boards=sorted(b["id"] for b in s["boards"] if not b["local_only"])
    earlier=[(i["date"],i["public_salary"]) for i in reversed(archive) if i["kind"]=="daily" and i["date"]<day and i.get("public_salary") and i["public_salary"]["boards"]==observation_boards and i["public_salary"]["through"]<s["weekly_through"]]
    salary_nav=[]
    for key,stats_key in [("city","city_stats"),("sector","sector_stats_public")]:
        for g in market[stats_key]:
            if g["monthly_samples"]<3:continue
            name=g[key];path="salary/"+g["slug"]
            summary=f'公开招聘板中有 {g["jobs"]} 个{name}样本，{g["monthly_samples"]} 个可换算人民币月薪，中位数 {g["median_monthly_cny"]:,} 元，P25–P75 为 {g["p25_monthly_cny"]:,}–{g["p75_monthly_cny"]:,} 元。'
            subset=[j for j in jobs if j.get(key)==name and j.get("monthly_cny") is not None]
            comparison = ""
            for old_day, observation in earlier:
                previous = observation["groups"].get(g["slug"])
                if previous:
                    comparison = f'<p>同组招聘板在 <a href="/radar/daily/{old_day}/">{old_day}</a> 记录 {previous["n"]} 个可比样本，中位数 {previous["median"]:,} 元。本期差额 {g["median_monthly_cny"]-previous["median"]:+,} 元。两次岗位构成可能不同。</p>'
                    break
            page(path,name+"岗位明薪行情",summary,comparison+job_list(subset)+a(main+"/tools/resume-jd-check.html","核对岗位与简历","radar-resume-match"),"按岗位薪资上下限中点统计，只纳入周期明确的人民币月薪或年薪。城市页排除多地岗和仅披露省份的岗位。先排除已识别的警示和招满条目，再按标题关键词划分岗位。结果只代表本次观测，分类可能有误，点击名称可核对来源。")
            salary_nav.append(a("/radar/"+path+"/",name+f' · {g["monthly_samples"]} 个可比样本'))
    sector=next((v for v in market["sector_stats"] if v["sector"]=="AI 与算法"),{})
    page("salary","岗位明薪行情",f'全行业观测样本 {market["total_jobs"]} 岗，{market["jobs_with_salary"]} 个披薪，其中 {market["monthly_samples"]} 个进入人民币月薪分档。',f'<p>全样本月薪中位数 {market["overall_median_monthly_cny"] or "待核"} 元。AI 与算法样本中位数 {sector.get("median_monthly_cny") or "待核"} 元。两项均含只公布汇总的招聘源。</p><h2>公开岗位的城市与赛道样本</h2>'+li(salary_nav)+"<h2>只披露省份的样本</h2>"+li(f'{escape(i["region"])} · {i["jobs"]} 岗' for i in market["region_stats"]))
    companies=defaultdict(list)
    for j in jobs:companies[j["employer"]].append(j)
    company_nav=[]
    for name,rows in sorted(companies.items(),key=lambda p:(-len(p[1]),p[0])):
        if len(rows)<3 or not name or re.search(r"平台|发布者|志愿者发布|电鸭雇主|招聘板|未披露",name):continue
        path="employers/"+slug(name)
        targets={j["url"] for j in rows}
        timeline=[]
        for i in reversed(archive):
            if i["kind"]!="daily" or i["date"]>day: continue
            relevant=[c for c in i.get("job_changes",[]) if c["url"] in targets or c.get("employer")==name or c.get("board")==name]
            if relevant:
                timeline.append("<h3>"+a(issue_path(i),i["date"])+"</h3>"+changes_list(relevant))
            if len(timeline)>=5:break
        page(path,name+"招聘观察",f'{day} 观测到 {name} 的 {len(rows)} 个公开岗位，其中 {sum(bool(j["salary"]) for j in rows)} 个披露薪资。',job_list(rows)+("<h2>近期岗位异动</h2>"+"".join(timeline) if timeline else "")+"<p>"+a("/company-check/","入职前核查清单")+" ｜ "+a(interview+"/","模拟岗位面试","radar-interview")+"</p>")
        company_nav.append(a("/radar/"+path+"/",name+f' · {len(rows)} 岗'))
    page("employers","重点雇主招聘观察",f"本期 {len(company_nav)} 家雇主达到至少 3 条公开岗位记录。",li(company_nav))
    page("creator-topics","本期职场创作者选题",f'本期有 {len(s["creator_topics"])} 个可以追溯到公开证据的切入点。',"".join(f'<h2>{escape(t["title"])}</h2><p>{escape(t["thesis"])}</p>{source_links(t["evidence"])}' for t in s["creator_topics"]))
    page("policies","就业相关政策与原文",f'收录 {len(s["national_policies"])} 份文件，政策条文与编辑研判可逐项回查。',"".join(f'<h2>{a(p["url"],p["title"],"radar-source")}</h2><small>{escape(p["issuer"])} · {escape(p["date"])}</small><p>{escape(p["policy_core"])}</p><p>{escape(p["employment_transmission"])}</p>' for p in s["national_policies"]))
    en_title = "AI Career Radar"
    en_intro = f"The {day} China career edition contains {len(s['hot_readings'])} scored events. Each story links to its sources. This sample tracks employer postings, salary disclosures and changes between observations."
    en_body = '<article class="card"><h1>AI Career Radar</h1><div class="quotable-summary"><strong>'+escape(day)+'</strong><p>'+escape(en_intro)+'</p></div><h2>Latest headlines in Chinese</h2>'+source_links(s["hot_readings"][:8])+'<h2>Explore the data</h2>'+li([a("/radar/archive/","Dated editions"),a("/radar/salary/","Salary benchmarks"),a("/radar/jobs-diff/","Changes to sampled job listings"),a("/radar/openapi.json","OpenAPI specification"),a("/radar/feed.xml","RSS feed")])+'<details><summary>Coverage, limitations and usage</summary><p>Amounts are sample statistics. A missing posting can reflect a change in coverage. Original analysis is available under CC BY 4.0. Third-party materials retain their own terms.</p></details></article>'
    add("en/radar","en-radar",en_title,en_intro,en_body,{"@context":"https://schema.org","@type":"CollectionPage","name":en_title,"inLanguage":"en","dateModified":day},lang="en",og_img="og-radar.png",hreflangs=[("en",PRIMARY+"/en/radar/"),("zh-CN",PRIMARY+"/radar/")])
    page("sources","信源与选题方法","事件经预筛、两次独立评分和跨来源归组，再投影为公开日刊。","<p>政策原始材料、一手官方资料、权威媒体及其他来源依次采用 56、58、60、62 分的入选门槛。展开日报的依据可以核对报道、转载和原始文件。</p><p>雇主官网与全国招聘平台保留原链。仅限本机研究的招聘板只进入汇总计数。</p>")
    page("terms","署名与使用规则","AI职场雷达原创的分析、说明及编排以 CC BY 4.0 发布，允许商业使用和改编。","<p>引用时请署名「AI职场雷达 · 欧八同学」，附上原刊及许可链接，注明改动。新闻原文、第三方摘录、岗位描述和商标的权利归各权利人。</p>"+a(LICENSE["url"],"CC BY 4.0 许可全文与说明"))
    page("feedback","纠错与版权反馈","提交期号、出错条目与原始链接，可协助核对招聘记录、薪资口径和引用。",a("https://github.com/ouxxyy/ouba-classmate/issues/new","提交纠错或版权反馈"))
    page("changelog","雷达更新日志","2026-12-11 上线按期归档、来源核对、分组明薪与招聘板异动查询。",a("/radar/archive/","查看各期记录"),date="2026-12-11")
    api_dir=out/"radar/api/v1";api_dir.mkdir(parents=True,exist_ok=True)
    data={
      "daily":{"events":s["hot_readings"],"topics":s["creator_topics"],"permalink":f'{PRIMARY}/radar/daily/{day}/'},
      "jobs-diff":{"through":s["changes_through"],"changes":changes,"jobs":[{k:j[k] for k in ("title","employer","location","url","salary","sector","published","observed","updated","source_kind","work_mode") if k in j} for j in jobs]},
      "salary":{"through":s["weekly_through"],"market":market}}
    paths={}
    for endpoint,payload in data.items():
        response={"date":day,"_license":LICENSE,**payload}
        (api_dir/(endpoint+".json")).write_text(json.dumps(response,ensure_ascii=False)+"\n")
        props={}
        for k,v in response.items():
            props[k]=({"type":"array","items":{"type":"object","additionalProperties":True}} if isinstance(v,list) else {"type":"object","additionalProperties":True} if isinstance(v,dict) else {"type":"string"})
        paths["/radar/api/v1/"+endpoint+".json"]={"get":{"operationId":"get_"+endpoint.replace("-","_"),"summary":{"daily":"读取最新完整日报","jobs-diff":"查公开招聘样本与变化","salary":"查分组薪资口径"}[endpoint],"responses":{"200":{"description":"公开期次数据","content":{"application/json":{"schema":{"type":"object","properties":props}}}}}}}
    (out/"radar/openapi.json").write_text(json.dumps({"openapi":"3.1.0","info":{"title":"AI职场雷达","version":"1.0"},"servers":[{"url":PRIMARY}],"paths":paths},ensure_ascii=False,indent=2)+"\n")
    page("agent","订阅与 Agent 接入","可用 RSS、JSON 或 OpenAPI 获取同一期公开数据。",li([a("/radar/feed.xml","全部期刊 RSS"),a("/radar/daily-feed.xml","日报 RSS"),a("/radar/openapi.json","OpenAPI 3.1"),*(a(p,p.rsplit("/",1)[-1]) for p in paths),a("/radar/brief.txt","可复制的飞书群早报"),a("https://pypi.org/project/jd-resume-match-mcp/0.2.0/","PyPI · MCP 0.2.0"),a("https://registry.modelcontextprotocol.io/v0.1/servers/io.github.ouxxyy%2Fjd-resume-match/versions/0.2.0","Official MCP Registry · 0.2.0")])+"<pre><code>npx skills add ouxxyy/ouba-classmate --skill ai-career-radar\nuvx jd-resume-match-mcp</code></pre>"+a("/radar/terms/","引用许可"))
    (out/"radar/brief.txt").write_text("AI职场雷达 · "+day+"\n\n"+"\n".join(f'{n}. {c["title"]}\n{c["url"]}' for n,c in enumerate(s["hot_readings"][:5],1))+f"\n\n完整日报 {PRIMARY}/radar/daily/{day}/\n")
    for filename,kinds in [("feed.xml",{"daily","weekly"}),("daily-feed.xml",{"daily"})]:
        root_xml=ET.Element("rss",version="2.0");channel=ET.SubElement(root_xml,"channel")
        for k,v in [("title","AI职场雷达 · "+("日报" if len(kinds)==1 else "期刊")),("link",site+"/radar/"),("description","可追溯的职场事件与招聘板观察")]:ET.SubElement(channel,k).text=v
        for issue in sorted((i for i in archive if i["kind"] in kinds),key=lambda i:i["date"],reverse=True)[:60]:
            item=ET.SubElement(channel,"item");path=issue_path(issue);url=PRIMARY+path
            title=issue["date"]+(" 职场日报" if issue["kind"]=="daily" else " 职场周报")
            for k,v in [("title",title),("link",site+path),("pubDate",format_datetime(dt.datetime.fromisoformat(issue["through"].replace("Z","+00:00")))),("description"," / ".join(l["title"] for l in (issue.get("events") or issue["links"])[:3]))]:ET.SubElement(item,k).text=v
            ET.SubElement(item,"guid",isPermaLink="true").text=url
        (out/"radar"/filename).write_bytes(ET.tostring(root_xml,encoding="utf-8",xml_declaration=True))


    for category in ("salary","employers"):
        for previous in (out/"radar"/category).glob("*/index.html"):
            if previous.relative_to(out).as_posix() not in generated and "AI职场雷达" in previous.read_text():
                previous.unlink()
