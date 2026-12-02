import io
import json
import urllib.error
from scripts import meta_instagram_route_preflight as route


def test_identity_requires_both_exact_account_and_configured_id():
    assert route.matches({'id':'123','username':'korean_sos1'}, 'korean_sos1', '123')
    assert not route.matches({'id':'123','username':'seoul_journal1'}, 'korean_sos1', '123')
    assert not route.matches({'id':'456','username':'korean_sos1'}, 'korean_sos1', '123')


def test_read_only_errors_keep_codes_and_drop_body_token(monkeypatch):
    def fail(request, timeout):
        assert request.get_method() == 'GET'
        assert 'test-only-token' not in request.full_url
        raise urllib.error.HTTPError(request.full_url,401,'Unauthorized',{},
            io.BytesIO(b'{"error":{"code":190,"error_subcode":463,"type":"OAuthException","message":"test-only-token"}}'))
    monkeypatch.setattr(route.urllib.request,'urlopen',fail)
    payload, result = route.query('https://graph.instagram.com/v25.0/me','test-only-token')
    assert payload == {}
    assert result['error_code'] == 190 and result['error_subcode'] == 463
    assert 'test-only-token' not in json.dumps(result)
