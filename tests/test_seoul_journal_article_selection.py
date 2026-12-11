"""Exercise the actual main() flow without network, Gemini, TTS, rendering or uploads."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/seoul_journal_shorts_pipeline.py"


class ArticleSelectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(tmp.name)
        # Stub optional provider dependencies at import, even on CI without runner packages.
        dependencies = {
            "requests": {"RequestException": type("RequestException", (Exception,), {})},
            "trafilatura": {}, "bs4": {"BeautifulSoup": None},
            "PIL": {"Image": None, "ImageDraw": None, "ImageFont": None},
            "google": {}, "google.generativeai": {}, "google.oauth2": {},
            "google.oauth2.credentials": {"Credentials": None},
            "googleapiclient": {}, "googleapiclient.discovery": {"build": None},
            "googleapiclient.http": {"MediaFileUpload": None},
        }
        modules = {}
        for name, attrs in dependencies.items():
            modules[name] = types.ModuleType(name)
            vars(modules[name]).update(attrs)
            if "." in name:
                parent, child = name.rsplit(".", 1)
                setattr(modules[parent], child, modules[name])
        spec = importlib.util.spec_from_file_location("seoul_pipeline", SCRIPT)
        self.app = importlib.util.module_from_spec(spec)
        with patch.dict("sys.modules", modules):
            spec.loader.exec_module(self.app)
        self.app.upload_private = Mock(side_effect=AssertionError("test must never upload"))
        self.addCleanup(self.app.upload_private.assert_not_called)
        self.app.render = Mock(return_value=Path("fixture.mp4"))
        (self.app.OUT / "thumbnail-benchmark-receipt.json").write_text("{}")
        self.app.tts = Mock(return_value=Path("fixture.wav"))
        self.app.naver_article_candidates = Mock(return_value=[])
        self.app.google_article_candidates = Mock(return_value=[])
        self.app.extract = Mock()
        self.app.extract_generic = Mock()
        self.app.draft = Mock(return_value={
            "headline": "이재명 쟁점", "youtube_title": "이재명 쟁점",
            "narration": "이재명 관련 기사입니다.", "poll_question": "질문?",
            "poll_options": ["A", "B", "C"],
        })
        self.env = patch.dict(os.environ, {"VERIFY_ONLY": "true", "INPUT_ARTICLE_URL": "",
                                          "SEOUL_JOURNAL_CONTENT_SCOPE": "politics"})
        self.env.start()
        self.addCleanup(self.env.stop)

    @staticmethod
    def photo_fixture():
        return [Path(f"photo{i}.jpg") for i in range(5)]

    def test_skips_unnamed_and_insufficient_photos_before_tts_then_renders(self):
        urls = [f"https://n.news.naver.com/article/1/{i}" for i in range(1, 4)]
        self.app.naver_article_candidates.return_value = [(url, "", "Naver") for url in urls]
        self.app.extract.side_effect = [
            ("정치 현안과 오늘의 쟁점", "인물 이름 없음", "", ""),
            ("이재명 기사 하나", "이재명 관련 본문", "", ""),
            ("이재명 기사 둘", "이재명 관련 본문", "", ""),
        ]
        calls = Mock()
        calls.photos.side_effect = [self.app.VisualGateRejected("4/5"), self.photo_fixture()]
        calls.tts.return_value = Path("fixture.wav")
        calls.render.return_value = Path("fixture.mp4")
        self.app.fetch_article_photos, self.app.tts, self.app.render = calls.photos, calls.tts, calls.render
        self.app.main()
        self.assertEqual([c[0] for c in calls.mock_calls], ["photos", "photos", "tts", "render"])
        self.assertEqual(self.app.draft.call_count, 2)
        self.app.google_article_candidates.assert_not_called()
        meta = json.loads((self.app.OUT / "package.json").read_text())
        receipt = json.loads((self.app.OUT / "upload_receipt.json").read_text())
        self.assertEqual(meta["source_url"], urls[-1])
        self.assertEqual(receipt["privacy"], "not_uploaded")

    def test_exhaustion_never_runs_tts_render_or_upload(self):
        self.app.naver_article_candidates.return_value = [("https://n.news.naver.com/article/1/1", "", "Naver")]
        self.app.extract.return_value = ("이재명 관련 기사", "이재명", "", "")
        # Use the real visual gate: the model omitted the only source-grounded name.
        self.app.draft.return_value = {"headline": "제목", "youtube_title": "제목", "narration": "한동훈"}
        with self.assertRaises(self.app.NoEligibleArticle):
            self.app.main()
        self.app.google_article_candidates.assert_called_once()
        self.app.tts.assert_not_called()
        self.app.render.assert_not_called()

    def test_naver_exhausted_tries_google(self):
        self.app.naver_article_candidates.side_effect = RuntimeError("feed unavailable")
        self.app.google_article_candidates.return_value = [("https://press.example/politics/1", "", "Google")]
        self.app.extract_generic.return_value = ("이재명 관련 기사", "이재명", "", "")
        self.app.fetch_article_photos = Mock(return_value=self.photo_fixture())
        self.app.main()
        self.app.tts.assert_called_once()
        self.app.render.assert_called_once()

    def test_explicit_ineligible_article_never_replaced(self):
        os.environ["INPUT_ARTICLE_URL"] = "https://n.news.naver.com/article/1/1"
        self.app.extract.return_value = ("다른 국회 주요 기사", "다른 국회 주요 기사", "", "")
        with self.assertRaises(self.app.VisualGateRejected):
            self.app.main()
        self.app.google_article_candidates.assert_not_called()
        self.app.naver_article_candidates.assert_not_called()
        self.app.draft.assert_not_called()
        self.app.tts.assert_not_called()
        self.app.render.assert_not_called()

    def test_real_photo_gate_rejects_an_empty_licensed_photo_result(self):
        self.app.get_with_retries = Mock(return_value=Mock(json=lambda: {"query": {"pages": {}}}))
        with self.assertRaisesRegex(self.app.VisualGateRejected, "0/5"):
            self.app.fetch_article_photos(self.app.draft.return_value, ["이재명"])


if __name__ == "__main__":
    unittest.main()
