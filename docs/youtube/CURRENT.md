# 유튜브 채널 운영 설명서 — 현재 버전 (하나만 유지)

**최종 확정: 29개 채널 (총장님 2026-12-13 17:09 KST 통화)** · 시트 읽은 시각 2026-12-13T08:12Z · 채널 29개

이 문서가 유튜브 작업의 **유일한 현재 기준**입니다. 옛 문서·옛 워크플로와 다르면 이 문서를 따릅니다.
채널별 상세는 `channels/` 폴더. 수정은 시트 → 스냅샷 JSON → 생성 스크립트 순서로만 합니다.

## 모든 채널 공통 규칙 (예외 없음)

1. **Edge TTS 절대 금지.** 목소리는 Qwen3-TTS(PC 피노키오) 우선, 안 되면 ElevenLabs. 유료 크레딧을 쓰기 전에는 총장님께 먼저 확인.
2. **업로드는 전부 비공개(private).** 공개 전환은 총장님이 직접 한다. 자동 공개 금지.
3. **실존 연예인·인물의 AI 닮은꼴 금지.** (서울저널의 실제 국회방송 원본은 예외: 원본 그대로 사용, 출처는 설명란)
4. **건강 효능은 식약처(MFDS) 인정 기능성 문구만.** 해외 채널은 각국 공식 기관 근거만(미국 NIH ODS, 일본 후생노동성·eJIM). 과장·치료 표현 금지, 끝에 의사 상담 안내.
5. **쿠팡 링크 = 서울샵** https://influencers.coupang.com/s/seoulshop + 쿠팡 파트너스 대가성 문구. '서울몰'(…/s/seoulmall)은 절대 쓰지 않는다.
6. **저작권:** 퍼블릭 도메인·CC·공식 보도용·제휴사 공식 자료만. 재사용 콘텐츠 정책 대비로 우리 나레이션·자막·편집을 반드시 더한다.
7. **샘플은 MP4로 먼저** 보여 드리고 승인 후 자동화한다.
8. **날짜·시각은 랜덤**(정각 피하기). 시트의 빈도를 따른다.

## 채널 목록 (묶음별)

### 언론 (1개)

| # | 채널 | 핸들 | 형식 | 빈도 | 음성 |
|---|---|---|---|---|---|
| 22 | [서울저널](channels/seouljournal1.md) | @seouljournal1 | 쇼츠 (2분 미만) | 하루 3편 이상, 매일 (쉬면 조회수 바로 감소) | 원본 정치인 음성 그대로 (TTS 없음) + 자막 |

### 언어 (10개)

| # | 채널 | 핸들 | 형식 | 빈도 | 음성 |
|---|---|---|---|---|---|
| 1 | [서울국제대학-TOPIK센터](channels/seoul_topik1.md) | @seoul_topik1 | 롱폼 강의 + 쇼츠(단어·퀴즈) | 매일 (기존 롱폼 비공개 일일 발행 중) | Qwen3-TTS + 총장님/한국인 강사 강의 |
| 2 | [English_SOS1](channels/english_sos1.md) | @english_sos1 | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |
| 3 | [Japanese_SOS](channels/japanese_sos.md) | @japanese_sos | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |
| 4 | [Chinese_SOS](channels/chinese_sos.md) | @Chinese_SOS | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |
| 5 | [French_SOS](channels/french_sos.md) | @french_sos | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |
| 6 | [German_SOS](channels/german_sos.md) | @german_sos | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |
| 7 | [Italian_SOS](channels/italian_sos.md) | @Italian_SOS | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |
| 8 | [Portuguese_SOS](channels/portuguese_sos.md) | @Portuguese_SOS | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |
| 9 | [Spanish_SOS](channels/spanish_sos.md) | @Spanish_SOS | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |
| 10 | [Vietnamese_SOS](channels/vietnamese_sos.md) | @Vietnamese_SOS | 쇼츠·카드 (100강 시리즈) | 매일 1강 | Qwen3-TTS(원어민 발음) |

### 건강 (2개)

| # | 채널 | 핸들 | 형식 | 빈도 | 음성 |
|---|---|---|---|---|---|
| 11 | [Health Clinic USA](channels/health_clinic_usa.md) | @health_clinic_USA | 롱폼 8~12분 (제안: 시니어는 길게 봄) + 같은 주제 쇼츠 1개 | 2~3일에 한 번 랜덤 (제안) | 영어 Qwen3-TTS (Edge 금지). 시니어를 설득하는 전문가·기자 같은 믿음직한 목소리. 확정(12-13): 남자 2명 |
| 12 | [Health_Clinic_Japan](channels/health_clinic_japan.md) | @Health_Clinic_Japan | 롱폼 8~12분 (제안) + 같은 주제 쇼츠 1개 | 2~3일에 한 번 랜덤 (제안) | 일본어 Qwen3-TTS (Edge 금지). NHK 아나운서처럼 정중하고 설득력 있는 목소리. 확정(12-13): 남자 2명  |

### 카페 음악 (5개)

| # | 채널 | 핸들 | 형식 | 빈도 | 음성 |
|---|---|---|---|---|---|
| 13 | [CAFE_KPOP1](channels/cafe_kpop1.md) | @CAFE_KPOP1 | 롱폼 70분~2시간(최대 3시간) | 평균 2~3일에 한 번, 랜덤 | 여성 보컬(AI 작곡) |
| 14 | [CAFE_ROMANTIC](channels/cafe_romantic.md) | @cafe_romantic | 롱폼 70분~2시간(최대 3시간) | 평균 2~3일에 한 번, 랜덤 | 여성 보컬(AI 작곡) |
| 15 | [CAFE_STARBUCKSVIBES](channels/starbucksvibes.md) | @Starbucksvibes | 롱폼 플레이리스트 | 평균 이틀에 한 번, 날짜·시각은 랜덤 (1~3일 간격) | 없음 (인스트루멘털) |
| 16 | [CAFE_CLASSIC1](channels/cafe_classic1.md) | @cafe_classic1 | 롱폼 50분~3시간 | 평균 2~3일에 한 번, 랜덤 | 없음 (연주곡) |
| 17 | [CAFE HEALING](channels/cafe_healing1.md) | @cafe_healing1 | 롱폼 50분~2시간 | 평균 이틀에 한 번, 날짜·시각은 랜덤 (1~3일 간격) | 자연음 (나레이션 없음) |

### 지식 (4개)

| # | 채널 | 핸들 | 형식 | 빈도 | 음성 |
|---|---|---|---|---|---|
| 18 | [HISTORY._TV2](channels/history_tv2.md) | @HISTORY_TV2 | 짧은 영상 3분 미만(2분50초 내외) | 평균 2~3일에 한 번, 랜덤 | 영어 나레이션, Qwen3-TTS 굵고 중저음 다큐 남성 (지식 채널 4개 전부 영어 기본, 자막 다국어) |
| 19 | [RETRO_USA1](channels/retro_usa1.md) | @RETRO_USA1 | — | — | 영어 나레이션(Qwen3-TTS), 자막에 한국어 등 추가 가능 |
| 20 | [INVENTION_TV2](channels/invention_tv2.md) | @INVENTION_TV2 | 짧게 (3분 안팎 제안) | 평균 2~3일에 한 번, 랜덤 | 영어 나레이션(Qwen3-TTS, 멋있게), 자막 다국어 |
| 21 | [CINEMA_TV3](channels/old_hollywood1.md) | @OLD_HOLLYWOOD1 | 짧게 (3분 안팎 제안) | 평균 2~3일에 한 번, 랜덤 | 영어 나레이션: 무료 고품질 우선(Qwen3-TTS/피노키오, 일레븐랩스, 타입캐스트 무료). Edge TTS 금지. |

### 쇼핑 (7개)

| # | 채널 | 핸들 | 형식 | 빈도 | 음성 |
|---|---|---|---|---|---|
| 23 | [Seoul Jisoo](channels/seoul_jisoo.md) | @seoul_jisoo | 쇼츠 (숏폼) | — | 한국어 Qwen3-TTS (Edge 금지) |
| 24 | [K-trip](channels/ktrip365.md) | @Ktrip365 | 호텔 쇼츠 30~45초 (+ 진행 중인 도시 롱폼 유지 여부 확인 중) | — | 한국어 Qwen3-TTS (Edge 금지), 여러 목소리 랜덤 |
| 25 | [K-health](channels/khealth365.md) | @khealth365 | 쇼츠 (숏폼) | — | 한국어 Qwen3-TTS (Edge 금지), 여러 목소리 랜덤 |
| 26 | [K-Beauty](channels/kbeauty365.md) | @Kbeauty365 | 쇼츠 (숏폼) | — | 한국어 Qwen3-TTS (Edge 금지), 여러 목소리 랜덤 |
| 27 | [K-life](channels/korealife365.md) | @korealife365 | 쇼츠 | — | — |
| 28 | [Global Pick](channels/globalpick365.md) | @globalpick365 | 쇼츠 | — | 음성 없음 — 자막만 |
| 29 | [K드라마 365 (새 채널, 총장님이 개설)](channels/kdrama365.md) | @KDrama365 | 롱폼 3~5분 | — | Qwen3-TTS (Edge 금지). 제안: 영어 기본 + 한국어, 베트남어·태국어 자막 |

## 지금 돌고 있는 자동화와의 관계

옛 워크플로 목록과 정리 후보는 [OLD_WORKFLOW_CANDIDATES.md](OLD_WORKFLOW_CANDIDATES.md). 총장님 확인 전에는 아무것도 지우거나 끄지 않습니다.
