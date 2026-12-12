"""Read-only check of META_SYSTEM_USER_TOKEN. Never publishes, never prints the token."""
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from meta_system_user import FB_BASE, _get, assigned_pages, system_token  # noqa: E402
from pathlib import Path  # noqa: E402

LOCK = Path(__file__).resolve().parents[1] / "config/SNS_SIX_BRAND_IDENTITY_LOCK_2026-11-21.json"


def known_ids():
    """Instagram profile IDs recorded in the identity lock (handle -> id)."""
    try:
        data = json.loads(LOCK.read_text(encoding="utf-8"))
        return {b["instagram"]["handle"].lower(): str(b["instagram"].get("profile_id", "")) for b in data["brands"]}
    except Exception:
        return {}

EXPECTED_IG = ["korean_sos1", "english_sos1", "japanese_sos1", "chinese.sos1", "seoul_jisoo1", "seoul_journal1"]
NEEDED = ["instagram_basic", "instagram_content_publish", "pages_show_list",
          "pages_read_engagement", "pages_manage_posts", "business_management"]


def main():
    token = system_token()
    report = {"token_present": bool(token), "publication_attempted": False}
    if not token:
        report["status"] = "MISSING_SECRET"
        return finish(report, 1)
    try:
        dbg = _get("/debug_token", token, input_token=token).get("data", {})
        report["valid"] = bool(dbg.get("is_valid"))
        exp = dbg.get("expires_at")
        report["expires"] = "NEVER" if exp in (0, None) else exp
        report["token_type"] = dbg.get("type")
        granted = set(dbg.get("scopes") or [])
        report["missing_permissions"] = [p for p in NEEDED if p not in granted]
    except RuntimeError as e:
        report["status"] = "TOKEN_REJECTED"
        report["error"] = str(e)
        return finish(report, 1)
    pages = assigned_pages(token)
    report["pages"] = [{"page": p.get("name"), "instagram": (p.get("instagram_business_account") or {}).get("username")} for p in pages]
    linked = {str((p.get("instagram_business_account") or {}).get("username", "")).lower():
              (p.get("instagram_business_account") or {}).get("id") for p in pages}
    rows = []
    ids = known_ids()
    for h in EXPECTED_IG:
        row = {"instagram": h, "linked_to_page": h in linked}
        ig_id = linked.get(h)
        if not ig_id and ids.get(h):
            # Assigned to the system user without a Page link: try the recorded profile ID.
            try:
                found = _get(f"/{ids[h]}", token, fields="id,username")
                row["direct_access"] = str(found.get("username", "")).lower() == h
                if row["direct_access"]:
                    ig_id = ids[h]
                else:
                    row["direct_username"] = found.get("username")
            except RuntimeError as e:
                row["direct_access"] = False
                row["direct_error"] = str(e)
        if ig_id:
            try:
                _get(f"/{ig_id}/content_publishing_limit", token, fields="quota_usage")
                row["can_publish"] = True
            except RuntimeError as e:
                row["can_publish"] = False
                row["error"] = str(e)
        rows.append(row)
    report["instagram"] = rows
    ok = report["valid"] and not report["missing_permissions"] and all(r.get("can_publish") for r in rows)
    report["status"] = "OK" if ok else "INCOMPLETE"
    return finish(report, 0 if ok else 1)


def finish(report, code):
    print(json.dumps(report, ensure_ascii=False, indent=2))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("## Meta 시스템 사용자 토큰 점검 (발행 없음)\n\n")
            f.write(f"- 상태: {report.get('status')} / 만료: {report.get('expires', '-')} / 빠진 권한: {', '.join(report.get('missing_permissions', [])) or '없음'}\n")
            for p in report.get("pages", []):
                f.write(f"- 페이지 {p['page']} → 인스타 {p['instagram'] or '연결 없음'}\n")
            for r in report.get("instagram", []):
                f.write(f"- @{r['instagram']}: {'발행 가능' if r.get('can_publish') else ('페이지 연결 없음' if not r['linked_to_page'] and not r.get('direct_access') else '권한 오류')}\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
