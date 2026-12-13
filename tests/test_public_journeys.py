"""Guard production source links and SEO entry points on every daily build."""
import json
from pathlib import Path
from html.parser import HTMLParser
import sys
from unittest import TestCase
from urllib.parse import urljoin,urlsplit,parse_qs
from xml.etree import ElementTree as ET
from statistics import median

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from radar_eligibility import eligible_editions,excluded,annotate
from radar_salary import label_job
from search_journeys import EXAMPLES

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.canon=[]
        self.desc=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=='a' and d.get('href'):self.links.append(d['href'])
        if tag=='link' and d.get('rel')=='canonical':self.canon.append(d['href'])
        if tag=='meta' and d.get('name')=='description':self.desc.append(d['content'])

class PublicJourneys(TestCase):
    def test_warning_and_expired_removed_before_aggregation(self):
        items=[{'key':'r','url':'https://example.org/red','title':'【公开警示】数据录入'},
               {'key':'c','url':'https://example.org/closed','title':'[已招满] 测试工程师'},
               {'key':'a','url':'https://example.org/y','title':'招聘合规专员'}]
        b={'id':'a','items':items,'changes':items.copy(),'flow':{'stock':3}}
        b2={'id':'a','items':[dict(items[0],title='旧标题')]}
        eligible_editions({'boards':[b]},{'boards':[b2]})
        self.assertEqual([v['key'] for v in b['items']],['a'])
        self.assertEqual(b['flow']['stock'],1)
        self.assertEqual(b['changes'],b['items'])
        self.assertEqual(b2['items'],[])

    def test_labels_and_remote_exceptions(self):
        for title in ['数据录入','软件销售经理','销售工程师','数据标注员']:
            job={'title':title,'location':'上海'}
            label_job(job)
            self.assertNotEqual(job['sector'],'软件与硬科技研发')
        job={'title':'全职远程','excerpt':'偶尔需要线下','employer':'志愿者发布','url':'https://eleduck.com/posts/sample'}
        annotate(job,'eleduck-jobs')
        self.assertEqual(job['work_mode'],'有线下或地点要求')
        self.assertEqual(job['source_kind'],'志愿者转发')

    def test_every_public_distribution_matches(self):
        api=ROOT/'docs/radar/api'
        snap=json.loads((api/'latest.json').read_text())
        jobs=[j for b in snap['boards'] for j in b['items']]
        diff=json.loads((api/'v1/jobs-diff.json').read_text())
        self.assertEqual([x['url'] for x in jobs],[x['url'] for x in diff['jobs']])
        self.assertFalse(any(map(excluded,jobs+diff['changes'])))
        self.assertEqual(snap['market_summary'],json.loads((api/'v1/salary.json').read_text())['market'])
        self.assertEqual(snap['stats']['total_observed_jobs'],snap['market_summary']['total_jobs'])
        for g in snap['market_summary']['sector_stats_public']:
            salaries=[j['monthly_cny'] for j in jobs if j['sector']==g['sector'] and j['monthly_cny'] is not None]
            self.assertEqual(len(salaries),g['monthly_samples'])
            if salaries:self.assertEqual(round(median(salaries)),g['median_monthly_cny'])

    def test_search_paths(self):
        docs=ROOT/'docs'
        urls=[el.text for el in ET.parse(docs/'sitemap.xml').iter() if el.tag.endswith('loc')]
        self.assertEqual(len(urls),len(set(urls)))
        for slug in EXAMPLES:self.assertIn('https://oubacareer.com/tools/'+slug+'/',urls)
        self.assertIn('https://oubacareer.com/radar/topics/',urls)
        paths=set()
        allowed={'ai-pm-cost','b2b-pm','backend-dev','growth-pm','data-analyst','backend-go','frontend-dev','llm-algo','ai-agent-dev','monetization-pm','c-end-pm','operations','pmo','qa-eval','swe-en'}
        for url in urls:
            doc=docs/urlsplit(url).path.strip('/')/'index.html'
            parser=Links();parser.feed(doc.read_text())
            self.assertEqual(parser.canon,[url],url)
            self.assertTrue(len(parser.desc)==1 and parser.desc[0],url)
            for target in parser.links:
                dest=urlsplit(urljoin(url,target))
                if dest.hostname=='interview.redboook.cn':
                    for key in parse_qs(dest.query).get('practice',[]):self.assertIn(key,allowed)
                if dest.hostname!='oubacareer.com':continue
                paths.add(dest.path)
        for path in paths:
            p=docs/path.lstrip('/')
            if p.is_dir():p=p/'index.html'
            self.assertTrue(p.is_file(),path)
        self.assertTrue(all(urlsplit(url).path in paths for url in urls))
