#!/usr/bin/env python3
"""런던프로젝트 아침 보고 요약 생성기 (2026-12-06, 런던프로젝트클로드).

GitHub Actions가 매일 아침 커밋하는 기록만 읽어 짧은 보고를 만든다.
네트워크로 사이트를 직접 조회하지 않는다(클라우드 세션은 사이트 접속이 막혀 있음).

데이터 출처 (origin/main 기준):
- data/daily-publication/{wp,blogger}_*.json : 사이트별 하루 발행 영수증 (day=KST 날짜)
- daily_site_traffic_result.json            : WordPress 방문자 (07:07 KST 수집, yesterday_visitors=전날 하루)
- data/blogger_total_pageviews.json          : Blogspot 누적 페이지뷰 위젯값 (07:15 KST 수집, 추정치)
- GitHub Actions 실패 실행 수 (gh api, 최근 24시간)

출력: JSON {"kakao": "<=200자", "email_subject": ..., "email_body": ...}
사용: python3 morning_report.py --repo <저장소 경로> [--ref origin/main] [--date YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import subprocess
import sys

KST = dt.timezone(dt.timedelta(hours=9))
REPO_SLUG = "huh0303-cmyk/-WP-QWEN-autobot"


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout


def show_json(repo: str, rev: str, path: str):
    try:
        return json.loads(git(repo, "show", f"{rev}:{path}"))
    except Exception:
        return None


def rev_before(repo: str, ref: str, path: str, before_iso: str) -> str | None:
    out = git(repo, "log", ref, "-1", f"--before={before_iso}", "--format=%H", "--", path).strip()
    return out or None


def ensure_history(repo: str, days: int = 4) -> None:
    """클라우드 세션은 얕은 클론이라 전일 비교용 이력을 보충한다."""
    try:
        if git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
            since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%d")
            git(repo, "fetch", "-q", f"--shallow-since={since}", "origin", "main")
        else:
            git(repo, "fetch", "-q", "origin", "main")
    except Exception as exc:
        print(f"warning: git fetch 실패: {exc}", file=sys.stderr)


def receipts_for_day(repo: str, ref: str, day: str) -> dict:
    """각 사이트 영수증 파일에서 day와 일치하는 가장 최신 버전을 찾는다."""
    files = [p for p in git(repo, "ls-tree", "--name-only", ref, "data/daily-publication/").split() if p.endswith(".json")]
    result = {}
    for path in files:
        key = path.rsplit("/", 1)[-1][:-5]
        found = None
        for sha in git(repo, "log", ref, "-n", "40", "--format=%H", "--", path).split():
            data = show_json(repo, sha, path)
            if not data:
                continue
            d = data.get("day")
            if d == day:
                found = data
                break
            if d and d < day:
                break
        result[key] = found
    return result


def summarize_receipts(receipts: dict, prefix: str):
    sites = {k: v for k, v in receipts.items() if k.startswith(prefix)}
    published = sorted(k[len(prefix):] for k, v in sites.items() if v and v.get("status") == "PUBLISHED")
    missing = sorted(k[len(prefix):] for k, v in sites.items() if not v or v.get("status") != "PUBLISHED")
    return len(sites), published, missing


def wp_visitors(repo: str, ref: str):
    data = show_json(repo, ref, "daily_site_traffic_result.json") or {}
    recs = [r for r in data.get("records", []) if "blogspot" not in r.get("domain", "") and "tistory" not in r.get("domain", "")]
    y = [r["yesterday_visitors"] for r in recs if isinstance(r.get("yesterday_visitors"), int)]
    p = [r["day_before_yesterday_visitors"] for r in recs if isinstance(r.get("day_before_yesterday_visitors"), int)]
    top = sorted((r for r in recs if isinstance(r.get("yesterday_visitors"), int)), key=lambda r: -r["yesterday_visitors"])[:3]
    errors = [r["domain"] for r in recs if r.get("yesterday_visitors") is None]
    dates = sorted({r.get("date") for r in recs if r.get("date")})
    base = dt.date.fromisoformat(dates[-1]) - dt.timedelta(days=1) if dates else None
    return {
        "visit_day": base,
        "checked_at": data.get("checked_at"),
        "yesterday": sum(y) if y else None,
        "day_before": sum(p) if p else None,
        "counted_sites": len(y),
        "top": [(r["domain"], r["yesterday_visitors"]) for r in top],
        "no_data": errors,
    }


def blogger_pageviews(repo: str, ref: str, now_utc: dt.datetime):
    path = "data/blogger_total_pageviews.json"
    cur = show_json(repo, ref, path) or {}
    prev_sha = rev_before(repo, ref, path, (now_utc - dt.timedelta(hours=20)).isoformat())
    prev = show_json(repo, prev_sha, path) if prev_sha else None

    def table(d):
        return {b["url"]: b["total_pageviews"] for b in (d or {}).get("blogs", []) if isinstance(b.get("total_pageviews"), int)}

    c, p = table(cur), table(prev)
    common = set(c) & set(p)
    return {
        "generated_at": cur.get("generated_at"),
        "prev_generated_at": (prev or {}).get("generated_at"),
        "total": sum(c.values()) if c else None,
        "ok": cur.get("successful"),
        "all": cur.get("total_blogs"),
        "delta": (sum(c[u] for u in common) - sum(p[u] for u in common)) if common else None,
    }


def failed_runs(since_utc: dt.datetime):
    try:
        out = subprocess.run(
            ["gh", "api", f"repos/{REPO_SLUG}/actions/runs?status=failure&per_page=100&created=>={since_utc.strftime('%Y-%m-%dT%H:%M:%SZ')}"],
            check=True, capture_output=True, text=True, timeout=60,
        ).stdout
        data = json.loads(out)
        names = collections.Counter(r["name"] for r in data.get("workflow_runs", []))
        return {"count": data.get("total_count", 0), "top": names.most_common(3)}
    except Exception as exc:  # gh 미인증 등
        return {"count": None, "top": [], "error": str(exc)[:120]}


def recent_work(repo: str, ref: str, since_utc: dt.datetime):
    lines = git(repo, "log", ref, f"--since={since_utc.isoformat()}", "--no-merges", "--format=%s").splitlines()
    return [l for l in lines if "[skip ci]" not in l][:5]


def fmt(n):
    return "확인불가" if n is None else f"{n:,}"


def signed(n):
    return "" if n is None else f"{n:+,}"


def build(repo: str, ref: str, report_date: dt.date):
    now_utc = dt.datetime.now(dt.timezone.utc)
    yday = (report_date - dt.timedelta(days=1)).isoformat()
    receipts = receipts_for_day(repo, ref, yday)
    wp_n, wp_ok, wp_miss = summarize_receipts(receipts, "wp_")
    bs_n, bs_ok, bs_miss = summarize_receipts(receipts, "blogger_")
    wv = wp_visitors(repo, ref)
    bp = blogger_pageviews(repo, ref, now_utc)
    fr = failed_runs(now_utc - dt.timedelta(hours=24))
    work = recent_work(repo, ref, now_utc - dt.timedelta(hours=24))

    md = f"{report_date.month}/{report_date.day}"
    vd = wv["visit_day"]
    vd_s = f"{vd.month}/{vd.day}" if vd else "?"
    wp_delta = None if wv["yesterday"] is None or wv["day_before"] is None else wv["yesterday"] - wv["day_before"]
    kakao_lines = [
        f"[런던 아침보고 {md}]",
        f"WP 어제발행 {len(wp_ok)}/{wp_n}, {vd_s} 방문 {fmt(wv['yesterday'])}" + (f"({signed(wp_delta)})" if wp_delta is not None else ""),
        f"블로그스팟 어제발행 {len(bs_ok)}/{bs_n}, 누적PV {fmt(bp['total'])}" + (f"({signed(bp['delta'])})" if bp["delta"] is not None else ""),
        f"Actions 실패 24h: {fmt(fr['count'])}건",
        "상세는 메일 확인",
    ]
    kakao = "\n".join(kakao_lines)
    if len(kakao) > 200:
        kakao = kakao[:199] + "…"

    def join(xs):
        return ", ".join(xs) if xs else "없음"

    body = [
        f"런던프로젝트 아침 보고 ({report_date.isoformat()}, 기준: 어제 {yday} KST)",
        "",
        "1. WordPress",
        f"- 어제 발행 완료(영수증 PUBLISHED): {len(wp_ok)}/{wp_n}",
        f"- 미완료(발송·대기·실패, PUBLISHED 아님): {join(wp_miss)}",
        f"- {vd or '?'} 하루 방문자 합계: {fmt(wv['yesterday'])}명 (그 전날 {fmt(wv['day_before'])}명, {signed(wp_delta) or '증감 확인불가'}), 집계 사이트 {wv['counted_sites']}곳",
        f"- 방문 상위: {join([f'{d} {v:,}' for d, v in wv['top']])}",
        f"- 방문자 수집 실패: {join(wv['no_data'])}",
        f"- 수집 시각: {wv['checked_at']}",
        "",
        "2. Blogspot",
        f"- 어제 발행 완료(영수증 PUBLISHED): {len(bs_ok)}/{bs_n}",
        f"- 미완료(발송·대기·실패, PUBLISHED 아님): {join(bs_miss)}",
        f"- 누적 페이지뷰(공개 위젯 추정치): {fmt(bp['total'])} (전일 대비 {signed(bp['delta']) or '확인불가'}), 수집 성공 {bp['ok']}/{bp['all']}",
        f"- 수집 시각: {bp['generated_at']} (비교 기준 {bp['prev_generated_at']})",
        "",
        "3. 프로젝트 진행",
        f"- 최근 24시간 GitHub Actions 실패 실행: {fmt(fr['count'])}건"
        + (f" (많은 순: {join([f'{n} {c}건' for n, c in fr['top']])})" if fr["top"] else ""),
        "- 최근 24시간 주요 커밋:",
        *([f"  · {w}" for w in work] or ["  · 없음"]),
        "",
        "※ 숫자는 GitHub에 커밋된 자동 수집 기록 기준이며, 공개 URL 실측 검증(VERIFIED_COMPLETE)이 아닙니다.",
    ]
    return {
        "kakao": kakao,
        "email_subject": f"[런던 아침보고] {report_date.isoformat()} WP {len(wp_ok)}/{wp_n} · 블로그스팟 {len(bs_ok)}/{bs_n}",
        "email_body": "\n".join(body),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--date", help="보고 날짜(KST), 기본=오늘")
    a = ap.parse_args()
    report_date = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(KST).date()
    ensure_history(a.repo)
    json.dump(build(a.repo, a.ref, report_date), sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
