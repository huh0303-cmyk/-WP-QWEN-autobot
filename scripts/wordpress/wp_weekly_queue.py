#!/usr/bin/env python3
"""작성 에이전트(Writer queue): 워드프레스 일반 블로그의 '앞으로 7일' 큐를 채운다.

- 사이트마다 하루 1개, 시각은 일일 하한(daily_publication_floor.daily_slots)과 같은 무작위 슬롯.
- 이미 그날 예약(future)/검수대기(pending, pending 모드일 때) 글이 있으면 건너뛴다.
- 비어 있는 날만 daily-network-publish.yml 을 schedule_at(+review_mode)로 호출한다.
  글쓰기 엔진·품질 게이트·이미지 규칙은 기존 발행기 그대로다(무료 Gemini 체인).
- 같은 날을 두 번 만들지 않도록 디스패치 전에 GitHub(data/wp-weekly-queue/<site>.json)에 claim을 남긴다.
- 한 실행당 디스패치 수는 config 상한(기본 4)으로 묶는다. 밤에만 돌려 낮 일일 하한과 무료 한도를 나눈다.

사용:
  python scripts/wordpress/wp_weekly_queue.py --dry-run      # 계획만(디스패치·claim 없음)
  python scripts/wordpress/wp_weekly_queue.py                # 실제 디스패치(Actions에서)
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "wordpress"))
sys.path.insert(0, str(ROOT))

from wp_client import KST, WP, WPError, blog_sites, filling_statuses, kst_day_bounds, load_policy, parse_gmt, site_mode  # noqa: E402

STATE_DIR = "data/wp-weekly-queue"
RETRY_UNCERTAIN_AFTER = timedelta(hours=3)


def slots_for(site_ids: list[str], day) -> dict:
    import daily_publication_floor as floor  # same random slot generator as the daily floor
    return floor.daily_slots(site_ids, day, "wordpress")


def plan_site(site_id: str, mode: str, queued: list[dict], state: dict, now: datetime,
              slots_by_day: dict, cfg: dict, run_status=None) -> tuple[list[dict], dict]:
    """Pure planning for one site. Returns (rows, new_state).

    rows: one per future day with status FILLED / RUNNING / DUE / TOO_SOON / REPAIR_REQUIRED.
    run_status(run_id) -> {'status':..., 'conclusion':...} or None when unknown.
    """
    fill = filling_statuses(mode)
    by_day: dict[str, list[dict]] = {}
    for post in queued:
        when = parse_gmt(post.get("date_gmt"))
        if when and post.get("status") in fill:
            by_day.setdefault(when.astimezone(KST).date().isoformat(), []).append(post)
    slots_state = dict(state.get("slots") or {})
    rows = []
    min_lead = timedelta(hours=float(cfg.get("min_lead_hours", 30)))
    max_attempts = int(cfg.get("max_attempts_per_slot", 2))
    for day, slot in sorted(slots_by_day.items()):
        key = day.isoformat()
        entry = dict(slots_state.get(key) or {})
        row = {"site_id": site_id, "day": key, "slot_kst": slot.strftime("%Y-%m-%dT%H:%M"), "mode": mode}
        posts = by_day.get(key, [])
        if posts:
            p = posts[0]
            row.update(status="FILLED", post_id=p.get("id"), post_status=p.get("status"))
            slots_state[key] = {"status": "FILLED", "post_id": p.get("id"), "attempts": entry.get("attempts", 0)}
            rows.append(row)
            continue
        attempts = int(entry.get("attempts", 0))
        if entry.get("status") in {"CLAIMED", "DISPATCHED"}:
            run_id = entry.get("run_id")
            run = run_status(run_id) if (run_id and run_status) else None
            if run_id and (run is None or run.get("status") != "completed"):
                row.update(status="RUNNING" if run else "RUN_UNKNOWN", run_id=run_id)
                rows.append(row)
                continue
            if not run_id:
                claimed = parse_gmt((entry.get("claimed_at_utc") or "").replace("+00:00", ""))
                if claimed and now - claimed < RETRY_UNCERTAIN_AFTER:
                    row.update(status="DISPATCH_UNCERTAIN")
                    rows.append(row)
                    continue
        if attempts >= max_attempts:
            row.update(status="REPAIR_REQUIRED", attempts=attempts)
            rows.append(row)
            continue
        if slot < now + min_lead:
            row.update(status="TOO_SOON")  # the daily floor owns this day now
            rows.append(row)
            continue
        row.update(status="DUE", attempts=attempts)
        rows.append(row)
    # forget days that are already in the past
    today = now.astimezone(KST).date().isoformat()
    slots_state = {k: v for k, v in slots_state.items() if k >= today}
    return rows, {"slots": slots_state}


class StateStore:
    """Per-site claim file on main via the Contents API (sha = optimistic lock)."""

    def __init__(self, repo: str, token: str):
        import daily_publication_floor as floor
        self.gh = floor.GitHub(repo, token)

    def load(self, site_id: str):
        r = self.gh.request("GET", f"contents/{STATE_DIR}/{site_id}.json")
        if r.status_code == 404:
            return {}, None
        r.raise_for_status()
        item = r.json()
        return json.loads(base64.b64decode(item["content"])), item["sha"]

    def save(self, site_id: str, state: dict, sha):
        body = {"message": f"Weekly WP queue claim {site_id} [skip ci]", "branch": "main",
                "content": base64.b64encode(json.dumps(state, ensure_ascii=False, indent=1).encode()).decode()}
        if sha:
            body["sha"] = sha
        r = self.gh.request("PUT", f"contents/{STATE_DIR}/{site_id}.json", json=body)
        r.raise_for_status()
        return r.json()["content"]["sha"]

    def run(self, run_id):
        try:
            return self.gh.run(run_id)
        except requests.RequestException:
            return None

    def dispatch(self, inputs: dict) -> int:
        return self.gh.dispatch("daily-network-publish.yml", inputs)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-dispatch", type=int, default=None)
    ap.add_argument("--out", default="artifacts/wp-weekly-queue.json")
    args = ap.parse_args()

    policy = load_policy()
    cfg = policy["queue"]
    now = datetime.now(KST)
    report = {"generated_at_kst": now.isoformat(timespec="minutes"), "enabled": bool(cfg.get("enabled")),
              "days_ahead": int(cfg.get("days_ahead", 7)), "dry_run": args.dry_run, "sites": [], "dispatched": []}
    if not cfg.get("enabled") and not args.dry_run:
        report["note"] = "queue disabled in config/wordpress/wp_weekly_queue_qc.json"
        _write(args.out, report)
        print(report["note"])
        return 0

    import daily_publication_floor as floor
    floor.force_ipv4_dns()
    sites = blog_sites()
    ids = [s["site_id"] for s in sites]
    days = [now.date() + timedelta(days=i) for i in range(1, int(cfg.get("days_ahead", 7)) + 1)]
    slot_table = {d: slots_for(ids, d) for d in days}
    window_start, _ = kst_day_bounds(days[0])
    _, window_end = kst_day_bounds(days[-1])

    store = None if args.dry_run else StateStore(os.environ["GITHUB_REPOSITORY"], os.environ["GH_DISPATCH_TOKEN"])

    def inventory(site):
        mode = site_mode(policy, site["site_id"])
        try:
            rows = WP(site).queued_between(window_start, window_end, {"future", "pending"})
            return site, mode, rows, None
        except (WPError, requests.RequestException, ValueError) as exc:
            return site, mode, None, f"{type(exc).__name__}:{exc}"[:120]

    with ThreadPoolExecutor(max_workers=6) as pool:
        inv = list(pool.map(inventory, sites))

    candidates = []
    for site, mode, queued, err in inv:
        sid = site["site_id"]
        if err:
            report["sites"].append({"site_id": sid, "status": "READ_ERROR", "reason": err})
            continue
        state, sha = (store.load(sid) if store else ({}, None))
        rows, new_state = plan_site(sid, mode, queued, state, now,
                                    {d: slot_table[d][sid] for d in days}, cfg,
                                    run_status=(store.run if store else None))
        filled = sum(r["status"] == "FILLED" for r in rows)
        report["sites"].append({"site_id": sid, "url": site["url"], "mode": mode, "filled": filled,
                                "target": len(rows), "days": rows})
        for r in rows:
            if r["status"] == "DUE":
                candidates.append((r["day"], r["slot_kst"], site, r, new_state, sha))
        if store and new_state != state and not any(r["status"] == "DUE" for r in rows):
            try:
                store.save(sid, new_state, sha)
            except requests.RequestException:
                pass

    limit = args.max_dispatch if args.max_dispatch is not None else int(cfg.get("max_dispatch_per_run", 4))
    candidates.sort(key=lambda c: (c[0], c[1]))
    used_sites = set()
    for day, slot_kst, site, row, new_state, sha in candidates:
        if len(report["dispatched"]) >= limit:
            break
        sid = site["site_id"]
        if sid in used_sites:  # one claim write per site per run keeps the sha chain simple
            continue
        mode = row["mode"]
        inputs = {"target_site_url": site["url"], "room_id": f"weekly-{sid}-{day}",
                  "publication_approved": "true", "force_keyword": "", "schedule_at": slot_kst,
                  "review_mode": "pending" if mode == "pending" else ""}
        if args.dry_run:
            report["dispatched"].append({"site_id": sid, "day": day, "schedule_at": slot_kst, "mode": mode, "dry_run": True})
            used_sites.add(sid)
            continue
        entry = {"status": "CLAIMED", "attempts": int(row.get("attempts", 0)) + 1,
                 "claimed_at_utc": datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None).isoformat(), "schedule_at": slot_kst}
        state = {"slots": dict(new_state["slots"], **{day: entry})}
        try:
            sha = store.save(sid, state, sha)
        except requests.RequestException as exc:
            report["dispatched"].append({"site_id": sid, "day": day, "status": "CLAIM_FAILED", "error": type(exc).__name__})
            continue
        used_sites.add(sid)
        try:
            run_id = store.dispatch(inputs)
        except (requests.RequestException, ValueError) as exc:
            report["dispatched"].append({"site_id": sid, "day": day, "status": "DISPATCH_UNCERTAIN", "error": type(exc).__name__})
            continue
        entry.update(status="DISPATCHED", run_id=run_id)
        try:
            store.save(sid, {"slots": dict(new_state["slots"], **{day: entry})}, sha)
        except requests.RequestException:
            pass
        report["dispatched"].append({"site_id": sid, "day": day, "schedule_at": slot_kst, "mode": mode,
                                     "status": "DISPATCHED", "run_id": run_id})

    target = sum(s.get("target", 0) for s in report["sites"])
    filled = sum(s.get("filled", 0) for s in report["sites"])
    report["summary"] = {"target_slots": target, "filled_slots": filled,
                         "read_errors": sum(s.get("status") == "READ_ERROR" for s in report["sites"]),
                         "dispatched": sum(d.get("status") == "DISPATCHED" or d.get("dry_run", False) for d in report["dispatched"])}
    _write(args.out, report)
    print(json.dumps(report["summary"], ensure_ascii=False))
    return 0


def _write(path: str, data: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
