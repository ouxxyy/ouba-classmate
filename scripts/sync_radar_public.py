#!/usr/bin/env python3
"""从本机职势雷达（127.0.0.1:8790）同步最新脱敏公网数据快照。

运行方式：
  uv run python scripts/sync_radar_public.py               # 仅导出快照并重新构建 docs/
  uv run python scripts/sync_radar_public.py --push        # 导出 + 构建 + git push + IndexNow 推送

合规边界：
  - 仅导出公开来源摘要、统计计数与原始出处链接，不搬运原文全文；
  - 标记为仅限本机研究的 4 个海外 ATS 源仅保留脱敏聚合计数，不公开单条岗位详情。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SNAPSHOT_PATH = ROOT / "data" / "radar_snapshot.json"
DEFAULT_API_BASE = "http://127.0.0.1:8790"

# 严格遵循职势雷达本地手册：仅限本机研究的源不公开具体条目，只保留统计计数
LOCAL_ONLY_BOARDS = {"weride", "duolingo", "mongodb", "appier"}

# 聚焦高价值职场主题频道（排除泛娱乐/无关新闻噪声）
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
}


def fetch_json(base: str, endpoint: str, timeout: float = 15.0) -> dict:
    """请求本机职势雷达只读 JSON 接口。"""
    url = base.rstrip("/") + endpoint
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def export_snapshot(api_base: str = DEFAULT_API_BASE) -> dict:
    """采集并清洗最新一期的职势雷达公网快照。"""
    status = fetch_json(api_base, "/api/career/v1/radar/status")
    daily = fetch_json(api_base, "/api/career/v1/radar/edition?kind=daily")
    weekly = fetch_json(api_base, "/api/career/v1/radar/edition?kind=weekly")
    hot = fetch_json(api_base, "/api/career/v1/radar/hot")
    feed1 = fetch_json(api_base, "/api/career/v1/radar/feed?page=1")

    boards_clean = []
    for b in weekly.get("boards") or []:
        bid = b.get("id", "")
        items = b.get("items") or []
        is_local_only = bid in LOCAL_ONLY_BOARDS
        clean_items = []
        if not is_local_only:
            for it in items[:30]:
                clean_items.append(
                    {
                        "title": (it.get("title") or "")[:120],
                        "url": it.get("url") or "",
                        "location": it.get("location") or it.get("city") or "",
                        "experience": it.get("experience") or it.get("minYears") or "",
                        "excerpt": (it.get("excerpt") or "")[:220],
                        "published": it.get("published") or it.get("observed") or "",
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

    runs_val = status.get("runs")
    total_runs = len(runs_val) if isinstance(runs_val, list) else int(runs_val or 0)

    snapshot = {
        "exported_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "date": daily.get("start") or dt.date.today().isoformat(),
        "weekly_range": f"{weekly.get('start', '')} ~ {(weekly.get('through') or '')[:10]}",
        "stats": {
            "total_runs": total_runs,
            "total_feed_items": feed1.get("total") or 0,
            "daily_news_count": len(daily.get("news") or []),
            "weekly_news_count": len(weekly.get("news") or []),
            "hot_candidates": hot.get("candidates") or 0,
            "board_count": len(boards_clean),
            "total_observed_jobs": sum(b["stock"] for b in boards_clean),
            "receipts_count": len(daily.get("receipts") or []),
        },
        "boards": boards_clean,
        "hot_readings": hot_clean,
        "benchmarks": benchmarks_clean,
        "topics": groups_clean,
    }
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description="同步职势雷达脱敏快照并发布公网静态站")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="本地职势雷达地址")
    parser.add_argument("--skip-build", action="store_true", help="仅导出快照不构建 docs/")
    parser.add_argument("--push", action="store_true", help="构建后自动 git commit/push 并推送 IndexNow")
    args = parser.parse_args()

    snap = export_snapshot(args.api_base)
    print(f"✔ 已更新职势雷达快照 ({snap['date']}): {json.dumps(snap['stats'], ensure_ascii=False)}")

    if not args.skip_build:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_docs.py")], check=True)

    if args.push:
        subprocess.run(["git", "-C", str(ROOT), "add", "data/radar_snapshot.json", "docs/"], check=True)
        diff = subprocess.run(["git", "-C", str(ROOT), "diff", "--cached", "--quiet"])
        if diff.returncode != 0:
            msg = f"data: 同步职势雷达公网日报与雇主招聘快照 ({snap['date']})"
            subprocess.run(["git", "-C", str(ROOT), "commit", "-m", msg], check=True)
            subprocess.run(["git", "-C", str(ROOT), "push"], check=True)
            subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "indexnow_push.py"), "--submit"],
                check=False,
            )
        else:
            print("快照内容无实质变更，跳过 git push。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
