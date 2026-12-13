"""Render a TOPIK lesson (long-form style) to a 1080p MP4.

usage: python render_lesson.py <lesson.json> <tts_dir> <out_dir> [--fonts DIR] [--fps 30]

Inputs: lesson JSON + the WAVs made by tts_qwen.py (lines.json).
Outputs in out_dir: lesson.mp4, thumbnail.jpg, chapters.txt, ko.srt, en.srt, timeline.json
Everything is drawn here (Pillow) and piped to ffmpeg; no paid service.
"""
import argparse, hashlib, json, math, os, subprocess, sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
SR = 24000

NAVY = (14, 27, 61)
NAVY2 = (27, 46, 99)
INK = (20, 28, 52)
GRAY = (110, 118, 140)
WHITE = (255, 255, 255)
YELLOW = (255, 201, 60)
CORAL = (255, 107, 107)
MINT = (61, 220, 151)
SKY = (110, 170, 255)

# ---------------------------------------------------------------- fonts
FONT_DIR = "fonts"
_fc = {}


def font(kind, size, weight=700):
    key = (kind, size, weight)
    if key in _fc:
        return _fc[key]
    if kind == "title":
        f = ImageFont.truetype(os.path.join(FONT_DIR, "BlackHanSans.ttf"), size)
    else:
        f = ImageFont.truetype(os.path.join(FONT_DIR, "NotoSansKR.ttf" if kind == "kr" else "NotoSans.ttf"), size)
        try:
            axes = f.get_variation_axes()
            f.set_variation_by_axes([weight if a["name"] == b"Weight" else a["default"] for a in axes])
        except Exception:
            pass
    _fc[key] = f
    return f


def tsize(d, text, f):
    b = d.textbbox((0, 0), text, font=f)
    return b[2] - b[0], b[3] - b[1], b


def text_c(d, cx, y, text, f, fill, anchor="mt"):
    d.text((cx, y), text, font=f, fill=fill, anchor=anchor)


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------------------------------------------------------------- primitives
def rrect(img, box, r, fill, shadow=True):
    x0, y0, x1, y1 = [int(v) for v in box]
    if shadow:
        sh = Image.new("RGBA", (x1 - x0 + 80, y1 - y0 + 80), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((40, 48, x1 - x0 + 40, y1 - y0 + 48), r, fill=(0, 0, 0, 90))
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        img.alpha_composite(sh, (x0 - 40, y0 - 40))
    ImageDraw.Draw(img).rounded_rectangle((x0, y0, x1, y1), r, fill=fill)


def paste_alpha(base, layer, xy, alpha):
    if alpha <= 0.01:
        return
    if alpha < 0.999:
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer = layer.copy()
        layer.putalpha(a)
    base.alpha_composite(layer, (int(xy[0]), int(xy[1])))


def speaker_icon(d, cx, cy, s, color):
    d.rectangle((cx - s * 0.9, cy - s * 0.35, cx - s * 0.45, cy + s * 0.35), fill=color)
    d.polygon([(cx - s * 0.45, cy - s * 0.35), (cx + s * 0.1, cy - s * 0.8), (cx + s * 0.1, cy + s * 0.8), (cx - s * 0.45, cy + s * 0.35)], fill=color)


def wave_bars(d, x, y, t, color, n=5, h=46, active=True):
    for i in range(n):
        amp = (0.35 + 0.65 * abs(math.sin(t * 9 + i * 1.3))) if active else 0.25
        bh = h * amp
        d.rounded_rectangle((x + i * 14, y + (h - bh) / 2, x + i * 14 + 8, y + (h + bh) / 2), 4, fill=color)


def ring(img, cx, cy, r, frac, color, width=12, label=None):
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 60), width=width)
    if frac > 0:
        d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * frac, fill=color, width=width)
    if label is not None:
        d.text((cx, cy), label, font=font("title", int(r * 1.0)), fill=WHITE, anchor="mm")


# ---------------------------------------------------------------- background
class Background:
    def __init__(self, seed=7):
        g = np.linspace(0, 1, H)[:, None]
        gx = np.linspace(0, 1, W)[None, :]
        mix = clamp_arr(0.65 * g + 0.35 * gx)
        arr = np.zeros((H, W, 3), dtype=np.float32)
        for c in range(3):
            arr[..., c] = NAVY[c] * (1 - mix) + NAVY2[c] * mix
        self.base = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        rng = np.random.default_rng(seed)
        self.dots = [(rng.uniform(0, 480), rng.uniform(0, 270), rng.uniform(18, 60), rng.uniform(0.2, 0.6),
                      rng.uniform(0, 6.28), rng.choice([0, 1, 2, 3])) for _ in range(9)]

    def frame(self, t):
        small = Image.new("RGBA", (480, 270), (0, 0, 0, 0))
        d = ImageDraw.Draw(small)
        cols = [SKY, YELLOW, MINT, CORAL]
        for x, y, r, sp, ph, ci in self.dots:
            xx = (x + math.sin(t * sp + ph) * 30) % 520 - 20
            yy = (y + math.cos(t * sp * 0.8 + ph) * 20) % 300 - 15
            c = cols[ci]
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(c[0], c[1], c[2], 26))
        small = small.filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)
        img = self.base.copy()
        img.alpha_composite(small)
        return img


def clamp_arr(a):
    return np.clip(a, 0, 1)


# ---------------------------------------------------------------- audio helpers
def line_id(spk, text):
    return hashlib.sha1(f"{spk}|{text}".encode("utf-8")).hexdigest()[:12]


class Voice:
    def __init__(self, tts_dir, lesson):
        self.dir = tts_dir
        self.lines = json.load(open(os.path.join(tts_dir, "lines.json"), encoding="utf-8"))
        self.voices = lesson["voices"]
        self.cache = {}

    def get(self, voice_key, text):
        spk = self.voices.get(voice_key, voice_key)
        lid = line_id(spk, text)
        if lid not in self.cache:
            w, sr = sf.read(os.path.join(self.dir, self.lines[lid]["file"]), dtype="float32")
            if w.ndim > 1:
                w = w.mean(axis=1)
            if sr != SR:
                n = int(len(w) * SR / sr)
                w = np.interp(np.linspace(0, len(w) - 1, n), np.arange(len(w)), w).astype(np.float32)
            peak = np.max(np.abs(w)) or 1.0
            self.cache[lid] = w * (0.89 / peak)
        return lid, self.cache[lid]

    def dur(self, voice_key, text):
        return len(self.get(voice_key, text)[1]) / SR


def synth_pad(seconds):
    """Original soft ambient pad (no third-party music)."""
    t = np.arange(int(seconds * SR)) / SR
    chords = [[261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 392.0],
              [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 392.0]]
    out = np.zeros_like(t)
    seg = 4.0
    for i, s in enumerate(np.arange(0, seconds, seg)):
        ch = chords[i % 4]
        m = (t >= s) & (t < s + seg + 1.0)
        tt = t[m] - s
        env = np.minimum(1, tt / 1.2) * np.minimum(1, np.maximum(0, (seg + 1.0 - tt) / 1.2))
        sig = sum(np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.003 * tt) for f in ch)
        out[m] += sig * env
    out /= (np.max(np.abs(out)) or 1)
    return (out * 0.06).astype(np.float32)


def blip(freq=880, dur=0.12, vol=0.18):
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * freq * t) * np.exp(-t * 30) * vol).astype(np.float32)


def ding():
    a = blip(1318.5, 0.6, 0.22)
    b = blip(1760.0, 0.6, 0.16)
    out = np.zeros(int(0.75 * SR), dtype=np.float32)
    out[:len(a)] += a
    out[int(0.09 * SR):int(0.09 * SR) + len(b)] += b
    return out


# ---------------------------------------------------------------- timeline
def build_timeline(L, V):
    scenes, events, subs = [], [], []
    t = 0.0

    def say(at, vk, text, en=None, vi=None):
        lid, w = V.get(vk, text)
        events.append({"t": round(at, 3), "kind": "voice", "lid": lid, "vk": vk, "text": text})
        d = len(w) / SR
        subs.append((at, at + d, text, en, vi))
        return d

    # intro
    s = {"type": "intro", "start": t}
    d = say(t + 0.9, L["intro"]["voice"], L["intro"]["text"], L.get("title_en"), L.get("title_vi"))
    s["dur"] = 0.9 + d + 0.9
    scenes.append(s); t += s["dur"]

    # chapter 1
    chapters = []
    def chapter(num, ko, en):
        nonlocal t
        scenes.append({"type": "chapter", "start": t, "dur": 2.2, "num": num, "ko": ko, "en": en})
        events.append({"t": t + 0.3, "kind": "sfx", "name": "blip"})
        chapters.append((t, ko, en))
        t += 2.2

    chapter("01", "오늘의 단어", "Today's Words")
    for i, wd in enumerate(L["words"]):
        s = {"type": "word", "start": t, "i": i, "n": len(L["words"]), "w": wd}
        r = 0.7
        d1 = say(t + r, "teacher", wd["ko"] + ".", wd["en"], wd["vi"])
        s["w1"] = (r, r + d1)
        r2 = r + d1 + 0.6
        say(t + r2, "teacher", wd["ko"] + ".", wd["en"], wd["vi"])
        s["w2"] = (r2, r2 + d1)
        r3 = r2 + d1 + 0.9
        de = say(t + r3, "teacher", wd["example"], wd["example_en"], wd.get("example_vi"))
        s["ex"] = (r3, r3 + de)
        pause = max(3.0, de * 1.4)
        s["rep"] = (r3 + de + 0.4, r3 + de + 0.4 + pause)
        s["dur"] = s["rep"][1] + 0.6
        scenes.append(s); t += s["dur"]

    chapter("02", "실전 회화", "Dialogue")
    s = {"type": "dialogue", "start": t, "lines": []}
    r = 0.8
    for ln in L["dialogue"]["lines"]:
        d = say(t + r, ln["voice"], ln["ko"], ln["en"], ln.get("vi"))
        s["lines"].append((r, r + d, ln))
        r += d + 0.7
    s["dur"] = r + 1.0
    scenes.append(s); t += s["dur"]

    ci = 3
    if L.get("sentence_drill"):
        chapter("03", "문장 따라 하기", "Repeat")
        ci = 4
        for i, wd in enumerate(L["words"]):
            s = {"type": "drill", "start": t, "i": i, "n": len(L["words"]), "w": wd}
            de = say(t + 0.5, "teacher", wd["example"], wd["example_en"], wd.get("example_vi"))
            s["ex"] = (0.5, 0.5 + de)
            pause = max(2.8, de * 1.2)
            s["rep"] = (0.5 + de + 0.3, 0.5 + de + 0.3 + pause)
            s["dur"] = s["rep"][1] + 0.4
            scenes.append(s); t += s["dur"]
    chapter(f"{ci:02d}", "TOPIK 문제", "Quiz")
    ci += 1
    for q in L["quiz"]:
        s = {"type": "quiz", "start": t, "q": q}
        r = 0.6
        d = say(t + r, q["instruction_voice"], q["instruction"])
        r += d + 0.6
        dp = say(t + r, q["prompt_voice"], q["prompt"])
        s["p1"] = (r, r + dp)
        r += dp + 1.0
        say(t + r, q["prompt_voice"], q["prompt"])
        s["p2"] = (r, r + dp)
        r += dp + 0.5
        s["count"] = (r, r + 5.0)
        r += 5.0
        events.append({"t": t + r, "kind": "sfx", "name": "ding"})
        s["reveal"] = r
        r += 0.6
        da = say(t + r, q["instruction_voice"], q["answer_text"])
        s["dur"] = r + da + 1.2
        scenes.append(s); t += s["dur"]

    if L.get("review"):
        chapter(f"{ci:02d}", "복습", "Review")
        s = {"type": "review", "start": t, "items": []}
        r = 0.4
        for wd in L["words"]:
            d = say(t + r + 0.2, "teacher", wd["ko"] + ".", wd["en"], wd["vi"])
            s["items"].append((r, r + max(2.4, d + 1.2), wd))
            r += max(2.4, d + 1.2)
        s["dur"] = r + 0.6
        scenes.append(s); t += s["dur"]

    s = {"type": "outro", "start": t}
    d = say(t + 0.6, L["outro"]["voice"], L["outro"]["text"])
    s["dur"] = 0.6 + d + 2.0
    scenes.append(s); t += s["dur"]
    return scenes, events, subs, chapters, t


def mix_audio(events, V, total, L):
    n = int((total + 0.5) * SR)
    voice = np.zeros(n, dtype=np.float32)
    sfx = np.zeros(n, dtype=np.float32)
    for e in events:
        i = int(e["t"] * SR)
        if e["kind"] == "voice":
            _, w = V.get(e["vk"], e["text"])
            voice[i:i + len(w)] += w[: max(0, n - i)]
        else:
            w = blip() if e["name"] == "blip" else ding()
            sfx[i:i + len(w)] += w[: max(0, n - i)]
    pad = synth_pad(total + 0.5)[:n]
    # duck pad under voice
    env = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    pad *= 1 - 0.6 * np.clip(env * 3, 0, 1)
    out = voice * 0.95 + sfx + pad
    peak = np.max(np.abs(out)) or 1
    return out / max(1.0, peak / 0.95)


# ---------------------------------------------------------------- scene drawing
def overlay(img, L, t, total, chapters):
    d = ImageDraw.Draw(img)
    # brand
    d.rounded_rectangle((48, 40, 360, 96), 28, fill=YELLOW)
    d.text((204, 68), "SIS TOPIK CENTER", font=font("en", 28, 800), fill=NAVY, anchor="mm")
    d.text((376, 68), "서울국제대학-TOPIK센터", font=font("kr", 26, 600), fill=(220, 228, 250), anchor="lm")
    # episode label
    lab = L["episode_label"]
    f = font("kr", 28, 700)
    tw = d.textlength(lab, font=f)
    d.rounded_rectangle((W - 48 - tw - 44, 40, W - 48, 96), 28, outline=(255, 255, 255, 140), width=2)
    d.text((W - 48 - tw / 2 - 22, 68), lab, font=f, fill=WHITE, anchor="mm")
    # progress
    y = H - 34
    d.rounded_rectangle((48, y, W - 48, y + 8), 4, fill=(255, 255, 255, 50))
    d.rounded_rectangle((48, y, 48 + (W - 96) * clamp(t / total), y + 8), 4, fill=YELLOW)
    last_x = -999
    for ct, ko, _en in chapters:
        x = 48 + (W - 96) * ct / total
        d.ellipse((x - 7, y - 3, x + 7, y + 11), fill=YELLOW if t >= ct else (180, 190, 215))
        if x - last_x < 170:
            continue
        last_x = x
        d.text((x + 12, y - 8), ko, font=font("kr", 22, 700), fill=(210, 218, 240), anchor="ls")


def draw_intro(img, s, t, L):
    lt = t - s["start"]
    d = ImageDraw.Draw(img)
    a = ease(lt / 0.6)
    yoff = (1 - back(lt / 0.7)) * 80
    d.text((W / 2, 300 + yoff), L["series"], font=font("kr", 44, 700), fill=(255, 201, 60, int(255 * a)), anchor="mm")
    layer = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text((W / 2 + 6, 136), L["title_ko"], font=font("title", 150), fill=(0, 0, 0, 120), anchor="mm")
    ld.text((W / 2, 130), L["title_ko"], font=font("title", 150), fill=WHITE, anchor="mm")
    paste_alpha(img, layer, (0, 360 + (1 - back((lt - 0.15) / 0.7)) * 120), ease((lt - 0.15) / 0.5))
    # underline sweep
    tw = d.textlength(L["title_ko"], font=font("title", 150))
    k = ease((lt - 0.6) / 0.6)
    d.rounded_rectangle((W / 2 - tw / 2, 640, W / 2 - tw / 2 + tw * k, 656), 8, fill=YELLOW)
    d.text((W / 2, 715), L["title_en"], font=font("en", 52, 600), fill=(220, 228, 250, int(255 * ease((lt - 0.8) / 0.5))), anchor="mm")
    if L.get("title_vi"):
        d.text((W / 2, 785), L["title_vi"], font=font("en", 44, 600), fill=(255, 201, 60, int(255 * ease((lt - 1.0) / 0.5))), anchor="mm")
    wave_bars(d, W / 2 - 34, 850, t, YELLOW, active=True)


def draw_chapter(img, s, t):
    lt = t - s["start"]
    d = ImageDraw.Draw(img)
    k_in = ease(lt / 0.45)
    k_out = ease((lt - (s["dur"] - 0.35)) / 0.35)
    x = -W + W * k_in - W * k_out
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rectangle((0, 330, W, 750), fill=(255, 201, 60, 255))
    ld.text((300, 540), s["num"], font=font("title", 260), fill=NAVY, anchor="lm")
    ld.text((720, 500), s["ko"], font=font("title", 130), fill=NAVY, anchor="lm")
    ld.text((726, 620), s["en"], font=font("en", 56, 700), fill=(60, 50, 20), anchor="lm")
    img.alpha_composite(layer, (int(x), 0))


def draw_highlight_sentence(d, cx, y, text, hl, f, base_fill, hl_on):
    tw = d.textlength(text, font=f)
    x = cx - tw / 2
    if hl and hl in text:
        pre = text[: text.index(hl)]
        hx = x + d.textlength(pre, font=f)
        hw = d.textlength(hl, font=f)
        asc = f.getbbox("한")[3]
        col = YELLOW if hl_on else (255, 236, 179)
        d.rounded_rectangle((hx - 8, y + asc * 0.25, hx + hw + 8, y + asc + 14), 10, fill=col)
    d.text((x, y), text, font=f, fill=base_fill)


def draw_word(img, s, t):
    lt = t - s["start"]
    w = s["w"]
    d = ImageDraw.Draw(img)
    # counter pill
    d.rounded_rectangle((W / 2 - 110, 140, W / 2 + 110, 192), 26, fill=(255, 255, 255, 40))
    d.text((W / 2, 166), f"단어 {s['i'] + 1} / {s['n']}", font=font("kr", 30, 700), fill=WHITE, anchor="mm")
    # card
    k = back(lt / 0.6)
    cy = 230 + (1 - k) * 140
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, x1 = 300, W - 300
    rrect(card, (x0, cy, x1, cy + 610), 40, WHITE)
    cd = ImageDraw.Draw(card)
    speaking = (s["w1"][0] <= lt <= s["w1"][1]) or (s["w2"][0] <= lt <= s["w2"][1])
    cd.text((W / 2, cy + 150), w["ko"], font=font("title", 190), fill=INK, anchor="mm")
    cd.text((W / 2, cy + 275), w["rom"], font=font("en", 40, 600), fill=GRAY, anchor="mm")
    if speaking:
        wave_bars(cd, x1 - 120, cy + 40, t, CORAL)
    ma = ease((lt - s["w1"][1]) / 0.4)
    if ma > 0:
        mline = Image.new("RGBA", (W, 90), (0, 0, 0, 0))
        md = ImageDraw.Draw(mline)
        f = font("en", 46, 700)
        en_w = md.textlength(w["en"], font=f)
        vi_w = md.textlength(w["vi"], font=f)
        total = 70 + 16 + en_w + 70 + 70 + 16 + vi_w
        x = W / 2 - total / 2
        for tag, txt, col, tw_ in (("EN", w["en"], SKY, en_w), ("VI", w["vi"], CORAL, vi_w)):
            md.rounded_rectangle((x, 20, x + 70, 66), 12, fill=col)
            md.text((x + 35, 43), tag, font=font("en", 28, 800), fill=WHITE, anchor="mm")
            md.text((x + 86, 43), txt, font=f, fill=INK, anchor="lm")
            x += 86 + tw_ + 70
        paste_alpha(card, mline, (0, cy + 330), ma)
    # divider + example
    ea = ease((lt - (s["ex"][0] - 0.35)) / 0.35)
    if ea > 0:
        ex = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
        ed = ImageDraw.Draw(ex)
        ed.line((x0 + 80, 6, x1 - 80, 6), fill=(225, 229, 240), width=3)
        on = s["ex"][0] <= lt <= s["ex"][1] + 0.3
        draw_highlight_sentence(ed, W / 2, 30, w["example"], w.get("highlight"), font("kr", 56, 800), INK, on)
        ed.text((W / 2, 146), w["example_en"], font=font("en", 34, 500), fill=GRAY, anchor="mm")
        paste_alpha(card, ex, (0, cy + 410), ea)
    img.alpha_composite(card)
    # repeat badge
    r0, r1 = s["rep"]
    if r0 - 0.2 <= lt <= r1 + 0.3:
        ba = ease((lt - r0 + 0.2) / 0.3) * (1 - ease((lt - r1) / 0.3))
        badge = Image.new("RGBA", (W, 140), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge)
        bd.rounded_rectangle((W / 2 - 330, 20, W / 2 + 330, 120), 50, fill=CORAL)
        bd.text((W / 2 - 40, 70), "따라 하세요 · Repeat!", font=font("kr", 46, 800), fill=WHITE, anchor="mm")
        frac = clamp((lt - r0) / (r1 - r0))
        ring(badge, W / 2 + 250, 70, 34, 1 - frac, WHITE, width=8, label=str(max(1, math.ceil((r1 - lt))) if lt < r1 else 0))
        paste_alpha(img, badge, (0, 880), ba)


def draw_dialogue(img, s, t, L):
    lt = t - s["start"]
    d = ImageDraw.Draw(img)
    hdr = L["dialogue"]["title"] + (" · " + L["dialogue"]["title_en"] if L["dialogue"].get("title_en") else "")
    d.text((W / 2, 170), hdr, font=font("kr", 48, 800), fill=WHITE, anchor="mm")
    y = 250
    shown = [x for x in s["lines"] if lt >= x[0] - 0.3]
    for (a, b, ln) in shown[-4:]:
        k = ease((lt - a + 0.3) / 0.35)
        if k <= 0:
            break
        active = a <= lt <= b + 0.2
        f = font("kr", 48, 800)
        fe = font("en", 30, 500)
        tw = max(d.textlength(ln["ko"], font=f), d.textlength(ln["en"], font=fe))
        tw = min(tw, 1100)
        bw, bh = tw + 80, 150
        left = ln["side"] == "left"
        bx = 330 if left else W - 330 - bw
        layer = Image.new("RGBA", (W, bh + 40), (0, 0, 0, 0))
        fill = WHITE if left else YELLOW
        rrect(layer, (bx, 10, bx + bw, 10 + bh), 36, fill, shadow=active)
        ld = ImageDraw.Draw(layer)
        ld.text((bx + 40, 40), ln["ko"], font=f, fill=INK)
        ld.text((bx + 40, 112), ln["en"], font=fe, fill=GRAY if left else (110, 80, 10))
        # avatar
        ax = 230 if left else W - 230
        ld.ellipse((ax - 62, 24, ax + 62, 148), fill=SKY if left else CORAL)
        ld.text((ax, 86), ln["role"], font=font("kr", 36, 800), fill=WHITE, anchor="mm")
        if active:
            wave_bars(ld, (bx + bw + 24) if left else (bx - 90), 60, t, YELLOW, n=4, h=40)
        paste_alpha(img, layer, (0, y + (1 - k) * 40), k * (1.0 if active or lt > s["lines"][-1][1] else 0.55))
        y += bh + 34


def draw_quiz(img, s, t, L):
    lt = t - s["start"]
    q = s["q"]
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((W / 2 - 200, 140, W / 2 + 200, 194), 27, fill=CORAL)
    d.text((W / 2, 167), L.get("quiz_label", "TOPIK I 듣기 유형"), font=font("kr", 30, 800), fill=WHITE, anchor="mm")
    d.text((W / 2, 260), q["instruction"], font=font("kr", 50, 800), fill=WHITE, anchor="mm")
    # speaker card
    playing = (s["p1"][0] <= lt <= s["p1"][1]) or (s["p2"][0] <= lt <= s["p2"][1])
    cx, cy = W / 2, 410
    if playing:
        for i in range(3):
            ph = ((t * 1.2 + i / 3) % 1)
            r = 70 + ph * 70
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 201, 60, int(200 * (1 - ph))), width=6)
    d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=YELLOW)
    speaker_icon(d, cx + 6, cy, 48, NAVY)
    if lt > s["p1"][0]:
        lab = "두 번 들려줍니다 · Listen twice" if lt < s["count"][0] else ""
        d.text((cx, cy + 105), lab, font=font("kr", 30, 600), fill=(210, 218, 240), anchor="mm")
    # options
    oa = ease((lt - s["p1"][1]) / 0.4)
    reveal = lt >= s["reveal"]
    for i, opt in enumerate(q["options"]):
        col, row = i % 2, i // 2
        x0 = 260 + col * 720
        y0 = 590 + row * 150
        k = ease((lt - s["p1"][1] - i * 0.12) / 0.35)
        if k <= 0:
            continue
        correct = (i + 1) == q["answer"]
        layer = Image.new("RGBA", (W, 170), (0, 0, 0, 0))
        fill = WHITE
        if reveal:
            fill = MINT if correct else (235, 238, 246)
        rrect(layer, (x0, 10, x0 + 680, 130), 30, fill, shadow=not reveal or correct)
        ld = ImageDraw.Draw(layer)
        ld.ellipse((x0 + 30, 34, x0 + 102, 106), fill=NAVY if not (reveal and correct) else WHITE)
        ld.text((x0 + 66, 70), str(i + 1), font=font("title", 46), fill=WHITE if not (reveal and correct) else MINT, anchor="mm")
        ld.text((x0 + 130, 70), opt, font=font("kr", 44, 800), fill=INK if (not reveal or correct) else (150, 156, 175), anchor="lm")
        if reveal and correct:
            ld.line((x0 + 600, 72, x0 + 622, 96, x0 + 656, 46), fill=WHITE, width=12, joint="curve")
        paste_alpha(img, layer, (0, y0 + (1 - k) * 30), k * oa)
    c0, c1 = s["count"]
    if c0 <= lt < c1 + 0.2:
        rem = c1 - lt
        ring(img, W - 200, 270, 60, clamp(rem / (c1 - c0)), YELLOW, width=12, label=str(max(0, math.ceil(rem))))


def draw_drill(img, s, t):
    lt = t - s["start"]
    w = s["w"]
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((W / 2 - 150, 140, W / 2 + 150, 192), 26, fill=(255, 255, 255, 40))
    d.text((W / 2, 166), f"문장 {s['i'] + 1} / {s['n']}", font=font("kr", 30, 700), fill=WHITE, anchor="mm")
    k = ease(lt / 0.4)
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cy = 300 + (1 - k) * 60
    rrect(card, (240, cy, W - 240, cy + 420), 40, WHITE)
    cd = ImageDraw.Draw(card)
    on = s["ex"][0] <= lt <= s["ex"][1] + 0.2
    draw_highlight_sentence(cd, W / 2, cy + 70, w["example"], w.get("highlight"), font("kr", 72, 800), INK, on)
    cd.text((W / 2, cy + 225), w["example_en"], font=font("en", 40, 600), fill=GRAY, anchor="mm")
    cd.text((W / 2, cy + 290), w.get("example_vi", ""), font=font("en", 40, 600), fill=(200, 80, 80), anchor="mm")
    if on:
        wave_bars(cd, W - 360, cy + 40, t, CORAL)
    paste_alpha(img, card, (0, 0), k)
    r0, r1 = s["rep"]
    if r0 - 0.2 <= lt <= r1 + 0.3:
        ba = ease((lt - r0 + 0.2) / 0.3) * (1 - ease((lt - r1) / 0.3))
        badge = Image.new("RGBA", (W, 140), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge)
        bd.rounded_rectangle((W / 2 - 330, 20, W / 2 + 330, 120), 50, fill=CORAL)
        bd.text((W / 2 - 40, 70), "따라 하세요 · Repeat!", font=font("kr", 46, 800), fill=WHITE, anchor="mm")
        frac = clamp((lt - r0) / (r1 - r0))
        ring(badge, W / 2 + 250, 70, 34, 1 - frac, WHITE, width=8, label=str(max(1, math.ceil((r1 - lt))) if lt < r1 else 0))
        paste_alpha(img, badge, (0, 820), ba)


def draw_review(img, s, t):
    lt = t - s["start"]
    d = ImageDraw.Draw(img)
    d.text((W / 2, 160), "오늘의 단어 복습 · Review", font=font("kr", 48, 800), fill=WHITE, anchor="mm")
    items = s["items"]
    cur = 0
    for i, (a, b, w) in enumerate(items):
        if lt >= a:
            cur = i
    # big current word
    a, b, w = items[cur]
    k = back((lt - a) / 0.35)
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rrect(card, (560, 230, W - 560, 560), 40, WHITE)
    cd = ImageDraw.Draw(card)
    cd.text((W / 2, 340), w["ko"], font=font("title", 130), fill=INK, anchor="mm")
    cd.text((W / 2, 470), f"{w['vi']}  ·  {w['en']}", font=font("en", 42, 700), fill=GRAY, anchor="mm")
    paste_alpha(img, card, (0, (1 - k) * 40), clamp(k))
    # strip of all words
    per = 6
    page = cur // per
    for j, (a2, b2, w2) in enumerate(items[page * per:(page + 1) * per]):
        idx = page * per + j
        x0 = 130 + j * 280
        done = idx < cur
        now = idx == cur
        fill = YELLOW if now else ((255, 255, 255, 230) if done else (255, 255, 255, 60))
        d.rounded_rectangle((x0, 680, x0 + 250, 780), 24, fill=fill)
        d.text((x0 + 125, 730), w2["ko"], font=font("kr", 40, 800), fill=NAVY if (now or done) else (230, 235, 250), anchor="mm")
    d.text((W / 2, 860), f"{cur + 1} / {len(items)}", font=font("en", 34, 700), fill=(210, 218, 240), anchor="mm")


def draw_outro(img, s, t, L):
    lt = t - s["start"]
    d = ImageDraw.Draw(img)
    k = back(lt / 0.6)
    d.text((W / 2, 330 - (1 - k) * 60), "오늘도 수고했어요!", font=font("title", 130), fill=WHITE, anchor="mm")
    d.text((W / 2, 450), "Great job today!", font=font("en", 50, 600), fill=(220, 228, 250), anchor="mm")
    pk = back((lt - 0.5) / 0.5)
    if pk > 0:
        bw = 520 * pk
        d.rounded_rectangle((W / 2 - bw / 2, 560, W / 2 + bw / 2, 680), 60, fill=(230, 33, 23))
        if pk > 0.8:
            d.text((W / 2, 620), "구독 · Subscribe", font=font("kr", 52, 800), fill=WHITE, anchor="mm")
    d.text((W / 2, 780), L.get("next_title", ""), font=font("kr", 44, 700), fill=YELLOW, anchor="mm")


# ---------------------------------------------------------------- outputs
def srt_time(x):
    h, m = int(x // 3600), int(x % 3600 // 60)
    s = x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int((s - int(s)) * 1000):03d}"


def write_srt(path, subs, use_en=False):
    with open(path, "w", encoding="utf-8") as f:
        n = 0
        for a, b, ko, en, vi in subs:
            txt = {"ko": ko, "en": en, "vi": vi}[use_en if isinstance(use_en, str) else ("en" if use_en else "ko")]
            if not txt:
                continue
            n += 1
            f.write(f"{n}\n{srt_time(a)} --> {srt_time(b + 0.2)}\n{txt}\n\n")


def thumbnail(L, path, bg):
    img = bg.frame(1.0).resize((1280, 720))
    d = ImageDraw.Draw(img)
    lab = L.get("thumb_label") or L["episode_label"]
    lw = d.textlength(lab, font=font("kr", 34, 800))
    d.rounded_rectangle((40, 40, 80 + lw, 104), 32, fill=YELLOW)
    d.text((60, 72), lab, font=font("kr", 34, 800), fill=NAVY, anchor="lm")
    words = L["title_ko"].split(" ", 1)
    d.text((60, 190), words[0], font=font("title", 150), fill=WHITE)
    d.text((60, 365), words[1] if len(words) > 1 else "", font=font("title", 110), fill=YELLOW)
    d.text((64, 530), L.get("title_vi", L["title_en"]), font=font("en", 44, 700), fill=(220, 228, 250))
    d.rounded_rectangle((900, 480, 1230, 670), 30, fill=CORAL)
    bub = L.get("thumb_bubble") or L["words"][0]["ko"]
    bf = font("title", 72 if len(bub) <= 4 else 54)
    d.text((1065, 575), bub, font=bf, fill=WHITE, anchor="mm", align="center")
    img.convert("RGB").save(path, quality=92)


def main():
    global FONT_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("tts_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--fonts", default="fonts")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--limit", type=float, default=0, help="render only first N seconds (test)")
    a = ap.parse_args()
    FONT_DIR = a.fonts
    L = json.load(open(a.lesson, encoding="utf-8"))
    os.makedirs(a.out_dir, exist_ok=True)
    V = Voice(a.tts_dir, L)
    scenes, events, subs, chapters, total = build_timeline(L, V)
    audio = mix_audio(events, V, total, L)
    wav = os.path.join(a.out_dir, "mix.wav")
    sf.write(wav, audio, SR)
    json.dump({"total": total, "scenes": [{k: v for k, v in s.items() if k in ("type", "start", "dur")} for s in scenes]},
              open(os.path.join(a.out_dir, "timeline.json"), "w"), indent=1)
    write_srt(os.path.join(a.out_dir, "ko.srt"), subs)
    write_srt(os.path.join(a.out_dir, "en.srt"), subs, use_en=True)
    write_srt(os.path.join(a.out_dir, "vi.srt"), subs, use_en="vi")
    with open(os.path.join(a.out_dir, "chapters.txt"), "w", encoding="utf-8") as f:
        f.write("0:00 인트로 Intro\n")
        for ct, ko, en in chapters:
            f.write(f"{int(ct // 60)}:{int(ct % 60):02d} {ko} {en}\n")
    bg = Background()
    thumbnail(L, os.path.join(a.out_dir, "thumbnail.jpg"), bg)

    dur = min(total, a.limit) if a.limit else total
    out = os.path.join(a.out_dir, "lesson.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(a.fps), "-i", "-", "-i", wav, "-t", f"{dur:.3f}",
           "-c:v", "libx264", "-preset", os.getenv("X264_PRESET", "medium"), "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nframes = int(dur * a.fps)
    si = 0
    for fi in range(nframes):
        t = fi / a.fps
        while si + 1 < len(scenes) and t >= scenes[si + 1]["start"]:
            si += 1
        s = scenes[si]
        base = bg.frame(t)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        typ = s["type"]
        if typ == "intro":
            draw_intro(img, s, t, L)
        elif typ == "chapter":
            # previous scene stays underneath while the band slides
            draw_chapter(img, s, t)
        elif typ == "word":
            draw_word(img, s, t)
        elif typ == "dialogue":
            draw_dialogue(img, s, t, L)
        elif typ == "quiz":
            draw_quiz(img, s, t, L)
        elif typ == "drill":
            draw_drill(img, s, t)
        elif typ == "review":
            draw_review(img, s, t)
        elif typ == "outro":
            draw_outro(img, s, t, L)
        overlay(img, L, t, total, chapters)
        base.alpha_composite(img)
        p.stdin.write(base.convert("RGB").tobytes())
        if fi % (a.fps * 10) == 0:
            print(f"frame {fi}/{nframes}", flush=True)
    p.stdin.close()
    p.wait()
    print(json.dumps({"mp4": out, "seconds": round(dur, 1)}))
    return p.returncode


if __name__ == "__main__":
    sys.exit(main())
