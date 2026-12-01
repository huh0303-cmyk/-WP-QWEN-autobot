"""Preserve an accepted video ID before thumbnail/release/readback can fail."""
import datetime as dt
import json
import os
import re
from pathlib import Path


def preserve_pending_upload(path, channel_key, video_id, privacy_status):
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
        raise RuntimeError('Invalid returned video ID; reconcile upload before retry')
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = {'video_id': video_id, 'channel_key': channel_key,
            'privacy_status': privacy_status, 'post_upload_verified': False,
            'status': 'reconciliation_required', 'stage': 'uploaded_pending_verification',
            'studio_url': f'https://studio.youtube.com/video/{video_id}/edit',
            'timestamp': dt.datetime.now(dt.timezone.utc).isoformat()}
    tmp = target.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2), encoding='utf-8')
    os.replace(tmp, target)
