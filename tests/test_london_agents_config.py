from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROSTER_PATH = ROOT / "config" / "london_agents" / "roster.json"
SETUP_DOC_PATH = ROOT / "docs" / "LONDON_ORCA_ANTIGRAVITY_SETUP_2026-12-01.md"

EXPECTED_SPECIALISTS = [
    "london-adsense",
    "london-keywords",
    "london-wordpress",
    "london-blogger-tistory",
    "london-social",
    "london-video",
    "london-quality-support",
]


def test_london_agents_roster_matches_one_boss_seven_specialists():
    assert ROSTER_PATH.is_file()
    data = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    assert data["architecture"] == "1-boss-7-specialists"
    assert data["boss"]["name"] == "london-publisher"
    assert data["boss"]["platform"] == "orca"
    assert data["boss"]["allow_duplicate_boss"] is False

    specialists = data["specialists"]
    assert [row["name"] for row in specialists] == EXPECTED_SPECIALISTS
    assert [row["order"] for row in specialists] == list(range(1, 8))

    for row in specialists:
        spec_path = ROOT / row["spec_file"]
        assert spec_path.is_file(), f"Missing spec file: {spec_path}"
        content = spec_path.read_text(encoding="utf-8")
        assert f"name: {row['name']}" in content
        assert "london-publisher" in content
        assert "중복 방지 키" in content
        assert "계정별 실패 격리" in content
        assert "추가 결제" in content


def test_london_agents_operating_principles_and_cost_lock():
    data = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    principles = data["operating_principles"]
    assert principles["per_account_failure_isolation"] is True
    assert principles["idempotency_dedup_key_required"] is True
    assert principles["query_remote_post_after_timeout_before_retry"] is True
    assert principles["no_duplicate_github_schedule_runners"] is True
    assert principles["youtube_private_first_unless_owner_approved"] is True
    assert principles["secrets_prohibited_in_logs_chat_git"] is True
    assert set(principles["post_publish_verification_required_fields"]) == {
        "url",
        "post_id_or_content_id",
        "publish_status",
        "featured_and_body_image",
        "image_alt",
    }

    model_policy = data["model_policy"]
    assert model_policy["cost_lock"] == "free_only"
    assert model_policy["allow_paid_upgrade_or_credits"] is False
    assert model_policy["allow_auto_paid_fallback"] is False


def test_setup_doc_references_boss_seven_specialists_and_safety_rules():
    assert SETUP_DOC_PATH.is_file()
    text = SETUP_DOC_PATH.read_text(encoding="utf-8")
    assert "london-publisher" in text
    for name in EXPECTED_SPECIALISTS:
        assert name in text
    for required_phrase in (
        "계정별 실패 격리",
        "중복 방지 키",
        "ALT",
        "Free-Only Cost Lock",
        "중복 구동 금지",
    ):
        assert required_phrase in text
