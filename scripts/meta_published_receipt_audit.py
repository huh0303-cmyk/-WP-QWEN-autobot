"""Read today's saved Threads posts back from Meta and check actual casual text."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import unicodedata
from meta_12_preflight import get_json
from meta_12_publisher import caption_matches_platform

ROOT=Path(__file__).resolve().parents[1]


def same_text(left,right):
    return unicodedata.normalize('NFC',left).strip()==unicodedata.normalize('NFC',right).strip()


def main():
    day=datetime.now(timezone(timedelta(hours=9))).date().isoformat()
    preflight=json.loads((ROOT/'reports/meta_12_preflight.json').read_text(encoding='utf-8'))
    healthy={r['account_key'] for r in preflight['targets'] if r['platform']=='threads' and r['identity']=='VERIFIED'}
    state=json.loads((ROOT/'data/meta_12_publishing_receipts.json').read_text(encoding='utf-8'))
    rows=[]
    for slot,receipt in state.items():
        if not slot.startswith(day+':threads:') or receipt.get('status')!='PUBLISHED':continue
        key=receipt['account_key'];row={'slot_id':slot,'expected_handle':receipt['expected_handle'],'public_url':receipt['public_url']}
        if key not in healthy:
            rows.append(dict(row,status='READBACK_AUTH_BLOCKED'));continue
        token=os.getenv('META_THREADS_'+key.upper()+'_ACCESS_TOKEN','').strip()
        status,payload=get_json('https://graph.threads.net/v1.0/'+receipt['id']+'?fields=id,text,permalink',token)
        matched=(status==200 and str(payload.get('id',''))==receipt['id'] and payload.get('permalink')==receipt['public_url']
                 and same_text(payload.get('text',''),receipt['caption']))
        banmal=caption_matches_platform(payload.get('text',''),'threads') if status==200 else False
        rows.append(dict(row,http_status=status,text_matches_receipt=matched,banmal_pass=banmal,
                         status='PUBLIC_TEXT_VERIFIED' if matched and banmal else 'READBACK_OR_STYLE_FAILED'))
    report={'checked_day_kst':day,'publication_attempted':False,'posts':rows}
    path=ROOT/'reports/meta_published_receipt_audit.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
    if any(r['status']!='PUBLIC_TEXT_VERIFIED' for r in rows):raise SystemExit('THREADS_PUBLIC_READBACK_INCOMPLETE')


if __name__=='__main__':main()
