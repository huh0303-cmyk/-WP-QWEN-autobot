#!/usr/bin/env python3
"""연예인 꿀템 쇼츠 — CC BY 재사용 허용 영상만 찾아 원본 클립을 받는 단계 (발행 없음).

규칙 (2026-12-07, Chairman 승인):
- YouTube 검색에서 videoLicense=creativeCommon 이고 videos.list status.license 도
  creativeCommon 인 영상만 후보로 쓴다. 조회수 많은 순.
- 방송사·뮤직비디오·직캠·재업로드로 보이는 영상은 CC 표시가 있어도 제외한다
  (업로더가 원저작자가 아닐 가능성이 커서 라이선스가 무효일 수 있음).
- 결과: artifacts/celeb-cc-honeytem/candidates.json, source.mp4, source.json
"""
import json, os, re, subprocess, sys
from pathlib import Path
import requests

OUT = Path("artifacts/celeb-cc-honeytem"); OUT.mkdir(parents=True, exist_ok=True)
API = "https://www.googleapis.com/youtube/v3"
QUERIES = ["연예인 꿀템", "연예인 추천템", "연예인 애정템", "셀럽 꿀템", "아이돌 꿀템", "연예인 쇼핑템"]
BLOCK = re.compile(r"(KBS|MBC|SBS|JTBC|tvN|TV ?조선|채널A|MBN|Mnet|엠넷|ENA|EBS|YTN|연합뉴스|1theK|원더케이|"
                   r"뮤직비디오|M/?V\b|\bMV\b|직캠|fancam|무대|full ver|풀버전|재업|reupload|cut\b|클립|다시보기)", re.I)


def log(s): print(s, flush=True)


def keys():
    return [k for k in (os.getenv("YOUTUBE_API_KEY", ""), os.getenv("GOOGLE_API_KEY", "")) if k.strip()]


def get(path, params):
    last = None
    for k in keys():
        r = requests.get(f"{API}/{path}", params={**params, "key": k.strip()}, timeout=30)
        if r.ok:
            return r.json()
        last = f"{r.status_code} {r.text[:200]}"
        log(f"API_KEY_REJECTED {path}: {last}")
    raise RuntimeError(f"YouTube API 호출 실패: {last}")


def iso_seconds(d):
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    return 0 if not m else int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)


def main():
    ids = {}
    for q in QUERIES:
        data = get("search", {"part": "snippet", "q": q, "type": "video", "videoLicense": "creativeCommon",
                              "order": "viewCount", "regionCode": "KR", "relevanceLanguage": "ko", "maxResults": 25})
        for it in data.get("items", []):
            ids.setdefault(it["id"]["videoId"], q)
        log(f"SEARCH {q}: {len(data.get('items', []))}")
    rows = []
    idl = list(ids)
    for i in range(0, len(idl), 50):
        data = get("videos", {"part": "snippet,status,statistics,contentDetails", "id": ",".join(idl[i:i + 50])})
        for v in data.get("items", []):
            sn, st = v["snippet"], v["status"]
            row = {"video_id": v["id"], "url": f"https://www.youtube.com/watch?v={v['id']}",
                   "title": sn["title"], "channel": sn["channelTitle"], "channel_id": sn["channelId"],
                   "published": sn["publishedAt"], "license": st.get("license"),
                   "views": int(v.get("statistics", {}).get("viewCount", 0)),
                   "seconds": iso_seconds(v["contentDetails"].get("duration")),
                   "description": sn.get("description", "")[:1500], "query": ids[v["id"]]}
            reason = ""
            if row["license"] != "creativeCommon":
                reason = "license_not_cc"
            elif BLOCK.search(row["title"] + " " + row["channel"]):
                reason = "broadcast_or_reupload_marker"
            elif row["seconds"] < 30:
                reason = "too_short"
            row["excluded"] = reason
            rows.append(row)
    rows.sort(key=lambda r: -r["views"])
    (OUT / "candidates.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = [r for r in rows if not r["excluded"]]
    log(f"CANDIDATES total={len(rows)} usable={len(ok)}")
    for r in ok[:10]:
        log(f"  {r['views']:>10,}  {r['title'][:60]}  [{r['channel']}]")
    for r in ok[:5]:
        cmd = ["yt-dlp", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b", "--merge-output-format", "mp4",
               "--no-playlist", "-o", str(OUT / "source.%(ext)s"), r["url"]]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if p.returncode == 0 and (OUT / "source.mp4").exists():
            (OUT / "source.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
            log(f"DOWNLOADED {r['url']}")
            return
        log(f"DOWNLOAD_FAILED {r['url']}: {p.stderr[-400:]}")
    log("NO_SOURCE_DOWNLOADED (candidates.json saved)")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log("FAILED: " + str(e)); sys.exit(1)
