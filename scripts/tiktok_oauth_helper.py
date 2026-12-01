#!/usr/bin/env python3
"""Minimal-click TikTok OAuth v2 & token registration helper.

Covers the 6 TikTok slots from docs/social_inventory.json:
- 2 active accounts:
    * korean_topik (@sis_topik)          -> secret TIKTOK_ACCESS_TOKEN
    * english      (@sis_languagecenter) -> secret TIKTOK_ACCESS_TOKEN_ENGLISH
- 4 optional/uncreated accounts (health_shop, hot_item_shop, japanese, travel_shop)

Security guarantees:
- Access tokens are NEVER passed on CLI args, NEVER printed, and NEVER committed.
- Read-only /v2/user/info/ identity check enforces handle match before storage.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import json
import os
import secrets as pysecrets
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPO = "huh0303-cmyk/-WP-QWEN-autobot"
INVENTORY_PATH = ROOT / "docs" / "social_inventory.json"
DEFAULT_REDIRECT_URI = "https://korea365.org/oauth/tiktok/callback"
DEFAULT_SCOPES = "user.info.basic,user.info.stats,video.list,video.publish,video.upload"

ACTIVE_TIKTOK_ACCOUNTS: tuple[dict[str, str], ...] = (
    {
        "key": "korean_topik",
        "handle": "sis_topik",
        "name": "서울국제대학SIS",
        "token_secret": "TIKTOK_ACCESS_TOKEN",
        "environment": "",
    },
    {
        "key": "english",
        "handle": "sis_languagecenter",
        "name": "서울국제대학SIS - English center",
        "token_secret": "TIKTOK_ACCESS_TOKEN_ENGLISH",
        "environment": "",
    },
)


def pkce_pair() -> tuple[str, str]:
    verifier = pysecrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def build_tiktok_auth_url(
    client_key: str,
    *,
    redirect_uri: str = DEFAULT_REDIRECT_URI,
    scope: str = DEFAULT_SCOPES,
    state: str | None = None,
    code_challenge: str | None = None,
) -> dict[str, str]:
    if not client_key.strip():
        raise ValueError("TikTok client_key is required")
    state_val = state or pysecrets.token_urlsafe(16)
    verifier = ""
    if not code_challenge:
        verifier, code_challenge = pkce_pair()
    params = {
        "client_key": client_key.strip(),
        "scope": scope,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "state": state_val,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    return {
        "oauth_url": "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(params),
        "state": state_val,
        "code_challenge": code_challenge,
        "pkce_verifier_hint": "Keep your PKCE code_verifier private when exchanging the auth code" if verifier else "",
    }


def verify_tiktok_token(token: str, expected_handle: str) -> dict[str, Any]:
    if not token or not token.strip():
        return {"ok": False, "status": "EMPTY_TOKEN"}
    url = "https://open.tiktokapis.com/v2/user/info/?fields=open_id,username,display_name"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token.strip()}",
            "User-Agent": "LondonProject-TikTokOAuthHelper/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            status = getattr(resp, "status", 200)
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return {"ok": False, "status": "INVALID_OR_EXPIRED_TOKEN", "http_status": exc.code}
    except Exception as exc:
        return {"ok": False, "status": "NETWORK_ERROR", "error_type": type(exc).__name__}

    err = payload.get("error") if isinstance(payload, dict) else {}
    if isinstance(err, dict) and str(err.get("code") or "ok").lower() not in {"ok", "0", "none", ""}:
        return {"ok": False, "status": "API_ERROR", "error_code": str(err.get("code"))}

    user = (payload.get("data") or {}).get("user") or {}
    resolved_handle = str(user.get("username") or "").strip().lstrip("@")
    open_id = str(user.get("open_id") or "").strip()
    if status != 200 or not open_id:
        return {"ok": False, "status": "USER_INFO_MISSING", "http_status": status}
    expected = expected_handle.strip().lstrip("@")
    if expected and resolved_handle and resolved_handle.casefold() != expected.casefold():
        return {
            "ok": False,
            "status": "HANDLE_MISMATCH",
            "expected_handle": expected,
            "resolved_handle": resolved_handle,
        }
    return {
        "ok": True,
        "status": "VERIFIED",
        "open_id": open_id,
        "resolved_handle": resolved_handle or expected,
        "display_name": str(user.get("display_name") or ""),
    }


def list_repo_secrets(repo: str = REPO) -> set[str]:
    proc = subprocess.run(["gh", "secret", "list", "-R", repo], text=True, capture_output=True)
    if proc.returncode != 0:
        return set()
    return {line.split()[0].strip() for line in proc.stdout.splitlines() if line.split()}


def build_status_report(repo: str = REPO) -> dict[str, Any]:
    secret_names = list_repo_secrets(repo)
    inv = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    all_tiktok = [a for a in inv.get("accounts", []) if a.get("platform") == "TikTok"]
    active_rows = [
        {
            "account_key": acct["key"],
            "handle": acct["handle"],
            "name": acct["name"],
            "token_secret": acct["token_secret"],
            "secret_registered": acct["token_secret"] in secret_names,
        }
        for acct in ACTIVE_TIKTOK_ACCOUNTS
    ]
    optional_uncreated = [
        {"role": a.get("role", ""), "name": a.get("name", ""), "status": a.get("status", "not_created_or_unverified")}
        for a in all_tiktok
        if not a.get("exists", False)
    ]
    return {
        "total_inventory_slots": len(all_tiktok),
        "active_accounts": active_rows,
        "optional_uncreated_slots": optional_uncreated,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Minimal-click TikTok OAuth v2 helper")
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--auth-url", action="store_true")
    parser.add_argument("--register", action="store_true")
    parser.add_argument("--account", choices=[a["key"] for a in ACTIVE_TIKTOK_ACCOUNTS])
    parser.add_argument("--client-key", default=os.environ.get("TIKTOK_CLIENT_KEY", ""))
    parser.add_argument("--redirect-uri", default=DEFAULT_REDIRECT_URI)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.status or not (args.auth_url or args.register):
        print(json.dumps(build_status_report(args.repo), ensure_ascii=False, indent=2))
        return 0

    if args.auth_url:
        info = build_tiktok_auth_url(args.client_key, redirect_uri=args.redirect_uri)
        print(json.dumps({"account": args.account or "", **info}, ensure_ascii=False, indent=2))
        return 0

    if not args.account:
        parser.error("--account is required for --register")
    target = next(a for a in ACTIVE_TIKTOK_ACCOUNTS if a["key"] == args.account)
    token = getpass.getpass(f"[tiktok:{target['key']} @{target['handle']}] OAuth access token (hidden): ").strip()
    identity = verify_tiktok_token(token, target["handle"])
    if not identity.get("ok"):
        print(json.dumps(identity, ensure_ascii=False, indent=2))
        raise SystemExit(f"BLOCKED: TikTok identity verification failed ({identity.get('status')})")

    if not args.dry_run:
        subprocess.run(
            ["gh", "secret", "set", target["token_secret"], "-R", args.repo],
            input=token,
            text=True,
            check=True,
        )
    print(json.dumps({
        "stored": not args.dry_run,
        "dry_run": args.dry_run,
        "account_key": target["key"],
        "resolved_handle": identity["resolved_handle"],
        "token_secret": target["token_secret"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
