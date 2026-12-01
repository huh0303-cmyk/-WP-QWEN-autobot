"""Fail-closed randomized publisher for six Instagram and six Threads accounts."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from content_engine_policy_20261110 import text_fallback_models  # noqa: E402
from meta_12_identity import validated_user_id  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "config/meta_12_account_daily_policy.json").read_text(encoding="utf-8"))
STATE = ROOT / "data/meta_12_publishing_receipts.json"
THREADS_STATE = ROOT / "data/threads_6_publishing_receipts.json"
READINESS = ROOT / "data/meta_12_destination_readiness.json"
QUEUE = ROOT / "data/meta_12_seoul_journal_queue.json"
KST = timezone(timedelta(hours=9))
REPO = "huh0303-cmyk/-WP-QWEN-autobot"
RETRYABLE_HTTP_CODES = frozenset({429, 500, 502, 503, 504})
ALLOWED_PERMALINK_HOSTS = {
    "instagram": frozenset({"instagram.com", "www.instagram.com"}),
    "threads": frozenset({"threads.net", "www.threads.net", "threads.com", "www.threads.com"}),
}


def api(url, token, method="GET", form=None):
    body = urllib.parse.urlencode(form).encode() if form is not None else None
    headers = {"Authorization": "Bearer " + token, "User-Agent": "LondonProject-Meta12-Publisher/1.0"}
    if body:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers, method=method), timeout=40) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError("Meta API HTTP " + str(e.code)) from None
    except Exception as e:
        raise RuntimeError("Meta API request failed: " + type(e).__name__) from None


def ready_gate():
    data = json.loads(READINESS.read_text(encoding="utf-8"))
    rows = data.get("targets", [])
    by = {(x.get("platform"), x.get("account_key")): x for x in rows}
    expected = {(p, a["key"]) for a in POLICY["accounts"] for p in POLICY["platforms"]}
    if set(by) != expected:
        return False, "readiness registry does not contain exactly 12 destinations"
    pending = [
        f"{p}:{k}"
        for (p, k), r in by.items()
        if not (
            r.get("identity_verified")
            and r.get("write_scope_verified")
            and str(r.get("test_public_url", "")).startswith("https://")
        )
    ]
    return (
        (not pending),
        ("all 12 destination tests verified" if not pending else "readiness incomplete: " + ",".join(sorted(pending))),
    )


def credentials():
    found = {}
    missing = []
    for a in POLICY["accounts"]:
        for p in POLICY["platforms"]:
            prefix = f"META_{p.upper()}_{a['key'].upper()}"
            token = os.environ.get(prefix + "_ACCESS_TOKEN", "").strip()
            uid = os.environ.get(prefix + "_USER_ID", "").strip()
            if not token:
                missing.append(prefix)
            found[(p, a["key"])] = (token, uid)
    return found, missing


def load_json_dict(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def already_reserved_or_published(slot_id: str, primary_state: dict, *extra_states: dict) -> bool:
    """Prevent duplicate publishing across both meta_12 and threads_6 receipt ledgers."""
    if slot_id in primary_state:
        return True
    return any(slot_id in other for other in extra_states if isinstance(other, dict))


def source_for(slot):
    if not next(a for a in POLICY["accounts"] if a["key"] == slot["account_key"]).get("source_required"):
        return None
    data = json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else {"items": {}}
    item = data.get("items", {}).get(slot["slot_id"])
    if (
        not item
        or item.get("reviewed") is not True
        or not str(item.get("source_url", "")).startswith("https://")
        or not item.get("verified_facts")
    ):
        raise RuntimeError("source-backed reviewed queue item required")
    return item


def gemini_models_for(account_language: str | None = None) -> list[str]:
    """Return ordered, verified Gemini model IDs: env override first, then policy fallback."""
    lang_code = "ko" if str(account_language or "").strip().lower() in {"ko", "korean", "한국어"} else "en"
    candidates: list[str] = []
    env_model = os.environ.get("META_GEMINI_FREE_MODEL", "").strip()
    if env_model:
        candidates.append(env_model)
    candidates.extend(text_fallback_models(lang_code))
    ordered: list[str] = []
    for name in candidates:
        if name and name not in ordered:
            ordered.append(name)
    return ordered


def _strip_json_fences(raw: str) -> str:
    text = str(raw or "").strip()
    match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.I | re.S)
    return match.group(1).strip() if match else text


def generate(account, platform, slot, source):
    keys = [
        k
        for k in (
            os.environ.get("GEMINI_API_KEY", "").strip(),
            os.environ.get("GEMINI_API_KEY_2", "").strip(),
            os.environ.get("GEMINI_API_KEY_3", "").strip(),
        )
        if k
    ]
    if not keys:
        raise RuntimeError("content-generation secret missing")
    if source:
        brief = "Verified source URL: " + source["source_url"] + "\nVerified facts: " + json.dumps(source["verified_facts"], ensure_ascii=False)
        content_rule = "Use only the listed verified facts. Include the source URL. Do not add claims."
    elif account["key"] in ("english_sos1", "japanese_sos1", "chinese_sos1", "korean_sos1"):
        brief = (
            "Create exactly three short practical beginner phrases in "
            + account["language"]
            + ". Include original script, Latin romanization, Korean phonetic reading, Korean meaning and English meaning. Keep each platform version self-contained."
        )
        content_rule = "Educational content only; do not invent facts or reuse a prior phrase. Image title/subtitle must be concise Latin characters (transliteration is allowed)."
    elif account["key"] == "seoul_jisoo1":
        brief = "Create one useful Seoul shopping or everyday lifestyle tip in Korean."
        content_rule = "No current prices, health treatment promises, fake rankings, or invented links."
    else:
        brief = "Create one concise neutral Korean politics/current-affairs post from the provided source brief."
        content_rule = "No unsupported claims, predictions, polling numbers or partisan insults."
    limit = 460 if platform == "threads" else 1700
    prompt = (
        f"Return strict JSON with keys caption, image_title, image_subtitle. Account={account['key']}; platform={platform}; slot={slot['slot_id']}. "
        f"Topic={account['topic']}. {brief} {content_rule} Caption <= {limit} characters. "
        f"image_title and image_subtitle must be ASCII Latin text, each <= 70 chars. Original, useful, no markdown fences."
    )
    models = gemini_models_for(account.get("language"))
    last_err = None
    for k in keys:
        for model_name in models:
            for attempt in range(2):
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
                req = urllib.request.Request(
                    url,
                    data=json.dumps(
                        {
                            "contents": [{"parts": [{"text": prompt}]}],
                            "generationConfig": {"temperature": 0.6, "responseMimeType": "application/json"},
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": k,
                        "User-Agent": "LondonProject-Meta12-Content/1.0",
                    },
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=40) as r:
                        payload = json.loads(r.read().decode("utf-8"))
                    raw = "".join(
                        part.get("text", "")
                        for c in payload.get("candidates", [])
                        for part in c.get("content", {}).get("parts", [])
                    )
                    post = json.loads(_strip_json_fences(raw))
                    caption = str(post.get("caption", "")).strip()
                    title = str(post.get("image_title", "")).strip()
                    subtitle = str(post.get("image_subtitle", "")).strip()
                    if caption and len(caption) <= limit and not (platform == "threads" and len(caption) > 500):
                        return {
                            "caption": caption,
                            "image_title": title[:70],
                            "image_subtitle": subtitle[:70],
                            "model": model_name,
                        }
                    last_err = f"content validation failed ({model_name})"
                except urllib.error.HTTPError as e:
                    last_err = f"content API HTTP {e.code} ({model_name})"
                    if e.code in RETRYABLE_HTTP_CODES and attempt == 0:
                        time.sleep(2)
                        continue
                    break
                except Exception as e:
                    last_err = f"content generation failed: {type(e).__name__} ({model_name})"
                    if attempt == 0:
                        time.sleep(1)
                        continue
                    break
    raise RuntimeError(last_err or "content generation exhausted all keys and models")


def _load_font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def make_image(path, account, slot, post):
    w, h = 1080, 1350
    colors = {
        "english_sos1": (18, 38, 74),
        "japanese_sos1": (106, 29, 51),
        "chinese_sos1": (120, 36, 33),
        "korean_sos1": (24, 72, 104),
        "seoul_jisoo1": (102, 53, 119),
        "seoul_journal1": (45, 55, 69),
    }
    im = Image.new("RGB", (w, h), colors.get(account["key"], (30, 41, 59)))
    d = ImageDraw.Draw(im)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = _load_font(font_path, 42)
    big = _load_font(bold_path, 70)
    small = _load_font(font_path, 30)
    d.rounded_rectangle((70, 75, 1010, 1275), radius=46, outline=(255, 255, 255), width=4)
    brand = account["key"].replace("_", " ").upper()
    d.text((115, 145), brand, font=font, fill=(255, 255, 255))
    d.line((115, 220, 965, 220), fill=(255, 255, 255), width=3)
    title = "".join(c for c in post["image_title"] if ord(c) < 128).strip() or "TODAY'S LESSON"
    subtitle = "".join(c for c in post["image_subtitle"] if ord(c) < 128).strip()
    d.text((115, 340), title[:32], font=big, fill=(255, 224, 105), spacing=12)
    wrapped = []
    for line in subtitle.splitlines() or ["A useful idea for today"]:
        wrapped.extend(textwrap.wrap(line, width=34) or [""])
    y = 500
    for line in wrapped[:5]:
        d.text((120, y), line, font=font, fill=(255, 255, 255))
        y += 68
    d.text((115, 1150), "LONDON PROJECT  •  " + slot["date_kst"], font=small, fill=(205, 218, 238))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, format="PNG", optimize=True)


def verify_media_url_ready(url: str, max_attempts: int = 6, delay: float = 2.0) -> None:
    """Confirm the committed raw GitHub asset is publicly reachable before API ingest."""
    parsed = urllib.parse.urlparse(str(url or ""))
    if parsed.scheme != "https" or not parsed.hostname:
        raise RuntimeError("Invalid public media URL")
    for attempt in range(max_attempts):
        for method in ("HEAD", "GET"):
            req = urllib.request.Request(url, headers={"User-Agent": "LondonProject-Meta12-MediaCheck/1.0"}, method=method)
            try:
                with urllib.request.urlopen(req, timeout=15) as r:
                    if 200 <= getattr(r, "status", 200) < 300:
                        return
            except urllib.error.HTTPError as e:
                if e.code == 405 and method == "HEAD":
                    continue
                break
            except Exception:
                break
        if attempt + 1 < max_attempts:
            time.sleep(delay)
    raise RuntimeError("Public media URL not reachable after commit")


def wait_for_container(base: str, container_id: str, token: str, platform: str, *, max_attempts: int | None = None, delay: float = 5.0) -> None:
    """Poll container processing status until FINISHED for both Instagram and Threads."""
    field = "status_code" if platform == "instagram" else "status"
    attempts = max_attempts if max_attempts is not None else (36 if platform == "instagram" else 12)
    for attempt in range(attempts):
        status = api(f"{base}/{container_id}?fields={field}", token).get(field)
        if status == "FINISHED":
            return
        if platform == "threads" and status is None:
            # Some Threads text containers omit status until ready; wait briefly once.
            time.sleep(delay)
            return
        if status not in ("IN_PROGRESS", "PUBLISHED"):
            raise RuntimeError(f"{platform.capitalize()} container processing failed: {status}")
        if status == "PUBLISHED":
            return
        if attempt + 1 < attempts:
            time.sleep(delay)
    raise RuntimeError(f"{platform.capitalize()} media processing timeout")


def verify_public_permalink(platform: str, post_id: str, verified_payload: dict) -> str:
    """Require exact published ID match and an official platform HTTPS permalink."""
    pid = str(post_id or "").strip()
    url = str((verified_payload or {}).get("permalink", "")).strip()
    parsed = urllib.parse.urlparse(url)
    allowed_hosts = ALLOWED_PERMALINK_HOSTS.get(platform, frozenset())
    host = (parsed.hostname or "").lower()
    if (
        not pid
        or str((verified_payload or {}).get("id", "")).strip() != pid
        or parsed.scheme != "https"
        or (allowed_hosts and host not in allowed_hosts)
    ):
        raise RuntimeError("Public permalink verification failed")
    return url


def commit(paths, message):
    if not paths:
        return
    subprocess.run(["git", "config", "user.name", "london-meta-bot"], cwd=ROOT, check=False)
    subprocess.run(["git", "config", "user.email", "actions@users.noreply.github.com"], cwd=ROOT, check=False)
    subprocess.run(["git", "add", *paths], cwd=ROOT, check=True, capture_output=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0:
        return
    subprocess.run(["git", "commit", "-m", message], cwd=ROOT, check=True, capture_output=True)
    # Another workflow or operator may update main after checkout. Rebase this
    # isolated receipt commit once before retrying; never force-push.
    push = subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT, text=True, capture_output=True)
    if push.returncode == 0:
        return
    fetch = subprocess.run(["git", "fetch", "origin", "main"], cwd=ROOT, text=True, capture_output=True)
    if fetch.returncode != 0:
        raise RuntimeError("GitHub receipt push failed; fetch failed: " + fetch.stderr[-500:].strip())
    rebase = subprocess.run(["git", "rebase", "origin/main"], cwd=ROOT, text=True, capture_output=True)
    if rebase.returncode != 0:
        subprocess.run(["git", "rebase", "--abort"], cwd=ROOT, capture_output=True)
        raise RuntimeError("GitHub receipt push failed; rebase conflict: " + rebase.stderr[-500:].strip())
    retry = subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT, text=True, capture_output=True)
    if retry.returncode != 0:
        raise RuntimeError("GitHub receipt push failed after one safe rebase retry: " + retry.stderr[-500:].strip())


def main():
    dry = os.environ.get("DRY_RUN", "false").lower() == "true"
    if not dry and os.environ.get("META_LIVE_PUBLISH", "false").lower() != "true":
        print("RESULT=BLOCKED_LIVE_SWITCH_OFF")
        return
    creds, missing = credentials()
    if missing:
        print("MISSING_CREDENTIALS " + ",".join(missing), flush=True)
    from meta_12_daily_schedule import plan

    now = datetime.now(KST)
    today = now.date().isoformat()
    state = load_json_dict(STATE)
    threads_state = load_json_dict(THREADS_STATE)
    due = []
    assets = []
    changed = False
    skipped = 0
    for slot in plan(today):
        if already_reserved_or_published(slot["slot_id"], state, threads_state):
            continue
        hh, mm = map(int, slot["time_kst"].split(":"))
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        delay = (now - target).total_seconds()
        if delay < 0 or delay > POLICY["daily_cadence"]["catchup_minutes"] * 60:
            continue
        if dry:
            print(f"DRY slot={slot['slot_id']} handle={slot['expected_handle']} at={slot['time_kst']}", flush=True)
            continue
        account = next(x for x in POLICY["accounts"] if x["key"] == slot["account_key"])
        token, uid = creds.get((slot["platform"], slot["account_key"]), ("", ""))
        if not token:
            skipped += 1
            print(f"SKIPPED_SLOT={slot['slot_id']} REASON=missing_token", flush=True)
            continue
        try:
            endpoint = (
                "https://graph.instagram.com/v25.0/me?fields=user_id,username"
                if slot["platform"] == "instagram"
                else "https://graph.threads.net/v1.0/me?fields=id,username"
            )
            me = api(endpoint, token)
            uid = validated_user_id(slot["platform"], me, slot["expected_handle"], uid)
            source = source_for(slot)
            post = generate(account, slot["platform"], slot, source)
            row = {
                "status": "ATTEMPT_RESERVED",
                "platform": slot["platform"],
                "account_key": account["key"],
                "expected_handle": slot["expected_handle"],
                "at_kst": now.isoformat(),
                "model": post.get("model", ""),
                "content_sha256": hashlib.sha256(post["caption"].encode()).hexdigest(),
            }
            if slot["platform"] in ("instagram", "threads"):
                asset = f"demo_assets/meta_12/{slot['slot_id'].replace(':', '_')}.png"
                asset_path = ROOT / asset
                make_image(asset_path, account, slot, post)
                row["image_path"] = asset
                row["image_url"] = f"https://raw.githubusercontent.com/{REPO}/main/{asset}"
                assets.append(asset)
            row["caption"] = post["caption"]
            state[slot["slot_id"]] = row
            due.append((slot, token, uid, row))
            changed = True
        except Exception as e:
            skipped += 1
            print(f"SKIPPED_SLOT={slot['slot_id']} REASON={str(e)[:120]}", flush=True)

    if changed:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        commit(assets + [str(STATE.relative_to(ROOT))], "meta: reserve verified 12-target slots and images")

    published = 0
    failed = 0
    for slot, token, uid, row in due:
        try:
            if row.get("image_url"):
                verify_media_url_ready(row["image_url"])
            if slot["platform"] == "instagram":
                base = "https://graph.instagram.com/v25.0"
                container = api(f"{base}/{uid}/media", token, "POST", {"image_url": row["image_url"], "caption": row["caption"]})
                cid = str(container.get("id", ""))
                if not cid:
                    raise RuntimeError("Instagram container missing")
                wait_for_container(base, cid, token, "instagram")
                result = api(f"{base}/{uid}/media_publish", token, "POST", {"creation_id": cid})
                pid = str(result.get("id", ""))
                verified = api(f"{base}/{pid}?fields=id,permalink,timestamp", token)
                url = verify_public_permalink("instagram", pid, verified)
            else:
                base = "https://graph.threads.net/v1.0"
                container = api(
                    f"{base}/{uid}/threads",
                    token,
                    "POST",
                    {"media_type": "IMAGE", "image_url": row["image_url"], "text": row["caption"]},
                )
                cid = str(container.get("id", ""))
                if not cid:
                    raise RuntimeError("Threads container missing")
                wait_for_container(base, cid, token, "threads")
                result = api(f"{base}/{uid}/threads_publish", token, "POST", {"creation_id": cid})
                pid = str(result.get("id", ""))
                verified = api(f"{base}/{pid}?fields=id,permalink", token)
                url = verify_public_permalink("threads", pid, verified)
            state[slot["slot_id"]].update(
                {
                    "status": "PUBLISHED",
                    "id": pid,
                    "public_url": url,
                    "published_at_kst": datetime.now(KST).isoformat(),
                }
            )
            published += 1
            print(f"PUBLISHED destination={slot['platform']}:{slot['expected_handle']} url={url}", flush=True)
        except Exception as e:
            failed += 1
            state[slot["slot_id"]].update({"status": "NEEDS_RECONCILIATION", "error": str(e)[:120]})
            print(f"NEEDS_RECONCILIATION destination={slot['platform']}:{slot['expected_handle']} error={str(e)[:120]}", flush=True)
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        changed = True
    if changed:
        try:
            commit([str(STATE.relative_to(ROOT))], "meta: record 12-target publication receipts")
        except Exception as e:
            print(f"COMMIT_WARNING error={str(e)[:120]}", flush=True)
    print(f"RESULT=DISPATCH_FINISHED reserved={len(due)} live_posts_attempted={len(due)} published={published} failed={failed} skipped={skipped}")


if __name__ == "__main__":
    main()
