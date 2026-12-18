#!/usr/bin/env python3
"""Read-only Search Console probe (2026-12-18).

1. Search Analytics: pages that got at least one Google impression in the last
   28 days, per property (a lower bound of indexed pages; GSC data lags ~2 days).
2. URL Inspection on k-health365.com's newest posts in three spellings of the same
   URL (WordPress lowercase %-encoding, uppercase %-encoding, plain Korean) to see
   whether the daily metrics job's "URL is unknown to Google" is real or caused by
   how the URL is written.
Nothing is written to Search Console.
"""
import json, os, sys, time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import unquote, quote, urlparse
import requests

OUT = Path("artifacts/gsc-index-probe"); OUT.mkdir(parents=True, exist_ok=True)
tok = requests.post("https://oauth2.googleapis.com/token", data={
    "client_id": os.environ["GOOGLE_METRICS_CLIENT_ID"],
    "client_secret": os.environ["GOOGLE_METRICS_CLIENT_SECRET"],
    "refresh_token": os.environ["GOOGLE_METRICS_REFRESH_TOKEN"],
    "grant_type": "refresh_token"}, timeout=30)
tok.raise_for_status()
H = {"Authorization": "Bearer " + tok.json()["access_token"]}
props = sorted(p["siteUrl"] for p in requests.get(
    "https://www.googleapis.com/webmasters/v3/sites", headers=H, timeout=30).json().get("siteEntry", []))
end = date.today() - timedelta(days=2); start = end - timedelta(days=27)
result = {"window": [str(start), str(end)], "search_analytics": {}, "inspection": []}

for prop in props:
    pages, row0 = set(), 0
    while True:
        r = requests.post(f"https://www.googleapis.com/webmasters/v3/sites/{quote(prop, safe='')}/searchAnalytics/query",
                          headers=H, json={"startDate": str(start), "endDate": str(end), "dimensions": ["page"],
                                           "rowLimit": 25000, "startRow": row0, "dataState": "all"}, timeout=60)
        if r.status_code != 200:
            pages = None; break
        rows = r.json().get("rows", [])
        pages.update(x["keys"][0] for x in rows)
        if len(rows) < 25000:
            break
        row0 += 25000
    clicks = None
    if pages is not None:
        t = requests.post(f"https://www.googleapis.com/webmasters/v3/sites/{quote(prop, safe='')}/searchAnalytics/query",
                          headers=H, json={"startDate": str(start), "endDate": str(end), "dataState": "all"}, timeout=60)
        if t.status_code == 200 and t.json().get("rows"):
            clicks = {k: t.json()["rows"][0].get(k) for k in ("clicks", "impressions")}
    result["search_analytics"][prop] = {"pages_with_impressions": None if pages is None else len(pages), "totals": clicks}
    print("SA", prop, result["search_analytics"][prop], flush=True)

site = "https://k-health365.com"
posts = requests.get(site + "/wp-json/wp/v2/posts", params={"per_page": 15, "_fields": "id,link,date"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=60).json()
kprops = [p for p in ("sc-domain:k-health365.com", "https://k-health365.com/") if p in props]
for post in posts:
    link = post["link"]
    plain = unquote(link)
    upper = "https://k-health365.com" + quote(urlparse(plain).path, safe="/")
    for prop in kprops:
        for label, u in (("wp_lower", link), ("upper", upper), ("plain", plain)):
            r = requests.post("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
                              headers=H, json={"inspectionUrl": u, "siteUrl": prop}, timeout=40)
            st = r.json().get("inspectionResult", {}).get("indexStatusResult", {}) if r.status_code == 200 else {}
            row = {"id": post["id"], "date": post["date"][:10], "prop": prop, "form": label, "http": r.status_code,
                   "verdict": st.get("verdict"), "coverage": st.get("coverageState"),
                   "last_crawl": st.get("lastCrawlTime"), "google_canonical": st.get("googleCanonical")}
            result["inspection"].append(row)
            print("INSPECT", json.dumps(row, ensure_ascii=False), flush=True)
            time.sleep(0.3)
(OUT / "probe.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
