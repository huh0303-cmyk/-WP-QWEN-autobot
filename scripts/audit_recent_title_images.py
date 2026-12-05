"""Read-only 14-day network audit. A failed inventory is never a clean result."""
import concurrent.futures as cf
import datetime as dt
import html
import json
import os
import re
import sys
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import audit_titles_images_v2 as audit

CUTOFF=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=14)).isoformat().replace('+00:00','Z')

def wp_inventory(site):
    rows=[]
    for page in range(1,11):
        # _fields together with _embed can hide featured media; retain the full response.
        r=requests.get(site['url'].rstrip('/')+'/wp-json/wp/v2/posts',params={'status':'publish','after':CUTOFF,'per_page':100,'page':page,'_embed':'wp:featuredmedia'},timeout=(10,30))
        if r.status_code==400 and page>1: break
        r.raise_for_status(); batch=r.json()
        if not isinstance(batch,list): raise ValueError('Unexpected WordPress inventory response')
        for p in batch:
            featured=next((m.get('source_url','') for m in p.get('_embedded',{}).get('wp:featuredmedia',[]) if isinstance(m,dict)),'')
            if p.get('featured_media') and not featured: raise ValueError('Featured-media extraction incomplete; do not mark clean')
            inline=[html.unescape(u) for u in audit.IMG_RE.findall(p.get('content',{}).get('rendered','')) if not any(s in u.lower() for s in audit.SKIP_IMG)]
            rows.append({'id':p['id'],'title':audit.clean(p['title']['rendered']),'date':p.get('date_gmt') or p['date'],'link':p['link'],'featured':featured,'inline':inline})
        if len(batch)<100: return rows
    else: raise ValueError('WordPress safety page bound reached; inventory incomplete')
    return rows

def blogger_inventory(site,token):
    rows=[]; page_token=None
    for _ in range(10):
        params={'maxResults':100,'fetchBodies':'true','fetchImages':'true','status':'LIVE','startDate':CUTOFF}
        if page_token:params['pageToken']=page_token
        r=requests.get('https://www.googleapis.com/blogger/v3/blogs/'+str(site['blog_id'])+'/posts',headers={'Authorization':'Bearer '+token},params=params,timeout=(10,30))
        r.raise_for_status(); payload=r.json()
        for p in payload.get('items',[]):
            inline=list(dict.fromkeys(html.unescape(u) for u in audit.IMG_RE.findall(p.get('content','')) if not any(s in u.lower() for s in audit.SKIP_IMG)))
            images=[html.unescape(i['url']) for i in p.get('images',[]) if i.get('url')]
            urls=list(dict.fromkeys(inline+images))
            rows.append({'id':p['id'],'blog_id':str(site['blog_id']),'title':audit.clean(p.get('title','')),'date':p.get('published',''),'link':p.get('url',''),'featured':urls[0] if urls else '', 'inline':urls[1:]})
        page_token=payload.get('nextPageToken')
        if not page_token:return rows
    raise ValueError('Blogger safety page bound reached; inventory incomplete')

def main():
    cfg=json.loads((ROOT/'config/automation_hub_sites.json').read_text(encoding='utf-8'))
    sites=cfg if isinstance(cfg,list) else cfg['sites']
    wp=[dict(s,audit_key=s['site_id']) for s in sites if s['platform']=='wordpress']
    profiles=json.loads((ROOT/'config/content_engine_profiles.json').read_text(encoding='utf-8'))['profiles']
    blogs=[{'audit_key':'blogger_'+p['site_key'],'blog_id':str(p['blogspot']['destination_id'])} for p in profiles if p.get('blogspot',{}).get('destination_id')]
    if len(wp)!=27 or len(blogs)!=33: raise ValueError('Canonical 27 WP /33 Blogger scope mismatch; inspect registry')
    try:
        auth=requests.post('https://oauth2.googleapis.com/token',data={'client_id':os.environ['BLOGGER_GOOGLE_CLIENT_ID'],'client_secret':os.environ['BLOGGER_GOOGLE_CLIENT_SECRET'],'refresh_token':os.environ['BLOGGER_GOOGLE_REFRESH_TOKEN'],'grant_type':'refresh_token'},timeout=30)
        auth.raise_for_status(); token=auth.json()['access_token']
    except Exception:
        token=None
    inventories={}; status=[]
    def read(site):
        key=site['audit_key']
        try:
            if 'blog_id' in site:
                if not token: raise ValueError('Blogger credential refresh unavailable')
                posts=blogger_inventory(site,token)
            else:posts=wp_inventory(site)
            return key,posts,{'site':key,'status':'OK','posts':len(posts)}
        except Exception as exc:
            # Do not log a response URL or credential-bearing exception message.
            return key,[],{'site':key,'status':'UNAVAILABLE','error_type':type(exc).__name__}
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for key,posts,row in pool.map(read,wp+blogs):
            inventories[key]=posts;status.append(row);print(json.dumps(row),flush=True)
    titles=audit.title_findings(inventories)
    images=audit.image_findings(inventories)
    report={'checked_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'cutoff_utc':CUTOFF,'days':14,'read_only':True,'sites':status,'inventory_complete':all(r['status']=='OK' for r in status),'posts':inventories,'titles':titles,'images':images,'quality_approved':False,'notes':'Image matches are candidates requiring visual confirmation. No post or media deletion. Failed reads and fingerprint errors remain unresolved.'}
    target=ROOT/'artifacts/recent-title-image-audit-20261205.json';target.parent.mkdir(exist_ok=True);target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'sites':len(status),'available':sum(r['status']=='OK' for r in status),'posts':sum(map(len,inventories.values())),'exact_title_groups':len(titles['exact_dup_within_site'])+len(titles['exact_dup_across_sites']),'near_title_groups':len(titles['near_dup_within_site']),'duplicate_photo_groups':len(images['duplicate_groups']),'fingerprint_errors':images['fingerprint_errors']}),flush=True)
if __name__=='__main__':main()
