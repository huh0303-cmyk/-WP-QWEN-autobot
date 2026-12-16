import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from factory import links, modes, reference, render
from factory.common import FactoryError


class ModeIntegrationTests(unittest.TestCase):
    def test_nine_modes_and_legacy_travel_aliases(self):
        self.assertEqual(len(modes.all_profiles()), 9)
        self.assertEqual(modes.profile("travel"), modes.profile("travel_hotel"))
        self.assertEqual(modes.profile("hotel"), modes.profile("travel_hotel"))

    def test_nonshopping_pack_does_not_advertise_coupang(self):
        project = {"title": {"line1": "동물", "line2": "관찰"}, "category": "animals",
                   "products_shown": [], "upload_summary": "관찰 자료", "hashtags": []}
        pack = links.upload_pack(project)
        self.assertNotIn("쿠팡", pack["description"])
        self.assertFalse(pack["links"])

    def test_unlicensed_reaction_is_blocked(self):
        script = {"category": "reaction", "scenes": [{"text": "test"}]}
        with self.assertRaises(FactoryError):
            modes.check_rights(script)

    def test_reference_transfers_only_style_metrics(self):
        script = {"category": "beauty", "scenes": [{"text": "test"}]}
        report = {"reference_url": "https://example.com/ref", "measurements": {
            "palette_approx": ["#202020", "#C06080"], "average_scene_seconds": 2.4,
            "hook_first_cut_seconds": 1.2}}
        modes.apply_reference(script, report)
        self.assertEqual(script["scenes"][0]["hold"], 2.4)
        self.assertEqual(script["look"]["highlight"], "C06080")
        self.assertNotIn("clip", script["scenes"][0])

    def test_numeric_caption_stays_numeric(self):
        project = {"category": "health", "badge": "건강", "title": {"line1": "표시", "line2": "확인"},
                   "products_shown": [], "disclosure_short": ""}
        timeline = [{"scene": {"text": "100ml 확인", "emphasis": ["100ml"], "role": "hook"},
                     "start": 0.0, "end": 2.0, "voice_len": 1.8}]
        ass = render.build_ass(project, timeline, "Noto Sans KR", "Noto Sans KR")
        self.assertIn("100ml", ass)
        self.assertNotIn("쿠팡", ass)

    def test_compare_reports_requires_measured_video(self):
        with self.assertRaises(FactoryError):
            reference.compare({"measurements": None}, {"measurements": None})


if __name__ == "__main__":
    unittest.main()
