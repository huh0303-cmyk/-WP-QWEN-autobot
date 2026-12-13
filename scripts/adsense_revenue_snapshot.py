from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "adsense_revenue_by_domain.json"
DAILY_OUT = ROOT / "data" / "adsense_daily.json"
DAILY_DAYS = 70
KST = timezone(timedelta(hours=9))


def parse_domain_report(payload: dict) -> dict[str, float]:
    domains: dict[str, float] = {}
    for row in payload.get("rows") or []:
        cells = row.get("cells") or []
        if len(cells) < 2:
            continue
        domain = str(cells[0].get("value") or "").strip().lower().removeprefix("www.")
        try:
            amount = round(float(cells[1].get("value")), 2)
        except (TypeError, ValueError):
            continue
        if domain:
            domains[domain] = amount
    return domains


def parse_daily_report(payload: dict) -> dict[str, dict[str, float]]:
    """Rows of DATE x OWNED_SITE_DOMAIN_NAME x ESTIMATED_EARNINGS -> {date: {domain: amount}}."""
    days: dict[str, dict[str, float]] = {}
    for row in payload.get("rows") or []:
        cells = row.get("cells") or []
        if len(cells) < 3:
            continue
        day = str(cells[0].get("value") or "").strip()
        domain = str(cells[1].get("value") or "").strip().lower().removeprefix("www.") or "(unknown)"
        try:
            amount = round(float(cells[2].get("value")), 2)
        except (TypeError, ValueError):
            continue
        if len(day) == 10:
            days.setdefault(day, {})
            days[day][domain] = round(days[day].get(domain, 0.0) + amount, 2)
    return dict(sorted(days.items()))


def fetch_daily(account: str, headers: dict) -> dict:
    """Read-only: daily estimated earnings for the last DAILY_DAYS days (same OAuth, no new scope)."""
    today = datetime.now(KST).date()
    start = today - timedelta(days=DAILY_DAYS)
    response = requests.get(
        f"https://adsense.googleapis.com/v2/{account}/reports:generate",
        headers=headers,
        params=[
            ("dimensions", "DATE"),
            ("dimensions", "OWNED_SITE_DOMAIN_NAME"),
            ("metrics", "ESTIMATED_EARNINGS"),
            ("dateRange", "CUSTOM"),
            ("startDate.year", start.year), ("startDate.month", start.month), ("startDate.day", start.day),
            ("endDate.year", today.year), ("endDate.month", today.month), ("endDate.day", today.day),
            ("currencyCode", "USD"),
            ("reportingTimeZone", "GOOGLE_TIME_ZONE"),
        ],
        timeout=60,
    )
    response.raise_for_status()
    return {
        "checked_at_kst": datetime.now(KST).isoformat(),
        "currency": "USD",
        "start_date": start.isoformat(),
        "end_date": today.isoformat(),
        "note": "Days with no row had no recorded earnings. Today's value is still moving.",
        "days": parse_daily_report(response.json()),
    }


def main() -> None:
    required = (
        "GOOGLE_METRICS_CLIENT_ID",
        "GOOGLE_METRICS_CLIENT_SECRET",
        "GOOGLE_METRICS_REFRESH_TOKEN",
    )
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise SystemExit("Missing Google metrics credentials: " + ", ".join(missing))

    token_response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": os.environ["GOOGLE_METRICS_CLIENT_ID"],
            "client_secret": os.environ["GOOGLE_METRICS_CLIENT_SECRET"],
            "refresh_token": os.environ["GOOGLE_METRICS_REFRESH_TOKEN"],
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    token_response.raise_for_status()
    headers = {"Authorization": f"Bearer {token_response.json()['access_token']}"}
    accounts_response = requests.get(
        "https://adsense.googleapis.com/v2/accounts", headers=headers, timeout=30
    )
    accounts_response.raise_for_status()
    accounts = accounts_response.json().get("accounts") or []
    if not accounts:
        raise SystemExit("No AdSense account is available to this credential")

    account = accounts[0]["name"]
    report_response = requests.get(
        f"https://adsense.googleapis.com/v2/{account}/reports:generate",
        headers=headers,
        params=[
            ("dimensions", "OWNED_SITE_DOMAIN_NAME"),
            ("metrics", "ESTIMATED_EARNINGS"),
            ("dateRange", "YEAR_TO_DATE"),
            ("currencyCode", "USD"),
            ("reportingTimeZone", "GOOGLE_TIME_ZONE"),
        ],
        timeout=60,
    )
    report_response.raise_for_status()
    domains = parse_domain_report(report_response.json())
    payload = {
        "checked_at_kst": datetime.now(KST).isoformat(),
        "date_range": "YEAR_TO_DATE",
        "currency": "USD",
        "domains": domains,
    }
    # 2026-12-12: also record each site's AdSense review state (read-only), so the
    # approval work can see READY / GETTING_READY / NEEDS_ATTENTION per domain.
    try:
        sites, page_token = [], None
        while True:
            params = {"pageSize": 200, **({"pageToken": page_token} if page_token else {})}
            sites_response = requests.get(
                f"https://adsense.googleapis.com/v2/{account}/sites",
                headers=headers, params=params, timeout=30,
            )
            sites_response.raise_for_status()
            body = sites_response.json()
            sites += [
                {"domain": str(x.get("domain") or "").lower(), "state": x.get("state"),
                 "auto_ads_enabled": x.get("autoAdsEnabled")}
                for x in body.get("sites") or []
            ]
            page_token = body.get("nextPageToken")
            if not page_token:
                break
        payload["sites"] = sorted(sites, key=lambda x: x["domain"])
        print(f"Saved AdSense review state for {len(sites)} sites")
    except requests.RequestException as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        payload["sites_error"] = f"{type(exc).__name__} http_status={status}"
        print("AdSense site state unavailable:", payload["sites_error"])
    # 2026-12-13: daily earnings for the control room revenue tab (read-only, same token).
    try:
        daily = fetch_daily(account, headers)
        DAILY_OUT.parent.mkdir(parents=True, exist_ok=True)
        DAILY_OUT.write_text(json.dumps(daily, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Saved daily AdSense earnings for {len(daily['days'])} days")
    except requests.RequestException as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        print("AdSense daily report unavailable:", type(exc).__name__, "http_status=", status)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved cumulative AdSense revenue for {len(domains)} domains")


if __name__ == "__main__":
    main()
