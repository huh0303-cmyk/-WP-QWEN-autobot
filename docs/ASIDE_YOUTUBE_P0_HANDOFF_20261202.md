# LONDON PROJECT P0 인수인계 및 YouTube 전수 검증 보고

- 작성일시: 2026-12-02 00:32 KST
- 통제실: https://control.korea365.org/
- 기준 저장소: https://github.com/huh0303-cmyk/-WP-QWEN-autobot
- 추가 유료 결제: 없음 (무료 GitHub-hosted runner + 기존 Secrets만 사용)
- 자격증명 노출: 없음 (토큰·Secret 원문 미기록)

## 1. NASA_XFILES 및 OAuth 앱 검증 결과

- 이전 로컬 실행(`http://localhost:50662/oauth-received`)은 코드 수신 단계의 초기 표시였으며, 실제 토큰 저장은 2026-11-30 22:08 KST 로컬 기록(`oauth_reauth_state.json`)상 YouTube 채널 조회 HTTP 403으로 `blocked` 종료됨을 확인함.
- GitHub Actions 6시간 감시 및 비공개 배치(`46679234731`) 기준 `nasa` (`UCX52-G3e0u6pT1572gN0hTA`)는 `invalid_grant`로 차단 상태.
- Google Cloud Console(`seoul-journal-1781766889586`)에서 기존 `SEOUL JOURNAL` OAuth 앱은 **프로덕션 단계(외부, 한도 21/100)**임을 확인함. 테스트 7일 만료 단정 대신 6시간 주기 자동 갱신 감시와 정확한 채널 ID 일대일 검증·격리를 유지함.
- 정상 토큰 보호 원칙에 따라 `SEOUL JOURNAL`·타 채널 토큰으로 `nasa`를 덮어쓰지 않음.

## 2. YouTube 24개 대상 전수 조사 및 비공개 4초 기술 진단 결과

- 등록 23개 + 별도 `SEOUL JOURNAL` 1개 = **24개 전원 점검 완료 (미점검 0)**.
- **비공개 업로드·채널 일치·처리 완료 검증: 21/24개**
- **인증 차단 격리: 3/24개** (`nasa`, `seoul_journal`, `shopping`)
- 별도 정규 콘텐츠 제작(`youtube-github-worker.yml`, run `46668037408`): `history` 채널은 OAuth 통과 후 `scripts/archive_footage_longform.py` 실행 단계에서 exit code 1로 실패(콘텐츠/렌더 단계 오류, OAuth 문제와 분리 기록됨).

| 구분 | Key | 실제 채널명 (핸들) | 채널 ID | 상태 | 사유/영상 ID | 실행 증거 |
|---|---|---|---|---|---|---|
| 핵심 | `globalmusic` | CAFE_ROMANTIC (@cafe_romantic) | `UCbJfEtsffpgI5MsKkB7BYvQ` | verified | `mOIKVDNWSwk` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674727365 |
| 핵심 | `healing` | CAFE HEALING (@cafe_healing1) | `UC7yEsLM-HoXudngrD-4FIqg` | verified | `hw_NuNTLVUQ` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674747946 |
| 핵심 | `starbucks` | CAFE_STARBUCKSVIBES (@Starbucksvibes) | `UC_e-sbLkVgwJNYEeobolNog` | verified | `DUFIo8zSud8` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674769418 |
| 핵심 | `mbb` | CAFE_CLASSIC1 (@cafe_classic1) | `UC7jOhyMa-FIrzZuea97z1Pw` | verified | `D6DLWzMe7D4` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674788591 |
| 핵심 | `kpop` | CAFE_KPOP (@kpop_studio7) | `UCKZsfAWyCmY0jckf4IWZrqw` | verified | `MdtV2Cq7diw` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674811544 |
| 핵심 | `nasa` | NASA_XFILES | `UCtNLZO07Oh3UnXPI2CjOgNg` | blocked | `invalid_grant` | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46679234731 |
| 핵심 | `history` | HISTORY._TV2 (@HISTORY_TV2) | `UCVBvZwodUF4s57KeNicxQ3w` | verified | `2xcX-tUosWQ` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674830734 |
| 핵심 | `invention` | INVENTION_TV2 (@INVENTION_TV2) | `UCgNj-yS93A_fOHXXvG49fww` | verified | `pQBfPRiDXVc` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674854576 |
| 핵심 | `silent_era` | CINEMA_TV3 (@OLD_HOLLYWOOD1) | `UCLvy6kSpC8-7o3hnSrfQ47g` | verified | `Y0rFEPKiUBs` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674876314 |
| 핵심 | `retro_reels` | RETRO_USA1 (@RETRO_USA1) | `UCwh49EokdWFJqYFE_zA6XDQ` | verified | `SRaBjDAn-Hs` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46674897291 |
| 언어 | `language_en` | English_SOS1 (@english_sos1) | `UCrjkKWMHzAAvpLIFgHnwcWg` | verified | `EAtJV2obiGM` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `language_zh` | Chinese_SOS (@Chinese_SOS) | `UCGTd7RhfaUaGGbVRsNPUN6Q` | verified | `4wX2U4pG584` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `language_vi` | Vietnamese_SOS (@Vietnamese_SOS) | `UCRZ0uc_bxKDMwz3noBBi9KQ` | verified | `8LfbrqLMELw` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `language_es` | Spanish_SOS (@Spanish_SOS) | `UC9mvVEdL9Tllkit5v2Qv8UQ` | verified | `XF2JupKToDk` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `language_fr` | French_SOS (@french_sos) | `UCmt8f9yUT6iTxBys8eH4-Cg` | verified | `QOYAFVaANgI` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `language_de` | German_SOS (@german_sos) | `UCKF98zgzm7YRWlyMaoJJKIQ` | verified | `yHC0pooAlGI` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `language_it` | Italian_SOS (@Italian_SOS) | `UCK8B-BM09Cz-ockaQYLL5LA` | verified | `DqFzRsXi6S8` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `language_pt` | Portuguese_SOS (@Portuguese_SOS) | `UCKvKhETLGPaRV3qfWv2bM2g` | verified | `fc7D8E0q_V8` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `ko` | 서울국제대학-TOPIK센터 (@seoul_topik1) | `UCdA24IuR-JE7qButWv5jLqA` | verified | `TT2VF3Z3nhg` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 언어 | `ja` | Japanese_SOS (@japanese_sos) | `UCOWoNH_d6p45ywQ6W0Z1Jng` | verified | `kiLghOe67VE` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46676209854 |
| 추가 | `shopping` | Seoul_Jisoo1 (@rosiespicks) | `UCAizx0tPkRSol8sIhanN_QQ` | blocked | `invalid_client` | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46679234731 |
| 추가 | `health_japan` | Health_Clinic_Japan (@Health_Clinic_Japan) | `UCC_PcHMv-Uxpr00Pjw_J2Wg` | verified | `VnKhJ-MhJHY` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46679234731 |
| 추가 | `health_usa` | Health Clinic USA (@health_clinic_USA) | `UC91BpNSb4nUwD6jrpthK7FQ` | verified | `FiU6o3KbHxo` (private) | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46679234731 |
| 별도 | `seoul_journal` | SEOUL JOURNAL | `UChRUdHZlXSjftAqBtdDNEWA` | blocked | `unauthorized_client` | https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/46679234731 |

## 3. 적용된 코드·워크플로 수정 및 검증

- PR #318 (commit `fead2fb`): 6시간 YouTube 전수 OAuth 감시(`youtube-fleet-watchdog.yml`) 및 수동 비공개 배치 추가.
- PR #319 (commit `bb0a6e9`): `scripts/youtube_github_scheduler.py`에서 `youtube_workflow_status.json` 기반 OAuth 실패 채널만 격리, 재감사 복귀 시 자동 재개, 콘텐츠 오류는 미격리.
- commit `ae925b0`: `health_japan`·`health_usa`를 `youtube-channels` 환경으로 오연결하던 문제 수정(저장소 Secrets 경로 유지) 및 비공개 차단 상태 기록 보강.
- 통제실(`control-center-pages/index.html`, commit `b9064c9`): 핵심 9/10, 추가 12/14, 미점검 0, 비공개 시험 검증 21건 및 영상 링크 실시간 반영 확인.
- 회귀시험: `test_oauth_isolation.py`(8건) + `test_watchdog_topology.py`(5건) 총 13건 통과.

## 4. 차단된 3개 채널 원인 및 사용자 필요 조치

1. `nasa` (`UCX52-G3e0u6pT1572gN0hTA`): `invalid_grant` -> `NASA_XFILES` 소유 Google 계정으로 해당 OAuth 클라이언트에서 새 Refresh Token 발급 및 `YOUTUBE_OAUTH_REFRESH_TOKEN_NASA_SPACE_TIMES` 재설정 필요.
2. `seoul_journal` (`UChRUdHZlXSjftAqBtdDNEWA`): `unauthorized_client` -> `SEOUL_JOURNAL_YOUTUBE_OAUTH_REFRESH_TOKEN`이 등록된 `YOUTUBE_OAUTH_CLIENT_ID`/`SECRET`과 일치하는 클라이언트에서 발급되었는지 확인 및 재발급 필요.
3. `shopping` (`UC2r2y0w0jS0yX0oR7912pUQ`, `Seoul_Jisoo1`): `invalid_client` -> `YOUTUBE_OAUTH_CLIENT_ID_SHOPPING_SEOUL_JISOO1` 및 `SECRET` 오타·폐기 여부 확인 후 갱신 필요.

## 5. Anti-Gravity Boss / YouTube·TikTok 에이전트 전달 상태

- 기존 대화 `London Seven-Agent Operations`(Boss) 및 `London - Video YouTube and TikTok` 확인 완료.
- 현재 기본 모델(`Gemini 4 Neon`) 무료 할당량 소진(재설정 시각 2026-12-02 01:56:08 KST) 및 Boss 대화의 파일 접근 승인 대기로 즉시 메시지 전송 불가(유료 초과사용 미허용).
- 본 인수인계서를 공유 문서로 게시하고, 할당량 재설정 직후(`01:57 KST`) 1회성 전달 루틴(`NDecLCBylVxs5kH2`)을 예약함.
