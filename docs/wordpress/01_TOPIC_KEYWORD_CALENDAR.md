# 1. 황금주제·키워드 담당 — 365일 날짜별 캘린더

**기준일: 2026-12-05** · 상위 지침: [README](README.md) · 숫자 기준: `config/wordpress/wp_role_policy.json` → `roles.topic_keyword`

## 하는 일
사이트마다 1년 365일(윤년 366일) 동안 **하루 1편**씩 무엇을 쓸지 날짜별로 미리 정한다. 글쓰기 담당은 그날 줄만 보고 쓴다.

## 산출물
- 파일: `config/wordpress/calendar/<site_id>_<연도>.csv` (예: `wp_ktrip365_2027.csv`)
- 양식: `config/wordpress/calendar/_TEMPLATE.csv` 의 열을 그대로 쓴다.
- 사이트 22개 × 365줄. `site_id`는 `config/wordpress/wp_site_profiles.json` 값과 같아야 한다.

| 열 | 뜻 | 규칙 |
|---|---|---|
| date | 발행일(KST, YYYY-MM-DD) | 빠진 날·중복 날 없음 |
| slot_time_kst | 발행 시각 | 정시(:00)·정각 30분(:30) 금지. 사이트마다 다른 분 |
| site_id | 사이트 | 프로필 파일 값 |
| category | 카테고리 | 프로필 `categories.allowed` 안에서만. 새 카테고리 금지 |
| primary_keyword | 핵심 키워드 | 연도(2026 등) 금지. 템플릿 꼬리말 금지 |
| search_intent | 검색 의도 | how_to / compare / cost / eligibility / schedule / checklist / explain 중 하나 |
| angle | 이 글만의 각도 | 구체적 상황·조건·대상. "총정리" 류 금지 |
| season_hook | 계절·일정 근거 | 없으면 빈칸. 날짜가 걸린 일정은 공식 공고 확인 후 기입 |
| ymyl | 돈·건강·법·비자 여부 | TRUE/FALSE |
| official_sources | 공식 출처 후보 | ymyl=TRUE면 `;`로 구분한 공식기관 URL 2개 이상 |
| internal_links | 내부 링크 후보 | 같은 사이트 기존 글 또는 계획 글 |
| keyword_score | 황금키워드 점수 | 0~100. 70 미만은 넣지 않음 |
| score_evidence | 점수 근거 | GSC/트렌드/뉴스 반복 등. 없는 신호는 0점이고 "없음"이라고 적음 |
| status | 상태 | PLANNED → LOCKED → WRITING → QA_PASS → PUBLISHED / HOLD |
| post_url | 발행 URL | 발행 후 퀄리티 담당이 기록 |
| notes | 메모 | |

## 만드는 순서
1. **사이트 확인**: `wp_site_profiles.json`에서 독자·카테고리·필수/금지·계절 이슈를 읽는다.
2. **후보 모으기**: 기존 `data/keywords/*.txt`, 사이트 GSC 검색어, 구글 트렌드/네이버, 공식기관 공지 일정을 모은다. GSC 노출 수를 "시장 검색량"이라고 부르지 않는다.
3. **점수 매기기**: `config/golden_keyword_policy.json`의 100점 배점을 쓴다(GSC 수요 25, 매체 반복 20, 트렌드 20, 사이트 적합 15, 행동형 검색의도 10, 공식 출처 존재 10). 70점 미만 버림. 정책·사고·의료·금융·법률·비자 주제는 공식 출처가 없으면 점수와 상관없이 HOLD.
4. **날짜에 배치**:
   - 날짜가 정해진 이슈(연말정산, 종합소득세, 개강, 벚꽃 등)는 그 일정 **2~4주 전**에 둔다. 검색이 일정보다 먼저 오르기 때문이다.
   - 나머지 날은 상시 수요 키워드로 채운다.
   - 한 달 안에서 한 카테고리가 60%를 넘지 않게 섞는다(카테고리가 1개뿐인 사이트는 검색 의도를 섞는다).
5. **중복 막기**:
   - 같은 사이트 안에서 1년 동안 같은 핵심 키워드 금지(제목·주제 유사도 0.85 이상도 중복으로 본다).
   - 다른 사이트와 30일 안에 같은 키워드 금지. 겹치는 주제는 사이트 성격에 맞는 쪽으로 보낸다(예: 암호화폐는 koreacrypto365, 세금 환급은 koreataxnlaw).
   - 이미 발행된 최근 제목과 겹치면 뺀다.
6. **검사기 돌리기**: `python scripts/wordpress/validate_wp_calendar.py config/wordpress/calendar/<파일>.csv` 가 통과해야 커밋한다.
7. **커밋**: 캘린더는 GitHub에 커밋해야 공식이다. 채팅에만 있는 계획은 인정하지 않는다.

## 미리 만들되 매달 다시 확인
- 1년 치를 한 번에 만들되, 다음 **30일만 LOCKED**로 확정한다. 31~365일은 PLANNED(잠정).
- 매달 1회 다음 30일을 다시 점검해 LOCKED로 올린다. 이때 바뀐 제도·일정·트렌드를 반영한다.
- 이유: 트렌드·제도·행사 날짜는 1년 전에 확정할 수 없다. 1년 계획을 고정하면 틀린 날짜로 글을 쓰게 된다.

## 금지
- 키워드·제목에 연도 넣기(역사적 사실처럼 꼭 필요한 경우만 예외, 사유 기록).
- `2026 Public Services` 같은 꼬리말 템플릿, "Ultimate Guide", "Everything You Need to Know", "총정리", "완벽 가이드".
- 확인 안 된 행사 날짜·발매일을 LOCKED로 넣기(K-pop 컴백은 소속사 공지 후).
- 날짜를 채우려고 사이트 주제 밖 키워드 넣기.

## 지금 키워드 파일에서 먼저 고칠 것 (2026-12-05 측정)
`data/keywords/` 50개씩의 파일에서:
- 연도 포함 키워드: k-trip365 20개, korea365 17개, koreawedding365 17개, krealestate365 14개, kstudy365 12개, koreainsurance365 11개, jobinkorea365 11개 등.
- 카테고리 불일치: 키워드 파일 카테고리가 카테고리 마스터보다 많은 사이트가 대부분(jobkoreaglobal 6개 → 마스터 1개).
- 사이트 간 겹침: koreainvest365에 암호화폐 키워드 18개(koreacrypto365와 겹침).
사이트별 상세는 `wp_site_profiles.json`의 `open_issues`.
