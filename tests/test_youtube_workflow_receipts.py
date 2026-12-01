import json
from unittest.mock import Mock, patch

import pytest

from automation_hub.github_youtube_dispatch import dispatch_youtube_job
from automation_hub.youtube_upload_receipt import preserve_pending_upload


def test_pending_video_id_is_preserved_without_claiming_verification(tmp_path):
    path = tmp_path / 'receipt.json'
    preserve_pending_upload(path, 'healing', 'abcdefghijk', 'private')
    row = json.loads(path.read_text())
    assert row['video_id'] == 'abcdefghijk'
    assert row['post_upload_verified'] is False
    assert row['status'] == 'reconciliation_required'
    assert not path.with_suffix('.tmp').exists()


def test_invalid_video_id_is_not_a_receipt(tmp_path):
    path = tmp_path / 'receipt.json'
    with pytest.raises(RuntimeError):
        preserve_pending_upload(path, 'healing', 'invalid', 'private')
    assert not path.exists()


def test_existing_dashboard_call_signature_dispatches_private(monkeypatch):
    monkeypatch.setenv('GH_DISPATCH_TOKEN', 'test-only')
    with patch('automation_hub.github_youtube_dispatch.requests.post', return_value=Mock(status_code=204)) as post:
        dispatch_youtube_job('healing', 'Healing', 'youtube_healing', run_now=True)
    inputs = post.call_args.kwargs['json']['inputs']
    assert inputs['upload_privacy'] == 'private'


def test_dispatch_http_body_never_leaks_in_error(monkeypatch):
    monkeypatch.setenv('GH_DISPATCH_TOKEN', 'test-only')
    with patch('automation_hub.github_youtube_dispatch.requests.post', return_value=Mock(status_code=422, text='SENSITIVE_TEST_MARKER')):
        with pytest.raises(RuntimeError) as exc:
            dispatch_youtube_job('healing')
    assert 'SENSITIVE_TEST_MARKER' not in str(exc.value)
