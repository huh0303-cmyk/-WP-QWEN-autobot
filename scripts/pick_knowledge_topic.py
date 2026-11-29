#!/usr/bin/env python3
"""Select date-correct subjects for the knowledge-channel pipelines."""
from __future__ import annotations

import datetime as dt
import random
import sys

import requests

KST = dt.timezone(dt.timedelta(hours=9))


def history_events(now: dt.datetime) -> list[dict]:
    url = f"https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/events/{now.month:02d}/{now.day:02d}"
    response = requests.get(url, headers={"User-Agent": "Korea365KnowledgeChannels/1.0"}, timeout=30)
    response.raise_for_status()
    candidates = []
    for event in response.json().get("events", []):
        if not event.get("text") or not isinstance(event.get("year"), int) or not event.get("pages"):
            continue
        sources = [p.get("content_urls", {}).get("desktop", {}).get("page", "") for p in event["pages"]]
        candidates.append({"year": event["year"], "text": event["text"], "sources": [s for s in sources if s], "coverage": len(event["pages"])})
    if len(candidates) < 2:
        raise RuntimeError("Fewer than two sourced events for today's date")
    # Rotate among well-sourced events across years; don't always repeat the same top two.
    pool = sorted(candidates, key=lambda e: (-e['coverage'], -e['year']))[:min(12, len(candidates))]
    seed = now.date().isoformat()
    rng = random.Random(seed)
    selected = rng.sample(pool, 2)
    return sorted(selected, key=lambda e: e['year'], reverse=True)


def history_today(now: dt.datetime) -> str:
    return f"{now.strftime('%B %d')} — Today in World History: " + " | ".join(f"{e['year']}: {e['text']}" for e in history_events(now))


INVENTIONS = [
    "The Printing Press: The Machine That Ignited the Modern Mind",
    "The Steam Engine: Powering the Industrial Revolution",
    "Penicillin: The Accidental Mold That Saved 200 Million Lives",
    "The Electric Light Bulb: Edison, Swan, and the Race to End Darkness",
    "The Radio: How Marconi and Tesla Harnessed Invisible Waves",
    "The Airplane: How the Wright Brothers Conquered Gravity",
    "The Telephone: Bell, Gray, and the Dawn of Instant Speech",
    "The Transistor: The Microscopic Miracle Behind the Digital Age",
    "The Compass: The Lodestone Needle That Mapped the Oceans",
    "The Microscope: Van Leeuwenhoek and the Hidden Universe of Microbes",
    "The Television: Farnsworth, Baird, and the Electric Eye",
    "The Computer: From Babbage's Gears to Silicon Logic",
    "Refrigeration: How Controlling Cold Transformed Human Nutrition",
    "Photography: Capturing Fleeting Light into Permanent History",
    "The Automobile: Benz, Ford, and the Liberation of Distance",
]


def invention_today(now: dt.datetime) -> str:
    seed = now.date().isoformat()
    rng = random.Random(seed)
    return rng.choice(INVENTIONS)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    channel = sys.argv[1] if len(sys.argv) > 1 else ""
    now = dt.datetime.now(KST)
    if channel == "history":
        print(history_today(now))
        return
    if channel == "invention":
        print(invention_today(now))
        return
    raise SystemExit(f"unsupported channel: {channel}")


if __name__ == "__main__":
    main()
