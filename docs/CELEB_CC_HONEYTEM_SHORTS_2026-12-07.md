# 연예인 꿀템 쇼츠 (CC BY 재사용 영상만) — 2026-12-07

## 규칙 (Chairman 승인)
- 소스는 YouTube `videoLicense=creativeCommon` + videos.list `status.license=creativeCommon` 확인 영상만, 조회수순.
- 방송사·뮤비·직캠·재업로드 표시 영상 제외. 설명란에 원저작자·원본 링크·CC BY 표시.
- 영상에 실제 나온 상품만 태그. "OO 추천" 같은 연예인 보증 문구 금지. 제휴 링크는 수수료 고지 문구 필수.
- TTS: Qwen3-TTS (Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice, speaker sohee, 무료·로컬). YouTube 비공개 먼저.

## 상태
- 검색: run 47741945592 — CC 후보 48, 사용 가능 36. 1위: 포렌코즈 FORENCOS "연예인 내돈내산템으로 소문난 립틴트" (937,066회, 36초, 29hFjSGGkGM).
- 다운로드: GitHub Actions·클라우드 작업공간 모두 YouTube "Sign in to confirm you're not a bot"으로 차단 → 사용자 PC(가정 IP)에서 yt-dlp로 받아야 함.
- 샘플: 대본·Qwen3-TTS 음성·자막·상품 카드·출처 표시 렌더 완료, 영상 구간은 자리표시. 발행 없음.

## 다음
1. PC 연결 후 yt-dlp로 원본 받기 → 자리표시를 실제 클립으로 교체.
2. 쇼핑 채널(YOUTUBE_OAUTH_REFRESH_TOKEN_SHOPPING_SEOUL_JISOO1)에 비공개 업로드 — 채널은 Chairman 확인 후.
3. 인스타·페북은 Meta 토큰 재발급 후, 틱톡은 별도 연동 필요.

## 12:32 KST 업데이트 — 조건: 조회수 50만+, 상품 3만~30만 원, 쿠팡 링크, TTS 1.2배
- 파이프라인: `scripts/celeb_cc_honeytem/honeytem.py` (scout / products / download / build), 스킬 문서 `SKILL.md`.
- 50만+ CC 후보 2개: 포렌코즈 립틴트(93.7만, 가격대 3만 미만 추정이라 보류), 힙으뜸(심으뜸) 러닝템 Tf96pP4ZNAQ(59.6만, 설명란 제품 타임스탬프 35개) → 선택.
- 미리보기 렌더 완료(36.5초, Qwen3-TTS sohee 1.2배). 영상 구간 자리표시, 가격·링크 미확인 표시.
- 막힘: ① 쿠팡 파트너스 오픈 API 키 없음(COUPANG_ACCESS_KEY/SECRET_KEY), coupang.com은 403 ② 원본 다운로드는 사용자 PC 필요.

## 18:40 KST 업데이트 — Chairman 결정
- 조회수 기준 10만+ (50만에서 하향). 업로드 채널: Seoul_Jisoo1 (비공개 먼저).
- 소스: 연예인 본인·소속사·공식 매체 채널만. "연예인템" 모음·재업로드 채널 제외. `honeytem.py scout --official`이 공식 채널(BLACKPINK 등 18개)의 CC BY 영상 수를 기록(official_channels.json).
- 참고: K-pop 소속사 공식 채널은 대부분 표준 YouTube 라이선스(재사용 불가)로 예상 — 실행 결과로 확인 예정. 확인된 공식 CC BY 소스: Marie Claire Korea "MY 10 FAVORITES"(현아 45.4만, UWW3LF--jvE).
- 샘플: 현아 편 14.8초, 서울지수 gold_frame 스타일, edge-tts 1.2배, 영상 칸은 원본 썸네일(다운로드 차단 중). 쿠팡 링크는 파트너스 포털에서 생성 필요(Chrome 미연결). 발행 없음.
