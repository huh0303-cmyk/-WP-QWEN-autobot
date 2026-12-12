"""Shared card design: editorial checklist/news cards and the SeoulMall band."""
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SEOULMALL_CONFIG = ROOT / 'config/seoulmall_sns_link.json'
EDITORIAL_PALETTES = {
    'seoul_jisoo1': ('#4B2E5C', '#F6C9DF', 'SEOUL JISOO', 'TIP', '오늘의 생활 체크리스트'),
    'seoul_journal1': ('#1F2B3A', '#BFD3E6', '서울저널', 'NEWS', '오늘의 정책·시사 브리핑'),
}
FALLBACK_PALETTE = ('#2D3745', '#D7DEE7', 'SEOUL', 'SNS', '')
SANS = ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        str(Path.home()/'.cache/london-project/fonts/NotoSansCJKkr-Regular.otf'),
        'C:/Windows/Fonts/malgun.ttf')
SANS_BOLD = ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
             str(Path.home()/'.cache/london-project/fonts/NotoSansCJKkr-Bold.otf'),
             'C:/Windows/Fonts/malgunbd.ttf')


def seoulmall_config():
    if not SEOULMALL_CONFIG.is_file():
        return None
    cfg = json.loads(SEOULMALL_CONFIG.read_text(encoding='utf-8'))
    if not cfg.get('enabled') or not str(cfg.get('url', '')).startswith('https://'):
        return None
    return cfg


def caption_footer(platform, cfg=None):
    cfg = cfg if cfg is not None else seoulmall_config()
    if not cfg:
        return ''
    template = cfg['threads_caption_footer'] if platform == 'threads' else cfg['instagram_caption_footer']
    return template.format(url=cfg['url'], display_url=cfg['display_url'], disclosure=cfg['disclosure'])


def with_seoulmall(caption, platform, cfg=None):
    footer = caption_footer(platform, cfg)
    if not footer or footer in caption:
        return caption
    return caption.rstrip() + '\n\n' + footer


def strip_seoulmall(caption, cfg=None):
    """Return the original body so duplicate checks compare like with like."""
    for platform in ('instagram', 'threads'):
        footer = caption_footer(platform, cfg)
        if footer and caption.endswith(footer):
            return caption[:-len(footer)].rstrip()
    return caption


def _fonts():
    regular = next((p for p in SANS if Path(p).exists()), None)
    bold = next((p for p in SANS_BOLD if Path(p).exists()), regular)
    if not regular:
        raise RuntimeError('Multilingual card font missing; publication blocked')
    return regular, bold


def _writer(d, regular, bold):
    def font(size, heavy=False):
        return ImageFont.truetype(bold if heavy else regular, size)

    def text(x, y, value, size, fill, heavy=False, max_width=870, min_size=18):
        f = font(size, heavy)
        while f.getlength(value) > max_width and size > min_size:
            size -= 1
            f = font(size, heavy)
        if f.getlength(value) > max_width:
            raise RuntimeError('Card line too long')
        d.text((x, y), value, font=f, fill=fill)
        return size
    return font, text


def draw_seoulmall_band(d, regular, bold, top, ink, accent, cfg=None):
    """Bottom band (top..top+118). Returns False when the link is disabled."""
    cfg = cfg if cfg is not None else seoulmall_config()
    if not cfg:
        return False
    font, text = _writer(d, regular, bold)
    d.rounded_rectangle((64, top, 1016, top+92), radius=24, fill=ink)
    d.rounded_rectangle((84, top+20, 196, top+72), radius=14, fill=accent)
    text(98, top+27, 'SHOP', 26, ink, True, max_width=90)
    text(218, top+12, cfg['brand'] + '  ·  ' + cfg['card_cta'], 27, '#FFFFFF', True, max_width=780)
    text(218, top+52, cfg['display_url'], 22, accent, max_width=780)
    text(66, top+102, cfg['card_disclosure'], 17, '#7A818A', max_width=720, min_size=14)
    return True


def _wrap(value, f, width):
    lines, line = [], ''
    for token in re.findall(r'\S+|\s+', value):
        pieces = list(token) if f.getlength(token) > width else [token]
        for piece in pieces:
            if line and f.getlength(line+piece) > width:
                lines.append(line.rstrip())
                line = ''
            line += piece.lstrip() if not line else piece
    if line.strip():
        lines.append(line.rstrip())
    return lines


def _checklist(card_text):
    """Parse '1. 제목\\n설명' blocks; None when the text is free prose."""
    blocks = [b.strip() for b in re.split(r'\n\s*\n', card_text.strip()) if b.strip()]
    items = []
    for block in blocks:
        lines = [x.strip() for x in block.splitlines() if x.strip()]
        m = re.match(r'^(\d+)[.)]\s*(.+)$', lines[0])
        if not m or not 2 <= len(blocks) <= 4:
            return None
        items.append((m.group(2), ' '.join(lines[1:])))
    return items


def render_editorial_card(path, account, slot, post, cfg=None):
    regular, bold = _fonts()
    ink, accent, label, code, kicker = EDITORIAL_PALETTES.get(account['key'], FALLBACK_PALETTE)
    im = Image.new('RGB', (1080, 1350), '#F4F2ED')
    d = ImageDraw.Draw(im)
    font, text = _writer(d, regular, bold)
    d.rectangle((0, 0, 1080, 360), fill=ink)
    d.rounded_rectangle((64, 54, 64+max(88, int(font(26, True).getlength(code))+40), 108), radius=14, fill=accent)
    text(84, 61, code, 26, ink, True)
    text(64+max(88, int(font(26, True).getlength(code))+40)+22, 62, label, 28, '#FFFFFF', True)
    title = (post.get('image_title') or account.get('topic', '')).strip()
    title_font = font(60, True)
    title_lines = _wrap(title, title_font, 950)[:2]
    for i, line in enumerate(title_lines):
        text(64, 136+i*74, line, 60 if len(title_lines) == 1 else 52, '#FFFFFF', True, max_width=950)
    sub = (post.get('image_subtitle') or kicker).strip()
    if sub:
        text(66, 136+len(title_lines)*74+14, sub, 26, accent, max_width=950)
    date = str(slot.get('date_kst', ''))
    if date:
        text(820, 66, date, 22, '#D9DEE5', max_width=196)

    body_top, body_bottom = 400, 1150
    items = _checklist(post.get('card_text') or '')
    if items:
        gap = 22
        h = (body_bottom-body_top-gap*(len(items)-1))//len(items)
        for i, (head, desc) in enumerate(items):
            top = body_top + i*(h+gap)
            d.rounded_rectangle((64, top+5, 1016, top+h+5), radius=26, fill='#E6E3DD')
            d.rounded_rectangle((64, top, 1016, top+h), radius=26, fill='#FFFFFF')
            d.rounded_rectangle((64, top+24, 70, top+h-24), radius=3, fill=ink)
            d.rounded_rectangle((90, top+26, 152, top+72), radius=12, fill=accent)
            text(105, top+27, f'{i+1:02}', 27, ink, True)
            text(176, top+22, head, 38, ink, True, max_width=810)
            for size in range(34, 21, -1):
                f = font(size)
                lines = _wrap(desc, f, 880)
                if 84 + len(lines)*(size+12) <= h-12:
                    break
            else:
                raise RuntimeError('Checklist item does not fit the card')
            for j, line in enumerate(lines):
                d.text((100, top+84+j*(size+12)), line, font=f, fill='#364250')
    else:
        d.rounded_rectangle((64, body_top+5, 1016, body_bottom+5), radius=26, fill='#E6E3DD')
        d.rounded_rectangle((64, body_top, 1016, body_bottom), radius=26, fill='#FFFFFF')
        d.rounded_rectangle((64, body_top+30, 70, body_bottom-30), radius=3, fill=ink)
        value = (post.get('card_text') or post.get('caption') or '').strip()
        for size in range(36, 21, -2):
            f = font(size)
            lines = []
            for para in value.splitlines():
                lines.extend(_wrap(para, f, 860) if para.strip() else [''])
            if len(lines)*(size+16) <= body_bottom-body_top-70:
                break
        else:
            raise RuntimeError('Card text does not fit; publication blocked')
        for j, line in enumerate(lines):
            d.text((104, body_top+36+j*(size+16)), line, font=f, fill='#2B3440')

    handle = '@' + account[slot['platform']]
    if draw_seoulmall_band(d, regular, bold, 1186, ink, accent, cfg):
        text(800, 1286, handle, 22, ink, True, max_width=216)
    else:
        d.line((64, 1214, 1016, 1214), fill='#D6D5CF', width=2)
        text(64, 1240, handle, 26, ink, True, max_width=540)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if slot['platform'] == 'instagram':
        im.save(path, format='JPEG', quality=95, subsampling=0)
    else:
        im.save(path, format='PNG', optimize=True)
