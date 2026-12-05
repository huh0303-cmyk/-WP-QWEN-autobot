"""Apply only exact reviewed repairs, back up first, then verify retained fields."""
import argparse,hashlib,html,json,os,re,sys
from pathlib import Path
import requests
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from global_editorial_image_registry import reserve_photo
from editorial_image_guard import fingerprint
PLAN=ROOT/'config/title_image_repair_20261205.json'
OUT=ROOT/'artifacts/reviewed-quality-repair';OUT.mkdir(parents=True,exist_ok=True)

def save(name,data):
    path=OUT/name;tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
def token():
    r=requests.post('https://oauth2.googleapis.com/token',data={'client_id':os.environ['BLOGGER_GOOGLE_CLIENT_ID'],'client_secret':os.environ['BLOGGER_GOOGLE_CLIENT_SECRET'],'refresh_token':os.environ['BLOGGER_GOOGLE_REFRESH_TOKEN'],'grant_type':'refresh_token'},timeout=30)
    r.raise_for_status();return r.json()['access_token']
def get(url,**kwargs):
    r=requests.get(url,timeout=30,**kwargs);r.raise_for_status();return r.json()
def blogger_title(row,headers):
    endpoint=f"https://www.googleapis.com/blogger/v3/blogs/{row['blog_id']}/posts/{row['id']}"
    before=get(endpoint,headers=headers)
    if str(before.get('id'))!=str(row['id']) or str(before.get('blog',{}).get('id'))!=row['blog_id']:raise ValueError('EXACT_BLOGGER_ID_MISMATCH')
    if before['title'] not in [row['expected_title'],row['new_title']]:raise ValueError('TITLE_CHANGED_SINCE_REVIEW')
    save('title-'+row['id']+'-backup.json',before)
    if before['title']!=row['new_title']:
        response=requests.patch(endpoint,headers=headers,json={'title':row['new_title']},timeout=30);response.raise_for_status()
    after=get(endpoint,headers=headers)
    if after['title']!=row['new_title']:raise ValueError('TITLE_READBACK_MISMATCH')
    for field in ['content','url','labels','published','status']:
        if after.get(field)!=before.get(field):raise ValueError('UNRELATED_BLOGGER_FIELD_CHANGED_'+field)
    return {'type':'title','id':row['id'],'status':'VERIFIED','url':after['url'],'old_title':row['expected_title'],'new_title':after['title'],'body_url_labels_state_preserved':True}
def approved_bytes(row):
    if row.get('visually_reviewed') is not True:raise ValueError('VISUAL_REVIEW_REQUIRED')
    path=(ROOT/row['asset_path']).resolve()
    if not path.is_relative_to((ROOT/'assets/editorial_repair_20261205').resolve()):raise ValueError('ASSET_PATH_SCOPE_MISMATCH')
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=row['image_sha256']:raise ValueError('APPROVED_ASSET_HASH_MISMATCH')
    reserve_photo(fingerprint(data),'reviewed-repair-20261205:'+row['repair_key'],row['candidate']['url'])
    return data

def wp_photo(row,site):
    auth=(os.environ.get('WP_USER') or 'huh0303@gmail.com',os.environ.get(site['secret_name'],''))
    if not auth[1]:raise ValueError('EXACT_SITE_CREDENTIAL_MISSING')
    endpoint=site['url'].rstrip('/')+'/wp-json/wp/v2/posts/'+str(row['id'])
    before=get(endpoint,params={'context':'edit'},auth=auth)
    if before.get('id')!=int(row['id']) or html.unescape(before['title']['raw'])!=html.unescape(row['title']):raise ValueError('EXACT_WP_ID_TITLE_MISMATCH')
    save(row['repair_key'].replace(':','-')+'-backup.json',before)
    data=approved_bytes(row)
    slug='qa-20261205-'+row['repair_key'].replace(':','-').replace('_','-')+'-'+row['image_sha256'][:12]
    media_endpoint=site['url'].rstrip('/')+'/wp-json/wp/v2/media'
    matches=get(media_endpoint,params={'slug':slug,'context':'edit'},auth=auth)
    if len(matches)>1:raise ValueError('MEDIA_RECONCILIATION_REQUIRED')
    if matches:
        media=matches[0]
        if before['featured_media']!=media['id']:
            current=get(media_endpoint+'/'+str(before['featured_media']),auth=auth)
            if current.get('source_url')!=row['url']:raise ValueError('FEATURED_IMAGE_CHANGED_SINCE_REVIEW')
        check=requests.get(media['source_url'],timeout=30);check.raise_for_status()
        if hashlib.sha256(check.content).hexdigest()!=row['image_sha256']:raise ValueError('EXISTING_MEDIA_HASH_MISMATCH')
    else:
        old=get(media_endpoint+'/'+str(before['featured_media']),auth=auth)
        if old.get('source_url')!=row['url']:raise ValueError('FEATURED_IMAGE_CHANGED_SINCE_REVIEW')
        response=requests.post(media_endpoint,auth=auth,headers={'Content-Disposition':f'attachment; filename="{slug}.jpg"','Content-Type':'image/jpeg'},data=data,timeout=45)
        response.raise_for_status();media=response.json()
        save(row['repair_key'].replace(':','-')+'-media-receipt.json',{'id':media.get('id'),'url':media.get('source_url'),'sha256':row['image_sha256']})
    response=requests.post(media_endpoint+'/'+str(media['id']),auth=auth,json={'alt_text':row['approved_alt'],'caption':''},timeout=30);response.raise_for_status()
    if before['featured_media']!=media['id']:
        response=requests.post(endpoint,auth=auth,json={'featured_media':media['id']},timeout=30);response.raise_for_status()
    after=get(endpoint,params={'context':'edit'},auth=auth)
    if after['featured_media']!=media['id']:raise ValueError('FEATURED_MEDIA_READBACK_MISMATCH')
    for field in ['title','content','slug','status','link']:
        if after.get(field)!=before.get(field):raise ValueError('UNRELATED_WP_FIELD_CHANGED_'+field)
    actual=get(media_endpoint+'/'+str(media['id']),auth=auth)
    if actual.get('alt_text')!=row['approved_alt']:raise ValueError('ALT_READBACK_MISMATCH')
    actual_photo=requests.get(actual['source_url'],timeout=30);actual_photo.raise_for_status()
    if hashlib.sha256(actual_photo.content).hexdigest()!=row['image_sha256']:raise ValueError('PUBLISHED_MEDIA_BYTES_CHANGED_RECONCILE')
    return {'type':'image','key':row['repair_key'],'status':'VERIFIED','post_url':after['link'],'new_media_id':media['id'],'new_photo_url':media['source_url'],'image_sha256':row['image_sha256'],'title_body_slug_state_preserved':True,'alt_verified':True}

def replace_image_tag(body,old_url,new_url,alt):
    changed=0
    def transform(match):
        nonlocal changed
        original=match.group(0);tag=BeautifulSoup(original,'html.parser').find('img')
        if not tag or html.unescape(tag.get('src',''))!=html.unescape(old_url):return original
        tag['src']=new_url;tag['alt']=alt;changed+=1;return str(tag)
    content=re.sub(r'<img\b[^>]*>',transform,body,flags=re.I)
    if changed!=1:raise ValueError('EXACTLY_ONE_REVIEWED_IMAGE_REQUIRED')
    return content

def blogger_photo(row,headers):
    endpoint=f"https://www.googleapis.com/blogger/v3/blogs/{row['blog_id']}/posts/{row['id']}"
    before=get(endpoint,headers=headers)
    if before.get('title')!=row['title']:raise ValueError('EXACT_BLOGGER_TITLE_MISMATCH')
    save(row['repair_key'].replace(':','-')+'-backup.json',before)
    approved_bytes(row)
    public_url='https://raw.githubusercontent.com/huh0303-cmyk/-WP-QWEN-autobot/main/'+row['asset_path']
    fetched=requests.get(public_url,timeout=30);fetched.raise_for_status()
    if hashlib.sha256(fetched.content).hexdigest()!=row['image_sha256']:raise ValueError('PUBLIC_ASSET_HASH_MISMATCH')
    if public_url not in before['content']:
        updated=replace_image_tag(before['content'],row['url'],public_url,row['approved_alt'])
        response=requests.patch(endpoint,headers=headers,json={'content':updated},timeout=30);response.raise_for_status()
    after=get(endpoint,headers=headers)
    if public_url not in after['content']:raise ValueError('BLOGGER_IMAGE_READBACK_MISMATCH')
    for field in ['title','url','labels','published','status']:
        if after.get(field)!=before.get(field):raise ValueError('UNRELATED_BLOGGER_FIELD_CHANGED_'+field)
    if BeautifulSoup(after['content'],'html.parser').get_text()!=BeautifulSoup(before['content'],'html.parser').get_text():raise ValueError('BLOGGER_BODY_TEXT_CHANGED')
    return {'type':'image','key':row['repair_key'],'status':'VERIFIED','post_url':after['url'],'new_photo_url':public_url,'image_sha256':row['image_sha256'],'title_text_url_labels_state_preserved':True}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',required=True,choices=['title','pilot','approved']);args=parser.parse_args()
    plan=json.loads(PLAN.read_text(encoding='utf-8'));results=[]
    headers={'Authorization':'Bearer '+token()} if args.stage in ['title','approved'] else {}
    if args.stage=='title':rows=plan['title_changes']
    else:
        approved=json.loads((ROOT/'config/title_image_approved_20261205.json').read_text(encoding='utf-8'))
        rows=approved['images']
        if args.stage=='pilot':rows=[r for r in rows if r['repair_key']=='wp_khealth365:16691']
    cfg=json.loads((ROOT/'config/automation_hub_sites.json').read_text(encoding='utf-8'));sites=cfg if isinstance(cfg,list) else cfg['sites'];by={s['site_id']:s for s in sites}
    for row in rows:
        try:
            result=blogger_title(row,headers) if args.stage=='title' else (blogger_photo(row,headers) if row['site'].startswith('blogger_') else wp_photo(row,by[row['site']]))
        except Exception as exc:result={'key':row.get('repair_key',str(row['id'])),'status':'RECONCILIATION_REQUIRED','error_type':type(exc).__name__,'reason':str(exc) if isinstance(exc,ValueError) else 'Inspect backed-up exact stage; never repeat an ambiguous write blindly.'}
        results.append(result);save('receipts.json',{'stage':args.stage,'results':results});print(json.dumps(result),flush=True)
    if any(r['status']!='VERIFIED' for r in results):raise SystemExit('INCOMPLETE_REPAIR: healthy exact items continued; failed items require reconciliation')
if __name__=='__main__':main()
