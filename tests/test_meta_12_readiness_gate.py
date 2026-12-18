"""Known blocked destinations must skip, not fail the scheduled workflow."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import meta_12_publisher as pub

KST = timezone(timedelta(hours=9))


def test_known_blocked_reasons():
    assert pub.known_blocked_reason('Meta API HTTP 401') == 'token_invalid_or_expired'
    assert pub.known_blocked_reason('identity mismatch') == 'identity_mismatch'
    assert pub.known_blocked_reason(
        'source-backed reviewed queue item required') == 'reviewed_queue_missing'
    assert pub.known_blocked_reason('missing_token') == 'missing_token'


def test_unexpected_errors_still_fail():
    assert pub.known_blocked_reason('Duplicate content blocked') is None
    assert pub.known_blocked_reason('Meta API HTTP 500') is None


def test_destination_ready_requires_identity_and_write_scope():
    assert pub.destination_ready(
        {'identity_verified': True, 'write_scope_verified': True})
    assert not pub.destination_ready(
        {'identity_verified': True, 'write_scope_verified': False})
    assert not pub.destination_ready(None)


def test_token_health_warnings_flag_renewal_and_stale_readiness():
    by = {('threads', 'english_sos1'):
          {'current_readiness': 'BLOCKED: Meta API HTTP 401'},
          ('instagram', 'korean_sos1'):
          {'current_readiness': 'PUBLICATION_VERIFIED'}}
    now = datetime(2026, 12, 16, tzinfo=KST)
    warnings = pub.token_health_warnings(by, '2026-12-01T00:00:00+09:00', now)
    assert any(w.startswith('TOKEN_RENEWAL_NEEDED') and 'threads:english_sos1' in w
               for w in warnings)
    assert any(w.startswith('READINESS_STALE') for w in warnings)


def test_report_counts_only_unexpected_failures(tmp_path, monkeypatch):
    monkeypatch.setattr(pub, 'ROOT', tmp_path)
    monkeypatch.delenv('GITHUB_STEP_SUMMARY', raising=False)
    outcomes = [
        {'slot_id': 'a', 'status': 'SKIPPED_BLOCKED', 'reason': 'missing_token'},
        {'slot_id': 'b', 'status': 'PUBLISHED'},
    ]
    report = pub.save_run_report(datetime.now(KST), 'due', outcomes, ['W'])
    assert report['failed'] == 0
    assert report['skipped_blocked'] == 1
    assert report['warnings'] == ['W']
