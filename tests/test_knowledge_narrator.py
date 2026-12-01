import pytest
from scripts.knowledge_narrator import select_documentary_narrator


@pytest.mark.parametrize("channel", ["nasa", "history", "invention", "silent_era", "retro_reels"])
def test_select_documentary_narrator_for_knowledge_channels(channel):
    narrator = select_documentary_narrator(channel)
    assert narrator["voice_id"]
    assert narrator["name"]
    assert narrator["gender"] in ("male", "female")
    assert narrator["language"] == "en"
    assert narrator["profile"] == channel
    assert "documentary" in narrator["style"].lower() or "news" in narrator["style"].lower()


def test_select_documentary_narrator_rotates_voices():
    seen = set()
    for _ in range(10):
        narrator = select_documentary_narrator("history")
        seen.add(narrator["voice_id"])
    assert len(seen) >= 2
