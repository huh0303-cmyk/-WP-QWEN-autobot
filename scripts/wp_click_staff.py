"""Issue/revoke a staff access code; stores only its SHA-256 on the server.

Run on the server as its service administrator. The raw code is displayed once.
Never commit the output/config. Staff receive no WordPress or provider credentials.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('staff_id')
    parser.add_argument('--name', default='')
    parser.add_argument('--site', action='append', default=[])
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--daily-limit', type=int, default=10)
    parser.add_argument('--revoke', action='store_true')
    parser.add_argument('--config', default='/etc/korea365/wp-click-staff.json')
    args = parser.parse_args()
    if not args.revoke and (not args.site or args.daily_limit < 1):
        parser.error('At least one --site and positive --daily-limit are required')
    path = Path(args.config)
    data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'staff': []}
    data['staff'] = [s for s in data['staff'] if s['id'] != args.staff_id]
    token = ''
    if not args.revoke:
        token = secrets.token_urlsafe(32)
        data['staff'].append({'id': args.staff_id, 'name': args.name or args.staff_id,
            'token_sha256': hashlib.sha256(token.encode()).hexdigest(), 'sites': args.site,
            'can_publish': args.publish, 'daily_limit': args.daily_limit, 'enabled': True})
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    # Restrict permissions before writing the file on POSIX.
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    os.chmod(temp, 0o600)
    temp.replace(path)
    if token:
        print('Staff access code (displayed once; share privately): ' + token)
    else:
        print('Staff access revoked.')


if __name__ == '__main__':
    main()
