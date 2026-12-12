"""Batch check of the 12 Meta destinations (6 Instagram + 6 Threads). Never publishes.

For each destination it checks, in order:
  1. identity   - the token opens exactly the expected account
  2. limit      - the publishing-limit endpoint answers (write scope present)
  3. container  - (CREATE_CONTAINERS=true) an UNPUBLISHED media container is
                  created. A container is never shown to anyone; Meta discards
                  it after 24 hours unless a separate *_publish call is made,
                  and this script never makes that call.

Token values are never printed. Output: reports/meta_12_check.json and a
Korean table in the GitHub step summary.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from meta_system_user import FB_BASE, instagram_ids, system_token  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "config/meta_12_account_daily_policy.json").read_text(encoding="utf-8"))
LOCK = ROOT / "config/SNS_SIX_BRAND_IDENTITY_LOCK_2026-11-21.json"
TH_BASE = "https://graph.threads.net/v1.0"
IG_LOGIN_BASE = "https://graph.instagram.com/v25.0"
KST = timezone(timedelta(hours=9))
TEST_IMAGE = os.environ.get(
    "META_CHECK_IMAGE_URL",
    "https://raw.githubusercontent.com/huh0303-cmyk/-WP-QWEN-autobot/main/"
    "assets/blogger_images/blogger-pexels-6693978-b4d25cd1446a0c82.jpg")
FORBIDDEN_PATHS = ("media_publish", "threads_publish")


def call(url, token, method="GET", form=None):
    path = urllib.parse.urlparse(url).path.rstrip("/")
    if path.split("/")[-1] in FORBIDDEN_PATHS:
        raise RuntimeError("publish endpoint is not allowed in the check")
    body = urllib.parse.urlencode(form).encode() if form is not None else None
    headers = {"Authorization": "Bearer " + token, "User-Agent": "LondonProject-Meta12-Check/1.0"}
    if body:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers, method=method),
                                    timeout=40) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode("utf-8")).get("error", {})
            detail = f" code={err.get('code')} {str(err.get('message', ''))[:140]}"
        except Exception:
            detail = ""
        raise RuntimeError(f"HTTP {e.code}{detail}") from None
    except Exception as e:
        raise RuntimeError("request failed: " + type(e).__name__) from None


def lock_ids():
    try:
        data = json.loads(LOCK.read_text(encoding="utf-8"))
        return {b["instagram"]["handle"].lower(): str(b["instagram"].get("profile_id", "")) for b in data["brands"]}
    except Exception:
        return {}


def env_token(platform, key):
    prefix = f"META_{platform.upper()}_{key.upper()}"
    return os.environ.get(prefix + "_ACCESS_TOKEN", "").strip(), os.environ.get(prefix + "_USER_ID", "").strip()


def check_instagram(account, sys_ids, ids, make_container):
    handle = account["instagram"].lower()
    row = {"platform": "instagram", "account": handle}
    token = system_token()
    base = FB_BASE
    uid = sys_ids.get(handle) or ids.get(handle, "")
    row["token_source"] = "system_user" if token else "account_token"
    if not token:
        token, uid = env_token("instagram", account["key"])
        base = IG_LOGIN_BASE
    if not token:
        row.update(status="NO_TOKEN")
        return row
    try:
        if base == FB_BASE:
            if not uid:
                raise RuntimeError("not reachable with the system user (not assigned)")
            me = call(f"{base}/{uid}?fields=id,username", token)
            actual = str(me.get("username", "")).lower()
        else:
            me = call(f"{base}/me?fields=user_id,username", token)
            uid = str(me.get("user_id", ""))
            actual = str(me.get("username", "")).lower()
        if actual != handle:
            raise RuntimeError(f"identity mismatch (opened @{actual or '?'})")
        row["identity"] = True
        lim = call(f"{base}/{uid}/content_publishing_limit?fields=quota_usage,config", token)
        data = (lim.get("data") or [{}])[0]
        row["limit_ok"] = True
        row["used_24h"] = data.get("quota_usage")
        row["quota_24h"] = (data.get("config") or {}).get("quota_total")
        if make_container:
            c = call(f"{base}/{uid}/media", token, "POST",
                     {"image_url": TEST_IMAGE, "caption": "check container - not published"})
            row["container_created"] = bool(c.get("id"))
        row["status"] = "OK"
    except RuntimeError as e:
        row.update(status="FAIL", error=str(e)[:160])
    return row


def check_threads(account, make_container):
    handle = account["threads"].lower()
    row = {"platform": "threads", "account": handle, "token_source": "account_token"}
    token, uid = env_token("threads", account["key"])
    if not token:
        row.update(status="NO_TOKEN")
        return row
    try:
        me = call(f"{TH_BASE}/me?fields=id,username", token)
        actual = str(me.get("username", "")).lower()
        if actual != handle:
            raise RuntimeError(f"identity mismatch (opened @{actual or '?'})")
        uid = str(me.get("id", ""))
        row["identity"] = True
        lim = call(f"{TH_BASE}/{uid}/threads_publishing_limit?fields=quota_usage,config", token)
        data = (lim.get("data") or [{}])[0]
        row["limit_ok"] = True
        row["used_24h"] = data.get("quota_usage")
        row["quota_24h"] = (data.get("config") or {}).get("quota_total")
        if make_container:
            c = call(f"{TH_BASE}/{uid}/threads", token, "POST",
                     {"media_type": "TEXT", "text": "check container - not published"})
            row["container_created"] = bool(c.get("id"))
        row["status"] = "OK"
    except RuntimeError as e:
        row.update(status="FAIL", error=str(e)[:160])
    return row


def main():
    make_container = os.environ.get("CREATE_CONTAINERS", "true").lower() == "true"
    sys_ids = {}
    sys_note = "no system user token"
    if system_token():
        try:
            sys_ids = instagram_ids(system_token())
            sys_note = f"system user token ok; {len(sys_ids)} Instagram linked to Pages"
        except RuntimeError as e:
            sys_note = "system user lookup failed: " + str(e)[:120]
    ids = lock_ids()
    rows = []
    for account in POLICY["accounts"]:
        rows.append(check_instagram(account, sys_ids, ids, make_container))
        rows.append(check_threads(account, make_container))
    ok = sum(r["status"] == "OK" for r in rows)
    report = {"checked_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
              "publication_attempted": False, "containers_requested": make_container,
              "system_user": sys_note, "ok": ok, "total": len(rows), "destinations": rows}
    out = ROOT / "reports/meta_12_check.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"## 12계정 점검 (공개 발행 없음) — {ok}/{len(rows)} 통과\n\n")
            f.write(f"- 시스템 사용자 토큰: {sys_note}\n\n")
            f.write("| 채널 | 계정 | 결과 | 계정 일치 | 발행 한도 | 비공개 컨테이너 | 오류 |\n|---|---|---|---|---|---|---|\n")
            for r in rows:
                f.write(f"| {r['platform']} | @{r['account']} | {r['status']} | {'예' if r.get('identity') else '-'} | "
                        f"{(str(r.get('used_24h')) + '/' + str(r.get('quota_24h'))) if r.get('limit_ok') else '-'} | "
                        f"{'생성' if r.get('container_created') else '-'} | {r.get('error', '')} |\n")
    print(f"RESULT=CHECK_DONE ok={ok}/{len(rows)} publication_attempted=false")
    return 0 if ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
