"""Regression tests confirming sis-korea.com is retired while sis-korea.blogspot.com stays active."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_retired_wordpress_helper_blocks_siskorea_com_but_allows_blogspot():
    from scripts import daily_dashboard, wp_health_audit

    assert daily_dashboard.is_retired_wordpress_url("https://sis-korea.com") is True
    assert daily_dashboard.is_retired_wordpress_url("https://www.sis-korea.com/") is True
    assert daily_dashboard.is_retired_wordpress_url("https://sis-korea.blogspot.com") is False
    assert daily_dashboard.is_retired_wordpress_url("https://koreanews365.com") is False

    assert wp_health_audit.is_retired_wp({"site": "sis-korea.com", "url": "https://sis-korea.com"}) is True
    assert wp_health_audit.is_retired_wp({"site": "k-health365.com", "url": "https://k-health365.com"}) is False


def test_dashboard_json_excludes_siskorea_com_and_preserves_blogspot():
    dashboard = json.loads((ROOT / "docs" / "dashboard.json").read_text(encoding="utf-8"))
    rows = dashboard.get("rows", [])
    sites = {r.get("site") for r in rows}
    urls = {str(r.get("url") or "").rstrip("/").lower() for r in rows}

    assert "sis-korea.com" not in sites
    assert "https://sis-korea.com" not in urls
    assert "sis-korea.blogspot.com" in sites
    assert "https://sis-korea.blogspot.com" in urls
    blogspot_row = next(r for r in rows if r.get("site") == "sis-korea.blogspot.com")
    assert blogspot_row["platform"] == "blogspot"


def test_gsc_unified_ranking_excludes_siskorea_com_and_preserves_blogspot():
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import gsc_unified_ranking

    wp_sites, blogspot_sites = gsc_unified_ranking.load_active_targets()
    assert len(wp_sites) == 23
    assert all("sis-korea.com" not in u.lower() for u in wp_sites)
    assert "https://sis-korea.blogspot.com" in blogspot_sites


def test_automation_configs_retire_wp_sis_and_keep_blogger_sis_active():
    hub = json.loads((ROOT / "config" / "automation_hub_sites.json").read_text(encoding="utf-8"))["sites"]
    wp_sis = next(s for s in hub if s.get("site_id") == "wp_sis")
    blogger_sis = next(s for s in hub if s.get("site_id") == "blogger_sis")
    assert wp_sis["enabled"] is False
    assert wp_sis["status"] == "retired"
    assert blogger_sis["enabled"] is True
    assert blogger_sis["url"] == "https://sis-korea.blogspot.com"

    rooms = json.loads((ROOT / "config" / "automation_rooms.json").read_text(encoding="utf-8"))["rooms"]
    wp_room = next(r for r in rooms if r.get("room_id") == "wp_sis")
    blogger_room = next(r for r in rooms if r.get("room_id") == "blogger_sis")
    assert wp_room["enabled"] is False
    assert wp_room["publish_policy"] == "paused"
    assert wp_room["status"] == "RETIRED"
    assert blogger_room["enabled"] is True


def test_adsense_and_affiliate_configs_exclude_siskorea_com_and_keep_blogspot():
    adsense = json.loads((ROOT / "config" / "adsense_site_status.json").read_text(encoding="utf-8"))
    assert "sis-korea.com" not in adsense.get("sites", {})

    affiliate = json.loads(
        (ROOT / "config" / "affiliate" / "portfolio-master-policy-2026-11-05.json").read_text(encoding="utf-8")
    )
    wp_domains = {item.get("domain") for item in affiliate.get("wordpress", [])}
    bs_domains = {item.get("domain") for item in affiliate.get("blogger", [])}
    assert "sis-korea.com" not in wp_domains
    assert "sis-korea.blogspot.com" in bs_domains


def test_blogger_portfolio_preserves_siskorea_blogspot():
    portfolio = json.loads((ROOT / "config" / "blogger_portfolio.json").read_text(encoding="utf-8"))["channels"]
    matches = [c for c in portfolio if c.get("blogspot") == "https://sis-korea.blogspot.com"]
    assert len(matches) == 1
    assert matches[0]["destination_id"] == "6436826795706658249"
    assert matches[0]["status"] == "EXISTING"


def test_active_wp_audit_and_dispatch_scripts_exclude_siskorea_com(monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "dummy-test-token")
    from scripts import a_group_sequential_dispatch, audit_adsense_sites, daily_site_traffic, publish_watchdog

    assert all("sis-korea.com" not in u for u in daily_site_traffic.WORDPRESS_SITES)
    assert "sis-korea.com" not in audit_adsense_sites.DOMAINS
    assert all("sis-korea.com" not in u for u in a_group_sequential_dispatch.A_GROUP_SITES)
    assert all("sis-korea.com" not in u for u, _ in publish_watchdog.SITES)
