import json
from urllib.parse import unquote, urlsplit

from khealth_trash_redirect_sources import MANIFEST, wp, verify_redirect

row = next(row for row in json.loads(MANIFEST.read_text(encoding="utf-8")) if row["id"] == 3410)
endpoint = "/3410"
saved = wp("GET", endpoint, params={"context": "edit", "_fields": "id,status,slug"})
slug = unquote(urlsplit(row["url"]).path.rstrip("/").rsplit("/", 1)[-1])
if saved["status"] == "trash":
    saved = wp("POST", endpoint, json={"status": "publish", "slug": slug})
if saved["status"] != "publish":
    raise RuntimeError("WordPress did not restore publish status")
verified = verify_redirect(row)
print(f"3410 restored to publish; original 301 destination verified: {verified}", flush=True)
if not verified:
    raise RuntimeError("Original destination still differs")
