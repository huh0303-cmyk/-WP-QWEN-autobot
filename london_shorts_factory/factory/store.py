# -*- coding: utf-8 -*-
"""서울샵(쿠팡 인플루언서 스토어프론트) 상품 목록 읽기.

python -m factory.store            -> data/seoulshop_catalog.json 갱신
상품 이름·묶음(컬렉션)·썸네일만 읽는다. 로그인·구매·클릭 로그 없음.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

from html import unescape as html_unescape

from .common import ROOT, save_json

STORE_URL = "https://influencers.coupang.com/s/seoulshop"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120 Safari/537.36",
      "Accept-Language": "ko-KR,ko;q=0.9"}


def _get(url, accept=None, timeout=30):
    h = dict(UA)
    if accept:
        h["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def parse_html(html):
    """HTML에서 위젯(컬렉션) 제목과 그 아래 상품 이름·이미지를 순서대로 뽑는다."""
    widgets = []
    parts = re.split(r'<div class="widget" data-widget-id="(\d+)"', html)
    # parts = [head, id1, body1, id2, body2, ...]
    head = list(dict.fromkeys(html_unescape(x.strip()) for x in re.findall(r'lines="2">([^<]+)</div>', parts[0])))
    if head:  # 묶음 위에 따로 보이는 대표 상품들
        widgets.append({"widget_id": "featured", "title": "K-Beauty 대표 상품", "items": [{"name": n} for n in head if n]})
    for i in range(1, len(parts) - 1, 2):
        wid, body = parts[i], parts[i + 1]
        m = re.search(r'widget__title[^>]*>(?:<[^>]+>)*([^<]+)<', body)
        title = m.group(1).strip() if m else ""
        items, seen = [], set()
        for pm in re.finditer(r'lines="2">([^<]+)</div>', body):
            name = html_unescape(pm.group(1).strip())
            if name and name not in seen:
                seen.add(name)
                items.append({"name": name})
        widgets.append({"widget_id": wid, "title": title, "items": items})
    return widgets


def merge_payload(html, widgets):
    """페이지 안 데이터(JSON)의 title 순서로 묶음별 상품을 보충 (HTML에 덜 그려진 상품까지)."""
    t = html.replace('\\"', '"')
    titles = [html_unescape(x) for x in re.findall(r'"title":"([^"]{2,300})"', t)]
    names = {w["title"]: w for w in widgets}
    cur = None
    for x in titles:
        if x in names:
            cur = names[x]
            continue
        if cur is not None and x not in {i["name"] for i in cur["items"]}:
            cur["items"].append({"name": x})
    return [w for w in widgets if w["widget_id"] != "featured" or w["items"]]


def fetch_catalog():
    html = _get(STORE_URL)
    widgets = merge_payload(html, parse_html(html))
    sid = re.search(r'\\?"storefrontId\\?":\\?"?(\d+)', html)
    return {"store_url": STORE_URL, "storefront_id": sid.group(1) if sid else None, "widgets": widgets}


def main():
    cat = fetch_catalog()
    out = ROOT / "data" / "seoulshop_catalog.json"
    save_json(out, cat)
    for w in cat["widgets"]:
        print(f"[{w['widget_id']}] {w['title']} - 상품 {len(w['items'])}개")
        for it in w["items"][:30]:
            print("    ", it["name"])
    print(f"저장: {out}")


if __name__ == "__main__":
    sys.exit(main())
