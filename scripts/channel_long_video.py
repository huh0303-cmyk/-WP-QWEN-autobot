#!/usr/bin/env python3
"""Daily 3-5 minute narrated video for the Health Clinic USA / Japan and Seoul_Jisoo1 shopping channels.

Free-only health TTS order: Fish Audio -> Qwen3-TTS -> Edge TTS. Localized stock searches target Japanese seniors in Japan and a varied U.S. pool including Asian Americans.
Pexels/Pixabay licensed footage and photos -> ffmpeg (Ken Burns, burned-in subtitles) -> YouTube Data API.
Safety: exact authenticated channel ID must equal the locked UC ID before any upload; one video
per KST day per channel (checked against the channel's uploads); health scripts pass a
claim/dosage gate; shopping scripts may use only facts from config/korea_travel_catalog.json.
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import glob
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
KST = dt.timezone(dt.timedelta(hours=9))
W, H, FPS = 1280, 720, 25
UA = {"User-Agent": "Korea365-ChannelVideo/1.0"}

CHANNELS = {
    "health_usa": {
        "channel_id": "UC91BpNSb4nUwD6jrpthK7FQ", "token_env": "HEALTH_CLINIC_YOUTUBE_REFRESH_TOKEN_EN",
        "lang": "en", "voice": "en-US-AriaNeural", "voice_id_env": "HEALTH_CLINIC_VOICE_ID_EN_B", "voice_id_default": "pNInz6obpgDQGcFmaJgB", "category": "26", "kind": "health", "offset": 0,
        "name": "Health Clinic USA", "tag": "#HealthClinic #SeniorHealth #HealthyAging",
    },
    "health_japan": {
        "channel_id": "UCC_PcHMv-Uxpr00Pjw_J2Wg", "token_env": "HEALTH_CLINIC_YOUTUBE_REFRESH_TOKEN_JP",
        "lang": "ja", "voice": "ja-JP-NanamiNeural", "voice_id_env": "ELEVENLABS_VOICE_ID_HEALTH_JAPAN", "voice_id_default": "", "category": "26", "kind": "health", "offset": 17,
        "name": "Health_Clinic_Japan", "tag": "#シニア健康 #健康習慣 #サプリメント",
    },
    "shopping": {
        "channel_id": "UCAizx0tPkRSol8sIhanN_QQ", "token_env": "YOUTUBE_OAUTH_REFRESH_TOKEN_SHOPPING_SEOUL_JISOO1",
        "lang": "en", "voice": "en-US-JennyNeural", "voice_id_env": "ELEVENLABS_VOICE_ID_SEOUL_JISOO1", "voice_id_default": "EXAVITQu4vr4xnSDxMaL", "category": "19", "kind": "shopping", "offset": 0,
        "name": "Seoul_Jisoo1", "tag": "#Korea #SeoulTravel #KoreaHotels",
    },
}

LENGTH = {"en": (520, 720, "words"), "ja": (1150, 1700, "characters")}
DISCLAIMER = {
    "en": "This video is general education, not medical advice. Supplements are not medicines and do not replace treatment. "
          "Talk with your doctor or pharmacist before starting anything new, especially if you take medication.",
    "ja": "この動画は一般的な健康情報であり、医療上の助言ではありません。サプリメントは医薬品ではなく、治療の代わりにはなりません。"
          "新しく始める前に、特にお薬を飲んでいる方は、医師や薬剤師にご相談ください。",
}
AI_NOTE = {"en": "Narration is a synthetic neural voice. Visuals are licensed stock footage and photos (Pexels, Pixabay).",
           "ja": "ナレーションは合成音声です。映像・写真はライセンスされたストック素材(Pexels, Pixabay)です。"}

BANNED = {
    "en": re.compile(r"(?i)\b(cures?|cured|curing|miracle|guarantee[ds]?|reverses? (?:diabetes|dementia|aging)|"
                     r"replaces? (?:your )?(?:medication|doctor|treatment)|stop taking|no side effects|100% (?:safe|effective))\b"),
    "ja": re.compile(r"(治る|治す|治せ|完治|奇跡|必ず効|薬をやめ|副作用(?:は)?(?:ありません|なし)|100%)"),
}
DOSAGE = re.compile(r"(?i)\b\d+(?:\.\d+)?\s?(?:mg|mcg|µg|iu|grams?|g)\b|\d+\s?(?:ミリグラム|マイクログラム|mg|㎎)")
SHOP_BANNED = re.compile(r"(?i)(\$\s?\d|₩\s?\d|\b\d+\s?(?:usd|krw|won|dollars)\b|\b\d(?:\.\d)?\s?stars?\b|best price|cheapest|discount|% off)")


# ----------------------------------------------------------------- catalog + topic choice
def load_topic(channel: str, date: dt.date, topic_key: str = "") -> dict:
    cfg = CHANNELS[channel]
    if cfg["kind"] == "health":
        topics = json.loads((ROOT / "config/senior_health_topics.json").read_text(encoding="utf-8"))["topics"]
    else:
        topics = json.loads((ROOT / "config/korea_travel_catalog.json").read_text(encoding="utf-8"))["topics"]
    if topic_key:
        return next(t for t in topics if t["key"] == topic_key)
    return topics[(date.toordinal() + cfg["offset"]) % len(topics)]


def affiliate(url: str, kind: str) -> str:
    param = {"booking": ("aid", os.getenv("BOOKING_AID", "")), "agoda": ("cid", os.getenv("AGODA_CID", "")),
             "klook": ("aid", os.getenv("KLOOK_AID", ""))}.get(kind, ("", ""))
    if param[1]:
        return url + ("&" if "?" in url else "?") + f"{param[0]}={quote(param[1])}"
    return url


def shopping_links(topic: dict) -> list[tuple[str, str]]:
    cat = json.loads((ROOT / "config/korea_travel_catalog.json").read_text(encoding="utf-8"))
    tpl, out = cat["link_templates"], []
    booking_tpl = tpl.get("booking", "https://www.booking.com/searchresults.html?ss={q}")
    agoda_tpl = tpl.get("agoda", "https://www.agoda.com/search?text={q}")
    for hid in topic.get("items", []):
        h = cat["hotels"][hid]
        q = quote(h["name"] + " Korea")
        out.append((f"{h['name']} on Booking.com", affiliate(booking_tpl.format(q=q), "booking")))
        out.append((f"{h['name']} on Agoda", affiliate(agoda_tpl.format(q=q), "agoda")))
        if "trip_com_seoul_hotels" in tpl:
            out.append((f"{h['name']} on Trip.com", tpl["trip_com_seoul_hotels"]))
    for _ in topic.get("links", []):
        if "klook_korea" in tpl:
            out.append(("Tours, passes, eSIM & transfers (Klook)", affiliate(tpl["klook_korea"].format(q=quote("Korea")), "klook")))
        elif "trip_com_seoul_tours_packages" in tpl:
            out.append(("Tours, passes & transfers (Trip.com)", tpl["trip_com_seoul_tours_packages"]))
    seen, uniq = set(), []
    for label, url in out:
        if url not in seen:
            seen.add(url)
            uniq.append((label, url))
    return uniq


# ----------------------------------------------------------------- script writing
def build_prompt(channel: str, topic: dict, retry_note: str = "") -> str:
    cfg = CHANNELS[channel]
    lang = cfg["lang"]
    lo, hi, unit = LENGTH[lang]
    language = "English" if lang == "en" else "Japanese (natural, polite spoken Japanese for seniors)"
    if cfg["kind"] == "health":
        name = topic[lang] if lang in topic else topic["en"]
        rules = (
            f"Topic: {name}" + (f" (focus: {topic['focus']})" if topic.get("focus") else "") + f". Type: {topic['kind']}.\n"
            + ("Audience: adults 60+ and their families in Japan. Warm, calm, plain spoken Japanese, short sentences. Use familiar Japanese daily-life settings and examples.\n" if lang == "ja" else
               "Audience: adults 60+ and their families in the United States. Warm, calm, plain American English, short sentences. Show a mix of U.S. seniors, including Asian American people, without inferring identity from appearance.\n")
            + "Cover: what it is, what it is commonly used for, what the general evidence says (mixed or limited where true), who should be careful "
            "(medication interactions such as blood thinners, kidney or liver conditions, pregnancy not relevant), food sources where relevant, "
            "and when to see a doctor. Use cautious wording such as 'may help support' or 'is often used for'.\n"
            "FORBIDDEN: cure/treat/prevent-disease claims, miracle or guarantee language, dosage numbers (no mg/mcg/IU/grams), brand names, "
            "telling people to stop medicines, invented studies, statistics or percentages, personal anecdotes.\n"
        )
    else:
        facts = list(topic.get("facts", []))
        cat = json.loads((ROOT / "config/korea_travel_catalog.json").read_text(encoding="utf-8"))
        for hid in topic.get("items", []):
            h = cat["hotels"][hid]
            facts.append(f"{h['name']} - {h['area']}: {h['note']}")
        rules = (
            f"Topic: {topic['title_hint']}.\nAudience: international travelers planning a trip to Korea. Friendly, practical, upbeat.\n"
            "USE ONLY THESE FACTS (do not add other facts):\n" + "\n".join(f"- {f}" for f in facts) + "\n"
            "You may add generic travel common sense (check opening hours, book early in peak season) but NO prices, ratings, awards, discounts, "
            "years, distances in minutes, or availability claims. Tell viewers to check current rates and availability through the links in the description. "
            "Name hotels exactly as written above.\n"
        )
    return f"""You write narration for a 3-5 minute YouTube video in {language}.
{rules}
Structure: a hook (1 scene), 6-9 content scenes, a short friendly closing (1 scene). 9-12 scenes in total.
Total narration length: {lo}-{hi} {unit}. Each scene is 2-5 sentences of spoken narration (no headings, no bullet marks, no emojis, no stage directions).
For every health scene, use a concrete visual phrase reflecting the audience locale: Japan scenes should show Japanese older adults or recognizable everyday Japanese settings; U.S. scenes should show varied American seniors, including Asian American people across the episode. Avoid repeating the same demographic phrase every scene. For Korea travel always name the place.
{retry_note}
Return ONLY JSON: {{"title":"<=65 chars, specific and honest, no clickbait, no year","hook":"one sentence summary for the description",
"tags":["5-10 short tags"],"scenes":[{{"narration":"...","visual":"..."}}]}}"""


def count_len(text: str, lang: str) -> int:
    return len(re.findall(r"\w+", text)) if lang == "en" else len(re.sub(r"\s", "", text))


def validate_script(data: dict, channel: str) -> list[str]:
    cfg, problems = CHANNELS[channel], []
    lang = cfg["lang"]
    scenes = data.get("scenes") or []
    if not 8 <= len(scenes) <= 14:
        problems.append(f"scene count {len(scenes)}")
    total = sum(count_len(s.get("narration", ""), lang) for s in scenes)
    lo, hi, unit = LENGTH[lang]
    if not lo * 0.9 <= total <= hi * 1.1:
        problems.append(f"length {total} {unit} outside {lo}-{hi}")
    text = " ".join([data.get("title", "")] + [s.get("narration", "") for s in scenes])
    m = BANNED[lang].search(text)
    if m:
        problems.append(f"banned claim '{m.group(0)}'")
    if cfg["kind"] == "health" and DOSAGE.search(text):
        problems.append("dosage number")
    if cfg["kind"] == "shopping" and SHOP_BANNED.search(text):
        problems.append("price/rating claim")
    if not data.get("title") or len(data["title"]) > 100:
        problems.append("title")
    if any(not s.get("narration") or not s.get("visual") for s in scenes):
        problems.append("empty scene field")
    return problems


def write_script(channel: str, topic: dict) -> dict:
    import economy_text
    note, last = "", []
    for attempt in range(4):
        raw = economy_text.generate_text(build_prompt(channel, topic, note), temperature=0.6)
        m = re.search(r"\{.*\}", raw, re.S)
        try:
            data = json.loads(m.group(0))
        except (AttributeError, ValueError):
            last = ["unparseable JSON"]
            note = "Your last answer was not valid JSON. Return only the JSON object."
            continue
        last = validate_script(data, channel)
        if not last:
            return data
        note = "Fix these problems from your previous attempt: " + "; ".join(last) + "."
        print(f"script attempt {attempt + 1} rejected: {last}", flush=True)
    raise RuntimeError(f"No acceptable script after retries: {last}")


# ----------------------------------------------------------------- media
def pexels_video(query: str, used: set, key: str, *, context: re.Pattern[str] | None = None):
    try:
        r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": key},
                         params={"query": query, "orientation": "landscape", "per_page": 12}, timeout=25)
        r.raise_for_status()
        for v in r.json().get("videos", []):
            if f"pv{v['id']}" in used or not 5 <= v.get("duration", 0) <= 60:
                continue
            if context is not None:
                tags = " ".join([t.get("name", "") if isinstance(t, dict) else str(t) for t in (v.get("tags") or [])])
                if tags and not context.search(tags):
                    continue
            files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and 1000 <= (f.get("width") or 0) <= 1920]
            if files:
                files.sort(key=lambda f: abs((f["width"] or 0) - 1280))
                return {"id": f"pv{v['id']}", "url": files[0]["link"], "type": "video", "credit": "Pexels"}
    except requests.RequestException as exc:
        print(f"pexels_video error: {type(exc).__name__}", flush=True)
    return None


def pixabay_video(query: str, used: set, key: str, *, context: re.Pattern[str] | None = None):
    try:
        r = requests.get("https://pixabay.com/api/videos/", params={
            "key": key, "q": query, "video_type": "film", "safesearch": "true", "per_page": 12
        }, timeout=25)
        r.raise_for_status()
        for v in r.json().get("hits", []):
            if f"pvx{v['id']}" in used:
                continue
            if not (5 <= v.get("duration", 0) <= 90):
                continue
            if context is not None and not context.search(v.get("tags") or ""):
                continue
            videos = v.get("videos", {})
            for quality in ("large", "medium"):
                cand = videos.get(quality)
                if cand and cand.get("url") and (cand.get("width") or 0) >= 1280:
                    return {"id": f"pvx{v['id']}", "url": cand["url"], "type": "video", "credit": "Pixabay"}
    except requests.RequestException as exc:
        print(f"pixabay_video error: {type(exc).__name__}", flush=True)
    return None


JAPAN_FOOD_CONTEXT = re.compile(
    r"^(?!.*\b(?:people|person|man|woman|men|women|child|children|family|couple|chef|hands?|eating)\b)"
    r"(?=.*\b(?:meal|food|bento|miso|tofu|rice|vegetables|salmon|soup|salad|dish)\b)",
    re.I,
)

HEALTH_IMAGE_CONTEXT = {
    "health_japan": re.compile(
        r"\bJapanese (?:older |elderly |senior )?(?:man|woman|men|women|person|people|adults?|couple|seniors?|doctor|patient)\b"
        r"|日本人", re.I,
    ),
    "health_usa": re.compile(r"\b(?:united states|usa|u\.s|american|new york|los angeles|chicago|san francisco)\b", re.I),
}


def pexels_photo(query: str, used: set, key: str, *, context: re.Pattern[str] | None = None):
    r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                     params={"query": query, "orientation": "landscape", "per_page": 12}, timeout=25)
    r.raise_for_status()
    for p in r.json().get("photos", []):
        if context is not None and not context.search(p.get("alt") or ""):
            continue
        if f"pp{p['id']}" not in used and p.get("width", 0) >= 1280:
            return {"id": f"pp{p['id']}", "url": p["src"]["large2x"], "type": "image", "credit": "Pexels"}
    return None


def pixabay_photo(query: str, used: set, key: str, *, context: re.Pattern[str] | None = None):
    r = requests.get("https://pixabay.com/api/", params={"key": key, "q": query, "image_type": "photo", "orientation": "horizontal",
                                                           "safesearch": "true", "min_width": 1280, "per_page": 12}, timeout=25)
    r.raise_for_status()
    for p in r.json().get("hits", []):
        if context is not None and not context.search(p.get("tags") or ""):
            continue
        if f"px{p['id']}" not in used:
            return {"id": f"px{p['id']}", "url": p["largeImageURL"], "type": "image", "credit": "Pixabay"}
    return None


def fetch_emergency_health_media(channel: str, used: set, tmp: Path, idx: int):
    """Guarantees authentic, cinematic B-roll stock footage for health channels without static cards."""
    pk, xk = os.getenv("PEXELS_API_KEY", ""), os.getenv("PIXABAY_KEY", "") or os.getenv("PIXABAY_API_KEY", "")
    queries = [
        "senior doctor consultation healthcare",
        "older adults healthy lifestyle walking park",
        "fresh healthy vegetables nutrition salad",
        "senior wellness exercise physical health",
        "medical stethoscope doctor desk hospital",
        "senior couple smiling outdoors sunlight",
        "older person drinking water hydration",
    ]
    shift = idx % len(queries)
    rotated = queries[shift:] + queries[:shift]
    for q in rotated:
        if pk:
            m = pexels_video(q, used, pk)
            if m:
                ext = "mp4"
                path = tmp / f"media_{idx:02d}.{ext}"
                try:
                    with requests.get(m["url"], headers=UA, timeout=90, stream=True) as resp:
                        if resp.status_code == 200:
                            with path.open("wb") as fh:
                                for chunk in resp.iter_content(1 << 16):
                                    fh.write(chunk)
                            if path.stat().st_size >= 20_000:
                                used.add(m["id"])
                                return {**m, "path": path, "query": q}
                except Exception:
                    pass
        if xk:
            m = pixabay_video(q, used, xk)
            if m:
                ext = "mp4"
                path = tmp / f"media_{idx:02d}.{ext}"
                try:
                    with requests.get(m["url"], headers=UA, timeout=90, stream=True) as resp:
                        if resp.status_code == 200:
                            with path.open("wb") as fh:
                                for chunk in resp.iter_content(1 << 16):
                                    fh.write(chunk)
                            if path.stat().st_size >= 20_000:
                                used.add(m["id"])
                                return {**m, "path": path, "query": q}
                except Exception:
                    pass
        if pk:
            m = pexels_photo(q, used, pk)
            if m:
                path = tmp / f"media_{idx:02d}.jpg"
                try:
                    with requests.get(m["url"], headers=UA, timeout=90, stream=True) as resp:
                        if resp.status_code == 200:
                            with path.open("wb") as fh:
                                for chunk in resp.iter_content(1 << 16):
                                    fh.write(chunk)
                            if path.stat().st_size >= 20_000:
                                used.add(m["id"])
                                return {**m, "path": path, "query": q}
                except Exception:
                    pass
        if xk:
            m = pixabay_photo(q, used, xk)
            if m:
                path = tmp / f"media_{idx:02d}.jpg"
                try:
                    with requests.get(m["url"], headers=UA, timeout=90, stream=True) as resp:
                        if resp.status_code == 200:
                            with path.open("wb") as fh:
                                for chunk in resp.iter_content(1 << 16):
                                    fh.write(chunk)
                            if path.stat().st_size >= 20_000:
                                used.add(m["id"])
                                return {**m, "path": path, "query": q}
                except Exception:
                    pass
    return None


def fetch_media(query: str, want_video: bool, used: set, tmp: Path, idx: int, kind: str = "", channel: str = ""):
    original_query = query.strip()
    if kind == "shopping" and not re.search(r"(?i)korea|seoul|busan|jeju|hanok|myeongdong|hongdae|gangnam", query):
        query = "Korea " + query
    localized_queries = fetch_media_queries(channel, original_query)
    if channel in ("health_japan", "health_usa") and localized_queries:
        shift = idx % len(localized_queries)
        localized_queries = localized_queries[shift:] + localized_queries[:shift]
    pk, xk = os.getenv("PEXELS_API_KEY", ""), os.getenv("PIXABAY_KEY", "") or os.getenv("PIXABAY_API_KEY", "")
    words = query.split()
    context = HEALTH_IMAGE_CONTEXT.get(channel)
    queries = localized_queries if context is not None else localized_queries + [query]
    if context is None and len(words) > 2:
        queries.append(" ".join(words[:2]))
    queries = list(dict.fromkeys(q for q in queries if q))
    steps = []
    # Video-first priority: if video is requested, try Pexels Video and Pixabay Video before photos
    if want_video:
        for q in queries:
            if pk:
                steps.append((pexels_video, q, pk, None))
            if xk:
                steps.append((pixabay_video, q, xk, None))
    # Secondary photo fallbacks
    for q in queries:
        if pk:
            steps.append((pexels_photo, q, pk, context))
        if xk:
            steps.append((pixabay_photo, q, xk, context))
    if channel == "health_japan":
        meals = ["Japanese bento vegetables overhead", "Japanese rice miso soup meal overhead",
                 "Japanese grilled fish vegetable meal overhead", "Japanese tofu vegetable dish overhead"]
        shift = idx % len(meals)
        for meal in meals[shift:] + meals[:shift]:
            if pk:
                steps.append((pexels_photo, meal, pk, JAPAN_FOOD_CONTEXT))
            if xk:
                steps.append((pixabay_photo, meal, xk, JAPAN_FOOD_CONTEXT))
    for step in steps:
        fn, q, key = step[0], step[1], step[2]
        step_ctx = step[3] if len(step) > 3 else None
        try:
            m = fn(q, used, key, context=step_ctx) if step_ctx is not None else fn(q, used, key)
        except requests.RequestException as exc:
            print(f"media source error {fn.__name__}: {type(exc).__name__}", flush=True)
            continue
        if not m:
            continue
        ext = "mp4" if m["type"] == "video" else "jpg"
        path = tmp / f"media_{idx:02d}.{ext}"
        with requests.get(m["url"], headers=UA, timeout=90, stream=True) as resp:
            if resp.status_code != 200:
                continue
            with path.open("wb") as fh:
                for chunk in resp.iter_content(1 << 16):
                    fh.write(chunk)
        if path.stat().st_size < 20_000:
            continue
        used.add(m["id"])
        return {**m, "path": path, "query": q}
    return None


def font_path(bold: bool = True) -> str | None:
    pats = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/**/NotoSansCJK*-Bold*.ttc", "/usr/share/fonts/**/DejaVuSans-Bold.ttf"]
    for p in pats:
        hits = glob.glob(p, recursive=True)
        if hits:
            return hits[0]
    return None


def fallback_card(text: str, path: Path, seed: int):
    from PIL import Image, ImageDraw, ImageFont
    rnd = random.Random(seed)
    base = [rnd.randint(20, 90) for _ in range(3)]
    img = Image.new("RGB", (1920, 1080), tuple(base))
    d = ImageDraw.Draw(img)
    for y in range(1080):
        c = tuple(min(255, int(b + y / 1080 * 70)) for b in base)
        d.line([(0, y), (1920, y)], fill=c)
    f = ImageFont.truetype(font_path() or "", 86) if font_path() else ImageFont.load_default()
    d.text((960, 540), text[:40], font=f, fill=(255, 255, 255), anchor="mm")
    img.save(path, quality=90)


def run(cmd: list[str]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {r.stderr[-600:]}")
    return r.stdout


def duration(path: Path) -> float:
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).strip())


def _trim_leading_silence(path: Path) -> None:
    """Remove any encoded leading silence so narration starts with the first frame."""
    trimmed = path.with_name(path.stem + ".trimmed.mp3")
    result = subprocess.run(
        ["ffmpeg", "-y", "-i", str(path),
         "-af", "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-50dB",
         "-codec:a", "libmp3lame", "-q:a", "2", str(trimmed)],
        capture_output=True, text=True,
    )
    if result.returncode != 0 or not trimmed.exists() or trimmed.stat().st_size <= 2000:
        trimmed.unlink(missing_ok=True)
        raise RuntimeError("Could not verify/trim leading silence from narration audio")
    os.replace(trimmed, path)


async def _tts(text: str, voice: str, out: Path, elevenlabs_voice_id: str = "", require_fish: bool = False, narrator_profile: dict | None = None):
    """3-Tier Zero-Cost High-Quality TTS Engine:
    Tier 1 (Primary): Fish Audio (s2.1-pro-free)
    Tier 2 (Fallback): Qwen3-TTS (Local / Endpoint)
    Tier 3 (Final Fallback): Edge-TTS (calibrated rate/prosody, zero robotic cadence)
    """
    lang = "ja" if require_fish else "en"
    errors = []

    # Tier 1: Fish Audio s2.1-pro-free (Neural multi-lingual synthesis)
    api_key = os.getenv("FISH_AUDIO_API_KEY", "").strip()
    if api_key:
        try:
            fish_payload = {"text": text, "format": "mp3"}
            fish_reference_id = (os.getenv(narrator_profile.get("fish_reference_env", ""), "").strip()
                                 if narrator_profile else "")
            if fish_reference_id:
                fish_payload["reference_id"] = fish_reference_id
            if narrator_profile and narrator_profile.get("delivery") and not fish_reference_id:
                raise ValueError("Selected narrator has no Fish Audio reference")
            response = requests.post(
                "https://api.fish.audio/v1/tts",
                headers={"Authorization": f"Bearer {api_key}", "model": os.getenv("FISH_AUDIO_MODEL", "s2.1-pro-free"),
                         "Content-Type": "application/json", "Accept": "audio/mpeg"},
                json=fish_payload, timeout=150,
            )
            if response.ok and len(response.content) > 2000 and not response.content.lstrip().startswith(b"{"):
                out.write_bytes(response.content)
                _trim_leading_silence(out)
                print(f"TTS_ENGINE=fish_audio model={os.getenv('FISH_AUDIO_MODEL', 's2.1-pro-free')} bytes={out.stat().st_size}", flush=True)
                return
            errors.append(f"fish_audio_http_{response.status_code}")
        except Exception as exc:
            errors.append(f"fish_audio_{type(exc).__name__}")
    else:
        errors.append("fish_audio_key_missing")

    # Tier 2: Qwen3-TTS (Local / Endpoint compatible service)
    qwen_url = os.getenv("QWEN3_TTS_URL", "").strip()
    qwen_key = os.getenv("QWEN3_TTS_API_KEY", "").strip()
    if qwen_url:
        try:
            headers = {"Content-Type": "application/json"}
            if qwen_key:
                headers["Authorization"] = f"Bearer {qwen_key}"
            payload = {
                "text": text,
                "language": "Japanese" if lang == "ja" else "English",
                "speaker": (os.getenv(narrator_profile.get("qwen_speaker_env", ""), "").strip()
                            or (narrator_profile.get("qwen_speaker") if narrator_profile else "")
                            or os.getenv("QWEN3_TTS_SPEAKER_JA" if lang == "ja" else "QWEN3_TTS_SPEAKER_EN", "default")),
                "instruct": (
                    f"Use the selected {narrator_profile['gender']} narrator profile {narrator_profile['name']}; "
                    f"{narrator_profile.get('delivery', 'professional documentary or news-anchor delivery')}; "
                    "use clear diction and a trustworthy tone."
                    if narrator_profile else
                    "Calm documentary or professional news-anchor narration, clear diction, warm and trustworthy."
                ),
                "response_format": "mp3",
            }
            response = requests.post(qwen_url, headers=headers, json=payload, timeout=180)
            if response.ok and len(response.content) > 2000 and not response.content.lstrip().startswith(b"{"):
                out.write_bytes(response.content)
                _trim_leading_silence(out)
                print(f"TTS_ENGINE=qwen3_tts bytes={out.stat().st_size}", flush=True)
                return
            errors.append(f"qwen3_tts_http_{response.status_code}")
        except Exception as exc:
            errors.append(f"qwen3_tts_{type(exc).__name__}")
    else:
        errors.append("qwen3_tts_url_missing")

    # Tier 3: Edge TTS (Final Free Fallback, calibrated rates to avoid robotic cadence)
    edge_voice = voice
    if not edge_voice or (lang == "ja" and not edge_voice.startswith("ja-")) or (lang == "en" and not edge_voice.startswith("en-")):
        edge_voice = "ja-JP-KeitaNeural" if lang == "ja" else "en-US-GuyNeural"
    try:
        import edge_tts
        edge_rate = (narrator_profile or {}).get("edge_rate", "-5%")
        await edge_tts.Communicate(text, edge_voice, rate=edge_rate).save(str(out))
        if out.exists() and out.stat().st_size > 2000:
            _trim_leading_silence(out)
            print(f"TTS_ENGINE=edge_tts voice={edge_voice} rate={edge_rate} bytes={out.stat().st_size}", flush=True)
            return
        errors.append("edge_tts_empty_audio")
    except Exception as exc:
        errors.append(f"edge_tts_{type(exc).__name__}")
    raise RuntimeError("TTS providers exhausted in required order Fish Audio -> Qwen3-TTS -> Edge TTS: " + ", ".join(errors))


def choose_health_narrator(channel: str) -> dict:
    """Choose one of four gender-balanced documentary/news narrator profiles."""
    pools = {
        "health_usa": [
            {
                "name": "Adam", "delivery": "warm, authoritative, calm senior health documentary",
                "gender": "male", "elevenlabs_voice_id": os.getenv("HEALTH_CLINIC_VOICE_ID_EN_B", "pNInz6obpgDQGcFmaJgB"),
                "edge_rate": "-6%", "edge_voice": "en-US-GuyNeural",
                "fish_reference_env": "FISH_HEALTH_USA_MALE_1_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_MALE_1_SPEAKER", "qwen_speaker": "Adam",
            },
            {
                "name": "Rachel", "delivery": "empathetic, trusted, conversational senior health guide",
                "gender": "female", "elevenlabs_voice_id": os.getenv("HEALTH_CLINIC_VOICE_ID_EN_A", "21m00Tcm4TlvDq8ikWAM"),
                "edge_rate": "-2%", "edge_voice": "en-US-AriaNeural",
                "fish_reference_env": "FISH_HEALTH_USA_FEMALE_1_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_FEMALE_1_SPEAKER", "qwen_speaker": "Rachel",
            },
            {
                "name": "Guy", "delivery": "calm, measured documentary narration",
                "gender": "male", "elevenlabs_voice_id": os.getenv("HEALTH_CLINIC_VOICE_ID_EN_B", "pNInz6obpgDQGcFmaJgB"),
                "edge_rate": "-8%", "edge_voice": "en-US-GuyNeural",
                "fish_reference_env": "FISH_HEALTH_USA_MALE_1_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_MALE_1_SPEAKER", "qwen_speaker": "Guy",
            },
            {
                "name": "Aria", "delivery": "professional news anchor delivery, crisp and steady",
                "gender": "female", "elevenlabs_voice_id": os.getenv("HEALTH_CLINIC_VOICE_ID_EN_A", "21m00Tcm4TlvDq8ikWAM"),
                "edge_rate": "+0%", "edge_voice": "en-US-AriaNeural",
                "fish_reference_env": "FISH_HEALTH_USA_FEMALE_1_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_FEMALE_1_SPEAKER", "qwen_speaker": "Aria",
            },
        ],
        "health_japan": [
            {"name": "Keita", "delivery": "calm, measured documentary narration", "edge_rate": "-8%", "gender": "male", "edge_voice": "ja-JP-KeitaNeural", "fish_reference_env": "FISH_HEALTH_JP_MALE_1_REFERENCE_ID", "qwen_speaker_env": "QWEN_HEALTH_JP_MALE_1_SPEAKER", "qwen_speaker": "Keita"},
            {"name": "Daichi", "delivery": "calm, measured documentary narration", "edge_rate": "-8%", "gender": "male", "edge_voice": "ja-JP-DaichiNeural", "fish_reference_env": "FISH_HEALTH_JP_MALE_2_REFERENCE_ID", "qwen_speaker_env": "QWEN_HEALTH_JP_MALE_2_SPEAKER", "qwen_speaker": "Daichi"},
            {"name": "Nanami", "delivery": "professional news anchor delivery, crisp and steady", "edge_rate": "+0%", "gender": "female", "edge_voice": "ja-JP-NanamiNeural", "fish_reference_env": "FISH_HEALTH_JP_FEMALE_1_REFERENCE_ID", "qwen_speaker_env": "QWEN_HEALTH_JP_FEMALE_1_SPEAKER", "qwen_speaker": "Nanami"},
            {"name": "Aoi", "delivery": "professional news anchor delivery, crisp and steady", "edge_rate": "+0%", "gender": "female", "edge_voice": "ja-JP-AoiNeural", "fish_reference_env": "FISH_HEALTH_JP_FEMALE_2_REFERENCE_ID", "qwen_speaker_env": "QWEN_HEALTH_JP_FEMALE_2_SPEAKER", "qwen_speaker": "Aoi"},
        ],
    }
    pool = pools[channel]
    profile = random.choice(pool)
    return {**profile, "id": profile.get("elevenlabs_voice_id") or profile["edge_voice"], "language": "ja-JP" if channel == "health_japan" else "en-US"}


def fetch_media_queries(channel: str, query: str) -> list[str]:
    """Build local, varied stock-search queries for each health audience."""
    base = query.strip()
    if channel == "health_japan":
        prefixes = ["Japanese older adult Japan", "Japanese senior couple", "older Japanese woman", "older Japanese man"]
    elif channel == "health_usa":
        prefixes = ["Asian American senior", "diverse American older adults", "Asian American older woman", "Asian American older man"]
    else:
        return [base]
    return [f"{prefix} {base}" for prefix in prefixes]




def split_chunks(text: str, lang: str) -> list[str]:
    limit = 34 if lang == "en" else 17  # per line; two lines per cue
    sents = [s.strip() for s in re.split(r"(?<=[.!?。！？])\s*", text) if s.strip()]
    chunks = []
    for s in sents:
        if lang == "en":
            words, cur = s.split(), ""
            for w in words:
                if len((cur + " " + w).strip()) > limit * 2 and cur:
                    chunks.append(cur)
                    cur = w
                else:
                    cur = (cur + " " + w).strip()
            if cur:
                chunks.append(cur)
        else:
            parts = re.split(r"(?<=[、，,])", s)
            cur = ""
            for p in parts:
                if len(cur + p) > limit * 2 and cur:
                    chunks.append(cur)
                    cur = p
                else:
                    cur += p
            while len(cur) > limit * 2:
                chunks.append(cur[:limit * 2])
                cur = cur[limit * 2:]
            if cur:
                chunks.append(cur)
    return chunks


def wrap2(text: str, lang: str) -> str:
    limit = 34 if lang == "en" else 17
    if len(text) <= limit:
        return text
    if lang == "en":
        words, a = text.split(), ""
        for i, w in enumerate(words):
            if len((a + " " + w).strip()) > len(text) / 2 + 3 and a:
                return a + "\n" + " ".join(words[i:])
            a = (a + " " + w).strip()
        return text
    mid = len(text) // 2
    return text[:mid] + "\n" + text[mid:]


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def make_srt(scene_texts: list[str], durations: list[float], lang: str, *, start_at_scene: bool = False) -> str:
    out, n, t0 = [], 1, 0.0
    for text, dur in zip(scene_texts, durations):
        chunks = split_chunks(text, lang)
        if not chunks:
            t0 += dur
            continue
        weights = [max(1, len(re.sub(r"\s", "", c))) for c in chunks]
        total = sum(weights)
        cur = t0 + (0 if lang == "ja" or start_at_scene else 0.15)
        usable = dur if (lang == "ja" or start_at_scene) else max(0.5, dur - 0.5)
        for c, w in zip(chunks, weights):
            span = usable * w / total
            out.append(f"{n}\n{srt_time(cur)} --> {srt_time(cur + span)}\n{wrap2(c, lang)}\n")
            n += 1
            cur += span
        t0 += dur
    return "\n".join(out)


def build_video(channel: str, data: dict, outdir: Path) -> dict:
    cfg = CHANNELS[channel]
    lang = cfg["lang"]
    tmp = outdir / "work"
    tmp.mkdir(parents=True, exist_ok=True)
    scenes = list(data["scenes"])
    if cfg["kind"] == "health":
        scenes.append({"narration": DISCLAIMER[lang], "visual": "doctor consultation senior"})
    voice_profile = choose_health_narrator(channel) if channel in ("health_usa", "health_japan") else None
    selected_voice_id = voice_profile["id"] if voice_profile else ""
    if voice_profile:
        print(f"VOICE_ROTATION channel={channel} language={voice_profile['language']} gender={voice_profile['gender']} name={voice_profile['name']}", flush=True)
    used: set = set()
    clips, durs, texts, credits = [], [], [], []
    for i, sc in enumerate(scenes):
        audio = tmp / f"a_{i:02d}.mp3"
        tts_voice = voice_profile["edge_voice"] if voice_profile else cfg["voice"]
        asyncio.run(_tts(sc["narration"], tts_voice, audio, selected_voice_id, require_fish=(lang == "ja"), narrator_profile=voice_profile))
        # Exact audio duration: zero padding bloat (+0.45s eliminated)
        dur = duration(audio)
        want_vid = (cfg["kind"] == "health") or (i % 2 == 0)
        media = fetch_media(sc["visual"], want_video=want_vid, used=used, tmp=tmp, idx=i, kind=cfg["kind"], channel=channel)
        if media is None:
            media = fetch_emergency_health_media(channel, used, tmp, idx)
        if media is None:
            raise RuntimeError(f"Zero tolerance for missing B-roll: scene {i} '{sc['visual']}' failed to retrieve authentic stock media.")
        credits.append({"scene": i, "id": media["id"], "type": media["type"], "credit": media["credit"], "query": media.get("query", sc["visual"])})
        clip = tmp / f"clip_{i:02d}.mp4"
        common = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", str(FPS),
                  "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-shortest"]
        if media["type"] == "video":
            vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
            run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(media["path"]), "-i", str(audio), "-t", f"{dur:.2f}",
                 "-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-af", "asetpts=PTS-STARTPTS,apad", *common, str(clip)])
        else:
            frames = int(dur * FPS) + 2
            vf = (f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
                  f"zoompan=z='min(zoom+0.0007,1.18)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},setsar=1")
            run(["ffmpeg", "-y", "-i", str(media["path"]), "-i", str(audio), "-t", f"{dur:.2f}", "-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-af", "asetpts=PTS-STARTPTS,apad", *common, str(clip)])
        clips.append(clip)
        durs.append(duration(clip))
        texts.append(sc["narration"])
        print(f"scene {i + 1}/{len(scenes)} ok ({durs[-1]:.1f}s, {media['type']})", flush=True)
    listing = tmp / "concat.txt"
    listing.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    joined = tmp / "joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(joined)])
    srt = outdir / "subtitles.srt"
    srt.write_text(make_srt(texts, durs, lang, start_at_scene=cfg["kind"] == "health"), encoding="utf-8")
    final = outdir / "video.mp4"
    size = 18 if lang == "en" else 16
    style = (f"FontName=Noto Sans CJK JP,FontSize={size},Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
             f"BackColour=&H80000000,BorderStyle=1,Outline=1.6,Shadow=0.6,MarginV=22,Alignment=2")
    (tmp / "subs.srt").write_text(srt.read_text(encoding="utf-8"), encoding="utf-8")
    burn = subprocess.run(
        ["ffmpeg", "-y", "-i", "joined.mp4", "-vf", f"subtitles=subs.srt:force_style='{style}'", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "22", "-c:a", "copy", "-movflags", "+faststart", str(final.resolve())], cwd=tmp, capture_output=True, text=True)
    if burn.returncode != 0:
        raise RuntimeError(f"subtitle burn failed: {burn.stderr[-600:]}")
    total = duration(final)
    return {"video_path": str(final), "duration_s": round(total, 1), "credits": credits, "srt": str(srt), "first_media": credits[0], "voice": voice_profile}


def make_thumbnail(title: str, outdir: Path, lang: str):
    from PIL import Image, ImageDraw, ImageFont
    work = outdir / "work"
    src = next(iter(sorted(work.glob("media_00.jpg"))), None)
    if src:
        img = Image.open(src).convert("RGB").resize((W, H))
    else:
        run(["ffmpeg", "-y", "-ss", "2", "-i", str(outdir / "video.mp4"), "-frames:v", "1", str(work / "frame.jpg")])
        img = Image.open(work / "frame.jpg").convert("RGB").resize((W, H))
    shade = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.blend(img, shade, 0.38)
    d = ImageDraw.Draw(img)
    fp = font_path()
    f = ImageFont.truetype(fp, 78 if lang == "en" else 70) if fp else ImageFont.load_default()
    lines = wrap2(title, lang).split("\n") if len(title) > (30 if lang == "en" else 15) else [title]
    if lang == "en" and len(lines) == 1 and len(title) > 24:
        words = title.split()
        lines = [" ".join(words[:len(words) // 2]), " ".join(words[len(words) // 2:])]
    y = H // 2 - 50 * len(lines)
    for line in lines:
        d.text((W // 2, y), line, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
        y += 100
    path = outdir / "thumbnail.jpg"
    img.save(path, quality=90)
    return path


# ----------------------------------------------------------------- YouTube
def youtube_service(channel: str):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    cfg = CHANNELS[channel]
    token = os.environ.get(cfg["token_env"], "")
    if not token:
        raise RuntimeError(f"Missing secret {cfg['token_env']}")
    creds = Credentials(token=None, refresh_token=token, token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YOUTUBE_OAUTH_CLIENT_ID"], client_secret=os.environ["YOUTUBE_OAUTH_CLIENT_SECRET"], scopes=None)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def preflight(channel: str):
    svc = youtube_service(channel)
    items = svc.channels().list(part="id,contentDetails", mine=True).execute().get("items", [])
    if len(items) != 1 or items[0]["id"] != CHANNELS[channel]["channel_id"]:
        got = [i["id"] for i in items]
        raise RuntimeError(f"Exact-channel check failed for {channel}: expected {CHANNELS[channel]['channel_id']}, got {got}")
    return svc, items[0]["contentDetails"]["relatedPlaylists"]["uploads"]


def already_published_today(svc, uploads_playlist: str, today: dt.date) -> str | None:
    rows = svc.playlistItems().list(part="contentDetails,snippet", playlistId=uploads_playlist, maxResults=15).execute().get("items", [])
    for r in rows:
        stamp = r["contentDetails"].get("videoPublishedAt") or r["snippet"].get("publishedAt", "")
        if not stamp:
            continue
        when = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(KST).date()
        if when == today:
            return r["contentDetails"]["videoId"]
    return None


def description_for(channel: str, data: dict, topic: dict) -> str:
    cfg = CHANNELS[channel]
    lang = cfg["lang"]
    parts = [data.get("hook", "")]
    if cfg["kind"] == "health":
        parts += ["", DISCLAIMER[lang]]
    else:
        links = shopping_links(topic)
        if links:
            parts += ["", "Links (check current rates and availability):"] + [f"- {l}: {u}" for l, u in links]
            if any(os.getenv(k) for k in ("BOOKING_AID", "AGODA_CID", "KLOOK_AID")):
                parts += ["", "Some links are affiliate links. If you book through them we may earn a commission at no extra cost to you."]
        parts += ["", "Prices, ratings and availability change often; always confirm on the booking site."]
    parts += ["", AI_NOTE[lang], "", cfg["tag"]]
    return "\n".join(parts)[:4900]


def upload(channel: str, svc, outdir: Path, data: dict, topic: dict, privacy: str) -> dict:
    from googleapiclient.http import MediaFileUpload
    from publish_survival_adjective_shorts import wait_for_verified_video
    cfg = CHANNELS[channel]
    body = {
        "snippet": {"title": data["title"][:100], "description": description_for(channel, data, topic),
                    "tags": [t[:30] for t in data.get("tags", [])][:12], "categoryId": cfg["category"],
                    "defaultLanguage": cfg["lang"], "defaultAudioLanguage": cfg["lang"]},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    req = svc.videos().insert(part="snippet,status", body=body,
                              media_body=MediaFileUpload(str(outdir / "video.mp4"), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    video = wait_for_verified_video(svc, vid, cfg["channel_id"], privacy)  # fails closed on wrong channel/privacy
    thumb_ok = True
    try:
        svc.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(outdir / "thumbnail.jpg"), mimetype="image/jpeg")).execute()
    except Exception as exc:  # custom thumbnails need a phone-verified channel; never fail the upload for it
        thumb_ok = False
        print(f"thumbnail not set: {type(exc).__name__}", flush=True)
    receipt = {"video_id": vid, "url": f"https://www.youtube.com/watch?v={vid}", "channel_id": cfg["channel_id"],
               "privacy_status": video["status"]["privacyStatus"], "thumbnail_set": thumb_ok,
               "published_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    (outdir / "publication_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return receipt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True, choices=sorted(CHANNELS))
    ap.add_argument("--date", default=dt.datetime.now(KST).date().isoformat())
    ap.add_argument("--topic", default="")
    ap.add_argument("--privacy", choices=("public", "private", "unlisted"), default="private")
    ap.add_argument("--upload", action="store_true", help="upload after exact-channel verification (otherwise build only)")
    ap.add_argument("--preflight-only", action="store_true", help="only verify the exact authenticated channel, then exit")
    ap.add_argument("--force", action="store_true", help="ignore the one-video-per-KST-day guard")
    ap.add_argument("--output-root", default=str(ROOT / "artifacts" / "long-video"))
    a = ap.parse_args()
    date = dt.date.fromisoformat(a.date)
    os.environ.setdefault("EPISODE_DATE", a.date)
    outdir = Path(a.output_root) / a.channel / a.date
    outdir.mkdir(parents=True, exist_ok=True)
    if a.preflight_only:
        preflight(a.channel)
        print(f"PREFLIGHT_OK {a.channel}: authenticated channel equals locked {CHANNELS[a.channel]['channel_id']}")
        return 0
    svc = None
    if a.upload:
        svc, uploads = preflight(a.channel)  # exact channel + write access before spending any time rendering
        if not a.force:
            existing = already_published_today(svc, uploads, date)
            if existing:
                print(f"SKIP: {a.channel} already has video {existing} for KST {a.date}")
                return 0
    topic = load_topic(a.channel, date, a.topic)
    print(f"channel={a.channel} topic={topic.get('key')}", flush=True)
    data = write_script(a.channel, topic)
    built = build_video(a.channel, data, outdir)
    if not 150 <= built["duration_s"] <= 330:
        raise RuntimeError(f"Duration {built['duration_s']}s outside the 3-5 minute window (tolerance 150-330s)")
    make_thumbnail(data["title"], outdir, CHANNELS[a.channel]["lang"])
    manifest = {"channel": a.channel, "date": a.date, "topic": topic, "title": data["title"], "hook": data.get("hook"),
                "voice": built.get("voice"), "tags": data.get("tags"), "scenes": data["scenes"], "description": description_for(a.channel, data, topic), **built}
    (outdir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"BUILT {built['duration_s']}s -> {built['video_path']}", flush=True)
    if a.upload:
        receipt = upload(a.channel, svc, outdir, data, topic, a.privacy)
        print("PUBLISHED", json.dumps(receipt), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
