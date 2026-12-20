#!/usr/bin/env python3
"""Read-only: why are Blogspot posts not in Google's index? (2026-12-12)

For each of the 32 public Blogspot blogs:
  - which Search Console property covers it (or none)
  - submitted sitemaps, their errors and last download
  - URL Inspection of a sample of posts (newest + oldest): verdict, coverage state,
    robots/indexing allowed, Google-chosen canonical vs ours, last crawl.
Never changes anything. Errors and missing permission are reported as such, never as "not indexed".
Env: GSC_SERVICE_ACCOUNT_JSON, SAMPLE (posts per blog, default 12),
     HISTORY=1 -> append one line per run to data/blogger-index/history.jsonl (daily index count, 2026-12-20).
"""
from __future__ import annotations

import collections
import json
import os
import time
import urllib.parse
from pathlib import Path

import jwt
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "blogger-gsc-index-audit.json"
SAMPLE = int(os.environ.get("SAMPLE", "12") or 12)
HISTORY = ROOT / "data" / "blogger-index" / "history.jsonl"
INDEXED = "Submitted and indexed"


def token():
    key = json.loads(os.environ["GSC_SERVICE_ACCOUNT_JSON"])
    now = int(time.time())
    a = jwt.encode({"iss": key["client_email"], "scope": "https://www.googleapis.com/auth/webmasters.readonly",
                    "aud": "https://oauth2.googleapis.com/token", "iat": now, "exp": now + 3600},
                   key["private_key"], algorithm="RS256")
    r = requests.post("https://oauth2.googleapis.com/token",
                      data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": a}, timeout=20)
    r.raise_for_status()
    return r.json()["access_token"]


def blogs():
    rows = json.loads((ROOT / "docs/dashboard.json").read_text(encoding="utf-8")).get("rows", [])
    return [r["url"].rstrip("/") for r in rows if str(r.get("platform", "")).lower() == "blogspot"]


def feed_urls(base):
    out, start = [], 1
    while True:
        q = urllib.parse.urlencode({"alt": "json", "max-results": 150, "start-index": start})
        r = requests.get(f"{base}/feeds/posts/summary?{q}", headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
        r.raise_for_status()
        es = r.json().get("feed", {}).get("entry", []) or []
        for e in es:
            link = next((l["href"] for l in e.get("link", []) if l.get("rel") == "alternate"), "")
            if link:
                out.append((e.get("published", {}).get("$t", ""), link))
        if len(es) < 150:
            return sorted(out, reverse=True)
        start += 150


def main():
    h = {"Authorization": f"Bearer {token()}"}
    props = {x["siteUrl"] for x in requests.get("https://www.googleapis.com/webmasters/v3/sites", headers=h, timeout=30).json().get("siteEntry", [])}
    report = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sample_per_blog": SAMPLE, "blogs": {}}
    for base in blogs():
        host = urllib.parse.urlsplit(base).netloc
        root = ".".join(host.split(".")[-2:])
        prop = next((p for p in (base + "/", f"sc-domain:{host}", f"sc-domain:{root}") if p in props), None)
        row = {"property": prop}
        try:
            urls = feed_urls(base)
        except Exception as exc:  # noqa: BLE001
            row["feed_error"] = str(exc)[:160]
            urls = []
        row["live_posts"] = len(urls)
        if not prop:
            row["note"] = "no Search Console property visible to the service account"
            report["blogs"][host] = row
            print(host, "NO PROPERTY", flush=True)
            continue
        enc = urllib.parse.quote(prop, safe="")
        sm = requests.get(f"https://www.googleapis.com/webmasters/v3/sites/{enc}/sitemaps", headers=h, timeout=30)
        row["sitemaps"] = [{"path": s.get("path"), "lastDownloaded": s.get("lastDownloaded"), "errors": s.get("errors"),
                            "warnings": s.get("warnings"), "isPending": s.get("isPending"),
                            "contents": s.get("contents")} for s in (sm.json().get("sitemap", []) if sm.ok else [])]
        if not sm.ok:
            row["sitemaps_error"] = f"HTTP {sm.status_code}"
        pick = urls[: SAMPLE // 2] + urls[-(SAMPLE - SAMPLE // 2):] if len(urls) > SAMPLE else urls
        states, details = collections.Counter(), []
        for _, u in pick:
            r = requests.post("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect", headers=h,
                              json={"inspectionUrl": u, "siteUrl": prop}, timeout=40)
            if not r.ok:
                states[f"api_error_{r.status_code}"] += 1
                details.append({"url": u, "error": r.text[:200]})
                if r.status_code in (403, 429):
                    break
                continue
            ir = r.json().get("inspectionResult", {}).get("indexStatusResult", {})
            states[ir.get("coverageState", "unknown")] += 1
            details.append({"url": u, "verdict": ir.get("verdict"), "coverage": ir.get("coverageState"),
                            "robots": ir.get("robotsTxtState"), "indexing": ir.get("indexingState"),
                            "lastCrawl": ir.get("lastCrawlTime"), "googleCanonical": ir.get("googleCanonical"),
                            "userCanonical": ir.get("userCanonical"), "sitemaps": ir.get("sitemap"),
                            "referrers": (ir.get("referringUrls") or [])[:2]})
            time.sleep(0.4)
        row["sample_states"] = dict(states)
        row["sample"] = details
        report["blogs"][host] = row
        print(host, prop, dict(states), "sitemaps:", len(row["sitemaps"]), flush=True)
        for sm_row in row["sitemaps"]:
            print("   sitemap", sm_row.get("path"), "downloaded", (sm_row.get("lastDownloaded") or "never")[:10],
                  "errors", sm_row.get("errors"), "warnings", sm_row.get("warnings"), "pending", sm_row.get("isPending"),
                  [(c.get("type"), c.get("submitted"), c.get("indexed")) for c in (sm_row.get("contents") or [])], flush=True)
        ok = [d for d in details if "error" not in d]
        row["sample_facts"] = {
            "inspected": len(ok),
            "indexed": sum(1 for d in ok if d.get("coverage") == INDEXED),
            "ever_crawled": sum(1 for d in ok if d.get("lastCrawl")),
            "found_in_sitemap": sum(1 for d in ok if d.get("sitemaps")),
            "has_referring_page": sum(1 for d in ok if d.get("referrers")),
            "robots_blocked": sum(1 for d in ok if d.get("robots") not in (None, "ALLOWED")),
            "noindex": sum(1 for d in ok if d.get("indexing") not in (None, "INDEXING_ALLOWED", "INDEXING_STATE_UNSPECIFIED")),
            "canonical_differs": sum(1 for d in ok if d.get("googleCanonical") and d.get("userCanonical")
                                     and d["googleCanonical"] != d["userCanonical"]),
        }
        print("   facts", json.dumps(row["sample_facts"]), flush=True)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    total = collections.Counter()
    for v in report["blogs"].values():
        total.update(v.get("sample_states", {}))
    print("TOTAL", json.dumps(dict(total), ensure_ascii=False))
    if os.environ.get("HISTORY") == "1":
        line = {"date": report["generated_at"][:10], "sample_per_blog": SAMPLE,
                "blogs": {h: {"live_posts": v.get("live_posts"), **v.get("sample_facts", {})} for h, v in report["blogs"].items()}}
        line["inspected"] = sum(b.get("inspected", 0) for b in line["blogs"].values())
        line["indexed"] = sum(b.get("indexed", 0) for b in line["blogs"].values())
        HISTORY.parent.mkdir(parents=True, exist_ok=True)
        with HISTORY.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, ensure_ascii=False) + "\n")
        print("HISTORY", line["date"], "indexed", line["indexed"], "of", line["inspected"])


if __name__ == "__main__":
    main()
