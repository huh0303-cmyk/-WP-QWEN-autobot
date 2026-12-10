# 유튜브 채널 OAuth 토큰 현황 — 2026-12-10 (KST)

읽기 전용 점검. 토큰·비밀번호·계정 값은 적지 않음. 시크릿 값은 읽지 않았고, GitHub Actions 시크릿 목록 API는 이 연결에서 403으로 막혀 있어 시크릿 존재 여부를 직접 조회하지 못함.

## 근거
1. `docs/youtube_workflow_status.json` — 2026-12-10 12:43~12:44 KST, Actions run 48466490163.
   `automation_hub/youtube_private_check.py::authenticate()`가 채널별 시크릿으로 refresh token을 교환하고,
   업로드 scope 확인, `channels?mine=true` 결과가 해당 channel_id와 정확히 일치해야 `identity_verified/verified`를 기록함.
   즉 `verified` = 그 채널의 발행용 토큰이 오늘 실제로 작동함.
2. `docs/social_inventory.json` (통제실 표, 24개) / `config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json`.
3. 공개 유튜브 페이지(로그인 없이)에서 핸들 → channel_id 확인, 2026-12-10.
4. 저장소 전체 검색: 아래 신규 5개 채널의 channel_id·시크릿 이름·워크플로·영수증이 하나도 없음.

## 채널 수
- 통제실 표 24개 − 삭제 1개(NASA) + 통제실에 없는 신규 5개(Global Pick, K-life, K-health, K-trip, K-Beauty) = **활성 28개**.
- 총장님 목록 29줄 − 삭제 NASA 1줄 = 28개. 두 목록이 채널 ID 기준으로 일치.

## 이름·핸들만 다른 같은 채널 (channel_id로 확인)
| 총장님 목록 | 통제실/저장소 기록 | channel_id | 판단 |
|---|---|---|---|
| CAFE_KPOP1 @CAFE_KPOP1 | CAFE_KPOP @kpop_studio7 | UCKZsfAWyCmY0jckf4IWZrqw | 같은 채널, 핸들 변경됨 |
| Seoul Jisoo @seoul_jisoo | Seoul_Jisoo1 @rosiespicks | UCAizx0tPkRSol8sIhanN_QQ | 같은 채널, 핸들 변경됨 |
| 서울저널 @seouljournal1 | SEOUL JOURNAL (핸들 미기록) | UChRUdHZlXSjftAqBtdDNEWA | 같은 채널 |
| CAFE_CLASSIC1 @cafe_classic1 | 등록 핸들 cafe_mozart | UC7jOhyMa-FIrzZuea97z1Pw | 같은 채널 (@cafe_mozart는 이제 404) |
| INVENTION_TV2 @INVENTION_TV2 | 등록 핸들 INVENTION_STORY1 | UCgNj-yS93A_fOHXXvG49fww | 같은 채널, 현재 핸들 맞음 |
| CINEMA_TV3 @OLD_HOLLYWOOD1 | 같음 | UCLvy6kSpC8-7o3hnSrfQ47g | 현재 상태 그대로 (총장님이 핸들 변경 예정) |
| NASA_SPACE_TV2 (삭제됨) | NASA_XFILES | UCtNLZO07Oh3UnXPI2CjOgNg | **삭제됨**. 채널 페이지: 커뮤니티 가이드 위반으로 삭제. 두 핸들 모두 404. 토큰 점검 invalid_grant. 목록에서 제외 |

## 28개 채널 토큰 상태
| # | 채널 | 핸들 | 토큰 | 근거 |
|---|---|---|---|---|
| 1 | Japanese_SOS | @japanese_sos | 있음·작동 | run 48466490163 verified |
| 2 | French_SOS | @french_sos | 있음·작동 | 〃 |
| 3 | German_SOS | @german_sos | 있음·작동 | 〃 |
| 4 | Health_Clinic_Japan | @Health_Clinic_Japan | 있음·작동 | 〃 |
| 5 | HISTORY._TV2 | @HISTORY_TV2 | 있음·작동 | 〃 |
| 6 | 서울국제대학-TOPIK센터 | @seoul_topik1 | 있음·작동 | 〃 |
| 7 | English_SOS1 | @english_sos1 | 있음·작동 | 〃 |
| 8 | CAFE_KPOP1 | @CAFE_KPOP1 | 있음·작동 | 〃 |
| 9 | CAFE_ROMANTIC | @cafe_romantic | 있음·작동 | 〃 |
| 10 | 서울저널 | @seouljournal1 | 있음·작동 | 〃 |
| 11 | CAFE_STARBUCKSVIBES | @Starbucksvibes | 있음·작동 | 〃 (오늘 공개 발행 YbjrM-f83nI 기록도 있음) |
| 12 | Italian_SOS | @Italian_SOS | 있음·작동 | 〃 |
| 13 | Portuguese_SOS | @Portuguese_SOS | 있음·작동 | 〃 |
| 14 | Vietnamese_SOS | @Vietnamese_SOS | 있음·작동 | 〃 |
| 15 | CAFE_CLASSIC1 | @cafe_classic1 | 있음·작동 | 〃 |
| 16 | CAFE HEALING | @cafe_healing1 | 있음·작동 | 〃 |
| 17 | Spanish_SOS | @Spanish_SOS | 있음·작동 | 〃 |
| 18 | RETRO_USA1 | @RETRO_USA1 | 있음·작동 | 〃 |
| 19 | Health Clinic USA | @health_clinic_USA | 있음·작동 | 〃 |
| 20 | INVENTION_TV2 | @INVENTION_TV2 | 있음·작동 | 〃 |
| 21 | Chinese_SOS | @Chinese_SOS | 있음·작동 | 〃 |
| 22 | CINEMA_TV3 | @OLD_HOLLYWOOD1 | 있음·작동 | 〃 |
| 23 | Seoul Jisoo | @seoul_jisoo | **재발급 필요** | 시크릿은 워크플로에 있으나 오늘 점검 `invalid_client` (12-01부터 계속). 클라이언트 ID/시크릿 쌍이 거부됨 → 클라이언트와 토큰을 함께 다시 발급해야 함 |
| 24 | Global Pick | @globalpick365 | **없음** | UCDzwab28u621kYJ2AfBKOQQ. 저장소에 채널·시크릿·워크플로 기록 없음 |
| 25 | K-life | @korealife365 | **없음** | UCH1NozWpSV5fHiEK3hAhhgA. 〃 |
| 26 | K-health | @khealth365 | **없음** | UCDEOzxqqeGxJTHKm9KTK4HQ. 〃 (KHEALTH365 시크릿은 워드프레스용) |
| 27 | K-trip | @Ktrip365 | **없음** | UCiZ3ICOVk7W7p5vWeX9OJ7A. 〃 (KTRIP 시크릿은 워드프레스용) |
| 28 | K-Beauty | @Kbeauty365 | **없음** | UCqxL3ZXZzOpVYaGQj8CUqMQ. 〃 |

## 발급이 필요한 6개
Seoul Jisoo(@seoul_jisoo, 재발급), Global Pick(@globalpick365), K-life(@korealife365), K-health(@khealth365), K-trip(@Ktrip365), K-Beauty(@Kbeauty365).

## 확인 안 된 것
- 신규 5개 채널은 GitHub 시크릿 목록을 볼 수 없어(403) "시크릿이 정말 없다"를 직접 확인하지 못함. 다만 어떤 워크플로도 이 채널용 시크릿을 읽지 않고 channel_id도 저장소에 없으므로, 시크릿이 있더라도 지금은 발행에 쓰이지 않음.
- 신규 5개 채널이 어느 Google 계정/브랜드 계정 소속인지 저장소에 기록 없음.
- 토큰 작동(verified)은 오늘 12:43 KST 기준. 이후 만료·취소 여부는 다음 점검 run에서 확인.

## 다음 단계
총장님이 6개 채널 토큰을 발급하면, 신규 5개는 채널 등록(config)과 시크릿 이름 연결, 점검 대상 추가가 필요함. 발급·시크릿 저장은 이 점검 범위 밖.
