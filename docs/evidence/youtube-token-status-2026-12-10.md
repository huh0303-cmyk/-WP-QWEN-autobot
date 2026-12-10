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

## 갱신 — 2026-12-10 19:31~19:37 KST: 6개 채널 토큰 발급 완료
- `youtube-channels` 환경이 GitHub 시크릿 100개 한도에 도달 → 총장님 승인으로 새 환경 `youtube-channels-2` 생성. 기존 시크릿은 삭제·변경 없음.
- 총장님 PC에서 `scripts/interactive_oauth_refresh.py`로 채널별 동의 → `channels?mine=true` 결과가 정확한 channel_id와 일치한 경우에만 저장.
- 저장(youtube-channels-2, 채널마다 CLIENT_ID/CLIENT_SECRET/REFRESH_TOKEN):
  Global Pick 19:31(GLOBALPICK365), K-life 19:33(KLIFE365), K-health 19:34(KHEALTH365), K-trip 19:35(KTRIP365), K-Beauty 19:36(KBEAUTY365), Seoul Jisoo 19:37(SHOPPING_SEOUL_JISOO1). 총 18개.
- 첫 시도에서 Seoul Jisoo 대신 서울저널이 선택됨 → channel_id 불일치로 저장 안 됨(안전장치 정상 작동).
- youtube-channels의 Seoul Jisoo 옛 시크릿 2개(CLIENT_SECRET 없음)는 그대로 남아 있음.

## 남은 일 (미검증)
- 발행·점검 워크플로가 youtube-channels-2를 읽도록 연결. Seoul Jisoo는 새 환경 값을 쓰도록 변경.
- 신규 5개 채널을 점검·발행 대상에 등록(채널별 콘텐츠 방향 결정 필요).
- 연결 후 점검 run에서 6개 채널 identity_verified 확인 전까지는 "토큰 저장됨"일 뿐 업로드 검증 아님.

## 신규 채널 운영 방식 — 이미 정해진 것 (2026-12-10 확인, 출처: 총장님 PC `바탕화면\클로드\korea-reaction`, 구글 드라이브 동기화본)
- `channels.json`, `daily.py`, `shorts.py`, `youtube_upload.py`, `사용법.md`, `유튜브_업로드_설정.md` (2026-12-10 오전 작성).
- Global Pick: "외국인 한국 반응" 롱폼. CC BY 원본(조회수 10만+), 한국어 자막 교체 + 원문 자막, 출처 표기, 썸네일, 비공개 업로드. 하루 1편(Claude 예약 작업이 pick→apply→finish 순서로 실행).
- K-health / K-trip / K-Beauty (+ Seoul Jisoo): 9:16 쇼츠. CC BY 원본(조회수 1만+) 장면 + Edge TTS(선희, 1.2배) 나레이션 + 자막, 원본 소리 미사용, 쿠팡 파트너스 고지, 비공개 업로드.
  - K-health: 연예인·전문가 건강 루틴과 건강기능식품
  - K-trip: 국내외 호텔·리조트, 쿠팡트래블 예약 추천
  - K-Beauty: 연예인·아이돌 화장품·스킨케어 루틴, 비슷한 제품 추천
  - Seoul Jisoo: 연예인·아이돌 패션과 비슷한 아이템 쇼핑
- 업로드는 PC 로컬 도구가 별도 구글 클라우드 클라이언트와 로컬 토큰 파일로 수행(GitHub Actions 아님).
- 못 찾은 것: K-life 운영 방식, 쇼츠 채널의 발행 빈도·시각, 로컬 예약 작업의 실행 시각(클라우드 예약 목록에 없음 — 데스크톱 앱 로컬 예약으로 추정).
- 충돌: 저장소 `config/seoul_jisoo_daily_politics_sports_affiliate_policy.json`은 Seoul Jisoo를 "정치·시사 + 스포츠 쇼츠 + 건강/K-뷰티 쿠팡 링크"로 정의 → PC 도구의 "연예인 패션 쇼핑"과 다름.
- 보안: PC 도구의 토큰·클라이언트 파일이 구글 드라이브 동기화 폴더에 평문으로 올라가 있음(값은 기록하지 않음).

## Daily auto-upload for the 6 env-2 channels (2026-12-10, ~20:10 KST)

Chairman direction (19:45 KST): Korean viewers first, Coupang Partners links first on every channel.

| Channel | Content | KST upload | Coupang links used (repo-verified only) |
|---|---|---|---|
| Global Pick | 외국인이 놀란 한국 (foreigners' reactions, news cards) | 08:47 | SEOULMALL only |
| K-life | 요즘 한국에서 잘 팔리는 핫템 | 11:23 | beauty + health weekly set, Coupang Home |
| K-health | 건강기능식품 이야기 (+ MFDS/KDCA links, not-a-medicine notice) | 13:41 | health weekly set (5) |
| K-trip | 호텔·여행 | 16:17 | ktrip365 travel items, Coupang Home |
| K-Beauty | K뷰티 핫템 | 19:53 | beauty weekly set (5) |
| Seoul Jisoo | 스타가 쓴 그 아이템 (celebrity shopping) | 21:29 | beauty weekly set, Coupang Home |

- Workflow `.github/workflows/k365-daily-card-shorts.yml`, environment `youtube-channels-2`, script `scripts/k365_card_shorts.py`, map `config/k365_daily_card_shorts.json`.
- Each run: channels?mine=true must equal the locked channel_id → Google News RSS (3 recent items, distinct outlets) → 6 original Pillow cards → edge-tts SunHi +20% → ffmpeg 9:16 → upload **private** → re-read video: same channel_id + privacyStatus=private. Once per KST day (tag `[K365-KEY-YYYYMMDD]` in description).
- Old `seoul-jisoo-daily-shorts.yml` schedule retired (every run failed: old youtube-channels credentials invalid_client); manual run kept.
- Gaps: no fashion or hotel Coupang links in the repo yet (Coupang Home link used instead). Global Pick reaction-video remake (CC BY source clips) stays on the PC pipeline; GitHub runners make card versions.
- Not yet verified: a real private upload per channel (needs this workflow on main for schedule/dispatch).
- 2026-12-10 20:00 KST: Chairman supplied store link SEOULMALL = https://influencers.coupang.com/s/seoulshop. It now replaces the Coupang Home link and appears on every channel's description and recommendation card (config `shared_store_link`).
