"""소재 찾기: 네이버 정치면(안 열리면 뉴스 RSS) + 공식·방송 채널 영상 검색 + 영상 안 발언 위치 찾기."""
import html
import json
import re
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

from core import ytdlp, video_id

OFFICIAL = ["NATV", "국회방송", "KTV", "KNN", "청와대", "대통령", "더불어민주당", "국민의힘", "델리민주",
            "국회", "조국혁신당", "개혁신당", "이재명", "김민석", "정청래", "장동혁"]
SLOTS = {
    "① 대통령": ["이재명 대통령 발언"],
    "② 여권": ["김민석 발언", "정청래 발언"],
    "③ 야권": ["장동혁 발언", "국민의힘 원내대표 기자간담회"],
    "④ 국회·행정": ["국회 인사청문회 질의 답변"],
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def headlines(limit=20):
    """(출처, [(제목, 링크)])"""
    try:
        page = fetch("https://news.naver.com/section/100")
        found = re.findall(r'<a href="(https://n\.news\.naver\.com/[^"]+)"[^>]*class="sa_text_title[^"]*"[^>]*>\s*'
                           r'<strong class="sa_text_strong">(.*?)</strong>', page, re.S)
        items = [(html.unescape(re.sub(r"<[^>]+>", "", t)).strip(), u) for u, t in found]
        if items:
            return "네이버 뉴스 정치면", items[:limit]
    except OSError:
        pass
    rss = fetch("https://news.google.com/rss/search?hl=ko&gl=KR&ceid=KR:ko&q="
                + urllib.parse.quote("국회 OR 대통령 OR 정당 when:1d"))
    items = [(i.findtext("title", ""), i.findtext("link", "")) for i in ET.fromstring(rss).iter("item")]
    return "뉴스 RSS(네이버 대체)", items[:limit]


def spoken_date(title):
    """제목의 (26.12.13.) 형식에서 발언일 추정. 없으면 빈 값(직접 확인)."""
    m = re.search(r"(?<!\d)(20)?(2\d)\.\s?(\d{1,2})\.\s?(\d{1,2})(?!\d)", title)
    if not m:
        return ""
    try:
        return date(2000 + int(m[2]), int(m[3]), int(m[4])).isoformat()
    except ValueError:
        return ""


PRESS = ["JTBC", "MBC", "SBS", "KBS", "YTN", "연합뉴스", "채널A", "MBN", "TV조선", "TV CHOSUN"]
KO = ["--extractor-args", "youtube:lang=ko"]  # 제목이 영어로 번역되지 않게


def search_videos(query, days=2, limit=4):
    """최근 영상. 공식 채널 우선, 모자라면 방송사 현장영상. 게시일은 영상별로 다시 확인한다."""
    rows = {}
    for sp in ("EgQIAhAB", "EgQIAxAB"):  # 오늘, 이번 주
        url = ("https://www.youtube.com/results?search_query=" + urllib.parse.quote(query) + "&sp=" + sp)
        out = ytdlp(*KO, "--flat-playlist", "--playlist-end", "30", "--print",
                    "%(id)s\t%(channel)s\t%(duration)s\t%(title)s", url, timeout=120)
        for line in out.splitlines():
            if line.count("\t") >= 3:
                row = line.split("\t", 3)
                rows.setdefault(row[0], row)
    official = [r for r in rows.values() if any(k in r[1] for k in OFFICIAL)]
    press = [r for r in rows.values() if r not in official and any(k in r[1] for k in PRESS)]
    since = (date.today() - timedelta(days=days)).strftime("%Y%m%d")
    results, checked = [], 0
    for vid, channel, dur, title in official + press:
        if len(results) >= limit or checked >= limit * 4:
            break
        checked += 1
        try:
            up = ytdlp("--skip-download", "--print", "%(upload_date)s", "--",
                       f"https://www.youtube.com/watch?v={vid}", timeout=60).strip()
        except Exception:
            continue
        if up < since or any(r["title"] == title for r in results):
            continue
        results.append({"url": f"https://www.youtube.com/watch?v={vid}", "channel": channel, "title": title,
                        "official": any(k in channel for k in OFFICIAL), "duration": dur,
                        "upload_date": f"{up[:4]}-{up[4:6]}-{up[6:]}", "speech_date": spoken_date(title)})
    return results


def subtitle_lines(url):
    """YouTube 자동 자막 [(초, 글)] — 발언 위치를 찾는 용도이며 최종 자막은 아니다."""
    vid = video_id(url)
    with tempfile.TemporaryDirectory() as tmp:
        ytdlp("--skip-download", "--write-auto-subs", "--write-subs", "--sub-langs", "ko", "--sub-format", "json3",
              "-o", str(Path(tmp) / "s.%(ext)s"), "--", f"https://www.youtube.com/watch?v={vid}", timeout=240)
        files = list(Path(tmp).glob("*.json3"))
        if not files:
            raise RuntimeError("이 영상에는 한국어 자막이 없어 구간을 직접 지정해야 합니다")
        data = json.loads(files[0].read_text(encoding="utf-8"))
    lines = []
    for ev in data.get("events", []):
        text = "".join(s.get("utf8", "") for s in ev.get("segs", [])).replace("\n", " ").strip()
        if text:
            lines.append((round(ev["tStartMs"] / 1000, 1), text))
    return lines


def find_in(lines, words, context=3, limit=12):
    keys = [w for w in re.split(r"[,\s]+", words) if w]
    hits, last = [], -10
    for i, (_, text) in enumerate(lines):
        if i - last > context and any(k in text for k in keys):
            block = lines[max(0, i - 1): i + context + 1]
            hits.append({"start": block[0][0], "end": block[-1][0] + 4, "text": " ".join(t for _, t in block)})
            last = i
        if len(hits) >= limit:
            break
    return hits


def morning_report():
    src, items = headlines()
    out = [f"# 서울저널 아침 소재 {date.today().isoformat()}", "", f"## 기사 ({src})"]
    out += [f"- {t} — {u}" for t, u in items]
    for slot, queries in SLOTS.items():
        out += ["", f"## {slot}"]
        found = []
        for q in queries:
            try:
                found += search_videos(q)
            except Exception as e:
                out.append(f"- 검색 실패({q}): {str(e)[:150]}")
        out += [f"- [{v['upload_date']} 게시 / 발언일 {v['speech_date'] or '확인 필요'}] {v['channel']} · "
                f"{'' if v['official'] else '(방송사) '}{v['title']} — {v['url']}" for v in found]
        if not found:
            out.append("- 최근 2일 영상을 검색에서 찾지 못했습니다 → 공식 채널을 직접 확인")
    return "\n".join(out) + "\n"
