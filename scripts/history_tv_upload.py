"""Upload a reviewed longform/Short pair with durable, per-format reservations.

Never retry an ambiguous upload; persist the returned ID before ancillary work.
The first reviewed episode is always private, irrespective of global defaults.
"""
from __future__ import annotations
import argparse
import base64
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from history_tv_pipeline import save, validate_package, duration, duration_bounds, load_policy
from automation_hub.youtube_registry import load_channels
from automation_hub.youtube_private_check import authenticate


class ReceiptStore:
    def __init__(self, episode):
        self.repo=os.environ.get('GITHUB_REPOSITORY','huh0303-cmyk/-WP-QWEN-autobot')
        self.path=f'data/history_tv_receipts/{episode}.json'
        self.url=f'https://api.github.com/repos/{self.repo}/contents/{self.path}'
        self.headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Accept':'application/vnd.github+json'}

    def read(self):
        import requests
        r=requests.get(self.url,params={'ref':'main'},headers=self.headers,timeout=30)
        if r.status_code==404:return {'formats':{}},None
        r.raise_for_status(); j=r.json()
        return json.loads(base64.b64decode(j['content'])),j['sha']

    def write(self,state,sha):
        import requests
        body={'message':'data: record HISTORY TV upload stage [skip ci]','branch':'main',
              'content':base64.b64encode((json.dumps(state,indent=2)+'\n').encode()).decode()}
        if sha:body['sha']=sha
        r=requests.put(self.url,headers=self.headers,json=body,timeout=30)
        if r.status_code not in (200,201):raise RuntimeError('RECEIPT_SAVE_FAILED_RECONCILE_BEFORE_RETRY')
        return r.json()['content']['sha']


def verify_video(channel,vid,headers,privacy):
    import requests
    for attempt in range(24):
        r=requests.get('https://www.googleapis.com/youtube/v3/videos',headers=headers,
            params={'id':vid,'part':'snippet,status,processingDetails,contentDetails'},timeout=30)
        r.raise_for_status(); items=r.json().get('items',[])
        if len(items)!=1:raise RuntimeError('VIDEO_NOT_RETURNED')
        v=items[0]
        if v['snippet']['channelId']!=channel.channel_id or v['status']['privacyStatus']!=privacy:
            raise RuntimeError('VIDEO_IDENTITY_PRIVACY_MISMATCH')
        processing=v.get('processingDetails',{}).get('processingStatus')
        if processing=='succeeded':
            return {'video_id':vid,'video_url':f'https://www.youtube.com/watch?v={vid}',
                'studio_url':f'https://studio.youtube.com/video/{vid}/edit','verified_channel_id':channel.channel_id,
                'privacy_status':privacy,'processing_status':processing,'duration':v.get('contentDetails',{}).get('duration'),
                'title':v['snippet']['title'],'post_upload_verified':True}
        if processing in {'failed','terminated'}:raise RuntimeError('YOUTUBE_PROCESSING_FAILED')
        time.sleep(5)
    raise RuntimeError('PROCESSING_PENDING_RECONCILE_VIDEO_ID')


def set_thumbnail(folder,vid,headers):
    if load_policy().get('custom_thumbnail_upload',True) is False:
        print('CUSTOM_THUMBNAIL_DEFERRED_BY_OWNER: local JPG retained; YouTube automatic thumbnail',flush=True)
        return 'SKIPPED_OWNER_DEFERRED_PHONE_VERIFICATION'
    import requests
    with (folder/'thumbnail.jpg').open('rb') as f:
        r=requests.post('https://www.googleapis.com/upload/youtube/v3/thumbnails/set',params={'videoId':vid,'uploadType':'media'},
            headers={**headers,'Content-Type':'image/jpeg'},data=f,timeout=90)
    if r.ok:return 'SET'
    try:
        error=r.json().get('error',{})
        reason=(error.get('errors') or [{}])[0].get('reason','unknown')
        if reason not in {'forbidden','quotaExceeded','insufficientPermissions','uploadRateLimitExceeded','invalidImage','videoNotFound'}:
            reason='unknown'
        message=str(error.get('message',''))[:300]
    except (ValueError,TypeError,KeyError):reason,message='unknown',''
    print(f'THUMBNAIL_REJECTED HTTP={r.status_code} reason={reason} message={message}',flush=True)
    return f'FAILED_HTTP_{r.status_code}:{reason}'


def release_existing_video(channel,vid,headers):
    """Change only a stored video's visibility after an explicit release dispatch."""
    import requests
    r=requests.get('https://www.googleapis.com/youtube/v3/videos',headers=headers,
        params={'id':vid,'part':'snippet,status,processingDetails'},timeout=30)
    r.raise_for_status();items=r.json().get('items',[])
    if len(items)!=1 or items[0]['snippet']['channelId']!=channel.channel_id:
        raise RuntimeError('RELEASE_VIDEO_IDENTITY_MISMATCH')
    video=items[0];current=video['status']['privacyStatus']
    if current not in {'private','public'}:raise RuntimeError('RELEASE_UNEXPECTED_VISIBILITY')
    if video.get('processingDetails',{}).get('processingStatus')!='succeeded':
        raise RuntimeError('RELEASE_PROCESSING_NOT_COMPLETE')
    if current!='public':
        writable={'privacyStatus','license','embeddable','publicStatsViewable','selfDeclaredMadeForKids','containsSyntheticMedia'}
        status={k:v for k,v in video['status'].items() if k in writable}
        status['privacyStatus']='public'
        r=requests.put('https://www.googleapis.com/youtube/v3/videos',headers=headers,
            params={'part':'status'},json={'id':vid,'status':status},timeout=45)
        r.raise_for_status()
    return verify_video(channel,vid,headers,'public')


def upload_one(channel,folder,p,kind,headers,store,state,sha,privacy):
    import requests
    previous=state['formats'].get(kind,{})
    if previous.get('video_id'):
        row=verify_video(channel,previous['video_id'],headers,privacy)
        state['formats'][kind]={**previous,**row,'status':'VERIFIED_PRIVATE' if privacy=='private' else 'VERIFIED_PUBLIC'}
        if previous.get('thumbnail_status')!='SET':
            if str(previous.get('thumbnail_status','')).startswith('FAILED_'):
                state['formats'][kind]['previous_thumbnail_error']=previous['thumbnail_status']
            state['formats'][kind]['thumbnail_status']=set_thumbnail(folder,previous['video_id'],headers)
        return state,store.write(state,sha)
    if previous:
        raise RuntimeError('UPLOAD_RECONCILIATION_REQUIRED: previous reservation without confirmed ID; do not reupload')
    path=folder/f'{kind}.mp4'
    title=p['title'] if kind=='long' else p['short_title']
    description=(f"{p['episode_id']} / {kind}\nAn original English history documentary. "
        "Original explanatory graphics are labelled. Image captions identify the date and context of source photographs. "
        "Narration: Qwen3-TTS stock Ryan voice. Source images are not presented as moving footage of the episode's event.\n\nSources:\n"+
        '\n'.join(s['url'] for s in p['sources'])+'\n\nImage: '+p['assets'][0]['caption']+
        '\nItem: '+p['assets'][0]['identifier']+'; '+p['assets'][0]['license']+
        '. No endorsement by the National Archives or White House is implied.\n')
    # Commit reservation BEFORE initiating an external upload. An uncertain HTTP
    # response leaves a durable stop, not an automatic duplicate on the next runner.
    state['formats'][kind]={'status':'UPLOAD_RESERVED','privacy_status':privacy,
        'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'run_id':os.getenv('GITHUB_RUN_ID'),'reserved_at':dt.datetime.now(dt.timezone.utc).isoformat()}
    sha=store.write(state,sha)
    r=requests.post('https://www.googleapis.com/upload/youtube/v3/videos',headers={**headers,
        'X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(path.stat().st_size)},
        params={'uploadType':'resumable','part':'snippet,status'},json={
            'snippet':{'title':title,'description':description,'categoryId':'27','defaultLanguage':'en','defaultAudioLanguage':'en',
                       'tags':p.get('tags',['history','documentary',p['event_date']])},
            'status':{'privacyStatus':privacy,'selfDeclaredMadeForKids':False,'containsSyntheticMedia':True}},timeout=30)
    if not r.ok or not r.headers.get('Location'):raise RuntimeError('UPLOAD_INITIALIZATION_REJECTED_RECONCILE_RESERVATION')
    with path.open('rb') as f:
        r=requests.put(r.headers['Location'],headers={**headers,'Content-Type':'video/mp4'},data=f,timeout=300)
    if not r.ok:raise RuntimeError('UPLOAD_RESULT_UNCERTAIN_RECONCILE_RESERVATION')
    vid=r.json().get('id','')
    if not re.fullmatch('[A-Za-z0-9_-]{11}',vid):raise RuntimeError('UPLOAD_ID_INVALID_RECONCILE_RESERVATION')
    state['formats'][kind].update(video_id=vid,status='UPLOADED_PENDING_VERIFICATION')
    save(folder/'upload-pending.json',state)
    sha=store.write(state,sha)
    row=verify_video(channel,vid,headers,privacy)
    state['formats'][kind].update(row,status='VERIFIED_PRIVATE' if privacy=='private' else 'VERIFIED_PUBLIC')
    sha=store.write(state,sha)
    # Thumbnail failures remain visible as errors, never silently ignored.
    state['formats'][kind]['thumbnail_status']=set_thumbnail(folder,vid,headers)
    sha=store.write(state,sha)
    print(json.dumps(state['formats'][kind]),flush=True)
    return state,sha


def check_review(p,folder):
    rendered=json.loads((folder/'package.json').read_text(encoding='utf-8'))
    without_review=lambda x:{k:v for k,v in x.items() if k!='media_review'}
    if without_review(p)!=without_review(rendered):raise RuntimeError('RENDERED_PACKAGE_CHANGED')
    review=p.get('media_review',{})
    for name in ('long.mp4','short.mp4','thumbnail.jpg','long.srt','short.srt'):
        actual=hashlib.sha256((folder/name).read_bytes()).hexdigest()
        if review.get('sha256',{}).get(name)!=actual:raise RuntimeError('WAITING_MATCHING_MEDIA_REVIEW: '+name)
    prod=json.loads((folder/'production.json').read_text())
    if not prod.get('source_rights_gate') or not prod.get('speech_verified'):raise RuntimeError('PRODUCTION_GATE_FAILED')
    for kind in ('long','short'):
        lo,hi=duration_bounds(kind)
        if not lo<=duration(folder/f'{kind}.mp4')<=hi:raise RuntimeError('DURATION_GATE_FAILED')
    return review


def main():
    a=argparse.ArgumentParser(); a.add_argument('--date',required=True)
    a.add_argument('--validate-only',action='store_true')
    a.add_argument('--existing-only',action='store_true',help='Verify/repair the two stored IDs; never upload a video')
    a.add_argument('--release-existing-public',action='store_true',help='Explicit owner-authorized visibility update of both stored IDs; never upload a video')
    args=a.parse_args()
    p=json.loads((ROOT/'config/history_episodes'/f'{args.date}.json').read_text(encoding='utf-8'))
    validate_package(p,args.date)
    folder=ROOT/'artifacts/history_tv'/p['episode_id']
    review=check_review(p,folder)
    if args.validate_only:return
    channel=next(c for c in load_channels() if c.channel_key=='history')
    headers=authenticate(channel)
    privacy='public' if args.release_existing_public else ('private' if p['review'].get('first_upload_private') else ('private' if os.getenv('YOUTUBE_PRIVATE_ONLY','1')=='1' else 'public'))
    store=ReceiptStore(p['episode_id']); state,sha=store.read()
    if (args.existing_only or args.release_existing_public) and not all(state.get('formats',{}).get(kind,{}).get('video_id') for kind in ('long','short')):
        raise RuntimeError('EXISTING_ONLY_REQUIRES_BOTH_STORED_VIDEO_IDS')
    state.update(episode_id=p['episode_id'],episode_date=args.date,channel_id=channel.channel_id,
        actions_url=f'https://github.com/{store.repo}/actions/runs/{os.getenv("GITHUB_RUN_ID","")}',
        media_review=review)
    if args.release_existing_public:
        state['release_authorization']='Owner explicitly requested public release in current session, 2026-12-05 KST'
        sha=store.write(state,sha)
        for kind in ('long','short'):
            state['formats'][kind].update(release_existing_video(channel,state['formats'][kind]['video_id'],headers))
            sha=store.write(state,sha)
    for kind in ('long','short'):
        state,sha=upload_one(channel,folder,p,kind,headers,store,state,sha,privacy)
    save(folder/'upload-receipt.json',state)
    long=state['formats']['long']
    save(ROOT/'artifacts/youtube_curio_result.json',{**long,'artifact_url':long['studio_url'],
        'channel_key':'history','episode_id':p['episode_id'],'formats':state['formats']})
    accepted={'SET'}
    if load_policy().get('custom_thumbnail_upload',True) is False:
        accepted.add('SKIPPED_OWNER_DEFERRED_PHONE_VERIFICATION')
    if any(r.get('thumbnail_status') not in accepted for r in state['formats'].values()):
        raise RuntimeError('VIDEOS_VERIFIED_THUMBNAIL_REQUIRES_ATTENTION')
    from automation_hub.youtube_private_check import StatusStore
    StatusStore().write('production','history',{'channel_key':'history','channel_id':channel.channel_id,
        'display_name':channel.official_name or channel.display_name,'stage':'production_finished','status':'verified',
        'checked_at':dt.datetime.now(dt.timezone.utc).isoformat(),'run_url':state['actions_url'],
        'video_id':long['video_id'],'privacy_status':privacy,'verified_channel_id':channel.channel_id,
        'formats':state['formats']})


if __name__=='__main__':main()
