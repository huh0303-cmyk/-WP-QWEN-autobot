# Blogspot 애드센스 승인 — 공용 보고판

전략: `docs/blogspot/BLOGSPOT_ADSENSE_STRATEGY_20261206.md`

- `STATUS.md` — Claude가 매일 갱신하는 현재 상태(파일럿 진행, 애드센스 상태, 막힌 것)
- `TASKS.md` — 작업 카드(담당·완료 기준). 작업 시작 시 상태를 `진행`으로, 끝나면 증거 URL과 함께 `확인 대기`로 바꾼다. `완료` 판정은 Claude 감사 후.
- `aside/YYYY-MM-DD.md` — Aside(운영실장) 화면 작업 결과: 블로그, 한 일, 화면/공개 URL, 막힌 점
- `antigravity/YYYY-MM-DD.md` — Antigravity(기술실장) 코드 작업 결과: PR 링크, 테스트 결과, 남은 일

규칙
1. 한 블로그·한 날짜에 발행 주체는 하나(GitHub Actions). 수동 발행 금지.
2. 비밀번호·토큰·쿠키·지급정보는 절대 쓰지 않는다.
3. 외부 게시·계정 설정·심사 요청·비용이 드는 일은 TASKS.md에 `총장 승인` 표시가 있을 때만.
4. '완료'는 공개 URL 또는 API 결과로만. 추정은 [추정]으로 표시.
5. 글 삭제 금지. 정비는 비공개 전환까지만, 백업 후.
