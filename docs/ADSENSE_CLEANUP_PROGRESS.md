# 애드센스 승인 정리 — 진행 기록 (2026-12-11)

목표: 미승인 22개 사이트를 승인 가능한 상태로 만든다. 순서는 2026-12-10 방문자 순.

## 상태
- 코드: PR #389 (열림, 병합 안 됨). 이 작업으로 바뀐 워드프레스 글은 22개 사이트 중 0건.
- 병합 + 미리보기 실행은 자동 안전검사에서 거부됨 → 회장님 승인 필요. 우회 금지.
- 승인 전에는 읽기 전용 분석과 수정안 작성만 한다.

## 22개 사이트 읽기 전용 점검 (공개 REST API)
- 글 2,568개 중 상품 박스 2,480개, 쿠팡 링크 61,955개
- 제거 규칙 시뮬레이션: 남는 파트너 링크 0, 사라지는 링크는 쿠팡/트립/올리브영 파트너 도메인뿐
- 1,500자 미만 159개(대부분 koreanews365), 제목이 거의 같은 글 174쌍, 대표 이미지 없는 글 860개
- koreanews365 140개 글은 박스를 빼면 800자 미만 → 스크립트가 건너뜀(별도 처리 필요)

## 사이트별 수정안 (docs/adsense/<도메인>.md 에 작성)
korea365.org → jobkoreaglobal.com → kworld365 → ktech365 → jobkorea365 → koreainsurance365 →
koreainvest365 → studyinkorea365 → koreataxnlaw → koreawedding365 → koreamedicaltour →
oliveyoungkorea → k-trip365 → kskin365 → kfinance365 → koreacrypto365 → jobinkorea365 →
krealestate365 → k-visa365 → kstudy365 → kieca-korea.org → koreanews365

## 미확인
- 메인 자동발행 스크립트의 새 글 경로가 미승인 사이트에 박스를 붙이는지

## 주의: push 만으로 실제 글을 쓰는 워크플로 (2026-12-11 21:10 KST)
- `affiliate-engine/runner.py` 등을 push 하면 "Affiliate Engine — new WordPress and Blogger content" 가 **쓰기 모드**로 바로 실행된다(PR 브랜치 포함). PR #389 병합 때도 실행된다.
- 이번 실행(run 48779843128): WordPress 는 104개 처리, 덧붙임 0. Blogger 는 약 25초 뒤 취소, 공개 피드 33개 확인 결과 그 시간대에 바뀐 글 0.
- PR #389 의 "test" 실패 2건은 main 에서도 같은 실패(이번 변경과 무관).

## 사이트별 수정안 22/22 작성 완료 (2026-12-11 22:30 KST) — docs/adsense/
- 글 2568개, 깨진 내부 링크 426개(표본 20개 GET 재확인: {404: 20}), 비슷한 제목 174쌍
- 대표 이미지 없음 860개, 태그 30000개 중 글 1개 이하 26563개
- YMYL 13곳에서 공식기관 도메인 링크 2개 미만 963개
- 남은 것: 실제 반영(승인 필요), 주제 이탈 글 검토(미검토)

## 2026-12-11 22:40 KST — 승인 후 상태
- 회장님 "승인"(22:33). PR #389 병합 완료(d425551). 병합 후 덧붙이기 작업: WordPress·Blogger 모두 덧붙임 0.
- 5시간 반복 예약은 껐다.
- korea365.org 미리보기는 저장소에 `WP_USER` 시크릿이 없어 시작 전에 중단. 글 변경 0.
- 로컬 모의 실행(공개 글): 박스 189개 글, 깨진 링크 118곳 해제 예정, 남는 쿠팡 링크 0, 최소 본문 3,335자.
- 다음: 회장님이 `WP_USER` 시크릿 등록 → main 에서 preview → apply → 공개 페이지 확인 → 다음 사이트.
