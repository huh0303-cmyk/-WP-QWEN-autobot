"""Publish sanitized identity and actual receipt facts separately from metrics."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def load_report(folder,name):
    files=list(folder.rglob(name))
    return json.loads(files[0].read_text(encoding='utf-8')) if len(files)==1 else {}


def build(folder):
    master=json.loads((ROOT/'config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json').read_text(encoding='utf-8'))
    meta=load_report(folder,'meta_12_preflight.json');fb=load_report(folder,'facebook_page_preflight.json')
    identities={(r['platform'],r['expected_handle']):r for r in meta.get('targets',[])}
    pages={r.get('resolved_page_id'):r for r in fb.get('connections',[]) if r.get('resolved_page_id')}
    receipts=[]
    for name in ('meta_12_publishing_receipts.json','threads_6_publishing_receipts.json','facebook_daily_receipts.json'):
        path=ROOT/'data'/name
        if path.exists():receipts.extend(json.loads(path.read_text(encoding='utf-8')).values())
    rows=[]
    for account in master['accounts']:
        platform=account['platform'].lower()
        if platform not in {'facebook','instagram','threads'}:continue
        handle=account.get('handle','') or '';handle=handle.lstrip('@')
        if platform=='facebook':
            evidence=pages.get(account['page_asset_id'],{})
            verified=evidence.get('status')=='PAGE_IDENTITY_VERIFIED_WRITE_TASK_UNCONFIRMED'
            status='VERIFIED' if verified else 'NOT_VERIFIED'
            candidates=[r for r in receipts if r.get('platform')=='facebook' and r.get('page_id')==account['page_asset_id']]
            cadence='일1회 · 외부 예약' if account['key']=='korean_topik' else '일1회'
        else:
            evidence=identities.get((platform,handle),{})
            status=evidence.get('identity','NOT_CHECKED');verified=status=='VERIFIED'
            candidates=[r for r in receipts if r.get('platform')==platform and r.get('expected_handle')==handle]
            cadence='일1회' if handle in {'english_sos1','japanese_sos1','chinese.sos1','korean_sos1'} else '일2회'
        published=[r for r in candidates if r.get('status')=='PUBLISHED' and r.get('public_url')]
        published.sort(key=lambda r:r.get('published_at_kst',r.get('at_kst','')),reverse=True)
        latest=published[0] if published else {}
        rows.append({'platform':platform,'key':account['key'],'handle':handle,'profile_url':account['url'],
                     'identity_status':status,'identity_verified':verified,'http_status':evidence.get('http_status'),
                     'cadence':cadence,'last_published_at_kst':latest.get('published_at_kst'),
                     'last_public_url':latest.get('public_url'),'receipt_status':'PUBLISHED' if latest else 'NO_PUBLIC_RECEIPT'})
    return {'recorded_at_kst':datetime.now(timezone(timedelta(hours=9))).isoformat(),
            'audit_run_id':os.getenv('GITHUB_RUN_ID'),'scope':'Identity and publication receipts; not analytics collection status',
            'accounts':rows}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,required=True);parser.add_argument('--persist',action='store_true')
    args=parser.parse_args();report=build(args.input)
    path=ROOT/'docs/meta_daily_status.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if args.persist:
        from meta_12_publisher import commit
        commit([str(path.relative_to(ROOT))],'meta: refresh exact-account daily control status [skip ci]')
    print('Sanitized Meta control rows:',len(report['accounts']))


if __name__=='__main__':main()
