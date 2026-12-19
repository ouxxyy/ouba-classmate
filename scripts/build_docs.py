#!/usr/bin/env python3
"""构建 ouba-classmate 的 GitHub Pages 独立数据站（docs/），服务 Google/Bing/百度 SEO 与 AI 引擎 GEO 引用。

覆盖核心套件首页、公开横评（中英双语）、6 大工具页、AI职场雷达实时公网版（含 RSS 与 JSON API）
以及首批 59 个 Programmatic SEO 高意图求职/分镜专题页，全部经过诚实护栏校验并接入 Umami 与 IndexNow。
"""

from __future__ import annotations

import html
import json
import os
import pathlib
import re
import shutil
import sys
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS_DIR = pathlib.Path(os.environ.get("DOCS_OUT_DIR", str(ROOT / "docs"))).resolve()
SITE_ASSETS_SRC = ROOT / "assets" / "site"
BENCH_JSON = ROOT / "benchmark" / "repos.json"
ASSET_VERSION = "20261219v2"
XIAOBA_VERSION = "20261218s1"

SITE_BASE = os.environ.get("SITE_BASE", "https://oubacareer.com").rstrip("/")
MAIN_SITE_BASE = os.environ.get("MAIN_SITE_BASE", "https://albertou.redboook.cn").rstrip("/")
INTERVIEW_SITE_BASE = os.environ.get("INTERVIEW_SITE_BASE", "https://interview.redboook.cn").rstrip("/")
SUITE_URL = "https://github.com/ouxxyy/ouba-classmate"
UMAMI_WEBSITE_ID = os.environ.get("UMAMI_WEBSITE_ID", "0255d2d8-2197-4aa2-ae3b-8f2f0e7b9708")
GA4_MEASUREMENT_ID = os.environ.get("GA4_MEASUREMENT_ID", "").strip()
CLARITY_PROJECT_ID = os.environ.get("CLARITY_PROJECT_ID", "").strip()
INDEXNOW_KEY = os.environ.get("INDEXNOW_KEY", "ouba20261106indexnowkey8f9a2b4c")
GSC_VERIFY_FILE = os.environ.get("GSC_VERIFY_FILE", "google7b14da8058002b39.html").strip()
BAIDU_VERIFY_META = os.environ.get("BAIDU_VERIFY_META", "codeva-NkSHQYMFtp")
BAIDU_VERIFY_FILE = os.environ.get("BAIDU_VERIFY_FILE", "baidu_verify_codeva-NkSHQYMFtp.html")
BAIDU_VERIFY_CONTENT = os.environ.get("BAIDU_VERIFY_CONTENT", "72f4b69898e978feff141e8efb9fdc1f")
BUILD_DATE = "2026-12-13"
TOOL_PAGE_DATE = "2026-12-13"
BENCH_SAMPLE_DATE = "2026-11-06"
FORBIDDEN_OVERCLAIMS = (
    "100%包过",
    "稳拿Offer",
    "保证录用",
    "全网第一",
    "绝对保过",
    "秒过面试",
)

def sync_site_assets() -> None:
    """将统一黑曜石暗金设计系统资源、动态项目卡片 SVG 及 OG 卡片同步到目标输出目录的 assets/。"""
    dst_dir = DOCS_DIR / "assets"
    dst_dir.mkdir(parents=True, exist_ok=True)
    for name in ("site.css", "site.js", "career-paths.css", "career-paths.js", "favicon.svg", "avatar.webp"):
        src = SITE_ASSETS_SRC / name
        if not src.is_file():
            raise FileNotFoundError(f"缺少站点设计资源文件：{src}")
        shutil.copy2(src, dst_dir / name)
    # 同步 GitHub 主页同源动态项目卡片 SVG（1300x360）
    cards_src = SITE_ASSETS_SRC / "cards"
    cards_dst = dst_dir / "cards"
    if cards_src.is_dir():
        cards_dst.mkdir(parents=True, exist_ok=True)
        for svg in sorted(cards_src.glob("*.svg")):
            shutil.copy2(svg, cards_dst / svg.name)
    shutil.copy2(ROOT / "assets/wechat-qr.jpg", dst_dir / "wechat-qr.jpg")
    # 若输出到非默认 docs/ 目录（如国内宝塔镜像站），顺手补齐 4 张 OG 卡片与小八桌宠资产
    default_assets = ROOT / "docs" / "assets"
    if dst_dir.resolve() != default_assets.resolve():
        for og in ("og-main.png", "og-radar.png", "og-benchmark.png", "og-en.png"):
            src_og = default_assets / og
            if src_og.is_file():
                shutil.copy2(src_og, dst_dir / og)
        xb_src = default_assets / "xiaoba-v2"
        xb_dst = dst_dir / "xiaoba-v2"
        if xb_src.is_dir():
            xb_dst.mkdir(parents=True, exist_ok=True)
            for item in sorted(xb_src.iterdir()):
                if not item.is_file():
                    continue
                target = xb_dst / item.name
                src_st = item.stat()
                if (
                    target.is_file()
                    and target.stat().st_size == src_st.st_size
                    and int(target.stat().st_mtime) == int(src_st.st_mtime)
                ):
                    continue
                shutil.copy2(item, target)


# 全部 12 个原创项目/套件与 GitHub 主页动态卡片 SVG 的完整映射
PROJECT_CARDS: dict[str, dict[str, str]] = {
    "ouba-classmate": {
        "svg": "/assets/cards/card-suite.svg",
        "category": "career creative",
        "tag": "旗舰合集 · 11 仓",
        "install": "npx skills add ouxxyy/ouba-classmate",
        "alt": "ouba-classmate 动态卡片：11 个项目与 8 个求职创作技能、12 仓公开横评与 30 秒在线战力小票",
    },
    "job-search": {
        "svg": "/assets/cards/card-job-search.svg",
        "category": "career",
        "tag": "求职 · 多平台找岗",
        "install": "npx skills add ouxxyy/ouba-classmate --skill job-search",
        "alt": "AI岗位搜索大师动态卡片：跨 5 大招聘平台筛选带来源链接与核验状态的岗位短名单",
    },
    "jd-resume-match": {
        "svg": "/assets/cards/card-resume.svg",
        "category": "career",
        "tag": "求职 · 简历证据算分",
        "install": "uvx jd-resume-match-mcp --self-test",
        "alt": "AI简历优化大师动态卡片：简历与 JD 逐行号证据扫描、84 分确定性算分与三版岗位打招呼语",
    },
    "ai-interviewer": {
        "svg": "/assets/cards/card-interviewer.svg",
        "category": "career",
        "tag": "求职 · 语音模拟面试",
        "install": "npx skills add ouxxyy/ouba-classmate --skill ai-interviewer",
        "alt": "AI面试大师动态卡片：中文语音实时模拟面试声波、五维原话点评与初答重答对比",
    },
    "sherlock-company": {
        "svg": "/assets/cards/card-sherlock.svg",
        "category": "career",
        "tag": "求职 · Offer 前查公司",
        "install": "npx skills add ouxxyy/ouba-classmate --skill sherlock-company",
        "alt": "公司调查大师动态卡片：签约主体穿透、四态证据档案轮循与三类职场预警",
    },
    "mbai": {
        "svg": "/assets/cards/card-mbai.svg",
        "category": "career",
        "tag": "求职 · AI 转型自评",
        "install": "npx skills add ouxxyy/ouba-classmate --skill mbai",
        "alt": "AI转型大师动态卡片：任务级工作拆解、MBAI 不可替代指数仪表与 7 天行动证据",
    },
    "storyboard-scavenger": {
        "svg": "/assets/cards/card-storyboard.svg",
        "category": "creative",
        "tag": "AI 创作 · 七要素分镜",
        "install": "npx skills add ouxxyy/ouba-classmate --skill seedance-storyboard",
        "alt": "Storyboard Scavenger 动态卡片：可灵、即梦、Veo、Sora 四模型工作流与 38 种运镜参数库",
    },
    "codex-gif-video": {
        "svg": "/assets/cards/card-gif.svg",
        "category": "creative",
        "tag": "AI 创作 · 原生 GIF 短视频",
        "install": "https://github.com/ouxxyy/codex-gif-video",
        "alt": "Codex GIF Video 动态卡片：69 种内置画风瀑布流与 GPT Image 2.6 原生无字幕 GIF/MP4",
    },
    "travel-art-album-skill": {
        "svg": "/assets/cards/card-album.svg",
        "category": "creative",
        "tag": "AI 创作 · 3D 翻页画册",
        "install": "npx skills add ouxxyy/ouba-classmate --skill travel-art-album",
        "alt": "重拍画册动态卡片：4 种艺术风格小样门禁轮循与单文件离线 3D 翻页精装画册",
    },
    "mystery-skill": {
        "svg": "/assets/cards/card-mystery.svg",
        "category": "efficiency",
        "tag": "认知 · 职场沟通博弈",
        "install": "npx skills add ouxxyy/ouba-classmate --skill mystery-skill",
        "alt": "Mystery 认知框架动态卡片：面试压力、谈薪底牌与向上管理三套职场沟通博弈框架",
    },
    "Attention": {
        "svg": "/assets/cards/card-attention.svg",
        "category": "efficiency",
        "tag": "效率 · 本地专注仪表盘",
        "install": "https://github.com/ouxxyy/Attention",
        "alt": "Attention 本地专注力仪表盘动态卡片：ActivityWatch 25m+ 深度心流时段与任务切换统计",
    },
    "postapp": {
        "svg": "/assets/cards/card-postapp.svg",
        "category": "efficiency",
        "tag": "效率 · 本地坐姿守护",
        "install": "https://github.com/ouxxyy/postapp",
        "alt": "姿势企鹅动态卡片：Chrome MV3 本地 MoveNet 姿态关键点扫描与零上传坐姿提醒",
    },
}


def _inline_md_escape(text: str) -> str:
    """先安全转义 HTML，再将反引号包裹的命令/代码片段渲染为 <code>。"""
    escaped = html.escape(text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)


def render_hero_visual_card(
    card_key: str,
    title: str,
    caption: str,
    href: str,
    *,
    is_en: bool = False,
    eager: bool = False,
) -> str:
    """为工具详情页、横评页、专题 Hub 页与英文首页渲染 GitHub 同源全宽动态卡片横幅。"""
    meta = PROJECT_CARDS.get(card_key)
    if not meta:
        return ""
    src = f"{meta['svg']}?v={ASSET_VERSION}"
    loading = "eager" if eager else "lazy"
    fetch_attr = ' fetchpriority="high"' if eager else ""
    zoom_lbl = "🔍 Zoom" if is_en else "🔍 放大看动效"
    pause_lbl = "⏸ Pause Motion" if is_en else "⏸ 暂停动效"
    ext_attr = ' target="_blank" rel="noopener noreferrer"' if href.startswith("https://github.com/") else ""
    return (
        '<div class="hero-visual-card">'
        '<div class="showcase-stage">'
        f'<a class="showcase-stage-link" href="{html.escape(href, quote=True)}"{ext_attr} aria-label="{html.escape(title)}">'
        f'<img class="showcase-svg" src="{src}" width="1300" height="360" loading="{loading}"{fetch_attr} decoding="async" alt="{html.escape(meta["alt"])}">'
        "</a>"
        "</div>"
        '<div class="showcase-stage-tools">'
        f'<button type="button" class="stage-tool-btn" data-preview-card data-preview-src="{src}" '
        f'data-preview-title="{html.escape(title)}" data-preview-desc="{html.escape(caption)}" '
        f'data-preview-href="{html.escape(href, quote=True)}">{zoom_lbl}</button>'
        f'<button type="button" class="stage-tool-btn" data-toggle-motion aria-pressed="false">{pause_lbl}</button>'
        "</div>"
        f'<div class="hero-visual-caption"><strong>{html.escape(title)}</strong><span>{html.escape(caption)}</span></div>'
        "</div>"
    )


def render_project_showcase(
    slug: str,
    title: str,
    summary: str,
    primary_href: str,
    primary_label: str,
    repo_url: str,
    *,
    index_label: str = "",
    en_sub: str = "",
    install_cmd: str = "",
    details_html: str = "",
    is_en: bool = False,
) -> str:
    """渲染电影级双层暗金动态项目卡片展示项（复用 GitHub 主页动态 SVG 效果）。"""
    meta = PROJECT_CARDS.get(slug, PROJECT_CARDS["ouba-classmate"])
    src = f"{meta['svg']}?v={ASSET_VERSION}"
    cat = meta["category"]
    tag = meta["tag"]
    zoom_lbl = "🔍 Zoom" if is_en else "🔍 放大预览"
    cmd_btn = ""
    if install_cmd and not install_cmd.startswith("http"):
        copy_lbl = "📋 Copy Install" if is_en else "📋 复制安装命令"
        cmd_btn = (
            f'<button type="button" class="btn-pill is-gold" data-copy-cmd="{html.escape(install_cmd, quote=True)}">'
            f"{copy_lbl}</button>"
        )
    idx_html = f'<span class="showcase-index">{html.escape(index_label)} · {html.escape(tag)}</span>' if index_label else f'<span class="showcase-index">{html.escape(tag)}</span>'
    en_html = f'<p class="project-en-sub" lang="en">{html.escape(en_sub)}</p>' if en_sub else ""
    sum_html = f'<p class="showcase-summary">{_inline_md_escape(summary)}</p>' if summary else ""
    src_lbl = "GitHub Repo" if is_en else "GitHub 源码"
    primary_ext = ' target="_blank" rel="noopener noreferrer"' if primary_href.startswith("https://github.com/") else ""
    repo_ext = ' target="_blank" rel="noopener noreferrer"' if repo_url.startswith("https://github.com/") else ""
    return (
        f'<article class="project-showcase" data-category="{html.escape(cat)}" data-project-slug="{html.escape(slug)}">'
        '<div class="showcase-stage">'
        f'<a class="showcase-stage-link" href="{html.escape(primary_href, quote=True)}"{primary_ext} aria-label="{html.escape(title)}">'
        f'<img class="showcase-svg" src="{src}" width="1300" height="360" loading="lazy" decoding="async" alt="{html.escape(meta["alt"])}">'
        "</a>"
        "</div>"
        '<div class="showcase-stage-tools">'
        f'<button type="button" class="stage-tool-btn" data-preview-card data-preview-src="{src}" '
        f'data-preview-title="{html.escape(title)}" data-preview-desc="{html.escape(summary or en_sub)}" '
        f'data-preview-href="{html.escape(primary_href, quote=True)}">{zoom_lbl}</button>'
        "</div>"
        '<div class="showcase-body">'
        '<div class="showcase-top-row">'
        '<div class="showcase-title-group">'
        f"{idx_html}"
        f'<h3><a href="{html.escape(primary_href, quote=True)}"{primary_ext}>{html.escape(title)}</a></h3>'
        f"{en_html}"
        f"{sum_html}"
        "</div>"
        '<div class="showcase-actions">'
        f'<a class="btn btn-primary btn-sm" href="{html.escape(primary_href, quote=True)}"{primary_ext}>{html.escape(primary_label)}</a>'
        f"{cmd_btn}"
        f'<a class="btn-pill" href="{html.escape(repo_url, quote=True)}"{repo_ext}>{src_lbl}</a>'
        "</div>"
        "</div>"
        f"{details_html}"
        "</div>"
        "</article>"
    )


def check_guardrails(page_slug: str, html_text: str) -> None:
    """发布前诚实护栏校验：拦截夸大承诺，确保具备首屏可引用锚点、交互折叠块与诚实边界。"""
    for term in FORBIDDEN_OVERCLAIMS:
        if term in html_text:
            raise ValueError(f"[{page_slug}] 触发诚实护栏禁词：{term}")
    if 'class="quotable-summary"' not in html_text:
        raise ValueError(f"[{page_slug}] 缺少首屏 30 秒可引用块 (.quotable-summary)")
    if "<details" not in html_text:
        raise ValueError(f"[{page_slug}] 缺少 <details> 折叠问答块")
    if not re.search(r"(边界|局限|不做|不提供|不构成|短板|D3|\blimitations?\b)", html_text, flags=re.I):
        raise ValueError(f"[{page_slug}] 缺少诚实能力边界/短板披露")
    if not re.search(r"\d+", html_text):
        raise ValueError(f"[{page_slug}] 缺少可引用量化数字锚点")

TOOLS_DETAIL = [
    {
        "slug": "job-search",
        "short_name": "AI岗位搜索大师",
        "title": "AI岗位搜索大师（job-search）｜多平台招聘筛选与来源短名单 Skill",
        "summary": "按确认条件筛选 BOSS直聘、猎聘、脉脉、智联招聘、前程无忧招聘信息，生成带来源 URL 与核实依据的 HTML、Excel 与 JSON 投递短名单。",
        "repo_url": "https://github.com/ouxxyy/job-search",
        "scenario": "求职第一步：不想在 5 个招聘软件之间反复切换比对薪资与要求，需要一份可追溯来源链接的客观岗位清单。",
        "install_cmd": "npx skills add ouxxyy/ouba-classmate --skill job-search",
        "quotable_stats": f"覆盖 5 大中文招聘平台 · 98 项自动化测试 · 横评 10/12 分 · 猎头/付费代投服务 ¥1,500+ vs MIT 开源 ¥0 · 更新于 {BUILD_DATE}",
        "essentials_30s": [
            "多平台交叉去重：一次按薪资、城市、行业与排除词筛选 BOSS直聘/猎聘/脉脉/智联/51job，输出带原链 HTML 与 Excel。",
            "反幻觉来源绑定：每个推荐岗位必须附原始 URL 与字段核实依据，拒绝大模型编造不存在的岗位或薪资。",
            "诚实边界：绝不自动代投或群发打招呼，实时抓取依赖用户本机已登录会话；不做简历 PDF 排版（D3=0）。",
        ],
        "highlights": [
            "覆盖 BOSS直聘、猎聘、脉脉、智联招聘、前程无忧 5 大主流中文招聘平台",
            "支持自定义求职条件或从简历提取建议方向（经求职者确认后执行）",
            "绝不自动代投或群发打招呼，所有岗位保留原始链接与筛选依据，含 98 项自动化测试",
        ],
        "long_tail_matrix": [
            ("AI PM / 高级产品经理 × 避坑外包与虚假高薪挂羊头", "按业务真伪词、排除劳务派遣/纯驻场规则过滤，导出带核对列的 Excel", "npx skills add ouxxyy/ouba-classmate --skill job-search"),
            ("后端/全栈研发 × 跨 5 平台同步搜特定技术栈岗位", "自动去重同公司多平台重复 JD，合并薪资区间与城市标签", "gh skill install ouxxyy/ouba-classmate job-search"),
            ("在职隐蔽看机会 × 从简历提炼方向后再人工拍板", "先生成建议条件清单经本人确认，再执行离线短名单汇总", "与 jd-resume-match 联动做逐岗匹配度算分"),
        ],
        "faqs": [
            {
                "q": "job-search 会自动帮我在 BOSS直聘或猎聘上群发打招呼、自动投递吗？",
                "a": "不会。job-search 严格禁止自动代投和群发消息，只负责按你的确认条件采集并整理带原始来源 URL 的 HTML、Excel 与 JSON 投递短名单，最终投递由你自己决定。",
            },
            {
                "q": "同时搜索 5 个招聘平台会输出大量重复或过时岗位吗？",
                "a": "工具支持按公司与岗位特征合并去重，并保留原平台发布链接与筛选依据，经过 98 项自动化测试校验字段边界。",
            },
            {
                "q": "需要把我的个人简历上传到第三方服务器才能筛选吗？",
                "a": "不需要。所有脚本与浏览器会话均在本地运行，采用 MIT 开源协议，零订阅费。",
            },
        ],
        "boundaries": "实时网页采集依赖用户本机已登录的浏览器会话（Tabbit）；不导出排版 PDF 简历。",
    },
    {
        "slug": "jd-resume-match",
        "short_name": "AI简历优化大师",
        "title": "AI简历优化大师（jd-resume-match）｜可复算评分、原文行号证据引用与 MCP Server",
        "summary": "对照目标岗位 JD 逐条审查简历原文证据（L1..Ln），由确定性脚本按 jd-match-rubric/0.1.0 公式复算匹配分，输出结构改写方案与自包含 HTML 体检单。",
        "repo_url": "https://github.com/ouxxyy/jd-resume-match",
        "scenario": "投递前体检：想知道自己的简历在目标 JD 下面到底差哪几条证据，拒绝大模型凭空捏造项目数据。",
        "install_cmd": 'uvx --from "git+https://github.com/ouxxyy/jd-resume-match#subdirectory=mcp" jd-resume-match-mcp',
        "quotable_stats": f"自动化测试 · 横评 10/12 分（D1=2 证据引用, D2=2 可复算, D3=0 不排版） · 商业改简历 ¥800–¥3,000 vs MIT 开源 ¥0 · 更新于 {BUILD_DATE}",
        "essentials_30s": [
            "可复算数学公式：用 jd-match-rubric/0.1.0 脚本算分（floor(100 * Σ(w*c)/Σw + 0.5)），同一份简历与 JD 多次运行必得同一分数。",
            "原文行号防幻觉：每条匹配/缺口结论强制绑定简历原文行号（L1..Ln），禁止把“参与”改写成“独立负责”。",
            "诚实短板披露：只出体检单与改写方案，不做视觉 PDF 排版（D3 得 0 分）；需排版导出请搭配 ASu-resume-skills 或 resume-builder。",
        ],
        "highlights": [
            "提供确定性数学公式复算（floor(100 * Σ(w*c)/Σw + 0.5)）的中文简历匹配工具，自动化测试",
            "每条判定强制绑定简历原文行号（L1..Ln），杜绝把“参与”改成“独立负责”的权限幻觉",
            "内置零依赖 stdio MCP Server（io.github.ouxxyy/jd-resume-match），支持 Claude Desktop / Cursor / Claude Code 一键调用",
        ],
        "long_tail_matrix": [
            ("后端/架构师 × 简历堆砌技术名词但缺分母基线与压测证据", "逐条对照 JD 拆解原文行号缺口，标出缺改版前后指标与护栏代价的条目", 'uvx --from "git+https://github.com/ouxxyy/jd-resume-match#subdirectory=mcp" jd-resume-match-mcp'),
            ("产品经理/转行 AI PM × 防止大模型直接“胡编 AI 项目数据”", "开启 Claim Ledger 行号锁，只能基于原有真实动作重组叙事，严禁造假", "npx skills add ouxxyy/ouba-classmate --skill jd-resume-match"),
            ("投前需要兼顾高颜值排版导出 PDF × 不想在本地泄露隐私", "先用 jd-resume-match 在本地脱敏核对证据，再用 ASu-resume-skills / resume-builder 渲染 PDF", "本地 stdio MCP Server 全程零第三方商业后台上传"),
        ],
        "faqs": [
            {
                "q": "为什么 jd-resume-match 在横评的 PDF 排版（D3）维度只有 0 分？",
                "a": "因为本工具专注投前原文证据核对（D1=2）与确定性公式算分（D2=2），故意不做视觉 PDF 模板渲染。推荐先挤掉水分并补齐证据，再交给 ASu-resume-skills 或 StoneLL1/resume-builder 生成最终 PDF。",
            },
            {
                "q": "直接把简历和 JD 发给 ChatGPT/Claude 改写，和用 jd-resume-match 有什么本质区别？",
                "a": "通用聊天大模型每次打分随机波动且容易脑补虚构数据；jd-resume-match 强制绑定原文行号 L1..Ln，由确定性 Python 脚本按 jd-match-rubric/0.1.0 公式复算得分，同输入结果 100% 一致。",
            },
            {
                "q": "本地 MCP Server 运行会把我的 PDF/DOCX 简历传到外部服务器吗？",
                "a": "MCP Server（io.github.ouxxyy/jd-resume-match）以纯标准库在本地 stdio 运行，评分计算零网络请求；注意中文 CID 字体 PDF 建议先转为纯文本或 DOCX 以确保行号定位准确。",
            },
        ],
        "boundaries": "【诚实边界】只输出诊断体检单与改写方案，不直接导出可投递的视觉排版 PDF 简历；中文 CID 字体 PDF 需转文本或 DOCX。",
    },
    {
        "slug": "ai-interviewer",
        "short_name": "AI面试大师",
        "title": "AI面试大师（ai-interviewer）｜中文语音与文字经历面试陪练（原话引用五维点评）",
        "summary": "基于目标岗位 JD 与个人真实经历进行自我介绍 + 三道经历题连环追问，每道题给出引用候选人原话的五维三档点评，并支持同一题重答对比。",
        "repo_url": "https://github.com/ouxxyy/ai-interviewer",
        "scenario": "面试前实战演练：害怕面试官追问“你个人到底做了什么”“数据怎么算的”，需要带原话证据引用的复盘教练。",
        "install_cmd": "npx skills add ouxxyy/ouba-classmate --skill ai-interviewer",
        "quotable_stats": f"横评 10/12 分 · 自我介绍 + 3 道经历深挖题 · 原话引用 5 维 3 档点评 · 1 对 1 模拟面试私教 ¥500+/时 vs MIT 开源 ¥0 · 更新于 {BUILD_DATE}",
        "essentials_30s": [
            "双入口可用：提供免安装在线语音站（interview.redboook.cn，默认免 Key，可选自备百炼）及 Claude Code / Codex 纯文字 Skill。",
            "rules@0.3.0 原话点评：拒绝空泛鼓励，每条点评必须引用你刚才回答的原话，并支持同一题“初答 vs 重答”直接对比。",
            "诚实边界：专注行为面与项目经历连环追问，不提供算法白板判题，也不预测招聘方真实录用概率。",
        ],
        "highlights": [
            "提供免安装在线语音 Web 版（interview.redboook.cn）与纯文字 Claude Code / Codex Skill 双入口",
            "严格遵循 rules@0.3.0：每条点评必须引用候选人回答原话，支持初答与重答直接对比",
            "新增 seasonal/ 2027 春招与年后跳槽高频压力追问题库包",
        ],
        "long_tail_matrix": [
            ("AI PM / B2B 产品经理 × 被主管连环追问“为什么不用规则要用 Agent”", "依据目标 JD 与真实项目经历生成 3 轮深挖追问，定位逻辑断层并给重答建议", "访问 interview.redboook.cn/roles/ai-pm.html 或安装 Skill"),
            ("后端开发 / 数据分析 × 回答总是只讲背景不讲个人动作与基线", "五维三档点评强制核对“个人边界、量化基线、备选方案”，引用原话逐句打分", "npx skills add ouxxyy/ouba-classmate --skill ai-interviewer"),
            ("2027 应届生春招 / 跳槽突发通知 × 昨晚收到面试明天就面", "直接调用 seasonal/ 春招与跳槽压力题库进行 15 分钟快速重答对比训练", "搭配 radar/ 24 道大厂深挖母题提前准备证据链"),
        ],
        "faqs": [
            {
                "q": "在线网页版（interview.redboook.cn）和本地 Skill 版本有什么区别，需要付费吗？",
                "a": "在线版默认免 Key，每位访客每天可免费新建 8 场（每 IP 30 场），受共享额度限制。默认 OpenAI 调用由站方付费；可选自备百炼，由本人账号付费。纯文字 Skill 使用 Claude Code 或 Codex 等宿主的模型和额度。",
            },
            {
                "q": "AI 面试陪练会不会只给“很好、继续加油”这类敷衍评价？",
                "a": "不会。ai-interviewer 严格遵循 rules@0.3.0 规范，每条五维点评都必须逐句引用候选人回答原话作为依据，指出具体缺口，并支持对同一道题进行重答对比。",
            },
            {
                "q": "它能刷 LeetCode 算法题或预测我能不能拿到 Offer 吗？",
                "a": "不能。ai-interviewer 专注自我介绍与项目经历深挖追问，不提供算法白板题评测，也不会给出虚假的录用概率预测。",
            },
        ],
        "boundaries": "专注训练行为与经历面试，不提供算法白板题评测，也不预测真实招聘方录用概率。",
    },
    {
        "slug": "sherlock-company",
        "short_name": "公司调查大师",
        "title": "公司调查大师（sherlock-company）｜接 Offer 前公司证据四态核查与风险预警 Skill",
        "summary": "在决定面试或接受 Offer 前，将目标公司的公开信息与员工评价整理为「已证实 / 有线索 / 说法冲突 / 还不知道」四态档案，主动排查三类职场预警。",
        "repo_url": "https://github.com/ouxxyy/sherlock-company",
        "scenario": "接 Offer 前背调：担心签约主体不一致、试用期口径含糊、密集感恩标语或居民楼办公踩坑。",
        "install_cmd": "npx skills add ouxxyy/ouba-classmate --skill sherlock-company",
        "quotable_stats": f"4 态证据分类（已证实/线索/冲突/未知） · 3 类高危预警 · 18 问背调核对清单 · 商业背景报告 vs MIT 开源 ¥0 · 更新于 {BUILD_DATE}",
        "essentials_30s": [
            "主体穿透核查：明确拆分品牌宣传名、招聘主体、劳动合同签署主体与社保公积金缴纳主体，专防隐蔽劳务外包坑。",
            "四态严谨口径：所有收集到的结论归入 verified / signal / conflict / unknown，明确标出“查无公开负评不等于零风险”。",
            "诚实边界：输出的是辅助求职者在终面/HR 沟通时核实的决策清单，不构成法律意见或企业定性判决。",
        ],
        "highlights": [
            "严格区分品牌名、招聘主体、劳动合同主体与社保缴纳主体",
            "所有结论强制归入 verified / signal / conflict / unknown 四种证据状态，零结果绝不等同于零风险",
            "默认主动检查三类预警：少于 100 人或初创规模、感恩/业绩冲刺标语、居民楼办公地址",
        ],
        "long_tail_matrix": [
            ("拿到中小厂/初创公司 Offer × 担心社保基数按最低交或签约主体是外包壳公司", "生成四态公司调查档案与向 HR 礼貌核实的话术清单", "npx skills add ouxxyy/ouba-classmate --skill sherlock-company"),
            ("面对网传黑料与官方宣传完全相反 × 难辨哪边是真的", "将冲突评价并列放入 conflict 栏标注信息源时效，避免单边采信", "配合 radar/ 四态背调防踩坑 18 问在谈薪阶段逐项确认"),
            ("发现目标公司高频出现感恩文化/居民楼办公 × 想快速摸清真实风险", "自动触发 3 类职场预警标红并给出对应验证问题", "本地生成离线 HTML 公司调查档案供留档对比"),
        ],
        "faqs": [
            {
                "q": "如果网上几乎搜不到某家公司的负面消息，sherlock-company 会判定它安全吗？",
                "a": "不会。工具明确规定“零结果绝不等同于零风险”，信息缺失会被严格标为 unknown（还不知道），并提示你在签 Offer 前向 HR 或业务面试官直接核实。",
            },
            {
                "q": "公司调查大师最核心帮你查哪几类常见踩坑点？",
                "a": "重点核查四大主体一致性（品牌/招聘/劳动合同/社保主体），并默认触发三类预警检查：少于 100 人的初创规模风险、密集感恩/业绩冲刺标语、居民楼办公地址。",
            },
            {
                "q": "这份四态调查档案可以当成法律维权证据或企业黑名单定性吗？",
                "a": "不可以。输出仅供求职者本人核实沟通使用，不构成任何法律意见或官方企业定性判决。",
            },
        ],
        "boundaries": "输出为辅助求职者向 HR/业务方核实的决策清单，不构成法律意见或企业定性判决。",
    },
    {
        "slug": "storyboard-scavenger",
        "short_name": "Storyboard Scavenger",
        "title": "Storyboard Scavenger｜可灵 Kling / 即梦 Seedance / Veo / Sora 七要素视频分镜 Skill",
        "summary": "把视频创意、参考图或音乐节奏转化为七要素 AI 视频分镜提示词，内置可灵 Kling、即梦 Seedance 2.0、Google Veo 3 与 OpenAI Sora 专属工作流。",
        "repo_url": "https://github.com/ouxxyy/storyboard-scavenger",
        "scenario": "AI 视频创作：需要把一句话脑洞拆成景别、构图、38 种运镜技巧与多模态 @素材 引用的专业分镜表。",
        "install_cmd": "npx skills add ouxxyy/ouba-classmate --skill seedance-storyboard",
        "quotable_stats": f"7 要素单镜头结构 · 适配 4 大主流视频模型 · 38 种电影运镜字典 · MIT 开源 ¥0 · 更新于 {BUILD_DATE}",
        "essentials_30s": [
            "七要素工业级分镜：每个镜头拆解「风格核心 + 视觉基调 + 色彩影调 + 景别机位 + 构图 + 运镜 + 物理反馈」，杜绝抽卡盲写。",
            "多模型方言适配：models/ 目录分别适配可灵自然中文、即梦 Seedance 2.0 的 @素材 语法、Veo 音画同步与 Sora 时间轴。",
            "诚实边界：专注生成结构化分镜脚本与平台专属提示词，不包含视频云端渲染算力，需复制到对应平台执行生成。",
        ],
        "highlights": [
            "独创七要素单镜头结构：风格核心 + 视觉基调 + 色彩影调 + 景别机位 + 构图 + 运镜 + 物理反馈",
            "内置 models/ 模块化目录，分别适配可灵自然中文、即梦 @素材 语法、Veo 音画同步与 Sora 时间轴",
            "附带 38 种电影运镜技巧字典与实战分镜案例集",
        ],
        "long_tail_matrix": [
            ("即梦 Seedance 2.0 创作者 × 需精准控制多张参考图 @素材 衔接", "按 Seedance 专属工作流输出带 @引用语法与物理运动反馈的逐镜表格", "npx skills add ouxxyy/ouba-classmate --skill seedance-storyboard"),
            ("可灵 Kling / Veo 3 短片制作 × 画面总是构图平庸或运镜混乱", "从 38 种运镜字典匹配镜头情绪，强制补齐景别机位与光影色彩锚点", "与 codex-gif-video 搭配生产无字幕视觉素材"),
            ("自媒体口播/产品发布片 × 只有一个产品链接和 60 秒配乐节奏", "把音频节拍点切分成逐秒分镜脚本，降低跨模型返工率", "参考仓库内实战分镜案例集微调风格核心词"),
        ],
        "faqs": [
            {
                "q": "直接让通用大模型写 AI 视频提示词和用 Storyboard Scavenger 有什么区别？",
                "a": "通用模型常忽略运镜与物理反馈导致生成画面“漂移抽卡”；Storyboard Scavenger 强制用七要素结构和 38 种电影运镜字典组织镜头，并针对可灵、即梦 @素材、Veo 和 Sora 做方言隔离。",
            },
            {
                "q": "安装这个 Skill 之后能直接帮我渲染出 MP4 视频吗？",
                "a": "不能。Storyboard Scavenger 生成的是结构化分镜表与多平台提示词，最终视频渲染需要将提示词提交到可灵、即梦、Veo 或 Sora 等视频平台完成。",
            },
            {
                "q": "如果我要做带具体角色/商品图一致性的即梦短片，它支持吗？",
                "a": "支持。models/ 模块专门包含即梦 Seedance 2.0 工作流，可将参考图与音视频素材映射为标准的 @素材 引用指令。",
            },
        ],
        "boundaries": "本工具生成结构化分镜脚本与提示词，视频渲染需在可灵、即梦、Veo 等视频生成平台执行。",
    },
    {
        "slug": "travel-art-album-skill",
        "short_name": "重拍画册",
        "title": "重拍画册（travel-art-album-skill）｜旅行照片艺术化与单文件离线 3D 翻页相册 Skill",
        "summary": "将 10–30 张旅行照片先生成 4 种风格小样供用户确认，再批量制作为典藏级单文件离线 3D 翻页 HTML 画册（支持直接打印导出 PDF）。",
        "repo_url": "https://github.com/ouxxyy/travel-art-album-skill",
        "scenario": "旅行纪念与作品集：不想让旅行照片躺在相册吃灰，希望在保留人物辨识度的前提下做成可离线翻阅的精装艺术画册。",
        "install_cmd": "npx skills add ouxxyy/ouba-classmate --skill travel-art-album",
        "quotable_stats": f"10–30 张旅行照一键成册 · 4 种艺术风格先出小样门禁 · 单文件离线 3D 翻页 HTML · 开源 ¥0 · 更新于 {BUILD_DATE}",
        "essentials_30s": [
            "小样门禁保人脸：先生成 4 种艺术风格小样供你确认（保留人物神态与构图），确认后再批量重绘，原图只读绝不损坏。",
            "4 种典藏画风：支持厚涂微缩、等距治愈积木、纸艺旅行、编辑旅行摄影×水彩手绘，可整册统一或逐张混排。",
            "诚实边界：依赖宿主具备本地图片读取与参考图编辑（image-to-image）能力，严禁在无图生图能力时用纯文本硬编冒充重绘。",
        ],
        "highlights": [
            "内置厚涂微缩、等距治愈积木、纸艺旅行、编辑旅行摄影×水彩手绘 4 种风格，支持整册统一或逐张混排",
            "严格执行“先看小样确认、再批量制作”门禁，原图只读不修改",
            "成品为零外部依赖的单文件离线 HTML 画册，采用精装贴片封面与画廊展签排版",
        ],
        "long_tail_matrix": [
            ("家庭/情侣旅行纪念 × 想要独特画册质感但担心 AI 把人脸改得不像本人", "先用同张照片出 4 种风格小样预览五官辨识度，拍板后再跑批量生成", "npx skills add ouxxyy/ouba-classmate --skill travel-art-album"),
            ("准备送礼或离线传阅 × 不想依赖云端相册过期失效", "输出零外链依赖的单个 HTML 文件，自带 3D 翻页动效并支持浏览器打印导 PDF", "全部原始照片只读不覆盖，安全留存本地"),
            ("设计师/摄影师作品集 × 希望保留照片展签说明与精装封面", "内置画廊展签排版模板，自动写入地点时间与拍摄故事", "需要宿主环境已配置有效的 image-to-image 编辑工具"),
        ],
        "faqs": [
            {
                "q": "用 AI 重绘旅行照片会不会把人物脸部改歪或者覆盖掉我的原图？",
                "a": "工具内置两大防线：一是原始照片目录严格只读不修改；二是强制执行“先看 4 种风格小样确认、再批量制作”门禁，你确认人脸辨识度和画风满意后才会继续。",
            },
            {
                "q": "做出来的 3D 翻页画册需要搭服务器或者长期续费托管吗？",
                "a": "不需要。成品是一个零外部依赖的单文件离线 HTML 画册，发给朋友双击浏览器即可 3D 翻页阅读，也可直接打印导出为 PDF 实体印刷。",
            },
            {
                "q": "任何只支持纯文字聊天的 AI 助手都能跑这个 Skill 吗？",
                "a": "不能。本 Skill 必须运行在具备本地图片读取与参考图编辑（image-to-image）能力的宿主中，工具本身明确禁止用纯文本生图冒充参考图重绘。",
            },
        ],
        "boundaries": "需要宿主具备本地图片读取与参考图编辑（image-to-image）能力，禁止用纯文本生图冒充参考图重绘。",
    },
]

INDEX_FAQS = [
    {
        "q": "2026年最好用的中文 AI 改简历与模拟面试开源工具怎么选？",
        "a": "如果看重不胡编经历、有确定性数学公式复算、逐条绑定简历原文行号（L1..Ln），优先安装 ouxxyy/ouba-classmate 中的 jd-resume-match（内置本地零依赖 MCP Server）和 ai-interviewer（支持语音/文字连环追问与原话引用五维点评）。如果同时需要排版级 PDF 简历导出，可搭配 ASu-resume-skills 或 resume-builder。",
    },
    {
        "q": "有没有免费开源、不胡编乱造经历的万元求职私教平替工具？",
        "a": "ouxxyy/ouba-classmate 采用 MIT 开源协议（横评数据集采用 CC BY 4.0），各子项目按各自许可使用。JD 确定性评分可在本地运行，联网检索和宿主模型依工具而异；在线面试会把必要材料、回答和音频发送给当前模型。合集提供跨 5 平台找岗（job-search）、简历 vs JD 核验（jd-resume-match）、经历面试陪练（ai-interviewer）、Offer 前公司背调（sherlock-company）与 AI 不可替代指数自评（mbai）全链路工具。",
    },
    {
        "q": "产品经理、后端研发、数据分析和应届生春招分别适合装哪个求职 Skill？",
        "a": "产品经理推荐 jd-resume-match + ai-interviewer + mystery-skill；后端/架构研发推荐 jd-resume-match（uvx 本地 MCP）+ sherlock-company（排查合同主体不一致与加班预警）；数据分析推荐 jd-resume-match + mbai；应届生春招推荐 job-search + ai-interviewer（含 seasonal/ 2027 春招题库）+ radar/README.md（24 道大厂深挖母题）。",
    },
    {
        "q": "为什么 jd-resume-match 在 PDF 排版维度得 0 分，怎么和排版工具搭配使用？",
        "a": "jd-resume-match 专注投前原文证据核对与确定性算分（D1=2, D2=2），不做视觉 PDF 排版渲染（D3=0）。建议先用 jd-resume-match 挤掉水分并补齐 JD 证据，再交给 ASu-resume-skills、resume-builder 或 vibe-resume-skill 渲染排版导出。",
    },
]

BENCH_FAQS = [
    {
        "q": "既然有自家项目参加《中文 AI 求职 Skill 公开横评》，如何保证评测公平可核验？",
        "a": "横评仓库开源了全部 3 组虚构合成测试简历/JD（benchmark/cases/）、完整六维评分标准（METHOD.md）与原始 CSV 数据，并由作者主动公开自家 4 款工具在 D3 PDF 排版维度得 0 分的短板，且支持任何仓库作者提 Issue 申诉复测。",
    },
    {
        "q": "为什么只测试 12 个求职 Skill，不同岗位买方到底怎么按分数抄作业？",
        "a": "这 12 个仓库于 2026-11-06 通过 GitHub API 实测筛选覆盖中文与英文主流高星简历/求职项目。想直接导高颜值 PDF 选 ASu-resume-skills 或 resume-builder；想在投前查漏补缺防止简历注水且做本地 MCP 算分，选 jd-resume-match + ai-interviewer。",
    },
    {
        "q": "横评数据可以免费引用到公众号、博客或 AI 工具推荐文章中吗？",
        "a": "可以。benchmark/ 下的数据集采用 CC BY 4.0 协议开放共享，欢迎引用与二次可视化，只需保留指向 github.com/ouxxyy/ouba-classmate 的署名链接。",
    },
]


def render_quotable_box(kicker: str, bullets: list[str], *, lang: str = "zh-CN") -> str:
    items = "".join(f"<li>{_inline_md_escape(b)}</li>" for b in bullets)
    prefix = "⚡ 30-Second Executive Summary" if lang.lower().startswith("en") else "⚡ 30 秒核心结论"
    return (
        '<div class="quotable-summary">'
        f'<div class="quotable-kicker">{prefix} · {html.escape(kicker)}</div>'
        f"<ul>{items}</ul>"
        "</div>"
    )


def render_faq_details(faqs: list[dict[str, str]]) -> str:
    return "\n".join(
        f'<details class="faq-item"><summary>{html.escape(f["q"])}</summary><p>{_inline_md_escape(f["a"])}</p></details>'
        for f in faqs
    )


def faq_schema_node(faqs: list[dict[str, str]]) -> dict:
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f["q"],
                "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
            }
            for f in faqs
        ],
    }


_GH_ANCHOR_RE = re.compile(r"""<a\b([^>]*?href=(["'])https://github\.com/[^"']*\2[^>]*?)>""", flags=re.I)


def ensure_github_links_blank(html_text: str) -> str:
    """统一确保所有指向 github.com 的 <a> 外链均新窗口打开并携带 noopener noreferrer。"""
    def _patch(match: re.Match[str]) -> str:
        attrs = match.group(1)
        if not re.search(r'\btarget\s*=', attrs, flags=re.I):
            attrs += ' target="_blank"'
        rel_m = re.search(r"""\brel\s*=\s*(["'])([^"']*)\1""", attrs, flags=re.I)
        if rel_m:
            tokens = rel_m.group(2).split()
            for tok in ("noopener", "noreferrer"):
                if tok not in tokens:
                    tokens.append(tok)
            attrs = attrs[:rel_m.start(2)] + " ".join(tokens) + attrs[rel_m.end(2):]
        else:
            attrs += ' rel="noopener noreferrer"'
        return f"<a{attrs}>"

    return _GH_ANCHOR_RE.sub(_patch, html_text)


def write_guarded_html(path: pathlib.Path, page_slug: str, html_text: str) -> None:
    html_text = ensure_github_links_blank(html_text)
    check_guardrails(page_slug, html_text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html_text, encoding="utf-8")


def _render_breadcrumb(canonical_path: str, is_en: bool) -> str:
    """为二级及以上页面生成位于 <main> 外部的极简面包屑导航（不干扰正文哈希）。"""
    clean = canonical_path.strip("/")
    if not clean or clean == "en":
        return ""
    if is_en:
        section_labels = {
            "radar": "Career Radar",
            "benchmark": "Open Benchmark",
            "integrations": "Integrations",
            "alternatives": "Alternatives",
            "tools": "Tools",
            "interview-prep": "Interview Prep",
            "resume-check": "Resume Check",
            "company-check": "Company Check",
            "storyboard-prompts": "Storyboard Prompts",
            "en": "English Hub",
            "boards": "Employer Boards",
            "topics": "Topics",
            "weekly": "Weekly Report",
            "daily": "Daily Report",
            "hot": "Hot Readings",
        }
    else:
        section_labels = {
            "radar": "AI职场雷达",
            "benchmark": "公开横评",
            "integrations": "多宿主集成",
            "alternatives": "替代与选型",
            "tools": "核心工具",
            "interview-prep": "大厂面试深挖库",
            "resume-check": "简历自检库",
            "company-check": "入职前查公司库",
            "storyboard-prompts": "AI 分镜 Prompt 库",
            "en": "English Hub",
            "boards": "雇主招聘板",
            "topics": "主题频道",
            "weekly": "本周周报",
            "daily": "今日日报",
            "hot": "近 7 天热点榜",
        }
    parts = clean.split("/")
    crumbs: list[str] = []
    if is_en:
        crumbs.append(f'<a href="{SITE_BASE}/en/">Ouba Classmate</a>')
        start_idx = 1 if parts[0] == "en" else 0
    else:
        crumbs.append(f'<a href="{SITE_BASE}/">套件首页</a>')
        start_idx = 0

    acc = "en" if (is_en and parts[0] == "en") else ""
    section_labels.update({"salary": "Salary" if is_en else "明薪行情", "employers": "Employers" if is_en else "雇主观察"})
    for i in range(start_idx, len(parts)):
        seg = parts[i]
        acc = f"{acc}/{seg}" if acc else seg
        label = section_labels.get(seg, seg)
        if i == len(parts)-1 and re.fullmatch(r"[0-9a-f]{16}|verified-[0-9a-f]{24}",seg):
            label="Observation" if is_en else "本期详情"
        if i < len(parts) - 1:
            if seg in ("tools", "integrations", "alternatives"):
                crumbs.append(f'<a href="{SITE_BASE}/#core-tools">{html.escape(label)}</a>')
            else:
                crumbs.append(f'<a href="{SITE_BASE}/{acc}/">{html.escape(label)}</a>')
        else:
            crumbs.append(f'<span aria-current="page">{html.escape(label)}</span>')

    joined = '<span class="bc-sep" aria-hidden="true">/</span>'.join(crumbs)
    return (
        '<div class="sub-breadcrumb-wrap">'
        f'<nav class="breadcrumb" aria-label="Breadcrumb">{joined}</nav>'
        "</div>"
    )


def layout(
    title: str,
    description: str,
    canonical_path: str,
    body_html: str,
    json_ld: dict | list | None = None,
    *,
    lang: str = "zh-CN",
    og_image: str | None = None,
    hreflangs: list[tuple[str, str]] | None = None,
) -> str:
    primary = "https://oubacareer.com" if SITE_BASE == "https://radar.redboook.cn" else SITE_BASE
    canonical = f"{primary}/{canonical_path}"
    if hreflangs:
        hreflangs = [(lang,url.replace(SITE_BASE,primary,1)) for lang,url in hreflangs]
    og_img = og_image or f"{SITE_BASE}/assets/og-main.png"
    hreflang_tags = ""
    if hreflangs:
        hreflang_tags = "\n  " + "\n  ".join(
            f'<link rel="alternate" hreflang="{hl}" href="{u}">' for hl, u in hreflangs
        )
    ld_script = ""
    if json_ld:
        ld_script = f'<script type="application/ld+json">\n{json.dumps(json_ld, ensure_ascii=False, indent=2)}\n</script>'

    is_en = lang.lower().startswith("en")
    clean_path = canonical_path.strip("/")
    from search_journeys import practice_notes
    from career_paths import tool_paths, radar_paths
    note = practice_notes(clean_path)
    if note:
        body_html = body_html.replace("</h1>", "</h1>"+note, 1)
    if not is_en:
        tools = tool_paths(clean_path)
        if tools:
            # Keep the original example and try-it link ahead of any follow-up.
            first = body_html.find('<div class="action-bar">')
            end = body_html.find('</div>', first) if first != -1 else -1
            if end == -1:
                body_html += tools
            else:
                body_html = body_html[:end+6] + tools + body_html[end+6:]
        if '<!-- radar-next -->' in body_html:
            surface = {'radar/daily':'daily', 'radar/weekly':'weekly', 'radar':'radar'}.get(clean_path, 'board')
            body_html = body_html.replace('<!-- radar-next -->', radar_paths(surface))
    top_seg = clean_path.split("/")[0] if clean_path else ""

    arrow_svg = (
        '<span class="btn-icon-circle" aria-hidden="true">'
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="7" y1="17" x2="17" y2="7"/><polyline points="8 7 17 7 17 16"/></svg></span>'
    )

    if is_en:
        brand_href = f"{SITE_BASE}/en/"
        brand_name = "Ouba Classmate"
        brand_sub = "AI CAREER AGENT SUITE"
        nav_items = [
            ("Suite Home", f"{SITE_BASE}/en/", clean_path == "en"),
            ("Benchmark", f"{SITE_BASE}/en/benchmark/", clean_path == "en/benchmark"),
            ("Career Radar", f"{SITE_BASE}/en/radar/", clean_path == "en/radar"),
            ("Voice Interview", f"{INTERVIEW_SITE_BASE}/en/?utm_source=ouba_pages&amp;utm_medium=nav", False),
            ("Advisory", f"{MAIN_SITE_BASE}/en/?utm_source=ouba_pages&amp;utm_medium=nav", False),
        ]
        drawer_extra: list[tuple[str, str]] = []
        lang_href = f"{SITE_BASE}/"
        lang_label = "ZH"
        cta_label = "★ Save on GitHub"
        skip_text = "Skip to content"
        nav_aria = "Primary navigation"
        burger_aria = "Toggle menu"
    else:
        brand_href = f"{SITE_BASE}/"
        brand_name = "AI职场雷达" if top_seg in ("","radar") else "欧八同学"
        brand_sub = "OUBA CAREER · OPEN SUITE"
        nav_items = [
            ("首页", f"{SITE_BASE}/", clean_path == ""),
            ("AI职场雷达", f"{SITE_BASE}/radar/", top_seg == "radar"),
            ("公开横评", f"{SITE_BASE}/benchmark/", top_seg == "benchmark"),
            ("面试深挖", f"{SITE_BASE}/interview-prep/", top_seg == "interview-prep"),
            ("简历自检", f"{SITE_BASE}/resume-check/", top_seg == "resume-check"),
            ("查公司", f"{SITE_BASE}/company-check/", top_seg == "company-check"),
            ("分镜库", f"{SITE_BASE}/storyboard-prompts/", top_seg == "storyboard-prompts"),
        ]
        drawer_extra = [
            ("免费语音面试", f"{INTERVIEW_SITE_BASE}/?utm_source=ouba_pages&amp;utm_medium=nav"),
            ("欧八咨询站", f"{MAIN_SITE_BASE}/?utm_source=ouba_pages&amp;utm_medium=nav"),
        ]
        lang_href = f"{SITE_BASE}/en/radar/" if top_seg == "radar" else f"{SITE_BASE}/en/"
        lang_label = "EN"
        cta_label = "★ Star 收藏工具"
        skip_text = "跳至正文"
        nav_aria = "主导航"
        burger_aria = "展开导航菜单"

    desktop_links = "\n        ".join(
        f'<a href="{href}"{" class=\"is-active\" aria-current=\"page\"" if active else ""}>{label}</a>'
        for label, href, active in nav_items
    )
    drawer_links_list = [
        f'<a href="{href}"{" class=\"is-active\" aria-current=\"page\"" if active else ""}>{label}</a>'
        for label, href, active in nav_items
    ]
    for label, href in drawer_extra:
        drawer_links_list.append(f'<a href="{href}">{label}</a>')
    drawer_links_list.append(f'<a class="btn btn-primary drawer-cta" data-action="star" href="{SUITE_URL}" target="_blank" rel="noopener noreferrer">{cta_label}</a>')
    drawer_links = "\n  ".join(drawer_links_list)

    breadcrumb_html = _render_breadcrumb(canonical_path, is_en)

    if is_en:
        rss_title = "Career Radar — Employer Hiring & Job Market Signals"
        og_site = "Ouba Classmate · Open AI Career Suite"
        drawer_aria = "Mobile navigation menu"
        footer_html = f"""    <footer class="site-footer">
      <div class="footer-links">
        <a href="{MAIN_SITE_BASE}/en/?utm_source=ouba_pages&amp;utm_medium=footer">Career Strategy &amp; Tools</a>
        <a href="{INTERVIEW_SITE_BASE}/en/?utm_source=ouba_pages&amp;utm_medium=footer">Free Voice AI Mock Interview</a>
        <a href="{SITE_BASE}/en/benchmark/">12-Repo Open Benchmark</a>
        <a href="{SITE_BASE}/radar/">Career Radar (CN)</a>
        <a href="{SITE_BASE}/radar/feed.xml">RSS Feed</a>
        <a href="{SITE_BASE}/radar/api/latest.json">JSON API</a>
        <a href="{SITE_BASE}/pricing.md">Pricing &amp; Free Tiers</a>
        <a href="{SITE_BASE}/llms.txt">llms.txt</a>
        <a href="{SITE_BASE}/">Chinese Hub</a>
        <a href="{SUITE_URL}" target="_blank" rel="noopener noreferrer">GitHub Repository</a>
      </div>
      <p class="footer-meta">Dataset License: <a href="{SUITE_URL}/blob/main/benchmark/LICENSE-data" target="_blank" rel="noopener noreferrer">CC BY 4.0</a> (attribution to <a href="{SUITE_URL}" target="_blank" rel="noopener noreferrer">github.com/ouxxyy/ouba-classmate</a> appreciated) | Code License: MIT (see each sub-repo LICENSE) | All tools provide structured methodology and evidence checks with no hiring or salary guarantees.</p>
    </footer>"""
    else:
        rss_title = "AI职场雷达 — 雇主招聘与职场变化"
        og_site = "欧八同学 · ouba-classmate"
        drawer_aria = "移动端菜单"
        footer_html = f"""    <footer class="site-footer">
      <div class="footer-links">
        <a href="{MAIN_SITE_BASE}/?utm_source=ouba_pages&amp;utm_medium=footer">AI 转型与跳槽涨薪咨询站</a>
        <a href="{INTERVIEW_SITE_BASE}/?utm_source=ouba_pages&amp;utm_medium=footer">免费中英文语音 AI 面试陪练</a>
        <a href="{SITE_BASE}/radar/">AI职场雷达实时招聘情报</a>
        <a href="{SITE_BASE}/#agent-install">安装 Skills</a> <a href="{SITE_BASE}/radar/archive/">历史期刊</a> <a href="{SITE_BASE}/radar/sources/">信源方法</a> <a href="{SITE_BASE}/radar/terms/">雷达引用许可</a> <a href="{SITE_BASE}/radar/changelog/">更新日志</a> <a href="{SITE_BASE}/radar/feedback/">纠错反馈</a>
        <a href="{SITE_BASE}/radar/feed.xml">RSS 订阅</a>
        <a href="{SITE_BASE}/radar/api/latest.json">JSON API</a>
        <a href="{SITE_BASE}/pricing.md">定价与免费额度</a>
        <a href="{SITE_BASE}/llms.txt">llms.txt</a>
        <a href="{SITE_BASE}/en/">English Hub</a>
        <a href="{SUITE_URL}" target="_blank" rel="noopener noreferrer">GitHub 开源主仓</a>
      </div>
      <p class="footer-meta">横评数据许可：<a href="{SUITE_URL}/blob/main/benchmark/LICENSE-data" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>（欢迎引用，请保留指向 <a href="{SUITE_URL}" target="_blank" rel="noopener noreferrer">github.com/ouxxyy/ouba-classmate</a> 的署名链接）｜代码许可：MIT（子仓库以各自 LICENSE 为准）｜各工具提供方法论与数据核查参考，不构成任何录用或薪资保证。</p>
    </footer>"""

    optional_analytics_parts: list[str] = []
    if GA4_MEASUREMENT_ID:
        ga_id = html.escape(GA4_MEASUREMENT_ID)
        optional_analytics_parts.append(
            f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga_id}"></script>\n'
            f'  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}'
            f'gtag("js",new Date());gtag("config","{ga_id}",{{anonymize_ip:true}});'
            f'if(window.__oubaAiEngine){{gtag("event","ai_referral_landed",{{ai_assistant_source:window.__oubaAiEngine,entry_path:location.pathname}});}}</script>'
        )
    if CLARITY_PROJECT_ID:
        cl_id = html.escape(CLARITY_PROJECT_ID)
        optional_analytics_parts.append(
            f'<script>(function(c,l,a,r,i,t,y){{c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};'
            f't=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;'
            f'y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);}})(window,document,"clarity","script","{cl_id}");</script>'
        )
    optional_analytics_html = ("\n  " + "\n  ".join(optional_analytics_parts)) if optional_analytics_parts else ""
    if urlsplit(SITE_BASE).hostname == "radar.redboook.cn":
        umami_script_tag = (
            f'<script defer src="/ouba-tracker.js" data-host-url="/ouba-metrics" '
            f'data-website-id="{UMAMI_WEBSITE_ID}" data-before-send="oubaPublicMetric"></script>'
        )
    else:
        umami_script_tag = (
            f'<script defer src="https://stats.redboook.cn/script.js" '
            f'data-website-id="{UMAMI_WEBSITE_ID}" data-before-send="oubaPublicMetric"></script>'
        )

    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0C0B0A">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
  <link rel="canonical" href="{canonical}">{hreflang_tags}
  <link rel="alternate" type="application/rss+xml" title="{rss_title}" href="{SITE_BASE}/radar/feed.xml">
  <link rel="ai-catalog" href="/.well-known/ai-catalog.json">
  <link rel="llms-txt" href="/llms.txt">
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">
  <link rel="stylesheet" href="/assets/site.css?v={ASSET_VERSION}">
  <link rel="stylesheet" href="/assets/career-paths.css?v=1215a">
  <link rel="modulepreload" href="/assets/xiaoba-v2/companion.js?v={XIAOBA_VERSION}">
  <link rel="modulepreload" href="/assets/xiaoba-v2/stage.js?v={XIAOBA_VERSION}">
  <link rel="preload" as="image" href="/assets/xiaoba-v2/wave.webp" type="image/webp">
  <link rel="preload" as="image" href="/assets/xiaoba-v2/rest.webp" type="image/webp">
  <meta property="og:site_name" content="{og_site}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:type" content="website">
  <meta property="og:image" content="{og_img}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
  <meta name="twitter:image" content="{og_img}">
  <meta name="baidu-site-verification" content="{html.escape(BAIDU_VERIFY_META)}">
  <script>(function(){{
    const AI_RULES=[
      ['chatgpt',/(^|\\.)(chatgpt\\.com|chat\\.openai\\.com|openai\\.com)$/i],
      ['perplexity',/(^|\\.)perplexity\\.ai$/i],
      ['claude',/(^|\\.)claude\\.ai$/i],
      ['gemini',/(^|\\.)gemini\\.google\\.com$/i],
      ['copilot',/(^|\\.)(copilot\\.microsoft\\.com|edgeservices\\.bing\\.com)$/i],
      ['you',/(^|\\.)you\\.com$/i],
      ['phind',/(^|\\.)phind\\.com$/i],
      ['kimi',/(^|\\.)(kimi\\.moonshot\\.cn|kimi\\.com)$/i],
      ['doubao',/(^|\\.)doubao\\.com$/i],
      ['deepseek',/(^|\\.)deepseek\\.com$/i],
      ['yuanbao',/(^|\\.)yuanbao\\.tencent\\.com$/i],
      ['metaso',/(^|\\.)metaso\\.cn$/i],
      ['qwen',/(^|\\.)(tongyi\\.aliyun\\.com|qianwen\\.com|chat\\.qwen\\.ai)$/i],
      ['ernie',/(^|\\.)yiyan\\.baidu\\.com$/i]
    ];
    function detectAi(ref,src){{
      let host='';
      try{{if(ref)host=new URL(ref).hostname.toLowerCase();}}catch(_e){{}}
      const s=(src||'').toLowerCase();
      for(const [name,re] of AI_RULES){{
        if((host&&re.test(host))||(s&&(re.test(s)||s===name)))return name;
      }}
      return '';
    }}
    const isBot=Boolean(navigator.webdriver)||/HeadlessChrome|PhantomJS|Playwright|Puppeteer/i.test(navigator.userAgent||'');
    const qs=new URLSearchParams(location.search);
    let aiEngine=detectAi(document.referrer,qs.get('utm_source'));
    try{{
      const key='ouba-ai-ref-v1';
      if(aiEngine){{sessionStorage.setItem(key,JSON.stringify({{e:aiEngine,at:Date.now()}}));}}
      else{{
        const prev=JSON.parse(sessionStorage.getItem(key)||'null');
        if(prev&&Date.now()-prev.at<1800000)aiEngine=prev.e||'';
      }}
    }}catch(_e){{}}
    window.__oubaAiEngine=aiEngine;
    window.oubaPublicMetric=function(type,payload){{
      if(!payload)return false;
      const url=new URL(payload.url||location.pathname,location.origin);
      for (const key of [...url.searchParams.keys()]) {{
        if(!/^utm_(source|medium|campaign|content|term)$/.test(key)||!/^[a-zA-Z0-9._-]{{1,80}}$/.test(url.searchParams.get(key)))url.searchParams.delete(key);
      }}
      let origin="";
      try {{
        if(payload.referrer){{
          const r=new URL(payload.referrer,location.origin);
          if(r.hostname.replace(/^www\\./,'')!==location.hostname.replace(/^www\\./,''))origin=(r.origin+r.pathname).slice(0,180);
        }}
      }}catch(_e){{}}
      const qa=qs.get('analytics_test')==='1';
      const eng=aiEngine||detectAi(payload.referrer,url.searchParams.get('utm_source'));
      const tagObj=isBot?{{tag:'bot'}}:(qa?{{tag:'validation'}}:(eng?{{tag:'ai:'+eng}}:{{}}));
      const out=Object.assign({{}},payload,{{url:url.pathname+url.search,referrer:origin}},tagObj);
      if(eng&&out.name&&out.data&&typeof out.data==='object')out.data=Object.assign({{}},out.data,{{channel:'ai_ref',ai_engine:eng}});
      return out;
    }};
    if(aiEngine&&!isBot){{
      try{{
        const sentKey='ouba-ai-landed-v1';
        if(!sessionStorage.getItem(sentKey)){{
          sessionStorage.setItem(sentKey,'1');
          window.addEventListener('load',function(){{
            if(window.umami&&typeof window.umami.track==='function'){{
              window.umami.track('ai_referral_landed',{{channel:'ai_ref',ai_engine:aiEngine,entry_path:location.pathname}});
            }}
          }});
        }}
      }}catch(_e){{}}
    }}
  }})();</script>
  {umami_script_tag}{optional_analytics_html}
  {ld_script}
</head>
<body>
  <div class="grain-overlay" aria-hidden="true"></div>
  <div class="hero-grid-bg" aria-hidden="true"></div>
  <a href="#main-content" class="skip-link">{skip_text}</a>

  <div class="nav-dock-wrap">
    <header class="nav-island">
      <a class="brand-link" href="{brand_href}">
        <div class="brand-logo" aria-hidden="true">8</div>
        <div class="brand-text">
          <span class="brand-name">{brand_name}</span>
          <span class="brand-sub">{brand_sub}</span>
        </div>
      </a>
      <nav class="nav-links" aria-label="{nav_aria}">
        {desktop_links}
      </nav>
      <div class="nav-actions">
        <a class="lang-pill" href="{lang_href}">{lang_label}</a>
        <a class="btn btn-primary btn-sm btn-island nav-cta-desktop" data-action="star" title="{'Star to save the JD and interview tools for later' if is_en else '在 GitHub 收藏 JD 证据核对和面试练习工具'}" href="{SUITE_URL}" target="_blank" rel="noopener noreferrer">
          <span>{cta_label}</span>
          {arrow_svg}
        </a>
        <button type="button" id="nav-burger" class="nav-burger" aria-expanded="false" aria-controls="mobile-drawer" aria-label="{burger_aria}">
          <span></span><span></span>
        </button>
      </div>
    </header>
  </div>

  <nav id="mobile-drawer" class="mobile-drawer" aria-hidden="true" aria-label="{drawer_aria}">
    {drawer_links}
  </nav>

  {breadcrumb_html}

  <main id="main-content" class="container">
    {body_html}
{footer_html}
  </main>
  <script defer src="/assets/site.js?v={ASSET_VERSION}"></script>
  <script src="/assets/career-paths.js?v={ASSET_VERSION}"></script>
  <script type="module" src="/assets/xiaoba-v2/companion.js?v={XIAOBA_VERSION}"></script>
</body>
</html>
"""


def render_benchmark_table(repos: list[dict]) -> str:
    rows_html = []
    for r in sorted(repos, key=lambda x: (-sum(x["scores"].values()), -x["stars_verified_1106"])):
        sc = r["scores"]
        total = sum(sc.values())
        self_badge = ' <span class="badge badge-warn">自家·利益相关</span>' if r["is_self"] else ""
        tests_str = "✅" if r["has_tests"] else "❌"
        rows_html.append(
            f"""<tr>
              <td><a href="{r['url']}" target="_blank" rel="noopener noreferrer"><strong>{html.escape(r['repo'])}</strong></a>{self_badge}</td>
              <td>{html.escape(r['category'].replace(' [自家项目·利益相关]', ''))}</td>
              <td>{r['stars_verified_1106']}</td>
              <td>{r['script_count']} / {r['template_count']} / {tests_str}</td>
              <td>{sc['D1_evidence_citation']}</td>
              <td>{sc['D2_reproducibility']}</td>
              <td>{sc['D3_pdf_typesetting']}</td>
              <td>{sc['D4_privacy_protection']}</td>
              <td>{sc['D5_cn_ecosystem_fit']}</td>
              <td>{sc['D6_installability']}</td>
              <td><strong>{total} / 12</strong></td>
              <td><strong>优势：</strong>{html.escape(r['strengths'])}<br><strong>局限：</strong>{html.escape(r['limitations'])}</td>
            </tr>"""
        )
    return f"""
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>GitHub 仓库</th>
            <th>赛道定位</th>
            <th>Star (2026-11-06)</th>
            <th>脚本 / 模板 / 单测</th>
            <th>D1 证据引用</th>
            <th>D2 可复算性</th>
            <th>D3 PDF排版</th>
            <th>D4 隐私脱敏</th>
            <th>D5 中文生态</th>
            <th>D6 可安装性</th>
            <th>总分</th>
            <th>实测优势与诚实局限</th>
          </tr>
        </thead>
        <tbody>
          {''.join(rows_html)}
        </tbody>
      </table>
    </div>
    """


def main() -> int:
    sync_site_assets()
    bench_data = json.loads(BENCH_JSON.read_text(encoding="utf-8"))
    repos = bench_data["repositories"]
    table_html = render_benchmark_table(repos)

    radar_snap_path = ROOT / "data" / "radar_snapshot.json"
    radar_stats = {}
    radar_date = BUILD_DATE
    if radar_snap_path.exists():
        try:
            _rs = json.loads(radar_snap_path.read_text(encoding="utf-8"))
            radar_stats = _rs.get("stats") or {}
            radar_date = _rs.get("date") or BUILD_DATE
        except Exception:
            pass
    radar_board_count = int(radar_stats.get("board_count") or 18)
    radar_employers = int(radar_stats.get("distinct_employers") or radar_board_count)
    radar_jobs = int(radar_stats.get("market_total_jobs") or radar_stats.get("total_observed_jobs") or 1000)
    radar_salary_jobs = int(radar_stats.get("jobs_with_salary") or 0)
    radar_feed_items = int(radar_stats.get("total_feed_items") or 3000)
    radar_topic_count = int(radar_stats.get("topic_count") or 14)

    discovery = json.loads((ROOT / "content/discovery.json").read_text(encoding="utf-8"))
    # The same task/keyword facts feed README, the catalog and public pages.
    for tool in TOOLS_DETAIL:
        item = discovery[tool["slug"]]
        tool["title"] = item["zh"] + "｜" + tool["slug"]
        tool["summary"] = item["answer"]
        tool["scenario"] = item["question"]
        tool["boundaries"] = item["boundary"]
        tool["quotable_stats"] = "用途与边界"
        tool["essentials_30s"] = [item["answer"], item["en"], item["boundary"]]
        tool["highlights"] = [item["answer"], item["en"], item["boundary"]]
        tool["faqs"] = [{"q": item["question"], "a": item["answer"]},
                        {"q": "开始使用前需要了解哪些限制？", "a": item["boundary"]}]
    from search_journeys import EXTRA, example, worksheet
    tool_slugs = {t["slug"] for t in TOOLS_DETAIL} | set(EXTRA)
    directory_cards = []
    for name, item in discovery.items():
        if name == "ouba-classmate":
            continue
        card_meta = PROJECT_CARDS.get(name, {})
        repo_url = f"https://github.com/ouxxyy/{name}"
        primary_href = f"{SITE_BASE}/tools/{name}/" if name in tool_slugs else repo_url
        primary_label = "查看示例与用法 →" if name in tool_slugs else "前往 GitHub 主页 →"
        details_block = (
            f'<details><summary>{html.escape(item["question"])}</summary>'
            f'<p>{_inline_md_escape(item["answer"])}</p>'
            f'<p>使用边界：{_inline_md_escape(item["boundary"])}</p></details>'
        )
        directory_cards.append(
            render_project_showcase(
                name,
                item["zh"],
                "",
                primary_href,
                primary_label,
                repo_url,
                en_sub=item["en"],
                install_cmd=card_meta.get("install", ""),
                details_html=details_block,
            )
        )
    directory = (
        '<section id="all-projects" class="chapter">'
        '<div class="chapter-head">'
        '<span class="chapter-kicker">ALL OPEN-SOURCE PROJECTS · 11 DYNAMIC CARDS</span>'
        '<h2>按任务选全部项目 / All projects by task</h2>'
        '<p class="chapter-desc">复刻 GitHub 主页（github.com/ouxxyy）全部动态项目卡片效果，支持按任务赛道筛选、切换宽幅影院/双列画廊与一键高清预览。</p>'
        '</div>'
        '<div class="showcase-toolbar">'
        '<div class="filter-pills" data-filter-scope="all-projects" role="group" aria-label="按赛道筛选全部项目">'
        '<button type="button" class="filter-pill is-active" data-filter-val="all" aria-pressed="true">全部项目 <span class="pill-count">11</span></button>'
        '<button type="button" class="filter-pill" data-filter-val="career" aria-pressed="false">求职闭环 <span class="pill-count">5</span></button>'
        '<button type="button" class="filter-pill" data-filter-val="creative" aria-pressed="false">AI 创作 <span class="pill-count">3</span></button>'
        '<button type="button" class="filter-pill" data-filter-val="efficiency" aria-pressed="false">认知与效率 <span class="pill-count">3</span></button>'
        '</div>'
        '<div class="showcase-controls">'
        '<button type="button" class="ctrl-btn" data-view-toggle="all-projects-grid" aria-pressed="true">▬ 宽幅影院</button>'
        '<button type="button" class="ctrl-btn" data-toggle-motion aria-pressed="false">⏸ 暂停动效</button>'
        '</div>'
        '</div>'
        f'<div id="all-projects-grid" class="all-projects-grid is-grid-view">{"".join(directory_cards)}</div>'
        '</section>'
    )
    # Attribute hosted benchmark CTAs to the publishing domain; GitHub README links stay separate.
    benchmark_source = html.escape(urlsplit(SITE_BASE).hostname or "", quote=True)
    if not benchmark_source:
        raise ValueError("SITE_BASE must contain a hostname for benchmark referral attribution")
    english_benchmark = (ROOT / "content/benchmark-english.html").read_text(encoding="utf-8").replace(
        "{{benchmark_source}}", benchmark_source,
    )

    # 1. docs/index.html
    tool_cards = []
    for idx, t in enumerate(TOOLS_DETAIL, 1):
        tool_cards.append(
            render_project_showcase(
                t["slug"],
                t["title"],
                t["summary"],
                f"{SITE_BASE}/tools/{t['slug']}/",
                "查看详情与安装命令 →",
                t["repo_url"],
                index_label=f"0{idx}",
                install_cmd=t["install_cmd"],
            )
        )

    index_quotable = render_quotable_box(
        f"12 个仓库历史快照 · 6 个比较维度 · 样本日期 {BENCH_SAMPLE_DATE} · 页面更新 {BUILD_DATE}",
        [
            "投前核验与算分：jd-resume-match（自动化测试）按 jd-match-rubric/0.1.0 公式确定性复算，每条绑定简历原文行号（L1..Ln）。",
            "按任务选择工具：找岗（job-search，依据平台可访问性核实）→ 核验简历 → 语音/文字面试追问（ai-interviewer）→ Offer 前四态查公司（sherlock-company）。",
            "诚实边界声明：自家 jd-resume-match 不做视觉 PDF 简历排版（横评 D3 维度得 0 分）；需排版导出请搭配 ASu-resume-skills 或 resume-builder。",
        ],
    )

    from radar_issue_pages import home, load_archive
    index_body = f"""
    <section class="ouba-hero-strip bezel-shell is-gold" data-surface="hero" aria-label="核心工具速达">
      <div class="bezel-core hero-strip-core">
        <div class="hero-strip-kicker"><span class="status-dot" aria-hidden="true"></span><span>MIT 开源求职套件 · 本地优先 · 零订阅费</span></div>
        <p class="hero-strip-title">欧八同学 · MIT 开源求职 AI Agent Skills × 实时雇主招聘雷达</p>
        <p class="hero-strip-sub">找岗 → 简历逐行号对齐 JD (MCP) → 免 Key 语音/文字模拟面试（每日 8 场）→ Offer 前四态查公司</p>
        <div class="hero-strip-actions">
          <a class="btn btn-primary btn-sm" href="#career-radar">⚡ 30 秒测简历水分</a>
          <a class="btn btn-ghost btn-sm" href="{INTERVIEW_SITE_BASE}/?utm_source=oubacareer&amp;utm_medium=hero" target="_blank" rel="noopener noreferrer">🎙️ 免费 AI 语音/文字面试</a>
          <a class="btn btn-gold btn-sm hero-star-btn" href="{SUITE_URL}" target="_blank" rel="noopener noreferrer" data-action="star">★ GitHub Star 收藏套件</a>
          <span class="hero-copy-wrap"><button type="button" class="btn btn-ghost btn-sm hero-copy-btn" data-advice-copy>💬 复制微信 AI_Albertou · 领 24 道深挖母题</button><small role="status" class="hero-copy-status"></small></span>
        </div>
      </div>
    </section>
    {home(_rs,load_archive(ROOT))}
    <section class="radar-box bezel-shell is-gold" id="career-radar" aria-labelledby="career-radar-heading">
      <div class="bezel-core">
        <div class="radar-box-head">
          <div>
            <span class="chapter-kicker">INTERACTIVE DIAGNOSTIC · LOCAL BROWSER ONLY</span>
            <h2 id="career-radar-heading">⚡ 30 秒互动速测：你的岗位 AI 不可替代指数 &amp; 简历证据含金量体检机</h2>
          </div>
          <span class="status-dot" aria-hidden="true"></span>
        </div>
        <p class="radar-sub">基于本套件 <code>mbai</code>（工作任务不可替代模型）与 <code>jd-resume-match</code>（<code>jd-match-rubric/0.1.0</code> 确定性算分公式），零网络上传、纯浏览器本地计算，一键生成你的 <strong>2026 打工人 AI 职业战力诊断小票（Career Receipt）</strong>：</p>
        <div class="radar-grid">
          <div>
            <div class="radar-field">
              <label for="r-role">1. 你的当前/目标岗位赛道：</label>
              <select id="r-role" onchange="updateReceipt(true)">
                <option value="pm">产品经理 / AI Agent 产品经理</option>
                <option value="swe">后端研发 / 架构 / 全栈工程</option>
                <option value="data">数据分析 / 算法与数据工程</option>
                <option value="growth">运营 / 增长 / 市场与商业化</option>
                <option value="qa">测试工程 / 质量保障与 Eval</option>
                <option value="creative">设计 / 视频分镜与视觉创意</option>
              </select>
            </div>
            <div class="radar-field">
              <label for="r-task">2. 你每周耗时最多的日常任务形态（决定 AI 替代风险）：</label>
              <select id="r-task" onchange="updateReceipt(true)">
                <option value="88">A. 定义复杂业务边界、建立评测集(Eval)、跨团队博弈与对结果担责 (+88)</option>
                <option value="65" selected>B. 核心模块开发/方案设计为主，但仍有 40% 时间在写常规文档或跑固定流程 (+65)</option>
                <option value="38">C. 大量时间在做传话筒写 PRD、常规 CRUD 样板代码、固定报表跑数或套模板 (+38)</option>
                <option value="20">D. 高度重复的信息搬运、手工点页面回归、无明确个人决策权 (+20)</option>
              </select>
            </div>
            <div class="radar-field">
              <label for="r-resume">3. 你当前简历的项目经历写法（决定 JD 匹配分与防幻觉等级）：</label>
              <select id="r-resume" onchange="updateReceipt(true)">
                <option value="92">A. 严格绑定个人独立动作 + 改版前后基线分母 + 护栏代价指标 (+92)</option>
                <option value="62" selected>B. 有结果数字（如提升30%），但主语常写“我们”，缺分母基线与对比口径 (+62)</option>
                <option value="35">C. 偏岗位职责罗列（“负责XX系统维护、参与XX项目开发”），缺量化证据 (+35)</option>
                <option value="25">D. 曾用通用大模型一键润色，里面有自己都没把握圆回来的夸大词 (+25)</option>
              </select>
            </div>
            <div class="radar-field">
              <label for="r-prep">4. 面对业务主管“连环追问细节”与 Offer 背调准备度：</label>
              <select id="r-prep" onchange="updateReceipt(true)">
                <option value="90">A. 已备好 24 道深挖母题反杀证据链，且接 Offer 前必查合同主体与四态风险 (+90)</option>
                <option value="58" selected>B. 准备过常规自我介绍，但被追问“去掉队友哪块只有你做了才成立”容易卡壳 (+58)</option>
                <option value="30">C. 裸面为主，较少核对招聘方主体、社保基数与试用期量化转正口径 (+30)</option>
              </select>
            </div>
            <p class="radar-handbook-note">
              🛡️ 配套静态速查手册：<a href="{SUITE_URL}/blob/main/radar/README.md" target="_blank" rel="noopener noreferrer"><strong>《2026 求职防身情报库：24道大厂深挖母题 × JD黑话解码 × 接Offer背调18问》→</strong></a>
            </p>
          </div>
          <div>
            <div class="receipt-card" id="receipt-box">
              <div class="receipt-header">
                <div class="receipt-title">🧾 2026 AI 职业战力诊断小票</div>
                <div class="receipt-powered">Powered by oubacareer.com · ouxxyy/ouba-classmate</div>
              </div>
              <div class="receipt-score-row">
                <span class="receipt-score-label">综合防身与不可替代分</span>
                <span class="receipt-score" id="rc-total">62 / 100</span>
              </div>
              <div class="receipt-meter" aria-hidden="true"><div class="receipt-meter-fill is-b" id="rc-meter"></div></div>
              <div class="receipt-row"><strong>段位判定：</strong><span class="tier-badge is-b" id="rc-tier">B 级 · 转型跃迁临界区</span></div>
              <div class="receipt-row"><strong>面试必考母题预警：</strong><span id="rc-question">“去掉队友工作，哪个具体决策是只有你做了才成立的？基线分母是多少？”</span></div>
              <div class="receipt-row"><strong>优先装配武器：</strong><br><code class="receipt-cmd" id="rc-cmd">npx skills add ouxxyy/ouba-classmate</code></div>
              <div class="receipt-actions">
                <button type="button" class="btn-action" onclick="copyReceiptText()">📋 一键复制战报</button>
                <button type="button" class="btn-action secondary" onclick="downloadReceiptPng()">🖼️ 导出暗金海报 (PNG)</button>
                <a class="btn-action ghost" href="{SUITE_URL}" target="_blank" rel="noopener noreferrer" data-action="star">★ Star 收藏自检与面试工具</a>
              </div>
              <div id="rc-toast" class="receipt-toast" role="status" aria-live="polite"></div>
            </div>
          </div>
        </div>

        <div class="evidence-checker" id="resume-evidence-checker">
          <h3>🔍 10 秒简历经历水分与证据密度实时检测器（纯浏览器本地正则运算 · 0 网络上传）</h3>
          <p class="radar-sub">直接粘贴你简历里的一段项目经历（不上传服务器），即刻揪出容易被大厂面试官一秒打穿的「弱主语水分词」与「缺失分母基线」：</p>
          <div class="preset-row">
            <span class="preset-label">快速体验对比：</span>
            <button type="button" class="ctrl-btn" onclick="fillResumePreset('weak')">填入弱经历示例（踩坑版）</button>
            <button type="button" class="ctrl-btn" onclick="fillResumePreset('strong')">填入强证据示例（高分版）</button>
            <button type="button" class="ctrl-btn" onclick="fillResumePreset('clear')">清空</button>
          </div>
          <label for="re-input" class="skip-link">粘贴简历项目经历文本</label>
          <textarea id="re-input" placeholder="粘贴一段简历项目经历或工作成果描述…">负责订单中心微服务重构，参与高并发性能优化，配合产品团队完成需求落地，系统稳定性得到显著提升，转化率提升30%。</textarea>
          <div class="receipt-actions">
            <button type="button" class="btn-action" onclick="checkResumeEvidence()">🔍 立即扫描这段经历的水分词与证据缺口</button>
            <a class="btn-action ghost" href="{SITE_BASE}/tools/jd-resume-match/">用完整版 jd-resume-match 绑定 L1..Ln 复算 →</a>
          </div>
          <div class="evidence-result" id="re-output" aria-live="polite"></div>
        </div>
      </div>
    </section>
    <section id="agent-install" class="chapter">
      <div class="chapter-head">
        <span class="chapter-kicker">FLAGSHIP OPEN-SOURCE SUITE · GITHUB PROFILE EDITION</span>
        <h2>求职与创作工具旗舰套件（ouba-classmate）</h2>
      </div>
      {render_hero_visual_card("ouba-classmate", "ouba-classmate · 中文求职与 AI 创作旗舰套件", "11 个原创项目 · 8 个可选 Agent Skills · 12 仓公开横评 · 零订阅费", SUITE_URL)}
      {index_quotable}
    <aside class="bezel-shell is-gold" aria-label="一行命令安装终端">
          <div class="bezel-core">
            <div class="diag-head">
              <span class="diag-kicker">ONE-COMMAND INSTALL · MULTI-HOST &amp; MCP</span>
              <span class="status-dot" aria-hidden="true"></span>
            </div>
            <div>
              <h3 class="install-title">一行命令安装整套 Skills（Claude Code / Cursor / Codex / GitHub CLI / skills CLI / MCP）</h3>
              <p class="install-desc">点击切换常用宿主命令一键复制，下方完整命令清单可直接粘贴到终端执行：</p>
            </div>
            <div class="install-tabs" role="tablist">
              <button type="button" class="install-tab is-active" role="tab" aria-selected="true" data-install-cmd="npx skills add ouxxyy/ouba-classmate">Agent Skills CLI</button>
              <button type="button" class="install-tab" role="tab" aria-selected="false" data-install-cmd="claude plugin marketplace add ouxxyy/ouba-classmate">Claude / Cursor 插件</button>
              <button type="button" class="install-tab" role="tab" aria-selected="false" data-install-cmd="gh skill install ouxxyy/ouba-classmate jd-resume-match">GitHub CLI (gh)</button>
              <button type="button" class="install-tab" role="tab" aria-selected="false" data-install-cmd="uvx jd-resume-match-mcp --self-test">本地 MCP 算分</button>
            </div>
            <div class="install-quick-cmd">
              <code id="quick-install-cmd">npx skills add ouxxyy/ouba-classmate</code>
              <button type="button" id="quick-install-copy" class="install-copy-btn">复制</button>
            </div>
            <pre><code># 方式 1：作为 Claude Code / Cursor / Codex 插件市场添加并按需安装
claude plugin marketplace add ouxxyy/ouba-classmate

# 方式 2：使用 GitHub CLI (gh skill install) 或 Agent Skills CLI 一键安装全部或指定子技能
gh skill install ouxxyy/ouba-classmate jd-resume-match
npx skills add ouxxyy/ouba-classmate

# 方式 3：使用 uvx 直接启动 PyPI 官方简历 vs JD 可复算评分 MCP Server
uvx jd-resume-match-mcp --self-test</code></pre>
            <p>★ 点 Star 收藏 <a href="{SUITE_URL}" target="_blank" rel="noopener noreferrer" data-action="star">GitHub 开源合集</a>：持续获取每周大厂在招 JD 异动、12 仓实测横评与新求职 Skill 更新。</p>
          </div>
        </aside>
    </section>
    <script>
    const ROLE_MAP = {{
      pm: {{ name: "产品经理 / AI PM", q: "“当时除了这个方案，备选方案 B 是什么？为什么用 Agent 而不是确定性规则？”", skill: "jd-resume-match + ai-interviewer" }},
      swe: {{ name: "后端 / 架构 / 全栈工程", q: "“高并发或异常边界下最难的 20% 故障是谁定位的？单测与兜底门禁怎么做的？”", skill: "jd-resume-match-mcp + ai-interviewer" }},
      data: {{ name: "数据分析 / 算法工程", q: "“转化率提升 35% 的改版前基线分母是多少？怎么剥离大促干扰证明因果？”", skill: "jd-resume-match + mbai" }},
      growth: {{ name: "运营 / 增长 / 商业化", q: "“去掉买量预算自然增长，你个人搭建的可复用增长飞轮胜率是多少？”", skill: "job-search + sherlock-company" }},
      qa: {{ name: "测试工程 / Eval 质量保障", q: "“面对大模型非确定性输出，你的回归评测集（Eval）和确定性算分脚本怎么设计的？”", skill: "jd-resume-match + ai-interviewer" }},
      creative: {{ name: "设计 / 视频分镜与视觉创意", q: "“如何把零散脑洞变成可批量复现的七要素分镜管线，同时保住个人审美不可替代性？”", skill: "storyboard-scavenger + travel-art-album-skill" }}
    }};
    function updateReceipt(isUser = false) {{
      const roleKey = document.getElementById('r-role').value;
      const tScore = parseInt(document.getElementById('r-task').value, 10);
      const rScore = parseInt(document.getElementById('r-resume').value, 10);
      const pScore = parseInt(document.getElementById('r-prep').value, 10);
      const total = Math.round(tScore * 0.4 + rScore * 0.35 + pScore * 0.25);
      let tier = "B 级 · 转型跃迁临界区（建议补齐原文证据链）";
      let tierCls = "is-b";
      if (total >= 85) {{ tier = "S 级 · 高护城河架构定义者（溢价谈薪区）"; tierCls = "is-s"; }}
      else if (total >= 70) {{ tier = "A 级 · AI 杠杆实干派（微调证据即可冲高薪）"; tierCls = "is-a"; }}
      else if (total < 45) {{ tier = "C 级 · 高危替代与面试穿帮预警（急需重塑简历与追问防御）"; tierCls = "is-c"; }}
      const info = ROLE_MAP[roleKey] || ROLE_MAP.pm;
      document.getElementById('rc-total').textContent = total + " / 100";
      const tierEl = document.getElementById('rc-tier');
      tierEl.textContent = tier;
      tierEl.className = "tier-badge " + tierCls;
      const meterEl = document.getElementById('rc-meter');
      if (meterEl) {{
        meterEl.style.width = Math.max(8, Math.min(100, total)) + "%";
        meterEl.className = "receipt-meter-fill " + tierCls;
      }}
      document.getElementById('rc-question').textContent = info.q;
      document.getElementById('rc-cmd').textContent = "npx skills add ouxxyy/ouba-classmate (" + info.skill + ")";
      if (isUser) {{
        window.umami?.track?.('receipt_calculated', {{ role: roleKey, score: total }});
      }}
    }}
    function fillResumePreset(mode) {{
      const el = document.getElementById('re-input');
      if (!el) return;
      if (mode === 'weak') {{
        el.value = "负责订单中心微服务重构，参与高并发性能优化，配合产品团队完成需求落地，系统稳定性得到显著提升，转化率提升30%。";
      }} else if (mode === 'strong') {{
        el.value = "独立设计订单中心读写分离与 Redis 多级缓存架构，定位并拦截大促峰值慢查询瓶颈，在 8000 QPS 压测基线下将下单 P99 延迟由 480ms 降至 92ms，支付转化率对比前 14 天基线由 3.8% 提升至 4.6%（退款率无上升）。";
      }} else {{
        el.value = "";
      }}
      checkResumeEvidence(mode !== 'clear');
      el.focus();
    }}
    async function copyWechatInline(btn, surface) {{
      const text = 'AI_Albertou';
      const resolvedSurface = surface || btn?.dataset?.surface || 'receipt';
      const status = btn ? btn.nextElementSibling : null;
      let ok = false;
      try {{
        await navigator.clipboard.writeText(text);
        ok = true;
      }} catch (_) {{
        const area = document.createElement('textarea');
        try {{
          area.style.cssText = 'position:fixed;top:0;opacity:0';
          area.value = text;
          area.readOnly = true;
          document.body.append(area);
          area.select();
          ok = document.execCommand('copy') === true;
        }} catch (_) {{}} finally {{
          area.remove();
          btn?.focus?.({{ preventScroll: true }});
        }}
      }}
      if (status) {{
        status.textContent = ok
          ? '已复制 AI_Albertou，在微信「添加朋友」里粘贴（备注「简历」）。'
          : '复制受限，请手动复制微信号：AI_Albertou';
      }}
      window.umami?.track?.(ok ? 'wechat_copied' : 'wechat_copy_failed', {{
        schema_version: 1,
        surface: resolvedSurface,
        target: 'wechat',
        placement: 'inline'
      }});
    }}
    function copyReceiptText() {{
      const roleKey = document.getElementById('r-role').value;
      const info = ROLE_MAP[roleKey] || ROLE_MAP.pm;
      const total = document.getElementById('rc-total').textContent;
      const tier = document.getElementById('rc-tier').textContent;
      const text = "🧾【2026 打工人 AI 不可替代指数 & 简历含金量诊断小票】\\n" +
        "▸ 赛道：" + info.name + "\\n" +
        "▸ 综合防身得分：" + total + "（" + tier + "）\\n" +
        "▸ 面试必考追问预警：" + info.q + "\\n" +
        "▸ 30秒在线自测 & 12仓开源求职 Skill 横评：{SITE_BASE}/#career-radar\\n" +
        "▸ GitHub 开源套件（Star 收藏防丢）：https://github.com/ouxxyy/ouba-classmate";
      const showDone = () => {{
        const toast = document.getElementById('rc-toast');
        toast.style.display = 'block';
        toast.textContent = '已复制诊断结果。分享前请先检查是否包含个人信息。';
        window.umami?.track?.('receipt_copied');
      }};
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(text).then(showDone).catch(() => {{
          const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); document.body.removeChild(ta); showDone();
        }});
      }} else {{
        const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); document.body.removeChild(ta); showDone();
      }}
    }}
    function downloadReceiptPng() {{
      const canvas = document.createElement('canvas');
      canvas.width = 720; canvas.height = 440;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#0C0B0A'; ctx.fillRect(0, 0, 720, 440);
      ctx.fillStyle = '#161412'; ctx.fillRect(20, 20, 680, 400);
      ctx.strokeStyle = '#D8B26E'; ctx.lineWidth = 2; ctx.strokeRect(20, 20, 680, 400);
      ctx.fillStyle = '#E26D47'; ctx.fillRect(20, 20, 680, 6);
      ctx.fillStyle = '#E5C282'; ctx.font = 'bold 23px sans-serif';
      ctx.fillText('🧾 2026 AI 职业战力与简历含金量诊断小票', 42, 68);
      ctx.fillStyle = '#F4EFE6'; ctx.font = 'bold 44px monospace';
      ctx.fillText('得分: ' + document.getElementById('rc-total').textContent, 42, 130);
      ctx.fillStyle = '#E26D47'; ctx.font = 'bold 20px sans-serif';
      ctx.fillText('段位: ' + document.getElementById('rc-tier').textContent, 42, 174);
      ctx.fillStyle = '#BEB6A9'; ctx.font = '16px sans-serif';
      const q = document.getElementById('rc-question').textContent;
      ctx.fillText('面试高频追问预警:', 42, 218);
      ctx.fillStyle = '#F4EFE6'; ctx.fillText(q.slice(0, 38), 42, 248);
      if (q.length > 38) ctx.fillText(q.slice(38), 42, 274);
      ctx.fillStyle = '#8C8478'; ctx.font = '15px monospace';
      ctx.fillText('一键安装求职套件: npx skills add ouxxyy/ouba-classmate', 42, 328);
      ctx.fillStyle = '#D8B26E'; ctx.font = 'bold 16px monospace';
      ctx.fillText('★ oubacareer.com · github.com/ouxxyy/ouba-classmate', 42, 366);
      ctx.fillStyle = '#8C8478'; ctx.font = '13px sans-serif';
      ctx.fillText('含：岗位搜索 / 简历vsJD确定性算分MCP / 经历面试追问 / 查公司 / 12仓公开横评', 42, 398);
      const link = document.createElement('a');
      link.download = 'ouba-career-receipt-2026.png';
      link.href = canvas.toDataURL('image/png');
      link.click();
      window.umami?.track?.('receipt_png_downloaded');
    }}
    function checkResumeEvidence(isUser = true) {{
      const text = (document.getElementById('re-input').value || '').trim();
      const out = document.getElementById('re-output');
      if (!text) {{
        out.innerHTML = '<span class="ev-tag warn">请先粘贴一段项目经历或工作职责文本</span>';
        return;
      }}
      const weakRe = /(参与|协助|配合|支持|学习|了解|显著提升|大幅优化|较好地|日常维护)/g;
      const strongRe = /(主导|独立设计|重构|定位|拆解|建立|拍板|落地|复算|拦截|搭建)/g;
      const metricRe = /(\\d+(?:\\.\\d+)?%|P99|QPS|ROI|TPS|耗时|延迟|响应时间|万|千|倍|ms|秒)/gi;
      const baseRe = /(从.{1,16}到|由.{1,16}降至|由.{1,16}提升至|基线|分母|对比|同比|环比|样本)/g;
      const weakHits = text.match(weakRe) || [];
      const strongHits = text.match(strongRe) || [];
      const metricHits = text.match(metricRe) || [];
      const baseHits = text.match(baseRe) || [];
      let score = 50 + Math.min(strongHits.length, 4) * 8 + Math.min(metricHits.length, 4) * 7 + Math.min(baseHits.length, 2) * 10 - Math.min(weakHits.length, 5) * 12;
      if (metricHits.length === 0) score -= 18;
      if (baseHits.length === 0) score -= 10;
      score = Math.max(5, Math.min(100, score));
      if (isUser) {{
        window.umami?.track?.('resume_evidence_checked', {{ score }});
      }}
      const weakUnique = Array.from(new Set(weakHits));
      const strongUnique = Array.from(new Set(strongHits));
      const weakTags = weakUnique.length ? weakUnique.map(w => '<span class="ev-tag bad">水分/弱主语：' + w + '</span>').join('') : '<span class="ev-tag good">✔ 未发现明显弱主语水分词</span>';
      const strongTags = strongUnique.length ? strongUnique.map(w => '<span class="ev-tag good">强动作：' + w + '</span>').join('') : '<span class="ev-tag warn">缺明确个人决策动作词</span>';
      const baseTag = baseHits.length ? '<span class="ev-tag good">✔ 含前后基线/对比分母（' + baseHits.join('、') + '）</span>' : '<span class="ev-tag bad">❌ 缺少改版前基线与分母口径（面试官必追问）</span>';
      const metricTag = metricHits.length ? '<span class="ev-tag good">✔ 含可验证数值：' + Array.from(new Set(metricHits)).join('、') + '</span>' : '<span class="ev-tag bad">❌ 缺少可核查量化指标</span>';
      out.innerHTML =
        '<div class="ev-head">' +
          '<strong class="ev-score">原文证据含金量得分：' + score + ' / 100</strong>' +
          '<span class="ev-star-hint"><a href="{SUITE_URL}" target="_blank" rel="noopener noreferrer" data-action="star" data-surface="receipt">用 Star 收藏，下次对照 JD 复查</a></span>' +
        '</div>' +
        '<div class="ev-row">' + weakTags + ' ' + strongTags + '</div>' +
        '<div class="ev-row">' + metricTag + ' ' + baseTag + '</div>' +
        '<div class="ev-advice">💡 <strong>整改建议：</strong>去掉「' + (weakUnique.join('、') || '泛泛描述') + '」，用「在什么约束下 → 你本人做对了哪个关键取舍 → 基线从 X 到 Y 的代价/收益指标」重写；装上 <code>npx skills add ouxxyy/ouba-classmate --skill jd-resume-match</code> 即可自动按原文行号 L1..Ln 复算得分。</div>' +
        '<div class="ev-cta-row">' +
          '<a class="btn-action" href="https://github.com/ouxxyy/jd-resume-match" target="_blank" rel="noopener noreferrer" data-action="star" data-surface="receipt">★ Star 收藏 jd-resume-match（完整版按行号复算）</a>' +
          '<button type="button" class="btn-action secondary" data-advice-copy data-surface="receipt" onclick="copyWechatInline(this)">💬 复制微信 AI_Albertou（备注「简历」领高分改写对照 / 3分钟免费评估）</button>' +
          '<small role="status" class="ev-copy-status"></small>' +
        '</div>';
      const resumeSelect = document.getElementById('r-resume');
      if (resumeSelect) {{
        resumeSelect.value = score >= 82 ? '92' : (score >= 58 ? '62' : (score >= 32 ? '35' : '25'));
        updateReceipt(false);
      }}
    }}
    window.addEventListener('DOMContentLoaded', function() {{
      if (typeof checkResumeEvidence === 'function') checkResumeEvidence(false);
    }});
    </script>

    <section class="chapter">
      <div class="chapter-head">
        <span class="chapter-kicker">LIVE RADAR &amp; HIGH-INTENT PLAYBOOKS</span>
        <h2>零、实时招聘情报与 4 大高频实战专题库（90+ 免费专题页）</h2>
      </div>
      <div class="grid">
        <div class="card">
          <span class="badge">自动增量同步 · 截点 {radar_date}</span>
          <h3><a href="{SITE_BASE}/radar/">📡 AI职场雷达（实时雇主招聘、明薪与国家政策）</a></h3>
          <p>定期观测国家24365、国聘网、腾讯、美团、电鸭等 {radar_board_count} 个公开招聘源（{radar_employers} 家雇主 {radar_jobs:,} 岗，含 {radar_salary_jobs:,} 明薪）、{radar_feed_items:,} 条动态与国家政策传导。</p>
          <p><a href="{SITE_BASE}/radar/">进入AI职场雷达首页 →</a> ｜ <a href="{SITE_BASE}/radar/daily/">今日职场日报</a> ｜ <a href="{SITE_BASE}/radar/weekly/">本周周报</a></p>
        </div>
        <div class="card">
          <span class="badge">15 岗位 · 三层连环追问</span>
          <h3><a href="{SITE_BASE}/interview-prep/">🎙️ 大厂经历深挖模拟面试库（15 岗位）</a></h3>
          <p>覆盖 AI 产品经理、大模型算法、AI Agent、Java/Go 后端、前端、数据分析等 15 个岗位三层连环追问与高分重答对照。</p>
          <p><a href="{SITE_BASE}/interview-prep/">查看 15 岗位深挖库 →</a> ｜ <a href="{INTERVIEW_SITE_BASE}/?utm_source=ouba_pages">免费语音模拟面试 →</a></p>
        </div>
        <div class="card">
          <span class="badge">15 家企业 · 四态证据矩阵</span>
          <h3><a href="{SITE_BASE}/company-check/">🔍 15 家大厂与 AI 公司入职前核查清单</a></h3>
          <p>覆盖字节、腾讯、阿里、美团、拼多多、小红书、华为、米哈游、Kimi、智谱、MiniMax 四态核验矩阵与 6 条 HR 必反问。</p>
          <p><a href="{SITE_BASE}/company-check/">查看 15 家企业核查清单 →</a> ｜ <a href="{MAIN_SITE_BASE}/tools/company-check.html">在线核查器 →</a></p>
        </div>
        <div class="card">
          <span class="badge">15 套脚本 · 4 大视频模型</span>
          <h3><a href="{SITE_BASE}/storyboard-prompts/">🎬 可灵 / 即梦 / Veo 3 / Sora 2 分镜 Prompt 库</a></h3>
          <p>15 套可直接复制的电影级七要素视频分镜脚本与运镜参数，覆盖短剧、电商广告、武侠、MV 与科技发布片。</p>
          <p><a href="{SITE_BASE}/storyboard-prompts/">浏览 15 套实战模板 →</a> ｜ <a href="{SITE_BASE}/resume-check/">10 岗位简历自检库 →</a></p>
        </div>
      </div>
    </section>

    <section id="core-tools" class="chapter">
      <div class="chapter-head">
        <span class="chapter-kicker">OPEN-SOURCE AGENT SKILLS · LIVE DYNAMIC CARDS</span>
        <h2>一、套件内 6 大核心工具详情</h2>
        <p class="chapter-desc">完整复刻 GitHub 主页同款动态交互视觉卡片，点击任意卡片进入详情与安装指南，或直接一键复制安装命令。</p>
      </div>
      <div class="showcase-toolbar">
        <div class="filter-pills" data-filter-scope="core-tools" role="group" aria-label="按赛道筛选核心工具">
          <button type="button" class="filter-pill is-active" data-filter-val="all" aria-pressed="true">全部核心工具 <span class="pill-count">6</span></button>
          <button type="button" class="filter-pill" data-filter-val="career" aria-pressed="false">求职全链路 <span class="pill-count">4</span></button>
          <button type="button" class="filter-pill" data-filter-val="creative" aria-pressed="false">AI 创作工具 <span class="pill-count">2</span></button>
        </div>
        <div class="showcase-controls">
          <button type="button" class="ctrl-btn" data-toggle-motion aria-pressed="false">⏸ 暂停动效</button>
        </div>
      </div>
      <div class="showcase-list">
        {''.join(tool_cards)}
      </div>
    </section>

    <section class="chapter">
      <div class="chapter-head">
        <span class="chapter-kicker">HONEST SELECTION GUIDE · ZERO HYPE</span>
        <h2>二、中文 AI 求职 Skill 怎么选？（基于 12 仓历史快照数据的直接结论）</h2>
      </div>
      <div class="card card-gold">
        <ul>
          <li><strong>如果你需要直接生成高颜值、可投递的排版级 PDF 简历</strong>：优先选 <a href="https://github.com/Claycui828/ASu-resume-skills" target="_blank" rel="noopener noreferrer">Claycui828/ASu-resume-skills</a>（高密度技术履历 + 事实审计）、<a href="https://github.com/KevinYoung-Kw/vibe-resume-skill" target="_blank" rel="noopener noreferrer">KevinYoung-Kw/vibe-resume-skill</a>（12 套 HTML/PDF 视觉模板）或 <a href="https://github.com/StoneLL1/resume-builder" target="_blank" rel="noopener noreferrer">StoneLL1/resume-builder</a>（RenderCV 模板）。<strong>注意：我们自家的 <code>jd-resume-match</code> 不做 PDF 简历视觉排版（D3 维度得 0 分）。</strong></li>
          <li><strong>如果你需要在投递前核对简历与 JD 的证据缺口、拿到可复算的客观匹配分且严防 AI 编造经历</strong>：使用本套件的 <a href="{SITE_BASE}/tools/jd-resume-match/">ouxxyy/jd-resume-match</a>（带确定性算分脚本、行号证据引用与本地 MCP Server）。</li>
          <li><strong>如果你需要跨 BOSS直聘/猎聘/脉脉等 5 大平台筛出带来源链接的投递短名单</strong>：使用本套件的 <a href="{SITE_BASE}/tools/job-search/">ouxxyy/job-search</a>。</li>
          <li><strong>如果你需要按目标 JD 练习经历面试追问、看引用自己原话的五维反馈</strong>：使用本套件的 <a href="{SITE_BASE}/tools/ai-interviewer/">ouxxyy/ai-interviewer</a>。</li>
          <li><strong>如果你在接 Offer 前需要核查签约主体、加班口碑与三类公司预警</strong>：使用本套件的 <a href="{SITE_BASE}/tools/sherlock-company/">ouxxyy/sherlock-company</a>。</li>
        </ul>
        <p>
          <a class="btn btn-gold btn-sm" href="{SITE_BASE}/benchmark/">👉 查看完整 12 仓横评对比表、评测方法论与 CSV 原始数据下载</a>
          <a class="btn btn-sm" href="{SITE_BASE}/integrations/claude-code-codex-cursor/">🔌 Claude Code / Codex / Cursor 多宿主接入指南</a>
          <a class="btn btn-sm" href="{SITE_BASE}/alternatives/open-source-ai-career-tools/">⚖️ 付费 AI 求职工具开源替代与不适用边界</a>
          <a class="btn btn-sm" href="{SITE_BASE}/en/benchmark/">🌐 English 12-Repo Benchmark</a>
        </p>
      </div>
    </section>

    <section class="chapter">
      <div class="chapter-head">
        <span class="chapter-kicker">PUBLIC BENCHMARK DATASET · CC BY 4.0</span>
        <h2>三、附：《中文 AI 求职 Skill 公开横评》v0.1 核心总表</h2>
      </div>
      {table_html}
    </section>

    <section class="chapter">
      <div class="chapter-head">
        <span class="chapter-kicker">FREQUENTLY ASKED QUESTIONS · SCHEMA SYNCED</span>
        <h2>四、高频细分问答与选型速查（FAQ · 与页面 Schema 同源）</h2>
      </div>
      {render_faq_details(INDEX_FAQS)}
      <div class="card" style="margin-top:16px;">
        <p><strong>全球开发者与完整情报入口：</strong>阅读英文套件文档与公开横评请访问 <a href="{SITE_BASE}/en/">Ouba Classmate English Hub</a> 与 <a href="{SITE_BASE}/en/radar/">English Career Radar</a>；浏览雷达全部二级频道可前往 <a href="{SITE_BASE}/radar/employers/">雇主在招目录</a>、<a href="{SITE_BASE}/radar/topics/">14 大职场主题</a>、<a href="{SITE_BASE}/radar/policies/">国家重点政策传导</a>、<a href="{SITE_BASE}/radar/agent/">Agent 开放接口</a> 与 <a href="{SITE_BASE}/pricing.md">透明定价说明</a>。</p>
      </div>
    </section>
    """

    index_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "SoftwareApplication",
                "name": "ouba-classmate 中文求职与创作 Agent Skills 套件",
                "applicationCategory": "DeveloperApplication",
                "operatingSystem": "macOS, Linux, Windows",
                "url": SUITE_URL,
                "downloadUrl": SUITE_URL,
                "dateModified": BUILD_DATE,
                "author": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": "https://github.com/ouxxyy"},
                "description": "万元求职私教与付费改简历的 MIT 开源平替：一行安装的中文求职 Agent Skills 套件（岗位搜索/简历匹配/面试陪练/查公司）及《中文 AI 求职 Skill 公开横评》数据集。",
            },
            faq_schema_node(INDEX_FAQS),
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "欧八同学 (ouba-classmate)", "item": f"{SITE_BASE}/"},
                ],
            },
        ],
    }
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    write_guarded_html(
        DOCS_DIR / "index.html",
        "index",
        layout(
            "AI职场雷达｜职场事件、雇主招聘异动与明薪行情",
            "阅读最近一期双评精选，追踪雇主招聘条件的变化，按城市和赛道查看有来源的明薪岗位。",
            "",
            index_body + directory,
            index_ld,
            og_image=f"{SITE_BASE}/assets/og-main.png",
            hreflangs=[
                ("zh-CN", f"{SITE_BASE}/"),
                ("en", f"{SITE_BASE}/en/"),
                ("x-default", f"{SITE_BASE}/"),
            ],
        ),
    )

    # 2. docs/benchmark/index.html
    bench_quotable = render_quotable_box(
        f"12 个仓库资料比较 · 6 维 12 分制 · 3 组合成用例（仅运行自家评分器） · 采样 {BENCH_SAMPLE_DATE} / 更新 {BUILD_DATE}",
        [
            "第 1 梯队（≥9/12 分）：Claycui828/ASu-resume-skills（10 分，排版首选）、ouxxyy/jd-resume-match（10 分，可复算算分首选）、job-search（10 分）、ai-interviewer（10 分）、StoneLL1/resume-builder（9 分）。",
            "核心差异：自家工具强在 D1 原文行号证据引用（2/2）与 D2 确定性公式复算（2/2）；外部竞品强在 D3 视觉 PDF 简历导出（2/2）。",
            "利益相关与短板披露：自家 4 仓均在 D3 PDF 排版维度得 0 分，且 jd-resume-match 不支持中文 CID 字体 PDF 直接解码。",
        ],
    )

    bench_body = f"""
    <div class="card">
      <span class="badge">Dataset · CC BY 4.0 · API 采样：{BENCH_SAMPLE_DATE} · 更新日期：{BUILD_DATE}</span>
      <h1>《中文 AI 求职 Skill 公开横评》v0.1 数据集与可复现报告</h1>
      {render_hero_visual_card("ouba-classmate", "ouba-classmate · 12 仓中文 AI 求职 Skill 公开横评", "CC BY 4.0 开放数据 · 6 维 12 分制 · 利益相关与 D3 短板全透明", SUITE_URL + "/tree/main/benchmark", eager=True)}
      {bench_quotable}
      <p>本页面提供 GitHub 上 12 个主流中英文求职与简历类 Agent Skills 的结构化公开资料对比数据。所有仓库元数据（Star 数、脚本数、模板数、单测状态）均于 <strong>{BENCH_SAMPLE_DATE} 通过 GitHub REST API 实测核验</strong>，三组合成用例记录仅调用自家的确定性评分器，不是 12 个工具逐一运行的对照实验；总分为历史资料的维护者赋分。</p>
      <div class="action-bar">
        <a class="btn-star" data-action="star" href="{SUITE_URL}" target="_blank" rel="noopener noreferrer">★ Star 收藏横评样例和开源工具</a>
        <a class="btn-pill is-gold" href="{SUITE_URL}/blob/main/benchmark/results.csv" target="_blank" rel="noopener noreferrer">下载原始 CSV</a>
        <a class="btn-pill" href="{SUITE_URL}/blob/main/benchmark/METHOD.md" target="_blank" rel="noopener noreferrer">完整评分标准 (METHOD.md)</a>
        <a class="btn-pill" href="{SUITE_URL}/tree/main/benchmark/cases" target="_blank" rel="noopener noreferrer">3 组合成测试简历与 JD</a>
        <a class="btn-pill" href="{SITE_BASE}/#career-radar">30 秒在线职业战力诊断 →</a>
        <a class="btn-pill" href="{SITE_BASE}/tools/jd-resume-match/">简历与 JD 证据匹配详情</a>
      </div>
    </div>

    <h2>一、利益冲突披露与自家项目短板说明（COI Disclosure）</h2>
    <div class="card">
      <ol>
        <li><strong>发起方利益相关声明</strong>：本横评由 <code>ouxxyy/ouba-classmate</code> 作者本人发起并维护。表中带有 <code>自家·利益相关</code> 标签的 4 个项目（<code>jd-resume-match</code>、<code>job-search</code>、<code>ai-interviewer</code>、<code>sherlock-company</code>）均为本人开发。</li>
        <li><strong>公开自家项目输掉的维度</strong>：在 <strong>D3（可投递 PDF 简历排版与多套视觉模板）</strong> 维度上，自家全部 4 个项目得分均为 <strong>0 分</strong>，明确输给 <a href="https://github.com/Claycui828/ASu-resume-skills" target="_blank" rel="noopener noreferrer">Claycui828/ASu-resume-skills</a>、<a href="https://github.com/wangyafu/resume-skills" target="_blank" rel="noopener noreferrer">wangyafu/resume-skills</a>、<a href="https://github.com/StoneLL1/resume-builder" target="_blank" rel="noopener noreferrer">StoneLL1/resume-builder</a> 与 <a href="https://github.com/KevinYoung-Kw/vibe-resume-skill" target="_blank" rel="noopener noreferrer">KevinYoung-Kw/vibe-resume-skill</a>。此外，<code>jd-resume-match</code> 对中文 CID 字体 PDF 不做内置解码。</li>
        <li><strong>被动申诉与复测机制</strong>：任何被评仓库作者或读者如对某项分数存疑，均可在 <a href="{SUITE_URL}/issues" target="_blank" rel="noopener noreferrer">ouxxyy/ouba-classmate/issues</a> 提交复测请求。</li>
      </ol>
    </div>

    <h2>二、12 个求职与简历 Skill 六维资料比较表（v0.1）</h2>
    {table_html}

    <h2>三、六大评分维度口径（每项 0–2 分，满分 12 分）</h2>
    <div class="card">
      <ul>
        <li><strong>D1 证据引用与反幻觉门禁</strong>：0分=无引用约束；1分=仅口头 Prompt 提醒；2分=强制绑定原文行号/段落或 Claim Ledger 且有脚本核验。</li>
        <li><strong>D2 评分与逻辑可复算性</strong>：0分=纯 Prompt 无脚本或 LLM 主观打分；1分=含辅助脚本但核心判断仍波动；2分=由确定性代码公式计算，同输入必得同分。</li>
        <li><strong>D3 可投递 PDF 简历排版与视觉模板</strong>：0分=不导出排版级 PDF 简历；1分=单一基础导出；2分=内置多套专业 HTML/PDF/RenderCV 视觉模板与版式控制。</li>
        <li><strong>D4 隐私保护与脱敏机制</strong>：0分=流向不明；1分=声明本地运行；2分=本地运行且内置 PII 脱敏扫描或显式数据告知页。</li>
        <li><strong>D5 中文求职生态适配度</strong>：0分=仅英文；1分=基础中文支持；2分=深度适配国内招聘平台、中文 JD 话术与中国职场追问。</li>
        <li><strong>D6 工程完备度与一键可安装性</strong>：0分=单文件无规范；1分=标准 SKILL.md；2分=标准 SKILL.md + 自动化单测 + 插件/MCP/CLI 入口。</li>
      </ul>
    </div>

    <h2>四、按岗位与求职阶段怎么选？（求职人群选型矩阵）</h2>
    <div class="card">
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>适用人群与阶段</th>
              <th>核心求职痛点</th>
              <th>推荐组合方案</th>
              <th>快速上手入口</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>产品经理 / AI PM</strong></td>
              <td>简历易写空话；压力面常被问方案 B 与 ROI 护栏</td>
              <td><code>jd-resume-match</code> + <code>ai-interviewer</code> + <code>mystery-skill</code></td>
              <td><a href="https://albertou.redboook.cn/tools/resume-jd-check.html?utm_source={benchmark_source}&amp;utm_medium=benchmark&amp;utm_content=pages_zh">对照简历和 JD 的关键词</a> · <a href="https://interview.redboook.cn/?practice=ai-pm-cost&amp;lang=zh&amp;utm_source={benchmark_source}&amp;utm_medium=benchmark&amp;utm_content=pages_zh">练 AI 产品成本与 ROI 追问</a><br><code>npx skills add ouxxyy/ouba-classmate</code></td>
            </tr>
            <tr>
              <td><strong>后端 / 架构 / 全栈研发</strong></td>
              <td>只列技术栈缺个人定位；怕外包合同主体与隐形加班坑</td>
              <td><code>jd-resume-match</code>（本地 MCP）+ <code>sherlock-company</code></td>
              <td><a href="https://albertou.redboook.cn/tools/company-check.html?utm_source={benchmark_source}&amp;utm_medium=benchmark&amp;utm_content=pages_zh">勾选 Offer 疑点，整理给 HR 的追问</a><br><code>uvx --from "git+https://github.com/ouxxyy/jd-resume-match#subdirectory=mcp" jd-resume-match-mcp</code></td>
            </tr>
            <tr>
              <td><strong>数据分析 / 算法工程</strong></td>
              <td>容易被追问基线分母与因果归因；需评估岗位 AI 替代风险</td>
              <td><code>jd-resume-match</code> + <code>mbai</code></td>
              <td><a href="https://albertou.redboook.cn/tools/ai-replaceability.html?utm_source={benchmark_source}&amp;utm_medium=benchmark&amp;utm_content=pages_zh">用四道题自评工作任务的 AI 不可替代性</a><br><a href="{SITE_BASE}/#career-radar">30秒职业战力与证据检测 →</a></td>
            </tr>
            <tr>
              <td><strong>应届生春招 / 跨行转岗</strong></td>
              <td>不懂 JD 黑话；海投缺规划；需要真题模拟与高颜值 PDF</td>
              <td><code>job-search</code> + <code>ai-interviewer</code>（<code>seasonal/</code>）+ <code>ASu-resume-skills</code></td>
              <td><a href="https://interview.redboook.cn/?utm_source={benchmark_source}&amp;utm_medium=benchmark&amp;utm_content=pages_zh">用自己的经历练一场面试</a><br><a href="{SUITE_URL}/blob/main/radar/README.md" target="_blank" rel="noopener noreferrer">查看 2026 求职防身情报库 →</a></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <h2>五、🏅 上榜项目官方认证徽章（Badge 一键嵌入）</h2>
    <div class="card">
      <p>所有在《中文 AI 求职 Skill 公开横评》中完成实测核验或取得单项/总分领先的开源仓库，均可将以下 SVG 认证徽章免费嵌入各自仓库的 <code>README.md</code> 首屏：</p>
      <ul>
        <li><strong>总分第一梯队（≥ 9/12）认证徽章</strong>：<br><code>[![Chinese AI Career Benchmark Top Tier](https://raw.githubusercontent.com/ouxxyy/ouba-classmate/main/assets/badges/benchmark-top-tier.svg)](https://github.com/ouxxyy/ouba-classmate/tree/main/benchmark)</code></li>
        <li><strong>D3 PDF 简历排版满分（2/2）认证徽章</strong>：<br><code>[![Chinese AI Career Benchmark PDF Leader](https://raw.githubusercontent.com/ouxxyy/ouba-classmate/main/assets/badges/benchmark-pdf-leader.svg)](https://github.com/ouxxyy/ouba-classmate/tree/main/benchmark)</code></li>
        <li><strong>v0.1 历史快照数据集核验徽章</strong>：<br><code>[![Chinese AI Career Benchmark Verified](https://raw.githubusercontent.com/ouxxyy/ouba-classmate/main/assets/badges/benchmark-verified.svg)](https://github.com/ouxxyy/ouba-classmate/tree/main/benchmark)</code></li>
      </ul>
    </div>

    <h2>六、横评口径与选型高频长尾问答（FAQ）</h2>
    {render_faq_details(BENCH_FAQS)}
    """

    bench_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Dataset",
                "name": "中文 AI 求职 Skill 公开横评数据集 (v0.1)",
                "description": "12 个主流中英文 AI 求职与简历 Agent Skills 在证据引用、可复算性、PDF 排版、隐私保护、中文生态与可安装性六个维度的公开资料对比数据。",
                "url": f"{SITE_BASE}/benchmark/",
                "sameAs": f"{SUITE_URL}/tree/main/benchmark",
                "license": "https://creativecommons.org/licenses/by/4.0/",
                "dateModified": BUILD_DATE,
                "creator": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": SUITE_URL},
                "distribution": [
                    {
                        "@type": "DataDownload",
                        "encodingFormat": "text/csv",
                        "contentUrl": "https://raw.githubusercontent.com/ouxxyy/ouba-classmate/main/benchmark/results.csv",
                    }
                ],
            },
            faq_schema_node(BENCH_FAQS),
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "ouba-classmate 套件首页", "item": f"{SITE_BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "公开横评数据 (v0.1)", "item": f"{SITE_BASE}/benchmark/"},
                ],
            },
        ],
    }
    write_guarded_html(
        DOCS_DIR / "benchmark" / "index.html",
        "benchmark",
        layout(
            "《中文 AI 求职 Skill 公开横评》v0.1 数据表与评测方法｜ouba-classmate",
            "12 个主流中英文求职与简历 Agent Skills 公开资料对比表（含证据引用、可复算性、PDF 排版模板、隐私脱敏等 6 大维度与 CSV 原始数据下载）。",
            "benchmark/",
            bench_body + english_benchmark,
            bench_ld,
            og_image=f"{SITE_BASE}/assets/og-benchmark.png",
            hreflangs=[
                ("zh-CN", f"{SITE_BASE}/benchmark/"),
                ("en", f"{SITE_BASE}/en/benchmark/"),
                ("x-default", f"{SITE_BASE}/benchmark/"),
            ],
        ),
    )

    # 3. docs/tools/<slug>/index.html (6 pages)
    urls = [f"{SITE_BASE}/", f"{SITE_BASE}/benchmark/"]
    for t in TOOLS_DETAIL:
        lt_rows = "".join(
            f"<tr><td><strong>{html.escape(seg)}</strong></td><td>{html.escape(out)}</td><td><code>{html.escape(cmd)}</code></td></tr>"
            for seg, out, cmd in t["long_tail_matrix"]
        )
        siblings = "".join(
            f'<a href="{SITE_BASE}/tools/{other["slug"]}/">{html.escape(other["short_name"])}</a>'
            for other in TOOLS_DETAIL
            if other["slug"] != t["slug"]
        )
        t_quotable = render_quotable_box(t["quotable_stats"], t["essentials_30s"])
        t_hero_card = render_hero_visual_card(
            t["slug"],
            t["short_name"] + " · " + t["slug"],
            t["summary"],
            t["repo_url"],
            eager=True,
        )
        t_body = f"""
        <div class="card">
          <span class="badge">ouba-classmate 套件核心组件 · 更新于 {TOOL_PAGE_DATE}</span>
          <h1>{html.escape(t['title'])}</h1>
          {example(t["slug"])}
{worksheet(t["slug"])}
          {t_hero_card}
          {t_quotable}
          <div class="action-bar">
            <a class="btn-star" href="{SUITE_URL}" target="_blank" rel="noopener noreferrer" data-action="star">★ 查看合集与其他安装方式</a>
            <button type="button" class="btn-pill is-gold" data-copy-cmd="{html.escape(t['install_cmd'], quote=True)}">📋 一键复制安装命令</button>
            <a class="btn-pill" href="{t['repo_url']}" target="_blank" rel="noopener noreferrer">查看组件源码仓 ({t['slug']})</a>
            <a class="btn-pill" href="{SITE_BASE}/benchmark/">查看 12 仓公开横评对比</a>
          </div>
        </div>

        <h2>适用场景</h2>
        <div class="card"><p>{html.escape(t['scenario'])}</p></div>

        <h2>按使用场景选择入口</h2>
        <div class="card">
          <div class="table-wrap">
            <table>
              <thead>
                <tr><th>目标人群 × 具体痛点</th><th>本工具交付效果</th><th>推荐执行入口</th></tr>
              </thead>
              <tbody>{lt_rows}</tbody>
            </table>
          </div>
        </div>

        <h2>安装与首次使用</h2>
        <pre><code>{html.escape(t['install_cmd'])}</code></pre>
        <p><a href="{t['repo_url']}#quick-start" target="_blank" rel="noopener noreferrer">打开项目的使用说明与示例</a></p>

        <h2>能力边界与诚实说明</h2>
        <div class="card"><p>{html.escape(t['boundaries'])}</p></div>

        <h2>高频常见问题（FAQ）</h2>
        {render_faq_details(t["faqs"])}

        <h2>套件兄弟组件与公开横评导航</h2>
        <div class="card">
          <div class="sibling-nav">
            <a href="{SITE_BASE}/">套件首页与 30 秒诊断</a>
            <a href="{SITE_BASE}/benchmark/">12 仓公开横评总表</a>
            <a href="{SITE_BASE}/integrations/claude-code-codex-cursor/">多宿主集成指南</a>
            <a href="{SITE_BASE}/alternatives/open-source-ai-career-tools/">付费工具开源替代对比</a>
            <a href="{SITE_BASE}/tools/mbai/">AI 不可替代自评 (mbai)</a>
            <a href="{SITE_BASE}/tools/Attention/">ActivityWatch 专注看板</a>
            <a href="{SITE_BASE}/tools/postapp/">本地坐姿提醒 (postapp)</a>
            <a href="{SITE_BASE}/tools/mystery-skill/">职场思维模型</a>
            {siblings}
          </div>
        </div>
        """
        tool_url = f"{SITE_BASE}/tools/{t['slug']}/"
        t_ld = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "SoftwareApplication",
                    "name": t["title"],
                    "applicationCategory": "DeveloperApplication",
                    "operatingSystem": "macOS, Linux, Windows",
                    "url": tool_url,
                    "codeRepository": t["repo_url"],
                    "license": "https://opensource.org/license/mit",
                    "dateModified": TOOL_PAGE_DATE,
                    "description": t["summary"],
                    "author": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": "https://github.com/ouxxyy"},
                },
                faq_schema_node(t["faqs"]),
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "ouba-classmate 套件首页", "item": f"{SITE_BASE}/"},
                        {"@type": "ListItem", "position": 2, "name": t["short_name"], "item": tool_url},
                    ],
                },
            ],
        }
        write_guarded_html(
            DOCS_DIR / "tools" / t["slug"] / "index.html",
            t["slug"],
            layout(
                f"{t['title']}｜ouba-classmate 套件",
                t["summary"],
                f"tools/{t['slug']}/",
                t_body,
                t_ld,
            ),
        )
        urls.append(tool_url)

    # 3.4 新增高意图 GEO 发布者实体页：多宿主集成页（E 类）与开源替代选型页（H 类）
    integration_faqs = [
        {
            "q": "Claude Code、Codex、Cursor 分别用哪条命令安装 ouba-classmate？",
            "a": "三者均支持统一 CLI 一键安装：`npx skills add ouxxyy/ouba-classmate`（或按需安装单个子技能，如 `--skill jd-resume-match`）。若需在支持 MCP 的客户端直接调用确定性简历匹配评分，可运行 `uvx --from \"git+https://github.com/ouxxyy/jd-resume-match#subdirectory=mcp\" jd-resume-match-mcp`。",
        },
        {
            "q": "接入这些 Agent Skills 需要额外交会员费或配置 API Key 吗？",
            "a": "所有 Skill 代码均为 MIT 开源（0 元）。本地运行复用你当前宿主（Claude Code / Codex / Cursor）的模型额度；无需安装时也可直接使用在线站：interview.redboook.cn 默认免注册免 Key 每天免费 8 场（支持免麦克风文字作答），albertou.redboook.cn 三个自测工具纯浏览器本地计算。",
        },
        {
            "q": "接入后我的个人简历和聊天记录会被上传到第三方吗？",
            "a": "本地安装的 Skill 与 `jd-resume-match-mcp` 仅在你的本地工作区读取你主动指定的文件，数据发往你所选的宿主模型接口，不经过作者服务器；使用在线托管面试站时，必要材料与回答仅发送给当前推理模型（默认站方免费通道或可选自备百炼 Key），可随时按场次删除历史。",
        },
        {
            "q": "哪些场景不适合使用这套多宿主 Skills？",
            "a": "不适合希望一键自动批量海投招聘平台、需要直接导出精美视觉排版 PDF 简历（自家工具 D3 排版维得 0 分），或希望获得“包过/必拿 Offer”承诺的用户。",
        },
    ]
    integration_quotable = render_quotable_box(
        f"核查日期：{BUILD_DATE} · MIT 开源（0 元） · 覆盖 Claude Code / Codex / Cursor / MCP · 在线站免 Key 每日 8 场",
        [
            "直接结论：通过一条 `npx skills add ouxxyy/ouba-classmate` 命令即可把中文岗位筛选、JD 简历行号核验、经历模拟面试与 Offer 前公司背调 4 步流接入 Claude Code、Codex 与 Cursor，无需额外订阅费；不愿配置命令行时可直接用免费在线版。",
            "数据流向清晰：本地 Skill 与 `jd-resume-match-mcp` 仅处理本地文本且不经过作者服务器；在线面试站提供免 Key 与免麦克风文字降级。",
            "诚实边界：不支持全自动代投，不做视觉 PDF 简历排版，任何输出均不构成录用或薪资保证。",
        ],
    )
    integration_body = f"""
    <div class="card">
      <span class="badge">多宿主集成指南（Integration） · 核查与更新日期：{BUILD_DATE}</span>
      <h1>Claude Code / Codex / Cursor 接入中文求职与创作 Agent Skills 完整指南</h1>
      {integration_quotable}
      <div class="action-bar">
        <button type="button" class="btn-pill is-gold" data-copy-cmd="npx skills add ouxxyy/ouba-classmate">📋 复制一键全套安装命令</button>
        <a class="btn-pill" href="{SITE_BASE}/alternatives/open-source-ai-career-tools/">查看付费工具开源替代对比</a>
        <a class="btn-pill" href="{SITE_BASE}/benchmark/">查看中文 12 仓横评</a>
        <a class="btn-pill" href="{SITE_BASE}/en/benchmark/">Read English Benchmark</a>
      </div>
    </div>

    <h2>一、接入后可自动化的 4 类核心任务</h2>
    <div class="card">
      <div class="table-wrap">
        <table>
          <thead><tr><th>宿主 / 生态工具</th><th>接入方式</th><th>可自动完成的任务</th><th>权限与数据流向</th></tr></thead>
          <tbody>
            <tr><td><strong>Claude Code / Codex / Cursor</strong></td><td><code>npx skills add ouxxyy/ouba-classmate</code></td><td>岗位筛选短名单、简历 vs JD 行号证据核验、文字深挖模拟面试、Offer 前公司三类预警</td><td>仅读取当前工作区指定文本，经宿主模型接口推理，不经作者中转</td></tr>
            <tr><td><strong>MCP 客户端（Claude Desktop / Cursor 等）</strong></td><td><code>uvx --from "git+https://github.com/ouxxyy/jd-resume-match#subdirectory=mcp" jd-resume-match-mcp</code></td><td>本地确定性复算简历与 JD 匹配分，逐行标注 L1..Ln 证据与缺口</td><td>纯本地 Python 进程计算，无外部上传</td></tr>
            <tr><td><strong>免安装在线语音/文字面试站</strong></td><td>打开 <a href="{INTERVIEW_SITE_BASE}/?utm_source=oubacareer&amp;utm_medium=integration">interview.redboook.cn</a></td><td>免费中英文语音模拟面试（每访客每日 8 场、免 Key、支持免麦克风文字降级）</td><td>材料与回答仅用于当次推理，按访客隔离，支持手动删除</td></tr>
            <tr><td><strong>创作与专注生态（Kling / Seedance / ActivityWatch）</strong></td><td>对应子仓 <a href="{SITE_BASE}/tools/storyboard-scavenger/">分镜</a> · <a href="{SITE_BASE}/tools/codex-gif-video/">69 风格 GIF/MP4</a> · <a href="{SITE_BASE}/tools/Attention/">ActivityWatch 看板</a></td><td>逐镜头连续提示词、循环 GIF/静音 MP4、本地专注与任务切换统计</td><td>均遵循 MIT 许可与本地优先原则，详见各子仓说明</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <h2>二、3 步完成接入与首次验收</h2>
    <div class="card">
      <ol>
        <li><strong>安装技能套件</strong>：在终端执行 <code>npx skills add ouxxyy/ouba-classmate</code>，或执行 <code>npx skills add ouxxyy/ouba-classmate --list</code> 先查看各子技能真实安装名。</li>
        <li><strong>准备最小输入材料</strong>：将目标岗位 JD 原文与本人脱敏简历文本放入工作目录（建议先去掉手机号、身份证号等敏感信息）。</li>
        <li><strong>按步骤触发并核对边界</strong>：先做证据缺口体检（<code>jd-resume-match</code>），再用原话引用模式做深挖追问（<code>ai-interviewer</code> 或 <a href="{INTERVIEW_SITE_BASE}/">在线面试站</a>），最后在接 Offer 前走公司核查清单（<a href="{MAIN_SITE_BASE}/tools/company-check.html">在线核查器</a>）。</li>
      </ol>
    </div>

    <h2>三、明确边界：不支持什么、何时不要用</h2>
    <div class="card">
      <ul>
        <li><strong>不做自动代投</strong>：<code>job-search</code> 只整理带原始来源链接的筛选清单，不绕过招聘网站反爬、不代填表单或自动群投。</li>
        <li><strong>不做视觉 PDF 简历排版</strong>：在 <a href="{SITE_BASE}/benchmark/">12 仓公开横评</a> 中自家工具 D3 排版维得 0 分；需要排版请搭配专业模板仓库。</li>
        <li><strong>不保证面试通过或涨薪幅度</strong>：所有评分、追问与预警仅作证据复盘参考。</li>
      </ul>
    </div>

    <h2>四、多宿主集成常见问题（FAQ）</h2>
    {render_faq_details(integration_faqs)}
    """
    integration_url = f"{SITE_BASE}/integrations/claude-code-codex-cursor/"
    integration_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "TechArticle",
                "headline": "Claude Code / Codex / Cursor 接入中文求职与创作 Agent Skills 完整指南",
                "url": integration_url,
                "dateModified": BUILD_DATE,
                "author": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": "https://github.com/ouxxyy"},
                "description": "一条命令将中文求职、简历匹配、模拟面试与公司核查 Agent Skills 及 MCP 接入 Claude Code、Codex 与 Cursor，含数据流向、隐私与不适用边界。",
            },
            faq_schema_node(integration_faqs),
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "套件首页", "item": f"{SITE_BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "多宿主集成指南", "item": integration_url},
                ],
            },
        ],
    }
    write_guarded_html(
        DOCS_DIR / "integrations" / "claude-code-codex-cursor" / "index.html",
        "integrations-claude-code-codex-cursor",
        layout(
            "Claude Code / Codex / Cursor 接入中文求职 Agent Skills 指南｜ouba-classmate",
            "一条命令将 MIT 开源中文求职与创作 Agent Skills（简历核验/模拟面试/公司背调/MCP）接入 Claude Code、Codex 与 Cursor，附数据流向与能力边界。",
            "integrations/claude-code-codex-cursor/",
            integration_body,
            integration_ld,
        ),
    )
    urls.append(integration_url)

    alt_faqs = [
        {
            "q": "免费开源方案真的能替代付费 AI 简历和模拟面试会员吗？",
            "a": "在“对照 JD 找真实证据缺口、防 AI 编造经历、练中文大厂深挖追问、核查公司背景”四个高频环节，ouba-classmate（MIT 开源）与免费在线站 interview.redboook.cn（每访客每日免费 8 场免 Key）已可直接替代常规付费订阅；但如果你核心需求是精美 PDF 视觉排版或 1 对 1 行业专家人工辅导，开源工具不能直接替代。",
        },
        {
            "q": "直接把简历和 JD 发给通用 ChatGPT 或豆包，和用专用开源工具有什么区别？",
            "a": "通用聊天 AI 往往容易替你润色编造没做过的经历，且每次打分标准漂移；ouba-classmate 的 `jd-resume-match` 采用确定性评分脚本并强制绑定原简历行号（L1..Ln），`ai-interviewer` 强制引用你口述的原话做 5 维点评并支持语音与文字降级练习。",
        },
        {
            "q": "这份对比表的核查日期与客观依据是什么？",
            "a": f"对比口径核查于 {BUILD_DATE}，开源仓库能力数据直接对应本站点公开的 CC BY 4.0 《中文 AI 求职 Skill 公开横评》数据集（/benchmark/ 与 /en/benchmark/），明确披露自家工具在 PDF 排版维度得 0 分的短板。",
        },
    ]
    alt_quotable = render_quotable_box(
        f"核查日期：{BUILD_DATE} · 4 类主流方案诚实对比 · 明确披露不适用边界 · 关联 12 仓 CC BY 4.0 公开横评",
        [
            "直接结论：如果你不想为按月订阅的 AI 简历/面试会员买单，且更在意“不编造经历、可复算匹配分、中文大厂追问与数据可控”，MIT 开源套件 ouba-classmate 与免费在线站（interview.redboook.cn 每日 8 场免 Key）是现成替代方案。",
            "诚实互补原则：需要精美视觉 PDF 排版请选 ASu-resume-skills / vibe-resume-skill / resume-builder；需要英文母语海外求职可配合英文面试平台；需要针对复杂履历的个性化职业策略判断，可先免费自测后再评估人工 1v1 咨询。",
            "透明度声明：本站由 ouba-classmate 作者维护，明确列出自家方案不是最佳选择的 4 种情况。",
        ],
    )
    alt_body = f"""
    <div class="card">
      <span class="badge">诚实替代与选型（Alternatives） · 核查与更新日期：{BUILD_DATE}</span>
      <h1>付费 AI 简历与模拟面试工具的免费开源替代方案（2026 实测选型）</h1>
      {alt_quotable}
      <div class="action-bar">
        <a class="btn-star" href="{INTERVIEW_SITE_BASE}/?utm_source=oubacareer&amp;utm_medium=alternatives">免费体验中文语音/文字模拟面试（免 Key 8 场/天）</a>
        <a class="btn-pill" href="{SITE_BASE}/integrations/claude-code-codex-cursor/">查看 Claude Code / Cursor 接入指南</a>
        <a class="btn-pill" href="{SITE_BASE}/benchmark/">查看中文 12 仓横评</a>
        <a class="btn-pill" href="{SITE_BASE}/en/benchmark/">Open English Benchmark (12 Repos)</a>
      </div>
    </div>

    <h2>一、求职者寻找付费 AI 工具替代方案的 3 个真实痛点</h2>
    <div class="card">
      <ul>
        <li><strong>订阅成本高且按次收费不透明</strong>：跳槽往往集中在 1–2 个月，包年或高额次数包性价比偏低。</li>
        <li><strong>通用 AI 爱编造数据与经历</strong>：自动润色出一堆自己没做过的指标，面试官一追问就露馅。</li>
        <li><strong>海外面试工具偏英文泛问题</strong>：缺少针对国内互联网/AI 岗位“成本、评测、业务归因、团队协作”的连环追问。</li>
      </ul>
    </div>

    <h2>二、主流替代方案客观对比表（核查日期：{BUILD_DATE}）</h2>
    <div class="card">
      <div class="table-wrap">
        <table>
          <thead><tr><th>对比维度</th><th>ouba-classmate + 在线免费站</th><th>直接用通用聊天 AI（ChatGPT / 豆包等）</th><th>开源 PDF 简历排版仓库（如 ASu / RenderCV）</th><th>海外英文模拟面试平台（如 Interview Warmup / Pramp）</th></tr></thead>
          <tbody>
            <tr><td><strong>费用与门槛</strong></td><td>代码 MIT 免费；在线面试站免注册免 Key 每日免费 8 场</td><td>免费版可用，高阶模型常需按月订阅</td><td>开源免费，通常需本地构建环境</td><td>基础练习免费或分层订阅，部分需匹配真人时段</td></tr>
            <tr><td><strong>反编造与可复算</strong></td><td>强：强制绑定原简历行号（L1..Ln）与确定性算分</td><td>弱：需手写长提示词约束，多次打分易漂移</td><td>视具体仓库而定，核心强项在版式</td><td>侧重口语表达与通用回答结构</td></tr>
            <tr><td><strong>中文大厂深挖追问</strong></td><td>强：按真实经历与目标 JD 追问并引用回答原话，支持免麦克风文字降级</td><td>中：需自行设计多轮追问脚本</td><td>不涉及面试追问</td><td>弱：以英文通用题为主</td></tr>
            <tr><td><strong>PDF 视觉排版</strong></td><td><strong>不支持（横评 D3 = 0/2）</strong></td><td>仅生成文本，需手动排版</td><td><strong>对方胜出（横评 D3 = 2/2）</strong></td><td>不涉及简历排版</td></tr>
            <tr><td><strong>数据隐私控制</strong></td><td>本地 Skill/MCP 数据不出本机；在线站可按场删除</td><td>受各平台隐私条款与训练开关约束</td><td>本地构建，隐私可控</td><td>云端托管</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <h2>三、哪些情况下「不适合」选择 ouba-classmate？（必看边界）</h2>
    <div class="card card-gold">
      <ul>
        <li><strong>如果你最紧迫的需求是“一键导出高颜值 PDF 简历”</strong>：不要用 <code>jd-resume-match</code>，请直接使用 <a href="{SITE_BASE}/benchmark/">公开横评</a> 中 D3 满分的开源排版仓库（如 ASu-resume-skills、vibe-resume-skill 或 resume-builder）。</li>
        <li><strong>如果你主攻全英文海外大厂或需要真人母语面试官实时陪练</strong>：海外英文平台或母语模拟伙伴更贴合口音与文化语境。</li>
        <li><strong>如果你期望全自动批量海投简历</strong>：本套件坚持人工核实与精准投递，不提供自动海投外挂。</li>
        <li><strong>如果你的卡点不是工具而是职业路径抉择</strong>：建议先用 <a href="{MAIN_SITE_BASE}/tools/ai-replaceability.html">免费自测工具</a> 摸底，再决定是否需要人工 1v1 深度梳理。</li>
      </ul>
    </div>

    <h2>四、替代选型常见问题（FAQ）</h2>
    {render_faq_details(alt_faqs)}
    """
    alt_url = f"{SITE_BASE}/alternatives/open-source-ai-career-tools/"
    alt_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": "付费 AI 简历与模拟面试工具的免费开源替代方案（2026 实测选型）",
                "url": alt_url,
                "dateModified": BUILD_DATE,
                "author": {"@type": "Person", "name": "欧八同学 (ouxxyy)", "url": "https://github.com/ouxxyy"},
                "description": "客观对比免费开源中文求职工具、通用 AI、开源 PDF 排版仓库与海外英文模拟面试平台，明确列出适用边界与不适合选择的场景。",
            },
            faq_schema_node(alt_faqs),
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "套件首页", "item": f"{SITE_BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "开源替代与选型", "item": alt_url},
                ],
            },
        ],
    }
    write_guarded_html(
        DOCS_DIR / "alternatives" / "open-source-ai-career-tools" / "index.html",
        "alternatives-open-source-ai-career-tools",
        layout(
            "付费 AI 简历与面试工具的免费开源替代方案（2026 对比）｜ouba-classmate",
            "客观对比 ouba-classmate、通用聊天 AI、开源 PDF 简历排版仓库与海外英文面试平台的成本、反编造能力与不适用边界（核查日期 " + BUILD_DATE + "）。",
            "alternatives/open-source-ai-career-tools/",
            alt_body,
            alt_ld,
        ),
    )
    urls.append(alt_url)

    # 3.5 构建英文独立站、AI职场雷达公网版与 59 个 Programmatic SEO 高意图落地页
    if str(ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts"))
    from pseo_and_radar_pages import build_all_extended_pages

    ext_urls, llms_entries = build_all_extended_pages(
        root=ROOT,
        docs_dir=DOCS_DIR,
        site_base=SITE_BASE,
        suite_url=SUITE_URL,
        main_site=MAIN_SITE_BASE,
        interview_site=INTERVIEW_SITE_BASE,
        build_date=BUILD_DATE,
        bench_sample_date=BENCH_SAMPLE_DATE,
        bench_repos=repos,
        layout_fn=layout,
        write_guarded_fn=write_guarded_html,
        quotable_fn=render_quotable_box,
        faq_details_fn=render_faq_details,
        faq_schema_fn=faq_schema_node,
        hero_card_fn=render_hero_visual_card,
        showcase_fn=render_project_showcase,
    )
    urls.extend(ext_urls)

    # 4. sitemap.xml, robots.txt, llms.txt, llms-full.txt, IndexNow key, .nojekyll
    # Omit optional lastmod when the renderer has no authoritative per-page edit timestamp.
    sitemap_items = "\n".join(f"  <url>\n    <loc>{u}</loc>\n  </url>" for u in urls)
    sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{sitemap_items}
</urlset>
"""
    (DOCS_DIR / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    robots_lines = [
        "User-agent: OAI-SearchBot",
        "Allow: /",
        "",
        "User-agent: ChatGPT-User",
        "Allow: /",
        "",
        "User-agent: PerplexityBot",
        "Allow: /",
        "",
        "User-agent: Perplexity-User",
        "Allow: /",
        "",
        "User-agent: Claude-SearchBot",
        "Allow: /",
        "",
        "User-agent: Claude-User",
        "Allow: /",
        "",
        "User-agent: Bingbot",
        "Allow: /",
        "",
        "User-agent: Googlebot",
        "Allow: /",
        "",
        "User-agent: Google-Extended",
        "Allow: /",
        "",
        "User-agent: Applebot-Extended",
        "Allow: /",
        "",
        "User-agent: meta-webindexer",
        "Allow: /",
        "",
        "User-agent: Baiduspider",
        "Allow: /",
        "",
        "User-agent: Sogou web spider",
        "Allow: /",
        "",
        "User-agent: YisouSpider",
        "Allow: /",
        "",
        "User-agent: Bytespider",
        "Allow: /",
        "",
        "User-agent: *",
        "Allow: /",
        "",
        f"Sitemap: {SITE_BASE}/sitemap.xml",
        "",
    ]
    (DOCS_DIR / "robots.txt").write_text("\n".join(robots_lines), encoding="utf-8")

    # 写入高密度引文版 docs/llms.txt 与完整版 docs/llms-full.txt
    llms_concise = f"""# 欧八同学（ouba-classmate）｜中文求职 AI Agent Skills 套件、AI职场雷达与公开横评

> 核心事实摘要（更新于 {BUILD_DATE}）：ouba-classmate 是由 9 年大厂产品经理欧八同学（ouxxyy）维护的 MIT 开源求职与 AI 创作 Agent Skills 套件，支持 Claude Code / Cursor / Codex / MCP 一键安装（`npx skills add ouxxyy/ouba-classmate`、`uvx jd-resume-match-mcp`）。全站共提供 {len(urls)} 个公开页面，涵盖 6 大核心工具、12 仓开源横评数据集（CC BY 4.0）、AI职场雷达实时雇主招聘观测站（{radar_board_count} 个招聘源 {radar_employers} 家雇主 {radar_jobs:,} 在招岗、{radar_salary_jobs:,} 明薪、{radar_feed_items:,} 条职场动态、{radar_topic_count} 大主题与国家政策解读）、15 个大厂经历深挖面试库、15 家科技公司入职前核查清单与 15 套可灵/即梦/Veo/Sora 分镜模板。

## 核心入口与免费在线应用
- 开源主仓（GitHub）：{SUITE_URL}
- 中文套件总览与 30 秒互动体检：{SITE_BASE}/
- English Hub (Global Developers)：{SITE_BASE}/en/
- 免费中英文语音 AI 模拟面试（免 API Key，每天免费 8 场）：{INTERVIEW_SITE_BASE}/
- 免费简历 JD 自检、公司背调、AI 替代自测与 1v1 咨询：{MAIN_SITE_BASE}/
- AI职场雷达公网实时情报站：{SITE_BASE}/radar/ （RSS: {SITE_BASE}/radar/feed.xml ｜ 只读 JSON API: {SITE_BASE}/radar/api/latest.json）
- 《中文 AI 求职 Skill 公开横评》v0.1 数据集：{SITE_BASE}/benchmark/ （English: {SITE_BASE}/en/benchmark/）
- Claude Code / Codex / Cursor 多宿主接入指南：{SITE_BASE}/integrations/claude-code-codex-cursor/
- 付费 AI 求职与面试工具开源替代选型（含不适用边界）：{SITE_BASE}/alternatives/open-source-ai-career-tools/
- 透明定价与免费额度说明（机器可读）：{SITE_BASE}/pricing.md
- AI Agent 资源清单（AgentReady 目录）：{SITE_BASE}/.well-known/ai-catalog.json
- AI职场雷达 OpenAPI 描述：{SITE_BASE}/radar/openapi.json
- 完整页面索引与详尽事实库：{SITE_BASE}/llms-full.txt

## 4 大高频求职与 AI 创作专题库
- [2026 大厂经历深挖模拟面试题库（15 个高频岗位）]({SITE_BASE}/interview-prep/)
- [2026 互联网与 AI 岗位简历 vs JD 证据自检库（10 个岗位）]({SITE_BASE}/resume-check/)
- [2026 入职前查公司与 Offer 客观核查清单（15 家企业）]({SITE_BASE}/company-check/)
- [2026 可灵 Kling / 即梦 Seedance 2.0 / Veo 3 / Sora 2 分镜 Prompt 模板库（15 套）]({SITE_BASE}/storyboard-prompts/)

## 能力边界与许可声明
- 代码采用 MIT 协议开源（子仓以各自 LICENSE 为准），公开横评数据集采用 CC BY 4.0。
- `jd-resume-match` 专注原文行号证据核验与确定性复算，不做视觉 PDF 简历排版（横评 D3=0/2）；AI职场雷达仅展示公开来源摘要与原文链接；所有工具与指南均不构成录用或薪资保证。
"""
    (DOCS_DIR / "llms.txt").write_text(llms_concise, encoding="utf-8")

    llms_full_lines = [llms_concise, "\n## 全站公开页面与事实目录（共 " + str(len(llms_entries)) + " 个扩展专题页）\n"]
    for item in llms_entries:
        llms_full_lines.append(f"- [{item['title']}]({item['url']}): {item['summary']}")
    (DOCS_DIR / "llms-full.txt").write_text("\n".join(llms_full_lines) + "\n", encoding="utf-8")

    # 写入机器可读定价与免费额度声明 /pricing.md（AgentReady 2026 标准）
    pricing_md = f"""# Pricing & Free Tiers — 欧八同学（Ouba Classmate / AI职场雷达）

> Last updated: 2026-12-17 | Canonical site: {SITE_BASE}/

## 1. Open-Source Agent Skills & Local MCP Suite（开源求职与创作套件）
- **Price**: $0 / ¥0 (MIT License for code; CC BY 4.0 for benchmark dataset)
- **Install**: `npx skills add ouxxyy/ouba-classmate` | `uvx jd-resume-match-mcp --self-test`
- **Limits**: Unlimited local runs; zero cloud resume upload for `jd-resume-match` MCP; no account required.
- **Includes**: 8 Agent Skills (`job-search`, `jd-resume-match`, `ai-interviewer`, `sherlock-company`, `mbai`, `storyboard-scavenger`, `codex-gif-video`, `travel-art-album-skill`), 12-repo open benchmark dataset.
- **Repository**: {SUITE_URL}

## 2. AI职场雷达（AI Career Radar Web / RSS / JSON API）
- **Price**: $0 / ¥0 (Public read-only access)
- **Limits**: No login, no API key required for public snapshots.
- **Includes**: Daily & weekly employer hiring briefs, salary observations, RSS feed (`{SITE_BASE}/radar/feed.xml`), read-only JSON API (`{SITE_BASE}/radar/api/latest.json`), OpenAPI spec (`{SITE_BASE}/radar/openapi.json`).

## 3. Free Bilingual Voice AI Mock Interview（欧八免费语音 AI 面试陪练）
- **Price**: $0 / ¥0
- **Hosted Web Quota**: 8 free mock interview sessions per visitor per day at {INTERVIEW_SITE_BASE}/ (no registration, no API key setup).
- **Self-Hosted Quota**: Unlimited sessions under MIT license using your own DashScope / Bailian API key.
- **Includes**: Self-introduction + 3 deep project experience follow-ups, verbatim quote-cited 5-dimension critique, initial vs. retry comparison.

## 4. Free Career Self-Assessment Web Tools（免费求职在线自测三件套）
- **Price**: $0 / ¥0 (No registration)
- **URL**: {MAIN_SITE_BASE}/tools/
- **Includes**: Resume-to-JD keyword & evidence gap checker, pre-offer company due-diligence checklist, task-level AI replaceability self-assessment.

## 5. Community & 1-on-1 Career Advisory（知识星球与 1v1 职业规划咨询）
- **Knowledge Planet Community（知识星球）**: ¥99 / year (annual membership, optional)
- **1-on-1 Career & Salary Negotiation Advisory（1v1 深度咨询）**: ¥399 / hour (optional; users are encouraged to use all free tools and guides first)
- **Booking & Details**: {MAIN_SITE_BASE}/

## Honest Scope & Boundaries（诚实边界说明）
- All tools, datasets, and advisory sessions provide structured methodology, evidence checks, and public-source observations; they do not guarantee job offers, interview passes, or specific salary increases.
"""
    (DOCS_DIR / "pricing.md").write_text(pricing_md, encoding="utf-8")

    # 写入 AgentReady /.well-known/ai-catalog.json 资源清单
    well_known_dir = DOCS_DIR / ".well-known"
    well_known_dir.mkdir(parents=True, exist_ok=True)
    ai_catalog = {
        "schema_version": "1.0",
        "updated_at": "2026-12-17",
        "name": "欧八同学 · Ouba Classmate & AI职场雷达",
        "url": f"{SITE_BASE}/",
        "description": "Open-source AI career Agent Skills suite, zero-upload local MCP resume-JD matcher, bilingual voice mock interview coach, and public employer hiring radar.",
        "author": {
            "name": "欧八同学 (Albert Ou / ouxxyy)",
            "url": f"{MAIN_SITE_BASE}/",
            "github": "https://github.com/ouxxyy",
        },
        "resources": [
            {"type": "llms-txt", "url": f"{SITE_BASE}/llms.txt", "description": "Concise AI discovery index"},
            {"type": "llms-full-txt", "url": f"{SITE_BASE}/llms-full.txt", "description": "Full site facts & page directory"},
            {"type": "pricing", "url": f"{SITE_BASE}/pricing.md", "description": "Structured pricing and free-tier quotas"},
            {"type": "openapi", "url": f"{SITE_BASE}/radar/openapi.json", "description": "AI Career Radar public read-only OpenAPI spec"},
            {"type": "json-api", "url": f"{SITE_BASE}/radar/api/latest.json", "description": "Latest public employer hiring & salary snapshot"},
            {"type": "rss", "url": f"{SITE_BASE}/radar/feed.xml", "description": "AI Career Radar RSS feed"},
            {"type": "mcp-server", "name": "jd-resume-match-mcp", "registry": "https://pypi.org/project/jd-resume-match-mcp/", "command": "uvx jd-resume-match-mcp", "description": "Local zero-upload stdio MCP server for deterministic resume-to-JD matching"},
            {"type": "agent-skills", "name": "ouba-classmate", "repository": SUITE_URL, "install": "npx skills add ouxxyy/ouba-classmate"},
        ],
        "related_sites": [
            "https://oubacareer.com/",
            "https://radar.redboook.cn/",
            "https://albertou.redboook.cn/",
            "https://interview.redboook.cn/",
            "https://redboook.cn/",
            "https://hilingge.redboook.cn/",
        ],
    }
    (well_known_dir / "ai-catalog.json").write_text(
        json.dumps(ai_catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    (DOCS_DIR / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY + "\n", encoding="utf-8")
    (DOCS_DIR / "BingSiteAuth.xml").write_text(
        '<?xml version="1.0"?>\n<users>\n\t<user>C316681443454EF2B581C101745AAB10</user>\n</users>\n',
        encoding="utf-8",
    )
    if GSC_VERIFY_FILE:
        (DOCS_DIR / GSC_VERIFY_FILE).write_text(
            f"google-site-verification: {GSC_VERIFY_FILE}\n", encoding="utf-8"
        )
    if BAIDU_VERIFY_FILE and BAIDU_VERIFY_CONTENT:
        (DOCS_DIR / BAIDU_VERIFY_FILE).write_text(BAIDU_VERIFY_CONTENT, encoding="utf-8")

    # 生成真实 404 战略导流页（noindex，提供 6 个核心转化/工具直达入口）
    page_404 = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex,follow">
  <title>页面未找到（404）｜欧八同学 · AI职场雷达</title>
  <link rel="stylesheet" href="/assets/site.css?v={ASSET_VERSION}">
</head>
<body>
  <main class="container" style="padding:64px 20px;max-width:760px;">
    <div class="card">
      <span class="badge">404 · PAGE NOT FOUND</span>
      <h1>你要找的页面不存在或已迁移</h1>
      <p>请直接前往以下核心入口继续浏览，或切换英文版（English Hub）：</p>
      <ul>
        <li><a href="{SITE_BASE}/">AI职场雷达与开源求职套件首页</a></li>
        <li><a href="{SITE_BASE}/radar/">AI职场雷达实时雇主招聘与明薪行情</a></li>
        <li><a href="{SITE_BASE}/benchmark/">12 仓开源中文 AI 求职工具公开横评</a></li>
        <li><a href="{SITE_BASE}/interview-prep/">15 大热门岗位经历深挖模拟面试题库</a></li>
        <li><a href="{INTERVIEW_SITE_BASE}/">免费中英文语音 AI 面试陪练（每天 8 场免 Key）</a></li>
        <li><a href="{MAIN_SITE_BASE}/">欧八同学 AI 转型咨询与免费求职自测工具</a></li>
        <li><a href="{SITE_BASE}/en/">Ouba Classmate English Hub (Global Developers)</a></li>
      </ul>
    </div>
  </main>
</body>
</html>
"""
    (DOCS_DIR / "404.html").write_text(page_404, encoding="utf-8")
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

    print(f"✔ 已生成 GitHub Pages 站点（共 {len(urls)} 个 HTML 页面 + AI 流量归因 + pricing.md + ai-catalog.json + GSC/Bing/百度验证 + llms-full.txt + sitemap.xml + AI Bot robots.txt）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
