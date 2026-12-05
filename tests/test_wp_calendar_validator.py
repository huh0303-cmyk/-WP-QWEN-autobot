import importlib.util
import json
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("validate_wp_calendar", ROOT / "scripts" / "wordpress" / "validate_wp_calendar.py")
v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v)


def make_rows(site_id="wp_ktrip365", year=2027, days=None, category="Korea Travel"):
    start = date(year, 1, 1)
    n = days if days is not None else (366 if year % 4 == 0 else 365)
    rows = []
    for i in range(n):
        rows.append({
            "date": (start + timedelta(i)).isoformat(), "slot_time_kst": "09:17", "site_id": site_id,
            "category": category, "primary_keyword": f"seoul subway route number {i}", "search_intent": "how_to",
            "angle": "first-time visitor from Incheon", "season_hook": "", "ymyl": "FALSE",
            "official_sources": "", "internal_links": "", "keyword_score": "75",
            "score_evidence": "gsc+trends", "status": "PLANNED", "post_url": "", "notes": "",
        })
    return rows


class WpCalendarValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = v.load_profiles()

    def test_profiles_cover_22_active_blogs_matching_registry(self):
        registry = json.loads((ROOT / "config" / "automation_hub_sites.json").read_text(encoding="utf-8"))["sites"]
        active = {s["url"] for s in registry if s.get("platform") == "wordpress"
                  and s.get("content_type") == "blog" and s.get("status", "active") != "retired"}
        self.assertEqual(22, len(self.profiles))
        self.assertEqual(active, {p["url"] for p in self.profiles.values()})
        for p in self.profiles.values():
            self.assertTrue(1 <= len(p["categories"]["allowed"]) <= 2, p["site_id"])
            self.assertTrue((ROOT / p["keyword_file"]).exists(), p["keyword_file"])

    def test_role_policy_length_is_owner_value(self):
        policy = json.loads((ROOT / "config" / "wordpress" / "wp_role_policy.json").read_text(encoding="utf-8"))
        length = policy["roles"]["writer"]["length"]
        self.assertEqual((2300, 4000), (length["min_chars"], length["max_chars"]))
        self.assertEqual(70, policy["roles"]["quality_seo_and_placement"]["seo_score_min"])
        self.assertEqual(1, policy["roles"]["image"]["images_per_post"])

    def test_valid_full_year_passes(self):
        self.assertEqual([], v.validate_rows(make_rows(), self.profiles))

    def test_leap_year_needs_366_days(self):
        errs = v.validate_rows(make_rows(year=2028, days=365), self.profiles)
        self.assertTrue(any("expected 366" in e for e in errs), errs)

    def test_missing_day_and_partial_flag(self):
        rows = make_rows()
        del rows[10]
        self.assertTrue(any("missing dates" in e or "expected 365" in e for e in v.validate_rows(rows, self.profiles)))
        self.assertEqual([], v.validate_rows(make_rows(days=30), self.profiles, allow_partial=True))

    def test_year_template_category_and_round_time_fail(self):
        rows = make_rows(days=3)
        rows[0]["primary_keyword"] = "Korea digital ID application 2026"
        rows[1]["category"] = "Public Services"
        rows[2]["slot_time_kst"] = "10:00"
        rows[2]["angle"] = "the ultimate guide"
        errs = v.validate_rows(rows, self.profiles, allow_partial=True)
        joined = "\n".join(errs)
        self.assertIn("year in primary_keyword", joined)
        self.assertIn("not in allowed", joined)
        self.assertIn(":00/:30", joined)
        self.assertIn("banned template phrase", joined)

    def test_ymyl_needs_two_official_links_and_score_floor(self):
        rows = make_rows(site_id="wp_kvisa365", category="Korea Visa", days=2)
        rows[0]["ymyl"] = "TRUE"
        rows[0]["official_sources"] = "https://www.hikorea.go.kr"
        rows[1]["keyword_score"] = "69"
        errs = "\n".join(v.validate_rows(rows, self.profiles, allow_partial=True))
        self.assertIn("2+ official source URLs", errs)
        self.assertIn("< 70", errs)
        rows[0]["official_sources"] = "https://www.hikorea.go.kr;https://www.immigration.go.kr"
        rows[1]["keyword_score"] = "70"
        self.assertEqual([], v.validate_rows(rows, self.profiles, allow_partial=True))

    def test_duplicate_keyword_and_unknown_or_retired_site(self):
        rows = make_rows(days=2)
        rows[1]["primary_keyword"] = rows[0]["primary_keyword"].upper()
        self.assertTrue(any("repeats" in e for e in v.validate_rows(rows, self.profiles, allow_partial=True)))
        retired = make_rows(site_id="wp_ksa", days=1)
        self.assertTrue(any("unknown site_id" in e for e in v.validate_rows(retired, self.profiles, allow_partial=True)))

    def test_category_share_cap_for_two_category_sites(self):
        rows = make_rows(site_id="wp_kfinance365", category="Banking in Korea", days=31)
        errs = v.validate_rows(rows, self.profiles, allow_partial=True)
        self.assertTrue(any("> 60%" in e for e in errs), errs)
        for i, r in enumerate(rows):
            r["category"] = "Korea Personal Finance" if i % 2 else "Banking in Korea"
        self.assertEqual([], v.validate_rows(rows, self.profiles, allow_partial=True))

    def test_cross_site_same_keyword_within_30_days(self):
        a = make_rows(days=1)
        b = make_rows(site_id="wp_korea365", category="Korea Life Guide", days=1)
        self.assertEqual(1, len(v.cross_site_errors({"wp_ktrip365": a, "wp_korea365": b})))

    def test_published_needs_url_on_same_host(self):
        rows = make_rows(days=1)
        rows[0]["status"] = "PUBLISHED"
        rows[0]["post_url"] = "https://korea365.org/x/"
        self.assertTrue(any("post_url" in e for e in v.validate_rows(rows, self.profiles, allow_partial=True)))
        rows[0]["post_url"] = "https://k-trip365.com/x/"
        self.assertEqual([], v.validate_rows(rows, self.profiles, allow_partial=True))


if __name__ == "__main__":
    unittest.main()
