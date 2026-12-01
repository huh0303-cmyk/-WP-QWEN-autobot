"""Regression and integrity test suite for the 5-channel YouTube playlist pipeline.

Verifies:
1. English metadata length guarantees (800-1200 chars) across all 5 channels.
2. Free-only cost-hold exceptions across all 5 channels.
3. Archive.org MBB headers & exclude filters.
4. Pexels download headers & resilience.
5. Benchmark thumbnail generation for all 5 channels.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest
from PIL import Image

import automation_hub.youtube_github_runtime as runtime
import healing_motion
import youtube_english_metadata as metadata
import youtube_playlist_maker as playlist_maker

PLAYLIST_CHANNELS = ("globalmusic", "mbb", "starbucks", "kpop", "healing")


def test_metadata_length_bounds_for_all_channels():
    test_topics = [
        "Short",
        "A peaceful morning coffee on a quiet terrace with ocean views",
        "An extremely detailed and elongated topic description intended to test upper boundary clipping and verify that our length formatting logic accurately respects the 800 to 1200 character bounds without throwing an exception or truncating mid-word inappropriately",
    ]
    for channel in PLAYLIST_CHANNELS:
        for topic in test_topics:
            title, desc, tags, _ = metadata.playlist_metadata(channel, topic, 60)
            assert 10 <= len(title) <= 100
            assert 800 <= len(desc.strip()) <= 1200, (
                f"Channel {channel} description length {len(desc.strip())} outside 800-1200 chars"
            )


def test_free_only_channel_allowed_for_all_five_channels(monkeypatch):
    base_env = {
        "YOUTUBE_COST_HOLD": "true",
        "PLAYLIST_PAID_API_ENABLED": "false",
        "AUTO_TOPIC": "false",
        "PEXELS_API_KEY": "test-pexels-key",
        "GOOGLE_OAUTH_CLIENT_ID": "test-gclient",
        "GOOGLE_OAUTH_CLIENT_SECRET": "test-gsecret",
        "GOOGLE_OAUTH_REFRESH_TOKEN": "test-grefresh",
    }
    for k, v in base_env.items():
        monkeypatch.setenv(k, v)
    for paid in ("GEMINI_API_KEY", "OPENAI_API_KEY", "LYRIA_API_KEY"):
        monkeypatch.delenv(paid, raising=False)

    # 1. globalmusic
    monkeypatch.setenv("PLAYLIST_FREE_ONLY_CHANNEL", "globalmusic")
    monkeypatch.setenv("PLAYLIST_MUSIC_SOURCE", "owner_drive")
    monkeypatch.setenv("PLAYLIST_IMAGE_SOURCE", "pexels_api")
    monkeypatch.setenv("CAPTION_TEXT", "Test romantic songs")
    monkeypatch.setenv("MUSIC_SOURCE_FOLDER_ID_GLOBALMUSIC", "f-music")
    monkeypatch.setenv("THUMBNAIL_FOLDER_ID_GLOBALMUSIC", "f-thumb")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_GLOBALMUSIC", "tok-global")
    assert runtime.free_only_channel_allowed("globalmusic")

    # 2. mbb
    monkeypatch.setenv("PLAYLIST_FREE_ONLY_CHANNEL", "mbb")
    monkeypatch.setenv("PLAYLIST_MUSIC_SOURCE", "owner_local")
    monkeypatch.setenv("THUMBNAIL_FOLDER_ID_MBB", "f-mbb-thumb")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_ID_MBB", "c-mbb")
    monkeypatch.setenv("YOUTUBE_OAUTH_CLIENT_SECRET_MBB", "s-mbb")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_MBB", "tok-mbb")
    assert runtime.free_only_channel_allowed("mbb")

    # 3. starbucks
    monkeypatch.setenv("PLAYLIST_FREE_ONLY_CHANNEL", "starbucks")
    monkeypatch.setenv("PLAYLIST_MUSIC_SOURCE", "owner_library")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_STARBUCKS", "tok-starbucks")
    assert runtime.free_only_channel_allowed("starbucks")

    # 4. kpop
    monkeypatch.setenv("PLAYLIST_FREE_ONLY_CHANNEL", "kpop")
    monkeypatch.setenv("PLAYLIST_MUSIC_SOURCE", "owner_library")
    monkeypatch.setenv("YOUTUBE_OAUTH_REFRESH_TOKEN_KPOP", "tok-kpop")
    assert runtime.free_only_channel_allowed("kpop")

    # Rejection of paid api keys
    monkeypatch.setenv("GEMINI_API_KEY", "paid-key")
    assert not runtime.free_only_channel_allowed("starbucks")
    monkeypatch.delenv("GEMINI_API_KEY")

    # Rejection of unapproved channel
    assert not runtime.free_only_channel_allowed("unknown_channel")


def test_mbb_archive_org_headers_and_filters():
    assert "User-Agent" in playlist_maker.REQUEST_HEADERS
    assert "Mozilla/5.0" in playlist_maker.REQUEST_HEADERS["User-Agent"]
    for term in ("orchestral", "symphony", "opera", "choral", "requiem"):
        assert term in playlist_maker.MBB_EXCLUDE_TERMS


def test_healing_motion_download_headers(tmp_path):
    out = tmp_path / "test.bin"
    mock_resp = MagicMock()
    mock_resp.iter_content.return_value = [b"chunk1", b"chunk2"]
    mock_resp.__enter__.return_value = mock_resp

    with patch("requests.get", return_value=mock_resp) as mock_get:
        healing_motion.download("https://example.com/file.mp4", out)
        assert mock_get.called
        headers = mock_get.call_args[1].get("headers", {})
        assert "User-Agent" in headers
        assert "Mozilla" in headers["User-Agent"]
    assert out.read_bytes() == b"chunk1chunk2"


def test_benchmark_thumbnail_all_five_channels(tmp_path):
    # Create dummy 1280x720 base image
    base_img = Image.new("RGB", (1280, 720), color=(50, 60, 70))
    src_path = tmp_path / "base.jpg"
    base_img.save(src_path)

    for channel in PLAYLIST_CHANNELS:
        out_path = tmp_path / f"thumb_{channel}.jpg"
        result_path = playlist_maker.benchmark_thumbnail(
            _channel=channel,
            image_path=str(src_path),
            output_path=str(out_path),
            topic="Test Topic",
        )
        assert Path(result_path).is_file()
        with Image.open(result_path) as img:
            assert img.size == (1280, 720)


def test_youtube_worker_workflow_schedules_all_ten_channels_without_collisions():
    import re
    import yaml

    workflow_path = ROOT / ".github/workflows/youtube-github-worker.yml"
    raw = workflow_path.read_text(encoding="utf-8")
    parsed = yaml.safe_load(raw)
    on_block = parsed.get("on") or parsed.get(True)
    crons = [entry["cron"] for entry in on_block["schedule"]]

    expected_channels = {
        "globalmusic", "mbb", "starbucks", "kpop", "healing",
        "nasa", "history", "invention", "silent_era", "retro_reels",
    }
    assert len(crons) == 10
    assert len(set(crons)) == 10, "Cron schedules must not collide"
    for cron in crons:
        minute = cron.split()[0]
        assert minute != "0", f"Avoid exact-hour cron slot: {cron}"

    # Verify every cron expression is mapped in the Resolve target channel case block
    case_matches = dict(re.findall(r'"([^"]+)"\)\s+CH=([a-z_]+)\s+;;', raw))
    assert set(case_matches.keys()) == set(crons)
    assert set(case_matches.values()) == expected_channels

    # Verify healing clears PEXELS_API_KEY and PIXABAY_KEY in free-only config
    assert 'echo "PEXELS_API_KEY="' in raw
    assert 'echo "PIXABAY_KEY="' in raw
    assert "github.event.schedule" in raw


def test_healing_free_only_channel_allowed_and_knowledge_cost_hold(monkeypatch):
    monkeypatch.setenv("YOUTUBE_COST_HOLD", "true")
    monkeypatch.setenv("PLAYLIST_FREE_ONLY_CHANNEL", "healing")
    monkeypatch.setenv("PLAYLIST_PAID_API_ENABLED", "false")
    monkeypatch.setenv("PLAYLIST_MUSIC_SOURCE", "free_natural_ambience")
    monkeypatch.setenv("PLAYLIST_IMAGE_SOURCE", "pexels_direct_free")
    monkeypatch.setenv("AUTO_TOPIC", "false")
    monkeypatch.setenv("HEALING_VARIANT", "sequential")
    for key in (
        "SHEET_ID", "GOOGLE_OAUTH_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_SECRET",
        "GOOGLE_OAUTH_REFRESH_TOKEN", "YOUTUBE_OAUTH_CLIENT_ID_HEALING",
        "YOUTUBE_OAUTH_CLIENT_SECRET_HEALING", "YOUTUBE_OAUTH_REFRESH_TOKEN_HEALING",
    ):
        monkeypatch.setenv(key, f"val-{key}")
    for key in ("GEMINI_API_KEY", "OPENAI_API_KEY", "LYRIA_API_KEY", "FISH_AUDIO_API_KEY", "PIXABAY_KEY", "PEXELS_API_KEY"):
        monkeypatch.delenv(key, raising=False)

    assert runtime.free_only_channel_allowed("healing")
    runtime.check_cost_hold("healing")

    # Exposing PEXELS_API_KEY must block healing under free-only policy
    monkeypatch.setenv("PEXELS_API_KEY", "should-be-cleared")
    assert not runtime.free_only_channel_allowed("healing")
    monkeypatch.delenv("PEXELS_API_KEY")

    # All 5 knowledge channels are authorized under check_cost_hold
    for ch in ("nasa", "history", "invention", "silent_era", "retro_reels"):
        runtime.check_cost_hold(ch)


def test_youtube_worker_has_fallback_topics_for_all_five_playlist_channels():
    source = (ROOT / "scripts/youtube_github_worker.py").read_text(encoding="utf-8")
    assert "PLAYLIST_FALLBACK_TOPICS" in source
    assert "def pick_playlist_fallback_topic(" in source
    for ch in PLAYLIST_CHANNELS:
        assert f'"{ch}":' in source
    assert "PREFLIGHT_AUTH_FAILED" in source
