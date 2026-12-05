#!/usr/bin/env python3
"""QC 에이전트 + 검수대기 관리 에이전트 (워드프레스 일반 블로그).

대상
  - 공개된 최근 글(기본 3일, --sweep 이면 14일)
  - 아직 공개 전인 큐(예약 future / 검수대기 pending, 앞으로 8일)

점검(글마다 issue 코드)
  HARD: DUP_TITLE, NO_FEATURED_IMAGE, DUP_IMAGE, LANG_MISMATCH, BODY_TOO_SHORT,
        YEAR_IN_TITLE, TEMPLATE_TITLE, LEFTOVER_MARKUP, YMYL_SOURCES_LOW, QC_SCORE_LOW
  SOFT: META_MISSING, META_LENGTH, META_DUPLICATE, FOCUS_KW_MISSING, IMAGE_ALT_MISSING,
        BODY_TOO_LONG, TOO_MANY_IMAGES, NO_H2

자동 조치(되돌릴 수 있는 것만, 바뀌기 전 값은 data/wp_qc/changes/ 에 기록)
  - 메타설명 보강, 포커스 키워드 채움, 대표 이미지 ALT 채움 (공개·예약 글 모두)
  - 공개 전(future) 글에 HARD 문제가 있으면 pending(검수대기)으로 보류 → 공개되지 않음
  공개된 글의 제목·이미지 교체·비공개·삭제는 하지 않고 '총장 확인' 목록으로 올린다.

QC 점수는 이 스크립트의 결정적 100점 루브릭이다(아래 qc_score). Rank Math 플러그인
화면 점수와 같은 값이 아니며, 발행기가 저장한 rank_math_seo_score도 함께 보여 준다.

사용:
  python scripts/wordpress/wp_quality_control.py --dry-run          # 읽기만
  python scripts/wordpress/wp_quality_control.py --apply            # 안전 자동수정+보류
  python scripts/wordpress/wp_quality_control.py --apply --sweep    # 주간 14일 점검
"""
from __future__ import annotations

import argparse
import difflib
import html
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "wordpress"))
sys.path.insert(0, str(ROOT / "scripts"))

from wp_client import (KST, WP, WPError, admin_edit_url, blog_sites, load_policy,  # noqa: E402
                       parse_gmt, preview_url, site_mode)

HARD = {"DUP_TITLE", "NO_FEATURED_IMAGE", "DUP_IMAGE", "LANG_MISMATCH", "BODY_TOO_SHORT",
        "YEAR_IN_TITLE", "TEMPLATE_TITLE", "LEFTOVER_MARKUP", "YMYL_SOURCES_LOW", "QC_SCORE_LOW"}
LABEL_KO = {
    "DUP_TITLE": "제목 중복/유사", "NO_FEATURED_IMAGE": "대표 이미지 없음", "DUP_IMAGE": "이미지 중복(14일)",
    "LANG_MISMATCH": "사이트 언어와 다름", "BODY_TOO_SHORT": "본문 짧음", "BODY_TOO_LONG": "본문 김",
    "YEAR_IN_TITLE": "제목에 연도", "TEMPLATE_TITLE": "찍어낸 제목 표현", "LEFTOVER_MARKUP": "마크다운/자리표시 잔여",
    "YMYL_SOURCES_LOW": "YMYL 공식출처 2개 미만", "QC_SCORE_LOW": "QC 점수 70 미만",
    "META_MISSING": "메타설명 없음", "META_LENGTH": "메타설명 길이", "META_DUPLICATE": "메타설명 중복",
    "FOCUS_KW_MISSING": "포커스 키워드 없음", "IMAGE_ALT_MISSING": "이미지 ALT 없음",
    "TOO_MANY_IMAGES": "본문 이미지 2장 이상", "NO_H2": "H2 소제목 없음",
}
POST_FIELDS = "id,date,date_gmt,status,link,title,content,excerpt,featured_media,meta"
OFFICIAL = re.compile(r"https?://[^\"'\s>]*(\.go\.kr|\.gov\b|\.gov/|\.or\.kr|\.ac\.kr|\.re\.kr|who\.int|oecd\.org|"
                      r"hikorea|immigration\.go|nhis\.or\.kr|fss\.or\.kr|bok\.or\.kr|krx\.co\.kr|europa\.eu|un\.org)", re.I)
LEFTOVER = re.compile(r"\*\*[^*\n]{2,80}\*\*|```|^\s*#{2,4}\s|\[(?:INSERT|PLACEHOLDER|TODO|이미지|링크)[^\]]*\]|\{\{|"
                      r"\bas an ai\b|META_DESC:|TITLE:", re.I | re.M)
YEAR = re.compile(r"\b20[1-3][0-9]\b|20[1-3][0-9]년")
HANGUL = re.compile(r"[가-힣]")
LETTER = re.compile(r"[A-Za-z가-힣]")
SIZE_SUFFIX = re.compile(r"(-\d{2,5}x\d{2,5}|-scaled|-e\d{10,})+(?=\.[a-z0-9]{3,4}$)", re.I)


# ---------------------------------------------------------------- text helpers
def strip_html(raw: str) -> str:
    raw = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", raw or "", flags=re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(raw)).strip()


def rendered(field) -> str:
    if isinstance(field, dict):
        return field.get("raw") if field.get("raw") is not None else field.get("rendered", "")
    return str(field or "")


def title_text(post: dict) -> str:
    return strip_html(rendered(post.get("title")))


def norm_title(t: str) -> str:
    t = YEAR.sub("", t.lower())
    return re.sub(r"[^0-9a-z가-힣]+", " ", t).strip()


def jaccard(a: str, b: str) -> float:
    sa, sb = set(norm_title(a).split()), set(norm_title(b).split())
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


def similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, norm_title(a), norm_title(b)).ratio()


def image_key(url: str) -> str:
    name = (url or "").split("?")[0].rsplit("/", 1)[-1].lower()
    return SIZE_SUFFIX.sub("", name)


def first_paragraph(body_html: str) -> str:
    for m in re.finditer(r"<p[^>]*>([\s\S]*?)</p>", body_html or "", re.I):
        text = strip_html(m.group(1))
        if len(text) >= 60:
            return text
    return strip_html(body_html)[:400]


def build_meta(post: dict, lang: str, target: int = 150) -> str:
    """Deterministic meta description from the excerpt/first paragraph (no AI, no invented facts)."""
    src = strip_html(rendered(post.get("excerpt"))) or first_paragraph(rendered(post.get("content")))
    src = re.sub(r"\s+", " ", src).strip()
    limit = 120 if lang == "ko" else target
    if len(src) <= limit:
        return src
    cut = src[:limit]
    if lang != "ko" and " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:—-") + "…"


def derive_focus_keyword(title: str) -> str:
    t = re.sub(r"\s*[:\-–—|]\s*.*$", "", title).strip() or title
    t = YEAR.sub("", t).strip(" ,:")
    return t[:60]


# ---------------------------------------------------------------- scoring
def qc_score(*, title: str, meta: str, focus: str, body_html: str, has_image: bool, alt_ok: bool,
             site_url: str, lang: str) -> int:
    """Deterministic 100-point SEO rubric (Rank Math style basics)."""
    plain = strip_html(body_html)
    chars = len(plain.replace(" ", ""))
    kw = (focus.split(",")[0] if focus else "").strip().lower()
    s = 0
    if kw and kw in title.lower():
        s += 10
    if kw and kw in meta.lower():
        s += 5
    if kw and kw in plain[:600].lower():
        s += 5
    tl = len(title)
    if (lang == "ko" and 15 <= tl <= 45) or (lang != "ko" and 35 <= tl <= 75):
        s += 10
    elif tl:
        s += 4
    if 120 <= len(meta) <= 160 or (lang == "ko" and 70 <= len(meta) <= 160):
        s += 10
    elif meta:
        s += 4
    if 2300 <= chars <= 4500:
        s += 15
    elif chars >= 1800:
        s += 8
    h2 = len(re.findall(r"<h2[\s>]", body_html or "", re.I))
    s += 10 if h2 >= 3 else (5 if h2 >= 1 else 0)
    s += 10 if has_image else 0
    s += 5 if has_image and alt_ok else 0
    host = re.sub(r"^https?://", "", site_url.rstrip("/")).lower()
    links = re.findall(r"<a\s[^>]*href=[\"'](https?://[^\"']+)", body_html or "", re.I)
    external = [u for u in links if host not in u.lower()]
    internal = [u for u in links if host in u.lower()]
    s += 10 if len(external) >= 2 else (5 if external else 0)
    s += 5 if internal else 0
    has_list = bool(re.search(r"<(ul|ol|table)[\s>]", body_html or "", re.I))
    s += 5 if has_list else 0
    return min(s, 100)


# ---------------------------------------------------------------- per-post checks
def check_post(post: dict, *, site: dict, cfg: dict, media: dict | None, peers: list[dict],
               image_seen: dict, meta_seen: Counter) -> dict:
    lang = "ko" if site.get("language") == "ko" else "en"
    title = title_text(post)
    body = rendered(post.get("content"))
    plain = strip_html(body)
    chars = len(plain.replace(" ", ""))
    meta_d = post.get("meta") or {}
    if not isinstance(meta_d, dict):
        meta_d = {}
    meta = str(meta_d.get("rank_math_description") or "").strip()
    focus = str(meta_d.get("rank_math_focus_keyword") or "").strip()
    issues: list[str] = []
    detail: dict = {}

    # titles
    for peer in peers:
        if peer.get("id") == post.get("id"):
            continue
        pt = peer.get("_title") or title_text(peer)
        if norm_title(pt) == norm_title(title) or similarity(pt, title) >= cfg["title_similarity_block"] \
                or jaccard(pt, title) >= cfg["title_jaccard_block"]:
            issues.append("DUP_TITLE")
            detail["dup_title_of"] = {"id": peer.get("id"), "title": pt[:120], "status": peer.get("status")}
            break
    if YEAR.search(title):
        issues.append("YEAR_IN_TITLE")
    banned = cfg["banned_title_words_ko"] if lang == "ko" else cfg["banned_title_words_en"]
    hit = [w for w in banned if w.lower() in title.lower()]
    if hit:
        issues.append("TEMPLATE_TITLE")
        detail["template_words"] = hit

    # image
    has_image = bool(post.get("featured_media")) and bool(media and media.get("source_url"))
    alt_ok = bool(media and str(media.get("alt_text") or "").strip())
    if not has_image:
        issues.append("NO_FEATURED_IMAGE")
    else:
        key = image_key(media["source_url"])
        prev = image_seen.get(key)
        if prev and prev["ref"] != (site["site_id"], post.get("id")):
            issues.append("DUP_IMAGE")
            detail["dup_image_of"] = prev
        if not alt_ok:
            issues.append("IMAGE_ALT_MISSING")
    inline_imgs = len(re.findall(r"<img\s", body or "", re.I))
    if inline_imgs > int(cfg.get("max_inline_images", 1)):
        issues.append("TOO_MANY_IMAGES")
        detail["inline_images"] = inline_imgs

    # language & body
    letters = LETTER.findall(plain)
    ratio = (len(HANGUL.findall(plain)) / len(letters)) if letters else 0.0
    if (lang == "ko" and ratio < cfg["hangul_ratio_min_ko"]) or (lang == "en" and ratio > cfg["hangul_ratio_max_en"]):
        issues.append("LANG_MISMATCH")
        detail["hangul_ratio"] = round(ratio, 3)
    if chars < cfg["body_chars_min"]:
        issues.append("BODY_TOO_SHORT")
    elif chars > cfg["body_chars_max"] * 1.5:
        issues.append("BODY_TOO_LONG")
    detail["body_chars"] = chars
    if LEFTOVER.search(body or "") or LEFTOVER.search(title):
        issues.append("LEFTOVER_MARKUP")
    if not re.search(r"<h2[\s>]", body or "", re.I):
        issues.append("NO_H2")
    if site["site_id"] in set(cfg.get("ymyl_sites", [])):
        official = {m.group(0).split("/")[2].lower() for m in OFFICIAL.finditer(body or "") if "/" in m.group(0)}
        if len(official) < int(cfg.get("ymyl_official_links_min", 2)):
            issues.append("YMYL_SOURCES_LOW")
            detail["official_domains"] = sorted(official)

    # meta
    lo, hi = cfg["meta_len"]
    if not meta:
        issues.append("META_MISSING")
    elif not (lo <= len(meta) <= hi):
        issues.append("META_LENGTH")
    if meta and meta_seen[meta.lower()] > 1:
        issues.append("META_DUPLICATE")
    if not focus:
        issues.append("FOCUS_KW_MISSING")

    score = qc_score(title=title, meta=meta, focus=focus or derive_focus_keyword(title), body_html=body,
                     has_image=has_image, alt_ok=alt_ok, site_url=site["url"], lang=lang)
    if score < cfg["seo_score_min"]:
        issues.append("QC_SCORE_LOW")
    stored = meta_d.get("rank_math_seo_score")
    when = parse_gmt(post.get("date_gmt"))
    return {
        "site_id": site["site_id"], "site_url": site["url"], "post_id": post.get("id"),
        "status": post.get("status"), "title": title[:160],
        "date_kst": when.astimezone(KST).strftime("%Y-%m-%d %H:%M") if when else None,
        "link": post.get("link") if post.get("status") == "publish" else None,
        "edit_url": admin_edit_url(site["url"], post.get("id")),
        "preview_url": preview_url(site["url"], post.get("id")),
        "qc_score": score, "stored_seo_score": int(stored) if str(stored or "").isdigit() else None,
        "issues": sorted(set(issues)), "hard": sorted(set(issues) & HARD), "detail": detail,
        "_meta": meta, "_focus": focus, "_media": media,
    }


# ---------------------------------------------------------------- planning actions
def plan_actions(result: dict, *, post: dict, site: dict, cfg: dict, mode: str) -> list[dict]:
    """Return the safe, reversible actions for one checked post."""
    auto = cfg.get("auto_fix", {})
    lang = "ko" if site.get("language") == "ko" else "en"
    actions = []
    issues = set(result["issues"])
    meta_payload = {}
    if auto.get("meta_description") and issues & {"META_MISSING", "META_LENGTH", "META_DUPLICATE"}:
        new_meta = build_meta(post, lang, int(cfg.get("meta_target_len", 150)))
        lo, hi = cfg["meta_len"]
        if lo <= len(new_meta) <= hi and new_meta != result["_meta"]:
            meta_payload["rank_math_description"] = new_meta
    if auto.get("focus_keyword") and "FOCUS_KW_MISSING" in issues:
        kw = derive_focus_keyword(result["title"])
        if kw:
            meta_payload["rank_math_focus_keyword"] = kw
    if meta_payload:
        before = {k: (result["_meta"] if k == "rank_math_description" else result["_focus"]) for k in meta_payload}
        actions.append({"type": "update_post_meta", "post_id": result["post_id"], "payload": {"meta": meta_payload},
                        "before": {"meta": before}})
    media = result.get("_media") or {}
    if auto.get("featured_image_alt") and "IMAGE_ALT_MISSING" in issues and media.get("id"):
        actions.append({"type": "update_media_alt", "media_id": media["id"],
                        "payload": {"alt_text": result["title"][:120]}, "before": {"alt_text": media.get("alt_text", "")}})
    # Pre-publication hold: future posts with a HARD problem become pending (not public).
    if auto.get("hold_queued_with_hard_issue") and result["status"] == "future" and result["hard"]:
        actions.append({"type": "hold_pending", "post_id": result["post_id"], "payload": {"status": "pending"},
                        "before": {"status": "future"}, "reason": result["hard"]})
    return actions


def owner_action(result: dict) -> str | None:
    """Published posts with HARD issues are never auto-unpublished: ask the owner."""
    if result["status"] != "publish" or not result["hard"]:
        return None
    hard = set(result["hard"])
    if "DUP_TITLE" in hard or "TEMPLATE_TITLE" in hard or "YEAR_IN_TITLE" in hard:
        return "제목 교체 제안"
    if hard & {"NO_FEATURED_IMAGE", "DUP_IMAGE"}:
        return "대표 이미지 교체 제안"
    if hard & {"LANG_MISMATCH", "LEFTOVER_MARKUP", "BODY_TOO_SHORT", "YMYL_SOURCES_LOW", "QC_SCORE_LOW"}:
        return "본문 보강 또는 비공개 검토"
    return "확인 필요"


# ---------------------------------------------------------------- runner
def collect(site: dict, policy: dict, now: datetime, lookback_days: int):
    cfg = policy["qc"]
    wp = WP(site)
    if not wp.has_auth:
        return site, None, "credential_missing"
    try:
        # Always read the image-duplicate window (14 days) so queued posts are compared with
        # every recent image; posts older than lookback_days are indexed but not reported.
        index_days = max(lookback_days, int(cfg["image_duplicate_window_days"]))
        published = wp.posts(status="publish", after=now - timedelta(days=index_days), fields=POST_FIELDS,
                             max_pages=2)
        queue = wp.posts(status="future,pending", after=now - timedelta(days=1),
                         before=now + timedelta(days=int(cfg["queue_lookahead_days"])), fields=POST_FIELDS, max_pages=2)
        reference = wp.posts(status="publish", fields="id,title,status,date_gmt",
                             per_page=min(100, int(cfg["reference_titles_per_site"])), max_pages=1)
        media = {}
        for p in published + queue:
            mid = p.get("featured_media")
            if mid and mid not in media:
                media[mid] = wp.media(mid)
        return site, {"published": published, "queue": queue, "reference": reference, "media": media, "wp": wp}, None
    except (WPError, requests.RequestException, ValueError) as exc:
        return site, None, f"{type(exc).__name__}:{exc}"[:120]


def run(policy: dict, now: datetime, *, apply: bool, sweep: bool) -> dict:
    cfg = policy["qc"]
    lookback = int(cfg["weekly_sweep_lookback_days"] if sweep else cfg["published_lookback_days"])
    sites = blog_sites()
    with ThreadPoolExecutor(max_workers=6) as pool:
        gathered = list(pool.map(lambda s: collect(s, policy, now, lookback), sites))

    # cross-site indexes (14-day image window, meta duplicates)
    image_seen: dict = {}
    meta_seen: Counter = Counter()
    window = now - timedelta(days=int(cfg["image_duplicate_window_days"]))
    ordered = []
    for site, data, err in gathered:
        if not data:
            continue
        for p in data["published"] + data["queue"]:
            ordered.append((parse_gmt(p.get("date_gmt")) or now, site, p, data))
            md = (p.get("meta") or {}) if isinstance(p.get("meta"), dict) else {}
            if md.get("rank_math_description"):
                meta_seen[str(md["rank_math_description"]).strip().lower()] += 1
    ordered.sort(key=lambda x: x[0])  # older post keeps the image; the newer one is the duplicate

    results, actions_log, owner = [], [], []
    site_rows = []
    per_site_results = defaultdict(list)
    for when, site, post, data in ordered:
        peers = [dict(r, _title=title_text(r)) for r in data["reference"]] + \
                [dict(q, _title=title_text(q)) for q in data["queue"]]
        # only compare against posts that are older, so the first of a pair is kept
        peers = [r for r in peers if (parse_gmt(r.get("date_gmt")) or now) < when or r.get("id") == post.get("id")]
        media = data["media"].get(post.get("featured_media"))
        if post.get("status") == "publish" and when < now - timedelta(days=lookback):
            if media and media.get("source_url") and when >= window:
                image_seen.setdefault(image_key(media["source_url"]),
                                      {"ref": (site["site_id"], post.get("id")), "site_id": site["site_id"], "post_id": post.get("id")})
            continue  # index only
        res = check_post(post, site=site, cfg=cfg, media=media, peers=peers, image_seen=image_seen, meta_seen=meta_seen)
        if media and media.get("source_url") and when >= window:
            image_seen.setdefault(image_key(media["source_url"]),
                                  {"ref": (site["site_id"], post.get("id")), "site_id": site["site_id"], "post_id": post.get("id")})
        per_site_results[site["site_id"]].append((res, post, data))

    for site, data, err in gathered:
        sid = site["site_id"]
        mode = site_mode(policy, sid)
        if err:
            site_rows.append({"site_id": sid, "url": site["url"], "status": "READ_ERROR", "reason": err})
            continue
        patches = 0
        cap = int(cfg["auto_fix"].get("max_patches_per_site_per_run", 30))
        for res, post, d in per_site_results[sid]:
            acts = plan_actions(res, post=post, site=site, cfg=cfg, mode=mode)
            applied = []
            for act in acts:
                if patches >= cap:
                    act["result"] = "SKIPPED_CAP"
                elif not apply:
                    act["result"] = "DRY_RUN"
                else:
                    try:
                        if act["type"] == "update_media_alt":
                            d["wp"].update_media(act["media_id"], act["payload"])
                        else:
                            out = d["wp"].update_post(act["post_id"], act["payload"])
                            if act["type"] == "hold_pending" and out.get("status") != "pending":
                                raise WPError("hold_not_confirmed")
                        act["result"] = "APPLIED"
                        patches += 1
                    except (WPError, requests.RequestException, ValueError) as exc:
                        act["result"] = f"FAILED:{type(exc).__name__}"
                applied.append(act)
                actions_log.append({"site_id": sid, "post_id": res["post_id"], **{k: v for k, v in act.items()}})
            if any(a["type"] == "hold_pending" and a["result"] == "APPLIED" for a in applied):
                res["status"] = "pending"
                res["held_by_qc"] = True
            res["fixed"] = [a["type"] for a in applied if a["result"] == "APPLIED"]
            ask = owner_action(res)
            if ask:
                res["owner_action"] = ask
                owner.append(res)
            results.append(res)
        site_rows.append({"site_id": sid, "url": site["url"], "mode": mode, "status": "OK",
                          "checked": len(per_site_results[sid])})

    for r in results:
        for k in ("_meta", "_focus", "_media"):
            r.pop(k, None)
    scores = [r["qc_score"] for r in results]
    issue_counts = Counter(i for r in results for i in r["issues"])
    return {
        "generated_at_kst": now.strftime("%Y-%m-%d %H:%M"),
        "mode": "apply" if apply else "dry_run", "sweep": sweep, "lookback_days": lookback,
        "sites": site_rows, "results": results, "actions": actions_log,
        "summary": {
            "sites_ok": sum(s["status"] == "OK" for s in site_rows),
            "sites_error": sum(s["status"] != "OK" for s in site_rows),
            "published_checked": sum(r["status"] == "publish" for r in results),
            "queued_checked": sum(r["status"] in {"future", "pending"} for r in results),
            "future": sum(r["status"] == "future" for r in results),
            "pending": sum(r["status"] == "pending" for r in results),
            "avg_qc_score": round(sum(scores) / len(scores), 1) if scores else None,
            "below_min": sum(s < policy["qc"]["seo_score_min"] for s in scores),
            "auto_fixed": sum(a.get("result") == "APPLIED" and a["type"] != "hold_pending" for a in actions_log),
            "held": sum(a.get("result") == "APPLIED" and a["type"] == "hold_pending" for a in actions_log),
            "needs_owner": len(owner),
            "issue_counts": dict(issue_counts.most_common()),
        },
    }


def morning_summary(report: dict, queue_report: dict | None, policy: dict) -> dict:
    s = report["summary"]
    lines = []
    if queue_report and queue_report.get("summary"):
        q = queue_report["summary"]
        lines.append(f"WP 7일 큐 {q.get('filled_slots', 0)}/{q.get('target_slots', 0)}칸 채움")
    lines.append(f"WP QC 평균 {s['avg_qc_score']}점 · 자동수정 {s['auto_fixed']} · 공개전 보류 {s['held']} · 총장 확인 {s['needs_owner']}")
    top = ", ".join(f"{LABEL_KO.get(k, k)} {v}" for k, v in list(s["issue_counts"].items())[:3])
    if top:
        lines.append("주요 문제: " + top)
    review = [r for r in report["results"] if r["status"] == "pending"]
    return {
        "generated_at_kst": report["generated_at_kst"],
        "dashboard_url": policy["report"]["dashboard_url"],
        "queue": (queue_report or {}).get("summary"),
        "qc": s,
        "owner_items": [{"site_id": r["site_id"], "title": r["title"], "action": r.get("owner_action"),
                         "edit_url": r["edit_url"]} for r in report["results"] if r.get("owner_action")][:10],
        "awaiting_review": len(review),
        "lines": lines,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="안전 자동수정·공개전 보류 실행")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sweep", action="store_true", help="최근 14일 주간 점검")
    ap.add_argument("--queue-report", default="artifacts/wp-weekly-queue.json")
    ap.add_argument("--out-dir", default=str(ROOT))
    args = ap.parse_args()
    policy = load_policy()
    now = datetime.now(KST)
    import daily_publication_floor as floor
    floor.force_ipv4_dns()
    report = run(policy, now, apply=args.apply and not args.dry_run, sweep=args.sweep)
    out = Path(args.out_dir)
    qpath = Path(args.queue_report)
    queue_report = json.loads(qpath.read_text(encoding="utf-8")) if qpath.exists() else None
    if queue_report is None and (out / "data/wp_qc/queue_latest.json").exists():
        queue_report = json.loads((out / "data/wp_qc/queue_latest.json").read_text(encoding="utf-8"))
    (out / "data/wp_qc/changes").mkdir(parents=True, exist_ok=True)
    (out / policy["report"]["latest_path"]).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    applied = [a for a in report["actions"] if a.get("result") == "APPLIED"]
    if applied:
        with (out / f"data/wp_qc/changes/{now.strftime('%Y-%m-%d')}.jsonl").open("a", encoding="utf-8") as fh:
            for a in applied:
                fh.write(json.dumps({"at_kst": report["generated_at_kst"], **a}, ensure_ascii=False) + "\n")
    summary = morning_summary(report, queue_report, policy)
    (out / policy["report"]["summary_path"]).write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    from wp_review_dashboard import render
    dash = out / policy["report"]["dashboard_path"]
    dash.parent.mkdir(parents=True, exist_ok=True)
    dash.write_text(render(report, queue_report, policy), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
