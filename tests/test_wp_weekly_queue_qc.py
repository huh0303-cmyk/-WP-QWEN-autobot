from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "wordpress"))

import wp_client  # noqa: E402
import wp_weekly_queue as queue  # noqa: E402
import wp_quality_control as qc  # noqa: E402
import wp_review_dashboard as dash  # noqa: E402
import daily_publication_floor as floor  # noqa: E402

KST = wp_client.KST
NOW = datetime(2026, 12, 6, 23, 30, tzinfo=KST)
POLICY = wp_client.load_policy()
CFG = POLICY["qc"]
SITE_EN = {"site_id": "wp_example", "url": "https://example.org", "language": "en", "secret_name": "EX"}
SITE_YMYL = {"site_id": "wp_kfinance365", "url": "https://kfinance365.com", "language": "en", "secret_name": "EX"}


def gmt(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def slots(days=3, hour=10):
    """Slots from day+2 (day+1 at 10:17 is inside the 30h review lead and belongs to the floor)."""
    out = {}
    for i in range(2, days + 2):
        d = (NOW + timedelta(days=i)).date()
        out[d] = datetime(d.year, d.month, d.day, hour, 17, tzinfo=KST)
    return out


# ------------------------------------------------------------------ queue planner
def test_policy_scope_and_modes():
    assert POLICY["queue"]["default_mode"] in {"future", "pending"}
    assert len(wp_client.blog_sites()) == 22  # same scope as the daily floor (newsroom excluded)
    assert wp_client.filling_statuses("future") == {"future"}
    assert wp_client.filling_statuses("pending") == {"future", "pending"}


def test_empty_days_become_due_and_filled_days_are_skipped():
    sl = slots(3)
    d1 = sorted(sl)[0]
    queued = [{"id": 5, "status": "future", "date_gmt": gmt(sl[d1])}]
    rows, state = queue.plan_site("wp_example", "future", queued, {}, NOW, sl, POLICY["queue"])
    by = {r["day"]: r["status"] for r in rows}
    assert by[d1.isoformat()] == "FILLED"
    assert [s for d, s in sorted(by.items())][1:] == ["DUE", "DUE"]
    assert state["slots"][d1.isoformat()]["post_id"] == 5


def test_future_mode_refills_a_day_whose_post_was_held_pending():
    sl = slots(2)
    d1 = sorted(sl)[0]
    held = [{"id": 9, "status": "pending", "date_gmt": gmt(sl[d1])}]
    rows, _ = queue.plan_site("wp_example", "future", held, {}, NOW, sl, POLICY["queue"])
    assert rows[0]["status"] == "DUE"
    rows, _ = queue.plan_site("wp_example", "pending", held, {}, NOW, sl, POLICY["queue"])
    assert rows[0]["status"] == "FILLED"


def test_too_soon_slot_is_left_to_daily_floor():
    sl = {(NOW + timedelta(days=1)).date(): NOW + timedelta(hours=5)}
    rows, _ = queue.plan_site("wp_example", "future", [], {}, NOW, sl, POLICY["queue"])
    assert rows[0]["status"] == "TOO_SOON"


def test_running_claim_is_not_redispatched_and_attempts_are_capped():
    sl = slots(1)
    day = sorted(sl)[0].isoformat()
    state = {"slots": {day: {"status": "DISPATCHED", "run_id": 7, "attempts": 1}}}
    rows, _ = queue.plan_site("wp_example", "future", [], state, NOW, sl, POLICY["queue"],
                              run_status=lambda rid: {"status": "in_progress"})
    assert rows[0]["status"] == "RUNNING"
    rows, _ = queue.plan_site("wp_example", "future", [], state, NOW, sl, POLICY["queue"], run_status=lambda rid: None)
    assert rows[0]["status"] == "RUN_UNKNOWN"
    done = {"slots": {day: {"status": "DISPATCHED", "run_id": 7, "attempts": 2}}}
    rows, _ = queue.plan_site("wp_example", "future", [], done, NOW, sl, POLICY["queue"],
                              run_status=lambda rid: {"status": "completed", "conclusion": "failure"})
    assert rows[0]["status"] == "REPAIR_REQUIRED"


def test_uncertain_claim_waits_before_retry():
    sl = slots(1)
    day = sorted(sl)[0].isoformat()
    recent = (NOW - timedelta(hours=1)).astimezone(timezone.utc).replace(tzinfo=None).isoformat()
    state = {"slots": {day: {"status": "CLAIMED", "attempts": 1, "claimed_at_utc": recent}}}
    rows, _ = queue.plan_site("wp_example", "future", [], state, NOW, sl, POLICY["queue"])
    assert rows[0]["status"] == "DISPATCH_UNCERTAIN"


# ------------------------------------------------------------------ QC checks
GOOD_BODY = ("<p>" + "Korean bank accounts for foreign residents need an alien registration card and a phone. " * 4 + "</p>"
             + "".join(f"<h2>Step {i}</h2><p>" + "Visit the branch with your passport and ARC, then ask for the account. " * 9 + "</p>" for i in range(4))
             + '<ul><li>a</li></ul><p><a href="https://www.fss.or.kr/x">FSS</a> <a href="https://www.bok.or.kr/y">BOK</a> '
               '<a href="https://example.org/related">related</a></p>')


def post(pid=1, title="How foreigners open a Korean bank account", status="publish", media=10,
         meta="Foreign residents can open a Korean bank account with an ARC and phone; here is what branches ask for and how long it takes in practice.",
         body=GOOD_BODY, when=NOW - timedelta(hours=3)):
    return {"id": pid, "status": status, "title": {"raw": title}, "content": {"raw": body}, "excerpt": {"raw": ""},
            "featured_media": media, "date_gmt": gmt(when), "link": f"https://example.org/p{pid}",
            "meta": {"rank_math_description": meta, "rank_math_focus_keyword": "Korean bank account"}}


MEDIA = {"id": 10, "source_url": "https://example.org/wp-content/uploads/bank-1024x683.jpg", "alt_text": "bank"}


def check(p, site=SITE_EN, peers=(), media=MEDIA, seen=None):
    return qc.check_post(p, site=site, cfg=CFG, media=media, peers=list(peers), image_seen=seen if seen is not None else {},
                         meta_seen=Counter())


def test_clean_post_passes_with_high_score():
    r = check(post())
    assert r["hard"] == [] and r["qc_score"] >= 70, r


def test_duplicate_and_template_titles_are_hard():
    peer = post(pid=2, title="How Foreigners Open a Korean Bank Account")
    r = check(post(), peers=[peer])
    assert "DUP_TITLE" in r["hard"]
    r = check(post(title="The Ultimate Guide to Korean Bank Accounts 2026"))
    assert {"TEMPLATE_TITLE", "YEAR_IN_TITLE"} <= set(r["hard"])


def test_missing_and_duplicate_images():
    r = check(post(media=0), media=None)
    assert "NO_FEATURED_IMAGE" in r["hard"]
    seen = {qc.image_key("https://other.org/uploads/bank-scaled.jpg"): {"ref": ("wp_other", 3), "site_id": "wp_other", "post_id": 3}}
    r = check(post(), seen=seen)
    assert "DUP_IMAGE" in r["hard"]
    r = check(post(), media=dict(MEDIA, alt_text=""))
    assert "IMAGE_ALT_MISSING" in r["issues"]


def test_language_and_leftover_markup():
    r = check(post(body=GOOD_BODY + "<p>" + "한국 은행 계좌 개설 방법 안내 " * 80 + "</p>"))
    assert "LANG_MISMATCH" in r["hard"]
    r = check(post(body=GOOD_BODY + "<p>**Key point** here</p>"))
    assert "LEFTOVER_MARKUP" in r["hard"]


def test_ymyl_needs_two_official_domains():
    r = check(post(body=GOOD_BODY.replace("https://www.bok.or.kr/y", "https://blog.example.com/y")), site=SITE_YMYL)
    assert "YMYL_SOURCES_LOW" in r["hard"]
    assert "YMYL_SOURCES_LOW" not in check(post(), site=SITE_YMYL)["issues"]


def test_safe_fixes_and_hold_only_for_unpublished_posts():
    p = post(status="future", meta="", media=0, when=NOW + timedelta(days=2))
    r = check(p, media=None)
    acts = qc.plan_actions(r, post=p, site=SITE_EN, cfg=CFG, mode="future")
    kinds = {a["type"] for a in acts}
    assert "hold_pending" in kinds and "update_post_meta" in kinds
    meta_act = next(a for a in acts if a["type"] == "update_post_meta")
    new_meta = meta_act["payload"]["meta"]["rank_math_description"]
    assert CFG["meta_len"][0] <= len(new_meta) <= CFG["meta_len"][1]
    assert meta_act["before"]["meta"]["rank_math_description"] == ""
    pub = post(media=0)
    r = check(pub, media=None)
    acts = qc.plan_actions(r, post=pub, site=SITE_EN, cfg=CFG, mode="future")
    assert "hold_pending" not in {a["type"] for a in acts}  # never unpublish automatically
    assert qc.owner_action(r) == "대표 이미지 교체 제안"


def test_dashboard_renders_and_escapes():
    r = check(post(title="<script>x</script> bank"))
    report = {"generated_at_kst": "2026-12-07 06:30", "mode": "dry_run", "results": [r], "actions": [],
              "summary": {"pending": 0, "future": 0, "avg_qc_score": r["qc_score"], "auto_fixed": 0, "held": 0,
                          "needs_owner": 0, "sites_error": 0}}
    html = dash.render(report, None, POLICY)
    assert "<script>x" not in html and "noindex" in html and "WP에서 열기" in html


# ------------------------------------------------------------------ daily floor integration
class FakeWP:
    posts_today = []
    published = []

    def __init__(self, site):
        self.has_auth = True

    def queued_between(self, start, end, statuses):
        return [p for p in self.posts_today if p["status"] in statuses]

    def publish_missed(self, p):
        FakeWP.published.append(p["id"])
        return {"status": "publish", "link": "https://example.org/x"}


def test_floor_skips_day_with_scheduled_post_and_publishes_missed_schedule(monkeypatch):
    monkeypatch.setattr(wp_client, "WP", FakeWP)
    site = {"site_id": "wp_example", "platform": "wordpress", "url": "https://example.org"}
    now = datetime(2026, 12, 7, 15, 0, tzinfo=KST)
    FakeWP.posts_today = [{"id": 11, "status": "future", "date_gmt": gmt(now + timedelta(hours=2))}]
    row = floor.queued_today(site, now)
    assert row["status"] == "QUEUED" and row["queue_status"] == "future"
    FakeWP.posts_today = [{"id": 12, "status": "future", "date_gmt": gmt(now - timedelta(hours=1))}]
    row = floor.queued_today(site, now)
    assert row["queue_status"] == "missed_schedule_published" and FakeWP.published == [12]
    FakeWP.posts_today = [{"id": 13, "status": "pending", "date_gmt": gmt(now + timedelta(hours=1))}]
    assert floor.queued_today(site, now) is None  # future mode: QC-held pending does not block the floor
