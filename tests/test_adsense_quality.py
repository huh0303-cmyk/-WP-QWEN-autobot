import json
import unittest

from automation_hub import adsense_quality as q

HTML = ('<p>body</p><h2>자주 묻는 질문 (FAQ)</h2>'
        '<div class="cta-box" style="x"><h3>Get in Touch</h3><p><a href="#">Contact Us</a></div>'
        '<div class="author-bio"><div><div>Desk</div></div><p>bio</p></div>'
        '<h2>Related Articles</h2>')


class AdsenseQualityTest(unittest.TestCase):
    def test_clean_content(self):
        self.assertEqual(q.clean_content(HTML),
                         '<p>body</p><h2>Frequently Asked Questions</h2><h2>Related Articles</h2>')

    def test_only_target_sites_are_filtered(self):
        payload = {"content": HTML, "tags": list(range(20))}
        url = "https://korea365.org/wp-json/wp/v2/posts"
        cleaned = q._clean_kwargs(url, {"json": payload})["json"]
        self.assertEqual(len(cleaned["tags"]), 5)
        self.assertNotIn("Get in Touch", cleaned["content"])
        as_data = q._clean_kwargs(url, {"data": json.dumps(payload)})["data"]
        self.assertEqual(len(json.loads(as_data)["tags"]), 5)
        other = q._clean_kwargs("https://k-health365.com/wp-json/wp/v2/posts", {"json": payload})
        self.assertIs(other["json"], payload)

    def test_brief_only_for_target_sites(self):
        sites = [{"url": "https://korea365.org"}, {"url": "https://k-health365.com"}]
        personas = {s["url"]: {"tone": "t"} for s in sites}
        q.apply_brief(sites, personas)
        self.assertIn("EDITORIAL RULES", personas["https://korea365.org"]["tone"])
        self.assertEqual(personas["https://k-health365.com"]["tone"], "t")


if __name__ == "__main__":
    unittest.main()
