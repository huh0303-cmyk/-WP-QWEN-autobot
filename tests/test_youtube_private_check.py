import copy
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from automation_hub import youtube_private_check as check
from automation_hub.youtube_registry import load_channels
from automation_hub.youtube_release import upload_privacy_status, public_allowed

CHANNEL = next(c for c in load_channels() if c.channel_key == 'healing')


class Store:
    repo = 'huh0303-cmyk/-WP-QWEN-autobot'

    def __init__(self):
        self.state = {'channels': {}, 'private_checks': {}}
        self.writes = []

    def read(self):
        return copy.deepcopy(self.state), 'sha'

    def write(self, section, key, row):
        self.state[section][key] = copy.deepcopy(row)
        self.writes.append(copy.deepcopy(row))


def response(payload, ok=True):
    result = Mock(ok=ok)
    result.json.return_value = payload
    return result


def credentials(monkeypatch):
    for key in ('CLIENT_ID', 'CLIENT_SECRET', 'REFRESH_TOKEN'):
        monkeypatch.setenv('YOUTUBE_OAUTH_' + key + '_HEALING', 'test-only')


def test_refresh_token_never_falls_back_to_another_channel():
    env = {'YOUTUBE_OAUTH_' + k: 'test-only' for k in ('CLIENT_ID', 'CLIENT_SECRET', 'REFRESH_TOKEN')}
    with pytest.raises(check.CheckFailure, match='missing_credentials'):
        check.credentials_for(CHANNEL, env)


@pytest.mark.parametrize('ids', [[], ['UCwrong'], [CHANNEL.channel_id, 'UCother']])
def test_exact_identity_is_required_before_render(monkeypatch, ids):
    credentials(monkeypatch)
    http = Mock()
    http.post.return_value = response({'access_token': 'test-only', 'scope': next(iter(check.UPLOAD_SCOPES))})
    http.get.return_value = response({'items': [{'id': i} for i in ids]})
    with pytest.raises(check.CheckFailure, match='channel_identity_mismatch'):
        check.authenticate(CHANNEL, http)


def test_raw_oauth_error_is_never_exposed(monkeypatch):
    credentials(monkeypatch)
    http = Mock()
    http.post.return_value = response({'error': 'invalid_grant', 'error_description': 'SENSITIVE_TEST_MARKER'}, False)
    with pytest.raises(check.CheckFailure) as exc:
        check.authenticate(CHANNEL, http)
    assert str(exc.value) == 'invalid_grant'


def test_missing_upload_scope_blocks(monkeypatch):
    credentials(monkeypatch)
    http = Mock()
    http.post.return_value = response({'access_token': 'test-only', 'scope': 'https://www.googleapis.com/auth/youtube.readonly'})
    with pytest.raises(check.CheckFailure, match='upload_scope_unverified'):
        check.authenticate(CHANNEL, http)
    http.get.assert_not_called()


def setup_canary(monkeypatch):
    monkeypatch.setattr(check, 'authenticate', Mock(return_value={'Authorization': 'test-only'}))
    monkeypatch.setattr(check, 'render_diagnostic', Mock())
    monkeypatch.setattr(check, 'upload_private', Mock(return_value='abcdefghijk'))
    monkeypatch.setattr(check, 'verify_private', Mock())


def test_durable_marker_precedes_upload_and_verification(monkeypatch, tmp_path):
    setup_canary(monkeypatch)
    store = Store()

    def upload(*args):
        assert store.state['private_checks']['healing']['stage'] == 'upload_attempted'
        return 'abcdefghijk'

    check.upload_private.side_effect = upload
    result = check.check_channel(CHANNEL, store, canary=True, output=tmp_path / 'test.mp4')
    assert result['status'] == 'verified'
    assert result['privacy_status'] == 'private'
    assert result['processing_status'] == 'succeeded'
    assert store.writes[-2]['video_id'] == 'abcdefghijk'


def test_ambiguous_upload_cannot_retry_even_on_next_day(monkeypatch, tmp_path):
    setup_canary(monkeypatch)
    check.upload_private.side_effect = requests.Timeout('SENSITIVE_TEST_MARKER')
    store = Store()
    result = check.check_channel(CHANNEL, store, canary=True, output=tmp_path / 'test.mp4')
    assert result['status'] == 'reconciliation_required'
    assert 'SENSITIVE' not in str(result)
    store.state['private_checks']['healing']['publication_key'] = '2020-01-01:healing'
    repeated = check.check_channel(CHANNEL, store, canary=True, output=tmp_path / 'test.mp4')
    assert repeated['status'] == 'blocked'
    assert check.upload_private.call_count == 1
    assert store.state['private_checks']['healing']['status'] == 'reconciliation_required'


def test_post_upload_failure_preserves_video_id(monkeypatch, tmp_path):
    setup_canary(monkeypatch)
    check.verify_private.side_effect = check.CheckFailure('post_upload_api_rejected')
    store = Store()
    result = check.check_channel(CHANNEL, store, canary=True, output=tmp_path / 'test.mp4')
    assert result['video_id'] == 'abcdefghijk'
    assert result['status'] == 'reconciliation_required'
    assert store.state['private_checks']['healing']['video_id'] == 'abcdefghijk'


def test_dashboard_failure_before_upload_blocks_external_mutation(monkeypatch, tmp_path):
    setup_canary(monkeypatch)
    store = Store()
    original = store.write

    def fail(section, key, row):
        if row['stage'] == 'upload_attempted':
            raise check.CheckFailure('dashboard_write_failed')
        original(section, key, row)

    store.write = fail
    result = check.check_channel(CHANNEL, store, canary=True, output=tmp_path / 'test.mp4')
    assert result['status'] == 'blocked'
    check.upload_private.assert_not_called()


def test_failed_auth_never_renders_or_uploads(monkeypatch, tmp_path):
    setup_canary(monkeypatch)
    check.authenticate.side_effect = check.CheckFailure('invalid_grant')
    result = check.check_channel(CHANNEL, Store(), canary=True, output=tmp_path / 'test.mp4')
    assert result['error_code'] == 'invalid_grant'
    check.render_diagnostic.assert_not_called()
    check.upload_private.assert_not_called()


@pytest.mark.parametrize('privacy,channel', [('public', CHANNEL.channel_id), ('unlisted', CHANNEL.channel_id), ('private', 'UCwrong')])
def test_post_upload_wrong_channel_or_privacy_rejected(privacy, channel):
    http = Mock()
    http.get.return_value = response({'items': [{'id': 'abcdefghijk', 'snippet': {'channelId': channel},
        'status': {'privacyStatus': privacy}, 'processingDetails': {'processingStatus': 'succeeded'}}]})
    with pytest.raises(check.CheckFailure, match='post_upload_identity_or_privacy_mismatch'):
        check.verify_private(CHANNEL, 'abcdefghijk', {}, http)


def test_upload_timeout_is_not_retried(tmp_path):
    path = tmp_path / 'test.mp4'; path.write_bytes(b'diagnostic')
    http = Mock()
    http.post.return_value = response({})
    http.post.return_value.headers = {'Location': 'https://www.googleapis.com/test-session'}
    http.put.side_effect = requests.Timeout('SENSITIVE_TEST_MARKER')
    with pytest.raises(check.CheckFailure, match='upload_reconciliation_required'):
        check.upload_private(CHANNEL, path, {}, 'test', http)
    assert http.put.call_count == 1
    body = http.post.call_args.kwargs['json']
    assert body['status']['privacyStatus'] == 'private'


def test_private_override_cannot_become_public(monkeypatch):
    monkeypatch.setenv('YOUTUBE_PRIVATE_ONLY', '1')
    assert upload_privacy_status() == 'private'
    assert public_allowed() is False


def test_additional_language_audit_uses_existing_runtime_token_names():
    channels = check.language_audit_channels()
    assert len(channels) == 8
    assert len({c.channel_id for c in channels}) == 8
    assert {c.secret_profile for c in channels} == {'LANGUAGE_' + code for code in ['EN', 'ZH', 'VI', 'ES', 'FR', 'DE', 'IT', 'PT']}
    for channel in channels:
        fields = check.credentials_for(channel, {'YOUTUBE_OAUTH_CLIENT_ID': 'test-client',
            'YOUTUBE_OAUTH_CLIENT_SECRET': 'test-secret', 'YOUTUBE_OAUTH_REFRESH_TOKEN_' + channel.secret_profile: 'test-token'})
        assert fields['REFRESH_TOKEN'] == 'test-token'


def test_combined_audit_targets_cover_exactly_locked_23_channels():
    import json
    core = {c.channel_id for c in load_channels()}
    languages = {c.channel_id for c in check.language_audit_channels()}
    extra = {r['channel_id'] for r in json.loads((check.ROOT / 'docs/youtube_additional_auth_status.json').read_text())['channels']}
    master = json.loads((check.ROOT / 'config/YOUTUBE_23_CHANNEL_MASTER_LOCK_2026-09-27.json').read_text(encoding='utf-8'))
    locked = {r['channel_id'] for rows in master['groups'].values() for r in rows}
    assert len(core) + len(languages) + len(extra) == 23
    assert core | languages | extra == locked


def test_supplementary_checks_use_isolated_existing_profiles():
    channels = check.supplementary_audit_channels()
    assert {c.secret_profile for c in channels} == {'LANGUAGE_KO', 'LANGUAGE_JA', 'SHOPPING_SEOUL_JISOO1'}
    assert len({c.channel_id for c in channels}) == 3


def test_unverified_public_lookup_cannot_override_identity():
    assert check.current_public_identity('UCtNLZO07Oh3UnXPI2CjOgNg') == {}
    assert check.current_public_identity('UCwrong') == {}
