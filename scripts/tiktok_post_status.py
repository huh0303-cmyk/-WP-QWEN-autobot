"""Verify TikTok Direct Post completion; upload acceptance is not publication."""
import requests
import time


def fetch_status(token, publish_id, privacy, *, session=requests, attempts=6, pause=time.sleep):
    result = {'ok': False, 'publish_id': publish_id, 'privacy_level': privacy,
              'published': False, 'status': 'PENDING', 'needs_reconciliation': True}
    for attempt in range(attempts):
        response = session.post('https://open.tiktokapis.com/v2/post/publish/status/fetch/',
                                headers={'Authorization': 'Bearer '+token, 'Content-Type': 'application/json'},
                                json={'publish_id': publish_id}, timeout=25)
        # Preserve the returned publish_id even if final status cannot be read.
        if response.status_code != 200:
            return dict(result, error='TikTok status HTTP '+str(response.status_code))
        payload = response.json()
        code = (payload.get('error') or {}).get('code')
        if code != 'ok':
            return dict(result, error='TikTok status API '+str(code))
        data = payload.get('data') or {}
        status = data.get('status', 'UNKNOWN')
        result['status'] = status
        if status == 'FAILED':
            return dict(result, error=str(data.get('fail_reason') or 'TikTok processing failed'))
        if status == 'PUBLISH_COMPLETE':
            ids = [str(x) for x in data.get('publicaly_available_post_id', []) if str(x).isdigit()]
            if privacy == 'PUBLIC_TO_EVERYONE' and not ids:
                return dict(result, status='AWAITING_PUBLIC_MODERATION',
                            note='TikTok 처리 완료; 공개 게시 ID 확인 대기. 재업로드하지 마세요.')
            public = privacy == 'PUBLIC_TO_EVERYONE'
            return dict(result, ok=True, published=public, public_post_ids=ids,
                        needs_reconciliation=False,
                        note='TikTok 공개 게시 ID 확인 완료' if public else 'TikTok 비공개 게시 완료 — 공개 발행 아님')
        if status == 'SEND_TO_USER_INBOX':
            return dict(result, note='TikTok 앱에서 게시 완료가 필요합니다. 공개 발행 아님')
        if attempt + 1 < attempts:
            pause(5)
    return dict(result, note='TikTok 처리 상태 확인 대기. 기존 publish_id를 조회하고 재업로드하지 마세요.')
