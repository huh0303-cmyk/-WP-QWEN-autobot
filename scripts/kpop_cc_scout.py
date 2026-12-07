#!/usr/bin/env python3
"""K-pop CC 소스 탐색 (블랙핑크·GD·BTS). 검색만 하고 다운로드·발행 없음.

- YouTube 검색 videoLicense=creativeCommon + videos.list status.license=creativeCommon 둘 다 확인.
- 아티스트 이름이 제목/설명에 실제로 들어간 영상만, 조회수 순.
- 방송사·뮤비·직캠·재업로드 표시는 'risk' 로 표시(제외하지 않고 보여줌 — 판단용).
결과: artifacts/kpop-cc/candidates.json, summary.md
"""
import json, os, re, sys
from pathlib import Path
import requests

OUT = Path("artifacts/kpop-cc"); OUT.mkdir(parents=True, exist_ok=True)
API = "https://www.googleapis.com/youtube/v3"
ARTISTS = {
    "BLACKPINK": ["블랙핑크", "BLACKPINK", "제니 JENNIE", "지수 JISOO", "로제 ROSE", "리사 LISA",
                  "제니 공항패션", "블랙핑크 꿀템", "제니 애정템"],
    "GD": ["지드래곤", "G-DRAGON", "GD 공항패션", "지드래곤 패션"],
    "BTS": ["방탄소년단", "BTS", "BTS 공항패션", "방탄 꿀템", "뷔 V", "정국 JUNGKOOK", "지민 JIMIN"],
}
MATCH = {
    "BLACKPINK": re.compile(r"블랙핑크|blackpink|제니|jennie|지수|jisoo|로제|ros[eé]|리사|lisa", re.I),
    "GD": re.compile(r"지드래곤|g-?dragon|\bGD\b|권지용", re.I),
    "BTS": re.compile(r"방탄|\bBTS\b|정국|jungkook|지민|jimin|\b뷔\b|\bV\b|슈가|suga|진\b|jin\b|RM\b|제이홉|j-hope", re.I),
}
RISK = re.compile(r"(KBS|MBC|SBS|JTBC|tvN|Mnet|엠넷|EBS|YTN|1theK|뮤직비디오|M/?V\b|\bMV\b|직캠|fancam|무대|"
                  r"full ver|풀버전|재업|reupload|다시보기|cover|커버|reaction|리액션|노래방|karaoke|lyrics|가사)", re.I)


def log(s): print(s, flush=True)


def get(path, params):
    last = None
    for k in (os.getenv("YOUTUBE_API_KEY", ""), os.getenv("GOOGLE_API_KEY", "")):
        if not k.strip():
            continue
        r = requests.get(f"{API}/{path}", params={**params, "key": k.strip()}, timeout=30)
        if r.ok:
            return r.json()
        last = f"{r.status_code} {r.text[:200]}"
    raise RuntimeError(f"YouTube API 실패: {last}")


def main():
    found = {}
    for artist, qs in ARTISTS.items():
        for q in qs:
            d = get("search", {"part": "snippet", "q": q, "type": "video", "videoLicense": "creativeCommon",
                               "order": "viewCount", "maxResults": 25})
            for it in d.get("items", []):
                found.setdefault(it["id"]["videoId"], (artist, q))
            log(f"SEARCH {artist} / {q}: {len(d.get('items', []))}")
    rows, ids = [], list(found)
    for i in range(0, len(ids), 50):
        d = get("videos", {"part": "snippet,status,statistics,contentDetails", "id": ",".join(ids[i:i + 50])})
        for v in d.get("items", []):
            sn, st = v["snippet"], v["status"]
            artist, q = found[v["id"]]
            text = sn["title"] + " " + sn.get("description", "")[:600] + " " + " ".join(sn.get("tags", [])[:30])
            rows.append({
                "artist": artist, "query": q, "video_id": v["id"],
                "url": f"https://www.youtube.com/watch?v={v['id']}", "title": sn["title"],
                "channel": sn["channelTitle"], "published": sn["publishedAt"][:10],
                "license": st.get("license"), "views": int(v.get("statistics", {}).get("viewCount", 0)),
                "duration": v["contentDetails"].get("duration"),
                "artist_named": bool(MATCH[artist].search(text)),
                "risk": ",".join(sorted(set(m.group(0) for m in RISK.finditer(sn["title"] + " " + sn["channelTitle"])))),
            })
    rows.sort(key=lambda r: -r["views"])
    (OUT / "candidates.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# K-pop CC 후보 (조회수순, 라이선스=creativeCommon 확인)", ""]
    for artist in ARTISTS:
        ok = [r for r in rows if r["artist"] == artist and r["license"] == "creativeCommon" and r["artist_named"]]
        lines.append(f"## {artist} — CC + 이름 일치 {len(ok)}개 (위험표시 없음 {sum(1 for r in ok if not r['risk'])}개)")
        for r in ok[:15]:
            lines.append(f"- {r['views']:,} | {r['title'][:70]} | {r['channel']} | {r['url']} | risk={r['risk'] or '-'}")
        lines.append("")
    (OUT / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log("FAILED: " + str(e)); sys.exit(1)
