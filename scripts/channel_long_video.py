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
import math
import os
import random
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
KST = dt.timezone(dt.timedelta(hours=9))
W, H, FPS = 1280, 720, 25
INTER_SCENE_PAUSE = 0.20
UA = {"User-Agent": "Korea365-ChannelVideo/1.0"}

CHANNELS = {
    "health_usa": {
        "channel_id": "UC91BpNSb4nUwD6jrpthK7FQ", "token_env": "HEALTH_CLINIC_YOUTUBE_REFRESH_TOKEN_EN",
        "client_id_env": "HEALTH_CLINIC_YOUTUBE_CLIENT_ID_EN", "client_secret_env": "HEALTH_CLINIC_YOUTUBE_CLIENT_SECRET_EN",
        "lang": "en", "voice": "en-US-AriaNeural", "category": "26", "kind": "health", "offset": 0,
        "name": "Health Clinic USA", "tag": "#HealthClinicUSA #SeniorHealth #HealthyAging",
    },
    "health_japan": {
        "channel_id": "UCC_PcHMv-Uxpr00Pjw_J2Wg", "token_env": "HEALTH_CLINIC_YOUTUBE_REFRESH_TOKEN_JP",
        "client_id_env": "HEALTH_CLINIC_YOUTUBE_CLIENT_ID_JP", "client_secret_env": "HEALTH_CLINIC_YOUTUBE_CLIENT_SECRET_JP",
        "lang": "ja", "voice": "ja-JP-NanamiNeural", "category": "26", "kind": "health", "offset": 17,
        "name": "Health_Clinic_Japan", "tag": "#シニア健康 #健康習慣 #サプリメント",
    },
    "shopping": {
        "channel_id": "UCAizx0tPkRSol8sIhanN_QQ", "token_env": "YOUTUBE_OAUTH_REFRESH_TOKEN_SHOPPING_SEOUL_JISOO1",
        "client_id_env": "YOUTUBE_OAUTH_CLIENT_ID_SHOPPING_SEOUL_JISOO1",
        "client_secret_env": "YOUTUBE_OAUTH_CLIENT_SECRET_SHOPPING_SEOUL_JISOO1",
        "lang": "en", "voice": "en-US-JennyNeural", "category": "19", "kind": "shopping", "offset": 0,
        "name": "Seoul_Jisoo1", "tag": "#Korea #SeoulTravel #KoreaHotels",
    },
}

LENGTH = {"en": (520, 720, "words"), "ja": (650, 1500, "characters")}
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
    if channel == "health_usa":
        name = topic.get("en") or topic.get("key", "")
        focus = f" (focus: {topic['focus']})" if topic.get("focus") else ""
        return f"""You write narration and YouTube growth packaging for a 3-5 minute English video on Health Clinic USA for adults 60+ and caregivers in the United States.
Topic: {name}{focus}. Type: {topic['kind']}.
Audience: American seniors (60+) and their families. Warm, calm, authoritative, easy-to-follow spoken American English with short, natural sentences. Show varied American seniors, including Asian American people across episodes, without inferring identity from appearance.

Packaging & Retention Strategy:
- Title (<= 60 chars): Combine high-intent US senior search phrasing ("after 60", "warning signs", "medication interaction", "doctor visit") with a genuine curiosity gap or practical stakes. Honest, specific, no year, no banned cure/miracle claims.
- thumb_text: 2-4 punchy UPPERCASE words for the 16:9 thumbnail (e.g., "HIDDEN RISK 60+", "AVOID THIS MIX", "5 SIGNS TO KNOW"), separate from the full title.
- Scene 1 (Hook, first ~15s): Open with a pattern-interrupt question or relatable daily-life US senior scenario (e.g., morning coffee, pharmacy aisle, doctor checkup), expose a common misconception, and set an open loop ("Stay with us to the end for a simple 3-step pharmacy and Medicare doctor-visit checklist").
- Content scenes (6-9 scenes): Cover what {name} is, what it is commonly used for, what general evidence actually shows (honest where mixed/limited), medication interactions (blood thinners, blood pressure, kidney/liver conditions), food sources, and a practical US pharmacy/Medicare wellness visit checklist. Include natural retention micro-bridges between points ("Now here is the part many people overlook..."). Use cautious wording like "may help support" or "is often discussed for".
- Closing scene (1 scene): Warm recap + clear viewer engagement CTA (ask a specific comment question inviting viewers 60+ to share their routine or pharmacist question, plus a friendly subscribe reminder).

FORBIDDEN: cure/treat/prevent-disease claims, miracle or guarantee language, dosage numbers (no mg/mcg/IU/grams), brand names, telling people to stop medicines, invented studies, statistics or percentages, personal anecdotes.
Total narration length: {lo}-{hi} {unit} across 9-12 scenes total (2-5 spoken sentences per scene, no headings, no bullet marks, no emojis, no stage directions).
For every scene's "visual" field, provide a concrete 3-6 word stock-video scene phrase reflecting US older adults, everyday American kitchens/pharmacies/parks, or healthy foods. Avoid repeating the exact same phrase across scenes.
{retry_note}
Return ONLY JSON: {{"title":"<=60 chars high-CTR honest title","thumb_text":"2-4 UPPERCASE WORDS","hook":"compelling 1-2 sentence above-the-fold summary for description","seo_summary":"2-3 natural US senior health SEO sentences (mention healthy aging, doctor/pharmacist check, Medicare wellness or supplement safety where natural)","tags":["12-16 long-tail high-CPC US senior health tags"],"scenes":[{{"narration":"...","visual":"..."}}]}}"""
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


def validate_script(data: dict, channel: str, attempt: int = 1) -> list[str]:
    cfg, problems = CHANNELS[channel], []
    lang = cfg["lang"]
    scenes = data.get("scenes") or []
    if not 6 <= len(scenes) <= 16:
        problems.append(f"scene count {len(scenes)}")
    total = sum(count_len(s.get("narration", ""), lang) for s in scenes)
    lo, hi, unit = LENGTH[lang]
    floor_mult = 0.55 if attempt >= 3 else 0.8
    ceil_mult = 1.35 if attempt >= 3 else 1.2
    if not lo * floor_mult <= total <= hi * ceil_mult:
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
        last = validate_script(data, channel, attempt=attempt + 1)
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


def _download_stock_candidate(m: dict, path: Path) -> bool:
    try:
        with requests.get(m["url"], headers=UA, timeout=90, stream=True) as resp:
            if resp.status_code != 200:
                return False
            with path.open("wb") as fh:
                for chunk in resp.iter_content(1 << 16):
                    fh.write(chunk)
        if path.exists() and path.stat().st_size >= 20_000:
            return True
    except requests.RequestException as exc:
        print(f"media download error: {type(exc).__name__}", flush=True)
    path.unlink(missing_ok=True)
    return False


def _fetch_emergency_pool(queries: list[str], used: set, tmp: Path, idx: int):
    pk, xk = os.getenv("PEXELS_API_KEY", ""), os.getenv("PIXABAY_KEY", "") or os.getenv("PIXABAY_API_KEY", "")
    shift = idx % len(queries)
    rotated = queries[shift:] + queries[:shift]
    for q in rotated:
        candidates = []
        for fn, key in ((pexels_video, pk), (pixabay_video, xk), (pexels_photo, pk), (pixabay_photo, xk)):
            if not key:
                continue
            try:
                m = fn(q, used, key)
            except requests.RequestException as exc:
                print(f"emergency source error {fn.__name__}: {type(exc).__name__}", flush=True)
                continue
            if m:
                candidates.append(m)
        for m in candidates:
            ext = "mp4" if m["type"] == "video" else "jpg"
            path = tmp / f"media_{idx:02d}.{ext}"
            if _download_stock_candidate(m, path):
                used.add(m["id"])
                return {**m, "path": path, "query": q, "is_emergency": True}
    return None


def fetch_emergency_health_media(channel: str, used: set, tmp: Path, idx: int):
    """Guarantees authentic, cinematic B-roll stock footage for health channels without static cards."""
    if CHANNELS.get(channel, {}).get("kind", "health") != "health":
        return None
    queries = [
        "senior doctor consultation healthcare",
        "older adults healthy lifestyle walking park",
        "fresh healthy vegetables nutrition salad",
        "senior wellness exercise physical health",
        "medical stethoscope doctor desk hospital",
        "senior couple smiling outdoors sunlight",
        "older person drinking water hydration",
    ]
    return _fetch_emergency_pool(queries, used, tmp, idx)


def fetch_emergency_shopping_media(used: set, tmp: Path, idx: int):
    """Safe travel/lifestyle B-roll fallback for shopping/travel channels (never medical footage)."""
    queries = [
        "Seoul Korea city skyline street",
        "Korea boutique hotel lobby travel",
        "Korean cafe street food travel",
        "traveler luggage hotel check in",
    ]
    return _fetch_emergency_pool(queries, used, tmp, idx)


def fetch_media(query: str, want_video: bool, used: set, tmp: Path, idx: int, kind: str = "", channel: str = ""):
    original_query = query.strip()
    if kind == "shopping" and not re.search(r"(?i)korea|seoul|busan|jeju|hanok|myeongdong|hongdae|gangnam", query):
        query = "Korea " + query
    localized_queries = fetch_media_queries(channel, original_query)
    if channel in ("health_japan", "health_usa") and localized_queries:
        shift = idx % len(localized_queries)
        localized_queries = localized_queries[shift:] + localized_queries[:shift]
    pk, xk = os.getenv("PEXELS_API_KEY", ""), os.getenv("PIXABAY_KEY", "") or os.getenv("PIXABAY_API_KEY", "")
    words = original_query.split() if channel == "health_usa" else query.split()
    context = HEALTH_IMAGE_CONTEXT.get(channel)
    if channel == "health_usa":
        video_queries = list(dict.fromkeys(
            q for q in (
                localized_queries
                + [original_query, " ".join(words[:2]) if len(words) >= 2 else "", f"senior {original_query}"]
            ) if q
        ))
        photo_queries = list(dict.fromkeys(q for q in (localized_queries + [original_query]) if q))
    else:
        base_queries = localized_queries if context is not None else localized_queries + [query]
        if context is None and len(words) > 2:
            base_queries.append(" ".join(words[:2]))
        video_queries = list(dict.fromkeys(q for q in base_queries if q))
        photo_queries = video_queries
    steps = []
    # Video-first priority: if video is requested, try Pexels Video and Pixabay Video before photos
    if want_video:
        for q in video_queries:
            if pk:
                steps.append((pexels_video, q, pk, None))
            if xk:
                steps.append((pixabay_video, q, xk, None))
    # Secondary photo fallbacks
    for q in photo_queries:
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
        if not _download_stock_candidate(m, path):
            continue
        used.add(m["id"])
        return {**m, "path": path, "query": q, "is_emergency": False}
    return None


def font_path(bold: bool = True, lang: str = "") -> str | None:
    if lang == "ja":
        pats = [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/**/NotoSansCJK*-Bold*.ttc",
            "C:/Windows/Fonts/msgothic.ttc",
            "C:/Windows/Fonts/YuGothB.ttc",
            "/usr/share/fonts/**/DejaVuSans-Bold.ttf",
        ]
    else:
        pats = [
            "/usr/share/fonts/**/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/**/DejaVuSans.ttf",
            "/usr/share/fonts/**/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/**/LiberationSans-Regular.ttf",
            "/usr/share/fonts/**/NotoSans-Bold.ttf" if bold else "/usr/share/fonts/**/NotoSans-Regular.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/**/NotoSansCJK*-Bold*.ttc",
        ]
    for p in pats:
        if "*" in p:
            hits = glob.glob(p, recursive=True)
            if hits:
                return hits[0]
        elif Path(p).exists():
            return p
    return None


def run(cmd: list[str]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {r.stderr[-600:]}")
    return r.stdout


def duration(path: Path) -> float:
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).strip())


def stream_duration(path: Path, stream: str = "a:0") -> float:
    raw = run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", "stream=duration", "-of", "csv=p=0", str(path)]).strip()
    if raw and raw != "N/A":
        return float(raw.splitlines()[0].strip())
    return duration(path)


def _trim_silence(path: Path) -> float:
    """Trim leading and trailing silence while preserving mid-sentence pauses; returns leading seconds trimmed."""
    raw_dur = stream_duration(path, "a:0")
    lead_path = path.with_name(path.stem + ".lead.mp3")
    tail_path = path.with_name(path.stem + ".trimmed.mp3")
    r1 = subprocess.run(
        ["ffmpeg", "-y", "-i", str(path),
         "-af", "silenceremove=start_periods=1:start_duration=0.01:start_threshold=-55dB",
         "-codec:a", "libmp3lame", "-q:a", "2", str(lead_path)],
        capture_output=True, text=True,
    )
    if r1.returncode != 0 or not lead_path.exists() or lead_path.stat().st_size <= 2000:
        lead_path.unlink(missing_ok=True)
        raise RuntimeError("Could not verify/trim leading silence from narration audio")
    lead_dur = stream_duration(lead_path, "a:0")
    lead_removed = max(0.0, raw_dur - lead_dur)

    r2 = subprocess.run(
        ["ffmpeg", "-y", "-i", str(lead_path),
         "-af", "areverse,silenceremove=start_periods=1:start_duration=0.05:start_threshold=-50dB,areverse",
         "-codec:a", "libmp3lame", "-q:a", "2", str(tail_path)],
        capture_output=True, text=True,
    )
    lead_path.unlink(missing_ok=True)
    if r2.returncode != 0 or not tail_path.exists() or tail_path.stat().st_size <= 2000:
        tail_path.unlink(missing_ok=True)
        raise RuntimeError("Could not verify/trim trailing silence from narration audio")
    os.replace(tail_path, path)
    return lead_removed


def _run_qwen_command(text: str, out: Path, lang: str) -> bool:
    command = os.getenv("QWEN3_TTS_COMMAND", "").strip()
    if not command:
        return False
    source = out.with_suffix(out.suffix + ".qwen-input.txt")
    source.write_text(text, encoding="utf-8")
    try:
        args = [
            part.replace("{text_file}", str(source))
                .replace("{output_file}", str(out))
                .replace("{language}", lang)
            for part in shlex.split(command)
        ]
        if not args:
            return False
        subprocess.run(args, check=True, timeout=180, capture_output=True)
        return out.exists() and out.stat().st_size > 2000
    finally:
        source.unlink(missing_ok=True)


async def _tts(text: str, voice: str, out: Path, *, require_fish: bool = False, narrator_profile: dict | None = None) -> tuple[str, list[dict] | None]:
    """3-Tier Free-Only TTS Engine in strict order:
    1. Fish Audio (s2.1-pro-free)
    2. Qwen3-TTS (HTTP Endpoint or local CLI)
    3. Edge TTS (calibrated rate/prosody + WordBoundary timing capture)
    """
    lang = "ja" if require_fish else "en"
    errors = []

    # 1. Fish Audio
    api_key = os.getenv("FISH_AUDIO_API_KEY", "").strip()
    if api_key:
        try:
            fish_payload = {"text": text, "format": "mp3"}
            fish_reference_id = (os.getenv(narrator_profile.get("fish_reference_env", ""), "").strip()
                                 if narrator_profile else "")
            if fish_reference_id:
                fish_payload["reference_id"] = fish_reference_id
            response = requests.post(
                "https://api.fish.audio/v1/tts",
                headers={"Authorization": f"Bearer {api_key}", "model": os.getenv("FISH_AUDIO_MODEL", "s2.1-pro-free"),
                         "Content-Type": "application/json", "Accept": "audio/mpeg"},
                json=fish_payload, timeout=150,
            )
            if response.ok and len(response.content) > 2000 and not response.content.lstrip().startswith(b"{"):
                out.write_bytes(response.content)
                _trim_silence(out)
                print(f"TTS_ENGINE=fish_audio model={os.getenv('FISH_AUDIO_MODEL', 's2.1-pro-free')} bytes={out.stat().st_size}", flush=True)
                return "fish_audio", None
            errors.append(f"fish_audio_http_{response.status_code}")
        except Exception as exc:
            errors.append(f"fish_audio_{type(exc).__name__}")
    else:
        errors.append("fish_audio_key_missing")

    # 2. Qwen3-TTS
    qwen_url = os.getenv("QWEN3_TTS_URL", "").strip()
    qwen_key = os.getenv("QWEN3_TTS_API_KEY", "").strip()
    qwen_cmd = os.getenv("QWEN3_TTS_COMMAND", "").strip()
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
                _trim_silence(out)
                print(f"TTS_ENGINE=qwen3_tts bytes={out.stat().st_size}", flush=True)
                return "qwen3_tts", None
            errors.append(f"qwen3_tts_http_{response.status_code}")
        except Exception as exc:
            errors.append(f"qwen3_tts_{type(exc).__name__}")
    if qwen_cmd:
        try:
            if _run_qwen_command(text, out, lang):
                _trim_silence(out)
                print(f"TTS_ENGINE=qwen3_tts mode=command bytes={out.stat().st_size}", flush=True)
                return "qwen3_tts", None
            errors.append("qwen3_tts_cmd_empty")
        except Exception as exc:
            errors.append(f"qwen3_tts_cmd_{type(exc).__name__}")
    elif not qwen_url:
        errors.append("qwen3_tts_not_configured")

    # 3. Edge TTS
    primary_voice = voice
    if not primary_voice or (lang == "ja" and not primary_voice.startswith("ja-")) or (lang == "en" and not primary_voice.startswith("en-")):
        primary_voice = "ja-JP-KeitaNeural" if lang == "ja" else "en-US-GuyNeural"
    fallback_voices = (
        ("ja-JP-NanamiNeural", "ja-JP-KeitaNeural")
        if lang == "ja"
        else ("en-US-AriaNeural", "en-US-GuyNeural", "en-US-JennyNeural", "en-US-AndrewNeural")
    )
    edge_candidates = list(dict.fromkeys([primary_voice, *fallback_voices]))
    try:
        import edge_tts
    except Exception as exc:
        errors.append(f"edge_tts_{type(exc).__name__}")
        edge_candidates = []
    edge_rate = (narrator_profile or {}).get("edge_rate", "-5%")
    edge_pitch = (narrator_profile or {}).get("edge_pitch", "+0Hz")
    for edge_voice in edge_candidates:
        out.unlink(missing_ok=True)
        word_timings: list[dict] = []
        try:
            try:
                comm = edge_tts.Communicate(text, edge_voice, rate=edge_rate, pitch=edge_pitch, boundary="WordBoundary")
            except TypeError:
                try:
                    comm = edge_tts.Communicate(text, edge_voice, rate=edge_rate, pitch=edge_pitch)
                except TypeError:
                    comm = edge_tts.Communicate(text, edge_voice, rate=edge_rate)
            if hasattr(comm, "stream"):
                with out.open("wb") as fh:
                    async for chunk in comm.stream():
                        ctype = chunk.get("type")
                        if ctype == "audio" and chunk.get("data"):
                            fh.write(chunk["data"])
                        elif ctype == "WordBoundary":
                            start_s = chunk.get("offset", 0) / 10_000_000.0
                            dur_s = chunk.get("duration", 0) / 10_000_000.0
                            word_timings.append({"text": chunk.get("text", ""), "start": start_s, "end": start_s + dur_s})
            else:
                await comm.save(str(out))
            if out.exists() and out.stat().st_size > 2000:
                lead_removed = _trim_silence(out)
                shifted_timings = []
                for wt in word_timings:
                    st = max(0.0, wt["start"] - lead_removed)
                    en = max(st + 0.02, wt["end"] - lead_removed)
                    if wt["end"] > lead_removed:
                        shifted_timings.append({"text": wt["text"], "start": st, "end": en})
                print(f"TTS_ENGINE=edge_tts voice={edge_voice} rate={edge_rate} bytes={out.stat().st_size}", flush=True)
                return "edge_tts", (shifted_timings or None)
            out.unlink(missing_ok=True)
            errors.append(f"edge_tts_empty_audio({edge_voice})")
        except Exception as exc:
            out.unlink(missing_ok=True)
            errors.append(f"edge_tts_{type(exc).__name__}({edge_voice})")
    raise RuntimeError("TTS providers exhausted in required order Fish Audio -> Qwen3-TTS -> Edge TTS: " + ", ".join(errors))


def choose_health_narrator(channel: str) -> dict:
    """Choose one of six (3 male + 3 female) news/documentary narrator profiles with random rotation."""
    pools = {
        "health_usa": [
            # Male 3
            {
                "name": "Christopher", "delivery": "authoritative, deep-toned news anchor and investigative documentary narrator",
                "gender": "male", "edge_rate": "-4%", "edge_pitch": "+0Hz", "edge_voice": "en-US-ChristopherNeural",
                "fish_reference_env": "FISH_HEALTH_USA_MALE_1_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_MALE_1_SPEAKER", "qwen_speaker": "Christopher",
            },
            {
                "name": "Guy", "delivery": "warm, calm, measured documentary storyteller",
                "gender": "male", "edge_rate": "-6%", "edge_pitch": "-2Hz", "edge_voice": "en-US-GuyNeural",
                "fish_reference_env": "FISH_HEALTH_USA_MALE_2_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_MALE_2_SPEAKER", "qwen_speaker": "Guy",
            },
            {
                "name": "Eric", "delivery": "deep, rational, steady clinical documentary narrator",
                "gender": "male", "edge_rate": "-5%", "edge_pitch": "+0Hz", "edge_voice": "en-US-EricNeural",
                "fish_reference_env": "FISH_HEALTH_USA_MALE_3_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_MALE_3_SPEAKER", "qwen_speaker": "Eric",
            },
            # Female 3
            {
                "name": "Jenny", "delivery": "professional, crisp, prime-time news anchor delivery",
                "gender": "female", "edge_rate": "+0%", "edge_pitch": "+0Hz", "edge_voice": "en-US-JennyNeural",
                "fish_reference_env": "FISH_HEALTH_USA_FEMALE_1_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_FEMALE_1_SPEAKER", "qwen_speaker": "Jenny",
            },
            {
                "name": "Aria", "delivery": "empathetic, trusted, measured documentary health guide",
                "gender": "female", "edge_rate": "-2%", "edge_pitch": "-1Hz", "edge_voice": "en-US-AriaNeural",
                "fish_reference_env": "FISH_HEALTH_USA_FEMALE_2_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_FEMALE_2_SPEAKER", "qwen_speaker": "Aria",
            },
            {
                "name": "Michelle", "delivery": "serious, intelligent, deep-toned documentary narrator",
                "gender": "female", "edge_rate": "-3%", "edge_pitch": "-2Hz", "edge_voice": "en-US-MichelleNeural",
                "fish_reference_env": "FISH_HEALTH_USA_FEMALE_3_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_USA_FEMALE_3_SPEAKER", "qwen_speaker": "Michelle",
            },
        ],
        "health_japan": [
            # Male 3
            {
                "name": "Keita", "delivery": "calm, measured documentary narration, authoritative mid-low tone",
                "gender": "male", "edge_rate": "-6%", "edge_pitch": "-3Hz", "edge_voice": "ja-JP-KeitaNeural",
                "fish_reference_env": "FISH_HEALTH_JP_MALE_1_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_JP_MALE_1_SPEAKER", "qwen_speaker": "Keita",
            },
            {
                "name": "Naoki", "delivery": "deep, trustworthy, clinical documentary anchor",
                "gender": "male", "edge_rate": "-8%", "edge_pitch": "-5Hz", "edge_voice": "ja-JP-KeitaNeural",
                "fish_reference_env": "FISH_HEALTH_JP_MALE_2_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_JP_MALE_2_SPEAKER", "qwen_speaker": "Naoki",
            },
            {
                "name": "Daichi", "delivery": "precise, authoritative public broadcast news anchor tone",
                "gender": "male", "edge_rate": "-3%", "edge_pitch": "-1Hz", "edge_voice": "ja-JP-KeitaNeural",
                "fish_reference_env": "FISH_HEALTH_JP_MALE_3_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_JP_MALE_3_SPEAKER", "qwen_speaker": "Daichi",
            },
            # Female 3
            {
                "name": "Nanami", "delivery": "dignified, crisp, prime-time news anchor delivery",
                "gender": "female", "edge_rate": "+0%", "edge_pitch": "+0Hz", "edge_voice": "ja-JP-NanamiNeural",
                "fish_reference_env": "FISH_HEALTH_JP_FEMALE_1_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_JP_FEMALE_1_SPEAKER", "qwen_speaker": "Nanami",
            },
            {
                "name": "Shiori", "delivery": "calm, intelligent, measured medical documentary narration",
                "gender": "female", "edge_rate": "-3%", "edge_pitch": "-2Hz", "edge_voice": "ja-JP-NanamiNeural",
                "fish_reference_env": "FISH_HEALTH_JP_FEMALE_2_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_JP_FEMALE_2_SPEAKER", "qwen_speaker": "Shiori",
            },
            {
                "name": "Aoi", "delivery": "composed, warm senior health investigative reporter tone",
                "gender": "female", "edge_rate": "-5%", "edge_pitch": "-3Hz", "edge_voice": "ja-JP-NanamiNeural",
                "fish_reference_env": "FISH_HEALTH_JP_FEMALE_3_REFERENCE_ID",
                "qwen_speaker_env": "QWEN_HEALTH_JP_FEMALE_3_SPEAKER", "qwen_speaker": "Aoi",
            },
        ],
    }
    pool = pools[channel]
    profile = random.choice(pool)
    return {**profile, "id": profile["edge_voice"], "language": "ja-JP" if channel == "health_japan" else "en-US"}


def fetch_media_queries(channel: str, query: str) -> list[str]:
    """Build local, varied stock-search queries for each health audience."""
    base = query.strip()
    if channel == "health_japan":
        prefixes = [
            "Japanese senior citizen Japan",
            "Japanese elderly healthy lifestyle Tokyo",
            "Japanese doctor clinic consultation Japan",
            "Asian senior couple Tokyo Japan",
            "older Japanese woman health Japan",
            "older Japanese man walking Japan",
        ]
    elif channel == "health_usa":
        prefixes = [
            "Asian American senior",
            "diverse American older adults",
            "senior doctor consultation clinic",
            "Asian American older woman healthy",
            "Asian American older man walking park",
        ]
    else:
        return [base]
    return [f"{prefix} {base}" for prefix in prefixes]




_EN_ABBREV_ALWAYS_RE = re.compile(r"(?i)(?:^|\s)(?:dr|mr|mrs|ms|prof|sr|jr|st|vs|e\.g|i\.e)\.$")
_EN_ABBREV_FOLLOW_RE = re.compile(r"(?i)(?:^|\s)(?:etc|a\.m|p\.m|u\.s|u\.k|no|fig|oz|lb|lbs)\.$")
_EN_INITIAL_RE = re.compile(r"(?:^|\s)[A-Z]\.$")


def _split_sentences(text: str, lang: str) -> list[str]:
    if lang != "en":
        return [s.strip() for s in re.split(r"(?<=[.!?。！？])\s*", text) if s.strip()]
    raw_parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    if len(raw_parts) <= 1:
        return raw_parts
    merged: list[str] = []
    i = 0
    while i < len(raw_parts):
        cur = raw_parts[i]
        while i + 1 < len(raw_parts):
            nxt = raw_parts[i + 1]
            if _EN_ABBREV_ALWAYS_RE.search(cur) or _EN_INITIAL_RE.search(cur):
                cur = f"{cur} {nxt}"
                i += 1
            elif _EN_ABBREV_FOLLOW_RE.search(cur) and nxt and (nxt[0].islower() or nxt[0].isdigit()):
                cur = f"{cur} {nxt}"
                i += 1
            else:
                break
        merged.append(cur)
        i += 1
    return merged


def split_chunks(text: str, lang: str) -> list[str]:
    limit = 34 if lang == "en" else 17  # per line; two lines per cue
    sents = _split_sentences(text, lang)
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


def _chunk_norm(s: str) -> str:
    return re.sub(r"[^\w]", "", s.lower())


def _spans_from_word_timings(chunks: list[str], word_timings: list[dict], usable: float) -> list[tuple[float, float]] | None:
    if not chunks or not word_timings or len(word_timings) < len(chunks):
        return None
    n_words = len(word_timings)
    wt_norms = [_chunk_norm(w.get("text", "")) for w in word_timings]
    chunk_norms = [_chunk_norm(c) for c in chunks]
    total_wt_chars = sum(max(1, len(t)) for t in wt_norms)
    total_chunk_chars = sum(max(1, len(t)) for t in chunk_norms)
    scale = total_wt_chars / max(1, total_chunk_chars)

    spans: list[tuple[float, float]] = []
    wi = 0
    for idx_c, c in enumerate(chunks):
        remaining_chunks = len(chunks) - 1 - idx_c
        max_wi = n_words - remaining_chunks
        if wi >= max_wi:
            return None
        start_wi = wi
        if idx_c == len(chunks) - 1:
            wi = n_words
        else:
            target = max(1, round(len(chunk_norms[idx_c]) * scale))
            acc = 0
            while wi < max_wi and (acc < target or wi == start_wi):
                acc += max(1, len(wt_norms[wi]))
                wi += 1
            c_words = re.findall(r"\w+", c.lower())
            nxt_words = re.findall(r"\w+", chunks[idx_c + 1].lower())
            last_c = c_words[-1] if c_words and len(c_words[-1]) >= 3 and c_words[-1].isalpha() else ""
            first_nxt = nxt_words[0] if nxt_words and len(nxt_words[0]) >= 3 and nxt_words[0].isalpha() else ""
            lo_k = max(start_wi + 1, wi - 3)
            hi_k = min(max_wi, wi + 4)
            for k in range(lo_k, hi_k + 1):
                if first_nxt and k < n_words and wt_norms[k] == first_nxt:
                    wi = k
                    break
                if last_c and k - 1 >= start_wi and wt_norms[k - 1] == last_c:
                    wi = k
                    break
        first_w = word_timings[start_wi]
        last_w = word_timings[wi - 1]
        c_start = max(0.0, min(usable - 0.1, float(first_w["start"])))
        c_end = max(c_start + 0.08, min(usable, float(last_w["end"]) + 0.05))
        if idx_c == 0 and c_start < 0.15:
            c_start = 0.0
        if spans and c_start < spans[-1][1]:
            c_start = spans[-1][1]
            if c_end <= c_start:
                c_end = min(usable, c_start + 0.12)
        if c_end > usable:
            c_end = usable
        if c_end <= c_start:
            return None
        spans.append((c_start, c_end))
    if len(spans) != len(chunks) or (len(chunks) > 1 and n_words >= 4 and wi < int(n_words * 0.75)):
        return None
    return spans


def _chunk_weight(chunk: str) -> int:
    s = chunk.strip()
    base = max(1, len(re.sub(r"\s", "", s)))
    end_bonus = 4 if s and s[-1] in ".!?。！？" else 0
    clause_bonus = 2 if any(p in s for p in (",", ";", ":", "、", "，")) else 0
    return base + end_bonus + clause_bonus


def make_srt(
    scene_texts: list[str],
    durations: list[float],
    lang: str,
    *,
    start_at_scene: bool = False,
    speech_durations: list[float] | None = None,
    word_timings_list: list[list[dict] | None] | None = None,
) -> str:
    out, n, t0 = [], 1, 0.0
    for idx, (text, dur) in enumerate(zip(scene_texts, durations)):
        sp_dur = min(dur, speech_durations[idx]) if speech_durations and idx < len(speech_durations) else dur
        chunks = split_chunks(text, lang)
        if not chunks:
            t0 += dur
            continue
        if lang == "ja" or start_at_scene:
            offset = 0.0
            usable = sp_dur
        elif sp_dur < 0.65:
            offset = min(0.15, max(0.0, sp_dur - 0.05))
            usable = max(0.05, sp_dur - offset)
        else:
            offset = 0.15
            usable = max(0.5, sp_dur - 0.5)
        cur = t0 + offset
        scene_end = t0 + dur
        wt = word_timings_list[idx] if word_timings_list and idx < len(word_timings_list) else None
        aligned = _spans_from_word_timings(chunks, wt, usable) if wt else None
        if aligned:
            for c, (cs, ce) in zip(chunks, aligned):
                c_s = min(scene_end, cur + cs)
                c_e = min(scene_end, cur + ce)
                if c_e > c_s:
                    out.append(f"{n}\n{srt_time(c_s)} --> {srt_time(c_e)}\n{wrap2(c, lang)}\n")
                    n += 1
        else:
            weights = [_chunk_weight(c) for c in chunks]
            total = sum(weights)
            for c, w in zip(chunks, weights):
                span = usable * w / total
                c_s = min(scene_end, cur)
                c_e = min(scene_end, cur + span)
                if c_e > c_s:
                    out.append(f"{n}\n{srt_time(c_s)} --> {srt_time(c_e)}\n{wrap2(c, lang)}\n")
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
    if voice_profile:
        print(f"VOICE_ROTATION channel={channel} language={voice_profile['language']} gender={voice_profile['gender']} name={voice_profile['name']}", flush=True)
    used: set = set()
    clips, durs, speech_durs, texts, credits, tts_engines, word_timings_list = [], [], [], [], [], [], []
    for i, sc in enumerate(scenes):
        audio = tmp / f"a_{i:02d}.mp3"
        tts_voice = voice_profile["edge_voice"] if voice_profile else cfg["voice"]
        tts_result = asyncio.run(_tts(sc["narration"], tts_voice, audio, require_fish=(lang == "ja"), narrator_profile=voice_profile))
        if isinstance(tts_result, tuple):
            tts_engine, word_timings = tts_result
        else:
            tts_engine, word_timings = (str(tts_result or "unknown"), None)
        tts_engines.append(tts_engine)
        word_timings_list.append(word_timings)
        # Measure exact trimmed speech duration before any inter-scene breathing pause
        speech_dur = stream_duration(audio, "a:0")
        speech_durs.append(speech_dur)
        pause = INTER_SCENE_PAUSE if (cfg["kind"] == "health" and i < len(scenes) - 1) else 0.0
        frames = max(1, math.ceil((speech_dur + pause) * FPS))
        scene_dur = frames / FPS
        want_vid = (cfg["kind"] == "health") or (i % 2 == 0)
        media = fetch_media(sc["visual"], want_video=want_vid, used=used, tmp=tmp, idx=i, kind=cfg["kind"], channel=channel)
        if media is None:
            if cfg["kind"] == "health":
                media = fetch_emergency_health_media(channel, used, tmp, i)
            else:
                media = fetch_emergency_shopping_media(used, tmp, i)
        if media is None:
            raise RuntimeError(f"Zero tolerance for missing B-roll: scene {i} '{sc['visual']}' failed to retrieve authentic stock media.")
        source_kind = "emergency" if media.get("is_emergency") else ("video" if media["type"] == "video" else "photo")
        credits.append({
            "scene": i, "id": media["id"], "type": media["type"], "source_kind": source_kind,
            "credit": media["credit"], "query": media.get("query", sc["visual"]), "tts_engine": tts_engine,
        })
        clip = tmp / f"clip_{i:02d}.mkv"
        common = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", str(FPS),
                  "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "1"]
        af = f"asetpts=PTS-STARTPTS,apad=whole_dur={scene_dur:.6f},atrim=end={scene_dur:.6f}"
        if media["type"] == "video":
            vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
            run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(media["path"]), "-i", str(audio), "-t", f"{scene_dur:.6f}",
                 "-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-af", af, *common, str(clip)])
        else:
            zp_frames = frames + 2
            vf = (f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
                  f"zoompan=z='min(zoom+0.0007,1.18)':d={zp_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},setsar=1")
            run(["ffmpeg", "-y", "-i", str(media["path"]), "-i", str(audio), "-t", f"{scene_dur:.6f}",
                 "-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-af", af, *common, str(clip)])
        clips.append(clip)
        durs.append(stream_duration(clip, "v:0"))
        texts.append(sc["narration"])
        print(f"scene {i + 1}/{len(scenes)} ok (speech={speech_dur:.2f}s, clip={durs[-1]:.2f}s, {source_kind}, {tts_engine})", flush=True)
    listing = tmp / "concat.txt"
    listing.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    joined = tmp / "joined.mp4"
    # Encode AAC once after concatenating lossless PCM clips to eliminate cumulative AAC frame-padding drift
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(joined)])
    srt = outdir / "subtitles.srt"
    srt.write_text(
        make_srt(
            texts,
            durs,
            lang,
            start_at_scene=(cfg["kind"] == "health"),
            speech_durations=speech_durs,
            word_timings_list=word_timings_list,
        ),
        encoding="utf-8",
    )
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
    return {
        "video_path": str(final),
        "duration_s": round(total, 1),
        "credits": credits,
        "media_source_types": [c["source_kind"] for c in credits],
        "tts_engines": tts_engines,
        "scene_durs": durs,
        "speech_durs": speech_durs,
        "srt": str(srt),
        "first_media": credits[0],
        "voice": voice_profile,
    }


def _cover_resize(img, w: int, h: int):
    pw, ph = img.size
    if pw == w and ph == h:
        return img
    scale = max(w / max(1, pw), h / max(1, ph))
    nw, nh = max(w, int(round(pw * scale))), max(h, int(round(ph * scale)))
    resized = img.resize((nw, nh))
    left = (nw - w) // 2
    top = (nh - h) // 2
    return resized.crop((left, top, left + w, top + h))


def _mean_luma(img) -> float:
    gray = img.convert("L").resize((64, 36))
    pixels = list(gray.getdata())
    return sum(pixels) / max(1, len(pixels))


def _select_thumbnail_image(work: Path, video_path: Path, *, bright_pick: bool = False):
    from PIL import Image
    candidates = []
    for jpg in sorted(work.glob("media_*.jpg")):
        try:
            im = _cover_resize(Image.open(jpg).convert("RGB"), W, H)
            candidates.append((_mean_luma(im), im))
        except Exception:
            pass
    # Prefer subtitle-free raw video sources (joined.mp4 / media_*.mp4) before burned video.mp4
    vid_src = next((p for p in (work / "joined.mp4", work / "media_00.mp4", video_path) if p.exists()), None)
    if vid_src is not None and (bright_pick or not candidates):
        secs = ("2", "8", "0") if vid_src != work / "media_00.mp4" and bright_pick else ("2", "0")
        for idx_t, sec in enumerate(secs):
            frame_p = work / f"frame_{idx_t}.jpg"
            frame_p.unlink(missing_ok=True)
            try:
                run(["ffmpeg", "-y", "-ss", sec, "-i", str(vid_src), "-frames:v", "1", str(frame_p)])
                if frame_p.exists():
                    im = _cover_resize(Image.open(frame_p).convert("RGB"), W, H)
                    candidates.append((_mean_luma(im), im))
            except Exception:
                pass
    if not candidates:
        raise RuntimeError("No image or video frame available to build thumbnail")
    if bright_pick:
        candidates.sort(key=lambda pair: pair[0], reverse=True)
    return candidates[0][1]


def _wrap_thumb_lines(text: str, max_lines: int = 3) -> list[str]:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return ["SENIOR HEALTH", "GUIDE 60+"]
    words = clean.upper().split()
    if len(words) <= 2:
        return words
    if len(words) == 3:
        # Avoid stranding a short numeral/article like "5" alone on line 1
        if len(words[0]) <= 3:
            return [" ".join(words[:2]), words[2]]
        return [words[0], " ".join(words[1:])]
    if len(words) == 4:
        return [" ".join(words[:2]), " ".join(words[2:])]
    words = words[:6]
    per = max(2, math.ceil(len(words) / max_lines))
    lines = [" ".join(words[i:i + per]) for i in range(0, len(words), per)]
    return lines[:max_lines]


def make_thumbnail(
    title: str,
    outdir: Path,
    lang: str,
    *,
    channel: str = "",
    thumb_text: str = "",
    badge_text: str = "",
):
    from PIL import Image, ImageDraw, ImageFont
    work = outdir / "work"
    work.mkdir(parents=True, exist_ok=True)
    video_path = outdir / "video.mp4"
    is_usa = channel == "health_usa"
    img = _select_thumbnail_image(work, video_path, bright_pick=is_usa)
    fp = font_path(bold=True, lang=lang)
    path = outdir / "thumbnail.jpg"

    if is_usa:
        # Left-side directional dark gradient scrim keeping right focal area bright
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        scrim_w = int(W * 0.64)
        for x in range(scrim_w):
            alpha = int(225 * ((1.0 - x / scrim_w) ** 1.15))
            od.line([(x, 0), (x, H)], fill=(6, 12, 24, alpha))
        for y in range(H - 84, H):
            alpha = int(150 * ((y - (H - 84)) / 84))
            od.line([(0, y), (W, y)], fill=(6, 12, 24, alpha))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        d = ImageDraw.Draw(img)

        # Tier 1: Coral/Red pill kicker badge
        kicker = (badge_text or "SENIOR HEALTH • 60+").upper()
        badge_font = ImageFont.truetype(fp, 28) if fp else ImageFont.load_default()
        kb = d.textbbox((0, 0), kicker, font=badge_font)
        kw, kh = kb[2] - kb[0], kb[3] - kb[1]
        bx, by = 56, 68
        pad_x, pad_y = 22, 12
        d.rounded_rectangle(
            [bx, by, bx + kw + pad_x * 2, by + kh + pad_y * 2],
            radius=12,
            fill=(225, 29, 72),
        )
        d.text((bx + pad_x, by + pad_y - 2), kicker, font=badge_font, fill=(255, 255, 255))

        # Tier 2: Large bold uppercase thumb_text in Yellow #FFD628 + White #FFFFFF with thick black outline
        raw_headline = (thumb_text or "").strip()
        if not raw_headline:
            head_part = title.split(":")[0].strip() if ":" in title else title
            raw_headline = " ".join(head_part.split()[:5])
        lines = _wrap_thumb_lines(raw_headline, max_lines=3)
        max_w = 700
        font_size = 86
        f = ImageFont.truetype(fp, font_size) if fp else ImageFont.load_default()
        if fp:
            while font_size > 48:
                f = ImageFont.truetype(fp, font_size)
                widest = max(d.textbbox((0, 0), ln, font=f)[2] - d.textbbox((0, 0), ln, font=f)[0] for ln in lines)
                if widest <= max_w:
                    break
                font_size -= 4

        y_cur = by + kh + pad_y * 2 + 44
        line_step = int(font_size * 1.18)
        palette = [(255, 214, 40), (255, 255, 255), (255, 214, 40)]
        for idx_ln, ln in enumerate(lines):
            fill_c = palette[idx_ln % len(palette)]
            d.text((56, y_cur), ln, font=f, fill=fill_c, stroke_width=6, stroke_fill=(0, 0, 0))
            y_cur += line_step

        # Tier 3: Bottom accent bar + subtle channel tag
        d.rectangle([0, H - 12, W, H], fill=(225, 29, 72))
        brand_font = ImageFont.truetype(fp, 24) if fp else ImageFont.load_default()
        d.text((56, H - 52), "HEALTH CLINIC USA", font=brand_font, fill=(235, 240, 248), stroke_width=3, stroke_fill=(0, 0, 0))
        img.save(path, format="JPEG", quality=92, optimize=True)
        return path

    shade = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.blend(img, shade, 0.38)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(fp, 78 if lang == "en" else 70) if fp else ImageFont.load_default()
    lines = wrap2(title, lang).split("\n") if len(title) > (30 if lang == "en" else 15) else [title]
    if lang == "en" and len(lines) == 1 and len(title) > 24:
        words = title.split()
        lines = [" ".join(words[:len(words) // 2]), " ".join(words[len(words) // 2:])]
    y = H // 2 - 50 * len(lines)
    for line in lines:
        d.text((W // 2, y), line, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
        y += 100
    img.save(path, format="JPEG", quality=90)
    return path


# ----------------------------------------------------------------- YouTube
class OAuthReauthRequiredError(RuntimeError):
    """Raised when a channel refresh token does not match the active OAuth client."""


def resolve_oauth_credentials(channel: str) -> tuple[str, str, str]:
    cfg = CHANNELS[channel]
    token = os.environ.get(cfg["token_env"], "").strip()
    if not token:
        raise RuntimeError(f"Missing secret {cfg['token_env']}")
    per_id = os.environ.get(cfg.get("client_id_env", ""), "").strip()
    per_secret = os.environ.get(cfg.get("client_secret_env", ""), "").strip()
    if per_id and per_secret:
        client_id, client_secret = per_id, per_secret
    else:
        client_id = os.environ.get("YOUTUBE_OAUTH_CLIENT_ID", "").strip()
        client_secret = os.environ.get("YOUTUBE_OAUTH_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise RuntimeError(f"Missing YOUTUBE_OAUTH_CLIENT_ID/SECRET for {channel}")
    return client_id, client_secret, token


def format_oauth_reauth_error(channel: str, exc: Exception) -> str | None:
    lowered = str(exc).casefold()
    error_code = next(
        (key for key in ("unauthorized_client", "invalid_grant", "invalid_client") if key in lowered),
        None,
    )
    if not error_code:
        return None
    cfg = CHANNELS[channel]
    env_scope = "GitHub env youtube-channels" if channel == "shopping" else "GitHub repository secrets"
    return (
        f"OAUTH_REAUTH_REQUIRED channel={channel}({cfg['channel_id']}) secret={cfg['token_env']} "
        f"error={error_code} action=\"Re-authorize {cfg['name']} ({cfg['channel_id']}) with the active "
        f"OAuth client and update {cfg['token_env']} (or set {cfg.get('client_id_env')}/{cfg.get('client_secret_env')}) "
        f"in {env_scope}\""
    )


def youtube_service(channel: str):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    client_id, client_secret, token = resolve_oauth_credentials(channel)
    creds = Credentials(token=None, refresh_token=token, token_uri="https://oauth2.googleapis.com/token",
                        client_id=client_id, client_secret=client_secret, scopes=None)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def preflight(channel: str):
    svc = youtube_service(channel)
    try:
        items = svc.channels().list(part="id,contentDetails", mine=True).execute().get("items", [])
    except Exception as exc:
        reauth_msg = format_oauth_reauth_error(channel, exc)
        if reauth_msg:
            raise OAuthReauthRequiredError(reauth_msg) from None
        raise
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


def _fmt_chapter_ts(sec: float) -> str:
    total_s = max(0, int(sec))
    return f"{total_s // 60:02d}:{total_s % 60:02d}"


def _clean_chapter_label(visual: str, idx: int, total_scenes: int) -> str:
    if idx == 0:
        return "Why This Matters After 60"
    if idx == total_scenes - 1:
        return "Medical Disclaimer & Next Steps"
    cleaned = re.sub(
        r"(?i)\b(?:asian american|diverse american|older adults?|older couple|older man|older woman|american seniors?|senior|elderly)\b",
        "",
        visual or "",
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,.-")
    cleaned = re.sub(r"(?i)\b(?:with|for|of|in|on|to|and|the|a|an)$", "", cleaned).strip(" ,.-")
    if len(cleaned) >= 4:
        return cleaned[:48].title()
    return f"Key Insight {idx}"


def _fit_tags(tags: list[str], max_chars: int = 480) -> list[str]:
    out, total, seen = [], 0, set()
    for raw in tags or []:
        t = re.sub(r"\s+", " ", str(raw or "")).strip()[:40]
        if not t or t.lower() in seen:
            continue
        cost = len(t) + (2 if " " in t else 0) + (1 if out else 0)
        if total + cost > max_chars:
            break
        seen.add(t.lower())
        out.append(t)
        total += cost
    return out


def description_for(channel: str, data: dict, topic: dict, *, scene_durs: list[float] | None = None) -> str:
    cfg = CHANNELS[channel]
    lang = cfg["lang"]
    if channel == "health_usa":
        parts = []
        if data.get("hook"):
            parts.append(data["hook"])
        if data.get("seo_summary"):
            parts += ["", data["seo_summary"]]
        durs = scene_durs if scene_durs is not None else data.get("scene_durs")
        scenes = list(data.get("scenes") or [])
        if durs:
            chapters, t_acc = [], 0.0
            for idx_s, d_s in enumerate(durs):
                vis = scenes[idx_s].get("visual", "") if idx_s < len(scenes) else "Medical Disclaimer"
                chapters.append(f"{_fmt_chapter_ts(t_acc)} {_clean_chapter_label(vis, idx_s, len(durs))}")
                t_acc += float(d_s)
            parts += ["", "Chapters:"] + chapters
        parts += [
            "",
            f"Question for you: What questions do you have about {topic.get('en', 'this topic')} for your next doctor or pharmacist visit? Share in the comments below and subscribe for daily senior health guides.",
            "",
            DISCLAIMER["en"],
            "",
            AI_NOTE["en"],
            "",
            f"{cfg['tag']} #SeniorHealthTips #Over60Health #MedicareWellness",
        ]
        return "\n".join(p for p in parts if p is not None).strip()[:4900]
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


def _verified_video(
    svc,
    video_id: str,
    expected_channel_id: str,
    expected_privacy: str,
    expected_publish_at: str | None = None,
) -> dict:
    rows = svc.videos().list(part="snippet,status,processingDetails", id=video_id).execute().get("items", [])
    if len(rows) != 1:
        raise RuntimeError(f"Uploaded video {video_id} is not readable")
    video = rows[0]
    actual_channel = video.get("snippet", {}).get("channelId")
    actual_privacy = video.get("status", {}).get("privacyStatus")
    if actual_channel != expected_channel_id:
        raise RuntimeError(f"Wrong-channel upload blocked: expected {expected_channel_id}, got {actual_channel}")
    if actual_privacy != expected_privacy:
        raise RuntimeError(f"Privacy verification failed: expected {expected_privacy}, got {actual_privacy}")
    if expected_publish_at:
        actual_publish_at = video.get("status", {}).get("publishAt")
        if not actual_publish_at:
            raise RuntimeError(f"Scheduled publish time missing for {video_id}")
        expected = dt.datetime.fromisoformat(expected_publish_at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        actual = dt.datetime.fromisoformat(actual_publish_at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        if actual != expected:
            raise RuntimeError(
                f"Scheduled publish time mismatch for {video_id}: expected {expected.isoformat()}, got {actual.isoformat()}"
            )
    return video


def _wait_for_verified_video(
    svc,
    video_id: str,
    expected_channel_id: str,
    expected_privacy: str,
    expected_publish_at: str | None = None,
) -> dict:
    """Allow YouTube's videos.list index to catch up after insert without importing TTS/PIL helpers."""
    last_error = None
    for attempt in range(8):
        try:
            return _verified_video(svc, video_id, expected_channel_id, expected_privacy, expected_publish_at)
        except RuntimeError as exc:
            if "is not readable" not in str(exc):
                raise
            last_error = exc
            if attempt < 7:
                time.sleep(2)
    raise RuntimeError(f"Uploaded video {video_id} still not readable after bounded checks: {last_error}")


def upload(channel: str, svc, outdir: Path, data: dict, topic: dict, privacy: str) -> dict:
    from googleapiclient.http import MediaFileUpload
    cfg = CHANNELS[channel]
    desc = data.get("description") or description_for(channel, data, topic, scene_durs=data.get("scene_durs"))
    tags = _fit_tags(data.get("tags", [])) if channel == "health_usa" else [t[:30] for t in data.get("tags", [])][:12]
    body = {
        "snippet": {"title": data["title"][:100], "description": desc[:4900],
                    "tags": tags, "categoryId": cfg["category"],
                    "defaultLanguage": cfg["lang"], "defaultAudioLanguage": cfg["lang"]},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    req = svc.videos().insert(part="snippet,status", body=body,
                              media_body=MediaFileUpload(str(outdir / "video.mp4"), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = str((resp or {}).get("id") or "").strip()
    if not vid:
        raise RuntimeError(f"YouTube upload returned no video ID for {channel}; refusing to claim success")
    video = _wait_for_verified_video(svc, vid, cfg["channel_id"], privacy)  # fails closed on wrong channel/privacy
    thumb_ok = True
    try:
        svc.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(outdir / "thumbnail.jpg"), mimetype="image/jpeg")).execute()
    except Exception as exc:  # custom thumbnails need a phone-verified channel; never fail the upload for it
        thumb_ok = False
        status = getattr(getattr(exc, "resp", None), "status", "?")
        detail = getattr(exc, "content", b"")
        if isinstance(detail, bytes):
            detail = detail.decode("utf-8", errors="replace")
        print(f"thumbnail not set: {type(exc).__name__} status={status} detail={str(detail)[:300]}", flush=True)
    receipt = {"video_id": vid, "url": f"https://www.youtube.com/watch?v={vid}", "channel_id": cfg["channel_id"],
               "title": data["title"][:100], "privacy_status": video["status"]["privacyStatus"],
               "thumbnail_set": thumb_ok, "published_at": dt.datetime.now(dt.timezone.utc).isoformat()}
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
    ap.add_argument("--outdir", default="", help="explicit output bundle directory")
    ap.add_argument("--upload-bundle", default="", help="upload an already-built bundle directory containing manifest.json, video.mp4, and thumbnail.jpg")
    a = ap.parse_args()
    date = dt.date.fromisoformat(a.date)
    os.environ.setdefault("EPISODE_DATE", a.date)
    if a.preflight_only:
        preflight(a.channel)
        print(f"PREFLIGHT_OK {a.channel}: authenticated channel equals locked {CHANNELS[a.channel]['channel_id']}")
        return 0
    if a.upload_bundle:
        bundle_dir = Path(a.upload_bundle)
        manifest = json.loads((bundle_dir / "manifest.json").read_text(encoding="utf-8"))
        if manifest.get("channel") != a.channel:
            raise RuntimeError(f"Bundle channel mismatch: expected {a.channel}, got {manifest.get('channel')}")
        if not (bundle_dir / "video.mp4").exists() or not (bundle_dir / "thumbnail.jpg").exists():
            raise RuntimeError(f"Bundle missing video.mp4 or thumbnail.jpg in {bundle_dir}")
        svc, uploads = preflight(a.channel)
        if not a.force:
            existing = already_published_today(svc, uploads, date)
            if existing:
                print(f"SKIP: {a.channel} already has video {existing} for KST {a.date}")
                return 0
        topic = manifest.get("topic") or load_topic(a.channel, date, a.topic)
        receipt = upload(a.channel, svc, bundle_dir, manifest, topic, a.privacy)
        print("PUBLISHED", json.dumps(receipt), flush=True)
        return 0
    outdir = Path(a.outdir) if a.outdir else (Path(a.output_root) / a.channel / a.date)
    outdir.mkdir(parents=True, exist_ok=True)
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
    if not 100 <= built["duration_s"] <= 360:
        raise RuntimeError(f"Duration {built['duration_s']}s outside the 2-6 minute window (tolerance 100-360s)")
    thumb_path = make_thumbnail(
        data["title"],
        outdir,
        CHANNELS[a.channel]["lang"],
        channel=a.channel,
        thumb_text=data.get("thumb_text", ""),
    )
    desc = description_for(a.channel, data, topic, scene_durs=built.get("scene_durs"))
    manifest = {
        "channel": a.channel,
        "channel_id": CHANNELS[a.channel]["channel_id"],
        "date": a.date,
        "topic": topic,
        "title": data["title"],
        "thumb_text": data.get("thumb_text", ""),
        "hook": data.get("hook"),
        "seo_summary": data.get("seo_summary", ""),
        "voice": built.get("voice"),
        "tags": data.get("tags"),
        "scenes": data["scenes"],
        "description": desc,
        "privacy_status": a.privacy,
        "thumbnail_path": str(thumb_path),
        **built,
    }
    (outdir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"BUILT {built['duration_s']}s -> {built['video_path']}", flush=True)
    if a.upload:
        receipt = upload(a.channel, svc, outdir, manifest, topic, a.privacy)
        print("PUBLISHED", json.dumps(receipt), flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OAuthReauthRequiredError as exc:
        print(str(exc), flush=True)
        raise SystemExit(1)
