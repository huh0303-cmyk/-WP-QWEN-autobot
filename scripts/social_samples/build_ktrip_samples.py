#!/usr/bin/env python3
"""K트립 365 인스타·스레드 샘플 빌더 (2026-12-13).

만드는 것 (공개 발행 없음, 파일만 생성):
  1) 릴스 MP4 1080x1920, 약 20초 — Pexels 세로 영상 + 퍼블릭도메인 BGM
  2) 사진 게시물(카드뉴스) 1080x1350 3장 — Pexels 사진
  3) 인스타 캡션, 스레드 반말 글, 크레딧(출처) 텍스트

규칙: Pexels 라이선스 소스만, AI 이미지 없음, TTS 없음(Edge TTS 금지 준수),
쿠팡 파트너스 대가성 문구를 캡션 첫 줄 + 영상 첫 3초 + 이미지 우상단에 표시.
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "samples/ktrip365_20261213")
WORK = Path("/tmp/ktrip_work")
OUT.mkdir(parents=True, exist_ok=True)
WORK.mkdir(parents=True, exist_ok=True)

KEY = os.environ.get("PEXELS_API_KEY", "").strip()
if not KEY:
    sys.exit("PEXELS_API_KEY missing")

SHOP = "https://influencers.coupang.com/s/seoulshop"
DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
UA = {"User-Agent": "london-social-sample/1.0"}

FONT_BOLD = None
FONT_REG = None
for cand in [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
]:
    if Path(cand).exists():
        FONT_BOLD = cand
for cand in [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]:
    if Path(cand).exists():
        FONT_REG = cand
        break
if not FONT_BOLD:
    sys.exit("Noto CJK font missing")
FONT_REG = FONT_REG or FONT_BOLD
KR_INDEX = 1  # NotoSansCJK .ttc: 0=JP, 1=KR, 2=SC, 3=TC, 4=HK


def font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=KR_INDEX)


def get_json(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def download(url, path, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=180) as r, open(path, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    return path


def pexels(path, **params):
    return get_json(
        "https://api.pexels.com/" + path + "?" + urllib.parse.urlencode(params),
        {"Authorization": KEY},
    )


def slug(url):
    m = re.search(r"/(?:video|photo)/([^/]+?)-\d+/?$", url or "")
    return (m.group(1) if m else "").replace("-", " ")


GOOD = ["night", "winter", "snow", "christmas", "tower", "palace", "skyline", "bridge",
        "light", "street", "city", "han river", "lantern", "hanok", "cheonggyecheon",
        "gyeongbokgung", "bukchon", "myeongdong", "namsan", "lotte", "gangnam"]
BAD = ["protest", "accident", "crowded subway", "office", "interview", "model", "fashion",
       "couple", "kiss", "food", "eating", "market", "restaurant", "vendor", "stall", "shop"]

PLACE_KO = {
    "gyeongbokgung": "경복궁", "cheonggyecheon": "청계천", "bukchon": "북촌 한옥마을",
    "myeongdong": "명동", "namsan": "남산", "n seoul tower": "N서울타워",
    "seoul tower": "N서울타워", "lotte world tower": "롯데월드타워", "han river": "한강",
    "gangnam": "강남", "dongdaemun": "동대문", "insadong": "인사동", "seongsu bridge": "성수대교",
}


def place_from(s):
    s = s.lower()
    for k, v in PLACE_KO.items():
        if k in s:
            return v
    return None


def score(s):
    s = s.lower()
    if "seoul" not in s and "korea" not in s:
        return -99
    v = sum(2 for g in GOOD if g in s)
    v -= sum(5 for b in BAD if b in s)
    return v


# ---------------------------------------------------------------- videos
def pick_videos(n=5):
    seen_users, chosen, pool = set(), [], []
    for q in ["seoul night", "seoul winter", "seoul city lights", "seoul palace", "seoul street"]:
        try:
            res = pexels("videos/search", query=q, orientation="portrait", size="large", per_page=40)
        except Exception as e:  # noqa
            print("pexels video search failed", q, e)
            continue
        for v in res.get("videos", []):
            files = [f for f in v.get("video_files", []) if f.get("width") and f.get("height")
                     and f["height"] > f["width"] and f["height"] >= 1600]
            if not files or v.get("duration", 0) < 6:
                continue
            best = sorted(files, key=lambda f: (abs(f["height"] - 1920), -f["height"]))[0]
            s = slug(v.get("url"))
            pool.append((score(s), v, best, s))
    pool.sort(key=lambda t: -t[0])
    for sc, v, best, s in pool:
        uid = v.get("user", {}).get("id")
        if sc < 0 or v["id"] in [c["id"] for c in chosen] or uid in seen_users:
            continue
        seen_users.add(uid)
        chosen.append({"id": v["id"], "url": v["url"], "user": v["user"]["name"],
                       "file": best["link"], "slug": s, "duration": v["duration"]})
        if len(chosen) == n:
            break
    return chosen


# ---------------------------------------------------------------- photos
def pick_photos(n=3):
    pool = []
    for q in ["seoul night skyline", "seoul winter", "gyeongbokgung", "seoul tower night", "bukchon hanok"]:
        try:
            res = pexels("v1/search", query=q, orientation="portrait", per_page=30)
        except Exception as e:  # noqa
            print("pexels photo search failed", q, e)
            continue
        for p in res.get("photos", []):
            s = (p.get("alt") or "") + " " + slug(p.get("url"))
            if p.get("height", 0) < 1800:
                continue
            pool.append((score(s), p, s))
    pool.sort(key=lambda t: -t[0])
    chosen, users = [], set()
    for sc, p, s in pool:
        if sc < 0 or p["photographer_id"] in users:
            continue
        users.add(p["photographer_id"])
        chosen.append({"id": p["id"], "url": p["url"], "user": p["photographer"],
                       "src": p["src"]["original"], "alt": p.get("alt") or "", "slug": s})
        if len(chosen) == n:
            break
    return chosen


# ---------------------------------------------------------------- overlays
def text_png(path, w, h, items):
    """items: list of dict(text, y, size, bold, fill, shadow, align, box)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for it in items:
        f = font(it["size"], it.get("bold", True))
        lines = it["text"].split("\n")
        y = it["y"]
        for line in lines:
            bb = d.textbbox((0, 0), line, font=f)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            x = (w - tw) // 2 if it.get("align", "c") == "c" else it.get("x", 60)
            if it.get("box"):
                pad = it.get("pad", 22)
                d.rounded_rectangle([x - pad, y - pad // 2, x + tw + pad, y + th + pad],
                                    radius=18, fill=it["box"])
            if it.get("shadow", True):
                sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                ImageDraw.Draw(sh).text((x + 3, y + 4 - bb[1]), line, font=f, fill=(0, 0, 0, 170))
                im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(5)))
                d = ImageDraw.Draw(im)
            d.text((x, y - bb[1]), line, font=f, fill=it.get("fill", "white"))
            y += int(th * it.get("lh", 1.35))
    im.save(path)
    return path


def run(cmd):
    print("+", " ".join(cmd)[:300])
    subprocess.run(cmd, check=True)


def music():
    """Public domain BGM (US Air Force band, Wikimedia Commons)."""
    title = "File:Arirang_-_Airmen_of_Note_-_United_States_Air_Force_Band.mp3"
    info = get_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url", "format": "json"}))
    page = next(iter(info["query"]["pages"].values()))
    url = page["imageinfo"][0]["url"]
    p = WORK / "bgm.mp3"
    download(url, p)
    return p, {"title": "Arirang (big band)", "artist": "Airmen of Note, U.S. Air Force Band",
               "license": "Public domain", "source": "https://commons.wikimedia.org/wiki/" + title}


def build_reel(videos, bgm):
    W, H, SEG, XF = 1080, 1920, 4.2, 0.45
    hooks = [
        "서울 처음이면\n여기부터 가봐",
        None, None, None,
        None,
    ]
    generic = ["걷기만 해도 좋은 곳", "여기서 사진 한 장", "천천히 둘러보기", "놓치면 아쉬운 풍경"]
    segs, overlays = [], []
    for i, v in enumerate(videos):
        src = download(v["file"], WORK / f"v{i}.mp4")
        out = WORK / f"s{i}.mp4"
        start = 1.0 if v["duration"] > SEG + 2 else 0
        run(["ffmpeg", "-y", "-ss", str(start), "-i", str(src), "-t", str(SEG), "-an",
             "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,"
                    f"eq=saturation=1.08:contrast=1.03,format=yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out)])
        segs.append(out)
        place = place_from(v["slug"])
        if i == 0:
            caption = hooks[0]
        elif i == len(videos) - 1:
            caption = None
        else:
            caption = place or generic[(i - 1) % len(generic)]
        overlays.append(caption)

    # xfade chain
    inputs = []
    for s in segs:
        inputs += ["-i", str(s)]
    fc, last = [], "[0:v]"
    for i in range(1, len(segs)):
        off = round(i * (SEG - XF), 3)
        lab = f"[x{i}]"
        fc.append(f"{last}[{i}:v]xfade=transition=fade:duration={XF}:offset={off}{lab}")
        last = lab
    total = round(len(segs) * SEG - (len(segs) - 1) * XF, 2)

    # text overlays (PNG), timed
    pngs = []
    badge = text_png(WORK / "badge.png", W, H, [
        {"text": "유료 광고 포함", "y": 120, "size": 34, "align": "l", "x": 820, "box": (0, 0, 0, 120),
         "shadow": False, "pad": 18}])
    pngs.append((badge, 0, 3.5))
    for i, cap in enumerate(overlays):
        if not cap:
            continue
        t0 = i * (SEG - XF) + 0.3
        size = 104 if i == 0 else 78
        p = text_png(WORK / f"cap{i}.png", W, H, [{"text": cap, "y": 1320 if i else 720, "size": size,
                                                     "box": (0, 0, 0, 95), "pad": 26}])
        pngs.append((p, t0, t0 + SEG - 0.6))
    end_t0 = total - SEG + 0.5
    endcard = text_png(WORK / "end.png", W, H, [
        {"text": "서울 여행 준비물", "y": 700, "size": 84},
        {"text": "프로필 링크 → 서울샵", "y": 850, "size": 64, "fill": (255, 224, 102)},
        {"text": "@ktrip365", "y": 1640, "size": 44, "bold": False},
    ])
    pngs.append((endcard, end_t0, total))
    base = len(segs)
    for p, *_ in pngs:
        inputs += ["-i", str(p)]
    # dim end segment slightly for legibility
    fc.append(f"{last}drawbox=x=0:y=0:w=iw:h=ih:color=black@0.28:t=fill:enable='gte(t,{end_t0})'[d0]")
    last = "[d0]"
    for j, (p, a, b) in enumerate(pngs):
        lab = f"[o{j}]"
        fc.append(f"{last}[{base + j}:v]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'{lab}")
        last = lab
    inputs += ["-i", str(bgm)]
    aidx = base + len(pngs)
    fc.append(f"[{aidx}:a]atrim=0:{total},afade=t=in:st=0:d=0.8,afade=t=out:st={total - 1.5}:d=1.5,"
              f"volume=0.85[a]")
    out = OUT / "1_릴스_K트립365_서울첫여행코스_20초.mp4"
    run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", last, "-map", "[a]",
         "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(total), str(out)])
    # contact sheet for QA
    run(["ffmpeg", "-y", "-i", str(out), "-vf", "fps=1/2,scale=270:-1,tile=5x2", "-frames:v", "1",
         str(OUT / "qa_릴스_프레임.jpg")])
    return out, total


def cover_fit(img, w, h):
    r = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * r + 1), int(img.height * r + 1)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def gradient(w, h, top=0, bottom=210):
    g = Image.new("L", (1, h))
    for y in range(h):
        t = max(0, (y - h * 0.45) / (h * 0.55))
        g.putpixel((0, y), int(top + (bottom - top) * t))
    return Image.merge("RGBA", [Image.new("L", (w, h), 0)] * 3 + [g.resize((w, h))])


def build_cards(photos):
    W, H = 1080, 1350
    files = []
    imgs = []
    for i, p in enumerate(photos):
        path = download(p["src"], WORK / f"p{i}.jpg")
        imgs.append(Image.open(path).convert("RGB"))

    def ad_badge(im):
        return Image.alpha_composite(im, Image.open(text_png(WORK / "adb.png", W, H, [
            {"text": "#광고", "y": 48, "size": 34, "align": "l", "x": 930, "box": (0, 0, 0, 140),
             "shadow": False, "pad": 16}])))

    # slide 1 cover
    im = cover_fit(imgs[0], W, H).convert("RGBA")
    im = Image.alpha_composite(im, gradient(W, H))
    im = Image.alpha_composite(im, Image.open(text_png(WORK / "c1.png", W, H, [
        {"text": "K트립 365", "y": 930, "size": 36, "bold": False, "fill": (255, 224, 102)},
        {"text": "12월 서울 여행\n이것만 챙기면 끝", "y": 990, "size": 86},
    ])))
    im = ad_badge(im)
    f1 = OUT / "2_사진게시물_1_표지.jpg"
    im.convert("RGB").save(f1, quality=93)
    files.append(f1)

    # slide 2 checklist on blurred photo
    bg = cover_fit(imgs[2 if len(imgs) > 2 else 0], W, H).filter(ImageFilter.GaussianBlur(18))
    bg = Image.alpha_composite(bg.convert("RGBA"), Image.new("RGBA", (W, H), (10, 14, 30, 150)))
    items = [
        ("01", "보조배터리", "추우면 배터리가 빨리 닳아요"),
        ("02", "핫팩·장갑", "야경 보러 오래 서 있을 때"),
        ("03", "교통카드", "지하철·버스 한 장으로"),
        ("04", "여행용 파우치", "충전기·이어폰 한 번에 정리"),
        ("05", "작은 크로스백", "명동·시장 걸을 때 편해요"),
    ]
    rows = [{"text": "겨울 서울 준비물 5", "y": 110, "size": 72}]
    y = 300
    for num, title, sub in items:
        rows.append({"text": f"{num}  {title}", "y": y, "size": 56, "align": "l", "x": 110})
        rows.append({"text": sub, "y": y + 82, "size": 36, "bold": False, "align": "l", "x": 196,
                     "fill": (220, 225, 235)})
        y += 190
    bg = Image.alpha_composite(bg, Image.open(text_png(WORK / "c2.png", W, H, rows)))
    bg = ad_badge(bg)
    f2 = OUT / "2_사진게시물_2_체크리스트.jpg"
    bg.convert("RGB").save(f2, quality=93)
    files.append(f2)

    # slide 3 CTA
    im = cover_fit(imgs[1 if len(imgs) > 1 else 0], W, H).convert("RGBA")
    im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (0, 0, 0, 90)))
    im = Image.alpha_composite(im, Image.open(text_png(WORK / "c3.png", W, H, [
        {"text": "준비물은 한 번에", "y": 520, "size": 80},
        {"text": "프로필 링크 → 서울샵", "y": 660, "size": 64, "fill": (255, 224, 102)},
        {"text": "저장해 두고 출발 전에 체크!", "y": 1150, "size": 40, "bold": False},
    ])))
    im = ad_badge(im)
    f3 = OUT / "2_사진게시물_3_링크안내.jpg"
    im.convert("RGB").save(f3, quality=93)
    files.append(f3)
    return files


def main():
    videos = pick_videos(5)
    photos = pick_photos(3)
    print(json.dumps({"videos": videos, "photos": photos}, ensure_ascii=False, indent=1)[:4000])
    if len(videos) < 4 or len(photos) < 1:
        sys.exit("not enough licensed media found")
    bgm, bgm_meta = music()
    reel, total = build_reel(videos, bgm)
    cards = build_cards(photos)

    ig_caption = f"""{DISCLOSURE}

12월 서울, 밤이 더 예쁜 계절 🎄
여행 가기 전에 이 5가지만 챙기면 훨씬 편해요.

01 보조배터리 — 추우면 빨리 닳아요
02 핫팩·장갑 — 야경 볼 때 필수
03 교통카드 — 지하철·버스 한 장으로
04 여행용 파우치 — 충전기·이어폰 한 번에
05 작은 크로스백 — 명동·시장 걸을 때

👉 준비물 모음은 프로필 링크(서울샵)에서 확인하세요.
저장해 두고 출발 전에 체크! 📌

#서울여행 #겨울여행 #서울가볼만한곳 #여행준비물 #K트립365 #seoultravel #koreatrip"""

    threads_text = f"""{DISCLOSURE}

12월에 서울 갈 사람? 밤에 나가면 진짜 예뻐 🎄
근데 추워서 폰 배터리 금방 나가니까 보조배터리는 꼭 챙겨.
핫팩이랑 장갑도. 야경 보다가 손 얼어 😂

내가 쓸 만한 거 모아둔 데 있어. 이거 한번 가서 봐 👇
{SHOP}"""

    reel_caption = f"""{DISCLOSURE}

서울 처음이면 여기부터 가봐요 ✨
하루 코스로 걷기 좋은 곳만 모았어요.

여행 준비물은 프로필 링크(서울샵)에 모아뒀어요 👆
저장해 두고 같이 갈 사람 태그! 📌

#서울여행 #서울가볼만한곳 #서울데이트 #K트립365 #seoultravel #koreatrip"""
    (OUT / "3_인스타_캡션_카드뉴스.txt").write_text(ig_caption, encoding="utf-8")
    (OUT / "3_인스타_캡션_릴스.txt").write_text(reel_caption, encoding="utf-8")
    (OUT / "4_스레드_반말글.txt").write_text(threads_text, encoding="utf-8")
    credits = ["K트립 365 샘플 출처 (2026-12-13)", "", "릴스 영상 (Pexels License):"]
    credits += [f"- {v['url']} by {v['user']}" for v in videos]
    credits += ["", "사진 (Pexels License):"] + [f"- {p['url']} by {p['user']}" for p in photos]
    credits += ["", f"음악: {bgm_meta['title']} — {bgm_meta['artist']} ({bgm_meta['license']})",
                bgm_meta["source"]]
    (OUT / "5_출처.txt").write_text("\n".join(credits), encoding="utf-8")
    (OUT / "meta.json").write_text(json.dumps({"reel_seconds": total, "videos": videos, "photos": photos,
                                               "music": bgm_meta}, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
    print("done", reel, cards)


if __name__ == "__main__":
    main()
