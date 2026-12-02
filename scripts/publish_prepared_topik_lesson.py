#!/usr/bin/env python3
"""Publish the already reviewed Dec 3 TOPIK lesson, with durable attempt guard."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from automation_hub.youtube_private_check import supplementary_audit_channels, authenticate
from automation_hub.youtube_release import public_allowed
from publish_survival_adjective_shorts import youtube_service, recent_channel_videos, wait_for_verified_video
from googleapiclient.http import MediaFileUpload

STATE = ROOT / 'data/youtube_prepared_course_receipts.json'
DAY = '2026-12-03'
KEY = DAY + ':ko:lesson003'
TITLE = "\ud55c\uad6d\uc5b4 \ucd08\uae09 3\uac15/100\uac15 | \uc790\uae30\uc18c\uac1c \uc138 \ubb38\uc7a5 #Shorts"
SHA = '72b09bebda2b7deeac2b503454b972878886089caa2a487b7eb8a426b2a86c4a'

def validate_asset(path, day):
    if day != DAY:
        raise RuntimeError('Prepared lesson date mismatch; never publish a stale lesson')
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise RuntimeError('Reviewed video hash mismatch')

def duplicate_exists(rows):
    for row in rows:
        title = row.get('snippet', {}).get('title', '')
        if ("3\uac15/100\uac15" in title or "lesson003" in title) and ("\ud55c\uad6d\uc5b4" in title or "Korean" in title):
            return True
    return False

def save(state):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    for args in (['add', str(STATE.relative_to(ROOT))], ['commit', '-m', 'Record prepared TOPIK lesson publication attempt and receipt [skip ci]'], ['pull', '--rebase', 'origin', 'main'], ['push', 'origin', 'HEAD:main']):
        subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True)

def main():
    if os.environ.get('CONFIRM_PUBLICATION') != 'true' or not public_allowed():
        raise RuntimeError('Explicit public publication authorization required')
    day = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    path = ROOT / 'assets/social_video/korean-sos-lesson-003-20261203.mp4'
    validate_asset(path, day)
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    if KEY in state:
        print('EXISTING_ATTEMPT: reconcile saved receipt; never upload again')
        return
    channel = next(c for c in supplementary_audit_channels() if c.channel_key == 'ko')
    authenticate(channel)
    svc = youtube_service('ko')
    if duplicate_exists(recent_channel_videos(svc, channel.channel_id)):
        raise RuntimeError('Existing lesson in full channel history; refusing duplicate')
    state[KEY] = {'status':'ATTEMPT_RESERVED','channel_id':channel.channel_id,'video_sha256':SHA,'title':TITLE,'at_kst':dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat()}
    save(state)  # Must be durable before videos.insert or any upload bytes.
    row = state[KEY]
    try:
        description = "\ud55c\uad6d\uc5b4 \ucd08\uae09 3\uac15/100\uac15: \uc790\uae30\uc18c\uac1c\n\uc548\ub155\ud558\uc138\uc694. / \uc800\ub294 \ud06c\ub9ac\uc2a4\uc785\ub2c8\ub2e4. / \ub9cc\ub098\uc11c \ubc18\uac11\uc2b5\ub2c8\ub2e4.\n\uac01 \ubb38\uc7a5\uc744 \uc138 \ubc88\uc529 \ub4e3\uace0 \ub530\ub77c \ub9d0\ud574 \ubcf4\uc138\uc694. \uc774\ub984\uc744 \uc790\uae30 \uc774\ub984\uc73c\ub85c \ubc14\uafd4 \uc5f0\uc2b5\ud558\uc138\uc694.\nAI \uc74c\uc131 \uc0ac\uc6a9: Qwen3-TTS (Pinokio). \uc9c1\uc811 \uc81c\uc791\ud55c \ud559\uc2b5 \ud654\uba74\uacfc \uc74c\uc131\uc785\ub2c8\ub2e4.\n#\ud55c\uad6d\uc5b4\uacf5\ubd80 #LearnKorean #TOPIK"
        request = svc.videos().insert(part='snippet,status', body={'snippet':{'title':TITLE,'description':description,'categoryId':'27','defaultLanguage':'ko','tags':['TOPIK','Learn Korean','?????']},'status':{'privacyStatus':'public','selfDeclaredMadeForKids':False,'containsSyntheticMedia':True}}, media_body=MediaFileUpload(str(path), mimetype='video/mp4', resumable=True))
        result = None
        while result is None:
            _, result = request.next_chunk()
        row['video_id'] = result['id']
        row['status'] = 'UPLOADED_AWAITING_READBACK'
        save(state)
        for _ in range(30):
            video = wait_for_verified_video(svc, result['id'], channel.channel_id, 'public')
            processing = video.get('processingDetails', {}).get('processingStatus')
            if processing == 'succeeded':
                break
            if processing in ('failed','terminated'):
                raise RuntimeError('YouTube processing failed; do not repeat upload')
            time.sleep(10)
        else:
            raise RuntimeError('Processing readback pending; do not repeat upload')
        row.update(status='PUBLISHED', public_url='https://www.youtube.com/shorts/'+result['id'], processing_status=processing)
        save(state)
        print('PUBLISHED '+row['public_url'])
    except Exception:
        row['status'] = 'NEEDS_RECONCILIATION'
        save(state)
        raise RuntimeError('Prepared lesson requires reconciliation; see durable receipt') from None

if __name__ == '__main__':
    main()
