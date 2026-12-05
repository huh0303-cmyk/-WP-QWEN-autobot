# 아침 보고 자동 발송 (2026-12-06 KST, 런던프로젝트클로드)

- 요청: 총장 — "아침 보고는 카톡이나 이멜로" (2026-12-06 05:24 KST, Blogspot 프로젝트 스레드)
- 방식: Claude 예약 작업(매일 07:52 KST, 매번 새 세션) → `scripts/morning_report.py` 실행 → 카톡 '나에게 보내기'(PlayMCP, 200자 제한) + 본인 Gmail 1통
- 데이터: origin/main에 커밋된 기록만 사용 (클라우드 세션은 사이트 직접 접속이 프록시에서 차단됨, 2026-12-06 확인)
  - `data/daily-publication/{wp,blogger}_*.json` 전날(KST) 영수증 status=PUBLISHED 개수
  - `daily_site_traffic_result.json` WordPress `yesterday_visitors` 합계 (수집일 기준 전날)
  - `data/blogger_total_pageviews.json` Blogspot 공개 위젯 누적 PV(추정치)와 약 하루 전 버전과의 차이
  - `gh api` 최근 24시간 실패 Actions 실행 수
- 테스트: 2026-12-06 05:25 KST 카톡 테스트 1건 성공, Gmail 테스트 1건 발송(id 1a247e2611595813)
- 한계: 숫자는 자동 수집 기록 기준이며 VERIFIED_COMPLETE 아님. 수집 워크플로가 늦게 돌면 보고에 수집 시각을 그대로 표기.
