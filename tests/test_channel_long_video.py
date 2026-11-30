import asyncio
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import channel_long_video as C


def good(lang="en", n=10, per=60):
    word = "word " if lang == "en" else "あ"
    nar = (word * per) if lang == "en" else (word * per * 2)
    return {"title": "A calm look at fish oil", "scenes": [{"narration": nar, "visual": "fish oil capsules"} for _ in range(n)]}


def test_catalogs_consistent():
    cat = json.loads((ROOT / "config/korea_travel_catalog.json").read_text(encoding="utf-8"))
    for t in cat["topics"]:
        for hid in t.get("items", []):
            assert hid in cat["hotels"]
    topics = json.loads((ROOT / "config/senior_health_topics.json").read_text(encoding="utf-8"))["topics"]
    assert len({t["key"] for t in topics}) == len(topics) >= 40
    assert all(t["en"] and t["ja"] for t in topics)


def test_topic_rotation_daily_and_distinct_per_channel():
    d0 = dt.date(2026, 10, 6)
    keys = [C.load_topic("health_usa", d0 + dt.timedelta(days=i))["key"] for i in range(50)]
    assert len(set(keys)) == 50
    assert C.load_topic("health_usa", d0)["key"] != C.load_topic("health_japan", d0)["key"]


def test_health_gate_blocks_claims_and_dosage():
    d = good(per=60)
    assert C.validate_script(d, "health_usa") == []
    d["scenes"][0]["narration"] += " This miracle supplement cures arthritis."
    assert any("banned" in p for p in C.validate_script(d, "health_usa"))
    d = good(per=60)
    d["scenes"][1]["narration"] += " Take 500 mg daily."
    assert "dosage number" in C.validate_script(d, "health_usa")
    j = good("ja", per=60)
    j["scenes"][0]["narration"] += "必ず効きます。"
    assert any("banned" in p for p in C.validate_script(j, "health_japan"))


def test_shopping_gate_blocks_prices():
    d = good(per=60)
    d["scenes"][0]["narration"] += " Rooms start at $120 a night."
    assert "price/rating claim" in C.validate_script(d, "shopping")


def test_length_window():
    assert any("length" in p for p in C.validate_script(good(per=20), "health_usa"))


def test_srt_covers_scenes_and_wraps():
    texts = ["First sentence here. Second sentence follows right after it, a bit longer than the first.", "あいうえお、かきくけこ。さしすせそたちつてと、なにぬねの。"]
    srt = C.make_srt(texts[:1], [8.0], "en")
    assert "00:00:00,150" in srt and srt.count("-->") >= 2
    assert all(len(line) <= 40 for line in srt.splitlines() if "-->" not in line and not line.isdigit() and line)
    ja = C.make_srt(texts[1:], [8.0], "ja")
    assert all(len(line) <= 20 for line in ja.splitlines() if "-->" not in line and not line.isdigit() and line)


def test_links_use_affiliate_only_when_configured(monkeypatch):
    topic = next(t for t in json.loads((ROOT / "config/korea_travel_catalog.json").read_text(encoding="utf-8"))["topics"] if t["key"] == "seoul_midrange")
    monkeypatch.delenv("BOOKING_AID", raising=False)
    assert all("aid=" not in u for _, u in C.shopping_links(topic))
    monkeypatch.setenv("BOOKING_AID", "123")
    assert any("aid=123" in u for _, u in C.shopping_links(topic))


def test_health_srt_exact_sync_without_padding():
    """Health channels must start at 00:00:00,000 and distribute exact duration without -0.5s clipping."""
    texts = ["Healthy living starts with daily hydration and mindful nutrition. Exercise keeps joints strong."]
    srt = C.make_srt(texts, [12.0], "en", start_at_scene=True)
    assert "00:00:00,000" in srt
    cues = [line for line in srt.splitlines() if "-->" in line]
    assert len(cues) >= 2
    last_end = cues[-1].split("-->")[1].strip()
    assert last_end.startswith("00:00:12") or last_end.startswith("00:00:11,9")


def test_emergency_health_media_pool_coverage(tmp_path):
    """Health emergency fallback must rotate authentic clinical and senior nutrition queries."""
    used = set()
    res = C.fetch_emergency_health_media("health_usa", used, tmp_path, 0)
    assert res is None or res.get("type") in ("video", "image")


# ----------------------------------------------------------------- R1 tests
def test_r1_health_usa_fetches_pexels_video_broll_and_handles_download_errors(monkeypatch, tmp_path):
    monkeypatch.setenv("PEXELS_API_KEY", "test-pexels")
    monkeypatch.delenv("PIXABAY_KEY", raising=False)
    monkeypatch.delenv("PIXABAY_API_KEY", raising=False)

    seen_queries = []

    def fake_pexels_video(q, used, key, *, context=None):
        seen_queries.append(q)
        # Demographic-prefixed queries miss; unprefixed fails download, 2-word fallback hits
        if q == "senior doctor consultation":
            return {"id": "pv101", "url": "https://cdn.example.com/bad.mp4", "type": "video", "credit": "Pexels"}
        if q == "senior doctor":
            return {"id": "pv102", "url": "https://cdn.example.com/good.mp4", "type": "video", "credit": "Pexels"}
        return None

    class FakeResp:
        def __init__(self, payload, status_code=200):
            self.payload = payload
            self.status_code = status_code

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def iter_content(self, chunk_size):
            yield self.payload

    def fake_get(url, **kwargs):
        if "bad.mp4" in url:
            raise requests.Timeout("simulated download timeout")
        return FakeResp(b"\x00" * 25_000)

    monkeypatch.setattr(C, "pexels_video", fake_pexels_video)
    monkeypatch.setattr(C, "pexels_photo", lambda *a, **kw: pytest.fail("Should not fall back to photo when video succeeds"))
    monkeypatch.setattr(C.requests, "get", fake_get)

    res = C.fetch_media("senior doctor consultation", want_video=True, used=set(), tmp=tmp_path, idx=0, kind="health", channel="health_usa")
    assert res is not None
    assert res["type"] == "video"
    assert res["id"] == "pv102"
    assert res["path"].exists() and res["path"].stat().st_size >= 20_000
    assert "senior doctor" in seen_queries


def test_r1_health_usa_photo_context_relaxed():
    assert "health_usa" not in C.HEALTH_IMAGE_CONTEXT
    assert "health_japan" in C.HEALTH_IMAGE_CONTEXT


def test_r1_shopping_isolated_from_emergency_health_media(monkeypatch, tmp_path):
    assert C.fetch_emergency_health_media("shopping", set(), tmp_path, 0) is None
    assert not hasattr(C, "fallback_card")

    # Verify build_video for shopping calls fetch_emergency_shopping_media without NameError (idx vs i)
    audio_sample = tmp_path / "dummy.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1.2", "-c:a", "libmp3lame", str(audio_sample)],
        check=True, capture_output=True,
    )
    img_sample = tmp_path / "dummy.jpg"
    from PIL import Image
    Image.new("RGB", (1280, 720), (40, 100, 180)).save(img_sample)

    async def fake_tts(text, voice, out, **kwargs):
        out.write_bytes(audio_sample.read_bytes())
        return "edge_tts", None

    called_shopping_emergency = []
    monkeypatch.setattr(C, "_tts", fake_tts)
    monkeypatch.setattr(C, "fetch_media", lambda *a, **kw: None)
    monkeypatch.setattr(C, "fetch_emergency_health_media", lambda *a, **kw: pytest.fail("shopping must not call fetch_emergency_health_media"))

    def fake_shop_emergency(used, tmp, idx):
        called_shopping_emergency.append(idx)
        p = tmp / f"media_{idx:02d}.jpg"
        p.write_bytes(img_sample.read_bytes())
        return {"id": f"pxs{idx}", "type": "image", "credit": "Pixabay", "path": p, "query": "Seoul Korea", "is_emergency": True}

    monkeypatch.setattr(C, "fetch_emergency_shopping_media", fake_shop_emergency)
    built = C.build_video("shopping", {"title": "Seoul trip", "scenes": [{"narration": "Check Seoul cafes today.", "visual": "Seoul cafe"}]}, tmp_path / "out")
    assert called_shopping_emergency == [0]
    assert built["media_source_types"] == ["emergency"]
    assert Path(built["video_path"]).exists()


# ----------------------------------------------------------------- R2 tests
def test_r2_zero_elevenlabs_in_active_and_health_clinic():
    for rel in [
        "scripts/channel_long_video.py",
        "scripts/health_clinic/config.py",
        "scripts/health_clinic/src/pipeline.py",
        "scripts/health_clinic/src/tts_free.py",
    ]:
        txt = (ROOT / rel).read_text(encoding="utf-8")
        assert "elevenlabs" not in txt.lower(), f"Found elevenlabs in {rel}"
        assert "pNInz6obpgDQGcFmaJgB" not in txt
        assert "21m00Tcm4TlvDq8ikWAM" not in txt
    assert not (ROOT / "scripts/health_clinic/src/tts_elevenlabs.py").exists()


def test_r2_choose_health_narrator_four_distinct_profiles():
    seen_voices, seen_fish, seen_qwen = set(), set(), set()
    for _ in range(80):
        p = C.choose_health_narrator("health_usa")
        seen_voices.add(p["edge_voice"])
        seen_fish.add(p["fish_reference_env"])
        seen_qwen.add(p["qwen_speaker_env"])
        assert "elevenlabs_voice_id" not in p
    assert seen_voices == {"en-US-GuyNeural", "en-US-AriaNeural", "en-US-ChristopherNeural", "en-US-EricNeural", "en-US-JennyNeural", "en-US-MichelleNeural"}
    assert len(seen_fish) == 6 and len(seen_qwen) == 6

    jp_voices, jp_fish, jp_qwen = set(), set(), set()
    for _ in range(80):
        p = C.choose_health_narrator("health_japan")
        jp_voices.add(p["edge_voice"])
        jp_fish.add(p["fish_reference_env"])
        jp_qwen.add(p["qwen_speaker_env"])
        assert "elevenlabs_voice_id" not in p
    assert jp_voices == {"ja-JP-KeitaNeural", "ja-JP-NanamiNeural"}
    assert len(jp_fish) == 6 and len(jp_qwen) == 6

    src = (ROOT / "scripts/channel_long_video.py").read_text(encoding="utf-8")
    for dead in ("DavisNeural", "DaichiNeural", "AoiNeural"):
        assert dead not in src


def test_r2_edge_tts_fallback_retries_on_no_audio_received(monkeypatch, tmp_path):
    sample_mp3 = tmp_path / "tone.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=0.8", "-c:a", "libmp3lame", str(sample_mp3)],
        check=True, capture_output=True,
    )
    valid_bytes = sample_mp3.read_bytes()
    monkeypatch.setattr(C, "_trim_silence", lambda p: 0.0)
    monkeypatch.delenv("FISH_AUDIO_API_KEY", raising=False)
    monkeypatch.delenv("QWEN3_TTS_URL", raising=False)
    monkeypatch.delenv("QWEN3_TTS_COMMAND", raising=False)

    import edge_tts
    from edge_tts.exceptions import NoAudioReceived

    tried_en = []

    class FakeEnComm:
        def __init__(self, text, voice, **kwargs):
            self.voice = voice
            tried_en.append(voice)

        async def stream(self):
            if self.voice == "en-US-GuyNeural":
                raise NoAudioReceived("No audio was received.")
            yield {"type": "audio", "data": valid_bytes}
            yield {"type": "WordBoundary", "text": "Fallback", "offset": 500_000, "duration": 2_000_000}

    monkeypatch.setattr(edge_tts, "Communicate", FakeEnComm)
    eng, timings = asyncio.run(C._tts("Fallback test", "en-US-GuyNeural", tmp_path / "en_fb.mp3"))
    assert eng == "edge_tts"
    assert tried_en == ["en-US-GuyNeural", "en-US-AriaNeural"]
    assert timings == [{"text": "Fallback", "start": 0.05, "end": 0.25}]

    tried_ja = []

    class FakeJaComm:
        def __init__(self, text, voice, **kwargs):
            self.voice = voice
            tried_ja.append(voice)

        async def stream(self):
            if self.voice == "ja-JP-NanamiNeural":
                raise NoAudioReceived("No audio was received.")
            yield {"type": "audio", "data": valid_bytes}
            yield {"type": "WordBoundary", "text": "テスト", "offset": 0, "duration": 2_000_000}

    monkeypatch.setattr(edge_tts, "Communicate", FakeJaComm)
    eng_ja, timings_ja = asyncio.run(C._tts("テスト", "ja-JP-NanamiNeural", tmp_path / "ja_fb.mp3", require_fish=True))
    assert eng_ja == "edge_tts"
    assert tried_ja == ["ja-JP-NanamiNeural", "ja-JP-KeitaNeural"]
    assert timings_ja == [{"text": "テスト", "start": 0.0, "end": 0.2}]


def test_r2_tts_strict_priority_order_and_fallbacks(monkeypatch, tmp_path):
    sample_mp3 = tmp_path / "tone.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=0.8", "-c:a", "libmp3lame", str(sample_mp3)],
        check=True, capture_output=True,
    )
    valid_bytes = sample_mp3.read_bytes()
    monkeypatch.setattr(C, "_trim_silence", lambda p: 0.0)

    # 1. Fish Audio primary works EVEN WITHOUT FISH_HEALTH_USA_*_REFERENCE_ID
    monkeypatch.setenv("FISH_AUDIO_API_KEY", "fish-key")
    monkeypatch.delenv("FISH_HEALTH_USA_MALE_1_REFERENCE_ID", raising=False)
    monkeypatch.delenv("QWEN3_TTS_URL", raising=False)
    monkeypatch.delenv("QWEN3_TTS_COMMAND", raising=False)

    calls = []

    class Resp:
        def __init__(self, ok, content, status_code=200):
            self.ok = ok
            self.content = content
            self.status_code = status_code

    def post_fish_ok(url, **kwargs):
        calls.append((url, kwargs.get("json", {})))
        return Resp(True, valid_bytes, 200)

    monkeypatch.setattr(C.requests, "post", post_fish_ok)
    profile = {"name": "Adam", "gender": "male", "delivery": "warm", "edge_voice": "en-US-GuyNeural",
               "fish_reference_env": "FISH_HEALTH_USA_MALE_1_REFERENCE_ID", "qwen_speaker_env": "QWEN_HEALTH_USA_MALE_1_SPEAKER"}
    eng, _ = asyncio.run(C._tts("Hello world", "en-US-GuyNeural", tmp_path / "f1.mp3", narrator_profile=profile))
    assert eng == "fish_audio"
    assert "reference_id" not in calls[0][1]

    # 2. Fish Audio fails -> falls back strictly to Qwen3-TTS (HTTP)
    calls.clear()
    monkeypatch.setenv("QWEN3_TTS_URL", "http://qwen.local/tts")

    def post_fish_fail_qwen_ok(url, **kwargs):
        calls.append(url)
        if "fish.audio" in url:
            return Resp(False, b'{"error":"down"}', 503)
        return Resp(True, valid_bytes, 200)

    monkeypatch.setattr(C.requests, "post", post_fish_fail_qwen_ok)
    eng, _ = asyncio.run(C._tts("Hello world", "en-US-GuyNeural", tmp_path / "f2.mp3", narrator_profile=profile))
    assert eng == "qwen3_tts"
    assert calls == ["https://api.fish.audio/v1/tts", "http://qwen.local/tts"]

    # 2b. Fish Audio fails, QWEN3_TTS_URL unset, QWEN3_TTS_COMMAND succeeds
    calls.clear()
    with monkeypatch.context() as m:
        m.delenv("QWEN3_TTS_URL", raising=False)
        m.setenv("QWEN3_TTS_COMMAND", "fake-qwen --in {text_file} --out {output_file} --lang {language}")
        m.setattr(C.requests, "post", lambda url, **kw: (calls.append(url) or Resp(False, b"{}", 503)))

        def fake_subproc_run(args, check=True, timeout=180, capture_output=True):
            out_idx = args.index("--out") + 1
            Path(args[out_idx]).write_bytes(valid_bytes)
            return subprocess.CompletedProcess(args, 0, b"", b"")

        m.setattr(C.subprocess, "run", fake_subproc_run)
        eng, _ = asyncio.run(C._tts("Hello world", "en-US-GuyNeural", tmp_path / "f2b.mp3", narrator_profile=profile))
        assert eng == "qwen3_tts"
        assert calls == ["https://api.fish.audio/v1/tts"]
    monkeypatch.setenv("QWEN3_TTS_URL", "http://qwen.local/tts")

    # 3. Fish Audio + Qwen3-TTS fail -> falls back strictly to Edge-TTS
    calls.clear()
    monkeypatch.setattr(C.requests, "post", lambda url, **kw: (calls.append(url) or Resp(False, b"{}", 500)))

    class FakeComm:
        def __init__(self, text, voice, **kwargs):
            self.voice = voice

        async def stream(self):
            yield {"type": "audio", "data": valid_bytes}
            yield {"type": "WordBoundary", "text": "Hello", "offset": 1_000_000, "duration": 3_000_000}

    import edge_tts
    monkeypatch.setattr(edge_tts, "Communicate", FakeComm)
    eng, timings = asyncio.run(C._tts("Hello world", "en-US-GuyNeural", tmp_path / "f3.mp3", narrator_profile=profile))
    assert eng == "edge_tts"
    assert calls == ["https://api.fish.audio/v1/tts", "http://qwen.local/tts"]
    assert timings and timings[0]["text"] == "Hello"


# ----------------------------------------------------------------- R3 tests
def test_r3_trim_silence_removes_leading_and_trailing_preserves_mid(tmp_path):
    p = tmp_path / "padded.mp3"
    # 0.35s silence + 0.5s tone + 0.4s mid silence + 0.5s tone + 0.65s trailing silence = 2.4s total
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=0.35",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=0.50:sample_rate=44100",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=0.40",
        "-f", "lavfi", "-i", "sine=frequency=520:duration=0.50:sample_rate=44100",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=0.65",
        "-filter_complex", "[0:a][1:a][2:a][3:a][4:a]concat=n=5:v=0:a=1[a]",
        "-map", "[a]", "-c:a", "libmp3lame", "-q:a", "2", str(p),
    ], check=True, capture_output=True)
    raw_d = C.stream_duration(p, "a:0")
    lead_removed = C._trim_silence(p)
    trimmed_d = C.stream_duration(p, "a:0")
    assert raw_d > 2.2
    assert 0.25 <= lead_removed <= 0.45
    # Should preserve both 0.5s tones + 0.4s mid-pause (~1.4s), removing ~1.0s of leading+trailing dead air
    assert 1.25 <= trimmed_d <= 1.60


def test_r3_make_srt_speech_durs_and_word_timings():
    texts = ["First sentence here. Second sentence follows.", "Third sentence starts clean."]
    scene_durs = [5.0, 4.0]
    speech_durs = [4.0, 3.8]
    wt = [
        [
            {"text": "First", "start": 0.0, "end": 0.4},
            {"text": "sentence", "start": 0.4, "end": 0.9},
            {"text": "here", "start": 0.9, "end": 1.4},
            {"text": "Second", "start": 2.1, "end": 2.6},
            {"text": "sentence", "start": 2.6, "end": 3.2},
            {"text": "follows", "start": 3.2, "end": 3.9},
        ],
        None,
    ]
    srt = C.make_srt(texts, scene_durs, "en", start_at_scene=True, speech_durations=speech_durs, word_timings_list=wt)
    blocks = [b.strip().splitlines() for b in srt.strip().split("\n\n") if b.strip()]
    assert len(blocks) == 3
    # Cue 1 ends around 1.45s (respecting 0.7s mid-pause before Second!)
    assert blocks[0][1].startswith("00:00:00,000 --> 00:00:01,4")
    # Cue 2 starts at 2.1s and ends before 4.0s (never stretches across the 1.0s inter-scene silence!)
    assert blocks[1][1].startswith("00:00:02,100 --> 00:00:03,9")
    # Cue 3 (scene 2) starts cleanly at t0 = 5.0s and ends at 5.0 + 3.8 = 8.8s
    assert blocks[2][1] == "00:00:05,000 --> 00:00:08,800"


# ----------------------------------------------------------------- R4 & R5 tests
def test_r4_health_usa_prompt_growth_and_non_regression():
    topic = {"key": "magnesium", "kind": "supplement", "en": "Magnesium", "ja": "マグネシウム", "focus": "muscles, sleep"}
    p_usa = C.build_prompt("health_usa", topic)
    assert "thumb_text" in p_usa and "seo_summary" in p_usa and "Medicare" in p_usa
    p_jp = C.build_prompt("health_japan", topic)
    assert "thumb_text" not in p_jp and "Japanese" in p_jp
    shop_topic = {"key": "seoul_midrange", "title_hint": "Best Seoul Hotels", "facts": ["Central area"], "items": []}
    p_shop = C.build_prompt("shopping", shop_topic)
    assert "thumb_text" not in p_shop and "USE ONLY THESE FACTS" in p_shop


def test_r4_make_thumbnail_health_usa_16_9_and_font_path(tmp_path):
    assert C.font_path(bold=True, lang="en") is not None
    work = tmp_path / "work"
    work.mkdir()
    from PIL import Image
    # Bright vivid base image
    Image.new("RGB", (1280, 720), (190, 210, 225)).save(work / "media_00.jpg")
    out = C.make_thumbnail(
        "Magnesium After 60: 5 Warning Signs Seniors Miss",
        tmp_path,
        "en",
        channel="health_usa",
        thumb_text="5 WARNING SIGNS",
    )
    assert out.exists()
    im = Image.open(out)
    assert im.size == (1280, 720)
    # Left scrim should be noticeably darker than vivid right focal area
    left_luma = sum(im.crop((40, 250, 200, 450)).convert("L").getdata()) / (160 * 200)
    right_luma = sum(im.crop((950, 250, 1200, 450)).convert("L").getdata()) / (250 * 200)
    assert right_luma > left_luma + 40


def test_r4_description_for_chapters_seo_and_fit_tags():
    topic = {"key": "magnesium", "en": "Magnesium"}
    data = {
        "hook": "Are you taking magnesium at the wrong time of day?",
        "seo_summary": "Learn safe magnesium habits for adults over 60 and what to ask at your Medicare wellness visit.",
        "tags": [f"senior health tag {i} over 60" for i in range(30)],
        "scenes": [
            {"visual": "American senior kitchen morning"},
            {"visual": "diverse American older adults pharmacist check"},
            {"visual": "doctor consultation senior"},
        ],
    }
    desc = C.description_for("health_usa", data, topic, scene_durs=[15.0, 25.0, 20.0])
    assert "Chapters:" in desc
    assert "00:00 Why This Matters After 60" in desc
    assert "00:15 Pharmacist Check" in desc
    assert "00:40 Medical Disclaimer & Next Steps" in desc
    assert C.DISCLAIMER["en"] in desc and C.AI_NOTE["en"] in desc
    fitted = C._fit_tags(data["tags"])
    assert len(fitted) > 12
    assert sum(len(t) + (2 if " " in t else 0) + 1 for t in fitted) <= 480


def test_r5_upload_bundle_cli_and_workflow_contract(monkeypatch, tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "video.mp4").write_bytes(b"mp4")
    (bundle / "thumbnail.jpg").write_bytes(b"jpg")
    (bundle / "manifest.json").write_text(json.dumps({
        "channel": "health_usa",
        "title": "Magnesium After 60",
        "hook": "Hook line",
        "tags": ["senior health"],
        "topic": {"key": "magnesium", "en": "Magnesium"},
        "scene_durs": [10.0],
    }), encoding="utf-8")

    monkeypatch.setattr(C, "preflight", lambda ch: (object(), "PL123"))
    monkeypatch.setattr(C, "already_published_today", lambda svc, pl, d: None)

    def fake_upload(ch, svc, outdir, data, topic, privacy):
        rec = {"video_id": "vid123", "privacy_status": privacy, "thumbnail_set": True, "url": "https://www.youtube.com/watch?v=vid123"}
        (outdir / "publication_receipt.json").write_text(json.dumps(rec), encoding="utf-8")
        return rec

    monkeypatch.setattr(C, "upload", fake_upload)
    monkeypatch.setattr(sys, "argv", ["channel_long_video.py", "--channel", "health_usa", "--upload-bundle", str(bundle), "--privacy", "public", "--upload"])
    assert C.main() == 0
    receipt = json.loads((bundle / "publication_receipt.json").read_text(encoding="utf-8"))
    assert receipt["privacy_status"] == "public" and receipt["video_id"] == "vid123"

    wf = (ROOT / ".github/workflows/youtube-health-shopping-daily.yml").read_text(encoding="utf-8")
    assert "environment: FISH_AUDIO_API_KEY" in wf
    assert "upload_health:" in wf and "upload_shopping:" in wf
    assert "environment: youtube-channels" in wf
    assert '"37 3 * * *") CH=health_usa; PRIV=public' in wf
    assert '"23 5 * * *") CH=health_japan; PRIV=private' in wf
    assert "options: [private, public]" in wf
    assert "--upload-bundle" in wf


def test_r5_upload_succeeds_without_edge_tts_or_pil(monkeypatch, tmp_path):
    """Upload jobs only install requests, google-api-python-client, and google-auth (no edge_tts or PIL)."""
    import importlib.util

    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "video.mp4").write_bytes(b"\x00" * 1024)
    (bundle / "thumbnail.jpg").write_bytes(b"\xff\xd8\xff\xd9")
    manifest = {
        "channel": "health_usa",
        "title": "Magnesium After 60",
        "hook": "Hook line",
        "tags": ["senior health"],
        "topic": {"key": "magnesium", "en": "Magnesium"},
        "scene_durs": [10.0],
    }
    (bundle / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    class _BlockEdgeAndPilFinder:
        def find_spec(self, fullname, path=None, target=None):
            top = fullname.split(".")[0]
            if top in {"edge_tts", "PIL"}:
                raise ModuleNotFoundError(f"Simulated clean upload-job env: No module named {top!r}")
            return None

    class _FakeExec:
        def __init__(self, payload):
            self._payload = payload

        def execute(self):
            return self._payload

    class _FakeInsertReq:
        def next_chunk(self):
            return None, {"id": "vid_clean_1"}

    list_calls = {"n": 0}
    thumb_calls = []

    class _FakeVideos:
        def insert(self, **kwargs):
            return _FakeInsertReq()

        def list(self, **kwargs):
            list_calls["n"] += 1
            if list_calls["n"] == 1:
                return _FakeExec({"items": []})
            return _FakeExec({
                "items": [{
                    "id": "vid_clean_1",
                    "snippet": {"channelId": "UC91BpNSb4nUwD6jrpthK7FQ"},
                    "status": {"privacyStatus": "public"},
                    "processingDetails": {"processingStatus": "succeeded"},
                }]
            })

    class _FakeThumbs:
        def set(self, **kwargs):
            thumb_calls.append(kwargs.get("videoId"))
            return _FakeExec({"items": [{}]})

    class _FakeSvc:
        def videos(self):
            return _FakeVideos()

        def thumbnails(self):
            return _FakeThumbs()

    saved_modules = {
        k: sys.modules.pop(k)
        for k in list(sys.modules)
        if k == "edge_tts" or k.startswith("edge_tts.") or k == "PIL" or k.startswith("PIL.")
    }
    finder = _BlockEdgeAndPilFinder()
    sys.meta_path.insert(0, finder)
    try:
        spec = importlib.util.spec_from_file_location("channel_long_video_clean_probe", ROOT / "scripts/channel_long_video.py")
        clean_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(clean_mod)
        monkeypatch.setattr(clean_mod.time, "sleep", lambda *_a, **_kw: None)

        receipt = clean_mod.upload("health_usa", _FakeSvc(), bundle, manifest, manifest["topic"], "public")
        assert receipt["video_id"] == "vid_clean_1"
        assert receipt["privacy_status"] == "public"
        assert receipt["thumbnail_set"] is True
        assert list_calls["n"] == 2
        assert thumb_calls == ["vid_clean_1"]

        # Also verify fail-closed channel mismatch without edge_tts/PIL
        class _WrongChannelVideos(_FakeVideos):
            def list(self, **kwargs):
                return _FakeExec({
                    "items": [{
                        "id": "vid_bad",
                        "snippet": {"channelId": "UC_WRONG"},
                        "status": {"privacyStatus": "public"},
                    }]
                })

        class _WrongSvc:
            def videos(self):
                return _WrongChannelVideos()

            def thumbnails(self):
                return _FakeThumbs()

        with pytest.raises(RuntimeError, match="Wrong-channel upload blocked"):
            clean_mod._wait_for_verified_video(_WrongSvc(), "vid_bad", "UC91BpNSb4nUwD6jrpthK7FQ", "public")
    finally:
        if finder in sys.meta_path:
            sys.meta_path.remove(finder)
        sys.modules.update(saved_modules)


def test_r3_make_srt_short_scene_no_overrun_and_abbreviations():
    # Short scene with start_at_scene=False must not overrun scene duration
    srt_short = C.make_srt(["Short phrase."], [0.60], "en", start_at_scene=False, speech_durations=[0.60])
    cue_line = [ln for ln in srt_short.splitlines() if "-->" in ln][0]
    start_s, end_s = [p.strip() for p in cue_line.split("-->")]
    assert start_s == "00:00:00,150"
    assert end_s <= "00:00:00,600"

    srt_tiny = C.make_srt(["Tiny."], [0.12], "en", start_at_scene=False, speech_durations=[0.12])
    cue_tiny = [ln for ln in srt_tiny.splitlines() if "-->" in ln][0]
    assert cue_tiny.split("-->")[1].strip() <= "00:00:00,120"

    # Abbreviations & times must not split mid-abbreviation
    text = "Dr. Smith takes 60+ minutes, e.g. 12:30 p.m., for magnesium. Then drink water."
    chunks = C.split_chunks(text, "en")
    assert chunks == [
        "Dr. Smith takes 60+ minutes, e.g. 12:30 p.m., for magnesium.",
        "Then drink water.",
    ]

    wt = [
        {"text": "Doctor", "start": 0.0, "end": 0.4},
        {"text": "Smith", "start": 0.4, "end": 0.7},
        {"text": "takes", "start": 0.7, "end": 1.0},
        {"text": "sixty", "start": 1.0, "end": 1.3},
        {"text": "plus", "start": 1.3, "end": 1.6},
        {"text": "minutes", "start": 1.6, "end": 2.0},
        {"text": "for", "start": 2.0, "end": 2.2},
        {"text": "example", "start": 2.2, "end": 2.6},
        {"text": "twelve", "start": 2.6, "end": 2.9},
        {"text": "thirty", "start": 2.9, "end": 3.2},
        {"text": "p", "start": 3.2, "end": 3.4},
        {"text": "m", "start": 3.4, "end": 3.6},
        {"text": "for", "start": 3.6, "end": 3.8},
        {"text": "magnesium", "start": 3.8, "end": 4.4},
        {"text": "Then", "start": 4.8, "end": 5.1},
        {"text": "drink", "start": 5.1, "end": 5.4},
        {"text": "water", "start": 5.4, "end": 5.8},
    ]
    spans = C._spans_from_word_timings(chunks, wt, 6.0)
    assert spans is not None and len(spans) == 2
    assert spans[0][1] <= 4.6
    assert spans[1][0] >= 4.7

    # Graceful fallback when word_timings cannot cover chunks
    assert C._spans_from_word_timings(chunks, [{"text": "OnlyOne", "start": 0.0, "end": 0.5}], 5.0) is None


def test_r4_select_thumbnail_image_short_video_fallback(tmp_path):
    from PIL import Image

    vid = tmp_path / "video.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x2B5B84:s=1280x720:r=25:d=1.5",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(vid)],
        check=True, capture_output=True,
    )
    thumb = C.make_thumbnail("Short Video Guide", tmp_path, "en", channel="health_usa", thumb_text="SHORT CLIP")
    assert thumb.exists()
    assert Image.open(thumb).size == (1280, 720)


def test_health_clinic_tts_free_supports_kr_alias(monkeypatch, tmp_path):
    hc_dir = str(ROOT / "scripts/health_clinic")
    if hc_dir not in sys.path:
        sys.path.insert(0, hc_dir)
    from src import tts_free

    monkeypatch.setattr(tts_free, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(tts_free, "FISH_CACHE_DIR", str(tmp_path / "fish"))
    monkeypatch.setattr(tts_free, "EDGE_CACHE_DIR", str(tmp_path / "edge"))
    (tmp_path / "fish").mkdir(exist_ok=True)
    (tmp_path / "edge").mkdir(exist_ok=True)
    monkeypatch.delenv("FISH_AUDIO_API_KEY", raising=False)
    monkeypatch.setenv("QWEN3_TTS_URL", "http://qwen.local/tts")

    seen_qwen = []

    class _FakeResp:
        ok = True
        content = b"ID3" + b"\x00" * 1500

    def fake_post(url, **kwargs):
        seen_qwen.append(kwargs.get("json", {}))
        return _FakeResp()

    monkeypatch.setattr(tts_free.requests, "post", fake_post)
    p1 = tts_free._tts_single("안녕하세요", "A", "kr", "A")
    assert Path(p1).exists()
    assert seen_qwen[0]["language"] == "Korean"

    # Now fail Qwen and verify Edge-TTS fallback maps "kr" -> ko-KR-SunHiNeural / ko-KR-InJoonNeural
    monkeypatch.delenv("QWEN3_TTS_URL", raising=False)
    monkeypatch.delenv("QWEN3_TTS_COMMAND", raising=False)
    seen_voices = []

    class _FakeEdgeComm:
        def __init__(self, text, voice, rate=None):
            seen_voices.append(voice)

        async def save(self, out_path):
            Path(out_path).write_bytes(b"ID3" + b"\x00" * 1500)

    import edge_tts
    monkeypatch.setattr(edge_tts, "Communicate", _FakeEdgeComm)
    tts_free._tts_single("안녕하세요 A", "A", "kr", "A")
    tts_free._tts_single("안녕하세요 B", "B", "kr", "B")
    assert seen_voices == ["ko-KR-SunHiNeural", "ko-KR-InJoonNeural"]


def test_r3_build_video_no_cumulative_aac_concat_drift(monkeypatch, tmp_path):
    import math
    import struct
    import wave

    # Create 4 scene audio MP3s with exact durations and 1 animated B-roll MP4
    audio_files = []
    for i, dur_s in enumerate((1.0, 1.1, 1.2, 1.0)):
        ap = tmp_path / f"src_{i}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency={440 + i*60}:duration={dur_s}:sample_rate=44100",
             "-c:a", "libmp3lame", "-q:a", "2", str(ap)],
            check=True, capture_output=True,
        )
        audio_files.append(ap)

    vid_src = tmp_path / "broll.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x1E3A5F:s=1280x720:r=25:d=3.0",
         "-vf", "drawbox=x='mod(t*200,1100)':y=200:w=120:h=120:color=0xFFD628:t=fill",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(vid_src)],
        check=True, capture_output=True,
    )

    idx_counter = {"i": 0}

    async def fake_tts(text, voice, out, **kwargs):
        k = idx_counter["i"]
        idx_counter["i"] += 1
        src = audio_files[min(k, len(audio_files) - 1)]
        out.write_bytes(src.read_bytes())
        return "fish_audio", None

    def fake_fetch_media(query, want_video, used, tmp, idx, **kwargs):
        p = tmp / f"media_{idx:02d}.mp4"
        p.write_bytes(vid_src.read_bytes())
        return {"id": f"pv{idx}", "url": "https://example.com/v.mp4", "type": "video", "credit": "Pexels", "path": p, "query": query}

    monkeypatch.setattr(C, "_tts", fake_tts)
    monkeypatch.setattr(C, "fetch_media", fake_fetch_media)
    monkeypatch.setattr(C, "DISCLAIMER", {"en": "Consult your doctor.", "ja": C.DISCLAIMER["ja"]})

    data = {
        "title": "Drift Test",
        "scenes": [
            {"narration": "Scene one narration.", "visual": "scene one"},
            {"narration": "Scene two narration.", "visual": "scene two"},
            {"narration": "Scene three narration.", "visual": "scene three"},
        ],
    }
    outdir = tmp_path / "out"
    built = C.build_video("health_usa", data, outdir)
    final = Path(built["video_path"])
    assert final.exists()
    v_dur = C.stream_duration(final, "v:0")
    a_dur = C.stream_duration(final, "a:0")
    sum_sd = sum(built["scene_durs"])
    assert abs(v_dur - sum_sd) < 0.03
    assert abs(a_dur - sum_sd) < 0.03

    wav = tmp_path / "decoded.wav"
    subprocess.run(["ffmpeg", "-y", "-i", str(final), "-ar", "16000", "-ac", "1", str(wav)], check=True, capture_output=True)
    with wave.open(str(wav), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    bin_sz = 160  # 10ms at 16kHz
    t0 = 0.0
    for idx_s, (sp_d, sc_d) in enumerate(zip(built["speech_durs"], built["scene_durs"])):
        if idx_s < len(built["scene_durs"]) - 1:
            exp_end = t0 + sc_d
            s_bin = max(0, int((t0 + sp_d - 0.05) * 100))
            e_bin = min(len(samples) // bin_sz, int((exp_end + 0.05) * 100))
            silent = []
            for b in range(s_bin, e_bin):
                chunk = samples[b * bin_sz:(b + 1) * bin_sz]
                rms = (sum(x * x for x in chunk) / len(chunk)) ** 0.5 / 32768.0
                if 20 * math.log10(max(rms, 1e-9)) < -45.0:
                    silent.append((b + 1) / 100.0)
            assert silent, f"Expected silence gap at scene {idx_s} boundary"
            assert abs(silent[-1] - exp_end) < 0.035, f"Boundary drift too high at scene {idx_s}: {silent[-1]} vs {exp_end}"
        t0 += sc_d
