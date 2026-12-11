"""Trash only the 36 approved redirect sources, checking each redirect afterward."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urlsplit

import requests

BASE = "https://k-health365.com"
API = BASE + "/wp-json/wp/v2/posts"
AUTH = ("huh0303@gmail.com", os.environ["KHEALTH365COM"])
MANIFEST = Path("reports/khealth-task-b-preflight-20261211.json")
RESULT = Path("khealth_noindex_result.json")
DRY_RUN = os.environ.get("DRY_RUN") != "false"


def location(url):
    part = urlsplit(url)
    return part.scheme, part.hostname, unquote(part.path).rstrip("/")


def verify_redirect(row):
    response = requests.get(
        row["url"], timeout=25, headers={"Cache-Control": "no-cache"}
    )
    return (
        [hop.status_code for hop in response.history] == [301]
        and response.status_code == 200
        and location(response.url) == location(row["final"])
    )


def wp(method, endpoint="", **kwargs):
    response = requests.request(
        method, API + endpoint, auth=AUTH, timeout=30, **kwargs
    )
    if not response.ok:
        raise RuntimeError(f"WordPress returned HTTP {response.status_code} for {endpoint}")
    return response.json()


def main():
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ids = {row["id"] for row in rows}
    sources = {location(row["url"]) for row in rows}
    targets = {location(row["final"]) for row in rows}
    if len(rows) != 36 or len(ids) != 36 or len(sources) != 36 or sources & targets:
        raise RuntimeError("Unexpected scope or redirect destination overlap")
    if any(key[:2] != ("https", "k-health365.com") for key in sources | targets):
        raise RuntimeError("Unexpected redirect host")
    public = wp("GET", params={
        "include": ",".join(map(str, sorted(ids))),
        "per_page": 100,
        "context": "edit",
        "status": "publish,trash",
        "_fields": "id,link,status",
    })
    by_id = {item["id"]: item for item in public}
    if by_id.keys() != ids:
        raise RuntimeError("Live IDs differ from the approved manifest")
    for row in rows:
        item = by_id[row["id"]]
        if item["status"] == "publish" and location(item["link"]) != location(row["url"]):
            raise RuntimeError(f"Permalink changed for {row['id']}")
    with ThreadPoolExecutor(max_workers=6) as pool:
        if not all(pool.map(verify_redirect, rows)):
            raise RuntimeError("Preflight redirect mismatch")
    receipts = []
    RESULT.write_text(json.dumps({"preflight": 36, "dry_run": DRY_RUN, "posts": receipts}), encoding="utf-8")
    if DRY_RUN:
        print("Preflight verified 36 redirects. No writes.")
        return
    for row in rows:
        pid = row["id"]
        entry = {"id": pid, "status_before": by_id[pid]["status"]}
        receipts.append(entry)
        try:
            if entry["status_before"] == "publish":
                wp("DELETE", f"/{pid}", params={"force": "false"})
            saved = wp("GET", f"/{pid}", params={"context": "edit", "_fields": "id,status"})
            entry["status_after"] = saved["status"]
            entry["redirect_verified"] = verify_redirect(row)
            if entry["status_after"] != "trash" or not entry["redirect_verified"]:
                raise RuntimeError(f"Stopped after verification failure for {pid}")
            print(f"{pid}: trash, 301 -> 200", flush=True)
        finally:
            RESULT.write_text(json.dumps({"preflight": 36, "dry_run": False, "posts": receipts}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
