"""총장 검수 화면: control.korea365.org/wp-review/ (docs/wp-review/index.html).

한 화면에서 ① 검수대기 글 ② 이번 주 예약 글 ③ 총장 확인이 필요한 공개 글
④ 최근 공개 글 QC ⑤ 7일 큐 채움 표 ⑥ 자동 조치 기록을 본다. 링크는 WP 관리자
편집·미리보기(로그인 필요)와 공개 URL. 검색 노출 금지(noindex).
"""
from __future__ import annotations

from html import escape

from wp_quality_control import LABEL_KO

CSS = """
body{font-family:'Noto Sans KR',system-ui,sans-serif;margin:0;background:#f8fafc;color:#0f172a;font-size:15px;line-height:1.6}
main{max-width:1100px;margin:0 auto;padding:16px}
h1{font-size:22px;margin:8px 0}h2{font-size:18px;margin:28px 0 8px;border-left:4px solid #2563eb;padding-left:8px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px}
.card{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:10px}
.card b{display:block;font-size:22px}.muted{color:#64748b;font-size:13px}
table{width:100%;border-collapse:collapse;background:#fff;font-size:14px}
th,td{border-bottom:1px solid #e2e8f0;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f1f5f9;position:sticky;top:0}
.tag{display:inline-block;border-radius:4px;padding:0 5px;margin:1px;font-size:12px;background:#e2e8f0}
.hard{background:#fee2e2;color:#991b1b}.ok{color:#15803d}.warn{color:#b45309}
.grid td{text-align:center}.f{background:#dcfce7}.r{background:#fef9c3}.e{background:#fee2e2}
a{color:#1d4ed8}
"""


FIX_KO = {"update_post_meta": "메타·키워드 보강", "update_media_alt": "ALT 채움", "hold_pending": "공개전 보류"}


def _tags(row: dict) -> str:
    hard = set(row.get("hard") or [])
    return " ".join(f'<span class="tag{" hard" if i in hard else ""}">{escape(LABEL_KO.get(i, i))}</span>'
                    for i in row.get("issues") or []) or '<span class="ok">문제 없음</span>'


def _links(row: dict) -> str:
    parts = []
    if row.get("link"):
        parts.append(f'<a href="{escape(row["link"])}" target="_blank" rel="noopener">공개글</a>')
    else:
        parts.append(f'<a href="{escape(row["preview_url"])}" target="_blank" rel="noopener">미리보기</a>')
    parts.append(f'<a href="{escape(row["edit_url"])}" target="_blank" rel="noopener">WP에서 열기</a>')
    return " · ".join(parts)


def _score(row: dict) -> str:
    s = row.get("qc_score")
    cls = "ok" if s is not None and s >= 80 else ("warn" if s is not None and s >= 70 else "hard")
    stored = row.get("stored_seo_score")
    extra = f'<div class="muted">발행기 {stored}</div>' if stored is not None else ""
    return f'<span class="{cls}">{s}</span>{extra}'


def _table(rows: list[dict], empty: str, with_action: bool = False) -> str:
    if not rows:
        return f'<p class="muted">{escape(empty)}</p>'
    head = "<tr><th>예정/발행(KST)</th><th>사이트</th><th>제목</th><th>QC</th><th>문제</th>" + \
           ("<th>제안</th>" if with_action else "") + "<th>링크</th></tr>"
    body = []
    for r in rows:
        held = ' <span class="tag hard">QC 보류</span>' if r.get("held_by_qc") else ""
        fixed = (' <span class="tag">자동수정: ' + escape(", ".join(FIX_KO.get(f, f) for f in r["fixed"])) + "</span>") if r.get("fixed") else ""
        body.append(
            f"<tr><td>{escape(r.get('date_kst') or '')}</td><td>{escape(r['site_id'].removeprefix('wp_'))}</td>"
            f"<td>{escape(r['title'])}{held}{fixed}</td><td>{_score(r)}</td><td>{_tags(r)}</td>"
            + (f"<td>{escape(r.get('owner_action') or '')}</td>" if with_action else "")
            + f"<td>{_links(r)}</td></tr>")
    return "<table>" + head + "".join(body) + "</table>"


def _grid(queue_report: dict | None) -> str:
    if not queue_report or not queue_report.get("sites"):
        return '<p class="muted">큐 보고서가 아직 없습니다(밤 사이 첫 실행 후 표시).</p>'
    days = []
    for s in queue_report["sites"]:
        for d in s.get("days") or []:
            if d["day"] not in days:
                days.append(d["day"])
    days.sort()
    mark = {"FILLED": ("f", "✓"), "RUNNING": ("r", "…"), "RUN_UNKNOWN": ("r", "?"), "DISPATCH_UNCERTAIN": ("r", "?"),
            "DUE": ("", "·"), "TOO_SOON": ("", "–"), "REPAIR_REQUIRED": ("e", "!")}
    dispatched = {(d.get("site_id"), d.get("day")) for d in queue_report.get("dispatched") or []}
    rows = ["<tr><th>사이트</th>" + "".join(f"<th>{escape(d[5:])}</th>" for d in days) + "</tr>"]
    for s in queue_report["sites"]:
        if s.get("status") == "READ_ERROR":
            rows.append(f'<tr><td>{escape(s["site_id"].removeprefix("wp_"))}</td><td colspan="{len(days)}" class="e">읽기 실패 {escape(s.get("reason", ""))}</td></tr>')
            continue
        cells = {d["day"]: d for d in s.get("days") or []}
        tds = []
        for day in days:
            d = cells.get(day, {})
            cls, sym = mark.get(d.get("status"), ("", ""))
            if (s["site_id"], day) in dispatched:
                cls, sym = "r", "→"
            tds.append(f'<td class="{cls}" title="{escape(d.get("slot_kst", ""))}">{sym}</td>')
        rows.append(f'<tr><td>{escape(s["site_id"].removeprefix("wp_"))} <span class="muted">{escape(s.get("mode", ""))}</span></td>' + "".join(tds) + "</tr>")
    legend = '<p class="muted">✓ 예약/검수대기 글 있음 · → 이번 실행에서 작성 요청 · … 작성 중 · · 빈 칸(다음 밤 작성) · – 너무 임박(당일 하한이 처리) · ! 2회 실패(점검 필요)</p>'
    return '<table class="grid">' + "".join(rows) + "</table>" + legend


def render(report: dict, queue_report: dict | None, policy: dict) -> str:
    s = report["summary"]
    results = report["results"]
    pending = sorted([r for r in results if r["status"] == "pending"],
                     key=lambda r: (not r.get("held_by_qc"), r.get("date_kst") or ""))
    future = sorted([r for r in results if r["status"] == "future"], key=lambda r: r.get("date_kst") or "")
    owner = [r for r in results if r.get("owner_action")]
    published = sorted([r for r in results if r["status"] == "publish"], key=lambda r: r["qc_score"])
    q = (queue_report or {}).get("summary") or {}
    actions = [a for a in report.get("actions") or [] if a.get("result") not in {"DRY_RUN"}]
    act_rows = "".join(
        f"<tr><td>{escape(a['site_id'].removeprefix('wp_'))}</td><td>{escape(str(a.get('post_id') or a.get('media_id')))}</td>"
        f"<td>{escape(FIX_KO.get(a['type'], a['type']))}</td><td>{escape(str(a.get('result')))}</td></tr>" for a in actions[:200])
    cards = [
        ("7일 큐", f"{q.get('filled_slots', '-')}/{q.get('target_slots', '-')}"),
        ("검수대기", s["pending"]), ("예약", s["future"]),
        ("공개글 QC 평균", s["avg_qc_score"] if s["avg_qc_score"] is not None else "-"),
        ("자동수정", s["auto_fixed"]), ("공개전 보류", s["held"]), ("총장 확인", s["needs_owner"]),
        ("읽기 실패 사이트", s["sites_error"]),
    ]
    card_html = "".join(f'<div class="card"><span class="muted">{escape(k)}</span><b>{escape(str(v))}</b></div>' for k, v in cards)
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>WP 검수 대시보드</title><style>{CSS}</style></head><body><main>
<h1>워드프레스 검수 대시보드</h1>
<p class="muted">갱신 {escape(report['generated_at_kst'])} KST · 모드 {escape(report['mode'])} · 링크의 미리보기/WP 편집은 각 사이트 로그인 필요 · QC 점수는 결정적 100점 루브릭(Rank Math 화면 점수와 다를 수 있음) · 문제 표시는 자동수정 전 기준</p>
<div class="cards">{card_html}</div>
<h2>1. 총장 검수할 글 (검수대기·QC 보류)</h2>
<p class="muted">WP에서 열기 → 내용 확인 → [예약]/[발행] 누르면 표시된 시각에 공개. 버릴 글은 휴지통. 손대지 않으면 공개되지 않습니다.</p>
{_table(pending, '검수대기 글이 없습니다.')}
<h2>2. 이번 주 예약 글 (손대지 않으면 예정 시각에 자동 공개)</h2>
<p class="muted">공개 전에 막고 싶은 글은 WP에서 열어 상태를 '검토 대기'로 바꾸면 됩니다.</p>
{_table(future, '예약된 글이 없습니다.')}
<h2>3. 총장 확인이 필요한 공개 글</h2>
<p class="muted">공개된 글의 제목·이미지 교체, 비공개 전환은 자동으로 하지 않습니다. 승인하시면 일괄 처리합니다.</p>
{_table(owner, '확인이 필요한 공개 글이 없습니다.', with_action=True)}
<h2>4. 7일 예약 큐 채움 현황</h2>
{_grid(queue_report)}
<h2>5. 최근 공개 글 QC (점수 낮은 순)</h2>
{_table(published, '최근 공개 글이 없습니다.')}
<h2>6. 자동 조치 기록</h2>
{('<table><tr><th>사이트</th><th>글/미디어</th><th>조치</th><th>결과</th></tr>' + act_rows + '</table>') if act_rows else '<p class="muted">이번 실행의 자동 조치 없음.</p>'}
</main></body></html>
"""
