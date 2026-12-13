#!/usr/bin/env python3
"""k-health365: find (and with --apply, remove) duplicate AdSense loader code.

Report mode (default) is read-only. Apply mode changes only the code of the
snippets named by --keep/--strip ids, after saving a backup of each snippet to
data/khealth_adsense_dedupe_backup.json. AdSense settings are never touched.
"""
import argparse
import json
import os
import re
from pathlib import Path

import requests

SITE = "https://k-health365.com"
USER = os.getenv("WP_USER", "").strip() or "huh0303@gmail.com"
PW = os.getenv("KHEALTH365COM", "").strip()
LOADER = re.compile(r'<script[^>]*adsbygoogle\.js[^>]*>\s*</script>\s*\n?', re.I)
DELAYED = re.compile(r"<script>\s*window\.addEventListener\('load',\s*function\(\)\s*\{\s*setTimeout\(function\(\)\s*\{\s*var script = document\.createElement\('script'\);\s*script\.src = 'https://pagead2\.googlesyndication\.com/pagead/js/adsbygoogle\.js[^']*';.*?</script>\s*\n?", re.S)
BACKUP = Path("data/khealth_adsense_dedupe_backup.json")


def api(method, path, **kw):
    r = requests.request(method, f"{SITE}/wp-json/{path}", auth=(USER, PW), timeout=45, **kw)
    return r


def snippets():
    r = api("GET", "code-snippets/v1/snippets", params={"per_page": 100})
    r.raise_for_status()
    data = r.json()
    return data if isinstance(data, list) else data.get("data", data.get("items", []))


def live_count():
    h = requests.get(SITE + "/", headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text
    return len(re.findall(r"adsbygoogle\.js", h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--strip-ids", default="", help="comma ids: remove loader tags from these snippets")
    ap.add_argument("--strip-delayed-ids", default="", help="comma ids: remove the 3-second delayed loader")
    a = ap.parse_args()
    if not PW:
        raise SystemExit("Missing KHEALTH365COM secret")
    print("live adsbygoogle.js count on home page:", live_count())
    snips = snippets()
    print(f"snippets total {len(snips)}")
    hits = []
    for s in snips:
        code = s.get("code") or ""
        if "adsbygoogle" in code or "ca-pub" in code:
            hits.append(s)
            print(f"\n--- id={s.get('id')} name={s.get('name')!r} active={s.get('active')} scope={s.get('scope')} priority={s.get('priority')} loaders={len(LOADER.findall(code))} delayed={len(DELAYED.findall(code))}")
            print(code[:1500])
    wp = api("GET", "wpcode/v1/headers-footers")
    print("\nwpcode headers-footers:", wp.status_code, (wp.text or "")[:600])
    if not a.apply:
        return
    strip = {int(x) for x in a.strip_ids.split(",") if x.strip()}
    strip_delayed = {int(x) for x in a.strip_delayed_ids.split(",") if x.strip()}
    backup = {"site": SITE, "snippets": [s for s in hits if int(s.get("id")) in strip | strip_delayed]}
    BACKUP.parent.mkdir(parents=True, exist_ok=True)
    BACKUP.write_text(json.dumps(backup, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in hits:
        sid = int(s.get("id"))
        if sid not in strip | strip_delayed:
            continue
        code = s.get("code") or ""
        new = code
        if sid in strip:
            new = LOADER.sub("", new)
        if sid in strip_delayed:
            new = DELAYED.sub("", new)
        if new == code:
            print(f"id={sid}: nothing to change")
            continue
        payload = {"name": s.get("name"), "code": new, "scope": s.get("scope"), "active": s.get("active"), "priority": s.get("priority")}
        r = api("POST", f"code-snippets/v1/snippets/{sid}", json=payload)
        print(f"id={sid}: saved HTTP {r.status_code}")
        r.raise_for_status()
    print("live adsbygoogle.js count after:", live_count())


if __name__ == "__main__":
    main()
