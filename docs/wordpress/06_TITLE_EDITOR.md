# 6. 제목 담당 — AI 티 나는 제목 고치기 (Title Editor)

**기준일 2026-12-06 · 근거: adsense/STATUS_20261206.md** (가치 없음 4곳 영어 제목 46~82%가 75자 초과, 20~30%가 기관 보고서식 단어)

## 금지
- 75자 넘는 영어 제목, 45자 넘는 한국어 제목
- 보고서식 단어: Navigating, Regulatory, Compliance, Standards, Framework, Institutional, Statutory, Provisions, Landscape, Comprehensive, Ultimate, Essential, Unlocking, Deep Dive, Everything You Need, Complete Guide / 한국어 "완벽 가이드", "총정리", "모든 것"
- 제목에 연도(2025, 2026…). 날짜는 본문 "확인일"에 쓴다.
- "X and Y: A, B, and C" 처럼 콜론 뒤 나열 3개 이상
- 같은 사이트 최근 50개와 앞 3단어가 같은 제목
- 템플릿 그대로(`TITLE_TEMPLATES_EN/KO`의 "{keyword}: Where to Start" 류)를 키워드만 바꿔 연달아 쓰기

## 좋은 제목 규칙
- 독자가 검색창에 칠 질문이나 상황을 그대로: "Does NHIS Cover Dental Care for E-9 Workers?"
- 구체적 대상 1개 + 구체적 결과 1개. 숫자는 실제 본문에 있는 것만.
- 영어 45~65자, 한국어 20~35자 권장.
- 본문 첫 문단이 제목 질문에 바로 답해야 한다.

## 기존 글 제목 고치기 절차
1. CSV에서 `AI_SOUNDING_TITLE` / `TITLE_TOO_LONG` / `YEAR_IN_TITLE` 행을 고른다.
2. 새 제목 후보 2개 → 위 규칙 검사 → 1개 선택.
3. **슬러그(URL)는 바꾸지 않는다.** 제목과 SEO 제목만 바꾼다(링크가 깨지지 않게).
4. 바꾼 기록: 글 ID / 이전 제목 / 새 제목 / 날짜를 남긴다.
5. 하루 사이트당 20개 이하로 나눠 바꾼다(한꺼번에 대량 수정은 다시 기계적 신호가 된다).

## 발행 코드 쪽 (기술실장 담당, PR로)
- `autopost_mega.py` 의 `estimate_seo_score` 제목 숫자 가산점이 연도 삽입을 유도 → 연도면 가산 0.
- 발행 직전 위 금지 규칙으로 제목을 검사하고, 걸리면 재생성 1회 → 또 걸리면 발행 취소.
