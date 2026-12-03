"""Test existing credential-name aliases by CURRENT exact identity; no writes.

A secret's old name never establishes destination identity. This does not
authorize substituting a different profile, changing tokens or publishing.
"""
import json
import os
from pathlib import Path
from meta_12_identity import validated_user_id
from meta_instagram_route_preflight import query

ROOT=Path(__file__).resolve().parents[1]
CANDIDATES={
    ('instagram','english_sos1'):['META_INSTAGRAM_ENGLISH_PICK1_ACCESS_TOKEN','IG_ACCESS_TOKEN_ENGLISH'],
    ('instagram','japanese_sos1'):['META_INSTAGRAM_JAPANESE_PICK_ACCESS_TOKEN','IG_ACCESS_TOKEN_LANGUAGE'],
    ('instagram','korean_sos1'):['META_INSTAGRAM_SEOUL_TOPIK_ACCESS_TOKEN','IG_ACCESS_TOKEN'],
    ('instagram','chinese_sos1'):['META_INSTAGRAM_SEOUL_CHRIS_ACCESS_TOKEN'],
    ('instagram','seoul_jisoo1'):['META_INSTAGRAM_SEOUL_JISOO_ACCESS_TOKEN'],
    ('threads','english_sos1'):['META_THREADS_ENGLISH_PICK1_ACCESS_TOKEN','THREADS_ACCESS_TOKEN_ENGLISH'],
}


def main():
    policy=json.loads((ROOT/'config/meta_12_account_daily_policy.json').read_text(encoding='utf-8'))
    rows=[]
    for (platform,key),names in CANDIDATES.items():
        account=next(a for a in policy['accounts'] if a['key']==key)
        uid=os.getenv('META_'+platform.upper()+'_'+key.upper()+'_USER_ID','').strip()
        for name in names:
            token=os.getenv(name,'').strip()
            row={'platform':platform,'account_key':key,'expected_handle':account[platform],
                 'credential_name':name,'identity_verified':False}
            if not token:row['status']='MISSING_CANDIDATE'
            else:
                url='https://graph.instagram.com/v25.0/me?fields=user_id,username' if platform=='instagram' else 'https://graph.threads.net/v1.0/me?fields=id,username'
                payload,evidence=query(url,token);row.update(evidence)
                try:
                    row['resolved_user_id']=validated_user_id(platform,payload,account[platform],uid)
                    row.update(status='EXACT_CURRENT_ACCOUNT_CANDIDATE',identity_verified=True)
                except ValueError:row['status']='REJECTED_OR_DIFFERENT_ACCOUNT'
            rows.append(row)
    report={'publication_attempted':False,'secret_mutation':False,'candidates':rows}
    path=ROOT/'reports/meta_existing_credential_candidates.json';path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':main()
