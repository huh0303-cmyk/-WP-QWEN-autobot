from datetime import datetime
from unittest import TestCase, main
from unittest.mock import patch
from automation_hub.khealth_home_shopping_review import plan

class Pilot(TestCase):
    def test_gates(self):
        now = datetime.fromisoformat("2026-12-24T09:00:00+09:00")
        slot = dict(channel="cj-onstyle", source_url="https://display.cjonstyle.com/p/tv/tvSchedule",
                    ingredient="시험 원료", product_title="시험 제품 30정",
                    checked_kst="2026-12-24T08:45:00+09:00", start_kst="2026-12-24T10:00:00+09:00",
                    evidence_url="https://ods.od.nih.gov/factsheets/list-all/")
        offer = {"title": slot["product_title"], "url": "https://link.coupang.com/a/example"}
        article = {"ingredient": slot["ingredient"], "url":"https://k-health365.com/example/"}
        with patch("automation_hub.khealth_home_shopping_review.load_candidates", return_value=[offer]) as catalog:
            row, = plan([slot, slot], [article], now)
            catalog.assert_called_once_with("khealth365")
        self.assertEqual(row["article_action"], "update_existing")
        self.assertEqual(row["status"], "review_only")
        self.assertTrue(row["disclosure_before_link"])
        self.assertIsNone(row["kpi"]["coupang_orders"])
        for changed in ({"checked_kst":"2026-12-23T23:59:00+09:00"},
                        {"start_kst":"2026-12-24T09:44:00+09:00"},
                        {"start_kst":"2026-12-24T10:00:00"}, {"source_url":"https://other.example/a"}):
            self.assertEqual(plan([dict(slot, **changed)], [article], now, [offer]), [])
        for bad in ([dict(offer, title="시험 제품 60정")], [], [offer, dict(offer,url="https://link.coupang.com/a/other")]):
            row, = plan([slot], [article], now, bad)
            self.assertEqual(row["status"], "blocked")
            self.assertIsNone(row["affiliate_url"])

if __name__ == "__main__":
    main()
