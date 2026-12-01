import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from automation_hub.repetition_guard import title_self_issues, repetition_issues
from automation_hub.editorial_language_policy import title_cliches
import retitle_repeated as R


class TitleRepeatGuard(unittest.TestCase):
    def test_keyword_parenthetical_blocked(self):
        self.assertTrue(title_self_issues("Is a Temple Stay Experience in Korea Truly a Transformative Journey? (temple stay experience Korea)"))

    def test_repeated_word_blocked(self):
        self.assertTrue(title_self_issues("The Soulful Slurp: Korean Ramen vs Japanese Ramen"))
        self.assertTrue(title_self_issues("현대인 심장 두근거림 원인과 대처법: 부정맥 증상, 심장 건강 관리"))

    def test_how_to_and_guide_templates_blocked(self):
        for title in ("How to Find a Job in Korea", "How Do Korean Rental Deposits Work", "A Guide to Korean Tax Rules"):
            self.assertTrue(title_self_issues(title), title)
            self.assertTrue(title_cliches(title), title)
            self.assertFalse(R.valid(title, "Korea Tax Rules Explained", [], set()), title)

    def test_generic_south_korean_opening_blocked_network_wide(self):
        for title in ("South Korean Equity Market Dividend Rules", "  SOUTH   KOREAN Bond Market Outlook"):
            self.assertTrue(title_self_issues(title), title)
            self.assertTrue(title_cliches(title), title)
            self.assertTrue(repetition_issues(title, "<p>Specific article body.</p>", []), title)
        self.assertEqual(title_self_issues("Dividend Tax Rules for Overseas Investors"), [])
        # Country-first detection must not silence the independent word-repeat guard.
        issues = title_self_issues("Korean Ramen vs Japanese Ramen")
        self.assertFalse(any("country-first opening" in issue for issue in issues))
        self.assertTrue(any("word repeated" in issue for issue in issues))

    def test_generic_gerund_openings_blocked(self):
        for title in ("Understanding Korea Rental Deposits", "Navigating Health Insurance Options", "Managing Tax Obligations", "Preparing for University Applications"):
            self.assertTrue(title_self_issues(title), title)
            self.assertTrue(title_cliches(title), title)

    def test_subject_led_titles_not_blocked_for_gerund(self):
        for title in ("Korea Rental Deposits: What Tenants Pay", "Health Insurance Options for Foreign Residents", "Tax Deadlines for Freelancers"):
            self.assertFalse(any("generic gerund opening" in issue for issue in title_self_issues(title)), title)

    def test_stock_tail_blocked(self):
        self.assertTrue(title_self_issues("Korea ATM Fees: A Closer Look at What Really Matters"))

    def test_clean_titles_pass(self):
        for t in ("Seoul Transportation Card Guide", "Tax Breaks for Foreign Direct Investment", "무릎 연골 관리가 필요한 이유"):
            self.assertEqual(title_self_issues(t), [], t)

    def test_wired_into_title_cliches_and_repetition_issues(self):
        bad = "Temple Stay Experience Tips (temple stay experience Korea)"
        self.assertTrue(title_cliches(bad))
        self.assertTrue(any(i.startswith("TITLE_REPEAT") for i in repetition_issues(bad, "<p>x</p>", [])))

    def test_det_fix_and_flag(self):
        self.assertEqual(R.det_fix("Korea ATM Withdrawal Fee (Korea ATM withdrawal fee foreigner)"), "Korea ATM Withdrawal Fee")
        d = {"s": [{"id": 1, "title": "Living in Seoul: Cost of Living Shifts", "date": "1"},
                   {"id": 2, "title": "Seoul Subway Guide", "date": "2"}]}
        self.assertEqual(list(R.flag(d)), [("s", "1")])


    def test_wordpress_history_includes_scheduled_and_review_posts(self):
        from unittest import mock
        from automation_hub.repetition_guard import fetch_wp_history
        response = mock.Mock()
        response.raise_for_status = lambda: None
        response.json = lambda: [{"id": 1, "status": "future", "title": {"rendered": "Scheduled topic"}}]
        session = mock.Mock()
        session.get.return_value = response
        rows = fetch_wp_history(session, "https://example.test", ("u", "p"))
        self.assertEqual(rows[0]["status"], "future")
        params = session.get.call_args.kwargs["params"]
        self.assertIn("future", params["status"])
        self.assertIn("draft", params["status"])
        self.assertEqual(params["per_page"], 100)


if __name__ == "__main__":
    unittest.main()


class PhotoReuseGuard(unittest.TestCase):
    def test_pexels_skips_already_used_photo(self):
        import blogger_free_image as B
        from unittest import mock
        photos = {"photos": [{"id": 1, "width": 1200, "height": 800, "alt": "seoul subway train", "src": {"large": "https://images.pexels.com/photos/1/pexels-photo-1.jpeg"}},
                             {"id": 2, "width": 1200, "height": 800, "alt": "seoul subway station", "src": {"large": "https://images.pexels.com/photos/2/pexels-photo-2.jpeg"}}]}
        resp = mock.Mock(); resp.raise_for_status = lambda: None; resp.json = lambda: photos
        with mock.patch.object(B, "_key", return_value="k"), mock.patch.object(B.requests, "get", return_value=resp), mock.patch.object(B, "_is_image", return_value=True):
            self.assertEqual(B._pexels("seoul subway", frozenset({"1"}))["id"], "2")
            self.assertEqual(B._pexels("seoul subway")["id"], "1")

    def test_photo_id_parse(self):
        import blogger_free_image as B
        self.assertEqual(B.photo_id_from_url("https://images.pexels.com/photos/39488322/pexels-photo-39488322.jpeg?auto=compress"), "39488322")
