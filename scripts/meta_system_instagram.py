"""Read-only discovery for the existing approved Business system-user credential.

Never changes account assignments or returns Page tokens. Exact identity checks
in the publisher remain mandatory even when an ID comes from the frozen lock.
"""
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

FB_BASE = 'https://graph.facebook.com/v25.0'
LOCK = Path(__file__).resolve().parents[1] / 'config/SNS_SIX_BRAND_IDENTITY_LOCK_2026-11-21.json'


def system_token():
    return os.environ.get('META_SYSTEM_USER_TOKEN', '').strip()


def known_ids():
    data = json.loads(LOCK.read_text(encoding='utf-8'))
    return {b['instagram']['handle'].lower(): str(b['instagram']['profile_id'])
            for b in data['brands'] if b.get('instagram', {}).get('profile_id')}


def instagram_ids(token):
    request = urllib.request.Request(
        FB_BASE + '/me/accounts?fields=instagram_business_account%7Bid%2Cusername%7D&limit=100',
        headers={'Authorization': 'Bearer ' + token})
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            data = json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as error:
        raise RuntimeError('Meta account discovery HTTP ' + str(error.code)) from None
    except Exception as error:
        raise RuntimeError('Meta account discovery failed: ' + type(error).__name__) from None
    return {str(ig['username']).lower(): str(ig['id'])
            for page in data.get('data', [])
            if (ig := page.get('instagram_business_account') or {}).get('id') and ig.get('username')}
