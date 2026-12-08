[![ouxxyy/ouba-classmate MCP server](https://glama.ai/mcp/servers/ouxxyy/ouba-classmate/badges/score.svg)](https://glama.ai/mcp/servers/ouxxyy/ouba-classmate)

# Ouba Classmate — Open-Source AI Career Agent Skills & Local MCP Suite

<p align="center">
  <a href="README.md">🇨🇳 中文文档 (README)</a> ·
  <a href="https://oubacareer.com/en/">🌐 English Docs</a> ·
  <a href="https://oubacareer.com/en/benchmark/">📊 12-Repo Benchmark</a> ·
  <a href="https://interview.redboook.cn/en/">🎙️ Free Voice Mock Interview</a> ·
  <a href="https://oubacareer.com/radar/">📡 Live Career Radar</a> ·
  <a href="https://albertou.redboook.cn/en/">💼 Author &amp; Free Web Tools</a>
</p>

**Ouba Classmate** (`ouxxyy/ouba-classmate`) is an open-source, local-first **Agent Skills & MCP Suite** for **Claude Code, Cursor, Codex, and OpenAI/Anthropic agent hosts**. Built by **Albert Ou (欧八同学)** — 9-year senior PM at NetEase / Sohu — it turns job searching, evidence-based resume matching, voice mock interviews, and pre-offer employer research into reproducible engineering workflows.

---

## ⚡ 1-Command Install

```bash
# Option 1: Claude Code / Cursor / Codex Plugin Marketplace
claude plugin marketplace add ouxxyy/ouba-classmate

# Option 2: Agent Skills CLI (installs all 8 skills)
npx skills add ouxxyy/ouba-classmate

# Option 3: Local Zero-Upload Resume-to-JD MCP Server (Official PyPI package)
uvx jd-resume-match-mcp --self-test
```

---

## 🧰 Core Modules (4-Step Career Pipeline + Creative Tools)

| Module | What It Solves | Live Web / Docs | Install Command |
| :--- | :--- | :--- | :--- |
| **[`jd-resume-match`](https://github.com/ouxxyy/jd-resume-match)** | Deterministic resume-vs-JD matcher citing exact resume lines (`L1..Ln`) with zero hallucination & local stdio MCP Server | [Free Web Checker](https://albertou.redboook.cn/tools/resume-jd-check.html) · [10 Role Checklists](https://oubacareer.com/resume-check/) | `npx skills add ouxxyy/ouba-classmate --skill jd-resume-match` |
| **[`ai-interviewer`](https://github.com/ouxxyy/ai-interviewer)** | Bilingual (EN/ZH) voice AI mock interviewer with 2-level project deep-dive follow-ups & quote-cited 5-dimension scoring | **[Try Free Online (No API Key)](https://interview.redboook.cn/en/)** · [15 Role Question Banks](https://oubacareer.com/interview-prep/) | `npx skills add ouxxyy/ouba-classmate --skill ai-interviewer` |
| **[`job-search`](https://github.com/ouxxyy/job-search)** | Cross-platform job shortlist builder with verifiable source URLs (HTML / Excel / JSON); zero auto-spam | [Tool Guide](https://oubacareer.com/tools/job-search/) | `npx skills add ouxxyy/ouba-classmate --skill job-search` |
| **[`sherlock-company`](https://github.com/ouxxyy/sherlock-company)** | Pre-offer employer due diligence separating verified facts, leads, conflicts & unknowns into an offline HTML dossier | [15 Tech Company Checklists](https://oubacareer.com/company-check/) | `npx skills add ouxxyy/ouba-classmate --skill sherlock-company` |
| **[`mbai`](https://github.com/ouxxyy/mbai)** | Task-level AI Irreplaceability Index & career transition self-assessment | [Free Web Self-Test](https://albertou.redboook.cn/tools/ai-replaceability.html) | `npx skills add ouxxyy/ouba-classmate --skill mbai` |
| **[`storyboard-scavenger`](https://github.com/ouxxyy/storyboard-scavenger)** | 7-element AI video storyboard & prompt workflow for **Kling, Seedance 2.0, Google Veo 3 & OpenAI Sora 2** | [15 Ready-to-Copy Prompt Templates](https://oubacareer.com/storyboard-prompts/) | `npx skills add ouxxyy/ouba-classmate --skill seedance-storyboard` |

---

## 📊 Open Benchmark Dataset (CC BY 4.0)

We maintain an open, reproducible 6-dimension benchmark comparing 12 popular open-source AI career & resume skills across evidence citation (D1), deterministic reproducibility (D2), visual PDF typesetting (D3), privacy (D4), Chinese ecosystem fit (D5), and installability (D6):

- 🌐 Interactive English Benchmark: **[ouxxyy.github.io/ouba-classmate/en/benchmark/](https://oubacareer.com/en/benchmark/)**
- 📁 Raw CSV & Rubric: [`benchmark/results.csv`](benchmark/results.csv) · [`benchmark/METHOD.md`](benchmark/METHOD.md)
- 🤝 **Full COI Disclosure**: Our own `jd-resume-match` intentionally scores `0/2` on visual PDF typesetting (D3). If you need visual PDF templates, pair it with `ASu-resume-skills` or `resume-builder`.

---

## 📡 Live Career Intelligence Radar

Track daily verified employer hiring boards, official labor/salary benchmarks, and curated AI/career news with public RSS and JSON endpoints:

- Portal: **[ouxxyy.github.io/ouba-classmate/radar/](https://oubacareer.com/radar/)**
- RSS Feed: `https://oubacareer.com/radar/feed.xml`
- Read-Only JSON API: `https://oubacareer.com/radar/api/latest.json`

---

## License

Code in this repository is licensed under **MIT** (sub-repositories follow their respective licenses). Public benchmark datasets are licensed under **CC BY 4.0**.
