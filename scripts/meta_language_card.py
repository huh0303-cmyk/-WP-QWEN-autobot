"""Editorial language flashcards: real typography, three phrase panels, progress."""
from pathlib import Path
import re
from PIL import Image, ImageDraw, ImageFont

PALETTES = {
    'english_sos1': ('#16283D', '#B9E7D6', 'ENGLISH', 'EN'),
    'korean_sos1': ('#243F59', '#C5DDF8', 'KOREAN', 'KO'),
    'japanese_sos1': ('#543C50', '#F7D6D6', 'JAPANESE', 'JA'),
    'chinese_sos1': ('#583D31', '#F2D4A8', 'CHINESE', 'ZH'),
}


def render_language_card(path, account, slot, post):
    ink, accent, label, code = PALETTES[account['key']]
    regular = next((p for p in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
                               str(Path.home()/'.cache/london-project/fonts/NotoSansCJKkr-Regular.otf'),
                               'C:/Windows/Fonts/malgun.ttf') if Path(p).exists()), None)
    bold = next((p for p in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
                            str(Path.home()/'.cache/london-project/fonts/NotoSansCJKkr-Bold.otf'),
                            'C:/Windows/Fonts/malgunbd.ttf', regular) if p and Path(p).exists()), None)
    if not regular:
        raise RuntimeError('Multilingual card font missing')
    im = Image.new('RGB', (1080, 1350), '#F4F2ED')
    d = ImageDraw.Draw(im)

    def font(size, heavy=False):
        return ImageFont.truetype(bold if heavy else regular, size)

    def text(x, y, value, size, fill=ink, heavy=False, max_width=870):
        f = font(size, heavy)
        while f.getlength(value) > max_width and size > 22:
            size -= 1
            f = font(size, heavy)
        if f.getlength(value) > max_width:
            raise RuntimeError('Language card line too long; use a shorter beginner phrase')
        missing = [c for c in set(value) if c.strip()
                   and bytes(f.getmask(c)) == bytes(f.getmask('\uffff'))]
        if missing:
            raise RuntimeError('Language card font lacks required glyphs: ' +
                               ', '.join(f'U+{ord(c):04X}' for c in sorted(missing)))
        d.text((x, y), value, font=f, fill=fill)

    d.rectangle((0, 0, 1080, 370), fill=ink)
    d.rounded_rectangle((64, 54, 152, 108), radius=14, fill=accent)
    text(84, 60, code, 28, ink, True)
    text(174, 62, f'{label} SOS', 28, '#FFFFFF', True)
    n = post['lesson_number']
    text(64, 140, post['image_title'], 58, '#FFFFFF', True)
    text(67, 233, f'{n}강/100강', 44, accent, True)
    text(470, 247, '하루 3문장 · 차근차근 함께', 25, '#E2E8EE', max_width=545)
    d.rounded_rectangle((64, 323, 1016, 330), radius=3, fill='#526170')
    d.rounded_rectangle((64, 323, 64+max(10, int(952*n/100)), 330), radius=3, fill=accent)
    text(68, 391, 'TODAY’S PHRASES', 24, ink, True)
    text(760, 391, '읽기 → 따라 말하기', 24, ink, max_width=260)

    blocks = re.split(r'\n\s*\n', post['card_text'].strip())
    if len(blocks) != 3:
        raise RuntimeError('Exactly three phrase panels required')
    for i, block in enumerate(blocks):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) != 3:
            raise RuntimeError('Each phrase needs three content lines')
        original = re.sub(r'^[①②③1-3][.、)\s]*', '', lines[0])
        parts = re.split(r'\s+[·•]\s+', original, maxsplit=1)
        original = parts[0]
        roman = parts[1] if len(parts) > 1 else ''
        if roman.casefold() == original.casefold():
            roman = ''
        top = 448 + 242*i
        d.rounded_rectangle((64, top+5, 1016, top+225), radius=26, fill='#E6E3DD')
        d.rounded_rectangle((64, top, 1016, top+220), radius=26, fill='#FFFFFF')
        d.rounded_rectangle((64, top+25, 70, top+195), radius=3, fill=ink)
        d.rounded_rectangle((88, top+24, 150, top+70), radius=12, fill=accent)
        text(102, top+24, f'{i+1:02}', 27, ink, True)
        text(172, top+17, original, 43, ink, True, max_width=798)
        if roman:
            text(174, top+77, roman, 25, '#68717C', max_width=796)
        text(100, top+126, lines[1], 28, '#364250', max_width=875)
        text(100, top+170, lines[2], 25, '#68717C', max_width=875)

    from meta_card_design import draw_seoulmall_band
    if draw_seoulmall_band(d, regular, bold, 1186, ink, accent):
        text(800, 1286, '@'+account[slot['platform']], 22, ink, True, max_width=216)
    else:
        d.line((64, 1214, 1016, 1214), fill='#D6D5CF', width=2)
        text(64, 1240, '@'+account[slot['platform']], 26, ink, True, max_width=540)
        text(680, 1244, 'SAVE · PRACTICE · REPEAT', 21, '#68717C', max_width=335)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, format='PNG', optimize=True)
