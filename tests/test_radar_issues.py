import json
from pathlib import Path
import sys
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from radar_public_data import NOISE, RESTRICTED, settled_day
from radar_salary import PROVINCES

class PublicIssues(unittest.TestCase):
    def test_empty_latest_never_overwrites_complete_issue(self):
        snap=json.loads((ROOT/"data/radar_snapshot.json").read_text())
        self.assertGreaterEqual(len(snap["hot_readings"]),8)
        self.assertTrue(all(r["evidence"] and r["url"].startswith(("http://","https://")) for r in snap["hot_readings"]))
        with self.assertRaises(ValueError):
            settled_day(lambda _,path: {"day":"2026-12-11","availableDays":["2026-12-10"],"top20Events":[]}, "local")
        record=json.loads((ROOT/"data/radar_editions"/("daily-"+snap["date"]+".json")).read_text())
        self.assertEqual(record["events"],snap["hot_readings"])

    def test_public_feeds_have_unique_dated_reachable_guids(self):
        for feed in ("feed.xml","daily-feed.xml"):
            items=ET.parse(ROOT/"docs/radar"/feed).findall(".//item")
            guids=[i.findtext("guid") for i in items]
            self.assertGreater(len(set(guids)),1)
            self.assertEqual(len(guids),len(set(guids)))
            for guid in guids:
                self.assertEqual(urlsplit(guid).hostname,"oubacareer.com")
                self.assertRegex(guid,r"/(?:daily|weekly)/\d{4}-\d{2}-\d{2}/$")
                self.assertTrue((ROOT/"docs"/urlsplit(guid).path.strip("/")/"index.html").exists())

    def test_source_and_salary_boundaries_on_all_public_exits(self):
        for doc in (ROOT/"docs/radar").rglob("*"):
            if doc.suffix not in (".html",".json",".xml",".txt"):continue
            s=doc.read_text()
            self.assertFalse(NOISE.search(s),doc)
            self.assertFalse(RESTRICTED.search(s),doc)
        snap=json.loads((ROOT/"docs/radar/api/latest.json").read_text())
        self.assertTrue(all(not b["items"] for b in snap["boards"] if b["local_only"]))
        market=snap["market_summary"]
        self.assertEqual(market["jobs_with_salary"],sum(i["count"] for i in market["salary_bands"]))
        self.assertFalse(PROVINCES & {g["city"] for g in market["city_stats"]})
        for group in market["city_stats"]+market["sector_stats_public"]:
            dest=ROOT/"docs/radar/salary"/group["slug"]/"index.html"
            self.assertEqual(dest.is_file(),group["monthly_samples"]>=3)
