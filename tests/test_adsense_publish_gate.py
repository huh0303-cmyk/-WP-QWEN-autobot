import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from adsense_publish_gate import check

def test_language_mismatch_flagged_not_blocked_in_shadow():
    r = check("한국 유학 비자 신청 방법", "<p>" + "Apply for a student visa in Korea. " * 40 + "</p>")
    assert any("language mismatch" in x for x in r.reasons)
    assert r.would_block is False  # shadow mode

def test_duplicate_intent_flagged():
    r = check("Seoul hotel prices near Hongdae station", "<p>text</p>",
              recent_titles=["Hongdae station Seoul hotel prices"])
    assert any("duplicate search intent" in x for x in r.reasons)

def test_enforce_blocks():
    r = check("한국 유학 비자 신청 방법", "<p>English body text here.</p>", enforce=True)
    assert r.would_block is True
