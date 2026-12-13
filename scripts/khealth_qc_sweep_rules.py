"""Sentence-level cleanup rules for K-Health365 (reviewed 2026-12-13).

Older generated posts introduced fictional authors ("20년 경력의 내과 전문의
오승현입니다", "의학 박사이자 SEO 콘텐츠 마스터로서") and leaked prompt text
("SEO 콘텐츠 전문가", "운영자님을 위한 SEO 제언"). These claims are not true
and hurt trust (YMYL / E-E-A-T). This module rewrites only those sentences:
it strips the persona clause when the rest of the sentence still says
something useful, otherwise it removes the sentence. Text inside links is
only changed by exact phrase substitutions (related-post titles).
"""
from __future__ import annotations

import re

PERSONA = re.compile(
    r"\d+\s?년(?:차|째|간|여\s?년간|동안)?\s?(?:동안\s)?(?:임상\s?)?(?:경력|경험)"
    r"|임상\s?(?:경력\s?)?\d+\s?년|\d+\s?년(?:째|동안)\s?환자|수십\s?년간의 임상"
    r"|의학\s?박사|한의학 박사|의학 전문가이자|임상 전문의로서|임상 전문의의"
    r"|SEO|콘텐츠\s?(?:라이터|마스터|전문가|작성 경험)|프로라이터|공인 전문위원"
    r"|전문의\s?[가-힣]{2,3}입니다|내과 전문의입니다|본 전문의|김○○|K-Doctor|닥터 K"
    r"|E-E-A-T|운영자님|블로그 운영자|전문 블로거|건강/의료 전문 작가|여러분의 건강 길잡이"
    r"|C-Rank|RPM|CTR|무효 클릭|애드센스|고단가|광고 주변|내부 링크 전략|체류 시간 극대화|상위 노출"
    r"|블로그 복귀|블로그 공백기|블로그를 (?:다시|장기간)|알고리즘의 신뢰|롱폼\(Long-form\)"
    r"|\[고혈압 관리 비법\]|\[효과적인 비만 탈출 가이드\]|한국백세건강연구소"
)
# Clause ending before the comma that carries the persona ("…로서, 나머지").
CLAUSE = re.compile(
    r"^(?P<lead>\s*(?:본 글에서는|이 글에서는|이번 글에서는|오늘은|본 기사는|이 글은)?\s*)"
    r"(?P<clause>.*?(?:로서|으로서|에 비추어 볼 때|에 따르면|을 바탕으로|를 바탕으로|의 관점에서|의 시각으로|의 시선에서|의 시선으로|상)),\s*(?P<rest>.+)$",
    re.S,
)
FIRST_PERSON = re.compile(r"저는|제가|저의|우리는|환자분들|환자들을|진료하며|진료할 때|수많은 환자")
PHRASES = [
    ("전문적인 심층 분석 및 C-Rank 회복을 위한 혈당 관리 전략", "인슐린 저항성 이해와 혈당 관리 전략"),
    ("C-Rank 회복을 위한 전문 식단 가이드", "혈당 관리 식단 가이드"),
    ("실전 최적화 팁 및 내부 링크를 통한 체류 시간 극대화", "생활 속 혈당 관리 실천법"),
    ("결론: 향후 전망과 운영자에게 주는 강력한 제언", "결론: 향후 전망"),
    ("오늘 이 글에서는 한국백세건강연구소의 전문적인 시각을 바탕으로 ", "오늘 이 글에서는 "),
    ("당뇨병은 관리하면 반드시 정복할 수 있는 질병입니다.", "당뇨병은 꾸준히 관리하면 합병증 위험을 줄일 수 있는 질병입니다."),
    ("의학 박사가 추천하는 ", ""),
    ("의학 박사가 알려주는 ", ""),
    ("에 대한 의학 박사의 심층 가이드", "에 대한 심층 가이드"),
    ("(내과 전문의가 쉽고 따뜻하게 설명합니다)", ""),
    ("임상 20년 내과 전문의가 알려주는 ", ""),
    ("20년차 전문의가 밝히는 ", ""),
    ("임상 전문의가 밝히는 ", ""),
    ("[의사 경고] ", ""),
    ("내과 전문의가 알려주는 ", ""),
    ("내과 전문의가 알려드리는 ", ""),
    ("의사만 아는 ", ""),
    (", 20년 임상 의사가 밝힙니다", ""),
    (" 15년 의학박사가 답합니다!", ""),
    ("🚨 ", ""),
]
# Whole paragraphs written as blogging/SEO advice to the "operator" (prompt
# leaks). These carry no health content, so the block is removed.
BLOCK_LEAK = re.compile(
    r"운영자님|RPM|C-Rank|CTR|애드센스|무효 클릭|고단가|구글 검색 엔진|체류 시간|내부 링크"
    r"|상위 노출|블로그 복귀|블로그 공백기|블로그를 (?:다시|장기간)|SEO 최적화|검색설명:"
    r"|\[고혈압 관리 비법\]|\[효과적인 비만 탈출 가이드\]|알고리즘 메커니즘|알고리즘의 신뢰"
)
BLOCK = re.compile(r"<(p|li|h[2-6]|blockquote)(\s[^>]*)?>(.*?)</\1>", re.S)
SENT = re.compile(r"[^.?!。]*[.?!。]+[\"'”’)]*\s*|[^.?!。]+$")


def clean_sentence(sentence: str) -> str:
    """Return the cleaned sentence ('' removes it)."""
    if not PERSONA.search(sentence):
        return sentence
    m = CLAUSE.match(sentence)
    if m and PERSONA.search(m.group("clause")):
        rest = m.group("rest")
        if not PERSONA.search(rest) and not FIRST_PERSON.search(rest) and len(rest.strip()) >= 15:
            lead = m.group("lead")
            trail = re.match(r"\s*", sentence[::-1]).group(0)[::-1]
            return (lead + rest).rstrip() + trail if lead.strip() else rest.rstrip() + trail
    # Whole sentence is persona/meta talk: drop it, keep spacing.
    return re.match(r"\s*", sentence).group(0)


def clean_text(text: str) -> str:
    return "".join(clean_sentence(s) for s in SENT.findall(text))


def sweep_html(html: str, title_map: dict[str, str]) -> tuple[str, list[tuple[str, str]]]:
    """Clean raw post HTML. Returns (new_html, [(old_sentence_text, new_text)])."""
    changes: list[tuple[str, str]] = []

    def _drop_leak(m):
        text = re.sub(r"<[^>]+>", "", m.group(3))
        if "<a " in m.group(3) or not BLOCK_LEAK.search(text):
            return m.group(0)
        changes.append((text.strip()[:300], "[문단 삭제]"))
        return ""

    for old, new in title_map.items():
        if old in html:
            html = html.replace(old, new)
            changes.append((old, new))
    for old, rep in PHRASES:
        if old in html:
            html = html.replace(old, rep)
            changes.append((old, rep))
    html = BLOCK.sub(_drop_leak, html)
    parts = re.split(r"(<[^>]+>)", html)
    out, in_a, in_skip = [], 0, 0
    for part in parts:
        if part.startswith("<"):
            low = part[:10].lower()
            if re.match(r"<a[\s>]", low):
                in_a += 1
            elif low.startswith("</a"):
                in_a = max(0, in_a - 1)
            elif re.match(r"<(script|style)[\s>]", low):
                in_skip += 1
            elif re.match(r"</(script|style)", low):
                in_skip = max(0, in_skip - 1)
            out.append(part)
            continue
        new = part
        if not in_a and not in_skip and PERSONA.search(new):
            new = clean_text(new)
        if new != part:
            changes.append((part.strip()[:300], new.strip()[:300]))
        out.append(new)
    result = "".join(out)
    # Paragraphs/list items/headings emptied by the cleanup.
    result = re.sub(r"<(p|li|h[2-4])(\s[^>]*)?>\s*</\1>", "", result)
    return result, changes
