"""Read a token privately; verify ownership before GitHub environment storage."""
from __future__ import annotations

import argparse
import getpass
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from meta_account_preflight import expected_handle, load_policy, verify_identity  # noqa: E402
from meta_oauth_helper import load_targets, verify_token_identity  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--platform", choices=["instagram", "threads"], required=True)
    p.add_argument("--account", required=True)
    p.add_argument("--roster", choices=["auto", "meta12", "legacy5"], default="auto")
    args = p.parse_args()

    meta12_targets = [t for t in load_targets("meta12") if t["platform"] == args.platform]
    match = next((t for t in meta12_targets if t["account_key"] == args.account), None)

    token = getpass.getpass("Access token (hidden): ").strip()
    repo = "huh0303-cmyk/-WP-QWEN-autobot"

    if match and args.roster in ("auto", "meta12"):
        identity = verify_token_identity(args.platform, token, match)
        if not identity.get("ok"):
            raise SystemExit(f"BLOCKED: {identity.get('status', 'token could not be verified')}")
        prefix = f"META_{args.platform.upper()}_{args.account.upper()}"
        subprocess.run(["gh", "secret", "set", prefix + "_ACCESS_TOKEN", "-R", repo,
                        "--env", "META-SOCIAL"], input=token, text=True, check=True)
        subprocess.run(["gh", "variable", "set", prefix + "_USER_ID", "-R", repo,
                        "--env", "META-SOCIAL", "--body", identity["resolved_id"]], check=True)
        print(json.dumps({"stored": True, "platform": args.platform,
            "handle": identity["resolved_name"], "environment": "META-SOCIAL"}))
        return

    policy = load_policy()
    account = next(a for a in policy["accounts"] if a["key"] == args.account)
    identity = verify_identity(args.platform, token)
    if identity.get("status") != "IDENTITY_RESPONSE_OK":
        raise SystemExit("BLOCKED: token could not be verified")
    if identity["resolved_username"].casefold() != expected_handle(account, args.platform).casefold():
        raise SystemExit("BLOCKED: token belongs to a different account")
    prefix = f"META_{args.platform.upper()}_{args.account.upper()}"
    # stdin avoids command-line/process-list disclosure.
    subprocess.run(["gh", "secret", "set", prefix + "_ACCESS_TOKEN", "-R", repo,
                    "--env", "META-SOCIAL"], input=token, text=True, check=True)
    subprocess.run(["gh", "variable", "set", prefix + "_USER_ID", "-R", repo,
                    "--env", "META-SOCIAL", "--body", identity["resolved_user_id"]], check=True)
    print(json.dumps({"stored": True, "platform": args.platform,
        "handle": identity["resolved_username"], "environment": "META-SOCIAL"}))


if __name__ == "__main__":
    main()
