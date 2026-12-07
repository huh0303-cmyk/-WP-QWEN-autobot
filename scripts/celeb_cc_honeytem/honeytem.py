#!/usr/bin/env python3
"""연예인 꿀템 쇼츠 파이프라인 (CC BY 원본 + 쿠팡 파트너스 + Qwen3-TTS 1.2배).

subcommands
  scout    --min-views 500000                 YouTube CC BY 후보 (YOUTUBE_API_KEY)
  products --source source.json --min 30000 --max 300000
                                              설명란 타임스탬프 제품 → 쿠팡 파트너스 검색·가격필터·제휴링크
  download --source source.json               yt-dlp 원본 받기 (가정용 IP 필요: 사용자 PC)
  build    --work DIR [--speed 1.2]           대본 → Qwen3-TTS → 1.2배 → 클립·자막·상품카드 렌더 → description.txt
환경변수: YOUTUBE_API_KEY, COUPANG_ACCESS_KEY, COUPANG_SECRET_KEY
"""
import argparse, hashlib, hmac, json, os, re, subprocess, sys, time, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import requests

YT = "https://www.googleapis.com/youtube/v3"
QUERIES = ["연예인 꿀템", "연예인 추천템", "연예인 애정템", "셀럽 꿀템", "아이돌 꿀템", "연예인 쇼핑템"]
BLOCK = re.compile(r"(KBS|MBC|SBS|JTBC|tvN|TV ?조선|채널A|MBN|Mnet|엠넷|ENA|EBS|YTN|연합뉴스|1theK|원더케이|"
                   r"뮤직비디오|M/?V\b|\bMV\b|직캠|fancam|무대|full ver|풀버전|재업|reupload|cut\b|클립|다시보기)", re.I)
DISCLOSURE = "이 게시물은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
FONT_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
W, H, VY, VH = 1080, 1920, 420, 608


def log(*a): print(*a, flush=True)


# ---------- scout ----------
def yt(path, params):
    r = requests.get(f"{YT}/{path}", params={**params, "key": os.environ["YOUTUBE_API_KEY"]}, timeout=30)
    r.raise_for_status(); return r.json()


def secs(d):
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    return 0 if not m else int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)


OFFICIAL_HANDLES = [  # 연예인 본인/소속사 공식 채널 (2026-12-07 Chairman: 재업로드 채널 말고 원본 공식 채널)
    "@BLACKPINK", "@BANGTANTV", "@NewJeans_official", "@IVEstarship", "@aespa", "@LESSERAFIM_official",
    "@ILLIT_official", "@BABYMONSTER", "@TWICE", "@pledis17", "@straykids", "@ITZY", "@NMIXX_official",
    "@marieclairekorea", "@ELLEKOREA", "@voguekorea", "@harpersbazaarkorea", "@Cosmopolitan_korea"]


def resolve_channel(handle):
    items = yt("channels", {"part": "id,snippet,statistics", "forHandle": handle}).get("items", [])
    return (items[0]["id"], items[0]["snippet"]["title"]) if items else (None, None)


def scout(a):
    ids = {}
    if a.official:
        report = []
        for h in OFFICIAL_HANDLES:
            cid, name = resolve_channel(h)
            if not cid:
                report.append({"handle": h, "status": "handle_not_found"}); continue
            found = yt("search", {"part": "snippet", "channelId": cid, "type": "video", "videoLicense": "creativeCommon",
                                  "order": "viewCount", "maxResults": 25}).get("items", [])
            report.append({"handle": h, "channel": name, "channel_id": cid, "cc_videos": len(found)})
            log(f"OFFICIAL {h} {name}: CC BY {len(found)}")
            for it in found:
                ids.setdefault(it["id"]["videoId"], "official:" + h)
        Path("official_channels.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for q in ([] if a.official else QUERIES):
        for it in yt("search", {"part": "snippet", "q": q, "type": "video", "videoLicense": "creativeCommon",
                                "order": "viewCount", "regionCode": "KR", "relevanceLanguage": "ko",
                                "maxResults": 25}).get("items", []):
            ids.setdefault(it["id"]["videoId"], q)
    rows, idl = [], list(ids)
    for i in range(0, len(idl), 50):
        for v in yt("videos", {"part": "snippet,status,statistics,contentDetails", "id": ",".join(idl[i:i + 50])})["items"]:
            sn = v["snippet"]
            r = {"video_id": v["id"], "url": f"https://www.youtube.com/watch?v={v['id']}", "title": sn["title"],
                 "channel": sn["channelTitle"], "license": v["status"].get("license"),
                 "views": int(v["statistics"].get("viewCount", 0)), "seconds": secs(v["contentDetails"].get("duration")),
                 "description": sn.get("description", "")}
            r["excluded"] = ("license_not_cc" if r["license"] != "creativeCommon" else
                             "broadcast_or_reupload" if BLOCK.search(r["title"] + " " + r["channel"]) else
                             "below_min_views" if r["views"] < a.min_views else "")
            rows.append(r)
    rows.sort(key=lambda r: -r["views"])
    Path(a.out).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in rows:
        if not r["excluded"]:
            log(f"{r['views']:>10,} {r['video_id']} {r['title'][:60]} [{r['channel']}]")


# ---------- products ----------
def timestamp_products(desc):
    """'0:42 룰루레몬_라이크 어 클라우드 롱라인 브라' → (42, '룰루레몬', '라이크 어 클라우드 롱라인 브라')"""
    out = []
    for m in re.finditer(r"^(\d{1,2}):(\d{2})\s+([^_\n]+)_(.+)$", desc, re.M):
        out.append({"t": int(m[1]) * 60 + int(m[2]), "brand": m[3].strip(), "name": m[4].strip()})
    return out


def coupang_search(keyword, limit=10):
    ak, sk = os.environ["COUPANG_ACCESS_KEY"], os.environ["COUPANG_SECRET_KEY"]
    path = "/v2/providers/affiliate_open_api/apis/openapi/v1/products/search"
    query = urllib.parse.urlencode({"keyword": keyword, "limit": limit})
    dt = datetime.now(timezone.utc).strftime("%y%m%dT%H%M%SZ")
    sig = hmac.new(sk.encode(), (dt + "GET" + path + query).encode(), hashlib.sha256).hexdigest()
    auth = f"CEA algorithm=HmacSHA256, access-key={ak}, signed-date={dt}, signature={sig}"
    r = requests.get("https://api-gateway.coupang.com" + path + "?" + query, headers={"Authorization": auth}, timeout=30)
    r.raise_for_status()
    return (r.json().get("data") or {}).get("productData") or []


def tokens(s): return {t for t in re.split(r"[\s_\-/()\[\]·,]+", s.lower()) if len(t) >= 2}


def products(a):
    src = json.loads(Path(a.source).read_text(encoding="utf-8"))
    picked = []
    for p in timestamp_products(src["description"]):
        try:
            res = coupang_search(f"{p['brand']} {p['name']}")
        except Exception as e:
            log("COUPANG_FAIL", p, e); continue
        want = tokens(p["brand"] + " " + p["name"])
        best = None
        for r in res:
            overlap = len(want & tokens(r["productName"])) / max(1, len(want))
            price = int(r.get("productPrice") or 0)
            if overlap >= 0.5 and a.min <= price <= a.max and (not best or overlap > best[0]):
                best = (overlap, r)
        if best:
            r = best[1]
            picked.append({**p, "coupang_name": r["productName"], "price": int(r["productPrice"]),
                           "link": r["productUrl"], "image": r.get("productImage", ""), "match": round(best[0], 2)})
            log(f"OK  {p['brand']} {p['name']} → {r['productPrice']:,}원")
        else:
            log(f"SKIP {p['brand']} {p['name']} (가격범위·일치 상품 없음)")
        time.sleep(1.2)  # 파트너스 API 분당 호출 제한 보호
    Path(a.out).write_text(json.dumps(picked[: a.top], ensure_ascii=False, indent=2), encoding="utf-8")


# ---------- download ----------
def download(a):
    src = json.loads(Path(a.source).read_text(encoding="utf-8"))
    subprocess.run(["yt-dlp", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b", "--merge-output-format",
                    "mp4", "--no-playlist", "-o", str(Path(a.work) / "source.%(ext)s"), src["url"]], check=True)


# ---------- build ----------
def tts_edge(lines, work, speed):
    """무료 edge-tts (Microsoft 공개 음성). 속도는 rate로 직접 반영."""
    durs = []
    for i, line in enumerate(lines):
        fast = work / f"l{i:02d}f.wav"; mp3 = work / f"l{i:02d}.mp3"
        subprocess.run(["edge-tts", "--voice", "ko-KR-SunHiNeural", f"--rate=+{round((speed - 1) * 100)}%",
                        "--text", line, "--write-media", str(mp3)], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "44100", str(fast)], check=True)
        durs.append(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                   "-of", "csv=p=0", str(fast)]).decode()))
    return durs


def tts(lines, work, speed):
    import numpy as np, soundfile as sf, torch
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", device_map="cpu", dtype=torch.float32)
    durs = []
    for i, line in enumerate(lines):  # 한 줄씩 생성(메모리 보호)
        out, sr = m.generate_custom_voice(text=line, speaker="sohee", language="korean", instruct="밝고 경쾌한 쇼핑 소개 톤")
        w = out[0]
        raw, fast = work / f"l{i:02d}.wav", work / f"l{i:02d}f.wav"
        sf.write(raw, np.asarray(w, dtype=np.float32), sr)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-filter:a", f"atempo={speed}", str(fast)], check=True)
        durs.append(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                   "-of", "csv=p=0", str(fast)]).decode()))
    return durs


def font(p, s):
    from PIL import ImageFont
    return ImageFont.truetype(p, s, index=1)


def wrap(d, text, f, mw):
    lines, cur = [], ""
    for w in text.split(" "):
        c = (cur + " " + w).strip()
        if d.textlength(c, font=f) > mw and cur: lines.append(cur); cur = w
        else: cur = c
    return lines + [cur]


def frame(path, title, sub_title, sub, card, credit):
    from PIL import Image, ImageDraw
    GOLD, INK = (255, 205, 60), (30, 25, 20)  # 서울지수 gold_frame 팔레트
    im = Image.new("RGBA", (W, H), (*INK, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 330], fill=INK); d.rectangle([0, 322, W, 330], fill=GOLD)
    d.rounded_rectangle([40, 36, 300, 104], 14, fill=GOLD)
    d.text((170, 70), "서울지수 꿀템", font=font(FONT_B, 36), fill=INK, anchor="mm")
    d.text((W / 2, 175), title, font=font(FONT_B, 76), fill="white", anchor="mm")
    d.text((W / 2, 265), sub_title, font=font(FONT_R, 52), fill=GOLD, anchor="mm")
    d.rectangle([0, VY, W, VY + VH], fill=(0, 0, 0, 0))  # 영상이 비치는 구멍
    d.rectangle([0, VY + VH - 50, W, VY + VH], fill=(0, 0, 0, 140))
    d.text((24, VY + VH - 25), credit, font=font(FONT_R, 28), fill=(235, 235, 235), anchor="lm")
    if sub:
        f, y = font(FONT_B, 64), 1200
        for line in wrap(d, sub, f, 960):
            d.text((W / 2, y), line, font=f, fill="white", anchor="mm", stroke_width=5, stroke_fill="black"); y += 90
    if card:
        d.rounded_rectangle([60, 1540, W - 60, 1770], 30, fill=(255, 255, 255))
        nf = font(FONT_B, 46); name = wrap(d, card["label"], nf, W - 220)[0]
        d.text((110, 1605), name, font=nf, fill=(30, 30, 30), anchor="lm")
        d.text((110, 1690), card["price"], font=font(FONT_B, 50), fill=(200, 140, 0), anchor="lm")
        d.text((W - 110, 1690), "고정댓글·설명란 링크 ›", font=font(FONT_R, 34), fill=(90, 90, 100), anchor="rm")
    d.text((W / 2, 1850), "쿠팡 파트너스 활동으로 수수료를 받을 수 있음 · AI 음성", font=font(FONT_R, 28),
           fill=(150, 150, 160), anchor="mm")
    im.save(path)


def build(a):
    work = Path(a.work)
    src = json.loads((work / "source.json").read_text(encoding="utf-8"))
    prods = json.loads((work / "products.json").read_text(encoding="utf-8"))
    has_src = (work / "source.mp4").exists()
    person = a.person
    lines = [a.intro or f"{person}이 직접 공개한 애정템, 가격까지 정리했어요."]
    for p in prods:
        nm = p['name'].split('(')[0].strip()
        lines.append(f"{p['brand']} {nm}, 쿠팡에서 {p['price']:,}원대예요." if p.get("price") else f"{p['brand']} {nm}, 영상에서 바로 확인해 보세요.")
    lines.append("제품 링크는 고정 댓글과 설명란에 모아 뒀어요.")
    durs = (tts_edge if a.tts == "edge" else tts)(lines, work, a.speed)
    segs = []
    for i, (line, dur) in enumerate(zip(lines, durs)):
        p = prods[i - 1] if 1 <= i <= len(prods) else None
        card = {"label": f"{p['brand']} {p['name']}", "price": f"{p['price']:,}원" if p.get("price") else "쿠팡 가격 연동 전"} if p else None
        png = work / f"o{i:02d}.png"
        frame(png, a.title, a.subtitle, line, card, f"영상: {src['channel']} · CC BY")
        start = p["t"] + 2 if p else (8 if i == 0 else max(0, src["seconds"] - 20))
        seg = work / f"s{i:02d}.mp4"; dur_v = dur + 0.25
        vin = (["-ss", str(start), "-t", f"{dur_v:.3f}", "-i", str(work / "source.mp4")] if has_src else
               ["-loop", "1", "-framerate", "30", "-t", f"{dur_v:.3f}", "-i", a.still] if a.still else
               ["-f", "lavfi", "-t", f"{dur_v:.3f}", "-i", f"color=c=0x2d2d37:s={W}x{VH}:r=30"])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *vin, "-loop", "1", "-t", f"{dur_v:.3f}", "-i", str(png),
                        "-i", str(work / f"l{i:02d}f.wav"), "-filter_complex",
                        f"[0:v]scale={W}:{VH}:force_original_aspect_ratio=increase,crop={W}:{VH},fps=30[v];"
                        f"color=c=black:s={W}x{H}:r=30:d={dur_v:.3f}[bg];[bg][v]overlay=0:{VY}[b];[b][1:v]overlay=0:0,format=yuv420p[o];"
                        f"[2:a]apad=pad_dur=0.25[a]",
                        "-map", "[o]", "-map", "[a]", "-t", f"{dur_v:.3f}", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "20", "-c:a", "aac", "-ar", "44100", str(seg)], check=True)
        segs.append(seg)
    (work / "concat.txt").write_text("".join(f"file '{s.name}'\n" for s in segs))
    out = work / a.out
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "concat.txt"),
                    "-c", "copy", str(out)], check=True)
    desc = [f"{person} 애정템, 쿠팡 가격 정리 (3만~30만 원대)", "", DISCLOSURE, ""]
    desc += [f"▶ {p['brand']} {p['name']} — " + (f"{p['price']:,}원" if p.get("price") else "가격 미확인") + "\n" + (p.get("link") or "(쿠팡 파트너스 키 연동 후 자동 삽입)") for p in prods]
    desc += ["", f"원본 영상: {src['title']} / {src['channel']}", src["url"],
             "라이선스: 크리에이티브 커먼즈 저작자 표시(CC BY) — 원본 일부를 인용했습니다.",
             "가격은 제작 시점 쿠팡 기준이며 변동될 수 있습니다. 음성은 AI 내레이션입니다.", "", "#Shorts #서울지수 #꿀템"]
    (work / "description.txt").write_text("\n".join(desc), encoding="utf-8")
    log("BUILT", out, "source_clip" if has_src else "PLACEHOLDER(no source.mp4)")


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("scout"); s.add_argument("--min-views", type=int, default=100000); s.add_argument("--official", action="store_true"); s.add_argument("--out", default="candidates.json")
    s = sp.add_parser("products"); s.add_argument("--source", required=True); s.add_argument("--min", type=int, default=30000)
    s.add_argument("--max", type=int, default=300000); s.add_argument("--top", type=int, default=4); s.add_argument("--out", default="products.json")
    s = sp.add_parser("download"); s.add_argument("--source", required=True); s.add_argument("--work", default=".")
    s = sp.add_parser("build"); s.add_argument("--work", default="."); s.add_argument("--speed", type=float, default=1.2)
    s.add_argument("--person", required=True); s.add_argument("--title", default="연예인 내돈내산 꿀템")
    s.add_argument("--subtitle", default="가격까지 한 번에 정리!"); s.add_argument("--tts", choices=["qwen", "edge"], default="qwen")
    s.add_argument("--intro", default="")
    s.add_argument("--still", default="", help="source.mp4가 없을 때 영상 칸에 쓸 이미지(원본 썸네일)"); s.add_argument("--out", default="final.mp4")
    a = ap.parse_args()
    {"scout": scout, "products": products, "download": download, "build": build}[a.cmd](a)


if __name__ == "__main__":
    main()
