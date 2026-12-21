# K드라마 소개 샘플 — 문무 (2026-12-13)

목적: 새 K드라마 소개 채널(쇼핑 채널 묶음)용 3~5분 샘플. 업로드 안 함, 총장님 확인 후 결정.

흐름
1. `.github/workflows/kdrama-munmu-assets.yml` (이 브랜치 push 시): Qwen3-TTS 0.6B(sohee)로 `script.json` 낭독 + whisper 받아쓰기 확인 → 브랜치 `kdrama/munmu-out`.
2. 사진: 위키미디어 공용 자유 이용 이미지(PC에서 `fetch_commons.py`, 1920px 썸네일) → 브랜치 `kdrama/munmu-pc`. 출처는 `sources.txt`.
3. 클라우드에서 `scripts/kdrama/hf/final.sh` → HyperFrames 프로젝트 생성(prep.py 사진 보정, timing.py 타이밍, gen.py 화면, bgm.py 자체 제작 음악) → `hyperframes render --quality high`.

규칙: KBS 방송 화면·OST 사용 금지. 공식 스틸은 KBS 이용 규정 확인 후에만. Edge TTS 금지.
