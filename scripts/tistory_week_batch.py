#!/usr/bin/env python3
"""Write a week of Tistory posts (5 blogs x 3/day) from a topic plan file.

Tistory has no write API, so this only prepares files; a logged-in browser saves them
(tools/tistory_reserve.js). Nothing is published here. Free engines only.
Re-running fills only the posts that are still missing.
"""
from __future__ import annotations

import argparse
import html
import io
import json
import os
import random
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "scripts"):
    sys.path.insert(0, str(p))

KST = ZoneInfo("Asia/Seoul")
WEEK = ROOT / "data" / "tistory-week"
IMAGES = ROOT / "assets" / "tistory_images" / "week"
RAW = "https://raw.githubusercontent.com/huh0303-cmyk/-WP-QWEN-autobot/main/"
PER_DAY = 3
WINDOWS = ((7, 9), (12, 14), (18, 21))
MIN_CHARS, MIN_CHARS_EN = 1300, 2400

ACCENT = {"k-insight-vietnam": "#2563eb", "huh0303": "#c2410c", "k-healthcare": "#0f766e",
          "k-vietnam": "#1d4ed8", "k-trip365": "#d97706"}
OFFICIAL = {
    "k-insight-vietnam": [("국민건강보험공단", "https://www.nhis.or.kr"), ("금융감독원 파인", "https://fine.fss.or.kr")],
    "huh0303": [("복지로", "https://www.bokjiro.go.kr"), ("정부24", "https://www.gov.kr")],
    "k-healthcare": [("질병관리청 국가건강정보포털", "https://health.kdca.go.kr"), ("국민건강보험공단", "https://www.nhis.or.kr")],
    "k-vietnam": [("국세청 홈택스", "https://www.hometax.go.kr"), ("금융감독원 파인", "https://fine.fss.or.kr")],
    "k-trip365": [("대한민국 구석구석", "https://korean.visitkorea.or.kr"), ("하이코리아", "https://www.hikorea.go.kr")],
}
VIETNAM_OFFICIAL = [("외교부 해외안전여행", "https://www.0404.go.kr"), ("베트남 관광청", "https://vietnam.travel")]
BANNED_TITLE = ("총정리", "완벽 가이드", "완벽가이드", "궁극", "모든 것", "ultimate", "complete guide", "unlock")


def read_plan(path: Path) -> list[dict]:
    facts, rows = {}, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("FACT "):
            key, text = line[5:].split(":", 1)
            facts[key.strip()] = text.strip()
        elif line.strip() and not line.startswith("#"):
            blog, cat, topic, query, keys = line.split("|")
            rows.append({"blog": blog, "cat": cat, "topic": topic, "query": query,
                         "facts": " ".join(facts[k] for k in keys.split(",") if k)})
    return rows


def assign_slots(rows: list[dict], start: date) -> list[dict]:
    """Give every plan row a stable (date, slot) with categories mixed across days."""
    out = []
    for blog in dict.fromkeys(r["blog"] for r in rows):
        mine = [r for r in rows if r["blog"] == blog]
        by_cat = [[r for r in mine if r["cat"] == c] for c in dict.fromkeys(r["cat"] for r in mine)]
        mixed = []
        while any(by_cat):
            mixed += [group.pop(0) for group in by_cat if group]
        # Dated facts (year-end deadlines) go first.
        mixed.sort(key=lambda r: 0 if r["facts"] else 1)
        for i, row in enumerate(mixed):
            day, slot = start + timedelta(days=i // PER_DAY), i % PER_DAY
            rng = random.Random(f"{blog}:{day}:{slot}")
            low, high = WINDOWS[slot]
            out.append({**row, "date": day.isoformat(), "slot": slot + 1,
                        "scheduled_at_kst": f"{day} {rng.randint(low, high):02d}:{rng.randint(1, 59):02d}"})
    return out


def is_english(row: dict) -> bool:
    return not re.search("[가-힣]", row["topic"])


def prompt_for(row: dict, issues: list[str]) -> str:
    english = is_english(row)
    lang = "English" if english else "자연스러운 한국어"
    size = "3,200-4,200 characters" if english else "공백 제외 1,800~2,600자"
    return (
        "You are an experienced blog editor. Write one original search-friendly article.\n"
        f"Language: {lang}\nTopic and search keyword: {row['topic']}\nLength of body text: {size}\n"
        "Title: 22-45 characters, main keyword near the front, concrete, no hype, no '총정리/완벽 가이드/Ultimate Guide'.\n"
        "Structure: short answer first (summary), 4-5 sections with headings that match real search questions, "
        "each section has 3 short paragraphs of 2 full sentences with concrete situations and what to do, one checklist, one common mistake section, 3 FAQ.\n"
        "Today is December 2026. Write no digits at all unless that exact number is in FACTS or the topic. "
        "No phone numbers, menu names, shop counts, processing periods or age rules unless in FACTS. "
        "Never claim exceptions, extensions or holiday rules unless in FACTS. State the figures from FACTS that the reader needs.\n"
        "Accuracy rules: never invent amounts, percentages, dates, deadlines, phone numbers, statistics, personal "
        "experience or rules. Use money amounts and percentages ONLY if they appear in FACTS. When unsure, tell the "
        "reader what to check at the official institution. No URLs.\n"
        f"FACTS: {row['facts'] or '(none - write the procedure and checks without any figures)'}\n"
        + (f"Fix these problems from the previous attempt: {'; '.join(issues)}\n" if issues else "")
        + 'Return ONLY JSON: {"title": str, "summary": [3 short strings], "sections": [{"h2": str, '
          '"paragraphs": [str], "bullets": [str]}], "faq": [{"q": str, "a": str}], "closing": str, '
          '"tags": [8 search keywords]}'
    )


def parse(raw: str) -> dict:
    match = re.search(r"\{.*\}", raw, re.S)
    text = match.group(0) if match else raw
    try:
        return json.loads(text, strict=False)
    except json.JSONDecodeError:
        return json.loads(re.sub(r'\\(?!["\\/bfnrtu])', r"\\\\", text), strict=False)


def plain_text(art: dict) -> str:
    parts = [*art.get("summary", []), art.get("closing", "")]
    for s in art.get("sections", []):
        parts += [s.get("h2", ""), *s.get("paragraphs", []), *s.get("bullets", [])]
    for f in art.get("faq", []):
        parts += [f.get("q", ""), f.get("a", "")]
    return "\n".join(str(p) for p in parts)


def check(art: dict, row: dict, past: list[str]) -> list[str]:
    from automation_hub.tistory_keywords import duplicate
    issues, text, title = [], plain_text(art), str(art.get("title", "")).strip()
    size = len(re.sub(r"\s", "", text))
    if size < (MIN_CHARS_EN if is_english(row) else MIN_CHARS):
        issues.append(f"too short ({size} characters), add concrete detail")
    if len(art.get("sections", [])) < 4 or len(art.get("faq", [])) < 3:
        issues.append("needs at least 4 sections and 3 FAQ")
    if not 12 <= len(title) <= 80 or any(b in title.lower() for b in BANNED_TITLE):
        issues.append("bad title")
    if duplicate(title, past):
        issues.append("title too similar to an existing post")
    # Weak free models invent years, phone numbers and durations: every number must come from FACTS or the topic.
    known = set(re.findall(r"\d+", re.sub(r",", "", row["facts"] + " " + row["topic"]))) | {"119", "112", "24", "2026"}
    unknown = sorted(set(re.findall(r"\d+", re.sub(r",", "", text + "\n" + title))) - known)
    if unknown:
        issues.append(f"remove numbers that are not in FACTS (write without digits): {', '.join(unknown[:8])}")
    if re.search(r"[぀-ヿ一-鿿]", text):
        issues.append("remove Chinese or Japanese characters")
    return issues


def render(art: dict, row: dict) -> str:
    esc = lambda s: html.escape(str(s).replace("**", "").strip())
    english, color = is_english(row), ACCENT[row["blog"]]
    p = lambda s: f'<p style="line-height:1.85;margin:0 0 18px;" data-ke-size="size16">{esc(s)}</p>'
    out = [f'<div style="border-left:5px solid {color};background:#f8fafc;padding:16px 20px;margin:0 0 28px;">'
           f'<p style="margin:0 0 8px;"><b>{"Key points" if english else "핵심 요약"}</b></p><ul>'
           + "".join(f"<li>{esc(s)}</li>" for s in art["summary"]) + "</ul></div>"]
    for s in art["sections"]:
        out.append(f'<h2 style="border-left:5px solid {color};padding-left:12px;margin:34px 0 16px;" '
                   f'data-ke-size="size26">{esc(s.get("h2", ""))}</h2>')
        out += [p(x) for x in s.get("paragraphs", [])]
        if s.get("bullets"):
            out.append("<ul style=\"line-height:1.85;\">" + "".join(f"<li>{esc(b)}</li>" for b in s["bullets"]) + "</ul>")
    out.append(f'<h2 style="border-left:5px solid {color};padding-left:12px;margin:34px 0 16px;" data-ke-size="size26">'
               f'{"FAQ" if english else "자주 묻는 질문"}</h2>')
    for f in art["faq"]:
        out.append(f'<div style="border:1px solid #e2e8f0;border-radius:8px;padding:14px 18px;margin:0 0 12px;">'
                   f'<p style="margin:0 0 6px;"><b>Q. {esc(f["q"])}</b></p><p style="margin:0;line-height:1.8;">'
                   f'{esc(f["a"])}</p></div>')
    out.append(p(art.get("closing", "")))
    links = VIETNAM_OFFICIAL if "베트남" in row["cat"] else OFFICIAL[row["blog"]]
    written = datetime.now(KST).date().isoformat()
    out.append(f'<h3 data-ke-size="size23">{"Official sources" if english else "공식 확인처"}</h3><ul>'
               + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{n}</a></li>' for n, u in links) + "</ul>")
    out.append(p(f"Written on {written}. Rules and prices change, so confirm with the institutions above."
                 if english else
                 f"작성 기준일: {written}. 제도와 요금은 바뀔 수 있으니 신청·계약 전에 위 기관에서 확인하세요."))
    return "".join(out)


def square_photo(query: str, name: str, used: set[str]) -> str:
    """Pexels or Pixabay (random order), centre-cropped to 1:1. Returns repo path or ''."""
    from PIL import Image

    def pexels(key):
        r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                         params={"query": query, "per_page": 30}, timeout=15)
        r.raise_for_status()
        return [(f"pexels:{x['id']}", x["src"]["large2x"]) for x in r.json().get("photos", [])]

    def pixabay(key):
        r = requests.get("https://pixabay.com/api/", params={"key": key, "q": query, "image_type": "photo",
                         "safesearch": "true", "min_width": 1000, "per_page": 30}, timeout=15)
        r.raise_for_status()
        return [(f"pixabay:{x['id']}", x["largeImageURL"]) for x in r.json().get("hits", [])]

    sources = [(pexels, os.getenv("PEXELS_API_KEY", "").strip()), (pixabay, os.getenv("PIXABAY_KEY", "").strip())]
    random.shuffle(sources)
    for search, key in sources:
        if not key:
            continue
        try:
            found = search(key)
        except Exception as exc:
            print(f"image search failed: {type(exc).__name__}")
            continue
        for ident, url in found:
            if ident in used:
                continue
            try:
                res = requests.get(url, timeout=30)
                res.raise_for_status()
                img = Image.open(io.BytesIO(res.content)).convert("RGB")
            except Exception:
                continue
            side = min(img.size)
            left, top = (img.width - side) // 2, (img.height - side) // 2
            IMAGES.mkdir(parents=True, exist_ok=True)
            img.crop((left, top, left + side, top + side)).resize((1000, 1000)).save(IMAGES / f"{name}.jpg", quality=82)
            used.add(ident)
            return f"assets/tistory_images/week/{name}.jpg"
    return ""


def post_path(row: dict) -> Path:
    return WEEK / f"{row['blog']}-{row['date']}-{row['slot']}.json"


def history(blog: str) -> list[str]:
    import xml.etree.ElementTree as ET
    titles = []
    try:
        res = requests.get(f"https://{blog}.tistory.com/rss", timeout=20)
        res.raise_for_status()
        titles = [n.text or "" for n in ET.fromstring(res.content).findall(".//item/title")]
    except Exception as exc:
        print(f"{blog}: RSS unavailable ({type(exc).__name__})")
    for path in WEEK.glob(f"{blog}-*.json"):
        try:
            titles.append(json.loads(path.read_text(encoding="utf-8"))["title"])
        except (ValueError, KeyError, OSError):
            continue
    return [t for t in titles if t]


def write_one(row: dict, past: list[str], used: set[str], used_ids: Path) -> None:
    import economy_text
    import gemini_text
    from content_engine_policy_20261110 import text_fallback_models
    # Full flash models follow the accuracy rules better than the lite ones, so try them first.
    gemini_text.text_fallback_models = lambda lang: sorted(text_fallback_models(lang), key=lambda m: "lite" in m)
    issues: list[str] = []
    for _ in range(4):
        raw = economy_text.generate_text(prompt_for(row, issues), temperature=0.6,
                                         language="en" if is_english(row) else "ko")
        try:
            art = parse(raw)
            issues = check(art, row, past)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            issues = [f"invalid JSON ({type(exc).__name__})"]
        if not issues:
            break
    if issues:
        raise RuntimeError("; ".join(issues))
    body = render(art, row)
    image = square_photo(row["query"], post_path(row).stem, used)
    used_ids.write_text(json.dumps(sorted(used)), encoding="utf-8")
    tags = [re.sub(r"[#,<>]", "", str(t)).strip()[:30] for t in art.get("tags", [])]
    post = {"blog": row["blog"], "cat": row["cat"], "title": art["title"].strip(),
            "tags": ",".join(t for t in tags if t), "body": body, "image": image,
            "image_alt": art["title"].strip(), "scheduled_date": row["date"],
            "scheduled_at_kst": row["scheduled_at_kst"], "engine": economy_text.last_writer_model}
    post_path(row).write_text(json.dumps(post, ensure_ascii=False, indent=1), encoding="utf-8")
    past.append(post["title"])


def write_schedule(start: date) -> list[dict]:
    rows = []
    for path in sorted(WEEK.glob("*.json")):
        if path.name in ("SCHEDULE.json", "used-images.json"):
            continue
        post = json.loads(path.read_text(encoding="utf-8"))
        when = post.get("scheduled_at_kst")
        if when and when[:10] >= start.isoformat():
            rows.append({"file": path.name, "blog": post["blog"], "scheduled_at_kst": when,
                         "title": post["title"], "cat": post["cat"], "image": post.get("image", "")})
    rows.sort(key=lambda r: (r["scheduled_at_kst"], r["blog"]))
    (WEEK / "SCHEDULE.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return rows


def latest_plan() -> Path:
    plans = sorted((WEEK / "plan").glob("????-??-??.txt"))
    if not plans:
        raise SystemExit("no topic plan in data/tistory-week/plan")
    return plans[-1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default="", help="plan file; its name is the first publish date")
    ap.add_argument("--limit", type=int, default=0, help="write at most N posts (0 = all)")
    args = ap.parse_args()
    plan = Path(args.plan) if args.plan else latest_plan()
    start = date.fromisoformat(plan.stem)
    rows = sorted(assign_slots(read_plan(plan), start), key=lambda r: (r["date"], r["slot"], r["blog"]))
    todo = [r for r in rows if not post_path(r).exists()]
    if args.limit:
        todo = todo[: args.limit]
    used_ids = WEEK / "used-images.json"
    used = set(json.loads(used_ids.read_text())) if used_ids.exists() else set()
    pasts: dict[str, list[str]] = {}
    failed, made = [], 0
    for index, row in enumerate(todo, 1):
        past = pasts.setdefault(row["blog"], history(row["blog"]))
        try:
            write_one(row, past, used, used_ids)
            made += 1
            print(f"OK {index}/{len(todo)} {post_path(row).name}", flush=True)
        except Exception as exc:
            failed.append(f"{post_path(row).name}: {str(exc)[:160]}")
            print(f"FAIL {failed[-1]}", flush=True)
        time.sleep(float(os.getenv("BATCH_PAUSE", "4")))
    scheduled = write_schedule(start)
    report = ["## Tistory week batch", f"- written now: {made} / tried: {len(todo)}",
              f"- ready files: {len(scheduled)} / planned: {len(rows)}",
              f"- without image: {sum(1 for r in scheduled if not r['image'])}", *[f"- FAIL {f}" for f in failed]]
    print("\n".join(report))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write("\n".join(report) + "\n")
    return 1 if todo and not made else 0


if __name__ == "__main__":
    raise SystemExit(main())
