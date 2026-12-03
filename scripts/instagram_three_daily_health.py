"""Exact-account daily health and bounded Instagram long-lived token renewal.

No publishing here. Token values remain in memory and encrypted GitHub Secrets.
The shared publisher owns publication, reservation and public receipt checks.
"""
import argparse
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import subprocess
import urllib.parse

from meta_12_publisher import KST, POLICY, ROOT, STATE, api, commit
from meta_12_identity import validated_user_id
from meta_12_daily_schedule import plan
from meta_instagram_route_preflight import query
from meta_threads_token_health import secret_updated_at, mask

KEYS=tuple(a['key'] for a in POLICY['accounts'] if a.get('instagram'))
STATUS=ROOT/'docs/instagram_three_daily_status.json'


def save_secret(name, token):
    """Use stdin, never a command argument or printed response, for the token."""
    admin=os.getenv('INSTAGRAM_SECRET_MAINTENANCE_TOKEN','').strip()
    if not admin:
        raise RuntimeError('SECRET_MAINTENANCE_CREDENTIAL_REQUIRED')
    result=subprocess.run(['gh','secret','set',name,'--env','META-SOCIAL',
                           '--repo','huh0303-cmyk/-WP-QWEN-autobot'],
                          input=token,text=True,capture_output=True,
                          env={**os.environ,'GH_TOKEN':admin},timeout=45)
    if result.returncode:
        raise RuntimeError('ENCRYPTED_SECRET_SAVE_FAILED')


def check_account(account, previous, now, renew=False):
    key=account['key'];prefix='META_INSTAGRAM_'+key.upper()
    token=os.getenv(prefix+'_ACCESS_TOKEN','').strip()
    configured=os.getenv(prefix+'_USER_ID','').strip()
    row={'account_key':key,'expected_handle':account['instagram'],
         'checked_at_kst':now.isoformat(),'identity_verified':False,
         'write_scope':'NOT_CHECKED','token_renewal':'NOT_ATTEMPTED'}
    if not token:
        return dict(row,status='MISSING_CREDENTIALS',next_action='CONNECT_EXACT_INSTAGRAM_ACCOUNT')
    payload,evidence=query('https://graph.instagram.com/v25.0/me?fields=user_id,username',token)
    row.update(evidence)
    try:
        uid=validated_user_id('instagram',payload,account['instagram'],configured)
    except ValueError:
        reason='AUTH_REJECTED' if evidence.get('error_code')==190 or evidence.get('http_status') in (401,403) else 'IDENTITY_OR_API_ERROR'
        return dict(row,status=reason,next_action='OWNER_RECONNECT_REQUIRED' if reason=='AUTH_REJECTED' else 'CHECK_IDENTITY_AND_API')
    row.update(status='IDENTITY_VERIFIED',identity_verified=True,resolved_user_id=uid)
    # Reuse only maintenance metadata for this exact authenticated account.
    for field in ('last_refreshed_at_kst','expires_at_kst'):
        if previous.get('resolved_user_id')==uid and previous.get(field):row[field]=previous[field]
    if not renew:return row
    try:
        last=datetime.fromisoformat(row['last_refreshed_at_kst'])
        if now-last<timedelta(days=7):
            return dict(row,token_renewal='NOT_DUE')
    except (KeyError,ValueError,TypeError):pass
    # Check persistence capability BEFORE renewing, since a changed token must
    # be durably saved before any later job can use it.
    if not os.getenv('INSTAGRAM_SECRET_MAINTENANCE_TOKEN','').strip():
        return dict(row,token_renewal='SECRET_MAINTENANCE_CREDENTIAL_REQUIRED')
    name=prefix+'_ACCESS_TOKEN'
    admin=os.environ['INSTAGRAM_SECRET_MAINTENANCE_TOKEN'].strip()
    try:
        updated=secret_updated_at(name,admin)
        row['secret_updated_at']=updated.isoformat()
        age=now-updated
        if age<timedelta(0):
            return dict(row,token_renewal='SECRET_AGE_UNAVAILABLE')
        if age<timedelta(hours=24):
            return dict(row,token_renewal='SKIP_YOUNGER_THAN_24H')
        if age<timedelta(days=7):
            return dict(row,token_renewal='NOT_DUE')
    except Exception:
        return dict(row,token_renewal='SECRET_AGE_UNAVAILABLE')
    refreshed,evidence=query('https://graph.instagram.com/refresh_access_token?'+
        urllib.parse.urlencode({'grant_type':'ig_refresh_token','access_token':token}),token)
    new_token=refreshed.get('access_token','')
    lifetime=refreshed.get('expires_in')
    if not isinstance(new_token,str) or not new_token or type(lifetime) is not int or lifetime<=0:
        # A valid identity may still have a short-lived or <24h-old token.
        # Never label that a successful refresh or overwrite the working secret.
        return dict(row,token_renewal='REFRESH_REJECTED',refresh_http_status=evidence.get('http_status'),
                    refresh_error_code=evidence.get('error_code'),next_action='CHECK_LONG_LIVED_TOKEN_AGE_AND_GRANT')
    mask(new_token)
    try:
        me=api('https://graph.instagram.com/v25.0/me?fields=user_id,username',new_token)
        validated_user_id('instagram',me,account['instagram'],uid)
        if secret_updated_at(name,admin)!=updated:
            return dict(row,token_renewal='CONCURRENT_SECRET_CHANGE')
        save_secret(name,new_token)
    except Exception:
        return dict(row,token_renewal='REFRESH_NOT_PERSISTED',next_action='CHECK_ENCRYPTED_SECRET_SAVE')
    return dict(row,token_renewal='REFRESHED_AND_SAVED',last_refreshed_at_kst=now.isoformat(),
                expires_at_kst=(now+timedelta(seconds=lifetime)).isoformat())


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--renew',action='store_true')
    parser.add_argument('--persist',action='store_true')
    args=parser.parse_args();now=datetime.now(KST);day=now.date().isoformat()
    old=json.loads(STATUS.read_text(encoding='utf-8')) if STATUS.exists() else {}
    old={r['account_key']:r for r in old.get('accounts',[])}
    receipts=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    slots={key:[r for r in plan(day) if r['platform']=='instagram' and r['account_key']==key] for key in KEYS}
    rows=[]
    for key in KEYS:
        account=next(a for a in POLICY['accounts'] if a['key']==key)
        try:row=check_account(account,old.get(key,{}),now,args.renew)
        except Exception:row={'account_key':key,'expected_handle':account['instagram'],'status':'CHECK_FAILED','identity_verified':False}
        daily=[dict(slot_id=s['slot_id'],slot_kst=s['time_kst'],
                    status=receipts.get(s['slot_id'],{}).get('status','NO_PUBLICATION_RECEIPT'),
                    public_url=receipts.get(s['slot_id'],{}).get('public_url','')) for s in slots[key]]
        published=[r for r in daily if r['status']=='PUBLISHED']
        receipt=(published or [r for r in daily if r['status']!='NO_PUBLICATION_RECEIPT'] or [{}])[-1]
        row.update(slot_kst=', '.join(s['time_kst'] for s in slots[key]),
                   publication_status=receipt.get('status','NO_PUBLICATION_RECEIPT'),
                   public_url=receipt.get('public_url',''),daily_receipts=daily)
        row['lesson_number']=receipts.get(receipt.get('slot_id',''),{}).get('lesson_number')
        rows.append(row)
    report={'checked_at_kst':now.isoformat(),'day_kst':day,'publication_attempted':False,
            'cadence':'Policy-defined daily cadence, weekends included',
            'accounts':rows}
    STATUS.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if args.persist:commit([str(STATUS.relative_to(ROOT))],'instagram: record six-account daily auth and publication health [skip ci]')
    summary=os.getenv('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary,'a',encoding='utf-8') as output:
            output.write('\n## Instagram six-account daily readiness\n\n')
            output.writelines(f"- @{r['expected_handle']}: {r['status']}; {r['publication_status']}; slot {r['slot_kst']} KST\n" for r in rows)
    print(json.dumps(report,ensure_ascii=False))
    if any(not r['identity_verified'] or r.get('token_renewal') in {
        'REFRESH_REJECTED','REFRESH_NOT_PERSISTED','SECRET_MAINTENANCE_CREDENTIAL_REQUIRED',
        'SECRET_AGE_UNAVAILABLE','CONCURRENT_SECRET_CHANGE'} for r in rows):
        raise SystemExit('INSTAGRAM_SIX_INCOMPLETE: per-account evidence saved; no posts attempted')


if __name__=='__main__':main()
