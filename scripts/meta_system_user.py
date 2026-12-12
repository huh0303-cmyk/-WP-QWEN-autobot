"""Meta Business system-user token helpers (Instagram + Facebook Pages).

One non-expiring token (META_SYSTEM_USER_TOKEN) replaces the per-account
Instagram-login tokens, which Meta invalidates whenever an account password
changes. Never prints token values.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

FB_BASE = "https://graph.facebook.com/v25.0"


def system_token():
    return os.environ.get("META_SYSTEM_USER_TOKEN", "").strip()


def _get(path, token, **params):
    url = FB_BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token,
                                               "User-Agent": "LondonProject-MetaSystemUser/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode("utf-8")).get("error", {})
            detail = f" code={err.get('code')} subcode={err.get('error_subcode')} {str(err.get('message', ''))[:160]}"
        except Exception:
            detail = ""
        raise RuntimeError("Meta API HTTP " + str(e.code) + detail) from None
    except Exception as e:
        raise RuntimeError("Meta API request failed: " + type(e).__name__) from None


def assigned_pages(token):
    """Pages assigned to the system user, with their IG business account."""
    data = _get("/me/accounts", token, fields="id,name,access_token,instagram_business_account{id,username}", limit=100)
    return data.get("data", [])


def instagram_ids(token):
    """Lower-case Instagram username -> IG business account id."""
    out = {}
    for page in assigned_pages(token):
        ig = page.get("instagram_business_account") or {}
        if ig.get("id") and ig.get("username"):
            out[str(ig["username"]).lower()] = str(ig["id"])
    return out


def page_token(token, page_id):
    """Page access token derived from the system user token ('' if not assigned)."""
    for page in assigned_pages(token):
        if str(page.get("id")) == str(page_id):
            return str(page.get("access_token") or "")
    return ""
