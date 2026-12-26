#!/usr/bin/env python3
"""Daily dashboard: GSC clicks across the managed web portfolio. Runs 07:00 KST.
Metrics per site (reference day = day before yesterday KST, so GSC data is more settled):
 1 day-before-yesterday search clicks (daily traffic proxy) + delta vs three days ago
 2 cumulative clicks (GSC, all available history) + delta (= reference-day clicks)
 3 content count (WP REST / Blogger feed) + delta vs previous snapshot
 4 latest publish dates (WordPress REST / Blogger, Tistory, Naver public feeds)
 5 GSC sitemap indexed URL count + delta vs previous snapshot (not search impressions)
"""
import datetime as dt
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote, urlparse

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gsc_unified_ranking import WP23, BLOGSPOT31

ROOT = Path(__file__).resolve().parents[1]
KST = dt.timezone(dt.timedelta(hours=9))
OUT = ROOT / "docs" / "dashboard.json"
HIST = ROOT / "data" / "dashboard_history.json"
PAGEVIEWS_HIST = ROOT / "data" / "blogger_pageviews_history.json"
EMPTY = dict(clicks=None, clicks_delta=None, impressions=None, impressions_delta=None,
             cumulative=None, cumulative_delta=None, cumulative_impressions=None,
             google_indexed=None, google_indexed_delta=None, google_indexed_status="GSC_INDEX_COUNT_UNAVAILABLE",
             google_indexed_checked_at=None)
SEARCH_EMPTY = dict(clicks=None, clicks_delta=None, impressions=None, impressions_delta=None,
                    cumulative=None, cumulative_delta=None, cumulative_impressions=None)


def token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["GOOGLE_METRICS_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_METRICS_CLIENT_SECRET"],
        "refresh_token": os.environ["GOOGLE_METRICS_REFRESH_TOKEN"],
        "grant_type": "refresh_token"}, timeout=20)
    r.raise_for_status()
    return r.json()["access_token"]


def gsc(h, prop, body):
    u = "https://www.googleapis.com/webmasters/v3/sites/" + quote(prop, safe="") + "/searchAnalytics/query"
    r = requests.post(u, headers=h, json=body, timeout=40)
    return r.json().get("rows", []) if r.status_code == 200 else None


def prop_for(url, props):
    exact = url.rstrip("/") + "/"
    if exact in props:
        return exact
    host = url.split("://", 1)[-1].split("/", 1)[0].lower()
    m = [p for p in props if p.startswith("sc-domain:") and (host == p[10:] or host.endswith("." + p[10:]))]
    return max(m, key=len) if m else None


def indexed_sitemap_count(h, prop):
    """Do not substitute deprecated sitemap indexed counts for Page Indexing totals.

    Exact Page Indexing report totals must be captured from the Search Console UI.
    The supported API does not expose that aggregate.
    """
    return None, "GSC_PAGE_INDEXING_REPORT_UI_ONLY"


def apply_core_index(rows, records):
    """Overlay fresh URL-Inspection published-post counts on dashboard rows.

    This is deliberately a separate metric from google_indexed (the Page
    Indexing report total, which the API does not expose and which is only
    refreshed by a manual UI snapshot). google_indexed_posts can be collected
    every day, so its delta is the daily index movement signal.
    """
    by_url = {str(r.get("url", "")).rstrip("/").lower(): r for r in records}
    for row in rows:
        metric = by_url.get(str(row.get("url", "")).rstrip("/").lower(), {})
        row["google_indexed_posts"] = metric.get("indexed")
        row["google_indexed_posts_delta"] = metric.get("indexed_delta")
        row["google_indexed_posts_confirmed"] = metric.get("index_confirmed")
        row["google_indexed_posts_unknown"] = metric.get("index_unknown")
        row["google_indexed_posts_total"] = metric.get("index_total")
        row["google_indexed_posts_partial"] = bool(metric.get("index_partial", True))
        row["google_indexed_posts_checked_at"] = metric.get("index_checked_at")
        row["google_indexed_posts_source"] = metric.get("index_source")
    return rows


def kst_publish_date(value, *, assume_utc=False):
    """Normalize a public publication timestamp before taking its Korean date."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        stamp = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (TypeError, ValueError, OverflowError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc if assume_utc else KST)
    return stamp.astimezone(KST).date().isoformat()


def content_metadata(url, platform):
    """Return published content count and latest publish date using lightweight public endpoints."""
    try:
        if platform in {"wordpress", "newsroom"}:
            endpoint = url.rstrip("/") + "/wp-json/wp/v2/posts?per_page=1&orderby=date&order=desc&_fields=id,date,date_gmt"
            r = requests.get(endpoint, timeout=25)
            if r.ok:
                total = int(r.headers["X-WP-Total"]) if "X-WP-Total" in r.headers else None
                items = r.json()
                latest = (kst_publish_date(items[0].get("date_gmt"), assume_utc=True)
                          or kst_publish_date(items[0].get("date"))) if items else None
                return {"content_count": total, "latest_publish_date": latest or None}
        elif platform == "blogspot":
            # Blogger's public JSON feed is readable without OAuth for public blogs.
            endpoint = url.rstrip("/") + "/feeds/posts/summary?alt=json&max-results=1&orderby=published"
            r = requests.get(endpoint, timeout=25)
            if r.ok:
                feed = r.json().get("feed", {})
                total = feed.get("openSearch$totalResults", {}).get("$t")
                entries = feed.get("entry", [])
                latest = None
                if entries:
                    # Blogger Atom JSON represents published as an object:
                    # {"$t": "2026-11-06T..."}. Older/custom feeds may expose
                    # a list, so accept both shapes without discarding the count.
                    published = entries[0].get("published")
                    if isinstance(published, dict):
                        latest = kst_publish_date(published.get("$t"))
                    elif isinstance(published, list):
                        for item in published:
                            if isinstance(item, dict):
                                candidate = kst_publish_date(item.get("$t"))
                                if candidate:
                                    latest = candidate
                                    break
                return {"content_count": int(total) if total is not None else None,
                        "latest_publish_date": latest}
        elif platform in {"tistory", "naver"}:
            # Tistory and Naver public RSS feeds expose recent published dates.
            # Their feeds are capped, so do not mistake feed item count for total posts.
            if platform == "tistory":
                endpoint = url.rstrip("/") + "/rss"
            else:
                blog_id = urlparse(url).path.strip("/").split("/")[0]
                if not blog_id:
                    return {"content_count": None, "latest_publish_date": None}
                endpoint = "https://rss.blog.naver.com/" + quote(blog_id, safe="") + ".xml"
            r = requests.get(endpoint, timeout=25, headers={"User-Agent": "Mozilla/5.0 LondonProjectDashboard/1.0"})
            if r.ok:
                root = ET.fromstring(r.content)
                item = root.find(".//channel/item")
                latest = None
                if item is not None:
                    published = item.findtext("pubDate") or item.findtext("{http://purl.org/dc/elements/1.1/}date")
                    if published:
                        try:
                            latest = parsedate_to_datetime(published).date().isoformat()
                        except (TypeError, ValueError, OverflowError):
                            try:
                                latest = dt.datetime.fromisoformat(published.replace("Z", "+00:00")).date().isoformat()
                            except (TypeError, ValueError):
                                latest = None
                return {"content_count": None, "latest_publish_date": latest}
        return {"content_count": None, "latest_publish_date": None}
    except Exception:
        return {"content_count": None, "latest_publish_date": None}


def content_count(url, platform):
    # Compatibility wrapper for existing callers.
    return content_metadata(url, platform).get("content_count")



def blogger_access_token():
    """Read Blogger API credentials separately from Search Console credentials."""
    values = {
        "client_id": os.getenv("BLOGGER_GOOGLE_CLIENT_ID") or os.getenv("GOOGLE_METRICS_CLIENT_ID"),
        "client_secret": os.getenv("BLOGGER_GOOGLE_CLIENT_SECRET") or os.getenv("GOOGLE_METRICS_CLIENT_SECRET"),
        "refresh_token": os.getenv("BLOGGER_GOOGLE_REFRESH_TOKEN") or os.getenv("GOOGLE_METRICS_REFRESH_TOKEN"),
        "grant_type": "refresh_token",
    }
    if not all(values.values()):
        return None, "BLOGGER_AND_GOOGLE_METRICS_OAUTH_SECRETS_MISSING"
    try:
        response = requests.post("https://oauth2.googleapis.com/token", data=values, timeout=20)
        response.raise_for_status()
        return response.json().get("access_token"), None
    except (requests.RequestException, ValueError):
        return None, "BLOGGER_OAUTH_REFRESH_FAILED"


def scrape_widget_pageviews(url):
    """Read the public Blogger Stats widget's cumulative pageview number.

    This is an approximate dashboard signal, not an analytics-grade metric.
    The widget title and following Archive heading delimit the relevant block;
    the last integer in that block is the displayed cumulative total.
    """
    response = requests.get(url.rstrip("/") + "/", timeout=25,
                            headers={"User-Agent": "Mozilla/5.0 (compatible; LondonProjectDashboard/1.0)"})
    response.raise_for_status()
    source = response.text
    match = re.search(r"Total\s+Pageviews(.*?)Archive", source, flags=re.I | re.S)
    if not match:
        # Blogger themes may wrap the title in markup or use non-breaking spaces.
        plain = html.unescape(re.sub(r"<[^>]+>", " ", source))
        match = re.search(r"Total\s+Pageviews(.*?)Archive", plain, flags=re.I | re.S)
        if not match:
            raise ValueError("TOTAL_PAGEVIEWS_WIDGET_NOT_FOUND")
        block = match.group(1)
    else:
        block = match.group(1)
    # Remove graph SVG labels: they can contain axis values larger than the visible counter.
    block = re.sub(r"<(script|style|svg|noscript)\b.*?</\1>", " ", block, flags=re.I | re.S)
    block = html.unescape(block)
    block = re.sub(r"<[^>]+>", " ", block)
    numbers = re.findall(r"(?<![\w.])\d[\d,]*(?![\w.])", block)
    if not numbers:
        raise ValueError("TOTAL_PAGEVIEWS_NUMBER_NOT_FOUND")
    # The first remaining number is the counter; the last can be a chart axis label.
    return int(numbers[0].replace(",", ""))


def collect_blogger_pageviews(portfolio, now):
    """Read public Total Pageviews widgets; prefer Blogger API, scrape as fallback.

    Totals are used only as a directional dashboard signal. Daily change is
    calculated from the previous saved daily snapshot; the first successful
    scrape establishes a baseline and correctly shows no fabricated delta.
    """
    try:
        history = json.loads(PAGEVIEWS_HIST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        history = {"days": {}}
    history.setdefault("days", {})
    today = now.date().isoformat()
    previous = history["days"].get((now.date() - dt.timedelta(days=1)).isoformat(), {})
    access_token, token_error = blogger_access_token()
    current, rows = {}, []
    for blog in portfolio.get("channels", []):
        url = str(blog.get("blogspot") or "").rstrip("/")
        site_key = str(blog.get("site_key") or "").strip()
        blog_id = str(blog.get("destination_id") or "").strip()
        key = site_key or url
        row = {"key": key, "site_key": site_key, "url": url,
               "title": blog.get("title") or url, "total_pageviews": None,
               "daily_pageviews": None, "status": token_error or "BLOGGER_VIEWS_UNAVAILABLE",
               "checked_at": None, "history": [], "source": None}
        total = None
        # Try the official API first, but do not let its common 403 block the public widget.
        if access_token and blog_id:
            try:
                response = requests.get(
                    "https://www.googleapis.com/blogger/v3/blogs/" + quote(blog_id, safe=""),
                    params={"view": "ADMIN"},
                    headers={"Authorization": "Bearer " + access_token}, timeout=20)
                if response.ok:
                    payload = response.json()
                    views = payload.get("views") or {}
                    candidate = views.get("total") or views.get("allTime")
                    if isinstance(candidate, (int, float)) and candidate >= 0:
                        total = int(candidate)
                        row["source"] = "blogger_api"
                else:
                    row["api_status"] = "BLOGGER_API_HTTP_" + str(response.status_code)
            except (requests.RequestException, ValueError, TypeError):
                row["api_status"] = "BLOGGER_API_REQUEST_FAILED"
        if total is None and url:
            try:
                total = scrape_widget_pageviews(url)
                row["source"] = "public_stats_widget"
                row["api_status"] = row.get("api_status", "API_NOT_USED_OR_UNAVAILABLE")
            except (requests.RequestException, ValueError, TypeError) as exc:
                row["status"] = str(exc) if str(exc).startswith("TOTAL_PAGEVIEWS_") else "WIDGET_SCRAPE_FAILED"
        if total is not None:
            row["total_pageviews"] = total
            row["checked_at"] = now.isoformat()
            old = previous.get(key)
            if old is not None and total >= int(old):
                row["daily_pageviews"] = total - int(old)
                row["status"] = "OK" if row["source"] == "blogger_api" else "OK_WIDGET_ESTIMATE"
            elif old is not None:
                row["status"] = "COUNTER_RESET_BASELINE_REQUIRED"
            else:
                row["status"] = "BASELINE_PENDING"
            current[key] = total
        elif not row.get("status", "").startswith("TOTAL_PAGEVIEWS_") and row.get("status") != "WIDGET_SCRAPE_FAILED":
            row["status"] = row.get("api_status", token_error or "WIDGET_SCRAPE_FAILED")
        rows.append(row)
    # Store only values actually collected today. A failed scrape must not be
    # carried forward as if it were a fresh observation, or it would fake a zero delta.
    if current:
        history["days"][today] = current
    for old_day in sorted(history["days"])[:-60]:
        del history["days"][old_day]
    PAGEVIEWS_HIST.parent.mkdir(parents=True, exist_ok=True)
    PAGEVIEWS_HIST.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    dates = sorted(history["days"])[-30:]
    for row in rows:
        key = row["key"]
        series = []
        for day in dates:
            total_value = history["days"].get(day, {}).get(key)
            prev_day = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
            old = history["days"].get(prev_day, {}).get(key)
            daily = int(total_value)-int(old) if total_value is not None and old is not None and int(total_value)>=int(old) else None
            series.append({"date": day, "daily_pageviews": daily, "total_pageviews": total_value})
        row["history"] = series
    return {"generated_at": now.isoformat(),
            "source": "Blogger API v3 when available; otherwise public Total Pageviews widget (directional estimate)",
            "history_days": dates, "blogs": rows}


def one(h, props, platform, url, display_name, ref, prev_hist):
    row = {"site": url.split("://", 1)[-1].rstrip("/"), "url": url,
           "platform": platform, "display_name": display_name or url.split("://", 1)[-1].rstrip("/"),
           "status": "OK"}
    prop = prop_for(url, props)
    row["gsc_property"] = prop
    # Fetch indexed URL count independently: Search Analytics may return no rows
    # for a day even when Search Console has indexed URLs for the property.
    row["google_indexed"], row["google_indexed_status"] = indexed_sitemap_count(h, prop) if prop else (None, "GSC_INDEX_COUNT_UNAVAILABLE")
    row["google_indexed_checked_at"] = dt.datetime.now(KST).isoformat() if prop else None
    previous_indexed = prev_hist.get(row["site"], {}).get("google_indexed", prev_hist.get(row["site"], {}).get("google_pages"))
    row["google_indexed_delta"] = (row["google_indexed"] - previous_indexed) if row["google_indexed"] is not None and previous_indexed is not None else None
    day = ref.isoformat()
    before = (ref - dt.timedelta(days=1)).isoformat()
    content_meta = content_metadata(url, platform)
    row["content"] = content_meta.get("content_count")
    row["latest_publish_date"] = content_meta.get("latest_publish_date")
    metadata_sources = {
        "blogspot": "Blogger public Atom JSON feed",
        "tistory": "Tistory public RSS feed",
        "naver": "Naver public RSS feed",
    }
    if platform in metadata_sources:
        row["content_metadata_source"] = metadata_sources[platform]
    p = prev_hist.get(row["site"], {})
    if row["content"] is not None and p.get("content") is not None:
        row["content_delta"] = row["content"] - p["content"]
    else:
        row["content_delta"] = None
    if not prop:
        row.update(EMPTY)
        row["status"] = "NO_GSC_ACCESS"
        return row
    days = gsc(h, prop, {"startDate": (ref - dt.timedelta(days=10)).isoformat(), "endDate": day,
                         "dimensions": ["date"], "dataState": "all", "rowLimit": 20})
    if days is None:
        row.update(SEARCH_EMPTY)
        row["status"] = "QUERY_ERROR"
        return row
    if not days:
        # GSC returns no rows when the property/date has no reportable data.
        # Do not turn that absence into a fake numeric zero that sorts as a real result.
        row.update(SEARCH_EMPTY)
        row["status"] = "NO_DATA"
        return row
    d = {r["keys"][0]: r["clicks"] for r in days}
    # Search Analytics omits dates with no returned data. A missing date is
    # not proof of zero clicks; keep daily rank metric unavailable in that case.
    has_day = day in d
    row["clicks"] = int(d[day]) if has_day else None
    row["clicks_delta"] = int(d[day] - d.get(before, 0)) if has_day else None
    if not has_day:
        row["status"] = "NO_DATA"
    tot = gsc(h, prop, {"startDate": (ref - dt.timedelta(days=480)).isoformat(), "endDate": day,
                        "dataState": "all"})
    row["cumulative"] = int(sum(r["clicks"] for r in tot)) if tot is not None else None
    row["cumulative_delta"] = row["clicks"] if row["cumulative"] is not None and has_day else None
    # 노출수: 클릭이 너무 작아 순위 변별이 안 되므로 함께 수집한다 (같은 GSC 응답의 impressions 필드).
    im = {r["keys"][0]: r.get("impressions", 0) for r in days}
    row["impressions"] = int(im[day]) if has_day else None
    row["impressions_delta"] = int(im[day] - im.get(before, 0)) if has_day else None
    row["cumulative_impressions"] = int(sum(r.get("impressions", 0) for r in tot)) if tot is not None else None
    return row


def main():
    now = dt.datetime.now(KST)
    ref = now.date() - dt.timedelta(days=3)  # GSC 2–3 day lag: use a settled reporting day
    h = {"Authorization": "Bearer " + token(), "Content-Type": "application/json"}
    ents = requests.get("https://www.googleapis.com/webmasters/v3/sites", headers=h, timeout=30).json().get("siteEntry", [])
    props = {e["siteUrl"] for e in ents if e.get("permissionLevel") != "siteUnverifiedUser"}
    blogger_portfolio = json.loads((ROOT / "config" / "blogger_portfolio.json").read_text(encoding="utf-8"))
    tistory_portfolio = json.loads((ROOT / "config" / "tistory_portfolio.json").read_text(encoding="utf-8"))
    rooms = json.loads((ROOT / "config" / "automation_rooms.json").read_text(encoding="utf-8"))
    hub = json.loads((ROOT / "config" / "automation_hub_sites.json").read_text(encoding="utf-8"))

    # Exact active CONTROL scope: WordPress 23 + Blogspot 31.
    # These lists are derived from the canonical registries and the same two
    # Blogspot exclusions used by the visible CONTROL table.
    wp23_sites = {s.rstrip("/") for s in WP23}
    blogspot31_sites = {s.rstrip("/") for s in BLOGSPOT31}
    targets = [("wordpress", s.rstrip("/"),
                "Koreanews365.com" if "koreanews365.com" in s.lower() else s.split("://", 1)[-1].rstrip("/"))
               for s in WP23]
    targets += [("blogspot", item["blogspot"].rstrip("/"), item["blogspot"].rstrip("/").split("://", 1)[-1])
                for item in blogger_portfolio["channels"]
                if item.get("blogspot") and item["blogspot"].rstrip("/") in blogspot31_sites]
    targets += [("tistory", item["url"].rstrip("/"), item.get("current_label", item.get("title", item["url"])))
                for item in tistory_portfolio["sites"] if item.get("launch_enabled")]
    targets += [("naver", "https://blog.naver.com/" + str(room.get("destination_id", "")).strip(),
                 room.get("name", room.get("destination_id", "")))
                for room in rooms.get("rooms", [])
                if room.get("platform") == "naver" and room.get("enabled") and room.get("destination_id")]
    targets += [("newsroom", item["url"].rstrip("/"), item.get("name", item.get("url", ""))) for item in hub.get("sites", [])
                if item.get("platform") == "wordpress" and item.get("url", "").rstrip("/") not in wp23_sites
                and "ksa-korea.org" not in item.get("url", "").lower()
                and "theseouljournal.com" not in item.get("url", "").lower()]
    # Retired destinations: exclude from dashboard inventory without deleting any site content.
    # Exclude retired WordPress newsroom domains; only the 31 visible active Blogger destinations are included.
    targets = [t for t in targets if "ksa-korea.org" not in t[1].lower()
               and "theseouljournal.com" not in t[1].lower()]
    # Only one newsroom is active in the control-room inventory.
    newsroom_targets = [t for t in targets if t[0] == "newsroom"]
    if newsroom_targets:
        chosen = next((t for t in newsroom_targets if "koreanews365.com" in t[1].lower()), newsroom_targets[0])
        targets = [t for t in targets if t[0] != "newsroom"]
        targets.append((chosen[0], chosen[1], "Koreanews365.com"))
    targets = list(dict.fromkeys(targets))
    hist = json.loads(HIST.read_text(encoding="utf-8")) if HIST.exists() else {}
    prev_dates = sorted(k for k in hist if k < ref.isoformat())
    prev = hist[prev_dates[-1]] if prev_dates else {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        rows = list(ex.map(lambda t: one(h, props, t[0], t[1], t[2], ref, prev), targets))
    # Overlay only manually verified Page Indexing report values exported/read
    # from the GSC UI. Never infer these totals from the deprecated Sitemaps API.
    try:
        ui_snapshot = json.loads((ROOT / "data" / "gsc_page_indexing_ui_snapshot.json").read_text(encoding="utf-8"))
        ui_sites = ui_snapshot.get("sites", {})
        for row in rows:
            evidence = ui_sites.get(str(row.get("site", "")).lower())
            if not evidence or evidence.get("indexed") is None:
                continue
            row["google_indexed"] = int(evidence["indexed"])
            row["google_not_indexed"] = int(evidence["not_indexed"]) if evidence.get("not_indexed") is not None else None
            row["google_indexed_delta"] = None
            row["google_indexed_status"] = "GSC_UI_VERIFIED"
            row["google_indexed_checked_at"] = evidence.get("checked_at") or ui_snapshot.get("collected_at")
            row["google_indexed_report_updated_at"] = evidence.get("report_updated_at")
            row["google_indexed_source"] = "Google Search Console Page Indexing UI"
    except (OSError, ValueError, TypeError):
        pass
    # Attach independently verified cumulative WP visitor totals from the
    # authenticated site-stats collector. Blogger cumulative pageviews remain
    # sourced from the Blogger Total Pageviews widget/API, not conflated here.
    try:
        metrics = json.loads((ROOT / "data" / "core_metrics_latest.json").read_text(encoding="utf-8"))
        apply_core_index(rows, metrics.get("records", []))
        visitor_by_url = {str(x.get("url", "")).rstrip("/").lower(): x for x in metrics.get("records", [])}
        for row in rows:
            metric = visitor_by_url.get(str(row.get("url", "")).rstrip("/").lower(), {})
            if metric.get("total_visitors") is not None:
                row["total_visitors"] = metric.get("total_visitors")
                row["total_visitors_delta"] = metric.get("total_delta")
                row["visitor_total_checked_at"] = metric.get("visitor_checked_at") or metrics.get("generated_at")
    except (OSError, ValueError, TypeError):
        apply_core_index(rows, [])
    rows.sort(key=lambda r: (r["clicks"] is None, -(r["clicks"] or 0), -(r["impressions"] or 0), r["site"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    # Blogspot pageviews are owned by blogger_total_pageviews.py (Playwright).
    # Do not scrape them a second time here: the requests-only parser can mistake
    # chart labels for the counter and overwrite the validated widget feed.
    try:
        prior_dashboard = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    except (OSError, ValueError, TypeError):
        # Ignore a partial/concatenated prior snapshot and rebuild today's dashboard.
        prior_dashboard = {}
    blogger_pageviews = prior_dashboard.get("blogger_pageviews", {
        "generated_at": None,
        "source": "Awaiting rendered Blogger Stats widget collector",
        "blogs": []
    })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "generated_at": now.isoformat(), "reference_date": ref.isoformat(),
        "blogspot_content_metadata_checked_at": now.isoformat(),
        "blogger_pageviews": blogger_pageviews,
        "basis": "매일 07:00 KST 갱신 · GSC 검색 클릭·노출 기준일은 3일 전(GSC 지연 반영) · 클릭수는 사이트 방문자 수가 아님 · google_indexed는 GSC 페이지 색인 보고서 총수(수동 UI 스냅샷, checked_at 확인) · google_indexed_posts는 매일 URL Inspection으로 검사한 발행글 색인 수이며 카테고리·태그 포함 전체 페이지 수와 다름.",
        "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    hist[ref.isoformat()] = {r["site"]: {"content": r["content"], "google_indexed": r.get("google_indexed"),
        "google_indexed_posts": r.get("google_indexed_posts")} for r in rows}
    for k in sorted(hist)[:-60]:
        del hist[k]
    HIST.write_text(json.dumps(hist, ensure_ascii=False), encoding="utf-8")
    print("rows", len(rows), "ok", sum(r["status"] == "OK" for r in rows), "gsc_access", sum(bool(r.get("gsc_property")) for r in rows), "platforms", {p: sum(r["platform"] == p for r in rows) for p in sorted({r["platform"] for r in rows})}, "ref", ref)


if __name__ == "__main__":
    main()
