"""Hold only the exact off-topic post observed during this recovery; no deletions."""
import json
import os
from pathlib import Path
import requests

endpoint = 'https://jobinkorea365.com/wp-json/wp/v2/posts/1716'
expected = 'Securing International Employment While Meeting UK Skilled Worker Minimum Pay Periods'
auth = (os.environ['WP_USER'], os.environ['JOBINKOREA365COM'])
if not auth[1]:
    raise SystemExit('JOBINKOREA365COM missing; no mutation')
response = requests.get(endpoint, params={'context': 'edit'}, auth=auth, timeout=30)
response.raise_for_status()
post = response.json()
if post.get('id') != 1716 or post.get('title', {}).get('raw') != expected:
    raise SystemExit('Exact post/title no longer matches; no mutation')
path = Path('artifacts')
path.mkdir(exist_ok=True)
(path/'jobinkorea1716-backup.json').write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding='utf-8')
if post.get('status') == 'publish':
    changed = requests.post(endpoint, json={'status': 'draft'}, auth=auth, timeout=30)
    changed.raise_for_status()
readback = requests.get(endpoint, params={'context': 'edit'}, auth=auth, timeout=30)
readback.raise_for_status()
saved = readback.json()
assert saved['id'] == post['id'] and saved['status'] == 'draft'
assert saved['content']['raw'] == post['content']['raw']
assert saved['featured_media'] == post['featured_media']
result = {'id': 1716, 'status': 'draft', 'content_preserved': True,
          'featured_media_preserved': True, 'reason': 'UK-only employment subject on Korea jobs desk'}
(path/'jobinkorea1716-hold-receipt.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result))
