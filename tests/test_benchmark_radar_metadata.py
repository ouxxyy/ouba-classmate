"""Guard the public benchmark's referral labels and benchmark/radar dataset markup."""
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs).get("href", ""))


DOCS = Path(__file__).resolve().parents[1] / "docs"


class BenchmarkRadarTests(unittest.TestCase):
    def test_datasets_identify_their_scope_and_author(self):
        for slug in ("benchmark", "en/benchmark", "radar", "radar/boards"):
            with self.subTest(slug=slug):
                page = (DOCS / slug / "index.html").read_text()
                graphs = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
                data = [node for graph in graphs for node in json.loads(graph).get("@graph", [])
                        if node.get("@type") == "Dataset"]
                self.assertEqual(len(data), 1)
                dataset = data[0]
                self.assertTrue(dataset["name"] and dataset["description"] and dataset["creator"]["name"])
                self.assertEqual(urlsplit(dataset["url"]).path, f"/{slug}/")
                if "benchmark" in slug:
                    self.assertEqual(dataset["license"], "https://creativecommons.org/licenses/by/4.0/")

    def test_benchmark_ctas_use_publishing_host_not_github(self):
        page = (DOCS / "benchmark/index.html").read_text()
        canonical = re.search(r'<link rel="canonical" href="([^"]+)"', page)[1]
        hostname = urlsplit(canonical).hostname
        parser = Anchors()
        parser.feed(page)
        tagged = [parse_qs(urlsplit(link).query) for link in parser.links
                  if parse_qs(urlsplit(link).query).get("utm_medium") == ["benchmark"]]
        self.assertTrue(tagged)
        for query in tagged:
            self.assertEqual(query.get("utm_source"), [hostname])
        self.assertTrue(any(q.get("practice") == ["ai-pm-cost"] and q.get("lang") == ["zh"] for q in tagged))


if __name__ == "__main__":
    unittest.main()
