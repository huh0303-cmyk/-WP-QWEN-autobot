"""Read-only AdSense Sites status snapshot (AdSense Management API v2 accounts.sites.list).

Why: Blogspot/Tistory approval work needs the real per-site state (READY, GETTING_READY,
REQUIRES_REVIEW, NEEDS_ATTENTION). The only record so far was a manual 2026-09-29 table
(config/adsense_site_status.json) that lists no blogspot.com or tistory.com site at all.
This script never changes anything in AdSense; it only lists sites.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "adsense_sites_status.json"
KST = timezone(timedelta(hours=9))
LABELS = {
    "READY": "준비됨",
    "GETTING_READY": "준비 중",
    "REQUIRES_REVIEW": "검토 필요",
    "NEEDS_ATTENTION": "주의 필요",
}


def platform_of(domain: str) -> str:
    d = domain.lower()
    if d.endswith(".blogspot.com"):
        return "blogspot"
    if d.endswith(".tistory.com"):
        return "tistory"
    return "domain"


def parse_sites(payload: dict) -> dict[str, dict]:
    sites: dict[str, dict] = {}
    for row in payload.get("sites") or []:
        domain = str(row.get("domain") or "").strip().lower()
        if not domain:
            continue
        state = str(row.get("state") or "STATE_UNSPECIFIED")
        sites[domain] = {
            "state": state,
            "label": LABELS.get(state, "미확인"),
            "platform": platform_of(domain),
            "auto_ads": bool(row.get("autoAdsEnabled")),
        }
    return sites


def summarize(sites: dict[str, dict]) -> dict:
    summary: dict[str, dict[str, int]] = {}
    for row in sites.values():
        bucket = summary.setdefault(row["platform"], {})
        bucket[row["state"]] = bucket.get(row["state"], 0) + 1
    return summary


def main() -> None:
    required = ("GOOGLE_METRICS_CLIENT_ID", "GOOGLE_METRICS_CLIENT_SECRET", "GOOGLE_METRICS_REFRESH_TOKEN")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise SystemExit("Missing Google metrics credentials: " + ", ".join(missing))
    token = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": os.environ["GOOGLE_METRICS_CLIENT_ID"],
            "client_secret": os.environ["GOOGLE_METRICS_CLIENT_SECRET"],
            "refresh_token": os.environ["GOOGLE_METRICS_REFRESH_TOKEN"],
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    token.raise_for_status()
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    accounts = requests.get("https://adsense.googleapis.com/v2/accounts", headers=headers, timeout=30)
    accounts.raise_for_status()
    rows = accounts.json().get("accounts") or []
    if not rows:
        raise SystemExit("No AdSense account is available to this credential")
    account = rows[0]["name"]
    sites: dict[str, dict] = {}
    page_token = ""
    while True:
        params = {"pageSize": 500}
        if page_token:
            params["pageToken"] = page_token
        resp = requests.get(f"https://adsense.googleapis.com/v2/{account}/sites", headers=headers, params=params, timeout=60)
        resp.raise_for_status()
        body = resp.json()
        sites.update(parse_sites(body))
        page_token = body.get("nextPageToken") or ""
        if not page_token:
            break
    payload = {
        "checked_at_kst": datetime.now(KST).isoformat(),
        "source": "AdSense Management API v2 accounts.sites.list (read-only)",
        "summary_by_platform": summarize(sites),
        "sites": dict(sorted(sites.items())),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved AdSense site states for {len(sites)} sites: {payload['summary_by_platform']}")


if __name__ == "__main__":
    main()
