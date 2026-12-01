"""Loopback-only, owner-driven OAuth recovery for two exact locked channels.

Credentials stay in memory and gh stdin; only sanitized receipts reach disk.
The OAuth app name is not the destination channel. Never write Journal secrets.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import secrets
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from scripts.interactive_oauth_refresh import (
    CLIENT_CONFIG_PATH, REPO, ROOT, SCOPES, authorization_targets,
    save_verified_credentials,
)

TARGETS = {
    'nasa': ('UCtNLZO07Oh3UnXPI2CjOgNg', 'NASA_SPACE_TIMES', 'NASA_XFILES — Space knowledge'),
    'shopping': ('UCAizx0tPkRSol8sIhanN_QQ', 'SHOPPING_SEOUL_JISOO1', 'Seoul_Jisoo1 — Shopping'),
}
NASA_CLIENT_CONFIG_PATH = Path.home() / 'Downloads/korea365-nasa-space-oauth-client.json'


def client_config_for_target(key, shared_config):
    if key != 'nasa':
        return shared_config
    if not NASA_CLIENT_CONFIG_PATH.is_file():
        raise ValueError('nasa_dedicated_application_not_configured')
    dedicated = json.loads(NASA_CLIENT_CONFIG_PATH.read_text(encoding='utf-8'))
    installed = dedicated.get('installed', {})
    shared = shared_config.get('installed', {})
    if (not installed.get('client_id') or not installed.get('project_id')
            or installed.get('client_id') == shared.get('client_id')
            or installed.get('project_id') == shared.get('project_id')):
        raise ValueError('nasa_requires_separate_oauth_application_project')
    return dedicated


def secret_metadata(environment=None):
    args = ['gh', 'secret', 'list', '--repo', REPO, '--json', 'name,updatedAt']
    if environment:
        args += ['--env', environment]
    result = subprocess.run(args, capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise RuntimeError('secret_metadata_unavailable')
    return {r['name']: r['updatedAt'] for r in json.loads(result.stdout)}


def journal_metadata():
    return {scope: {k: v for k, v in secret_metadata(env).items() if 'SEOUL_JOURNAL' in k}
            for scope, env in [('repository', None), ('environment', 'youtube-channels')]}


def verify_and_save(key, creds):
    from google.auth.transport.requests import Request
    channel = authorization_targets()[key]
    expected_id, profile, _ = TARGETS[key]
    if channel.channel_id != expected_id or channel.secret_profile != profile:
        raise RuntimeError('locked_mapping_mismatch')
    if not creds.refresh_token:
        raise RuntimeError('missing_refresh_token_no_secrets_saved')
    # Prove the new refresh token works before any secret write.
    creds.refresh(Request())
    save_verified_credentials(channel, creds)
    metadata = secret_metadata('youtube-channels')
    names = [f'YOUTUBE_OAUTH_{suffix}_{profile}'
             for suffix in ('CLIENT_ID', 'CLIENT_SECRET', 'REFRESH_TOKEN')]
    if not all(name in metadata for name in names):
        raise RuntimeError('secret_metadata_incomplete_check_partial_update')
    return {'channel_key': key, 'channel_id': expected_id, 'status': 'verified_and_saved',
            'refresh_verified': True, 'environment': 'youtube-channels',
            'secrets': {name: metadata[name] for name in names},
            'checked_at': dt.datetime.now(dt.timezone.utc).isoformat()}


class Recovery:
    def __init__(self):
        self.config = json.loads(CLIENT_CONFIG_PATH.read_text(encoding='utf-8'))
        if 'installed' not in self.config:
            raise RuntimeError('installed_client_required')
        self.journal_before = journal_metadata()
        self.pending = None
        self.lock = threading.RLock()
        self.receipts = {key: {'channel_key': key, 'channel_id': row[0], 'status': 'awaiting_authorization'}
                         for key, row in TARGETS.items()}
        self.output = ROOT / '.local/youtube-oauth-8085-status.json'
        self.output.parent.mkdir(exist_ok=True)
        self.persist()

    def persist(self):
        self.output.write_text(json.dumps(self.receipts, indent=2), encoding='utf-8')

    def begin(self, key):
        from google_auth_oauthlib.flow import InstalledAppFlow
        if key not in TARGETS:
            raise ValueError('unsupported_target')
        if any(row['status'] == 'verifying' for row in self.receipts.values()):
            raise ValueError('verification_in_progress')
        flow = InstalledAppFlow.from_client_config(client_config_for_target(key, self.config), scopes=SCOPES)
        flow.redirect_uri = 'http://localhost:8085/callback'
        url, state = flow.authorization_url(access_type='offline', prompt='consent select_account',
                                            login_hint='huh0303@gmail.com')
        self.pending = {'key': key, 'flow': flow, 'state': state, 'started': time.monotonic()}
        self.receipts[key]['status'] = 'owner_consent_pending'
        self.persist()
        return url

    def accept(self, query):
        pending = self.pending
        state = query.get('state', [''])[0]
        if not pending or not secrets.compare_digest(state, pending['state']) or time.monotonic() - pending['started'] > 1800:
            return False
        self.pending = None  # consume state once, before code exchange
        key = pending['key']
        self.receipts[key]['status'] = 'verifying'
        self.persist()
        threading.Thread(target=self.finish, args=(pending, query), daemon=True).start()
        return True

    def finish(self, pending, query):
        key = pending['key']
        try:
            if query.get('error') or not query.get('code'):
                raise RuntimeError('owner_authorization_incomplete')
            pending['flow'].fetch_token(code=query['code'][0])
            receipt = verify_and_save(key, pending['flow'].credentials)
            receipt['journal_secret_metadata_unchanged'] = self.journal_before == journal_metadata()
            self.receipts[key] = receipt
        except Exception as exc:
            safe = str(exc)
            allowed = {'owner_authorization_incomplete', 'locked_mapping_mismatch',
                       'missing_refresh_token_no_secrets_saved', 'channel_identity_mismatch_no_secrets_saved',
                       'github_secret_write_failed_check_partial_update', 'secret_metadata_unavailable',
                       'secret_metadata_incomplete_check_partial_update'}
            self.receipts[key] = {'channel_key': key, 'channel_id': TARGETS[key][0], 'status': 'blocked',
                                  'error_code': safe if safe in allowed or safe.startswith('channel_identity_api_rejected_') else type(exc).__name__}
        self.persist()
        print(json.dumps(self.receipts[key]), flush=True)


def handler(recovery):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # never log callback query, authorization code or state

        def respond(self, body, status=200, mime='text/html; charset=utf-8'):
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.end_headers()
            self.wfile.write(body.encode('utf-8'))

        def do_GET(self):
            parsed = urlparse(self.path)
            if self.headers.get('Host', '') not in {'localhost:8085', '127.0.0.1:8085'}:
                return self.respond('Invalid host', 400)
            if parsed.path == '/status':
                return self.respond(json.dumps(recovery.receipts), mime='application/json')
            if parsed.path.startswith('/authorize/'):
                try:
                    with recovery.lock:
                        url = recovery.begin(parsed.path.rsplit('/', 1)[-1])
                except ValueError:
                    return self.respond('Unsupported target or verification in progress', 409)
                self.send_response(302)
                self.send_header('Location', url)
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                return
            if parsed.path == '/callback':
                with recovery.lock:
                    accepted = recovery.accept(parse_qs(parsed.query))
                return self.respond('<script>history.replaceState(null,"","/oauth-received");location.replace("/");</script>Authorization received; verifying exact channel.' if accepted else 'Invalid or expired authorization state.', 200 if accepted else 400)
            if parsed.path not in {'/', '/oauth-received'}:
                return self.respond('Not found', 404)
            rows = ''.join(f'<section><h2>{html.escape(label)}</h2><p>{channel_id}</p><p>{html.escape(recovery.receipts[key]["status"])}</p><a href="/authorize/{key}">Authorize {html.escape(label)}</a></section>' for key, (channel_id, _, label) in TARGETS.items())
            self.respond('<!doctype html><meta charset="utf-8"><title>Korea365 Channel Authorization</title><style>body{font:20px system-ui;max-width:850px;margin:60px auto}section{padding:20px;border:1px solid #bbb;margin:20px 0}a{display:inline-block;padding:12px;background:#1357a6;color:white}</style><h1>YouTube channel authorization</h1><p>NASA requires its own OAuth application. Existing SEOUL JOURNAL credentials are preserved.</p>' + rows + '<p><a href="/">Refresh verification status</a></p>')
    return Handler


if __name__ == '__main__':
    recovery = Recovery()
    with ThreadingHTTPServer(('127.0.0.1', 8085), handler(recovery)) as server:
        print('OAUTH_SERVER_READY http://localhost:8085 targets=nasa,shopping', flush=True)
        server.serve_forever()
