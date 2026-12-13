"""Group public job samples with explicit city and monthly-CNY denominators."""
import hashlib
import re
from collections import defaultdict
from statistics import median, quantiles

CITY_SLUGS = dict(pair.split(":") for pair in
    "北京:beijing 上海:shanghai 广州:guangzhou 深圳:shenzhen 杭州:hangzhou 成都:chengdu 苏州:suzhou 南京:nanjing 武汉:wuhan 西安:xian 重庆:chongqing 长沙:changsha 合肥:hefei 郑州:zhengzhou 青岛:qingdao 济南:jinan 厦门:xiamen 福州:fuzhou 天津:tianjin 宁波:ningbo 无锡:wuxi 沈阳:shenyang 大连:dalian 石家庄:shijiazhuang 唐山:tangshan 太原:taiyuan 温州:wenzhou 珠海:zhuhai 三亚:sanya 儋州:danzhou 郴州:chenzhou 桂林:guilin 贵阳:guiyang 烟台:yantai 长春:changchun 昆明:kunming 南宁:nanning 海口:haikou 徐州:xuzhou 南昌:nanchang 泉州:quanzhou 洛阳:luoyang 哈尔滨:harbin 兰州:lanzhou 常州:changzhou 东莞:dongguan 佛山:foshan 保定:baoding 海宁:haining".split())
PROVINCES=set("广东 江苏 浙江 四川 湖北 陕西 山东 福建 湖南 安徽 河南 辽宁 广西 河北 海南 山西 青海 黑龙江 甘肃 西藏 宁夏 吉林 内蒙古 江西 贵州 云南 新疆".split())
SECTORS=[
 ("AI 与算法","ai-algorithm",r"人工智能|大模型|算法|机器学习|深度学习|智能体|\b(?:AI|LLM|NLP|AIGC)\b"),
 ("软件与硬科技研发","software",r"研发|开发|软件|芯片|数据|运维|测试|工程师|架构"),
 ("产品运营与商业","product",r"产品|运营|营销|销售|增长|商务|市场"),
 ("制造能源与工程","industry",r"制造|工艺|电气|机械|能源|施工|供应链"),
 ("金融财法与管理","business",r"财务|金融|审计|法务|管理|行政|会计"),
 ("科教医疗","education-health",r"教师|医生|护理|科研|药|培训"),
 ("其他岗位","other",r".*")]

def monthly(salary):
    if not isinstance(salary,list) or len(salary)<4 or salary[2]!="CNY" or salary[3] not in ("month","year","annual"):return None
    lo,hi=salary[:2]
    if not all(isinstance(v,(int,float)) and v>0 for v in (lo,hi)) or lo>hi:return None
    return round((lo+hi)/2/(12 if salary[3]!="month" else 1))

def label_job(job):
    loc=job["location"]
    cities=[c for c in CITY_SLUGS if c in loc]
    # Multi-city openings have one observation. Do not allocate them arbitrarily.
    job["city"]=cities[0] if len(cities)==1 else ""
    job["region"]=next((p for p in PROVINCES if loc in {p,p+"省",p+"自治区"}),"")
    # Title patterns for non-R&D roles must precede broad tokens such as 数据 and 工程师.
    if re.search(r"数据录入|资料录入|数据标注|数据采集员",job["title"]):
        job["sector"]="其他岗位"
    elif re.search(r"销售工程师|软件销售|商务工程师|售前销售",job["title"]):
        job["sector"]="产品运营与商业"
    else:
        job["sector"]=next(name for name,_,pattern in SECTORS if re.search(pattern,job["title"],re.I))

def slug(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]

def group_stats(jobs, key, labels):
    grouped=defaultdict(list)
    for j in jobs:
        if j.get(key):grouped[j[key]].append(j)
    out=[]
    for name,rows in grouped.items():
        pays=[j["monthly_cny"] for j in rows if j.get("monthly_cny") is not None]
        quartiles=quantiles(pays,n=4,method="inclusive") if len(pays)>1 else pays*3
        out.append({key:name,"slug":labels.get(name,slug(name)),"jobs":len(rows),"with_salary":sum(bool(j["salary"]) for j in rows),
                    "monthly_samples":len(pays),"median_monthly_cny":round(median(pays)) if pays else None,
                    "p25_monthly_cny":round(quartiles[0]) if pays else None,"p75_monthly_cny":round(quartiles[2]) if pays else None,
                    "sample_roles":list(dict.fromkeys(j["title"] for j in rows))[:4]})
    return sorted(out,key=lambda r:(-r["jobs"],r[key]))

def salary_observation(through, board_ids, market):
    rows = {}
    for g in market["city_stats"] + market["sector_stats_public"]:
        if g["monthly_samples"] >= 3:
            rows[g["slug"]] = {"n":g["monthly_samples"],"median":g["median_monthly_cny"]}
    return {"through":through,"boards":sorted(board_ids),"groups":rows}
