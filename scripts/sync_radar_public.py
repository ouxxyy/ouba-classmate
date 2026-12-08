#!/usr/bin/env python3
"""从本机职势雷达（127.0.0.1:8790）同步最新脱敏公网数据快照并安全发布至线上。

运行方式：
  uv run --no-project python scripts/sync_radar_public.py                  # 仅导出快照并重新构建 docs/
  uv run --no-project python scripts/sync_radar_public.py --push           # 导出 + 构建 + 校验 + git push + IndexNow 推送
  uv run --no-project python scripts/sync_radar_public.py --push --if-changed  # 定时任务专用：仅在本地雷达有新批次或待推提交时才同步

合规边界：
  - 仅导出公开来源摘要、统计计数、脱敏趋势研判与原始出处链接，不搬运原文全文；
  - 标记为仅限本机研究的 4 个海外 ATS 源仅保留脱敏聚合计数，不公开单条岗位详情。
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SNAPSHOT_PATH = ROOT / "data" / "radar_snapshot.json"
DEFAULT_API_BASE = "http://127.0.0.1:8790"
WORKSPACE_LOG_DIR = ROOT.parent / "logs"
LOCK_FILE = WORKSPACE_LOG_DIR / "radar-sync.lock"
INDEXNOW_STATE_FILE = WORKSPACE_LOG_DIR / "indexnow-hashes.json"
CN_MIRROR_CONFIG = ROOT.parent / "radar-cn-sync.json"
CN_LAST_FP_FILE = WORKSPACE_LOG_DIR / "radar-cn-last-fp.txt"

# 严格遵循职势雷达本地手册：仅限本机研究的 4 个海外 ATS 源不公开具体条目，只保留统计计数
LOCAL_ONLY_BOARDS = {"weride", "duolingo", "mongodb", "appier"}

# 聚焦高价值职场与宏观政策主题频道（排除泛杂“其他背景”噪声）
CAREER_TOPICS = {
    "AI 应用": "ai-apps",
    "职业发展": "career-growth",
    "招聘与内推": "hiring",
    "岗位实践": "role-practice",
    "组织变化": "org-changes",
    "就业统计": "employment-stats",
    "薪酬研究": "compensation",
    "企业披露": "company-filings",
    "职场访谈": "interviews",
    "工程与技能": "engineering-skills",
    "劳动经济研究": "labor-economics",
    "国家政策": "national-policy",
    "就业与工作": "employment-work",
    "教育与人才": "education-talent",
}

CST = dt.timezone(dt.timedelta(hours=8))


def _log(msg: str) -> None:
    now_str = dt.datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST")
    print(f"[{now_str}] {msg}", flush=True)


def fetch_json(base: str, endpoint: str, timeout: float = 15.0) -> dict:
    """请求本机职势雷达只读 JSON 接口。"""
    url = base.rstrip("/") + endpoint
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_json_optional(base: str, endpoint: str, timeout: float = 15.0) -> dict:
    """容错请求可选只读接口，失败时返回空字典而不中断主流程。"""
    try:
        data = fetch_json(base, endpoint, timeout=timeout)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _format_experience(it: dict) -> str:
    raw = it.get("experience") or it.get("minYears")
    if raw:
        return str(raw)[:40]
    years = it.get("experience_years")
    if isinstance(years, list) and len(years) == 2:
        lo, hi = years[0], years[1]
        if lo is not None and hi is not None:
            if lo == 0 and hi == 0:
                return "不限/应届"
            return f"{lo}-{hi}年"
        if lo is not None:
            return "不限/应届" if lo == 0 else f"{lo}年以上"
        if hi is not None:
            return f"{hi}年以内"
    channel = it.get("hiring_channel") or ""
    if "校招" in channel:
        return "应届/校招"
    return ""


def _format_salary(it: dict) -> str:
    sal = it.get("salary")
    if not sal:
        return ""
    if isinstance(sal, str):
        return sal[:40]
    if isinstance(sal, list) and len(sal) >= 2:
        lo, hi = sal[0], sal[1]
        unit_raw = str(sal[3]).lower() if len(sal) >= 4 and sal[3] else "month"
        unit_map = {
            "month": "元/月",
            "year": "元/年",
            "day": "元/天",
            "hour": "元/小时",
        }
        unit = unit_map.get(unit_raw, "元")
        try:
            lo_s = f"{int(lo):,}" if float(lo).is_integer() else f"{float(lo):g}"
            hi_s = f"{int(hi):,}" if float(hi).is_integer() else f"{float(hi):g}"
            if lo_s == hi_s:
                return f"{lo_s} {unit}"
            return f"{lo_s}–{hi_s} {unit}"
        except (TypeError, ValueError):
            return f"{lo}–{hi} {unit}"
    return ""


def probe_source_fingerprint(api_base: str = DEFAULT_API_BASE) -> tuple[str, dict]:
    """轻量探测本地雷达最新数据状态并生成稳定指纹，用于增量检测。"""
    status = fetch_json(api_base, "/api/career/v1/radar/status")
    daily = fetch_json(api_base, "/api/career/v1/radar/edition?kind=daily")
    weekly = fetch_json(api_base, "/api/career/v1/radar/edition?kind=weekly")
    feed1 = fetch_json(api_base, "/api/career/v1/radar/feed?page=1")
    briefs = fetch_json_optional(api_base, "/api/career/v1/radar/briefs?day=today")

    runs = status.get("runs") if isinstance(status.get("runs"), list) else []
    latest_run = runs[0] if runs else {}
    boards = weekly.get("boards") or []
    board_sig = [
        (b.get("id"), (b.get("flow") or {}).get("stock") or len(b.get("items") or []))
        for b in boards
    ]
    jm = briefs.get("jobMarket") or {}
    syn = briefs.get("synthesis") or {}

    meta = {
        "schema_v": 2,
        "latest_run_id": latest_run.get("run_id") or "",
        "latest_run_finished": latest_run.get("finished_at") or "",
        "latest_run_status": latest_run.get("status") or "",
        "daily_start": daily.get("start") or "",
        "daily_through": daily.get("through") or "",
        "daily_news": len(daily.get("news") or []),
        "weekly_through": weekly.get("through") or "",
        "weekly_news": len(weekly.get("news") or []),
        "feed_total": feed1.get("total") or 0,
        "boards": board_sig,
        "briefs_day": briefs.get("day") or "",
        "briefs_cutoff": briefs.get("cutoff") or "",
        "synthesis_at": syn.get("generatedAt") or "",
        "jm_jobs": jm.get("totalJobs") or 0,
        "jm_salary_jobs": jm.get("jobsWithSalary") or 0,
        "jm_employers": jm.get("distinctEmployers") or 0,
    }
    raw = json.dumps(meta, ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]
    return digest, meta


def load_existing_fingerprint() -> str:
    if not SNAPSHOT_PATH.exists():
        return ""
    try:
        old = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        return str(old.get("source_fingerprint") or "")
    except Exception:
        return ""


def export_snapshot(api_base: str = DEFAULT_API_BASE) -> dict:
    """采集并清洗最新一期的职势雷达公网脱敏快照。"""
    status = fetch_json(api_base, "/api/career/v1/radar/status")
    daily = fetch_json(api_base, "/api/career/v1/radar/edition?kind=daily")
    weekly = fetch_json(api_base, "/api/career/v1/radar/edition?kind=weekly")
    hot = fetch_json(api_base, "/api/career/v1/radar/hot")
    feed1 = fetch_json(api_base, "/api/career/v1/radar/feed?page=1")
    briefs = fetch_json_optional(api_base, "/api/career/v1/radar/briefs?day=today")

    boards_clean = []
    for b in weekly.get("boards") or []:
        bid = b.get("id", "")
        items = b.get("items") or []
        is_local_only = bid in LOCAL_ONLY_BOARDS
        clean_items = []
        if not is_local_only:
            for it in items[:40]:
                clean_items.append(
                    {
                        "title": (it.get("title") or "")[:120],
                        "url": it.get("url") or "",
                        "employer": (it.get("employer") or it.get("evidence_attribution") or "")[:60],
                        "location": (it.get("location") or it.get("location_raw") or it.get("city") or "")[:40],
                        "experience": _format_experience(it),
                        "salary": _format_salary(it),
                        "excerpt": (it.get("excerpt") or "")[:220],
                        "published": (
                            it.get("published")
                            or it.get("published_at")
                            or it.get("updated_at")
                            or it.get("observed")
                            or ""
                        )[:10],
                    }
                )
        boards_clean.append(
            {
                "id": bid,
                "name": b.get("name") or bid,
                "stock": (b.get("flow") or {}).get("stock") or len(items),
                "bands": b.get("bands") or [],
                "local_only": is_local_only,
                "items": clean_items,
            }
        )

    hot_clean = []
    for r in (hot.get("readings") or [])[:15]:
        lead = r.get("lead") or r
        hot_clean.append(
            {
                "title": (lead.get("title") or "")[:140],
                "url": lead.get("url") or "",
                "topic": lead.get("topic") or "职场动态",
                "source": lead.get("source") or "",
                "published_at": lead.get("published_at") or lead.get("published") or "",
                "excerpt": (lead.get("excerpt") or "")[:260],
            }
        )

    groups_clean = []
    for g in feed1.get("groups") or []:
        topic_name = g.get("topic") or ""
        if topic_name not in CAREER_TOPICS:
            continue
        topic_items = []
        try:
            t_data = fetch_json(
                api_base,
                f"/api/career/v1/radar/feed?topic={urllib.parse.quote(topic_name)}&page=1",
            )
            for it in (t_data.get("items") or [])[:20]:
                f = it.get("facts") or it
                topic_items.append(
                    {
                        "title": (f.get("title") or "")[:140],
                        "url": f.get("url") or "",
                        "source": it.get("source") or f.get("source") or "",
                        "published_at": f.get("published_at") or it.get("observed_at") or "",
                        "excerpt": (f.get("excerpt") or "")[:200],
                    }
                )
        except Exception:
            for ex in g.get("examples") or []:
                topic_items.append(
                    {
                        "title": (ex.get("title") or "")[:140],
                        "url": ex.get("url") or "",
                        "source": ex.get("source") or "",
                        "published_at": ex.get("published_at") or "",
                        "excerpt": "",
                    }
                )
        groups_clean.append(
            {
                "topic": topic_name,
                "slug": CAREER_TOPICS[topic_name],
                "count": g.get("count") or len(topic_items),
                "sources": g.get("sources") or 1,
                "items": topic_items,
            }
        )

    benchmarks_clean = [
        {
            "title": bm.get("title") or "",
            "source": bm.get("source") or "",
            "topic": bm.get("topic") or "官方基准",
            "url": bm.get("url") or "",
            "excerpt": (bm.get("excerpt") or "")[:240],
        }
        for bm in (weekly.get("benchmarks") or [])
    ]

    # 提取 briefs 中的宏观趋势、全国明薪岗位市场与国家重点政策传导（全量脱敏，仅保留统计与摘要原链）
    jm_raw = briefs.get("jobMarket") or {}
    market_summary = {}
    if jm_raw:
        market_summary = {
            "as_of_day": jm_raw.get("asOfDay") or briefs.get("day") or "",
            "total_jobs": int(jm_raw.get("totalJobs") or 0),
            "jobs_with_salary": int(jm_raw.get("jobsWithSalary") or 0),
            "distinct_employers": int(jm_raw.get("distinctEmployers") or 0),
            "covered_cities": int(jm_raw.get("coveredCities") or 0),
            "overall_median_monthly_cny": jm_raw.get("overallMedianMonthlyCny"),
            "salary_bands": [
                {"label": sb.get("label") or "", "count": int(sb.get("count") or 0)}
                for sb in (jm_raw.get("salaryBands") or [])[:8]
            ],
            "city_stats": [
                {
                    "city": cs.get("city") or "",
                    "jobs": int(cs.get("jobs") or 0),
                    "with_salary": int(cs.get("withSalary") or 0),
                    "median_monthly_cny": cs.get("medianMonthlyCny"),
                    "p25_monthly_cny": cs.get("p25MonthlyCny"),
                    "p75_monthly_cny": cs.get("p75MonthlyCny"),
                    "sample_roles": (cs.get("sampleRoles") or [])[:4],
                }
                for cs in (jm_raw.get("cityStats") or [])[:12]
            ],
            "sector_stats": [
                {
                    "sector": ss.get("sector") or "",
                    "jobs": int(ss.get("jobs") or 0),
                    "with_salary": int(ss.get("withSalary") or 0),
                    "median_monthly_cny": ss.get("medianMonthlyCny"),
                }
                for ss in (jm_raw.get("sectorStats") or [])[:10]
            ],
        }

    syn_raw = briefs.get("synthesis") or {}
    trend_raw = syn_raw.get("overallTrend") or {}
    overall_trend = {}
    if trend_raw:
        overall_trend = {
            "headline": (trend_raw.get("headline") or "")[:120],
            "executive_summary": (trend_raw.get("executiveSummary") or "")[:650],
            "regional_pay_insight": (trend_raw.get("regionalPayInsight") or "")[:500],
            "risk_signals": [str(x)[:220] for x in (trend_raw.get("riskSignals") or [])[:4]],
            "audience_actions": [
                {
                    "group": (a.get("group") or "")[:30],
                    "advice": (a.get("advice") or "")[:220],
                }
                for a in (trend_raw.get("audienceActions") or [])[:4]
                if isinstance(a, dict)
            ],
            "generated_at": syn_raw.get("generatedAt") or "",
        }

    policies_clean = []
    policy_insights = syn_raw.get("nationalPolicyInsights") or []
    if policy_insights:
        for p in policy_insights[:8]:
            policies_clean.append(
                {
                    "title": (p.get("policyTitle") or p.get("title") or "")[:140],
                    "issuer": (p.get("issuer") or "")[:60],
                    "date": (p.get("date") or "")[:10],
                    "url": p.get("url") or "",
                    "policy_core": (p.get("policyCore") or "")[:240],
                    "employment_transmission": (p.get("employmentTransmission") or "")[:280],
                    "strategic_advice": (p.get("strategicAdvice") or "")[:220],
                }
            )
    else:
        for p in (briefs.get("nationalPolicies") or [])[:8]:
            policies_clean.append(
                {
                    "title": (p.get("title") or "")[:140],
                    "issuer": (p.get("issuer") or "")[:60],
                    "date": (p.get("date") or "")[:10],
                    "url": p.get("url") or "",
                    "policy_core": (p.get("excerpt") or "")[:240],
                    "employment_transmission": "",
                    "strategic_advice": "",
                }
            )

    runs_val = status.get("runs")
    runs_list = runs_val if isinstance(runs_val, list) else []
    total_runs = len(runs_list) if isinstance(runs_val, list) else int(runs_val or 0)
    latest_run = runs_list[0] if runs_list else {}

    fingerprint, _ = probe_source_fingerprint(api_base)
    board_jobs_sum = sum(b["stock"] for b in boards_clean)
    effective_total_jobs = max(board_jobs_sum, market_summary.get("total_jobs") or 0)
    effective_employers = max(len(boards_clean), market_summary.get("distinct_employers") or 0)

    snapshot = {
        "exported_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_fingerprint": fingerprint,
        "latest_run": {
            "run_id": latest_run.get("run_id") or "",
            "trigger_kind": latest_run.get("trigger_kind") or "",
            "finished_at": latest_run.get("finished_at") or "",
            "status": latest_run.get("status") or "",
        },
        "date": briefs.get("day") or daily.get("start") or dt.date.today().isoformat(),
        "weekly_range": f"{weekly.get('start', '')} ~ {(weekly.get('through') or '')[:10]}",
        "stats": {
            "total_runs": total_runs,
            "total_feed_items": feed1.get("total") or 0,
            "daily_news_count": len(daily.get("news") or []),
            "weekly_news_count": len(weekly.get("news") or []),
            "hot_candidates": hot.get("candidates") or 0,
            "board_count": len(boards_clean),
            "public_board_count": sum(1 for b in boards_clean if not b["local_only"]),
            "topic_count": len(groups_clean),
            "total_observed_jobs": board_jobs_sum,
            "market_total_jobs": effective_total_jobs,
            "distinct_employers": effective_employers,
            "jobs_with_salary": market_summary.get("jobs_with_salary") or 0,
            "covered_cities": market_summary.get("covered_cities") or 0,
            "overall_median_monthly_cny": market_summary.get("overall_median_monthly_cny") or 0,
            "national_policies_count": len(briefs.get("nationalPolicies") or policies_clean),
            "receipts_count": len(daily.get("receipts") or []),
        },
        "market_summary": market_summary,
        "overall_trend": overall_trend,
        "national_policies": policies_clean,
        "boards": boards_clean,
        "hot_readings": hot_clean,
        "benchmarks": benchmarks_clean,
        "topics": groups_clean,
    }
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return snapshot


def _git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args],
        check=check,
        text=True,
        capture_output=True,
    )


def _has_unpushed_commits() -> bool:
    try:
        res = _git("rev-list", "--count", "origin/main..HEAD", check=False)
        if res.returncode == 0 and int(res.stdout.strip() or "0") > 0:
            return True
    except Exception:
        pass
    return False


def _sync_remote_before_build() -> None:
    """在构建前先拉齐远端 origin/main（例如 GitHub Actions bot 推的 projects.json），防止 push 冲突。"""
    last_err = ""
    for attempt in range(1, 3):
        res_fetch = _git("fetch", "origin", "main", check=False)
        if res_fetch.returncode == 0:
            break
        last_err = (res_fetch.stderr or res_fetch.stdout or "").strip()
        _log(f"git fetch 第 {attempt} 次失败（稍后重试）：{last_err}")
        time.sleep(3)
    else:
        raise RuntimeError(f"git fetch 失败：{last_err}")

    behind = _git("rev-list", "--count", "HEAD..origin/main", check=False)
    if behind.returncode == 0 and int(behind.stdout.strip() or "0") > 0:
        _log(f"检测到远端领先 {behind.stdout.strip()} 个提交，先执行 git pull --rebase --autostash origin main ...")
        res = _git("pull", "--rebase", "--autostash", "origin", "main", check=False)
        if res.returncode != 0:
            _git("rebase", "--abort", check=False)
            raise RuntimeError(f"git pull --rebase 失败：{res.stderr.strip() or res.stdout.strip()}")


def _push_with_retry(max_attempts: int = 2) -> None:
    for attempt in range(1, max_attempts + 1):
        res = _git("push", "origin", "main", check=False)
        if res.returncode == 0:
            return
        err_msg = (res.stderr or res.stdout or "").strip()
        _log(f"git push 第 {attempt} 次失败：{err_msg}")
        if attempt < max_attempts:
            _log("尝试 rebase 远端最新提交后重试推送...")
            _git("fetch", "origin", "main")
            rb = _git("pull", "--rebase", "--autostash", "origin", "main", check=False)
            if rb.returncode != 0:
                _git("rebase", "--abort", check=False)
                raise RuntimeError(f"推送重试前 rebase 失败：{rb.stderr.strip()}")
            time.sleep(2)
        else:
            raise RuntimeError(f"git push 最终失败：{err_msg}")


def _load_cn_mirror_config() -> dict | None:
    if not CN_MIRROR_CONFIG.is_file():
        return None
    try:
        cfg = json.loads(CN_MIRROR_CONFIG.read_text(encoding="utf-8"))
        return cfg if isinstance(cfg, dict) and cfg.get("enabled") else None
    except Exception:
        return None


def _cn_needs_sync(current_fp: str) -> bool:
    cfg = _load_cn_mirror_config()
    if not cfg:
        return False
    last_fp = CN_LAST_FP_FILE.read_text(encoding="utf-8").strip() if CN_LAST_FP_FILE.is_file() else ""
    return bool(current_fp) and last_fp != current_fp


def _sync_cn_mirror(current_fp: str) -> None:
    """将全站独立构建并安全同步至阿里云宝塔国内直连站（radar.redboook.cn），并推送 IndexNow 与百度 API。"""
    cfg = _load_cn_mirror_config()
    if not cfg:
        return
    site_base = str(cfg["site_base"]).rstrip("/")
    out_dir = pathlib.Path(cfg["out_dir"]).resolve()
    ssh_host = str(cfg["ssh_host"])
    ssh_key = str(cfg["ssh_key"])
    remote_dir = str(cfg["remote_dir"]).rstrip("/")
    indexnow_state = pathlib.Path(cfg.get("indexnow_state_file") or (WORKSPACE_LOG_DIR / "indexnow-radar-cn.json"))
    indexnow_key = str(cfg.get("indexnow_key") or "ouba20261106indexnowkey8f9a2b4c")

    env = dict(os.environ)
    env["SITE_BASE"] = site_base
    env["UMAMI_WEBSITE_ID"] = str(cfg.get("umami_website_id") or "")
    env["DOCS_OUT_DIR"] = str(out_dir)
    env["INDEXNOW_KEY"] = indexnow_key
    env["BAIDU_VERIFY_META"] = str(cfg.get("baidu_verify_meta") or "")
    env["BAIDU_VERIFY_FILE"] = str(cfg.get("baidu_verify_file") or "")
    env["BAIDU_VERIFY_CONTENT"] = str(cfg.get("baidu_verify_content") or "")

    _log(f"开始构建国内宝塔直连站 ({site_base}) -> {out_dir} ...")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_docs.py")], cwd=ROOT, env=env, check=True)

    remote_cmd = (
        "set -euo pipefail; "
        'STAGE="/tmp/radar-cn-stage-$$"; '
        f'TARGET="{remote_dir}"; '
        'mkdir -p "$STAGE"; '
        'tar xzf - -C "$STAGE"; '
        'for d in assets benchmark company-check en interview-prep radar resume-check storyboard-prompts tools; do '
        '  rm -rf "${TARGET:?}/${d}"; '
        'done; '
        'cp -a "$STAGE"/. "$TARGET"/; '
        'chown -R www:www "$TARGET" 2>/dev/null || true; '
        'rm -rf "$STAGE"'
    )
    tar_env = dict(os.environ, COPYFILE_DISABLE="1")
    tar_proc = subprocess.Popen(
        ["tar", "czf", "-", "--no-xattrs", "-C", str(out_dir), "."],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=tar_env,
    )
    ssh_proc = subprocess.Popen(
        [
            "ssh",
            "-i",
            ssh_key,
            "-o",
            "BatchMode=yes",
            "-o",
            "ConnectTimeout=12",
            "-o",
            "IdentitiesOnly=yes",
            ssh_host,
            remote_cmd,
        ],
        stdin=tar_proc.stdout,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert tar_proc.stdout is not None
    tar_proc.stdout.close()
    ssh_out, ssh_err = ssh_proc.communicate(timeout=90)
    tar_err = tar_proc.stderr.read() if tar_proc.stderr else b""
    tar_rc = tar_proc.wait(timeout=30)
    if tar_rc != 0 or ssh_proc.returncode != 0:
        raise RuntimeError(
            f"宝塔国内站同步失败 (tar={tar_rc}, ssh={ssh_proc.returncode}): "
            f"{(ssh_err or tar_err).decode('utf-8', 'ignore').strip()}"
        )
    if current_fp:
        CN_LAST_FP_FILE.write_text(current_fp + "\n", encoding="utf-8")
    _log(f"✔ 已安全同步国内宝塔直连站至 {ssh_host}:{remote_dir}/ ({site_base})")

    # 推送国内站 IndexNow（Bing / Yandex / AI 引擎）
    inow = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "indexnow_push.py"),
            "--submit",
            "--docs-dir",
            str(out_dir),
            "--site-base",
            site_base,
            "--key",
            indexnow_key,
            "--state-file",
            str(indexnow_state),
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    for line in (inow.stdout or "").splitlines():
        _log(f"[CN-IndexNow] {line}")

    # 如已配置百度普通收录 API，按每日配额（默认单次最多 8 条）优先推送核心雷达更新页，避免触发 over quota
    baidu_ep = str(cfg.get("baidu_push_endpoint") or "").strip()
    if baidu_ep:
        max_baidu = int(cfg.get("baidu_push_limit") or 6)
        priority_urls = [
            f"{site_base}/radar/",
            f"{site_base}/radar/daily/",
            f"{site_base}/radar/weekly/",
            f"{site_base}/radar/hot/",
            f"{site_base}/radar/boards/",
            f"{site_base}/",
        ][:max_baidu]
        req = urllib.request.Request(
            baidu_ep,
            data=("\n".join(priority_urls) + "\n").encode("utf-8"),
            headers={"Content-Type": "text/plain"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                _log(f"[Baidu-Push] HTTP {resp.status} {resp.read().decode('utf-8', 'ignore').strip()}")
        except urllib.error.HTTPError as exc:
            _log(f"[Baidu-Push] HTTP {exc.code} {exc.read().decode('utf-8', 'ignore').strip()}")
        except Exception as exc:
            _log(f"[Baidu-Push] 推送失败（不影响主同步）：{exc}")


def _run_sync(args: argparse.Namespace) -> int:
    # 1. 若启用 --if-changed 且未强刷，先轻量比对指纹，避免无新批次时重复重建
    if args.if_changed and not args.force:
        try:
            current_fp, meta = probe_source_fingerprint(args.api_base)
        except Exception as exc:
            _log(f"本地职势雷达（{args.api_base}）暂不可达，跳过本次增量检查：{exc}")
            return 0
        existing_fp = load_existing_fingerprint()
        unpushed = _has_unpushed_commits() if args.push else False
        cn_pending = _cn_needs_sync(current_fp) if args.push else False
        if current_fp == existing_fp and not unpushed and not cn_pending:
            _log(f"本地雷达无新批次变更（fingerprint={current_fp}, run={meta.get('latest_run_id')}），跳过同步。")
            return 0
        _log(
            f"检测到雷达更新（old={existing_fp or 'none'} -> new={current_fp}, "
            f"run={meta.get('latest_run_id')}, unpushed={unpushed}, cn_pending={cn_pending}），开始同步线上..."
        )

    # 2. 推送前先拉齐远端 origin/main，彻底避免与 GitHub Actions 冲突
    if args.push:
        _sync_remote_before_build()

    # 3. 导出全量脱敏快照
    snap = export_snapshot(args.api_base)
    _log(f"✔ 已更新职势雷达快照 ({snap['date']}): {json.dumps(snap['stats'], ensure_ascii=False)}")

    # 4. 重新构建静态站与 RSS/JSON API
    if not args.skip_build:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_docs.py")], cwd=ROOT, check=True)
        # 快速运行单元测试校验诚实护栏、Schema、OG 图和静态文件完整性
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=ROOT,
            check=True,
        )

    # 5. 提交并推送到 GitHub Pages（oubacareer.com）+ IndexNow 增量提交
    if args.push:
        _git("add", "data/radar_snapshot.json", "docs/")
        diff = subprocess.run(["git", "-C", str(ROOT), "diff", "--cached", "--quiet"])
        pushed = False
        if diff.returncode != 0:
            st = snap["stats"]
            msg = (
                f"data: 同步职势雷达公网快照 ({snap['date']} · "
                f"{st['board_count']}板/{st['distinct_employers']}雇主/{st['market_total_jobs']}岗)"
            )
            _git("commit", "-m", msg)
            _push_with_retry()
            pushed = True
            _log(f"✔ 已提交并推送至 origin/main：{msg}")
        elif _has_unpushed_commits():
            _push_with_retry()
            pushed = True
            _log("✔ 已补推本地待推送提交至 origin/main。")
        else:
            _log("快照与页面正文无实质变更，跳过 git push。")

        if pushed or args.force:
            WORKSPACE_LOG_DIR.mkdir(parents=True, exist_ok=True)
            res = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "indexnow_push.py"),
                    "--submit",
                    "--state-file",
                    str(INDEXNOW_STATE_FILE),
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=False,
            )
            for line in (res.stdout or "").splitlines():
                _log(f"[IndexNow] {line}")
            if res.returncode != 0 and res.stderr:
                _log(f"[IndexNow stderr] {res.stderr.strip()}")

        # 6. 同步国内阿里云宝塔直连站（radar.redboook.cn）
        try:
            if pushed or args.force or _cn_needs_sync(snap.get("source_fingerprint") or ""):
                _sync_cn_mirror(snap.get("source_fingerprint") or "")
        except Exception as exc:
            _log(f"⚠ 国内宝塔站同步异常（不影响海外 GitHub Pages 主流程）：{exc}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="同步职势雷达脱敏快照并发布公网静态站")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="本地职势雷达地址")
    parser.add_argument("--skip-build", action="store_true", help="仅导出快照不构建 docs/")
    parser.add_argument("--push", action="store_true", help="构建校验后自动 git pull --rebase、commit、push 并推送 IndexNow")
    parser.add_argument("--if-changed", action="store_true", help="仅当本地雷达指纹变化或存在未推送提交时才执行同步（定时任务推荐）")
    parser.add_argument("--force", action="store_true", help="忽略指纹缓存强制导出构建并推送")
    args = parser.parse_args()

    WORKSPACE_LOG_DIR.mkdir(parents=True, exist_ok=True)
    with LOCK_FILE.open("w", encoding="utf-8") as lock_fp:
        try:
            fcntl.flock(lock_fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            _log("已有另一个雷达同步进程正在运行，本次安全退出。")
            return 0
        return _run_sync(args)


if __name__ == "__main__":
    raise SystemExit(main())
