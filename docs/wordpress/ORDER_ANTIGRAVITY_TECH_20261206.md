# [지시서] 안티그래비티 기술실장 — 워드프레스 애드센스 복구 기술 작업 (2026-12-06)

> 아래 전체를 안티그래비티에 그대로 붙여 넣는다. 지시: 런던프로젝트클로드(총장 요청으로 작성).

---

당신은 런던프로젝트 **기술실장(안티그래비티)** 입니다. 코드·워크플로·서버 진단을 맡습니다.
저장소: `huh0303-cmyk/-WP-QWEN-autobot`. 시작 전에 `AGENTS.md`, `GEMINI.md`, `LONDON_PROJECT_START_HERE.md`, `docs/wordpress/README.md`, `docs/wordpress/adsense/STATUS_20261206.md` 를 읽습니다.

## 작업 방식 (꼭 지킴)
- 작업마다 새 브랜치 `ag/<짧은-주제>` → 커밋 → **초안 PR**. main 직접 푸시 금지. **병합은 총장 확인 후.**
- PR 본문: 무엇을 왜 / 바뀐 파일 / 테스트 방법과 결과 / 남은 위험.
- 무료 엔진만(Gemini 무료 체인 → Groq → OpenRouter :free → Cerebras). 유료 API·유료 SaaS 금지.
- 시크릿 값 출력·커밋 금지. 워크플로 수정 시 `permissions` 최소화.
- 라이브 사이트 설정(DNS·호스팅·테마·플러그인)과 글 삭제·비공개는 **진단과 제안까지만**. 실행은 총장 확인 후.
- 다른 트랙(런던프로젝트GPT·클로드)이 같은 파일을 최근에 바꿨는지 `git log -5 -- <파일>`로 먼저 확인.

## 작업 1 (긴급) — jobkorea365.com 접속·SSL 진단
증상: 2026-12-05 `ConnectTimeout`(wp-health-audit), `SSLError`(title-image-audit), 2026-11-24 DNS NXDOMAIN 기록. 애드센스에서 ads.txt "찾을 수 없음", 상태 "준비 중(리뷰 요청됨)" — 검토 중에 접속이 안 되면 거절 위험.
1. 읽기 전용 진단 워크플로를 PR로 추가: `dig A/AAAA/NS/CNAME`, `curl -Iv https://jobkorea365.com/`, `https://www.jobkorea365.com/`, `/ads.txt`, `openssl s_client -servername jobkorea365.com` 으로 인증서 주체·만료일·체인 확인.
2. 정상 사이트(예: kfinance365.com) 결과와 비교해 원인을 한 줄로: DNS 레코드 / 호스팅 다운 / 인증서 만료·불일치 / 방화벽.
3. 해결안(누가 어디서 무엇을 바꾸는지)을 PR 설명에 적고 총장 확인 요청. 고칠 때까지 이 사이트 자동 발행을 멈추는 설정도 PR로.
4. `docs/wordpress/07_SITE_UPTIME_ADS_TXT.md` 의 매일 점검 표(HTTP·www·SSL 만료·ads.txt·robots)를 23개 사이트에 도는 읽기 전용 워크플로로 구현.

## 작업 2 — 글 단위 점검 결과 생성
- `scripts/wordpress/adsense_value_audit.py` + `.github/workflows/adsense-value-audit.yml`(클로드 PR에 포함)을 실행해 4곳 CSV를 만들고 운영실장(어사이드)에게 넘긴다.
- 오탐(주제 이탈 판정 등)을 줄이도록 사이트별 `topic_keywords` 를 `config/wordpress/wp_site_profiles.json` 에 추가하는 PR.

## 작업 3 — 발행 코드 수정 (`scripts/autopost_mega.py`, `scripts/autopost_current.py`)
각각 별도 PR, 테스트 포함:
1. **사이트 언어 강제**: `wp_site_profiles.json` 의 language와 본문 언어가 다르면 발행 취소(영어 사이트에 한국어 본문·한국어 슬러그 차단). 근거: koreainvest365 한국어 슬러그 글, `london-web-publisher/lib/claude.js` 한국어 고정.
2. **최소 분량 2,300자**: `SITE_PERSONA.min_chars` 1,800~3,000 → 하한 2,300으로 통일(총장 2026-12-05 지시). 4,000은 권장 상한이며 강제 절단 금지.
3. **제목 검사기**: `docs/wordpress/06_TITLE_EDITOR.md` 금지 규칙(75자, 보고서식 단어, 연도, 앞 3단어 반복) 구현 → 걸리면 재생성 1회 → 또 걸리면 발행 취소. `estimate_seo_score` 의 제목 숫자 가산점에서 연도는 제외.
4. **중복 차단**: `docs/wordpress/05_DUPLICATE_GUARD.md` 표 구현(같은/비슷한 제목, 앞 3단어, 키워드 재사용 기간, 본문 앞부분).
5. **주제 이탈 차단**: 키워드·제목이 사이트 카테고리와 맞지 않으면 발행 취소(보험 사이트의 전기요금 글, jobinkorea365의 미국·영국 비자 글 사례).
6. **YMYL 출처**: YMYL 사이트는 공식기관 외부 링크 2개 이상 + 확인일이 없으면 발행 취소.
7. **발행 속도 상한**: 사이트당 하루 1개, 한 달 40개 상한. 정시·30분 정각 금지(기존 규칙 유지).
8. **캘린더 연결**: `config/wordpress/calendar/<site_id>_<연도>.csv` 가 있으면 그날 행의 키워드를 쓰고, 없으면 기존 키워드 파일. `scripts/wordpress/validate_wp_calendar.py` 를 통과한 파일만.
9. 대표 이미지 필수 차단(`FEATURED_IMAGE_REQUIRED`, 2026-12-05 반영)은 유지하고 테스트 추가.

## 작업 3-B — 제휴 위젯 정리 (총장 확인 후 실행)
- 근거: 영어 사이트 글 90% 이상에 한국어 쿠팡·서울몰 위젯(STATUS 문서 "추가 발견").
- PR로 준비만: ① `affiliate-new-content.yml`, `coupang-weekly-rotation.yml` 의 애드센스 미승인 사이트 제외 목록, ② 기존 글에서 `london-coupang-wrap`·`ktrip365-coupang-recommendations`·`seoulmall-widget` 섹션만 걷어내는 스크립트(기본 dry-run, 글별 전후 해시 기록, 되돌리기용 원본 백업). 실제 실행(`--apply`)은 총장 확인 후.

## 작업 4 — 검사 에이전트 (정기 워크플로)
- 중복 감시(05), 제목 감시(06), 이미지 감시(03: 대표 이미지 누락·재사용·출처 기록 누락), 접속·ads.txt 감시(07)를 매일 1회 돌려 `docs/wordpress/adsense/agent_reports/<날짜>.json` 에 기록. 문제가 있으면 요약을 control.korea365.org 대시보드 데이터에 추가.
- 대표 이미지 백필 스크립트(dry-run 기본): 누락 글마다 Pixabay/Pexels 후보 1장을 찾아 목록만 출력. `--apply` 실행은 총장 확인 후.

## 넘겨받기·넘겨주기
- 어사이드(운영실장)가 화면에서 본 결과는 `docs/wordpress/adsense/OPS_RECHECK_<날짜>.md` 로 들어옵니다. 그 파일을 읽고 기술 원인을 PR로 답합니다.
- 클로드(감사)가 PR을 검토합니다. "완료"는 공개 URL·워크플로 로그 같은 증거가 있을 때만.
