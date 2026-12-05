# 워드프레스 전용 운영 지침 (WordPress only)

**기준일: 2026-12-05 (KST)** · 요청: 총장 · 상태: 지침(정책). 발행 코드 반영은 별도 승인 후.

## 왜 이 폴더인가
- 이 저장소(`-WP-QWEN-autobot`)가 실제 워드프레스 발행을 돌린다. 흐름은
  `.github/workflows/daily-network-publish.yml` → `scripts/autopost_current.py` → `scripts/autopost_mega.py`이고,
  키워드는 `data/keywords/*.txt`, SEO 70점 게이트는 `autopost_mega.py`의 `SEO_TARGET=70`·`estimate_seo_score`, 사이트 목록은 `config/automation_hub_sites.json`이다.
- `london-web-publisher`는 브라우저용 수동 발행 화면이라 정기 발행 규칙을 읽지 않는다.
- 블로그스팟·티스토리·유튜브·SNS는 이 폴더를 쓰지 않는다. 플랫폼마다 `docs/<플랫폼>/` 폴더를 따로 둔다.

## 대상 사이트
- 활성 일반 블로그 **22개**: `config/wordpress/wp_site_profiles.json`의 `sites`.
- 제외: koreanews365.com(뉴스룸, RSS 기반·길이 예외), theseouljournal.com(비활성), ksa-korea.org·sis-korea.com·ki-korea.com(은퇴).

## 역할과 순서
| 순서 | 역할 | 지침 | 산출물 |
|---|---|---|---|
| 1 | 황금주제·키워드 담당 | [01_TOPIC_KEYWORD_CALENDAR.md](01_TOPIC_KEYWORD_CALENDAR.md) | 사이트별 365일 캘린더 `config/wordpress/calendar/<site_id>_<연도>.csv` |
| 2 | 글쓰기 담당 | [02_WRITER.md](02_WRITER.md) | 본문 2,300~4,000자 초안 |
| 3 | 이미지 담당 | [03_IMAGE.md](03_IMAGE.md) | 대표 이미지 1장 + ALT + 출처 기록 |
| 4 | 퀄리티 확인 담당 | [04_QUALITY_SEO_GATE.md](04_QUALITY_SEO_GATE.md) | SEO 점수, 통과/차단, 발행 배치 결정, 공개 URL 확인 |
| 5 | 중복 콘텐츠 담당 | [05_DUPLICATE_GUARD.md](05_DUPLICATE_GUARD.md) | 발행 전 중복 차단, 기존 글 병합 후보표 |
| 6 | 제목 담당(AI 티 제거) | [06_TITLE_EDITOR.md](06_TITLE_EDITOR.md) | 제목 금지 규칙 검사, 기존 글 제목 교체 목록 |
| 7 | 사이트 접속·ads.txt 담당 | [07_SITE_UPTIME_ADS_TXT.md](07_SITE_UPTIME_ADS_TXT.md) | 매일 HTTP·SSL·www·ads.txt 점검 |
| 8 | 가치 없음 복구·재신청 담당 | [08_LOW_VALUE_RECOVERY.md](08_LOW_VALUE_RECOVERY.md) | 글 4분류, 사이트 보강, 재신청 기준·순서 |

이미지 담당(3)은 새 글 1장 규칙에 더해 **기존 글 대표 이미지 누락 백필**도 맡는다(2026-12-06 실측: 가치 없음 판정 사이트 글의 30~39% 누락).

애드센스 현황·원인: [adsense/STATUS_20261206.md](adsense/STATUS_20261206.md) · 담당 분담: [COLLABORATION_AG_ASIDE.md](COLLABORATION_AG_ASIDE.md) · 붙여 넣는 지시서: [어사이드 운영실장](ORDER_ASIDE_OPS_20261206.md), [안티그래비티 기술실장](ORDER_ANTIGRAVITY_TECH_20261206.md)

앞 단계가 통과해야 다음 단계로 넘어간다. 퀄리티 담당이 막은 글은 발행하지 않는다.

## 파일
- `config/wordpress/wp_role_policy.json` — 역할별 숫자 기준(기계 판독용).
- `config/wordpress/wp_site_profiles.json` — 사이트별 카테고리·독자·톤앤매너·필수/금지·계절 이슈·미해결 충돌.
- `config/wordpress/calendar/_TEMPLATE.csv` — 캘린더 양식.
- `scripts/wordpress/validate_wp_calendar.py` — 캘린더 검사기(발행 코드와 무관, 읽기 전용).

## 우선순위
1. 총장의 최신 지시
2. 이 폴더 + `config/wordpress/*`
3. `LONDON_PROJECT_START_HERE.md`, `config/LONDON_PROJECT_UNIFIED_CONTENT_POLICY_20261114.json`
4. `config/SITE_EDITORIAL_PLAYBOOKS.md`, `config/WP24_CATEGORY_MASTER.json`, `config/golden_keyword_policy.json`

공통 정책과 다른 값은 **글 길이 하나**다. 공통 2,500~4,000자 → 워드프레스 2,300~4,000자(총장 2026-12-05).

## 바꾸지 않는 공통 원칙
- 목적은 애드센스 승인과 수익. 양 채우기·날조 금지.
- 글쓰기는 무료 엔진만. 모든 무료 엔진이 실패하면 그 글은 발행 취소.
- 대표 이미지는 Pixabay/Pexels 1장.
- 올렸는지 못 올렸는지 공개 URL로 확인해서 분명히 보고. 실패면 원인과 해결까지.

## 지침과 실제 코드의 차이 (2026-12-05 확인)
지침은 커밋됐지만 발행 코드는 아직 이 파일들을 읽지 않는다. 차이는 `wp_role_policy.json`의 `known_code_gaps_2026_12_05`에 적었다. 요약:
- 사이트별 최소 글자 수가 코드에서는 1,800~3,000이라 2,300 미만 글이 나올 수 있다.
- 365일 캘린더 대신 키워드 파일에서 무작위로 뽑는다.
- SEO 점수식이 제목 숫자에 +2점을 줘 연도 삽입을 유도할 수 있다.
코드 수정은 총장 승인 후 별도 PR로 진행한다.
