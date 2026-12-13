"""One useful daily lesson per English/Language Page, exact identity and receipts.

TOPIK stays with its existing Metricool owner; this path never duplicates it.
"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image
from facebook_page_preflight import inspect_page
from meta_12_publisher import ROOT, POLICY, KST, api, generate, commit
from meta_language_card import render_language_card
from meta_system_user import page_token, system_token

STATE=ROOT/'data/facebook_daily_receipts.json'


def destinations(day):
    master=json.loads((ROOT/'config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json').read_text(encoding='utf-8'))
    pages={r['key']:r for r in master['accounts'] if r['platform']=='Facebook'}
    # The Language Center remains multilingual, never relabelled Japanese-only.
    language='japanese_sos1' if int(hashlib.sha256(day.encode()).hexdigest(),16)%2 else 'chinese_sos1'
    return [dict(pages['english'],source_account='english_sos1',suffix='_ENGLISH'),
            dict(pages['sis_language_center'],source_account=language,suffix='_LANGUAGE')]


def public_receipt(payload, page_id):
    pid=str(payload.get('id',''));url=str(payload.get('permalink_url',''))
    parsed=urlparse(url)
    if (not pid.startswith(page_id+'_') or parsed.scheme!='https' or
            parsed.hostname not in {'facebook.com','www.facebook.com'}):
        raise RuntimeError('Facebook public receipt verification failed')
    return {'id':pid,'public_url':url}


def today_publication(page_id, token, day):
    payload=api(f'https://graph.facebook.com/v25.0/{page_id}/posts?fields=id,permalink_url,created_time&limit=10',token)
    posts=payload.get('data')
    if not isinstance(posts,list):raise RuntimeError('Facebook inventory unavailable; no blind publication')
    for post in posts:
        stamp=datetime.fromisoformat(post['created_time'].replace('Z','+00:00'))
        if stamp.astimezone(KST).date().isoformat()==day:
            return public_receipt(post,page_id)
    return None


def build(page, day):
    account=next(a for a in POLICY['accounts'] if a['key']==page['source_account'])
    slot={'date_kst':day,'platform':'facebook','slot':1,
          'account_key':account['key'],'slot_id':day+':facebook:'+page['key']+':1'}
    post=generate(account,'facebook',slot,None)
    caption=(f"오늘의 {account['language']} 초급 · {post['lesson_number']}강/100강\n"
             +post['card_text']+'\n\n원문과 발음, 뜻을 보고 세 번씩 따라 읽어 보세요. '
             '마지막에는 화면을 가리고 기억나는 문장을 말해 보세요.')
    asset=f"demo_assets/facebook_daily/{day}_{page['key']}.jpg"
    path=ROOT/asset
    render_language_card(path,dict(account,facebook=page['name']),slot,post)
    with Image.open(path) as source:image=source.convert('RGB')
    image.save(path,format='JPEG',quality=95,subsampling=0)
    return {'platform':'facebook','page_key':page['key'],'page_id':page['page_asset_id'],
            'account_key':account['key'],'lesson_number':post['lesson_number'],
            'caption':caption,'card_text':post['card_text'],'image_path':asset,
            'image_url':'https://raw.githubusercontent.com/huh0303-cmyk/-WP-QWEN-autobot/main/'+asset,
            'content_sha256':hashlib.sha256(caption.encode()).hexdigest()}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--operation',choices=['preview','due','bootstrap'],default='preview')
    args=parser.parse_args();now=datetime.now(KST);day=now.date().isoformat()
    state=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    outcomes=[]
    for page in destinations(day):
        key=day+':facebook:'+page['key'];row={'page_key':page['key'],'page_id':page['page_asset_id']}
        try:
            page_id=page['page_asset_id'];token=os.getenv('FB_PAGE_ACCESS_TOKEN'+page['suffix'],'').strip()
            # Prefer the Page token derived from the non-expiring system-user token.
            if system_token():token=page_token(system_token(),page_id) or token
            configured=os.getenv('FB_PAGE_ID'+page['suffix'],'').strip()
            if configured and configured!=page_id:raise RuntimeError('Configured Facebook Page differs from canonical registry')
            identity=inspect_page(page['key'],page_id,token)
            if identity.get('resolved_page_id')!=page_id:raise RuntimeError('Exact Facebook Page authentication failed')
            existing=state.get(key)
            if existing:
                if existing.get('id'):
                    read=api(f"https://graph.facebook.com/v25.0/{existing['id']}?fields=id,permalink_url",token)
                    existing.update(public_receipt(read,page_id),status='PUBLISHED')
                    if args.operation!='preview':
                        STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                        commit([str(STATE.relative_to(ROOT))],'facebook: reconcile saved daily receipt [skip ci]')
                outcomes.append(dict(row,status=existing.get('status','NEEDS_RECONCILIATION'),public_url=existing.get('public_url','')))
                continue
            already=today_publication(page_id,token,day)
            if already:
                outcomes.append(dict(row,status='EXISTING_PUBLICATION_TODAY',**already));continue
            minute=9*60+int(hashlib.sha256((day+':'+page['key']).encode()).hexdigest(),16)%(12*60)
            row['slot_kst']=f'{minute//60:02}:{minute%60:02}'
            if args.operation=='due' and now.hour*60+now.minute<minute:
                outcomes.append(dict(row,status='NOT_DUE'));continue
            prepared=build(page,day)
            if args.operation=='preview':
                outcomes.append(dict(row,status='PREVIEW',**{k:v for k,v in prepared.items() if k not in row}));continue
            prepared.update(status='ATTEMPT_RESERVED',at_kst=now.isoformat())
            state[key]=prepared
            STATE.parent.mkdir(exist_ok=True)
            STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            commit([prepared['image_path'],str(STATE.relative_to(ROOT)),'data/meta_language_lessons.json'],
                   'facebook: reserve exact-page daily lesson before publication')
            result=api(f'https://graph.facebook.com/v25.0/{page_id}/photos',token,'POST',
                       {'url':prepared['image_url'],'caption':prepared['caption'],'published':'true'})
            # Save the returned post id BEFORE readback; never repeat a lost write.
            prepared['id']=str(result.get('post_id',''));prepared['media_id']=str(result.get('id',''))
            prepared['status']='NEEDS_RECONCILIATION'
            STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            commit([str(STATE.relative_to(ROOT))],'facebook: persist returned post id before verification [skip ci]')
            if not prepared['id']:raise RuntimeError('Facebook post id missing; reconcile photo instead of retrying')
            verified=api(f"https://graph.facebook.com/v25.0/{prepared['id']}?fields=id,permalink_url",token)
            prepared.update(public_receipt(verified,page_id),status='PUBLISHED',published_at_kst=datetime.now(KST).isoformat())
            STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            commit([str(STATE.relative_to(ROOT))],'facebook: record verified public daily lesson [skip ci]')
            outcomes.append(dict(row,status='PUBLISHED',public_url=prepared['public_url']))
        except Exception as exc:
            error=str(exc)
            for name,value in os.environ.items():
                if value and any(k in name for k in ('TOKEN','SECRET','PASSWORD','API_KEY')):error=error.replace(value,'[REDACTED]')
            if 'https://' in error:error=type(exc).__name__
            outcomes.append(dict(row,status='BLOCKED_OR_RECONCILIATION_REQUIRED',error=error[:160]))
    report={'checked_at_kst':now.isoformat(),'operation':args.operation,'destinations':outcomes,
            'topik':'Existing Metricool owner and scheduled receipt preserved; no duplicate direct post'}
    path=ROOT/'reports/facebook_daily_results.json';path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
    if any(r['status'] in {'BLOCKED_OR_RECONCILIATION_REQUIRED','ATTEMPT_RESERVED','NEEDS_RECONCILIATION'} for r in outcomes):raise SystemExit('FACEBOOK_DAILY_INCOMPLETE')


if __name__=='__main__':main()
