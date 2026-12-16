# -*- coding: utf-8 -*-
"""무료 스톡 영상·사진 (Pexels + Pixabay). 상업적 사용 무료 라이선스만.

- 세로(9:16) 영상, 높이 1080px 이상 우선. 없으면 가로 영상을 가운데 잘라 쓴다(품질 점수 낮춤).
- 같은 영상이 한 편 안에서 두 번 나오지 않게 하고, 최근 사용 기록(data/used_stock.json)으로
  다른 편과도 겹치지 않게 한다 (중복·찍어내기 방지).
- 출처(작가, 페이지)는 credits 로 남겨 업로드 문구에 넣을 수 있게 한다.
"""
import json
import random
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .common import DATA, FactoryError, env_key, load_json, save_json

UA = {"User-Agent": "london-ai-shorts-factory/1.0"}
USED = DATA / "used_stock.json"
MIN_H = 1080


def _get_json(url, headers=None, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={**UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # 일시 오류 재시도
            last = e
            time.sleep(2 + i * 3)
    raise FactoryError(f"스톡 검색 실패: {last}")


def _download(url, out: Path):
    if out.exists() and out.stat().st_size > 10000:
        return out
    tmp = out.with_suffix(out.suffix + ".part")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as fh:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            fh.write(b)
    tmp.replace(out)
    return out


def _used():
    try:
        return set(load_json(USED).get("ids", []))
    except Exception:
        return set()


def remember(ids):
    old = []
    try:
        old = load_json(USED).get("ids", [])
    except Exception:
        pass
    keep = (old + [i for i in ids if i not in old])[-3000:]
    save_json(USED, {"ids": keep})


STOP = {"a", "an", "the", "of", "in", "on", "with", "and", "at", "to", "close", "up", "video", "free", "stock", "footage"}


def words(text):
    return {w for w in re.findall(r"[a-z]+", (text or "").lower()) if len(w) > 2 and w not in STOP}


def desc_of(c):
    """영상 내용 설명: Pexels 는 페이지 주소의 제목, Pixabay 는 태그."""
    page = c.get("page") or ""
    slug = page.rstrip("/").rsplit("/", 1)[-1]
    return words(slug.replace("-", " ") + " " + (c.get("tags") or ""))


def relevance(c, query, must=None, avoid=None):
    d = desc_of(c)
    if avoid and d & set(avoid):
        return -99
    if must and not any(any(w.startswith(m) for w in d) for m in must):
        return -99
    q = words(query)
    return sum(1 for w in q if any(x.startswith(w[:5]) for x in d))


def search_videos(query, per=15):
    """후보 목록: {key, src, url, w, h, dur, credit, page, score}"""
    cands = []
    pk = env_key("PEXELS_API_KEY")
    if pk:
        for orient in ("portrait", "landscape"):
            q = urllib.parse.urlencode({"query": query, "per_page": per, "orientation": orient})
            for v in _get_json(f"https://api.pexels.com/videos/search?{q}", {"Authorization": pk}).get("videos", []):
                files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4"
                         and f.get("width") and f.get("height")]
                if not files:
                    continue
                portrait = [f for f in files if f["height"] > f["width"] and f["height"] >= MIN_H]
                pool = portrait or [f for f in files if f["height"] >= 720]
                if not pool:
                    continue
                f = sorted(pool, key=lambda f: (abs(f["height"] - 1920), -f["height"]))[0]
                cands.append({"key": f"pexels_{v['id']}", "src": "pexels", "url": f["link"], "w": f["width"],
                              "h": f["height"], "dur": v.get("duration") or 0,
                              "credit": (v.get("user") or {}).get("name"), "page": v.get("url"),
                              "portrait": f["height"] > f["width"]})
    xk = env_key("PIXABAY_API_KEY", "PIXABAY_KEY")
    if xk:
        q = urllib.parse.urlencode({"key": xk, "q": query, "per_page": max(per, 20), "safesearch": "true"})
        for v in _get_json(f"https://pixabay.com/api/videos/?{q}").get("hits", []):
            best = None
            for size in ("large", "medium"):
                s = (v.get("videos") or {}).get(size) or {}
                if s.get("url") and s.get("width") and s.get("height") and s["height"] >= 720:
                    if best is None or s["height"] > best["height"]:
                        best = s
            if best:
                cands.append({"key": f"pixabay_{v['id']}", "src": "pixabay", "url": best["url"], "w": best["width"],
                              "h": best["height"], "dur": v.get("duration") or 0, "credit": v.get("user"),
                              "page": v.get("pageURL"), "portrait": best["height"] > best["width"],
                              "tags": v.get("tags", "")})
    if not pk and not xk:
        raise FactoryError("PEXELS_API_KEY / PIXABAY_API_KEY 가 없습니다 (.env 확인).")
    for c in cands:
        c["score"] = (3 if c["portrait"] else 0) + (1 if max(c["w"], c["h"]) >= 1920 else 0) + \
                     (1 if 4 <= (c["dur"] or 0) <= 30 else 0)
    return cands


def search_photos(query, per=20):
    cands = []
    pk = env_key("PEXELS_API_KEY")
    if pk:
        q = urllib.parse.urlencode({"query": query, "per_page": per, "orientation": "portrait"})
        for p in _get_json(f"https://api.pexels.com/v1/search?{q}", {"Authorization": pk}).get("photos", []):
            cands.append({"key": f"pexelsimg_{p['id']}", "src": "pexels", "url": p["src"].get("large2x") or p["src"]["original"],
                          "credit": p.get("photographer"), "page": p.get("url"), "score": 1})
    xk = env_key("PIXABAY_API_KEY", "PIXABAY_KEY")
    if xk:
        q = urllib.parse.urlencode({"key": xk, "q": query, "per_page": per, "image_type": "photo",
                                    "orientation": "vertical", "min_height": 1600, "safesearch": "true"})
        for p in _get_json(f"https://pixabay.com/api/?{q}").get("hits", []):
            cands.append({"key": f"pixabayimg_{p['id']}", "src": "pixabay", "url": p.get("largeImageURL"),
                          "credit": p.get("user"), "page": p.get("pageURL"), "score": 1, "tags": p.get("tags", "")})
    return [c for c in cands if c.get("url")]


GLOBAL_AVOID = ["goldfish", "fish", "aquarium", "dog", "cat", "puppy", "kitten", "halloween", "zombie", "blood",
                "gun", "weapon", "smoking", "cigarette", "beer", "wine", "alcohol", "bikini", "lingerie"]


def pick_clip(queries, dest: Path, taken: set, prefer="video", seed=None, must=None, avoid=None,
              allow_animals=False):
    """장면 하나에 맞는 클립 1개. queries 를 순서대로 시도, 겹치지 않고 내용이 맞는 가장 좋은 후보.
    must: 영상 설명(제목·태그)에 꼭 있어야 할 영어 단어(앞부분 일치) 중 하나. avoid: 나오면 안 되는 단어."""
    rnd = random.Random(seed)
    used = _used()
    animal_words = {"goldfish", "fish", "aquarium", "dog", "cat", "puppy", "kitten"}
    avoid = list(avoid or []) + [w for w in GLOBAL_AVOID if not allow_animals or w not in animal_words]
    dest.mkdir(parents=True, exist_ok=True)
    for q in queries:
        cands = search_videos(q) if prefer == "video" else []
        cands = [c for c in cands if c["key"] not in taken]
        for c in cands:
            c["rel"] = relevance(c, q, must, avoid)
        cands = [c for c in cands if c["rel"] >= 1]   # 제목·태그가 검색어와 하나도 안 맞으면 버림
        for c in cands:
            c["score"] += 2 * c["rel"]
        fresh = [c for c in cands if c["key"] not in used]
        pool = fresh or cands
        if pool:
            top = max(c["score"] for c in pool)
            best = [c for c in pool if c["score"] >= top - 1]
            rnd.shuffle(best)
            c = sorted(best, key=lambda c: -c["score"])[0]
            out = _download(c["url"], dest / f"{c['key']}.mp4")
            return {"file": str(out), "query": q, "rel": c["rel"],
                    **{k: c[k] for k in ("key", "src", "credit", "page", "w", "h", "dur")}}
        photos = [c for c in search_photos(q) if c["key"] not in taken and relevance(c, q, must, avoid) >= 1]
        if photos:
            rnd.shuffle(photos)
            c = photos[0]
            out = _download(c["url"], dest / f"{c['key']}.jpg")
            return {"file": str(out), "query": q, "key": c["key"], "src": c["src"], "credit": c["credit"],
                    "page": c["page"], "image": True}
    return None
