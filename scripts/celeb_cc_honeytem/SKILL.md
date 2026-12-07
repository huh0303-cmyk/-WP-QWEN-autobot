---
name: celeb-honeytem-shorts
description: 연예인 꿀템 쇼츠 제작 — CC BY 재사용 허용 YouTube 영상(조회수 50만+)에서 3만~30만 원 상품을 골라 쿠팡 파트너스 링크·가격, Qwen3-TTS 1.2배 내레이션, 자막·상품카드를 입혀 쇼츠로 만들 때 사용
---

# 연예인 꿀템 쇼츠

스크립트: `scripts/honeytem.py` (토큰 절약: 모든 단계를 스크립트로 실행하고, 대화에서는 결과 JSON만 확인한다)

## 지켜야 할 규칙 (어기면 제작 중단)
1. 소스는 `videoLicense=creativeCommon` 검색 + `videos.list status.license=creativeCommon` 둘 다 확인된 영상만. 방송사·뮤비·직캠·재업로드 표시가 있으면 제외(스크립트 BLOCK 정규식).
2. 상품은 **원본 영상에 실제로 나온 것만**(설명란 타임스탬프 `0:42 브랜드_제품명`). "OO 추천", "OO가 쓰는" 같은 연예인 보증 문구 금지 — "OO이 영상에서 공개한" 수준만.
3. 가격·링크는 쿠팡 파트너스 API 결과만 쓴다. 지어내지 않는다. 가격범위(기본 30,000~300,000원) 밖이거나 이름 일치율 0.5 미만이면 제외.
4. 설명란에 쿠팡 파트너스 고지 문구, 원저작자·원본 링크·CC BY 표시, AI 음성 표시. 화면 하단에도 고지.
5. TTS는 무료만: Qwen3-TTS `Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice`, speaker `sohee`, 한 줄씩 생성(메모리), `atempo=1.2`.
6. YouTube는 비공개 업로드 먼저, 사람 검수 후 공개.

## 순서
```bash
pip install requests yt-dlp qwen-tts soundfile pillow   # ffmpeg, fonts-noto-cjk 필요
export YOUTUBE_API_KEY=... COUPANG_ACCESS_KEY=... COUPANG_SECRET_KEY=...
python honeytem.py scout --min-views 500000 --out candidates.json
# candidates.json 에서 excluded=="" 이고 설명란에 타임스탬프 제품 목록이 있는 영상 하나를 source.json 으로 저장
python honeytem.py products --source source.json --min 30000 --max 300000 --top 4 --out products.json
python honeytem.py download --source source.json --work .      # 사용자 PC(가정용 IP)에서만 됨
python honeytem.py build --work . --person "심으뜸" --speed 1.2 --out final.mp4
```
산출물: `final.mp4`(1080x1920), `description.txt`(링크·고지·출처 포함).

## 막힐 때
- `Sign in to confirm you're not a bot`: GitHub Actions·클라우드 IP는 YouTube가 차단. download 단계만 사용자 PC에서 실행(원격 연결 device_bash) 후 source.mp4를 작업 폴더로 가져온다. 쿠키로 우회하지 않는다.
- 쿠팡 403: 사이트 크롤링 금지. 파트너스 오픈 API 키(COUPANG_ACCESS_KEY/SECRET_KEY)만 사용.
- source.mp4 없으면 영상 구간이 회색 자리표시로 렌더된다(검수용 미리보기).
- 프로세스 Killed: TTS 배치 생성 메모리 초과 — 줄 단위 생성 유지.
