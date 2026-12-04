# 런던프로젝트 작업 원장 정책

## 2026-11-24 — 활성 WordPress 23개 즉시 발행·공개 검증
- task_id: `wordpress-23-publish-now-20261124-2200`
- 요청/승인: 소유자가 2026-11-24 KST에 활성 WordPress 23개 각각 1건의 즉시 공개 발행을 명시적으로 요청했다. 기존 자동화 코드와 설정은 변경하지 않았다.
- 사전 점검: 현재 `config/automation_hub_sites.json` 기준 활성 WordPress는 정확히 23개다. `ksa-korea.org`와 `sis-korea.com`은 retired이므로 대상이 아니다. 2026-11-24 예약 run `45337959267`은 `startup_failure`로 job이 시작되지 않았다.
- 최초 실행: `daily-network-publish.yml`의 `manual-20261124-2200` 실행군을 대조했다. 구형 workflow 허용 목록이 retired `ksa-korea.org`까지 24번째 대상으로 받아들였으나 런타임 레지스트리는 WordPress 23개만 로드해 KSA 글은 생성·발행하지 않았고 artifact만 남았다(run `45398682241`). retired 대상 호출 허용은 후속 코드 정합성 문제로 남긴다.
- 최초 결과: 22:00 실행군에서 활성 사이트 17개가 공개 성공했다. `studyinkorea365.com`은 직전 선행 run `45398140661`에서 성공했다. `jobinkorea365.com`은 같은 KST 날짜의 선행 공개 글 post ID `1654`가 있어 실패 run `45398693880`을 중복 재시도하지 않았다. 따라서 복구 전 오늘 공개 글이 확인된 활성 사이트는 총 19개였다.
- 복구: 무료 Gemini 체인 소진으로 실패한 `korea365.org`과 `kieca-korea.org`만 재실행했다. `korea365.org` run `45405532978` 성공, post ID `4346`, 공개 URL `https://korea365.org/jensen-huang-and-the-global-semiconductor-infrastructure-driving-korean-technology-partnerships/`. `kieca-korea.org` run `45405539030` 성공, post ID `1984`, 공개 URL `https://kieca-korea.org/%ea%b8%80%eb%a1%9c%eb%b2%8c-%ec%9c%a0%ed%95%99%ec%83%9d-%ec%9c%a0%ec%b9%98-%ec%8b%9c%ec%9e%a5%ec%9d%98-%ec%a3%bc%ec%9a%94-%ea%b8%b0%ea%b4%80-%ea%b0%84-%ed%98%91%eb%a0%a5-%ea%b5%ac%ec%a1%b0%ec%99%80/`.
- 외부 차단: `jobkorea365.com`과 `kstudy365.com`은 로컬/Actions와 Google Public DNS 모두 `NXDOMAIN`(DNS status 3)으로 WordPress REST 및 공개 URL에 도달할 수 없었다. 각각 run `45398688111`, `45398668409`에서 `skip_unreachable`; 동일 오류를 반복 호출하지 않았다.
- 최종 감사: 활성 23개 중 21개 사이트에 2026-11-24 KST 공개 글이 확인됐다. WordPress REST에서 post ID·URL·제목을 대조하고 Python Playwright Chromium으로 21개 공개 URL 전부 HTTP 200, 동일 호스트, 제목/H1 표시를 확인했다. `jobkorea365.com`, `kstudy365.com`은 DNS 복구 전까지 `BLOCKED`; 전체 작업은 `PARTIAL_VERIFIED / 21_OF_23`이며 23/23 완료로 표시하지 않는다.

## 2026-11-17 — 서울저널 비공개 정치 쇼츠 복구
- task_id: `seoul-journal-private-poll-thumbnail-repair-20261117`
- 실제 대상: YouTube 서울저널 `UChRUdHZlXSjftAqBtdDNEWA`; TOPIK 채널로 대체 금지.
- 확인: 2026-11-12~13 성공한 비공개 업로드 5건의 Actions 아티팩트와 영수증을 회수했다. 기존 영수증은 채널 ID와 `private`를 확인하지만, 파이프라인이 `cover.jpg`를 YouTube 썸네일 API에 등록하지 않았고 마지막 투표 프레임은 `-shortest` 길이 계산 때문에 잘릴 수 있었다.
- 최근 실패 원인: 서울저널 OAuth 사전검사는 성공했다. 실패는 네이버 기사 재호출 시간초과 또는 재사용 사진 5장 부족에서 발생했다.
- 변경: 기사 HTML 재호출 제거, 네트워크 재시도, 주요 정치인 우선 기사 선택, 명시적 재사용 라이선스가 있는 실제 정치인 사진 5장 이상과 출처 영수증, 마지막 3~4초 투표 참여 화면, `thumbnails.set`, 업로드 후 채널/비공개/길이/썸네일 재조회 검증을 적용한다.
- 최신 사용자 길이 지시: 쇼츠를 1분에 맞추지 않는다. 기본 60~180초 범위에서 발언·반박·사실 확인·맥락·투표가 완결될 만큼 작성하고, 근거가 부족하면 억지로 늘리지 않는다.
- 공개 안전 잠금: 과거 `Seoul Journal public daily three Shorts` 예약 트리거를 제거했다. 공개 워크플로는 사용자가 정확한 비공개 영상을 검수한 뒤 `confirm_public_release_after_owner_review=true`를 명시한 수동 실행에서만 publish job이 열린다.
- 비공개 쇼츠 예약은 최신 하루 3편 지시에 맞춰 09:07·15:27·21:37 KST 세 슬롯으로 정리했다. 기존 하루 6회 예약은 제거했다.
- 안전: 사용자 승인 전 공개 전환 금지. 복구 검증도 비공개 업로드만 허용한다.

모든 런던프로젝트 작업은 성공 여부와 관계없이 흔적을 남긴다.

## 기록 시작점
사용자 요청 또는 자동 스케줄이 생성되는 순간 `task_id`를 발급하고 `TASK_CREATED`를 기록한다. 작업이 실제 실행되지 못해도 요청 자체는 삭제하지 않는다.

## 반드시 기록할 항목
- task_id / correlation_id / parent_task_id
- 요청자와 요청 시각
- 플랫폼과 실제 대상 사이트·채널
- 작업 목적과 완료 기준
- 최초 담당 Agent 및 담당 변경
- Plan A/B/C/SAFE HOLD 전환
- VPS/GitHub worker 실행 시도
- API provider와 시도 결과
- 시작/종료 시각
- 모든 상태 변경
- 재시도 횟수
- 성공 결과와 실패 오류/원인
- 외부 URL, post ID, video ID, channel ID, HTTP/API 증거
- 사람 검수/승인 시각과 승인자
- Deterministic Audit 결과

## 금지
- 실패 작업 삭제
- 재시도를 새 작업으로 숨기기
- workflow success를 publication success로 기록
- Agent 말만으로 VERIFIED_COMPLETE 기록
- 증거 없는 완료 상태
- task_id 없는 자동 발행

## 저장 위치
1. SQLite durable ledger: `/opt/korea365/data/control-operations.sqlite3`
2. Append-only JSONL mirror: `/opt/korea365/data/london_project_activity.jsonl`
3. 운영 요약 JSON: `/opt/korea365/data/london_project_activity_report.json`
4. 운영 요약 Markdown: `/opt/korea365/data/london_project_activity_report.md`

SQLite는 현재 상태와 질의를 담당하고 JSONL은 사후 감사용 append-only 보조 기록이다. 두 기록은 task_id와 correlation_id로 대조 가능해야 한다.

## 상태 흐름
REQUESTED → PLANNED → ASSIGNED → RUNNING → READY_FOR_AUDIT → AUDITING

YouTube 비공개 검증: VERIFIED_PRIVATE → REVIEW_REQUIRED
감사 실패: REWORK_REQUIRED 또는 NEEDS_ATTENTION
외부 의존성: BLOCKED
작업 실패: FAILED
공개 결과가 Deterministic Audit을 통과한 경우만 VERIFIED_COMPLETE

## Failover 기록
Plan A CODEX → Plan B Claude → Plan C Gemini → SAFE HOLD 전환은 모두 `FAILOVER` 이벤트로 남긴다.
기록 항목은 전 담당자, 새 담당자, 전환 원인, 당시 열린 작업, handoff packet, 복귀 시각이다.

## 사람 승인 기록
YouTube 및 review-gated 콘텐츠는 사용자 승인 자체가 `HUMAN_APPROVAL` 이벤트다. 이 이벤트가 없으면 public 전환을 실행하지 않는다.

## 원칙
런던프로젝트에서는 실패도 운영 자산이다. 같은 실패를 반복하지 않도록 요청부터 최종결과까지 하나의 task_id 계보로 보존한다.


## GitHub same-session 기록 의무 — 2026-09-25
- 모든 중간·최종 결과, 판단, 수정, 확인된 ID, 실패·차단 원인, 미확정 항목과 다음 행동을 같은 작업 세션 안에 GitHub에 기록한다.
- 채팅만 남아 있는 상태는 공식 기록으로 인정하지 않는다.
- 다음 세션은 GitHub 최신 기록을 먼저 읽고 이어서 처리하며, 이미 기록된 결정을 사용자에게 다시 묻지 않는다.
- 비밀번호·토큰·개인 인증정보는 예외로 GitHub에 기록하지 않는다.

## 2026-09-27 WordPress 계정 카드 글쓰기·개별 발행 보완

- `task_id`: `wp-social-cards-20260927-1628-kst`
- 요청/시작: 2026-09-27 16:00 KST경, 사용자 직접 요청
- 대상: `control.korea365.org/social-accounts`, WordPress 25개 운영 사이트
- 완료 기준: 방문자 많은 사이트부터 내림차순 표시, 사이트별 글쓰기 트리거와 개별 발행 동선 제공, 이미지 수 기본값 1장 및 발행 파이프라인 최대 1장 보장
- 확인된 원인: 전체 계정 화면이 YouTube/SNS/Tistory/Naver 카드만 조합하고 WordPress 데이터를 받지 않아 WordPress 버튼과 정렬이 표시되지 않았음
- 변경:
  - 메인 통제실의 실시간 WordPress 데이터를 전체 계정 화면에 연결
  - 오늘 방문자 수 내림차순, 미집계 사이트 후순위 정렬
  - 사이트별 `글쓰기 트리거`, `초안 확인 · 개별 글발행`, 비상 즉시 공개 버튼 추가
  - 글쓰기 이미지 입력을 0~1 범위, 기본 1장으로 설정
  - GitHub workflow와 WordPress writer에 `image_count`/`WP_IMAGE_COUNT` 전달; 뉴스 실제 사진과 생성 이미지를 합쳐도 최대 1장만 사용
- 검증:
  - Python 구문 검사 통과
  - workflow YAML 파싱 통과
  - WordPress 정렬/기본 이미지 수/버튼 템플릿 렌더 검사 통과
- 작업 중 장애 및 복구:
  - C: 여유 공간이 0바이트가 되어 압축 파일 수정이 중단됨
  - Windows 임시 정리와 재생성 가능한 브라우저·모델 캐시 압축으로 약 3GB 이상 확보
  - 일시적으로 0바이트가 된 `scripts/autopost_mega.py`는 변경 전 Git 원본으로 복구 후 수정 재적용; 운영 서버에는 영향 없음
- 상태: 코드 검증 완료, GitHub push 및 VPS 배포 검증 예정
- 배포/실화면 증거:
  - Git commit `4177366f`, GitHub Actions deploy run `36303309112` 성공
  - `https://control.korea365.org/social-accounts?platform=WordPress`에서 WordPress 27개, 방문자 158→81→78 순서, 이미지 수 1, 세 개 버튼을 로그인된 Chrome으로 확인
- 추가 장애:
  - `daily-network-publish.yml`이 과거 커밋 `05f67cc5`부터 job-level `if`에서 `matrix.site`를 참조해 모든 push에 0초 startup failure를 만들고 있었음
  - 사이트 선택 조건을 matrix가 사용 가능한 각 step-level `if`로 이동해 글을 발행하지 않고 문법 오류만 복구
- 최종 배포:
  - workflow 복구 commit `95264439`, deploy run `36303452952` 성공
  - 해당 commit에서는 과거의 `daily-network-publish.yml` startup failure가 더 이상 생성되지 않아 GitHub workflow 문법 복구 확인
  - 전체 저장소 CI는 변경 전 run과 동일하게 `41 failed, 602 passed`로 실패했으며, 누락된 과거 workflow 파일·오래된 26개 도메인 기대값 등 이번 변경과 무관한 기존 실패 41건임
- 최종 상태: 요청 화면과 발행 버튼 경로 배포 완료·실화면 확인 완료. 기존 저장소 전체 테스트 부채는 별도 정비 필요.
- 2026-09-28 KST — 런던프로젝트GPT 자동/수동 모드 확장. 사용자 지시대로 자동 모드는 기존 4-Agent 발행 경로를 유지하고, 수동 모드는 Agent 1~3 준비 후 Agent 4를 사람 발행 대기로 전환했다. 각 Agent 카드에 결과와 복사 동선을 넣고, 사람이 붙여넣은 공개 URL의 사이트/HTTP/제목을 검증하는 API를 추가했다. 수동 분기는 출판자 호출 없이 종료하며 수동 4번 재실행은 거부한다. 로컬 검증: 새 수동 모드 테스트 3개 통과, JavaScript 구문 검사와 `git diff --check` 통과. GitHub commit `7fb05b1`, PR #131 생성 후 fetch-back으로 저장 확인. 운영 서버 `/opt/korea365`에 대상 코드 4개 파일만 적용하고 `korea365-control.service`와 `korea365-n8n-gateway.service`를 재시작해 둘 다 active, 게이트웨이 health HTTP 200 확인. 실제 `https://control.korea365.org/london-gpt`에서 자동/수동 라디오와 네 Agent 개별 카드 및 수동 모드의 발행 선택 숨김/①~③ 실행 버튼을 확인했다. 전체 CI run `36364613552`는 기존 다른 영역 실패 41건, 통과 605건(이번 신규 3건 포함)으로 실패했다. 이번 변경의 실제 글 생성부터 수동 발행까지의 라이브 실행은 하지 않았다.
- 2026-09-28 10:10 KST — PR #131을 GitHub `main`의 `1c518628`로 병합했다. 운영 서버 HEAD도 같은 commit이며 이번 대상 코드 4개 파일은 Git 기준 수정 없음, control/gateway 서비스 active, 수동 UI/API 파일 존재를 재확인했다. 병합 후 일반 VPS deploy run `36364918940`은 배포된 commit `1c518628`과 내부 배포 요청의 오래된 target `2ec27ce3`가 달라 실패로 끝났다. 운영 배포 자체는 현재 commit에 도달했으므로 이 실패는 배포 요청 target 경합이다. 전체 테스트 run은 기존 41건 실패를 이어받았다. 별도 `Deploy London n8n` run `36364918967`은 성공했다.
- 2026-09-28 10:24 KST — 사용자 요청으로 Codex 연결 구성을 점검했다. 맞춤형 MCP에는 공식 read-only OpenAI Docs 서버 `openaiDeveloperDocs`를 전역 추가하고 CLI에서 enabled/streamable HTTP를 확인했다. GitHub, WordPress connector, Google Drive/Gmail/Calendar는 이미 설치된 것으로 확인했으며 WordPress 개별 사이트 연결 여부는 확인하지 않았다. GSC Wizard는 Search Console/연결된 GA4 분석 후보로 추천했으나 사용자의 Google 로그인 전이므로 연결되지 않았다. AdSense 전용 적합한 플러그인과 n8n 플러그인은 검색에서 확인되지 않았다. 반복 운영용 `london-blog-ops` 스킬을 저장소와 Codex 개인 스킬 디렉터리에 같은 내용으로 추가했고 SHA256 일치 및 validator 통과를 확인했다. 상세 연결 상태와 근거 구분은 `docs/LONDON_PROJECT_CODEX_INTEGRATIONS_2026-09-28.md`에 기록했다. 비밀정보는 저장하지 않았고 운영 서버/발행 흐름은 변경하지 않았다.
- 2026-09-28 10:25 KST — 연결 구성과 운영 스킬 문서 PR #132를 `main` commit `a098047`로 병합하고 fetch-back으로 확인했다. Codex 전역 문서 MCP는 재확인 시 enabled였고 개인 `london-blog-ops` 스킬 validator도 재통과했다. GSC Wizard는 마지막 연결 상태 확인에서 여전히 미설치였으므로 사용자 Google 로그인 이후 다시 확인해야 한다.
- 2026-09-28 11:04 KST — 런던프로젝트GPT 글쓰기 한도·이미지 fallback·4번 발행검증을 점검했다. Gemini→유료 GPT-5 mini API→로컬 Ollama 순서이며 월간 budget guard는 추정 비용만 다뤄 할당량 초과를 보증하지 않는다. 운영 환경에는 Pexels/Pixabay 키가 있지만 stock 활성화 플래그, Replicate 토큰 및 GH asset 토큰이 없어 이미지 제공은 현재 보장되지 않는다. 일반 글에 Google Indexing API를 사용하는 것은 공식 제한에 맞지 않아, 공개 발행 직후 GitHub Actions에서 기존 GSC 서비스 계정으로 해당 사이트맵을 제출하는 경로를 구현했다. 중복 발행 방지, GSC 상태 표시, 실패 영수증을 포함한다. 로컬 표적 테스트 5개 통과, Python 구문·workflow YAML·diff 검사 통과, jobkorea365.com sitemap HTTP 200 확인. 실제 운영 dry run/배포 결과는 후속 항목에 기록한다. 상세: `docs/LONDON_GPT_GSC_AFTER_PUBLISH_2026-09-28.md`.
- 2026-09-28 11:10 KST — GSC 자동 제출 PR #133을 GitHub `main` commit `a341d55`로 병합하고 fetch-back 확인. `Deploy London n8n` 성공, VPS HEAD 동일. 일반 deploy job은 이미 새 commit이 적용된 상태에서 이전 target `a098047`을 요구해 target mismatch로 실패했으며 control service를 수동 재시작해 active 확인. GitHub Actions GSC dry run `36368595932` 성공: 공개 글, sitemap, GSC property `sc-domain:jobkorea365.com` 확인. 기존 발행 글 영수증으로 VPS의 자동 dispatch를 시험해 실제 제출 run `36368699807` 성공, 사이트맵 `https://jobkorea365.com/sitemap_index.xml` 제출 및 `lastSubmitted=2026-09-28T02:09:26.656Z` 확인. 운영 서버에 `submitted` 영수증이 도착했다. 새 글은 발행하지 않았으며 개별 글의 Google 색인 완료를 뜻하지 않는다. 로그인 보호된 control API의 실제 UI 렌더는 별도 세션 검증이 필요하다.
- 2026-09-28 KST — 사용자 지적: `control_center/templates/london_gpt.html`을 로컬 `file://`로 열면 Jinja 코드가 보이고, 웹앱 선택은 WP에 한정됐다. 로컬 파일은 공식 웹앱 URL로 이동시키고, 저장소 레지스트리에서 WordPress 27·Blogspot 33·Naver 3·Tistory 5 목적지를 제공하도록 확장했다. 사용자가 Naver N2=`huh3`, N3=`huh4`를 직접 제공했다. 두 주소는 HTTP 200 확인; 로그인/발행 검증 전이므로 백그라운드 자동화는 비활성 유지. 네이버/티스토리 웹앱 실행은 수동 발행으로만 허용한다. Blogspot 기존 API 경로는 자동/수동 실행 가능하다. 로컬 표적 테스트 7개, Python 구문, inline JS 구문, diff 검사 통과. 운영 배포/화면 확인은 후속 항목에 기록한다.
- 2026-09-28 11:32 KST — 플랫폼 선택 PR #134를 `main` commit `8f42f99`로 병합, fetch-back 확인. `Deploy London n8n` run `36370103683` 성공, VPS HEAD 동일, control/gateway 서비스 active. 일반 deploy run `36370103690`은 이미 새 commit 배포 후 구 target `8675c4d`와 비교한 target mismatch로 실패했고 control service를 재시작했다. 시작 직후 502 한 번은 302 로그인 응답으로 회복. 로그인된 실제 웹앱 탭을 새로고침해 플랫폼 WordPress/Blogspot 33/Naver 3/Tistory 5와 N2 `huh3`, 티스토리 카테고리, Naver 자동 모드 비활성·수동 모드를 확인했다. 기존 전체 관련 테스트 확대 시 4개 실패는 Blogger의 과거 draft 정책 기대값과 이미 누락된 YouTube workflow 경로에서 발생했고 이번 변경 파일과 무관하다. 이어서 플랫폼별 드롭다운이 다른 플랫폼 항목을 포함하지 않게 DOM 옵션을 실제 필터링하고, 의료 자격 블로그의 기존 전문 페르소나를 UI에도 적용하는 보완을 시작했다. 보완 표적 테스트 8개와 JS 구문 검사 통과; 후속 commit/배포 결과는 다음 항목에 기록한다.
- 2026-09-28 11:37 KST — 후속 PR #135를 `main` commit `c90434f`로 병합·fetch-back 확인. 일반 VPS deploy run `36370466452` 성공. 로그인된 실제 `https://control.korea365.org/london-gpt` 화면을 새로고침해 플랫폼별 사이트 드롭다운이 해당 플랫폼만 포함하는 것을 확인: WordPress 27, Blogspot 33, Naver 3(`huh0303`/`huh3`/`huh4`), Tistory 5. Naver/Tistory에서는 자동 라디오 disabled, 수동 준비 버튼과 카테고리 표시를 확인했다. 템플릿 `{{ ... }}`는 실제 화면에 보이지 않는다. 테스트 과정에서 새 글 발행/예약 워크플로는 실행하지 않았다. 네이버 N2/N3 로그인 및 사람 발행 뒤 공개 URL 검증, Blogger 33개의 개별 실발행은 이번 변경에서 수행하지 않았으므로 운영 연결 완료로 오인하지 않는다.
- 2026-09-28 13:37 KST — 사용자 지시로 런던프로젝트GPT 글쓰기의 무료 모델 다중 fallback, AdSense 적합성 지침, 모델 선택 드롭다운, 무료 이미지 기본값, 수동 복사/글쓰기 링크를 구현했다. 실패 실행 `lgpt-20260928-034822-377038`에서 Gemini 429, GPT API 잔액 부족 429, 로컬 75초 시간 초과가 관찰됐다. 공식 Gemini API 가격표/모델/한도 문서를 확인하고 운영 키에서 3.1 Flash-Lite의 짧은 생성 성공을 확인했다. 모델 가격과 프로젝트 실제 청구 등급은 별개이므로 무과금·무실패 보증은 하지 않는다. 표적 테스트 14개, 관련 기존 테스트 15개 통과; 최종 배포 및 장문 실측은 후속 결과에 기록한다. 발행은 실행하지 않았다.
- 2026-09-28 13:43 KST — PR #136을 `main` commit `2ec9e8d`로 병합하고 fetch-back 확인. VPS HEAD 동일, control/gateway 서비스 active. GitHub 전체 CI는 기존 타 영역 계약 불일치/누락 파일 등 30 failed·620 passed로 실패했으며 이번 수정의 표적 테스트는 모두 통과했다. Windows 전체 테스트 수집은 기존 Linux 전용 `fcntl` import 때문에 중단되었다. 실패했던 `blogger_koreanews` 실행의 Agent 2만 재검증했다. Gemini 3.5 Flash가 503이었으나 3.1 Flash-Lite가 원고를 반환했고, 2.5 Flash/Flash-Lite는 429, 3.5 Flash-Lite도 원고를 반환했다. 두 원고 모두 메타 설명의 100~119자 후처리에서 거절돼 발행 없이 종료됐다. 짧은 영어/한국어 메타 설명을 주제에 맞춘 완성 문장으로 고치는 후속 패치를 진행한다. 재검증 전 상태는 Agent 2 실패이며, Agent 3/4는 호출하지 않았다.
- 2026-09-28 13:56 KST — 메타 설명 보완 PR #137을 `main` commit `25671fd`로 병합·fetch-back 확인. VPS HEAD도 동일. 동일 실행 `lgpt-20260928-034822-377038`의 Agent 2만 재실행해 Gemini 3.5 Flash 원고, 기계적 품질 점수 100, 메타 설명 102자, 본문 가시문자 1,434자, H2 세 개를 확인했다. Agent 3/4는 실행하지 않았고 발행 영수증이 없다. 원고를 사람이 읽어보니 2026년 코로나 백신 접종 대상·예약 방법·동시 접종을 공식 출처 없이 현재 사실로 단정하는 부분이 있어 의학적 사실 확인 전 공개하면 안 된다. 또한 최초 Agent 1 결과의 검색량 `10000+`, `2000+`는 출처가 없어 허위 수치로 간주한다. 연구 숫자 정리, 모델 선택 상태 보존, 의료 주제 자동 공개 차단·수동 검토 전환을 후속 패치로 진행한다. 표적 테스트 36개 통과; 배포 결과는 후속 기록한다.
- 2026-09-28 14:03 KST — 모델 선택 상태 보존·검색량 정리·의료 글 검토 게이트를 PR #138 `main` commit `67b4fae`로 병합했고, 기존 실행도 보호하는 보완 PR #139 `main` commit `80e9ce0`을 병합·fetch-back 확인했다. 운영 서버 HEAD `80e9ce0`, control/gateway 둘 다 active, gateway health HTTP 200. 실패 실행 `lgpt-20260928-034822-377038`에서 Agent 3만 실행했고 민감한 백신 주제라 이미지 없음으로 완료. Agent 4를 실행하자 출판자 호출 없이 `manual_required`, 빈 URL/post ID로 전환됐다. 연구 증거의 근거 없는 검색량을 `unavailable (수치 출처 미확인)`으로 정리하고 `receipt` 없음·수동 검토 이유를 확인했다. 실제 공개 글은 만들지 않았다. 로그인된 웹앱 새로고침에서 Gemini 무료 등급 5종/로컬 Qwen, 유료 GPT 명시, 무료 스톡 이미지 기본값/유료 Replicate 선택 옵션이 보임을 확인했다. 표적 테스트 36개 통과, JavaScript 구문 통과. 이 의료 원고는 공식 출처 검토·수정 전까지 발행 금지다.
- 2026-09-28 23:50 KST — Blogspot 33개 일일 발행 감사(`blogger33-daily-2026-09-28`). VPS `187.127.121.57`의 `korea365-blogger33-daily.timer`는 enabled/active이며 00:05 KST 예약 서비스가 성공 종료했다. `/opt/korea365/data/blogger33-schedules/2026-09-28.json`은 설정의 자동화 대상 33개와 정확히 일치하고 사이트·unit 중복 및 누락 없음, 33개 모두 scheduled. 각 transient service는 한 번씩 시작됐다. journal 기준 공개 성공 15개, 실패 18개이며 실패 모두 Gemini HTTP 429 할당량 초과(각 3회 시도). 실패 키: `kworld365_kpop`, `ktrip365`, `koreawedding`, `korea365`, `kstudy365`, `sis`, `oliveyoung`, `kfinance365`, `kinvest365`, `jobglobal`, `jobkorea365`, `kikorea`, `krealestate`, `koreanews`, `kwellness_lab`, `jobinkorea`, `kskin365`, `kmedical_job_center`. OAuth/Blogger API 실패나 중복 공개 증거는 없었다. `/opt/korea365/artifacts/blogger-33-public-results.json`은 해당 run key이나 마지막 `kmedical_job_center` 실패 한 건만 담아 전체 일일 결과로 사용할 수 없다. GitHub Actions `publish-blogger-33-now.yml` 실행·수동 재발행·선택 재시도는 하지 않았다. 다음 조치: Gemini 무료 할당량/프로젝트별 사용량과 fallback 적용 상태를 조사하고 할당량 회복 후 각 실패 키의 publication marker/공개 URL을 먼저 확인한 뒤 미발행 건만 선택적으로 복구한다.
- 2026-09-29 KST — `task_id=control-media-consolidation-20260929`. 사용자 최종 결정으로 외부에 보이는 운영 주소를 CONTROL / BLOG / YOUTUBE+SNS 세 개로 단순화한다. `youtube.korea365.org`는 삭제하지 않고 기존 북마크 호환용으로 `sns.korea365.org` 통합 미디어 화면에 이동시킨다. CONTROL 첫 화면은 블로그와 YouTube+SNS 두 표를 같은 시각 비중으로 배치하고, 각 행에 수익 연결 상태·방문/조회 지표·실제 최근 발행일시·기존 발행 워크플로로 이동하는 즉시발행 버튼을 둔다. 블로그 버튼은 기존 London GPT 4-Agent 화면을 대상 사이트·자동·즉시공개 상태로 미리 선택하며 자동 실행 자체는 추가 클릭 전 시작하지 않는다. 신규 파이프라인이나 데이터 저장소는 만들지 않는다. 최근 발행 스냅샷은 날짜만 자르지 않고 KST 분 단위 시각을 보존하도록 보완한다. 코드 검증·배포 결과는 후속 항목에 기록한다.
- 2026-09-29 KST — 같은 작업의 모바일·속도 방향을 사용자와 재확정했다. 상세 YOUTUBE+SNS 화면도 카드 나열을 제거하고 가로 스크롤 가능한 엑셀형 계정 표로 단순화했으며, 모바일에서는 요약 상자를 숨기고 필터 탭과 표를 우선한다. YouTube와 Instagram/Threads/TikTok/Facebook은 `통합` 필터 하나에서 함께 보이고 플랫폼별 필터는 보조 탐색으로만 남긴다. 표적 테스트 20개 통과, Python 구문 검사 통과. Windows 전체 구형 테스트는 기존 Linux 전용 `fcntl` import 때문에 수집 단계에서 중단되어 운영 Linux/CI에서 별도 확인한다. 실제 발행은 실행하지 않았다.
- 2026-09-29 KST — 사용자 지시로 London GPT Agent 3 이미지 경로를 유료 생성 없이 A=Pexels, B=Pixabay, C=Wikimedia Commons 순서의 3단 무료 fallback으로 확장했다. Wikimedia는 키 없는 공식 API를 사용하되 CC0/Public Domain/PDM만 허용하고, 주제 단어 일치·가로 1000px 이상·원본/출처 도메인·영구 호스팅 검증을 기존과 동일하게 거친다. London GPT 화면과 API에서 Replicate 유료 선택을 제거했다. 세 무료 소스 모두 안전한 일치 이미지를 찾지 못하면 무관하거나 권리 불명 이미지를 넣지 않고 이미지 없음으로 중단한다.
- 2026-09-29 KST — 사용자 확정 IA에 따라 2면 `blog.korea365.org`를 블로그 발행 화면으로 재구성했다. 사이트/공개·초안 드롭다운과 기존 London GPT 4-Agent 진입 버튼을 첫 영역에 두고, Agent 1의 검색량·Google/Naver 신호·미디어 언급량 주제 선정을 가장 강조했다. 아래에는 68개 블로그를 카드가 아닌 모바일 가로 스크롤 표로 배치하고 행별 즉시발행을 연결했다. 3면 `sns.korea365.org`는 YouTube+SNS 통합 발행 표를 유지한다. 신규 발행 엔진을 만들지 않고 기존 n8n 4-Agent 경로를 재사용한다.
- 2026-09-29 KST — PR #141을 `main` commit `4e1bfee5`로 병합하고 VPS deploy run `36491823242` 성공을 확인했다. 표적 테스트 28개, Python 구문, Blog/Control inline JavaScript 구문, Jinja 템플릿 로드, diff 검사가 통과했다. VPS IP를 고정한 HTTPS 점검에서는 `blog.korea365.org`와 `sns.korea365.org`가 각각 올바른 로그인 URL로 HTTP 302를 반환해 서버/vhost 배포는 확인됐다. 그러나 공개 DNS에는 `control.korea365.org` A 레코드만 있고 `blog.korea365.org`와 `sns.korea365.org` 레코드가 없어 일반 브라우저는 `ERR_NAME_NOT_RESOLVED` 상태다. 저장소에는 DNS 제공자 API 권한이 없어 레코드 생성은 미실행이며, 두 A 레코드를 `187.127.121.57`로 추가한 뒤 실화면 재검증이 필요하다. 실제 글·영상·SNS 발행은 실행하지 않았다.
- 2026-09-29 KST — 사용자 질문을 반영해 3면 명칭을 `YOUTUBE + SNS 생산·발행 통제실`로 명확화하고, YouTube core 10채널의 모호한 `제작·업로드 연결 완료`를 `비공개 제작·업로드 가능 · 공개는 별도 승인`으로 교체했다. 미디어 계정 중 게시 연결이 완료되지 않은 항목을 모아 보는 `로그인·권한 필요` 전용 필터와 개수를 추가했다. 브라우저 세션 존재는 API/write 권한 완료를 의미하지 않으며 공개 발행은 계정별 권한과 영수증 검증 전까지 차단한다.
- 2026-09-29 KST — 사용자 지시로 YOUTUBE+SNS 생산·발행 표의 맨 왼쪽에 `번호` 열을 추가했다. 번호는 현재 선택한 필터에서 보이는 행 기준으로 1부터 연속 표시한다.
- 2026-09-29 KST — SNS 전용 화면의 혼동을 없애기 위해 과거 모든 플랫폼을 뜻하던 `전체`와 미디어만 뜻하던 `통합`을 합쳤다. 이제 `전체`는 YouTube/TikTok/Instagram/Facebook/Threads 전체만 의미하며 WordPress/Tistory/Naver 필터는 제거했다. 표 마지막 열은 `생산·발행 트리거`로 명시하고, YouTube 연결 채널의 버튼은 생산→비공개 업로드까지이며 자동 공개는 아니라는 설명을 화면에 고정했다.
- 2026-09-29 KST — YOUTUBE+SNS 표의 플랫폼 식별성을 높이기 위해 같은 플랫폼의 행 전체를 같은 연한 배경색으로 고정했다. YouTube=연한 빨강, TikTok=연한 회색, Instagram=연한 분홍, Facebook=연한 파랑, Threads=연한 중성 회색이며 플랫폼 배지는 더 진한 동일 계열 색으로 표시한다.
- 2026-09-29 KST — 사용자 화면 피드백에 따라 상단 요약 카드와 하단 필터 버튼도 행 색상과 같은 플랫폼 팔레트로 통일했다. 카드/버튼 여백·글자·모서리를 줄이고 숫자와 `개`를 한 줄에 배치해 모바일과 데스크톱 모두 더 촘촘하게 표시한다.
- 2026-09-29 KST — YouTube 인벤토리를 언어 Survival 10 → 플레이리스트 5 → 지식 5 → 헬스 2 → 쇼핑·예약 1 순서로 정렬했다. 확인된 언어 채널 7개 외 중국어·베트남어·포르투갈어 3개는 누락시키지 않고 `채널 생성·선택 필요` 자리표시 행으로 노출한다. 표는 `번호 | 플랫폼 | 구분 | 채널/계정 | 채널 주제 | 운영 역할 | 연결 상태 | 생산·발행 트리거 | 계정 ID`로 재구성해 계정 ID를 맨 끝으로 이동했다. 모든 열은 드래그로 42~460px 사이에서 조절할 수 있고 브라우저 localStorage 키 `k365-social-column-widths-v2`에 마지막 폭을 저장한다.
- 2026-09-29 KST — YOUTUBE+SNS 생산표에 `구독자·팔로워(증감) | 방문·조회수(증감) | 콘텐츠수(증감)` 열을 추가하고 기존 `/api/control/social-ranking` 실제 지표를 5분마다 갱신해 행의 채널 ID/핸들/이름으로 매칭한다. YouTube 콘텐츠 증감은 `situation_room_history.json` 최신/이전 videos 차이로 계산하고, SNS 콘텐츠 값은 실제 audience metrics에 값이 있을 때만 사용한다. 연결되지 않은 값은 0으로 만들지 않고 `미집계`로 표시한다. 전체 정책 계정 24개가 API에서 제외되지 않도록 과거 3개 역할 필터를 제거했고 목표 인벤토리를 YouTube 20 + SNS 24 = 44로 바로잡았다. 새 12열 폭 저장 키는 `k365-social-column-widths-v3`다.
- 2026-09-29 KST — YOUTUBE+SNS 생산표에 `$ 수익`과 `채널/페이지 생성일` 열을 추가했다. 운영 기록에서 수익화 승인이 확인된 서울국제대학-TOPIK센터 1개 행은 금박 테두리로 표시한다. YouTube 수익 OAuth가 아직 없어 금액은 만들지 않고 `수익 OAuth 필요`로 표시한다. 생성일은 opening snapshot의 실제 YouTube 채널 날짜 20개만 `YYYY-MM-DD`로 표시하고 원본이 없는 SNS 계정은 `미확인`으로 둔다. 표적 테스트 10개, Python/JavaScript 구문, 44행 API 빌드 검증 통과. 새 14열 폭 저장 키는 `k365-social-column-widths-v4`다. 실제 발행은 실행하지 않았다.
- 2026-09-29 KST — 사용자가 제공한 YouTube 최종 목록을 공개 피드와 재대조했다. 중국어 `UCGTd7RhfaUaGGbVRsNPUN6Q`, 포르투갈어 `UCKvKhETLGPaRV3qfWv2bM2g`, 베트남어 `UCRZ0uc_bxKDMwz3noBBi9KQ`를 실제 채널명·최신 영상과 확인해 인벤토리에 연결했다. 구성은 플리 5 + 지식 5 + 언어 Survival 9 + 기타 5 = 24개이며, `SIS-Language Center/@sis_languagecenter`만 공개 주소가 HTTP 404라 UC ID 미확인으로 유지한다. 통합 API 목표는 YouTube 24 + SNS 24 = 48로 갱신했다. 표에는 `최근 발행일`을 `YYYY-MM-DD`로 추가하고 새 15열 폭 저장 키를 `k365-social-column-widths-v5`로 올렸다. TOPIK은 수익화 승인 상태만 금박 표시하며 수익 OAuth/금액은 아직 미연결이다. 실제 영상·게시물 발행은 실행하지 않았다.
- 2026-09-29 KST — 사용자 정정에 따라 `서울국제대학-TOPIK센터`를 Korean Survival 언어 채널로 분류했다. 최종 YouTube 구성은 `언어 Survival 10 + 플레이리스트 5 + 지식 5 + 헬스 2 + 쇼핑 2 = 24`다. 언어 표 순서는 Korean/TOPIK → German → French → Italian → Spanish → Chinese → Portuguese → Vietnamese → English → Japanese다. 헬스는 Japan/일본어권과 USA/영어권으로 분리하고, 쇼핑은 `Seoul_Jisoo1/@rosiespicks`와 `SIS-Language Center` 전환 예정 채널 두 개로 정했다. SIS 채널은 정확한 UC ID가 아직 없어 실제 이름·핸들·API 변경 전 확인 필요 상태를 유지한다. TOPIK의 수익화 승인·수익 OAuth 미연결 상태와 금박 표시는 그대로 유지한다. 실제 영상 발행은 실행하지 않았다.
- 2026-09-29 KST — 사용자 결정으로 두 번째 쇼핑 채널의 운영표 표시명을 `SIS-Language Center`에서 `Jisoo2`로 매핑했다. 기존 `@sis_languagecenter`는 공개 주소가 확인되지 않았고 UC ID도 없으므로 실제 YouTube 채널명 변경·API 발행은 잠근 상태다. YOUTUBE+SNS 48개 표의 공통 지표 열을 `구독자수(증감) | 어제 방문·조회수(증감) | 콘텐츠수(증감) | 수익$(증감) | 개설일자 | 최근 발행일`로 확정했다. YouTube 누적 조회수를 어제 조회수로 오인하지 않도록 일일 스냅샷 증가분을 별도 필드로 노출하고, 전일 대비 증감을 계산할 두 번째 일일 스냅샷이 없으면 증감은 만들지 않는다. SNS는 연결된 audience metrics의 어제 값과 증감을 사용한다. 실제 연결값이 없는 수익·개설일·최근 발행일은 0이나 임의 날짜 대신 `미연결/미확인`으로 유지한다. TOPIK 수익화 금박은 유지하되 실제 수익 OAuth가 없어 금액은 표시하지 않는다. 실제 영상·SNS 게시물 발행은 실행하지 않았다.
- 2026-09-29 KST — 위 변경을 PR #153, `main` commit `7f05ea87`로 병합·fetch-back 확인했고 VPS deploy run `36498664402`가 성공했다. 실제 로그인된 `https://control.korea365.org/social-accounts?platform=YouTube` 화면에서 새 6개 공통 지표 열, YouTube 24개, 쇼핑 24번 `Jisoo2`, `Jisoo2 운영 매핑 · UC ID 확인 필요`, 계정 ID 칸의 `정확한 UC ID 확인 필요 · @sis_languagecenter`를 확인했다. TOPIK 행에는 실제 스냅샷 기준 구독자 5,830(증감 0), 어제 조회 1,808, 콘텐츠 1,246(+7), 개설일 2023-06-04, 최근 발행일 2026-09-28이 보였고 수익은 `수익 OAuth 필요`로 유지됐다. 표적 테스트 11개, Python/JavaScript/JSON 구문, 48행 API 빌드 검증이 통과했다. Jisoo2의 실제 YouTube 이름 변경·UC ID 확인·수익 OAuth 연결 및 어떤 콘텐츠 발행도 수행하지 않았다.
- 2026-09-29 KST — `task_id=korea365-subdomain-dns-20260929`. 사용자 요청으로 `control.korea365.org`, `blog.korea365.org`, `sns.korea365.org` 최종 DNS 점검 및 누락 레코드 등록을 시도했다. 공개 권한 DNS는 Hostinger `pixel.dns-parking.com`/`byte.dns-parking.com`이고, `control.korea365.org` A는 `187.127.121.57`로 정상 확인되어 HTTPS 로그인 경로가 302를 반환했다. `blog.korea365.org`와 `sns.korea365.org`는 NXDOMAIN/호스트 없음으로 확인됐다. 로그인된 Hostinger hPanel에서 Domains/DNS 편집기로 진입을 여러 차례 시도했으나 DNS 편집기 새 탭이 로딩 화면에서 멈추고 기존 탭의 SPA 화면도 실제 DNS 폼으로 전환되지 않아 저장 단계에 도달하지 못했다. 따라서 두 A 레코드는 아직 생성되지 않았으며 완료로 기록하지 않는다. 다음 조치: 사용자가 Hostinger에서 `도메인 → 도메인 포트폴리오 → korea365.org 관리 → DNS/네임서버` 화면을 직접 열어 둔 뒤 재개하고, A `blog` → `187.127.121.57`, A `sns` → `187.127.121.57`(기본 TTL)을 추가한 다음 공개 DNS와 HTTPS를 재검증한다.
- 2026-09-29 KST — `task_id=london-revenue-free-cadence-20260929`. 사용자 최종 운영 목표를 검증된 최종 수익 극대화로 잠갔다. 단계는 (1) 블로그 AdSense 승인 준비→방문자 확대, (2) YouTube·SNS 방문자/조회·구독 확대, (3) 쇼핑 채널·쿠팡파트너스 등 제휴 전환·수익 확대 순서다. 모든 YouTube 채널은 주 2~3회 무작위 분산, 그 밖의 활성 블로그·신문사·SNS 목적지는 각 하루 1회 무작위 분산으로 통일한다. 생성 비용은 초기 무료만 허용하며 Gemini/Claude 무료 사용 범위를 우선하되 무료 한도 소진 시 유료 API·유료 이미지로 자동 전환하지 않는다. 실제 연결 지표만 사용하고 미연결 값은 추정하지 않는다. 공개 발행·민감 주제·YouTube 공개 전환은 기존 승인 및 영수증 규칙을 유지한다.
- 2026-09-29 KST — 같은 세션에 로그인된 Hostinger DNS 편집기에서 A `blog` → `187.127.121.57` TTL 14400, A `sns` → `187.127.121.57` TTL 14400을 생성했다. 기존 A `control` → `187.127.121.57` TTL 300과 함께 hPanel 목록 및 성공 알림을 확인했고, 권한 DNS와 로컬 공개 리졸버 모두 세 호스트가 같은 VPS IP를 반환했다. `control` HTTPS는 `/control-login?next=/` 302로 정상이나 `blog`와 `sns`는 공개 DNS 전파 후 인증서 이름 불일치가 확인되어 TLS 인증서 확장이 필요하다. DNS 완료와 HTTPS 완료를 혼동하지 않으며 인증서 보완 전 두 신규 주소를 최종 정상으로 표시하지 않는다. 콘텐츠 발행은 실행하지 않았다.
- 2026-09-29 KST — 사용자 재확인에 따라 London GPT 수동모드의 직원용 복사 패키지를 제목/SEO 제목, 본문 HTML, 검색설명/메타 설명, 포커스 키워드, 키워드·태그, 카테고리, 이미지 URL·ALT까지 확장했다. 기존 사이트별 원고·메타 생성 결과를 재사용하며 별도 더미 값을 만들지 않는다. 네이버·티스토리는 해당 계정 선로그인 및 사람의 CAPTCHA/추가 인증 후 붙여넣는 경로임을 화면에 명시했다. 수동 자료 준비는 공개 발행 영수증이 아니며 공개 URL 검증 전 완료로 표시하지 않는다.
- 2026-09-29 KST — Hostinger DNS 이후 Let's Encrypt 인증서를 `control.korea365.org`, `blog.korea365.org`, `sns.korea365.org` 세 이름으로 무료 확장했다. workflow run `36500770460`에서 인증서 발급·nginx 문법·reload는 성공했으나 Certbot이 신규 두 이름을 정적 default vhost에 붙여 `blog`/`sns` 루트가 앱 로그인 302가 아닌 정적 HTML 200을 반환하는 라우팅 결함을 발견했다. 완료로 과장하지 않고, 기본 vhost에서 두 이름을 제거해 기존 control reverse-proxy vhost로 이동시키는 보완과 세 호스트 로그인 302 검증을 추가했다.
- 2026-09-29 KST — 사용자가 CONTROL 첫 화면의 빈 방문자·수익 값을 지적해 실제 소스를 재점검했다. WordPress 27개는 공개 방문자 카운터와 GSC 일일 수집기가 연결되어 있고, 수동 run `36500943188`로 27개 모두 실제 GSC 속성 및 기준일 데이터(클릭/노출)를 재수집했다. 코드 결함으로 live WordPress 방문자 응답이 성공하면 별도 일일 manifest의 GSC 필드가 버려지고 있었으므로 두 소스를 독립 결합하도록 수정했다. 첫 화면은 실제 어제 방문자가 없지만 실제 누적 방문자가 있는 Blogspot 등에는 `누적` 출처를 붙여 값을 표시하고, GSC 클릭/노출을 별도 열로 표시한다. 데이터가 없으면 `방문자 미연결`, `GSC 미연결`, `수익 데이터 미연결`로 원인을 구분하며 0이나 추정 수익을 만들지 않는다. Blogspot/SNS의 일일 방문자와 사이트별 수익 금액은 해당 Analytics/AdSense 권한 연결 전에는 미완료다.
- 2026-09-29 KST — CONTROL 재검증에서 WordPress 실방문자와 GSC는 표시되지만 YouTube 공개 API 목록이 23개 중 일부만 기존 상황실 기록에 들어가고, 공식 Instagram TOPIK 팔로워 3,555명은 검사 artifact에만 남아 화면에 반영되지 않는 결함을 확인했다. 확인된 UC ID 23개 전체를 YouTube Data API v3 한 번의 읽기 요청으로 매일 저장하는 snapshot을 추가하고, SNS read-only probe 결과도 비밀정보 없이 매일 저장해 통제실이 우선 사용하도록 보완했다. 값이 없는 칸은 공백 대신 `YouTube 공개 API 갱신 필요`, `플랫폼 API 인증 필요`, `인사이트 API 인증 필요`, `수익 데이터 미연결`처럼 원인을 표시한다. Jisoo2는 UC ID가 없으므로 여전히 실측 불가하며, Facebook/Threads 및 미등록 SNS 계정은 각 계정 API 자격정보가 생기기 전까지 수치를 만들지 않는다.
- 2026-09-29 KST — YouTube 공개 snapshot은 확인 UC ID 23/23개를 성공 수집했고, SNS probe는 TikTok TOPIK 30,900명(공개 프로필 참고값)과 Instagram TOPIK 3,555명(공식 API)을 재확인했다. 운영 서버의 guarded deploy가 런타임 `data` 폴더를 의도적으로 보호해 새 snapshot 파일을 자동 반영하지 않는 것을 발견했다. 두 읽기 전용 수집 workflow 성공 뒤 deploy를 자동 호출하고, 검증된 배포 commit에서 `data/youtube_public_metrics.json`과 `data/ceo_sns_probe.json` 두 정제 파일만 원자적으로 설치한 후 control 서비스를 재시작하도록 보완했다. 다른 런타임 데이터와 비밀정보는 건드리지 않는다.
- 2026-09-29 KST — `task_id=naver-three-blog-manual-publish-20260929`. 사용자가 Chrome에서 네이버 3개 계정 로그인을 준비하고 계정별 1건 공개 발행을 요청했다. 실제 로그인 및 `MyBlog.naver` 경로로 확인한 계정/목적지 매핑은 N1 `huh0303` → `k-insight-vietnam`(부의정석), N2 `huh3` → `health-standard`(헬스의정석), N3 `huh4` → `sky-only`(생활의정석)이다. 기존 레지스트리의 Naver 블로그 ID/라벨 추정값은 이 실측 매핑과 불일치하므로 후속 정정이 필요하다. 계정별 원고를 작성해 네이버 임시저장까지 완료했다: 부의정석 `예금자보호 1억원, 무조건 한 계좌마다일까? 헷갈리는 기준 5가지`, 헬스의정석 `2026 독감 예방접종 일정 앞당겨졌어요: 어린이·임신부·어르신 체크표`, 생활의정석 `오늘 아시안게임 뭐 볼까? 9월 29일 한국 주요 경기 관전 포인트`. 근거는 각각 금융위원회 예금보호한도 시행 안내, 질병관리청 2026-09-16 인플루엔자 일정 조정 발표, 2026 아이치·나고야 아시안게임 당일 일정(KBS/뉴시스 등)이다. 공개 발행은 아직 실행하지 않았으며, 공개 게시물 생성 직전 사용자 확인을 기다리는 상태다. 공개 URL/post ID가 검증되기 전에는 완료로 기록하지 않는다.
- 2026-09-29 KST — `task_id=naver-tistory-gsc-connect-20260929`. 사용자 요청으로 로그인된 Chrome에서 Naver 3개와 Tistory 5개 연결을 정리했다. Naver 레지스트리는 실측 발행 목적지 `k-insight-vietnam`(부의정석), `health-standard`(헬스의정석), `sky-only`(생활의정석)로 정정하고 계정 프로필은 각각 `huh0303`, `huh3`, `huh4`로 분리 기록했다. 브라우저 로그인은 무인 발행 권한이 아니므로 N2/N3 백그라운드 enabled=false와 수동 전용 정책을 유지했다. Search Console에는 Tistory URL-prefix 5개와 실제 Naver 블로그 URL-prefix 3개를 모두 추가했다. Tistory의 `k-healthcare.tistory.com`, `k-trip365.tistory.com`은 기존 Google Analytics로 자동 소유권 확인됐다. `k-insight-vietnam.tistory.com`, `k-vietnam.tistory.com`, `huh0303.tistory.com`은 속성 추가 완료·HTML 메타태그 인증 대기 상태다. Naver 3개는 네이버 호스팅 루트에 파일·메타태그·DNS를 넣을 권한이 없어 속성은 추가됐지만 소유권 인증 불가 상태이며 화면에서는 `GSC 지원 제한`으로 구분한다. 인증 토큰은 비밀정보로 GitHub/원장에 기록하지 않았다. 일일 GSC 수집기는 WordPress 27개에 더해 Tistory 5개 URL-prefix 속성을 수집하도록 확장했다. 공개 글 발행은 실행하지 않았다.
- 2026-09-29 KST — `task_id=blog-68-continuous-row-numbers-20260929`. 사용자 지시에 따라 방문자 미집계 Blogspot/Tistory 행도 `—`가 아니라 전체 정렬 순서의 연속 번호를 표시하도록 별도 `row_number`를 추가했다. 실제 방문자 순위 `rank`와 미집계 상태는 그대로 보존하고, BLOG·CONTROL·공용 블로그 표의 첫 열 제목을 `번호`로 바꿔 1~68 전체 행에 표시한다. 관련 순위·통합 화면 테스트 27개와 Python 컴파일, diff 검사를 통과했다.
- 2026-09-29 KST — `task_id=blog-rank-label-opening-date-20260929`. 사용자 후속 지시에 따라 BLOG·CONTROL·공용 표의 연속 행 번호 표기를 `#1` 또는 숫자만이 아닌 `1위`~`68위` 형식으로 통일했다. 기존 68개 전부에 저장된 `opening_date`를 사용해 연결 상태 다음에 `사이트 생성일` 열을 추가하며, 워드프레스와 다른 플랫폼을 같은 기준으로 표시한다.
- 2026-09-29 KST — `task_id=wordpress-visitor-delta-connector-repair-20260929`. BLOG 화면의 `증감 연결 필요` 원인을 조사했다. 27개 WordPress 공개 방문자 API에는 어제와 그제 수치가 있으나 일일 GitHub fallback snapshot이 그제 값과 어제 증감을 버리고, CONTROL VPS의 실시간 probe 실패 시 방문자 연결을 거짓으로 끊김 표시하는 문제였다. 일일 수집기에 `day_before_yesterday_visitors`와 `yesterday_delta`를 보존하고, 같은 날 성공한 fallback snapshot도 방문자 연결 증거로 인정하도록 수정했다. 연결 상태는 방문자·증감·콘텐츠·색인 네 항목을 실제로 검사하고 영문 내부 키 대신 한글 항목명을 표시한다. GSC 클릭·노출과 자체 방문자 수는 다른 지표이므로 GSC 값으로 방문자 증감을 대체하지 않는다.
- 2026-09-29 KST — `task_id=youtube-revenue-permission-label-20260929`. SNS 표의 `수익 OAuth 필요`는 채널 수익이 없다는 뜻이 아니라 공개 API로 읽을 수 없는 비공개 YouTube Analytics 수익 데이터를 채널 소유 계정이 승인해야 한다는 의미다. 사용자 혼동을 줄이기 위해 화면 문구를 `수익 데이터 권한 필요`로 변경했다. 구독자·조회수 공개 지표 연결 및 업로드 권한과 수익 조회 권한은 별개로 유지한다.
- 2026-09-29 KST — YouTube 플레이리스트 행의 `공개는 별도 승인`은 계정 연결 단계가 아니라 완성된 특정 영상의 공개 전환 직전 확인이라는 점을 명확히 하기 위해 `공개 전환 시 최종 확인`으로 바꿨다. 현재 선택된 행에는 공개할 신규 영상이 지정되지 않았으므로 실제 공개 작업은 실행하지 않았다.
- 2026-09-29 KST — 위 BLOG/SNS 후속 수정은 코드·화면 테스트 30개와 Python 컴파일 및 diff 검사를 통과했고 커밋 `53acddc5`로 배포됐다. 방문자/GSC 재수집 run `36507704824`는 성공했으며 WordPress 27/27개에 `yesterday_delta`가 생성됐다. 새 snapshot 커밋 `6ded24f6` 재배포 후 실화면에서 68행, `1위`~`68위`, 68개 생성일, WordPress 27개 `DATA 4/4 연결`을 확인했다. 표본은 kfinance365 `232 (+65)`, kstudy365 `115 (0)`, koreainvest365 `118 (+29)`이다. SNS 실화면에서도 `수익 데이터 권한 필요` 및 `공개 전환 시 최종 확인` 문구를 확인했다.
- 2026-09-29 KST — `task_id=blogger-central-visitor-connector-20260929`. Blogspot 33개 기존 글 151건에는 backfill run `36466667841`로 중앙 방문자 위젯이 이미 설치됐지만, BLOG 화면은 2026-09-11의 오래된 `blogger_traffic_latest.json`만 읽어 방문자·증감을 미연결로 표시하고 있었다. CONTROL VPS의 같은 중앙 SQLite 카운터를 직접 읽어 오늘·어제·그제·증감·누적을 제공하고, DB가 없는 환경에서만 기존 snapshot으로 fallback하도록 연결했다. 실제 0은 미연결이 아닌 측정된 0으로 유지한다.
- 2026-09-29 KST — Blogger 중앙 카운터 연결은 테스트 31개·Python 컴파일·diff 검사를 통과해 커밋 `8bbd4322`, deploy run `36508528878`로 배포됐다. 실화면에서 Blogspot 첫 행이 `0 (0) · DATA 4/4 연결`로 표시되고, 완전 연결 수가 WordPress 27 + Blogspot 33 = 60/68로 증가한 것을 확인했다. 남은 8개는 Naver 3개와 Tistory 5개이며, GSC 검색 지표와 플랫폼 방문자 통계는 서로 대체할 수 없으므로 미확인 방문자 수를 만들지 않는다.
- 2026-09-29 10:54 KST — `task_id=adsense-approval-publish-audit-20260929`. 사용자 요청으로 로그인된 AdSense 사이트 표와 Korea365 CONTROL을 대조했다. AdSense 계정에는 26개 사이트가 있으며 `k-health365.com`만 `준비됨`, 나머지 25개는 `준비 중`이다. `koreainsurance365.com`, `kfinance365.com`, `koreamedicaltour.com`, `jobkoreaglobal.com`, `studyinkorea365.com`의 `찾을 수 없음`은 승인 상태가 아니라 Ads.txt 상태다. 다섯 사이트 모두 공개 `/ads.txt`가 HTTP 200, `text/plain`, 정확한 `pub-3456727916386941` 레코드를 반환해 서버 결함은 없고 Google 재크롤 대기 상태로 판정했다. `koreainsurance365.com` 상세에서 사이트 소유권 확인 및 리뷰 요청 완료를 확인했고, `koreamedicaltour.com`은 과거 `주의 필요/가치가 별로 없는 콘텐츠` 기록과 달리 현재 AdSense 실화면에서 `준비 중`이다. 공개 WordPress REST 점검에서 다섯 사이트와 누락 후보 `kskin365.com` 모두 About/Contact/Privacy 페이지가 있고 핵심 카테고리는 1~2개이며, `kskin365.com`은 공개 글 37개·ads.txt 정상이나 AdSense 사이트 목록에는 없다. 오늘 `kfinance365.com`은 10:01 KST 발행 기록이 있어 중복 게시 대상에서 제외한다. 공개 발행 후보는 `koreainsurance365.com`, `jobkoreaglobal.com`, `studyinkorea365.com`; 의료 사이트는 정책상 공식 출처 검토 전 공개하지 않고 수동 검토 원고만 준비한다. `kskin365.com` 신규 AdSense 등록과 공개 발행은 외부 제출 직전 사용자 확인을 기다리며 아직 실행하지 않았다.
- 2026-09-29 KST — `task_id=control-auth-status-refresh-20260929`. 사용자가 CONTROL의 26위 이하 연속 번호, GSC/Site Kit 및 YouTube·SNS 인증 상태 전수 점검, 인증 상태 색상, 오늘 날짜 자동 표시와 배포를 요청했다. 로그인된 실화면에서 블로그 68행이 `1위`~`68위`로 연속 표시되고 24·25·26·27·28위가 충돌 없이 이어짐을 확인했다. Google Metrics OAuth의 GSC·AdSense 읽기 검증과 SNS 읽기 전용 probe를 재실행해 성공했고, GSC 정제 인벤토리에서 Blogspot 33/33은 `siteOwner`, Tistory는 `k-healthcare`·`k-trip365` 2개 `siteOwner`, `k-vietnam`·`k-insight-vietnam`·`huh0303` 3개 `siteUnverifiedUser`로 재확인했다. Naver 3개는 호스팅 루트에 검증 파일/메타/DNS를 넣을 권한이 없어 계속 `GSC 지원 제한`이다. 기존 화면은 별도 GSC 속성 인벤토리를 읽지 않아 Blogspot 33개를 `GSC 미연결`로 오표시했으므로 verified property와 URL Inspection의 `index_property`를 함께 읽고 `연결 / 소유권 인증 필요 / 지원 제한 / 미연결`을 구분하도록 수정했다. 연결됐지만 클릭·노출 행이 없는 경우는 `GSC 연결 · 클릭 데이터 없음`으로 표시해 연결 실패와 데이터 0/지연을 분리했다. Site Kit 읽기 전용 감사에서 WordPress 27/27개에 Site Kit 1.187.0이 활성임을 확인했고, 후속 감사가 비밀값 없이 Site Kit 연결·모듈 상태만 수집하도록 강화했다. YouTube 공개 Data API는 확인 UC ID 23/23개 정상이고 Jisoo2만 UC ID 미확인이다. 업로드 OAuth 10개 재검증은 GLOBALMUSIC·HEALING 2개 성공, STARBUCKS·MBB·KPOP·NASA·HISTORY·INVENTION·SILENT_ERA·RETRO 8개가 채널 확인 HTTP 403으로 실패해 사용자 재동의/권한 범위 갱신이 필요하다. SNS 공식 연결은 Instagram TOPIK 1개만 follower 조회 성공, TikTok TOPIK은 공개 프로필 참고값만 있으며 Facebook·Threads 및 나머지 Instagram/TikTok 계정은 페이지/IG/Threads ID·토큰 또는 username/API 인증이 없다. CONTROL은 인증·수익 미연결을 주황색, 확인된 지표와 GSC 연결을 정상색으로 표시한다. 블로그와 YouTube+SNS 두 순위 제목은 KST 서버의 `display_date`를 사용해 오늘 날짜와 요일로 자동 갱신하고, 순위 계산 기준일(`ranking_date`)은 별도 보존한다. 표적 테스트 34개와 Python 구문·diff 검사가 통과했다. 실제 OAuth 동의, 새 영구 토큰 발급, Tistory 메타태그 삽입은 사용자 로그인/권한 승인이 필요한 단계라 실행하지 않았다.
- 2026-09-29 17:56 KST — `task_id=all-blog-sns-content-20260929`. 사용자가 `blog.korea365.org`와 `sns.korea365.org`에 표시되는 모든 목적지에 채널 주제별 콘텐츠 발행을 요청했다. 시작 상태를 `REQUESTED → PLANNED`로 기록한다. 공개 페이지와 오늘 영수증을 먼저 대조해 같은 목적지·같은 날짜 중복을 건너뛰고, 검증된 무료 생성/발행 경로만 사용한다. WordPress·Blogspot은 일일 공개 발행 floor의 공개 URL 검증과 bounded dispatch를 사용한다. 뉴스룸·Tistory·Naver는 각 플랫폼의 기존 검수/로그인 정책을 유지한다. YouTube는 연결된 채널도 비공개 업로드 후 별도 공개 승인 원칙을 유지하며, SNS는 계정 ID·쓰기 권한이 검증된 목적지만 발행한다. 2026-09-29 TOPIK Instagram/Facebook 2건은 이미 공개 URL/Post ID 영수증이 있어 재발행하지 않는다. 미연결 목적지는 완료로 표시하지 않고 정확한 권한/다음 조치를 남긴다.
- 2026-09-29 KST — 같은 작업의 사용자 화면 재지적을 반영해 CONTROL의 YouTube+SNS 통합표도 측정값이 없는 행을 `—`로 두지 않고 정렬된 전체 행 순서대로 `row_number`를 부여했다. 기존 측정 기반 `rank`는 내부 데이터에 보존하되 표시 번호는 1위부터 마지막 행까지 연속이며, 따라서 화면의 25위 다음 Facebook 행은 26위, 이후 27위·28위로 이어진다.
- 2026-09-29 KST — 제목 날짜는 수집 데이터 기준일이나 서버 캐시에 기대지 않고 브라우저가 `Asia/Seoul` 기준 오늘 날짜를 직접 계산하도록 보완했다. 페이지를 처음 열 때와 5분 자동 갱신 때 블로그·YouTube+SNS 두 제목 모두 같은 한국시간 오늘 날짜와 요일을 표시한다.
- 2026-09-29 KST — 사용자 지시에 따라 CONTROL과 YouTube+SNS 상세표의 수익 칸에서 `준비 중`, `미연결`, 권한 안내 등 상태 문구와 일일 증감을 제거하고 검증된 누적 금액만 통화기호와 함께 표시하도록 바꿨다. 금액이 없으면 `—`만 표시하며 수치를 만들지 않는다. 현재 수익창출이 확인된 YouTube `서울국제대학-TOPIK센터`만 금훈장과 금색 행 테두리를 표시한다. `k-health365.com`은 기존 AdSense 올해 누적 실측값을 사용한다.
- 2026-09-29 18:17 KST — `task_id=all-blog-sns-content-20260929` 실행 결과. WordPress 25개 공개 floor run `36546781606`에서 오늘 공개 URL이 실제 확인된 곳은 `wp_kfinance365`와 `wp_jobglobal` 2개뿐이었고 나머지 23개는 `AWAITING_PUBLIC`이었다. 하위 발행 로그를 조사해 `.github/workflows/daily-network-publish.yml`에 `google-genai` 설치가 빠져 ImportError가 발생했으며 파이프 실패가 `tee`에 가려 성공으로 종료되고, `krealestate365.com` matrix 값도 `korearealestate365.com`으로 잘못된 것을 확인했다. 의존성·도메인·`pipefail`을 커밋 `e9940e0e`로 수정·push하고 `k-trip365.com` canary run `36547341372`를 실행했다. 런타임 결함은 해소됐지만 모든 허용 Gemini writer가 실패해 `WRITERS_EXHAUSTED`로 품질 게이트가 공개를 차단했으며 URL/Post ID는 생성되지 않았다. 따라서 다른 22개를 무리하게 재실행하지 않았고 WordPress 결과는 `공개 2 / 공급자 복구 필요 23`으로 기록한다.
- 2026-09-29 18:17 KST — 같은 작업의 Blogspot/뉴스룸/Tistory/SNS 결과. Blogspot은 기존 VPS와 같은 idempotency key `blogger33-daily-2026-09-29`로 단회 보충 run `36546893420`을 실행해 기존 공개 영수증 5개(`kmedical_job_center`, `koreamedicaltour1`, `koreataxlaw`, `krealestate`, `sis`)와 URL/Post ID를 확인했다. 나머지 28개는 GitHub의 Gemini key가 HTTP 400 `API key not valid`여서 생성 전에 실패했고, 일회성으로 활성화한 직접 발행 workflow는 실행 후 다시 비활성화했다. 뉴스룸 run `36547079856`/`36547085168`은 두 곳 모두 원고 생성 후 필수 GPT 이중 검수기가 unavailable이라 공개를 차단했다. Tistory 5개 plan run `36547000254`는 겉으로 success였지만 실제 `jobs=0`, `queued=0`였고 Google Sheets OAuth 부재가 5개 모두 `PLAN_REPAIR_REQUIRED` 원인이었다. 이후 이 무발행 성공 오표시를 막기 위해 planner가 failure/0-job에서 non-zero를 반환하고 plan/draft artifact를 항상 보존하도록 수정했다. Naver 3개는 같은 날 임시저장 원고가 준비돼 있으나 수동 로그인 발행 정책과 공개 직전 확인이 남아 URL/Post ID가 없다. YouTube는 23개 공개 읽기 연결과 별개로 업로드 OAuth가 GLOBALMUSIC·HEALING 2개만 유효하고 나머지 핵심 8개는 HTTP 403, 그 외 채널은 업로드 자격정보가 없어 신규 영상을 공개하지 않았다. 오늘 중복 방지를 위해 TOPIK Instagram `18138415618624378`/`https://www.instagram.com/p/Dd3VARwm1_r/` 및 Facebook `1128119143729384_122117876127292581`/`https://www.facebook.com/122117300373292581/posts/122117876127292581`은 기존 공개 영수증을 그대로 인정하고 재발행하지 않았다. 나머지 Instagram/Facebook/Threads/TikTok 목적지는 쓰기용 계정 ID·토큰/권한이 없어 발행하지 않았다. 작업을 부분 완료로 유지하며 필요한 다음 조치는 Gemini key 또는 무료 writer 복구, GPT reviewer·Google Sheets OAuth 복구, Naver 공개 직전 사람 확인, 채널별 SNS/YouTube 쓰기 OAuth 연결이다.
- 2026-09-29 21:29 KST — `task_id=social-brand-eight-publish-20260929`. 사용자가 Instagram 4개와 Threads 4개를 `Seoul TOPIK`, `English Survival`, `Japanese Survival`, `Seoul Jisoo` 구조로 정리하고 오늘 계정별 1건씩 공개하며 최종 핸들과 URL을 London Project 및 Korea365 CONTROL에 기록하도록 요청했다. 개인 비공개 `huh.chris` 계정은 범위에서 제외했다. 현재 검증된 실계정 매핑은 Instagram `sis_topik1`, `englishsurvival1`, `sis_language365`, `seoul_item365`; Threads `seoultopik`, `english_survival_1`이며 일본어·지수 Threads 프로필은 로그인 후 최종 생성/매핑이 필요하다. Threads English는 프로필명 `English Survival`, 핸들 `@english_survival_1`, 공개 게시물 `https://www.threads.com/@english_survival_1/post/Dd3v0MqkinT`를 실제 확인하여 영수증에 추가하고 `publish_connected=true`로 승격했다. Instagram TOPIK은 같은 날짜의 기존 공개 게시물 `https://www.instagram.com/p/Dd3VARwm1_r/`가 있어 중복 발행하지 않고 오늘 1건 실적으로 인정한다. 나머지 6개 공개 게시와 TOPIK Threads 핸들 변경은 각 계정 로그인 세션이 없어 대기 중이다. Instagram용 1080×1080 한국어·영어·일본어·서울 추천 카드 4종을 생성·문자 렌더 검수했고, 실제 공개 직전 사용자 확인 및 계정별 로그인 후 진행한다. CONTROL 원장에는 검증된 새 계정명·핸들·게시 영수증만 반영하고 미완료 계정을 완료로 표시하지 않는다.
- 2026-09-29 21:36 KST — 같은 작업의 CONTROL 반영과 브라우저 차단 상태. commit `d4445d33`을 `main`에 push했고 VPS deploy run `36568593925`가 성공했다. 로그인된 `https://control.korea365.org/social-accounts` 실화면에서 Instagram `Seoul TOPIK @sis_topik1`, `Japanese Survival @sis_language365`, `English Survival @englishsurvival1`, `Seoul Jisoo @seoul_item365`와 Threads `Seoul TOPIK @seoultopik`, `English Survival @english_survival_1` 및 2026-09-29 최근 발행일을 확인했다. 실제 Instagram `@sis_language365` 이름을 `Japanese Survival`로 입력하고 저장을 시도했으나 Meta가 해당 계정 비밀번호 재인증을 요구해 사용자 입력 대기 상태다. 현재 로그인된 Instagram `@englishsurvival1`의 표현 카드 게시도 업로드 창까지 열었으나 ChatGPT 브라우저 확장의 `Allow access to file URLs` 권한이 꺼져 로컬 PNG 업로드가 차단됐다. 두 화면을 handoff로 유지하며, 재인증과 파일 URL 접근 허용 후 즉시 이름·핸들 저장과 계정별 공개 게시를 계속한다. `huh.chris`는 접근하거나 변경하지 않았다.
- 2026-09-29 18:18 KST — Naver N1 `k-insight-vietnam` 글쓰기 URL을 저장된 Chrome 프로필로 다시 열어 실제 세션을 확인했으나 Naver 로그인 화면으로 이동해 세션 만료를 확인했다. 비밀번호 입력·2FA는 사용자가 직접 해야 하므로 로그인 탭을 handoff 상태로 유지했다. 로그인 완료 뒤 N1 임시저장 원고의 공개 직전 화면을 확인하고, N2/N3도 각 분리 계정으로 같은 방식으로 확인해야 한다.
- 2026-09-29 21:48 KST — `task_id=revenue-usd-display-20260929`. 사용자가 CONTROL과 YouTube+SNS의 모든 누적 수익 표시를 미국 달러로 통일하도록 요청했다. `control_home.html`과 `social_accounts.html`의 열 제목을 `누적 수익 (USD)`로 통일하고, 검증된 USD 금액만 `US$` 접두어로 표시하도록 변경했다. 과거 KRW 캐시만 남은 경우 임의 환율로 추정하지 않고 금액을 숨겨 잘못된 USD 표시를 방지한다. `tests/test_control_media_consolidation.py` 18개 통과, Python 컴파일 및 `git diff --check` 통과. Instagram 로그인 화면은 별도 Chrome 탭에 열어 사용자 직접 로그인 대기 상태로 유지했으며 비밀번호·2FA 정보는 저장하거나 기록하지 않았다.
- 2026-09-29 21:50 KST — 같은 작업을 commit `94fbf08c`로 `main`에 push했고 VPS deploy run `36570688165`가 성공했다. 로그인된 CONTROL 실화면에서 블로그와 YouTube+SNS 양쪽 열 제목이 `누적 수익 (USD)`로 표시되고 `k-health365` 누적 실측값이 `US$6.56`로 표시되는 것을 확인했다. 최근 갱신 시각은 `2026-09-29 21:50 KST`였다.
- 2026-09-29 22:18 KST — `task_id=control-unconnected-remediation-20260929`. 사용자가 Korea365 CONTROL 화면의 `미연결`·`미완결` 항목을 PM 관점에서 전수 해결하도록 요청했다. 우선 Google Metrics OAuth 검증 run `36573285484`는 성공했고, 저장소의 `data/gsc_properties.json`에는 Blogspot 33/33개가 `siteOwner`로 존재함을 재확인했다. 그러나 VPS 배포가 이 정제 GSC 인벤토리를 복사하지 않아 CONTROL이 Blogspot을 `GSC 미연결`로 오표시한 것이 직접 원인이었다. 배포 허용 목록에 `data/gsc_properties.json`을 추가하고 회귀 검사를 보강했다. SNS 읽기 전용 probe run `36573291674`는 성공해 Instagram TOPIK 1개만 공식 API 조회 성공, TikTok TOPIK은 공개 참고값, 나머지 Instagram·Facebook·Threads와 영어/언어 TikTok은 계정별 ID·토큰 또는 사용자명이 없음을 재확인했다. YouTube OAuth 검증 run `36573297193`은 GLOBALMUSIC·HEALING 2개 성공, STARBUCKS·MBB·KPOP·NASA·HISTORY·INVENTION·SILENT_ERA·RETRO 8개가 채널 확인 HTTP 403으로 실패했다. 이는 공개 Data API 연결과 별개인 쓰기 OAuth 재동의 항목이며 인증 없이 완료로 표시하지 않는다. 표적 테스트 18개, Python 구문 및 diff 검사를 통과했다. 배포와 실화면 재검증 결과는 후속 항목에 기록한다.
- 2026-09-29 22:22 KST — 같은 작업의 오표시 수정은 commit `e83af8a5`로 `main`에 push했고 VPS deploy run `36573650324`가 성공했다. 로그인된 CONTROL 실화면을 새로고침해 블로그 68행 중 `GSC 미연결`이 0개, `GSC 연결`이 35개로 표시됨을 확인했다. Blogspot 33개는 모두 `GSC 연결 · 클릭 데이터 없음`으로 정상화됐다. 남은 GSC 예외는 Naver 3개 `GSC 지원 제한`과 Tistory 3개 `GSC 소유권 인증 필요`이며, 방문자 미연결은 `k-insight-vietnam.tistory.com` 1개다. YouTube+SNS 상세 48행의 실제 연결 상태도 대조했으며, 게시/통계 쓰기 권한은 별도 OAuth·계정 로그인 문제로 남아 있다. Instagram 계정 센터에서 네 브랜드 실계정은 `englishsurvival1`, `seoul_item365`, `japanese_survival1`, `sis_topik1`, Threads 실계정은 `english_survival_1`, `seoultopik`으로 확인됐다. English Instagram 공개 이름은 `English Survival`로 저장 직전까지 준비했으나, 공개 프로필 변경은 최종 제출 전 사용자 확인을 기다린다. Instagram 카드 업로드는 Chrome의 ChatGPT 확장 `Allow access to file URLs` 권한이 꺼져 차단됐고, Threads는 로그인 화면까지 열어 handoff했다. 개인 비공개 계정은 변경하지 않았다.
- 2026-09-29 KST — `task_id=london-keyword-start-timeout-20260929`. LondonProjectGPT CONTROL에서 `HTTPConnectionPool(host='127.0.0.1', port=5678): Read timed out. (read timeout=12)`로 시작 실패가 표시된 원인을 조사했다. CONTROL은 12초 내 webhook 응답을 요구했지만 n8n의 시작·재작성·단계별 재실행 webhook 6개가 모두 전체 하위 작업 종료 후 응답하는 `lastNode` 방식이라 정상 장기 실행도 실패로 오표시되는 구조였다. 모든 webhook을 즉시 접수 응답하는 `onReceived`로 전환하고 기존 상태 파일 폴링을 실제 진행 상태의 단일 기준으로 유지했다. Agent 1은 Google News·Google Trends·Naver 수집을 병렬화했다. International Students 계열은 수집 근거에서 연도 포함 검색어를 즉시 결정하고, 그 밖의 주제는 로컬 생성을 220토큰/15초로 제한한 뒤 지연 시 실제 Google·Naver·GSC 신호로 사이트 주제별 3~6단어 검색어와 여섯 줄 근거를 결정론적으로 생성한다. 키워드는 URL·템플릿·1~2단어·7단어 이상을 거부한다. canary도 즉시 접수 후 상태 파일의 publish 완료/실패를 추적하도록 바꾸고, 자동 push 발행 대신 수동 실행만 허용했다. 표적 테스트 22개, Python/JSON/YAML 구문 및 diff 검사가 통과했다. 배포 및 `studyinkorea365` Agent 1 실측 결과는 후속 항목에 기록한다.
- 2026-09-29 22:51 KST — 같은 작업의 운영 실측. n8n 배포 run `36575675171`, `36577279548`, `36577989085`가 순차 성공했다. 첫 배포 후 CONTROL의 `studyinkorea365.blogspot.com`을 수동 모드로 실행했을 때 요청이 즉시 접수돼 과거 12초 `시작 실패`가 재발하지 않았다. 지연 후보를 추가 제거한 최종 실행 `lgpt-20260929-135121-4e8295`는 약 12초 만에 Agent 1~3이 모두 성공했고, Agent 1 검색어는 `Korea scholarship application 2026`, provider 근거는 Google/Naver/media/GSC 정책에 맞춘 여섯 줄 형식, VOLUME은 `unavailable`로 확정됐다. Agent 2는 품질 90·Gemini 3.1 Flash-Lite로 원고를 준비했고 Agent 3은 `no_image`, Agent 4는 `manual_required`로 남아 공개 URL/Post ID가 없으며 실제 글은 공개하지 않았다. 실측에서 Naver 검색 결과의 `언론사 선정/네이버 메인/구독하세요` 안내문이 기사 제목으로 섞이는 문제를 추가 발견해 해당 문구를 근거에서 제외하고 실제 제목이 없으면 `unavailable`로 남기도록 보완했다. 최종 표적 테스트 23개 통과.
- 2026-09-29 KST — `task_id=unified-blog-publish-surface-20260929`. 사용자 결정에 따라 CONTROL과 `blog.korea365.org`의 모든 블로그 `즉시발행` 버튼을 단 하나의 canonical 화면 `https://blog.korea365.org/publish`로 통일했다. 두 진입점 모두 기존의 같은 self-hosted n8n 흐름(① 주제 선정 ② 글쓰기 ③ 이미지 ④ 발행·검증)과 같은 상태/API를 사용하며 새 발행 엔진이나 별도 버전을 만들지 않는다. 사용자 화면의 `런던프로젝트GPT`, `4-Agent 운영앱` 명칭은 제거하고 `Korea365 BLOG · 즉시발행`, `n8n 통합 발행 흐름`으로 단순화했다. 과거 `/london-gpt` 주소와 CONTROL 호스트의 `/publish` 주소는 쿼리를 보존해 `https://blog.korea365.org/publish`로 302 이동시키는 호환 경로만 남겼다. BLOG 첫 화면의 상단 실행 버튼과 68개 행별 즉시발행, CONTROL의 블로그 행별 즉시발행이 모두 같은 URL 계약을 사용한다. 관련 표적 테스트 54개와 Python 구문·diff 검사가 통과했다. 배포 및 두 진입점 실화면 검증은 후속 항목에 기록한다.
- 2026-09-29 23:03 KST — 단일 발행 화면 운영 반영 완료. 통합 구현 commit `4a04e7f3`의 CONTROL 배포 run `36579119696`과 n8n 배포 run `36579119989`, canonical 호스트 강제 commit `1d1b569e`의 CONTROL 배포 run `36579694889`가 모두 성공했다. 로그인된 운영 화면에서 BLOG의 68개 행별 `즉시발행`이 `/publish`로 연결되고, CONTROL 첫 블로그 행의 `즉시발행`이 `https://blog.korea365.org/publish?site_id=wp_kfinance365&mode=auto&publish=publish`를 여는 것을 확인했다. 예전 `https://control.korea365.org/london-gpt?...`도 쿼리와 선택 블로그를 보존한 채 BLOG canonical 화면으로 이동함을 재검증했다. 이 확인 과정에서는 자동 실행 버튼을 누르지 않아 새 글은 발행하지 않았다.
- 2026-09-29 23:35 KST — `task_id=stale-wordpress-blogspot-n8n-20260929`. 사용자가 최근 공개 발행이 48시간 이상 지난 모든 WordPress·Blogspot 목적지를 같은 n8n 4단계 흐름으로 한 곳씩 공개 발행하도록 지시했다. 로그인된 BLOG 실화면의 68개 행을 KST `2026-09-29T23:34:53+09:00`에 다시 읽어 cutoff `2026-09-27T23:34:53+09:00` 이하인 WordPress 23개와 Blogspot 12개, 총 35개를 확정했다. 오늘 영수증, 공개 최신 글, 화면 조사 이후 변경 여부를 각 목적지 실행 직전에 다시 확인하고, 같은 날 성공 영수증이나 새 공개 글이 생겼으면 중복 전송하지 않는 순차 n8n 배치 manifest를 추가했다. 통합 발행 카탈로그가 WordPress 27개라고 표시하면서 실제로는 의료관광·K-POP·SIS 주소를 중복하고 `wp_khealth365`·`wp_koreanews`·`wp_seouljournal`을 누락한 결함도 발견해 `source_site_id` 기준 27개 고유 URL로 바로잡았다. 추가 사용자 지시로 CONTROL 및 SNS 상세의 표시 순서를 YouTube 다음 `Facebook → Threads → Instagram → TikTok`으로 고정했다. 로컬 검증은 카탈로그 `27/33/3/5`, manifest `23/12`, Python·JSON·YAML 구문, 관련 표적 테스트 55개와 diff 검사를 모두 통과했다. 운영 배포와 35개 실발행 URL 영수증은 후속 항목에 기록한다.
- 2026-09-29 23:52 KST — `task_id=blogger33-daily-2026-09-29`, 자동 점검. VPS `187.127.121.57`에서 `korea365-blogger33-daily.timer` enabled/active, 00:05 KST 예약 서비스 성공 종료 및 다음 00:05 KST 타이머 대기를 확인했다. `/opt/korea365/data/blogger33-schedules/2026-09-29.json`은 설정의 자동화 대상 33개와 정확히 일치하며 33개 모두 `scheduled`, 사이트·unit 중복/누락/초과 없음. 33개 transient service가 각각 한 번 시작하고 종료했다. 서비스 journal 최종 결과는 공개 성공 11개(각각 공개 URL 및 HTTP 200 영수증), 실패 22개이며 같은 서비스 내 복수 재시도 후 공개 중복은 관찰되지 않았다. 실패 키: `kcrypto365`, `kieca`, `kwellness_lab`, `jobinkorea`, `korea_life_support365`, `ktrip365`, `seouljournal`, `medicaltour`, `kvisa365`, `studyinkorea`, `koreawedding`, `kworld365_kpop`, `kinvest365`, `kskin365`, `oliveyoung`, `korea365`, `kworld365`, `kfinance365`, `kikorea`, `ksa`, `kstudy365`, `seoul_intl_school_guide`. 실패 22개 모두 Gemini HTTP 429 할당량 초과가 최종 원인(각 3회 시도); OAuth/Blogger API 오류는 관찰되지 않았다. 성공 중 `krealestate`, `koreataxlaw`, `jobkorea365`는 언어 검사 실패 뒤 성공했고 `kinsurance365`는 Gemini 503 뒤 성공했다. `/opt/korea365/artifacts/blogger-33-public-results.json`은 해당 run key이지만 마지막 `seoul_intl_school_guide` 실패 한 건만 담아 전체 감사에는 사용할 수 없다. 이 점검에서 GitHub Actions `publish-blogger-33-now.yml` 실행·재발행·선택 재시도를 하지 않았다. 같은 날 별도 n8n 순차 발행 배치가 준비 중이므로 전체 플랫폼 차원의 중복 여부는 그 배치의 공개 영수증과 따로 대조해야 한다. 다음 조치: Gemini 프로젝트별 무료 할당량과 fallback 작동 상태를 조사하고, 실패 키의 해당 날짜 publication marker·공개 URL 및 n8n 영수증을 먼저 확인한 뒤 실제 미발행 건만 선택 복구한다.
- 2026-09-30 01:00 KST — `task_id=stale-wordpress-blogspot-n8n-20260929` 운영 완료. 48시간 이상 지난 조사 대상 35개를 canonical n8n 4단계 흐름으로 순차 처리했다. 새 공개 글은 WordPress 20개와 Blogspot 8개, 총 28개이며 Blogspot 3개는 실행 직전 이미 새 공개 글이 확인돼 중복 방지로 건너뛰었다. 이 31개 공개 URL은 모두 외부 GET HTTP 200으로 재검증했다. 미발행은 K-Wellness Lab Blogspot, KIECA WordPress, KSA WordPress의 품질검사 차단 3개와 Korea Medical Tour WordPress의 의료 주제 `manual_required` 1개다. 실패를 우회해 품질 기준을 낮추거나 의료 글을 강제 공개하지 않았다. Gemini 무료 한도 429가 Agent 1을 막는 결함은 실제 Google·Naver·미디어·GSC 신호와 로컬 모델 기반의 월·연도/세부 의도 키워드 회전으로 보완했고 표적 테스트 13개가 통과했다. 최신 날짜를 포함하는 n8n 상태와 플랫폼별 배치 영수증도 preflight에 표시하도록 수정했다. 운영 보완 commit은 `46fe1c5e`, `2ca5eb9f`, `364d3cda`; 주요 실행 run은 `36584318299`, `36587036357`, `36587659537`, `36587839238`, `36591911472`, `36593485290`. 추가 사용자 지시의 SNS 표시 순서도 운영 화면에서 `YouTube → Facebook → Threads → Instagram → TikTok`으로 확인했다.
- 2026-09-30 01:24 KST — `task_id=post-publish-gsc-submit-20260930`. 사용자가 모든 공개 글 발행 뒤 Google Search Console 검색 등록 요청을 자동화하도록 지시했다. canonical n8n 발행 경로는 이미 WordPress·Blogspot의 공개 URL/Post ID 검증 직후 `london-gsc-submit.yml`을 호출하고, WordPress `sitemap_index.xml` 또는 Blogspot `sitemap.xml`을 Search Console Sitemaps API로 제출한 뒤 `queued/submitted/failed` 영수증을 화면에 표시하도록 연결돼 있었다. 직전 28개 실발행의 제출 run을 전수 대조한 결과 19개 성공, 실패 9개는 GSC 서비스 계정 속성 권한 없음 5개(`jobinkorea365.blogspot.com`, `kfinance365.blogspot.com`, `ki-korea.blogspot.com`, `oliveyoungkorea.blogspot.com`, `kstudy365.blogspot.com`), 일시 HTTP 302 3개, 네트워크 장애 1개였다. commit `a0196068`에서 공개 URL·사이트맵·멱등 Search Console 호출에 연결 오류/429/5xx 최대 3회 재시도를 추가하고, 공개 URL의 일시 301/302/307/308도 재확인하도록 보완했다. 이 재시도는 WordPress/Blogger 발행을 다시 호출하지 않아 글 중복을 만들지 않는다. 통합 발행 화면의 4단계 명칭도 `발행·검증·검색 등록`으로 명시했다. 표적 테스트 13개와 Python 구문·diff 검사가 통과했다. 일반 글에는 정책상 제한된 Indexing API를 쓰지 않고 사이트맵 제출만 사용하며, 제출은 크롤링 힌트이지 색인 완료 보장이 아니다. 위 5개 Blogspot은 서비스 계정이 해당 Search Console 속성 권한을 얻기 전까지 실패 영수증으로 투명하게 남는다.
- 2026-09-30 01:31 KST — 같은 작업의 운영 반영과 제출 복구. commit `d5a35370`까지 `main` push했고 CONTROL 배포 run `36597975342`가 성공했다. 전날 네트워크 오류였던 K‑Visa 글은 글을 다시 발행하지 않고 GSC 단계만 run `36598110731`로 재실행해 `sc-domain:k-visa365.com`의 `https://k-visa365.com/sitemap_index.xml` 제출과 `lastSubmitted=2026-09-29T16:29:56.712Z`를 확인했다. 전날 HTTP 302였던 Blogspot 3건도 페이지 재검증은 통과했으나 제출 권한 단계에서 서비스 계정 미등록으로 확정됐다(run `36598232178`, `36598237257`, `36598241854`). 따라서 직전 28개 공개 글 기준 최종 GSC 제출 성공은 20개, 서비스 계정 속성 권한이 필요한 Blogspot은 8개(`jobinkorea365`, `kfinance365`, `ki-korea`, `oliveyoungkorea`, `kstudy365`, `korea365guide`, `koreainvest365`, `k-trip365`)다. 이 8개도 매 발행 후 제출을 시도하고 실패 영수증을 남기지만, Search Console에서 `gsc-api@gen-lang-client-0252428095.iam.gserviceaccount.com`에 속성 사용자 권한을 부여하기 전에는 성공 처리하지 않는다.
- 2026-09-30 02:13 KST — `task_id=youtube-sns-one-each-20260930`. 사용자가 YouTube·SNS 전체에 오늘 한 건씩 발행하도록 요청했다. 실제 쓰기 권한을 재검증한 뒤 공개 게시 가능한 TOPIK Meta 두 계정에 새 표현 카드(`오늘의 한국어 / 괜찮아요 = It's okay / 정말요? = Really?`)를 발행했다. Instagram `Seoul TOPIK @sis_topik1`은 post ID `18112310048029965`, URL `https://www.instagram.com/p/Dd4NQ-aGPEm/`; Facebook `서울국제대학 SIS - TOPIK Center`는 post ID `1128119143729384_122117955243292581`, URL `https://www.facebook.com/122117300373292581/posts/122117955243292581`이며 두 영수증은 commit `2b5d3a53`의 `data/social_publication_receipts.json`에 저장했다. TikTok TOPIK은 공개 프로필 읽기만 가능하고 게시 토큰이 없으며, 나머지 Instagram·Facebook·Threads·TikTok 브랜드 계정도 계정별 공식 쓰기 ID/토큰이 없어 완료로 표시하거나 다른 계정 토큰을 전용하지 않았다. 개인 비공개 `huh.chris`는 접근·변경하지 않았다. YouTube 10개 업로드 프로필 감사 run `36598685902`에서 GLOBALMUSIC·HEALING 2개만 인증 성공, 나머지 8개는 HTTP 403이었다. VPS 작업자에는 Google API 모듈과 Sheets OAuth 전달이 빠져 있어 제작 전 실패했으나 repair run `36600890924`로 복구했고, 중복 없는 일정 항목을 준비했다. `힐링카페` job `vps-1790700970-02e7183a7f`는 168분 rain 영상 ID `hebod9gD6Tw`를 채널 `UC7yEsLM-HoXudngrD-4FIqg`에 PRIVATE로 업로드·검증 완료했고 Studio URL은 `https://studio.youtube.com/video/hebod9gD6Tw/edit`다. 자동 시스템의 private-first 잠금 때문에 공개 전환은 하지 않았다. `카페 로맨틱` job `vps-1790700967-82ee2ae09a`는 `WAITING_FRESH_COMPOSITIONS`로 실패했다. 소유자 정책상 새 자작곡이 필요하고 Drive 기존 음원 재사용이 금지되어 우회하지 않았다. 오늘 결과는 공개 SNS 2건, 검수용 YouTube 비공개 업로드 1건, 명시적 콘텐츠 선행조건 차단 1건이며, 나머지는 쓰기 OAuth 미연결 상태로 기록한다.
- 2026-09-30 21:46 KST — `task_id=youtube-full-workflow-repair-20260930`. 사용자가 YouTube 전체 채널과 콘텐츠 워크플로우를 재점검하고, Healing 반복 썸네일을 모두 다르게 만들며, History/World History를 매일 올리도록 요청했다. 23개 master identity와 공개 Data API 스냅샷을 대조해 23/23 읽기 연결 및 각 채널의 기존 공개 영상 수를 확인했으나, 실제 자동 제작·업로드 registry는 playlist/knowledge 10개만 포함한다. 업로드 OAuth preflight run `36689192200`은 GLOBALMUSIC·HEALING만 성공하고 STARBUCKS·MBB·KPOP·NASA·HISTORY·INVENTION·SILENT_ERA·RETRO 8개가 HTTP 403이었다. Healing은 비/계곡별 한 소스와 고정 3초 프레임을 사용해 썸네일이 반복되는 직접 원인을 확인해, 라이선스 확인 Pexels 소스 풀 8개·최근 3개 소스 회피·최근 50개 `(source, frame)` 이력 회피로 교체했다. History cadence를 KST 매일 1개 PRIVATE로 registry·14일 달력·일일 planner·legacy planner·문서·테스트 전부에 반영하고 썸네일 날짜는 실행일이 아닌 달력 episode date로 고정했다. n8n 수동 경로도 canonical calendar scheduler로 통일했으며 배포 시 legacy weekly timer는 비활성화된다. 오늘 History에는 이미 공개 영상 4개가 확인되어 중복 업로드를 추가하지 않는다. 운영 배포·서버 감사 결과는 후속 항목에 기록한다.
- 2026-09-30 22:38 KST — 같은 `task_id=youtube-full-workflow-repair-20260930`의 운영 완료. 실서버의 이전 로컬 YouTube 서비스가 암호화 `/etc/korea365/youtube-runtime.json` 로더를 사용한다는 차이를 재확인해, source-controlled worker/scheduler를 root + `/etc/korea365/control.env` + `scripts/run_youtube_vps.py` 단일 계약으로 맞추고 배포 run `36718788546`, `36719127744`, `36719748891`, `36722788462`로 반영했다. 최종 감사 run `36723082180`은 canonical worker `active/running`, scheduler `active`, legacy weekly timer `inactive`, restart 0, pending/running 0을 확인했다. 사용자 재요청에 따른 명시적 단회 추가 제작 job `vps-1790774018-32a676f7d2`는 `Forest stream and morning birds`, 86분 creek 영상으로 완료됐고 video ID `ovyZB4ViD4s`, Studio URL `https://studio.youtube.com/video/ovyZB4ViD4s/edit`, 채널 `UC7yEsLM-HoXudngrD-4FIqg`, privacy `private`를 검증했다. 새 썸네일 이력은 Pexels source `7067022`, frame second `6`이며 기존 고정 source/frame `(18132437, 3)`과 다르다. 99% 마지막 요청 정체를 재발 방지하기 위해 180초 네트워크 제한과 동일 job ID 재개 도구를 추가했다. History 신규 업로드는 오늘 이미 공개본 4개가 있어 중복 방지로 실행하지 않았으며, 내일부터 달력 날짜 기반 일일 PRIVATE 제작 대상이다. 나머지 핵심 8개는 preflight HTTP 403 쓰기 OAuth, language/health/shopping 13개는 canonical 업로드 executor/credential 미구축 상태라 완료로 오표시하지 않는다.
- 2026-09-30 23:39 KST — `task_id=youtube-immediate-public-policy-20260930`. 사용자가 YouTube 워크플로우를 비공개 검수 단계 없이 바로 공개하도록 명시적으로 변경 승인했다. 핵심 Playlist+Knowledge 10채널의 registry·workflow contract·schedule·owner lock을 `public`으로 통일하고, 업로드 전 OAuth 채널 ID 검증과 업로드 후 exact channel ID + `privacyStatus=public` 재검증은 유지했다. 동일 영상 재업로드 없이 기존 영상의 공개 상태만 멱등 변경하는 `youtube-publish-existing-now.yml`과 `youtube_set_privacy.py`를 추가했다. 공개 전환 실패 시 새 영상을 다시 업로드하지 않으며 실패 영수증을 남긴다. CONTROL/SNS 화면 문구와 달력 결과도 `공개완료` 및 실제 watch URL을 사용하도록 수정했다. 로컬 Python/JSON/YAML 구문 검사, workflow/room 정책 검사 중 YouTube 항목, 표적 테스트 65개와 staged semantic diff 검사를 통과했다. 기존 `ovyZB4ViD4s` 공개 전환 및 운영 배포 영수증은 후속 항목에 기록한다.
- 2026-09-30 23:57 KST — 같은 `task_id=youtube-immediate-public-policy-20260930` 운영 완료. commit `1a79c53a`를 `main`에 push했고 VPS deploy run `36732615827`이 성공했다. 기존 힐링 영상은 새 업로드 없이 release run `36732878107`로 전환했다. API 영수증: video ID `ovyZB4ViD4s`, channel key `healing`, exact channel ID `UC7yEsLM-HoXudngrD-4FIqg`, privacy `private → public`, public URL `https://youtu.be/ovyZB4ViD4s`, 과거 비공개 검수 문구 description 정리 `true`, calendar row `ROLL-F1AB713CE7`을 `공개완료`로 갱신했다. 외부 watch URL은 HTTP 200으로 재확인했다. 최종 VPS audit run `36733030614`은 canonical worker `active/running`, scheduler `active`, legacy timer `inactive`, restart 0, pending/running 0을 확인했다. 현재 쓰기 OAuth가 검증된 `globalmusic`·`healing`은 이후 제작물에 즉시 공개 정책이 실제 적용된다. 나머지 핵심 8채널은 기존 HTTP 403 OAuth 권한 문제 때문에 아직 공개 실행이 불가능하며 성공으로 오표시하지 않는다. language/health/shopping 13채널도 canonical executor/credential 구축 전까지는 실행 대상이 아니다.
- 2026-09-30 23:58 KST — `task_id=blogger33-daily-2026-09-30`, 자동 점검. VPS `187.127.121.57`에서 `korea365-blogger33-daily.timer` enabled/active, 00:05 KST 예약 서비스 성공 종료(Exit 0), 다음 00:05 KST 대기를 확인했다. `/opt/korea365/data/blogger33-schedules/2026-09-30.json`은 설정의 자동화 대상 33개와 정확히 일치하며 33개 모두 `scheduled`, 사이트·unit 중복/누락/초과 없음. 33개 transient service가 각각 한 번 시작하고 종료했다. 서비스 journal의 최종 결과는 공개 성공 14개(각각 공개 URL 및 HTTP 200 영수증), 실패 19개다. 실패 키: `studyinkorea`, `khealth365`, `koreanews`, `kinvest365`, `seoul_intl_school_guide`, `koreamedicaltour1`, `sis`, `koreataxlaw`, `kworld365`, `koreawedding`, `kieca`, `seouljournal`, `kvisa365`, `kmedical_job_center`, `jobkorea365`, `jobglobal`, `korea365`, `oliveyoung`, `kinsurance365`. 실패 19개 모두 Gemini HTTP 429 할당량 초과가 최종 원인(각 3회 시도)이며, 이 스케줄러의 공개 중복이나 OAuth/Blogger API 오류는 관찰되지 않았다. `/opt/korea365/artifacts/blogger-33-public-results.json`은 당일 run key이지만 마지막 `kinsurance365` 실패 한 건만 담아 전체 감사에는 사용할 수 없다. 이번 점검에서 GitHub Actions `publish-blogger-33-now.yml` 실행·재발행·선택 재시도는 하지 않았다. 별도 n8n 발행과의 전체 플랫폼 중복 여부는 n8n 영수증 및 publication marker 대조가 필요하다. 다음 조치: Gemini 무료 할당량과 fallback 작동 상태를 확인하고, 실패 키의 해당 날짜 publication marker·공개 URL·n8n 영수증을 먼저 확인한 뒤 실제 미발행 건만 선택 복구한다.
- 2026-10-01 00:32 KST — `task_id=naver-homefeed-setup-20261001`. 사용자가 세 네이버 블로그 중 홈판형 자동 운영 계정을 선정하고 제목·본문·이미지 준비부터 직접 발행까지 매일 책임 운영하도록 지시했다. 생활·정책·맛집·쇼핑을 폭넓게 다루면서 금융·건강 오정보 위험이 상대적으로 낮은 `생활의정석`(`naver_n3`, blogId `sky-only`, Chrome 계정 `huh4`)을 유일한 활성 네이버 운영 계정으로 선정했고 `부의정석`·`헬스의정석`은 삭제하지 않고 대기 상태로 유지했다. 하루 1~5건, 최소 10분 간격, 공식 출처·중복·자연스러운 한국어·저작권 안전 이미지·제휴 고지 품질 게이트를 `config/naver_homefeed_automation.json`과 기존 room/schedule/catalog에 반영했다. 기존 로컬 어댑터는 draft 모드에서 에디터 입력만 하고 성공처럼 보이던 결함이 있어 실제 `저장` 클릭과 `임시저장이 완료되었습니다` 확인이 있어야 `draft_saved`가 되도록 수정했다. Chrome 로그인 상태에서 첫 글 `2026년 10월 양육비 선지급, 소득기준 폐지 전에 꼭 확인할 것`을 성평등가족부·양육비이행관리원 공식 자료로 교차 확인하고, 자체 생성 이미지와 함께 생활의정석 편집기에 입력했다. 명시적 저장 완료 문구와 임시저장 수 114→115를 확인했다. 현재 상태는 임시저장이고 공개 URL은 아직 없으므로 발행 완료로 기록하지 않는다. 반복 운영 heartbeat `생활의정석 하루 5회 운영`(automation ID `5-2`)을 활성화했다. JSON 검사와 네이버/멀티플랫폼 표적 테스트 7개가 통과했다. 상세 영수증: `docs/NAVER_HOMEFEED_OPERATIONS_2026-10-01.md`.
- 2026-10-01 KST — 같은 `task_id=naver-homefeed-setup-20261001` 공개 발행 완료. 사용자가 `생활의정석 로그인했다`고 확인한 뒤 준비된 원고의 Naver 발행 설정에서 카테고리 `[정부지원금]`, 전체공개, 검색허용, 현재 발행을 확인하고 공개했다. 네이버가 logNo `224427681159`와 PostView를 반환했으며 화면에서 정확한 제목·본문·출처 링크·태그·`방금 전` 표시를 확인했다. 공개 URL은 `https://blog.naver.com/sky-only/224427681159`이다. 외부 점검에서 데스크톱·모바일 주소가 모두 HTTP 200을 반환하고 모바일 본문에서 정확한 제목을 확인했다. 이 글은 임시저장 상태에서 공개로 한 번 전환했으며 중복 게시하지 않았다.
- 2026-10-01 KST — `task_id=site-health-guardian-20261001`. 사용자가 WP 27(일반 25+뉴스 2)·Blogger 33 전체를 대상으로 Rank Math·Site Kit·색인 상태를 정기 점검하고 문제가 있으면 자동으로 최선 상태로 복구하는 프로그램을 GitHub에서 이틀에 한 번 돌리도록 지시했다. `scripts/site_health_guardian.py`와 `.github/workflows/site-health-guardian.yml`(cron `17 21 */2 * *` = 06:17 KST)을 추가했다. 점검: 홈 200, robots 전체차단, 메타/헤더 noindex, 사이트맵, ads.txt, 발행 정체(4일), 중복 제목, Rank Math/Site Kit 플러그인·Site Kit 연결, GSC 사이트맵 상태·28일 클릭/노출. 자동수정은 안전 항목만: 시간이 지난 예약글 발행, Rank Math 활성화, GSC 사이트맵 재제출, IndexNow 핑. 삭제·비공개 전환·Site Kit 재설정은 자동 실행하지 않고 리포트 `manual_actions`로만 남긴다. 유료 API 호출 없음. 리포트는 실행마다 `docs/site-health/latest.md|json`에 커밋된다. 단위 테스트 4개 통과. 아직 미검증: 실제 Actions 실행(시크릿 포함) 결과 — 첫 workflow_dispatch 실행 후 확인 필요. 같은 날 k-health365.com 진단 결과: robots/사이트맵/noindex 정상, Site Kit↔Search Console 연결 오류(`Unable to retrieve site connection`), 중복 제목 70개(28그룹), 1,500자 미만 얇은 글 5개.
- 2026-10-01 01:40 KST — `task_id=naver-monthly-search-growth-20261001`, `correlation_id=naver-three-accounts-growth-v1`. 사용자가 N1·N2를 하루 3~4건, N3를 하루 8~10건으로 높이고 국가지원금·보조금·기차·공항버스 등 월별 반복 검색 의도와 당일 뉴스 수요를 결합하도록 지시했다. Naver DataLab 공식 검색어트렌드, Naver Search Advisor 중복/RSS·사이트맵 지침, Google Indexing API 공식 제한을 확인했다. 일반 블로그 글에 Indexing API를 사용하지 않고, 소유권이 확인된 Search Console 속성만 사용하며 Naver 공개 URL과 검색 노출을 별도로 확인하는 경계를 확정했다. `config/naver_monthly_keyword_calendar.json`에 1~12월 후보와 공식 링크를 추가하고, `scripts/naver_monthly_keyword_planner.py`가 계정별 3~4/3~4/8~10건, 비정각, 180/180/75분 간격, 같은 날 핵심 검색 의도 중복 금지 계획을 생성하도록 구현했다. 2026-10-01 계획은 N1 3건, N2 3건, N3 9건으로 저장했으며 모두 `RESEARCH_REQUIRED`이고 공개 영수증은 아직 없다. 자동화 `5-2`는 07:37~23:37 매시간 점검과 월별·당일 조사 기준으로 갱신했다. 공개 발행은 정확한 계정 로그인과 목적지 확인 뒤 진행하며 비밀번호는 기록하지 않았다.
- 2026-10-01 01:45 KST — 같은 작업의 N1 브라우저 인증 상태. 별도 Edge 세션에서 `k-insight-vietnam` 글쓰기 목적지로 진입한 뒤 Naver가 `아이디 보호조치 해제하기` 화면으로 전환했고 새 비밀번호와 확인 입력을 요구했다. 비밀번호 변경은 사용자 전용 보안 단계라 자동 입력·제출하지 않고 화면을 handoff 상태로 유지했다. N1의 오늘 계획 3건은 아직 공개되지 않았으며, 사용자가 보호조치를 완료한 뒤 정확한 blogId 편집기와 최근 글을 다시 확인하는 것이 다음 행동이다.
- 2026-10-01 KST — `task_id=khealth365-index-20261001`. k-health365.com 색인 조사: 사이트맵 323 중 40개가 301 리다이렉트 글(사이트맵에 잔존), GSC 색인은 홈 1개. Site Kit 초기화 실행(성공), 재연결은 사용자 구글 로그인 대기. 40개 noindex 일괄 적용은 권한 분류기가 차단해 미실행. 이전 세션 보고의 "중복 글 70개/페이지 580KB"는 오진/측정오류로 정정. 상세: `docs/KHEALTH365_INDEX_FINDINGS_2026-10-01.md`.
- 2026-10-01 KST — `task_id=naver-morning-trend-wake-20261001`, `correlation_id=naver-three-accounts-growth-v2`. 사용자가 PC 절전 상태 자동 깨우기, 매일 08:00 전 네이버 당일 인기 검색 의도 조사, 월별 후보 100개 사전 준비를 지시했다. Windows 작업 `Korea365_오전운영_깨우기`를 매일 06:55 KST, `WakeToRun=true`, `StartWhenAvailable=true`로 등록하고 시스템의 AC/DC 절전 해제 타이머를 허용했다. 기존 `Tistory5개_일일자동발행`도 `WakeToRun=true`와 배터리 실행 허용으로 갱신했다. 이 설정은 절전 상태만 깨우며 완전 종료된 PC의 전원 부팅은 보장하지 않는다. Codex 자동화 `5-2`는 07:07~23:07 매시간으로 갱신했고 첫 실행이 07:50 전 30개 당일 후보·근거를 저장하며 발행은 08:17 이후에만 시작하도록 변경했다. `config/naver_monthly_keyword_100.json`에 2026년 1~12월 각각 정확히 100개, 총 1,200개의 연구 대기 후보를 생성했다. 정치·영화·스포츠·군사·지뢰·지원금·지역 교통은 같은 날 Naver DataLab/News·검색 의도·공식 원문이 확인될 때만 사용하고 절대 검색량을 만들지 않는다. 2026-10-02 계획은 N1 4건, N2 4건, N3 9건, 총 17건으로 저장했으며 시각은 08:28~23:03이고 전부 `RESEARCH_REQUIRED`다. 표적 테스트 4개 통과, 월별 100개·중복 없음·시간 간격을 검증했다. N1 보호조치와 N2 별도 로그인은 계속 실제 공개 발행 차단 조건이다.

## sitekit-fleet-audit-20261001
- 2026-10-01 KST, Claude (Acting audit). Guardian read-only run (fix OFF) over 27 WP sites: Site Kit 1.187.0 + Rank Math active on 27/27.
- Site Kit connected/setup_completed: 25/27. NOT connected: koreacrypto365.com, kskin365.com (Google login required; no auto-fix).
- Evidence: docs/site-health/latest.json (commit ca46d2a). Unverified: per-module (Search Console/AdSense/Analytics) connection on the 25; AdSense snippet present on all 27 (adsense_tag=true).
- Next: user re-links the 2 sites; then per-module check.
- 2026-10-01 02:55 KST — `task_id=blogger33-fallback-schedule-repair-20261001`. 사용자 지적에 따라 3일 연속 Gemini 429의 코드 원인을 확인했다. 무료 fallback PR #130은 `main` 미병합이었고, 운영 runner는 단일 2.5 Flash-Lite만 3회 재시도했다. 무료 프로젝트 키로 3.5 Flash-Lite·3.1 Flash-Lite·2.5 Flash-Lite 각 짧은 비발행 호출이 HTTP 200/STOP임을 확인했다. 일일 발행기를 서버 보관 무료 프로젝트의 3모델 순차 fallback으로 연결하고 429 모델별 1시간 쿨다운, 5xx 다음 모델 전환, 동일 429 재시도 제거를 구현했다. 예약 창을 KST 06:10–23:20에서 00:20–23:30으로 넓혔다. publication marker 조회는 유지한다. 로컬 표적 테스트 5개·Python 컴파일·diff 검사 통과. 외부 공개 재시도는 하지 않았다. 세 모델 모두 동일 Google 프로젝트이므로 33건 성공 보증은 없으며 상세 운영 제한은 `docs/BLOGGER33_THREE_FREE_WRITER_AND_SCHEDULE_2026-10-01.md`에 기록했다. 배포/실행 검증은 후속 항목에 기록한다.
- 2026-10-01 02:56 KST — 사용자 운영 원칙: 일상 운영은 ChatGPT 중심으로 실행하고 코드 수정 등 꼭 필요한 경우에만 Codex를 사용해 토큰 사용을 줄인다. 서버의 무인 발행은 ChatGPT 대화 구독 자체가 API 호출로 제공되는 것과 별개이므로 무료/유료 API 상태를 혼동하지 않는다. 같은 요청에서 23개 YouTube 채널(플레이리스트 5, 지식 5, 언어 10, 헬스 2, 쇼핑 `Seoul_Jisoo1` 1)의 워크플로를 채널별로 점검하고 오늘 각 1건 공개를 지시했다. `task_id=youtube-23-daily-public-20261001`. 기존 공개 영수증과 정확한 UC ID·쓰기 OAuth를 먼저 대조하며 중복 업로드하지 않는다. 실제 실행·차단 결과는 후속 항목에 기록한다.
- 2026-10-01 03:10 KST — Blogspot fallback PR #162를 `main` merge commit `20e441e1`로 병합하고 GitHub fetch-back 확인. VPS deploy run `36755507754` 성공, VPS HEAD도 `20e441e1`, 변경한 네 script에 Git 수정 없음, Python 컴파일 통과, 타이머 enabled/active. 10월 1일 예약표는 배포 전 00:05에 이미 생성돼 기존 06:28–23:05 창이며 33개 고유 대상이다. 새로운 00:20–23:30 창은 다음 예약일에 적용된다. 실제 장문 발행 성공 여부는 오늘 첫 service 이후 검증 필요.
- 2026-10-01 03:12 KST — `task_id=youtube-23-daily-public-20261001` 읽기 감사. YouTube Data API로 locked UC ID 23개 전부 확인: 힐링은 오늘 공개 3건 `hebod9gD6Tw`, `XRw2wVQYLeY`, `S8gOupjlv_w`; 중복 방지로 추가 작업 없음. 다른 22개는 최근 5개 공개 목록에 오늘 공개 없음. VPS canonical worker/scheduler active이나 registry는 playlist/knowledge 10개만 포함하고 History 외 cadence는 2–3일이다. 최근 OAuth preflight run `36689192200`은 globalmusic/healing만 성공, 나머지 8개는 `channels.list(mine=true)` HTTP 403. globalmusic의 오늘 row `ROLL-98B83AF791`은 과거 worker가 새 자작곡 부재 `WAITING_FRESH_COMPOSITIONS`로 업로드 전 실패했고 공개 URL 없음. 언어 10·건강 2·쇼핑 1은 canonical executor 밖이며 건강 EN/JP 토큰 이름은 있어 exact-UC 읽기 전용 preflight를 추가했다. 채널별 상세와 활성화 조건은 `docs/YOUTUBE_23_DAILY_READINESS_2026-10-01.md`; 차단을 우회해 공개 업로드하지 않았다.
- 2026-10-01 03:18 KST — YouTube 권한 진단 정정: 핵심 8채널 VPS refresh token은 모두 갱신됐으며 scope는 `youtube.upload` 하나뿐이다. `channels.list(mine=true)`의 HTTP 403 사유는 모두 `insufficientPermissions`; 따라서 업로드 기능 자체가 없다는 증거가 아니라 업로드 전 정확한 채널 ID 검증 권한이 없다는 뜻이다. 건강 EN/JP GitHub 토큰의 읽기 preflight run `36757036544`도 양쪽 `mine=true` HTTP 403으로 실패했다. 사용자 지시대로 임의 채널에 업로드하지 않고, 정확한 대상 확인이 가능한 read/identity scope를 추가한 채널별 OAuth 재인증이 필요하다. 검증 결과를 PR #163 이후 문서 보완에 기록한다.

## revenue-daily-plan-20261001
- 2026-10-01 KST, Claude. 수익 극대화 일일 운영 계획 문서화, guardian에 주간 추이(7d vs prev 7d) 추가. 근거: docs/REVENUE_MAXIMIZATION_DAILY_PLAN_2026-10-01.md. 미검증: 주간 추이 실제 실행 결과, noindex 40개, 글 보강.
- 2026-10-01 03:27 KST — `task_id=youtube-23-daily-public-20261001` 사용자 25행 채널 명단 재확인. 기존 잠금 마스터는 실제 운영 대상 23개 UC ID를 이미 보유한다. 추가 쇼핑 슬롯 2개는 ID·핸들이 없으므로 발행 대상에서 제외하고, SIS-Language Center도 별도 보조 계정으로 둔다. 일본어 @seoul_japanese1, TOPIK·헬스 2개·Seoul_Jisoo1 UC ID 등은 잠금 마스터 값을 사용한다. 사용 금지 5개 레거시 키는 실행기에서 제외되어 있으며 GitHub repo secret 이름 98개 확인 결과 해당 5개 refresh-token 시크릿은 현재 없다. KPOP OAuth에서 잠금 별칭인 첫 번째 Studio_K3를 선택했으나 Google 미인증 앱 경고가 떠 사용자에게 화면을 넘겼다. 경고 우회·토큰 저장·영상 공개는 미실행. 자세한 대조는 `docs/YOUTUBE_23_DAILY_READINESS_2026-10-01.md`.
- 2026-10-01 03:29 KST — 사용자 지시로 바탕화면 `OneDrive/Desktop/음악원본`과 GitHub 플리 제작기를 대조했다. 루트 오디오 692개(691 MP3·1 WAV), Suno 제작 태그 633개, 출처 태그 없는 파일 59개, 장르 태그 0개, 길이 23~479초다. 483개 파일명에 중복처럼 보이는 접미사가 있다. 사용자는 이 곡들을 모두 유료 Suno 플랜에서 다운로드했으며 사용 가능하다고 확인했다. 따라서 구 2026-09-07 신규 Lyria 전용 운영 결정을 이 소유자 로컬 원본에 한해 갱신한다. 기존 20곡/60.4분 검수 세트와 데스크톱 SHA-256 일치는 파일 5개뿐이어서 기존 Drive 목록을 로컬 소스라고 가정할 수 없다. 현재 production 코드는 globalmusic/kpop을 `WAITING_FRESH_COMPOSITIONS`로 차단하므로 오늘 실패 row를 재실행하지 않았다. 무료 작곡 경로는 Gemini 앱 Lyria 3.5, ProducerAI, ElevenMusic v2.5 등을 공식 문서로 조사했으나 Gemini Lyria API 무료 등급 없음, Suno Free 상업 이용 불가, Udio 다운로드 중지, YouTube Dream Track은 Shorts 내부용, Grok은 독립 음악 생성 확인 불가다. 분류·권리·해시·장르·길이·썸네일/UC ID 검증 뒤 제작한다. 상세와 출처: `docs/PLAYLIST_LOCAL_MUSIC_AND_FREE_TOOLS_2026-10-01.md`.

## publish-retry-wrapper-20261001
- 2026-10-01 KST, Claude. scripts/retry_run.py 추가(타임아웃+3회 재시도), daily-network-publish.yml의 autopost_current 호출에 적용. 로컬 단위 시험(실패/타임아웃 exit code)만 확인, 실제 Actions 실행은 미검증. 모델 폴백은 autopost_current의 GPT-5 mini 고정 정책 때문에 미적용.

## writer-free-fallback-wired-20261001
- 2026-10-01 KST, Claude. 원인: daily-network-publish.yml에 GEMINI_API_KEY/LONDON_WRITER_MODEL 미전달 → 엔진의 무료 Gemini 폴백 체인(economy_text.py)이 이 워크플로에서 작동 불가. 수정: 두 env 전달. tests/test_economy_text_fallback.py 2개 통과(3번째 모델 폴백, 전체 실패 시 WRITERS_EXHAUSTED). 미검증: 실제 Actions 실행·GEMINI_API_KEY 시크릿의 무료티어 여부.
- 2026-10-01 03:42 KST — `task_id=youtube-23-daily-public-20261001` 시크릿 범위 누락 정정. 앞선 repo secret 98개 검사만으로 사용 금지 5개가 모두 없다고 기록한 것은 잘못이다. GitHub의 7개 Actions environment까지 재검사한 결과 `youtube-channels` 환경에 `YOUTUBE_OAUTH_REFRESH_TOKEN_SCIENCE_FACTS_TIMES`, `...MYTH_LEGEND_TIMES`, `...CLASSIC_READS_TIMES` 3개가 여전히 있다. `CLASSICAL_JOURNAL`, `AMERICAN_ARCHIVE_TIMES`는 repo 및 모든 환경에서 없다. 시크릿 값은 읽지 않았고 삭제도 하지 않았다. GitHub 웹 시크릿 설정은 현재 Chrome 세션이 로그아웃돼 404였으므로 인증된 GitHub CLI/API로 이름을 직접 확인했다. French/Portuguese/Vietnamese Survival은 각각 잠금 UC ID의 공식 언어 채널이며 YouTube `/channel/<ID>` 직접 페이지에서도 명칭을 확인했다. 추가 쇼핑 2개는 별도 슬롯으로, 기존 Jisoo2/@sis_languagecenter는 공개 페이지 404·UC ID 미확인, 다른 한 슬롯도 ID 미확인이다. 운영 23개에는 포함하지 않고 발행하지 않는다. 사용 금지 5개 토큰은 계속 절대 사용하지 않으며 남은 3개 환경 시크릿은 소유자가 GitHub 설정에서 삭제해야 한다. 잠금 config와 `docs/YOUTUBE_23_DAILY_READINESS_2026-10-01.md` 정정.
- 2026-10-01 03:49 KST — `task_id=playlist-owner-library-20261001`. 사용자 유료 Suno `음악원본` 승인에 따라 `scripts/playlist_owner_library.py`와 `youtube_playlist_maker.py`의 명시적 `PLAYLIST_MUSIC_SOURCE=owner_local` 입력을 추가했다. 비공개 manifest의 채널·검수 장르·상업 이용 근거·SHA-256·파일 경로·재생시간을 검증하고 같은 해시 중복 없이 순서를 섞어 50~70분을 선택한다. Cafe Romantic은 최종 사용자 정정에 따라 프랑스어/일본어 곡 수를 같게 유지한다. 실제 선택 목록은 작업 디렉터리에 기록한다. 기본 경로는 기존 그대로이고, 장르가 검수된 비공개 목록과 오디오 파일을 VPS에 안전하게 옮기기 전에는 새 모드를 켜거나 오늘 실패 row를 재실행하지 않는다. 표적 테스트 및 Python 컴파일 통과. 썸네일/공개 영수증은 아직 없다. 설명: `docs/PLAYLIST_LOCAL_MUSIC_AND_FREE_TOOLS_2026-10-01.md`.
- 2026-10-01 03:55 KST — `task_id=youtube-knowledge-health-social-correction-20261001`. 지식 대상 5개는 NASA_XFILES/HISTORY_TV_TODAY/INVENTION_STORY1/SILENT_ERA_FILM/RETRO_USA1이며, History는 KST 당일 월일에 일어난 검증된 역사 사건 2개를 연도 내림차순으로 다룬다. `pick_knowledge_topic.py`의 선택 수 8→2와 `history_episode_contract.py`의 검수 수 정확히 2로 변경했다. 건강 최종 대상은 Health_Clinic_Japan 일본어와 Health Clinic USA 영어; 앞선 Korea 언급은 같은 세션에 사용자가 USA로 정정했다. 미국 Bob & Brad 자체 사이트는 500만+ 구독자, 일본 予防医学ch는 KADOKAWA 2026-07 기준 108만+ 구독자/누적 2억 조회를 확인했다. 개별 50만+ 조회 영상은 아직 직접 확인하지 못했다. 두 채널용 시니어 포맷·원출처·원본 썸네일 기준은 `docs/HEALTH_CLINIC_JP_USA_SENIOR_FORMAT_2026-10-01.md`. 기존 Health Clinic 영상기는 단일 이미지 재사용 구조이며 실제 도입 영상이 없으므로 새 포맷의 완성/발행을 주장하지 않는다.
- 2026-10-01 03:57 KST — `task_id=sns-active-instagram-four-20261001`. 사용자가 인스타그램 최종 운영 계정은 6개가 아니라 4개라고 다시 확인했다. 2026-09-29 결정/실계정 기록을 우선해 Seoul TOPIK `@sis_topik1`, English Survival `@englishsurvival1`, Japanese Survival(계정 센터 `@japanese_survival1`, 구 표시 `@sis_language365`라 공개 핸들 재확인 필요), Seoul Jisoo `@seoul_item365`를 `config/SNS_ACTIVE_FOUR_INSTAGRAM_2026-10-01.json`에 잠갔다. `@seoul_trip365`, `@seoul_health365`는 기존 6행 역할 목록에 남은 계정 후보이나 이 4개 일일 발행 대상에는 포함하지 않는다. Threads도 사용자 09-29 지시의 4개 운영 목표이고 현행 6행 표는 역할/후보 목록이다. Facebook·TikTok 6행씩은 표상 슬롯 수이며 실계정/발행 권한 전부 검증을 뜻하지 않는다. 개인 `huh.chris` 제외.
- 2026-10-01 04:02 KST — 같은 SNS 작업 후속. 사용자 명시 지시에 따라 로그인된 Meta 계정 센터에서 Instagram 4개(`englishsurvival1`, `seoul_item365`, `japanese_survival1`, `sis_topik1`) 실계정을 직접 확인했다. Seoul Jisoo 계정의 사용자 이름을 `seoul_item365` → `seoul_jisoo`로 저장했고 계정 목록에 새 핸들이 표시돼 저장 검증됐다. 표시 이름은 여전히 `Chris Huh`; `Seoul Jisoo` 입력/제출 후 Meta가 Facebook 비밀번호 재인증을 요구해 사용자에게 handoff했다. 표시 이름 저장 완료는 아직 아니다. `english_survival`, `english_survival1`, `japanese_survival` 정확한 후보는 Meta 양식에서 모두 사용 불가로 확인했으므로 기존 `englishsurvival1`, `japanese_survival1`을 임의 대체하지 않았다. 일본어 실제 표시 이름은 `Japanese Survival`로 확인됐다. 인스타그램 4개 확정 대상과 새 핸들을 잠금 config·운영 목록·CONTROL 정책에 반영했고, CONTROL/SNS 카드 및 일일 계획에서 Instagram/Threads 각 4개 대상만 포함하도록 필터를 추가했다. 표상 Facebook/TikTok 각 6개는 유지. 계획/플리/역사 표적 테스트 17개, Python 컴파일, diff 검사 통과. 실제 공개 게시물 없음.
- 2026-10-01 04:08 KST — PR #167 merge commit `8fe40bdb`를 GitHub `main`에서 fetch-back 확인했다. VPS deploy run `36763345652`는 YouTube 영상 작업자 잠금/실행 중 파일 때문에 `waiting_for_video`로 안전하게 보류됐으며 VPS 배포 HEAD는 `36a46cd4`다. 작업자가 종료된 뒤 배포 owner를 다시 호출하고 실화면의 Instagram 4행 및 새 Jisoo 핸들을 재검증해야 한다. vidIQ 공개 영상 데이터에서 미국 Bob & Brad `2BfbiyIKnK4` 339만여 조회, 일본 予防医学ch `1sHJPctbjTI` 249만여 조회를 직접 확인해 두 채널/개별 영상 모두 사용자 50만 기준을 충족하는 벤치마크로 기록했다. 내용·썸네일은 복제하지 않고 원본 제작한다.
- 2026-10-01 04:11 KST — `pick_knowledge_topic.py history`를 KST 10월 1일에 읽기 실행해 후보 2건이 1965년/1795년 연도 내림차순으로 나오는 것을 확인했다. 첫 Windows 콘솔 실행은 CP949의 em dash 출력 불가로 실패했고 UTF-8 환경변수로 재실행 성공했다. CLI 자체도 UTF-8 출력으로 보완했다. 후보 자료는 Wikimedia의 연구 단서이고, 1965년 사건 표현 등은 1차 자료 사실 검증 전 영상 대본·발행에 사용하지 않는다. 인스타그램 Jisoo 표시 이름은 Meta가 Facebook 비밀번호 재인증을 요구해 사용자에게 로그인 화면을 handoff했으며 저장 확인 전이다.
- 2026-10-01 04:16 KST — Windows 기본 콘솔에서 역사 후보 CLI를 재실행해 UTF-8 출력 수정이 실제로 작동함을 확인했고 관련 표적 테스트 17개가 통과했다. `audit_active_policy.py` 전체 감사는 이번 수정과 무관하게 기준 브랜치에 `.github/workflows/generate-youtube-playlist.yml`이 없어 실패한다. 별도 정책 감사 기준 정리가 필요하다. `youtube-channels` 환경의 퇴역 OAuth 시크릿 3개는 이름만 재확인했으며 여전히 존재한다. 배포 run `36763652868`도 영상 작업자 보호 잠금으로 `waiting_for_video`였으므로 CONTROL 변경의 운영 적용은 미확인이다.
- 2026-10-01 04:20 KST — 사용자 제공 48행 표의 실제 `sns.korea365.org/social-accounts?platform=SNS` 페이지에 직접 접속하고 표의 대상 주소를 열었다. 라이브 페이지는 아직 YouTube 24/Instagram 6/Threads 6 및 구 Jisoo·Japanese 핸들을 보여 PR #167 설정이 VPS에 배포되지 않은 상태와 일치한다. French/Portuguese/Vietnamese `/channel/<UC ID>` 페이지는 각각 정확한 언어 채널 명칭과 핸들을 표시했다. 다만 각 채널에 예전 비언어 아카이브·과학·건강 영상이 2/3/1개 남아 있어 정리 검토가 필요하다. Seoul_Jisoo1 `UCAizx0tPkRSol8sIhanN_QQ`은 `@rosiespicks`로 확인됐으나 기존 공개 6개는 건강 주제이며 쇼핑 전환 영상은 확인되지 않았다. Jisoo2 후보 `@sis_languagecenter`는 직접 404, UC ID 미확인이다. Instagram `instagram.com/seoul_jisoo/`는 열리지만 표시 이름은 여전히 Chris Huh로 보여 Meta 재인증 후 저장 검증이 필요하다. Threads 새 주소는 로그인 화면으로 전환돼 핸들 갱신을 확인할 수 없었다. 공개 페이지는 업로드 OAuth 소유권 증거가 아니며 업로드·영상 삭제는 실행하지 않았다. 상세: `docs/YOUTUBE_23_DAILY_READINESS_2026-10-01.md`.
- 2026-10-01 04:23 KST — 사용자 최종 확인: French/Portuguese/Vietnamese Survival의 정확한 UC ID 3개는 각각 프랑스어·포르투갈어·베트남어 채널로 잠금 유지한다. Seoul_Jisoo1 `UCAizx0tPkRSol8sIhanN_QQ`의 기존 한국어 건강 영상 6개는 과거 Health Clinic Korea 용도였으며 사용자는 이를 삭제할 계획이라고 설명했다. 이 UC ID의 앞으로 확정된 용도는 여러 종류의 상품·예약을 다루는 Seoul Jisoo 쇼핑 채널이다. Seoul Jisoo 인스타그램 `@seoul_jisoo`도 같은 쇼핑 브랜드이며, 다른 플랫폼의 서울지수도 쇼핑 방향이다. 활성 건강 채널은 Japan/USA 두 개 그대로다. 기존 영상 삭제는 사용자 계획으로만 기록하고 실행·완료로 표기하지 않는다. 인스타그램 표시 이름 Meta 재인증, 다른 플랫폼 계정 ID/발행권한, 정확한 YouTube 업로드 OAuth, VPS 배포는 계속 검증 대기다. 잠금 마스터·인스타그램 4계정 파일·준비 문서를 갱신했다.

## writer-fallback-tiers-20261001
- 2026-10-01 KST, Claude. economy_text.py: 엔진별 2회 시도(일시장애만), Gemini 5모델 후 Groq/OpenRouter/Cerebras(키 있을 때만) 순차. daily-network-publish에 3개 선택 시크릿 전달. 테스트 25개 통과(폴백 순서·2회 시도). 기존 실패 2건(test_locked_content_contract)은 변경 전부터 실패. 미검증: 실제 Actions 실행, Groq/OpenRouter/Cerebras 키·모델명(시크릿 미등록), Blogger VPS 경로(blogger_free_text.py는 Gemini 3모델만).

## blogger-writer-fallback-20261001
- 2026-10-01 KST, Claude. blogger_free_text.blogger_generate_with_fallback 추가(서버 무료 Gemini 3모델 → 일시장애 시 2회 → 공용 economy_text 체인[Gemini 무료 5모델→Groq→OpenRouter→Cerebras]). publish_blogger_33_now.py가 사용. publish-blogger-33-now.yml에 선택 시크릿 전달. 테스트 15개 통과. 미검증: 실제 실행; GitHub 러너에는 /etc/korea365/free-writer.json이 없어 1단계는 실패하고 2단계(GEMINI_API_KEY 무료티어 여부 미확인)로 넘어감; VPS 러너는 자체 환경변수에 GEMINI_API_KEY/독립엔진 키가 있어야 2단계 작동.

## writer-local-qwen-last-resort-20261001
- 2026-10-01 KST, Claude. 컨트롤룸 드롭다운("자동 무료 우선 · Gemini 5종 → 로컬 Qwen")과 일치하도록 GitHub 러너에서도 마지막 수단 무료 로컬 Qwen2.5 3B 활성화: local_text.ensure_runner_ollama(필요 시에만 공식 릴리스 .tar.zst 다운로드·서버 기동·모델 pull), daily-network-publish·publish-blogger-33-now에 LOCAL_TEXT_FALLBACK_ENABLED/RUNNER_OLLAMA_BOOTSTRAP/LOCAL_TEXT_TIMEOUT=900/MAX_TOKENS=3500 전달. 검증: 테스트 18개 통과, 실제 번들 다운로드·압축해제·바이너리 실행(v0.35.0) 확인. 미검증: ollama serve 기동과 qwen2.5:3b pull(2GB) 및 러너 CPU에서의 생성 속도·품질(3B 모델, 품질 게이트 미통과 가능), 실제 Actions 실행.

## writer-short-body-rescue-20261001
- 2026-10-01 KST 04:20, Claude. 증상: blog.korea365.org 즉시발행(site naver_n1, RUN lgpt-20260930-191256-ee5b77) 2단계 글쓰기 실패 "writer quality gate failed: score=0 failures=['body length 958 is outside 1560-2700 characters']". 원인: 모델이 본문을 기준(1560자)보다 짧게 생성, 재생성 2회도 미달 → 즉시 실패. 수정: scripts/auto_write_and_draft.py에 _expand_short_article 추가 — 길이만 미달이면 처음부터 다시 쓰지 않고 '늘려 쓰기'(최대 2회, 엔진 체인 재사용)로 구제, provider에 "+expanded" 표기. tests/test_write_article_expand.py 통과. 미검증: VPS 배포 여부(이 파이프라인은 VPS에서 실행), 실제 재실행 결과, 어떤 모델이 958자를 냈는지(로그 미확인).

## platform-length-policy-20261001
- 2026-10-01 KST 04:30, Claude (Chairman 지적: 네이버/티스토리/워드프레스/블로그스팟 글 길이는 플랫폼별로 달라야 함). 원인: london_site_catalog.manual_profile이 Naver·Tistory 모두 1400/2000/3000 하드코딩, 품질 게이트(original_quality_score)는 전달된 min/max를 무시하고 target×0.78(≥1000)~×1.35만 사용. 수정: config/platform_length_policy.json 신설(naver 1200/1800/2600 [naver_homefeed 기존 기준 1200 근거], tistory 1800/2400/3400, wordpress·blogger는 기존 사이트별 profiles 값 유지), manual_profile이 이를 읽음, original_quality_score에 min_chars/max_chars 추가, _write_article·늘려쓰기가 플랫폼 기준을 게이트에 전달. 테스트: 동일 본문이 네이버 통과/티스토리 실패, 프로필별 값 상이 확인. 미검증: VPS 배포·실제 재실행; naver 1200/1800/2600, tistory 1800/2400/3400은 Claude가 기존 기준을 근거로 정한 기본값이라 Chairman 확인 필요.

## vps-deploy-deferred-20261001
- 2026-10-01 KST 04:35, Claude. 증거(GitHub Actions 로그, run 0807a93): Deploy to VPS가 05cdb90부터 8회 연속 실패로 표시됐으나 원인은 오류가 아니라 VPS 배포기의 지연 상태 `waiting_for_video`(영상 작업 중 배포 보류). VPS는 36a46cd(오늘 03:44 KST, 무료 Gemini 키 전달 수정까지 포함)에 머무름. 따라서 2-tries/독립엔진/로컬 Qwen/늘려쓰기/플랫폼 길이 정책은 GitHub Actions 경로에는 적용, VPS 경로(blog.korea365.org 즉시발행 등)에는 영상 작업 종료 후 재배포되어야 적용됨. 배포 트리거는 push/workflow_dispatch뿐이라 자동 재시도 없음 → 영상 종료 후 재트리거 필요.

## control-sns-live-20261001
- 2026-10-01 04:45 KST — GitHub Actions deploy run 36767708437 성공, VPS deployed commit 0a0a9da8, control.korea365.org 및 sns.korea365.org 실화면에 Instagram 4, Threads 4, Facebook 6행 표시를 확인했다. 인스타그램은 TOPIK @sis_topik1, English @englishsurvival1, Japanese @japanese_survival1, Seoul Jisoo 쇼핑 @seoul_jisoo. Threads는 TOPIK @seoultopik, English @english_survival_1, Japanese 실계정/핸들 미확정, Seoul Jisoo는 정책에 옛 @seoul_item365가 남아 새 핸들 확인 필요. Facebook 6행 중 TOPIK·ENGLISH·Language Center 3개는 이름 또는 과거 게시 영수증이 있고 Health365·Travel365·Hot Items365 3개는 계획 슬롯이다. 6행 모두 현재 게시권한 확인을 뜻하지 않는다. TikTok도 6행 슬롯으로 유지한다. YouTube 24행은 UC ID 미확인 Jisoo2 잠정행을 포함하며 확정 활성 채널은 23개다.
- 앞선 VPS 배포 지연 waiting_for_video는 업로드가 아닌 고아 YouTube 큐 running 마커 vps-1790793906-5185e3f4e0 때문이었다. 작업 로그/잠금/대시보드 부재와 유휴 worker를 확인하고 배타 잠금 아래 failed로 이동, 복구 영수증을 VPS에 보존했다. 실제 영상 발행은 하지 않았다. 다음 배포 성공 및 화면 갱신으로 복구 검증. 남은 일: Meta 표시 이름 재인증, Threads 두 계정 정체성, Facebook 페이지 ID/게시권한, 계획 쇼핑 페이지 실존 여부, Jisoo2 잠정행과 활성 카운트 분리. 상세: docs/CONTROL_SNS_LIVE_RECONCILIATION_2026-10-01.md.

## sns-direct-identity-audit-20261001
- 2026-10-01 KST — 사용자가 CONTROL 행 수가 아니라 SNS 실계정 직접 방문 검증을 요구했다. Instagram 4개 주소를 각각 열고 Meta 계정 센터의 4개 Instagram 프로필과 대조했다. Seoul Jisoo @seoul_jisoo 핸들은 열리지만 공개 이름은 아직 Chris Huh, 기존 2개 게시물에 @seoul_item365가 남아 있다. Threads 공개 주소는 TOPIK @seoultopik, English @english_survival_1만 열리고 Meta 계정 센터에도 이 2개만 있었다. Japanese @japanese_survival1, Jisoo 기존/새 주소는 로그인 화면으로 전환됐으며 계정 센터에 없었다. 사용자 로그인 후 재검증 대기.
- 로그인된 Jungyoon Huh Facebook '관리 중인 페이지'에는 TOPIK profile 61588777439380/page asset 1128119143729384, English profile 61592457107609/asset 1247951015067104, SIS Language Center profile 61593057083167/asset 1236641259534475 세 페이지만 있었다. 각각 직접 열었다. 기존 Language Center의 다국어 게시물 때문에 일본어 전용 전환이 필요하다. 쇼핑 후보 Health365/Travel365/Hot Items365는 이 목록에 없었다. 별도 Chris Huh Meta 계정 센터의 관리 페이지 5개도 전부 다른 이름이었다.
- TikTok @sis_topik 및 @sis_languagecenter는 각각 TOPIK/영어 프로필을 직접 열어 확인했다. 기존 Jisoo 매핑 @sis_languageccenter는 실제로 태국어·아랍어·일본어 등 콘텐츠가 있는 SIS-LANGUAGEcenter이며 쇼핑 계정으로 검증되지 않아 활성 쇼핑 연결에서 제외했다. 일본어/건강 쇼핑/여행 쇼핑 이름의 TikTok 사용자 검색에서는 소유자 계정을 확정하지 못했다.
- 회장님 최종 수정: Facebook·Threads·Instagram·TikTok 모두 동일한 TOPIK, English, Japanese, Seoul Jisoo Shopping 네 역할만 활성화. 건강 쇼핑/여행 쇼핑 후보는 일일 운영에서 제외. CONTROL 두 화면과 일일 계획 필터를 네 플랫폼 모두 4역할로 수정해 SNS 16슬롯, Tistory5/Naver3 포함 비YouTube 24슬롯을 검증했다. 슬롯 수를 실계정/발행권한 수로 해석하지 않는다. Facebook Language Center 이름을 Japanese Survival로 바꾸는 검토 화면은 준비됐으나 Facebook 비밀번호와 최대 3일 심사가 필요하여 사용자 직접 제출 대기. Seoul Jisoo Facebook 쇼핑 페이지와 Japanese/Jisoo Threads 실계정도 확인/개설 필요. 상세 docs/SNS_DIRECT_IDENTITY_AUDIT_2026-10-01.md.
- 2026-10-01 KST — `task_id=sns-four-role-live-verification-20261001` 후속 운영 확인. PR #172가 merge되어 main `0aeae18e8f461f0415bf1cf76cfcf5bc60980413`로 배포됐고 Deploy to VPS run `36770162255` 성공, VPS `/opt/korea365` HEAD `0aeae18e`, `data/deploy-status.json`은 `current`였다. 로그인된 `control.korea365.org` 및 `sns.korea365.org/social-accounts?platform=SNS`를 새로고침해 Facebook/Threads/Instagram/TikTok 모두 활성 역할 카드가 각각 4개(토픽·영어·일어·서울지수 쇼핑)로 표시되고 기존 다국어 TikTok을 쇼핑으로 오매칭하지 않음을 확인했다. 이 4개는 목표 역할 수이지 플랫폼 실계정 전부 확인/발행 가능 수가 아니다. 실제 직접 확인: Instagram 4개, Threads TOPIK `@seoultopik`·English `@english_survival_1` 2개, Facebook TOPIK ID `1128119143729384`·English ID `1247951015067104`·Language Center ID `1236641259534475` 3개, TikTok TOPIK `@sis_topik`·English `@sis_languagecenter` 2개. Facebook Language Center는 일본어 전용으로 현재 이름이 맞지 않아 `Japanese Survival` 이름 변경 최종 검토 화면까지 준비했으나 Facebook이 비밀번호를 요구해 사용자 직접 제출 대기이며 최대 3일 심사·60일 재변경 제한이 표시됐다. Facebook 서울지수 쇼핑 페이지는 로그인된 Jungyoon Huh 관리 목록 3개와 Chris Huh 목록 5개에 없었다. 새 탭에서 `/pages/create`를 열었지만 페이지 프로필 세션에서 `현재 이 콘텐츠를 이용할 수 없습니다`가 표시돼 생성하지 않았다. Threads 일본어/서울지수 로그인은 사용자 인증 대기, TikTok 일본어/서울지수 계정은 핸들·관리 권한 미확인이다. Instagram 서울지수 `@seoul_jisoo`의 표시 이름은 여전히 Chris Huh로 Meta 재인증 대기. 실제 계정 생성·이름 변경 완료·게시 성공으로 표기하지 않는다. 다음 조치: 사용자 인증 완료 후 Facebook 일본어 이름 변경 제출 결과, 개인 프로필에서 서울지수 쇼핑 페이지 생성, Threads 일본어/쇼핑 및 TikTok 일본어/쇼핑 계정 소유권을 각 플랫폼에서 확인하고 정확한 URL/ID를 정책에 반영한다.

## control-all-account-accuracy-20261001
- 2026-10-01 05:25 KST — 회장님 재지시: CONTROL의 YouTube·Threads·Instagram·TikTok 등 각 행을 실제 계정과 일일 실행 경로에 대조해 정확히 갱신. VPS의 YouTube 공개 스냅샷은 잠금 UC ID 23/23개를 확인했으나 CONTROL 상세/메인은 UC ID 없는 계획 슬롯 `Jisoo2`까지 24개로 계산했고, 기존 코어 10개 제작 버튼을 즉시 공개 가능으로 오표시했다. CONTROL의 YouTube를 실제 23개로, SNS를 플랫폼별 4역할 16개로, 합계 39개로 수정하고, 공개 권한과 비공개 제작 대기열을 구분했다. 기존 Facebook 세 페이지의 검증 ID/실제 URL, Instagram Seoul Jisoo의 현재 공개 이름 `Chris Huh`, TikTok TOPIK·English의 실제 공개 이름을 표시하고, 미확인 Threads 쇼핑 후보 주소는 링크에서 제외했다. 과거 수동 게시 영수증만 있는 SNS 3건을 현재 CONTROL 자동발행 권한으로 오표시하지 않게 정정했다. 23개 YouTube+24개 비YouTube 대상의 매일 1회 계획표는 15분 이상 간격으로 갱신했으나 발행기와 동의어가 아니다. 실제 운영은 YouTube 타이머 1개가 코어 10개만 2~3일 간격(History 일일)으로 다루며 SNS 일일 타이머는 없다. 최근 OAuth 읽기 검증에서 코어 2/10 성공·8/10 범위 부족, 건강 0/2 범위 부족이며 언어10/쇼핑1의 개별 업로드 권한과 제작기는 미확인. 직접 브라우저 재검증에서 Japanese Instagram은 맞았고 Jisoo Instagram 공개 이름은 아직 Chris Huh, Japanese/쇼핑 Threads는 여전히 계정별 로그인 증거가 없다. 모든 변경·미완료 원인은 `docs/CONTROL_SNS_LIVE_RECONCILIATION_2026-10-01.md`에 기록. 표적 테스트 22개, Python 구문과 diff 검사 통과. PR 병합·배포/실화면 결과는 후속 기록한다.
- 2026-10-01 05:40 KST — PR #174 병합 `b37d53ab`, Deploy to VPS run `36772841551` 첫 SSH 연결 시도 timeout 후 두 번째 시도 성공. VPS HEAD 일치, Control/Operations/YouTube scheduler active. 로그인된 SNS 상세 화면에서 YouTube 23, Facebook/Threads/Instagram/TikTok 각각 4, 합계 39와 정확한 ID/권한 표기를 직접 확인; 메인 CONTROL은 Edge 세션에서 로그인 화면으로 이동해 실화면 검증 보류. 일일 계획 timer가 켜져 있어도 출력 디렉터리 root 소유권으로 9/29~10/1 서비스가 실패한 점 발견. 해당 디렉터리만 `korea365:korea365`, mode 750으로 바로잡고 서비스 성공 및 10/1 계획 47슬롯(YouTube 23/그외24, 최소간격15분, ready3/blocked44) 생성 확인. 다음 배포에서도 유지되게 workflow에 타이머 설치·폴더 소유권 복구를 추가. 10개 코어의 달력 향후 빈 날짜를 하루 1개로 채우고 기존 처리 날짜는 보존하는 코드를 준비했으며, 23개 전부 재인증 가능한 exact-ID 도구로 확장. K-POP Google 미검증 앱 경고 화면은 사용자 직접 처리 대기; 새 토큰/공개 발행 성공으로 기록하지 않는다. 발행 미연결 원인과 후속 조치는 `docs/YOUTUBE_23_DAILY_READINESS_2026-10-01.md` 참조.
- 2026-10-01 05:50 KST — PR #175 병합 `d954d5cc`, Deploy to VPS run `36774470900` 성공. VPS HEAD 일치, `korea365-daily-52-plan.timer` enabled/active, 계획 서비스 최근 Result=success, 출력 디렉터리 `korea365:korea365 750`, 10/1 계획 파일 존재를 확인. 23개 일일 계획만으로는 기존 YouTube Google Sheet 달력의 2~3일 공백을 메우지 못해, 10개 코어 채널의 내일~13일째 빈 날짜만 추가하는 YouTube 전용 달력 갱신 서비스/타이머를 추가 준비. 기존 날짜·처리/실패 행은 보존하고 오늘 당일 중복 보충은 하지 않는다. 실제 공개 영수증은 아직 별도 확인 필요.
- 2026-10-01 06:00 KST — PR #176 병합 `2d15e2e9`, Deploy to VPS run `36774910541` 성공 및 VPS HEAD 일치. `korea365-youtube-calendar-roll.timer` enabled/active. 별도 Google Sheet 달력 갱신 서비스를 1회 실행해 코어 유튜브 10채널의 2026-10-14까지 빈 미래 날짜 128행을 추가했고, 즉시 2회차는 `no rows added`로 중복 방지 확인. 이 행은 오늘 공개 영상이 아니라 미래 예약 기획 행이다. K-POP OAuth는 사용자 직접 처리해야 하는 Google 미검증 앱 경고에서 대기했고 새 토큰이나 공개 영상 영수증은 얻지 못했다. 13개 기타 YouTube와 SNS 16역할의 전용 제작·권한·발행 타이머는 미연결 상태이며 완성으로 표시하지 않는다.
- 2026-10-01 06:05 KST — 일일 계획에서 Naver 3슬롯이 `enabled`와 blog ID만으로 `ready`가 되던 오류 발견. N1은 계정 보호조치, N2는 로그인 미검증, N3는 수동 공개 영수증 1건만 있고 CONTROL 자동 게시 쓰기 권한은 미확인이다. Naver도 각 room의 `identity_verified`·`publish_connected` 명시값이 있어야 계획상 ready로 판정하도록 변경, 관련 테스트 추가. 오늘 계획 재생성 및 live 결과는 배포 후 확인한다.
- 2026-10-01 06:10 KST — PR #178 병합 `4c93c326`, Deploy to VPS run `36775664704` 성공 및 VPS HEAD 일치. 계획 서비스를 직접 재실행해 Result=success, 47개 대상(유튜브23/비유튜브24), 최소 간격 15분, ready 0/blocked 47을 확인했다. 이는 계획상의 자동 공개 권한 게이트가 아직 충족되지 않았다는 뜻이며 외부 실계정 전부가 없거나 수동 게시가 불가능하다는 뜻은 아니다. K-POP 신규 Google OAuth는 사용자 승인을 기다리는 상태로 새 토큰/게시 영수증 없음.
- 2026-10-01 KST 후속 — 회장님이 Chrome Google 경고와 권한 화면을 직접 승인한 뒤 K-POP OAuth 재인증 도구가 `channels.list(mine=true)`의 단일 ID `UCKZsfAWyCmY0jckf4IWZrqw` 일치를 확인했다. `YOUTUBE_OAUTH_REFRESH_TOKEN_KPOP`를 VPS 런타임과 GitHub Secret에 저장했다는 도구 결과를 받았고, 두 저장소에 키 이름이 있는지 별도 확인했다. 토큰 값은 출력·커밋하지 않았다. 이는 K-POP 계정/권한 확인이며 영상 제작·업로드·공개 영수증은 아직 없다.
- 2026-10-01 KST 후속 — 사용자가 인증 상태를 CONTROL과 GitHub에 기록하고 남은 YouTube 계정도 클릭 가능한 링크로 순차 승인하겠다고 했다. Starbucks Google 브랜드 선택 화면에는 현재 공개 명칭이 없고 옛 별칭 `Chinese Survival`이 두 번 있다. 첫 번째로 보인 후보에 회장님이 직접 동의했고 `mine=true` 단일 ID가 잠금값 `UC_e-sbLkVgwJNYEeobolNog`와 정확히 일치해 `YOUTUBE_OAUTH_REFRESH_TOKEN_STARBUCKS`를 VPS 및 GitHub에 저장했다. Google 브랜드 ID도 별도 매핑에 기록했다. 다른 동명 항목은 미확인이다. CONTROL에는 비밀 없는 정확한 ID 검사 영수증만 표시하고 공개발행 가능으로 격상하지 않는다. Google 공식 문서상 OAuth Testing 모드의 YouTube refresh token은 7일 만료될 수 있어 앱 상태 확인 전 '한 번만 인증하면 영구 유지'로 약속하지 않는다.
- 2026-10-01 KST 후속 — 회장님은 최종 25개 목록을 기존 23개 실채널과 추가 쇼핑 채널 2개로 재정리하도록 지시했다. French/Portuguese/Vietnamese Survival은 언어 채널로 유지한다. 추가 쇼핑 2개는 새 계정·핸들·UC ID가 없는 계획 슬롯이며 과거 `science/classical/myth/american_archive/classic_reads` 실행키나 채널 ID를 재활용하지 않는다. 해당 5개 레거시 키는 계속 사용 금지, GitHub 환경의 남은 3개 오래된 Secret 제거 확인 전까지 폐기 완료로 표기하지 않는다.
- 2026-10-01 KST 후속 — PR #181 병합 `dda42818`, Deploy to VPS run `36778050312` 성공 및 VPS HEAD 일치. 비밀 없는 OAuth 검사 영수증 파일에 KPOP·STARBUCKS 정확한 UC ID와 검증 시각이 기록됐다. 서버의 CONTROL 카드 생성 결과 실제 YouTube 23개, 두 채널의 상태 `OAuth 채널 ID 확인 · 공개 영수증 없음`을 확인. 쇼핑 추가 2개는 생성 전 계획 슬롯으로 따로 표시하도록 배포. 비로그인 HTTP 확인은 `/control-login`으로 이동하여 로그인된 화면 렌더링까지는 미검증. 새 25개 목표 명단은 `docs/YOUTUBE_25_TARGET_LIST_2026-10-01.md`; 공개 영상 영수증은 별도다.
- 2026-10-01 KST 후속 — 회장님이 `Mozart-Bach-Beethoven` Google 브랜드 승인, OAuth 도구가 `mine=true` 단일 ID `UC7jOhyMa-FIrzZuea97z1Pw`를 CAFE_MOZART 잠금값과 정확히 대조했다. `YOUTUBE_OAUTH_REFRESH_TOKEN_MBB`는 VPS·GitHub Secret에 저장되고 비밀 없는 CONTROL 영수증도 기록됐다. Google 브랜드 ID를 별칭 매핑에 추가. NASA_XFILES의 옛 이름 `K-RELAX`는 승인 화면까지 열었으나 사용자 동의/정확한 ID 결과는 아직 대기 중이다.
- 2026-10-01 KST 후속 — 회장님이 `K-RELAX` Google 브랜드 승인, OAuth 도구가 `mine=true` 단일 ID `UCtNLZO07Oh3UnXPI2CjOgNg`를 NASA_XFILES 잠금값과 정확히 대조했다. NASA secret을 VPS·GitHub에 저장하고 비밀 없는 CONTROL 영수증을 기록했다. 이어 옛 선택 이름 `Spanish Survival`도 직접 승인했고 History 도구가 단일 ID `UCVBvZwodUF4s57KeNicxQ3w`를 HISTORY_TV_TODAY 잠금값과 정확히 대조해 History secret과 영수증을 저장했다. Google 브랜드 ID는 별도 매핑했으며, 실제 Spanish Survival 언어 채널 `UC9mvVEdL9Tllkit5v2Qv8UQ`와 구분한다.
- 2026-10-01 KST 후속 — `K-pop Studio` Google 브랜드 승인 후 INVENTION_STORY1 OAuth `mine=true` 단일 ID `UCgNj-yS93A_fOHXXvG49fww` 일치, Invention secret을 VPS·GitHub에 저장하고 비밀 없는 CONTROL 영수증 기록. CAFE_KPOP ID와 별도다. 회장님이 Aside `localhost ERR_BLOCKED_BY_CLIENT` 사진을 보냈으나 해당 OAuth 실행 자체는 Chrome 경유 정확한 ID 성공 결과를 반환했다. 후속 링크는 Aside에서 열지 않고 주소를 복사해 Chrome에 붙여 넣도록 안내했고 Aside 보안 설정을 해제하지 않았다. 이어 `SILENT_ERA_TIMES`를 직접 승인해 SILENT_ERA_FILM 단일 ID `UCLvy6kSpC8-7o3hnSrfQ47g`, `RETRO_REELS_TIMES`를 직접 승인해 RETRO_USA1 단일 ID `UCwh49EokdWFJqYFE_zA6XDQ` 일치를 확인했다. 두 secret 및 CONTROL 영수증 저장. 이전 읽기 검증에 실패했던 핵심 유튜브 8개가 모두 재인증됐고 Romantic·Healing은 기존 읽기 검증이 통과해 반복 동의를 요청하지 않았다. 공개 영상 발행 영수증은 별도다.

- 2026-10-01 KST — `task_id=youtube-23-daily-public-20261001` 후속. 로그인된 YouTube 계정 전환 화면에서 잠금 대상 23개가 모두 현재 이름/핸들로 표시됨을 직접 확인했다. 일본어는 기존 잠금 마스터의 `@seoul_japanese1`가 현재 표시값이며 채팅의 `@seoul_japanese`는 오래된 표기다. Google OAuth 선택 목록은 기본 계정 1개와 브랜드 22개로 보이고 여러 옛 이름이 남아 있어 순서는 탐색 단서로만 사용한다. 사용자 직접 승인한 기본 `CHRIS JUNGYOON HUH` 계정의 `mine=true` 단일 ID가 일본어 잠금값 `UCOWoNH_d6p45ywQ6W0Z1Jng`와 일치했다. `YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_JA`를 보호된 VPS/GitHub 저장소에 넣은 도구 결과와 GitHub 이름, 서버 비밀 없는 CONTROL 영수증을 확인했다. 토큰 값은 기록하지 않았다. 다음 Health_Clinic_Japan은 옛 Google 표기 `K-KIDS` 후보로 사용자 승인 대기 중이며 정확한 UC ID 검사 전에는 성공으로 표시하지 않는다. 공개 영상 영수증은 별도다.
- 2026-10-01 KST — 같은 작업의 건강 채널 인증. 사용자 직접 승인 후 `K-KIDS`의 단일 `mine=true` ID가 일본 Health_Clinic_Japan `UCC_PcHMv-Uxpr00Pjw_J2Wg`, `K-HEALING`의 ID가 미국 Health Clinic USA `UC91BpNSb4nUwD6jrpthK7FQ`와 정확히 일치했다. 두 refresh secret은 보호된 VPS/GitHub 저장소에 들어갔고 CONTROL 비밀 없는 영수증이 작성됐다. 옛 브랜드명·Google brand ID는 탐색용으로만 저장했다. 건강 영상 제작/공개 영수증은 없다.
- 2026-10-01 KST — TOPIK 사용자가 옛 Google 브랜드 `서울국제대학SIS`를 직접 승인했고 `mine=true` 단일 ID `UCdA24IuR-JE7qButWv5jLqA`가 잠금값과 일치했다. `YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_KO`는 VPS와 GitHub 저장소 Secret에 저장됐고 CONTROL 비밀 없는 영수증도 확인했다. 이어 English Survival도 사용자 승인으로 단일 ID `UCrjkKWMHzAAvpLIFgHnwcWg` 일치 및 VPS 토큰 저장까지 성공했지만 GitHub 저장소 Secret은 100개 한도(HTTP 400)로 실패해 영수증 작성 전 중단됐다. 사용자의 재승인 없이 VPS의 토큰을 프로세스 메모리로만 읽어 새 access token을 얻고 동일 UC ID를 다시 확인한 뒤 기존 GitHub `youtube-channels` environment Secret에 등록했다. CONTROL 영수증 `github_scope=environment:youtube-channels`와 환경 Secret 이름을 확인했다. 재개·수정 도구는 저장소에 이미 있는 Secret을 그대로 갱신하고 새 이름은 환경에 저장한다. GitHub Actions에서 환경 Secret을 쓰려면 작업이 그 환경을 선언해야 하며 VPS 서버는 자체 런타임 값을 사용한다. 토큰 값과 영상 공개 영수증은 기록하지 않았다.

## youtube-25-current-summary-20261001

- 2026-10-01 KST — 회장님 요청으로 YouTube 목표 25개를 최신 GitHub 잠금 명단·VPS OAuth 비밀 없는 영수증·일일 계획/타이머와 재대조했다. 실채널 23개(플리5·지식5·언어10·건강2·쇼핑1)는 UC ID 확인; 새 쇼핑 슬롯 2개는 핸들/UC ID가 없다. 오늘 새 OAuth 정확 ID 영수증 21개와 기존 검사 통과 Romantic/Healing 2개가 있으나 공개 영수증과 동일하지 않다. YouTube scheduler/calendar roll/daily plan 타이머는 모두 enabled/active, 실제 핵심 실행기 등록은 플리·지식 10개다. 10/1 일일 계획 파일은 YouTube 23슬롯을 담지만 23개 전부 `publish_connected=false`/`blocked_auth`인 보수적 감사 상태이며 갱신된 OAuth를 동적으로 반영하지 않는다. 10/1 03:04 공개 API 표본의 Healing 3건 이외 전 채널 당일 공개 완료는 미검증이다. 상세 현황은 `docs/YOUTUBE_25_TARGET_LIST_2026-10-01.md`에 추가했다.

## youtube-personal-channel-audit-20261001

- 2026-10-01 KST — `task_id=youtube-personal-channel-audit-20261001`. 회장님이 `CHRIS JUNGYOON HUH` 개인 유튜브 채널이 보이지 않는다고 알려 직접 조사했다. `huh0303@gmail.com` 로그인 YouTube `All channels`에는 프로젝트 23개만 표시되고 해당 이름의 채널은 없다. OAuth의 `CHRIS JUNGYOON HUH`는 Google 기본 계정명이며, 이미 승인해 `mine=true`로 확인한 기본 계정의 단일 UC ID는 일본어 `UCOWoNH_d6p45ywQ6W0Z1Jng`다. 그 공개 채널은 `Japanese Survival` / `@seoul_japanese1`이고 설명에 이전 `SIS-Language Center`, 가입일 2021-02-20으로 표시된다. Google 브랜드 계정 관리에는 현재 22개와 `삭제된 브랜드 계정이 없습니다`가 보였으며 정확한 개인 이름의 YouTube 채널 검색도 결과가 없었다. 따라서 이 로그인에서 개인 이름 채널이 선택되지 않는다는 사실만 확인했다. 삭제·타 계정·과거 이름 변경은 확정할 수 없다. 임의 채널 생성·이름 변경은 하지 않고, 개인 채널의 옛 URL/영상 링크 또는 다른 Google 로그인 확보 후 고정 UC ID를 대조한다. Italian Survival 인증은 별도 Google 사용자 승인 대기 중이다.
- 2026-10-01 KST — 같은 Google 계정 메뉴에서 동일한 `CHRIS JUNGYOON HUH` 표시 이름을 쓰는 두 번째 저장 계정 `seoultopik@gmail.com`을 발견했다. 이 계정은 로그아웃 상태이며 Google 재로그인 화면을 열어 회장님 본인 인증을 기다린다. 해당 계정의 YouTube 채널을 아직 볼 수 없으므로 개인 채널의 위치/삭제 여부는 여전히 미확정이다. 로그인 후 `All channels` 및 UC ID를 확인한다.
- 2026-10-01 KST — 회장님이 새 Google 계정 메뉴 사진을 제공했다. 사진 상단 프로필은 `huh0303@gmail.com`, 아래 `CHRIS JUNGYOON HUH / seoultopik@gmail.com` 행에는 `기본값` 배지가 있다. 회장님은 Google 브라우저 기본 로그인 계정을 `huh0303@gmail.com`으로 바꾸라는 뜻이라고 명시했다. 연결된 Chrome 프로필의 현재 Google 메뉴에는 `huh0303@gmail.com`과 브랜드만 있으며 해당 이메일이 `authuser=0`이다. 연결된 Edge는 Google 로그아웃 상태다. 사진처럼 `seoultopik@gmail.com`에 기본값 배지가 붙은 별도 세션은 현재 연결된 창에서 확인할 수 없어 다른 세션을 임의로 전체 로그아웃하지 않았다. 회장님은 `seoultopik@gmail.com`이 인스타그램·스레드 로그인 이메일이라고 정정했다. 이것만으로 개인 YouTube 채널 UC ID나 삭제 여부는 확정되지 않으며 잠금된 일본어 채널 ID/시크릿도 변경하지 않았다.
- 2026-10-01 KST — `Seoul_Jisoo1` 쇼핑 채널 Google `K-ENTER` 브랜드의 사용자 승인이 완료됐다. OAuth 도구가 단일 `mine=true` UC ID `UCAizx0tPkRSol8sIhanN_QQ`를 잠금값과 정확히 대조한 뒤 `YOUTUBE_OAUTH_REFRESH_TOKEN_SHOPPING_SEOUL_JISOO1`을 보호된 VPS 및 GitHub `youtube-channels` environment에 저장했다. VPS 비밀 없는 영수증과 GitHub 환경 Secret 이름을 독립 확인했다. 이로써 현행 23개 채널의 정확한 신원 인증은 갖췄지만 당일 공개 영상과 23개 일일 타이머는 별도 미완료다. 추가 쇼핑 슬롯 2개는 UC ID 미확인으로 현행 23개 밖이다. GitHub environment Secret 이름 목록에는 레거시 `SCIENCE_FACTS_TIMES`, `MYTH_LEGEND_TIMES`, `CLASSIC_READS_TIMES` refresh 키가 아직 보인다. 활성 23개 실행에서는 사용 금지이며 삭제됐다는 과거 예상과 달라 후속 정리가 필요하다.
- 2026-10-01 KST — Italian Survival Google 사용자 승인 완료. 도구가 `mine=true` 단일 UC ID `UCK8B-BM09Cz-ockaQYLL5LA`를 잠금값과 정확히 비교했고 `YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_IT`를 VPS 및 GitHub `youtube-channels` environment에 저장했다. VPS 비밀 없는 영수증과 GitHub 환경 Secret 이름을 별도로 확인했다. Google 브랜드 ID `101469748905879577842`는 탐색 힌트로만 기록한다. 공개 영상 영수증은 아직 없다.
- 2026-10-01 KST — Portuguese Survival과 Vietnamese Survival을 각각 사용자 승인했다. `mine=true` 단일 UC ID `UCKvKhETLGPaRV3qfWv2bM2g`, `UCRZ0uc_bxKDMwz3noBBi9KQ`가 각 잠금값과 정확히 일치했다. VPS 토큰, 비밀 없는 영수증, GitHub `youtube-channels` 환경 Secret 이름 `YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_PT`와 `YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_VI`를 확인했다. 옛 Google 브랜드 표기 `K-health 365`, `비영리한국유학협회KSA`는 인증 전 신원 보증이 아니라 탐색 힌트다. 공개 영상 영수증은 없다. Spanish Survival은 별도 승인 대기 중이다.
- 2026-10-01 KST — Spanish Survival 사용자가 옛 Google 브랜드명 `Arabic Survival`을 승인했다. OAuth 도구가 잠금 UC ID `UC9mvVEdL9Tllkit5v2Qv8UQ`를 정확히 확인하고 `YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_ES`를 VPS와 GitHub `youtube-channels` 환경에 저장했다. 비밀 없는 영수증 및 GitHub Secret 이름을 별도로 확인했다. 완료 화면의 `localhost ERR_BLOCKED_BY_CLIENT` 표시와 무관하게 도구는 성공 종료했다. 공개 영상 영수증은 없다. Chinese Survival은 별도 승인 대기 중이다.
- 2026-10-01 KST — Chinese Survival과 German Survival 사용자 승인 완료. 첫 번째와 이름이 같은 두 번째 `Chinese Survival` Google 브랜드의 단일 ID가 잠금값 `UCGTd7RhfaUaGGbVRsNPUN6Q`와 일치했다. 옛 브랜드 `CLASSIC_READS_TIMES`의 새 승인 결과는 German 잠금값 `UCKF98zgzm7YRWlyMaoJJKIQ`와 일치했다. 사용 금지 `CLASSIC_READS_TIMES` Secret은 사용하지 않았고 새 `YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_DE`만 저장했다. 두 VPS 비밀 없는 영수증 및 GitHub 환경 Secret 이름을 확인했다. 공개 영상 영수증은 없다. French Survival은 별도 승인 대기 중이다.
- 2026-10-01 KST — French Survival 사용자 승인 완료. 옛 Google 브랜드 표기 `AMERICAN_ARCHIVE_TIMES`의 새 승인 결과가 잠금 UC ID `UCmt8f9yUT6iTxBys8eH4-Cg`와 일치해 새 `YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_FR`만 VPS 및 GitHub `youtube-channels` 환경에 저장했다. 사용 금지 archive Secret을 사용하거나 재활성화하지 않았다. 비밀 없는 영수증과 환경 Secret 이름을 확인했다. French는 언어 채널로 유지하며 공개 영상 영수증은 없다.

## studyinkorea365-design-20261001
- 2026-10-01 05:55 KST — StudyInKorea365.com 디자인 시안 v4(우수인증 금메달 캐러셀, 인증·일반 3단, 첫 화면 사진 3줄 캐러셀, 4개 언어, 비자 정책 섹션)를 Artifact로 발행. 소스와 사진을 `projects/studyinkorea365/design/` 에 저장하고 상태 문서 `docs/STUDYINKOREA365_PROJECT_STATE_2026-10-01.md` 작성. 우수인증 28개 vs 공식 39~43개 불일치, 인증·일반 목록, 호스팅, 번역 검수는 미결. VERIFIED 아님(렌더링 미확인).

## studyinkorea365-apostille-apply-20261001
- 2026-10-01 06:10 KST — 시안 v5: 베트남 아포스티유(2026-09-11 발효) 안내, 서류 체크리스트, 지원 문의 폼 추가(4개 언어). 상태 문서에 출처·가정·미결 기록. 폼 수신처 미정(전송 안 됨). VERIFIED 아님.

## naver-morning-trend-20261001
- 2026-10-01 07:07~07:15 KST — `task_id=naver-morning-trend-20261001`, automation `5-2` 첫 오전 조사. `config/naver_homefeed_automation.json`, 월별 달력·100개 후보, 세 블로그 RSS, 당일 계획을 대조했다. Naver News 읽기 표본에서 2026 아시안게임 24개 title anchor, 오늘 경기 17, 메달 순위 20, 영화 `암살자(들)` 35, 10월 정부지원금 14, 에너지바우처 18, 도시가스 지원 27, 독감 무료접종 29, 코로나19 10월 12일 접종 28, 연말 건강검진 12, 인천공항버스 10을 관찰했다. 이는 전체 검색량이나 순위가 아닌 검색 결과 내 표본 반복량이다. 후속 연속 조회는 Naver HTTP 403 제한으로 중단하고 해당 후보 수치를 만들지 않았다. Google Trends Korea RSS에서는 `지뢰` 약 200+, `잠수함` 약 1000+를 공급자 표기 그대로 방향 신호로 기록했다. KOBIS는 `암살자(들)` 주말·일일 1위, 질병관리청은 10월 12일 코로나19 순차접종, 복지로는 2026 에너지바우처 12월 31일까지 신청, 정책브리핑은 청년내일저축계좌 최종 선정과 대호 김종서함 진수식 자료를 각각 확인했다. 총 30개 후보·근거·보류 조건을 `data/naver-trend-brief/2026-10-01.json`에 저장했다. 지뢰 사건·국회 일정·에너지 차감 시작일은 정확한 1차 원문 확인 전 보류하고, 도시가스 후보는 해외 전기요금 결과가 다수라 오늘 승격하지 않았다. 세 블로그 RSS 중 당일 공개 영수증은 생활의정석 `224427681159` 1건뿐이었다. 기존 01:41 계획은 새 08:17 이후 정책 이전에 생성되어 첫 슬롯 07:37이었고 아직 실행된 예약 작업이 없어 revision 2로 안전하게 다시 생성했다. 새 계획은 N1 3건, N2 3건, N3 8건, 총 14건이며 09:19~23:06; 이미 공개된 N3 1건을 포함하면 N3 당일 목표는 9건이다. 모든 남은 작업은 `RESEARCH_REQUIRED`; 새 공개 URL은 만들거나 주장하지 않았다. N1 계정 보호조치, N2 로그인 미검증, N3 CONTROL 자동 쓰기 미확인은 계속 공개 차단 조건이다.
- 2026-10-01 08:07 KST — 첫 예약 09:19 전에 `recommended_plan_overrides`를 계획에 안전하게 반영하는 도구와 차단 후보·대상 사이트·미시작 상태 검사를 추가했다. N1 3건(후보 16·17·20), N2 3건(21·23·24), N3 8건(1·2·9·13·14·25·28·29), 총 14건의 주제를 당일 근거가 있는 후보로 교체했다. job ID·예약 시각·목적지·간격과 `RESEARCH_REQUIRED` 상태는 유지했고, 08:07 조기 공개나 몰아 발행은 하지 않았다. N1 보호조치, N2 로그인 미검증, N3 CONTROL 자동 쓰기 미확인은 그대로이며, 생활의정석 기존 공개 URL 1건 외 새 공개 영수증은 없다.
- 2026-10-01 10:09~10:14 KST — 09:19 슬롯 `naver_n3:2026-10-01:1`을 처리했다. 아이치·나고야 조직위원회 공식 홈페이지와 9월 30일 요트 시작 시각 변경 공지, KBS 특집 편성, 당일 한국 경기 집계 페이지를 재확인했다. 확인되지 않은 검색량은 사용하지 않았다. 원본 1,658자 원고 `2026 아시안게임 오늘 한국 경기 일정, 10월 1일 핵심 경기와 확인법`과 저작권 안전한 자체 생성 대표 이미지 1장을 `sky-only` 생활의정석 SmartEditor에 입력·업로드했고 화면의 `자동저장 오전 10:14`를 확인했다. 공개 발행은 외부 게시 직전 확인이 필요한 단계라 실행하지 않았으며 상태를 `DRAFT_SAVED_AWAITING_PUBLIC_CONFIRMATION`으로 기록했다. 공개 URL/post ID는 아직 없고 Google Indexing API는 사용하지 않았다.
- 2026-10-01 10:20~10:21 KST — 회장님이 `발행해`라고 공개 발행을 최종 승인했다. `sky-only` 생활의정석에서 카테고리를 `[기타핫이슈]`로 지정하고 태그 6개를 개별 등록한 뒤 공개 발행했다. Naver PostView에서 정확한 제목·작성자·카테고리·`방금 전`·태그와 log no `224427975413`을 확인했고 공개 URL은 `https://blog.naver.com/sky-only/224427975413`이다. 데스크톱·모바일 공개 URL 모두 HTTP 200, 모바일 응답에서 정확한 제목과 log no를 재확인했다. 발행 직후 Naver 블로그 검색 exact-title 조회에는 아직 해당 log no가 노출되지 않아 `naver_search_visible=false`로 기록했다. 일반 블로그 글이므로 Google Indexing API는 사용하지 않았다.

## google-brand-names-20261001

- 2026-10-01 KST 후속 — 변경 후 Google 브랜드 계정 목록을 다시 열어 누적 9개 모두에서 정확히 같은 Google 브랜드 ID 행에 새 표시 이름이 나타남을 확인했다. 다른 10개는 여전히 옛 이름이고, 중국어·영어·이탈리아어 3개는 이미 맞는다. 일본 건강 브랜드 `K-KIDS`는 Google OTP 코드를 사용자 본인이 열린 Chrome에 직접 입력해야 계속할 수 있다.
- 2026-10-01 KST 후속 — `K-HEALING` 브랜드 ID `100139444347726889788`의 Google 프로필 이름을 실제 Health Clinic USA 채널과 같은 `Health Clinic USA`로 저장 확인했다. 누적 변경 9개. 다음 `K-KIDS`/Health_Clinic_Japan 편집에서는 Google이 전화 알림에서 Google OTP 입력으로 인증 방식을 바꿔, 사용자가 열린 화면에 코드를 직접 넣도록 넘겼다. 코드는 읽거나 기록하지 않는다.
- 2026-10-01 KST — 회장님이 Google 브랜드 계정 목록의 과거 표시 이름을 현재 YouTube 채널명과 같게 고치도록 지시했다. `huh0303@gmail.com`의 내 브랜드 계정 22개를 실제 브랜드 ID와 잠금 UC ID 매핑에 대조했다. 공식 Google 설명상 브랜드 Google 프로필 이름은 YouTube 공개 채널명과 별개다. 사용자가 Galaxy A36 5G에서 브랜드별 본인 확인을 직접 승인했고 Google 프로필 저장 결과 French Survival(기존 AMERICAN_ARCHIVE_TIMES), Spanish Survival(Arabic Survival), German Survival(CLASSIC_READS_TIMES), Seoul_Jisoo1(K-ENTER), CAFE_STARBUCKSVIBES(첫 번째 Chinese Survival), HISTORY_TV_TODAY(옛 Spanish Survival), CAFE_KPOP(첫 번째 Studio_K3), CAFE_ROMANTIC(두 번째 Studio_K3) 8개를 각 고정 브랜드 ID에서 확인했다. 프랑스어는 브랜드 목록 새 이름 반영까지 확인했다. 다른 Google 브랜드 11개의 이름 변경은 추가 사용자별 본인 확인 대기다. 실중국어·영어·이탈리아어 3개는 이미 일치. YouTube UC ID·핸들·OAuth 시크릿은 변경하지 않았다. 상세표: `docs/YOUTUBE_GOOGLE_BRAND_NAME_ALIGNMENT_2026-10-01.md`.
- 2026-10-01 09:25 KST — `task_id=google-brand-names-20261001` 후속. 사용자가 Google OTP 인증 후 `K-KIDS` 브랜드 ID `108767753086893855106`의 Google 프로필 이름을 `Health_Clinic_Japan`으로 직접 바꿨다. `huh0303@gmail.com`의 브랜드 계정 목록을 새로고침해 해당 ID 행에 새 이름이 나타나고 옛 `K-KIDS` 이름이 사라진 것을 확인했다. 누적 변경 10개, 원래 일치 3개, 변경 대기 9개. 다음 `K-ISSUE` ID `117694050183547616927`는 `config/PLAYLIST_CHANNEL_ID_LOCK.md`의 healing 매핑을 대조했고 이름 편집 진입에서 Google OTP가 다시 필요해 사용자 직접 인증 대기다. OTP 코드는 수집·기록하지 않았다.
- 2026-10-01 09:30 KST — `task_id=google-brand-names-20261001` 후속. 사용자가 휴대전화 '예' 방식 재요청. Google이 현재 제공한 인증 선택지는 Google OTP, 휴대전화 보안 코드, 패스키였고 알림 승인 선택지는 없었다. 패스키를 선택하자 Google이 정상 인증을 완료하여 K-ISSUE 브랜드 ID `117694050183547616927`의 프로필 이름을 변경했다. 편집 필드에 `CAFE_HEALING`을 넣었지만 저장 뒤 재방문한 브랜드 프로필/목록은 `CAFE HEALING`으로 표시됐다. 로그인된 YouTube 계정 메뉴도 같은 브랜드 ID에서 실제 채널 이름 `CAFE HEALING @cafe_healing1`을 확인했다. 이어 K-RELAX 브랜드 ID `117587630465805532297`는 `NASA_XFILES`로 저장하고 목록 반영을 확인했다. 누적 변경 12개, 원래 일치 3개, 변경 대기 7개. 같은 로그인 계정의 계정 전환 목록에서 `CHRIS JUNGYOON HUH / huh0303@gmail.com` 머리글 아래 기본 Google 계정 채널 `Japanese Survival @seoul_japanese1`을 선택했다. 선택 후 Google 계정 링크에는 브랜드 `/b/<brand_id>`가 없고 내 채널은 `https://www.youtube.com/channel/UCOWoNH_d6p45ywQ6W0Z1Jng`이다. 별도 CHRIS JUNGYOON HUH 채널은 표시된 23개 전환 목록에서 보이지 않았다. 다음 포르투갈어 브랜드는 이름 편집 인증 중 Google 계정 세션 동기화 화면으로 이동하여 아직 저장하지 않았다.
- 2026-10-01 KST — 후속 확인에서 K-health 365 브랜드 ID `113384771035218611829`의 Google 프로필 이름을 `Portuguese Survival`로 저장하고 브랜드 목록 반영을 확인했다. 누적 변경 13개, 원래 일치 3개, 변경 대기 6개. 이어 사용자가 비행기 사진의 옛 개인 채널이 Japanese Survival로 잘못 연결된 것 같다고 정정하고 개인 채널 복원 및 일본어 채널의 다른 자리 이전을 요청했다. YouTube 고급 설정은 Japanese Survival `UCOWoNH_d6p45ywQ6W0Z1Jng`를 `huh0303@gmail.com`의 현재 기본 채널로 표시한다. 실제 이전 사전 화면은 구독자 22명·영상 116개·재생목록 13개와 기존 22개 브랜드 후보 전부 `이미 YouTube 채널이 있음`/`교체`를 표시한다. 기존 브랜드 중 빈 이전 목적지는 없다. `@sis_languagecenter` 직접 방문은 404로 소유·ID 확인 불가. 유료 멤버십은 Japanese와 CAFE HEALING 선택에서 같은 결제 항목이 보였으므로 옛 개인 채널의 식별 근거가 아니다. 권장안은 새 빈 Japanese Survival 브랜드 계정 생성 후 기존 채널 이전으로 UC ID와 영상 보존, 개인 Google 계정에 새 개인 채널 생성이다. 다만 이전 시 대상 채널 영구 삭제 및 일부 기록 손실 가능성이 공식 문서에 있어 실행은 최종 선택 전 보류한다. 과거 개인 채널 URL/UC ID는 미확인. 상세: `docs/YOUTUBE_GOOGLE_BRAND_NAME_ALIGNMENT_2026-10-01.md`.

- 2026-10-01 KST — 브랜드 ID `112975172469027628086`의 Google 프로필 이름을 `K-pop Studio`에서 `INVENTION_STORY1`로 변경했고 같은 ID의 이름 페이지에서 저장값을 확인했다. 누적 변경 14개, 원래 일치 3개, 대기 5개. 다음 `Mozart-Bach-Beethoven` → `CAFE_MOZART` 편집은 Google 패스키 본인 확인 화면에서 머물러 아직 저장하지 않았다. 사용자에게 개인/브랜드 구분을 다시 명시했다: 현재 Japanese Survival은 `huh0303@gmail.com` 개인 Google 계정에 직접 연결되고 별도 Google 브랜드 계정은 아니다. 과거 비행기 사진 채널과 동일한지는 미확인.
- 2026-10-01 KST — 회장님이 Japanese Survival 이전에 새 채널 생성은 원치 않고 기존 두 쇼핑 자리 중 하나를 원한다고 정정했다. GitHub 잠금 마스터·25개 표·과거 CONTROL 인벤토리를 대조하니 24·25번은 `shopping2`/`shopping3` 계획 슬롯으로 UC ID가 없고 실제 생성된 채널이 아니다. 과거 `Jisoo2`는 `SIS-Language Center/@sis_languagecenter` 잠정 표시명이며 주소 404, 소유·UC ID 미확인이다. 쇼핑 실채널은 `Seoul_Jisoo1` 한 개다. YouTube 실제 이전 후보 브랜드 22개에는 모두 채널이 있어 빈 이전 목적지가 없고 `교체`는 대상 채널 삭제를 수반한다. 따라서 새 채널을 만들지 않고 기존 23개를 모두 보존하면서 일본어를 개인 계정에서 분리할 목적지는 확인되지 않았다. 채널 이전·교체는 미실행. 상세: `docs/YOUTUBE_25_TARGET_LIST_2026-10-01.md`.

## youtube-daily-adjective-shorts-20261001

- 2026-10-01 KST — `task_id=youtube-daily-adjective-shorts-20261001`. 사용자 지시에 따라 10개 언어 채널의 일일 포맷을 반대 형용사 한 쌍 카드 쇼츠로 고정했다. `config/survival_adjective_pairs.json`에 30일 다국어 쌍을 추가했고, `scripts/survival_adjective_short.py`는 1080x1920 카드·단어별 6회 기본 반복과 마지막 교차 복습(총 8회)·언어별 전용 Microsoft native-locale neural voice를 생성한다. 사람 성우 녹음으로 허위 표기하지 않으며, 지정 음성 실패 시 다른 언어 음성으로 대체하지 않고 해당 언어 제작을 차단한다. 정확한 10개 UC ID 중복 검증, 공개 업로더의 인증 채널 `mine=true` 재대조와 업로드 후 channelId/privacy 재검증, 날짜·언어별 영수증을 추가했다. GitHub 일일 workflow는 KST 08:17에 생성·정확 채널 즉시 공개를 시도하고 수동 날짜/언어/쌍 재실행도 지원한다. 일본어의 오래된 `upload_enabled=false`, 비공개/승인 대기 설정을 현재 확인된 OAuth 및 소유자 즉시 공개 정책과 맞게 정정했다. 표적 테스트 3개와 Python 컴파일 통과. 오늘 `long-short` 10개 MP4 렌더는 로컬에서 진행했으며 공개 URL은 실제 업로드 영수증 전에는 주장하지 않는다.
- 같은 작업에서 플리 5개와 지식 5개를 모두 받을 수 있도록 `youtube-vps-enqueue-today.yml` 선택지를 기존 Romantic/Healing 2개에서 잠금된 핵심 10개로 확장했다. 작업 전 VPS 감사에서 worker/scheduler active, pending/running 0, completed 5(모두 Healing), failed 104(최근 항목은 빈 예약 channel_key)임을 확인했다. 오늘 각 채널을 큐에 넣기 전 정확한 날짜 중복 검사를 유지하며, 큐 성공은 공개 완료로 간주하지 않는다.
- 2026-10-01 12:18 KST — GitHub workflow run `36809717343`이 10개 언어 쇼츠를 다시 렌더하고 정확한 OAuth `mine=true` UC ID 확인 뒤 모두 `public`으로 업로드했다. 업로드 직후 API가 각 videoId의 channelId/privacy=`public`을 재검증했고, 이어 공개 YouTube oEmbed에서 10개 모두 정확한 제목과 채널명을 확인했다. URL 및 채널 ID는 `data/youtube-language-publish-2026-10-01.json`에 기록했다. 오늘 쌍은 길다/짧다이며 각 영상은 36.42초, 단어별 총 8회 발음이다. 로컬 MP4 10개는 보존하고 재생성 가능한 `work/` 임시 파일과 실패한 대형 artifact 내려받기 조각만 삭제했다.
- 2026-10-01 12:16~12:21 KST — 플리 5개와 지식 5개를 VPS 단일 작업자에 접수했다. job IDs: Romantic `vps-1790824573-02965068e3`, Healing `vps-1790824576-a4125f5ae9`, Starbucks `vps-1790824578-f6054bc9ae`, Mozart `vps-1790824580-c43dbc04c9`, K-pop `vps-1790824582-46a7d9c7b5`, History `vps-1790824586-a446198e77`, Invention `vps-1790824588-88cedae8ca`, Silent Era `vps-1790824590-2ad8db04cb`, Retro `vps-1790824592-fe36aba643`, NASA `vps-1790824681-c84ec10999`. NASA 첫 GitHub SSH는 30초 연결 제한으로 실패했지만 재시도 접수 성공. 12:21 감사 시 Healing running, 8개 pending. Romantic은 `WAITING_FRESH_COMPOSITIONS`으로 실패해 공개물이 없으며, 소유자 유료 Suno 원본의 비공개 장르 검수 manifest와 안전한 VPS 전송 없이 승인된 Drive bank를 임의 재사용하지 않는다. 나머지 큐 상태/공개 URL은 작업 완료 후 별도 영수증으로 검증해야 한다.
- 2026-10-01 KST — 사용자가 첫 공개본의 한국어 카드가 한글을 모르는 학습자에게 발음 안내가 없다고 정확히 지적했다. 카드 표준을 `표적 단어 → 로마자/읽기 → 영어 뜻`으로 즉시 수정했다. 오늘 한국어는 `길다 / gil-da / LONG`, `짧다 / jjal-tta / SHORT`를 명시한다. 일본어·중국어는 저장된 읽기 또는 자동 로마자 표기를 필수로 하고, 라틴 문자 언어도 철자와 영어 뜻을 분리 표시한다. 수정된 한국어 36.42초 MP4를 로컬 재렌더해 1080x1920 화면과 AAC 음성을 확인했다. 새 수정본이 정확한 채널에 public으로 확인된 뒤에만 기존 부족한 영상 `hv9rG0AWZC0`을 private으로 바꾸는 원자적 교체 옵션을 업로더에 추가했다.
- 같은 날 workflow run `36810718008`에서 수정본 `gaH6FYcdYRM`을 정확한 TOPIK 채널 `UCdA24IuR-JE7qButWv5jLqA`에 public으로 올리고 API 및 공개 oEmbed에서 제목·채널을 확인했다. 그 확인 뒤 기존 `hv9rG0AWZC0`을 private으로 전환했으며 공개 oEmbed HTTP 403으로 더 이상 공개되지 않음을 재확인했다. 수정 공개 URL: `https://www.youtube.com/shorts/gaH6FYcdYRM`.
- 2026-10-01 KST — 사용자 최종 지시에 맞춰 한 쇼츠에 반대말 두 개를 넣되 `단어 A 발음 → 잠깐 대기`를 정확히 5회 끝낸 뒤 `단어 B 발음 → 잠깐 대기`를 정확히 5회 재생하도록 포맷을 확정했다. 마지막 교차 복습 발음은 삭제해 각 단어의 실제 발음 횟수가 5회를 넘지 않게 했고, 카드에는 원어·읽는 법·영어 뜻·현재 반복 번호 `1/5~5/5`를 표시한다. 로컬 한국어 수정본은 1080x1920, 28.43초, AAC 음성을 확인하고 Codex 화면에 열었다. workflow run `36811689202`에서 10개 언어 수정본을 모두 정확한 채널에 public으로 업로드했고 공개 oEmbed로 제목·채널을 다시 확인했다. 이어 privacy run `36812064056`이 직전 10개 영상을 모두 private으로 검증했으며 공개 oEmbed가 전부 HTTP 403임을 확인했다. 최종 10개 URL과 교체 기록은 `data/youtube-language-publish-2026-10-01.json`에 저장했다. 한국어 최종 URL: `https://www.youtube.com/shorts/FO3Tr7QfLyY`.
- 2026-10-01 14:27 KST — automation `youtube-10`으로 플리 5개·지식 5개의 지정 job ID 10개를 GitHub/VPS 상태 workflow로 다시 감사했다. `healing` job `vps-1790824576-a4125f5ae9`만 completed이며 로그의 `PUBLIC_UPLOAD_VERIFIED SWIHSQ6H9uo`를 확인했다. 공개 oEmbed와 watch page에서 제목 `Clear Forest Stream & Birds | 94 Minutes of Refreshing Nature Sounds`, 채널 `CAFE HEALING`, exact channel ID `UC7yEsLM-HoXudngrD-4FIqg`, privacy public을 재검증했다. 공개 URL은 `https://www.youtube.com/watch?v=SWIHSQ6H9uo`이다. 나머지 9건은 모두 failed: globalmusic·kpop은 새 자작곡 없음 `WAITING_FRESH_COMPOSITIONS`, starbucks·mbb는 승인된 `gemini_*` 썸네일 없음 `WAITING_ASSETS`, history는 시각 관련성 0/4, silent_era는 0/1, invention은 OpenAI 글 생성 불가 및 Gemini fallback 비활성(LOC 403 병발), retro_reels·nasa는 Gemini 2.5 Flash 무료 일일 요청 한도 20 소진(retro는 LOC 403 병발)이다. 콘텐츠·라이선스·품질 차단은 우회하거나 재시도하지 않았고 기존 음원도 재사용하지 않았다. 현재 공개 완료 1, 실패/차단 9, 진행 0이며 복구 가능한 차단이 남아 자동 확인은 유지한다. 상세 영수증: `data/youtube-ten-batch-status-2026-10-01.json`.
- 2026-10-01 15:15 KST — 사용자가 Healing 추가 제작을 중단하고 다른 플리·지식 채널을 우선하라고 지시했다. `OneDrive/Desktop/음악원본`의 692개 오디오를 읽기 전용으로 조사해 SHA-256 기준 492개 고유 음원과 107개 고유 Suno ID를 식별했다. Suno 페이지 메타데이터와 파일별 검수를 바탕으로 Globalmusic 프랑스어 10+일본어 10곡(65.68분), K-pop 한국어 어쿠스틱 16곡(61.47분), 총 36곡만 allowlist staging했다. exact hash 중복·장르 불일치·변경 파일은 차단하며 private manifest와 로컬 파일명은 Git에 넣지 않았다. 서버 전송 후 36개 전부의 SHA-256을 재대조했다. Globalmusic·K-pop은 owner-local 음원, Starbucks·MBB·Globalmusic·K-pop은 각기 다른 1672x941 신규 원본 이미지를 사용하도록 production 경로를 연결했다. Healing은 기존 경로로 유지하고 이번 재시도 대상에서 제외했다. Python compile과 실제 staging 선택 검증(globalmusic 58.99분/18곡/언어 9:9, kpop 58.21분/15곡)을 통과했다. 표적 pytest는 17 passed, 기존 `test_language_cycle_is_balanced`의 40회/2언어 기대값 `{10}` 오류 1건이 남았고 Windows에서 Linux 전용 `fcntl` 테스트 수집은 불가했다. 이 시점에는 다른 채널 공개 영수증이 아직 없다.
- 2026-10-01 15:40~16:20 KST — Healing은 재실행하지 않고 비힐링 채널 복구를 계속했다. Globalmusic job `vps-1790824573-02965068e3`가 owner-local 프랑스어/일본어 곡으로 공개 완료되어 watch page에서 `CAFE_ROMANTIC @cafe_romantic`, URL `https://youtu.be/apJCxGytl-g`를 확인했다. K-pop job `vps-1790824582-46a7d9c7b5`는 검수된 owner-local 15곡, 59.1분, 전용 이미지로 공개 완료되어 watch page에서 `CAFE_KPOP @kpop_studio7`, URL `https://youtu.be/2YJjKd1XEIk`를 확인했다. Suno V6에서 Starbucks용 무보컬 카페 연주곡 12곡(약 39분)을 생성했으나 계정이 다운로드 0회, 2026-10-05 갱신 상태라 파일을 우회 추출하지 않았다. 기존 검수 카페곡 5개와 합치면 약 53.6분이지만 다운로드 전이므로 Starbucks는 unreviewed Drive 보컬 음원으로 폴백하지 않고 실패 종결했다. MBB는 owner-local 모드에서도 public-domain license URL이 명시된 Internet Archive 모차르트·베토벤 실연주만 사용하도록 수정했고 신규 job `vps-1790837698-df0b60650f`에서 11곡/67분 전용 이미지 렌더링 중이다. 지식 5개 신규 job은 History `vps-1790837711-a8e812d126`, Invention `vps-1790837711-dbf63e7102`, Silent Era `vps-1790837711-fd123194a5`, Retro `vps-1790837711-f4e4a33800`, NASA `vps-1790837711-207cc71e41`로 대기열에 넣었다. automation `youtube-10`도 신규 job ID와 Healing 제외, Starbucks 다운로드 차단을 반영해 갱신했다.

## london-project-n8n-and-youtube-knowledge-20261003

- 2026-10-03 17:05 KST — 사용자는 London Project를 개선하고 현재 공개 0인 YouTube 지식 채널을 고쳐 발행하라고 요청했다. 프로젝트 지침·현재 main·레지스트리·4-agent workflow·VPS queue를 읽기 전용 대조했다. n8n은 이미 잠금 아키텍처의 목표이며 VPS에 gateway/worker 서비스 정의가 존재한다. 다만 저장소의 `wp25_master.json` 및 `blogger33_master.json`은 `active:false`; 배포 workflow는 두 master를 import하지만 명시적으로 publish하는 것은 4-agent workflow뿐이다. VPS unit preflight에는 Blogger daily timer, WP publisher, operations 및 n8n gateway가 enabled로 표시됐다. 실제 60사이트 단일 n8n 스케줄 전환은 receipt-backed canary/idempotency 증거가 없으므로 활성화·기존 스케줄 비활성화는 하지 않았다. 구성 사실을 `docs/AUTOMATION_TOPOLOGY.md`에 명확히 적었다.
- Control의 4-agent run endpoint가 webhook 응답 12초 초과를 실제 pipeline 실패로 기록하는 결함을 수정했다. Timeout/연결 예외를 `202 start_ack_pending`으로 유지하고 동일 run ID 상태를 계속 polling하도록 했으며 UI는 재실행을 권하지 않는다. 기존 200/수동 모드 동작은 유지했다. 표적 테스트(런던 4-agent/multiplatform/scene editor) 16개 통과, Python compile 및 `git diff --check` 통과. 로컬 코드·문서는 수정했으나 아직 배포되지 않았다.
- YouTube VPS read-only audit: canonical worker/scheduler active, pending 0, running 0. 2026-10-01 지식 작업 5건은 모두 실패 종료: NASA `vps-1791000414-2af5dc5cf7` 관련화면 0/1; History `vps-1791000417-a4b5fb9811` 0/4; Invention `vps-1791000419-4e05e8d7c2` 내레이션/영상 정렬 5/100 및 LOC 403; Silent Era `vps-1791000457-37c95ac1c9` 0/1 및 LOC 403; Retro `vps-1791000426-75bc9ab387` 사용 가능한 당일 달력행 없음. 공개 URL/완료 영수증 없음. 낮은 시각 관련성이나 alignment 기준을 낮춰 재시도하지 않았다.
- Read-only OAuth preflight run `37108520303`에서 지정된 5개 지식채널 모두와 전체 10개 채널의 정확한 `mine=true` 채널-ID·업로드 권한이 성공했다. 따라서 이번 차단은 현재 사전검사상 OAuth 연결이 아니라 콘텐츠/시각 매칭/달력 공급이다. 새 업로드는 실제 신규 영상 파일과 품질 검증이 없어서 실행하지 않았다.
- `scripts/knowledge_scene_edit.py`에 alignment 실패 시 한 번만 리뷰어 피드백을 반영해 대본을 다시 쓰고, 동일한 기존 alignment 게이트를 다시 통과해야 하는 제한 재작성 기능을 추가했다. 테스트 2건으로 통과/재실패 폐쇄 동작 확인. 재렌더·YouTube 공개 전 새 topic/rights/frames 검증이 필요하다.
- Next steps: feature branch에 로컬 수정과 결과를 분리 커밋·PR; WP/Blogger n8n parity와 중복 방지 키를 먼저 구현하고 1개 WP + 1개 Blogger draft receipt canary 통과 후에만 scheduler cutover 제안; 지식 채널은 source/scene selection을 고쳐 우선 1개 채널의 새 렌더를 검증한 다음 공개, 나머지는 순차 진행. No credentials, paid media, or live blog publication were read or changed.

## korea365-three-console-refresh-20261003

- 2026-10-03 18:26 KST — 사용자는 새 운영 개선에 맞춰 `control.korea365.org`, `blog.korea365.org`, `sns.korea365.org`의 세 화면을 함께 업데이트하라고 요청했다. 저장소에서는 세 도메인이 한 Flask 앱의 host-routed view임을 확인했다. 익명 HTTP 요청은 세 도메인 모두 `/control-login` 화면을 반환했으므로 인증정보를 읽거나 입력하지 않았고, 비로그인 응답은 앱 화면 검증에 사용하지 않았다.
- 동일한 반응형 상단 탐색을 세 화면에 공유하도록 만들고, CONTROL에는 발행 화면/채널 현황 바로가기와 공개 영수증 원칙을 추가했다. BLOG 문구에서 모든 예약 작업이 n8n 통합됐다고 오해할 부분을 정정하고, 시작 응답 지연 때 중복 클릭하지 말고 동일 실행 ID를 추적하며 공개 영수증 전에는 성공으로 보지 않도록 안내했다. SNS 화면은 채널 OAuth 확인·대기열 접수·실제 공개를 분리하고, 플랫폼별 4개 행을 실계정/권한 수로 오인하지 않도록 안내한다.
- 배포 차단 검증: Deploy to VPS run `37095819260` failed with `status=waiting_for_video`, target commit `fc61d14e`, deployed commit `223cf89e`. This is an existing guarded deployment gate. It must not be bypassed; these UI changes and the prior timeout fix remain source/PR-only pending the gate clearing.
- Added template consistency tests for shared navigation, responsive CSS, and truthful status copy. Deployment and live authenticated-page verification have not occurred.

## korea365-three-console-refresh-deployed-20261003

- 2026-10-03 18:35 KST — PR #203 merged as `59cdcbd8e2a34f5c50521be51a95fcf566ea79a9`. Deploy to VPS run `37113557809` succeeded; its receipt reports VPS `deployed_commit == target_commit == 59cdcbd8e2a34f5c50521be51a95fcf566ea79a9`, and London operations/activity mirror/PM heartbeats were active. The immediately preceding read-only YouTube audit `37113416633` showed scheduler/worker active, pending 0 and running 0; no deployment guard was bypassed.
- Anonymous requests to each public domain return the authenticated control-login page (HTTP 200); no credentials were entered. Deployment/service health are verified, but live authenticated rendering on all three screens is not independently confirmed in this session. The user can see them after signing into the existing console session.
- App changes: shared responsive nav across CONTROL/BLOG/SNS; CONTROL quick links and receipt-first status; BLOG same-run timeout guidance and accurate separation from daily schedule ownership; SNS separates queue, permissions and actual public receipts. Tests passed: 55 targeted tests, Python compile, and `git diff --check` before merge.

## wp-blogspot-image-guarantee-and-blogspot-native-schedule-20261009

- 2026-10-09 18:xx KST — `task_id=wp-blogspot-image-guarantee-and-blogspot-native-schedule-20261009`. 사용자가 WP/Blogspot 테스트 발행 글에 이미지가 없음을 지적("같은로직으로 하라니까"). 근본원인을 코드 대조로 확인: `publish-blogger-33-now.yml`(수동 Blogspot 워크플로우)에 `PEXELS_API_KEY`/`PIXABAY_KEY`/`GH_ASSET_TOKEN`/`GITHUB_REPOSITORY` 4개 env가 전부 빠져 있어 `pick_image()`도 `image_guarantee.ensure_image()`의 카드 호스팅 폴백도 조용히 실패했음(`blogger-33-daily-github.yml` 정기워크플로우와 비교해 발견). `autopost_mega.py`(WordPress)는 `image_guarantee.ensure_image()` 호출 자체가 없고 "폴백 카드 생성 금지" 주석이 Chairman의 2026-10-06 "이미지 반드시 넣어라" 지시와 상충.
- 수정: (1) `publish-blogger-33-now.yml`에 누락 4개 env 추가, (2) `daily-network-publish.yml`에 `GH_ASSET_TOKEN`/`GITHUB_REPOSITORY` 추가, (3) `autopost_mega.py`에 `image_guarantee.ensure_image()`를 stock photo 실패 시 폴백으로 연결. 커밋 `523ce57`, `a6e2c62`. 전부 무료(Pexels/Pixabay 무료 키, GH_ASSET_TOKEN은 github.token 폴백) — 신규 유료 SaaS 없음.
- 추가 발견: `publish_blogger_33_now.py`는 Blogger API 네이티브 예약발행(`BLOGGER_SCHEDULE_AT`→`posts/{id}/publish?publishDate=`)을 이미 구현하고 있었으나 워크플로우에 입력이 연결되지 않아 "Blogspot는 예약 미지원"으로 잘못 알려져 있었음. `publish-blogger-33-now.yml`에 `schedule_at` 입력을 추가해 WP와 동일한 실제 미래예약을 지원(큐/크론 불필요, flooding 위험 없음). chrisbot `sidepanel.js`의 `runPlatformBlogspot()`도 `scheduled` 플래그를 받아 `schedule_at`을 전달하도록 수정, UI 라벨에서 "예약 미지원" 문구 제거.
- 실시간 검증(사용자 표준 — "버튼 눌렀다"가 아니라 "실제 발행됐다"): ktrip365 Blogspot 단일 즉시발행 재테스트 → `k-trip365.blogspot.com` 신규 글(2026-10-09T18:27:19+09:00)에 Pexels 사진 실제 삽입 확인(공개 feed 직접 조회). WordPress k-trip365.com 신규 글(2026-10-09T18:16:14)도 `featured_media` ID 4792, `wp-content/uploads/.../news-*.jpg` 실제 이미지 확인. **이미지 수정 = 양쪽 플랫폼 실발행으로 검증 완료.** Blogspot `schedule_at` 자체는 코드 반영만 됐고 미래 시각 예약이 실제로 publishDate로 전환되는지는 아직 라이브로 확인 못함(다음 작업).
- 사고(의도치 않은 부작용): `publish-blogger-33-now.yml`은 `on: push` 트리거(해당 파일 변경 시 발동, 33개 전체 공개발행으로 평가됨)를 갖고 있어, 이 파일을 포함한 커밋 `523ce57`/`a6e2c62` push 2건이 모두 의도치 않은 33개 전체 공개발행 run을 유발함. 1차 run(`37909742682`, push)은 사용자가 "그냥두고" 승인해 완료(conclusion=success). 2차 run(`37911450505`, push, a6e2c62)은 workflow 레벨 conclusion=failure — 단, 원인은 Blogger API 429/지연에 따른 사후검증 단계의 플레이키(동일 세션에서 단일사이트 재현 시 콘텐츠·이미지 자체는 정상 발행되고 검증 단계만 실패)로 추정되며 확정 로그 원문은 gh api 프록시가 raw 로그/아티팩트 접근을 막아(known env limit) 확보하지 못함. 콘텐츠 생성/발행 실패가 아니라는 것은 간접 증거(단일사이트 재현 성공)로만 뒷받침됨 — 33개 전체의 개별 성공/실패 내역은 미확인. 향후 이 워크플로우 수정 시 매번 같은 flooding이 재발하므로 `on: push` 트리거 제거 또는 조건 축소를 다음 작업으로 권고.
- Schedule/cadence compliance: 오늘 AM/PM 정기 스케줄과 무관한 추가 발행 2건(사고) + 수동 검증 발행 2건(WP 1, Blogspot 1) 발생. 무작위 분산 정책 자체는 어기지 않았으나(사고 run은 정기 스케줄이 아님), 같은 사이트가 하루 중복 발행됐을 가능성은 미확인.
- What remains unverified: Blogspot 실제 미래 schedule_at 종단 테스트; 33개 전체 run의 개별 사이트별 성공/실패 내역(아티팩트 업로드 없음 — 추가 권고); chrisbot/Korea365 확장 reload(사용자 PC `chrome://extensions`는 컴퓨터유즈/Claude in Chrome 둘 다 접근 불가 — 사용자 직접 클릭 필요); GitHub PAT가 "Actions: Read and write" 권한 없어 확장에서 403(`Resource not accessible by personal access token`) — 사용자에게 토큰 재발급 안내, 재발급 후 재검증 필요.
- Risks: `on: push` 트리거가 이 워크플로우 파일을 건드리는 모든 향후 커밋마다 33개 전체 공개발행을 재유발함(구조적 리스크, 미해결). Blogger API 사후검증 플레이키는 운영 중 거짓 FAILED 기록을 남길 수 있음(미해결, 백오프 강화 필요).
- Next action: (1) `on: push` 트리거 제거/조건축소 제안 및 승인요청, (2) Blogspot `schedule_at` 종단 라이브 테스트(미래 10~30분 뒤), (3) PAT 재발급 후 chrisbot/Korea365 GitHub 디스패치 재검증, (4) `publish-blogger-33-now.yml`에 결과 아티팩트 업로드 추가해 33개 개별 내역 추적 가능하게.

## korea365-batch-30success-40fail-20261009

- 2026-10-09 19:4x KST — 사용자가 Korea365 "즉시쓰기+장기 랜덤 예약"을 1회 실행해 약 30건 성공/40여건 실패 후 중단됐다고 보고. 오늘 WP workflow_dispatch 런을 전수 조회(`daily-network-publish.yml`, event=workflow_dispatch, 2026-10-09 생성분) 106건 확인, 49 completed/failure·43 queued·8 in_progress. 샘플 런의 job annotation에서 실제 원인 확인: `TypeError: can't compare offset-naive and offset-aware datetimes` — `autopost_mega.py`의 `WP_SCHEDULE_AT` 비교 코드(`sched_kst`가 naive, `now_kst()`가 tz-aware)가 예약 슬롯마다 거의 100% 크래시하고 있었음(동일 사이트에서 retry_run.py 3회 재시도 모두 동일 에러로 실패 후 최종 실패 처리됨). target_site_url이 비어 전체 25개가 한번에 도는 문제는 아니었음 — matrix의 24개 no-op job이 항상 같이 표시되는 기존에 확인된 정상 동작이었고, 실제 타깃 1개 사이트만 진짜로 실패하고 있었음.
- 추가로 Korea365 `popup.js`(사용자 PC, `korea365-trigger-ext/korea365-trigger-ext/popup.js`, 버전 1.3)를 직접 열어보니 `BLOGGER_WORKFLOW` 상수가 여전히 존재하지 않는 `blogger-single-publish.yml`을 가리키고 있었음 — 주석은 "2026-10-09 수정 완료"라고 적혀 있었지만 실제 코드 줄은 바뀐 적이 없었음(이전 세션에서 chrisbot `sidepanel.js`는 고쳤지만 Korea365의 이 파일은 고치지 않았던 것으로 보임). 또한 Blogspot 디스패치 입력값이 `publish-blogger-33-now.yml`이 인식하지 못하는 필드(`publication_approved`,`image_policy`,`random_seed`)로 구성돼 있었고 `draft_mode`가 아예 빠져 있어, 설령 파일명을 고쳐도 기본값(`draft_mode=true`)때문에 전부 비공개 초안으로만 생성됐을 것.
- 수정: (1) `scripts/autopost_mega.py` WP_SCHEDULE_AT 비교에 `.replace(tzinfo=KST)` 추가(커밋 `ae287e7`). (2) Korea365 `popup.js`의 `BLOGGER_WORKFLOW`를 `publish-blogger-33-now.yml`로 교체, `immediate()`/`scheduleBatch()`의 Blogspot 입력을 `{site_key, draft_mode:"false", run_key, (schedule_at)}`로 정정(사용자 PC 파일 직접 수정, node --check 통과 — 이 저장소 git 추적 대상 아님, 확장 reload 필요).
- 실시간 검증: WP 단일사이트 schedule_at 재디스패치(`37919677913`, k-trip365.com, 20분 뒤 예약) 큐에 넣었으나 오늘 쌓인 백로그(동시 실행/대기 30여개, GitHub 무료 동시실행 한도)로 인해 즉시 확인 못함 — 다음 턴에 재확인 필요. Korea365 popup.js 수정은 확장 reload 전까지 미적용.
- What remains unverified: WP schedule_at 수정이 실제로 미래 시각에 publish=future 상태로 들어가는지, Blogspot 쪽 popup.js 수정 후 실제 공개발행 성공 여부, 오늘 실패한 ~49건 중 schedule_at 버그가 전부인지 아니면 다른 원인도 섞였는지(표본 1건만 확인).
- Next action: 백로그 해소 후 schedule_at 런 재확인; Korea365 확장 reload 요청; reload 후 Blogspot 1건 재테스트.

## image-provider-pexels-pixabay-order-randomized-20261009

- 2026-10-09 KST — `task_id=image-provider-pexels-pixabay-order-randomized-20261009`. 사용자 지시: "pexels, pixabay는두개를 랜덤으로 하나 먼저 다른하나 두번째로" — 매 글마다 Pexels를 항상 먼저 시도하던 고정 순서를 제거.
- What was requested: Blogspot 경로(`scripts/blogger_free_image.py`)와 WordPress 경로(`scripts/stock_image_provider.py`) 양쪽에서 이미지 provider 탐색 순서 중 Pexels/Pixabay 두 개만 무작위로 섞고, Wikimedia/AI 폴백은 그 뒤 순서 고정 유지.
- What was checked: 두 파일의 기존 고정순서 확인(`blogger_free_image.py`의 `pick_image()`, `stock_image_provider.py`의 `find_stock_image()`). 둘 다 `random` 모듈이 import돼 있지 않음을 grep으로 확인.
- What changed: (1) `blogger_free_image.py`: `import html, json, os, re` → `import html, json, os, random, re`; `pick_image()`에서 `pexels_pixabay = [_pexels, _pixabay]; random.shuffle(pexels_pixabay)` 후 `for fn in (*pexels_pixabay, _wikimedia, _ai_free)`로 변경. (2) `stock_image_provider.py`: `import random` 추가; `find_stock_image()`의 provider 리스트를 Pexels/Pixabay 튜플만 별도 리스트로 분리해 `random.shuffle()` 후 Wikimedia를 뒤에 고정 연결. 커밋 `28e9fa2`.
- Evidence: `python3 -c "import ast; ast.parse(...)"` 양쪽 통과. 실제 `import blogger_free_image`, `import stock_image_provider`로 모듈을 로드해 `NameError` 없음을 확인(런타임 레벨 검증, 단순 문법검사 이상). 동일 셔플 로직을 2000회 시뮬레이션해 Pexels가 먼저 오는 비율이 50.0%(1001/2000)로 편향 없음을 확인.
- Activity-ledger task_id: `image-provider-pexels-pixabay-order-randomized-20261009`.
- Schedule/cadence compliance: 이 커밋은 `.github/workflows/publish-blogger-33-now.yml` 등 `on: push` 트리거 파일을 건드리지 않음(의도적으로 분리) — 33개 전체 재발행 flooding 재발 없음. `git status`로 변경 파일이 `scripts/blogger_free_image.py`, `scripts/stock_image_provider.py` 두 개뿐임을 push 전 확인.
- What is still unverified: 실제 라이브 발행(Blogspot/WP 신규 글)에서 Pexels/Pixabay 중 어느 쪽이 실제로 선택됐는지 매 건 로그 기반 교차검증은 아직 안 함(다음 실제 발행 시 "image selected: Pexels/Pixabay ..." 로그 라인으로 확인 가능 — `pick_image()`는 이미 이 로그를 출력함). `stock_image_provider.py`의 `find_stock_image()`는 `print()` 로그가 없어 provider 선택 로그가 WP 쪽엔 없음(기존부터 그랬음, 이번 변경으로 새로 생긴 문제 아님).
- Risks: 없음 — 순수 순서 무작위화이며 각 provider 함수의 동작·게이트(라이선스/관련성/해상도 체크)는 변경하지 않음.
- Next action: 사용자가 Chrome 확장 reload 후 실제 즉시발행 1건(WP 또는 Blogspot)으로 로그에서 어느 provider가 선택됐는지 확인 가능. 이전 미해결 항목(on:push 트리거 구조적 리스크, Blogspot schedule_at 종단 라이브 테스트, Korea365 popup.js 수정 반영 확인)은 여전히 열려 있음 — 별도 작업.

## chrisbot-naver-blogid-fix-and-hot-issue-trending-topic-20261009

- 2026-10-09 20:xx KST — `task_id=chrisbot-naver-blogid-fix-and-hot-issue-trending-topic-20261009`. 사용자가 chrisbot(사용자 PC `C:\Users\huh03\Downloads\wp-blogspot-writer-extension\`, 이 저장소 git 추적 대상 아님) 확장이 네이버 3개+카테고리, 티스토리 5개를 확장프로그램 클릭만으로 발행 가능하도록 준비됐는지 확인·보완을 요청했다.
- 발견한 버그: `sites-data.js`의 네이버 3곳 `blogId`에 크롬 로그인 계정명(huh0303/huh3/huh4)이 그대로 들어가 있었음. `sidepanel.js`의 `postNewUrlFor()`는 `blogId`를 그대로 `blog.naver.com/{blogId}?Redirect=Write` URL에 사용하므로, 원클릭 시 실제 블로그가 아닌 로그인계정명 경로로 이동하게 돼 있었음(2026-10-01 활동원장에 기록된 실제 로그인 검증 결과와 불일치).
- 수정: `blogId`를 실제 블로그 URL 슬러그로 교체 — 부의정석→`k-insight-vietnam`(계정 huh0303), 헬스의정석→`health-standard`(계정 huh3), 생활의정석→`sky-only`(계정 huh4). `chromeAccount` 필드로 로그인계정명은 별도 보존. 이 매핑은 2026-10-01 실측 기록과 사용자가 이번 대화에서 직접 재확인한 내용과 일치. `node --check` 통과.
- 확인: 네이버 3개(각 2개 카테고리, 2번째는 공통으로 "기타핫이슈")·티스토리 5개가 수동모드 `#site` 드롭다운에 이미 개별 등록돼 있고, "⚡ 자동 생성 + 즉시발행 (한번에)" 단일 버튼으로 생성+발행이 끝나는 구조가 기존에 구현돼 있었음(추가 구현 불필요, 확인만).
- 콘텐츠 전략 반영(Chairman 지시): `sidepanel.js`의 `buildTextPrompt()`를 수정 — (1) 네이버 3곳의 2번째 카테고리("기타핫이슈")는 사이트 고유 테마에 묶이지 않고 스포츠·정치·경제·문화·연예·사회 등 전 분야에서 오늘 검색량이 가장 높을 소재를 직접 골라 하루 방문자 100명 이상을 목표로 쓰도록 프롬프트 지시 추가(사실 확인이 필요한 소재는 단정 금지, 체크리스트/대처법 형태 권장). (2) 네이버 1번째 카테고리 + 티스토리 5곳 전체는 사이트 테마는 유지하되 그 안에서 네이버/구글 검색·언급이 많은 구체적 소재를 고르도록 지시 추가. (3) 네이버·티스토리는 100% 한국어로만 작성하도록 명시(기존에도 한국어 작가로 지정돼 있었으나 영어 혼용 금지를 명시적으로 추가). `node --check` 통과.
- Evidence: `node --check` 2개 파일(`sites-data.js`, `sidepanel.js`) 통과. Tistory 5곳 공개 피드를 WebFetch로 직접 확인(k-healthcare/k-vietnam/k-insight-vietnam/k-trip365는 2026-10-07~10-09 최근 발행, `huh0303.tistory.com`(한국생활정보)는 2026-02 이후 신규 글 없음 — 별도 확인 필요 항목으로 분리). Naver 3곳은 Claude in Chrome이 `blog.naver.com`을 안전정책으로 차단해 이번 세션에서 직접 재확인하지 못했고, 매핑은 2026-10-01 실측 기록 + 사용자의 이번 대화 내 재확인으로 뒷받침됨 — 라이브 글쓰기 자체로 검증된 것은 아님.
- Activity-ledger task_id: `chrisbot-naver-blogid-fix-and-hot-issue-trending-topic-20261009`.
- Schedule/cadence compliance: 해당 없음(이 변경은 사용자 PC 로컬 확장 파일이며 GitHub Actions 스케줄과 무관).
- What is still unverified: (1) 실제 확장 reload 후 네이버 3곳 중 원클릭 발행이 로그인 상태까지 포함해 끝까지 성공하는지(특히 N1 huh0303/N2 huh3 계정 로그인 여부는 과거 "미검증/보호조치"로 남아 있었음), (2) "기타핫이슈" 프롬프트가 실제로 적절한 트렌드 소재를 골라내는지 라이브 생성 결과로 확인 필요, (3) `huh0303.tistory.com`(한국생활정보)의 8개월 발행 중단 원인.
- Risks: 없음(프롬프트/데이터 수정만, 발행 로직·게이트는 변경 안 함). 다만 "기타핫이슈" 소재가 사실관계 오류를 낼 위험은 프롬프트에 단정 금지 지시로 완화했으나 100% 보장은 아님 — 생성 결과를 몇 건 검토 권장.
- Next action: 확장 reload 요청, 네이버 3곳 각 1건 실제 발행 테스트(로그인 상태 확인 겸), `huh0303.tistory.com` 중단 원인 확인, "기타핫이슈" 생성 결과 샘플 검토.

## chrisbot-one-click-all-naver-tistory-button-20261009

- 2026-10-09 20:2x KST — `task_id=chrisbot-one-click-all-naver-tistory-button-20261009`. 사용자가 "크리스봇을 액티브(클릭)하면 네이버블로그·티스토리에 자동으로 글이 올라가게" 버튼 하나를 요청("배치 파일 같은 거 만들어달라"). 기존엔 "플랫폼 통합 실행" 드롭다운에서 네이버/티스토리를 각각 따로 골라야 했음.
- 추가: `sidepanel.html`에 새 섹션 "🚀 원클릭 전체발행 — 네이버3+티스토리5" 및 버튼(`runAllDom`) 신설. `sidepanel.js`에 `onRunAllDom()` 함수 신설 — 네이버 3곳+티스토리 5곳(총 8곳)을 순서대로 돌며 각 사이트에 등록된 카테고리 중 하나를 무작위로 골라(네이버는 "기타핫이슈" 포함) `onGenerate()`+`onPublish()`를 그대로 재사용해 즉시 글쓰기+공개발행. 기존 `buildTextPrompt()`의 검색트렌드 지시(이전 작업)가 그대로 적용됨. `manifest.json` 버전 2.4.1→2.5.0, 설명 갱신.
- Evidence: `node --check sidepanel.js` 통과, `manifest.json` JSON 파싱 통과, `sidepanel.html` `<section>`/`</section>` 개수 일치(5/5)로 태그 균형 확인. 실제 Chrome에서 버튼을 눌러 8곳 전체가 끝까지 도는지는 확장 reload 후 라이브 테스트 필요 — 아직 안 함.
- Activity-ledger task_id: `chrisbot-one-click-all-naver-tistory-button-20261009`.
- What is still unverified: 라이브 실행(8곳 순차 글쓰기+발행)이 끝까지 성공하는지, 특히 네이버 N1/N2 로그인 상태가 중간에 막히면 어디서 멈추는지(에러 메시지로 사이트명이 표시되므로 확인 가능).
- Risks: 없음(기존 onGenerate/onPublish 로직 재사용, 새 발행 경로를 만들지 않음). 8곳을 한 번에 돌리므로 총 소요시간이 길어짐(사이트당 생성~10~30초+발행+4초 대기) — 창을 끝까지 열어둬야 함.
- Next action: 확장 reload 후 "🚀 네이버3+티스토리5 전체 지금 발행" 버튼 1회 실행해 8곳 성공/실패 결과 확인.

## naver-persistent-profile-publisher-built-20261009

- 2026-10-09 20:3x KST — `task_id=naver-persistent-profile-publisher-built-20261009`. 사용자가 제3자 저장소(`github.com/boksajang/naverblog-extention`, .bat 런처+스크린샷 공유)를 예시로 들며 "한번 로그인해두면 다음부터 로그인 없이 빠르게" 방식을 요청. 해당 제3자 저장소는 내부 코드를 확인하지 못해 직접 설치/실행하지 않고(미검증 외부 코드 실행 금지), 동일한 결과를 내는 독립 시스템을 Playwright로 신규 제작.
- 위치: 사용자 PC `C:\Users\huh03\Downloads\naver-persistent-publisher\` (이 저장소 git 추적 대상 아님, chrisbot과 완전히 별개의 독립 Node.js 프로젝트).
- 구성: `accounts.json`(네이버 3계정 — chrisbot의 수정된 blogId와 동일하게 k-insight-vietnam/health-standard/sky-only), `naver-dom.js`(chrisbot의 content/naver.js와 동일한 DOM 선택자를 Playwright evaluate 호환 형태로 포팅), `login-once.js`(계정별 영구 브라우저 프로필에 최초 1회 수동 로그인 — 비밀번호는 스크립트가 보지 않음, Playwright가 프로필 폴더에 쿠키/세션 저장), `publish-naver.js`(저장된 프로필 재사용해 Gemini로 글 생성 후 삽입→카테고리→발행까지 자동, chrisbot의 "기타핫이슈 전분야 트렌드/그외 테마+트렌드/100% 한국어" 프롬프트 전략 동일 적용), `1-로그인설정.bat`/`2-발행하기.bat`(사용자용 더블클릭 런처), `README.txt`.
- Evidence: `node --check` 3개 JS 파일 모두 통과. `npm install`로 playwright 패키지 설치 완료(0 vulnerabilities). `npx playwright install chromium` 성공(exit code 0, Chrome for Testing 156.0.8078.4 + ffmpeg + headless shell 다운로드 완료).
- What is still unverified (명시적으로 미완료 상태로 기록): 실제 로그인 플로우(사용자가 직접 브라우저 창에서 로그인)와 실제 발행 플로우(Gemini 생성→네이버 에디터 삽입→카테고리→공개발행)는 사용자의 실제 조작이 필요해 이번 세션에서 라이브로 끝까지 확인하지 못했음. `config.json`도 사용자가 직접 Gemini 키를 채워야 하며 아직 생성 안 됨(`config.example.json`만 존재). "완료"로 기록하지 않음.
- Activity-ledger task_id: `naver-persistent-profile-publisher-built-20261009`.
- Risks: 네이버 에디터 구조가 바뀌면(기존 chrisbot content/naver.js와 동일한 리스크) 선택자가 깨질 수 있음 — 실패 시 단계별로 멈추고 에러 메시지로 어디서 막혔는지 알려주도록 구현(chrisbot과 동일한 fail-safe 정책).
- Next action: 사용자가 `config.json` 생성(Gemini 키 입력) → `1-로그인설정.bat`로 3계정 순서대로 로그인 → `2-발행하기.bat` 1회 실행해 3계정 전부 실제 발행되는지 확인 → 결과 보고받아 선택자/프롬프트 조정.

## blogger-33-concurrency-cancel-fix-20261010
- 증거: publish-blogger-33-now.yml 최근 40 run 중 다수 `cancelled`(같은 concurrency 그룹 대기열은 1개만 유지) — 확장 배치 예약이 조용히 소실.
- 변경: concurrency 그룹에 `github.run_id` 추가(취소 방지, 확장의 백로그 가드 10개가 동시성 제어), push `paths`에서 워크플로우 파일 자신 제거(커밋만으로 33사이트 발행되는 위험 제거; `data/blogger33-run-trigger.txt`는 유지).
- 미검증: 일부 run `failure` 원인(로그 접근 불가, 별도 확인 필요). 소량 예약 시험 미실시.


## tistory-daily-audit-20261021

- `task_id=tistory-daily-audit-20261021`; heartbeat 2026-10-21T16:57:28Z (2026-10-22 01:57 KST) 기준, 2026-10-21 KST Tistory 일일 점검.
- 선택표의 정확한 대상 3곳: `tistory_health_info` (16:53 KST, https://k-healthcare.tistory.com/), `tistory_insurance_lab` (19:27 KST, https://k-insight-vietnam.tistory.com/), `tistory_ktrip365` (21:37 KST, https://k-trip365.tistory.com/).
- GitHub Dispatcher #120은 19:04 KST에 첫 대상만 `dispatched`로 기록했다. 연결된 Tistory Daily Plan은 `PAUSED — quality incident` 상태로 `skipped`; dispatch는 공개 발행 증거가 아니다. 두 번째·세 번째 대상의 예약 영수증은 없었고 다음 Dispatcher #121은 2026-10-22 00:12 KST 실행으로 다음 날 건이다.
- Windows 예약 작업 `Tistory5개_일일자동발행`은 22:45 KST에 종료 코드 0을 반환했으나, 읽기 전용 로컬 상태에는 86개 pending/retry와 해당 날짜 대상의 처리 완료 영수증이 없었다. 종료 코드만으로 공개 성공 처리하지 않았다.
- 공개 RSS 직접 확인: k-healthcare 최신 글 2026-10-18, k-insight-vietnam 2026-10-17, k-trip365 2026-10-10. 2026-10-21 날짜의 새 공개 글은 확인되지 않음. 결론: 공개 발행 확인 0/3, 공개 URL 없음.
- Google Sheets 큐의 셀 데이터는 브라우저의 내보내기/렌더링 경로 차단으로 읽지 못해 대조 미완료. 비밀·인증정보는 기록하지 않음.
- 조치: 실패 작업을 임의 재시도하거나 몰아발행하지 말 것. 품질 일시중지 원인과 dispatcher/로컬 큐 연결을 해결한 뒤 다음 정상 슬롯에서 진행; 선택표 외 대상 추가 금지.


## naver-daily-check-20261022

- `task_id=naver-daily-check-20261022`; heartbeat received 2026-10-21T23:47:34Z = 2026-10-22 08:47 KST.
- Requested destinations: 부의정석 `k-insight-vietnam`, 헬스의정석 `health-standard`, 생활의정석 `sky-only`. Public Naver RSS was checked read-only; no posts dated 2026-10-22 were present (confirmed count 0/3 as of 08:48 KST).
- Latest public RSS items: N1 2026-10-10 10:18 KST, “2026년 숨은 정부 지원금과 환급금 한 번에 조회하고 신청하는 방법”, https://blog.naver.com/k-insight-vietnam/224436711920; N2 2026-10-07 19:39 KST, “콘드로이친 효능과 부작용, 올바른 선택 방법 총정리”, https://blog.naver.com/health-standard/224433862078; N3 2026-10-08 19:20 KST, “2026년 이재명 재판 재개 가능성 검토와 사법부 충돌의 모든 것”, https://blog.naver.com/sky-only/224433905222.
- No 2026-10-22 daily plan or same-day trend brief exists locally; the configured 07:50 KST evidence deadline had passed. No workflow filename containing “naver” was present in the current GitHub workflow directory, and no Naver task other than the PC wake task was found in Windows Task Scheduler.
- Account mapping conflict remains: the 2026-10-09 account registry lists `huh0303/huh3/huh4` as both login IDs and blog IDs, while the user heartbeat, prior daily plans, and earlier ledger mapping use the public blog IDs above. Do not publish until this registry discrepancy is reconciled.
- Read-only opening of the N1 editor URL redirected to the Naver sign-in page; no Naver account was logged in in the inspected Chrome profile. No credentials were entered and no post/editor changes were made.
- Outcome: no drafts were pushed to Naver and no public posts were made. Safe hold due to missing current-day research/plan, account-map discrepancy, and sign-in requirement. User must sign in manually to the intended Naver account; do not request or record a password. Then reconcile the registry and resume at a future valid slot; do not backfill missed posts.

## control-platform-separated-rankings-20261022

- 2026-10-22 KST — `task_id=control-platform-separated-rankings-20261022`. Owner request: rebuild the `control.korea365.org` landing view using the supplied whiteboard as a layout reference, rank each platform separately, and organize SNS by account.
- The latest canonical registries define 68 blog destinations: WordPress general 25, Newsrooms 2, Blogspot 33, Naver 3, Tistory 5. SNS policy has six role rows per platform across YouTube (23 channel records) and TikTok/Threads/Instagram/Facebook (6 policy rows each). `active_roles` contains four roles; Health Shop and Travel Shop are inactive legacy roles. The photograph's handwritten planning counts are not treated as canonical registry values.
- Changed CONTROL to platform tabs with a separate table view and rank sequence for each blog/media platform. Blog ranks use verified previous-KST-day visitors; GSC remains a separate search metric. Missing traffic stays visible but unranked. Media ranks reset per platform and use verified subscriber/follower counts. All six SNS policy rows are exposed per platform, with inactive legacy rows excluded from ranks and account identity/publish authorization shown separately.
- Updated the PM lock with an owner-approved 2026-10-22 override to prior mixed-ranking behavior. No account, publishing permission, or scheduler state was changed; no post was published.
- Changed files: `control_center/control_home.py`, `control_center/templates/control_home.html`, `docs/KOREA365_PM_LOCK_2026-09-29.md`, and this ledger.
- Verification/deployment status: `git diff --check` passed. Read-only registry counts confirmed 23 YouTube inventory rows and six SNS policy rows per each of TikTok, Threads, Instagram, and Facebook, with four active roles per platform. Automated tests and production deployment have not been run. The repository acceptance gate requires focused tests and post-deploy URL/API verification; this main branch snapshot has no generic CONTROL VPS deploy workflow. Next: perform the permitted verification, open a feature PR, then deploy through the approved current VPS route and verify the authenticated CONTROL screen/API.

## control-platform-groups-colors-20261022

- 2026-10-22 KST — Owner clarified that the requested target is `control.korea365.org` and specified the exact display groups: WordPress, Blogspot, Tistory (5), Naver (3), YouTube, TikTok (6), Instagram (6), Threads (6), and Facebook (6). WordPress contains 27 destinations including the two newsroom WordPress sites; newsroom is not a separate UI group.
- Updated the CONTROL ranking view to show only those four blog platform tabs and five media platform tabs, in the requested order. Counts are displayed on each tab and rankings remain isolated by selected platform. Added distinct persistent tab colors, selected colors, section header tints, and row tints per platform.
- Updated this PM lock to record the owner's clarification. At the initial source-only checkpoint, automated tests and live deployment had not run. Existing PR #219 is being updated. Follow-up inspection found the approved production path in `deploy/vps/README.md`: the VPS `korea365-deploy.timer` pulls `origin/main` every 60–70 seconds. This feature branch is not live until it reaches `main`; the acceptance gate still requires focused tests and post-deploy URL/API verification.
- After the owner asked to proceed, updated the CONTROL-focused regression assertions and SNS fixture. Focused subset (`test_control_home_separates_platform_rankings_and_colors`, `test_social_platforms_are_grouped_in_requested_order`, `test_sns_ranking_uses_persisted_official_probe`) passed: 3 passed. Broader nearby suites returned 27 passed, 8 failed; the failures are legacy assertions for older mixed-ranking/API behavior, missing `deploy-to-vps.yml`, and unrelated publishing UI expectations. No unrelated source was changed to mask these failures. Live deployment remains pending merge and post-deploy checks.

## control-github-pages-platform-rankings-20261022

- Owner correction: London Project and `control.korea365.org` must use GitHub, not the Hostinger VPS. The binding GitHub-only migration decision is recorded in `docs/LONDON_PROJECT_GITHUB_ACTIONS_MIGRATION_2026-10-17.md`; prior VPS diagnosis and deployment guidance in this conversation were incorrect and are superseded.
- Verified GitHub Pages configuration through the repository Pages API: published source is `main:/docs`, CNAME is `control.korea365.org`, and status is `built`. The public URL's old HTML title and mixed table match `docs/index.html`. PR #219 changed the Flask `control_center` template but did not change the actual Pages entrypoint, which explains why the public page stayed old.
- Correct production change is in `docs/index.html`: separate colored tabs and independent rank sequences for WordPress, Blogspot, Tistory, Naver, YouTube, TikTok, Instagram, Threads, and Facebook; SNS rows are filtered by account platform. Blog rankings remain within the selected platform; missing metrics are unranked.
- Found the public dashboard collector intentionally omitted `theseouljournal.com` and only admitted one WordPress newsroom. Updated `scripts/daily_dashboard.py` to include both canonical WordPress newsrooms from `config/automation_hub_sites.json`, yielding the intended WordPress 27 total while preserving the separate Seoul Journal Blogspot destination. The existing `daily-dashboard` GitHub Actions workflow is triggered by changes to this script or the Pages index and refreshes `docs/dashboard.json` using its GitHub environment secrets; no VPS is involved.
- PR #220 merged as `d9de7d9e`. GitHub Actions daily dashboard run `39721917057` succeeded and wrote data commit `925f7384`; the resulting canonical counts are 68 blogs: WordPress 27, Blogspot 33, Tistory 5, Naver 3. GitHub Pages run `39721970242` completed successfully after a first Pages build was cancelled by the overlapping data refresh.
- Public root verification after deployment: heading and both tab sets loaded; counts were WordPress 27, Blogspot 33, Tistory 5, Naver 3, YouTube 23, and TikTok/Instagram/Threads/Facebook 6 each. Browser tab interaction showed TikTok's six rows only; its current follower metrics were unavailable, so those rows were unranked.
- A follow-up policy review found the static root was still ranking blogs by GSC when visitor metrics were absent, contrary to Section 9's owner-approved rule that GSC is not a visitor metric. The current follow-up adds a GitHub Pages visitor snapshot generated from the existing daily visitor report, ranks blog rows only where that visitor value is verified, and leaves GSC as separate context. `data/blogger_traffic_latest.json` was stale (2026-09-11) and is excluded; no stale Blogspot counters are presented as current. Current branch `docs/record-control-pages-release-20261022`; this final visitor-rank correction will be verified on the live page after its Pages build.

## control-pages-live-verification-20261022

- 2026-10-22 KST — Follow-up live check after GitHub Pages run `39722477149` completed successfully (build/deploy jobs both success). Public root `https://control.korea365.org/` serves title `Korea365 통제실 · 플랫폼별 순위`; platform tabs and static JSON load from GitHub Pages.
- Live registries show WordPress 27, Blogspot 33, Tistory 5, Naver 3, YouTube 23, and TikTok/Instagram/Threads/Facebook 6 entries each. The public visitor snapshot generated 2026-10-22 09:34 KST reports verified previous-day (2026-10-21) visitor values for 22 sites; remaining rows stay unranked. Search Console clicks/impressions remain separate from visitor counts.
- Important unresolved account identity mismatch: neither `docs/social_inventory.json` nor `docs/social_metrics.json` includes a YouTube channel named or handled as Seoul Journal, despite the current YouTube total of 23. GitHub search finds Seoul Journal newsroom/editorial records but no YouTube channel ID or URL. Do not assign a guessed channel or replace another channel. Update the inventory and re-run the existing public metrics workflow once the canonical YouTube channel URL/ID is located.
- Current social API snapshot (`docs/social_metrics.json`, 2026-10-22 09:46 KST) reports YouTube 23 `ok`; TikTok 2 `auth_needed` and 4 `not_created_or_unverified`; Instagram 6 `auth_needed`; Threads 4 `auth_needed` and 2 `not_created_or_unverified`; Facebook 3 `auth_needed` and 3 `not_created_or_unverified`. The UI lists the six inventory rows per platform, but these statuses mean follower metrics/account verification are not complete for most non-YouTube rows. Existing collector workflow `.github/workflows/social-public-metrics.yml` runs daily via GitHub Actions with repository secrets; do not request credentials in chat.
- No VPS/DC/PowerShell connection is required for the public control page. Its content and metrics are hosted by GitHub Pages/Actions. Immediate next action: reconcile the Seoul Journal YouTube identity against the exact public channel URL/ID in the London project records, then refresh the static inventory and metrics.


## tistory-daily-audit-20261022

- `task_id=tistory-daily-audit-20261022`; heartbeat received 2026-10-23T01:19:10Z (2026-10-23 10:19 KST), checking the exact 2026-10-22 KST selection.
- Selection: `tistory_ktrip365` 09:14 KST (`https://k-trip365.tistory.com/`), `tistory_health_info` 14:41 KST (`https://k-healthcare.tistory.com/`), and `tistory_finance_housing` 18:41 KST (`https://k-vietnam.tistory.com/`). No `data/tistory-daily-plans/2026-10-22.json` exists.
- All three GitHub slot receipts say `dispatched`, but were reserved late: Ktrip at 13:35:40 KST; Health and Finance/Housing at 19:05:46 KST. Dispatcher workflow run `39760470365` succeeded as dispatch infrastructure only. Its log shows Health and Finance/Housing reservations; Ktrip receipt is in its own dated JSON. Neither workflow success nor reservation proves publication.
- Daily Plan runs `39760502132` and `39760509357` both completed with the `emergency-pause` job skipped; canonical workflow name/comment states `PAUSED — quality incident`. No content generation/publication is proven by these runs.
- Read-only local runner status had no job IDs for 2026-10-22 or 2026-10-23. Windows task `Tistory5개_일일자동발행` was found in Running state at 2026-10-23 08:19 Bangkok / 10:19 KST; this is after the audited date, and no task-run output proving an Oct22 publication was available. Google Sheets queue remained unreadable through the connected browser export path, so that reconciliation is incomplete.
- Direct public RSS checks: Ktrip latest item remains dated 2026-10-10; Health latest 2026-10-18; Finance/Housing latest 2026-10-18. No Oct22 public post was present on any of the three exact destination feeds at check time. Result: verified public publications 0/3; no public URLs to report.
- No retries or catch-up publishing were triggered. Resume only after the paused quality gate and queue/receipt path are repaired; do not add sites or backfill missed slots.


## naver-daily-check-20261023

- `task_id=naver-daily-check-20261023`; heartbeat received 2026-10-23T01:25:25Z = 10:25 KST. Read-only check for N1 `k-insight-vietnam`, N2 `health-standard`, N3 `sky-only`.
- Registry mapping confirms N1 login/blog `huh0303` → `k-insight-vietnam`; N2 `huh3` → `health-standard`; N3 `huh4` → `sky-only`. This is only the configured mapping, not proof that the current browser session is logged into those accounts.
- No GitHub `data/naver-daily-plans/2026-10-23.json` or `data/naver-trend-brief/2026-10-23.json` was present. By check time the 07:07–07:50 KST same-day research window had passed; no account-specific current-day topics were validated.
- Direct public Naver RSS checks show no Oct23 item among the latest entries. Latest public item dates: N1 Oct10, N2 Oct7, N3 Oct8 (all KST). Today’s confirmed publish count: 0/3 so far.
- The browser state check timed out twice, so current login identity/CAPTCHA and exact editors could not be verified. No draft was inserted and nothing was publicly published. No backfill was attempted. Do not publish until current login matches the intended account and same-day evidence/source and editorial checks are available; proceed at a future valid slot rather than rushing a late unverified article.


## tistory-daily-audit-20261023

- `task_id=tistory-daily-audit-20261023`; heartbeat received 2026-10-23T16:50:51Z (2026-10-24 01:50 KST), reconciling exactly the persisted 2026-10-23 selection.
- Selected targets/mappings: `tistory_ktrip365` → `https://k-trip365.tistory.com/` at 11:02 KST; `tistory_insurance_lab` → `https://k-insight-vietnam.tistory.com/` at 12:59 KST; `tistory_finance_housing` → `https://k-vietnam.tistory.com/` at 18:11 KST. Daily plan JSON is absent.
- GitHub reservations: Ktrip and Insurance Lab both dispatched at 13:40:47 KST, late to their slots; Finance/Housing dispatched at 18:59:38 KST, also late. The dispatcher workflow jobs completed successfully, which confirms dispatch infrastructure only. Tistory Daily Plan remains paused for the recorded quality incident; no generation/publication receipt was found in its plan file.
- Public verification: Ktrip RSS latest remains 2026-10-10; Finance/Housing RSS latest remains 2026-10-18. Insurance Lab RSS exposes an Oct23 19:08:15 KST post titled “2026 정부지원 의료비 청구 핵심 가이드: 실손보험과 재난적의료비 차이점 및 신청 방법”; its exact public URL returned HTTP 200 and contains the title: https://k-insight-vietnam.tistory.com/entry/2026-%EC%A0%95%EB%B6%80%EC%A7%80%EC%9B%90-%EC%9D%98%EB%A3%8C%EB%B9%84-%EC%B2%AD%EA%B5%AC-%ED%95%B5%EC%8B%AC-%EA%B0%80%EC%9D%B4%EB%93%9C-%EC%8B%A4%EC%86%90%EB%B3%B4%ED%97%98%EA%B3%BC-%EC%9E%AC%EB%82%9C%EC%A0%81%EC%9D%98%EB%A3%8C%EB%B9%84-%EC%B0%A8%EC%9D%B4%EC%A0%90-%EB%B0%8F-%EC%8B%A0%EC%B2%AD-%EB%B0%A9%EB%B2%95. Verified public result: 1/3.
- Local `tistory_local_runner.py status` returned no `2026-10-23` job IDs. Windows task `Tistory5개_일일자동발행` last ran 2026-10-23 23:45 KST with result 0, but no matching local receipt; task exit status is not publication proof. Google Sheets queue data remains unavailable through the connected browser/export path.
- No retry or catch-up post was triggered. Keep any remaining two selections closed for this date; fix paused plan/queue evidence before future selected slots.


## naver-daily-check-20261024

- `task_id=naver-daily-check-20261024`; heartbeat received 2026-10-24T00:09:43Z = 09:09 KST. Read-only check for N1 `k-insight-vietnam`, N2 `health-standard`, N3 `sky-only`.
- Registry mapping remains N1 `huh0303` → `k-insight-vietnam`; N2 `huh3` → `health-standard`; N3 `huh4` → `sky-only` (configured mapping, not live session proof).
- No `data/naver-daily-plans/2026-10-24.json` or `data/naver-trend-brief/2026-10-24.json` exists. Public RSS latest dates are N1 Oct10, N2 Oct7, N3 Oct8 (KST), so confirmed Oct24 published count is 0/3 as of 09:09 KST.
- Browser state inspection timed out twice; current account identity, CAPTCHA and editor could not be checked. No draft/editor change or publication was made. The Naver sign-in page was queued to the current Codex browser panel for the user; no credentials were requested or handled. Must verify each account/blog pairing after the user completes sign-in before any publication.
- Same-day research window (07:07–07:50 KST) was missed and no evidence-backed plan exists. No late or backfill posts attempted. Next action: user completes intended Naver sign-in in the queued browser; resume with current evidence at a future valid slot, after plan/duplicate/source checks.


## tistory-daily-audit-20261024

- `task_id=tistory-daily-audit-20261024`; heartbeat received 2026-10-24T19:30:15Z (2026-10-25 04:30 KST), reconciling exact 2026-10-24 selection.
- Selected targets and mappings: `tistory_health_info` → https://k-healthcare.tistory.com/ (10:03 KST); `tistory_life365` → https://huh0303.tistory.com/ (12:26 KST); `tistory_ktrip365` → https://k-trip365.tistory.com/ (20:57 KST). No `data/tistory-daily-plans/2026-10-24.json` exists.
- GitHub slot receipts: Health and Life dispatched 10:34:32 KST, both after their scheduled slots; Ktrip dispatched 21:38:40 KST, also late. Dispatcher receipts prove dispatch only, not article generation or publication. Tistory Daily Plan remains quality-paused; no publish receipt located.
- Direct public RSS checks: Health latest is dated Oct18; Life latest Oct23 19:17 KST; Ktrip latest Oct10. None has an Oct24 publication. Verified public publication count: 0/3.
- Read-only local runner has no Oct24 job IDs. Windows task's latest execution is Oct25 07:17 Bangkok (=09:17 KST), after the audited day, and it was still Running at check; no Oct24 publication receipt can be inferred. Google Sheets queue remains unavailable through the connected browser/export path.
- No retries or catch-up publications were initiated. Keep the three Oct24 slots closed; resolve the paused content plan and dispatch-to-publication receipt gap before future runs.


## naver-daily-check-20261025

- `task_id=naver-daily-check-20261025`; heartbeat received 2026-10-25T00:18:33Z = 09:18 KST. Checked public blogs N1 `k-insight-vietnam`, N2 `health-standard`, N3 `sky-only`.
- No `data/naver-daily-plans/2026-10-25.json` or `data/naver-trend-brief/2026-10-25.json` exists. The same-day trend window 07:07–07:50 KST has passed; current evidence-backed topics were not available.
- Direct Naver RSS shows 0 posts dated Oct25 in each blog. Latest entries: N1 Oct10 (“2026년 숨은 정부 지원금과 환급금 한 번에 조회하고 신청하는 방법”); N2 Oct7 (“콘드로이친 효능과 부작용, 올바른 선택 방법 총정리”); N3 Oct8 (“2026년 이재명 재판 재개 가능성 검토와 사법부 충돌의 모든 것”). Confirmed Oct25 count: 0/3 so far.
- Browser session status could not be inspected: the CUA state call failed before returning browser state. A Naver login page had been queued to the current Codex panel in the prior check, but whether it opened or an account logged in remains unknown. No account has been assumed; no editor insertion or publication performed.
- The running prompt's per-site cadence (N1 1, N2 1, N3 1–5) differs from checked-in automation config (N1/N2 3–4; N3 8–10). No new plan was generated to avoid scheduling above the current instruction or publishing without today's source evidence.
- Next step: repair/restore same-day plan and browser-session verification, then resume only at a future valid slot. No catch-up posts attempted; credentials were not read or requested.


## tistory-daily-audit-20261025

- `task_id=tistory-daily-audit-20261025`; heartbeat received 2026-10-25T17:00:12Z (2026-10-26 02:00 KST), auditing the exact 2026-10-25 persisted selection.
- Selected targets: `tistory_health_info` → https://k-healthcare.tistory.com/ at 09:43 KST; `tistory_ktrip365` → https://k-trip365.tistory.com/ at 11:39 KST; `tistory_finance_housing` → https://k-vietnam.tistory.com/ at 21:46 KST. `data/tistory-daily-plans/2026-10-25.json` is absent. Canonical workflow file remains `PAUSED — quality incident`.
- Dispatcher receipts found for Health (dispatched 10:05:05 KST) and Ktrip (15:04:38 KST), both after their scheduled slots. Finance/Housing has no slot receipt. These are dispatch statuses only, not publication proof.
- Direct public RSS: Health latest remains Oct18; Ktrip Oct10; Finance/Housing Oct18. No Oct25 post on the three exact feeds; verified public publications 0/3.
- Local runner status had no Oct25 jobs. Windows scheduled task last ran Oct25 23:58 KST with exit result 0, but there is no matching local receipt and no public result; exit code alone is insufficient. Google Sheets queue remains unverified; the connected browser export path was blocked on prior checks.
- No retries or catch-up posting were triggered. Keep the date closed; resolve the paused plan and missing dispatch/receipt path before future runs.


## naver-daily-check-20261026

- `task_id=naver-daily-check-20261026`; heartbeat received 2026-10-26T01:05:26Z = 10:05 KST. Checked N1 `k-insight-vietnam`, N2 `health-standard`, N3 `sky-only` via their public Naver RSS.
- No `data/naver-daily-plans/2026-10-26.json` or `data/naver-trend-brief/2026-10-26.json` exists. The 07:07–07:50 KST trend window has passed. No same-day posts in any feed (0/3 as of 10:05 KST); latest public items remain N1 Oct10, N2 Oct7, N3 Oct8.
- Current prompt cadence (N1 1/day, N2 1/day, N3 1–5/day) still differs from checked-in configuration (N1/N2 3–4, N3 8–10). No plan was generated or post drafted/published while this mismatch, missing current-day evidence, and unavailable browser session remain unresolved. Prior CUA state inspection failed; no fresh login-state proof.
- No catch-up posting. The same-day research and account-session blockers remain; keep the current date on safe hold rather than publish unverified content.


## tistory-daily-audit-20261026

- `task_id=tistory-daily-audit-20261026`; heartbeat received 2026-10-27T01:21:52Z (2026-10-27 10:21 KST), auditing the exact 2026-10-26 selection.
- Selected: `tistory_finance_housing` → https://k-vietnam.tistory.com/ (09:48 KST); `tistory_insurance_lab` → https://k-insight-vietnam.tistory.com/ (11:54 KST); `tistory_ktrip365` → https://k-trip365.tistory.com/ (16:02 KST). Daily plan JSON is absent; canonical `tistory-daily-plan.yml` remains paused for the quality incident.
- Slot receipts: Finance/Housing dispatched 10:06:38 KST (late); Ktrip dispatched 23:10:51 KST (late); Insurance Lab has no receipt. Dispatcher is not publication evidence.
- Direct RSS checks found no Oct26 posts on any of the three selected sites (0/3). Latest items remain Finance/Housing Oct18, Insurance Lab Oct23, and Ktrip Oct10. No public URLs for Oct26.
- Local runner has no Oct26 job IDs. Windows task's current latest run is Oct27 08:20 Bangkok and was running at audit time; it does not prove an Oct26 publication. Google Sheets queue remains unverified through the previously blocked export path.
- No retries or catch-up posts were started. This is the same paused-plan/late-dispatch failure pattern; no new public result or user action arose in this check.


## naver-daily-check-20261027

- `task_id=naver-daily-check-20261027`; heartbeat received 2026-10-27T01:23:22Z = 10:23 KST. Checked public RSS for N1 `k-insight-vietnam`, N2 `health-standard`, and N3 `sky-only`.
- No Oct27 daily plan or trend brief exists. The 07:07–07:50 KST research window has passed. Current-day public RSS count is 0/3; latest items remain Oct10, Oct7, and Oct8 respectively.
- This repeats the prior day's same blocker: missing daily plan/research and stale Naver cadence settings vs the active automation prompt. No login/session proof; no posts/drafts or catch-up publishing were attempted. No material state change or new user action was identified.


## tistory-daily-audit-20261028

- task_id=`tistory-daily-audit-20261028`; heartbeat `2026-10-28T21:38:15Z` = 2026-10-29 06:38 KST. Audited the exact saved 2026-10-28 selection.
- Selected sites/slots: `tistory_health_info` 09:57 KST, `tistory_insurance_lab` 16:27 KST, `tistory_finance_housing` 19:22 KST. Mappings verified by the project registry/history: `k-healthcare.tistory.com`, `k-insight-vietnam.tistory.com`, `k-vietnam.tistory.com` respectively.
- Daily plan JSON for 2026-10-28 is absent. The canonical `.github/workflows/tistory-daily-plan.yml` is explicitly `PAUSED — quality incident`, with its emergency-pause job disabled. The three dated slot receipts say `dispatched`, but were recorded late: Health 14:31 KST; Insurance Lab and Finance/Housing 21:43 KST. Receipts do not prove generation or publication. The connected Sheets read found no rows whose job/run keys matched the selected 2026-10-28 or current 2026-10-29 random3 keys. Workflow run-level logs were not available from the connected read path, so no workflow success is claimed.
- Direct RSS checks for the three exact destinations show latest public entries dated Oct18 (Health), Oct23 (Insurance Lab), and Oct18 (Finance/Housing); none has an Oct28 post. Verified public publication count for the selected date: 0/3; no public URLs exist to report.
- Read-only inspection of the local runner queue found no Oct28/Oct29 job IDs. It contains five `2026-09-04` jobs in retry state with 203–285 attempts and five pending Sheets outbox results; each retry error is `tistory_editor_error` caused by the image ALT validation remaining unresolved. No receipt or public post is associated with the Oct28 selection. These are stale queue items and must not be treated as the day's selected work.
- Windows task `Tistory5개_일일자동발행` was found running `tistory_local_runner.py run --max-jobs 5 --gap-seconds 600` despite the daily-plan pause and absence of current selection keys. The exact runner process was stopped, then the scheduled task was disabled to prevent it from consuming stale pending/retry jobs. Final task state verified `Disabled`; no matching runner process remained. This is a temporary safety hold pending queue cleanup and an explicit re-enable after the paused workflow is repaired.
- No posts were retried or backfilled. Required next action: clear/archive stale jobs and outbox items after reconciliation, repair the ALT validation issue and paused-plan quality gate, verify today's intended three queue rows, then explicitly re-enable the Windows task. Google Sheets row-level publication details are unverified beyond the no-matching-key query; public RSS is the publication evidence.


## naver-daily-check-20261029

- task_id=`naver-daily-check-20261029`; heartbeat `2026-10-29T10:35:52Z` = 2026-10-29 19:35 KST. Checked N1 `k-insight-vietnam`, N2 `health-standard`, N3 `sky-only`.
- No `data/naver-daily-plans/2026-10-29.json` or `data/naver-trend-brief/2026-10-29.json` exists. The required same-day research window (07:07–07:50 KST) has passed; no evidence-backed plan is available. No late/backfill publication was attempted.
- Direct public Naver RSS checks returned zero Oct29 items for all three blogs. Latest public items remain N1 Oct10 01:18 KST, N2 Oct7 10:39 KST, and N3 Oct8 10:20 KST. Confirmed Oct29 count: 0/3; no new public URLs.
- Current Chrome inventory showed YouTube/GitHub tabs but no Naver editor; the active Naver account-to-blog identity could not be confirmed. No draft was inserted and no post was published.
- Current heartbeat quota (N1 one/day, N2 one/day, N3 1–5/day) still differs from the locked scope's prior 3–4 / 3–4 / 8–10 cadence. No configuration change was made; no schedule was created above the current heartbeat quota.
- Next action: prepare the next day's trend brief during the configured morning window, confirm the live Naver account/blog pair before any editor action, and proceed only with a same-day validated plan and publication slot.


## tistory-daily-audit-20261029

- task_id=`tistory-daily-audit-20261029`; heartbeat `2026-10-30T03:53:03Z` = 2026-10-30 12:53 KST. Audited the exact saved 2026-10-29 selection.
- Selected: `tistory_life365` → `https://huh0303.tistory.com/` at 08:36 KST; `tistory_insurance_lab` → `https://k-insight-vietnam.tistory.com/` at 11:16 KST; `tistory_finance_housing` → `https://k-vietnam.tistory.com/` at 22:12 KST. The daily plan file is absent; canonical `tistory-daily-plan.yml` remains paused for the quality incident.
- Dated slot receipts: Life365 and Insurance Lab were marked `dispatched` together at 14:39 KST, after their slots; Finance/Housing has no receipt. Dispatch is not proof of generation or publication. Google Sheets contains no rows matching the 2026-10-29 run keys. No matching Oct29 local runner jobs exist.
- Direct RSS checks of the three exact sites found no Oct29 posts (0/3): Life365 latest Oct23 19:17 KST, Insurance Lab latest Oct23 19:08 KST, Finance/Housing latest Oct18 17:36 KST. No public URLs to report.
- Windows task `Tistory5개_일일자동발행` remains disabled and no local runner process is active. The local queue still has five old outbox rows from the previously documented 2026-09-04 ALT-validation failures. No stale job was retried.

## tistory-daily-progress-20261030

- task_id=`tistory-daily-progress-20261030`; heartbeat `2026-10-30T03:53:03Z` = 2026-10-30 12:53 KST; interim check of the exact 2026-10-30 selection.
- Selected: `tistory_finance_housing` 10:11 KST, `tistory_ktrip365` 11:49 KST, `tistory_life365` 22:44 KST. The daily plan file is absent. The first two slots have passed; none of the three dated dispatch receipts or Sheets run-key rows exists at check time. Windows task remains disabled; no local runner process is active.
- Direct RSS showed no Oct30 post on any selected site (0/3 as of 12:53 KST); latest public posts remain Finance/Housing Oct18, Ktrip Oct10, and Life365 Oct23. No public URLs to report.
- No retry or catch-up was initiated. The remaining 22:44 slot cannot complete through the disabled local task unless the queue/quality gate is repaired and the authorized schedule is re-enabled. Keep the task disabled while stale queue/outbox items remain.


## naver-daily-check-20261030

- task_id=`naver-daily-check-20261030`; heartbeat `2026-10-30T03:58:30Z` = 2026-10-30 12:58 KST. Checked N1 `k-insight-vietnam`, N2 `health-standard`, N3 `sky-only`.
- No `data/naver-daily-plans/2026-10-30.json` or `data/naver-trend-brief/2026-10-30.json` exists. The required same-day 07:07–07:50 KST research window has passed; no evidence-backed plan is available. No late/backfill posting was attempted and no draft was inserted.
- Direct public RSS checks show zero Oct30 posts. Latest public items remain N1 Oct10 01:18 KST, N2 Oct7 10:39 KST, and N3 Oct8 10:20 KST. Confirmed Oct30 publication count: 0/3; no new URLs.
- Current Chrome tabs contain no Naver blog editor/login. The live account-to-blog session is unverified, so no post was published. No credentials were requested or handled.
- Next action: resume at the next valid morning research window after a same-day brief is available; verify the target blog identity in the live editor before any manual publication. No catch-up posting.


## tistory-daily-audit-20261030

- task_id=`tistory-daily-audit-20261030`; heartbeat `2026-10-31T00:40:04Z` = 2026-10-31 09:40 KST. Audited only the persisted 2026-10-30 selection: `tistory_finance_housing` (10:11 KST), `tistory_ktrip365` (11:49 KST), and `tistory_life365` (22:44 KST).
- The canonical `tistory-daily-plan.yml` remains explicitly paused for the quality incident; `data/tistory-daily-plans/2026-10-30.json` is absent. GitHub contains two slot receipts, Finance/Housing and K-Trip365, both marked `dispatched` at 2026-10-30 14:38:54 KST, after their selected slots. Corresponding workflow runs `41009597888` and `41009603432` both completed with conclusion `skipped`; their sole `emergency-pause` job was skipped. Dispatch did not create or publish posts. The selected Life365 slot has no slot receipt and was not dispatched.
- Direct public RSS checks for the exact mapped sites (`k-vietnam.tistory.com`, `k-trip365.tistory.com`, `huh0303.tistory.com`) found no items dated 2026-10-30. Verified publication count: 0/3; no public URLs to report.
- Windows task `Tistory5개_일일자동발행` is Disabled; no Tistory runner process is active. The local SQLite queue currently has 0 jobs and 0 outbox rows. Google Sheets could not be inspected in this environment because the local Sheets ID/OAuth configuration is absent; no claim is made about its rows.
- No retry, catch-up, or task re-enable was performed. Required recovery before resuming: repair and validate the quality gate, confirm the Google Sheets connection and queue rows, then explicitly restore the planned dispatcher/local schedule; do not replay the missed Oct30 slots.


## naver-daily-check-20261031

- task_id=`naver-daily-check-20261031`; heartbeat `2026-10-31T00:44:04Z` = 2026-10-31 09:44 KST. Checked N1 `k-insight-vietnam`, N2 `health-standard`, N3 `sky-only`.
- The same-day `data/naver-daily-plans/2026-10-31.json` and `data/naver-trend-brief/2026-10-31.json` are absent. The configured 07:07–07:50 KST same-day research window has passed; no trend-backed plan or late/backfill draft was created.
- Direct RSS checks found no Oct31 posts (0/3). Latest public posts: N1 Oct10 01:18 KST, N2 Oct7 10:39 KST, N3 Oct8 10:20 KST. No new URLs.
- Current Chrome profile is `huh0303@gmail.com`, but its open tabs are Coupang/Gmail and no Naver editor is open; the live account-to-blog match is unverified. No content was inserted or published, and no credentials were requested or handled.
- The current heartbeat quota remains N1 1/day, N2 1/day, N3 1–5/day; the existing config contains a different network cadence. No config or schedule was changed. Resume only in the next valid same-day research window after a verified trend brief/plan exists and the target account is confirmed in its editor; do not catch up today.


## khealth-coupang-latest100-20261031-1104-kst

- Request received 2026-10-31 11:04 KST: execute Coupang affiliate placements across K-Health365's latest 100 posts, preserve featured images, run GitHub Actions, and verify all saved posts.
- Reviewed the committed latest-100 report: inventory has 100 published posts; 25 likely product-intent posts. It records prior cards on posts 7310 and 7291 and an existing matching card on 7314; these prior changes were not re-verified in this task.
- Blocked before new content writes. The repository has a single-post Omega-3 pilot workflow for post 7310 and a separate read-only inventory workflow, but no matching 100-post batch write workflow. Current WordPress connector connection reports read access only. No compatible Actions dispatch tool is available in the connected GitHub integration.
- Verified product assets are incomplete for the 25 likely product-intent posts; the plan and rollout report also disagree on the current verified link inventory (chondroitin vs Omega-3). No URLs or images were invented/reused for other categories; the other 75 posts were not force-filled with unrelated products.
- This task initiated 0 Actions runs, made 0 post edits, uploaded 0 media files, and performed 0 saved-readback verifications. Existing featured images were untouched.
- Durable execution report: `reports/k-health365-latest100-coupang-execution-2026-10-31.md` (commit 056fad886a97efae450f9c6377aaf28d11baea83).
- Next action: reconcile the verified-link inventory, gather account-generated links and image-rights evidence for relevant offers, prepare a dry-run manifest, and implement a pilot-first idempotent batch workflow with featured-media preservation and per-post read-back.


## 2026-10-31 — WordPress connector removal

- 사용자의 명시적 요청으로 ChatGPT의 WordPress connector 앱 연결을 제거했다.
- GitHub `main`에서 운영 지침을 직접 REST API/승인된 클라우드 실행 경로로 변경하고, 구형 연결 전용 지침 파일과 설정 플래그를 삭제했다.
- 기존 작업 결과와 포스트 콘텐츠는 변경하지 않았다. Git 커밋 이력은 감사 추적을 위해 유지한다.

## 2026-11-01 OliveYoungKorea + Kskin365 cleanup and affiliate task
- task_id: oliveyoung-kskin365-cleanup-20261101
- Scope: WordPress OliveYoungKorea + Kskin365; DC + PowerShell; WPVibe prohibited.
- Public read-only audit: OliveYoungKorea 63 posts, 0 duplicate title groups, 7 repeated cross-post inline-image groups, 0 within-post duplicates. Kskin365 103 posts, 1 duplicate title group (IDs 2897/2905), 4 repeated cross-post inline-image groups, 1 within-post repeated image case (ID 1582).
- Proposed Kskin365 #2905 retitle: Niacinamide 2%, 5%, and 10%: Choosing the Right Concentration for Korean Skincare.
- Safety: retain posts and media-library originals; remove only repeated inline blocks after audit; preserve all other post fields; verify authenticated read-back.
- Artifacts: reports/oliveyoung-kskin365-editorial-audit-2026-11-01.json; scripts/oliveyoung_kskin365_editorial_cleanup.py; .github/workflows/oliveyoung-kskin365-editorial-cleanup.yml; docs/OLIVEYOUNG_KSKIN365_CLEANUP_2026-11-01.md.
- Live edits and affiliate placements remain pending until authenticated update and public verification.

## 2026-11-01 OliveYoungKorea + Kskin365 Coupang Partners all-post rollout
- task_id: oliveyoung-kskin365-coupang-all-posts-20261101
- Published post scope refreshed after cleanup: OliveYoungKorea 64, Kskin365 104, total 168.
- Verified product pool: 45 unique products with account-generated Coupang Partners URLs and official image creatives; 50 searches prepared, 47 captured, 1 duplicate product deduplicated and 1 generic non-matching item excluded.
- Product mapping: 8 unique products per post, 1,344 planned placements; 168/168 combinations unique. Selection mix: 3 topical, 2 daily essentials, 2 premium/high-ticket, 1 randomized, frequency-balanced.
- Editorial cleanup applied and verified: OliveYoungKorea 8 posts; Kskin365 8 posts. No posts or media-library assets deleted.
- Affiliate insertion script and workflow: scripts/oliveyoung_kskin365_insert_coupang.py; .github/workflows/oliveyoung-kskin365-coupang-insert.yml. Run dry_run before apply; final public verification required.
- Product pool: data/affiliate/oliveyoung-kskin365-verified-product-pool.json; placement map: reports/oliveyoung-kskin365-affiliate-placement-map-2026-11-01.json.
- WPVibe remains prohibited; DC + PowerShell required.


## seoulmall-omnichannel-rollout-20261104

- User authorized execution of the SeoulMall storefront completion and omnichannel rollout. Locked order: SeoulMall storefront; K-trip365.com; JobKorea365.com; JobKoreaGlobal.com; KoreaWedding365.com; KStudy365.com; StudyInKorea365.com; K-Health365.com; then all eligible websites and YouTube/TikTok/Facebook/Instagram/Threads channels registered in control.korea365.org.
- Brand standard: SEOUL MALL / “Beyond BTS, Discover Korea.” Six collections: K-Beauty, K-Health, K-Tour, K-Hotels, K-Digitals, K-Life. Initial target 20 products total with images and verified account-generated Coupang tracking links. Actual tours/hotels only in K-Tour/K-Hotels; accessories belong in K-Life.
- Live browser inspection: SeoulMall display name and slogan are present; public store slug remains seoulshop; five legacy collections contain two products each (10 total). No six-category rename or 20-product storefront completion is verified yet.
- Local PC ChrisHUH is online. Repo C:\Users\huh03\LondonProject, branch main initially ahead 1 of origin/main; working tree contains many existing uncommitted/untracked changes. Do not reset, clean, or bulk-stage unrelated files. Existing Coupang master product file has account-generated entries but requires deduplication/category audit before storefront selection.
- Existing K-trip365 backfill preview is blocked by missing site-specific catalog ktrip365-affiliate-matrix.json; no bulk post update is authorized until catalog and dry-run checks pass.
- Existing preflight (generated 2026-11-03) is preview-only (live_writes_enabled=false); 23 YouTube channels listed; social publish connections show 0 for TikTok, Instagram, Threads and Facebook. Treat as stale baseline and re-run before rollout. Do not claim social publication without receipts.
- Power settings changed on AC: standby timeout = Never (0); hibernate timeout = Never (0). Monitor may turn off; PC must remain awake and powered for local DC/PS work. Reverify after reboot or power-plan change.
- Next actions: audit master products (deduplicate, count per category, check image/link fields); finalize SeoulMall six collections and add 20 products through authenticated Coupang portal; verify public store; then build/test reusable responsive banner component and apply to K-trip365 first, followed by the locked site sequence. Keep all writes backed up and verified.


## seoulmall-global-link-rollout-20261104-user-directive
- 2026-11-04 KST — 사용자가 서울몰의 목적을 명확히 확정: 보유/등록된 모든 WordPress, Blogspot, YouTube, TikTok, Facebook, Instagram, Threads의 기존 콘텐츠와 향후 신규 콘텐츠에 SeoulMall 링크를 삽입한다.
- 오늘 실행 순서는 사용자 지정 순서로 고정: **WordPress → Blogspot → YouTube → TikTok → Facebook → Instagram → Threads**. 기존의 다른 플랫폼 순서가 있으면 이 지시가 우선한다.
- 사용자는 공개 스토어 slug를 `seoulshop`에서 `seoulmall`로 바꾸라고 명시했다. 현재 검증된 URL은 여전히 `https://influencers.coupang.com/s/seoulshop`; `https://influencers.coupang.com/s/seoulmall`은 아직 확인되지 않았다. 인증된 스토어 설정에서 변경 가능 여부를 확인하고, UI에 변경 기능이 없으면 쿠팡 공식 지원에 변경 요청한다. 새 URL이 실제로 열리고 사용자 스토어를 표시하기 전에는 새 주소를 콘텐츠에 삽입하지 않는다.
- 플랫폼별 적용 방식은 assistant가 판단한다: WordPress/Blogspot은 반응형 배너·CTA, YouTube는 채널 링크 및 영상 설명란, SNS는 각 플랫폼이 허용하는 프로필/바이오/게시물 위치. 기존 콘텐츠는 원문·메타데이터·미디어를 보존하고 중복 삽입을 방지한다. 향후 신규 콘텐츠에는 발행 파이프라인에서 자동 포함한다.
- 기존 게시물 수정이 불가능하거나 API가 허용하지 않는 플랫폼은 지원되는 프로필/바이오 표면과 신규 콘텐츠에 적용하고, 기존 게시물 수정 불가 범위를 정확히 보고한다. 공식 API 또는 인증된 UI만 사용한다.
- 플랫폼별 실행 절차: 전체 대상 인벤토리 → 백업/내보내기(가능한 경우) → dry-run → 대표 1건 테스트 → 승인/권한 확인 → 단계별 적용 → 읽기/공개 결과 재검증. 플랫폼별 eligible/changed/skipped/failed 수량과 증거를 기록한다. 확인되지 않은 완료 주장은 금지.
- 기존 5개 잠금 WordPress 사이트는 다른 설정/콘텐츠를 건드리지 않는다. 이번 명시적 전역 지시는 서울몰 링크만 삽입하는 범위에 한해 적용하며, 그 외 변경은 금지한다.
- 지시 기록 시점에는 전체 플랫폼에 서울몰 링크 삽입이 실행되지 않았고, slug 변경도 검증되지 않았다.

## invention-story-publishing-stop-20261106
- 2026-11-06 KST — 사용자 요청으로 INVENTION_STORY1 (`UCgNj-yS93A_fOHXXvG49fww`) 2026-08-25 이후 발행 중단 원인을 GitHub main 기준으로 점검.
- 확인: 채널 잠금 ID 일치. 2026-11-05 read-only OAuth preflight snapshot은 invention의 정확한 UC ID를 verified_channels에 기록하지만 이는 공개 업로드 영수증이 아님.
- 즉시 차단: `.github/workflows/youtube-github-scheduler.yml`은 `YOUTUBE_AUTO_PUBLISH_ENABLED=true` 및 `YOUTUBE_COST_HOLD=false`가 아니면 작업 전 종료. `youtube_github_runtime.check_cost_hold`도 Invention에 대해 비용 보류를 강제하며 Globalmusic 예외는 적용되지 않음.
- 추가 코드 결함: `config/youtube_channels.json`의 invention.workflow가 퇴역한 `curio-longform-daily.yml`을 가리키고, registry validator도 지식 채널에 동일한 퇴역 경로를 요구. 현재 실행기는 `youtube-github-worker.yml` + `youtube_github_worker.py`.
- 제작 선행조건: 지식 worker는 `FISH_AUDIO_API_KEY`가 없으면 중단. invention용 `archive_footage_longform.py`는 회차 날짜별 `assets/youtube/knowledge/<EPISODE_DATE>/invention-source.png` 또는 지정 이미지 루트의 검수 이미지를 필수로 요구. 현재 해당 날짜 파일 존재 여부 및 키 유무는 아직 비밀값을 열람하지 않고는 검증되지 않음.
- 조치: 상세 감사 및 안전 복구 절차를 `docs/INVENTION_STORY1_PUBLISHING_STOP_AUDIT_2026-11-06.md`에 저장. 글로벌 비용 보류·시크릿·시트·영상은 변경하지 않았고 업로드도 시도하지 않음. 유료 API를 무단 활성화하지 않으며, 다음 단계는 registry/Sheet/dispatcher 계약을 현재 worker로 일괄 정합화하고 무료 경로/자산을 확인한 뒤 소유자 승인 canary를 실행하는 것.


## starbucks-vibes-publishing-stop-20261106
- 2026-11-06 KST — 사용자 요청으로 CAFE_STARBUCKSVIBES (`starbucks`, `UC_e-sbLkVgwJNYEeobolNog`) 발행 중단 원인을 GitHub main에서 재점검.
- 확인: 2026-11-05 read-only OAuth preflight에 정확한 채널 ID가 기록되어 있어 채널 ID 불일치는 현재 근거상 원인이 아님. 단, 이는 공개 업로드 영수증이 아님.
- 확정 차단: GitHub-only YouTube worker는 수동 `workflow_dispatch` 전용이고 `confirm_publication=true`가 필요하다. 자동 10채널 cadence는 runbook에서 아직 비활성화 상태다. 런타임은 글로벌 `YOUTUBE_COST_HOLD`가 해제되지 않으면 Starbucks를 worker의 calendar claim 이전에 차단하며, 무료 예외는 Globalmusic만 존재한다.
- 제작 차단: Starbucks는 worker에서 `PLAYLIST_MUSIC_SOURCE=owner_local` 또는 무료 썸네일 소스를 명시하지 않는다. 기본은 `approved_bank` 음악과 `gemini_app_export` 썸네일이며, 후자는 검수된 `gemini_*` 파일을 요구한다. 2026-10-01 기존 배치 영수증에도 Starbucks `WAITING_ASSETS`가 기록되어 있다. owner library 모듈에는 `instrumental_cafe`/SHA-256/rights/50–70분 검증 기능이 있지만 GitHub worker 경로에 연결되지 않았고, 현재 완전한 검수 오디오 풀·신규 1280x720 썸네일의 실행기 사전검사 영수증은 없다.
- 조치: `docs/STARBUCKS_VIBES_PUBLISHING_STOP_AUDIT_2026-11-06.md`를 커밋 `f2ae3288625da40f22c94111d8a9529d57040393`로 저장. 글로벌 비용 보류·유료 API·OAuth 비밀·Google Sheet·기존 영상은 변경하지 않았고, publish workflow dispatch도 실행하지 않았다. 공개 업로드 완료를 주장하지 않는다.
- 복구 조건: Starbucks 전용 private approved manifest/audio pool 및 신규 썸네일의 Drive preflight를 통과시키고, paid API가 완전히 비활성화된 free-only worker 경로와 CI를 추가한 뒤, 단일 canary에서 exact channel/video ID, 제목, 길이, 썸네일 CDN read-back, `privacyStatus=public`을 검증한다. 그 후에만 주 2–3회 자동 cadence를 활성화한다.

## meta-five-account-daily-policy-20261106

- task_id: meta-five-account-daily-policy-20261106
- User explicitly confirmed the same five handles are used on Instagram and Threads: seoul_topik, seoul_jisoo, seoul_chris, english_pick1, japanese_pick.
- Added canonical policy config/meta_five_account_daily_policy.json and operating documentation docs/META_FIVE_ACCOUNT_DAILY_POLICY_2026-11-06.md. Scope is exactly five accounts on each platform (10 account-platform connections); user-provided content topics and KST daily randomized window are recorded.
- Added scripts/meta_account_preflight.py, which checks account-specific token and numeric user-ID environment variables without printing credential values. Added .github/workflows/meta-five-account-daily-preflight.yml with a daily 09:10 KST readiness check and manual dispatch.
- Added tests/test_meta_five_account_policy.py.
- Verification: preflight self-test PASS; 3/3 unit tests PASS; workflow YAML parse PASS; git diff --check PASS.
- Safety state: publish_enabled=false. No Meta OAuth was completed, no account-specific token/user ID or write scope was verified, no content queue/publisher was wired to this five-account mapping, and no public post was attempted. The scheduled workflow is a readiness check only and will not publish. GitHub scheduled workflows execute from the default branch; the schedule is not live until this branch is reviewed and merged into main.
- Remaining: owner must approve each account's Meta OAuth consent and platform-specific publish scopes; store resulting account-specific token/user-ID pairs as GitHub Actions environment secrets using names in the policy; then implement/verify the daily content queue and publisher against each account before enabling public posting.


## meta-ten-3daily-20261107
Owner confirmed all ten connections three posts/day. Verified three existing tokens via GitHub run 42342979215; seven missing. Added cadence correction, 30-slot plan workflow, exact-identity secret registration helper and 3 passing schedule tests (4 existing policy tests pass). OAuth seoul_topik popup requires owner login. No public publishing performed. Full checkpoint: docs/META_TEN_EXECUTION_2026-11-07.md.


## meta-account-correction-20261107
- User corrected that english_pick_daily is not an owned account. It was removed from the Threads tester dialog before submission; no invitation or token was created for it.
- Exact Instagram english handle remains english_pick1 and is protected by exact /me matching; no cross-account substitution is allowed.
- Invited actual Threads account seoultopik as tester. Meta shows it as pending acceptance. Threads was logged out from seoul_jisoo and the seoul_topik Instagram-linked login screen is prepared for owner authentication.

- Threads seoultopik saved-password login attempt returned password error. Browser left on exact login page for owner credential entry; invitation remains pending. No token or public post created.



## meta-token-registration-20261107

- task_id: `meta-token-registration-20261107`; target GitHub environment: `META-SOCIAL`.
- Owner directed that `seoul_chris1` be deferred while all other accounts proceed. No Chris token or profile mutation was attempted after that directive.
- Instagram verified connections: `seoul_topik`, `seoul_jisoo`, `english_pick1`, `japanese_pick`. Fresh long-lived Instagram Login tokens were generated for `seoul_topik` and `seoul_jisoo`, exact `/me` usernames were verified, and account-specific token/user-ID pairs were stored as GitHub environment secrets. Existing `english_pick1` and `japanese_pick` tokens remained valid and exact-identity verified.
- Threads verified connections: `seoultopik` (actual Threads handle has no underscore), `seoul_jisoo`, and `english_pick1`. Tester acceptance, token generation, exact `/me` identity verification, and account-specific GitHub environment secret storage were completed.
- Read-only GitHub Actions verification run `42366598475` resolved seven exact identities. It failed by design because three token connections remain absent: Instagram `seoul_chris1`, Threads `seoul_chris1`, and Threads `japanese_pick`.
- `https://www.threads.com/@japanese_pick` returned a not-found page. The web signup/SSO path repeatedly returned to the existing `seoultopik` Threads profile even when `japanese_pick` was the active Instagram profile. A real `japanese_pick` Threads profile must first be created from the mobile Threads profile-add flow; tester invitation and API token generation can follow only after that profile exists.
- No public Instagram or Threads post was made. Write scope/publication receipts remain unverified. Daily public publishing must remain blocked until the required target profile/token set and a canary public URL are verified.
- Temporary local OAuth exchange scripts, encrypted payloads, and the temporary RSA private key were deleted after GitHub Secret storage.


## naver-daily-check-20261108

- task_id=`naver-daily-check-20261108`; heartbeat `2026-11-08T00:54:40.898Z` = 2026-11-08 09:54 KST. Checked only N1 `k-insight-vietnam`, N2 `health-standard`, and N3 `sky-only` from the standing three-blog instruction.
- Canonical GitHub has no `data/naver-daily-plans/2026-11-08.json` or `data/naver-trend-brief/2026-11-08.json` (both returned 404); local project has no same-day plan/brief either. The required same-day research cutoff 07:50 KST has passed. No late plan, draft, or catch-up publication was generated.
- Direct public Naver RSS checks returned HTTP 200. Today's confirmed post count is 0/3. Latest items remain N1 2026-10-10 01:18 KST (“2026년 숨은 정부 지원금과 환급금 한 번에 조회하고 신청하는 방법”, https://blog.naver.com/k-insight-vietnam/224436711920), N2 2026-10-07 10:39 KST (“콘드로이친 효능과 부작용, 올바른 선택 방법 총정리”, https://blog.naver.com/health-standard/224433862078), and N3 2026-10-08 10:20 KST (“2026년 이재명 재판 재개 가능성 검토와 사법부 충돌의 모든 것”, https://blog.naver.com/sky-only/224433905222). Each latest public URL returned HTTP 200.
- The local Naver registry still lists `huh0303/huh3/huh4` as blog IDs, differing from the three public blog IDs in the standing instruction. Live editor identity was not verified in this run. No Naver-specific Windows scheduled task or Python publishing process was found. Google Drive search surfaced the queue documentation but no native queue spreadsheet; local `SHEET_ID` and OAuth-client configuration are absent, so queue rows could not be audited.
- No content was inserted or published. Next action: restore the 07:07–07:50 same-day research/plan step, reconcile the registry's public blog IDs, and verify each account in its exact editor before publishing on a future valid day. Do not backfill today's missed window.


## seoulmall-new-content-footer-and-meta-readiness-20261108

- task_id: `seoulmall-new-content-footer-and-meta-readiness-20261108`; owner requested that new content across the registered WordPress, Blogger, YouTube, TikTok, Instagram and Threads destinations carry both the verified Coupang product path and SeoulMall exploration path.
- Verified public storefront URL: `https://influencers.coupang.com/s/seoulshop` returned HTTP 200. It sets `frame-ancestors 'self' *.coupang.com`, so it must be rendered as an ordinary outbound link, never as an iframe.
- Repaired a pre-existing syntax defect in `automation_hub/seoulmall_widget.py`; the helper could not be imported before this repair. `apply_footer` now appends the idempotent SeoulMall storefront widget after the managed Coupang card footer, covering all WordPress and Blogger new-content publishers that use the common footer function. It preserves the existing product-card footer and adds the storefront only once.
- `scripts/social_publish.py` now appends one visible SeoulMall CTA and affiliate disclosure to native SNS copy and YouTube descriptions when absent. `scripts/build_social_affiliate_queue.py` now supplies SeoulMall as the recommended social profile link. These changes do not enable publishing.
- Verification: SeoulMall widget tests and Meta account-policy/preflight tests passed; Python compilation and `git diff --check` passed. Existing `tests/test_social_affiliate_queue.py` has two unrelated stale expectations (mixed Coupang/OliveYoung/Trip/Agoda allocation and an obsolete `build_job` signature) that conflict with the current locked Coupang-only-10 policy; no test was weakened and no publication was attempted.
- Meta credential state remains blocked for complete 5+5 operation: durable record `meta-token-registration-20261107` verifies 4 Instagram and 3 Threads connections. Missing exact connections are Instagram `seoul_chris1`, Threads `seoul_chris1`, and Threads `japanese_pick`; the last profile is not yet created/verified. No passwords, tokens, or token values were written to this repository.
- Next action: owner completes the missing Meta login/consent/profile creation on the authorized Windows PC; then run account-specific identity and write-scope preflight plus a one-post canary receipt before enabling any public publisher.


## owner-instruction-precedence-20261108

- The owner directed that the newest instruction given in the active conversation supersedes conflicting existing London Project policy. Clear, bounded conflicts must be removed or replaced rather than retained as active legacy policy.
- Confirmation is required only for conflicts with material public-publishing, cost, credential/security, account-ownership, legal/compliance, or destructive live-data impact. The responsible agent must present the exact conflict before proceeding in those cases.
- `CODEX.md` now records this precedence rule as standing PM instruction. Historical records remain as audit evidence but cannot override a newer owner directive.


## meta-five-plus-five-status-check-20261108

- task_id: `meta-five-plus-five-status-check-20261108`; owner requested current status through first successful daily scheduled content publication.
- Canonical account map: Instagram `seoul_topik`, `seoul_jisoo`, `seoul_chris1`, `english_pick1`, `japanese_pick`; Threads `seoultopik`, `seoul_jisoo`, `seoul_chris1`, `english_pick1`, `japanese_pick`. `seoultopik` is the verified Threads handle for the TOPIK logical account; no underscore substitution is permitted.
- Latest exact-identity Actions run was `42366598475` (2026-11-07 20:04 KST). Its Meta preflight job failed as designed because three required connections are absent; the separate Facebook read-only preflight succeeded. This run is a credential check only and did not publish.
- Identity token/user-ID verification evidence exists for Instagram `seoul_topik`, `seoul_jisoo`, `english_pick1`, `japanese_pick`, and Threads `seoultopik`, `seoul_jisoo`, `english_pick1`. Missing: Instagram `seoul_chris1`, Threads `seoul_chris1`, Threads `japanese_pick`.
- Meta Center progression known from durable evidence: Threads `seoultopik` and `english_pick1` tester invitations were accepted; their tokens were generated and exact identities verified. Threads `japanese_pick` cannot be invited/accepted/tokenized because its profile is not yet created; its public profile check returned not found. Chris was previously deferred and has no recorded invitation, acceptance, or token flow. Token values are not present in this repository.
- No platform-specific write scope, content-publishing permission, scheduled content queue, or public canary URL is verified for any of the ten connections. The daily 09:10 KST workflow remains readiness-only; it is not a publisher.
- KPI path to first receipt: complete the three missing account/profile/token steps on the authorized owner PC; run exact-identity and write-scope preflight; create one reviewed native post per verified platform-account canary; save returned public URL/post ID; only then connect the daily schedule and enable each destination independently.


## meta-five-plus-five-first-publication-attempt-20261108

- Owner explicitly requested first successful automated public posts for all ten Meta account-platform destinations. A fresh read-only readiness workflow was dispatched before any publishing call: GitHub Actions run `42438672541`, 2026-11-08 11:28 KST.
- Result: Meta account preflight failed; Facebook read-only preflight succeeded. The Meta job reached setup/checkout/runtime successfully and failed only at exact Instagram/Threads credential identity verification. No Meta create-media or publish endpoint was called, and no post was created.
- The known blockers remain account-specific, not transient runner errors: Instagram `seoul_chris1` access token/user ID; Threads `seoul_chris1` access token/user ID; and creation plus authorization of a real Threads `japanese_pick` profile. Existing tokens must never be cross-used to impersonate these destinations.
- Public first-post KPI is therefore blocked on owner-side Meta authentication/consent/profile creation. Once those exact credentials are supplied through the authorized Windows-PC Meta flow and saved only as environment secrets, rerun preflight, verify write scopes, then dispatch one reviewed canary per account and record returned post IDs/permalinks.


## meta-secret-user-id-compatibility-fix-20261108

- Authorized Windows-PC Desktop Commander inspection found seven verified Meta user IDs are held as GitHub environment secrets, while Meta workflows had read only same-named environment variables. This could silently omit valid user IDs from runtime despite a matching account token.
- Updated both the read-only preflight and Threads dispatcher to resolve each user ID from the environment secret first, with existing environment variable as compatibility fallback. No secret value is printed, committed, or copied.
- YAML parsing and whitespace validation passed. The change does not enable missing accounts or publish a post; it makes future verified connections available to the intended workflow.


## meta-seven-identity-verification-and-pc-handoff-20261108

- Fresh run `42439111205` exposed two stale Instagram configured user IDs despite valid exact-account tokens: `seoul_topik` and `seoul_jisoo`. The API `/me` response returned each exact expected username and its current numeric user ID. The IDs were updated through the authorized Windows PC's GitHub CLI without reading token values.
- Fresh follow-up run `42439266950` confirms seven exact identity tokens: Instagram `seoul_topik`, `seoul_jisoo`, `english_pick1`, `japanese_pick`; Threads `seoultopik`, `seoul_jisoo`, `english_pick1`. Each remains `IDENTITY_VERIFIED_WRITE_SCOPE_UNCONFIRMED`; this is not a publication receipt.
- The only credential blockers are now Instagram `seoul_chris1`, Threads `seoul_chris1`, and Threads `japanese_pick`; each reports `MISSING_ACCESS_TOKEN`. The two Chris user-ID/secret paths are not interchangeable with another account. Japanese Threads still requires profile creation before OAuth.
- Desktop Commander confirmed the authorized PC `ChrisHUH` is online. The local clone is on an older feature branch with extensive unrelated modified/untracked work, so it was not reset, merged, or overwritten. Local masked app-config check also found local Meta/Instagram/Threads app secret and redirect configuration absent; GitHub environment secrets remain the authorized runtime source.
- To minimize owner effort, opened the SIS Center Publisher Meta app roles page and Threads login page on the authorized PC. Completion still requires account-owner authentication/consent or profile creation where Meta requires an interactive identity check; no password, session cookie, or token was accessed.


## tistory-daily-audit-20261108

- task_id=`tistory-daily-audit-20261108`; heartbeat `2026-11-08T14:52:18.725Z` = 2026-11-08 23:52 KST. Audited the exact-date Tistory run without expanding scope to an unselected site.
- The required `data/tistory-slots/2026-11-08/selection.json` is absent from canonical GitHub (404) and the local clone; local slot folders end at 2026-11-03. The previous saved selection is for 2026-11-07 (Finance/Housing 10:53, Health Info 13:37, Insurance Lab 21:01) and was not treated as today's selection. The 2026-11-08 daily plan is also absent (404).
- Canonical `.github/workflows/tistory-daily-plan.yml` remains explicitly PAUSED for a duplicate/low-quality-content incident; its only job has `if: false`. The hourly `tistory-one-daily-dispatcher.yml` definition exists, but GitHub Actions API date-filtered results for 2026-11-08 contain no Tistory run among 19 scheduled runs or 17 workflow-dispatch runs. No Tistory dispatcher or publication workflow ran today.
- Google Sheet `CEO종합상황실` was inspected read-only. Searches for `2026-11-08` returned 0 rows in `자동화_발행대기`, `14일_콘텐츠운영캘린더`, and `자동화_실행현황`; the Tistory rows returned by the queue search are older and do not establish today's three targets.
- Windows task `Tistory5개_일일자동발행` is Disabled; last run 2026-10-29 19:26 local, last result code `267014`. No local Tistory/Python runner process was active. The local clone has no 2026-11-08 slot/receipt or SQLite queue under its project data tree.
- Because the persisted three-site selection is missing, no site was guessed, no public RSS target was added, and no public URL can be verified for today. No publication, retry, or task re-enable was attempted. Verified publication URLs: 0; target count could not be assigned safely without the required selection.
- Required recovery: resolve the quality incident and restore the daily plan/selection generation before reactivating dispatch; then validate today's exact three selected rows, queue receipts, and public URLs. Do not replay missed slots.


## kvisa-one-daily-recovery-20261109

- Owner authorized repair of K-Visa365 and one automatic article per KST day. Dedicated site-only 09:17 KST workflow, authenticated daily inventory gate, and public receipt verification added. Other disabled fleet publishers remain disabled.
- Confirmed live REST HTTP 403 Hostinger browser challenge. Existing fleet publishers are disabled_manually. Hostinger control tool and API credentials are unavailable, so no CDN setting was changed.
- Eight unit tests, workflow YAML parsing and whitespace validation passed. Initial test run lacked requests; isolated virtual environment resolved the test dependency.
- Live GitHub dispatch and final result will be recorded separately; no live publication success is claimed by this code deployment. See docs/KVISA_DAILY_RECOVERY_2026-11-09.md.


## kvisa-one-daily-live-result-20261109

- Deployed and read back commit f4ef26594a2cf9b2fbc80ff2be257a291768e634 on main. Dedicated kvisa-one-daily.yml is active, scheduled 09:17 Asia/Seoul, other fleet publishing workflows stay disabled.
- Manual run 42493565274 / job 128770892312 completed preflight with HOSTINGER_BROWSER_CHALLENGE: HTTP 403 (users/me). KVISA365COM is available to the job (masked), but CDN intercepts the authenticated request. No generation or public publication was attempted. Artifact 13622755912 preserves the blocked preflight.
- Hostinger plugin discovery found only Hostinger Mail, which cannot manage hosting/CDN. No callable local Browser JS or cloud desktop control tool is exposed. Remaining blocker is authenticated Hostinger control to configure the narrow REST browser-challenge exception while preserving WordPress authentication. No publication success is claimed.


## seoul-journal-first-public-and-daily-three-20261109
- Owner approved original navy/yellow politician thumbnail style, compelling factual hooks, TTS 1.2x, politics/current/social hot issues and sports ONLY Korean Series; public release and three random KST slots authorized.
- Recovered valid exact Seoul Journal OAuth with dedicated environment secrets; public channel ID UChRUdHZlXSjftAqBtdDNEWA verified. Earlier private test run 42494893138 succeeded.
- Public release https://www.youtube.com/shorts/oEZaFVnqKR0 uploaded and read back PUBLIC, processed, HD, PT52S. Original report-based script; public-domain White House archival Lee portrait; 8 caption cards; central TTS priority attempted with Edge fallback; audio atempo=1.2.
- Custom thumbnail endpoint failed (HttpError); YouTube readback hasCustomThumbnail=false. Do not claim the landscape thumbnail is applied. Embedded designed first frame exists, selected platform cover unverified.
- Replaced randomized prototype workflow with public Gemini-only generation, dedicated matching environment OAuth, exact channel guard, recent-source/public-slot dedupe, serialized inserts, dated <=36h article gate and Korean-Series-only sports rejection.
- Date-specific random slots: 08–10 / 13–15 / 19–22 KST. Morning politics, midday social, evening hot issues. Three target; source/API/quality failures must remain visible and are not counted as publications.
- Added docs/SEOUL_JOURNAL_PUBLIC_POLICY_2026-11-09.md, reusable presentation/public publishing/daily production scripts, reviewed first-release package, public receipt report and regression tests.
- Validation: four unit tests PASS (28-day three-slot uniqueness, cross-host rejection, non-Series sports rejection, Series eligibility); Python compile and git diff whitespace checks PASS. Full first scheduled Gemini run still requires runtime validation; first live release was source-reviewed locally.
## wp25-cdn-recovery-20261109

- task_id: wp25-cdn-recovery-20261109. Owner authorized a fresh K-Visa post, inspection of all 25 non-news WordPress sites and minimum CDN security for sites with the same challenge.
- Browser-verified K-Visa CDN security changed from Under attack to Minimum with explicit owner approval. CDN and WordPress authentication remain enabled. No other site showed a Hostinger browser challenge in the fresh fleet audit, so no unrelated security setting was lowered.
- Attempt 2 of run 42493565274 passed authenticated REST after the CDN change, then exposed a shared publisher NameError: strip_title_duplicate_lead_image was not defined. An accidental literal backslash-n in a comment had commented out its import. Commit b26d4f258c2cf96624af6aa4992cad182c7cb7d0 restores executable imports. Windows/DC PowerShell syntax compile and AST executable-import checks passed.
- Fresh main run 42496098537 succeeded. Published post ID 3452 at https://k-visa365.com/korea-top-tier-visa-eligibility-standards-and-long-term-residence-qualification-protocols/ . Daily guard independently verified public HTTP 200 and matching title. Browser shows featured image, article, 10 affiliate product cards and SeoulMall footer. This confirms technical publication, not an independent fact-check of the generated visa advice.
- Added manual-only, read-only authenticated fleet audit workflow; run 42496179482 inspected 25 sites, excluding the two news domains. 22 returned public and authenticated REST HTTP 200 with publish_posts=true; 0 additional Hostinger challenges. Full receipts: docs/WP25_CDN_RECOVERY_2026-11-09.json.
- Three blocked domains: ksa-korea.org DNS NXDOMAIN/connection error; sis-korea.com and ki-korea.com SSL name mismatch. Windows DNS maps KI to 121.254.178.252 and SIS to 121.254.178.253; both NS records point to ns1/ns2.expireddomain.zone, suggesting registrar expiration parking. Hostinger dashboards for all three explicitly say domain is not connected; KI's Hostinger origin SSL is active. CDN inactive on KI/SIS/K-Trip. K-Trip first timed out locally but repeat curl and GitHub audit returned 200.
- Remaining dependency: restore/renew KI/SIS and resolve KSA registration/DNS at the external registrar, then verify authenticated REST and publish one bounded canary per restored site. No payment, registrar login, TLS bypass or domain transfer was attempted. No fleet schedule was enabled and no publication is claimed for the other 24 sites. K-Visa retains its active once-per-KST-day 09:17 schedule and today's inventory prevents duplicate publication.


## ktrip-check-and-three-domain-retirement-20261109
- Owner explicitly permanently discontinued ksa-korea.org, sis-korea.com and ki-korea.com. These are retired assets, not recovery blockers. No renewals, domain transfers, DNS repair, hosting deletion or credential deletion are authorized/attempted.
- Disabled the three WordPress registry entries, preserved their metadata and retirement reason, removed them from legacy active targets and current dashboard rows, and excluded disabled/retired destinations from control-center choices and authenticated audit. Blogger sites with similar names remain unchanged.
- K-Trip365 is retained as a priority active travel site. Fresh Windows/DC curl checks: homepage HTTP 200; REST latest-post read HTTP 200; latest article HTTP 200. Latest post ID 4859, dated 2026-11-07T12:32:00 (WordPress local date), https://k-trip365.com/managing-urban-mobility-with-seoul-climate-card-short-term-options-for-visitors/ . featured_media=0, so no featured image on that existing article.
- Same-session authenticated GitHub audit 42496179482 verified K-Trip REST users/me HTTP 200 and publish_posts=true. No CDN challenge; its Hostinger CDN is inactive. Initial local timeout was transient and subsequent Windows and GitHub checks passed.
- Fleet WordPress twice-daily workflow remains disabled_manually. This check does not claim K-Trip scheduled publishing is restored and did not create a new article. The user asked for verification and retirement; no fleet scheduler was re-enabled.


## ksa-active-domain-owner-correction-20261109
- Owner corrected the immediately preceding instruction: KSA-korea.org remains in use; it may be serving a landing page. This newer instruction supersedes KSA retirement in dbb3c1eae3cf18ceb940bbcbb77596f7d9bc669d.
- Restored KSA's registry enabled flag, legacy active membership and authenticated audit credential mapping. Removed KSA retirement metadata. SIS and KI remain retired. KSA metadata and hosted files were never deleted.
- Domain use and WordPress publishing readiness are separate. Fresh Windows DNS lookup still returns NXDOMAIN; curl cannot resolve ksa-korea.org. Hostinger previously displays domain not connected. A landing page's absence of WordPress REST is not itself a retirement reason, and no DNS or landing-page change was made.
- K-Trip verification remains: homepage/latest article/public REST HTTP 200, same-session authenticated publish permission true; fleet scheduler disabled. No new K-Trip post was created during this check.


## seoul-journal-public-runtime-verified-20261109
- PR #273 merged to main as 1a39cba65feebe5f682518afbea3130eee67970f. GitHub policy file readback SHA 379966193c587ba8b651911450f51ee107c6169f. Random public workflow is active.
- Full verification-only Actions run 42498013145 SUCCESS: fresh-source selection, Gemini-only draft, Fish Audio narration, 1.2x render, 9 caption cards, 36.643s MP4 and artifacts; DRY_RUN_READY, no second public upload. That candidate had no cleared registry portrait and correctly used original graphics.
- First public release oEZaFVnqKR0 processing succeeded, public, HD, PT52S; hasCustomThumbnail false.
- Affiliate policy preflight run 42497945679 failed on pre-existing affiliate-engine/validate_config.py assertion shared[version] == 9. No affiliate configuration changed in this PR; do not claim all repository checks passed.


## ksa-registrar-expiration-diagnosis-20261109
- Owner requested actual KSA-korea.org diagnosis and repair. PIR RDAP and registrar Gabia RDAP both report client hold + auto renew period. Gabia registrar expiration is 2026-10-14 KST; registry expiration 2027-10-13 reflects auto-renew-period registry state and must not be misreported as paid renewal.
- Gabia official no-login renewal UI independently lists KSA-KOREA.ORG expiration 2026-10-14 and offers renewal. Domain is not deleted. Current DNS NXDOMAIN stems from registrar hold, not WordPress/CDN/landing-page routing.
- Opened official https://www.gabia.com/service/nologin/extend and selected only ksa-korea.org, 1-year renewal. Displayed price KRW 22,000 excluding VAT (KRW 24,200 with 10% VAT, final checkout to verify). No payment, legal acceptance or renewal submission performed. UI states service restart after expired-domain renewal can take 1-2 days.
- Next: obtain owner authorization for this specific renewal cost, complete checkout within approved total, then verify hold removal, DNS, SSL and existing landing page. Hosting files, nameservers and redirects were not changed.


## ksa-renewal-declined-final-retirement-20261109
- After reviewing confirmed registrar expiration and one-year renewal quote, owner explicitly instructed to abandon KSA-korea.org. This supersedes the earlier active-domain correction.
- No renewal or payment is authorized. KSA WordPress destination disabled/retired again, removed from legacy active targets and audit credential mapping. Existing disabled/retired filters exclude it from control choices and audits.
- SIS and KI remain retired; K-Trip stays active. Similar-name Blogger destinations and existing hosting content remain unchanged. No hosting deletion or automatic-renewal setting change was performed.


## koreanews-five-daily-recovery-20261109
- Owner requests immediate photo-backed Korean articles and five total daily across existing desks. Latest homepage posts 2026-10-31. Workflow disabled_manually. Run 42177197507 failed with missing strip_title_duplicate_lead_image; shared fix already on main.
- Restored free Gemini routing, five scheduled slots 09:17/12:17/15:17/18:17/21:17 KST with <=120s jitter and no manual delay. Removed 30-minute jitter vs 20-minute timeout conflict.
- Added serialized authenticated five-public-post KST daily cap and bounded recovery attempts with receipt artifacts. Source, rights, duplicate and editorial gates retained. Syntax compilation passed; live result pending.

- Live run 42500305946 has published and independently verified two public posts (7171,7173), both with featured_media (7170,7172). Browser confirms first article, source attribution and actual photo. Two mocked quota-boundary tests passed. Five-total target remains in progress; do not report five complete yet. Subsequent schedules rotate suggested desks across ten menu categories, with eligible-source fallback.

## naver-daily-check-20261109
- Updated `config/naver_homefeed_automation.json` to match the owner's latest daily cadence: 부의정석 (k-insight-vietnam) 1/day, 헬스의정석 (health-standard) 1/day, 생활의정석 (sky-only) 1–5/day; network range 3–7.
- Corrected the public blog ID mappings in `config/LONDON_PROJECT_NAVER_TISTORY_ACCOUNT_REGISTRY_2026-10-09.json`: huh0303 → k-insight-vietnam, huh3 → health-standard, huh4 → sky-only. No password or session data was read or saved.
- Checked the three public RSS feeds: zero posts dated 2026-11-09. Latest visible posts: N1 2026-10-10 (government support/refund), N2 2026-10-07 (chondroitin), N3 2026-10-08 (politics/legal). Recent titles were reviewed for duplicates.
- Ran `scripts/naver_monthly_keyword_planner.py` once for 2026-11-09. Final plan is 4 posts: N3 08:39 and 10:54, N1 14:13, N2 23:13 KST. The other randomized N3 candidates were held because their intents overlapped or lacked current evidence.
- Completed a 30-candidate brief at 07:11 KST in `data/naver-trend-brief/2026-11-09.json`. Official sources confirmed active 2026 energy-voucher dates, the KMA Nov 9–12 forecast, KDCA 2026–27 influenza schedule, BLS Nov 10 CPI release, and MSCI Nov 11 review notice. Fresh market coverage was checked. Naver DataLab relative indices, direct Naver News/search-result inspection, and Google Trends direction were unavailable; no search-volume values or unsupported trend claims were made. Candidate topics relying on unconfirmed year-end tax opening dates, local grants, or transport timetable changes were held.
- Prepared four original Korean drafts (>1,200 characters each) in `data/naver-daily-drafts/2026-11-09.json`; original image briefs are included but images have not yet been generated or uploaded.
- Publication was not attempted. Chrome's Naver Blog homepage explicitly showed logged-out status, so the active editor account could not be matched to any destination. No post was published and no public URL exists for today. Owner action needed: sign in to the correct Naver accounts before the respective slots (huh0303 for k-insight-vietnam, huh3 for health-standard, huh4 for sky-only); then verify the exact blog ID in the editor before publishing. Do not catch up missed slots if the login is not ready.


## seoul-journal-oh-sehoon-rebuild-and-title-accessibility-20261109
- Added exact Naver article and rebuild-of workflow inputs; rebuild marker is unique and the review run can render without another upload. Existing video iVbWovsizVg is not deleted or modified by this rebuild.
- Target article summary now distinguishes Oh Se-hoon's allegation from the Ministry of Health and Welfare's stated rationale for the May 28 allocation change (14.9% to 20.8%); source article has no direct government response to the allegation.
- Added randomized five-title-hook instructions and raised 9:16 captions to 50 px (44 px fallback), retaining animated photo movement and four male/female voice profiles at 1.2x.
- NAVER API Hub Search Trend credentials are absent in the repository. Accurate search-volume ranking and conditional fourth/fifth daily releases are not implemented; current workflow remains three scheduled slots. Do not report exposure as search volume.
- Syntax compilation and production verification-only run to be recorded after execution.


- Run 42554278881 initially failed because title-only Commons search found fewer than three cleared Oh Se-hoon photos. Expanded discovery to the exact Commons subject category and accepted explicit attribution-only/KOGL Type 1 licenses. Verification-only run 42554763941 succeeded: 5 distinct Seoul Metropolitan Government CC BY 4.0 archival photos (2025-02-06, 2025-04-07 x3, 2025-04-28), 36.364s, 8 caption cards, female news-anchor profile, Edge-TTS fallback, 1.2x, 1080x1920 MP4, 2,350,928 bytes. No public upload.
- Visual inspection found archival photo year was omitted due to an over-escaped year regex. Fixed the regex. A fresh source rerun 42555496108 failed only at Naver fetch with ConnectionError. To avoid another article fetch, added `scripts/seoul_journal_refresh_package.py` and a verify-only restored-artifact path that rebuilds overlays/covers and recomposes scenes while preserving verified narration and sources. Local refreshed cover now visibly labels archival year 2025; final remote Actions artifact pending.

- Final restored-artifact run 42556137795 SUCCESS: reused verified run 42554763941, refreshed all eight subtitle overlays and cover/thumbnail to show archival year, recomposed 1080x1920 MP4, no Naver refetch and no upload. Final duration 36.395s, file 2,337,874 bytes. Cover and caption frame inspected; Oh Se-hoon photos only, clear 2025 archival label, large caption. Artifact 13647731108 remains on GitHub Actions until 2026-11-23. Search-volume API credentials remain absent; fixed daily workflow still has three slots, so dynamic fourth/fifth slot selection is unresolved.

- Opened PR #276 https://github.com/huh0303-cmyk/-WP-QWEN-autobot/pull/276 with verification artifact, no-publication boundary, unresolved NAVER API credential, and remaining fourth/fifth-slot work recorded in PR body. Feature branch pushed through commit 03f0d9e1. No public upload; existing video untouched.

## health-clinic-jp-us-visual-tts-20261109
- task_id: `health-clinic-jp-us-visual-tts-20261109`; owner requested channel/workflow analysis, better Japanese and Asian representation in health visuals, and one shared Fish Audio -> Qwen3-TTS -> Edge TTS order for Japan and USA with two male/two female documentary/news narrators selected randomly.
- Screen evidence: selected Japan channel page shows `Health_Clinic_Japan` / `@Health_Clinic_Japan`, 24 videos, 3 subscribers, and stale intro `Welcome to Studio Quiz JP channel.` Recent videos are Japanese-language senior health education.
- Repository audit: active scheduled worker `scripts/channel_long_video.py`; Japanese previously stopped after Fish Audio failure, USA used Edge; stock sourcing preferred generic queries and current active image builder under `scripts/health_clinic/src/video_builder.py` generates one image reused throughout a video. Existing voice rotation code was not driving this worker's TTS.
- Change on feature branch `health-clinic-jp-us-visual-tts-20261109`: integrate Fish Audio -> Qwen3-TTS -> Edge TTS for health channel TTS; choose one of two male/two female locale-specific narrator profiles randomly per video; add Japanese senior/Japan and diverse U.S. senior/Asian-American stock query variants; update script-writing audience directions; preserve license and medical claim gates.
- New canonical visual/TTS direction is in `docs/HEALTH_CLINIC_JP_USA_SENIOR_FORMAT_2026-11-09.md`. Existing older format record remains historical.
- Verification still required after code is committed: syntax compile, focused `tests/test_channel_long_video.py`, workflow YAML parse, and ideally build-only runs for both languages. No video generation/upload was done in this session.
- Runtime block: workflow currently lacks `QWEN3_TTS_URL` / optional `QWEN3_TTS_API_KEY` wiring; Fish Audio credential/provider was not probed. Qwen fallback will be skipped until an endpoint URL is configured. Do not report either provider as tested/working without a build log.
- Change status: code/document/ledger update proposed for review; no main merge and no production deployment/publication in this session.

- PR follow-up: corrected randomized voice selection so legacy single-voice environment overrides cannot pin one narrator; stock query order rotates by scene index to vary demographic coverage. Workflow now passes QWEN3_TTS_URL from Actions variable and QWEN3_TTS_API_KEY from secret, reports missing endpoint without exposing values, and no longer blocks Japanese fallback when Fish Audio is absent. Branch checks still pending.

- Final verification update: initial check exposed two prompt string-concatenation syntax errors; both were fixed. The policy test was updated to enforce the owner's new Fish Audio -> Qwen3-TTS -> Edge TTS order and randomized two-male/two-female locale pools. The policy job now installs the `requests` import dependency before importing the worker. Latest run `42585850980` succeeded; Python compilation and the Health Clinic policy step passed. PR #277 remains open/unmerged. No rendering/upload was performed; live providers and OAuth remain untested.

## wp-red-sites-recovery-20261110
- Red-site check identified koreainsurance365.com (3 days), studyinkorea365.com (3 days), and jobinkorea365.com (9 days) stale. Legacy `wordpress-25-twice-daily` remains disabled_manually per working agreement; scheduled publishing did not run after Nov 6. Fleet scheduler was not re-enabled.
- Immediate isolated publish run 42660045117 succeeded for koreainsurance365.com: WP post 4620, 2026-11-10T02:05:33, “Mandatory NHIS Foreign Resident Registration Steps and Compliance Requirements”; public URL https://koreainsurance365.com/mandatory-nhis-foreign-resident-registration-steps-and-compliance-requirements/ returned HTTP 200.
- Immediate isolated publish run 42660053204 succeeded for studyinkorea365.com: WP post 4366, 2026-11-10T02:04:34, “Global Talent Fair Korea 2026 Connects Foreign Graduates to Local Employment Opportunities and Visa Pathways”; public URL https://studyinkorea365.com/global-talent-fair-korea-2026-connects-foreign-graduates-to-local-employment-opportunities-and-visa-pathways/ returned HTTP 200.
- Job site run 42660058560 failed safely after 3 retries: topic selector returned no in-scope keyword and editorial guard raised `No in-scope keyword available; preserve job instead of writing an unrelated article`. Latest public post remained ID 1214 dated 2026-11-01. No unrelated post was published.
- Dispatch investigation found `force_keyword` exists only under workflow_call, not workflow_dispatch, and workflow_dispatch target URL gates steps but not matrix entries. Unknown input was silently ignored in run 42661770122; run 42661956114 used declared inputs but still queued the full matrix. Both were canceled before any target publish step; checks found zero successful non-target publication steps. Do not use this workflow for isolated production publication until matrix construction and dispatch input contract are fixed and verified.
- Prior Nov 6 code defect (`strip_title_duplicate_lead_image` NameError, run 42262070102) was already fixed on main by b26d4f258c2cf96624af6aa4992cad182c7cb7d0. Added AST wiring regression assertion in `tests/test_duplicate_lead_image_guard.py`; focused suite 10 tests passed, `git diff --check` passed.
- Detailed receipts and next action: `docs/WORDPRESS_THREE_SITE_PUBLICATION_RECOVERY_2026-11-10.md`. Next: fix exact-target dispatch/matrix; then select an in-scope keyword and publish jobinkorea365.com only after the single-target guard passes.

## health-clinic-usa-image-voice-parity-20261110

- Applied the Japan photo screening policy to Health Clinic USA with U.S. context markers and rotating searches for American seniors, including Asian Americans. Unverified stock media falls back to a text card.
- One U.S. English voice per video is selected from Guy and Davis for documentary delivery and Aria and Jenny for news-anchor delivery. The selected profile follows Fish Audio, Qwen3-TTS, then Edge TTS. Fish Audio requires that profile's reference ID. Captions begin at the scene boundary.
- Python compilation, diff check, and mocked checks for image selection, all four voice profiles and caption timing passed. Live provider rendering and YouTube upload were not tested.

## health-clinic-japan-food-image-fallback-20261110

- Japan stock portraits require metadata identifying a Japanese person. A location alone is insufficient. If no portrait passes, search for Japanese meals and screen out results with people mentioned in the metadata. The text card remains the final fallback when stock media is unavailable.
- Verified compilation, diff check and mocked portrait screening and food fallback order. Live stock search and video rendering remain unverified.

## seoul-journal-private-thumbnail-benchmark-20261117

- Confirmed the automation target is the dedicated Seoul Journal OAuth channel `UChRUdHZlXSjftAqBtdDNEWA`; another authorized/connected channel must never be substituted. All uploads remain private until the owner explicitly approves release.
- Visually inspected three political Shorts from independent channels with at least 500,000 observed views: JTBC News `rwGoMN2yKT4` (17,081,061), Channel A News `ahbc3wl6bCk` (2,541,044), and 불꽃보수 `R2poX-pqChM` (1,012,675). The reusable commonality is a dominant real politician face, 1-3 large Korean headline lines, a quiet/dark text field, one strong accent colour, and minimal clutter. This is a three-example design triage sample, not proof that the layout causes views.
- Added a 30-day freshness-checked benchmark contract and run receipt. The renderer now derives the cover from those composition principles while using new story-specific wording and rights-cleared real politician photos.
- Intermediate private run `43916622029` uploaded to the correct Seoul Journal channel as `w6r-M_Kxp0c`, but its immediate `thumbnails.set` call failed and readback still returned `P0D`. It is not considered release-ready and must remain private. The upload path now waits for video processing, retries the custom thumbnail, and fails closed if the thumbnail is not confirmed.
- The Shorts narration has no 60-second ceiling. The final 3-4 seconds remain inside the rendered duration and show the A/B/C comment poll prompt. Focused contract suite: 7 tests passed; a fresh private validation run is still required after commit.
- Owner rejected the face-covering central black boxes shown in the intermediate cover/poll frames. Canceled validation run `43918579239` before the build/upload step. Removed all central black panels and bottom bars; cover, narration subtitles, and poll now use large text with a thick outline directly on the real photo. The full narration is split into sequential subtitle cards with photo rotation and duration weighted by caption length.
- Owner also rejected the still-photo presentation and reported the final poll was absent. Canceled validation run `43919180039` before generation/upload. Added FFmpeg zoompan/Ken Burns movement to every narration scene while holding the final poll steady. The renderer now extracts `poll-proof.jpg` from 1.5 seconds before the completed MP4 ends, compares it with `scene-poll.jpg`, records `render-receipt.json`, and blocks private upload when the proof differs beyond the compression tolerance.
- Final private validation run `43919729387` rendered a 77.333s Han Dong-hoon political Short with 36 sequential narration subtitle cards, FFmpeg zoompan motion, and a verified 4.0s final poll (`poll_proof_mean_difference=0.155`). It uploaded privately to the exact Seoul Journal channel as `9IDWX4YAX_I`, then failed closed because the channel returned HTTP 403 for `thumbnails.set` (no custom-thumbnail permission). The video remains private and was not considered release-ready.
- The owner then replaced the earlier manual-approval boundary with a new instruction: publish three new political Shorts automatically each day. Scheduled runs now upload privately first and switch to public only after all channel, duration, cover, subtitle, motion, poll, and privacy readbacks pass; manual dispatch remains private unless its explicit publish-after-validation input is selected. The existing 09:07, 15:27, 21:37 KST cadence is retained.
- Public descriptions are reduced to a short summary, one original-article link, and hashtags. Public-domain image details remain in the artifact only; legally required attributions are deduplicated by artist/source/license. Commons signatures, logos, flags, maps, diagrams, coats of arms, SVGs, and GIFs are rejected so all visual assets remain actual politician imagery.
- Added a pre-generation schedule gate: repository variable `SEOUL_JOURNAL_THUMBNAIL_API_READY` must equal `true`, and it must not be enabled until a real API thumbnail set succeeds. This prevents the three daily schedules from accumulating private uploads while the current 403 remains unresolved; manual private review runs are still possible.
- Owner identified two quality failures in the private render: photos were selected by round-robin index rather than narration meaning, and subtitle duration was estimated from character counts while narration audio was accelerated 1.2x, causing speech to lead captions. Removed both mechanisms. Fish Audio now uses `/v1/tts/stream/with-timestamp`; Edge fallback captures `WordBoundary`. Captions are grouped to at most 28 characters/approximately 2.8 seconds and driven by real speech timestamps with no `atempo` acceleration.
- Added a multimodal scene-director gate that sees the actual photo pixels plus timed Korean cues, groups 2-6 adjacent cues at semantic topic boundaries, and records `visual-plan.json`. It blocks low-confidence (<0.65), incomplete, over-dominant (>45%), low-variety, or round-robin-like plans. Added manual `verify_only` rendering so the corrected package can be inspected without another YouTube upload while thumbnail API permission remains unresolved.
- Browser inspection of private video `9IDWX4YAX_I` initially showed the same Google account's current Studio dashboard as `Japanese_SOS` (`UCOWoNH_d6p45ywQ6W0Z1Jng`), which is not reliable evidence of the video's owning channel. A fresh GitHub preflight using the immutable canonical Seoul Journal ID `UChRUdHZlXSjftAqBtdDNEWA` passed, proving the stored OAuth token resolves to Seoul Journal; the diagnostic run `43921886275` was canceled before generation/upload. The video is a Seoul Journal private review upload. The canonical ID is now hardcoded in preflight and upload readback so a future secret change cannot redirect uploads.

## sns-six-account-identity-audit-20261121

- Owner directed that the old six-brand naming be removed from the active mapping and that today's exact Instagram 6 + Threads 6 become the permanent GitHub reference. Live Meta accounts were not deleted, moved, separated, renamed, or subjected to security-setting changes.
- Verified Instagram roster in the main Meta Account Center: `korean_sos1`, `english_sos1`, `japanese_sos1`, `chinese.sos1`, `seoul_jisoo1`, `seoul_journal1`. Exact non-secret profile IDs are stored in `config/SNS_SIX_BRAND_IDENTITY_LOCK_2026-11-21.json`.
- Verified Threads public roster: `korean_sos1`, `english_sos1`, `japanese_sos1`, `chinese.sos1`, `seoul_jisoo1`, `seoul_journal1`. Account Center currently lists Korean, Japanese, Chinese and Jisoo only. English and Seoul Journal public profiles exist but their separate/legacy Meta login is blocked at two-factor authentication; the SMS did not arrive. Japanese Threads interactive login succeeded.
- Rechecked Instagram `@seoul_journal1` directly: the real profile opened; public metadata showed 4 followers, 6 following and 1 post. It is also present in Meta Account Center as profile ID `17841449179626171`.
- Verified TikTok `@seoultopik` / `KOREAN_SOS1` (about 31.1K followers) and Facebook `서울국제대학 SIS - TOPIK Center` (profile `61588777439380`, page asset `1128119143729384`, about 11K followers). Meta Business Suite currently showing `Westlake Vietnam` asset `103960881944000` is a different asset and must not be substituted.
- Metricool brand `7080348` returned Instagram `korean_sos1`, TikTok `seoultopik`, and Facebook `1128119143729384`; Facebook/Instagram/TikTok read checks succeeded. It returned no current Threads connection. A 2026-11-05 job published Threads to legacy `@englishsurvival1` and failed Instagram because the account was restricted, so it is not current 6+6 authorization evidence.
- Metricool had zero scheduled posts from 2026-11-21 forward. Backlog cutoff is 2026-11-21 00:00 KST: do not backfill missed pre-cutoff social slots. No queued item was deleted because no future queue existed.
- FikaClip remains on the owner's Creator monthly trial; no Pro upgrade. The prepared automation was not created, no social destination is connected, and no credits were spent.
- Current source of truth: `docs/SNS_SIX_ACCOUNT_IDENTITY_AUDIT_2026-11-21.md` and `config/SNS_SIX_BRAND_IDENTITY_LOCK_2026-11-21.json`. The 2026-11-15 identity lock is marked historical/superseded; conflicting legacy handles must not be used for login, connection, scheduling, or publication.


## 2026-11-23 15:56 KST — Meta token flow resumed; user authentication still pending

- `task_id=meta-social-12-account-publish-20261123-1256-kst`; resumed from the November 23 12:56 checkpoint and re-read the required operation policy, working agreement, and London Project activity ledger.
- Confirmed the browser still has the Instagram OAuth login tab open for the previously recorded English SOS account flow. No password, 2FA code, consent submission, access token, GitHub Secret mutation, Threads tester acceptance, or post publication was performed in this resumed session.
- The credential entry and submission step remains a user handoff. After the user completes the Instagram login/consent screen, resume by confirming the redirect/token-generator state, then continue the already-authorized per-account token flow and remaining Threads tester acceptances. Never record token values in GitHub.
- No production or account settings were changed. No test post was created.


## 2026-11-23 16:12 KST — English SOS Meta consent returned; token generator error

- `task_id=meta-social-12-account-publish-20261123-1256-kst`; the English SOS Instagram login/consent flow returned to the Meta token-generator callback after approval. The callback URL contained a temporary authorization code; its value is intentionally not recorded.
- Meta displayed “Sorry, something went wrong. Close and reopen the browser window.” Reloading the callback page reproduced the same error. No access token was shown or verified, no GitHub Secret was written, and no test post was published.
- Current status: Instagram consent completed for English SOS, but token exchange/generation remains unverified. The approved request included profile/media, comment management, messaging management, content publishing, and insights scopes.
- Browser control then stopped because it could not safely determine the current URL on Windows. No further UI action was taken. Next action: reopen the authenticated Meta developer session and token setup from its app page, start a fresh English SOS token flow (do not reuse the callback code), verify token display without logging it, then continue with the other accounts. If Meta repeats the error, capture the Meta request/error reference from the visible page and use developer support; do not claim token issuance.

## 2026-11-23 KST — English SOS Meta token generated; GitHub Secret save awaiting sign-in

- Resumed the authorized Meta flow in app 2064957407740645 / Instagram app 1766267197891016. Instagram setup listed `english_sos1` with account ID `17841441355349874`; the user completed the Instagram login and returned to the setup page.
- Selected **Token 생성** for English SOS. Instagram presented the previously connected-app consent for the same requested scopes (basic, manage comments, manage messages, content publish, insights); consent was accepted. Meta then displayed **Token generated** for `english_sos1`. The token was copied from Meta's one-time display and is intentionally not included in this record, console output, or repository.
- Repository workflow `.github/workflows/ceo-sns-probe.yml` consumes the English Instagram variables `IG_ACCESS_TOKEN_ENGLISH` and `IG_USER_ID_ENGLISH`.
- GitHub Secret was not saved: local `gh auth status` reports the configured GitHub CLI credential is invalid, and the browser's GitHub settings page is signed out. The GitHub connector supports repository file operations but not Secrets API. No Secret value was changed and no post was published.
- Next: owner completes GitHub sign-in in the open browser (or restores `gh` authentication). Then save the token to `IG_ACCESS_TOKEN_ENGLISH` and the confirmed account ID to `IG_USER_ID_ENGLISH`, verify the secret names only, and run the already-authorized controlled probe/test flow. Continue other account tokens and Threads tester acceptance afterward. Never put token values in project records.

## 2026-11-23 KST — English SOS token stored in GitHub META-SOCIAL

- The user completed GitHub sign-in. In repository `huh0303-cmyk/-WP-QWEN-autobot`, environment `META-SOCIAL`, the generated English SOS token was saved as `META_INSTAGRAM_ENGLISH_SOS1_ACCESS_TOKEN`; account ID `17841441355349874` was saved as `META_INSTAGRAM_ENGLISH_SOS1_USER_ID`.
- Verified both secret names appear in the environment's Actions secrets list. Secret values were not read back or added to any project record.
- Correction to the prior checkpoint: `IG_ACCESS_TOKEN_ENGLISH` is referenced by the existing `ceo-sns-probe.yml` metrics workflow and is not the account-specific key for `english_sos1`. The correct target-specific keys are the two `META_INSTAGRAM_ENGLISH_SOS1_*` entries above.
- No Instagram post was published in this step. No other account's token or secret was changed. Next: verify the publishing workflow's expected account-secret mapping, then continue the remaining authorized account token/Threads setup work.


## 2026-11-23 16:42 KST — English SOS Instagram token read-only verification

- Added manual GitHub Actions workflow `.github/workflows/meta-english-sos-auth-preflight.yml` in commit `ed83ddac8a3f8deda7f0bf6b71b8ccbc878f3289`. It reads the English SOS token and account ID from `META-SOCIAL`, calls Instagram Login `/me` read-only, compares identity, and suppresses credential/error-body output. No publish endpoint is called.
- Manual run `45132955917` completed successfully. Sanitized output: HTTP 200, resolved username `english_sos1`, account ID match YES, publishing NOT_ATTEMPTED. This verifies token validity and account identity only; it does not prove content-publishing scope.
- Batch publishing is not ready. The existing five-account daily preflight still targets superseded handles and is read-only; the active six-brand Instagram/Threads roster has no verified current six-account publisher/test receipts. English SOS is the only newly verified current Instagram token in this session. No post was published.
- Next: update the account mapping and publisher to the current six Instagram + six Threads identities; obtain and verify each account's platform-specific write authorization; then run account-isolated tests with receipt URLs before enabling batch automation.


## 2026-11-23 KST — Korean SOS Instagram token stored; runbook written for remaining 10

- `task_id=meta-social-12-account-publish-20261123-1256-kst`. Guided the owner through the Meta
  developer console live (app `1383946033947009` "SEOUL TOPIK" / SIS Center Publisher-IG,
  Instagram app `2011251749706595`) → Instagram API → "Instagram 로그인이 포함된 API 설정" →
  access-token section. All 5 of the old 5-account-scheme Instagram handles were already absent
  from the new app's connected-account list; instead all 6 new handles except `chinese.sos1`
  were already present there with profile IDs: `korean_sos1`=17841410825136018,
  `seoul_journal1`=17841449179626171, `seoul_jisoo1`=17841404970616486,
  `japanese_sos1`=17841441813216531, `english_sos1`=17841441355349874. `chinese.sos1` is not yet
  connected to this app and needs "계정 추가" first.
- Owner logged into Instagram as `korean_sos1`, generated a token, and saved it:
  `META_INSTAGRAM_KOREAN_SOS1_ACCESS_TOKEN` (secret) and `META_INSTAGRAM_KOREAN_SOS1_USER_ID`
  (variable, `17841410825136018`) in environment `META-SOCIAL`. Confirmed present via
  `gh secret list` / `gh variable list` (names/timestamps only, no values read).
  Added `.github/workflows/meta-korean-sos-auth-preflight.yml` (same read-only `/me` identity
  pattern as the existing English one) — not yet run.
- **Correction/incident**: the korean_sos1 token value was visible in a screenshot the owner sent
  during this session, so it must be treated as exposed even though it was never typed into any
  file, log, or command by this session. Recommended the owner regenerate it once Meta-side
  (invalidates the old one) and re-save, next time convenient; not blocking.
- **Finding for separate cleanup, not resolved here**: `META-SOCIAL` still holds the old
  5-account-scheme secrets/variables (`*_SEOUL_TOPIK_*`, `*_SEOUL_CHRIS_*`, `*_SEOUL_JISOO_*`,
  `*_ENGLISH_PICK1_*`, `*_JAPANESE_PICK_*`) alongside the new `*_SOS1_*` keys.
  `ENGLISH_PICK1_USER_ID` (17841441355349874) is identical to the new `ENGLISH_SOS1` ID — same
  account, old key name, safe to retire later. `JAPANESE_PICK_USER_ID` (17841411813216531) does
  **not** exactly match the `japanese_sos1` ID found in this session (17841441813216531) — do
  not assume these are the same account; needs its own identity check before any reuse or
  retirement.
- Also found two different Meta apps issuing tokens for this one roster: app `2064957407740645`
  ("클로드", used for english_sos1's token) vs app `1383946033947009` ("SEOUL TOPIK", used for
  korean_sos1's token just now). Both are functionally valid bearer tokens; recommend
  standardizing on one (SEOUL TOPIK has confirmed `instagram_content_publish` scope) for future
  accounts to avoid confusion, not changed in this session.
- Wrote `docs/META_12_ACCOUNT_TOKEN_SETUP_RUNBOOK_2026-11-23.md`: a complete, click-by-click
  work order for the remaining 4 Instagram accounts (japanese_sos1, seoul_jisoo1,
  seoul_journal1, chinese.sos1) and all 6 Threads accounts, written so either the owner or
  another AI session can execute it without further back-and-forth. Every step past "log in"
  requires the account owner's own password/2FA/consent click and cannot be performed by any AI
  session — this is a hard boundary, not a missing capability to work around.
- No test publish was performed for korean_sos1 or any other account in this step. No randomized
  auto-publish scheduling was enabled (owner's own requirement: wait until all 12 are verified
  with test-publish public URLs first). Next action: run `meta-korean-sos-auth-preflight.yml`
  once to confirm identity, then work through the runbook's remaining 10 connections at whatever
  pace the owner can sustain.

## 2026-11-23 18:50 KST - English SOS live Instagram publish test verified

- `task_id=meta-social-12-account-publish-20261123-1256-kst`; user instructed that I carry the publishing work forward and specifically told me to use Desktop Commander and PowerShell.
- Used PowerShell to create a simple English SOS A1 travel-English image card and uploaded the public image asset `demo_assets/english-sos-publish-test.png` to `main` (asset commit `b7ed472bd7662648e4b00d0019d2d5711e6cbc3a`). Verified the raw image endpoint responded HTTP 200 with `image/png` before publication.
- Added a manual-only workflow `.github/workflows/meta-english-sos-publish-test.yml` (final workflow commit `561cd6b4969134bb3a9e9bd2512e76520db32419`). It reads only the English SOS GitHub environment secrets, checks `/me` against exact handle and ID, avoids duplicate identical captions, waits for the image container, publishes once, and verifies Instagram's permalink. It prints no token or response body. Workflow is `workflow_dispatch` only; no schedule was added.
- GitHub Actions run `45150520283` succeeded. Sanitized readback: `@english_sos1`, media ID `18135124276695322`, permalink `https://www.instagram.com/p/DgFGOG7lSYt/`, Meta timestamp `2026-11-23T09:50:01Z` (18:50:01 KST). The public Instagram page showed `@english_sos1` as the post owner.
- Caption teaches the A1 café phrase "Could I get a coffee, please?" and its Korean meaning. This is the first confirmed public test post among the 12 account/platform targets. No other post was sent and randomized automation remains disabled.
- Security: the separate Korean SOS token is recorded as visible in a screenshot. Do not run its preflight or publish with that credential; the owner must generate and save a replacement first, using their own password/2FA/consent if prompted.
- Next: replace and preflight Korean SOS, then continue account-by-account with the remaining Instagram and Threads credentials and public test receipts. Enable the 12-target randomized publisher only after all 12 identities and write permissions are verified and each has a test URL.

## 2026-11-23 Meta SNS credential check (Desktop Commander / PowerShell)
- Confirmed META-SOCIAL environment secret NAMES only; no secret values were read or printed.
- Present: Instagram ENGLISH_SOS1 access token + user ID; KOREAN_SOS1 access token secret + user ID repository variable (verified via `gh variable list`). Threads entries are legacy ENGLISH_PICK1, SEOUL_JISOO, and SEOUL_TOPIK; no *_SOS1 Threads secrets appeared in the list.
- Meta Developers SEOUL TOPIK Instagram API setup page shows 5 connected Instagram tester accounts: korean_sos1, seoul_journal1, seoul_jisoo1, japanese_sos1, english_sos1. It did not show chinese.sos1 on this app page.
- Korean SOS token UI showed an access token in a dialog during inspection. Treat that token as exposed; do not use it. Rotate and securely replace it. The dialog was closed without copying or saving that token.
- English SOS public test post already verified: https://www.instagram.com/p/DgFGOG7lSYt/ (GitHub Actions run 45150520283).
- Remaining work: rotate Korean SOS token and add its user ID, add/verify Chinese SOS tester, obtain the remaining Instagram/Threads account-specific tokens and IDs, then run one verified test per target.

## 2026-11-23 KST - Goal confirmed; Korean SOS login handoff ready

- Owner restated target: connect and verify 6 Instagram + 6 Threads accounts, store each account's token in GitHub Environment `META-SOCIAL`, and run stable scheduled publishing three times per day per account/platform (36 destination posts/day once fully enabled).
- Existing runbook's gate remains in force: do not activate scheduled publishing until all 12 identities/write permissions are verified and each target has a public test receipt URL. Current result is one of 12: English SOS Instagram.
- Meta `SEOUL TOPIK` Instagram API setup contains `korean_sos1` and its correct profile ID `17841410825136018`. Opened the account-specific OAuth login flow for Korean SOS. Login form is presented; credential submission, 2FA and consent are for the owner to complete. No login was submitted by this session.
- Existing Korean SOS token is exposed and must be replaced. After the owner completes login/consent and Meta displays the new one-time token, copy it directly into the GitHub `META-SOCIAL` secret `META_INSTAGRAM_KOREAN_SOS1_ACCESS_TOKEN`; preserve its already-confirmed ID in variable `META_INSTAGRAM_KOREAN_SOS1_USER_ID`. Do not record the token value.
- No scheduled workflow was enabled and no other account was published in this step. Next: owner completes Korean SOS login/consent; then securely save replacement, run the read-only identity preflight and one public test, and continue the other 10 targets.
- Japanese identity correction from the current Meta API setup screen: row `japanese_sos1` displays ID `17841411813216531`, while the prior runbook/ledger had `17841441813216531`. Treat as unresolved; do not save/reuse either as confirmed until account token `/me` identity preflight verifies the correct value.
## 2026-11-23 KST - Korean SOS login advanced to 2FA selection

- In response to the owner's correction that account login had already been completed before, resumed the existing Korean SOS OAuth flow without asking for the credentials again.
- The login form had the `korean_sos1` username and a masked password present. Submitted the existing form and Instagram accepted it, advancing to its two-step verification chooser.
- Current screen offers: passkey/biometric (selected by default), WhatsApp to the registered number ending `35`, or a saved backup code, plus more options. This session did not choose a method or enter/receive a code; the owner must complete this authentication check.
- No token has been copied or saved during this step. Next: after the owner completes the 2FA challenge and the Meta token dialog appears, capture the token directly to the `META_INSTAGRAM_KOREAN_SOS1_ACCESS_TOKEN` GitHub Environment secret without printing it; verify identity via the `/me` preflight, then conduct the authorized Korean SOS test publish.

## 2026-11-23 KST — 12개 Instagram/Threads 자동발행 준비 재개

- task_id: `meta-12-destination-publisher-20261123`
- 목표 확정: Instagram 6개 + Threads 6개, 각 목적지 하루 3회씩(총 36개 슬롯/일), Asia/Seoul 기준 08:10–22:50 무작위 분산. 사용자가 이미 진행한 Meta 로그인/토큰 작업을 다시 요구하지 않는다.
- 최신 GitHub 상태를 대조한 결과, 기존 `meta-randomized-dispatch.yml`는 구형 5계정용 Threads 텍스트 발행기였고 Instagram 발행은 하지 않았다. 과거 실행은 `state_changed=false`였으며 12개 신규 목적지 자동 발행이 아니었다.
- 오발행 방지: 구형 워크플로를 수동 비활성화하고 `META_LIVE_PUBLISH=false`로 설정했다. 신규 스케줄러도 `META_12_TARGETS_READY=false` 및 두 변수가 모두 true여야 실행된다.
- 신규 feature branch `codex/meta-12-destination-publisher-20261123`에 12개 계정별 정책, 균등한 세 슬롯 시간대, 무작위 스케줄러, read-only 신원 사전검증, 단일 계정 테스트 발행, 공개 URL 영수증 기반 준비도 게이트를 추가했다. 서울저널은 검토된 출처가 있는 큐 항목 없이 발행할 수 없다. 토큰 값은 GitHub 파일/로그에 넣지 않는다.
- 확인된 기존 Instagram 테스트: `english_sos1` 1건, 공개 URL `https://www.instagram.com/p/DgFGOG7lSYt/`. 이번 작업에서 Korean SOS 토큰은 환경 Secret에 등록되어 있으며 사전검증 run `45153093854`에서 계정 ID 일치와 HTTP 200을 확인했다. 이 run은 identity-only이며 `PUBLISHING=NOT_ATTEMPTED`; 쓰기 권한과 공개 테스트는 아직 검증하지 않았다. 스크린샷 노출 이력이 있어 토큰 회전 권고는 유지한다.
- 현재 저장소 준비도 기록: 2/12 목적지만 신원 확인(English Instagram, Korean Instagram), 1/12만 공개 테스트 URL 확인(English Instagram). 따라서 자동 발행은 의도적으로 차단 상태다.
- 확인할 차단 항목: 나머지 10개 목적지의 실제 토큰/ID와 권한/테스트, Korean Instagram 쓰기 권한 및 테스트, Japanese SOS ID 불일치(`17841411813216531` 대 이전 `17841441813216531`), Threads 계정별 승인/토큰, 중국어 IG 앱 연결 상태.
- 다음 단계: feature branch의 안전성/워크플로 정적 검토를 마치고 PR을 연다. PR 병합 후 Actions에서 계정별 read-only 사전검증과 1회 테스트를 진행할 수 있다. 12개 테스트가 전부 확인되기 전에는 `META_12_TARGETS_READY`를 켜지 않는다.


## 2026-11-23 KST — Meta 12 Actions merged and Korean Instagram test verified

- task_id: `meta-12-destination-publisher-20261123`
- PR #289 merged to `main` as commit `7c849dabd95753772cbd84bad4a9d544dc3ad573`. The 12-destination workflows are now visible in GitHub Actions.
- Reconciled actual `META-SOCIAL` environment: `META_LIVE_PUBLISH=false` and `META_12_TARGETS_READY=false`; verified manually in GitHub settings. Legacy dispatcher remains disabled. Automatic publishing remains blocked.
- Corrected English SOS Instagram ID mapping: existing ID was stored as a Secret, while the new workflow reads it as an Environment variable. Added `META_INSTAGRAM_ENGLISH_SOS1_USER_ID` environment variable using the already recorded exact ID. No token value was exposed.
- Read-only all-destination preflight run `45157747497` succeeded: English SOS Instagram and Korean SOS Instagram verified (2/12); the other ten destinations returned missing credentials. `PUBLISHING=NOT_ATTEMPTED` for this run.
- Explicitly authorized one-account test workflow run `45157899793` published and verified Korean SOS Instagram. Public URL: `https://www.instagram.com/p/DgFLy1yG_7m/`. Readiness registry now records identity and write scope verified, plus the public test URL. No other destination was published.
- Current readiness: 2/12 identities and write permissions verified; 2/12 destinations have public test URLs (English SOS Instagram and Korean SOS Instagram). Threads and remaining accounts are not ready. The scheduled workflow still requires all 12 rows and both false switches to be deliberately set true; neither switch was enabled.
- The GitHub CLI local auth was expired/unavailable; the connected browser session was used for GitHub Actions UI dispatch. No credential was re-entered.
- Next: match each remaining existing account token/ID to the workflow's exact `META_{PLATFORM}_{ACCOUNT}_ACCESS_TOKEN` Secret and `META_{PLATFORM}_{ACCOUNT}_USER_ID` Environment variable names, then run preflight and one test per destination. Do not enable live schedule until all 12 are verified.


## 2026-11-23 19:44 KST — Legacy Meta token alias read-only preflight

- task_id: `meta-12-destination-publisher-20261123`; continued from PR #289/main. No account login or credential entry was requested again.
- Failure recorded: initial alias attempt commit `7fa3b73889195aa0aac347209dc656032cedbccd` produced an invalid workflow due to duplicate YAML environment keys; run `45158396140` failed during workflow parsing before any preflight or publishing step. No post was attempted.
- Corrected read-only mapping on branch `codex/meta-legacy-token-readonly-audit-20261123`, commit `23f4ecffd03eacc1b13869e5b92113b9c4ccbac0`. Legacy token names are referenced only inside the identity preflight; no publishing workflow mapping or live switch was changed.
- Read-only run `45158789852` completed. Sanitized result: `INCOMPLETE VERIFIED=2/12 PUBLISHING=NOT_ATTEMPTED`. Existing aliases made Japanese Instagram ID `17841411813216531` and some other legacy tokens available to the check, but did not produce additional exact target identity matches. Credential values were masked; never record or reuse them based on presence alone.
- Environment inspection in the run confirms some targets have no corresponding values (including Chinese Instagram, Japanese/Chinese Threads, Seoul Journal Threads); Threads Korean legacy mapping had a token but no user ID variable. This is incomplete preflight evidence, not a request for the owner to repeat login.
- Existing confirmed state remains: English + Korean Instagram identity/write verified and public test URLs `https://www.instagram.com/p/DgFGOG7lSYt/` and `https://www.instagram.com/p/DgFLy1yG_7m/`. All other destinations remain unverified for this publisher.
- Both activation switches remain false; no automated schedule is active. Next: inspect the sanitized per-target report and reconcile IDs/handles from authoritative Meta account records; only exact matches may be used for account-isolated write tests. Do not enable live scheduling until all 12 destinations have exact identity, write permission and public test receipts.

- PR #290 merged to `main` as `c2f66d6531210234737a456f024855eae8ef0c13` after the corrected branch preflight completed; the only workflow change is read-only alias mapping. Live scheduling remains off.

- Per-target sanitized summary from successful run `45158789852`: Instagram `english_sos1` VERIFIED, `japanese_sos1` MISMATCH_OR_API_ERROR, `chinese.sos1` MISSING_CREDENTIALS, `korean_sos1` VERIFIED, `seoul_jisoo1` MISMATCH_OR_API_ERROR, `seoul_journal1` MISMATCH_OR_API_ERROR. Threads: `english_sos1` MISMATCH_OR_API_ERROR, `japanese_sos1` MISSING_CREDENTIALS, `chinese.sos1` MISSING_CREDENTIALS, `korean_sos1` MISSING_CREDENTIALS, `seoul_jisoo1` MISMATCH_OR_API_ERROR, `seoul_journal1` MISSING_CREDENTIALS. Do not infer ownership from secret presence; mismatches are blocked pending correct target token/ID pair. No publishing calls were made.


## 2026-11-23 20:10 KST — Meta app role audit explains remaining Meta 12 blockers

- task_id: `meta-12-destination-publisher-20261123`. Read-only inspection of both developer apps and the Actions account summary; no access, role, token, or publishing setting changed.
- Successful preflight `45158789852` exact results: IG English/Korean VERIFIED; IG Japanese, Seoul Jisoo, Seoul Journal MISMATCH_OR_API_ERROR; Chinese IG MISSING. Threads English, Seoul Jisoo MISMATCH; Threads Japanese/Chinese/Korean/Seoul Journal MISSING.
- Meta app `1383946033947009` (SEOUL TOPIK / Instagram app `2011251749706595`) Instagram API setup lists five connected accounts: Korean, Seoul Journal, Seoul Jisoo, Japanese, English; Chinese absent. Its Threads API permission page is configured with basic and content-publish test readiness, but the user-token generator lists only Korean SOS and Seoul Jisoo1.
- Role page for app `1383946033947009`: Instagram tester roster includes Korean, Seoul Journal, Seoul Jisoo, Japanese, English; Threads tester roles show Korean and Seoul Jisoo accepted, English and Seoul Journal pending, Japanese and Chinese absent.
- Meta app `2064957407740645` (Claude; Threads app `4437755549887296`) user-token generator has no tester rows. Role page lists all six current Instagram testers (English, Japanese, Chinese, Korean, Seoul Jisoo, Seoul Journal), but all six Threads tester invitations (English, Japanese, Chinese, Korean, Seoul Jisoo, Seoul Journal) are PENDING.
- Root cause: stale legacy tokens/IDs and unaccepted or unassigned Threads tester permissions; account labels alone do not prove a usable token. At least English and Seoul Journal Threads cannot mint from the SEOUL TOPIK generator while invitation is pending; Japanese/Chinese Threads are not assigned there. The user’s prior setup work is preserved; do not ask for routine login again.
- No new token was generated and no app role/invitation was accepted. No post was published. GitHub secrets and account-specific ID variables were not modified. Both live-publish/readiness switches remain false.
- Before the next security-sensitive Meta permission or token-generation action, obtain action-time confirmation for the exact roster and scope. Next: after approval, resolve pending invitations in a safe batch, generate target-specific tokens, store them only in the named `META-SOCIAL` GitHub environment, run identity preflight, then one account-isolated test per destination. Never publish scheduled content until all 12 receipts pass.


## 2026-11-23 KST — Meta 10개 토큰 발급 재개 및 일본 SOS 인증 대기

- task_id: `meta-12-destination-publisher-20261123`
- 사용자 action-time 승인: 남은 10개 계정에 대한 Meta 권한 승인, 계정별 토큰 발급, `META-SOCIAL` GitHub Secret 저장 및 계정별 테스트 게시를 진행하도록 승인받음. 자동 예약은 12개 전부 확인 전까지 비활성 유지.
- 앱 및 연결 상태 확인은 이전 기록을 재사용함. 새 로그인 요구를 반복하지 않음.
- 현재 실제 진행: Claude Meta 앱의 일본 SOS Instagram 토큰 OAuth 흐름을 열었으나 Instagram이 계정 재인증을 요구함. Chrome 로그인 탭 하나를 열어 둠. 비밀번호/2FA는 소유자가 직접 입력해야 하므로 이 세션은 대기 상태이며 비밀번호나 코드는 채팅/로그에 요청하거나 저장하지 않음.
- 이 시점에서 새 토큰은 발급·저장되지 않았고 공개 게시도 하지 않음. 기존 2개 확인 상태와 두 자동 발행 보호 스위치(false)는 변경하지 않음.
- 다음: 소유자가 열린 Instagram 탭에서 일본 SOS 인증을 마치면 OAuth 권한 동의와 토큰 발급을 이어서 처리한다. Threads 초대 수락 및 나머지 계정 토큰은 같은 인증 세션을 재사용할 수 있는 범위에서 이어가되, 계정별 새 비밀번호/2FA 화면이 다시 나오면 해당 계정만 소유자 입력 대기 상태로 기록한다. Secret 값은 파일이나 로그에 절대 기록하지 않는다.


## 2026-11-23 20:52 KST — Japanese SOS Instagram token saved and test publish verified

- task_id: `meta-12-destination-publisher-20261123`
- Owner generated the Japanese SOS Instagram token in Meta and requested direct storage in GitHub. Saved it as environment Secret `META_INSTAGRAM_JAPANESE_SOS1_ACCESS_TOKEN` in `META-SOCIAL`; added Environment variable `META_INSTAGRAM_JAPANESE_SOS1_USER_ID=17841411813216531`. Secret value was not intentionally included in GitHub files or the final report.
- Single-test workflow `meta-12-single-test-publish.yml`, run `45168997096`, checked exact `/me` ID and handle, then published one authorized Japanese SOS Instagram test. Result: `TEST_PUBLISHED_AND_VERIFIED`; public URL https://www.instagram.com/p/DgFUQEhFRxK/.
- The two schedule gates `META_LIVE_PUBLISH` and `META_12_TARGETS_READY` remain false. No recurring schedule activated.
- Security note: Meta displayed the one-time token in an accessibility state while the GitHub form was being verified. Treat this token as potentially exposed; recommend rotating it after the account workflow is complete, and never include its value in records or logs.
- Current confirmed Instagram test destinations: English SOS and Japanese SOS; Korean SOS has identity verified but still needs a write test. Remaining nine of twelve require exact credential/identity checks and a one-time test each. Continue from existing session and only hand off where Meta explicitly requests owner password/2FA.


## 2026-11-23 KST — Remaining Instagram token OAuth logins staged

- task_id: `meta-12-destination-publisher-20261123`
- After Japanese SOS was completed, opened the current-app OAuth login tabs for the three other Instagram accounts that already appear in the app's connected account roster: `chinese.sos1` (17841411010918367), `seoul_jisoo1` (17841404970616486), and `seoul_journal1` (17841449179626171).
- Meta is forcing fresh account authentication for each distinct target. All three Instagram login forms are open and marked for owner handoff. No password/2FA was entered by this session; no token generated for these three yet.
- Next action after owner completes the three account-specific sign-ins and consent screens: capture each generated token directly into its matching `META-SOCIAL` Secret, ensure current exact ID variables exist, run the existing one-account identity/write test, and record each public URL.
- Threads remain unresolved: all six tester invitations in the selected Meta app were pending on the last role audit; account-specific Threads authorization and tokens still need completion. Both schedule gates remain false.


- Follow-up UX step: populated only the public account handles in the three matching Instagram login forms (`chinese.sos1`, `seoul_jisoo1`, `seoul_journal1`) to distinguish the identical login tabs. No login button was submitted; any saved-password autofill remains for the owner to review and submit, and any 2FA remains owner-entered.


## 2026-11-23 KST — Seoul Journal Instagram token attempt rejected by profile mismatch

- task_id: `meta-12-destination-publisher-20261123`
- User-provided Meta result for `seoul_journal1` (Instagram ID `17841449179626171`) showed the error: “입력된 자격 증명이 선택된 테스터 프로필과 일치하지 않습니다.” The dialog had no usable access-token value or copy control; this attempt did not issue a token and no Secret was changed.
- Read-only check of the same app `2064957407740645` Roles page shows the Instagram Tester role for `seoul_journal1` is present (as are all six listed Instagram tester roles); therefore this screenshot is not evidence that its tester invitation is pending. The current OAuth login/selected tester profile does not match the selected `seoul_journal1` target. Retry only with the exact `seoul_journal1` Instagram profile selected and authenticated. Do not reuse or save any value from this failed dialog.
- The same Roles page shows all six Threads Tester invitations still pending. No roles were modified. Both publisher readiness/schedule gates remain false.
- Progress remains: two Instagram public test URLs verified (English and Japanese); Korean Instagram identity is verified but needs its public write test. Nine credentials/identity pairs remain to validate or issue (Chinese, Seoul Jisoo, Seoul Journal Instagram and six Threads); ten public test posts remain including Korean. No post was made during this diagnostic.


## 2026-11-23 21:20 KST — Seoul Journal Instagram token saved to META-SOCIAL

- task_id: `meta-12-destination-publisher-20261123`
- The Meta token-success dialog identified `seoul_journal1`, Instagram account ID `17841449179626171`, and showed no profile-mismatch error. Saved the credential as GitHub Environment Secret `META_INSTAGRAM_SEOUL_JOURNAL1_ACCESS_TOKEN` in `META-SOCIAL`; saved `META_INSTAGRAM_SEOUL_JOURNAL1_USER_ID=17841449179626171` as an environment variable. GitHub's environment page confirmed both names/ID. No credential value is recorded here.
- A redundant OAuth login tab was opened while checking the one-time token copy flow and then closed; it was not submitted, and no further owner login is needed for this saved credential.
- The one-time token value was briefly present in the browser accessibility output during capture. Treat the issued token as potentially exposed and rotate it after the remaining account setup; replace the GitHub Secret with the replacement token. Do not publish it in chat, screenshots, logs, or repository files.
- No post was sent in this step. Both publisher gates remain false. The one-account identity/write check and public test post for Seoul Journal remain outstanding; continue the already approved roster only with the appropriate account-specific token and exact identity validation.

## 2026-11-23 KST — Meta 12개 자동발행 게이트 재점검

- task_id: `meta-12-destination-publisher-20261123`
- 사전점검에서 Japanese SOS Instagram과 Seoul Journal Instagram이 구형 Secret 별칭을 참조하던 오류를 수정했다. 수정 commit: `d19032f18c1e5b37a36920761fa89d55c5b23c48`. 일본 계정은 `META_INSTAGRAM_JAPANESE_SOS1_ACCESS_TOKEN`, 서울저널 계정은 `META_INSTAGRAM_SEOUL_JOURNAL1_ACCESS_TOKEN`을 읽도록 정리했다.
- read-only 사전점검 run `45174144792` 성공: `VERIFIED=4/12`, `PUBLISHING=NOT_ATTEMPTED`. 이 점검은 게시 API를 호출하지 않았다.
- 발행준비도 원장의 공개 테스트 증거는 현재 3/12: Instagram English SOS, Japanese SOS, Korean SOS. 남은 9개는 중국어·서울지수·서울저널 Instagram 및 6개 Threads이며, 아직 각 목적지의 신원/쓰기 권한과 공개 테스트 URL이 모두 검증되지 않았다.
- `META_LIVE_PUBLISH=false`, `META_12_TARGETS_READY=false` 유지. 12개 전부 검증 전에는 10분 스케줄이 게시하지 않도록 잠겨 있다. 단체 발행을 시작할 수 있는 상태가 아니다.
- 다음: 기존 승인된 범위에서 남은 계정의 정확한 토큰/ID 및 Threads 권한을 대조하고, 목적지별 단일 테스트를 완료해 URL 영수증을 등록한다. 두 게이트는 계속 false로 유지한다. 비밀 값은 기록하지 않는다.

## 2026-11-23 21:28 KST — Seoul Journal Instagram test stopped before publishing

- task_id: `meta-12-destination-publisher-20261123`
- Already-authorized one-account test run `45174662670` targeted Instagram `seoul_journal1`. The workflow received that target's token and ID, and its exact Meta `/me` ID+handle comparison passed (otherwise the script would have stopped before the next step).
- The script then failed while pushing its `ATTEMPT_RESERVED` readiness update to `main` (`git push origin HEAD:main`, exit 1). The failure occurred before any Instagram media container or publish API call. No Seoul Journal test post was sent and no reservation/URL was written to the remote readiness file.
- The job log showed no target credentials configured in `META-SOCIAL` for Instagram Chinese SOS and Seoul Jisoo, and no Threads token/ID pairs for all six handles. Token values were masked; no values are recorded.
- Current test receipts remain 3/12; both publisher gates remain false. Mass scheduling is still blocked.
- Next: diagnose the Actions `main` push rejection and make the reservation/receipt write robust without bypassing branch protections; then resume the already-authorized Seoul Journal single test. Continue remaining target-specific setup; do not enable the schedule until 12/12 verified receipts exist.

## 2026-11-23 21:30 KST — Tistory local-runner queue found 100% stale; archived and wiped

- Owner asked whether Tistory auto-publish (the local Playwright runner set up earlier this
  session) is actually working. Checked `.local/tistory-queue.sqlite3` on the owner's PC: 81
  jobs total, **0 had ever published** (`remote_id` empty on every row, all time). Ran two
  manual batches (1 job, then 10 jobs) after deploying the attempt-cap fix below; **all 10**
  failed the same `ARTICLE_LENGTH_BLOCKED` check (800–1300 characters against a 2500–4500
  requirement).
- Checked the Google Sheet queue tab (`자동화_발행대기`, id
  `12l1w6g-DF4YvVpkEx8YCEsIMTf7TXkUzANm3ldauYiI`) directly: 741 total rows, 74 marked `ready`
  (the sync source for the local queue). **All 74** were created between 2026-09-05 and
  2026-09-28 — none are recent. This confirms the entire backlog is dead 2.5-month-old test/bulk
  content, not a mix of real content blocked by a few bad rows.
- Fix 1 (code, commit `2de5eca2`, pushed to `main`): `process_jobs()` in
  `scripts/tistory_local_runner.py` selected `state IN ('pending','retry') ORDER BY rowid` with
  no attempt cap, so permanently-too-short rows retried every single run forever and
  monopolized every `--max-jobs` batch at the front of the FIFO queue. Capped retry selection at
  3 attempts.
- Fix 2 (data): per the owner's explicit instruction to delete the old backlog and start fresh
  from now, batch-updated all 74 `ready` rows' status column to `archived_stale_20261123` in the
  Sheet (not row-deleted, to preserve history) so `sync_sheet_to_local()`'s `status in
  {ready,대기}` filter no longer pulls them. Then deleted the local
  `.local/tistory-queue.sqlite3` on the owner's PC so the local queue rebuilds clean on next
  sync. The 17 already-`local_attention_required` rows and other terminal statuses were left
  untouched (they don't resync regardless).
- Net effect: Tistory auto-publish is **not yet confirmed working** — no job has ever actually
  published through this pipeline. The blocking dead backlog is now cleared; the real test is
  whatever happens the next time new "ready" rows are queued and the scheduled tasks
  (`TistoryAutoPublish_Morning/Lunch/Evening`) run against them. Next: watch the next real run
  for an actual publish (`remote_id`/public URL), not just absence of a length-block error.

## 2026-11-23 21:37 KST — Meta receipt push repaired; Seoul Journal Instagram verified

- task_id: `meta-12-destination-publisher-20261123`
- Corrected `scripts/meta_12_publisher.py` commit helper in commit `644f94067e6eb3d19018120db3f3066ef22793ef`: on a rejected receipt push it fetches current `main`, rebases the single local receipt commit once, then retries a normal push. No force push or branch-protection bypass. This repairs the pre-publication reservation failure path and benefits the scheduled receipt writer too.
- Retried the previously authorized Seoul Journal Instagram one-account test. Run `45175984903` completed successfully with `RESULT=TEST_PUBLISHED_AND_VERIFIED`; exact account identity, write permission and public URL are now recorded in `data/meta_12_destination_readiness.json`. URL: https://www.instagram.com/p/DgFZYcKFvOc/.
- Current public test receipts: 4/12 (English, Japanese, Korean, Seoul Journal Instagram). Chinese and Seoul Jisoo Instagram have no exact token/ID in the environment; all six Threads exact token/ID pairs are absent in the test workflow environment. The prior job log masked secrets; no secret value recorded.
- Both live-publishing switches remain false; no recurring publication was launched. Remaining 8 destinations must receive exact credentials and account-isolated verification before activation.

## 2026-11-23 21:4x KST — Threads tester acceptance requires owner confirmation

- task_id: `meta-12-destination-publisher-20261123`
- Read-only inspection of Meta app `2064957407740645` Roles and Threads account settings confirms all six Threads tester invitations remain pending.
- The currently authenticated Threads profile is `japanese_sos1`; its Website Permissions > Invitations tab shows the Claude developer app tester invitation and an Accept control. Meta's confirmation text states acceptance represents participation as an app tester and agreement to the Meta platform terms and developer policy.
- No invitation was accepted and no role/security setting changed. Waiting for the owner to confirm acceptance at action time. Current GitHub readiness remains four public tests out of twelve; activation gates remain false.

## 2026-11-23 21:4x KST — Japanese SOS Threads tester invitation accepted

- task_id: `meta-12-destination-publisher-20261123`
- User explicitly approved accepting all six pending Threads tester invitations. Accepted the current `japanese_sos1` invitation through Threads Website Permissions. Rechecked Meta app Roles: Japanese SOS Threads row no longer shows the pending marker. No other invite was accepted yet.
- Meta Account Center currently lists four Threads profiles under the linked account: `korean_sos1`, `japanese_sos1`, `chinese.sos1`, `seoul_jisoo1`. It lists all six Instagram profiles, but no `english_sos1` or `seoul_journal1` Threads profile. The other five Threads role invitations remain pending in the app Roles view; account-specific switching/creation is still needed to accept the four other existing profiles and establish/link the two absent profiles.
- No Threads token was generated or saved, and no Threads test post was sent. Instagram public-test receipts remain 4/12; schedule gates remain false.

## 2026-11-23 21:48 KST — Threads tester roster rechecked after owner approval

- task_id: `meta-12-destination-publisher-20261123`
- User gave action-time approval to accept all six Threads tester invitations, including the stated tester participation and Meta platform/developer-policy terms.
- Rechecked Meta app `2064957407740645` (Claude) Roles. Japanese SOS Threads is not marked pending; the other five Threads tester invitations are still pending: English SOS, Chinese SOS, Korean SOS, Seoul Jisoo and Seoul Journal.
- Rechecked the Threads API setup app `1383946033947009` (SEOUL TOPIK): Korean SOS and Seoul Jisoo Threads roles are present without a pending marker; English SOS and Seoul Journal are pending; Japanese SOS and Chinese SOS are not assigned there. Its role roster does not match the six-account Threads roster in app 2064957407740645.
- Current Threads login is `japanese_sos1`. Account Center shows four linked Threads profiles: Korean SOS, Japanese SOS, Chinese SOS and Seoul Jisoo; English SOS and Seoul Journal are not linked there. Current Japanese profile's Website Permissions > Invitations page shows a `Claude` row with a delete action but no visible accept action. No further role invitation was accepted during this check.
- No account credentials or authentication codes were entered. No new Threads token was issued or stored, and no Threads post was made. Instagram public test receipts remain 4/12; `META_LIVE_PUBLISH` and `META_12_TARGETS_READY` remain false.
- Next: resolve the correct app/account invitation flow for the five pending roles and the two Threads profiles absent from Account Center; then obtain account-specific Threads tokens, store only in the approved GitHub environment, and run isolated identity/write tests. Keep scheduled publishing disabled until all 12 receipts pass.

## 2026-11-23 21:58 KST — Corrected Threads profile interpretation; fresh preflight

- task_id: `meta-12-destination-publisher-20261123`
- Owner correction: the count of four Threads profiles visible in Meta Account Center is not proof that only four Threads accounts exist and is not the publishing blocker. Do not use Account Center's linked-profile count as the destination roster.
- Ran read-only GitHub Actions preflight `45179169663` on `main`; job completed successfully with `RESULT=INCOMPLETE VERIFIED=4/12 PUBLISHING=NOT_ATTEMPTED`. No publishing API was called.
- Repository readiness receipt `data/meta_12_destination_readiness.json` lists four verified public Instagram tests (English SOS, Japanese SOS, Korean SOS, Seoul Journal). The other eight Instagram/Threads destinations have no public test receipt in this registry yet.
- Schedule policy is already configured for three randomized slots per account on both Instagram and Threads, Asia/Seoul time, across 08:10–22:50 KST. The scheduled workflow checks every 10 minutes, but requires both `META_LIVE_PUBLISH=true` and `META_12_TARGETS_READY=true`; both remain false. The publisher additionally fails closed unless all 12 exact identity/write-scope checks and public test receipts pass.
- Correct current explanation: automatic publishing is stopped by the explicit 4/12 verification gate, not by the four-profile Account Center count. Next work is to match each remaining stored token/ID to its intended account, finish the isolated public tests, then activate the already-configured schedule only when 12/12 pass. Do not ask the owner to repeat logins already completed; reuse current authenticated sessions and existing approved secrets wherever possible.


## 2026-11-23 22:0x KST — Threads 6개 테스터 초대 화면 재확인 및 계정별 수락 한계 기록

- task_id: `meta-12-destination-publisher-20261123`
- 사용자가 제공한 Meta Developers Roles 화면과 현재 화면을 재확인했다. Threads Tester 역할은 6개 계정 모두 등록되어 있다. `japanese_sos1`는 수락 상태이며 `english_sos1`, `chinese.sos1`, `korean_sos1`, `seoul_jisoo1`, `seoul_journal1` 다섯 계정은 대기 중이다. “계정이 없거나 역할이 누락됐다”는 이전 해석은 잘못이므로 폐기한다.
- 현재 브라우저의 Threads 인증 프로필은 `japanese_sos1`이다. 해당 세션의 프로필/설정 UI에는 다른 다섯 계정으로 바꾸는 전환 항목이 나타나지 않았고, 일본 계정에 이미 수락된 초대가 나머지 계정의 초대를 대신 수락하지 않는다. 다른 계정 비밀번호·2단계 인증을 대신 입력하거나 계정 경계를 우회하지 않았다. 따라서 이 세션에서는 나머지 5건을 수락할 수 없었다.
- Meta tester 초대 등록 완료: 6/6. 초대 수락 완료: 1/6. Threads 토큰·게시 검증은 별도 미완료다.
- GitHub Actions read-only preflight `45179169663`: `VERIFIED=4/12`, `PUBLISHING=NOT_ATTEMPTED`. 확인된 공개 시험 게시 영수증은 Instagram 4개뿐이다. 8개 목적지에 공개 시험 영수증이 아직 없어 자동 게시 게이트가 닫혀 있다.
- `META_LIVE_PUBLISH=false`, `META_12_TARGETS_READY=false` 유지. 계정 초대 수락이나 계정센터 프로필 수는 게시 검증을 대체하지 않는다. 기존 승인 범위에서 다른 계정의 기존 로그인 세션/초대를 이어서 사용할 수 있을 때만 진행하고, 계정 로그인/2FA가 요구되면 소유자가 해당 계정 세션에서 수락해야 한다. 비밀값은 기록하지 않는다.


## 2026-11-23 22:1x KST — 별도 Edge 세션에 Threads 로그인 화면 준비

- task_id: `meta-12-destination-publisher-20261123`
- 기존 Chrome Threads 세션은 `japanese_sos1`로 로그인되어 있고, 웹사이트 권한 > 초대 탭에는 “Claude” 행과 삭제 버튼만 표시되어 다른 계정의 수락 버튼은 없었다. 프로필 링크/더보기 메뉴에서도 계정 전환 항목을 찾지 못했다.
- 기존 일본 계정 세션을 로그아웃하거나 변경하지 않도록 별도 Edge 탭에 Threads 로그인 화면을 열었다. 로그인 폼은 계정 ID와 비밀번호 입력을 기다리는 상태다. 이 세션에서 자격 증명, 2FA 코드 또는 동의 항목을 입력/제출하지 않았다.
- 현재 남은 조치: 계정 소유자가 로그인 화면에서 수락할 Threads 계정으로 인증하면, 기존 승인 범위 안에서 해당 계정의 초대 수락 후 토큰 발급과 개별 게시 검증을 이어간다. 다른 계정 비밀번호/2FA는 에이전트가 입력하지 않는다. 자동 발행 게이트는 4/12 공개 테스트 상태로 계속 닫혀 있다.


## 2026-11-23 22:xx KST — Threads 테스터 초대 상태 재확인

- task_id: `meta-12-destination-publisher-20261123`
- SEOUL TOPIK 앱(`1383946033947009`) Roles 화면을 새로고침해 확인: Threads Tester 6개 중 `korean_sos1`, `seoul_jisoo1`, `japanese_sos1`는 수락 상태이며 `chinese.sos1`, `english_sos1`, `seoul_journal1`은 대기 중이다. 즉 이 앱에서 현재 미수락은 3개다. 사용자가 직전 제공한 화면에서는 네 계정이 대기였으나, 최신 화면에서는 일본 계정이 수락으로 갱신되어 상태가 달라졌다.
- 현재 Threads 로그인 세션은 `japanese_sos1`; 해당 세션의 초대 목록에는 수락 가능한 대기 초대가 없다. 별도 Edge Threads 로그인 화면을 열어두었다. 자격 증명/2FA는 입력하거나 제출하지 않았다.
- 이번 확인에서 새 초대는 수락하지 못했다. 중국어, 영어, 서울저널 세 계정의 계정별 인증 세션이 필요하다. 자동발행 게이트와 게시 검증 상태는 변경하지 않았다.


## 2026-11-23 22:xx KST — Meta 역할표의 대기 초대 4건 정정

- task_id: `meta-12-destination-publisher-20261123`
- 소유자가 제공한 최신 SEOUL TOPIK 앱 역할 화면에서 대기 4건을 확인했다: Instagram `chinese.sos1` 1건, Threads `chinese.sos1`, `english_sos1`, `seoul_journal1` 3건. 일본·한국·서울지수 Threads 역할은 수락 상태다.
- 앞선 재확인 기록의 “미수락 3개”는 Threads 초대만 센 값이었다. 전체 대기 초대는 4건으로 정정한다.
- 아직 네 초대를 수락하지 못했다. 현재 Threads 세션은 일본 계정이며, 별도 Edge에는 `english_sos1` 아이디가 채워진 Threads 로그인 화면이 열려 있다. 비밀번호와 2단계 인증은 입력/제출하지 않았다. 중국 Instagram을 포함한 각 초대는 해당 계정으로 로그인한 세션에서 수락해야 한다.
- 토큰, 게시 검증, 자동발행 게이트 상태에는 변경이 없다.


## 2026-11-23 23:xx KST — Threads 계정 전환 재시도; 초대 미수락

- task_id: `meta-12-destination-publisher-20261123`
- 사용자가 초대 수락을 재차 지시해 기존 로그인 세션에서 계정 전환을 시도했다. Chrome Threads는 홈과 프로필 메뉴 모두 `japanese_sos1`로 표시됐고, 메뉴에는 피드 만들기만 있어 다른 계정 전환 항목이 없었다.
- Chrome Instagram에는 `seoul_journal1` 프로필 탭이 로그인 상태로 열려 있었지만, 그 프로필에서 Threads 링크를 열어도 Threads는 `japanese_sos1`로 열렸다. Edge는 `english_sos1` 사용자명이 입력된 Threads 로그인 화면이며 비밀번호 입력란은 비어 있다.
- 따라서 대기 4건(Instagram Chinese 1, Threads Chinese/English/Seoul Journal 3)은 이번 재시도에서도 수락되지 않았다. 사용자 비밀번호·2FA 입력, 다른 계정 경계 우회, 초대 설정 변경은 없었다. 다음 실질 단계는 대상 계정 세션에서 인증을 마친 후 해당 초대를 직접 수락하는 것이다.

## 2026-11-23 15:05 KST — Tistory pipeline: five real bugs found and fixed live, root cause of zero publishes identified

- Owner directive, verbatim summary: resume Tistory daily auto-publish (owner-approved lift of the
  2026-10-10 emergency pause, see earlier entry), then audit/fix the same writer/image pipeline
  across WordPress (`daily-network-publish.yml`) and Blogspot. Chain of real, confirmed-live bugs
  found and fixed in `scripts/tistory_local_runner.py`, `scripts/enqueue_tistory_drafts.py`,
  `scripts/tistory_writer.py`, `scripts/gemini_text.py`, `scripts/economy_text.py`,
  `scripts/content_engine_policy_20261110.py`, `scripts/replicate_image_provider.py`, and
  `.github/workflows/tistory-daily-plan.yml` (commits `2de5eca2` through `6dcf4693`, all pushed to
  `main`):
  1. Local queue had an unbounded retry loop (no attempt cap) that let a handful of permanently
     broken 2026-09-05 test rows monopolize every run forever; capped at 3 attempts.
  2. The entire local queue (81 jobs, 0 ever published) turned out to be 2.5-month-old dead
     test/bulk content once traced to the Sheet; archived all 74 stale `ready` rows.
  3. `enqueue_tistory_drafts.py` discarded an entire batch (including successfully generated
     drafts) if any single site failed quality; now queues partial successes.
  4. Writer's own `MIN_BODY_CHARS=800` "ready" floor didn't match the publisher's real 2500-4500
     requirement, so "ready" drafts still bounced at publish; aligned to the real floor.
  5. `gemini_text.py` only ever read `GEMINI_API_KEY`, silently ignoring `_2`/`_3` even though all
     three are configured and passed to every workflow using this writer (17 scripts repo-wide);
     Gemini's free-tier quota is per-project not per-key, so one key absorbed 100% of today's
     load. Now rotates all three.
  6. The charter-mandated Gemini→Groq→OpenRouter→Cerebras fallback was never actually wired past
     Gemini; Groq/OpenRouter calling code already existed but nothing invoked it, and there was no
     Cerebras integration at all. Wired all three in; added a Cerebras spec. This introduced a new
     live bug (`_DISCOVERED`/`_SKIP`/`_PREFER` referenced but never defined -- dead code until
     today, immediately crashed 3/4 sites in the first real run) which was found and fixed in the
     same session.
  7. **Root cause of every single image failure across every provider** (Pexels, Pixabay,
     Replicate all failed identically all day regardless of which API keys were set):
     `stable_image_hosting.host_permanently()` commits the found/generated photo into this repo
     via the GitHub Contents API and requires `GH_ASSET_TOKEN`/`GITHUB_TOKEN`/`GH_TOKEN` plus
     `contents: write`; the Tistory workflow had neither (`contents: read`, no token env var at
     all). This was never a credentials problem with any image provider; it was a missing
     permission on the workflow itself. Fixed.
  8. Per owner's explicit request, re-checked this same specific pattern (`GH_ASSET_TOKEN` present
     but `contents: read`) across every workflow that uses `host_permanently`. Found and fixed the
     identical bug in `daily-network-publish.yml` (the 25-site WordPress daily publish),
     `kvisa-one-daily.yml`, and `publish-blogger-33-now.yml` (whose own pre-existing Korean
     comment already warned hosting "fails silently" without the real cause ever being fixed).
     `blogger-33-daily-github.yml`, `blogger-image-probe.yml`, `blogger-single-publish.yml`,
     `newsrooms-daily-publisher.yml`, `stock-image-preflight.yml` and `blogger-rewrite.yml` were
     already correct and needed no change.
  9. Also reordered the Replicate image fallback (FLUX Schnell before SDXL Turbo) based on the
     owner's own Replicate dashboard history showing SDXL Turbo aborting while FLUX Schnell
     succeeded repeatedly, and reordered the Korean Gemini model chain to try lite/fast variants
     first per owner request.
- As of this entry: still no single Tistory post has been confirmed published with a real public
  URL. The owner-visible local-runner result after fix #7's deploy has not yet been checked; a
  fresh workflow run (`resume-20261123-0005`) is in flight with all nine fixes above combined.
  This entry exists so the finding isn't lost regardless of that run's outcome -- the image-
  hosting permission bug (#7/#8) is the most consequential: it explains why no draft from any of
  the audited platforms could ever have shipped with a representative image, independent of which
  stock/AI image provider or API key was in play.
- Next: confirm the in-flight run's actual local-publish result (public URL or specific
  remaining blocker); if WordPress/Blogspot's own daily workflows haven't run since this fix,
  their next scheduled/manual run is the real-world confirmation for #8.


## 2026-11-25 KST — japanese_sos1 Threads token setup awaiting authentication

- task_id: `threads-japanese-sos1-secret-20261125`; owner limited this request to `japanese_sos1`, with no separate USER_ID variable, and requested PR #295 squash merge.
- Fetched current GitHub main and verified PR #295 is already merged (2026-11-25 10:07:53 KST), merge commit `bc8551f2bc99706e0c167cb28fcd8035c59b4f78`. The publisher resolves /me ID from the token and still enforces the expected handle. No merge was repeated.
- Existing Chrome SEOUL TOPIK app `1383946033947009` / Threads app `1919604765661947` has japanese_sos1 in the user token generator. Its generate action opened the Threads authentication flow. Login did not complete: the page displayed a password error, then explicitly requested a password after the login submission. No password was retrieved or entered by the assistant. The flow requires owner authentication before consent/token generation can continue.
- Confirmed existing GitHub META-SOCIAL environment `26484618415` Add secret dialog has name `META_THREADS_JAPANESE_SOS1_ACCESS_TOKEN` and empty Value. No token was generated, copied, saved, logged, or screenshotted; no GitHub secret or USER_ID variable was changed. No workflow dispatch or test publication occurred.
- Retained one Threads login flow and the existing GitHub Add secret dialog; closed only the duplicate login popup opened during this attempt. Next: owner completes japanese_sos1 authentication in Chrome, then resume this exact token flow, copy token directly to the prepared secret Value, save and verify the secret name/update receipt without exposing its value. No other accounts are in scope.


## 2026-11-25 KST — japanese_sos1 Threads token saved to GitHub META-SOCIAL

- task_id: `threads-japanese-sos1-secret-20261125`; resumed after the owner reported completing authentication. Meta SEOUL TOPIK displayed the explicit `japanese_sos1` token-generated dialog.
- Acknowledged the token handling notice and used Copy. The browser virtual paste reported an empty virtual clipboard, so the token was transferred directly from the visible Token form value into the already-prepared GitHub Value field in memory, without printing the value or taking screenshots. The temporary transfer variable was cleared.
- Clicked Add secret in GitHub environment META-SOCIAL (`26484618415`) and verified the resulting Environment secrets table contains `META_THREADS_JAPANESE_SOS1_ACCESS_TOKEN` with its Edit control. The Add secret dialog completed; the Meta token dialog was closed with Done.
- Only japanese_sos1 was changed. No USER_ID variable was added, no other account secret or publishing gate was changed, and no manual workflow dispatch or test publication was performed. PR #295 was already merged as recorded above; this session did not repeat the merge.
- Requested token-save work is complete. Any subsequent publication must be verified separately through its workflow receipt and public URL; token storage alone is not a publication or token/API validation result. No credential values are included in this ledger.


## 2026-11-25 KST — Korean and Seoul Jisoo Threads token continuation blocked by account mismatch

- task_id: `threads-korean-jisoo-secrets-20261125`; owner explicitly authorized continuing the two remaining token-generator accounts, `korean_sos1` and `seoul_jisoo1`.
- Current SEOUL TOPIK user-token generator lists japanese_sos1, korean_sos1, and seoul_jisoo1. GitHub META-SOCIAL confirms the Japanese secret exists, dated November 25; the exact new `META_THREADS_KOREAN_SOS1_ACCESS_TOKEN` and `META_THREADS_SEOUL_JISOO1_ACCESS_TOKEN` entries are absent. Existing legacy `META_THREADS_SEOUL_JISOO_ACCESS_TOKEN` is a distinct name and was not replaced or assumed valid for the new handle.
- Clicked Generate for korean_sos1. The authorization page offered only `japanese_sos1` continuation, so consent was cancelled. Meta then showed `korean_sos1님용 액세스 토큰을 생성하는 중 오류가 발생했습니다` / `예외: 대상 Threads 계정에 대한 액세스가 거부되었습니다.` No mismatched token was saved.
- Inspected Threads home/profile/settings through normal UI to find account switching; current profile remains japanese_sos1. The profile menu only offered adding a column; the global menu SVG was hidden and its click timed out. Navigating /login returned to the existing Japanese session. A native-window maximize attempt failed because coordinate geometry was unavailable. Browser zoom keys were attempted during layout recovery; native Chrome later reported 67 percent zoom. No authentication/security settings were changed.
- Prepared GitHub Add secret with Name `META_THREADS_KOREAN_SOS1_ACCESS_TOKEN`, Value empty. The first name-fill attempt lost focus; refreshed state and verified the name after retry. No new secret was submitted. No token value was printed or screenshotted; the only screenshot was the non-token Threads home view. No workflow was dispatched and no post was created.
- Next action: owner switches the Threads browser session to korean_sos1, then generate that account token and save it into the prepared META-SOCIAL secret. Repeat with seoul_jisoo1 and `META_THREADS_SEOUL_JISOO1_ACCESS_TOKEN`. Confirm the displayed account before accepting consent; preserve the completed Japanese secret. Threads settings and GitHub Add secret are retained for handoff.


## 2026-11-25 KST — actual Chrome Threads login displayed for Korean account handoff

- Owner reiterated the full destination goal: six Instagram and six Threads accounts with token registration and verified automatic publishing; then explicitly asked to display the account-switch screen so the owner could authenticate.
- Correction: earlier requestUserTakeover calls did not foreground the Threads tab; the owner supplied a screenshot still showing the Meta dashboard. A voice screen-context capture could not inspect non-Codex apps on this device. No claim that those earlier handoffs displayed a login form is valid.
- Used native Chrome keyboard input to open an actual foreground tab and navigate to Threads. Verified the current profile was japanese_sos1. Native screenshots of the non-token home/profile confirmed that hovering/clicking inside the narrow left rail expands the sidebar, exposing the top-left hamburger menu. The global menu offers Settings and Logout; the profile header menu is a separate column menu.
- Opened the expanded global menu and selected Logout within the owner's authorized account-switch operation. Verified actual Chrome title and document now show Threads Login at `https://www.threads.com/login`, with username and password fields. The real visible tab is retained and handed to the owner for korean_sos1 authentication. No password was entered by the assistant, and no token values were screenshotted.
- No additional token was generated or stored; Japanese secret remains saved. No publication was dispatched. Next: owner logs in as korean_sos1 in the foreground Threads login; generate and save Korean token, repeat account switch/token registration for seoul_jisoo1, then audit all twelve destination credentials and publication receipts before enabling remaining automatic publishing.


## 2026-11-25 KST — Korean Threads token saved; Seoul Jisoo next

- Owner completed authentication; verified Threads profile link is `@korean_sos1` in both the browser page and actual native Chrome window.
- Closed the previous account-mismatch error, generated the korean_sos1 token in SEOUL TOPIK, and verified the returning authorization explicitly named korean_sos1 and its existing app connection. Continued that existing connection; Meta displayed the Korean account token-generated heading.
- Acknowledged the token handling notice and transferred the displayed Token form value directly in memory to the prepared GitHub META-SOCIAL Value. Cleared the transfer variable. Clicked Add secret and verified the visible `Edit META_THREADS_KOREAN_SOS1_ACCESS_TOKEN` control. Closed the generated-token dialog and verified it hidden. No token value was output or screenshotted.
- Japanese and Korean token secret storage are now complete. No new USER_ID variable was added, no publishing gate was changed, and no workflow dispatch or publication occurred in this step. User reiterated all twelve destinations as the ultimate automatic-publication goal; token storage is not a claim of complete twelve-account readiness.
- Next: switch Threads to seoul_jisoo1 using the actual foreground Chrome global menu (left rail expands on pointer entry; top-left two-line menu -> Logout), enter only that username, and let owner supply password/authentication. Generate and save `META_THREADS_SEOUL_JISOO1_ACCESS_TOKEN` only after the consent account matches, then audit remaining twelve-destination credentials and receipts before controlled publication.


## 2026-11-25 KST — Seoul Jisoo login prepared; owner requests card-based future social posts

- Owner clarified a durable publishing-format preference using the visible Hanoi Life / kies0503 example: future posts for the owner's accounts should use card-news/card-style media beneath the text. The example also includes video/carousel presentation. This records a requested design direction, not a claim that media generation or the twelve-destination publisher already implements it. Keep content specific to each destination's account/language and verify actual media support during implementation.
- After saving the Korean Threads secret, opened the actual foreground Chrome global menu and logged out as part of the authorized account switch. Verified Threads Login is visible. Filled only username `seoul_jisoo1`; owner must enter password and complete authentication. Retained the actual visible login tab for handoff. No new token was generated or stored in this switch step, no password was entered by the assistant, and no publication ran.
- Next: after Seoul Jisoo login, generate the matching Threads token and save `META_THREADS_SEOUL_JISOO1_ACCESS_TOKEN`; audit all twelve destination token identity/receipt readiness, then prepare the requested card-format publication implementation and verify test public URLs before claiming automatic publishing is complete.


## 2026-11-25 KST — Seoul Jisoo Threads secret saved; twelve-destination integration audit

- Verified authenticated Threads profile `@seoul_jisoo1`, generated that account token in SEOUL TOPIK, and verified consent explicitly names seoul_jisoo1 / existing app connection. Transferred token directly in memory into GitHub META-SOCIAL; recovered a Name-field focus mismatch after re-observation, submitted Add secret, and verified `Edit META_THREADS_SEOUL_JISOO1_ACCESS_TOKEN`. Cleared the transfer variable and verified the generated-token dialog hidden. No token values were logged or screenshotted.
- GitHub secret metadata now verifies the exact Japanese, Korean, and Seoul Jisoo Threads token secrets. Owner expressly requires the full six Instagram + six Threads credentials and real posts, and card/news-card presentation for future content, rather than stopping at the three newly issued tokens.
- Audit found a code/config integration defect: all-account preflight still maps Korean and Seoul Jisoo Threads to old legacy secrets rather than the newly saved exact keys; preflight, single-test and twelve-destination publisher still require USER_ID although Threads-only publisher correctly resolves /me. Single-test deduplication checks `test_attempted_at` but writes `test_attempted_at_kst`, leaving uncertain attempts insufficiently protected.
- Current readiness registry contains four verified Instagram public test URLs, no verified Threads test URLs, and no Chinese/Jisoo Instagram receipt. Exact Chinese Instagram/Threads and Seoul Journal Threads token names are absent; English/Jisoo legacy names may exist but require authenticated handle verification before reuse. Publishing switches remain unchanged; no new post or dispatch yet.
- Next: in isolated branch `codex/meta12-verified-tokens-20261125`, align exact and legacy token references consistently, resolve optional user IDs only through authenticated /me with mandatory handle match, fix test reservation checks, run identity preflight and controlled deduplicated test publications for available destinations, then continue account-specific missing authorizations and card-format implementation. Do not report twelve-account completion without receipts.


## 2026-11-25 KST — identity repair merged, live preflight 3/12, controlled Threads tests started

- Merged reviewed/tested PR #297 (`Meta twelve-account publishing: verify token identities without manual IDs`) with merge commit `931521012ff5bc7f018f66bf431d3f9d6ba59102`. Validation: 14 tests passed, scripts compiled, git diff --check passed. Changes prefer exact secrets with handle-verified legacy fallbacks, derive optional IDs only from authenticated /me, and block single-test retries for KST reservations and uncertain states. Live scheduling gates were not changed.
- Read-only preflight run `45539511496` completed; sanitized report `reports/live-preflight-45539511496/meta_12_preflight.json`: verified 3/12, no publication attempted. Threads Japanese ID `29215504688106894`, Korean ID `29799482952988243`, Seoul Jisoo ID `29598479706425784` all matched exact handles. Existing configured Instagram English/Japanese/Korean/Jisoo/Seoul Journal tokens and legacy Threads English token returned HTTP 401 (authentication failed; exact cause not determined). Chinese Instagram+Threads and Seoul Journal Threads credentials were missing. Historical Instagram public URLs do not prove the current tokens remain valid.
- Owner reiterated title/body relevance and interesting matching card-news/card-style media for real publications; do not substitute irrelevant images or treat a connection test as completed card-style content. Political narration heard in the voice transcript was not treated as an authenticated source-backed news queue item.
- Dispatched controlled single-destination Threads connection tests: Japanese `45539646874`, Korean `45539653405`, Seoul Jisoo `45539660634`. GitHub's shared concurrency group cancelled the Korean run while it was pending; Japanese is running and Jisoo pending. Do not claim publication from dispatch success. Verify receipts and public URLs, then re-dispatch only the cancelled, unattempted Korean target after existing tests finish. Avoid concurrent pending dispatches in this group.
- Next: finish those three verified-target tests, retain actual verified public receipts, regenerate/authorize remaining failed or missing credentials account-by-account, implement relevant card/carousel media, then enable full automatic publishing only once all twelve current identities/write access/public test receipts pass. Whole task remains incomplete.


## 2026-11-25 KST — three Threads publications verified; owner rejects public connection-test wording

- Verified actual test publication receipts: Japanese run `45539646874` -> `https://www.threads.com/@japanese_sos1/post/DgJjqGlmwz8`; Korean fresh sequential run `45539864143` -> `https://www.threads.com/@korean_sos1/post/DgJj2r9F_zl`; Seoul Jisoo fresh sequential run `45540033903` -> `https://www.threads.com/@seoul_jisoo1/post/DgJkBGeACE2`. Seoul Jisoo's earlier run `45539660634` failed while committing its reservation due to a readiness-file rebase conflict, before calling the publication endpoint; main showed no Jisoo attempt, so a new sequential run was eligible and succeeded. Korean's earlier pending run was cancelled by workflow concurrency.
- Owner explicitly instructed: finish remaining Threads English/Chinese/Seoul Journal registrations, then verify all six Instagram accounts, and publish useful title/body-relevant content with interesting matching card-news/card-style media. Owner then rejected the public connection-test wording and requested removing the three new test posts. Do not dispatch further connection-test captions. These successful test receipts are historical evidence, not completed card-format publications.
- Owner personally reported deleting the Seoul Jisoo test post. Record this as owner-reported deletion; independent URL-deletion verification was not completed. Japanese and Korean test cleanup remains unverified. The assistant opened the exact Jisoo post and reached its irreversible-delete confirmation but did not submit it before user input changed the page. Do not claim the assistant deleted any of the three.
- Chrome foreground control was unreliable. Windows Computer Use twice stopped because the current browser URL could not be confidently determined. No bypass was attempted. The owner then manually opened Threads and logged out to continue English registration.
- English login encountered reCAPTCHA, then returned to a login processing/reload loop after the owner reported completing the challenge. The supplied screenshot showed english_sos1 and a masked password, no useful error sentence. Do not repeatedly resubmit this flow or ask the owner to read an absent error message.
- Selected the visible official Instagram Continue login option once. The same tab now displays Instagram's official login page for the Threads SSO flow; filled only username english_sos1 and handed control to the owner for password/authentication. No password was read, copied, or entered by the assistant, and no English token was generated.
- Meta Roles currently confirms Threads English, Chinese and Seoul Journal invitations are pending; Chinese Instagram invitation is also pending. After English authentication, accept only its existing app invitation, generate/store its matching token without screenshots, then continue Chinese and Seoul Journal. All twelve accounts and requested card-media publishing remain incomplete; current global publishing gates were not enabled.


## 2026-11-25 KST — English registration blocked by forgotten password

- Owner reported that the English login credentials failed and that the password is not known. Stop repeated sign-in submissions; do not guess credentials, read saved passwords, or initiate a password change on the owner's behalf.
- Official Instagram sign-in for the Threads SSO flow remains at the owner's authentication handoff with username english_sos1. No English token was issued or saved. Owner-controlled password recovery is required before this account can be completed; other accounts can continue independently when their authenticated sessions are available.
- Remaining requested scope is unchanged: complete Threads English/Chinese/Seoul Journal registrations, then all six Instagram checks, relevant card-format real publications, and remaining Japanese/Korean test-post cleanup. Jisoo test deletion is owner-reported, not independently verified.

## 2026-12-01 KST — YouTube control workflow audit checkpoint

- task_id: youtube-control-private-workflow-20261201. See docs/YOUTUBE_CONTROL_WORKFLOW_AUDIT_2026-12-01.md for current evidence, repository mapping correction, authorized private-only test scope, defects and next actions. Existing user working-copy changes preserved; no upload, public release, secret or environment mutation occurred.


## 2026-12-01 KST — YouTube private workflow implementation checkpoint

- Read-only OAuth audit 46654482747: two passed, eight invalid_grant. Added explicit private diagnostic, durable upload isolation, post-upload verification, Pages status panel and pre-render identity gate; 40 focused local tests passed. See docs/YOUTUBE_CONTROL_WORKFLOW_AUDIT_2026-12-01.md. No test upload yet; public publishing, secrets and environment gates unchanged.

## 2026-12-01 KST — YouTube live status, pre-upload failure and OAuth handoff

- Runs 46655513025 (audit: 2 pass, 8 invalid_grant) and 46655689708 (Healing diagnostic: render failed before upload) recorded in the audit document and sanitized Pages status. Added missing diagnostic renderer installation, bounded History JSON validation and secure exact-channel OAuth repair; 49 focused tests pass. History authentication screen is open for owner login/consent. No video upload or public publication verified at this checkpoint.

## 2026-12-01 KST — Healing private diagnostic upload verified

- Run 46656443185 succeeded: mTre0-Twe38 belongs to UC7yEsLM-HoXudngrD-4FIqg, privacy private, processing succeeded; GitHub status fetched back. No public release. Diagnostic is four-second original color bars/silence, not a full editorial video. History OAuth consent returned the wrong channel and stored no secrets; exact-target reauthorization remains pending. Production unverified receipts and dashboard sync repairs are recorded in docs/YOUTUBE_CONTROL_WORKFLOW_AUDIT_2026-12-01.md.

## 2026-12-01 KST — YouTube verification and deployment readiness

- PR #312: 74 GitHub CI tests plus metadata, free-TTS and owner-music/thumbnail preflights pass. Duplicate canary 46658072966 correctly blocked without changing verified video mTre0-Twe38. Extra read-only checks: Health JP/USA pass; TOPIK/Japanese SOS/Seoul Jisoo auth failures. Overall 4/15 checked identities pass, 11 fail, 8 language destinations untested. Supplemental dashboard manifest IDs match locked registry. Desktop/mobile preview passed. Full longform production and exact History OAuth repair remain pending. See audit document for run IDs and next actions; no public release performed.

## 2026-12-01 KST — All 23 current credential paths audited

- PR #312 merged at c45e0567. Read-only language audit 46659140823 returned unauthorized_client for all eight remaining language channels; combined 23 locked destinations now have 4 passes/19 current-runtime credential failures. Existing unmerged PR #311 identifies alternative per-language triplets; run 46659361871 checks these alternatives before requiring reauthorization. Added separate language audit/status coverage and exact-set regression check; no upload or secret mutation. Live Pages verification and exact-channel owner authentication remain pending.

## 2026-12-01 KST — Stored alternative language credentials also rejected

- Read-only alternative-triplet preflight 46659361871 failed for all ten language channels: seven newer SOS/SEOUL_TOPIK triplets invalid_grant; English/Vietnamese legacy unauthorized_client, Japanese invalid_grant. Corrects the unverified readiness assumption in unmerged PR #311. Overall 4/23 pass, 19 blocked; no new authorization or secret change. PR #313 completes read-only coverage/status display; History browser consent remains pending.

## 2026-12-01 KST — Live YouTube dashboard verified; History permission decision required

- PRs #312/#313 deployed (latest c760bb47); Pages built, HTTP 200, 23 checked identities/one private diagnostic/24 rows and desktop-mobile layout verified. CI 46659544100: 76 passed. Overall 4/23 authenticated, 19 blocked.
- Owner saw Seoul Journal rather than History; API returned UChRUdHZlXSjftAqBtdDNEWA and no secret was saved. History brand exists (106734459301129845742); locked UC ID opens Studio with live display name HISTORY._TV2. Studio permission model has owner plus two managers. No permission change occurred. Owner approval requested for History-only opt-out to legacy Brand Account permissions due possible manager-access effects; exact screen retained. Callback URL now cleans one-time query after receipt. See audit for official sources and remaining steps.

## 2026-12-01 KST — Correction: preserve Studio permissions first

- Owner asked for a long-term comparison, not permission-change approval. Further Google guidance recommends Studio permissions; API delegation limitations alone do not establish that the actual primary owner needs an opt-out. Corrected earlier recommendation: preserve current roles and verify owner-account/channel-selection OAuth first. No opt-out, reinvite or role change authorized/performed. Added existing owner login hint without scope expansion; exact-channel verification remains required.

## 2026-12-01 KST — History chooser found; app name caused confusion

- Owner chose the recommendation to keep Studio permissions and requested the auth screen. Signed-in Chrome OAuth chooser contains HISTORY_TV_TODAY; SEOUL JOURNAL at the top is the application name. Selected the exact History brand 106734459301129845742; Google unverified-app warning is now displayed. No warning bypass, final consent, role change or secret write. This disproves the earlier missing-brand/permission-model inference for the observed flow. Preparing owner takeover; after consent verify exact UC ID before saving credentials and rerun audit.

## 2026-12-01 KST — History and Invention OAuth restored; remaining batch active

- Owner asked to authenticate every failed channel now, with exact handle-first guidance. History UCVBvZwodUF4s57KeNicxQ3w and Invention UCgNj-yS93A_fOHXXvG49fww verified/saved to existing environment; no roles changed. NASA consent hit an unresolved identity-query HttpError and saved nothing. Silent Era attempt selected Retro and was blocked without save. Retro @RETRO_USA1 / RETRO_REELS_TIMES is now selected at the Google warning; remaining core sequence Silent Era, Starbucks, Mozart, KPOP is active. Added all-language/shopping repair profiles, paired credential routing and safe API reason diagnostics; 37 relevant tests pass, one unrelated pre-existing voice-pool assertion excluded. See audit for exact processes, receipts and next actions.

## 2026-12-01 KST — Retro restored; sequential-screen mismatch isolated

- Retro @RETRO_USA1 / UCwh49EokdWFJqYFE_zA6XDQ verified and matching triplet saved at 2026-12-01T14:07:11Z. History and Invention were already restored; healthy connections remain intact.
- The automatic batch advanced after failures while chat guidance lagged: a Silent Era attempt again returned Retro, and a Starbucks attempt returned Silent Era (live title CINEMA_TV3). Exact-ID guards saved neither mismatched result. Corrected operator workflow: one clearly announced current handle per screen, no next-channel preview; use single-target steps after this running core batch.
- Current pending target is Mozart @cafe_mozart, Google chooser label Mozart-Bach-Beethoven; KPOP is the final target in the already-running core batch. Owner confirmation is required on Google app warnings; no automated bypass or public upload occurred. NASA still needs a retry with safe API-reason diagnostics, and Silent Era/Starbucks remain unresolved.
- PR #315 merged as 65c0df55 with per-language/shopping client-pair routing and all-target auth support; CI and free-TTS checks passed. Remaining ten language channels and shopping will be opened individually after core steps. Continue the original private production/verification task after credential recovery.

## 2026-12-01 KST — Mozart restored; KPOP owner consent displayed

- Mozart @cafe_mozart / UC7jOhyMa-FIrzZuea97z1Pw verified and matching triplet saved at 2026-12-01T14:11:08Z. Current target is KPOP @kpop_studio7 / UCKZsfAWyCmY0jckf4IWZrqw. Selected CAFE_KPOP in the live Google brand chooser; unverified-app warning is displayed and retained for owner review. No automated warning bypass or public upload. Remaining retry targets include NASA, Silent Era, Starbucks, then ten languages and shopping; proceed one target at a time to prevent screen/instruction misalignment.

## 2026-12-01 KST — Prior handles corrected and saved-token recheck started

- Owner requested all previous OAuth/token/incorrect mapping work be revalidated now. Exact public channel metadata verifies 22 IDs/current handles; NASA remains publicly unverified. Dated evidence and mapping live fields preserve locked UC IDs and supersede stale handles. Silent Era, Starbucks, TOPIK, English and KPOP were exact-ID verified and stored; current Japanese personal-account step is pending. Fresh stored-token audit 46665165790 and read-only calendar forensic check dispatched. Added supplementary identity checks and current-handle dashboard labels; 26 focused tests pass. Full editorial production remains unverified; no new/public upload. See audit document for timestamps and corrected handles.

## 2026-12-01 KST — Fresh token recheck confirms core 9/10; three more languages restored

- Core saved-token recheck 46666611745 passes nine destinations including Starbucks; NASA alone still invalid_grant. Japanese, Chinese and Vietnamese exact-ID authorizations saved; Spanish owner flow currently pending. Corrected stale forensic script (previous run only read historical row 2593) to inspect requested channel/KST date without mutation; three tests pass. Corrected forensic evidence is required before a full private editorial retry. OAuth app audience/publication status remains to be inspected for durable token lifetime; no status/role change performed.

## 2026-12-01 KST — Stored-token revalidation and Italian consent checkpoint

- Fresh core-token audit 46666611745 verifies 9/10 including Starbucks; NASA remains the only failed core identity. Supplementary audit 46667195447 verifies TOPIK and Japanese; shopping awaits owner reauthorization. Japanese personal Google-account selection returned the exact locked ID. French exact-ID credentials saved at 14:29:09Z; German at 14:31:13Z.
- Owner could not identify Italian in the chooser; their supplied list includes Italian Survival below Seoul_Jisoo1 and above Portuguese Survival. Selected Italian Survival for current @Italian_SOS flow; Google consent shows the Italian account with video-management and account-read scopes. No Italian save is claimed yet; prepare owner consent handoff.
- Corrected current-date forensic run 46667532590 proves one History row CAL-AUTO-HISTORY-2026-12-01 at row 2676, READY, no output/claim/upload marker, unique schedule ID. Three relevant worker workflows were idle; current public metrics show last History publication September 30. Dispatched a single explicitly PRIVATE full-editorial test 46668037408; it is still running and no editorial upload is yet verified. PR #317 merged the corrected read-only forensic. No public test dispatch or permission-model change.
- Additional active Seoul Journal credential path is being checked read-only (46668458948, 46668618147); disabled TOPIK_BROAD weekly executor remains locked and is not re-enabled or reauthorized merely because its old secret exists.

## 2026-12-02 KST — Owner authorizes starting real automatic SNS publication; 404 cause isolated

- Owner explicitly restated automatic publication as the objective and instructed starting immediately. YouTube remains assigned to Antigravity; Codex concentrates on SNS. Preserve owner rejection of public connection-test captions: use useful real content, not another generic test post.
- Verified active current Meta 12 publisher and META-SOCIAL environment variables: META_LIVE_PUBLISH=true, META_12_TARGETS_READY=false, META_GEMINI_FREE_MODEL=gemini-2.5-flash-lite. The older legacy Meta dispatcher is disabled_manually. Metricool has no pending posts for December 2–9 on connected TOPIK brand 7080348. Current Meta 12 receipts contain four actual Jisoo Threads posts November 25–27, no December 2 reservation/publication. No duplicate current-day post should be created.
- Live run 46581246420 proves a concrete non-auth failure: Jisoo Threads passes identity but content generation returns HTTP 404, and reserved=0/live_posts_attempted=0. Existing generate() ignores configured META_GEMINI_FREE_MODEL and hardcodes retired gemini-2.0/1.5 models. This explains the observed generation failure; it does not establish the cause of every token's HTTP 401 or owner-reported zero revenue.
- Isolated branch codex/meta-publish-recovery-20261202 now honors the configured free Gemini model, moves API key out of query URLs, carries caption content onto Korean/Japanese-capable cards, rejects exact previous-caption hashes and supplies prior captions to the generator. Added explicitly read-only preview mode and one-time bootstrap mode: first selected current-day slot only, no second-slot consumption or retries when any current-day state already exists. Normal schedule remains the original randomized windows; failed identities remain blocked independently.
- Tests: 23 focused tests pass, script compilation, workflow YAML choice parsing and diff check pass. Preview test proves no reservation commit or publication endpoint call; bootstrap tests prove protection for PUBLISHED, ATTEMPT_RESERVED and NEEDS_RECONCILIATION. No live post from this branch yet. Next: run branch preview with current credentials, inspect actual caption/card output, merge after required checks, start one authorized actual first slot per verified Threads destination, and verify stored public permalinks before reporting automatic publication success.
- Token longevity review also found no ig/th exchange or refresh maintenance code in current main. App credentials were not listed in META-SOCIAL or the legacy social-publish environment/local credential directory. Existing repo GH_PAT is present; no value was read. Official Meta documentation confirms long-lived tokens need renewal before expiry and cannot revive expired tokens. A durable renewal path remains outstanding; do not claim this generation fix alone solves every future authentication issue.
- Owner added a platform-specific editorial requirement before any new live post: Threads must be short Korean banmal, conversational and current in style. Added durable per-platform styles to config/meta_12_account_daily_policy.json: Threads caption at most 180 characters, 2–4 short lines with a light question; detailed lesson/checklist is separate card_text. Instagram remains visual-first, Facebook contextual, TikTok video-hook/pacing focused. Threads validation rejects formal narration, overlong captions and missing Korean narration while allowing quoted polite lesson examples. Cancelled obsolete preview 46697442293 before any live publication and prepared a fresh preview with these requirements. Twenty-eight focused tests pass; normalized policy line endings after diff check flagged CR-at-EOL on inserted lines, then rechecked.
- Owner now requires account names/handles/addresses to be fixed first. Added config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json with 41 known registered URLs: YouTube 24 (23 locked channels plus separately authenticated Journal), Instagram 6, Threads 6, Facebook 3 and TikTok 2. This is a registration/identity inventory, not 41 working publishers. Eight brand/platform slots have no verified dedicated address and remain unresolved, not counted as existing accounts. Uses the December 1 YouTube public metadata instead of stale handles (Classic, History, Invention, Cinema, shopping), and November 21 six-brand Instagram/Threads lock instead of older English Pick/Seoul Chris lists. NASA/Journal public handles remain explicitly unverified; fixed UC-ID URLs are retained. Three older Facebook/English-TikTok addresses require a current login/profile recheck. Public unauthenticated fetches were throttled; no live verification was invented. Publisher now checks its 12 handle destinations against the new master before execution.
- Preview 46698053597 finished with two prepared destinations and no publication. Korean destination was skipped; final error reported 429, but validation failures could overwrite diagnosis ambiguously. Japanese output exposed another style-validation defect: formal sentences followed by hashtags bypassed the line-ending check. Strengthened prose-wide banmal validation and added that exact observed caption as regression; quoted polite lesson examples remain allowed. Removed inline bold markers from cards, clarified no blanket refund/receipt claims and made validation errors distinct. Twenty-nine focused tests pass. Reduced font installation setup latency by using the runner package index directly. No live post yet; next preview must pass the current registry/style checks before bootstrap.

## 2026-12-02 KST — Account names and URLs consolidated before new publication

- Owner explicitly asked to fix names, handles and addresses first. config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json now records 41 known registered URLs: YouTube 24, Instagram 6, Threads 6, Facebook 3, TikTok 2. These are known registrations/identity records, not 41 currently working publishing credentials. Eight dedicated Facebook/TikTok destinations lack verified addresses and remain unresolved without fabricated URLs or new-account claims.
- Source order: exact YouTube UC IDs and December 1 verified public metadata; separately authenticated Journal UC ID; November 21 six-brand Instagram/Threads lock; December 2 Meta identity audit and Metricool connected TOPIK reads; older records only for registered additional Facebook/English TikTok addresses. NASA and Journal public handles remain explicitly unconfirmed; fixed channel URLs are used. Older @sis_topik TikTok record is not substituted for current connected @seoultopik. The Facebook Language Center is multilingual, not verified as Japanese-only.
- Actual dashboard still loaded old docs/social_inventory.json with English Pick/Seoul Chris/five-account names. Reconciled that consumed inventory to the same 41 registered addresses, moved unresolved slots out of existing-account rows, and retained authentication uncertainty rather than implying write access. Preserved dashboard's handle-without-@ format after checking its reader. No external account was renamed, created, deleted or reauthorized.
- Validation: 41 unique platform/URL pairs, 24 unique YouTube UC IDs, valid HTTPS URLs and dashboard handle schema. Public fetches of Facebook/Instagram were throttled; exact current public-display verification was not invented. Additional English/Facebook Language Center and English TikTok addresses remain labelled for recheck. No new public post from the pending publisher recovery has run. Code/content recovery remains separate PR #320; YouTube execution remains delegated to existing Antigravity Boss.
- Inventory PR #321 merged to main at 00cb5ef6b6b603ec7342391416e7cd8ae729fb47. Fetched GitHub state; main/branch master file blob IDs both 3b23edd9de65e64c39b4c8e220feb04fae3c7fe1. Publisher branch merged this registry change, preserving both ledger histories after resolving their append-only conflict.
- Latest strict-style preview 46699616646 produced Japanese Threads content, but Jisoo returned HTTP 429; workflow correctly failed as incomplete with publication_attempted=false. No new public publication or bootstrap has run. Owner requested the account/address list first; deliver that concrete inventory before further launch work. Remaining automation recovery includes the free-model quota/validation path and nine broken/missing direct Meta credentials, plus still-pending owner TikTok/Facebook authentication.
- Separate material observation for the delegated revenue audit: docs/index.html converts null estimated_revenue_usd with Number(null), allowing unavailable revenue to render as $0.00; similarly null watch metrics can become zero. This is a dashboard display defect, not proof that actual Studio earnings are zero. Record/notify the Antigravity YouTube team and require real dated earnings evidence. Fix remains outstanding; no actual revenue estimate is introduced into the account list.
- Final inventory read-back: https://control.korea365.org/social_inventory.json returned HTTP 200, generated_at=2026-12-02 and 41 rows, confirming the consumed live registry deployed. Sent the existing Antigravity Boss the separate null-revenue rendering defect and new canonical account registry reference through official agentapi; delivery acknowledged for coordinator 198801f0-c936-44f6-9f35-f43a57ff3911. This is not an agent-allocation acknowledgement or proof the financial display fix ran.


## 2026-12-02 KST — Antigravity monetization/marketing roles created and automatic app routing requested

- Owner explicitly directed reliable automatic publishing for all YouTube channels and deploying monetization and marketing experts in Antigravity. Created two specialist conversations through the installed official agentapi: monetization e2570e38-8a49-468a-a0bf-72e69df9774d and growth/marketing ed1619e3-552e-40a3-b1f0-2edc61d339f9. Metadata lookup confirms both actual conversation IDs. Sent their IDs and concrete allocations to existing Boss 198801f0-c936-44f6-9f35-f43a57ff3911, with existing video execution specialist 240baccc-8386-42db-b032-3460f92a1539 and exactly 24 canonical YouTube IDs. Task brief and deployment manifest added. No paid overage, new subscription, public upload or secret change was performed. Acceptance files/Boss allocation reply have not arrived; creation and message delivery must not be reported as active execution.
- Owner next asked to compare Aside, Antigravity and Orca and have AI choose automatically instead of asking each time. Read the installed Aside guide (CLI 1.26.1126.1735, skill 5) and Orca entrypoint instructions. Aside supports agent delegation, browser interaction and memory. Antigravity official agentapi create/metadata/send operations were exercised. Orca install resources exist, but command lookup and known main-executable check did not establish a usable CLI/runtime; no Orca worker was started.
- Added project routing policy and AGENTS.md entrypoint: supported connector/API when sufficient; Aside for browser work; existing Antigravity Boss for YouTube execution/monetization/marketing; Orca for substantial isolated/parallel code work when available, current Codex/GitHub fallback otherwise; actual recurring publication remains in approved GitHub Actions. Preserve explicit owner choices, one execution owner and distinct evidence for created/delivered/accepted/running/completed. No repeated tool-selection question to owner; required authentication and actual permissions remain enforced. Cross-app memory/notification registration is the next verification step.
- Cross-app routing registration result: Aside memory-only task guTC9HhnbuTIGlCt failed immediately with 402 Insufficient credits. No memory write was confirmed and no credit purchase/upgrade was attempted. Updated availability/fallback policy accordingly rather than pretending Aside memory was saved. Sent automatic-routing directive successfully to existing Antigravity Boss and both new specialist IDs through official agentapi. Current project rules remain authoritative; Orca runtime remains unverified, so current Codex/GitHub is the code fallback. Specialist acceptance remains unconfirmed unless a matching actual receipt appears.

- Routing validation and local entrypoint installation: verified exactly 24 unique canonical YouTube IDs and two distinct metadata-confirmed specialist IDs, with acceptance still unconfirmed. Installed only the new routing section and matching policy document into the original OneDrive WP workspace, preserving its existing continuity instructions and all unrelated dirty files. PR #322 records this docs/config change; no publication, credential mutation, paid purchase or Orca worker launch. Main merge/fetch-back verification is the remaining completion check.

## 2026-12-02 KST — Owner instructed automatic publishing start, then SNS

- Dispatched existing active YouTube scheduler run 46776139722 on main; youtube-channels already has YOUTUBE_AUTO_PUBLISH_ENABLED=true and YOUTUBE_COST_HOLD=false. Run is still installing its runner dependencies, so no publication is claimed. Existing calendar/identity/rights/duplicate gates remain; no force retry, public diagnostic upload, secret change or paid upgrade. Coordinated this bounded launch with Antigravity Boss to avoid duplicate dispatch; acceptance remains unconfirmed.
- Fresh read-only fleet audit 46775879727 completed: NASA still invalid_grant, shopping still invalid_client, Journal identity verified. Globalmusic had dashboard_write_failed during the audit; keep identity/service failures distinct from publication readiness. Journal credentials were preserved. Previous History failure artifact contains only bulk state, not underlying renderer logs, so the actual production failure cause remains unresolved. A branch switch encountered a locked status file in the previous checkout; preserved it and created an isolated worktree for continued execution.
- Owner explicitly ordered SNS next: TikTok, Facebook, Instagram, Threads. Current Metricool brand 7080348 maps to seoultopik, Facebook asset 1128119143729384 and korean_sos1; December 2–3 scheduled queue is empty. This connection read is not a publishing-permission check. vidIQ exposes TOPIK YouTube as publishable but only inactive Instagram englishsurvival1; did not substitute that handle for the canonical roster. Recovery PR #320 now conflicts with latest main and must be reconciled before preview/publication. Threads short casual banmal remains mandatory. See sanitized evidence JSON; exact remaining action is scheduler-result verification plus SNS recovery and publication receipts.

- December 2 morning continuation: merged current main into SNS recovery, preserving both independently appended ledger blocks. YouTube scheduler 46776139722 finished successfully but selected no due row and performed no upload; calendar seeding count was zero. Scheduler remains active with existing due times. Owner instructed to fix YouTube and SNS today and explicitly ordered TikTok, Facebook, Instagram, Threads next; existing automatic-publishing authorization is retained, with exact destination, content quality, rights and duplicate guards.

- SNS recovery continuation: 29 existing focused checks passed after preserving both ledger sides in the main merge; an initial test invocation used a nonexistent filename and ran no tests, then was corrected. Added six original, editorially checked December 2 Threads items for Korean/Japanese beginner phrases and shopping checklists, so the exact dated slots can publish useful content without a model quota dependency. No news/source-required fallback, other-day reuse, wrong-handle use or repeated captions permitted. Added date/identity/duplicate/model-isolation coverage; 32 focused checks and compilation pass. Local six-card visual inspection and a fresh live preview are required before release.

- Inspected all six rendered original cards. Text/identities are readable and content remains substantive; corrected character-by-character wrapping that split Latin romanization and short Korean words across lines. Prior model-only preview 46777096353 failed with no publication; the dated editorial path removes that runtime dependency for today only. Future dates still require the regular model or another separately checked queue.

## 2026-12-02 KST — Three actual Threads publications, twelve-target scope retained

- PR #320 merged as 6de9153f. Fresh preview 46777730449 returned three prepared destinations with publication_attempted=false. Authorized first-slot bootstrap 46778197114 then published and read back three exact account permalinks: japanese_sos1 DgbQbAnm4bg, korean_sos1 DgbQcWXG_E0, seoul_jisoo1 DgbQdrcm-vp. Receipts persisted on main. This is 3/6 Threads published, not a reduction of the six Threads + six Instagram scope; owner explicitly reiterated both counts. No duplicate first-slot attempt or second-slot bootstrap.
- Fresh read-only 12-target preflight 46778692990: the same three Threads identities verified; five Instagram plus English Threads return HTTP401, Chinese Instagram/Threads and Journal Threads lack credentials. The preflight workflow green result is not all-target readiness; all write scopes are NOT_CHECKED there. Three later real Threads publications establish write success for those three only. Metricool remains a separate candidate route for TOPIK TikTok/Facebook/Instagram; no other account is substituted.
- Prepared an original seven-scene TOPIK beginner lesson with free Edge narration, practice and a recall question. Final MP4: 73.736979 seconds, 720x1280 H264/AAC, 1,021,718 bytes; all seven scene cards inspected, each narration clip duration checked, no paid API call. Stored reproducible renderer, owned media and manifest. Not yet scheduled or published to TikTok/Facebook/Instagram; next step is connector scheduling with per-network text and actual delivery receipts. User authorization for automatic publication remains current.

## 2026-12-02 KST — TOPIK TikTok, Facebook and Instagram actually published

- Metricool brand 7080348 returned PUBLISHED with publicUrl for TikTok 7714498259363941653 (@seoultopik), Facebook Reel 2388436705248958 (connected page asset 1128119143729384), and Instagram Reel DgbR7ZJILm0 (@korean_sos1). They use the original 73-second lesson and distinct platform captions. All autoPublish flags read back true, Instagram AI-generated flag true and every caption identifies AI narration. Readback checked09:37:06KST; actual publication, not only scheduling.
- Initial URL in mediaFiles failed local file conversion; TikTok missing-title validation also failed before creation. Corrected info.media and tiktokData.title. Exactly one accepted post per network. Temporary web planner required login and was closed; connected tool supplied actual delivery results.
- Created/viewed ACTIVE app heartbeat sns-12 for daily08:05KST original per-account production/publication, existing GitHub cadence, free-only tools and durable receipts. Matching historical automations were PAUSED/unrelated; not resumed. Future daily execution has not occurred and depends on actual app/connector availability.
- Full scope remains six Threads plus six Instagram. Actual publication counts: Threads3/6, Instagram1/6, plus TOPIK TikTok1 and Facebook1. Remaining eight platform/account entries require credential recovery; no failures relabelled as success. All twelve stored in operating-state JSON. Known Meta app dashboard requires Facebook login; blank form is prepared, no credentials entered. Owner login is the next unavoidable step before authorization recovery. NASA/shopping YouTube and production errors remain unresolved; active scheduler alone is not a public YouTube upload.


## 2026-12-02 — Owner selected 3강/100강; flashcard redesign and Pinokio TTS preparation
- All four language starting offsets set to 2 by explicit owner instruction; next lesson is 3/100.
- Added reviewed self-introduction lesson 3 in Korean/English/Japanese/Chinese and an editorial card renderer with distinct brand colors, original-script hierarchy, romanization, Korean pronunciation/meaning and English meaning.
- Fixed legacy null counters and per-destination duplicate checks so both platforms can share the same lesson.
- Validation: 21 tests passed, including four-language rendering and progression/identity checks. Preview: demo_assets/meta_12/course-japanese-lesson-003-preview.png.
- User requested Pinokio TTS. Both PCs offline; installed engine/endpoint not yet verifiable. Prepared original-script TTS manifests and a real-WAV-to-video builder (three repetitions/phrase with pauses). No real Pinokio speech, audio publication or numbered live post is claimed.
- Remaining: verify scheduled/live numbered receipts; inspect installed Pinokio TTS once the owner reconnects Desktop Commander, test/listen and wire verified audio video publishing.

## 2026-12-03 KST — Daily SNS preparation follows the owner-selected 3/100 course

- Read latest main18ad36c5, policies, 41-address master and PR326 course continuity. Owner selected all four languages to start at3/100, one language lesson per platform/day; shopping and Journal retain two slots. Prepared today-only lesson cache, four inspected editorial cards and exact randomized plans. No numbered receipt existed before preparation; did not invent historical lesson2. Metricool brand7080348 still matches TOPIK TikTok/Facebook/Instagram; its Dec3 queue was empty at the first read.
- Fresh read-only preflight46991093096 is unchanged: three Threads identities verify, five Instagram plus English Threads HTTP401, Chinese Instagram/Threads and Journal Threads missing credentials. Existing manual Meta authentication takeover remains pending; no CUA call, secret access, permission change or repeated owner prompt during this heartbeat. YouTube remains with Antigravity; no duplicate YouTube job dispatched.
- Visual check exposed missing simplified-Chinese and Pinyin glyphs in the Windows Malgun fallback. Cached full Noto CJK fonts from official notofonts/noto-cjk source, selected those fonts ahead of Malgun, added fail-closed glyph validation and re-rendered/inspected all four language cards. Do not commit system font binaries. Corrected a pre-existing Windows test UTF8 read and an obsolete test expecting two language slots; 39 focused tests now pass.
- Removed the hardcoded Dec2 editorial filename/model label: only a validated YYYY-MM-DD slot can select its matching checked queue. Added four original Dec3 shopping posts for exact Jisoo Instagram/Threads slots; no current prices, legal rights, politics facts or previous-day post reuse. No news queue invented.
- Local filesystem now exposes installed Pinokio Qwen3-TTS at C:/pinokio/api/Qwen3-TTS-Pinokio/app and cached0.6B CustomVoice weights; local access is available even though the prior remote-device check was offline. The app venv uses CPU torch2.7.0; no running Gradio endpoint is claimed. Loaded existing cached model offline and produced a real Korean hello WAV with nonzero RMS. Initial greedy decoding failed waveform quality; normal sampled decoding succeeded. Optional SoX/flash-attn warnings did not prevent this successful generation; no package/model download or paid call. Added offline cached-model batch helper and Whisper-tiny transcription verification. Batch is running; finished English/Japanese phrases verify, remaining languages are not claimed complete yet. No unverified speech/video is published.

- Pinokio batch completion: all12 phrase WAVs across English/Japanese/Chinese/Korean generated from cached0.6B CustomVoice on CPU. All pass waveform checks and strict transcribed-word matching after explicit Japanese orthographic and Traditional/Simplified Chinese equivalence; a fuzzy-score gate was tightened so changed words/pronouns cannot pass. No human listening is claimed. Created four actual H264/AAC portrait1080x1920 course videos with each phrase repeated three times and1-second practice pauses, per owner request: EN30.29s, JA31.21s, ZH26.21s, KO37.875s. No padding to claim revenue eligibility, no paid provider or silent substitution. Korean encoded frame/stream verification is pending final inspection.
- Authentication diagnosis improvement: HTTP401 alone does not establish token expiry. Official Meta documentation distinguishes graph.instagram.com for Instagram Login and graph.facebook.com for Facebook Login. Added a read-only dual-route check with numeric error codes/subcodes only, no secret values or token URLs. Branch audit46994279121 is running; no identity restoration claimed yet. Existing manual login remains pending and no CUA is used.
- Prepared a durable ATTEMPT_RESERVED row for today's Korean Instagram lesson3 slot13:07KST before external scheduling, preventing a repaired direct Instagram path from publishing a duplicate. Other platforms retain their own existing per-day guards. No current-day native post has yet been sent. Full scope still six Instagram/six Threads, not only reachable accounts.

- Final audio gate: strict normalized transcript comparison verifies all12 phrases; Chinese Traditional/Simplified spelling and Japanese greeting kanji variants are explicitly equivalent, while changed words/pronouns fail (two focused tests added). Four videos have real AAC audio at1080x1920; inspected the encoded Korean frame with readable text/no clipped panels. Korean37.875s clip is an actual short lesson, not extended to claim any revenue eligibility.
- Dual-route audit46994279121 found five stored Instagram-style credentials rejected by both official Meta hosts, HTTP401/OAuth190; Chinese has no credential. The alternate host did not restore any identity, so no refresh/reconnection is claimed. Neither host result supplies a precise expiry reason; owner authentication remains necessary. Read-only numeric evidence saved, no token values/messages. Added identity/error-redaction tests.
- Persisted exact daily reservations and final platform-specific publication texts before any external scheduling: TOPIK TikTok09:33, Facebook Reel09:34, Korean Instagram Reel13:07KST. Shared Instagram row blocks GHA duplicates; native publication ledger blocks another heartbeat attempt. Scheduled acceptance/publication has not yet occurred. Sparse staging omitted rendered files in the first checkpoint; explicitly include them before main merge.

- PR328 merged as3998e63e, fetched back. Public Korean video bytes match the saved MP4 SHA256, and the shared Instagram reservation exists on main before native scheduling. Metricool accepted TikTok451782277 at09:33, Facebook Reel451782394 at09:34 and Instagram Reel451782466 at13:07KST, all PENDING/autoPublish=true with the same uploaded original Pinokio speech video. A fresh scheduled-list readback contains exactly these three posts. Source video imported once and reused. No public publication claimed before those future times; both native and shared Instagram ledger now say SCHEDULED, not PUBLISHED.
- Updated existing sns-12 automation prompt (same ACTIVE status, daily08:05KST timing, target thread and failed-runs-only notification setting) to latest one-lesson-per-day4-language course, prior pending-receipt reconciliation, exact per-day reservations and the verified installed Pinokio workflow. Did not create a duplicate automation. Shopping/Journal keep two slots; source-required politics remains blocked without verified facts. Remaining owner authentication is unchanged; no repeated prompt and no CUA while takeover waits.
- Source checks: Meta IG User reference distinguishes Instagram/Facebook Login hosts (https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/v21.0/). Official Qwen model card declares apache-2.0 and native-language builtin voices (https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice/raw/main/README.md); used Ryan/Ono_Anna/Vivian/Sohee, no voice cloning. All43 focused tests and compilation passed. Clarification: read-only auth actions use existing encrypted credentials internally; credential values were not exposed to the agent or GitHub records.


## 2026-12-03 KST - Owner requests immediate YouTube/SNS recovery

- Resumed latest GitHub main in a separate worktree; preserved unrelated local changes. Existing authorizations and policies read before mutations. DC + PowerShell used.
- Fresh exact-account Threads preview 46997440621 prepared three current-day items; inspected all three rendered cards. Bootstrap46997662469 published/read back Japanese DgdxM_alqUq, Korean DgdxOaDlkIr and Jisoo DgdxPqJlkxt. Main receipts fa48a20d6 fetched back. These are actual useful posts, no generic connection test.
- Metricool readback confirms three existing Dec3 scheduled/autoPublish items451782277 TikTok09:33,451782394 Facebook09:34,451782466 Instagram13:07KST. Still PENDING at08:44; future scheduled delivery is not publication. No duplicate created or schedule changed.
- Fresh supplemental audit46997449510 verifies exact Korean and Japanese YouTube channels; shopping fails invalid_client. Jisoo issue workflow separately fails incomplete shopping client pair; do not blindly mix clients or replace tokens. Meta direct routes still require owner authentication; no browser interaction while existing takeover is pending.
- YouTube History46977597248 fails in archival production before upload. Old artifacts omit child logs; root production error is not yet proven. Journal46973830193 blocks at reusable-photo quality gate0/5; do not bypass image rights/relevance checks.
- Prepared an explicitly dispatched, one-date TOPIK public release path for already reviewed Korean lesson3 video (SHA25672b09bebda2b7deeac2b503454b972878886089caa2a487b7eb8a426b2a86c4a). Reuses existing credential verification/upload/readback functions; exact channel, full upload-history duplicate search, durable attempt commit BEFORE upload, no blind retry, bounded processing check. No model/audio/image generation or paid provider. At this checkpoint no new YouTube upload is claimed.
- Four focused checks pass: correct asset/date, changed asset rejection, duplicate title rejection and durable attempt ordering. Initial Windows pipeline encoded Korean as question marks; corrected metadata to Unicode escapes before release and verified the asset hash. Next: merge/retrieve exact GitHub implementation, execute one TOPIK release, verify public processing/URL, and record remaining authentication/production blockers without claiming all-channel recovery.


- Recovery completion checkpoint: PR330 merged as3c4f0440d and fetched back before dispatch. Run46998206765 now SUCCESS: exact Korean TOPIK channel UCdA24IuR-JE7qButWv5jLqA, reviewed lesson3 video g4WWJoo1K20, public privacy and processing succeeded verified by authenticated videos.list. Durable attempt317bb0cf4 preceded upload; video ID16d7afbd1 persisted before final readback. Fresh public YouTube oEmbed returned HTTP200. This is one actual public YouTube upload, not a diagnostic or future reservation.
- Corrected broad outage assumption: prior nine-language workflow46848072342 succeeded with nine private/scheduled Dec3 releases at08:17KST. Fresh oEmbed checks return200 for all nine saved IDs; this establishes external access, not an independent public/unlisted distinction. Did not rerun those uploads. Evidence: docs/evidence/youtube-language-public-read-2026-12-03.json.
- Current-session actual outputs: one public TOPIK YouTube video and three verified Threads posts. Existing native TikTok/Facebook/Instagram remain scheduled09:33/09:34/13:07KST; no early delivery claim. Known blocked Meta identities, shopping invalid_client, NASA historical invalid_grant, History archival failure and Journal photo gate remain unresolved. Today's fixed-date TOPIK route does not claim universal recurring production recovery. Next actions: reconcile native scheduled delivery after each slot; complete owner Meta/affected Google authentication through pending consent; obtain relevant licensed political photos; surface/review archival child-stage evidence before changing History production. No quality gate, rights requirement, cost hold or identity protection was bypassed.

## 2026-12-03 KST — Instagram three-language daily publication repair

- task_id: instagram-three-daily-repair-20261203. Owner specifically prioritizes Instagram English SOS1, Japanese SOS1 and Chinese SOS1, one lesson per day. Exact canonical handles are english_sos1, japanese_sos1 and chinese.sos1; no legacy or Korean-account substitution.
- Current repository is huh0303-cmyk/-WP-QWEN-autobot. Requested London-Project is not found by authenticated GitHub lookup. Existing LondonProject working copy contains unrelated modifications and was preserved; work uses a separate clone from main cc351a49.
- Latest read-only Meta run46994279121 rejects English and Japanese stored credentials with HTTP401/OAuth190 on both official routes; Chinese credential is missing. HTTP401 alone does not prove precise expiry reason. Metricool has only Korean SOS brand7080348 and cannot publish these three destinations.
- Fresh selected Chrome profile reaches Meta Developers Facebook login with blank identifier/password fields; no token, password, consent or account settings changed. Owner login/reconnection remains required. No new Instagram publication is claimed.
- Fixed Instagram media generation to send actual RGB JPEG (Meta supports JPEG images), leaving Threads PNG unchanged. Fixed delayed-run catch-up to any later time on the same KST day while retaining receipt and uncertain-write duplicate guards. Missing credentials/preparation/write failures now produce per-account artifacts and a non-success workflow AFTER healthy accounts complete.
- Added daily06:23KST three-account identity/receipt status and bounded long-lived-token renewal path: only valid exact-account credentials, at most weekly after a successful refresh, returned token identity verified before encrypted GitHub Secret save via existing GH_PAT. Invalid/missing tokens are never manufactured, substituted or overwritten. Renewal is not proven until an eligible valid token and persistence permission succeed; expired/revoked tokens require owner reconnection.
- Added dated three-account control-room panel. A scheduled slot, old public test or authenticated identity never becomes a claim of today's publication. Status older than36hours is explicitly stale.
- Validation:50 focused tests pass; Python compile, JavaScript syntax, workflow YAML parsing and git diff check pass. Tests cover one-account failure isolation through a successful other publication, missing Chinese token, account mismatch, no secret in reports, same-account refresh/save, no repeat renewal, true JPEG bytes, delayed catch-up and uncertain-write duplicate prevention. One existing preview test needed receipt isolation because real Dec3 publication data otherwise made it depend on today's live state.
- New workflow cannot dispatch before it exists on default branch (initial GitHub404); merge and fresh main read-only execution are next. No public write or quality/rights bypass occurred. Latest owner request retains Pinokio Qwen3-TTS-only and image quality policies; this repair creates image lessons and does not generate or substitute audio.
- Broader investigation: recent GHA failures collected for WordPress/Blogger/Tistory/YouTube and model/image checks. Historical SSH target host-key mismatch was observed but not bypassed; current GitHub-only migration already retires VPS/SSH runtime. Existing TOPIK public upload and three Threads receipts are retained without repeat uploads. Detailed network inventory and unresolved production/authentication issues will be recorded separately.

## 2026-12-03 KST — Expanded Meta repair: Facebook3, Instagram6, Threads6

- Owner expanded the request to all Facebook/Instagram/Threads destinations and explicitly requires Threads casual Korean banmal. Existing Instagram3 fix PR332 merged as30909dd7 and fetched back. Fresh main health47000274596 correctly FAILS with exact English/Japanese HTTP401/OAuth190 and Chinese missing credential; no renewal or post attempted. Fresh12-target run47000281913 repeats three valid Threads identities and nine blocked direct routes; green read-only preflight was misleading and is changed to fail incomplete after checking all rows.
- Existing daily readiness still used the superseded five-account/old-handle registry; replaced its IG/Threads job with all12 current identities. Facebook job now checks all3 canonical Page IDs, refuses canonical mismatch, uses Authorization headers and omits raw provider error messages.
- Registered Facebook pages are TOPIK1128119143729384 (existing Metricool route), English1247951015067104 and multilingual1236641259534475. Latest direct Page preflight46974737506 verifies English/multilingual identities but does NOT establish write permission. Metricool brand7080348 only has Korean SOS/TOPIK; vidIQ has no Facebook/Threads connection and only inactive, noncanonical englishsurvival1 Instagram. No destination substitution.
- Added isolated daily English/Language Facebook lesson flow: exact Page identity, inspect latest public inventory BEFORE publication, one Page/day, random09:00–20:59KST slots and same-day catch-up, durable reservation before photos POST, returned post ID persisted before authenticated public-permalink readback, uncertain writes never repeated. TOPIK is never published by this new direct path, preserving its existing Metricool owner/reservation. Language Center remains multilingual with deterministic daily Japanese/Chinese educational lessons; not reassigned Japanese-only. Native platform captions remain explanatory; Threads alone requires short banmal.
- Two current3/100 Facebook lesson JPEGs rendered and visually inspected:1080x1350, readable English/Japanese original scripts, pronunciation and meanings, Page-name footer; no clipping. No audio generation or paid provider. Later lesson generation still requires existing quality-gated free model/cached reviewed lesson; unavailable generation fails per Page rather than making generic filler.
- Added final-caption gate immediately after generation and before any shared Meta reservation, including reviewed/cache paths; polite/long/non-Korean Threads narration is rejected. The alternate Threads workflow saves failure artifacts as well. Old already-published posts are not rewritten.
- Validation:61 focused tests passed, Python compilation, workflow YAML parsing and diff check passed. Includes real JPEG formats, same-day existing-publication guard, wrong-Page/foreign-URL rejection, ambiguous write suppression while another Page continues. Next: merge/fetch, run fresh15-account read-only audit and bounded Facebook current-day release, verify public URLs; remaining Meta owner reconnection stays blocked, not declared repaired.

## 2026-12-03 KST — Two real Facebook daily lessons recovered

- PR333 merged as80e07f12 and fetched back. Main release47001041888 SUCCESS: English Page1247951015067104 posted1247951015067104_122131407933415236 at09:11:10KST (https://www.facebook.com/122131407963415236/posts/122131407933415236); multilingual Page1236641259534475 posted1236641259534475_122131084905435236 at09:11:21KST (https://www.facebook.com/122131084941435236/posts/122131084905435236). Authenticated exact post ID/public permalink readback succeeded for both; main data/facebook_daily_receipts.json contains receipts. Reservation and returned-ID commits precede final verification. No duplicate TOPIK Page post.
- Current15-target audit47001035016 completed: direct English/Language Page identities verify; TOPIK token exists but legacy FB_PAGE_ID secret is absent. The canonical master already records1128119143729384, so read-only preflight now uses that verified ID when the legacy ID setting is empty, still rejecting a wrong authenticated Page. This is an identifier configuration repair, not a credential substitution.
- Remaining direct Meta results unchanged: Instagram5 rejected/Chinese missing; Threads Japanese/Korean/Jisoo valid, English rejected, Chinese/Journal missing. The latest main audit now correctly fails incomplete after checking all targets and saves artifacts. Current-day three saved Threads captions all pass banmal; a fresh authenticated public-text readback script is added to compare API text/id/permalink with the exact stored receipt, never rewriting or republishing those posts.
- Read-only existing-credential alias audit added before requiring owner reconnection. Old secret names are only candidates; current exact handle and configured numeric ID must match. No token value, secret mutation, ownership change or publication. Legacy credential names do not authorize sending to a legacy profile. This audit is not a claim of restored credentials.
- Validation remains61 focused passing tests plus compilation/YAML/diff checks. Fresh readback/alias audit is the next step. Metricool TOPIK TikTok09:33/FB09:34/IG13:07KST reservations remain pending at the last connector read; future delivery is not counted as publication.

## 2026-12-03 KST — Final live Meta checkpoint and network evidence

- PR334 merged asb63ad1fd and fetched back. Read-only15-account run47001654655 now verifies all3 canonical Facebook Page identities, including TOPIK after the missing-ID repair. Instagram/Threads authentication remains incomplete, so overall run correctly FAILS and all reports persist.
- Live Threads API readback47001649207:Japanese/Korean/Jisoo eachHTTP200, exact saved ID/permalink and text match, banmal_pass=true. Existing credential-name candidates recovered0 valid exact accounts; values not logged or modified. Remaining owner authentication is unavoidable from the available credentials.
- Facebook no-duplicate verification47001660516 SUCCESS:both09:11 posted lessons were re-read, no new publication. This verifies bounded retry behavior with actual live receipts. Current workflow supports daily continuation; tomorrow's run has not occurred.
- Wrote docs/META_AND_NETWORK_RECOVERY_2026-12-03.md and sanitized evidence for all15 Meta rows and all60 canonical blog registry rows. Blog inventory is current public-read evidence, not a claim of full authenticated publishing recovery; separate disabled rows, unavailable reads and quality/authentication blockers are explicit.
- Remaining owner step:Facebook/Meta Developers login and affected per-account reauthorization; Chinese Instagram/Threads and Journal Threads need their exact connection. Current logged-out Meta page has blank fields. Do not ask for credentials in chat, manufacture tokens, switch to different profiles, or count schedules as publication. Original broader WordPress/Blogger/Tistory/YouTube recovery remains partial and documented; prioritize owner's currentMeta request after authentication.

## 2026-12-03 KST — Control-room display corrected from observed live mismatch

- Actual browser QA at09:18KST confirms new Instagram3 panel but exposes legacy main rows:all3 Facebook and all6 Threads showed authentication-needed from old metrics even though current Page/auth/public receipt evidence differs; educational cadence still displayed2/day and Facebook3/day.
- Added a sanitized15-row control snapshot assembled from both current audit artifacts after BOTH jobs finish, even if authentication job fails. This scheduled daily export records exact current identities, actual PUBLISHED receipts and canonical cadence; missing reports never produce verified identity. It distinguishes authentication from analytics collection, leaves unknown follower/view metrics unknown, and excludes SCHEDULED/reserved rows from publication receipts.
- Control main rows now use exact profile-URL mapping to display current authentication and actual saved post links/dates. Four language accounts show1/day, Jisoo/Journal2/day, Facebook English/Language1/day, TOPIK1/day external reservation. Snapshots older than36hours cannot override current display. Existing Instagram3 panel retains exact schedule times and connection blockers.
- Validation:63 focused tests pass, including missing-audit and scheduled-is-not-published tests; all inline JavaScript syntax, YAML parsing and diff checks pass. Final main deployment/browser readback follows merge. No publication or credential mutation introduced by the display fix.

## 2026-12-03 KST — Final control-room live verification

- PR336 merged as2c1cb5c3 and fetched back. Run47002776510:Facebook preflight SUCCESS (3/3 exact Page identities), Instagram/Threads preflight FAILED for the already documented credential blockers, control-status aggregation SUCCESS despite that failure. The15-row sanitized snapshot is saved on main. All15 profile URLs map exactly to the current control roster.
- Actual Chrome refresh of https://control.korea365.org/ confirms Facebook3 authentication badges,1/day cadence and two09:11 public post links; Instagram four language rows1/day with explicit reconnection state; Threads Japanese/Korean/Jisoo show exact today08:47 public post links and authentication verified, the other3 remain reconnection-required. No fabricated analytics metrics; follower/view/content values remain unknown.
- Final focused suite63 passing tests, inline JavaScript syntax/YAML/diff checks pass. Owner Meta login remains the only available next step for the rejected/missing Instagram and remaining Threads credentials. Do not claim all15 publish successfully. All new Facebook public writes and no-duplicate readbacks were persisted before this checkpoint.

- Final Meta browser check:the previously blank-login tab now reaches Meta Developers /apps. A fresh tab to the existing app1383946033947009 redirects to /apps; the visible current session says "아직 앱 없음" (no apps), with no business portfolio selected. This is not verified access to the existing publishing app. Do not create a new app or replace ownership. Owner must switch/sign in to the Facebook/Meta account that already administers the publishing app; current login alone has not repaired IG/Threads credentials. Prepared the current page for owner takeover. This supersedes the earlier description of a blank login as the immediate UI state, while the token/API blockers remain unchanged.


## 2026-12-05 KST — SNS daily reconciliation and actual next lessons

- Resumed from main913eecf5, current policies/account master and both receipt ledgers. Metricool7080348 readback now confirms all three Dec3 reserved posts PUBLISHED: TikTok7714869340394376468, Facebook Reel1832300035569820 and InstagramDgeO9_KtVFJ. Exact prior reservation IDs/UUIDs match; native and shared Instagram receipts reconciled without republishing. Sanitized readback saved. Dec4 and Dec5 connector queues were empty at08:10KST; no Dec4 native daily delivery is evidenced and no backdated catch-up will be attempted.
- Main already contains Dec4 Japanese Threads lesson4 and two Jisoo Threads receipts. Verified course progression therefore prepares EN4 (prior verified Facebook3), JA5 (Threads4), KO4 (Threads/now reconciled IG3), ZH3 (no verified numbered publication). Generated/scheduled states never advance progress. Chinese3 remains unposted preparation, not a claim of a newly published lesson.
- Prepared today-only shared cache, reviewed EN/KO gratitude and JA apology lessons, four readable CJK cards and four new exact-slot shopping drafts (cable compatibility/length; laundry-bag size/care labels). No invented prices/health/return claims or politics source fallback. Four cards inspected: original/Latin/Korean/English text visible, no missing CJK/Pinyin glyphs or overlap. Ten focused course/schedule checks pass; four shopping captions pass platform style gates.
- Explicit saved task calls the existing Pinokio app venv/offline helper directly; retained that approved CLI execution, no launcher-selected app bypass, paid call or model download. Actual English3 WAVs verify by waveform and strict ASR; Japanese apology phrase1 failed strict ASR due extra syllables and is blocked from video use. Batch continues; added optional deterministic seed offset so only reviewed failed phrase files can be regenerated while retaining strict word matching. No human listening or complete audio readiness claimed.
- Fresh12-target read-only auth run47444762225 dispatched; result pending. Existing owner Meta administrator-login takeover is still pending; no CUA, token mutation, duplicate owner prompt or YouTube dispatch. Current main run47315453058 failure is being inspected separately from native missing-day delivery.

- Fresh auth47444762225 completed with3/12 exact identities, but the set changed: English Threads29109087228718891 is now VERIFIED, Japanese/Jisoo remain VERIFIED, Korean Threads nowHTTP401. Chinese Threads now has a stored candidate butHTTP401; Chinese Instagram and Journal Threads remain missing. All six direct Instagram routes are blocked. This is a material identity change, not full restoration or proof of new write scope. No secret was modified by this heartbeat.
- Yesterday failed due run47315453058 report confirms English Threads preparation failed because generated phrase blocks were not exactly three lines; today's reviewed EN4 has the required exact format and card render passes. Other failure rows are401/missing credentials. No uncertain publication row is automatically retried.
