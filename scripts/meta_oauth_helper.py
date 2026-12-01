#!/usr/bin/env python3
"""Hardened, minimal-click OAuth & token registration helper for Meta accounts.

Supports:
- Active 6-brand Instagram & Threads roster (config/meta_12_account_daily_policy.json)
- Legacy 5-account Instagram & Threads roster (config/meta_five_account_daily_policy.json)
- 3 active Facebook Pages (korean_topik, english, language)

Security guarantees:
- Tokens and app secrets are NEVER accepted via CLI args, NEVER printed, and NEVER committed.
- Read-only /me identity verification is mandatory before storing any credential.
- Secrets are passed to `gh secret set` via stdin only.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import secrets as pysecrets
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPO = "huh0303-cmyk/-WP-QWEN-autobot"
META_12_POLICY = ROOT / "config" / "meta_12_account_daily_policy.json"
LEGACY_5_POLICY = ROOT / "config" / "meta_five_account_daily_policy.json"
DEFAULT_META_APP_ID = "1383946033947009"
DEFAULT_REDIRECT_URI = "https://korea365.org/oauth/callback"

FACEBOOK_ACTIVE_PAGES: tuple[dict[str, str], ...] = (
    {
        "key": "korean_topik",
        "name": "서울국제대학 SIS - TOPIK Center",
        "profile_id": "61588777439380",
        "page_asset_id": "1128119143729384",
        "token_secret": "FB_PAGE_ACCESS_TOKEN",
        "id_secret": "FB_PAGE_ID",
        "environment": "",
    },
    {
        "key": "english",
        "name": "서울국제대학 SIS-ENGLISH Center",
        "profile_id": "61592457107609",
        "page_asset_id": "",
        "token_secret": "FB_PAGE_ACCESS_TOKEN_ENGLISH",
        "id_secret": "FB_PAGE_ID_ENGLISH",
        "environment": "social-publish",
    },
    {
        "key": "language",
        "name": "서울국제대학교 SIS - Language Center",
        "profile_id": "61593057083167",
        "page_asset_id": "",
        "token_secret": "FB_PAGE_ACCESS_TOKEN_LANGUAGE",
        "id_secret": "FB_PAGE_ID_LANGUAGE",
        "environment": "social-publish",
    },
)

SCOPES = {
    "instagram": "instagram_business_basic,instagram_business_content_publish,instagram_business_manage_insights",
    "threads": "threads_basic,threads_content_publish,threads_manage_insights",
    "facebook": "pages_show_list,pages_read_engagement,pages_manage_posts",
}


def load_targets(roster: str = "meta12") -> list[dict[str, Any]]:
    targets: list[dict[str, Any]] = []
    if roster == "legacy5":
        policy = json.loads(LEGACY_5_POLICY.read_text(encoding="utf-8-sig"))
        for platform in policy["platforms"]:
            for account in policy["accounts"]:
                handle = account.get("platform_handles", {}).get(platform, account["handle"])
                prefix = f"META_{platform.upper()}_{account['key'].upper()}"
                targets.append({
                    "platform": platform,
                    "account_key": account["key"],
                    "expected_handle": handle.lstrip("@"),
                    "token_secret": prefix + "_ACCESS_TOKEN",
                    "user_id_var": prefix + "_USER_ID",
                    "environment": "META-SOCIAL",
                })
    else:
        policy = json.loads(META_12_POLICY.read_text(encoding="utf-8"))
        for platform in policy["platforms"]:
            for account in policy["accounts"]:
                handle = account[platform]
                prefix = f"META_{platform.upper()}_{account['key'].upper()}"
                targets.append({
                    "platform": platform,
                    "account_key": account["key"],
                    "expected_handle": handle.lstrip("@"),
                    "token_secret": prefix + "_ACCESS_TOKEN",
                    "user_id_var": prefix + "_USER_ID",
                    "environment": "META-SOCIAL",
                })
    for page in FACEBOOK_ACTIVE_PAGES:
        targets.append({
            "platform": "facebook",
            "account_key": page["key"],
            "expected_handle": page["name"],
            "expected_page_ids": [x for x in (page["profile_id"], page["page_asset_id"]) if x],
            "token_secret": page["token_secret"],
            "user_id_var": page["id_secret"],
            "environment": page["environment"],
        })
    return targets


def build_auth_url(
    platform: str,
    *,
    app_id: str = DEFAULT_META_APP_ID,
    redirect_uri: str = DEFAULT_REDIRECT_URI,
    state: str | None = None,
) -> str:
    """Build an official Meta/Instagram/Threads OAuth consent URL with minimal scopes."""
    state_value = state or pysecrets.token_urlsafe(16)
    scope = SCOPES.get(platform)
    if not scope:
        raise ValueError(f"Unsupported platform: {platform}")
    if platform == "instagram":
        base = "https://www.instagram.com/oauth/authorize"
        params = {
            "enable_fb_login": "0",
            "force_authentication": "1",
            "client_id": app_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scope,
            "state": state_value,
        }
    elif platform == "threads":
        base = "https://threads.net/oauth/authorize"
        params = {
            "client_id": app_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scope,
            "state": state_value,
        }
    else:
        base = "https://www.facebook.com/v25.0/dialog/oauth"
        params = {
            "client_id": app_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scope,
            "state": state_value,
        }
    return f"{base}?{urllib.parse.urlencode(params)}"


def _http_get_json(url: str, *, headers: dict[str, str] | None = None) -> tuple[int, dict[str, Any]]:
    req = urllib.request.Request(
        url,
        headers=headers or {"User-Agent": "LondonProject-MetaOAuthHelper/1.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return getattr(resp, "status", 200), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
        except Exception:
            body = {}
        return exc.code, body if isinstance(body, dict) else {}
    except Exception as exc:
        return 0, {"error": {"message": type(exc).__name__}}


def verify_token_identity(platform: str, token: str, target: dict[str, Any]) -> dict[str, Any]:
    """Verify read-only /me identity and enforce exact account match before storage."""
    if not token or not token.strip():
        return {"ok": False, "status": "EMPTY_TOKEN"}
    token = token.strip()
    if platform == "instagram":
        url = "https://graph.instagram.com/v25.0/me?fields=user_id,username"
        status, payload = _http_get_json(
            url,
            headers={"Authorization": f"Bearer {token}", "User-Agent": "LondonProject-MetaOAuthHelper/1.0"},
        )
        resolved_id = str(payload.get("user_id") or payload.get("id") or "").strip()
        resolved_name = str(payload.get("username") or "").strip().lstrip("@")
        if status != 200 or not resolved_id.isdigit() or not resolved_name:
            return {"ok": False, "status": "INVALID_OR_EXPIRED_TOKEN", "http_status": status}
        expected = str(target.get("expected_handle") or "").strip().lstrip("@")
        if expected and resolved_name.casefold() != expected.casefold():
            return {
                "ok": False,
                "status": "HANDLE_MISMATCH",
                "expected_handle": expected,
                "resolved_handle": resolved_name,
            }
        return {"ok": True, "status": "VERIFIED", "resolved_id": resolved_id, "resolved_name": resolved_name}

    if platform == "threads":
        url = "https://graph.threads.net/v1.0/me?fields=id,username"
        status, payload = _http_get_json(
            url,
            headers={"Authorization": f"Bearer {token}", "User-Agent": "LondonProject-MetaOAuthHelper/1.0"},
        )
        resolved_id = str(payload.get("id") or "").strip()
        resolved_name = str(payload.get("username") or "").strip().lstrip("@")
        if status != 200 or not resolved_id.isdigit() or not resolved_name:
            return {"ok": False, "status": "INVALID_OR_EXPIRED_TOKEN", "http_status": status}
        expected = str(target.get("expected_handle") or "").strip().lstrip("@")
        if expected and resolved_name.casefold() != expected.casefold():
            return {
                "ok": False,
                "status": "HANDLE_MISMATCH",
                "expected_handle": expected,
                "resolved_handle": resolved_name,
            }
        return {"ok": True, "status": "VERIFIED", "resolved_id": resolved_id, "resolved_name": resolved_name}

    if platform == "facebook":
        url = "https://graph.facebook.com/v25.0/me?fields=id,name"
        status, payload = _http_get_json(
            url,
            headers={"Authorization": f"Bearer {token}", "User-Agent": "LondonProject-MetaOAuthHelper/1.0"},
        )
        resolved_id = str(payload.get("id") or "").strip()
        resolved_name = str(payload.get("name") or "").strip()
        if status != 200 or not resolved_id.isdigit():
            return {"ok": False, "status": "INVALID_OR_EXPIRED_TOKEN", "http_status": status}
        allowed_ids = [str(x) for x in target.get("expected_page_ids", []) if x]
        if allowed_ids and resolved_id not in allowed_ids:
            return {
                "ok": False,
                "status": "PAGE_ID_MISMATCH",
                "expected_page_ids": allowed_ids,
                "resolved_id": resolved_id,
                "resolved_name": resolved_name,
            }
        return {"ok": True, "status": "VERIFIED", "resolved_id": resolved_id, "resolved_name": resolved_name}

    return {"ok": False, "status": "UNSUPPORTED_PLATFORM"}


def exchange_long_lived_token(platform: str, short_token: str, app_secret: str, app_id: str = DEFAULT_META_APP_ID) -> dict[str, Any]:
    """Exchange a short-lived Meta/Instagram/Threads token for a 60-day long-lived token."""
    if platform == "instagram":
        query = urllib.parse.urlencode({
            "grant_type": "ig_exchange_token",
            "client_secret": app_secret,
            "access_token": short_token,
        })
        url = f"https://graph.instagram.com/access_token?{query}"
    elif platform == "threads":
        query = urllib.parse.urlencode({
            "grant_type": "th_exchange_token",
            "client_secret": app_secret,
            "access_token": short_token,
        })
        url = f"https://graph.threads.net/access_token?{query}"
    else:
        query = urllib.parse.urlencode({
            "grant_type": "fb_exchange_token",
            "client_id": app_id,
            "client_secret": app_secret,
            "fb_exchange_token": short_token,
        })
        url = f"https://graph.facebook.com/v25.0/oauth/access_token?{query}"
    status, payload = _http_get_json(url)
    new_token = str(payload.get("access_token") or "").strip()
    if status != 200 or not new_token:
        return {"ok": False, "http_status": status, "error": "Long-lived token exchange failed"}
    return {"ok": True, "access_token": new_token, "expires_in": payload.get("expires_in")}


def list_gh_secret_names(repo: str = REPO, env_name: str = "") -> set[str]:
    cmd = ["gh", "secret", "list", "-R", repo]
    if env_name:
        cmd.extend(["--env", env_name])
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0:
        return set()
    names = set()
    for line in proc.stdout.splitlines():
        parts = line.split()
        if parts:
            names.add(parts[0].strip())
    return names


def store_secret_stdin(name: str, value: str, *, repo: str = REPO, env_name: str = "", dry_run: bool = False) -> None:
    if dry_run:
        return
    cmd = ["gh", "secret", "set", name, "-R", repo]
    if env_name:
        cmd.extend(["--env", env_name])
    subprocess.run(cmd, input=value, text=True, check=True)


def store_variable(name: str, value: str, *, repo: str = REPO, env_name: str = "", dry_run: bool = False) -> None:
    if dry_run:
        return
    cmd = ["gh", "variable", "set", name, "-R", repo, "--body", value]
    if env_name:
        cmd.extend(["--env", env_name])
    subprocess.run(cmd, text=True, check=True)


def build_status_report(roster: str = "meta12", repo: str = REPO) -> list[dict[str, Any]]:
    targets = load_targets(roster)
    secret_cache: dict[str, set[str]] = {}
    rows: list[dict[str, Any]] = []
    for target in targets:
        env_name = target["environment"]
        if env_name not in secret_cache:
            secret_cache[env_name] = list_gh_secret_names(repo, env_name)
        present = target["token_secret"] in secret_cache[env_name]
        rows.append({
            "platform": target["platform"],
            "account_key": target["account_key"],
            "expected_handle": target["expected_handle"],
            "environment": env_name or "(repo)",
            "token_secret": target["token_secret"],
            "secret_registered": present,
        })
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Minimal-click Meta (Instagram/Threads/Facebook) OAuth helper")
    parser.add_argument("--roster", choices=["meta12", "legacy5"], default="meta12")
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--status", action="store_true", help="List registration status of all active Meta accounts")
    parser.add_argument("--auth-url", action="store_true", help="Print official OAuth URL for a platform/account")
    parser.add_argument("--register", action="store_true", help="Verify and save one account token privately via stdin")
    parser.add_argument("--platform", choices=["instagram", "threads", "facebook"])
    parser.add_argument("--account", help="Account key (e.g. english_sos1, seoul_jisoo1, korean_topik)")
    parser.add_argument("--app-id", default=os.environ.get("META_APP_ID", DEFAULT_META_APP_ID))
    parser.add_argument("--redirect-uri", default=DEFAULT_REDIRECT_URI)
    parser.add_argument("--exchange-long-lived", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Verify identity without modifying GitHub secrets")
    args = parser.parse_args(argv)

    if args.status or not (args.auth_url or args.register):
        report = build_status_report(args.roster, args.repo)
        print(json.dumps({"roster": args.roster, "total": len(report), "registered": sum(r["secret_registered"] for r in report), "accounts": report}, ensure_ascii=False, indent=2))
        return 0

    if not args.platform:
        parser.error("--platform is required for --auth-url or --register")

    if args.auth_url:
        url = build_auth_url(args.platform, app_id=args.app_id, redirect_uri=args.redirect_uri)
        print(json.dumps({"platform": args.platform, "account": args.account or "", "oauth_url": url}, ensure_ascii=False, indent=2))
        return 0

    if not args.account:
        parser.error("--account is required for --register")

    targets = load_targets(args.roster)
    target = next((t for t in targets if t["platform"] == args.platform and t["account_key"] == args.account), None)
    if not target:
        raise SystemExit(f"BLOCKED: unknown target {args.platform}:{args.account} in roster={args.roster}")

    token = getpass.getpass(f"[{args.platform}:{args.account}] Access token (hidden): ").strip()
    if args.exchange_long_lived:
        app_secret = getpass.getpass("Meta App Secret (hidden): ").strip()
        exchanged = exchange_long_lived_token(args.platform, token, app_secret, app_id=args.app_id)
        if not exchanged.get("ok"):
            raise SystemExit(f"BLOCKED: {exchanged.get('error', 'token exchange failed')}")
        token = exchanged["access_token"]

    identity = verify_token_identity(args.platform, token, target)
    if not identity.get("ok"):
        print(json.dumps(identity, ensure_ascii=False, indent=2))
        raise SystemExit(f"BLOCKED: identity verification failed ({identity.get('status')})")

    env_name = target["environment"]
    store_secret_stdin(target["token_secret"], token, repo=args.repo, env_name=env_name, dry_run=args.dry_run)
    if args.platform == "facebook":
        store_secret_stdin(target["user_id_var"], identity["resolved_id"], repo=args.repo, env_name=env_name, dry_run=args.dry_run)
    else:
        store_variable(target["user_id_var"], identity["resolved_id"], repo=args.repo, env_name=env_name, dry_run=args.dry_run)

    print(json.dumps({
        "stored": not args.dry_run,
        "dry_run": args.dry_run,
        "platform": args.platform,
        "account_key": args.account,
        "resolved_name": identity["resolved_name"],
        "resolved_id": identity["resolved_id"],
        "token_secret": target["token_secret"],
        "environment": env_name or "(repo)",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
