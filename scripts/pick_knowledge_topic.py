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


NASA_TOPICS = [
    "Apollo 11 moon landing",
    "Voyager Golden Record",
    "Artemis program Moon",
    "Hubble Space Telescope",
    "James Webb Space Telescope",
    "International Space Station",
    "Mars Perseverance rover landing",
    "Cassini Saturn mission",
    "Space Shuttle launch",
    "Voyager Jupiter flyby",
    "Apollo 13",
    "Curiosity rover Mars",
]


SILENT_ERA_TOPICS = [
    "The Dawn of Cinema: Early Silent Film Pioneers and Masterpieces",
    "Charlie Chaplin: The Kid and The Tramp's Archival Journey",
    "Buster Keaton: The Art of Visual Stunts in Early Cinema",
    "Georges Méliès: Voyage Dans La Lune and Early Trick Films",
    "Silent Film Comedy: The Keystone Cops and Early Slapstick",
    "Early Animation: Winsor McCay and the Birth of Animated Film",
    "The Master of Suspense: Early Silent Thrillers and Film Noir Origins",
    "Metropolis and Expressionism: Visual Mastery in Silent Science Fiction",
    "The Gold Rush: Charlie Chaplin's Timeless Masterpiece",
    "Sherlock Jr.: Buster Keaton's Mind-Bending Physical Comedy",
]


RETRO_REELS_TOPICS = [
    "American Life in the 1970s: The Golden Age of Road Trips and Diners",
    "The Mid-Century Modern Home: 1950s Suburban Living and New Gadgets",
    "Main Street America: Downtowns, Department Stores, and Daily Life",
    "The 1960s Drive-In Era: Fast Food, Car Culture, and Rock & Roll",
    "Vintage American Supermarkets: How Food Shopping Was Transformed",
    "1950s American Kitchen: The Electric Appliances That Changed the Home",
    "American School Days in the 1960s: Classrooms, Playgrounds, and Cafeterias",
    "The Age of the Automobile: Classic American Highway Culture",
    "Everyday Technology of the 1970s: Living Rooms, Hi-Fi, and Early Gadgets",
    "The Summer Vacation in Vintage America: Motels, Campsites, and Beaches",
]


def invention_today(now: dt.datetime) -> str:
    seed = now.date().isoformat()
    rng = random.Random(seed)
    return rng.choice(INVENTIONS)


def nasa_today(now: dt.datetime) -> str:
    seed = now.date().isoformat()
    rng = random.Random(seed)
    return rng.choice(NASA_TOPICS)


def silent_era_today(now: dt.datetime) -> str:
    seed = now.date().isoformat()
    rng = random.Random(seed)
    return rng.choice(SILENT_ERA_TOPICS)


def retro_reels_today(now: dt.datetime) -> str:
    seed = now.date().isoformat()
    rng = random.Random(seed)
    return rng.choice(RETRO_REELS_TOPICS)


def pick_topic_for_channel(channel: str, now: dt.datetime | None = None) -> str:
    now = now or dt.datetime.now(KST)
    channel = channel.strip().lower()
    if channel == "history":
        return history_today(now)
    if channel == "invention":
        return invention_today(now)
    if channel == "nasa":
        return nasa_today(now)
    if channel == "silent_era":
        return silent_era_today(now)
    if channel == "retro_reels":
        return retro_reels_today(now)
    raise ValueError(f"Unsupported knowledge channel: {channel}")


def get_fallback_topics(channel: str) -> list[str]:
    channel = channel.strip().lower()
    if channel == "invention":
        return list(INVENTIONS)
    if channel == "nasa":
        return list(NASA_TOPICS)
    if channel == "silent_era":
        return list(SILENT_ERA_TOPICS)
    if channel == "retro_reels":
        return list(RETRO_REELS_TOPICS)
    return []


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    channel = sys.argv[1] if len(sys.argv) > 1 else ""
    now = dt.datetime.now(KST)
    if channel in ("history", "invention", "nasa", "silent_era", "retro_reels"):
        print(pick_topic_for_channel(channel, now))
        return
    raise SystemExit(f"unsupported channel: {channel}")


if __name__ == "__main__":
    main()
