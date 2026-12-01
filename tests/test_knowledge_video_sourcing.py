import datetime as dt
import json
from pathlib import Path
import pytest
import yaml

from scripts.archive_footage_longform_legacy import (
    CHANNEL_ARCHIVE_CONFIG,
    _build_query,
    _clean_query_term,
    _extract_keywords,
    _is_relevant,
)
from scripts.knowledge_channel_cadence import DAILY, KST, slots
from scripts.pick_knowledge_topic import (
    INVENTIONS,
    NASA_TOPICS,
    RETRO_REELS_TOPICS,
    SILENT_ERA_TOPICS,
    get_fallback_topics,
    pick_topic_for_channel,
)
from scripts.seed_knowledge_calendar import planned_rows

ROOT = Path(__file__).resolve().parents[1]


def test_clean_query_term():
    raw = "The Printing Press: The Machine That Ignited the Modern Mind (1450)!"
    cleaned = _clean_query_term(raw)
    assert ":" not in cleaned
    assert "!" not in cleaned
    assert "(" not in cleaned
    assert ")" not in cleaned
    assert "Printing Press" in cleaned


def test_build_query_sanitizes_colons():
    cfg = CHANNEL_ARCHIVE_CONFIG["invention"]
    q = _build_query("The Telephone: Bell, Gray, and the Dawn of Instant Speech", cfg)
    assert ":" not in q.split("AND")[0]  # First part before AND mediatype should not have Solr field colons
    assert "mediatype:(movies)" in q
    assert "collection:prelinger" in q
    assert "licenseurl:(*publicdomain*)" in q


def test_silent_era_max_year_is_1929():
    cfg = CHANNEL_ARCHIVE_CONFIG["silent_era"]
    assert cfg["max_year"] == 1929
    assert cfg["require_pd_license"] is True


def test_pick_topic_for_all_five_channels():
    now = dt.datetime(2026, 12, 1, 10, 0, tzinfo=KST)
    for channel in ("nasa", "history", "invention", "silent_era", "retro_reels"):
        topic = pick_topic_for_channel(channel, now)
        assert isinstance(topic, str)
        assert len(topic) > 5


def test_fallback_topic_pools():
    assert len(get_fallback_topics("nasa")) == len(NASA_TOPICS) == 12
    assert len(get_fallback_topics("invention")) == len(INVENTIONS) == 15
    assert len(get_fallback_topics("silent_era")) == len(SILENT_ERA_TOPICS) == 10
    assert len(get_fallback_topics("retro_reels")) == len(RETRO_REELS_TOPICS) == 10


def test_five_channels_daily_cadence():
    assert set(DAILY) == {"nasa", "history", "invention", "silent_era", "retro_reels"}
    day = dt.date(2026, 12, 1)
    for channel in DAILY:
        channel_slots = slots(channel, day)
        assert len(channel_slots) == 7
        assert len({s.date() for s in channel_slots}) == 7


def test_seed_knowledge_calendar_daily_rows():
    now = dt.datetime(2026, 11, 9, 0, 0, tzinfo=KST)  # Monday start of week
    enabled = {"nasa", "history", "invention", "silent_era", "retro_reels"}
    rows = planned_rows([], now, enabled)
    for channel in enabled:
        channel_rows = [r for r in rows if r[3] == channel]
        assert len(channel_rows) == 7


def test_youtube_github_worker_workflow_schedules_all_five_channels():
    wf_path = ROOT / ".github" / "workflows" / "youtube-github-worker.yml"
    data = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
    on_block = data.get("on") or data.get(True)
    schedules = [s["cron"] for s in on_block["schedule"]]
    assert len(schedules) == 10
    assert len(set(schedules)) == 10
    # Verify the 5 expected knowledge schedules and 5 playlist schedules are all present
    expected_knowledge_crons = {"15 2 * * *", "23 0 * * *", "45 4 * * *", "15 6 * * *", "30 8 * * *"}
    expected_playlist_crons = {"13 1 * * *", "43 3 * * *", "19 5 * * *", "41 7 * * *", "19 9 * * *"}
    assert expected_knowledge_crons.issubset(set(schedules))
    assert expected_playlist_crons.issubset(set(schedules))


def test_nasa_thumbnail_hero_frame_fallback(tmp_path, monkeypatch):
    import scripts.nasa_archive_longform as nasa_mod
    from PIL import Image

    hero = tmp_path / "hero.jpg"
    Image.new("RGB", (1920, 1080), (50, 50, 50)).save(hero)

    called_with = []
    def fake_legacy(topic, source_path, workdir):
        called_with.append((topic, source_path, workdir))
        return "out_thumb.jpg"

    monkeypatch.setattr(nasa_mod.base, "_legacy_build_thumbnail", fake_legacy)
    out = nasa_mod._gemini_thumbnail("Apollo 11", str(hero), str(tmp_path))
    assert out == "out_thumb.jpg"
    assert len(called_with) == 1
    assert called_with[0][1] == str(hero)
