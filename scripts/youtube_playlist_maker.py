#!/usr/bin/env python3
"""Create playlists from reviewed music and a fresh Gemini image.

Prefer existing approved music and Gemini app exports; API generation is explicit opt-in.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import shutil
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
for entry in (ROOT, ROOT / "scripts"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

import youtube_playlist_maker_legacy as base
from gemini_media_provider import generate_lyria_track, generate_thumbnail
from PIL import Image, ImageDraw, ImageFont

_bank_list = base.list_folder_files
_bank_download = base.download_drive_file
GENERATED_PREFIX = "fresh-lyria:"
_generated_paths: dict[str, str] = {}
_selected_language = ""
_track_languages = []

OWNER_IMAGE_FILENAMES = {
    "globalmusic": "globalmusic-romantic-source.png",
    "kpop": "kpop-acoustic-source.png",
    "starbucks": "starbucks-cafe-source.png",
    "mbb": "mbb-classical-source.png",
}


def metadata(topic, caption, duration_min):
    from youtube_english_metadata import playlist_metadata
    return playlist_metadata(base.CHANNEL_KEY, topic, duration_min)


def balanced_language(counts):
    languages = ["french", "japanese"]
    minimum = min(counts.get(language, 0) for language in languages)
    return random.choice([language for language in languages if counts.get(language, 0) == minimum])


def pick_topic():
    global _selected_language
    path = Path(base.RECENT_TOPICS_FILE)
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    recent = state.get("recent", [])
    if base.CHANNEL_KEY == "globalmusic":
        counts = state.setdefault("romantic_language_counts", {})
        _selected_language = balanced_language(counts)
        counts[_selected_language] = counts.get(_selected_language, 0) + 1
        pool = ["Golden Hour Acoustic Romance", "Soft Songs for a Quiet Cafe",
                "A Sweet Unplugged Evening", "Warm Guitar Love Songs"]
    elif base.CHANNEL_KEY == "kpop":
        _selected_language = "korean"
        pool = ["Korean Acoustic Pop Evening", "Unplugged Korean Love Songs",
                "Soft Korean Acoustic R&B", "Korean Folk Pop for a Quiet Cafe"]
    else:
        _selected_language = ""
        pool = base.CHANNEL_TOPIC_POOLS.get(base.CHANNEL_KEY, base.AUTO_TOPIC_POOL)
    topic = random.choice([value for value in pool if value not in recent] or list(pool))
    state["recent"] = ([topic] + [value for value in recent if value != topic])[:base.RECENT_TOPICS_MEMORY]
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return topic, _selected_language


def _music_prompt(index: int) -> str:
    topic = os.environ.get("TOPIC_KEYWORD", "").strip() or "signature channel mood"
    language = (_track_languages[index - 1] if base.CHANNEL_KEY == "globalmusic" and index <= len(_track_languages)
                else os.environ.get("LANGUAGE_KEYWORD", "").strip() or _selected_language)
    style = {
        "globalmusic": f"a sweet adult female romantic acoustic vocal song in {language or 'French, Japanese, Spanish, or Italian'}",
        "kpop": "an original Korean-language acoustic K-pop song with fresh lyrics",
        "starbucks": "an instrumental cafe jazz and soft piano piece, no vocals",
        "mbb": "an original elegant classical chamber and piano piece, instrumental only",
        "healing": "a slow original ambient nature soundscape, instrumental only, built from " + random.choice([
            "gentle falling rain as the lead element, distant soft thunder rumble",
            "a flowing forest stream over rocks with layered gentle birdsong",
            "steady rain over a forest with occasional distant birdsong",
        ]),
    }[base.CHANNEL_KEY]
    return (f"Create {style}, approximately three minutes long, inspired by '{topic}'. It must be a new "
            "composition with no quotation of an existing melody, no named artist imitation, and no brand "
            f"references. Keep a clean beginning and ending. Unique production seed: {index}-{random.getrandbits(64):016x}.")


# MBB plays real Mozart/Bach/Beethoven performances, not AI-generated
# "in the style of" imitations — only Internet Archive items whose own
# licenseurl is explicitly public domain are used, matching the same
# license-verification pattern archive_footage_longform_legacy.py already
# uses for video.
MBB_COMPOSERS = ["Bach", "Mozart", "Beethoven"]
MBB_FORMS = ["concerto", "sonata"]
MBB_EXCLUDE_TERMS = ("orchestral", "symphony", "overture", "opera", "choral", "mass in", "requiem")
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}


# Content ID claims (WMG, Sony, UMG, Naxos, Pantheon Classics ...) hit 23 of 27
# CAFE_CLASSIC1 uploads (Studio check 2026-12-13): random archive.org uploads that
# *call themselves* public domain are usually commercial recordings (the
# composition is public domain, the performance is not). Only recordings
# released by their own performers/producers as CC0 or Public Domain Mark are
# allowed now. If these do not fill the runtime, fail closed: no upload.
MBB_TRUSTED_IDENTIFIER_PREFIXES = (
    "musopen",                       # Musopen's own CC0 / PD recordings
    "opengoldbergvariations",        # Kimiko Ishizaka, CC0
    "the_open_goldberg_variations",  # same release, CC0
    "j.s.-bach-open-goldberg",       # same release, CC0
)
MBB_TRUSTED_LICENSE_MARKERS = ("publicdomain/zero", "publicdomain/mark")


def mbb_source_is_trusted(doc):
    identifier = str(doc.get("identifier") or "").lower()
    license_url = str(doc.get("licenseurl") or "").lower()
    return (identifier.startswith(MBB_TRUSTED_IDENTIFIER_PREFIXES)
            and any(marker in license_url for marker in MBB_TRUSTED_LICENSE_MARKERS))


def _search_pd_classical(query, count):
    trusted = " OR ".join(f"identifier:({prefix}*)" for prefix in MBB_TRUSTED_IDENTIFIER_PREFIXES)
    response = requests.get(
        "https://archive.org/advancedsearch.php",
        params={
            "q": f"({query}) AND mediatype:(audio) AND licenseurl:(*publicdomain*) AND ({trusted})",
            "fl[]": ["identifier", "title", "licenseurl"],
            "rows": count,
            "output": "json",
        },
        headers=REQUEST_HEADERS,
        timeout=30,
    )
    response.raise_for_status()
    docs = response.json().get("response", {}).get("docs", [])
    return [doc for doc in docs if mbb_source_is_trusted(doc)]


def _pd_mp3_url(identifier):
    resp = requests.get(f"https://archive.org/metadata/{identifier}", headers=REQUEST_HEADERS, timeout=30)
    meta = resp.json() if resp.ok else {}
    mp3_file = next((f for f in meta.get("files", []) if f.get("name", "").lower().endswith(".mp3")), None)
    if not mp3_file:
        return None
    return f"https://archive.org/download/{identifier}/{mp3_file['name']}"


def fetch_mbb_tracks(workdir, n_target, minimum_seconds):
    tracks, total, seen = [], 0.0, set()
    queries = [f"{composer} {form}" for composer in MBB_COMPOSERS for form in MBB_FORMS]
    queries += list(MBB_COMPOSERS)
    random.shuffle(queries)
    for query in queries * 3:
        if len(tracks) >= n_target and total >= minimum_seconds:
            break
        try:
            docs = _search_pd_classical(query, 20)
        except Exception as exc:
            base.log(f"   ⚠️ MBB 검색 실패({query}): {exc}")
            continue
        random.shuffle(docs)
        for doc in docs:
            if len(tracks) >= n_target and total >= minimum_seconds:
                break
            if any(term in (doc.get("title") or "").lower() for term in MBB_EXCLUDE_TERMS):
                continue
            identifier = doc.get("identifier")
            if not identifier or identifier in seen:
                continue
            seen.add(identifier)
            try:
                url = _pd_mp3_url(identifier)
                if not url:
                    continue
                safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", identifier)[:60]
                out_path = Path(workdir) / f"mbb_pd_{len(tracks):02d}_{safe_name}.mp3"
                if not out_path.exists():
                    resp = requests.get(url, headers=REQUEST_HEADERS, timeout=120)
                    resp.raise_for_status()
                    out_path.write_bytes(resp.content)
                duration = base.get_duration(str(out_path))
                if duration < 20:
                    continue
            except Exception as exc:
                base.log(f"   ⚠️ MBB PD 다운로드 실패({identifier}): {exc}")
                continue
            file_id = f"{GENERATED_PREFIX}{len(tracks) + 1}"
            _generated_paths[file_id] = str(out_path)
            tracks.append({"id": file_id, "name": out_path.name, "duration": duration})
            total += duration
            base.log(f"   MBB 실연주 확보 {len(tracks)}/{n_target}: {doc.get('title', identifier)}")
    if total < minimum_seconds:
        raise RuntimeError(
            f"WAITING_CLEAN_MBB_AUDIO: trusted CC0/public-domain recordings only totaled {total / 60:.1f} minutes; "
            "not uploading claimed commercial recordings")
    return tracks


def generate_fresh_tracks(*_args, **_kwargs):
    global _track_languages
    # Prepare a mixed-language playlist, regardless of a single-language calendar label.
    minimum_seconds = int(os.environ.get("PLAYLIST_FRESH_AUDIO_SECONDS", str(70 * 60)))
    requested = max(1, int(os.environ.get("LYRIA_TRACK_COUNT", "20")))
    maximum = max(requested, int(os.environ.get("LYRIA_MAX_TRACKS", "30")))
    if base.CHANNEL_KEY == "mbb":
        # Real Mozart/Bach/Beethoven performances, not an AI approximation of them.
        return fetch_mbb_tracks(base.WORKDIR, maximum, minimum_seconds)
    from playlist_language_policy import romantic_languages
    _track_languages = romantic_languages(maximum)
    tracks, total = [], 0.0
    for index in range(1, maximum + 1):
        path = Path(base.WORKDIR) / f"fresh_lyria_{index:02d}.mp3"
        base.log(f"   Lyria 새 음악 생성 {index}/{maximum}...")
        generate_lyria_track(_music_prompt(index), path)
        duration = base.get_duration(str(path))
        if duration <= 0:
            raise RuntimeError(f"Lyria track has no playable duration: {path.name}")
        file_id = f"{GENERATED_PREFIX}{index}"
        _generated_paths[file_id] = str(path)
        tracks.append({"id": file_id, "name": path.name, "duration": duration})
        total += duration
        if index >= requested and total >= minimum_seconds:
            break
    if total < minimum_seconds:
        raise RuntimeError(f"Fresh Lyria music is only {total / 60:.1f} minutes; refusing to reuse or loop assets")
    return tracks


def copy_generated(_service, file_id, output_path):
    source = _generated_paths.get(file_id)
    if not source:
        return _bank_download(_service, file_id, output_path)
    shutil.copyfile(source, output_path)


def _thumbnail_prompt(topic: str) -> str:
    # Common layout grammar observed across established 500k+ playlist channels:
    # one memorable scene, restrained palette, and intentional negative space.
    # No specific thumbnail, character, artwork, or brand identity is copied.
    direction = {
        "globalmusic": random.choice(["bright open seaside cafe terrace with turquoise ocean and wide horizon", "sunlit beach cafe with open sea and pale blue sky", "airy garden cafe with flowers and open sky", "bright lakeside terrace with a spacious water view"]) + ", EXACTLY ONE adult male-female couple, two people total, large close-up faces and upper bodies dominating the scene, natural affectionate moment, no other people anywhere; vary cultural background across separate videos, never several couples in one image; airy bright natural lighting and open upper space for one large title",
        "kpop": "modern Korean acoustic listening room, one original adult subject on the right, negative space on the left",
        "starbucks": random.choice([
            "rainy Parisian cafe window at blue hour, espresso and an open book in the foreground, soft amber lamps, cinematic navy and caramel palette, negative space on the left",
            "sunlit European cafe study table, cappuccino beside a notebook and fountain pen, warm ivory and espresso-brown palette, morning light, premium editorial photography, negative space upper left",
            "luxury hotel jazz lounge with grand piano in the background, low golden lighting, walnut wood and deep burgundy palette, elegant wide composition, negative space on the left",
            "quiet Tokyo kissaten cafe at night, rain-streaked glass and distant city lights, dark teal and warm amber palette, intimate cinematic framing, negative space on the left",
            "minimal Scandinavian coffee bar with vinyl records and a small table, creamy beige and muted olive palette, soft daylight, clean premium editorial composition, negative space on the left",
            "cozy library cafe with bookshelves, steaming ceramic coffee and headphones on a wooden desk, chestnut and forest-green palette, shallow depth of field, negative space on the left",
            "rooftop cafe overlooking a softly lit city at dusk, espresso cup and piano silhouette, midnight blue and champagne-gold palette, sophisticated cinematic scene, negative space on the left",
            "classic Italian cafe terrace after rain, wet cobblestones, coffee and sheet music in foreground, terracotta and cream palette, natural film grain, negative space on the left",
        ]),
        "mbb": "elegant classical chamber hall, one grand piano on the right, timeless low-contrast light, negative space on the left",
        "healing": "peaceful rain over a lush forest stream, one clear natural focal point, open misty space on the left",
    }[base.CHANNEL_KEY]
    variation = random.getrandbits(32)
    return (f"Create a completely new original photorealistic source photograph for a music playlist about '{topic}': "
            f"{direction}. Variation code {variation}; make the scene, camera angle, lighting and object placement "
            "visibly distinct from other recent thumbnails. Use the visual hierarchy of successful long-form "
            "playlist channels as general inspiration, but do not copy any existing thumbnail or identifiable character. "
            "16:9, cinematic depth, premium natural color grading, no text, no logo, no watermark, no trademark, "
            "no collage, and no reproduction of an existing image.")


def fresh_image(topic, workdir, service=None):
    image_source = os.environ.get("PLAYLIST_IMAGE_SOURCE", "gemini_app_export")
    if image_source == "owner_local":
        filename = OWNER_IMAGE_FILENAMES.get(base.CHANNEL_KEY)
        if filename:
            source_root = Path(os.environ.get(
                "PLAYLIST_OWNER_IMAGE_ROOT",
                str(Path(__file__).resolve().parents[1] / "assets" / "youtube" / "playlist" / episode_date),
            )).resolve()
            source = (source_root / filename).resolve()
            if source.parent != source_root or not source.is_file():
                raise RuntimeError(f"WAITING_ASSETS: reviewed owner image is missing: {filename}")
            with Image.open(source) as image:
                image.verify()
            with Image.open(source) as image:
                if image.width < 1280 or image.height < 720:
                    raise RuntimeError("Reviewed owner image must be at least 1280x720")
            output = Path(workdir) / filename
            shutil.copyfile(source, output)
            return [str(output)]
        image_source = "gemini_app_export"

    if image_source == "pexels_api":
        pexels_key = base.PEXELS_API_KEY or os.environ.get("PEXELS_KEY", "")
        if not pexels_key:
            raise RuntimeError("WAITING_ASSETS: PEXELS_API_KEY is required for the free-only thumbnail path")
        items = []
        try:
            service = service or base.get_drive_service()
            if base.THUMBNAIL_FOLDER_ID:
                items = _bank_list(service, base.THUMBNAIL_FOLDER_ID, base.IMAGE_EXTS, "image/")
        except Exception as exc:
            base.log(f"   ⚠️ Could not list Drive thumbnail folder: {exc}")
            items = []
        unused = [item for item in items if item.get("name", "").lower().startswith("pexels_")]
        if unused and base.CHANNEL_KEY not in {"mbb", "starbucks", "kpop", "healing"}:
            chosen = random.choice(unused)
            raw_path = Path(workdir) / Path(chosen["name"]).name
            _bank_download(service, chosen["id"], str(raw_path))
            try:
                service.files().update(
                    fileId=chosen["id"],
                    body={"name": "used_" + Path(chosen["name"]).name},
                    fields="id,name",
                ).execute()
            except Exception:
                pass
        else:
            used_ids = set()
            for item in items:
                match = re.match(r"used_pexels_(\d+)", item.get("name", "").lower())
                if match:
                    used_ids.add(int(match.group(1)))
            if base.CHANNEL_KEY == "mbb":
                queries = [
                    "grand piano classical concert hall stage",
                    "classical orchestra concert hall warm golden lighting",
                    "antique piano sheet music candlelight",
                    "violin cello piano classical music performance",
                ]
            elif base.CHANNEL_KEY == "starbucks":
                queries = [
                    "coffee shop cafe rain window aesthetic",
                    "cozy coffee shop espresso book wooden table",
                    "paris cafe terrace morning coffee",
                    "vintage jazz cafe warm lighting coffee",
                ]
            elif base.CHANNEL_KEY == "kpop":
                queries = [
                    "acoustic guitar room listening cozy",
                    "modern cozy listening room vinyl record player",
                    "warm acoustic studio headphone guitar",
                    "cozy room guitar window sunlight",
                ]
            elif base.CHANNEL_KEY == "healing":
                queries = [
                    "peaceful rain forest stream nature",
                    "calm lake mountain reflection mist",
                    "rain on window cozy nature landscape",
                ]
            else:
                queries = [
                    f"romantic couple cafe terrace {topic}",
                    "romantic couple seaside cafe",
                    "happy couple garden cafe coffee",
                ]
            candidates = []
            for query in queries:
                response = requests.get(
                    "https://api.pexels.com/v1/search",
                    headers={"Authorization": pexels_key},
                    params={"query": query, "per_page": 80, "orientation": "landscape",
                            "size": "large", "page": random.randint(1, 5)},
                    timeout=30,
                )
                response.raise_for_status()
                photos = response.json().get("photos", [])
                if base.CHANNEL_KEY == "mbb":
                    relevant_terms = ("piano", "orchestra", "concert", "classical", "violin",
                                      "cello", "music", "sheet", "keyboard", "hall")
                    candidates = [
                        photo for photo in photos
                        if photo.get("id") not in used_ids
                        and any(term in (photo.get("alt") or "").lower() for term in relevant_terms)
                    ]
                elif base.CHANNEL_KEY == "starbucks":
                    relevant_terms = ("coffee", "cafe", "espresso", "latte", "cappuccino", "cup", "book", "table", "jazz")
                    candidates = [
                        photo for photo in photos
                        if photo.get("id") not in used_ids
                        and any(term in (photo.get("alt") or "").lower() for term in relevant_terms)
                    ]
                elif base.CHANNEL_KEY == "kpop":
                    relevant_terms = ("guitar", "acoustic", "music", "room", "headphone", "record", "listening", "studio")
                    candidates = [
                        photo for photo in photos
                        if photo.get("id") not in used_ids
                        and any(term in (photo.get("alt") or "").lower() for term in relevant_terms)
                    ]
                elif base.CHANNEL_KEY == "healing":
                    relevant_terms = ("rain", "forest", "nature", "waterfall", "stream", "lake", "river", "mountain", "mist")
                    candidates = [
                        photo for photo in photos
                        if photo.get("id") not in used_ids
                        and any(term in (photo.get("alt") or "").lower() for term in relevant_terms)
                    ]
                else:
                    candidates = [
                        photo for photo in photos
                        if photo.get("id") not in used_ids
                        and "couple" in (photo.get("alt") or "").lower()
                        and any(term in (photo.get("alt") or "").lower()
                                for term in ("cafe", "coffee", "terrace", "sea", "garden", "beach"))
                    ]
                if not candidates and photos:
                    candidates = [photo for photo in photos if photo.get("id") not in used_ids] or photos
                if candidates:
                    break
            if not candidates:
                raise RuntimeError("WAITING_ASSETS: Pexels returned no suitable photos for channel")
            chosen = random.choice(candidates)
            photo_id = int(chosen["id"])
            photo_url = chosen.get("src", {}).get("original") or chosen.get("src", {}).get("large2x")
            if not photo_url:
                raise RuntimeError("WAITING_ASSETS: selected Pexels photo has no downloadable source")
            raw_path = Path(workdir) / f"pexels_{photo_id}.jpg"
            response = requests.get(photo_url, timeout=90, stream=True)
            response.raise_for_status()
            with raw_path.open("wb") as output:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        output.write(chunk)
            if service and base.THUMBNAIL_FOLDER_ID:
                try:
                    base.upload_to_drive(service, str(raw_path), base.THUMBNAIL_FOLDER_ID,
                                         f"used_pexels_{photo_id}.jpg")
                except Exception as exc:
                    base.log(f"   ⚠️ Could not record used thumbnail to Drive: {exc}")
        try:
            with Image.open(raw_path) as image:
                image.verify()
            with Image.open(raw_path) as image:
                if image.width < 1280 or image.height < 720:
                    raise RuntimeError("Pexels thumbnail source must be at least 1280x720")
        except Exception as exc:
            raise RuntimeError("WAITING_ASSETS: Pexels returned an invalid or undersized thumbnail") from exc
        return [str(raw_path)]

    if image_source != "gemini_api":
        service = service or base.get_drive_service()
        items = _bank_list(service, base.THUMBNAIL_FOLDER_ID, base.IMAGE_EXTS, "image/")
        items = [item for item in items if "gemini" in item['name'].lower()]
        if not items:
            raise RuntimeError("WAITING_ASSETS: save an approved Gemini thumbnail export named gemini_* in this channel thumbnail folder")
        chosen = random.choice(items)
        raw_path = Path(workdir) / ("gemini_app_export" + Path(chosen['name']).suffix)
        _bank_download(service, chosen['id'], str(raw_path))
        with Image.open(raw_path) as image:
            image.verify()
        with Image.open(raw_path) as image:
            if image.width < 1280 or image.height < 720:
                raise RuntimeError("Gemini app thumbnail must be at least 1280x720")
        return [str(raw_path)]
    if os.environ.get("PLAYLIST_PAID_API_ENABLED", "false").lower() != "true":
        raise RuntimeError("Paid image generation is disabled")
    raw_path = Path(workdir) / "fresh_gemini_thumbnail.bin"
    generate_thumbnail(_thumbnail_prompt(topic), raw_path)
    try:
        with Image.open(raw_path) as image:
            image.verify()
        with Image.open(raw_path) as image:
            if image.width < 1280 or image.height < 720:
                raise RuntimeError("Generated thumbnail is smaller than 1280x720")
            suffix = ".jpg" if (image.format or "").lower() in {"jpeg", "jpg"} else ".png"
    except Exception as exc:
        raise RuntimeError("Gemini returned an invalid thumbnail image") from exc
    final_path = raw_path.with_suffix(suffix)
    raw_path.replace(final_path)
    return [str(final_path)]


def benchmark_thumbnail(_channel, image_path, output_path, topic, **_kwargs):
    """High-performing Globalmusic layout: close-up couple, text kept below faces."""
    image = base._resize_cover(Image.open(image_path).convert("RGB"), 1280, 720)
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    font_path = base.ensure_font()
    if _channel == "globalmusic":
        # A restrained bottom gradient keeps faces unobstructed and the title readable on mobile.
        pixels = overlay.load()
        for y in range(300, 720):
            alpha = int(165 * ((y - 300) / 420) ** 1.35)
            for x in range(1280):
                pixels[x, y] = (7, 15, 24, alpha)
        brand_font = ImageFont.truetype(font_path, 26)
        title_size = 92
        title_font = ImageFont.truetype(font_path, title_size)
        while draw.textlength("LOVE SONGS", font=title_font) > 700 and title_size > 64:
            title_size -= 2
            title_font = ImageFont.truetype(font_path, title_size)
        sub_font = ImageFont.truetype(font_path, 28)
        draw.rounded_rectangle((56, 48, 300, 94), radius=18,
                               fill=(10, 22, 34, 185), outline=(234, 197, 130, 220), width=2)
        draw.text((75, 56), "CAFE ROMANTIC", font=brand_font, fill=(255, 255, 255, 245))
        draw.text((58, 468), "LOVE SONGS", font=title_font, fill=(255, 255, 255, 255),
                  stroke_width=3, stroke_fill=(0, 0, 0, 180))
        draw.rounded_rectangle((60, 592, 400, 644), radius=18, fill=(216, 168, 91, 235))
        draw.text((82, 602), "FRENCH  ×  JAPANESE", font=sub_font, fill=(19, 28, 39, 255))
    elif _channel == "mbb":
        # Premium classical editorial treatment: preserve the instrument/photo as hero,
        # place a dark left-side gradient behind concise ivory/gold typography.
        pixels = overlay.load()
        for x in range(0, 790):
            alpha = int(205 * (1 - x / 790) ** 0.72)
            for y in range(720):
                pixels[x, y] = (12, 13, 18, alpha)
        serif_path = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
        if not os.path.isfile(serif_path):
            serif_path = font_path
        brand_font = ImageFont.truetype(serif_path, 28)
        title_size = 100
        title_font = ImageFont.truetype(serif_path, title_size)
        while draw.textlength("CLASSICAL", font=title_font) > 700 and title_size > 70:
            title_size -= 2
            title_font = ImageFont.truetype(serif_path, title_size)
        sub_font = ImageFont.truetype(serif_path, 25)
        small_font = ImageFont.truetype(font_path, 22)
        draw.rounded_rectangle((58, 58, 270, 105), radius=5,
                               fill=(22, 23, 28, 205), outline=(202, 169, 104, 235), width=2)
        draw.text((78, 67), "CAFE MOZART", font=brand_font, fill=(246, 231, 194, 255))
        draw.line((62, 165, 650, 165), fill=(202, 169, 104, 235), width=3)
        draw.text((58, 220), "CLASSICAL", font=title_font, fill=(255, 249, 235, 255),
                  stroke_width=2, stroke_fill=(12, 13, 18, 180))
        draw.text((62, 365), "MASTERPIECES", font=sub_font, fill=(226, 195, 130, 255))
        draw.line((62, 420, 590, 420), fill=(202, 169, 104, 210), width=2)
        draw.text((62, 455), "MOZART  •  BACH  •  BEETHOVEN", font=small_font,
                  fill=(255, 249, 235, 245))
        draw.text((62, 505), "PIANO  •  STRINGS  •  ORCHESTRA", font=small_font,
                  fill=(228, 224, 214, 235))
    elif _channel == "starbucks":
        pixels = overlay.load()
        for y in range(300, 720):
            alpha = int(170 * ((y - 300) / 420) ** 1.3)
            for x in range(1280):
                pixels[x, y] = (18, 12, 8, alpha)
        brand_font = ImageFont.truetype(font_path, 26)
        title_size = 90
        title_font = ImageFont.truetype(font_path, title_size)
        while draw.textlength("COFFEE & JAZZ", font=title_font) > 750 and title_size > 60:
            title_size -= 2
            title_font = ImageFont.truetype(font_path, title_size)
        sub_font = ImageFont.truetype(font_path, 28)
        draw.rounded_rectangle((56, 48, 380, 94), radius=18,
                               fill=(25, 18, 12, 195), outline=(212, 160, 86, 230), width=2)
        draw.text((75, 56), "CAFE STARBUCKS VIBES", font=brand_font, fill=(255, 248, 235, 245))
        draw.text((58, 470), "COFFEE & JAZZ", font=title_font, fill=(255, 255, 255, 255),
                  stroke_width=3, stroke_fill=(15, 10, 5, 200))
        draw.rounded_rectangle((60, 592, 450, 644), radius=18, fill=(196, 138, 62, 235))
        draw.text((82, 602), "SMOOTH ACOUSTIC SESSIONS", font=sub_font, fill=(22, 14, 8, 255))
    elif _channel == "kpop":
        pixels = overlay.load()
        for y in range(300, 720):
            alpha = int(165 * ((y - 300) / 420) ** 1.35)
            for x in range(1280):
                pixels[x, y] = (15, 18, 26, alpha)
        brand_font = ImageFont.truetype(font_path, 26)
        title_size = 90
        title_font = ImageFont.truetype(font_path, title_size)
        while draw.textlength("K-POP ACOUSTIC", font=title_font) > 750 and title_size > 60:
            title_size -= 2
            title_font = ImageFont.truetype(font_path, title_size)
        sub_font = ImageFont.truetype(font_path, 28)
        draw.rounded_rectangle((56, 48, 280, 94), radius=18,
                               fill=(18, 22, 32, 190), outline=(138, 172, 228, 225), width=2)
        draw.text((75, 56), "CAFE K-POP", font=brand_font, fill=(255, 255, 255, 245))
        draw.text((58, 470), "K-POP ACOUSTIC", font=title_font, fill=(255, 255, 255, 255),
                  stroke_width=3, stroke_fill=(10, 12, 18, 190))
        draw.rounded_rectangle((60, 592, 420, 644), radius=18, fill=(108, 148, 212, 235))
        draw.text((82, 602), "CHILL & SWEET COVERS", font=sub_font, fill=(15, 20, 30, 255))
    elif _channel == "healing":
        pixels = overlay.load()
        for y in range(320, 720):
            alpha = int(160 * ((y - 320) / 400) ** 1.3)
            for x in range(1280):
                pixels[x, y] = (8, 20, 18, alpha)
        brand_font = ImageFont.truetype(font_path, 26)
        title_size = 90
        title_font = ImageFont.truetype(font_path, title_size)
        while draw.textlength("DEEP RELAXATION", font=title_font) > 750 and title_size > 60:
            title_size -= 2
            title_font = ImageFont.truetype(font_path, title_size)
        sub_font = ImageFont.truetype(font_path, 28)
        draw.rounded_rectangle((56, 48, 280, 94), radius=18,
                               fill=(12, 25, 22, 190), outline=(110, 195, 160, 220), width=2)
        draw.text((75, 56), "CAFE HEALING", font=brand_font, fill=(255, 255, 255, 245))
        draw.text((58, 470), "DEEP RELAXATION", font=title_font, fill=(255, 255, 255, 255),
                  stroke_width=3, stroke_fill=(5, 15, 12, 190))
        draw.rounded_rectangle((60, 592, 440, 644), radius=18, fill=(90, 175, 140, 235))
        draw.text((82, 602), "RAIN & NATURE AMBIENCE", font=sub_font, fill=(10, 25, 20, 255))
    else:
        size = 200
        title_font = ImageFont.truetype(font_path, size)
        while draw.textlength("PLAYLIST", font=title_font) > 1088:
            size -= 2
            title_font = ImageFont.truetype(font_path, size)
        draw.text((644, 216), "PLAYLIST", anchor="mm", font=title_font,
                  fill=(0, 0, 0, 160), stroke_width=4)
        draw.text((640, 210), "PLAYLIST", anchor="mm", font=title_font,
                  fill="white", stroke_width=1, stroke_fill=(40, 30, 30, 130))
    composed = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    return base._save_thumbnail_capped(composed, output_path)


def make_intro_video(image_path, audio_path, out_path):
    fps = max(6, min(12, int(os.environ.get("PLAYLIST_VIDEO_FPS", "8"))))
    preset = os.environ.get("PLAYLIST_VIDEO_PRESET", "veryfast")
    if preset not in {"ultrafast", "superfast", "veryfast"}:
        preset = "veryfast"
    vf=("[0:v]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,"
        f"zoompan=z='1+min(on,47)*0.000375':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps={fps},"
        "fade=t=in:st=0:d=1,drawbox=x=0:y=625:w=iw:h=95:color=black@0.30:t=fill[bg];"
        f"[1:a]aformat=channel_layouts=mono,showwaves=s=1152x56:mode=cline:rate={fps}:colors=white:scale=sqrt[wave];"
        "[bg][wave]overlay=64:646:shortest=1,format=yuv420p[v]")
    base.run_ffmpeg(["ffmpeg","-y","-loop","1","-framerate",str(fps),"-i",image_path,"-i",audio_path,
                    "-filter_complex",vf,"-map","[v]","-map","1:a","-c:v","libx264","-preset",preset,
                    "-tune","stillimage","-crf","22","-threads","2","-c:a","aac","-b:a","192k",
                    "-movflags","+faststart","-shortest",out_path])


def build_fresh_healing(_service, _theme, output_path):
    return base.build_playlist_audio(None, generate_fresh_tracks(), output_path)


def select_music(service, folder_id, exts, mime_prefix):
    source = os.environ.get("PLAYLIST_MUSIC_SOURCE", "approved_bank")
    if base.CHANNEL_KEY == "mbb" or source == "mbb_public_domain":
        return generate_fresh_tracks()
    if source in {"owner_library", "owner_drive"} and base.CHANNEL_KEY in {"kpop", "starbucks", "globalmusic"}:
        try:
            from playlist_owner_drive_library import select_library_tracks
            service = service or base.get_drive_service()
            chosen_rows, _state = select_library_tracks(
                service=service,
                channel=base.CHANNEL_KEY,
                workdir=base.WORKDIR,
                download=_bank_download,
                duration_fn=base.get_duration,
            )
            result = []
            for row in chosen_rows:
                file_id = f"owner-drive:{row['md5']}"
                _generated_paths[file_id] = row["path"]
                result.append({"id": file_id, "name": row["name"], "duration": row["duration"]})
            Path(base.WORKDIR, "owner_audio_selection.json").write_text(
                json.dumps([{key: row[key] for key in ("name", "md5", "duration")} for row in chosen_rows],
                           ensure_ascii=False, indent=2), encoding="utf-8")
            return result
        except Exception as exc:
            base.log(f"   ⚠️ owner_library selection failed ({exc}); falling back...")
            if source == "owner_drive" and base.CHANNEL_KEY == "globalmusic":
                pass
            else:
                source = "owner_local"
    if source == "owner_drive" and base.CHANNEL_KEY == "globalmusic":
        from playlist_owner_library import select_owner_tracks
        service = service or base.get_drive_service()
        manifest_rows = service.files().list(
            q=f"'{folder_id}' in parents and name = 'approved.json' and trashed = false",
            fields="files(id,name,mimeType,size)", pageSize=10,
        ).execute().get("files", [])
        if len(manifest_rows) != 1:
            raise RuntimeError(
                f"WAITING_OWNER_LIBRARY: expected one private approved.json in Globalmusic Drive folder; found {len(manifest_rows)}"
            )
        work_root = Path(base.WORKDIR)
        audio_root = work_root / "owner_drive_audio"
        if audio_root.exists():
            shutil.rmtree(audio_root)
        audio_root.mkdir(parents=True, exist_ok=True)
        manifest_path = work_root / "owner_drive_approved.json"
        _bank_download(service, manifest_rows[0]["id"], str(manifest_path))
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_data.get("version") != 1 or not isinstance(manifest_data.get("tracks"), list):
            raise RuntimeError("WAITING_OWNER_LIBRARY: unsupported Drive owner manifest")
        audio_items = _bank_list(service, folder_id, exts, mime_prefix)
        by_name = {}
        for item in audio_items:
            by_name.setdefault(item.get("name", ""), []).append(item)
        staged = 0
        for entry in manifest_data["tracks"]:
            if (entry.get("channel") != "globalmusic" or entry.get("approved") is not True
                    or entry.get("genre") != "romantic_acoustic"
                    or entry.get("rights") != "owner_paid_suno"):
                continue
            name = entry.get("file", "")
            if not isinstance(name, str) or Path(name).name != name:
                raise RuntimeError("WAITING_OWNER_LIBRARY: unsafe audio filename in private Drive manifest")
            candidates = by_name.get(name, [])
            matched = False
            for candidate in candidates:
                destination = audio_root / name
                _bank_download(service, candidate["id"], str(destination))
                digest = hashlib.sha256(destination.read_bytes()).hexdigest()
                if digest == str(entry.get("sha256", "")).lower():
                    matched = True
                    staged += 1
                    break
                destination.unlink(missing_ok=True)
            if not matched:
                raise RuntimeError(f"WAITING_OWNER_LIBRARY: Drive audio missing or SHA-256 mismatch: {name}")
        if staged < 20:
            raise RuntimeError(f"WAITING_OWNER_LIBRARY: only {staged} reviewed audio tracks staged; expected at least 20")
        chosen = select_owner_tracks(base.CHANNEL_KEY, audio_root, manifest_path, base.get_duration)
        result = []
        for row in chosen:
            file_id = f"owner-local:{row['sha256']}"
            _generated_paths[file_id] = row["path"]
            result.append({"id": file_id, "name": row["name"], "duration": row["duration"]})
        Path(base.WORKDIR, "owner_audio_selection.json").write_text(
            json.dumps([{key: row[key] for key in ("name", "sha256", "duration",
                      "language", "genre", "rights")} for row in chosen],
                      ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"OWNER_DRIVE_LIBRARY_READY staged={staged} selected={len(chosen)} "
            f"minutes={sum(row['duration'] for row in chosen)/60:.1f}",
            flush=True,
        )
        return result
    if source == "owner_local" and base.CHANNEL_KEY in {"globalmusic", "kpop", "starbucks"}:
        from playlist_owner_library import select_owner_tracks
        root = Path(os.environ.get("PLAYLIST_OWNER_AUDIO_ROOT",
                                   str(Path(__file__).resolve().parents[1] / "data" / "playlist-owner-music" / "audio")))
        manifest = Path(os.environ.get("PLAYLIST_OWNER_MANIFEST",
                                       str(Path(__file__).resolve().parents[1] / "data" / "playlist-owner-music" / "approved.json")))
        if manifest.is_file() and root.is_dir():
            chosen = select_owner_tracks(base.CHANNEL_KEY, root, manifest,
                                         base.get_duration)
            result = []
            for row in chosen:
                file_id = f"owner-local:{row['sha256']}"
                _generated_paths[file_id] = row["path"]
                result.append({"id": file_id, "name": row["name"],
                               "duration": row["duration"]})
            Path(base.WORKDIR, "owner_audio_selection.json").write_text(
                json.dumps([{key: row[key] for key in ("name", "sha256", "duration",
                          "language", "genre", "rights")} for row in chosen],
                          ensure_ascii=False, indent=2), encoding="utf-8")
            return result
        elif base.CHANNEL_KEY == "starbucks":
            base.log("   ⚠️ local manifest not found for starbucks; falling back to Drive bank")
            tracks = _bank_list(service, folder_id, exts, mime_prefix)
            from playlist_language_policy import select_bank_tracks
            return select_bank_tracks(tracks, base.CHANNEL_KEY)
        else:
            raise RuntimeError(f"WAITING_OWNER_LIBRARY: private reviewed manifest missing for {base.CHANNEL_KEY}")
    if source == "owner_local" and base.CHANNEL_KEY == "mbb":
        # MBB is the one playlist whose approved source is explicitly
        # public-domain performance audio rather than the owner's Suno bank.
        return generate_fresh_tracks()
    if source == "lyria_api":
        if os.environ.get("PLAYLIST_PAID_API_ENABLED", "false").lower() != "true":
            raise RuntimeError("Paid music generation is disabled")
        return generate_fresh_tracks()
    if base.CHANNEL_KEY in {'globalmusic', 'kpop'}:
        raise RuntimeError('WAITING_FRESH_COMPOSITIONS: owner requires newly composed music; Drive bank reuse is disabled')
    tracks = _bank_list(service, folder_id, exts, mime_prefix)
    from playlist_language_policy import select_bank_tracks
    return select_bank_tracks(tracks, base.CHANNEL_KEY)


def build_hybrid_healing(service, theme, output_path):
    tracks = select_music(service, base.MUSIC_SOURCE_FOLDER_ID, base.AUDIO_EXTS, "audio/")
    return base.build_playlist_audio(service, tracks, output_path)


base.GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
base.pick_auto_topic = pick_topic
base.list_folder_files = select_music
base.download_drive_file = copy_generated
base.filter_tracks_by_language = lambda tracks, _keyword: tracks
base.generate_caption = lambda topic: topic
base.build_healing_theme_audio = build_hybrid_healing
base.fetch_healing_photo = lambda theme, workdir: fresh_image(theme, workdir)[0]
base.build_ai_images = fresh_image
base.generate_youtube_title_description = metadata
base.pick_duration_target = lambda: (50 * 60, 70 * 60)
base.make_channel_thumbnail = benchmark_thumbnail
base.make_static_video = make_intro_video
base.HEALING_THEME_DURATION_SEC = {theme: (50 * 60, 70 * 60) for theme in base.HEALING_THEME_DURATION_SEC}

if __name__ == "__main__":
    base.main()
