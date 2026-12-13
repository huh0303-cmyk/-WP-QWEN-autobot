import sys
from pathlib import Path
from unittest.mock import patch
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import meta_12_publisher as pub
import meta_system_instagram as system


def test_existing_system_credential_is_instagram_only(monkeypatch):
    monkeypatch.setenv('META_SYSTEM_USER_TOKEN', 'system-secret')
    monkeypatch.setenv('META_THREADS_KOREAN_SOS1_ACCESS_TOKEN', 'threads-secret')
    found, _ = pub.credentials()
    assert found['instagram', 'korean_sos1'][0] == 'system-secret'
    assert found['threads', 'korean_sos1'][0] == 'threads-secret'


@pytest.mark.parametrize('payload', [
    {'id': '42', 'username': 'seoul_journal1'},
    {'id': '99', 'username': 'korean_sos1'},
])
def test_system_route_rejects_other_handle_or_configured_id(monkeypatch, payload):
    monkeypatch.setenv('META_SYSTEM_USER_TOKEN', 'system-secret')
    with patch.object(pub, 'api', return_value=payload) as api:
        with pytest.raises(ValueError, match='identity mismatch'):
            pub.authenticated_identity('instagram', 'system-secret', '42', 'korean_sos1', {'korean_sos1': '42'})
        assert api.call_args.args[0].startswith(system.FB_BASE + '/42?')


def test_recorded_id_is_live_verified_before_use(monkeypatch):
    monkeypatch.setenv('META_SYSTEM_USER_TOKEN', 'system-secret')
    with patch.object(pub, 'known_ids', return_value={'chinese.sos1': '42'}), patch.object(pub, 'api', return_value={'id': '42', 'username': 'chinese.sos1'}) as api:
        assert pub.authenticated_identity('instagram', 'system-secret', '', 'chinese.sos1', {}) == '42'
        assert api.call_args.args[0].startswith(system.FB_BASE + '/42?')


def test_threads_keeps_its_own_route(monkeypatch):
    monkeypatch.setenv('META_SYSTEM_USER_TOKEN', 'system-secret')
    with patch.object(pub, 'api', return_value={'id': '42', 'username': 'english_sos1'}) as api:
        assert pub.authenticated_identity('threads', 'threads-secret', '', 'english_sos1', {}) == '42'
        assert api.call_args.args[0].startswith('https://graph.threads.net/')
        assert api.call_args.args[1] == 'threads-secret'


def test_discovery_error_does_not_reveal_sensitive_response():
    import io
    from urllib.error import HTTPError
    error = HTTPError('https://graph.facebook.com', 401, 'secret-message', {}, io.BytesIO(b'credential-value'))
    with patch.object(system.urllib.request, 'urlopen', side_effect=error):
        with pytest.raises(RuntimeError) as caught:
            system.instagram_ids('system-secret')
        assert str(caught.value) == 'Meta account discovery HTTP 401'
