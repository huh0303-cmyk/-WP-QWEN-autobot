# -*- coding: utf-8 -*-
"""서울샵 · 쿠팡 파트너스 링크와 업로드 문구.

원칙
- 기본 링크는 서울샵(쿠팡 인플루언서 스토어프론트).
- 상품별 링크는 '영상에 실제로 이름이 나온 상품'에만 붙인다. 링크가 없는 상품은 서울샵으로.
- 상품별 쿠팡 파트너스 링크는 사용자가 만든 링크(data/product_links.json) 또는
  쿠팡 파트너스 API 키(COUPANG_ACCESS_KEY / COUPANG_SECRET_KEY)가 있을 때만 쓴다.
- 모든 업로드 문구에 쿠팡 파트너스 고지 문구를 넣는다.
"""
from .common import DATA, load_json

SEOULSHOP = "https://influencers.coupang.com/s/seoulshop"
DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
DISCLOSURE_SHORT = "쿠팡 파트너스 활동으로 일정액의 수수료를 받을 수 있습니다"


def product_links():
    try:
        return load_json(DATA / "product_links.json")
    except Exception:
        return {}


def links_for(project):
    """[(라벨, 링크)] — 맨 앞은 항상 서울샵."""
    out = [("서울샵 (전체 상품)", SEOULSHOP)]
    known = product_links()
    for p in project.get("products_shown", []):
        url = p.get("coupang_url") or known.get(p["name"])
        if url and url.startswith("https://link.coupang.com/"):
            out.append((p.get("short") or p["name"], url))
    return out


def upload_pack(project):
    """플랫폼 공통 업로드 문구 (업로드 자체는 하지 않는다)."""
    affiliate = bool(project.get("products_shown"))
    links = links_for(project) if affiliate else []
    names = [p.get("short") or p["name"] for p in project.get("products_shown", [])]
    tags = project.get("hashtags", [])
    title = project.get("upload_title") or f"{project['title']['line1']} {project['title']['line2']}"
    desc = [project.get("upload_summary", "").strip(), ""]
    if names:
        desc.append("영상 속 상품")
        desc += [f"- {n}" for n in names]
        desc.append("")
    if links:
        desc.append("링크")
        desc += [f"- {lab}: {url}" for lab, url in links]
        desc += ["", DISCLOSURE]
    rights = project.get("rights") or {}
    if rights.get("source_url"):
        desc += ["", "원본: " + rights["source_url"]]
    if project.get("source_date"):
        desc.append("자료 날짜: " + project["source_date"])
    if project.get("credits"):
        desc += ["", "영상 소스: " + ", ".join(sorted({c for c in project["credits"] if c}))]
    desc += ["", " ".join(tags)]
    pinned = (f"영상 속 상품은 서울샵에 모아 뒀어요 → {links[0][1]}\n{DISCLOSURE}"
              if affiliate else project.get("cta_line", "출처는 설명을 확인하세요"))
    return {"title": title[:95], "description": "\n".join(desc).strip(), "pinned_comment": pinned,
            "hashtags": tags, "links": [{"label": a, "url": b} for a, b in links]}


def pack_text(pack):
    return (f"[제목]\n{pack['title']}\n\n[설명]\n{pack['description']}\n\n"
            f"[고정 댓글]\n{pack['pinned_comment']}\n")
