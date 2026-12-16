"""Editable production modes and source-rights gates for local previews."""
from pathlib import Path

from .common import DATA, FactoryError, load_json


PROFILES = DATA / "style_profiles.json"
ALIASES = {"travel": "travel_hotel", "hotel": "travel_hotel"}


def all_profiles():
    profiles = load_json(PROFILES)
    if len(profiles) != 9:
        raise FactoryError("style_profiles.json must define exactly nine modes")
    return profiles


def profile(category):
    profiles = all_profiles()
    category = ALIASES.get(category, category)
    if category not in profiles:
        raise FactoryError(f"Unknown mode: {category}")
    return profiles[category]


def apply_profile(script):
    p = profile(script["category"])
    script.setdefault("badge", p["badge"])
    script.setdefault("look", {}).update({k: v for k, v in p["look"].items()
                                           if k not in script.get("look", {})})
    script.setdefault("destination", p["destination"])
    script.setdefault("cta_line", p["cta_line"])
    script.setdefault("mode", "click")
    return script


def apply_reference(script, report):
    """Transfer measurable general style, never source content or original graphics."""
    measurements = report.get("measurements")
    if not measurements:
        raise FactoryError("Reference video has no measured frames or cut timing")
    colors = measurements.get("palette_approx") or []
    accent = next((color for color in colors if len(color) == 7 and
                   max(int(color[i:i + 2], 16) for i in (1, 3, 5)) -
                   min(int(color[i:i + 2], 16) for i in (1, 3, 5)) >= 50), None)
    if accent:
        script.setdefault("look", {})["highlight"] = accent.lstrip("#")
    pace = measurements.get("average_scene_seconds")
    if pace and 1.0 <= pace <= 8.0:
        for scene in script.get("scenes", []):
            scene.setdefault("hold", pace)
    script["reference_style"] = {"url": report["reference_url"],
                                 "average_scene_seconds": pace,
                                 "hook_first_cut_seconds": measurements.get("hook_first_cut_seconds"),
                                 "palette_approx": colors,
                                 "transfer_limit": "Only measurable timing and palette; no source footage or script"}
    return script


def check_rights(script):
    p = profile(script["category"])
    if p["media_policy"] == "licensed_original":
        proof = script.get("rights", {})
        required = ("owner", "source_url", "license_scope", "evidence")
        if any(not proof.get(k) for k in required):
            raise FactoryError("Original footage requires owner, source URL, license scope and local evidence")
        evidence = Path(proof["evidence"])
        if not evidence.is_file() or not evidence.stat().st_size:
            raise FactoryError("Original footage rights evidence file is missing")
        if not all(sc.get("clip") and Path(sc["clip"]).is_file() for sc in script["scenes"]):
            raise FactoryError("Original footage mode requires reviewed local clips for every scene")
        if script["category"] in {"reaction", "politics"}:
            raise FactoryError("This mode needs original-voice preservation and subtitle review; rendering is held")
    return True
