# SNS 6계정 발행 준비 — 2026-12-12 (런던프로젝트클로드)

요청: 총장 "6개계정 발행준비" (2026-12-12 09:00 KST)

## 준비한 것 (모두 기존 `meta_12_publisher.py` 경로 그대로 사용)
| 계정 | 오늘(12-12) | 다음 회차 버퍼 |
|---|---|---|
| korean_sos1 | 5강(사과) — 기존 검수본 | 6강(헤어질 때) 신규 검수본 |
| english_sos1 | 9강(뜻 묻기) — 기존 검수본 | 10강(첫 복습) 신규 검수본 |
| japanese_sos1 | 8강(다시 말해 달라고 하기) — 기존 검수본 | 9강(뜻 묻기) 신규 검수본 |
| chinese.sos1 | 5강(사과) — 기존 검수본 | 6강(헤어질 때) 신규 검수본 |
| seoul_jisoo1 | `config/meta_reviewed_editorial_2026-12-12.json` (목도리 길이, 실내화 사이즈) | `..._2026-12-13.json` (탁상 달력, 장갑 사이즈) |
| seoul_journal1 | `data/meta_12_seoul_journal_queue.json` 4슬롯, 출처 원문 직접 확인 | — |

- 언어 계정 회차는 발행 영수증 기준(`max(published lesson)+1`)으로 계산: 한5·영9·일8·중5 (12-09 이후 발행 없음 → 회차 정지 상태).
- journal 출처: 정책브리핑 2027 민생예산 기사(newsId=148977643, 2026-12-11), 보건복지부 틈새돌봄 보도자료(KDI 경제정보센터 게재 num=291025). 수치는 원문 문장 그대로만 사용.

## 검증
- 임시 복사본에서 12-12 전 16슬롯 + 12-13 jisoo 4슬롯을 실제 publisher 함수(`generate`, `caption_matches_platform`, `duplicate_content`, `make_image`, `source_for`)로 통과 확인. 실패 0.
- 다음 회차 4개 언어 카드 렌더링 및 육안 확인(글리프 누락 없음).
- journal 캡션은 발행 시점에 Gemini 무료 모델이 verified_facts만으로 생성(미리보기 불가).

## 막힌 것 (발행 불가 원인)
- `docs/meta_daily_status.json` (2026-12-11 23:57 KST): 12개 대상 모두 Graph API 401. 12-11 auth preflight 기준 통과는 threads:english_sos1 1개뿐.
- 토큰 재발급은 계정 소유자 로그인 필요 → `docs/META_12_ACCOUNT_TOKEN_SETUP_RUNBOOK_2026-11-23.md` 절차.
- seoul_jisoo/journal 편집 파일은 main에 있어야 publisher가 읽음 → PR 병합 필요.

## 다음 조치
1. 총장: 계정별 토큰 재발급·`META-SOCIAL` 환경 시크릿 저장.
2. PR 병합 후 `meta-12-auth-preflight` 수동 실행 → 통과 계정부터 당일 슬롯 자동 복구 발행(publisher는 같은 KST 날짜 안에서 지난 슬롯도 처리).
