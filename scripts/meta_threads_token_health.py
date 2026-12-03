"""Exact-account Threads health and encrypted long-token renewal. Never publishes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[1]
REPO = 'huh0303-cmyk/-WP-QWEN-autobot'
ENVIRONMENT = 'META-SOCIAL'
GRAPH = 'https://graph.threads.com'
STATE = ROOT / 'docs/meta_threads_token_health.json'
ACCOUNTS = ('english_sos1', 'japanese_sos1', 'chinese_sos1', 'korean_sos1', 'seoul_jisoo1', 'seoul_journal1')


class HealthError(RuntimeError):
    pass


def request_json(url, token):
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token,
        'Accept': 'application/json', 'User-Agent': 'Korea365-ThreadsTokenHealth/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        raise HealthError('HTTP_' + str(exc.code)) from None
    except Exception:
        # Never include exception URLs, bodies, headers or tokens.
        raise HealthError('REQUEST_OR_JSON_FAILED') from None


def identity(token, handle, expected_id=''):
    data = request_json(GRAPH + '/v1.0/me?fields=id,username', token)
    uid = str(data.get('id', ''))
    if not uid.isdigit() or str(data.get('username', '')).casefold() != handle.casefold():
        raise HealthError('IDENTITY_MISMATCH')
    if expected_id and uid != expected_id:
        raise HealthError('CONFIGURED_ID_MISMATCH')
    return uid


def secret_updated_at(name, admin):
    url = 'https://api.github.com/repos/' + REPO + '/environments/' + ENVIRONMENT + '/secrets/' + name
    data = request_json(url, admin)  # GitHub returns metadata, never the secret value.
    try:
        result = datetime.fromisoformat(data['updated_at'].replace('Z', '+00:00'))
        if result.tzinfo is None:
            raise ValueError()
        return result
    except (KeyError, TypeError, ValueError):
        raise HealthError('SECRET_AGE_UNAVAILABLE') from None


def mask(token):
    if os.getenv('GITHUB_ACTIONS') == 'true':
        # Runner masking protocol only, never a diagnostic token print.
        escaped = token.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
        print('::add-mask::' + escaped, flush=True)


def save_secret(name, token, admin):
    try:
        result = subprocess.run(['gh', 'secret', 'set', name, '--env', ENVIRONMENT,
            '--repo', REPO], input=token, text=True, capture_output=True,
            env={**os.environ, 'GH_TOKEN': admin}, timeout=45)
    except Exception:
        raise HealthError('ENCRYPTED_SECRET_SAVE_FAILED') from None
    if result.returncode:
        raise HealthError('ENCRYPTED_SECRET_SAVE_FAILED')


def check_account(key, now, renew=False):
    prefix = 'META_THREADS_' + key.upper()
    name = prefix + '_ACCESS_TOKEN'
    token = os.getenv(name, '').strip()
    handle = 'chinese.sos1' if key == 'chinese_sos1' else key
    row = {'account_key': key, 'expected_handle': handle, 'checked_at': now.isoformat(),
        'identity_verified': False, 'renewal': 'NOT_ATTEMPTED', 'publication_attempted': False}
    if not token:
        return dict(row, status='MISSING_CREDENTIALS')
    try:
        uid = identity(token, handle, os.getenv(prefix + '_USER_ID', '').strip())
        row.update(identity_verified=True, resolved_user_id=uid)
    except HealthError as exc:
        return dict(row, status='AUTH_OR_IDENTITY_FAILED', error=str(exc))
    if not renew:
        return dict(row, status='IDENTITY_VERIFIED')
    admin = os.getenv('THREADS_SECRET_MAINTENANCE_TOKEN', '').strip()
    if not admin:
        return dict(row, status='MAINTENANCE_FAILED', renewal='ADMIN_CREDENTIAL_REQUIRED')
    try:
        updated = secret_updated_at(name, admin)
        row['secret_updated_at'] = updated.isoformat()
        age = now - updated
        if age < timedelta(0):
            raise HealthError('SECRET_AGE_IN_FUTURE')
        if age < timedelta(hours=24):
            return dict(row, status='IDENTITY_VERIFIED', renewal='SKIP_YOUNGER_THAN_24H')
        if age < timedelta(days=7):
            return dict(row, status='IDENTITY_VERIFIED', renewal='NOT_DUE')
        # Still passing /me after seven days excludes a one-hour short token.
        params = urllib.parse.urlencode({'grant_type': 'th_refresh_token', 'access_token': token})
        refreshed = request_json(GRAPH + '/refresh_access_token?' + params, token)
        new_token = refreshed.get('access_token', '')
        lifetime = refreshed.get('expires_in')
        if not isinstance(new_token, str) or not new_token or type(lifetime) is not int or lifetime <= 0:
            raise HealthError('INVALID_REFRESH_RESPONSE')
        mask(new_token)
        identity(new_token, handle, uid)
        # Refuse to overwrite a token manually replaced since the job began.
        if secret_updated_at(name, admin) != updated:
            raise HealthError('CONCURRENT_SECRET_CHANGE')
        save_secret(name, new_token, admin)
        return dict(row, status='REFRESHED_AND_SAVED', renewal='REFRESHED_AND_SAVED',
            last_refreshed_at=now.isoformat(), expires_at=(now + timedelta(seconds=lifetime)).isoformat())
    except HealthError as exc:
        return dict(row, status='MAINTENANCE_FAILED', renewal='NOT_CONFIRMED_SAVED', error=str(exc))
    except Exception:
        return dict(row, status='MAINTENANCE_FAILED', renewal='NOT_CONFIRMED_SAVED', error='UNEXPECTED_FAILURE')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--renew', action='store_true')
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    previous = {}
    if STATE.exists():
        try:
            previous = {r['account_key']: r for r in json.loads(STATE.read_text(encoding='utf-8')).get('accounts', [])}
        except (ValueError, KeyError, TypeError):
            pass
    rows = [check_account(key, now, args.renew) for key in ACCOUNTS]
    for row in rows:
        old = previous.get(row['account_key'], {})
        if old.get('resolved_user_id') == row.get('resolved_user_id'):
            for field in ('last_refreshed_at', 'expires_at'):
                if field not in row and field in old:
                    row[field] = old[field]
    report = {'checked_at': now.isoformat(), 'publication_attempted': False,
        'write_scope': 'NOT_CHECKED', 'renew_requested': args.renew, 'accounts': rows}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))
    summary = os.getenv('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as output:
            output.write('## Threads token health (no publishing)\n\n')
            output.writelines('- @' + r['expected_handle'] + ': ' + r['status'] + ' / ' + r['renewal'] + '\n' for r in rows)
    if any(r['status'] not in ('IDENTITY_VERIFIED', 'REFRESHED_AND_SAVED') for r in rows):
        raise SystemExit('THREADS_HEALTH_INCOMPLETE: see per-account diagnostic status; no posts attempted')


if __name__ == '__main__':
    main()
