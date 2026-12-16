# 런던 AI 쇼츠 공장 — 작업 지침 (Claude용)

이 폴더는 서울샵(쿠팡 인플루언서 스토어) 쇼핑 쇼츠를 만드는 공장이다. 사용자는 코딩을 모른다. 명령은 직접 실행하고 결과는 한국어로 짧게 보고한다.

## 절대 규칙
- 업로드·게시 금지. 결과는 `업로드대기/` 까지. 어디에 올릴지는 사용자가 MP4를 보고 결정한다.
- 음성: PC의 무료 Windows 한국어 음성을 기본으로 사용. Qwen3-TTS는 직접 선택한 경우만 사용. Edge TTS는 사용 금지. ElevenLabs는 크레딧이 들므로 사용자 확인 후 settings.json `tts.allow_paid=true` 일 때만.
- 화면: Pexels·Pixabay 무료 소재, 사용자 촬영본, 사용 허락받은 소재만. 남의 영상 이어 붙이기 금지. 연예인 영상은 라이선스가 CC BY(재사용 허용)로 표시된 것만, 출처 표기.
- 링크: 기본은 서울샵 https://influencers.coupang.com/s/seoulshop. 상품별 링크는 영상에 이름이 나온 상품에만. 쿠팡 파트너스 고지 문구는 항상.
- 사실만: 상품명에 적힌 정보와 확인되는 규칙만. 효능 단정·100%·1위·최저가·가짜 후기·"연예인이 썼다" 같은 확인 안 된 말 금지.
- 품질 낮은 영상은 안 만드는 것보다 못하다. 검사 불합격이면 업로드대기로 보내지 않는다.

## 명령
- `python make.py check` 점검 · `python make.py store` 서울샵 목록 갱신
- `python make.py script jobs/<대본>.json` 대본으로 1편 · `python make.py auto --category travel` AI 대본 1편
- `python make.py daily` 하루 계획(settings.json daily)
- 메뉴: `런던AI쇼츠공장.bat`

## 구조
factory/ : stock(영상 찾기) · tts + qwen_worker(음성, 듣기 검사) · render(1080x1920) · qc(품질 검사) · links(서울샵·업로드 문구) · writer(무료 AI 대본) · pipeline(전체 순서) · store(서울샵 목록)
작업/<id>/ : 1편 작업 폴더 · 업로드대기/<id>/ : 합격본 · data/ : 서울샵 목록·사용 기록 · logs/ : 날짜별 기록
