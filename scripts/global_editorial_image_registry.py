"""Atomic cross-site photo reservation; public fingerprints only, never credentials."""
import base64
import datetime as dt
import hashlib
import json
import os
import time
from urllib.parse import urlparse
import requests
from editorial_image_guard import same_photo

PATH='data/editorial_image_registry.json'

def instant(value):
    parsed=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
    if parsed.tzinfo is None: raise ValueError('IMAGE_REGISTRY_INVALID_TIMESTAMP')
    return parsed.astimezone(dt.timezone.utc)

def reserve_photo(fp,publication_key,source_url='',*,http=requests,now=None):
    if not publication_key:raise ValueError('IMAGE_PUBLICATION_KEY_REQUIRED')
    token=next((os.environ.get(k,'').strip() for k in ['GH_ASSET_TOKEN','GITHUB_TOKEN','GH_TOKEN'] if os.environ.get(k,'').strip()),'')
    if not token:raise ValueError('IMAGE_REGISTRY_CREDENTIAL_MISSING')
    repo=os.environ.get('GITHUB_REPOSITORY','huh0303-cmyk/-WP-QWEN-autobot')
    url='https://api.github.com/repos/'+repo+'/contents/'+PATH
    headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'}
    now=now or dt.datetime.now(dt.timezone.utc)
    cutoff=now-dt.timedelta(days=14)
    source=urlparse(source_url)
    canonical=source._replace(query='',fragment='').geturl()
    source_key=hashlib.sha256(canonical.encode()).hexdigest() if canonical else ''
    owner=hashlib.sha256(publication_key.encode()).hexdigest()
    for attempt in range(5):
        response=http.get(url,params={'ref':'main'},headers=headers,timeout=25)
        if response.status_code!=200:raise ValueError('IMAGE_REGISTRY_READ_UNAVAILABLE')
        item=response.json()
        try:
            state=json.loads(base64.b64decode(item['content']))
            if state.get('schema_version')!=1 or not isinstance(state.get('entries'),list):raise ValueError()
            entries=[e for e in state['entries'] if instant(e['reserved_at'])>=cutoff]
            own_fingerprint=False
            for old in entries:
                matching=(source_key and source_key==old.get('source_key')) or same_photo(fp,old['fingerprint'])
                if matching:
                    if old.get('owner_key')!=owner:
                        raise ValueError('GLOBAL_IMAGE_DUPLICATE: photo already reserved or published within14days')
                    own_fingerprint = own_fingerprint or same_photo(fp, old['fingerprint'])
            if own_fingerprint:return {'status':'ALREADY_RESERVED_FOR_THIS_CONTENT','image_sha256':fp['sha']}
        except (KeyError,TypeError,json.JSONDecodeError):raise ValueError('IMAGE_REGISTRY_INVALID_STATE') from None
        entries.append({'owner_key':owner,'source_key':source_key,'reserved_at':now.isoformat(),'fingerprint':fp,'run_id':os.environ.get('GITHUB_RUN_ID','local')})
        state.update(entries=entries,updated_at=now.isoformat())
        body={'message':'data: reserve unique editorial photo [skip ci]','branch':'main','sha':item['sha'],'content':base64.b64encode(json.dumps(state,ensure_ascii=False,indent=2).encode()).decode()}
        saved=http.put(url,headers=headers,json=body,timeout=25)
        if saved.status_code in (200,201):return {'status':'RESERVED','image_sha256':fp['sha']}
        if saved.status_code not in (409,422):raise ValueError('IMAGE_REGISTRY_WRITE_UNCERTAIN: no image upload allowed')
        if attempt<4:time.sleep(.2*(attempt+1))
    raise ValueError('IMAGE_REGISTRY_CONFLICT_LIMIT: no image upload allowed')

def reserve_url(url,publication_key):
    from editorial_image_guard import image_fingerprint
    return reserve_photo(image_fingerprint(url),publication_key,url)
