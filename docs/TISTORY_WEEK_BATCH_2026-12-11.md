# 티스토리 주간 배치 (2026-12-11, 런던프로젝트클로드)

## 요청
5개 블로그 × 하루 3편 × 7일(12/12~18) = 105편을 임시저장. 공개 발행은 Chairman이 직접.

## 만든 것 (PR #391, main 미병합)
- 주제표 `data/tistory-week/plan/2026-12-12.txt` (105개, 확인한 수치만 FACT로)
- 생성기 `scripts/tistory_week_batch.py` + `.github/workflows/tistory-week-batch.yml` (무료 엔진, Pexels/Pixabay 1:1)
- 예약 입력 `tools/tistory_reserve.js` (발행 버튼은 누르지 않음)

## 확인된 것
- 티스토리 임시저장은 제목·본문·카테고리·태그·사진을 보존, 예약 시각은 보존하지 않음.
- 샘플 1편(huh0303, 에너지바우처) 사진 포함 임시저장. 예약 도구 실화면 시험 후 취소(미발행).

## 막힌 것 / 남은 것
- main 병합·워크플로 실행이 자동 모드 안전검사에서 거부됨 → Chairman 승인 필요.
- 나머지 104편 생성·검수·임시저장 미완료. 워크플로는 아직 한 번도 실행되지 않음.

## 점검에서 본 것 (읽기만)
- 5개 모두 예약 글 0, /ads.txt 404, 필수 페이지는 k-trip365만 있음.
- tistory-one-daily-dispatcher.yml 수동 비활성.
