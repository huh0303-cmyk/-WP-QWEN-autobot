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

## 개편 (2026-12-06 05:33 KST 총장 요청: "밤새 돈 얼마 벌었나", 내림차순, 챙길 것 대시보드)
- 맨 위: 애드센스 예상 수익. `scripts/adsense_revenue_snapshot.py`에 TODAY/YESTERDAY/LAST_7_DAYS/MONTH_TO_DATE(사이트별) 추가 → main 병합 후 다음 수집부터 표시. 그 전에는 올해 누적의 하루 차이로 표시.
- 유튜브 수익: 수집 경로 없음(YouTube Analytics 수익 권한 미연결). 구독 1,000명 이상 채널은 서울국제대학-TOPIK센터(5,830명) 1곳.
- 사이트·블로그·채널별 숫자는 모두 많은 순 정렬. "총장이 챙길 것" 목록: 접속 불가 사이트, 만료 도메인, 미발행, 자동화 실패, 오래된 수집값.
- 2026-12-06 확인: theseouljournal.com, ki-korea.com, sis-korea.com, ksa-korea.org 만료일 경과(domain_billing_snapshot) + DNS 조회 실패. jobkorea365.com SSL 오류.
- 아침 실행 시 수집 워크플로(daily-google-metrics-snapshot, daily-site-traffic, blogger-total-pageviews-sync)를 먼저 수동 실행해 최신값 확보(정기 cron은 5시간 이상 늦게 도는 날이 있음).

## 비서실장 선제 제안·조치 (2026-12-06 06:00 KST 총장 지시: "시키기 전에 돈 버는 제안, 선제적·공격적 action, 카톡·이메일로")
- `scripts/morning_report.py`에 "오늘의 돈 버는 제안"(최대 3개, 영향 큰 순)과 "이미 한 일" 섹션 추가. 제안 규칙: 반복 실패로 막힌 발행(로그 원인 1줄 첨부) → 방문 많고 애드센스 0인 사이트 → 유튜브 급성장 채널 증산 → 1천 구독 채널 수익 연결 → 방문 급감 → 만료 도메인.
- `scripts/morning_actions.py`: 승인 없이 하는 안전 조치. 최근 24h 실패한 WP 단일 발행(daily-network-publish.yml) 실패 job 1회 재실행, 첫 시도만, 최대 5건, 그 사이트 영수증이 이미 PUBLISHED면 건너뜀. 제목·SEO 수정, 외부 게시, 계정 작업, 비용 발생 작업은 제안만.
- 발견·수정: blogger-single-publish.yml이 `pip install requests`만 해서 2026-12-05 `ModuleNotFoundError: bs4`로 37회 실패(Blogspot 21곳 미발행). blogger-single-publish / publish-blogger-33-now / blogger-33-daily-github에 beautifulsoup4·pillow 추가. 깨끗한 venv에서 bs4 없이 import 실패, 설치 시 import 성공 확인. main 병합 후 효과.
