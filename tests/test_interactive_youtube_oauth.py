from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from automation_hub.youtube_registry import load_channels
from scripts.interactive_oauth_refresh import save_verified_credentials

CHANNEL = next(c for c in load_channels() if c.channel_key == 'history')
CREDS = SimpleNamespace(client_id='test-client', client_secret='test-secret', refresh_token='test-token')


def test_wrong_channel_never_updates_any_secret():
    service = Mock()
    service.channels.return_value.list.return_value.execute.return_value = {'items': [{'id': 'UCwrong'}]}
    with patch('googleapiclient.discovery.build', return_value=service), patch('scripts.interactive_oauth_refresh.subprocess.run') as run:
        with pytest.raises(RuntimeError, match='channel_identity_mismatch_no_secrets_saved'):
            save_verified_credentials(CHANNEL, CREDS)
    run.assert_not_called()


def test_exact_identity_updates_matching_client_and_token_in_existing_environment():
    service = Mock()
    service.channels.return_value.list.return_value.execute.return_value = {'items': [{'id': CHANNEL.channel_id}]}
    with patch('googleapiclient.discovery.build', return_value=service), patch('scripts.interactive_oauth_refresh.subprocess.run', return_value=SimpleNamespace(returncode=0)) as run:
        assert save_verified_credentials(CHANNEL, CREDS) == CHANNEL.channel_id
    assert len(run.call_args_list) == 3
    for call, value in zip(run.call_args_list, ['test-client', 'test-secret', 'test-token']):
        args = call.args[0]
        assert '--env' in args and 'youtube-channels' in args
        assert value not in args
        assert call.kwargs['input'] == value


def test_unknown_identity_never_updates_secrets():
    service = Mock()
    service.channels.return_value.list.return_value.execute.return_value = {'items': []}
    with patch('googleapiclient.discovery.build', return_value=service), patch('scripts.interactive_oauth_refresh.subprocess.run') as run:
        with pytest.raises(RuntimeError):
            save_verified_credentials(CHANNEL, CREDS)
    run.assert_not_called()
