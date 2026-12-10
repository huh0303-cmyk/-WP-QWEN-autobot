from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from automation_hub.youtube_registry import load_channels
from scripts.interactive_oauth_refresh import save_verified_credentials, authorization_targets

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


def test_language_and_shopping_targets_use_locked_ids_and_separate_profiles():
    targets = authorization_targets()
    assert len(targets) == 26
    assert targets['ko'].channel_id == 'UCdA24IuR-JE7qButWv5jLqA'
    assert targets['ko'].secret_profile == 'LANGUAGE_KO'
    assert targets['ko'].secret_alias_profiles == ['SEOUL_TOPIK']
    assert targets['shopping'].secret_profile == 'SHOPPING_SEOUL_JISOO1'
    assert 'science' not in targets


def test_language_repair_updates_both_supported_profile_names_using_stdin():
    channel = authorization_targets()['fr']
    service = Mock()
    service.channels.return_value.list.return_value.execute.return_value = {'items': [{'id': channel.channel_id}]}
    with patch('googleapiclient.discovery.build', return_value=service), patch('scripts.interactive_oauth_refresh.subprocess.run', return_value=SimpleNamespace(returncode=0)) as run:
        save_verified_credentials(channel, CREDS)
    assert len(run.call_args_list) == 6
    assert run.call_args_list[0].args[0][3] == 'YOUTUBE_OAUTH_CLIENT_ID_LANGUAGE_FR'
    assert run.call_args_list[3].args[0][3] == 'YOUTUBE_OAUTH_CLIENT_ID_FRENCH_SOS'


def test_identity_http_errors_expose_only_safe_reason_and_save_nothing():
    from googleapiclient.errors import HttpError
    service = Mock()
    service.channels.return_value.list.return_value.execute.side_effect = HttpError(
        SimpleNamespace(status=403, reason='Forbidden'),
        b'{"error":{"errors":[{"reason":"insufficientPermissions"}],"message":"SENSITIVE_TEST_MARKER"}}')
    with patch('googleapiclient.discovery.build', return_value=service), patch('scripts.interactive_oauth_refresh.subprocess.run') as run:
        with pytest.raises(RuntimeError, match='channel_identity_api_rejected_insufficientPermissions') as exc:
            save_verified_credentials(CHANNEL, CREDS)
    assert 'SENSITIVE' not in str(exc.value)
    run.assert_not_called()


def test_token_only_channels_are_authorizable_with_own_profiles_and_not_published():
    targets = authorization_targets()
    assert targets['klife'].channel_id == 'UCH1NozWpSV5fHiEK3hAhhgA'
    assert targets['kbeauty'].secret_profile == 'KBEAUTY365'
    assert targets['globalpick'].secret_alias_profiles == []
    published = {c.channel_key for c in load_channels()}
    assert not {'globalpick', 'klife', 'khealth', 'ktrip', 'kbeauty'} & published
    ids = [t.channel_id for t in targets.values()]
    assert len(ids) == len(set(ids))


def test_token_only_channel_secrets_go_to_second_environment():
    channel = authorization_targets()['klife']
    service = Mock()
    service.channels.return_value.list.return_value.execute.return_value = {'items': [{'id': channel.channel_id}]}
    with patch('googleapiclient.discovery.build', return_value=service), patch('scripts.interactive_oauth_refresh.subprocess.run', return_value=SimpleNamespace(returncode=0)) as run:
        save_verified_credentials(channel, CREDS)
    assert len(run.call_args_list) == 3
    for call in run.call_args_list:
        args = call.args[0]
        assert args[args.index('--env') + 1] == 'youtube-channels-2'
        assert args[3].endswith('_KLIFE365')


def test_shopping_reissue_goes_to_second_environment_and_others_stay():
    targets = authorization_targets()
    assert targets['shopping'].secret_environment == 'youtube-channels-2'
    assert getattr(targets['fr'], 'secret_environment', 'youtube-channels') == 'youtube-channels'
    assert getattr(targets['history'], 'secret_environment', 'youtube-channels') == 'youtube-channels'
