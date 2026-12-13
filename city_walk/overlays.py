"""Text layers for the city-walk videos (transparent 1920x1080 PNG).

- cover():  huge bold uppercase city name in the dead centre of the frame, country under it between
            two thin gold rules (travel-magazine cover). Also used for the thumbnail.
- label():  small English location at the bottom-left, only for places verified per clip.
- ending(): big uppercase closing line with the country under it.
Fonts are open-licensed (SIL OFL) files in ./fonts, so the same look renders on the PC and on GitHub Actions.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
WHITE = (255, 255, 255)
CREAM = (248, 242, 231)
GOLD = (228, 200, 140)


def font(spec, size):
    """spec = 'File.ttf' or 'File.ttf@Black' or 'File.ttf@Black@96' (variable font instance + optical size)."""
    parts = spec.split("@")
    f = ImageFont.truetype(os.path.join(FD, parts[0]), size)
    if len(parts) > 1:
        f.set_variation_by_name(parts[1])
        if len(parts) > 2:
            axes = f.get_variation_axes()
            vals = []
            for a in axes:
                n = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
                if n.lower().startswith("weight"):
                    vals.append({"Black": 900, "ExtraBold": 800, "Bold": 700, "SemiBold": 600}.get(parts[1], a["default"]))
                elif n.lower().startswith("optical"):
                    vals.append(float(parts[2]))
                else:
                    vals.append(a["default"])
            f.set_variation_by_axes(vals)
    return f


SMALL = "JosefinSans.ttf@SemiBold"
SMALL_LIGHT = "JosefinSans.ttf@Regular"


def spaced(d, xy, text, f, fill, track):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + track


def spaced_w(d, text, f, track):
    return sum(d.textlength(c, font=f) for c in text) + track * (len(text) - 1)


def fit(spec, text, width, track=0, start=420, maxh=None):
    d = ImageDraw.Draw(Image.new("L", (10, 10)))
    s = start
    while s > 20:
        f = font(spec, s)
        bb = f.getbbox(text)
        if spaced_w(d, text, f, track) <= width and (maxh is None or bb[3] - bb[1] <= maxh):
            break
        s -= 4
    return s


def patch_ellipse(box, alpha, blur):
    g = Image.new("L", (W, H), 0)
    ImageDraw.Draw(g).ellipse(box, fill=alpha)
    g = g.filter(ImageFilter.GaussianBlur(blur))
    p = Image.new("RGBA", (W, H), (6, 5, 4, 0))
    p.putalpha(g)
    return p


def patch_top(h, alpha):
    g = Image.new("L", (W, H), 0)
    dd = ImageDraw.Draw(g)
    for y in range(h):
        dd.line([(0, y), (W, y)], fill=int(alpha * (1 - y / h) ** 1.4))
    p = Image.new("RGBA", (W, H), (6, 5, 4, 0))
    p.putalpha(g)
    return p


def finish(text_layer, path, patches=(), shadow=0.6, blur=6, offset=3):
    a = text_layer.split()[3]
    sh = Image.new("RGBA", (W, H), (5, 4, 3, 0))
    sh.putalpha(a.point(lambda v: int(v * shadow)).filter(ImageFilter.GaussianBlur(blur)))
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for p in patches:
        base.alpha_composite(p)
    base.alpha_composite(sh, (0, offset))
    base.alpha_composite(text_layer)
    base.save(path)
    return path


def cover(path, title, country, kicker, title_font):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    k = font(SMALL, 27)
    spaced(d, ((W - spaced_w(d, kicker, k, 9)) / 2, 46), kicker, k, WHITE + (235,), 9)
    s = fit(title_font, title, 1560, track=6, maxh=290)
    f = font(title_font, s)
    w = spaced_w(d, title, f, 6)
    bb = f.getbbox(title)
    hgt = bb[3] - bb[1]
    block = hgt + 40 + 46
    y0 = (H - block) / 2
    spaced(d, ((W - w) / 2, y0 - bb[1]), title, f, WHITE + (255,), 6)
    g = font(SMALL, 46)
    cw = spaced_w(d, country, g, 20)
    yc = y0 + hgt + 40
    cx = (W - cw) / 2
    gb = g.getbbox(country)
    mid = yc + (gb[1] + gb[3]) / 2
    d.line([(cx - 190, mid), (cx - 40, mid)], fill=GOLD + (255,), width=3)
    d.line([(cx + cw + 40, mid), (cx + cw + 190, mid)], fill=GOLD + (255,), width=3)
    spaced(d, (cx, yc), country, g, GOLD + (255,), 20)
    patches = [patch_top(150, 90), patch_ellipse((60, y0 - 170, W - 60, yc + 190), 105, 110)]
    return finish(L, path, patches, shadow=0.55, blur=10, offset=4)


def label(path, text):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    x0, y = 104, H - 112
    f = font(SMALL, 30)
    d.line([(x0, y - 16), (x0 + 40, y - 16)], fill=GOLD + (240,), width=2)
    spaced(d, (x0, y), text, f, CREAM + (250,), 5)
    w = spaced_w(d, text, f, 5)
    return finish(L, path, (patch_ellipse((x0 - 170, y - 90, x0 + w + 170, y + 110), 100, 50),), shadow=0.7, blur=4, offset=2)


def ending(path, big, small, title_font):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    s = fit(title_font, big, 1600, track=4, maxh=200)
    f = font(title_font, s)
    w = spaced_w(d, big, f, 4)
    bb = f.getbbox(big)
    hgt = bb[3] - bb[1]
    y0 = H / 2 - hgt / 2 - 40 - bb[1]
    spaced(d, ((W - w) / 2, y0), big, f, WHITE + (255,), 4)
    g = font(SMALL, 42)
    ws = spaced_w(d, small, g, 22)
    bottom = y0 + bb[3]
    d.line([((W - 90) / 2, bottom + 36), ((W + 90) / 2, bottom + 36)], fill=GOLD + (255,), width=2)
    spaced(d, ((W - ws) / 2, bottom + 64), small, g, GOLD + (255,), 22)
    return finish(L, path, (patch_ellipse((140, H / 2 - 330, W - 140, H / 2 + 300), 120, 90),), shadow=0.6, blur=10, offset=4)


KR = "NotoSansKR.ttf@Bold"
KR_LIGHT = "NotoSansKR.ttf@Medium"


def shop_card(path, kicker, name, hint="설명란 링크  ↓  LINK IN DESCRIPTION"):
    """Small lower-right card that looks like a product card (YouTube cards cannot carry shopping links)."""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    fk, fn, fh = font(KR_LIGHT, 24), font(KR, 38), font(KR_LIGHT, 22)
    wk, wn, wh = d.textlength(kicker, font=fk), d.textlength(name, font=fn), d.textlength(hint, font=fh)
    bw = int(max(wk, wn, wh) + 2 * 34 + 14)
    bh = 150
    x1, y1 = W - 96, H - 96
    x0, y0 = x1 - bw, y1 - bh
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((x0 + 4, y0 + 8, x1 + 4, y1 + 8), 22, fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    d.rounded_rectangle((x0, y0, x1, y1), 22, fill=(14, 18, 30, 215), outline=GOLD + (230,), width=2)
    d.rectangle((x0 + 22, y0 + 26, x0 + 28, y1 - 26), fill=GOLD + (255,))
    tx = x0 + 48
    d.text((tx, y0 + 18), kicker, font=fk, fill=GOLD + (255,))
    d.text((tx, y0 + 50), name, font=fn, fill=WHITE + (255,))
    d.text((tx, y0 + 108), hint, font=fh, fill=CREAM + (220,))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(shadow)
    out.alpha_composite(L)
    out.save(path)
    return path
