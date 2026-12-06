#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""서울저널 연예 뉴스 쇼츠 1편을 만들어 YouTube에 PRIVATE으로 올린다.

정치 쇼츠 파이프라인(seoul_journal_shorts_pipeline.py)의 TTS·자막·렌더·업로드 검증을
그대로 재사용하고, 기사 선정·대본·사진만 연예용으로 바꾼다.

법·정책 안전 규칙 (2026-12-06, 총장 요청 "연예인 쇼츠" 세팅 시 확정)
- 방송·예능·뮤직비디오 클립, 기사 사진, 캡처는 쓰지 않는다. 사진은 Wikimedia Commons에서
  재사용 라이선스(CC BY / CC BY-SA / CC0 / 퍼블릭도메인 / KOGL 1유형)가 확인된 파일만 쓰고
  출처를 설명란에 남긴다. (저작권법, YouTube 재사용 콘텐츠 정책)
- 연예인 얼굴·목소리를 AI로 합성하지 않는다. 내레이션은 일반 TTS 음성이며 설명란에 표시한다.
- 연예인 사진 옆에 상품·제휴 링크를 붙이지 않는다. 유명인 초상·성명을 광고에 쓰는 것은
  부정경쟁방지법(퍼블리시티) 위반 소지가 있다.
- 열애·이혼·루머·폭로·수사·소송·사망 등 사생활/형사 사안은 자동 제작 대상에서 뺀다.
  (명예훼손·사생활 침해 위험이 크고 사람 검수 없이 다루면 안 됨)
- 기사에 없는 사실을 만들지 않고, 출처 기사 링크를 남긴다. 비공개 업로드 후 사람 검수.
"""
import json, os, re, sys, time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seoul_journal_shorts_pipeline as sjp  # noqa: E402
import requests  # noqa: E402
from bs4 import BeautifulSoup  # noqa: E402
from PIL import Image  # noqa: E402

KST = timezone(timedelta(hours=9))
OUT = Path.cwd() / "artifacts" / "seoul-journal-celebrity-short"
OUT.mkdir(parents=True, exist_ok=True)
sjp.OUT = OUT  # every reused helper writes into the celebrity artifact folder

FEEDS = [
    ("연합뉴스 연예", "https://www.yna.co.kr/rss/entertainment.xml"),
]
WIKI_UA = sjp.UA_WIKIMEDIA
COMMONS = "https://commons.wikimedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"
MAX_AGE_HOURS = 48
MIN_PHOTOS = 2      # 본인 단독 사진 최소 장수
SCENES = 5          # 렌더 최소 장면 수 (모자라면 자체 제작 정보 카드로 채움)

# 사생활·형사·비극 사안은 자동 제작 금지 (사람이 판단해야 함)
BLOCK_WORDS = (
    "열애", "결별", "이혼", "파경", "불륜", "루머", "지라시", "의혹", "폭로", "사생활", "논란", "해명",
    "학폭", "마약", "음주", "도박", "사망", "별세", "숨져", "숨진", "부고", "빈소", "극단", "자살",
    "투병", "성폭", "성추행", "성범죄", "고소", "피소", "혐의", "구속", "기소", "수사", "재판", "소송",
    "갑질", "탈세", "병역", "사과문", "사과", "성희롱", "저격", "악플", "임신", "출산", "건강 이상", "응급",
    "취소", "연기돼", "하차", "중단", "탈퇴", "해체", "계약 해지", "분쟁", "법적", "전속계약", "피해",
)
# 공식 활동·성과 중심 소식을 우선
PREFER_WORDS = (
    "컴백", "신곡", "앨범", "음원", "차트", "1위", "콘서트", "투어", "월드투어", "팬미팅", "데뷔",
    "드라마", "영화", "개봉", "관객", "흥행", "시청률", "캐스팅", "출연", "주연", "예능", "시상식",
    "수상", "대상", "빌보드", "뮤지컬", "공연", "넷플릭스", "OTT", "방송", "첫 방송", "공개",
)
ENTERTAINMENT_DESC = re.compile(
    r"가수|배우|그룹|아이돌|보이그룹|걸그룹|밴드|래퍼|방송인|코미디언|개그맨|개그우먼|모델|"
    r"singer|actor|actress|boy band|girl group|band|rapper|entertainer|comedian|idol|musician|television personality",
    re.I,
)
GROUP_DESC = re.compile(r"그룹|밴드|듀오|boy band|girl group|band|duo|musical group", re.I)
ALLOWED_LICENSE = re.compile(r"^(cc[- ]by(-sa)?[- ]?[0-9. ]*|cc0|public domain|pd\b.*|kogl type 1)", re.I)

session = requests.Session()


def log(msg):
    print(msg, flush=True)


def wiki_get(url, params, attempts=4):
    last = None
    for i in range(attempts):
        try:
            r = session.get(url, params=params, headers=WIKI_UA, timeout=30)
            if r.status_code == 429:
                time.sleep(5 * (i + 1))
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException as exc:
            last = exc
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"Wikimedia request failed: {type(last).__name__ if last else 'HTTP 429'}")


# ───────────────────────── 1. 기사 후보 ─────────────────────────
def feed_items():
    rows = []
    now = datetime.now(timezone.utc)
    for label, url in FEEDS:
        try:
            r = sjp.get_with_retries(url, timeout=30, attempts=3)
            root = ET.fromstring(r.content)
        except Exception as exc:
            log(f"FEED_FAILED {label}: {type(exc).__name__}")
            continue
        for item in root.iter("item"):
            title = " ".join((item.findtext("title") or "").split())
            link = (item.findtext("link") or "").strip()
            try:
                published = parsedate_to_datetime(item.findtext("pubDate") or "")
            except Exception:
                published = None
            if not title or not link:
                continue
            if published and now - published > timedelta(hours=MAX_AGE_HOURS):
                continue
            rows.append({"title": title, "url": link, "feed": label,
                         "published": published.isoformat() if published else ""})
    return rows


def classify(row):
    t = row["title"]
    blocked = [w for w in BLOCK_WORDS if w in t]
    if blocked:
        return None, "blocked:" + ",".join(blocked)
    if "[포토]" in t or "포토" in t[:4] or "[영상]" in t:
        return None, "photo_or_video_only"
    score = sum(2 for w in PREFER_WORDS if w in t)
    return score, "ok"


def already_uploaded_urls():
    """Read recent Seoul Journal upload descriptions so a story is never remade."""
    cid = os.getenv("YOUTUBE_OAUTH_CLIENT_ID", "").strip()
    secret = os.getenv("YOUTUBE_OAUTH_CLIENT_SECRET", "").strip()
    refresh = os.getenv("SEOUL_JOURNAL_YOUTUBE_OAUTH_REFRESH_TOKEN", "").strip()
    if not all([cid, secret, refresh]):
        return set()
    try:
        tok = requests.post("https://oauth2.googleapis.com/token", data={
            "client_id": cid, "client_secret": secret, "refresh_token": refresh,
            "grant_type": "refresh_token"}, timeout=30).json()["access_token"]
        h = {"Authorization": "Bearer " + tok}
        ch = requests.get("https://www.googleapis.com/youtube/v3/channels", params={
            "part": "contentDetails", "mine": "true"}, headers=h, timeout=30).json()
        uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        ids = [x["contentDetails"]["videoId"] for x in requests.get(
            "https://www.googleapis.com/youtube/v3/playlistItems", params={
                "part": "contentDetails", "playlistId": uploads, "maxResults": 50},
            headers=h, timeout=30).json().get("items", [])]
        if not ids:
            return set()
        vids = requests.get("https://www.googleapis.com/youtube/v3/videos", params={
            "part": "snippet", "id": ",".join(ids)}, headers=h, timeout=30).json().get("items", [])
        return {u for v in vids for u in re.findall(r"https?://\S+", v["snippet"].get("description", ""))}
    except Exception as exc:
        log(f"DEDUPE_READ_SKIPPED {type(exc).__name__}")
        return set()


# ───────────────────────── 2. 인물 확인 (Wikidata) ─────────────────────────
def title_name_candidates(title):
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)|[\"'“”‘’…·,!?:]", " ", title)
    toks = []
    for tok in re.findall(r"[가-힣A-Za-z0-9&]+", t):
        tok = re.sub(r"(은|는|이|가|을|를|의|와|과|도|에|에서|로|으로|까지|부터|측|씨)$", "", tok)
        if 2 <= len(tok) <= 12 and tok not in PREFER_WORDS and tok not in toks:
            toks.append(tok)
    return toks[:8]


def wikidata_entertainer(name):
    data = wiki_get(WIKIDATA, {"action": "wbsearchentities", "search": name, "language": "ko",
                               "uselang": "ko", "type": "item", "limit": 7, "format": "json"})
    for hit in data.get("search", []):
        label = hit.get("label", "")
        if label.replace(" ", "").casefold() != name.replace(" ", "").casefold():
            continue
        if not ENTERTAINMENT_DESC.search(hit.get("description", "")):
            continue
        ent = wiki_get(WIKIDATA, {"action": "wbgetentities", "ids": hit["id"], "props": "claims|labels|aliases",
                                  "languages": "ko|en", "format": "json"})["entities"][hit["id"]]
        claims = ent.get("claims", {})
        def first(prop):
            try:
                return claims[prop][0]["mainsnak"]["datavalue"]["value"]
            except Exception:
                return None
        return {"ko": name, "qid": hit["id"], "description": hit.get("description", ""),
                "en": ent.get("labels", {}).get("en", {}).get("value", ""),
                "commons_category": first("P373"), "p18": first("P18"),
                "aliases": sorted({a["value"] for lang in ("ko", "en") for a in ent.get("aliases", {}).get(lang, [])}
                                  | {v["value"] for v in ent.get("labels", {}).values()})}
    return None


# ───────────────────────── 3. 사진 (Commons, 라이선스 확인) ─────────────────────────
def category_files(category, depth=1):
    titles, cats = [], [category]
    seen = set()
    while cats and len(titles) < 60:
        cat = cats.pop(0)
        if cat in seen:
            continue
        seen.add(cat)
        data = wiki_get(COMMONS, {"action": "query", "list": "categorymembers", "cmtitle": "Category:" + cat,
                                  "cmtype": "file|subcat", "cmlimit": 100, "format": "json"})
        for m in data.get("query", {}).get("categorymembers", []):
            if m["ns"] == 6:
                titles.append(m["title"])
            elif m["ns"] == 14 and depth > 0 and len(seen) < 6:
                cats.append(m["title"].split(":", 1)[1])
        depth -= 1
    return titles


def commons_depicts(titles):
    """file title -> set of Wikidata QIDs in its 'depicts' (P180) structured data, or None if absent."""
    out = {}
    for i in range(0, len(titles), 50):
        chunk = titles[i:i + 50]
        pages = wiki_get(COMMONS, {"action": "query", "titles": "|".join(chunk), "format": "json"}).get("query", {}).get("pages", {})
        mids = {"M" + str(pg["pageid"]): pg["title"] for pg in pages.values() if pg.get("pageid")}
        if not mids:
            continue
        ents = wiki_get(COMMONS, {"action": "wbgetentities", "ids": "|".join(mids), "props": "claims", "format": "json"}).get("entities", {})
        for mid, ent in ents.items():
            stmts = (ent.get("statements") or ent.get("claims") or {}) if isinstance(ent, dict) else {}
            vals = set()
            for st in stmts.get("P180", []) if isinstance(stmts, dict) else []:
                try:
                    vals.add(st["mainsnak"]["datavalue"]["value"]["id"])
                except Exception:
                    pass
            out[mids.get(mid, "")] = vals or None
    return out


def fetch_licensed_photos(person):
    titles = []
    if person.get("p18"):
        titles.append("File:" + person["p18"])
    if person.get("commons_category"):
        titles += category_files(person["commons_category"])
    titles = list(dict.fromkeys(titles))
    # 개인(배우·가수)은 본인 단독 사진만 쓴다. 출연진 단체 사진을 쓰면 화면이 다른 사람을
    # 비추면서 그 사람을 주인공처럼 보이게 만든다(오인·초상 문제).
    # 1순위: Commons 구조화 데이터 depicts(P180)가 본인 한 명뿐인 파일
    # 2순위: depicts가 없으면 파일명에 본인 이름/별칭이 있고 단체 표시가 없는 파일
    is_group = bool(GROUP_DESC.search(person.get("description", "")))
    titles = [t for t in titles if not any(w in t for w in BLOCK_WORDS)]
    if not is_group:
        p18 = "File:" + person["p18"] if person.get("p18") else ""
        keys = set()
        for alias in person.get("aliases", []) + [person.get("en", ""), person.get("commons_category", "") or ""]:
            latin = re.sub(r"[^a-z]", "", alias.casefold())
            if len(latin) >= 4:
                keys.add(latin)
            hangul = re.sub(r"[^가-힣]", "", alias)
            if len(hangul) >= 2:
                keys.add(hangul)
        depicts = commons_depicts(titles)
        kept = []
        for t in titles:
            d = depicts.get(t)
            if t == p18 or d == {person["qid"]}:
                kept.append(t)
            elif d is None:
                norm = re.sub(r"[^a-z가-힣]", "", t.casefold())
                if any(k in norm for k in keys) and not re.search(r"cast|members|press conference|with |and |&|, |·", t, re.I):
                    kept.append(t)
        titles = kept
    # 같은 행사 연속 컷(…01.jpg, …02.jpg)은 2장까지만: 같은 장면 반복 방지
    per_event, varied = {}, []
    for t in titles:
        event = re.sub(r"[\s_\-(]*\d{1,3}\)?\.(jpe?g|png)$", "", t, flags=re.I).casefold()
        per_event[event] = per_event.get(event, 0) + 1
        if per_event[event] <= 2:
            varied.append(t)
    titles = varied[:50]
    photos, sources, hashes = [], [], set()
    for i in range(0, len(titles), 20):
        data = wiki_get(COMMONS, {"action": "query", "titles": "|".join(titles[i:i + 20]), "prop": "imageinfo",
                                  "iiprop": "url|extmetadata|mime|size", "iiurlwidth": 1400, "format": "json"})
        for page in data.get("query", {}).get("pages", {}).values():
            info = (page.get("imageinfo") or [{}])[0]
            ext = info.get("extmetadata", {})
            title = page.get("title", "")
            if info.get("mime") not in ("image/jpeg", "image/png"):
                continue
            if any(w in title.casefold() for w in ("logo", "signature", "poster", "album cover", "screenshot", "캡처")):
                continue
            lic = ext.get("LicenseShortName", {}).get("value", "").strip()
            if not ALLOWED_LICENSE.match(lic) or re.search(r"-nc|-nd|non-free|fair use", lic, re.I):
                continue
            if int(info.get("height", 0)) < 700:
                continue
            url = info.get("thumburl") or info.get("url")
            try:
                r = session.get(url, headers=WIKI_UA, timeout=40)
                r.raise_for_status()
                im = Image.open(BytesIO(r.content)).convert("RGB")
            except Exception as exc:
                log(f"PHOTO_SKIPPED {title}: {type(exc).__name__}")
                continue
            import hashlib
            digest = hashlib.sha256(im.resize((64, 64)).tobytes()).hexdigest()
            if digest in hashes:
                continue
            hashes.add(digest)
            target = OUT / f"source-photo-{len(photos):02d}.jpg"
            im.save(target, quality=90)
            photos.append(target)
            text = lambda k: BeautifulSoup(ext.get(k, {}).get("value", "") or "", "html.parser").get_text(" ", strip=True)
            sources.append({
                "figure": person["ko"], "wikidata": person["qid"], "title": title,
                "description_url": info.get("descriptionurl"), "license": lic,
                "license_url": ext.get("LicenseUrl", {}).get("value", ""),
                "artist": text("Artist"), "credit_url": "",
                "visual_description": (text("ImageDescription") or text("ObjectName"))[:500],
                "categories": ext.get("Categories", {}).get("value", "")[:500],
                "attribution_required": True,  # 연예 사진은 라이선스와 무관하게 항상 출처 표기
                "sha256": hashlib.sha256(r.content).hexdigest(),
                "usage_note": "자료사진; 기사 속 현장 사진 아님",
            })
            if len(photos) >= 8:
                break
        if len(photos) >= 8:
            break
    return photos, sources


def make_info_cards(meta, person, row, start_index, needed):
    """본인 사진이 5장 미만이면 기사 사실만 담은 자체 제작 카드로 장면을 채운다(권리 문제 없음)."""
    font = sjp._font
    from PIL import ImageDraw
    import textwrap, hashlib
    published = row.get("published", "")[:10]
    texts = [
        ("오늘의 연예 브리핑", meta.get("headline", "")),
        (person["ko"], person.get("description", "")),
        ("기사 핵심", meta.get("youtube_title", "")),
        ("출처", f"{row['feed']} {published}".strip()),
        ("여러분의 생각은?", meta.get("poll_question", "")),
    ]
    palettes = [((28, 12, 48), (255, 214, 64)), ((8, 24, 52), (0, 226, 255)), ((36, 18, 22), (255, 190, 90)),
                ((10, 34, 40), (120, 255, 200)), ((22, 14, 46), (255, 120, 190))]
    cards, sources = [], []
    for k in range(needed):
        label, body = texts[k % len(texts)]
        bg, hi = palettes[k % len(palettes)]
        im = Image.new("RGB", (1080, 1920), bg)
        d = ImageDraw.Draw(im)
        for y in range(1920):  # 은은한 세로 그라데이션
            shade = int(30 * y / 1920)
            d.line([(0, y), (1080, y)], fill=tuple(min(255, c + shade) for c in bg))
        d.rounded_rectangle((90, 430, 990, 1130), radius=40, outline=hi, width=6)
        d.text((540, 520), label, font=font(64), fill=hi, anchor="mm")
        y = 640
        for line in textwrap.wrap(body, width=11)[:5]:
            d.text((540, y), line, font=font(70), fill=(255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
            y += 96
        target = OUT / f"source-photo-{start_index + k:02d}.jpg"
        im.save(target, quality=92)
        cards.append(target)
        sources.append({"figure": "정보 카드", "title": f"서울저널 자체 제작 정보 카드: {label}",
                        "description_url": "", "license": "서울저널 자체 제작", "license_url": "", "artist": "서울저널",
                        "credit_url": "", "visual_description": f"글자 카드. 제목 '{label}', 내용 '{body}'. 인물 사진 아님.",
                        "categories": "", "attribution_required": False,
                        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "usage_note": "자체 제작 그래픽"})
    return cards, sources


# ───────────────────────── 4. 대본 ─────────────────────────
class SubjectMismatch(RuntimeError):
    pass


def draft(title, body, person):
    import google.generativeai as genai
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY 없음")
    genai.configure(api_key=key)
    prompt = f"""당신은 '서울저널' 연예 뉴스 쇼츠 작가입니다. 아래 기사만 근거로 세로 쇼츠 대본을 씁니다.
주인공: {person['ko']} ({person['description']})
기사 제목: {title}
기사 본문:
{body[:9000]}

[규칙]
1. 첫 문장은 3초 안에 궁금증을 거는 훅. 단, 과장·낚시·허위 금지. 인사로 시작하지 않기.
2. 문장은 짧게(25자 안팎, 최대 40자). 기사 문장을 그대로 베끼지 말고 자기 말로 다시 쓰기.
3. 기사에 있는 사실(작품명, 날짜, 숫자, 공식 발표, 본인 발언)만 쓴다. 기사에 없는 사생활·연애·외모 평가·소문·추측은 절대 쓰지 않는다.
4. 발언은 "~라고 밝혔다"처럼 주체를 붙인다. 소속사 발표는 "소속사에 따르면"으로 쓴다.
5. 상품·쇼핑·구매 유도 문구 금지. 비하·조롱 금지.
6. 마지막 문장은 시청자가 댓글로 답할 가벼운 질문(작품·무대·기대감 관련).
poll_question은 그 질문, poll_options는 서로 다른 선택지 3개(A/B/C, 하나는 '아직 모르겠다' 류).
JSON 객체 하나만 반환:
{{"about_person":true 또는 false (이 기사가 정말 위 주인공 {person['ko']}({person['description']})에 관한 기사인지. 동음이의어·다른 인물이면 false),"headline":"화면용 10~18자 제목","youtube_title":"60자 이내 제목(과장 금지, 인물명 포함)","narration":"450~800자 나레이션","description":"2~3문장 요약","source_note":"기사에서 확인된 사실과 한계","poll_question":"15~28자 질문","poll_options":["18자 이내","18자 이내","18자 이내"]}}"""
    models = [os.getenv("SEOUL_JOURNAL_GEMINI_MODEL", "").strip(), "gemini-2.5-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"]
    errors = []
    for name in dict.fromkeys(m for m in models if m):
        try:
            res = genai.GenerativeModel(name).generate_content(
                prompt, generation_config={"temperature": 0.6, "response_mime_type": "application/json"})
            raw = (res.text or "").strip()
            m = re.search(r"\{.*\}", raw, re.S)
            data = json.loads(m.group(0) if m else raw)
            if data.get("about_person") is not True:
                raise SubjectMismatch(f"{name}: 기사 주인공이 {person['ko']}({person['qid']})가 아님")
            narration = str(data.get("narration", "")).strip()
            q = str(data.get("poll_question", "")).strip()
            opts = [str(x).strip() for x in data.get("poll_options", []) if str(x).strip()]
            ok_poll = 10 <= len(q) <= 32 and len(opts) == 3 and len(set(opts)) == 3 and all(2 <= len(x) <= 22 for x in opts)
            banned = [w for w in ("열애", "루머", "의혹", "구매", "쿠팡", "링크", "할인") if w in narration and w not in body]
            if len(narration) >= 380 and ok_poll and not banned and person["ko"] in (narration + data.get("youtube_title", "")):
                data.update(narration=narration, poll_question=q, poll_options=opts)
                log(f"WRITER_ENGINE=gemini model={name} narration_chars={len(narration)}")
                return data
            errors.append(f"{name}:len={len(narration)}:poll={ok_poll}:banned={banned}")
        except SubjectMismatch:
            raise
        except Exception as exc:
            errors.append(f"{name}:{type(exc).__name__}")
        time.sleep(2)
    raise RuntimeError("Gemini 대본 실패: " + ", ".join(errors))


# ───────────────────────── 5. 연예용 화면 스타일 ─────────────────────────
sjp.SHORT_STYLES = [
    {"name": "ent_01_spotlight", "bg": (24, 10, 40), "highlight": (255, 214, 64), "accent": (230, 40, 120), "badge": "연예 브리핑"},
    {"name": "ent_02_stage", "bg": (8, 22, 48), "highlight": (0, 226, 255), "accent": (236, 35, 80), "badge": "스타 소식"},
    {"name": "ent_03_screen", "bg": (30, 20, 20), "highlight": (255, 200, 90), "accent": (200, 30, 50), "badge": "K-컬처"},
    {"name": "ent_04_chart", "bg": (10, 30, 40), "highlight": (120, 255, 200), "accent": (0, 150, 200), "badge": "엔터 리포트"},
    {"name": "ent_05_poll", "bg": (20, 14, 44), "highlight": (0, 229, 255), "accent": (221, 27, 120), "badge": "여러분의 선택은?"},
]


def main():
    seen_urls = already_uploaded_urls()
    rows = []
    for row in feed_items():
        score, why = classify(row)
        if score is None or row["url"] in seen_urls:
            log(f"SKIP {why if score is None else 'already_uploaded'}: {row['title']}")
            continue
        rows.append((score, row))
    rows.sort(key=lambda x: -x[0])
    if not rows:
        raise RuntimeError("오늘 자동 제작 가능한 연예 기사가 없습니다(사생활·사건 기사 제외 규칙).")

    chosen = None
    tried_people = set()
    gemini_checks = 0
    for score, row in rows[:10]:
        for name in title_name_candidates(row["title"]):
            try:
                person = wikidata_entertainer(name)
            except Exception as exc:
                log(f"WIKIDATA_SKIPPED {name}: {exc}")
                continue
            if not person or person["qid"] in tried_people or not (person.get("commons_category") or person.get("p18")):
                continue
            tried_people.add(person["qid"])
            try:
                title, body, _img, _html = sjp.extract_generic(row["url"])
            except Exception as exc:
                log(f"ARTICLE_SKIPPED {row['url']}: {exc}")
                break
            if body.count(person["ko"]) < 2:
                log(f"SKIP name appears <2 times in article body: {person['ko']} :: {row['title']}")
                continue
            photos, sources = fetch_licensed_photos(person)
            log(f"CANDIDATE {person['ko']} ({person['qid']}) photos={len(photos)} :: {row['title']}")
            if len(photos) < MIN_PHOTOS:
                for p in photos:
                    p.unlink(missing_ok=True)
                continue
            if gemini_checks >= 3:
                break
            gemini_checks += 1
            try:
                meta = draft(title if len(title) >= 8 else row["title"], body, person)
            except SubjectMismatch as exc:
                log(f"SKIP {exc}")
                for p in photos:
                    p.unlink(missing_ok=True)
                continue
            chosen = (row, person, photos, sources, title if len(title) >= 8 else row["title"], meta)
            break
        if chosen:
            break
    if not chosen:
        raise RuntimeError(f"라이선스 확인된 본인 단독 사진 {MIN_PHOTOS}장 이상이고 본인 기사로 확인된 연예 기사를 찾지 못해 제작을 멈춥니다.")
    row, person, photos, sources, title, meta = chosen
    if len(photos) < SCENES:
        cards, card_sources = make_info_cards(meta, person, row, len(photos), SCENES - len(photos))
        log(f"INFO_CARDS_ADDED {len(cards)} (person photos={len(photos)})")
        photos, sources = photos + cards, sources + card_sources
    (OUT / "photo-sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")
    meta.update({
        "source_title": title, "source_url": row["url"], "source_feed": row["feed"],
        "source_published": row["published"], "content_scope": "entertainment",
        "principal_figures": [person["ko"]], "principal_wikidata": person["qid"],
        "photo_sources": sources, "youtube_category_id": "24",
        "youtube_tags": ["서울저널", "연예뉴스", person["ko"], "K컬처", "Shorts"],
        "hashtag_line": f"#Shorts #서울저널 #연예뉴스 #{person['ko'].replace(' ', '')}",
        "extra_description_lines": ["", "※ 사진은 기사 속 현장 사진이 아닌 재사용 허가된 자료사진입니다. 음성은 AI 내레이션입니다.",
                                    "※ 본 영상은 상품 광고·협찬이 아닙니다."],
    })
    (OUT / "package.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (OUT / "narration.txt").write_text(meta["narration"], encoding="utf-8")
    log("SCRIPT_READY: " + meta["youtube_title"])

    audio = sjp.tts(meta["narration"])
    video = sjp.render(meta["headline"], photos[0], audio, photos=photos,
                       poll_question=meta["poll_question"], poll_options=meta["poll_options"])
    log("VIDEO_RENDERED: " + str(video))
    if os.getenv("VERIFY_ONLY", "").strip().casefold() == "true":
        result = {"upload_skipped": True, "privacy": "not_uploaded", "reason": "verify_only"}
    else:
        result = sjp.upload_private(video, meta, row["url"])
    (OUT / "upload_receipt.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    log("RESULT: " + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log("FAILED: " + str(e))
        sys.exit(1)
