"""Back up and hold only the independently checked false recovery article."""
import json
import os
from pathlib import Path
import requests

def main():
    endpoint='https://kworld365.com/wp-json/wp/v2/posts/2115'
    expected='K-pop Demon Hunters: Agency Production Milestones Confirmed'
    auth=(os.environ['WP_USER'],os.environ['KWORLD365COM'])
    if not auth[1]: raise RuntimeError('Exact site credential missing; no mutation')
    response=requests.get(endpoint,params={'context':'edit'},auth=auth,timeout=30)
    response.raise_for_status()
    post=response.json()
    if post.get('id')!=2115 or post.get('title',{}).get('raw')!=expected:
        raise RuntimeError('Exact post/title mismatch; no mutation')
    directory=Path('artifacts'); directory.mkdir(exist_ok=True)
    (directory/'kworld2115-backup.json').write_text(json.dumps(post,ensure_ascii=False,indent=2),encoding='utf-8')
    if post.get('status')=='publish':
        changed=requests.post(endpoint,json={'status':'draft'},auth=auth,timeout=30)
        changed.raise_for_status()
    response=requests.get(endpoint,params={'context':'edit'},auth=auth,timeout=30)
    response.raise_for_status(); saved=response.json()
    assert saved['id']==2115 and saved['status']=='draft'
    assert saved['content']['raw']==post['content']['raw']
    assert saved['featured_media']==post['featured_media']
    receipt={'id':2115,'status':'draft','content_preserved':True,'featured_media_preserved':True,
             'reason':'Article calls the original KPop Demon Hunters an upcoming debut and asserts unidentified corporate filings/budgets; official Netflix source confirms June 2025 premiere and streaming availability.',
             'primary_source':'https://www.netflix.com/tudum/articles/kpop-demon-hunters-release-date-cast-news'}
    (directory/'kworld2115-hold-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(json.dumps(receipt))
if __name__=='__main__': main()
