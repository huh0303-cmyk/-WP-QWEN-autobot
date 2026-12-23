# 쇼핑쇼츠 자동 생성기 (shopping_shorts)

상품 정보(JSON)만 넣으면 **대본 → 한국어 음성 → 자막 → 9:16 세로 영상 → 썸네일 → 업로드용 설명문**까지 한 번에 만듭니다.
유튜브 쇼츠, 네이버 클립, 인스타 릴스에 그대로 올릴 수 있는 1080×1920 / 30fps / H.264 / AAC 파일이 나옵니다.

## 왜 "확실한가" — 실패해도 멈추지 않고, 틀린 영상은 내보내지 않는 구조

| 단계 | 1순위 | 실패 시 | 안전장치 |
|---|---|---|---|
| 대본 | Gemini 무료(키 3개 × 모델 6개) | Groq → OpenRouter(:free) → Cerebras → **상품 사실만으로 만드는 템플릿** | 사실에 없는 숫자·효능·순위·할인 금지, 최저가/100%/완치 등 금지어, 건강기능식품 효능 단정 차단, 한글 전용, 기존 대본과 0.85 이상 유사 차단 |
| 음성 | Edge TTS 무료(SunHi/InJoon) 3회 재시도 | (허용 시) espeak-ng 오프라인 음성 → `NEEDS_REVIEW` 표시 | 한 영상 안에서 목소리가 바뀌지 않도록 엔진 단위로 전체 재생성 |
| 자막 | 문장별 실제 음성 길이로 계산 | – | 프레임 단위로 음성과 자막 동기 고정(누적 오차 없음) |
| 길이 | 최대 58초 | 본문 문장을 뒤에서부터 줄임(후킹·CTA는 유지) | 최소 3문장 미만이면 실패 처리 |
| 최종 파일 | ffprobe·볼륨 검사 | 실패 시 `FAILED` + 사유 기록 | 해상도·코덱·fps·길이·무음·클리핑 검사 |

- 유료 API는 쓰지 않습니다(런던프로젝트 무료 정책).
- 쇼핑몰 페이지를 긁어오지 않습니다. 상품 정보는 직접 입력하거나 검증된 쿠팡 파트너스 카탈로그(`config/affiliate/global-weekly-10.json`)에서만 가져옵니다.
- 같은 상품은 7일 안에 다시 만들지 않습니다(`--force`로 해제).
- 업로드는 하지 않습니다. 업로드 시 **비공개 먼저 → 검토 후 공개** 원칙을 manifest에 기록해 둡니다.

## 화면 구성
- 상단 좌측: `광고 · 제휴 링크 수수료를 받을 수 있어요` (영상 전체 고정, 공정위 경제적 이해관계 표시)
- 첫 장면: 후킹 문장을 큰 노란 글씨로
- 가운데: 상품 이미지 카드 + 흐린 배경, 장면마다 느린 줌 인/아웃
- 하단: 문장별 자막 (쇼츠 UI에 가리지 않는 위치)
- 마지막 장면: "설명란 링크" 노란 버튼, 건강 상품이면 의무 문구 표시

## 결과물 (`output/shopping_shorts/<날짜>_<상품id>/`)
- `video.mp4` 업로드용 영상
- `thumbnail.jpg` 첫 장면 썸네일
- `subtitles.srt` 자막 파일(플랫폼 자막 업로드용)
- `description.txt` 제목·요약·링크·**쿠팡 파트너스 의무 문구**·가격 변동 안내·(건강)의무 문구·해시태그
- `script.json` 대본과 사용된 엔진·시도 기록
- `manifest.json` 단계별 결과, 품질검사 수치, 파일 SHA-256, 상태(`READY`/`NEEDS_REVIEW`/`FAILED`)

## 사용법

### 1) 설치 (PC 또는 서버)
```bash
pip install -r shopping_shorts/requirements.txt
# ffmpeg 필요. 리눅스: sudo apt install ffmpeg fonts-noto-cjk
# 윈도우: ffmpeg 설치 후 PATH 등록 (맑은 고딕 자동 사용)
python -m shopping_shorts check        # 환경 점검
```

### 2) 상품 파일 작성 (`examples/sample_product.json` 참고)
```json
{
  "products": [{
    "id": "steel-tumbler",
    "name": "데일리 스테인리스 진공 텀블러 500ml",
    "short_name": "진공 텀블러 500ml",
    "category": "living",
    "target": "출퇴근길 커피를 챙기는 분",
    "features": ["이중 진공 구조라 보온과 보냉이 오래 유지돼요", "500ml 용량이라 커피 한 잔이 넉넉하게 들어가요"],
    "affiliate_url": "https://link.coupang.com/a/...",
    "images": ["tumbler1.jpg", "https://...jpg"],
    "show_price": false
  }]
}
```
- `features`에 적은 내용만 대본에 쓰입니다. 숫자·효능은 여기에 있어야만 말할 수 있습니다.
- 건강 상품은 `"category": "health"` — 효능 단정이 자동 차단되고 의무 문구가 붙습니다.
- 가격은 자주 바뀌므로 기본은 표시하지 않습니다(`show_price: true`일 때만).
- 이미지는 본인이 권리를 가진 사진이나 제휴 프로그램이 제공한 공식 이미지를 쓰세요.

### 3) 만들기
```bash
python -m shopping_shorts make --product my_products.json
python -m shopping_shorts make --product my_products.json --voice ko-KR-InJoonNeural   # 남성 음성
python -m shopping_shorts make --product my_products.json --no-llm                     # 템플릿 대본만
python -m shopping_shorts make --product my_products.json --dry-run                    # 대본만 먼저 확인
python -m shopping_shorts catalog --item health-cj-probiotic                           # 검증 카탈로그 상품
```
대본 엔진 키는 환경변수로 넣습니다: `GEMINI_API_KEY`(`_2`, `_3`), `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `CEREBRAS_API_KEY`. 없으면 템플릿 대본으로 진행합니다.

### 4) GitHub Actions
`Shopping Shorts - build` 워크플로를 수동 실행하면(상품 파일 경로 입력) 결과 묶음이 Artifact로 올라옵니다. 업로드는 하지 않습니다.

## 종료 코드
`0` 전부 성공/건너뜀 · `1` 하나 이상 실패(나머지는 계속 생성) · `2` 입력 파일 오류
