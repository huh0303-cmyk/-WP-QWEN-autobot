import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

os.environ["SJ_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as webapp  # noqa: E402
import core  # noqa: E402
import sources  # noqa: E402
import youtube_upload  # noqa: E402

URL = "https://www.youtube.com/watch?v=GMVJ-obsk80"
H = {"X-SJ": "1"}
BASE = "http://127.0.0.1:8765"


def words(*items):
    return [{"w": w, "s": s, "e": e} for w, s, e in items]


class Tests(unittest.TestCase):
    def test_time_and_url(self):
        self.assertEqual(core.parse_time("4:12:45.5"), 15165.5)
        self.assertEqual(core.fmt_time(15165.5), "4:12:45.5")
        for bad in ["https://evil.example/watch?v=GMVJ-obsk80", "file:///etc/passwd", "--exec"]:
            with self.assertRaises(ValueError):
                core.video_id(bad)

    def test_rotation(self):
        self.assertEqual([core.next_style() for _ in range(3)], ["A", "B", "C"])

    def test_keyword_turns_yellow_when_spoken(self):
        cues = core.make_cues(words(("예선", 0, .5), ("경기에서", .5, 1), ("1위를", 1.2, 1.8)))
        ass = core.build_ass(cues, ["예선"], "X")
        lines = [l for l in ass.splitlines() if l.startswith("Dialogue")]
        self.assertEqual(len(lines), 2)
        self.assertNotIn("{\\c&H00D4FF&}1위를", lines[0])
        self.assertIn("{\\c&H00D4FF&}1위를", lines[1])
        self.assertNotIn("\\fs", ass)

    def test_retime_keeps_word_times(self):
        cue = core.make_cues(words(("태권도", 0, .5), ("단점은", .5, 1), ("없습니다", 1, 1.6)))[0]
        fixed = core.retime(cue, "태권도 단증은 없습니다")
        self.assertEqual([(w["w"], w["s"]) for w in fixed["words"]], [("태권도", 0), ("단증은", .5), ("없습니다", 1)])
        longer = core.retime(cue, "태권도 단증은 사실 없습니다")
        self.assertEqual(len(longer["words"]), 4)
        self.assertEqual(longer["words"][-1]["s"], 1)

    def test_old_footage(self):
        self.assertTrue(core.is_old({"speech_date": "2026-12-10"}, date(2026, 12, 14)))
        self.assertFalse(core.is_old({"speech_date": "2026-12-12"}, date(2026, 12, 14)))
        self.assertEqual(sources.spoken_date("기자간담회 (26.12.13) / JTBC"), "2026-12-13")

    def test_find_in(self):
        hits = sources.find_in([(1, "안녕"), (2, "정정할 부분"), (3, "예선 1위")], "정정")
        self.assertEqual(hits[0]["start"], 1)

    def test_web_guard(self):
        c = webapp.app.test_client()
        body = {"url": URL}
        self.assertEqual(c.post("/api/jobs", json=body, base_url=BASE).status_code, 403)
        self.assertEqual(c.post("/api/jobs", json=body, base_url=BASE,
                                headers={**H, "Origin": "https://evil.example"}).status_code, 403)
        self.assertEqual(c.get("/api/jobs", base_url="http://evil.example").status_code, 403)
        job = c.post("/api/jobs", json=body, base_url=BASE, headers=H).get_json()
        r = c.post(f"/api/jobs/{job['id']}/upload", json={}, base_url=BASE, headers=H)
        self.assertEqual(r.status_code, 400)

    def test_upload_is_private_only_and_verified(self):
        job = core.new_job({"url": URL, "title": "제목", "speech_date": "2026-12-13", "in": 0, "out": 40})
        self.assertEqual(youtube_upload.request_body(job)["status"]["privacyStatus"], "private")
        job["status"]["mp4"] = True
        job["video_id"] = "x"
        with self.assertRaises(RuntimeError):
            youtube_upload.upload(job, yt=mock.MagicMock())
        yt = mock.MagicMock()
        yt.videos().list().execute.return_value = {"items": [
            {"status": {"privacyStatus": "public"}, "snippet": {"channelId": youtube_upload.CHANNEL_ID}}]}
        with self.assertRaises(RuntimeError):
            youtube_upload.confirm(job, yt)
        self.assertFalse(job["status"]["upload"])

    def test_render_end_to_end(self):
        job = core.new_job({"url": URL, "title": "투포환 1위\n무엇을 정정했나?", "speaker": "발언자",
                            "speech_date": date.today().isoformat(), "question": "납득하십니까?",
                            "in": 1, "out": 5, "style": "B"})
        d = core.job_dir(job["id"])
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=1280x720:r=30:d=7",
                        "-f", "lavfi", "-i", "sine=d=7", "-shortest", "-pix_fmt", "yuv420p",
                        str(d / "source.mp4")], check=True)
        job.update(offset=0, cues=core.make_cues(words(("예선", 0, 1), ("1위", 1, 2))))
        job["status"]["file"] = True
        job = core.render(job)
        self.assertTrue(job["status"]["mp4"])
        self.assertLess(job["check"]["av_gap"], 0.25)
        self.assertAlmostEqual(job["check"]["duration"], 7.5, delta=0.3)
        self.assertNotIn("농협", (d / "제목_설명_출처.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
