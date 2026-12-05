"""Read-only per-destination TikTok identity and posting-scope check; no uploads."""
import json
import os
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]


def inspect(expected_handle, token, session=requests):
    row = {'expected_handle': expected_handle, 'publication_attempted': False}
    if not token:
        return dict(row, status='MISSING_ACCESS_TOKEN')
    try:
        response = session.post('https://open.tiktokapis.com/v2/post/publish/creator_info/query/',
                                headers={'Authorization': 'Bearer '+token, 'Content-Type': 'application/json'},
                                timeout=25)
        payload = response.json()
        code = (payload.get('error') or {}).get('code')
        row.update(http_status=response.status_code, error_code=code)
        if response.status_code != 200 or code != 'ok':
            return dict(row, status='TOKEN_OR_POSTING_SCOPE_REJECTED')
        data = payload.get('data') or {}
        row['resolved_handle'] = data.get('creator_username')
        row['privacy_level_options'] = data.get('privacy_level_options', [])
        if str(row['resolved_handle']).lstrip('@').casefold() != expected_handle.lstrip('@').casefold():
            return dict(row, status='IDENTITY_MISMATCH')
        return dict(row, status='IDENTITY_AND_POSTING_SCOPE_VERIFIED',
                    public_privacy_available='PUBLIC_TO_EVERYONE' in row['privacy_level_options'])
    except (requests.RequestException, ValueError, TypeError):
        return dict(row, status='REQUEST_FAILED')


def main():
    master = json.loads((ROOT/'config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json').read_text(encoding='utf-8'))
    mapping = {'korean_sos': 'TIKTOK_ACCESS_TOKEN', 'english_sos': 'TIKTOK_ACCESS_TOKEN_ENGLISH'}
    rows = [inspect(row['handle'], os.getenv(mapping[row['key']], '').strip())
            for row in master['accounts'] if row['platform'] == 'TikTok']
    report = {'publication_attempted': False, 'destinations': rows,
              'note': 'Metricool authorization is independent; a missing direct token does not prove its connection invalid.'}
    path = ROOT/'reports/tiktok_publishing_preflight.json'
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))
    return 0 if all(row['status'] == 'IDENTITY_AND_POSTING_SCOPE_VERIFIED' for row in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
