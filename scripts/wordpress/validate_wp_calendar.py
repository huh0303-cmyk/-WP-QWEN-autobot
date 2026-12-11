#!/usr/bin/env python3
"""Validate WordPress 365-day topic calendars (read-only; does not publish).

Rules come from config/wordpress/wp_role_policy.json and
config/wordpress/wp_site_profiles.json. See docs/wordpress/01_TOPIC_KEYWORD_CALENDAR.md.

Usage:
    python scripts/wordpress/validate_wp_calendar.py config/wordpress/calendar/wp_ktrip365_2027.csv [...]
    python scripts/wordpress/validate_wp_calendar.py --allow-partial <file.csv>
"""
from __future__ import annotations

import argparse
import calendar
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROFILES = ROOT / "config" / "wordpress" / "wp_site_profiles.json"

COLUMNS = [
    "date", "slot_time_kst", "site_id", "category", "primary_keyword", "search_intent", "angle",
    "season_hook", "ymyl", "official_sources", "internal_links", "keyword_score", "score_evidence",
    "status", "post_url", "notes",
]
INTENTS = {"how_to", "compare", "cost", "eligibility", "schedule", "checklist", "explain"}
STATUSES = {"PLANNED", "LOCKED", "WRITING", "QA_PASS", "PUBLISHED", "HOLD"}
BANNED = [
    "ultimate guide", "complete guide", "comprehensive guide", "everything you need to know",
    "unlock", "discover the power", "총정리", "완벽 가이드",
]
YEAR_RE = re.compile(r"(?<!\d)(19|20)\d{2}(?!\d)")
URL_RE = re.compile(r"https?://[^\s;]+")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
MIN_SCORE = 70
MAX_CATEGORY_SHARE = 0.6
CROSS_SITE_DAYS = 30


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().casefold())


def load_profiles(path: Path = PROFILES) -> dict[str, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {site["site_id"]: site for site in data["sites"]}


def validate_rows(rows: list[dict], profiles: dict[str, dict], allow_partial: bool = False) -> list[str]:
    errors: list[str] = []
    if not rows:
        return ["empty calendar"]
    missing_cols = [c for c in COLUMNS if c not in rows[0]]
    if missing_cols:
        return [f"missing columns: {', '.join(missing_cols)}"]

    site_ids = {r["site_id"] for r in rows}
    if len(site_ids) != 1:
        return [f"one site per file required, found {sorted(site_ids)}"]
    site_id = site_ids.pop()
    profile = profiles.get(site_id)
    if profile is None:
        return [f"unknown site_id {site_id} (not an active WordPress blog in wp_site_profiles.json)"]
    allowed = set(profile["categories"]["allowed"])

    seen_dates: set[date] = set()
    seen_keywords: dict[str, int] = {}
    month_categories: dict[tuple[int, int], Counter] = defaultdict(Counter)

    for i, row in enumerate(rows, start=2):  # line 1 is the header
        where = f"line {i}"
        try:
            d = date.fromisoformat(row["date"].strip())
        except ValueError:
            errors.append(f"{where}: bad date {row['date']!r}")
            continue
        if d in seen_dates:
            errors.append(f"{where}: duplicate date {d}")
        seen_dates.add(d)

        m = TIME_RE.match(row["slot_time_kst"].strip())
        if not m:
            errors.append(f"{where}: slot_time_kst must be HH:MM")
        elif m.group(2) in {"00", "30"}:
            errors.append(f"{where}: slot_time_kst {row['slot_time_kst']} is on :00/:30 (use a random minute)")

        cat = row["category"].strip()
        if cat not in allowed:
            errors.append(f"{where}: category {cat!r} not in allowed {sorted(allowed)}")
        month_categories[(d.year, d.month)][cat] += 1

        kw = row["primary_keyword"].strip()
        if not kw:
            errors.append(f"{where}: empty primary_keyword")
        if YEAR_RE.search(kw):
            errors.append(f"{where}: year in primary_keyword {kw!r}")
        low = norm(kw) + " " + norm(row["angle"])
        for phrase in BANNED:
            if phrase in low:
                errors.append(f"{where}: banned template phrase {phrase!r}")
        key = norm(kw)
        if key and key in seen_keywords:
            errors.append(f"{where}: keyword repeats line {seen_keywords[key]} ({kw!r})")
        elif key:
            seen_keywords[key] = i

        if row["search_intent"].strip() not in INTENTS:
            errors.append(f"{where}: search_intent must be one of {sorted(INTENTS)}")

        ymyl = row["ymyl"].strip().upper()
        if ymyl not in {"TRUE", "FALSE"}:
            errors.append(f"{where}: ymyl must be TRUE or FALSE")
        elif ymyl == "TRUE" and len(set(URL_RE.findall(row["official_sources"]))) < 2:
            errors.append(f"{where}: YMYL row needs 2+ official source URLs")

        try:
            score = int(row["keyword_score"].strip())
            if not 0 <= score <= 100:
                raise ValueError
            if score < MIN_SCORE:
                errors.append(f"{where}: keyword_score {score} < {MIN_SCORE}")
        except ValueError:
            errors.append(f"{where}: keyword_score must be an integer 0-100")

        status = row["status"].strip()
        if status not in STATUSES:
            errors.append(f"{where}: status must be one of {sorted(STATUSES)}")
        if status in {"LOCKED", "WRITING", "QA_PASS", "PUBLISHED"} and not row["score_evidence"].strip():
            errors.append(f"{where}: {status} row needs score_evidence")
        if status == "PUBLISHED" and not row["post_url"].strip().startswith(profile["url"]):
            errors.append(f"{where}: PUBLISHED row needs post_url on {profile['url']}")

    if len(allowed) > 1:
        for (y, mo), counts in sorted(month_categories.items()):
            total = sum(counts.values())
            top_cat, top = counts.most_common(1)[0]
            if total >= 10 and top / total > MAX_CATEGORY_SHARE:
                errors.append(f"{y}-{mo:02d}: category {top_cat!r} is {top}/{total} (> {int(MAX_CATEGORY_SHARE*100)}%)")

    if seen_dates and not allow_partial:
        start, end = min(seen_dates), max(seen_dates)
        years = {d.year for d in seen_dates}
        if len(years) == 1:
            y = years.pop()
            expected = 366 if calendar.isleap(y) else 365
            if len(seen_dates) != expected:
                errors.append(f"calendar has {len(seen_dates)} days, expected {expected} for {y}")
        missing = [start + timedelta(n) for n in range((end - start).days + 1) if start + timedelta(n) not in seen_dates]
        if missing:
            errors.append(f"{len(missing)} missing dates, first {missing[0]}")
    return errors


def cross_site_errors(calendars: dict[str, list[dict]]) -> list[str]:
    errors: list[str] = []
    by_kw: dict[str, list[tuple[date, str]]] = defaultdict(list)
    for site_id, rows in calendars.items():
        for r in rows:
            try:
                by_kw[norm(r["primary_keyword"])].append((date.fromisoformat(r["date"].strip()), site_id))
            except ValueError:
                continue
    for kw, uses in by_kw.items():
        uses.sort()
        for (d1, s1), (d2, s2) in zip(uses, uses[1:]):
            if s1 != s2 and (d2 - d1).days < CROSS_SITE_DAYS:
                errors.append(f"keyword {kw!r} on {s1} {d1} and {s2} {d2} (< {CROSS_SITE_DAYS} days)")
    return errors


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--allow-partial", action="store_true", help="do not require a full 365/366-day year")
    args = ap.parse_args(argv)
    profiles = load_profiles()
    calendars: dict[str, list[dict]] = {}
    failed = False
    for path in args.files:
        rows = read_csv(path)
        errs = validate_rows(rows, profiles, allow_partial=args.allow_partial)
        if rows and "site_id" in rows[0]:
            calendars.setdefault(rows[0]["site_id"], []).extend(rows)
        print(f"{path}: {'OK' if not errs else f'{len(errs)} error(s)'} ({len(rows)} rows)")
        for e in errs[:200]:
            print(f"  - {e}")
        failed |= bool(errs)
    if len(calendars) > 1:
        errs = cross_site_errors(calendars)
        for e in errs[:200]:
            print(f"  - cross-site: {e}")
        failed |= bool(errs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
