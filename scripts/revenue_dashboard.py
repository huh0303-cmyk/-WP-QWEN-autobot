"""Build docs/revenue_dashboard.json for the control room "수익 창출별" tab.

Read-only. Combines files other workflows already refresh every morning:
  data/adsense_revenue_by_domain.json  (AdSense YTD + site review states)
  data/adsense_daily.json              (AdSense daily earnings, same OAuth)
  docs/social_metrics.json             (YouTube/TikTok/IG/Threads/FB accounts)
  data/blogger_total_pageviews.json    (Blogspot pageview widget)
  config/revenue_manual.json           (numbers no workflow can read yet, dated)

Every channel lands in one group:
  S = money is coming in now
  A = close to a monetization threshold (gap shown)
  B = far off or unclear
Numbers older than STALE_DAYS are flagged stale; unreadable numbers stay null (never 0).
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KST = timezone(timedelta(hours=9))
STALE_DAYS = 3
OUT = ROOT / "docs" / "revenue_dashboard.json"

YPP_SUBS = 1000          # YouTube Partner Program (plus 4,000 watch hours or 10M Shorts views)
TIKTOK_REWARDS_FOLLOWERS = 10000  # TikTok Creator Rewards (plus 100k views in 30 days)
APPROVED_ADSENSE_ROOT = "k-health365.com"
LOW_RPM_USD = 0.5  # below $0.50 per 1,000 visitors the ads are almost surely not showing or not earning


def load(rel: str) -> dict:
    path = ROOT / rel
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def parse_day(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value)[:19]).date() if "T" in str(value) else date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def stale(as_of: date | None, today: date) -> bool:
    return as_of is None or (today - as_of).days > STALE_DAYS


def window_sum(days: dict[str, float], end: date, length: int) -> float | None:
    keys = [(end - timedelta(days=i)).isoformat() for i in range(length)]
    if not any(k in days for k in keys):
        return None
    return round(sum(days.get(k, 0.0) for k in keys), 2)


def trend(cur: float | None, prev: float | None) -> str | None:
    if cur is None or prev is None:
        return None
    if prev == 0:
        return "up" if cur > 0 else "flat"
    change = (cur - prev) / prev
    return "up" if change > 0.1 else "down" if change < -0.1 else "flat"


def series_summary(days: dict[str, float], data_through: date, today: date, extra: dict) -> dict:
    """Common revenue block for an S item from a {YYYY-MM-DD: amount} series."""
    last7 = window_sum(days, data_through, 7)
    prev7 = window_sum(days, data_through - timedelta(days=7), 7)
    last28 = window_sum(days, data_through, 28)
    prev28 = window_sum(days, data_through - timedelta(days=28), 28)
    month_key = data_through.strftime("%Y-%m")
    mtd = round(sum(v for k, v in days.items() if k.startswith(month_key) and k <= data_through.isoformat()), 2)
    spark = [round(days.get((data_through - timedelta(days=i)).isoformat(), 0.0), 3) for i in range(27, -1, -1)]
    block = {
        "latest_day": data_through.isoformat(),
        "latest_day_value": round(days.get(data_through.isoformat(), 0.0), 3),
        "last7": last7, "prev7": prev7, "trend7": trend(last7, prev7),
        "last28": last28, "prev28": prev28, "trend28": trend(last28, prev28),
        "month_to_date": mtd,
        "spark28": spark,
        "stale": stale(data_through, today - timedelta(days=1)),
    }
    block.update(extra)
    return block


def site_visitors(row: dict, domain: str) -> dict:
    """Previous-day visitors from the daily site-traffic workflow + a live 'today' endpoint the page reads."""
    hist = [h for h in row.get("daily_history") or [] if isinstance(h.get("visitors"), (int, float))]
    last7 = hist[-7:]
    prev7 = hist[-14:-7]
    return {
        "yesterday": row.get("yesterday_visitors"),
        "yesterday_delta": row.get("yesterday_delta"),
        "reference_date": row.get("reference_date"),
        "total": row.get("total_visitors"),
        "avg7": round(sum(h["visitors"] for h in last7) / len(last7)) if last7 else None,
        "avg_prev7": round(sum(h["visitors"] for h in prev7) / len(prev7)) if prev7 else None,
        "spark14": [h["visitors"] for h in hist[-14:]],
        "checked_at": row.get("checked_at"),
        # Public, read-only counter on the site itself (CORS allows control.korea365.org).
        "live_url": f"https://{domain}/wp-json/site-stats/v1/visitors",
    }


def adsense_items(today: date) -> tuple[list, list, list, dict]:
    ytd = load("data/adsense_revenue_by_domain.json")
    daily = load("data/adsense_daily.json")
    s, a, b = [], [], []
    domains = ytd.get("domains") or {}
    per_day: dict[str, dict[str, float]] = daily.get("days") or {}
    checked = parse_day(ytd.get("checked_at_kst"))
    visitors = (load("docs/visitor_metrics.json").get("sites") or {})
    meta = {"adsense_checked_at": ytd.get("checked_at_kst"), "adsense_daily_checked_at": daily.get("checked_at_kst")}
    for site in ytd.get("sites") or []:
        dom = site.get("domain") or ""
        state = site.get("state")
        earned = domains.get(dom)
        if state == "READY" and (earned or 0) > 0:
            item = {"key": f"adsense|{dom}", "platform": "WordPress", "name": dom, "kind": "AdSense",
                    "currency": "USD", "cumulative": earned, "cumulative_label": "올해 누적",
                    "source": "AdSense API (매일 07:00 자동)", "read_at": ytd.get("checked_at_kst"),
                    "auto_ads": site.get("auto_ads_enabled")}
            item["visitors"] = site_visitors(visitors.get(dom) or {}, dom)
            traffic = {d: v.get(dom) for d, v in (daily.get("traffic") or {}).items() if v.get(dom)}
            if traffic:
                last = sorted(traffic)[-7:]
                week = {k: sum((traffic[d].get(k) or 0) for d in last) for k in ("page_views", "ad_requests", "impressions", "clicks")}
                item["adsense_traffic"] = {"last_day": last[-1], **{f"last_day_{k}": traffic[last[-1]].get(k) for k in week}, **{f"week_{k}": v for k, v in week.items()}}
            alerts = [a for a in (daily.get("alerts") or []) if a.get("severity") in ("WARNING", "SEVERE")]
            issues = daily.get("policy_issues") or []
            item["adsense_alerts"] = [str(a.get("message") or a.get("type") or "")[:160] for a in alerts][:5]
            item["policy_issues"] = [f"{i.get('entityType', '')} {i.get('site') or i.get('uri') or ''}: {i.get('action') or ''}".strip()[:160] for i in issues][:5]
            series = {d: v.get(dom, 0.0) for d, v in per_day.items()}
            if series:
                # Yesterday KST is the last complete day.
                through = today - timedelta(days=1)
                item.update(series_summary(series, through, today, {}))
                last_month = (through.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
                item["last_month"] = round(sum(v for k, v in series.items() if k.startswith(last_month)), 2)
            else:
                item.update({"latest_day": None, "latest_day_value": None, "month_to_date": None,
                             "stale": stale(checked, today), "daily_missing": "일별 수익은 다음 07:00 자동 실행부터 표시"})
            s.append(item)
        elif state in ("READY", "GETTING_READY"):
            a.append({"key": f"adsense|{dom}", "platform": "WordPress", "name": dom,
                      "status": "승인됨·수익 없음" if state == "READY" else "애드센스 검토 준비 중",
                      "progress": 0.8 if state == "READY" else 0.6,
                      "gap": "승인만 남음" if state == "GETTING_READY" else "광고 노출 확인",
                      "next_action": "글 품질·색인 유지하며 승인 대기" if state == "GETTING_READY" else "광고 코드·자동광고 확인",
                      "read_at": ytd.get("checked_at_kst")})
        else:
            b.append({"key": f"adsense|{dom}", "platform": "WordPress", "name": dom,
                      "status": "애드센스 주의 필요" if state == "NEEDS_ATTENTION" else (state or "상태 모름"),
                      "next_action": "지적 사항 고친 뒤 다시 검토 요청", "read_at": ytd.get("checked_at_kst")})
    return s, a, b, meta


def youtube_and_social(today: date, manual: dict) -> tuple[list, list, list]:
    s, a, b = [], [], []
    social = load("docs/social_metrics.json")
    yt_rev = manual.get("youtube_topik_revenue") or {}
    tk = manual.get("tiktok") or {}
    fb = manual.get("facebook_large_page") or {}
    for acc in social.get("accounts") or []:
        plat = acc.get("platform")
        name = acc.get("name") or acc.get("handle")
        url = acc.get("url")
        if plat == "YouTube":
            subs = acc.get("subscribers")
            channel_id = (url or "").rstrip("/").split("/")[-1]
            if yt_rev and channel_id == yt_rev.get("channel_id"):
                through = parse_day(yt_rev.get("data_through"))
                item = {"key": acc.get("key"), "platform": "YouTube", "name": name, "url": url, "kind": "YouTube 광고",
                        "currency": yt_rev.get("currency", "USD"), "subscribers": subs,
                        "cumulative": yt_rev.get("cumulative"), "cumulative_label": f"{yt_rev.get('cumulative_since', '')[:7]} 이후 누적",
                        "months": yt_rev.get("months"), "source": yt_rev.get("source"), "read_at": yt_rev.get("read_at_kst"),
                        "lag_note": yt_rev.get("data_lag_note"), "automation_gap": yt_rev.get("automation_gap")}
                if through:
                    item.update(series_summary(yt_rev.get("days") or {}, through, today, {}))
                    # Revenue is read by hand; it goes grey 3 days after the read date.
                    item["stale"] = stale(parse_day(yt_rev.get("read_at_kst")), today)
                    item["last_month"] = (yt_rev.get("months") or {}).get((through.replace(day=1) - timedelta(days=1)).strftime("%Y-%m"))
                s.append(item)
                continue
            if subs is None:
                b.append({"key": acc.get("key"), "platform": "YouTube", "name": name, "url": url,
                          "status": "통계 못 읽음", "next_action": "채널 연결 확인", "read_at": acc.get("last_stats_checked_at")})
                continue
            entry = {"key": acc.get("key"), "platform": "YouTube", "name": name, "url": url, "subscribers": subs,
                     "views": acc.get("total_views"), "progress": round(min(subs / YPP_SUBS, 1.0), 3),
                     "gap": f"구독자 {max(YPP_SUBS - subs, 0):,}명 더 (시청 4,000시간 또는 쇼츠 1,000만 회도 필요)",
                     "read_at": acc.get("last_stats_checked_at")}
            if subs >= 200:
                entry.update(status="파트너 기준 근접", next_action="주 2회 이상 꾸준히 발행해 구독자 늘리기")
                a.append(entry)
            else:
                entry.update(status=f"구독자 {subs:,}명", next_action="잘 되는 형식 1~2개만 남기고 집중")
                b.append(entry)
        elif plat == "TikTok":
            followers = acc.get("followers")
            read_at = acc.get("last_successful_at")
            if followers is None and tk and acc.get("handle") == tk.get("handle"):
                followers, read_at = tk.get("followers"), tk.get("followers_read_at_kst")
            if followers is not None and followers >= TIKTOK_REWARDS_FOLLOWERS:
                a.append({"key": acc.get("key"), "platform": "TikTok", "name": f"@{acc.get('handle')}", "url": url,
                          "followers": followers, "views_30d": tk.get("views_30d") if acc.get("handle") == tk.get("handle") else None,
                          "progress": 0.95, "status": "보상 기준 숫자 넘음 · 가입 여부 모름",
                          "gap": "팔로워 1만·30일 조회 10만 기준은 넘음. 1분 넘는 영상만 보상 대상",
                          "next_action": "틱톡 앱 > 크리에이터 도구에서 보상 프로그램 가입 확인", "read_at": read_at,
                          "stale": stale(parse_day(read_at), today)})
            else:
                b.append({"key": acc.get("key"), "platform": "TikTok", "name": f"@{acc.get('handle')}", "url": url,
                          "followers": followers, "status": "팔로워 못 읽음" if followers is None else f"팔로워 {followers:,}",
                          "next_action": "틱톡 통계 연결", "read_at": read_at})
        elif plat in ("Facebook", "Instagram", "Threads"):
            followers = acc.get("followers")
            b.append({"key": acc.get("key"), "platform": plat, "name": name or acc.get("handle"), "url": url,
                      "followers": followers,
                      "status": "팔로워 못 읽음 (토큰 연결 전)" if followers is None else f"팔로워 {followers:,}",
                      "next_action": "Meta 시스템 사용자 토큰으로 통계 읽기 연결", "read_at": acc.get("last_stats_checked_at")})
    if fb.get("followers"):
        a.append({"key": "facebook|large-page", "platform": "Facebook", "name": "페이스북 큰 페이지 (어느 페이지인지 확인 필요)",
                  "followers": fb.get("followers"), "progress": 0.7, "status": "팔로워 약 1.2만 (말씀 기준)",
                  "gap": "수익화 조건은 페이지 화면 '수익화' 메뉴에서 확인",
                  "next_action": "페이지 이름 알려주시면 자동 수집에 추가", "read_at": fb.get("read_at_kst"),
                  "unverified": True})
    return s, a, b


def blogspot(today: date) -> tuple[list, list]:
    a, b = [], []
    pv = load("data/blogger_total_pageviews.json")
    for blog in pv.get("blogs") or []:
        url = blog.get("url") or ""
        host = url.replace("https://", "").rstrip("/")
        views = blog.get("total_pageviews")
        row = {"key": f"blogspot|{host}", "platform": "Blogspot", "name": host, "url": url,
               "pageviews_total": views if isinstance(views, int) else None, "read_at": blog.get("checked_at")}
        if host.endswith("." + APPROVED_ADSENSE_ROOT):
            row.update(status="승인 도메인(k-health365) 하위 블로그", progress=0.75,
                       gap="광고 단위가 켜져 있는지만 확인하면 됨",
                       next_action="블로그 레이아웃에 애드센스 광고가 실제로 뜨는지 확인")
            a.append(row)
        else:
            row.update(status="애드센스 미승인", next_action="애드센스용 글 틀로 꾸준히 발행")
            b.append(row)
    a.sort(key=lambda r: -(r.get("pageviews_total") or 0))
    b.sort(key=lambda r: -(r.get("pageviews_total") or 0))
    return a, b


def focus_actions(s: list, a: list) -> list[str]:
    actions: list[str] = []
    # AdSense sites first: k-health365 is the top daily priority.
    for item in sorted(s, key=lambda i: i["platform"] != "WordPress"):
        vis = (item.get("visitors") or {}).get("yesterday")
        seen = f"어제 방문자 {vis:,}명인데 " if isinstance(vis, int) else ""
        avg7 = (item.get("visitors") or {}).get("avg7")
        week_visits = avg7 * 7 if isinstance(avg7, (int, float)) else None
        low_rpm = (item.get("last7") is not None and week_visits and week_visits >= 700
                   and item["last7"] < week_visits / 1000 * LOW_RPM_USD)
        real = (item.get("adsense_traffic") or {}).get("week_page_views")
        if item["platform"] == "WordPress" and low_rpm and isinstance(real, int) and week_visits and real < week_visits * 0.2:
            actions.append(f"{item['name']}: 애드센스가 센 실제 페이지뷰는 7일 {real:,}회뿐 (사이트 카운터 {week_visits:,}) — 구글 검색 유입 늘리기가 먼저")
        elif item["platform"] == "WordPress" and low_rpm:
            actions.append(f"{item['name']}: 최근 7일 방문자 약 {week_visits:,}명인데 애드센스 ${item['last7']:.2f} — 광고 노출·자동광고 점검")
        elif item["platform"] == "WordPress" and item.get("last7") == 0:
            actions.append(f"{item['name']}: {seen}최근 7일 애드센스 수익 $0 — 광고 노출·자동광고 점검")
        elif item["platform"] == "WordPress" and item.get("latest_day") is None:
            actions.append(f"{item['name']}: {seen}애드센스 누적이 ${item.get('cumulative')}에서 멈춤 — 광고 노출 점검")
        if item["platform"] == "YouTube" and "down" in (item.get("trend7"), item.get("trend28")):
            actions.append(f"{item['name']}: 수익 하락 — 롱폼(강의 모음)·매일 쇼츠 발행으로 시청 시간 회복")
        elif item["platform"] == "YouTube":
            actions.append(f"{item['name']}: 매일 쇼츠 + 주 1~2회 롱폼으로 시청 시간 늘리기")
    for item in sorted(a, key=lambda r: -(r.get("progress") or 0)):
        if len(actions) >= 3:
            break
        if item.get("next_action"):
            actions.append(f"{item['name']}: {item['next_action']}")
    return actions[:3]


def build(today: date | None = None) -> dict:
    today = today or datetime.now(KST).date()
    manual = load("config/revenue_manual.json")
    s1, a1, b1, meta = adsense_items(today)
    s2, a2, b2 = youtube_and_social(today, manual)
    a3, b3 = blogspot(today)
    s = sorted(s1 + s2, key=lambda r: -(r.get("cumulative") or 0))
    a = sorted(a1 + a2 + a3, key=lambda r: -(r.get("progress") or 0))
    coupang = manual.get("coupang_seoulshop") or {}
    b = b1 + b2 + b3 + ([{"key": "coupang|seoulshop", "platform": "쿠팡 파트너스", "name": "서울샵",
                          "status": "구매 기록 없음", "next_action": coupang.get("note"), "read_at": coupang.get("read_at_kst")}] if coupang else [])
    latest_total = sum(i.get("latest_day_value") or 0 for i in s if not i.get("stale"))
    totals = {
        "currency": "USD",
        "cumulative": round(sum(i.get("cumulative") or 0 for i in s), 2),
        "month_to_date": round(sum(i.get("month_to_date") or 0 for i in s), 2),
        "last7": round(sum(i.get("last7") or 0 for i in s), 2),
        "prev7": round(sum(i.get("prev7") or 0 for i in s), 2),
        "last28": round(sum(i.get("last28") or 0 for i in s), 2),
        "prev28": round(sum(i.get("prev28") or 0 for i in s), 2),
        "latest_day_total_fresh": round(latest_total, 3),
        "has_stale": any(i.get("stale") for i in s),
    }
    totals["trend7"] = trend(totals["last7"], totals["prev7"])
    totals["trend28"] = trend(totals["last28"], totals["prev28"])
    counts = {"S": len(s), "A": len(a), "B": len(b)}
    by_platform: dict[str, dict[str, int]] = {}
    for grp, rows in (("S", s), ("A", a), ("B", b)):
        for r in rows:
            by_platform.setdefault(r["platform"], {"S": 0, "A": 0, "B": 0})[grp] += 1
    return {
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "stale_after_days": STALE_DAYS,
        "rules": {
            "S": "지금 돈이 들어오는 곳",
            "A": "수익 기준에 가까운 곳 (기준까지 남은 거리 표시)",
            "B": "아직 멀거나 불분명한 곳",
        },
        "totals": totals,
        "counts": counts,
        "by_platform": by_platform,
        "focus_today": focus_actions(s, a),
        "S": s, "A": a, "B": b,
        "sources": meta,
    }


def main() -> None:
    payload = build()
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"revenue dashboard: S={payload['counts']['S']} A={payload['counts']['A']} B={payload['counts']['B']}")


if __name__ == "__main__":
    main()
