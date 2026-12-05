"""Small authenticated WordPress REST client shared by the weekly queue and QC agents.

Credentials: the login user comes from the WP_USER environment variable (GitHub
secret), the per-site application password from the site's ``secret_name``.
Nothing here prints or stores credentials.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
KST = timezone(timedelta(hours=9))
UA = "Korea365-Control/1.2 (+weekly-queue-qc)"
POLICY_PATH = ROOT / "config/wordpress/wp_weekly_queue_qc.json"


def load_policy(path: Path = POLICY_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def blog_sites() -> list[dict]:
    """Active WordPress general blogs (newsrooms excluded), same scope as the daily floor."""
    rows = json.loads((ROOT / "config/automation_hub_sites.json").read_text(encoding="utf-8"))["sites"]
    return [s for s in rows if s.get("platform") == "wordpress" and s.get("enabled", True)
            and s.get("content_type") == "blog"]


def site_mode(policy: dict, site_id: str) -> str:
    queue = policy.get("queue", {})
    mode = (queue.get("site_modes") or {}).get(site_id) or queue.get("default_mode", "future")
    if mode not in {"future", "pending"}:
        raise ValueError(f"unknown queue mode {mode!r} for {site_id}")
    return mode


def filling_statuses(mode: str) -> set[str]:
    """Statuses that count as 'this day already has its post'.

    future mode: only scheduled posts fill a day; a pending post there was held by
    QC or the owner and needs a decision, so the slot is refilled.
    pending mode: posts awaiting owner review also fill the day.
    """
    return {"future"} if mode == "future" else {"future", "pending"}


def parse_gmt(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "")).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


class WPError(RuntimeError):
    pass


class WP:
    def __init__(self, site: dict, session: requests.Session | None = None, timeout: int = 20):
        self.site = site
        self.base = site["url"].rstrip("/")
        user = os.getenv("WP_USER", "").strip()
        secret = os.getenv(site.get("secret_name", ""), "").strip()
        self.has_auth = bool(user and secret)
        self.auth = (user, secret) if self.has_auth else None
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": UA})
        self.timeout = timeout

    # -- low level ---------------------------------------------------------
    def _req(self, method: str, path: str, **kw):
        if not self.has_auth:
            raise WPError("credential_missing")
        r = self.session.request(method, f"{self.base}/wp-json/wp/v2/{path}", auth=self.auth,
                                 timeout=self.timeout, **kw)
        if r.status_code >= 400:
            raise WPError(f"http_{r.status_code}")
        return r

    def posts(self, *, status: str, after: datetime | None = None, before: datetime | None = None,
              fields: str = "id,date,date_gmt,status,link,title,featured_media",
              per_page: int = 100, max_pages: int = 3, context: str = "edit") -> list[dict]:
        params = {"status": status, "per_page": per_page, "orderby": "date", "order": "desc",
                  "_fields": fields, "context": context}
        if after or before:
            params["dates_are_gmt"] = "true"  # WP 5.7+: after/before compared to post_date_gmt
        if after:
            params["after"] = after.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        if before:
            params["before"] = before.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        out: list[dict] = []
        for page in range(1, max_pages + 1):
            params["page"] = page
            r = self._req("GET", "posts", params=params)
            batch = r.json()
            if not isinstance(batch, list):
                raise WPError("invalid_post_list")
            out.extend(batch)
            total_pages = int(r.headers.get("X-WP-TotalPages", "1") or 1)
            if page >= total_pages or not batch:
                break
        return out

    def media(self, media_id: int) -> dict | None:
        if not media_id:
            return None
        try:
            r = self._req("GET", f"media/{int(media_id)}",
                          params={"_fields": "id,source_url,alt_text,media_details", "context": "edit"})
            return r.json()
        except WPError:
            return None

    def update_post(self, post_id: int, payload: dict) -> dict:
        return self._req("POST", f"posts/{int(post_id)}", json=payload).json()

    def update_media(self, media_id: int, payload: dict) -> dict:
        return self._req("POST", f"media/{int(media_id)}", json=payload).json()

    # -- queue helpers -------------------------------------------------------
    def queued_between(self, start: datetime, end: datetime, statuses: set[str]) -> list[dict]:
        rows = self.posts(status=",".join(sorted(statuses)), after=start - timedelta(seconds=1), before=end)
        # Filter again on date_gmt so an old WordPress that ignores dates_are_gmt cannot
        # shift a post into the wrong KST day.
        keep = []
        for row in rows:
            when = parse_gmt(row.get("date_gmt"))
            if row.get("status") in statuses and when and start <= when < end:
                keep.append(row)
        return keep

    def publish_missed(self, post: dict) -> dict:
        """WordPress missed its own schedule (WP-Cron needs a visit). Publish it as approved."""
        updated = self.update_post(post["id"], {"status": "publish"})
        if updated.get("status") != "publish":
            raise WPError("missed_schedule_publish_not_confirmed")
        return updated


def kst_day_bounds(day) -> tuple[datetime, datetime]:
    start = datetime(day.year, day.month, day.day, tzinfo=KST)
    return start, start + timedelta(days=1)


def admin_edit_url(site_url: str, post_id: int) -> str:
    return f"{site_url.rstrip('/')}/wp-admin/post.php?post={int(post_id)}&action=edit"


def preview_url(site_url: str, post_id: int) -> str:
    return f"{site_url.rstrip('/')}/?p={int(post_id)}&preview=true"
