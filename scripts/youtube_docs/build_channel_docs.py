#!/usr/bin/env python3
"""Build the YouTube channel guide (docs/youtube/CURRENT.md + docs/youtube/channels/*.md)
from the confirmed sheet snapshot.

This is the ONE current version of the YouTube channel workflow guide (2026-12-13, 29 channels).
Source of truth: Google Sheet 18KUUWbMBdZmxB89mvh1hTNXgaTXASmCLEIccfCgr9Vg (tab "Untitled"),
saved as docs/youtube/sheet_snapshot_<date>.json. To update: re-export the sheet to a new
snapshot JSON, point SNAPSHOT below at it, run this script, commit. Do not hand-edit the
generated .md files.

Usage:  python3 scripts/youtube_docs/build_channel_docs.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "docs/youtube/sheet_snapshot_2026-12-13.json"
OUT = ROOT / "docs/youtube"
CHANNELS = OUT / "channels"

GROUP_ORDER = ["언론", "언어", "건강", "카페 음악", "지식", "쇼핑"]

# Columns A..L of the sheet. J/K/L have no header in the sheet; they hold extra rules.
LABELS = ["번호", "채널 이름", "핸들", "묶음", "롱폼/쇼츠", "콘텐츠 방향", "발행 빈도·시각",
          "음성", "올릴 곳·상태", "추가 규칙 1", "추가 규칙 2", "추가 규칙 3"]

GLOBAL_RULES = """\
## 모든 채널 공통 규칙 (예외 없음)

1. **Edge TTS 절대 금지.** 목소리는 Qwen3-TTS(PC 피노키오) 우선, 안 되면 ElevenLabs. 유료 크레딧을 쓰기 전에는 총장님께 먼저 확인.
2. **업로드는 전부 비공개(private).** 공개 전환은 총장님이 직접 한다. 자동 공개 금지.
3. **실존 연예인·인물의 AI 닮은꼴 금지.** (서울저널의 실제 국회방송 원본은 예외: 원본 그대로 사용, 출처는 설명란)
4. **건강 효능은 식약처(MFDS) 인정 기능성 문구만.** 해외 채널은 각국 공식 기관 근거만(미국 NIH ODS, 일본 후생노동성·eJIM). 과장·치료 표현 금지, 끝에 의사 상담 안내.
5. **쿠팡 링크 = 서울샵** https://influencers.coupang.com/s/seoulshop + 쿠팡 파트너스 대가성 문구. '서울몰'(…/s/seoulmall)은 절대 쓰지 않는다.
6. **저작권:** 퍼블릭 도메인·CC·공식 보도용·제휴사 공식 자료만. 재사용 콘텐츠 정책 대비로 우리 나레이션·자막·편집을 반드시 더한다.
7. **샘플은 MP4로 먼저** 보여 드리고 승인 후 자동화한다.
8. **날짜·시각은 랜덤**(정각 피하기). 시트의 빈도를 따른다.
"""


def slug(handle: str) -> str:
    h = handle.split()[0].lstrip("@")
    return re.sub(r"[^A-Za-z0-9_]+", "", h).lower() or "unknown"


def group_of(raw: str) -> str:
    for g in GROUP_ORDER:
        if raw.startswith(g):
            return g
    return raw


def load_rows():
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    rows = data["values"][1:]
    header_note = data["values"][0][13] if len(data["values"][0]) > 13 else ""
    rows = [r + [""] * (12 - len(r)) for r in rows]
    # "상동" rows inherit English_SOS1 (row 2) columns E onward.
    sos = next(r for r in rows if r[1] == "English_SOS1")
    out = []
    for r in rows:
        r = list(r[:12])
        inherited = False
        if r[4].startswith("상동"):
            r[4:] = sos[4:12]
            inherited = True
        out.append((r, inherited))
    return out, header_note, data["source"], data["read_at"]


def channel_md(r, inherited, source):
    num, name, handle = r[0], r[1], r[2]
    lines = [f"# {num}. {name} ({handle.split()[0]})", ""]
    lines.append(f"- 묶음: {group_of(r[3])}")
    if inherited:
        lines.append("- 규칙: 시트에 '상동' → **English_SOS1과 같은 규칙** (9개 언어 SOS 공통)")
    lines.append("- 업로드: **비공개 → 총장님이 공개**")
    lines.append("")
    lines.append("## 시트 규칙 (2026-12-13 통화 확정)")
    lines.append("")
    for label, val in zip(LABELS[3:], r[3:]):
        val = (val or "").strip()
        if val:
            lines.append(f"- **{label}:** {val}")
    blanks = [label for label, val in zip(LABELS[3:9], r[3:9]) if not (val or "").strip()]
    if blanks:
        lines.append("")
        lines.append(f"> 시트에 아직 비어 있음: {', '.join(blanks)} — 정해지면 시트에 적고 이 문서를 다시 생성.")
    lines.append("")
    lines.append("## 공통 규칙")
    lines.append("")
    lines.append("[CURRENT.md](../CURRENT.md)의 '모든 채널 공통 규칙'을 따른다 (Edge TTS 금지, 비공개 업로드, AI 닮은꼴 금지, 서울샵 링크).")
    lines.append("")
    lines.append(f"_자동 생성: `scripts/youtube_docs/build_channel_docs.py` · 원본: {source}_")
    return "\n".join(lines) + "\n"


def main():
    rows, header_note, source, read_at = load_rows()
    CHANNELS.mkdir(parents=True, exist_ok=True)
    by_group: dict[str, list] = {g: [] for g in GROUP_ORDER}
    for r, inh in rows:
        fn = CHANNELS / f"{slug(r[2])}.md"
        fn.write_text(channel_md(r, inh, source), encoding="utf-8")
        by_group.setdefault(group_of(r[3]), []).append((r, fn.name))

    total = sum(len(v) for v in by_group.values())
    md = ["# 유튜브 채널 운영 설명서 — 현재 버전 (하나만 유지)", "",
          f"**{header_note}** · 시트 읽은 시각 {read_at} · 채널 {total}개", "",
          "이 문서가 유튜브 작업의 **유일한 현재 기준**입니다. 옛 문서·옛 워크플로와 다르면 이 문서를 따릅니다.",
          "채널별 상세는 `channels/` 폴더. 수정은 시트 → 스냅샷 JSON → 생성 스크립트 순서로만 합니다.", "",
          GLOBAL_RULES, "## 채널 목록 (묶음별)", ""]
    for g in GROUP_ORDER:
        items = by_group.get(g, [])
        md.append(f"### {g} ({len(items)}개)")
        md.append("")
        md.append("| # | 채널 | 핸들 | 형식 | 빈도 | 음성 |")
        md.append("|---|---|---|---|---|---|")
        for r, fn in items:
            cell = lambda s: (s or "—").replace("|", "/").replace("\n", " ")[:70]
            md.append(f"| {r[0]} | [{r[1]}](channels/{fn}) | {r[2].split()[0]} | {cell(r[4])} | {cell(r[6])} | {cell(r[7])} |")
        md.append("")
    md.append("## 지금 돌고 있는 자동화와의 관계")
    md.append("")
    md.append("옛 워크플로 목록과 정리 후보는 [OLD_WORKFLOW_CANDIDATES.md](OLD_WORKFLOW_CANDIDATES.md). 총장님 확인 전에는 아무것도 지우거나 끄지 않습니다.")
    md.append("")
    (OUT / "CURRENT.md").write_text("\n".join(md), encoding="utf-8")
    print(f"wrote CURRENT.md + {total} channel files")


if __name__ == "__main__":
    main()
