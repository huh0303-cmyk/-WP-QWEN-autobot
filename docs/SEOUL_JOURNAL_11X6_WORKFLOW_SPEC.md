# 서울저널 11×6 자동발행 샘플 워크플로우

## 고정 매트릭스

세로 11개: Seoul TOPIK, English Express, Japanese Express, Chinese Express, K-Health 365, K-Beauty 365, K-Life 365, K-Trip 365, K-Drama 365, Global Pick 365, Seoul Journal.

가로 6개: TikTok, Facebook, Instagram, Threads, X, YouTube.

총 66칸. 설정 파일은 `config/seoul_journal_11x6_matrix.json`이며 셀 순서와 현재 확인 상태를 고정한다.

## 하루 1개 원본 → 6개 플랫폼

1. `content_id`로 원본 기사/대본/영상/권리 증거를 묶는다.
2. 공통 9:16 원본과 플랫폼별 제목·설명·해시태그를 만든다.
3. 66칸 매트릭스를 순회한다.
4. `identity`가 미확인 또는 `publishing=blocked`면 해당 셀은 게시하지 않고 사유를 receipt에 기록한다.
5. 게시 권한이 확인된 셀만 플랫폼 어댑터를 호출한다.
6. 각 셀은 `queued → uploaded → verified` 또는 `blocked/failed` 상태를 가진다.
7. 6개 플랫폼 공개 URL/게시 ID가 모두 검증되기 전에는 전체 콘텐츠를 완료로 표시하지 않는다.

## 안전 게이트

- TikTok 삭제 사유 확인 전 동일 소재 재게시 금지
- 저작권 증거 없는 뉴스/방송/음악/드라마 클립 금지
- AI 합성 실존 인물·음성은 표시, 공공 이슈 오해 유발 합성 금지
- 정치·사회 주장은 원문 2개 이상 대조
- 공개 발행은 `publishing=publish_connected`인 셀만 허용
- 첫 테스트는 모든 플랫폼 비공개/초안으로만 실행

## 현재 상태

- 66칸 모두 등록됨
- 개설·공개 증거가 있는 셀과 미개설/미확인 셀을 분리함
- 게시권한은 아직 별도 검증 대상이며 자동 공개를 켜지 않음
- Threads 누락 후보는 English Express, Chinese Express 전용 계정, K-Trip 365

## 완료 조건

`matrix_valid=true`, `rights_checked=true`, `policy_checked=true`, `published_count=6`, `verified_count=6`일 때만 완료.
