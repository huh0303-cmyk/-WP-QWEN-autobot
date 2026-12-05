"""Prepare free-stock replacements only; never modify production or call paid models."""
import concurrent.futures as cf
import datetime as dt
from io import BytesIO
import json,os,random,re,sys
from pathlib import Path
from urllib.parse import urlparse
import requests
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from editorial_image_guard import image_fingerprint,fingerprint,same_photo

STOP=set('a an the of and for in on with person people korea korean seoul'.split())
def candidates(provider,query):
    if provider=='pexels':
        key=os.environ.get('PEXELS_API_KEY','')
        if not key:return []
        r=requests.get('https://api.pexels.com/v1/search',headers={'Authorization':key},params={'query':query,'per_page':30},timeout=25);r.raise_for_status()
        return [{'provider':'Pexels','provider_id':str(p['id']),'source_page':p.get('url',''),'photographer':p.get('photographer',''),'description':p.get('alt',''),'license_url':'https://www.pexels.com/license/','url':p['src']['original'].split('?')[0]+'?auto=compress&cs=tinysrgb&fit=crop&w=1080&h=1080'} for p in r.json().get('photos',[]) if min(p.get('width',0),p.get('height',0))>=1080]
    key=os.environ.get('PIXABAY_KEY','')
    if not key:return []
    r=requests.get('https://pixabay.com/api/',params={'key':key,'q':query,'image_type':'photo','safesearch':'true','per_page':30,'min_width':1080,'min_height':1080},timeout=25);r.raise_for_status()
    return [{'provider':'Pixabay','provider_id':str(p['id']),'source_page':p.get('pageURL',''),'photographer':p.get('user',''),'description':p.get('tags',''),'license_url':'https://pixabay.com/service/license-summary/','url':p.get('largeImageURL','')} for p in r.json().get('hits',[]) if p.get('imageWidth')==p.get('imageHeight')]

def main():
    plan=json.loads((ROOT/'config/title_image_repair_20261205.json').read_text(encoding='utf-8'))
    audit=json.loads((ROOT/'reports/title-image-audit-20261205.json').read_text(encoding='utf-8'))
    urls=sorted({u for rows in audit['posts'].values() for p in rows for u in ([p['featured']] if p['featured'] else [])+p['inline']})
    known=[];historical_errors=[]
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        tasks={pool.submit(image_fingerprint,u):u for u in urls}
        for task in cf.as_completed(tasks):
            try:known.append(task.result())
            except Exception as exc:historical_errors.append({'url':tasks[task],'error_type':type(exc).__name__})
    directory=ROOT/'artifacts/repair-photo-proposals';directory.mkdir(parents=True,exist_ok=True)
    rows=[]
    for item in plan['image_replacements']:
        row=dict(item,status='NO_APPROVED_CANDIDATE',attempts=[])
        if historical_errors:
            row['status']='HISTORY_RECONCILIATION_REQUIRED';rows.append(row);continue
        for provider in random.Random(item['repair_key']).sample(['pexels','pixabay'],2):
            try:
                options=candidates(provider,item['query']);row['attempts'].append({'provider':provider,'candidate_count':len(options)})
                terms=set(re.findall(r'[a-z]+',item['query'].lower()))-STOP
                for candidate in options:
                    description=candidate['description'].lower()
                    if not terms.intersection(re.findall(r'[a-z]+',description)):continue
                    if 'Seoul' in item['query'] and not re.search(r'\b(?:seoul|korea|korean)\b',description+' '+candidate['source_page'],re.I):continue
                    host=urlparse(candidate['url']).hostname or ''
                    if not (host=='images.pexels.com' or host=='pixabay.com' or host.endswith('.pixabay.com')):continue
                    response=requests.get(candidate['url'],timeout=25);response.raise_for_status()
                    if not response.headers.get('Content-Type','').startswith('image/') or len(response.content)>12000000:continue
                    with Image.open(BytesIO(response.content)) as image:
                        if image.width!=image.height or image.width<800:continue
                    fp=fingerprint(response.content)
                    if any(same_photo(fp,old) for old in known):continue
                    filename=item['repair_key'].replace(':','-')+'-'+fp['sha'][:12]+'.jpg'
                    (directory/filename).write_bytes(response.content)
                    row.update(status='PROPOSED_REQUIRES_VISUAL_REVIEW',candidate=candidate,fingerprint=fp,file=filename,proposed_alt=item['proposed_alt'])
                    known.append(fp);break
                if row['status']=='PROPOSED_REQUIRES_VISUAL_REVIEW':break
            except Exception as exc:row['attempts'].append({'provider':provider,'error_type':type(exc).__name__})
        rows.append(row);print(json.dumps({'key':row['repair_key'],'status':row['status'],'file':row.get('file')}),flush=True)
    result={'prepared_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'production_modified':False,'paid_calls':0,'historical_image_errors':historical_errors,'proposals':rows}
    (directory/'proposals.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Prepared',sum(p['status']=='PROPOSED_REQUIRES_VISUAL_REVIEW' for p in rows),'of',len(rows),'free image candidates; no production writes')
if __name__=='__main__':main()
