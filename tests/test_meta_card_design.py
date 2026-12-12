import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT))

import meta_card_design as m
from meta_12_publisher import caption_matches_platform


def test_seoulmall_url_matches_owner_confirmed_storefront():
    from automation_hub.seoulmall_widget import CANONICAL_HUB
    cfg = json.loads((ROOT / 'config/seoulmall_sns_link.json').read_text(encoding='utf-8'))
    assert cfg['url'] == CANONICAL_HUB == 'https://influencers.coupang.com/s/seoulshop'
    assert cfg['display_url'] in cfg['url']
    assert '쿠팡 파트너스' in cfg['disclosure']


def test_footer_appended_once_and_strippable():
    body = '목도리는 길이랑 폭부터 확인해 봐.\n너는 어떻게 두르는 편이야?'
    assert caption_matches_platform(body, 'threads')
    for platform in ('instagram', 'threads'):
        full = m.with_seoulmall(body, platform)
        assert 'seoulshop' in full and '쿠팡 파트너스' in full
        assert m.with_seoulmall(full, platform) == full
        assert m.strip_seoulmall(full) == body
    assert 'https://influencers.coupang.com/s/seoulshop' in m.with_seoulmall(body, 'threads')
    assert len(m.with_seoulmall('가' * 180, 'threads')) <= 500


def test_editorial_card_renders_checklist_and_prose(tmp_path):
    from PIL import Image
    account = {'key': 'seoul_jisoo1', 'instagram': 'seoul_jisoo1', 'threads': 'seoul_jisoo1', 'topic': 'tips'}
    post = {'image_title': '목도리 길이 확인', 'image_subtitle': '',
            'card_text': '1. 하나\n설명 하나\n\n2. 둘\n설명 둘\n\n3. 셋\n설명 셋'}
    for platform, ext in (('instagram', 'jpg'), ('threads', 'png')):
        out = tmp_path / f'c.{ext}'
        m.render_editorial_card(out, account, {'platform': platform, 'date_kst': '2026-12-12'}, post)
        assert Image.open(out).size == (1080, 1350)
    journal = {'key': 'seoul_journal1', 'instagram': 'seoul_journal1', 'threads': 'seoul_journal1', 'topic': 'news'}
    prose = {'image_title': '2027 예산', 'card_text': '내년 예산은 825조 원 규모로 확정됐다.\n출처: 정책브리핑'}
    m.render_editorial_card(tmp_path / 'j.png', journal, {'platform': 'threads', 'date_kst': '2026-12-12'}, prose)
