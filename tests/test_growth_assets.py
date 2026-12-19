"""Verification tests for growth assets: SVG badges, radar intelligence hub, dataset card, and interactive career receipt."""
import importlib.util
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def _load_script(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


class GrowthAssetsTests(unittest.TestCase):
    def test_svg_badges_exist_and_valid(self):
        badges = [
            "benchmark-top-tier.svg",
            "benchmark-pdf-leader.svg",
            "benchmark-verified.svg",
            "suite-install.svg",
        ]
        for b in badges:
            p = ROOT / "assets" / "badges" / b
            self.assertTrue(p.exists(), f"Missing badge {b}")
            content = p.read_text(encoding="utf-8")
            self.assertIn("<svg", content)
            self.assertIn("</svg>", content)

    def test_radar_handbook_contains_all_four_modules(self):
        radar = ROOT / "radar" / "README.md"
        self.assertTrue(radar.exists())
        text = radar.read_text(encoding="utf-8")
        self.assertIn("连环追问 24 道母题", text)
        self.assertIn("招聘 JD 15 大高频黑话解码表", text)
        self.assertIn("四态背调防踩坑 18 问", text)
        self.assertIn("工作任务 AI 不可替代指数", text)

    def test_docs_index_has_interactive_career_radar_and_expanded_pages(self):
        html_files = list((ROOT / "docs").rglob("*.html"))
        self.assertGreaterEqual(len(html_files), 80, "Expanded SEO/GEO site must include 80+ HTML pages")
        index_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="career-radar"', index_html)
        self.assertIn("copyReceiptText()", index_html)
        self.assertIn("downloadReceiptPng()", index_html)
        self.assertIn("stats.redboook.cn/script.js", index_html)
        self.assertIn('property="og:image"', index_html)
        self.assertIn("albertou.redboook.cn", index_html)
        self.assertIn("interview.redboook.cn", index_html)

    def test_dataset_card_has_huggingface_frontmatter(self):
        card = (ROOT / "benchmark" / "DATASET_CARD.md").read_text(encoding="utf-8")
        self.assertTrue(card.startswith("---\n"))
        self.assertIn("license: cc-by-4.0", card)
        self.assertIn("ouxxyy/ouba-classmate", card)

    def test_openseo_inspired_upgrades_present(self):
        # 1. 多宿主插件与 MCP 清单
        claude_market = json.loads(
            (ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8")
        )
        plugin_names = [p["name"] for p in claude_market["plugins"]]
        self.assertEqual(len(plugin_names), len(set(plugin_names)))
        self.assertIn("ai-career-radar", plugin_names)
        self.assertIn("mbai", plugin_names)

        for rel in (
            ".cursor-plugin/marketplace.json",
            ".cursor-plugin/plugin.json",
            ".codex-plugin/plugin.json",
            ".mcp.json",
        ):
            p = ROOT / rel
            self.assertTrue(p.exists(), f"Missing {rel}")
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)

        # 2. docs/index.html 中的 GEO FAQPage、gh skill install 与本地水分检测器
        html_files = list((ROOT / "docs").rglob("*.html"))
        self.assertGreaterEqual(len(html_files), 80)
        index_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn("FAQPage", index_html)
        self.assertIn('id="resume-evidence-checker"', index_html)
        self.assertIn("checkResumeEvidence()", index_html)
        self.assertIn("gh skill install", index_html)

        # 3. benchmark 页按岗位人群选型矩阵
        bench_html = (ROOT / "docs" / "benchmark" / "index.html").read_text(encoding="utf-8")
        self.assertIn("按岗位与求职阶段怎么选", bench_html)

    def test_affiseo_geo_upgrades_and_guardrails(self):
        build_docs = _load_script("scripts/build_docs.py", "build_docs")
        indexnow_push = _load_script("scripts/indexnow_push.py", "indexnow_push")

        # 1. 全站 80+ HTML 页面均包含可引用头、<details> 折叠、JSON-LD、Umami 统计与 OG 分享图
        html_files = [
            p for p in sorted((ROOT / "docs").rglob("*.html"))
            if not p.name.startswith(("baidu_verify_", "google7b14da8058002b39", "openai-business-profile-")) and p.name != "404.html"
        ]
        self.assertGreaterEqual(len(html_files), 80, "Must generate 80+ high-intent SEO/GEO pages")
        for p in html_files:
            text = p.read_text(encoding="utf-8")
            self.assertIn('class="quotable-summary"', text, f"Missing quotable-summary in {p}")
            self.assertIn("<details", text, f"Missing <details> interactive block in {p}")
            self.assertIn("application/ld+json", text, f"Missing JSON-LD in {p}")
            self.assertIn('property="og:image"', text, f"Missing og:image in {p}")
            self.assertIn('name="twitter:card"', text, f"Missing twitter:card in {p}")
            self.assertIn("stats.redboook.cn/script.js", text, f"Missing Umami analytics in {p}")
            build_docs.check_guardrails(str(p), text)

        # 1.5 验证英文独立站、llms-full.txt、AgentReady 机器发现文件与职势雷达 RSS/JSON API 存在
        for rel in (
            "docs/en/index.html",
            "docs/en/benchmark/index.html",
            "docs/llms-full.txt",
            "docs/pricing.md",
            "docs/.well-known/ai-catalog.json",
            "docs/BingSiteAuth.xml",
            "docs/google7b14da8058002b39.html",
            "docs/radar/index.html",
            "docs/radar/feed.xml",
            "docs/radar/api/latest.json",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"Missing upgraded asset: {rel}")

        catalog_data = json.loads((ROOT / "docs" / ".well-known" / "ai-catalog.json").read_text(encoding="utf-8"))
        self.assertIn("resources", catalog_data)
        self.assertIn("ai_referral_landed", (ROOT / "docs" / "index.html").read_text(encoding="utf-8"))
        self.assertIn('rel="ai-catalog"', (ROOT / "docs" / "index.html").read_text(encoding="utf-8"))
        self.assertIn('rel="llms-txt"', (ROOT / "docs" / "index.html").read_text(encoding="utf-8"))

        # 2. robots.txt 显式放行 AI 搜索/实时阅读 Bot 与 Bingbot，并同步部署 docs/llms.txt
        robots = (ROOT / "docs" / "robots.txt").read_text(encoding="utf-8")
        for bot in ("OAI-SearchBot", "ChatGPT-User", "Bingbot"):
            self.assertIn(bot, robots)
        docs_llms = ROOT / "docs" / "llms.txt"
        self.assertTrue(docs_llms.is_file(), "Missing docs/llms.txt for GitHub Pages")
        self.assertGreater(len(docs_llms.read_text(encoding="utf-8").strip()), 100)

        # 3. 诚实护栏能拦截夸大承诺
        bad_html = '<div class="quotable-summary">10</div><details><summary>Q</summary><p>100%包过，边界</p></details>'
        with self.assertRaises(ValueError):
            build_docs.check_guardrails("bad-page", bad_html)

        # 4. IndexNow 正文哈希：正文不变返回空列表，正文变化准确触发变更
        with tempfile.TemporaryDirectory() as tmp:
            tmp_docs = Path(tmp) / "docs"
            tmp_docs.mkdir()
            (tmp_docs / "sitemap.xml").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                "<url><loc>https://oubacareer.com/</loc></url>"
                "</urlset>",
                encoding="utf-8",
            )
            page = tmp_docs / "index.html"
            page.write_text("<html><header>v1</header><main><h1>Hello</h1><p>Data 1</p></main></html>", encoding="utf-8")
            state = tmp_docs / ".indexnow-hashes.json"

            changed_1, hashes_1 = indexnow_push.collect_changed_urls(tmp_docs, state)
            self.assertEqual(changed_1, ["https://oubacareer.com/"])
            state.write_text(json.dumps(hashes_1), encoding="utf-8")

            # 外围 header 变动而 main 未变：不应重复推送
            page.write_text("<html><header>v2</header><main><h1>Hello</h1><p>Data 1</p></main></html>", encoding="utf-8")
            changed_2, _ = indexnow_push.collect_changed_urls(tmp_docs, state)
            self.assertEqual(changed_2, [])

            # main 正文改动：应触发推送
            page.write_text("<html><header>v2</header><main><h1>Hello</h1><p>Data 2</p></main></html>", encoding="utf-8")
            changed_3, _ = indexnow_push.collect_changed_urls(tmp_docs, state)
            self.assertEqual(changed_3, ["https://oubacareer.com/"])

    def test_cro_retention_and_github_link_hygiene(self):
        # 1. 首页关键转化节点与漏斗埋点
        index_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(index_html.count('id="core-tools"'), 1)
        for token in (
            "ouba-hero-strip",
            "receipt_calculated",
            "resume_evidence_checked",
            "receipt_copied",
            "receipt_png_downloaded",
            "copyWechatInline",
            "ev-cta-row",
        ):
            self.assertIn(token, index_html, f"Missing {token} in docs/index.html")

        # 2. 全站公开 HTML 的 GitHub 外链新窗口打开且携带 noopener noreferrer
        class _GhLinkParser(HTMLParser):
            def __init__(self, page_label: str):
                super().__init__()
                self.page_label = page_label
                self.bad = []
                self.total = 0

            def handle_starttag(self, tag, attrs):
                if tag != "a":
                    return
                d = dict(attrs)
                href = d.get("href", "")
                if href.startswith("https://github.com/"):
                    self.total += 1
                    rel_tokens = set((d.get("rel") or "").split())
                    if d.get("target") != "_blank" or not {"noopener", "noreferrer"}.issubset(rel_tokens):
                        self.bad.append((self.page_label, href, d.get("target"), d.get("rel")))

        # 3. 全站公开 HTML 不再出现消极 Star 劝退文案
        forbidden_star_copy = ("安装不需要先点 Star", "使用无需点星", "无需点星")
        html_files = [
            p for p in sorted((ROOT / "docs").rglob("*.html"))
            if not p.name.startswith(("baidu_verify_", "google7b14da8058002b39", "openai-business-profile-")) and p.name != "404.html"
        ]
        total_gh = 0
        bad_gh = []
        for p in html_files:
            text = p.read_text(encoding="utf-8")
            for phrase in forbidden_star_copy:
                self.assertNotIn(phrase, text, f"Found negative star copy '{phrase}' in {p}")
            parser = _GhLinkParser(str(p.relative_to(ROOT)))
            parser.feed(text)
            total_gh += parser.total
            bad_gh.extend(parser.bad)
        self.assertGreater(total_gh, 0)
        self.assertEqual(bad_gh, [], f"GitHub links missing _blank/noopener/noreferrer: {bad_gh[:10]}")

        # 4. /storyboard-prompts/ 与 /integrations/ /alternatives/ 转化卡与原地复制微信已打通
        for rel in (
            "docs/storyboard-prompts/index.html",
            "docs/integrations/claude-code-codex-cursor/index.html",
            "docs/alternatives/open-source-ai-career-tools/index.html",
        ):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn('class="career-paths"', text, f"Missing career-paths in {rel}")
            self.assertIn("data-advice-copy", text, f"Missing data-advice-copy in {rel}")


if __name__ == "__main__":
    unittest.main()
