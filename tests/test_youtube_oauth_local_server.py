from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from scripts.youtube_oauth_local_server import Recovery, TARGETS, verify_and_save, client_config_for_target


def test_locked_mapping_rejects_other_profile_before_refresh_or_write():
    creds = Mock()
    with patch('scripts.youtube_oauth_local_server.authorization_targets', return_value={'nasa': SimpleNamespace(channel_id=TARGETS['nasa'][0], secret_profile='SEOUL_JOURNAL')}), patch('scripts.youtube_oauth_local_server.save_verified_credentials') as save:
        with pytest.raises(RuntimeError, match='locked_mapping_mismatch'):
            verify_and_save('nasa', creds)
    creds.refresh.assert_not_called()
    save.assert_not_called()


def test_refresh_failure_cannot_write_credentials():
    creds = Mock(refresh_token='test-only')
    creds.refresh.side_effect = RuntimeError('refresh_rejected')
    with patch('scripts.youtube_oauth_local_server.save_verified_credentials') as save:
        with pytest.raises(RuntimeError, match='refresh_rejected'):
            verify_and_save('nasa', creds)
    save.assert_not_called()


def test_callback_invalid_state_and_replay_cannot_start_exchange():
    recovery = Recovery.__new__(Recovery)
    recovery.pending = {'key': 'nasa', 'state': 'expected', 'started': __import__('time').monotonic()}
    recovery.receipts = {'nasa': {}}
    recovery.persist = Mock()
    with patch('scripts.youtube_oauth_local_server.threading.Thread') as thread:
        assert not recovery.accept({'state': ['wrong'], 'code': ['private-code']})
        thread.assert_not_called()
        assert recovery.accept({'state': ['expected'], 'code': ['private-code']})
        assert not recovery.accept({'state': ['expected'], 'code': ['private-code']})
        assert thread.call_count == 1


def test_callback_exception_body_never_reaches_receipt():
    recovery = Recovery.__new__(Recovery)
    recovery.receipts = {}
    recovery.persist = Mock()
    flow = Mock()
    flow.fetch_token.side_effect = RuntimeError('SENSITIVE_TOKEN_MARKER')
    recovery.finish({'key': 'nasa', 'flow': flow}, {'code': ['private-code']})
    assert recovery.receipts['nasa']['error_code'] == 'RuntimeError'
    assert 'SENSITIVE' not in str(recovery.receipts)


def test_nasa_cannot_fall_back_to_shared_journal_app(tmp_path):
    with patch('scripts.youtube_oauth_local_server.NASA_CLIENT_CONFIG_PATH', tmp_path / 'absent.json'):
        with pytest.raises(ValueError, match='dedicated_application_not_configured'):
            client_config_for_target('nasa', {'installed': {'client_id': 'shared', 'project_id': 'journal'}})


def test_separate_client_in_same_journal_project_is_rejected(tmp_path):
    import json
    path = tmp_path / 'client.json'
    path.write_text(json.dumps({'installed': {'client_id': 'different-client', 'project_id': 'journal'}}))
    with patch('scripts.youtube_oauth_local_server.NASA_CLIENT_CONFIG_PATH', path):
        with pytest.raises(ValueError, match='separate_oauth_application_project'):
            client_config_for_target('nasa', {'installed': {'client_id': 'shared', 'project_id': 'journal'}})
