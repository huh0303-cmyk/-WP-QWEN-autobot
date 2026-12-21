#!/usr/bin/env python3
"""Daily private card-news Shorts for the youtube-channels-2 channels.

Free stack only: Google News RSS -> original Pillow cards -> edge-tts -> ffmpeg.
Upload is always private, only after channels?mine=true equals the locked
channel_id, and at most once per channel per KST day.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import textwrap
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "k365_daily_card_shorts.json"
KST = dt.timezone(dt.timedelta(hours=9))
W, H = 1080, 1920
ITEMS = 3
FONT_PATHS = (
    "/usr/share/fonts/truetype/nanum/NanumGothicExtraBold.ttf",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    "C:/Windows/Fonts/malgunbd.ttf",
)
SKIP_WORDS = ("[포토]", "[사설]", "[칼럼]", "[부고]", "[인사]", "오늘의 운세", "카더라", "광고", "AD")
AD_DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."


def load_config(path=CONFIG):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    keys = [c["key"] for c in data["channels"]]
    ids = [c["channel_id"] for c in data["channels"]]
    if len(set(keys)) != len(keys) or len(set(ids)) != len(ids):
        raise RuntimeError("duplicate channel key or channel_id in k365 config")
    return data


def channel_by_key(data, key):
    for row in data["channels"]:
        if row["key"] == key:
            return row
    raise KeyError(key)


def channel_for_cron(data, cron):
    """Map a GitHub schedule string to exactly one scheduled channel."""
    hits = [c for c in data["channels"] if c.get("scheduled") and c["cron_utc"] == cron]
    if len(hits) != 1:
        raise RuntimeError(f"cron {cron!r} matches {len(hits)} scheduled channels")
    return hits[0]


def clean_title(title, source):
    headline = title
    if source and headline.endswith(" - " + source):
        headline = headline[: -len(" - " + source)]
    elif " - " in headline:
        headline = headline.rsplit(" - ", 1)[0]
    return re.sub(r"\s+", " ", headline).strip()


def parse_feed(xml_bytes, now=None, max_age_hours=60, limit=ITEMS):
    now = now or dt.datetime.now(dt.timezone.utc)
    root = ET.fromstring(xml_bytes)
    rows, seen = [], set()
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        source = (item.findtext("source") or "").strip()
        link = (item.findtext("link") or "").strip()
        try:
            stamp = parsedate_to_datetime(item.findtext("pubDate") or "").astimezone(dt.timezone.utc)
        except (TypeError, ValueError):
            continue
        if not source and " - " in title:
            source = title.rsplit(" - ", 1)[-1].strip()
        headline = clean_title(title, source)
        if not link.startswith("https://") or len(headline) < 10 or not source:
            continue
        if any(w in headline for w in SKIP_WORDS):
            continue
        if (now - stamp).total_seconds() > max_age_hours * 3600:
            continue
        key = re.sub(r"[^0-9A-Za-z가-힣]", "", headline)[:18]
        if key in seen:
            continue
        seen.add(key)
        rows.append({"title": headline, "source": source, "link": link, "published_at": stamp.isoformat()})
    rows.sort(key=lambda r: r["published_at"], reverse=True)
    if limit != ITEMS:
        return rows[:limit]
    return pick_distinct(rows)


def pick_distinct(rows):
    rows = sorted(rows, key=lambda r: r["published_at"], reverse=True)
    # Prefer distinct outlets so one publisher does not fill the whole card set.
    picked, outlets = [], set()
    for r in rows:
        if r["source"] not in outlets:
            picked.append(r)
            outlets.add(r["source"])
        if len(picked) == ITEMS:
            break
    for r in rows:
        if len(picked) == ITEMS:
            break
        if r not in picked:
            picked.append(r)
    return picked


def relevant(channel, row, exclude=()):
    t = row["title"]
    if any(w in t for w in exclude):
        return False
    if channel.get("must_include_any") and not any(w in t for w in channel["must_include_any"]):
        return False
    if channel.get("must_include_any_2") and not any(w in t for w in channel["must_include_any_2"]):
        return False
    return True


def fetch_items(channel, exclude=()):
    """Try each query in order; keep only on-topic, attributed, recent items."""
    pool, seen = [], set()
    for q in channel.get("queries") or [channel["query"]]:
        url = "https://news.google.com/rss/search?" + urlencode({"q": q, "hl": "ko", "gl": "KR", "ceid": "KR:ko"})
        req = urllib.request.Request(url, headers={"User-Agent": "K365CardShorts/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=25) as res:
                rows = parse_feed(res.read(), limit=12)
        except Exception as exc:  # one bad query must not stop the others
            print("QUERY_FAILED", q, exc, flush=True)
            continue
        for r in rows:
            key = re.sub(r"[^0-9A-Za-z가-힣]", "", r["title"])[:18]
            if key not in seen and relevant(channel, r, exclude):
                seen.add(key)
                pool.append(r)
    items = pick_distinct(pool)
    if len(items) < ITEMS:
        raise RuntimeError(f"only {len(items)} on-topic recent items for {channel['key']}; no publication")
    return items


def _affiliate_rows(spec):
    data = json.loads((ROOT / spec["source"]).read_text(encoding="utf-8"))
    rows = data.get("items") or data.get("products") or data.get("links") or []
    out = []
    for r in rows:
        url = r.get("affiliate_url") or r.get("url") or ""
        title = r.get("title_ko") or r.get("title") or r.get("cta_text") or ""
        if not url.startswith("https://link.coupang.com/"):
            continue
        if "ids" in spec and r.get("id") not in spec["ids"]:
            continue
        if "category" in spec and r.get("category") != spec["category"]:
            continue
        if "category_prefix" in spec and not str(r.get("category", "")).startswith(spec["category_prefix"]):
            continue
        if r.get("enabled") is False:
            continue
        if "ids" in spec and r.get("type") in ("coupang_home", "any_page"):
            title = "쿠팡에서 오늘의 특가 둘러보기"
        out.append({"title": re.sub(r"\s+", " ", title).strip(), "url": url})
    return out


def shared_store(data):
    link = data.get("shared_store_link") or {}
    url = link.get("url", "")
    if not url.startswith("https://influencers.coupang.com/") and not url.startswith("https://link.coupang.com/"):
        raise RuntimeError("shared store link missing or not a Coupang URL")
    return {"title": link.get("name", "SEOULMALL"), "url": url}


def affiliate_picks(channel, day):
    """Rotate verified account-generated Coupang links by KST day. Never invent links."""
    pool, seen = [], set()
    for spec in channel.get("affiliate", []):
        for r in _affiliate_rows(spec):
            if r["url"] not in seen:
                seen.add(r["url"])
                pool.append(r)
    if not pool:
        return []
    n = min(channel.get("affiliate_picks_per_day", 2), len(pool))
    start = dt.date(int(day[:4]), int(day[4:6]), int(day[6:])).toordinal() % len(pool)
    return [pool[(start + i) % len(pool)] for i in range(n)]


def day_tag(channel, day):
    return f"[K365-{channel['key'].upper()}-{day}]"


def narration(channel, items):
    parts = [f"{channel['headline']}, 세 가지만 빠르게 정리합니다."]
    for i, it in enumerate(items, 1):
        parts.append(f"{i}번. {it['title']}. {it['source']} 보도입니다.")
    parts.append("오늘의 추천템과 원문 링크는 설명란에서 확인하세요.")
    return " ".join(parts)


def build_description(channel, items, day, picks, store=None):
    lines = [f"{channel['headline']} ({day[:4]}.{day[4:6]}.{day[6:]}) - {channel['display_name']} 자체 제작 카드뉴스", ""]
    if store:
        lines.append(f"🛒 {store['title']} 쇼핑몰: {store['url']}")
    if picks:
        lines.append("오늘의 추천템 (쿠팡):")
        lines += [f"- {p['title']}\n  {p['url']}" for p in picks]
    if store or picks:
        lines += [AD_DISCLOSURE, ""]
    lines.append("출처 (보도 원문):")
    for i, it in enumerate(items, 1):
        lines.append(f"{i}. {it['title']} - {it['source']}\n   {it['link']}")
    if channel.get("disclaimer"):
        lines += ["", channel["disclaimer"]]
    lines += ["", " ".join("#" + t for t in channel["tags"]), day_tag(channel, day)]
    return "\n".join(lines)[:4900]


def build_title(channel, items):
    first = items[0]["title"]
    title = f"{channel['headline']} | {first}"
    if len(title) > 90:
        title = title[:89] + "…"
    return title + " #Shorts"


def _font(size):
    from PIL import ImageFont

    fp = next((p for p in FONT_PATHS if Path(p).exists()), None)
    if not fp:
        raise RuntimeError("Korean font unavailable")
    return ImageFont.truetype(fp, size)


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i : i + 2], 16) for i in (0, 2, 4))


def _draw_wrapped(d, text, font, box, fill, width_chars, max_lines, stroke=0):
    x0, y0, x1, y1 = box
    lines = textwrap.wrap(text, width=width_chars, break_long_words=True)[:max_lines]
    heights = [d.textbbox((0, 0), ln, font=font)[3] for ln in lines]
    gap = 22
    total = sum(heights) + gap * max(0, len(lines) - 1)
    y = y0 + max(0, (y1 - y0 - total) // 2)
    for ln, h in zip(lines, heights):
        w = d.textbbox((0, 0), ln, font=font)[2]
        d.text((x0 + (x1 - x0 - w) // 2, y), ln, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += h + gap


def render_cards(channel, items, day, out_dir, picks=(), store=None):
    from PIL import Image, ImageDraw

    out_dir.mkdir(parents=True, exist_ok=True)
    main, accent = (_hex(c) for c in channel["palette"])
    big, mid, small = _font(92), _font(66), _font(38)
    stamp = f"{day[:4]}.{day[4:6]}.{day[6:]}"
    cards = []

    def base():
        img = Image.new("RGB", (W, H), main)
        d = ImageDraw.Draw(img)
        for i in range(0, H, 6):  # subtle vertical shade
            shade = int(40 * i / H)
            d.line([(0, i), (W, i)], fill=tuple(max(0, v - shade) for v in main), width=6)
        d.rectangle((0, 0, W, 150), fill=accent)
        d.text((50, 45), channel["display_name"], font=small, fill=main)
        d.text((W - 300, 45), stamp, font=small, fill=main)
        return img, d

    img, d = base()
    _draw_wrapped(d, channel["headline"], big, (60, 520, W - 60, 1000), accent, 9, 3, stroke=3)
    d.text((W // 2 - 170, 1120), "TOP 3 정리", font=mid, fill=(255, 255, 255))
    cards.append(img)

    for i, it in enumerate(items, 1):
        img, d = base()
        d.ellipse((W // 2 - 90, 300, W // 2 + 90, 480), fill=accent)
        num_w = d.textbbox((0, 0), str(i), font=big)[2]
        d.text((W // 2 - num_w // 2, 335), str(i), font=big, fill=main)
        d.rounded_rectangle((50, 600, W - 50, 1380), radius=36, fill=(255, 255, 255))
        _draw_wrapped(d, it["title"], mid, (90, 640, W - 90, 1340), (20, 20, 20), 13, 6)
        _draw_wrapped(d, "출처: " + it["source"], small, (60, 1440, W - 60, 1520), accent, 30, 1)
        cards.append(img)

    if picks or store:
        img, d = base()
        _draw_wrapped(d, "오늘의 추천템" if picks else "SEOULMALL", big, (60, 260, W - 60, 460), accent, 10, 1, stroke=3)
        y = 560
        for p in (picks or [{"title": "설명란 SEOULMALL에서 오늘의 핫템 보기"}]):
            d.rounded_rectangle((60, y, W - 60, y + 380), radius=30, fill=(255, 255, 255))
            _draw_wrapped(d, p["title"].split(",")[0][:36], mid, (100, y + 20, W - 100, y + 360), (20, 20, 20), 13, 4)
            y += 430
        _draw_wrapped(d, "링크는 설명란 · 쿠팡 파트너스 광고 포함", small, (60, 1520, W - 60, 1600), (255, 255, 255), 30, 1)
        cards.append(img)

    img, d = base()
    _draw_wrapped(d, "원문 링크는 설명란에서 확인하세요", mid, (60, 640, W - 60, 1100), (255, 255, 255), 11, 3, stroke=2)
    _draw_wrapped(d, "구독하고 매일 받아보기", small, (60, 1250, W - 60, 1330), accent, 30, 1)
    cards.append(img)

    paths = []
    for n, card in enumerate(cards, 1):
        p = out_dir / f"card_{n:02d}.jpg"
        card.save(p, quality=92)
        paths.append(p)
    return paths


def tts(text, out, voice, rate):
    import asyncio

    import edge_tts

    asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(out)))
    if not out.exists() or out.stat().st_size < 2000:
        raise RuntimeError("edge-tts produced no audio")


def assemble(cards, audio, out_dir):
    dur = float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
            text=True,
        ).strip()
    )
    total = min(58.0, dur + 1.2)
    per = total / len(cards)
    listing = out_dir / "cards.txt"
    body = "".join(f"file '{c.name}'\nduration {per:.3f}\n" for c in cards) + f"file '{cards[-1].name}'\n"
    listing.write_text(body, encoding="utf-8")
    video = out_dir / "short.mp4"
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(listing),
            "-i", str(audio),
            "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
            "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.2f}", "-movflags", "+faststart",
            str(video),
        ],
        check=True,
        timeout=300,
    )
    return video, total


def youtube_service(channel):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    p = channel["secret_profile"]
    cid = os.getenv(f"YOUTUBE_OAUTH_CLIENT_ID_{p}", "")
    csec = os.getenv(f"YOUTUBE_OAUTH_CLIENT_SECRET_{p}", "")
    tok = os.getenv(f"YOUTUBE_OAUTH_REFRESH_TOKEN_{p}", "")
    if not (cid and csec and tok):
        raise RuntimeError(f"OAuth secrets for {p} unavailable; refusing upload")
    creds = Credentials(None, refresh_token=tok, token_uri="https://oauth2.googleapis.com/token", client_id=cid, client_secret=csec)
    svc = build("youtube", "v3", credentials=creds, cache_discovery=False)
    rows = svc.channels().list(part="id,contentDetails", mine=True).execute().get("items", [])
    if len(rows) != 1 or rows[0].get("id") != channel["channel_id"]:
        raise RuntimeError(f"authenticated channel does not match locked {channel['key']} channel_id")
    return svc, rows[0]["contentDetails"]["relatedPlaylists"]["uploads"]


def already_uploaded(svc, uploads, tag):
    rows = svc.playlistItems().list(part="snippet", playlistId=uploads, maxResults=25).execute().get("items", [])
    return any(tag in (r.get("snippet", {}).get("description", "") + r.get("snippet", {}).get("title", "")) for r in rows)


def upload(svc, channel, video, title, description):
    from googleapiclient.http import MediaFileUpload

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": channel["tags"],
            "categoryId": channel["category_id"],
            "defaultLanguage": "ko",
        },
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
    }
    req = svc.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(video), mimetype="video/mp4", resumable=True))
    result = None
    while result is None:
        _, result = req.next_chunk()
    vid = result.get("id")
    if not vid:
        raise RuntimeError("YouTube returned no video id")
    check = svc.videos().list(part="snippet,status", id=vid).execute().get("items", [])
    if len(check) != 1 or check[0]["snippet"]["channelId"] != channel["channel_id"] or check[0]["status"]["privacyStatus"] != "private":
        raise RuntimeError("post-upload verification failed; do not retry blindly")
    return {"video_id": vid, "url": f"https://www.youtube.com/shorts/{vid}", "channel_id": channel["channel_id"], "privacy": "private"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", help="channel key (manual run)")
    ap.add_argument("--cron", help="GitHub schedule string (scheduled run)")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--force", action="store_true", help="ignore the once-per-KST-day guard")
    ap.add_argument("--outdir", default="artifacts/k365-card-shorts")
    args = ap.parse_args(argv)

    data = load_config()
    if args.cron:
        channel = channel_for_cron(data, args.cron)
    elif args.channel:
        channel = channel_by_key(data, args.channel)
    else:
        ap.error("--channel or --cron required")

    day = dt.datetime.now(KST).strftime("%Y%m%d")
    tag = day_tag(channel, day)
    out = Path(args.outdir) / day / channel["key"]
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"channel": channel["key"], "channel_id": channel["channel_id"], "day_kst": day, "status": "STARTED"}

    svc = uploads = None
    if args.upload:
        svc, uploads = youtube_service(channel)
        print("IDENTITY_OK", channel["key"], channel["channel_id"], flush=True)
        if not args.force and already_uploaded(svc, uploads, tag):
            manifest["status"] = "SKIPPED_ALREADY_UPLOADED_TODAY"
            (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            print("SKIP already uploaded today", tag, flush=True)
            return 0

    store = shared_store(data)
    picks = affiliate_picks(channel, day)
    items = fetch_items(channel, data.get("exclude_words", ()))
    print("SOURCES_OK", json.dumps(items, ensure_ascii=False), flush=True)
    cards = render_cards(channel, items, day, out, picks, store)
    audio = out / "voice.mp3"
    tts(narration(channel, items), audio, data["tts"]["voice"], data["tts"]["rate"])
    video, seconds = assemble(cards, audio, out)
    title = build_title(channel, items)
    description = build_description(channel, items, day, picks, store)
    manifest.update(status="PREPARED", items=items, affiliate=picks, store=store, title=title, seconds=round(seconds, 1), video=str(video))
    if args.upload:
        receipt = upload(svc, channel, video, title, description)
        manifest.update(status="VERIFIED_PRIVATE", receipt=receipt)
        print("PUBLISH_OK", json.dumps(receipt, ensure_ascii=False), flush=True)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "description.txt").write_text(description, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
