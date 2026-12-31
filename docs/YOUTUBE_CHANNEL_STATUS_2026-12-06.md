# YouTube 채널 현황 점검 (2026-12-06 02:30 KST)

- Status: 공개 페이지 실측 기록 (VERIFIED_COMPLETE 아님)
- 요청: 총장 — 운영 중인 모든 유튜브 채널명·핸들·구독자 수, 잘 되는 채널과 가장 큰 문제
- 방법: 각 채널 공개 페이지(로그아웃) 헤더의 구독자/영상 수 + 채널 RSS(최신 공개 영상 최대 15개) 게시일·조회수
- 목록 출처: config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json, config/youtube_public_identities_2026-12-01.json

## P0 발견: NASA_XFILES 채널 삭제됨

- `UCtNLZO07Oh3UnXPI2CjOgNg` 공개 페이지: "YouTube 커뮤니티 가이드를 위반했기 때문에 채널이 삭제되었습니다." RSS 404.
- `docs/ASIDE_YOUTUBE_P0_HANDOFF_20261202.md`는 이를 OAuth `invalid_grant`로 분류하고 토큰 재발급을 조치로 적었으나, 원인은 채널 해지임. 토큰 재발급으로 해결 불가.
- 같은 문서의 재인증 대상 `UCX52-G3e0u6pT1572gN0hTA`(nasa)와 `UC2r2y0w0jS0yX0oR7912pUQ`(shopping)는 둘 다 "존재하지 않는 채널". shopping 실제 ID는 `UCAizx0tPkRSol8sIhanN_QQ`(@rosiespicks).
- 정책: https://support.google.com/youtube/answer/2802168 — 해지된 사용자의 다른 채널 사용·생성 금지, 연결 채널 동반 해지 가능. 새 NASA 채널로 우회 금지.

## 실측 표

| 채널 | 핸들 | 채널 ID | 구독자 | 영상 | 최근 공개 | 7일/30일 공개 | 최근15 조회합 |
|---|---|---|---|---|---|---|---|
| 서울국제대학-TOPIK센터 | @seoul_topik1 | UCdA24IuR-JE7qButWv5jLqA | 5.83천 | 1.3천 | 12-04 | 13/15+ | 931 |
| 서울저널 | @seouljournal1 | UChRUdHZlXSjftAqBtdDNEWA | 260 | 90 | 12-02 | 15/15+ | 11,678 |
| English_SOS1 | @english_sos1 | UCrjkKWMHzAAvpLIFgHnwcWg | 58 | 102 | 12-04 | 13/15+ | 13,544 |
| Japanese_SOS | @japanese_sos | UCOWoNH_d6p45ywQ6W0Z1Jng | 39 | 146 | 12-04 | 15/15+ | 4,205 |
| Chinese_SOS | @Chinese_SOS | UCGTd7RhfaUaGGbVRsNPUN6Q | 20 | 25 | 12-02 | 1/7 | 2,114 |
| CAFE HEALING | @cafe_healing1 | UC7yEsLM-HoXudngrD-4FIqg | 13 | 33 | 11-06 | 0/1 | 100 |
| CAFE_ROMANTIC | @cafe_romantic | UCbJfEtsffpgI5MsKkB7BYvQ | 12 | 39 | 11-05 | 0/1 | 265 |
| German_SOS | @german_sos | UCKF98zgzm7YRWlyMaoJJKIQ | 8 | 22 | 12-02 | 1/7 | 706 |
| CAFE_KPOP | @kpop_studio7 | UCKZsfAWyCmY0jckf4IWZrqw | 7 | 13 | 10-05 | 0/0 | 1,088 |
| Portuguese_SOS | @Portuguese_SOS | UCKvKhETLGPaRV3qfWv2bM2g | 6 | 26 | 12-02 | 1/7 | 883 |
| CAFE_STARBUCKSVIBES | @Starbucksvibes | UC_e-sbLkVgwJNYEeobolNog | 4 | 6 | 12-05 | 2/2 | 70 |
| Health_Clinic_Japan | @Health_Clinic_Japan | UCC_PcHMv-Uxpr00Pjw_J2Wg | 4 | 24 | 11-30 | 1/6 | 88 |
| Seoul_Jisoo1 | @rosiespicks | UCAizx0tPkRSol8sIhanN_QQ | 4 | 6 | 11-09 | 0/4 | 5,005 |
| Vietnamese_SOS | @Vietnamese_SOS | UCRZ0uc_bxKDMwz3noBBi9KQ | 3 | 25 | 12-02 | 1/7 | 738 |
| French_SOS | @french_sos | UCmt8f9yUT6iTxBys8eH4-Cg | 3 | 26 | 12-02 | 1/7 | 441 |
| Italian_SOS | @Italian_SOS | UCK8B-BM09Cz-ockaQYLL5LA | 3 | 22 | 12-02 | 1/7 | 697 |
| CAFE_CLASSIC1 | @cafe_classic1 | UC7jOhyMa-FIrzZuea97z1Pw | 3 | 22 | 10-01 | 0/0 | 80 |
| Health Clinic USA | @health_clinic_USA | UC91BpNSb4nUwD6jrpthK7FQ | 2 | 32 | 12-05 | 5/14 | 23 |
| HISTORY._TV2 | @HISTORY_TV2 | UCVBvZwodUF4s57KeNicxQ3w | 2 | 10 | 12-05 | 2/2 | 53 |
| INVENTION_TV2 | @INVENTION_TV2 | UCgNj-yS93A_fOHXXvG49fww | 2 | 6 | 08-26 | 0/0 | 160 |
| RETRO_USA1 | @RETRO_USA1 | UCwh49EokdWFJqYFE_zA6XDQ | 2 | 5 | 09-02 | 0/0 | 151 |
| Spanish_SOS | @Spanish_SOS | UC9mvVEdL9Tllkit5v2Qv8UQ | 1 | 23 | 12-02 | 1/7 | 945 |
| CINEMA_TV3 | @OLD_HOLLYWOOD1 | UCLvy6kSpC8-7o3hnSrfQ47g | 1 | 6 | 08-25 | 0/0 | 38 |
| NASA_XFILES | - | UCtNLZO07Oh3UnXPI2CjOgNg | 삭제됨 | - | - | - | - |
| korean survival | @koreansurvival | UC4n-HHAED1mBKcU6x-Row2Q | 비공개/0 | 0 | - | - | - |

## 미검증
- 로그인 계정 전환 목록과 대조하지 않음(레지스트리 밖 채널 존재 여부 미확인).
- NASA 해지 사유(영상·정책)는 소유 계정 메일/Studio에서만 확인 가능.
- 비공개 업로드, 누적 조회수, 수익은 미포함.

## 다음 조치
1. NASA 재인증 작업 중단, 해지 통지 확인 후 이의 신청 여부 결정(총장).
2. 같은 자동 다큐 방식 채널(history/invention/silent_era/retro_reels) 콘텐츠 정책 점검.
3. 인계서의 존재하지 않는 채널 ID 2건 정정.
