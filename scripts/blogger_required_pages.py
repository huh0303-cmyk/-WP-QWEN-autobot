"""Blogspot 33: find and (only when approved) create the 4 AdSense-required static pages.

Finding 2026-12-06 (public pages feeds): 32 of 33 blogs have zero static pages. Only
lab.k-health365.com has About / Contact / Disclaimer / Privacy. AdSense reviewers expect
these pages, so this is the first blocker for any Blogspot approval request.

Modes (BLOGGER_PAGES_MODE):
  audit   (default) read-only: list existing pages and what is missing -> data/blogger_required_pages.json
  draft   create the missing pages as Blogger DRAFT pages (not public) for review
  publish create the missing pages as public pages (needs owner approval + CONTACT_EMAIL)
Existing pages are never edited or deleted. Matching is by title keyword, so a page
that already covers a role (e.g. "개인정보처리방침") is left alone.
"""
from __future__ import annotations

import html
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "blogger_required_pages.json"
KST = timezone(timedelta(hours=9))
ROLES = {
    "about": ("about", "소개"),
    "contact": ("contact", "문의", "연락"),
    "privacy": ("privacy", "개인정보"),
    "disclaimer": ("disclaimer", "면책", "terms", "이용약관"),
}
YMYL_WORDS = ("health", "medical", "finance", "insurance", "invest", "crypto", "tax", "law", "visa",
              "real estate", "property", "housing", "job", "건강", "의료", "지원금", "보조금", "자격")


def classify(title: str) -> set[str]:
    t = title.lower()
    return {role for role, words in ROLES.items() if any(w in t for w in words)}


def missing_roles(page_titles: list[str]) -> list[str]:
    have: set[str] = set()
    for title in page_titles:
        have |= classify(title)
    return [role for role in ROLES if role not in have]


def is_korean(channel: dict) -> bool:
    return str(channel.get("language", "")).lower().startswith("ko")


def page_content(role: str, channel: dict, contact_email: str) -> tuple[str, str]:
    name = html.escape(channel["title"])
    topic = html.escape(channel.get("topic", ""))
    desc = html.escape(channel.get("description", ""))
    email = html.escape(contact_email) if contact_email else "{{CONTACT_EMAIL}}"
    ymyl = any(w in (channel.get("topic", "") + " " + channel.get("description", "")).lower() for w in YMYL_WORDS)
    if is_korean(channel):
        if role == "about":
            return "소개", (f"<p>{name}은(는) {topic}에 관한 실용 정보를 정리하는 블로그입니다.</p><p>{desc}</p>"
                          "<h3>편집 원칙</h3><ul><li>공식 기관 자료를 우선 확인하고 출처 링크를 함께 적습니다.</li>"
                          "<li>제도·금액·기한은 바뀔 수 있어 글마다 확인 경로를 안내합니다.</li>"
                          "<li>전문가를 사칭하지 않으며, 개인 상황은 해당 기관이나 전문가와 상담하시길 권합니다.</li></ul>"
                          f"<p>운영: {name} 편집팀 · 문의: {email}</p>")
        if role == "contact":
            return "문의", (f"<p>{name}에 대한 문의, 오류 제보, 정정 요청은 아래 이메일로 보내 주세요.</p>"
                          f"<p>이메일: {email}</p><p>보통 영업일 기준 3일 안에 답변드립니다. 개인 상담이나 대리 신청은 하지 않습니다.</p>")
        if role == "privacy":
            return "개인정보처리방침", (
                f"<p>{name}(이하 '블로그')는 방문자의 개인정보를 소중히 여깁니다.</p>"
                "<h3>수집하는 정보</h3><p>블로그는 회원가입을 받지 않습니다. 이메일 문의 시 보내 주신 이메일 주소와 내용만 답변 목적으로 사용합니다.</p>"
                "<h3>쿠키와 광고</h3><p>이 블로그는 Google의 Blogger에서 운영되며 Google 애드센스 광고를 게재할 수 있습니다. "
                "Google을 포함한 제3자 공급업체는 쿠키를 사용해 사용자의 이전 방문 기록을 바탕으로 광고를 게재합니다. "
                "Google은 광고 쿠키를 사용해 이 사이트나 다른 사이트 방문 기록에 기반한 광고를 보여줄 수 있습니다.</p>"
                "<p>맞춤 광고는 <a href=\"https://adssettings.google.com\" rel=\"noopener\" target=\"_blank\">Google 광고 설정</a>에서 해제할 수 있으며, "
                "제3자 공급업체의 쿠키는 <a href=\"https://www.aboutads.info\" rel=\"noopener\" target=\"_blank\">www.aboutads.info</a>에서 해제할 수 있습니다.</p>"
                "<h3>제휴 링크</h3><p>일부 글에는 제휴 링크가 포함될 수 있으며, 이를 통해 구매가 이뤄지면 블로그가 수수료를 받을 수 있습니다.</p>"
                f"<h3>문의</h3><p>{email}</p>")
        return "면책조항", (
            f"<p>{name}의 글은 일반 정보 제공 목적이며 법률·의료·세무·금융 등 전문 상담을 대신하지 않습니다.</p>"
            + ("<p>건강·금융·제도 관련 내용은 기준이 자주 바뀌므로 신청·결정 전에 반드시 해당 공식 기관에서 최신 기준을 확인하세요.</p>" if ymyl else "")
            + "<p>외부 링크의 내용은 해당 사이트의 책임이며, 블로그는 정보 이용으로 생긴 손해에 책임을 지지 않습니다.</p>")
    if role == "about":
        return "About", (f"<p>{name} publishes practical, plain-English guides about {topic}.</p><p>{desc}</p>"
                         "<h3>How we write</h3><ul><li>We check official sources first and link them in each article.</li>"
                         "<li>Rules, fees and deadlines change, so articles point you to where to confirm the current version.</li>"
                         "<li>We are not lawyers, doctors or licensed advisers and never pretend to be; for your own case, ask the relevant office or a qualified professional.</li></ul>"
                         f"<p>Run by the {name} editorial team · Contact: {email}</p>")
    if role == "contact":
        return "Contact", (f"<p>Questions, corrections or feedback about {name}? Email us at {email}.</p>"
                           "<p>We usually reply within three business days. We cannot provide individual legal, medical or financial advice.</p>")
    if role == "privacy":
        return "Privacy Policy", (
            f"<p>This privacy policy explains how {name} (\"the blog\") handles information.</p>"
            "<h3>Information we collect</h3><p>The blog has no user accounts. If you email us, we use your address and message only to reply.</p>"
            "<h3>Cookies and advertising</h3><p>The blog is hosted on Google Blogger and may show Google AdSense ads. "
            "Third-party vendors, including Google, use cookies to serve ads based on a user's prior visits to this website or other websites. "
            "Google's use of advertising cookies enables it and its partners to serve ads based on visits to this and/or other sites on the Internet.</p>"
            "<p>You can opt out of personalised advertising in <a href=\"https://adssettings.google.com\" rel=\"noopener\" target=\"_blank\">Google Ads Settings</a>, "
            "and opt out of some third-party vendors' cookies at <a href=\"https://www.aboutads.info\" rel=\"noopener\" target=\"_blank\">www.aboutads.info</a>.</p>"
            "<h3>Affiliate links</h3><p>Some posts may contain affiliate links. If you buy through them, the blog may earn a commission at no extra cost to you.</p>"
            f"<h3>Contact</h3><p>{email}</p>")
    return "Disclaimer", (
        f"<p>Content on {name} is for general information only and is not legal, medical, tax, immigration or financial advice.</p>"
        + ("<p>Rules and figures in this field change often. Always confirm the current requirements with the official authority before you apply, pay or decide.</p>" if ymyl else "")
        + "<p>We are not responsible for the content of external sites or for decisions made based on this blog.</p>")


def access_token() -> str:
    resp = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["BLOGGER_GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }, timeout=30)
    resp.raise_for_status()
    return resp.json()["access_token"]


def main() -> int:
    mode = os.environ.get("BLOGGER_PAGES_MODE", "audit").strip().lower()
    if mode not in {"audit", "draft", "publish"}:
        raise SystemExit(f"unknown BLOGGER_PAGES_MODE: {mode}")
    contact_email = os.environ.get("BLOGGER_CONTACT_EMAIL", "").strip()
    if mode == "publish" and not contact_email:
        raise SystemExit("BLOCKED: publish mode needs BLOGGER_CONTACT_EMAIL (owner-approved public contact address)")
    only = {x.strip() for x in os.environ.get("BLOGGER_PAGES_SITES", "").split(",") if x.strip()}
    channels = json.loads((ROOT / "config" / "blogger_portfolio.json").read_text(encoding="utf-8"))["channels"]
    headers = {"Authorization": f"Bearer {access_token()}"}
    report = []
    for ch in channels:
        host = ch["blogspot"].replace("https://", "").rstrip("/")
        if only and host not in only:
            continue
        base = f"https://www.googleapis.com/blogger/v3/blogs/{ch['destination_id']}/pages"
        resp = requests.get(base, headers=headers, params={"status": ["live", "draft"], "view": "ADMIN"}, timeout=30)
        if resp.status_code != 200:
            report.append({"blog": host, "error": f"HTTP {resp.status_code}"})
            continue
        pages = resp.json().get("items", [])
        titles = [p.get("title", "") for p in pages]
        missing = missing_roles(titles)
        row = {"blog": host, "existing": titles, "missing": missing, "created": []}
        if mode != "audit":
            for role in missing:
                title, content = page_content(role, ch, contact_email)
                created = requests.post(base, headers=headers, params={"isDraft": "true" if mode == "draft" else "false"},
                                        json={"kind": "blogger#page", "title": title, "content": content}, timeout=30)
                row["created"].append({"role": role, "title": title, "status": created.status_code,
                                       "url": created.json().get("url", "") if created.ok else "",
                                       "error": "" if created.ok else created.text[:200]})
        report.append(row)
        print(f"{host}: existing={len(titles)} missing={missing} created={[c['status'] for c in row['created']]}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"checked_at_kst": datetime.now(KST).isoformat(), "mode": mode, "blogs": report},
                              ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    failed = [r for r in report if r.get("error") or any(c["status"] >= 300 for c in r.get("created", []))]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
