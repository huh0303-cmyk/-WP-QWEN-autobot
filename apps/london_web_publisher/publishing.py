"""Local, explicitly requested WordPress publishing. No GitHub/server dependency."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import html
import json
import re
from difflib import SequenceMatcher
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import requests


class Uncertain(RuntimeError):
    pass


def normalize_site(value):
    raw = str(value or '').strip().rstrip('/')
    if '://' in raw and not raw.startswith('https://'):
        raise ValueError('워드프레스 HTTPS 주소를 입력해 주세요.')
    if not raw.startswith('https://'):
        raw = 'https://' + raw
    parsed = urlparse(raw)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.port not in (None, 443)
            or parsed.hostname in {'localhost', '127.0.0.1'}):
        raise ValueError('워드프레스 HTTPS 주소를 입력해 주세요.')
    return raw


def wp(site, method, path, **kwargs):
    response = requests.request(method, site['url'] + '/wp-json/wp/v2/' + path,
        auth=(site['username'], site['password']), timeout=45, allow_redirects=False, **kwargs)
    if response.status_code not in {200, 201}:
        if response.status_code in {401, 403}:
            raise RuntimeError('워드프레스 사용자명·애플리케이션 비밀번호·글쓰기 권한을 확인해 주세요.')
        raise RuntimeError(f'워드프레스 연결 오류 (HTTP {response.status_code}).')
    return response.json()


def categories(site):
    found = []
    for page in range(1, 21):
        rows = wp(site, 'GET', 'categories', params={'per_page': 100, 'page': page, 'hide_empty': 'false'})
        if not isinstance(rows, list):
            raise RuntimeError('카테고리 목록을 읽지 못했습니다.')
        found.extend({'id': int(row['id']), 'name': html.unescape(row['name'])} for row in rows)
        if len(rows) < 100:
            return found
    raise RuntimeError('카테고리 수가 너무 많습니다. 관리자에게 확인해 주세요.')


def connect_site(data):
    site = {'url': normalize_site(data.get('url')), 'username': str(data.get('username') or '').strip(),
            'password': str(data.get('password') or '').strip(), 'language': data.get('language', 'ko')}
    if not site['username'] or ':' in site['username'] or not site['password'] or site['language'] not in {'ko', 'en'}:
        raise ValueError('사용자명·애플리케이션 비밀번호·언어를 확인해 주세요.')
    user = wp(site, 'GET', 'users/me', params={'context': 'edit'})
    caps = user.get('capabilities') or {}
    if not user.get('id') or not caps.get('edit_posts'):
        raise ValueError('이 계정에는 워드프레스 글쓰기 권한이 없습니다.')
    site.update(id=hashlib.sha256(site['url'].encode()).hexdigest()[:16],
                name=str(data.get('name') or urlparse(site['url']).hostname).strip()[:80],
                can_publish=bool(caps.get('publish_posts')), can_upload=bool(caps.get('upload_files')),
                can_manage_terms=bool(caps.get('manage_categories')),
                categories=categories(site))
    return site


def validate_job(data, config):
    if not isinstance(data, dict):
        raise ValueError('올바른 발행 요청이 아닙니다.')
    site = next((s for s in config['sites'] if s['id'] == data.get('site_id')), None)
    if not site:
        raise ValueError('등록한 사이트를 선택해 주세요.')
    count = data.get('image_count')
    if type(count) is not int or not 0 <= count <= 4:
        raise ValueError('이미지는 0~4장입니다.')
    category = data.get('category_id')
    if type(category) is not int or category not in {c['id'] for c in site['categories']}:
        raise ValueError('사이트의 카테고리를 선택해 주세요.')
    keyword = str(data.get('keyword') or '').strip()
    if not 2 <= len(keyword) <= 120 or any(c in keyword for c in '<>\r\n'):
        raise ValueError('주제 키워드는 2~120자로 입력해 주세요.')
    if count and not site.get('can_upload'):
        raise ValueError('이 워드프레스 계정은 이미지 업로드 권한이 없습니다.')
    mode = data.get('mode', 'publish')
    if mode not in {'draft', 'publish'} or (mode == 'publish' and not site.get('can_publish')):
        raise ValueError('이 계정의 공개 발행 권한을 확인해 주세요.')
    provider = data.get('provider', 'gemini')
    if provider not in {'gemini', 'chatgpt'}:
        raise ValueError('AI를 선택해 주세요.')
    return dict(site_id=site['id'], category_id=category, keyword=keyword, image_count=count,
                mode=mode, provider=provider), site


def prompt_for(site, payload):
    language = 'Korean' if site['language'] == 'ko' else 'English'
    category = next(c['name'] for c in site['categories'] if c['id'] == payload['category_id'])
    return f'''Write an original, accurate WordPress article in {language} for {site['name']}.
Topic: {payload['keyword']}
Category: {category}
Target: 2500–4000 non-whitespace characters of body text, excluding HTML and metadata.
Natural title; no decorative year in the title. Use H2/H3, practical details, 3–5 FAQs,
a short summary, and a useful conclusion. Do not invent statistics, personal experiences,
quotes, prices or sources. Use official sources for material factual claims. If current
facts cannot be verified or the subject needs professional review, set review_required=true.
No affiliate links, ads or product cards are requested for this standalone article.
Body HTML may use p,h2,h3,ul,ol,li,strong,em,table,thead,tbody,tr,th,td,blockquote,a,br.
Do not include images in the HTML. Provide {payload['image_count']} different English
image prompts matching specific article sections: an editorial illustration without
words, logos or fake documents. Never fabricate documentary evidence of actual events.
Return exactly one JSON object, no explanation:
{{"title":"...","content_html":"...","excerpt":"...","tags":["..."],
"image_prompts":["..."],"review_required":false,"sources":[{{"title":"...","url":"https://..."}}]}}
'''


def sanitize(body):
    soup = BeautifulSoup(str(body), 'html.parser')
    allowed = {'p','h2','h3','ul','ol','li','strong','em','table','thead','tbody','tr','th','td','blockquote','a','br'}
    for tag in list(soup.find_all(True)):
        if tag.parent is None:
            continue
        if tag.name in {'script','style','iframe','object','embed','form','img'}:
            tag.decompose()
        elif tag.name not in allowed:
            tag.unwrap()
        else:
            href = str(tag.get('href') or '')
            tag.attrs = {}
            if tag.name == 'a' and urlparse(href).scheme == 'https':
                tag['href'] = href
                tag['rel'] = 'noopener'
    return str(soup)


def check_article(article, count):
    if not isinstance(article, dict) or not isinstance(article.get('title'), str):
        raise ValueError('AI가 올바른 글 형식으로 응답하지 않았습니다.')
    title = BeautifulSoup(article['title'], 'html.parser').get_text(' ', strip=True)
    if not 8 <= len(title) <= 140:
        raise ValueError('제목 길이를 확인해야 합니다.')
    body = sanitize(article.get('content_html', ''))
    soup = BeautifulSoup(body, 'html.parser')
    length = len(re.sub(r'\s+', '', soup.get_text(' ', strip=True)))
    if not 2500 <= length <= 4000 or len(soup.find_all('h2')) < 3:
        raise ValueError('본문 길이·소제목 검증을 통과하지 못했습니다. 자동 게시하지 않았습니다.')
    prompts = article.get('image_prompts') or []
    if not isinstance(prompts, list) or len(prompts) < count or any(not isinstance(p, str) or len(p.strip()) < 8 for p in prompts[:count]):
        raise ValueError('이미지 기획 수가 요청과 다릅니다.')
    if type(article.get('review_required')) is not bool:
        raise ValueError('AI가 검토 필요 여부를 명시하지 않았습니다.')
    tags = article.get('tags') or []
    if not isinstance(tags, list):
        raise ValueError('태그 형식 오류')
    needs_review = article['review_required'] or bool(re.search(
        r'(?i)medical|vaccine|treatment|diagnosis|tax\b|visa\b|investment|legal\b|health|의료|치료|백신|세금|비자|투자|법률|건강', title))
    return {**article, 'title': title, 'content_html': body, 'chars': length, 'review_required': needs_review,
            'tags': [str(t).strip()[:40] for t in tags[:5] if str(t).strip()],
            'image_prompts': prompts[:count]}


def image_fingerprint(data):
    from PIL import Image
    from io import BytesIO
    with Image.open(BytesIO(data)) as original:
        small = list(original.convert('L').resize((9, 8)).getdata())
    return sum((small[y*9+x] > small[y*9+x+1]) << (y*8+x) for y in range(8) for x in range(8))


def tag_ids(site, tags):
    ids = []
    for name in tags:
        found = wp(site, 'GET', 'tags', params={'search': name, 'per_page': 30})
        exact = next((x for x in found if html.unescape(x['name']).casefold() == name.casefold()), None)
        if not exact:
            if not site.get('can_manage_terms'):
                continue
            exact = wp(site, 'POST', 'tags', json={'name': name})
        ids.append(int(exact['id']))
    return ids


def compose(article, images):
    soup = BeautifulSoup(article['content_html'], 'html.parser')
    headings = soup.find_all('h2')
    for index, image in enumerate(images[1:]):
        figure = soup.new_tag('figure')
        figure.append(soup.new_tag('img', src=image['source_url'], alt=image['alt']))
        if index < len(headings):
            headings[index].insert_before(figure)
        else:
            soup.append(figure)
    return str(soup)


def upload(site, job_id, index, image, alt):
    slug = f'london-local-{job_id}-{index}'
    prior = wp(site, 'GET', 'media', params={'slug': slug, 'context': 'edit'})
    media = prior[0] if prior else wp(site, 'POST', 'media', data=image['data'], headers={
        'Content-Type': 'image/jpeg', 'Content-Disposition': f'attachment; filename="{slug}.jpg"'})
    media = wp(site, 'POST', f"media/{int(media['id'])}", json={'slug': slug, 'alt_text': alt})
    if media.get('alt_text') != alt or urlparse(media.get('source_url', '')).netloc != urlparse(site['url']).netloc:
        raise RuntimeError('이미지 업로드·대체텍스트 검증 실패')
    return {**media, 'alt': alt}


def verify(site, post_id, payload, media, expected):
    post = wp(site, 'GET', f'posts/{int(post_id)}', params={'context': 'edit'})
    if post.get('status') != expected or payload['category_id'] not in post.get('categories', []):
        raise RuntimeError('게시 상태·카테고리 검증 실패')
    if len(media) != payload['image_count'] or (media and int(post.get('featured_media', 0)) != int(media[0]['id'])):
        raise RuntimeError('대표 이미지 수·지정 검증 실패')
    body = post.get('content', {}).get('raw', '')
    for image in media[1:]:
        if image['source_url'] not in html.unescape(body):
            raise RuntimeError('본문 이미지 검증 실패')
    link = post.get('link', '')
    if urlparse(link).scheme != 'https' or urlparse(link).netloc != urlparse(site['url']).netloc:
        raise RuntimeError('게시 URL 검증 실패')
    if expected == 'publish':
        page = requests.get(link, timeout=40, allow_redirects=False)
        page.raise_for_status()
        public = BeautifulSoup(page.text, 'html.parser')
        title = BeautifulSoup(post['title']['rendered'], 'html.parser').get_text(' ', strip=True)
        if page.status_code != 200 or title not in public.get_text(' ', strip=True):
            raise RuntimeError('공개 페이지 제목 검증 실패')
        image_tags = html.unescape(' '.join(str(t) for t in public.find_all('img')))
        for image in media:
            filename = urlparse(image['source_url']).path.rsplit('/',1)[-1].rsplit('.',1)[0]
            if filename not in image_tags:
                raise RuntimeError('공개 페이지 이미지 검증 실패')
    return post


def publish(site, job_id, payload, article, images, update):
    slug = 'london-local-' + job_id
    if wp(site, 'GET', 'posts', params={'slug': slug, 'status': 'any', 'context': 'edit'}):
        raise Uncertain('동일 작업 글이 이미 있습니다. 기존 글을 확인해 주세요.')
    recent = wp(site, 'GET', 'posts', params={'per_page': 30, 'status': 'publish', '_fields': 'title'})
    normalize = lambda text: re.sub(r'\s+', '', html.unescape(re.sub('<[^>]+>', '', text))).casefold()
    if any(SequenceMatcher(None,normalize(row['title']['rendered']),normalize(article['title'])).ratio() >= .85 for row in recent):
        raise ValueError('최근 글과 제목이 중복됩니다. 다른 주제로 작성해 주세요.')
    update(stage='upload', message='이미지와 글을 워드프레스에 저장하고 있습니다.')
    media = [upload(site, job_id, i, image, article['image_prompts'][i][:180]) for i, image in enumerate(images)]
    tag_list = tag_ids(site, article['tags'])
    post_data = {'title': article['title'], 'slug': slug, 'status': 'draft', 'content': compose(article, media),
                 'categories': [payload['category_id']], 'tags': tag_list,
                 'featured_media': media[0]['id'] if media else 0,
                 'excerpt': str(article.get('excerpt') or '')[:350], 'comment_status': 'closed', 'ping_status': 'closed'}
    try:
        post = wp(site, 'POST', 'posts', json=post_data)
    except Exception as exc:
        raise Uncertain('초안 저장 결과가 불확실합니다. 재발행하지 말고 기존 글을 확인하세요.') from exc
    update(post_id=post['id'], url=post.get('link', ''), stage='verify', message='저장한 글·이미지·카테고리를 확인하고 있습니다.')
    try:
        verify(site, post['id'], payload, media, 'draft')
        review = bool(article.get('review_required'))
        if payload['mode'] == 'publish' and not review:
            wp(site, 'POST', f"posts/{int(post['id'])}", json={'status':'publish'})
            verified = verify(site, post['id'], payload, media, 'publish')
            status = 'published'
        else:
            verified, status = post, 'review_required' if review else 'draft'
    except Exception as exc:
        raise Uncertain('글은 저장됐지만 최종 검증이 필요합니다. 같은 작업을 새로 발행하지 마세요.') from exc
    return {'status': status, 'post_id': post['id'], 'url': verified['link'], 'title': article['title'],
            'image_count': len(media), 'chars': article['chars'], 'verified_at': datetime.now(timezone.utc).isoformat(),
            'edit_url': f"{site['url']}/wp-admin/post.php?post={int(post['id'])}&action=edit"}
