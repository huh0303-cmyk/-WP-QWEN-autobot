"""Read-only Instagram Login / Facebook Login route diagnostics; no secret output."""
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def query(url, token):
    try:
        req = urllib.request.Request(url, headers={'Authorization': 'Bearer '+token})
        with urllib.request.urlopen(req, timeout=25) as response:
            return json.loads(response.read()), {'http_status': response.status}
    except urllib.error.HTTPError as exc:
        try:
            error = json.loads(exc.read()).get('error', {})
        except Exception:
            error = {}
        return {}, {'http_status': exc.code, 'error_code': error.get('code'),
                    'error_subcode': error.get('error_subcode'), 'error_type': error.get('type')}
    except Exception as exc:
        return {}, {'request_error': type(exc).__name__}


def matches(payload, handle, configured_id=''):
    uid = str(payload.get('user_id') or payload.get('id') or '')
    return uid.isdigit() and (not configured_id or uid == configured_id) and str(payload.get('username','')).casefold() == handle.casefold()


def main():
    policy = json.loads((ROOT/'config/meta_12_account_daily_policy.json').read_text(encoding='utf-8'))
    rows = []
    for account in policy['accounts']:
        prefix = 'META_INSTAGRAM_'+account['key'].upper()
        token = os.getenv(prefix+'_ACCESS_TOKEN', '').strip()
        uid = os.getenv(prefix+'_USER_ID', '').strip()
        row = {'account_key': account['key'], 'expected_handle': account['instagram'], 'routes': []}
        if not token:
            row['status'] = 'MISSING_CREDENTIALS'
            rows.append(row)
            continue
        row['token_family_hint'] = 'facebook_style' if token.startswith('EAA') else ('instagram_style' if token.startswith('IG') else 'opaque')
        payload, result = query('https://graph.instagram.com/v25.0/me?fields=user_id,username', token)
        result.update(route='instagram_login', identity_verified=matches(payload, account['instagram'], uid))
        row['routes'].append(result)
        if uid.isdigit():
            payload, result = query(f'https://graph.facebook.com/v25.0/{uid}?fields=id,username', token)
        else:
            payload, result = query('https://graph.facebook.com/v25.0/me?fields=instagram_business_account{id,username}', token)
            payload = payload.get('instagram_business_account', {})
        result.update(route='facebook_login', identity_verified=matches(payload, account['instagram'], uid))
        row['routes'].append(result)
        row['status'] = 'IDENTITY_VERIFIED' if any(x['identity_verified'] for x in row['routes']) else 'NOT_VERIFIED'
        rows.append(row)
    report = {'publication_attempted': False, 'secret_mutation': False, 'targets': rows}
    path = ROOT/'reports/meta_instagram_routes.json'
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
