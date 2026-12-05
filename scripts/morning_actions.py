#!/usr/bin/env python3
"""아침 보고 전 '승인 없이 해도 안전한 개선'을 실행하고 기록한다 (2026-12-06, 런던프로젝트클로드).

총장 지시(2026-12-06): 시키기 전에 조회수·수익을 올리는 행동을 선제적으로 하고 카톡·이메일로 알릴 것.
단, 외부 게시·계정 작업·비용이 드는 일은 제안만 한다(코디네이터 지침).

여기서 자동으로 하는 일 (모두 기존 자동화 경로의 재실행이며 새 글을 만들지 않는다):
1. 최근 24시간 실패한 WordPress 단일 사이트 발행 실행(daily-network-publish.yml)의 실패 job을 1회 재실행
   - 첫 시도(run_attempt==1)만, 최대 MAX_RERUNS건
   - 같은 날 그 사이트 영수증이 이미 PUBLISHED면 건너뜀(중복 발행 방지; 영수증 claim 장치가 2차 방어)
2. (워크플로 수정, 제목·SEO 수정 등은 하지 않는다 → 제안으로만 보고)

출력: JSON {"done": [...], "skipped": [...]}
사용: python3 morning_actions.py --repo <저장소> [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys

REPO_SLUG = "huh0303-cmyk/-WP-QWEN-autobot"
KST = dt.timezone(dt.timedelta(hours=9))
MAX_RERUNS = 5
RERUN_WORKFLOWS = {".github/workflows/daily-network-publish.yml"}


def gh(*args: str) -> str:
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True, timeout=60).stdout


def git_json(repo: str, path: str):
    try:
        out = subprocess.run(["git", "-C", repo, "show", f"origin/main:{path}"], check=True, capture_output=True, text=True).stdout
        return json.loads(out)
    except Exception:
        return None


def site_from_title(title: str) -> str | None:
    m = re.search(r"https?://([^/\s|]+)", title or "")
    return m.group(1).lower().removeprefix("www.") if m else None


def receipt_key_for_domain(repo: str, domain: str) -> str | None:
    """wp_<key>.json 중 public_url 도메인이 일치하는 키를 찾는다."""
    try:
        files = subprocess.run(["git", "-C", repo, "ls-tree", "--name-only", "origin/main", "data/daily-publication/"],
                               check=True, capture_output=True, text=True).stdout.split()
    except Exception:
        return None
    for f in files:
        if not f.rsplit("/", 1)[-1].startswith("wp_"):
            continue
        d = git_json(repo, f) or {}
        url = d.get("public_url") or ""
        if domain in url:
            return f
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    today = dt.datetime.now(KST).date().isoformat()
    yday = (dt.datetime.now(KST).date() - dt.timedelta(days=1)).isoformat()
    done, skipped = [], []
    try:
        runs = json.loads(gh(f"repos/{REPO_SLUG}/actions/runs?status=failure&per_page=100&created=>={since}")).get("workflow_runs", [])
    except Exception as exc:
        print(json.dumps({"done": [], "skipped": [f"실패 실행 조회 불가: {str(exc)[:100]}"]}, ensure_ascii=False))
        return
    count = 0
    for r in runs:
        if r.get("path") not in RERUN_WORKFLOWS:
            continue
        title = r.get("display_title") or r.get("name") or ""
        domain = site_from_title(title)
        label = domain or title
        if r.get("run_attempt", 1) != 1:
            skipped.append(f"{label}: 이미 재시도한 실행")
            continue
        key = receipt_key_for_domain(a.repo, domain) if domain else None
        rec = git_json(a.repo, key) if key else None
        if rec and rec.get("status") == "PUBLISHED" and rec.get("day") in (today, yday):
            skipped.append(f"{label}: 이미 발행됨({rec.get('day')})")
            continue
        if count >= MAX_RERUNS:
            skipped.append(f"{label}: 하루 재시도 한도({MAX_RERUNS}) 초과")
            continue
        if a.dry_run:
            done.append(f"[시험] {label} 발행 실패 재시도 예정 (run {r['id']})")
            count += 1
            continue
        try:
            gh("-X", "POST", f"repos/{REPO_SLUG}/actions/runs/{r['id']}/rerun-failed-jobs")
            done.append(f"{label} 발행 실패 1회 재시도 (run {r['id']})")
            count += 1
        except Exception as exc:
            skipped.append(f"{label}: 재시도 요청 실패 {str(exc)[:80]}")
    print(json.dumps({"done": done, "skipped": skipped}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
