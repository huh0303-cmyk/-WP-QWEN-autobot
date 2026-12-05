"""Read-only capture of exact recovery receipts for editorial review."""
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
ROOT = Path(__file__).resolve().parents[1]

def inspect(row):
    out = dict(row)
    try:
        res = requests.get(row['url'], timeout=(10, 30), headers={'User-Agent':'LondonPublisherQualityAudit/1.0'})
        res.raise_for_status()
        soup = BeautifulSoup(res.content, 'html.parser')
        article = next((node for selector in ['.entry-content', '.post-body', '[itemprop="articleBody"]', 'article'] if (node := soup.select_one(selector))), None)
        if article is None:
            raise ValueError('Article container unavailable; manual review required')
        for tag in article.select('script, style, nav, noscript'): tag.decompose()
        text = article.get_text('\n', strip=True)
        images = [{'src':urljoin(res.url, img.get('src','')), 'alt':img.get('alt',''), 'width':img.get('width'), 'height':img.get('height')} for img in article.select('img')]
        if not images:
            image = soup.select_one('meta[property="og:image"]')
            if image: images = [{'src':urljoin(res.url,image.get('content','')), 'alt':None,'location':'og:image only; body alt not established'}]
        out.update(http=res.status_code, final_url=res.url, current_title=(soup.find('h1') or soup.title).get_text(' ', strip=True),
                   body_characters=len(re.sub(r'\s+', '', text)), article_text=text,
                   headings=[h.get_text(' ',strip=True) for h in article.select('h2,h3')],
                   links=[{'text':a.get_text(' ',strip=True),'url':urljoin(res.url,a['href'])} for a in article.select('a[href]')],
                   images=images, body_sha256=hashlib.sha256(text.encode()).hexdigest(),
                   capture_status='CAPTURED_NOT_EDITORIALLY_APPROVED')
    except Exception as exc:
        out.update(capture_status='UNAVAILABLE', error=type(exc).__name__+': '+str(exc))
    return out

def main():
    source=json.loads((ROOT/'docs/evidence/publishing-receipts-recovery-2026-12-05.json').read_text(encoding='utf-8-sig'))
    with cf.ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(inspect,source['publications']))
    payload={'checked_at_kst':dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(),'executor':'Codex; Antigravity delegated execution unavailable','read_only':True,'fact_check_complete':False,'publications':rows}
    target=ROOT/'reports/recovery-content-capture-20261205.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    for i,r in enumerate(rows): print(json.dumps({'index':i,'url':r['url'],'title':r.get('current_title'),'chars':r.get('body_characters'),'status':r['capture_status'],'images':len(r.get('images',[]))},ensure_ascii=True))
if __name__=='__main__': main()
