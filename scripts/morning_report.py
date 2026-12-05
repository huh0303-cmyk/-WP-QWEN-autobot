#!/usr/bin/env python3
"""런던프로젝트 아침 보고 · 총장 대시보드 생성기 (2026-12-06, 런던프로젝트클로드).

총장 요청(2026-12-06): "밤새 돈 얼마 벌었나"를 맨 위에, 통제실 숫자는 내림차순으로,
총장이 챙겨야 할 것을 한눈에.

GitHub Actions가 커밋한 기록만 읽는다(클라우드 세션은 사이트 직접 접속이 막혀 있음).
- data/adsense_revenue_by_domain.json : AdSense 예상 수익 (YTD + periods: TODAY/YESTERDAY/LAST_7_DAYS/MONTH_TO_DATE)
- data/youtube_public_metrics_history.json : YouTube 채널 공개 조회수·구독자
- daily_site_traffic_result.json      : WordPress 사이트별 방문자
- data/blogger_total_pageviews.json    : Blogspot 공개 위젯 누적 PV (추정치)
- data/daily-publication/*.json        : 전날(KST) 발행 영수증
- data/domain_billing_snapshot.json    : 도메인 만료일
- gh api                               : 최근 24시간 실패 Actions

출력 JSON: kakao(<=200자), email_subject, email_body(텍스트), html(대시보드 전체 문서)
사용: python3 morning_report.py --repo <저장소> [--ref origin/main] [--date YYYY-MM-DD] [--no-fetch] [--html-out 경로]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import html
import json
import subprocess
import sys

KST = dt.timezone(dt.timedelta(hours=9))
REPO_SLUG = "huh0303-cmyk/-WP-QWEN-autobot"
YPP_SUBS = 1000  # YouTube 파트너 프로그램 광고 수익 기본 조건(구독자)


# ---------------------------------------------------------------- git helpers
def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout


def show_json(repo: str, rev: str | None, path: str):
    if not rev:
        return None
    try:
        return json.loads(git(repo, "show", f"{rev}:{path}"))
    except Exception:
        return None


def rev_before(repo: str, ref: str, path: str, before: dt.datetime) -> str | None:
    out = git(repo, "log", ref, "-1", f"--before={before.isoformat()}", "--format=%H", "--", path).strip()
    return out or None


def ensure_history(repo: str, days: int = 4) -> None:
    try:
        if git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
            since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%d")
            git(repo, "fetch", "-q", f"--shallow-since={since}", "origin", "main")
        else:
            git(repo, "fetch", "-q", "origin", "main")
    except Exception as exc:
        print(f"warning: git fetch 실패: {exc}", file=sys.stderr)


def age_hours(stamp: str | None, now: dt.datetime) -> float | None:
    if not stamp:
        return None
    try:
        t = dt.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=KST)
        return (now - t).total_seconds() / 3600
    except Exception:
        return None


# ---------------------------------------------------------------- collectors
def adsense(repo: str, ref: str, now: dt.datetime):
    path = "data/adsense_revenue_by_domain.json"
    cur = show_json(repo, ref, path) or {}
    prev = show_json(repo, rev_before(repo, ref, path, now - dt.timedelta(hours=20)), path) or {}
    ytd = cur.get("domains") or {}
    pytd = prev.get("domains") or {}
    periods = cur.get("periods") or {}

    def total(p):
        v = periods.get(p) or {}
        return v.get("total") if "error" not in v else None

    ytd_total = round(sum(ytd.values()), 2) if ytd else None
    same = cur.get("checked_at_kst") == prev.get("checked_at_kst")
    delta = round(ytd_total - sum(pytd.values()), 2) if ytd and pytd and not same else None
    by_domain_yday = (periods.get("YESTERDAY") or {}).get("domains") or {}
    rows = sorted(
        ((d, by_domain_yday.get(d), v, round(v - pytd.get(d, 0), 2) if pytd and not same else None) for d, v in ytd.items()),
        key=lambda r: (-(r[1] or 0), -r[2]),
    )
    return {
        "checked_at": cur.get("checked_at_kst"),
        "prev_checked_at": prev.get("checked_at_kst"),
        "today": total("TODAY"),
        "yesterday": total("YESTERDAY"),
        "last7": total("LAST_7_DAYS"),
        "month": total("MONTH_TO_DATE"),
        "ytd": ytd_total,
        "ytd_delta": delta,
        "rows": rows,  # (domain, yesterday, ytd, ytd_delta)
        "has_periods": bool(periods),
    }


def youtube(repo: str, ref: str, now: dt.datetime):
    hist = show_json(repo, ref, "data/youtube_public_metrics_history.json") or {}
    snaps = hist.get("snapshots") or []
    if not snaps:
        return {"rows": [], "checked_at": None, "prev_checked_at": None, "views_delta": None, "max_subs": None}
    cur = snaps[-1]
    cur_t = age_hours(cur.get("checked_at_kst"), now)
    prev = None
    for s in reversed(snaps[:-1]):
        a = age_hours(s.get("checked_at_kst"), now)
        if a is not None and cur_t is not None and a - cur_t >= 18:
            prev = s
            break
    pch = (prev or {}).get("channels") or {}
    rows = []
    for cid, c in (cur.get("channels") or {}).items():
        if not c.get("connected") or c.get("views") is None:
            continue
        p = pch.get(cid) or {}
        dv = c["views"] - p["views"] if isinstance(p.get("views"), int) else None
        ds = c["subscribers"] - p["subscribers"] if isinstance(p.get("subscribers"), int) and isinstance(c.get("subscribers"), int) else None
        rows.append((c.get("name") or cid, dv, c["views"], c.get("subscribers"), ds))
    rows.sort(key=lambda r: (-(r[1] if r[1] is not None else -1), -r[2]))
    subs = [r[3] for r in rows if isinstance(r[3], int)]
    return {
        "checked_at": cur.get("checked_at_kst"),
        "prev_checked_at": (prev or {}).get("checked_at_kst"),
        "rows": rows,  # (name, views_delta, views, subs, subs_delta)
        "views_delta": sum(r[1] for r in rows if r[1] is not None) if prev else None,
        "max_subs": max(subs) if subs else None,
    }


def wordpress(repo: str, ref: str):
    data = show_json(repo, ref, "daily_site_traffic_result.json") or {}
    recs = [r for r in data.get("records", []) if "blogspot" not in r.get("domain", "") and "tistory" not in r.get("domain", "")]
    ok = [r for r in recs if isinstance(r.get("yesterday_visitors"), int)]
    rows = sorted(
        ((r["domain"], r["yesterday_visitors"], r.get("day_before_yesterday_visitors"), r.get("total_posts")) for r in ok),
        key=lambda r: -r[1],
    )
    dates = sorted({r.get("date") for r in recs if r.get("date")})
    visit_day = dt.date.fromisoformat(dates[-1]) - dt.timedelta(days=1) if dates else None
    down = []
    for r in recs:
        if r.get("yesterday_visitors") is None:
            err = " ".join(r.get("errors") or [])
            kind = "도메인 접속 불가(DNS)" if "NameResolution" in err else "SSL 인증서 오류" if "SSL" in err else "방문자 수집 안 됨"
            down.append((r["domain"], kind))
    p = [r[2] for r in rows if isinstance(r[2], int)]
    return {"checked_at": data.get("checked_at"), "visit_day": visit_day, "rows": rows,
            "total": sum(r[1] for r in rows) if rows else None, "prev_total": sum(p) if p else None, "down": down}


def blogspot(repo: str, ref: str, now: dt.datetime):
    path = "data/blogger_total_pageviews.json"
    cur = show_json(repo, ref, path) or {}
    prev = show_json(repo, rev_before(repo, ref, path, now - dt.timedelta(hours=20)), path) or {}
    pv = {b["url"]: b["total_pageviews"] for b in prev.get("blogs", []) if isinstance(b.get("total_pageviews"), int)}
    rows, failed = [], []
    for b in cur.get("blogs", []):
        t = b.get("total_pageviews")
        if not isinstance(t, int):
            failed.append(b.get("title") or b.get("url"))
            continue
        d = t - pv[b["url"]] if b["url"] in pv else None
        rows.append((b.get("title") or b["url"], d, t))
    rows.sort(key=lambda r: (-(r[1] if r[1] is not None else -1), -r[2]))
    return {"checked_at": cur.get("generated_at"), "prev_checked_at": prev.get("generated_at"), "rows": rows,
            "total": sum(r[2] for r in rows) if rows else None,
            "delta": sum(r[1] for r in rows if r[1] is not None) if pv else None, "failed": failed}


def receipts(repo: str, ref: str, day: str):
    files = [p for p in git(repo, "ls-tree", "--name-only", ref, "data/daily-publication/").split() if p.endswith(".json")]
    out = {}
    for path in files:
        key = path.rsplit("/", 1)[-1][:-5]
        found = None
        for sha in git(repo, "log", ref, "-n", "40", "--format=%H", "--", path).split():
            data = show_json(repo, sha, path)
            if not data:
                continue
            if data.get("day") == day:
                found = data
                break
            if data.get("day") and data["day"] < day:
                break
        out[key] = found

    def split(prefix):
        s = {k[len(prefix):]: v for k, v in out.items() if k.startswith(prefix)}
        ok = sorted(k for k, v in s.items() if v and v.get("status") == "PUBLISHED")
        miss = sorted((k, (v or {}).get("status") or "기록 없음") for k, v in s.items() if not v or v.get("status") != "PUBLISHED")
        return len(s), ok, miss

    return split("wp_"), split("blogger_")


def wp_qc(repo: str, ref: str):
    """WordPress 큐·QC 요약 (PR #364가 매일 06:23 KST 커밋). 파일 없으면 None."""
    d = show_json(repo, ref, "data/wp_qc/morning_summary.json")
    return d if isinstance(d, dict) else None


def domains_expiring(repo: str, ref: str, today: dt.date, within_days: int = 60):
    data = show_json(repo, ref, "data/domain_billing_snapshot.json") or {}
    rows = []
    for d, v in (data.get("domains") or {}).items():
        try:
            left = (dt.date.fromisoformat(v.get("expiry_date", "")) - today).days
        except (ValueError, TypeError):
            continue
        if left <= within_days:
            rows.append((d, v.get("expiry_date"), left, v.get("provider")))
    return sorted(rows, key=lambda r: r[2])


def failed_runs(since: dt.datetime):
    try:
        out = subprocess.run(
            ["gh", "api", f"repos/{REPO_SLUG}/actions/runs?status=failure&per_page=100&created=>={since.strftime('%Y-%m-%dT%H:%M:%SZ')}"],
            check=True, capture_output=True, text=True, timeout=60,
        ).stdout
        data = json.loads(out)
        runs = data.get("workflow_runs", [])
        names = collections.Counter(r["name"] for r in runs)
        latest = {}
        for r in runs:
            latest.setdefault(r["name"], r["id"])
        return {"count": data.get("total_count", 0), "top": names.most_common(5), "latest": latest}
    except Exception as exc:
        return {"count": None, "top": [], "error": str(exc)[:120]}


def first_error(run_id) -> str | None:
    """실패 실행 로그에서 원인 한 줄(Error/Exception)을 뽑는다."""
    try:
        jobs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO_SLUG}/actions/runs/{run_id}/jobs"],
                                         check=True, capture_output=True, text=True, timeout=60).stdout)
        for j in jobs.get("jobs", []):
            if j.get("conclusion") != "failure":
                continue
            log = subprocess.run(["gh", "api", f"repos/{REPO_SLUG}/actions/jobs/{j['id']}/logs"],
                                 capture_output=True, text=True, timeout=60).stdout
            for line in log.splitlines():
                body = line.split("Z ", 1)[-1].strip()
                if any(k in body for k in ("Error:", "Error ", "Exception", "error:")) and not body.startswith("##[error]Process completed"):
                    return body[:160]
    except Exception:
        return None
    return None


def proposals(ad, yt, wp, fr, exp, bs_miss, wp_miss):
    """전날 수치로 '돈 버는 제안'을 만든다. (영향 큰 순)"""
    out = []
    # A. 발행을 막는 반복 실패 (글이 안 나가면 조회수·수익 모두 0)
    if fr.get("top") and fr["top"][0][1] >= 10:
        name, cnt = fr["top"][0]
        err = first_error(fr.get("latest", {}).get(name))
        out.append(f"[발행 복구] '{name}' {cnt}회 실패" + (f" (원인: {err})" if err else "")
                   + (f". 고치면 어제 못 나간 Blogspot {len(bs_miss)}곳 발행이 다시 돌 수 있습니다." if "blog" in name.lower()
                      else f". 고치면 어제 못 나간 WP {len(wp_miss)}곳 발행이 다시 돌 수 있습니다." if "WP" in name
                      else ". 원인 수정을 제안합니다."))
    # B. 방문자는 많은데 애드센스 수익이 0인 사이트
    earning = {d for d, _, v, _ in ad["rows"] if v and v > 0}
    zero = [(d, v) for d, v, _, _ in wp["rows"] if d not in earning][:3]
    if zero:
        out.append("[광고 수익 0] 방문 많은데 수익 없는 사이트: " + ", ".join(f"{d} {v:,}명" for d, v in zero)
                   + ". 애드센스 사이트 승인·광고 게재 상태 확인을 제안합니다(현재 수익 기록 사이트: " + (", ".join(sorted(earning)) or "없음") + ").")
    # C. 유튜브 급성장 채널 → 같은 형식 증산
    if yt["rows"] and (yt["rows"][0][1] or 0) >= 300:
        nm, dv, v, s, _ = yt["rows"][0]
        out.append(f"[유튜브 증산] {nm} 하루 +{dv:,}회로 가장 빠릅니다. 같은 형식 영상을 하루 1개 더 올리는 것을 제안합니다.")
    # D. 1,000명 이상 채널 수익 미연결
    big = [r for r in yt["rows"] if isinstance(r[3], int) and r[3] >= YPP_SUBS]
    if big:
        out.append(f"[유튜브 수익] {big[0][0]} 구독 {big[0][3]:,}명. 수익화(YPP) 상태 확인과 수익 조회 권한 연결이 필요합니다.")
    # E. 방문자 급감 사이트
    drops = sorted(((d, v, p) for d, v, p, _ in wp["rows"] if isinstance(p, int) and p - v >= 300 and v < p * 0.7),
                   key=lambda r: r[1] - r[2])[:2]
    if drops:
        out.append("[방문 급감] " + ", ".join(f"{d} {p:,}→{v:,}" for d, v, p in drops)
                   + ". 상위 글 검색 노출(GSC)과 최근 발행 중단 여부 점검을 제안합니다.")
    # F. 만료 도메인
    gone = [d for d, _, left, _ in exp if left < 0]
    if gone:
        out.append(f"[도메인] 만료 {len(gone)}개({', '.join(gone)}). 갱신할지 정리할지 결정이 필요합니다. 갱신은 비용이 들어 승인 필요.")
    return out


# ---------------------------------------------------------------- formatting
def n(v):
    return "확인불가" if v is None else f"{v:,}"


def sg(v):
    return "" if v is None else f"{v:+,}"


def usd(v):
    if v is None:
        return "확인불가"
    return f"-${abs(v):,.2f}" if v < 0 else f"${v:,.2f}"


def build(repo: str, ref: str, report_date: dt.date, actions: dict | None = None):
    now = dt.datetime.now(dt.timezone.utc)
    yday = (report_date - dt.timedelta(days=1)).isoformat()
    ad = adsense(repo, ref, now)
    yt = youtube(repo, ref, now)
    wp = wordpress(repo, ref)
    bs = blogspot(repo, ref, now)
    (wp_n, wp_ok, wp_miss), (bs_n, bs_ok, bs_miss) = receipts(repo, ref, yday)
    exp = domains_expiring(repo, ref, report_date)
    qc = wp_qc(repo, ref)
    fr = failed_runs(now - dt.timedelta(hours=24))

    # ---- 총장이 챙길 것 (중요도 순)
    todo: list[str] = []
    for d, kind in wp["down"]:
        if kind != "방문자 수집 안 됨":
            todo.append(f"[사이트] {d}: {kind}. 접속 확인 필요")
    for d, e, left, prov in exp:
        state = f"이미 만료, {-left}일 지남" if left < 0 else f"{left}일 남음"
        todo.append(f"[도메인] {d} 만료일 {e} ({state}, {prov})")
    big = [r[0] for r in yt["rows"] if isinstance(r[3], int) and r[3] >= YPP_SUBS]
    if big:
        todo.append(f"[수익] 유튜브 수익 미연결: {', '.join(big)} (구독 {YPP_SUBS:,}명 이상). 수익 조회 권한 연결 필요")
    if ad["yesterday"] == 0:
        todo.append("[수익] 애드센스 어제 수익 $0. 광고 노출 상태 확인")
    if qc and (qc.get("qc") or {}).get("needs_owner"):
        todo.append(f"[WP 검수] 총장 확인 필요 {qc['qc']['needs_owner']}건 → {qc.get('dashboard_url', '')}")
    if wp_miss:
        todo.append(f"[발행] WordPress 어제 미완료 {len(wp_miss)}/{wp_n}곳")
    if bs_miss:
        todo.append(f"[발행] Blogspot 어제 미완료 {len(bs_miss)}/{bs_n}곳")
    if fr["count"]:
        top = fr["top"][0]
        todo.append(f"[자동화] 실패 실행 {fr['count']}건 (최다: {top[0]} {top[1]}건)")
    if bs["failed"]:
        todo.append(f"[집계] Blogspot 페이지뷰 수집 실패 {len(bs['failed'])}곳")
    for label, stamp in (("애드센스", ad["checked_at"]), ("WP 방문자", wp["checked_at"]), ("블로그스팟 PV", bs["checked_at"])):
        a = age_hours(stamp, now)
        if a is not None and a > 30:
            todo.append(f"[집계] {label} 데이터가 {int(a)}시간 전 값")

    props = proposals(ad, yt, wp, fr, exp, bs_miss, wp_miss)[:3]
    acts = (actions or {}).get("done") or []
    act_skips = (actions or {}).get("skipped") or []

    # ---- 카톡 (200자)
    md = f"{report_date.month}/{report_date.day}"
    if ad["yesterday"] is not None:
        money = f"애드센스 어제 {usd(ad['yesterday'])}·이번달 {usd(ad['month'])}"
    else:
        money = f"애드센스 누적 {usd(ad['ytd'])}" + (f"(하루 {usd(ad['ytd_delta'])})" if ad["ytd_delta"] is not None else "")
    yt_line = f"유튜브 조회 {sg(yt['views_delta']) or '확인불가'}(수익 미연결)"
    kakao = "\n".join([
        f"[런던 아침보고 {md}]",
        f"💰{money}",
        yt_line,
        f"WP 방문 {n(wp['total'])}·발행 {len(wp_ok)}/{wp_n}",
        f"블로그스팟 PV {sg(bs['delta']) or '확인불가'}·발행 {len(bs_ok)}/{bs_n}",
        f"💡제안 {len(props)}·이미 한 일 {len(acts)}·챙길 것 {len(todo)} → 메일",
    ])
    qc_lines = [str(x) for x in (qc or {}).get("lines") or []]
    if qc_lines and len(kakao) + len(qc_lines[0]) + 1 <= 185:
        kakao += "\n" + qc_lines[0]
    if props:
        kakao += "\n1순위: " + props[0].split("]", 1)[0].lstrip("[")
    if len(kakao) > 200:
        kakao = kakao[:199] + "…"

    # ---- 텍스트 메일
    vd = wp["visit_day"]
    T = [f"런던프로젝트 아침 보고 {report_date.isoformat()} (발행 기준일 {yday} KST)", ""]
    T += ["■ 1. 밤새 번 돈",
          f"- 애드센스 오늘(지금까지) {usd(ad['today'])} / 어제 {usd(ad['yesterday'])} / 최근7일 {usd(ad['last7'])} / 이번달 {usd(ad['month'])} / 올해 {usd(ad['ytd'])}",
          f"- 올해 누적의 하루 변화: {usd(ad['ytd_delta'])} (수집 {ad['checked_at']} / 비교 {ad['prev_checked_at']})"]
    if not ad["has_periods"]:
        T.append("- 오늘·어제·이번달 값은 수익 수집 개선분이 main에 반영된 다음 날부터 표시됩니다")
    for d, y, v, dd in ad["rows"][:10]:
        T.append(f"  · {d}: 어제 {usd(y) if y is not None else '-'} / 올해 {usd(v)}")
    T.append(f"- 유튜브 수익: 아직 연결 안 됨(YouTube Analytics 수익 권한 필요). 구독 {YPP_SUBS:,}명 이상 채널: "
             + (", ".join(f"{r[0]} {r[3]:,}명" for r in yt["rows"] if isinstance(r[3], int) and r[3] >= YPP_SUBS) or "없음"))
    T += ["", "■ 2. 오늘의 돈 버는 제안 (비서실장)"] + ([f"{i}. {p}" for i, p in enumerate(props[:3], 1)] or ["- 없음"])
    T += ["", "■ 3. 이미 한 일 (승인 없이 가능한 안전한 조치)"] + ([f"- {x}" for x in acts] or ["- 없음"])
    if act_skips:
        T += [f"  (건너뜀: {'; '.join(act_skips[:5])})"]
    if qc:
        q, qq = qc.get("queue") or {}, qc.get("qc") or {}
        T += ["", "■ WordPress 큐·QC"] + [f"- {x}" for x in qc_lines]
        T += [f"- 큐 {q.get('filled_slots', '?')}/{q.get('target_slots', '?')} · 평균 QC {qq.get('avg_qc_score', '?')} · 자동수정 {qq.get('auto_fixed', 0)} · 보류 {qq.get('held', 0)} · 총장 확인 {qq.get('needs_owner', 0)}"]
        T += [f"  · {i.get('site_id')}: {i.get('title')} → {i.get('action')} {i.get('edit_url', '')}" for i in (qc.get("owner_items") or [])[:10]]
        if qc.get("dashboard_url"):
            T += [f"- 검수 화면: {qc['dashboard_url']} (수집 {qc.get('generated_at_kst')})"]
    T += ["", "■ 4. 총장이 챙길 것"] + ([f"- {t}" for t in todo] or ["- 없음"])
    T += ["", f"■ 5. WordPress 방문자 ({vd} 하루, 많은 순)"]
    T += [f"  {i}. {d} {v:,} ({sg(v - p) if isinstance(p, int) else '-'})" for i, (d, v, p, _) in enumerate(wp["rows"][:15], 1)]
    T += [f"  합계 {n(wp['total'])} (전날 {n(wp['prev_total'])})"]
    T += ["", "■ 6. Blogspot 하루 페이지뷰 증가 (많은 순, 공개 위젯 추정치)"]
    T += [f"  {i}. {t} {sg(d) or '-'} (누적 {v:,})" for i, (t, d, v) in enumerate(bs["rows"][:15], 1)]
    T += ["", "■ 7. 유튜브 채널 하루 조회 증가 (많은 순)"]
    T += [f"  {i}. {nm} {sg(d) or '-'} (누적 {v:,}, 구독 {n(s)})" for i, (nm, d, v, s, _) in enumerate(yt["rows"][:15], 1)]
    T += ["", "■ 8. 어제 발행 미완료",
          "- WP: " + (", ".join(f"{k}({s})" for k, s in wp_miss) or "없음"),
          "- Blogspot: " + (", ".join(f"{k}({s})" for k, s in bs_miss) or "없음"),
          "", "■ 9. 자동화 실패 (최근 24시간, 많은 순)"]
    T += [f"  · {nm} {c}건" for nm, c in fr["top"]] or ["  · 없음"]
    T += ["", "※ GitHub에 커밋된 자동 수집 기록 기준. VERIFIED_COMPLETE 아님. 애드센스는 예상 수익(USD)."]
    text = "\n".join(T)

    # ---- HTML 대시보드
    def table(head, rows):
        h = "".join(f"<th>{html.escape(str(x))}</th>" for x in head)
        b = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
        return f"<table><thead><tr>{h}</tr></thead><tbody>{b or '<tr><td colspan=9>데이터 없음</td></tr>'}</tbody></table>"

    def kpi(label, value, sub="", cls="kpi"):
        return (f'<div class="{cls}"><div class=l>{html.escape(label)}</div><div class=v>{html.escape(value)}</div>'
                f"<div class=s>{html.escape(sub)}</div></div>")

    if ad["yesterday"] is not None:
        money_main, money_label = usd(ad["yesterday"]), "💰 애드센스 어제 예상 수익"
    else:
        money_main, money_label = usd(ad["ytd_delta"]), "💰 애드센스 하루 변화(누적 차이)"
    gen = dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    qc_html = ""
    if qc:
        items = "".join(f"<li>{html.escape(x)}</li>" for x in qc_lines)
        owner = table(["사이트", "글", "할 일"], [(i.get("site_id", ""), i.get("title", ""), i.get("action", "")) for i in (qc.get("owner_items") or [])[:10]])
        link = html.escape(str(qc.get("dashboard_url") or ""))
        qc_html = (f"<h2>WordPress 큐·QC</h2><ul class=todo style=\"background:#f5f3ff;border-color:#ddd6fe\">{items or '<li>요약 없음</li>'}</ul>"
                   + (owner if qc.get("owner_items") else "")
                   + (f"<div class=meta><a href=\"{link}\">검수 화면 열기</a> · 수집 {html.escape(str(qc.get('generated_at_kst')))}</div>" if link else ""))
    H = f"""<!DOCTYPE html><html lang=ko><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>총장 아침 대시보드</title><style>
body{{font-family:'Noto Sans KR',system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1f2937;font-size:15px;line-height:1.6}}
main{{max-width:880px;margin:0 auto;padding:20px}} h1{{font-size:22px;margin:0 0 4px}} h2{{font-size:17px;margin:28px 0 8px;border-left:4px solid #2563EB;padding-left:8px}}
.meta{{color:#6b7280;font-size:13px}} .kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:14px}}
.kpi{{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:12px}} .kpi .l{{font-size:12px;color:#6b7280}} .kpi .v{{font-size:22px;font-weight:700}} .kpi .s{{font-size:12px;color:#6b7280}}
.money .v{{color:#047857}} ul.todo,ol.todo{{background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;padding:12px 12px 12px 30px;margin:0}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e5e7eb;font-size:14px}} th,td{{padding:6px 10px;border-bottom:1px solid #f0f1f3;text-align:left}} th{{background:#f3f4f6;font-weight:600}}
.note{{font-size:12px;color:#6b7280;margin-top:24px}}
</style></head><body><main>
<h1>총장 아침 대시보드 · {report_date.isoformat()}</h1>
<div class=meta>발행 기준일 {yday} KST · 생성 {gen} KST</div>
<div class=kpis>
{kpi(money_label, money_main, f"이번달 {usd(ad['month'])} · 올해 {usd(ad['ytd'])}", "kpi money")}
{kpi('유튜브 하루 조회', sg(yt['views_delta']) or '확인불가', "수익 미연결 · 조회수 기준")}
{kpi(f'WP 방문 ({vd})', n(wp['total']), f"전날 {n(wp['prev_total'])}")}
{kpi('블로그스팟 하루 PV', sg(bs['delta']) or '확인불가', f"누적 {n(bs['total'])}")}
{kpi('어제 발행', f"{len(wp_ok) + len(bs_ok)}/{wp_n + bs_n}", f"WP {len(wp_ok)}/{wp_n} · BS {len(bs_ok)}/{bs_n}")}
{kpi('자동화 실패 24h', n(fr['count']))}
</div>
<h2>💡 오늘의 돈 버는 제안</h2><ol class=todo style="background:#ecfdf5;border-color:#a7f3d0">{''.join(f'<li>{html.escape(p)}</li>' for p in props[:3]) or '<li>없음</li>'}</ol>
<h2>이미 한 일</h2><ul class=todo style="background:#eff6ff;border-color:#bfdbfe">{''.join(f'<li>{html.escape(x)}</li>' for x in acts) or '<li>없음</li>'}</ul>
{qc_html}
<h2>총장이 챙길 것</h2><ul class=todo>{''.join(f'<li>{html.escape(t)}</li>' for t in todo) or '<li>없음</li>'}</ul>
<h2>💰 애드센스 사이트별 (어제 많은 순)</h2>
{table(['사이트', '어제', '올해 누적', '누적 하루 변화'], [(d, usd(y) if y is not None else '-', usd(v), usd(dd) if dd is not None else '-') for d, y, v, dd in ad['rows']])}
<div class=meta>오늘 {usd(ad['today'])} · 최근 7일 {usd(ad['last7'])} · 수집 {html.escape(str(ad['checked_at']))} · 유튜브 수익은 아직 미연결</div>
<h2>WordPress 방문자 ({vd}, 많은 순)</h2>
{table(['#', '사이트', '방문', '전날 대비', '글 수'], [(i, d, f'{v:,}', sg(v - p) if isinstance(p, int) else '-', n(t)) for i, (d, v, p, t) in enumerate(wp['rows'], 1)])}
<div class=meta>수집 {html.escape(str(wp['checked_at']))}</div>
<h2>Blogspot 하루 페이지뷰 증가 (많은 순)</h2>
{table(['#', '블로그', '하루 증가', '누적'], [(i, t, sg(d) or '-', f'{v:,}') for i, (t, d, v) in enumerate(bs['rows'], 1)])}
<div class=meta>수집 {html.escape(str(bs['checked_at']))} · 비교 {html.escape(str(bs['prev_checked_at']))} · 공개 위젯 추정치</div>
<h2>유튜브 채널 하루 조회 증가 (많은 순)</h2>
{table(['#', '채널', '하루 조회', '누적 조회', '구독자', '구독 변화'], [(i, nm, sg(d) or '-', f'{v:,}', n(s), sg(ds) or '-') for i, (nm, d, v, s, ds) in enumerate(yt['rows'], 1)])}
<div class=meta>수집 {html.escape(str(yt['checked_at']))} · 비교 {html.escape(str(yt['prev_checked_at']))}</div>
<h2>어제 발행 미완료</h2>
{table(['구분', '사이트', '상태'], [('WP', k, s) for k, s in wp_miss] + [('Blogspot', k, s) for k, s in bs_miss])}
<h2>자동화 실패 (최근 24시간, 많은 순)</h2>
{table(['워크플로', '실패'], fr['top'])}
<p class=note>GitHub에 커밋된 자동 수집 기록 기준이며 VERIFIED_COMPLETE가 아닙니다. 애드센스는 예상 수익(USD), 블로그스팟 PV는 공개 위젯 추정치입니다.</p>
</main></body></html>"""

    subject = f"[런던 아침보고] {report_date.isoformat()} 💰{money_main} · 제안 {len(props[:3])}건 · 챙길 것 {len(todo)}건"
    return {"kakao": kakao, "email_subject": subject, "email_body": text, "html": H}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--date")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--html-out", help="대시보드 HTML을 이 경로에도 저장")
    ap.add_argument("--actions", help="morning_actions.py 출력 JSON 경로 (이미 한 일)")
    a = ap.parse_args()
    report_date = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(KST).date()
    if not a.no_fetch:
        ensure_history(a.repo)
    actions = None
    if a.actions:
        try:
            with open(a.actions, encoding="utf-8") as f:
                actions = json.load(f)
        except Exception as exc:
            actions = {"done": [], "skipped": [f"조치 기록 읽기 실패: {exc}"]}
    out = build(a.repo, a.ref, report_date, actions)
    if a.html_out:
        with open(a.html_out, "w", encoding="utf-8") as f:
            f.write(out["html"])
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
