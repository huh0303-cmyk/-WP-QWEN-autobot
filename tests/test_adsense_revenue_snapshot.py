from scripts.adsense_revenue_snapshot import parse_domain_report


def test_parse_domain_report_keeps_only_real_cumulative_amounts():
    payload = {
        "rows": [
            {"cells": [{"value": "www.example.com"}, {"value": "20.04"}]},
            {"cells": [{"value": "small.example"}, {"value": "1.3"}]},
            {"cells": [{"value": "bad.example"}, {"value": "not-a-number"}]},
        ]
    }

    assert parse_domain_report(payload) == {"example.com": 20.04, "small.example": 1.3}


def test_parse_traffic_report_reads_page_views_and_ad_requests():
    from scripts.adsense_revenue_snapshot import parse_traffic_report
    payload = {"rows": [{"cells": [{"value": "2026-12-12"}, {"value": "k-health365.com"},
                                   {"value": "120"}, {"value": "300"}, {"value": "150"}, {"value": "1"}]}]}
    assert parse_traffic_report(payload) == {"2026-12-12": {"k-health365.com": {
        "page_views": 120, "ad_requests": 300, "impressions": 150, "clicks": 1}}}
