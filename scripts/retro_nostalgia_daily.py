#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RETRO_USA1 daily nostalgia short (70s/80s Korea, USA, Japan) — free-only.

Pipeline: pick theme -> public-domain footage (Internet Archive, PD/CC0 only)
-> English narration (Gemini free chain, template fallback) -> edge-tts voice
(6 voices, 3 male + 3 female, never the same voice two days in a row)
-> ffmpeg render + subtitles + thumbnail -> YouTube PRIVATE upload + receipt.

No paid API is used. Everything is stateless except the receipt file.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
KST = dt.timezone(dt.timedelta(hours=9))
CHANNEL_ID = "UCwh49EokdWFJqYFE_zA6XDQ"  # RETRO_USA1
RECEIPT_DIR = ROOT / "data" / "retro_nostalgia" / "receipts"
IA_SEARCH = "https://archive.org/advancedsearch.php"
IA_META = "https://archive.org/metadata"
UA = {"User-Agent": "retro-usa1-nostalgia/1.0 (public-domain footage; contact: owner)"}

# ---- voices: same approved pool as scripts/voice_rotation.py (3 male + 3 female)
VOICES = [
    ("en-US-GuyNeural", "Guy", "male"),
    ("en-US-ChristopherNeural", "Christopher", "male"),
    ("en-US-EricNeural", "Eric", "male"),
    ("en-US-AriaNeural", "Aria", "female"),
    ("en-US-JennyNeural", "Jenny", "female"),
    ("en-US-MichelleNeural", "Michelle", "female"),
]
VOICE_BASE_DATE = dt.date(2026, 12, 5)


def voice_for(day: dt.date):
    """Deterministic random voice per day; never equals the previous day's voice."""
    prev = None
    d = VOICE_BASE_DATE
    chosen = None
    while True:
        rng = random.Random(f"retro-usa1-voice-{d.isoformat()}")
        pool = [v for v in VOICES if v[0] != prev]
        chosen = rng.choice(pool)
        prev = chosen[0]
        if d >= day:
            return chosen
        d += dt.timedelta(days=1)


# ---- themes: (id, country, era, headline subject, archive queries, grounding seed)
THEMES = [
    ("us_cars", "USA", "1970s", "big American cars", ["automobile 1970s", "car dealership 1970s", "highway traffic cars"],
     "Long, heavy sedans and station wagons with wide hoods and chrome, family road trips, drive-ins and gas stations."),
    ("us_diner", "USA", "1970s", "the neighborhood diner", ["diner restaurant 1970s", "soda fountain", "hamburger restaurant"],
     "Counter stools, jukeboxes, milkshakes, coffee refilled without asking, the same waitress who knew your order."),
    ("us_school", "USA", "1970s", "elementary school days", ["elementary school classroom", "school children 1970s", "school bus children"],
     "Chalkboards, film projectors rolling into the room, lunch trays, recess games and school buses."),
    ("us_tv", "USA", "1970s", "the living-room television", ["television 1970s family", "television set living room", "tv commercial 1970s"],
     "A single TV in the living room, rabbit-ear antennas, the whole family watching the same show at the same hour."),
    ("us_records", "USA", "1970s", "the record store", ["record store vinyl", "phonograph records teenagers", "teenagers music dance 1970s"],
     "Flipping through vinyl bins, listening booths, a new album carried home under your arm."),
    ("us_mcd", "USA", "1980s", "fast-food and the golden arches", ["fast food restaurant 1980s", "hamburger drive-in", "restaurant commercial 1980s"],
     "Birthday parties at burger restaurants, paper hats, playground slides, the first drive-through meals."),
    ("us_mall", "USA", "1980s", "the shopping mall", ["shopping mall 1980s", "department store shoppers", "arcade video games"],
     "Fountains and escalators, arcades with quarters in your pocket, Saturday afternoons spent walking the mall."),
    ("us_street", "USA", "1970s", "an American main street", ["small town main street", "american street scene 1970s", "downtown street pedestrians"],
     "Storefront signs, corner shops, neighbors on porches and evenings that ended when the streetlights came on."),
    ("us_kitchen", "USA", "1970s", "the family kitchen", ["kitchen appliances 1970s", "housewife kitchen", "family dinner table"],
     "Avocado-green appliances, casseroles, a rotary phone on the wall and dinner at six sharp."),
    ("us_pageant", "USA", "1970s", "the beauty pageant stage", ["beauty pageant", "miss america pageant", "fashion show 1970s"],
     "Sashes, sequins and applause, the whole country tuning in to see the crown placed."),
    ("us_space", "USA", "1970s", "looking up at the space age", ["space shuttle", "nasa launch crowd", "astronaut children"],
     "Families on lawn chairs watching launches, kids wearing paper astronaut helmets, the sky as a promise."),
    ("us_telephone", "USA", "1970s", "the family telephone", ["telephone 1970s", "telephone operator", "pay phone"],
     "One phone in the hallway, a long curly cord, and the whole house hearing your side of the call."),
    ("us_cityscape", "USA", "1980s", "city streets after dark", ["new york city 1980s", "city street night neon", "times square"],
     "Neon signs, yellow cabs, steam from the street and a city that never seemed to sleep."),
    ("kr_seoul", "Korea", "1970s", "Seoul streets", ["seoul korea 1970s", "seoul street scene", "korea city 1970s"],
     "Trams and buses, hand-painted signs, a city rebuilding itself at remarkable speed."),
    ("kr_school", "Korea", "1970s", "Korean schoolchildren", ["korean school children", "korea elementary school", "korea students uniform"],
     "School uniforms, big classes, morning exercises on a dusty playground."),
    ("kr_market", "Korea", "1970s", "the traditional market", ["korea market vendors", "korean marketplace", "korea village market"],
     "Vendors calling out prices, baskets stacked high, the smell of food drifting across the lanes."),
    ("kr_tv", "Korea", "1980s", "black-and-white television arrives", ["korea television", "korean family home", "korea 1980s"],
     "A neighborhood gathering around the one TV set in the village, evening broadcasts as a shared event."),
    ("kr_countryside", "Korea", "1970s", "the Korean countryside", ["korea farmers rice", "korean village", "korea countryside"],
     "Rice fields, thatched and tiled roofs, children walking home along dirt roads."),
    ("jp_tokyo", "Japan", "1970s", "Tokyo in motion", ["tokyo japan 1970s", "tokyo street scene", "japan city 1970s"],
     "Crowded crossings, bullet trains, bright department-store signs and a country speeding forward."),
    ("jp_school", "Japan", "1970s", "Japanese school days", ["japanese school children", "japan elementary school", "japan students"],
     "Uniforms, school lunches served in the classroom, cleaning time together after class."),
    ("jp_trains", "Japan", "1970s", "trains and stations", ["japan train station", "shinkansen", "japanese railway"],
     "Platforms packed at rush hour, station vendors, the steady rhythm of rails."),
    ("jp_home", "Japan", "1980s", "the Japanese living room", ["japanese home family", "japan electronics television", "japan consumer 1980s"],
     "Low tables, new electronics, the whole family sharing one room and one show."),
    ("jp_festival", "Japan", "1970s", "summer festival evenings", ["japan festival", "japanese festival dance", "japan lantern festival"],
     "Paper lanterns, drum rhythms, summer evenings in light cotton robes."),
    ("us_family_road", "USA", "1970s", "the family road trip", ["family vacation automobile", "road trip highway", "motel vacation"],
     "Paper maps unfolded on the dashboard, roadside signs, kids asking if we were there yet."),
    ("us_teens", "USA", "1980s", "teenage hangouts", ["teenagers 1980s", "teenagers roller skating", "teen dance party"],
     "Roller rinks, mixtapes, phone calls stretched across the house and nights that felt endless."),
]


def log(msg: str) -> None:
    print(msg, flush=True)


# ----------------------------------------------------------------- footage
def ia_search(query: str, rows: int = 40):
    q = (f'({query}) AND mediatype:(movies) AND '
         f'(licenseurl:(*publicdomain*) OR collection:(prelinger) OR collection:(nasa))')
    params = {"q": q, "rows": rows, "output": "json", "sort[]": "downloads desc",
              "fl[]": ["identifier", "title", "year", "licenseurl", "description", "collection"]}
    for attempt in range(3):
        try:
            r = requests.get(IA_SEARCH, params=params, headers=UA, timeout=40)
            r.raise_for_status()
            docs = r.json().get("response", {}).get("docs")
            if docs is not None:
                return docs
        except Exception as exc:  # noqa: BLE001
            log(f"   archive.org search retry {attempt + 1}: {exc}")
        time.sleep(4 * (attempt + 1))
    return []


def _as_list(v):
    return v if isinstance(v, list) else ([v] if v else [])


def is_public_domain(doc) -> bool:
    lic = (doc.get("licenseurl") or "")
    if isinstance(lic, list):
        lic = " ".join(lic)
    colls = [c.lower() for c in _as_list(doc.get("collection"))]
    return "publicdomain" in lic or "prelinger" in colls or "nasa" in colls


def year_ok(doc, lo=1955, hi=1995) -> bool:
    try:
        y = int(str(doc.get("year") or "").strip()[:4])
    except ValueError:
        return True  # unknown year: accept, relevance already searched
    return lo <= y <= hi


def best_file(files):
    cands = [f for f in files if f.get("name", "").lower().endswith(".mp4")
             and (f.get("format", "").lower() in ("h.264", "mpeg4", "512kb mpeg4", "h.264 hd"))]
    if not cands:
        cands = [f for f in files if f.get("name", "").lower().endswith((".mp4", ".ogv", ".mpeg"))]
    cands = [f for f in cands if 0 < int(f.get("size") or 0) < 250 * 1024 * 1024]
    if not cands:
        return None
    cands.sort(key=lambda f: int(f.get("size") or 0))
    return cands[len(cands) // 2]["name"] if len(cands) > 2 else cands[-1]["name"]


def download(url: str, out: Path, cap_mb: int = 250) -> bool:
    try:
        with requests.get(url, stream=True, headers=UA, timeout=120) as r:
            r.raise_for_status()
            got = 0
            with open(out, "wb") as fh:
                for chunk in r.iter_content(1 << 16):
                    got += len(chunk)
                    if got > cap_mb * 1024 * 1024:
                        return False
                    fh.write(chunk)
        return out.stat().st_size > 100_000
    except Exception as exc:  # noqa: BLE001
        log(f"   download failed: {exc}")
        return False


def probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def gather_clips(theme, day_index: int, work: Path, want: int = 3):
    """Return list of dicts(path, identifier, title, url). Cycle offset keeps days different."""
    _, _, _, _, queries, _ = theme[0], theme[1], theme[2], theme[3], theme[4], theme[5]
    seen, found = set(), []
    pool = []
    for q in queries + ["1970s everyday life", "1980s everyday life"]:
        for doc in ia_search(q):
            ident = doc.get("identifier")
            if ident in seen or not is_public_domain(doc) or not year_ok(doc):
                continue
            seen.add(ident)
            pool.append(doc)
        if len(pool) >= 25:
            break
    if not pool:
        return []
    rng = random.Random(f"retro-pool-{theme[0]}-{day_index}")
    rng.shuffle(pool)
    for doc in pool:
        if len(found) >= want:
            break
        ident = doc["identifier"]
        try:
            meta = requests.get(f"{IA_META}/{ident}", headers=UA, timeout=40).json()
        except Exception:  # noqa: BLE001
            continue
        name = best_file(meta.get("files", []))
        if not name:
            continue
        dest = work / f"src_{len(found)}.mp4"
        log(f"   downloading {ident}/{name}")
        if not download(f"https://archive.org/download/{ident}/{requests.utils.quote(name)}", dest):
            continue
        if probe_duration(dest) < 8:
            continue
        found.append({"path": dest, "identifier": ident, "title": doc.get("title") or ident,
                      "url": f"https://archive.org/details/{ident}",
                      "description": re.sub(r"<[^>]+>", " ", str(_as_list(doc.get("description"))[:1]))[:400]})
    return found


# ----------------------------------------------------------------- script
def gemini_script(theme, clips):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    tid, country, era, subject, _, seed = theme
    src = "; ".join(c["title"] for c in clips)[:300]
    prompt = (
        "Write a short, warm documentary narration in English for a nostalgia video on a channel called RETRO_USA1.\n"
        f"Subject: {subject} — {country}, {era}.\n"
        f"Grounding notes (general, safe): {seed}\n"
        f"Archive footage titles shown on screen (do not claim details beyond what is plausible): {src}\n"
        "Rules: 120-150 words, 9-11 short sentences, calm anchor/documentary tone, evoke memory and the senses "
        "(sounds, smells, small routines), end with a gentle line inviting viewers to share their own memory in the comments. "
        "Do NOT invent specific statistics, dates, names or prices. Do NOT claim a specific year. "
        "No headings, no lists, no emojis, no stage directions. Output narration text only."
    )
    for model in ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"temperature": 0.8, "maxOutputTokens": 600}},
                timeout=60)
            if r.status_code != 200:
                log(f"   gemini {model}: HTTP {r.status_code}")
                continue
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            text = re.sub(r"[*#_`]", "", text)
            if 70 <= len(text.split()) <= 220:
                return text
        except Exception as exc:  # noqa: BLE001
            log(f"   gemini {model} error: {exc}")
    return None


def template_script(theme):
    _, country, era, subject, _, seed = theme
    place = {"USA": "across America", "Korea": "in Korea", "Japan": "in Japan"}[country]
    return (
        f"Do you remember {subject}? Take a moment and picture it. "
        f"{seed} "
        f"This is how everyday life looked {place} in the {era}. "
        "Things moved a little slower then, and the small moments carried more weight. "
        "Nobody was filming it for later, yet somehow we kept it all. "
        "These pictures come from real archival film, saved so we could look back. "
        "Some of you may recognize a street, a sound, or a feeling. "
        "Others may simply feel curious about the way it was. "
        "Either way, we hope this little reel brought something back. "
        "Tell us in the comments what you remember most."
    )


def split_sentences(text: str):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


# ----------------------------------------------------------------- TTS
async def _tts_one(text, voice, rate, pitch, out):
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    await comm.save(str(out))


def synth(sentences, voice, gender, work: Path):
    pitch = "-4Hz" if gender == "male" else "-2Hz"
    rate = "-8%"
    parts, srt, t = [], [], 0.0
    for i, s in enumerate(sentences):
        mp3 = work / f"s{i:02d}.mp3"
        for attempt in range(4):
            try:
                asyncio.run(_tts_one(s, voice, rate, pitch, mp3))
                if mp3.exists() and mp3.stat().st_size > 1000:
                    break
            except Exception as exc:  # noqa: BLE001
                log(f"   tts retry {attempt + 1}: {exc}")
                time.sleep(2 * (attempt + 1))
        else:
            raise RuntimeError("edge-tts failed for sentence: " + s[:40])
        d = probe_duration(mp3)
        srt.append((t, t + d, s))
        t += d + 0.35
        parts.append(mp3)
    # concat with 0.35s pauses
    sil = work / "sil.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", "0.35", "-q:a", "9", str(sil)], check=True)
    lst = work / "concat.txt"
    with open(lst, "w") as fh:
        for p in parts:
            fh.write(f"file '{p}'\nfile '{sil}'\n")
    narr = work / "narration.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-ar", "44100", "-ac", "2", "-b:a", "160k", str(narr)], check=True)
    return narr, srt


def fmt(t):
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def write_srt(srt, path: Path):
    with open(path, "w", encoding="utf-8") as fh:
        for i, (a, b, s) in enumerate(srt, 1):
            fh.write(f"{i}\n{fmt(a)} --> {fmt(b)}\n{s}\n\n")


# ----------------------------------------------------------------- render
VF = ("scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:black,"
      "setsar=1,fps=30,eq=contrast=1.05:saturation=0.92,noise=alls=6:allf=t,vignette=PI/5,format=yuv420p")


def render(clips, narr: Path, srt: Path, total: float, out: Path, work: Path):
    seg = total / max(1, len(clips))
    segs = []
    for i, c in enumerate(clips):
        d = probe_duration(c["path"])
        start = max(0.0, min(d - seg - 1, d * 0.15)) if d > seg + 2 else 0.0
        seg_out = work / f"seg{i}.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        if d < seg:  # loop short clips
            cmd += ["-stream_loop", "-1"]
        cmd += ["-ss", f"{start:.2f}", "-i", str(c["path"]), "-t", f"{seg + 0.4:.2f}", "-an", "-vf", VF,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", str(seg_out)]
        subprocess.run(cmd, check=True)
        segs.append(seg_out)
    lst = work / "segs.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in segs))
    visual = work / "visual.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(visual)], check=True)
    style = "FontName=DejaVu Sans,FontSize=20,Outline=2,Shadow=0,MarginV=36,PrimaryColour=&H00FFFFFF"
    sub_path = str(srt).replace("\\", "/").replace(":", "\\:")
    vf = f"subtitles='{sub_path}':force_style='{style}'"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(visual), "-i", str(narr), "-vf", vf,
           "-map", "0:v", "-map", "1:a", "-af", "afade=t=in:d=0.5,afade=t=out:st=%.2f:d=1.0" % max(0, total - 1),
           "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-map_metadata", "-1", str(out)]
    subprocess.run(cmd, check=True)


def thumbnail(video: Path, title_line: str, out: Path):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    frame = out.with_suffix(".frame.jpg")
    dur = probe_duration(video)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{dur * 0.4:.1f}", "-i", str(video),
                    "-frames:v", "1", str(frame)], check=True)
    img = ImageOps.fit(Image.open(frame).convert("RGB"), (1280, 720))
    grad = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(300, 720):
        gd.line([(0, y), (1280, y)], fill=(0, 0, 0, int(210 * (y - 300) / 420)))
    img = Image.alpha_composite(img.convert("RGBA"), grad).convert("RGB")
    d = ImageDraw.Draw(img)
    font = None
    for name in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "LiberationSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(name, 78)
            break
        except OSError:
            continue
    font = font or ImageFont.load_default()
    words, lines, cur = title_line.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=font) > 1160 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    lines.append(cur)
    y = 700 - 92 * len(lines)
    for ln in lines[:3]:
        d.text((60, y), ln, font=font, fill="#f4e9c8", stroke_width=4, stroke_fill="black")
        y += 92
    img.save(out, quality=90)
    frame.unlink(missing_ok=True)


# ----------------------------------------------------------------- YouTube
def youtube_service():
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    cid = os.environ["YOUTUBE_OAUTH_CLIENT_ID_RETRO_REELS_TIMES"]
    sec = os.environ["YOUTUBE_OAUTH_CLIENT_SECRET_RETRO_REELS_TIMES"]
    ref = os.environ["YOUTUBE_OAUTH_REFRESH_TOKEN_RETRO_REELS_TIMES"]
    last = None
    for scope in ("https://www.googleapis.com/auth/youtube.force-ssl", "https://www.googleapis.com/auth/youtube.upload"):
        creds = Credentials(token=None, refresh_token=ref, token_uri="https://oauth2.googleapis.com/token",
                            client_id=cid, client_secret=sec, scopes=[scope])
        try:
            creds.refresh(Request())
            log(f"   oauth scope ok: {scope.rsplit('/', 1)[-1]}")
            return build("youtube", "v3", credentials=creds), scope.endswith("force-ssl")
        except RefreshError as exc:
            last = exc
    raise RuntimeError(f"YouTube OAuth refresh failed for RETRO_USA1: {last}")


def upload_private(yt, can_read, video: Path, thumb: Path, title, desc, tags):
    from googleapiclient.http import MediaFileUpload
    body = {"snippet": {"title": title[:100], "description": desc[:4900], "tags": tags[:15], "categoryId": "22",
                        "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    log(f"   uploaded video id {vid}")
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
    except Exception as exc:  # noqa: BLE001
        log(f"   thumbnail set failed (non-fatal): {exc}")
    verified = {}
    if can_read:
        item = yt.videos().list(part="status,snippet", id=vid).execute()["items"][0]
        verified = {"privacyStatus": item["status"]["privacyStatus"], "channelId": item["snippet"]["channelId"]}
        if verified["channelId"] != CHANNEL_ID or verified["privacyStatus"] != "private":
            raise RuntimeError(f"Verification mismatch: {verified}")
    return vid, verified


# ----------------------------------------------------------------- main
def main():
    day = dt.datetime.now(KST).date()
    if os.environ.get("EPISODE_DATE"):
        day = dt.date.fromisoformat(os.environ["EPISODE_DATE"])
    force = os.environ.get("FORCE", "").lower() == "true"
    dry = os.environ.get("DRY_RUN", "").lower() == "true"
    RECEIPT_DIR.mkdir(parents=True, exist_ok=True)
    receipt_path = RECEIPT_DIR / f"{day.isoformat()}.json"
    if receipt_path.exists() and not force:
        log(f"Already produced for {day}; skipping (set FORCE=true to redo).")
        return 0
    idx = (day - VOICE_BASE_DATE).days
    theme = THEMES[idx % len(THEMES)]
    cycle = idx // len(THEMES)
    voice_id, voice_name, gender = voice_for(day)
    tid, country, era, subject, _, _ = theme
    log(f"== {day} theme={tid} ({country} {era}: {subject}) voice={voice_name}/{gender}")

    work = Path(os.environ.get("RETRO_WORKDIR", "/tmp/retro_work")) / day.isoformat()
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    clips = gather_clips(theme, idx + cycle * 7, work)
    if not clips:
        raise RuntimeError("No public-domain footage found; nothing published")
    log(f"   clips: {[c['identifier'] for c in clips]}")

    text = gemini_script(theme, clips) or template_script(theme)
    sentences = split_sentences(text)
    narr, srt_entries = synth(sentences, voice_id, gender, work)
    srt = work / "captions.srt"
    write_srt(srt_entries, srt)
    total = min(170.0, probe_duration(narr) + 1.5)
    out = work / "retro.mp4"
    render(clips, narr, srt, total, out, work)

    hook = {
        "USA": f"{subject.capitalize()} — America, {era}",
        "Korea": f"{subject.capitalize()} — Korea, {era}",
        "Japan": f"{subject.capitalize()} — Japan, {era}",
    }[country]
    title = f"Remember {subject}? {country} in the {era} | Vintage Footage"
    thumb = work / "thumb.jpg"
    thumbnail(out, hook, thumb)

    credits = "\n".join(f"- {c['title']} — {c['url']} (public domain / no known copyright restrictions)" for c in clips)
    desc = (f"{text}\n\nArchival footage credits:\n{credits}\n\n"
            f"Narration: AI-generated voice ({voice_name}). Footage is from public-domain archival sources "
            "(Internet Archive). Have a memory to share? Tell us in the comments.\n\n"
            f"#retro #nostalgia #{country.lower()} #{era} #vintage #archivefootage")
    tags = ["retro", "nostalgia", "vintage footage", f"{era}", country.lower(), "archive footage",
            "public domain", subject, "memories", "old days"]

    receipt = {"date": day.isoformat(), "theme": tid, "voice": voice_name, "voice_id": voice_id, "gender": gender,
               "title": title, "duration_sec": round(total, 1),
               "sources": [{"id": c["identifier"], "url": c["url"]} for c in clips]}
    if dry:
        shutil.copy(out, ROOT / "retro_dry_run.mp4")
        log(json.dumps(receipt, indent=1))
        return 0
    yt, can_read = youtube_service()
    vid, verified = upload_private(yt, can_read, out, thumb, title, desc, tags)
    receipt.update({"video_id": vid, "verified": verified, "url": f"https://www.youtube.com/watch?v={vid}",
                    "privacy": "private"})
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=1), encoding="utf-8")
    log(json.dumps(receipt, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
