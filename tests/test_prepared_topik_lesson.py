import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import publish_prepared_topik_lesson as p

def test_reviewed_asset_hash_and_day():
    path = p.ROOT / "assets/social_video/korean-sos-lesson-003-20261203.mp4"
    p.validate_asset(path, p.DAY)
    with pytest.raises(RuntimeError, match="date mismatch"):
        p.validate_asset(path, "2026-12-04")

def test_changed_asset_blocks(tmp_path):
    path=tmp_path/"changed.mp4"
    path.write_bytes(b"not the reviewed video")
    with pytest.raises(RuntimeError, match="hash mismatch"):
        p.validate_asset(path, p.DAY)

def test_existing_lesson_blocks_duplicate():
    assert p.duplicate_exists([{"snippet":{"title":p.TITLE}}])
    assert not p.duplicate_exists([{"snippet":{"title":"Different lesson"}}])

def test_attempt_is_saved_before_upload():
    source=Path(p.__file__).read_text(encoding="utf-8")
    assert source.index("save(state)  # Must be durable") < source.index("request = svc.videos().insert")
    assert "if KEY in state:" in source
