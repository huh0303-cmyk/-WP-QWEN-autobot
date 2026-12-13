from datetime import date

from scripts import revenue_dashboard as rd
from scripts.adsense_revenue_snapshot import parse_daily_report


def test_parse_daily_report_groups_by_day_and_domain():
    payload = {"rows": [
        {"cells": [{"value": "2026-12-10"}, {"value": "www.k-health365.com"}, {"value": "0.12"}]},
        {"cells": [{"value": "2026-12-11"}, {"value": "k-health365.com"}, {"value": "bad"}]},
    ]}
    assert parse_daily_report(payload) == {"2026-12-10": {"k-health365.com": 0.12}}


def test_window_sum_returns_none_when_no_data_instead_of_zero():
    assert rd.window_sum({}, date(2026, 12, 9), 7) is None
    assert rd.window_sum({"2026-12-09": 0.5}, date(2026, 12, 9), 7) == 0.5


def test_trend_and_stale():
    assert rd.trend(2.0, 1.0) == "up"
    assert rd.trend(0.5, 1.0) == "down"
    assert rd.trend(1.02, 1.0) == "flat"
    assert rd.trend(None, 1.0) is None
    assert rd.stale(date(2026, 12, 9), date(2026, 12, 13)) is True
    assert rd.stale(date(2026, 12, 12), date(2026, 12, 13)) is False


def test_build_groups_every_item_once():
    payload = rd.build(date(2026, 12, 13))
    keys = [r["key"] for g in ("S", "A", "B") for r in payload[g]]
    assert len(keys) == len(set(keys))
    assert payload["counts"] == {g: len(payload[g]) for g in ("S", "A", "B")}
    assert len(payload["focus_today"]) <= 3


def test_focus_flags_site_with_visitors_but_almost_no_adsense():
    s = [{"platform": "WordPress", "name": "k-health365.com", "last7": 0.01, "visitors": {"avg7": 900, "yesterday": 913}}]
    actions = rd.focus_actions(s, [])
    assert actions and "애드센스" in actions[0] and "6,300" in actions[0]


def test_focus_points_to_real_traffic_when_adsense_sees_few_page_views():
    s = [{"platform": "WordPress", "name": "k-health365.com", "last7": 0.01,
          "visitors": {"avg7": 900}, "adsense_traffic": {"week_page_views": 162}}]
    assert "실제 페이지뷰" in rd.focus_actions(s, [])[0]
