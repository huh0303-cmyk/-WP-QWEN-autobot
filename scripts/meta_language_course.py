"""Shared, durable daily lessons; baseline must come from verified history/owner."""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/meta_language_course.json'
CACHE = ROOT / 'data/meta_language_lessons.json'
LANGUAGES = {'korean_sos1': '한국어', 'english_sos1': '영어',
             'japanese_sos1': '일본어', 'chinese_sos1': '중국어'}


def lesson_rejected(post):
    return str(post.get('quality_status', '')).startswith('REJECTED')


def validate_phrase_format(post):
    blocks = re.split(r'\n\s*\n', post.get('card_text', '').strip())
    if len(blocks) != 3:
        raise RuntimeError('Lesson requires exactly three phrase blocks')
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) != 3:
            raise RuntimeError('Each phrase needs three content lines')
        phrase = re.split(r'\s+[·•]\s+', lines[0], maxsplit=1)
        if len(phrase) != 2 or not any('LATIN' in unicodedata.name(c, '') for c in phrase[1]):
            raise RuntimeError('Each phrase requires Latin romanization')
        pronunciation, separator, meaning = lines[1].partition('|')
        if (not separator or not meaning.strip() or not re.search('[가-힣]', pronunciation)
                or any('LATIN' in unicodedata.name(c, '') for c in pronunciation)):
            raise RuntimeError('Korean pronunciation/meaning line is invalid')


def receipts():
    rows = []
    for name in ('meta_12_publishing_receipts.json', 'threads_6_publishing_receipts.json', 'facebook_daily_receipts.json'):
        path = ROOT / 'data' / name
        if path.exists():
            rows.extend(json.loads(path.read_text(encoding='utf-8')).values())
    native = ROOT / 'data/sns_native_publication_receipts.json'
    if native.exists():
        for row in json.loads(native.read_text(encoding='utf-8')).values():
            if (row.get('status') == 'PUBLISHED' and row.get('platform') == 'tiktok'
                    and row.get('brand_id') == 7080348 and row.get('target_handle') == 'seoultopik'
                    and str(row.get('public_url', '')).startswith('https://www.tiktok.com/@seoultopik/video/')):
                rows.append(dict(row, account_key='korean_sos1'))
    return rows


def daily_already_attempted(slot, rows):
    """Manual/bootstrap and old second-slot reservations cannot bypass daily cap."""
    if slot['account_key'] not in LANGUAGES:
        return False
    return any(r.get('account_key') == slot['account_key'] and
               r.get('platform') == slot['platform'] and
               str(r.get('at_kst', r.get('published_at_kst', '')))[:10] == slot['date_kst'] and
               r.get('status') != 'PREVIEW' for r in rows)


def lesson_post(account, platform, slot, generator):
    key, day = account['key'], slot['date_kst']
    config = json.loads(CONFIG.read_text(encoding='utf-8'))
    baseline = config['last_verified_lesson'][key]
    if not isinstance(baseline, int) or isinstance(baseline, bool) or not 0 <= baseline <= 100:
        raise RuntimeError('Last lesson number needs verified history/owner input; refusing to reset to 1')
    lessons = json.loads(CACHE.read_text(encoding='utf-8')) if CACHE.exists() else {}
    cache_key = f'{day}:{key}'
    if cache_key not in lessons:
        completed = [r.get('lesson_number', baseline) for r in receipts()
                     if r.get('account_key') == key and r.get('status') == 'PUBLISHED' and not lesson_rejected(r) and isinstance(r.get('lesson_number', baseline), int)]
        number = max([baseline] + completed) + 1
        if number > 100:
            raise RuntimeError('100 lessons completed; no automatic restart')
        topic = config.get('topics', ['Basic practical conversation'] * 100)[number - 1]
        if number == 5:
            topic = 'Apologizing: saying sorry; not apples or fruit'
        lesson_account = dict(account, topic=f"Beginner lesson {number}/100: {topic}")
        prior = tuple(r.get('card_text', r.get('caption', '')) for r in receipts() if r.get('account_key') == key)
        reviewed_path = CONFIG.with_name('meta_language_reviewed_lessons.json')
        reviewed = json.loads(reviewed_path.read_text(encoding='utf-8')) if reviewed_path.exists() else {}
        post = reviewed.get(str(number), {}).get(key)
        if post is None:
            post = generator(lesson_account, platform, slot, None, prior)
        if number == 5 and re.search(r'苹果|蘋果|\bapples?\b',post['card_text'],re.IGNORECASE):
            raise RuntimeError('Apology lesson contains fruit topic; editorial review required')
        validate_phrase_format(post)
        lessons[cache_key] = dict(post, lesson_number=number)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(lessons, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    post = dict(lessons[cache_key])
    if lesson_rejected(post):
        raise RuntimeError('Existing daily lesson rejected for topic mismatch or pronunciation format; no cross-platform reuse')
    validate_phrase_format(post)
    number = post['lesson_number']
    post['image_title'] = f'오늘의 {LANGUAGES[key]} 초급'
    post['image_subtitle'] = f'{number}강/100강 · 하루 3문장'
    post['tts'] = {'requested_provider': 'Pinokio-installed TTS', 'status': 'AWAITING_CONNECTED_PC_AND_VERIFIED_ENGINE', 'language': account.get('language', ''), 'repetitions': 3, 'texts': [re.sub(r'^[①②③1-3][.、)\s]*', '', re.split(r'\s+[·•]\s+', b.splitlines()[0], maxsplit=1)[0]) for b in re.split(r'\n\s*\n', post['card_text'].strip())]}
    post['caption'] = (f'📚 오늘의 {LANGUAGES[key]} 초급 · {number}강/100강\n'
                       '①② 기초 표현 + ③ 실생활 한마디 ✨\n'
                       '카드 보고 세 번 따라 해 봐! 💬 어떤 문장부터 써볼래?')
    return post

