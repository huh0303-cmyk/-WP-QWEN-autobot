# 워드프레스 주간 예약 큐 + QC 에이전트 배치 (2026-12-06)

총장 요청(2026-12-06): "워드프레스를 일주일치씩 미리 예약발행해 놓고 내가 검수 후 발행하면 어떨까? 애드센스 승인에 도움될까? 에이전트 잘 배치해줘. 특히 SEO 점수 확인으로 발행 후 퀄리티 컨트롤 — 반복 제목, 이미지 등 안 맞으면 즉시 바꾸는 역할."

설정 파일: `config/wordpress/wp_weekly_queue_qc.json` · 검수 화면: https://control.korea365.org/wp-review/ (병합 후 첫 QC 실행부터)

## 1. 에이전트 배치

| 역할 | 실행 주체 | 언제(KST) | 하는 일 | 자동으로 하지 않는 것 |
|---|---|---|---|---|
| ① 작성(큐) 에이전트 | `wp-weekly-queue.yml` → `scripts/wordpress/wp_weekly_queue.py` | 매일 밤 23:13·00:43·02:13·03:43·05:13 | 22개 일반 블로그의 앞으로 7일 중 빈 날을 찾아 기존 발행기(`daily-network-publish.yml`)를 `schedule_at`(예약 시각)으로 호출. 1회 최대 4건, 같은 날 중복 방지 claim | 오늘 글(일일 하한 담당), 뉴스룸(RSS 속보라 미리 못 씀) |
| ② 검수대기 관리 에이전트 | `wp-quality-control.yml` (공개 전 글 부분) | 06:23·13:47·19:17 | 예약 글(future)을 공개 전에 점검. 중대 문제(HARD)가 있으면 `pending`(검토 대기)으로 돌려 공개를 막음. 검수 화면 갱신 | 공개된 글 비공개 |
| ③ QC 에이전트 | `wp-quality-control.yml` → `scripts/wordpress/wp_quality_control.py` | 같은 시각 + 일요일 04:41 14일 점검 | 최근 3일 공개 글 점검, 메타설명·포커스키워드·대표이미지 ALT를 즉시 보강(바뀌기 전 값 기록) | 공개 글 제목·이미지 교체, 비공개·삭제(총장 확인 목록으로) |
| ④ 일일 하한(기존) | `daily-publication-floor.yml` | 06:07~22:37 30분마다 | 그날 예약 글이 있으면 새 글을 만들지 않음. 예약 시각이 20분 지나도 WP가 공개 안 했으면(WP-Cron 누락) 그 글을 공개. 큐가 비면 기존처럼 즉시 작성 | — |
| ⑤ 보고 에이전트 | 아침 보고(07:21) | 매일 | `data/wp_qc/morning_summary.json`의 `lines`·`owner_items`를 카톡/메일에 1~2줄로 | — |
| 감사 | Deterministic audit | — | VERIFIED_COMPLETE 발급은 감사 엔진만 | — |

글쓰기 엔진·품질 게이트·이미지 규칙은 바꾸지 않았다(무료 Gemini 체인, 기존 SEO 게이트, 이미지 1장). 유료 API 없음.

## 2. 두 가지 모드 (`queue.default_mode`, 사이트별 `site_modes`로 덮어쓰기)

- `future`(예약, 기본값): 정해진 시각에 자동 공개. 공개 전 ②가 문제 글을 보류. 총장은 검수 화면 2번 표에서 보고 싶은 글만 열어 보고, 막고 싶으면 WP에서 상태를 '검토 대기'로 바꾼다. 보류된 날은 다음 밤 ①이 대체 글을 만든다.
- `pending`(검수대기): 총장이 WP 관리자에서 [예약]/[발행]을 눌러야 공개. 날짜가 미리 들어가 있어 누르면 그 시각에 공개된다. 승인하지 않으면 그날 글은 없다(일일 하한이 대체 글을 만들지 않음).

## 3. QC 점검 항목

HARD(공개 전이면 보류, 공개 후면 총장 확인): 제목 중복·유사(유사도 0.85 또는 단어 Jaccard 0.6), 제목 연도, 찍어낸 제목 표현, 대표 이미지 없음, 14일 내 같은 이미지(사이트 간 포함), 사이트 언어와 다름, 본문 2,300자 미만, 마크다운·자리표시 잔여, YMYL 9개 사이트 공식기관 도메인 2개 미만, QC 점수 70 미만.

SOFT(자동 보강 또는 표시): 메타설명 없음·길이·중복, 포커스 키워드 없음, 이미지 ALT 없음, 본문 과다, 본문 이미지 2장 이상, H2 없음.

QC 점수: 스크립트의 결정적 100점 루브릭(키워드 위치·제목/메타 길이·본문 길이·H2·이미지·ALT·외부/내부 링크·목록). Rank Math 화면 점수와 같은 값이 아니다. 발행기가 저장한 `rank_math_seo_score`(발행기 추정치)도 함께 표시한다.

자동 변경 기록: `data/wp_qc/changes/YYYY-MM-DD.jsonl` (변경 전 값 포함 → 되돌리기 가능). 사이트당 1회 최대 30건.

## 4. 발행기 변경

- `daily-network-publish.yml`에 `review_mode` 입력 추가(`pending`이면 `WP_REVIEW_HOLD=pending`). 빈 값이면 기존 동작 그대로.
- `scripts/autopost_mega.py`: 검수대기 모드면 `status=pending`+예약 날짜로 저장하고 공개 검증·IndexNow를 하지 않는다. 제목 중복 검사가 공개 글만 보던 것을 예약·검수대기 글까지 보도록 확장(큐 안에서 같은 제목 반복 방지).
- `scripts/daily_publication_floor.py`: 그날 예약 글이 있으면 `QUEUED`로 두고 새로 쓰지 않음. 읽기 실패 시에는 기존 동작으로 폴백.

## 5. 애드센스 관점 (확인/추정 구분)

도움이 되는 점
- 확인: 구글 스팸 정책은 순위 조작 목적으로 가치 없는 글을 대량 생성하는 것(scaled content abuse)을 위반으로 본다. 만든 방식(사람/AI)보다 결과물의 가치가 기준이다. 사람 검수와 중복·찍어낸 제목 차단은 이 위험을 직접 줄인다. https://developers.google.com/search/docs/essentials/spam-policies , https://developers.google.com/search/docs/fundamentals/using-gen-ai-content
- 추정: 공개 전 보류로 '가치 없음' 판정의 원인이 되는 글(중복 제목·이미지 없음·짧은 글·사실 오류)이 공개되는 비율이 줄어든다. 하루 1개 일정한 간격도 유지된다.

한계
- 예약 발행 자체는 승인 기준이 아니다(추정: 공개된 글의 품질만 평가 대상).
- 22개 사이트 × 7일 = 주 154편을 한 사람이 다 읽는 것은 현실적이지 않다. 그래서 기본값은 '예약 + 문제 글 자동 보류'로 두고, 총장은 보류 글과 YMYL 글 위주로 본다.
- QC는 형식(중복·이미지·메타·길이·출처 수)을 잡는다. 사실관계 오류는 자동으로 못 잡는다(12월 5일 Kworld 사례). YMYL 사실 확인은 사람 몫이다.
- 이미 공개된 낮은 품질 글 정리(비공개·병합)는 별도 승인 작업이다(`docs/wordpress/08_LOW_VALUE_RECOVERY.md`, PR #358).

## 6. 아직 확인 안 된 것
- 실제 사이트에 대한 실행은 병합 후 첫 실행에서 확인한다(이 세션 클라우드 환경은 사이트 접속이 프록시로 막힘). 첫 실행은 수동 dry-run 권장: Actions → "WP weekly queue" → dry_run=true, "WP quality control" → apply=false.
- `WP_USER` 시크릿 존재 여부(다른 워크플로 12곳이 사용). 없으면 두 워크플로가 "WP_USER secret missing"으로 멈춘다.
- 각 사이트 REST가 `rank_math_description`·`rank_math_focus_keyword` 메타를 읽기/쓰기로 노출하는지(발행기가 쓰고 있으므로 쓰기는 됨으로 추정).
- WP `dates_are_gmt`(5.7+) 지원. 미지원이어도 클라이언트에서 date_gmt로 다시 거른다.

## 7. 보안 발견 (조치 필요)
- `scripts/daily_rankmath_check.py` 등 공개 저장소 파일 2개에 WP 로그인 비밀번호가 평문으로 들어 있다(값은 여기 적지 않음). 비밀번호 변경과 코드에서 제거(시크릿 사용)가 필요하다. 이번 PR은 이 파일을 건드리지 않았다.
