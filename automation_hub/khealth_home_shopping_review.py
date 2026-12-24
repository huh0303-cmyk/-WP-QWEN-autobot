"""Offline review queue only. Input: {"slots":[],"articles":[]}; see main help."""
import argparse
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from automation_hub.coupang_partners import load_candidates

KST = ZoneInfo("Asia/Seoul")
SOURCES = {"cj-onstyle": {"display.cjonstyle.com"}}
DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."

def key(value):
    return re.sub(r"[^0-9a-z가-힣]", "", str(value).lower())

def url_ok(value, hosts):
    try:
        p = urlsplit(value)
        return p.scheme == "https" and p.netloc.lower() in hosts and bool(p.path.strip("/"))
    except (ValueError, AttributeError, TypeError):
        return False

def kst(value):
    t = datetime.fromisoformat(value)
    if t.utcoffset() != timedelta(hours=9):
        raise ValueError("explicit +09:00 required")
    return t.astimezone(KST)

def plan(slots, articles, now, offers=None):
    if not isinstance(articles, list):
        raise ValueError("verified article inventory is required")
    now = now.astimezone(KST) if now.utcoffset() is not None else kst(now.isoformat())
    catalog = load_candidates("khealth365") if offers is None else offers
    rows = []
    seen = set()
    for slot in slots:
        required = ("source_url", "ingredient", "product_title", "channel", "checked_kst", "start_kst", "evidence_url")
        if not all(isinstance(slot.get(f), str) and slot[f].strip() for f in required):
            continue
        if not url_ok(slot["source_url"], SOURCES.get(slot["channel"], set())):
            continue
        if not url_ok(slot["evidence_url"], {"www.foodsafetykorea.go.kr", "www.mfds.go.kr", "ods.od.nih.gov"}):
            continue
        try:
            checked, air = kst(slot["checked_kst"]), kst(slot["start_kst"])
        except ValueError:
            continue
        if checked.date() != now.date() or not timedelta(0) <= now-checked <= timedelta(hours=3):
            continue
        if air.date() != now.date() or air-now < timedelta(minutes=45):
            continue
        ingredient, product = key(slot["ingredient"]), key(slot["product_title"])
        if not ingredient or not product or ingredient in seen:
            continue
        seen.add(ingredient)
        matched = sorted({a["url"] for a in articles
                          if key(a.get("ingredient")) == ingredient and url_ok(a.get("url"), {"k-health365.com"})})
        products = sorted({a["url"] for a in catalog if key(a.get("title")) == product
                           and url_ok(a.get("url"), {"link.coupang.com"})})
        reasons = []
        if len(matched) > 1:
            reasons.append("ambiguous_existing_articles")
        if len(products) != 1:
            reasons.append("missing_or_ambiguous_exact_owned_offer")
        rows.append({
            "status": "blocked" if reasons else "review_only",
            "reasons": reasons, "ingredient": slot["ingredient"], "product_title": slot["product_title"],
            "source_url": slot["source_url"], "evidence_url": slot["evidence_url"],
            "checked_kst": checked.isoformat(), "start_kst": air.isoformat(),
            "article_action": "update_existing" if len(matched)==1 else "hold" if matched else "draft_new_after_manual_duplicate_check",
            "existing_url": matched[0] if len(matched)==1 else None,
            "affiliate_url": products[0] if not reasons else None,
            "disclosure_before_link": DISCLOSURE if not reasons else None,
            "manual_checks": ["Confirm source still lists channel/date/time and exact pack before release",
                              "Confirm exact Coupang redirect and package size",
                              "Check existing title/topic variants and verify ingredient claims and cautions against cited evidence"],
            "kpi": {"source_window_kst": air.date().isoformat(), "affiliate_clicks": None,
                    "coupang_orders": None, "coupang_confirmed_commission_krw": None,
                    "adsense_estimated_revenue": None, "adsense_currency": None,
                    "offer_report_scope": None, "affiliate_report_checked_at": None,
                    "adsense_report_checked_at": None},
        })
    return rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="manually verified schedule and ingredient-to-existing-article inventory")
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    print(json.dumps(plan(data["slots"], data["articles"], datetime.now(KST)), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
