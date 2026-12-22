# 런던프로젝트클로드 — 상태 원장 (State Ledger)

## 2026-12-22 — 애드센스 반려 사이트 글 틀 수정

- Owner 지시: 반려 사이트의 글 틀을 바꾸고 애드센스 승인에 맞는 형태로 발행.
- 신규 `automation_hub/adsense_quality.py` (`scripts/autopost_current.py`에서 연결): korea365.org, jobkoreaglobal, koreainsurance365, koreawedding365, oliveyoungkorea 5곳만 적용. 작성 지침 추가, cta-box·author-bio 제거, 한글 FAQ 제목 영어화, 글당 태그 5개.
- 검증: 단위 테스트 3건 통과. 실제 발행 결과는 미검증(다음 발행 글 확인 필요). 작성 지침이 본체 프롬프트에 반영되는지도 미확인.
- 남은 일: 5곳 발행 빈도 조정, koreanews365 요약 발행 중단·해설 전환, 기존 글 정리.

## 2026-11-06 — HISTORY_TV_TODAY 발행 중단 조사 및 일부 복구

- 대상: `HISTORY_TV_TODAY` / `@HISTORY_TV_TODAY` / `UCVBvZwodUF4s57KeNicxQ3w`, scheduler key `history`.
- 확인된 자동발행 차단: `.github/workflows/youtube-github-scheduler.yml`은 `YOUTUBE_AUTO_PUBLISH_ENABLED=true`와 `YOUTUBE_COST_HOLD=false`가 모두 아니면 checkout/worker 실행 전에 안전 종료한다. worker도 cost hold를 별도로 강제한다. 현재 GitHub Environment 변수의 실값은 이 조사에서 읽지 못했으므로 어느 변수가 실제로 활성화되어 있는지는 단정하지 않는다.
- 확인된 코드 결함 및 수정: 시간별 scheduler workflow에 `FISH_AUDIO_API_KEY` 환경변수 전달이 빠져 있었다. `scripts/youtube_github_worker.py::_knowledge`는 이 키가 비어 있으면 지식채널 작업을 명시적으로 중단한다. scheduler workflow에 `secrets.FISH_AUDIO_API_KEY` 매핑 추가, commit `71ddd8a85b8a9e1b20bd02c07471ab32c6204f97`.
- 잔여 핵심 차단: `docs/TODAY_IN_HISTORY_PIPELINE.md` 기준으로 History 전용 2개 사건/날짜 고정/장면 매칭/권리 검수 계약은 offline validator 수준이며 active worker의 legacy `archive_footage_longform.py` 경로에 완전 통합되지 않았다. 과거 기록의 OAuth HTTP 403도 있어 정확한 UC ID 쓰기 인증은 canary 전 재검증 필요.
- 별도 조사 보고서: `docs/HISTORY_TV_TODAY_OUTAGE_REPAIR_2026-11-06.md`.
- 안전 조치: 기존 cost hold/auto-publish gate 유지. 비밀값 변경, workflow dispatch, 영상 생성·업로드, 기존 영상 공개상태 변경은 하지 않았다. 따라서 **부분 수정 완료 / 실발행 복구 미검증(HOLD)** 이 정확한 상태다. 소유자 승인된 비용 검토 및 채널 인증 확인 뒤 History 단독 canary와 영수증 검증 필요.

## 2026-11-05 — Affiliate Standard v6.0 LOCKED

- Owner-approved fixed rule: exactly 10 Coupang Partners product cards per eligible content item: 5 health functional food / wellness products + 5 K-Beauty skincare products.
- Product cards are Coupang-only. OLIVE YOUNG and Trip.com are never product-card providers.
- Header banners are separate and ordered: Coupang Partners → Trip.com → OLIVE YOUNG.
- Product-card disclosure states the 24-hour eligible-purchase attribution window, including another eligible item, with attribution/cancellation/return caveats.
- Weekly review keeps proven performers and replaces only selected unavailable, broken, or underperforming items.
- K-Health365 is the only pilot. No fleet-wide change to WordPress, Blogspot, YouTube, TikTok, Instagram, Facebook, Threads, or other registered destinations until the owner explicitly approves after public pilot review.
- Canonical authority: `docs/AFFILIATE_STANDARD_LOCK_V6_2026-11-05.md`, `config/affiliate_distribution_policy.json`, `affiliate-engine/config/affiliate-routing.json`, `config/affiliate/london-shared-policy.json`.
- Former v4/v5 mixed category, randomized allocation, and old header-order instructions are superseded. Historical notes below remain for audit only and must not be used as current instructions.
- GitHub code/config updated; no new live article or channel placement is claimed as completed by this policy change.

## 2026-11-03 ? Affiliate standard v4.0

- Current article layout: three header buttons only ? Coupang Partners, Olive Young Global, Trip.com.
- Bottom product cards: exactly 10, all Coupang Partners. No mixed-provider card allocation and no fixed category quotas.
- Trip.com categories: Hotels, Flights, Tours/Packages. K-Trip365 tracking links are recorded in config/affiliate/trip-com-k-trip365.json.
- Agoda is disabled and excluded. Olive Young is a header button only; its reward URL still requires a successful redirect/attribution check.
- K-Trip365 existing-post pilot completed: 71 posts checked, 70 updated, 1 already compliant, 0 failures. GitHub Actions run 41643104260; public read-back verified.
- Canonical policy: config/affiliate_distribution_policy.json, affiliate-engine/config/affiliate-routing.json, config/affiliate/london-shared-policy.json, and docs/LONDON_AFFILIATE_OMNICHANNEL_STANDARD_2026-11-03.md.


**이 파일을 먼저 읽어라.** 어떤 세션이든(토큰 소진으로 끊긴 뒤 새 세션이든) 이
문서 하나만 읽으면 지금까지 뭐가 됐고 다음에 뭘 해야 하는지 알 수 있어야 한다.
매 세션 끝에 이 파일 맨 위에 새 항목을 추가한다 (최신이 위로).

관련 문서: `docs/LONDON_PROJECT_CLAUDE_CHARTER.md` (목표/원칙, 거의 안 바뀜)
평가용 최종 문서: `docs/LONDON_PROJECT_CLAUDE_FINAL_ARCHITECTURE.md` (Chairman 요청,
최종 아키텍처/워크플로우/백업플랜/운영설명서/평가기준 통합본)
**채널 신원 유일 기준**: `docs/ARCHIVE_CHANNEL_IDENTITY_VERIFIED_2026-09-27.md` —
archive 10개 + core 5개 + 언어 Survival 10개 채널의 검증된 매핑. 다른 트랙(Gemini
등)이 주장하는 매핑은 이 파일과 대조 없이 믿지 말 것.

## 2026-10-26 — VPS retired; GitHub-only migration in progress

- Owner directive: no VPS dependency anywhere in London Project. GitHub Actions is the only approved hosted execution plane.
- Migration branch removes the 21 SSH workflows, VPS systemd/deploy assets, n8n container/gateway assets, and server-only worker entry points.
- New path: youtube-github-worker.yml + scripts/youtube_github_worker.py + automation_hub/youtube_github_runtime.py. Cost hold fails closed by default; no upload was triggered by this migration.
- Control-center YouTube buttons now dispatch GitHub Actions rather than writing a server-local queue.
- Do not treat the migration as complete: some historical scripts/docs still need classification, the 10-channel schedule is not restored, and no authorized end-to-end canary has passed.
- Preserve all existing videos/posts and privacy states. Before enabling any publication, verify GitHub environment secrets, read-only OAuth channel IDs, cost hold, deduplication, and durable publication receipts.
- Current source of truth for migration status: docs/VPS_CANCELLATION_AND_GITHUB_ONLY_2026-10-09.md and docs/GITHUB_ONLY_NO_VPS_MIGRATION_INVENTORY_2026-10-26.md.

## 2026-10-04 (8차) — 2027 포트폴리오 계획 초안

- 분야별 1사이트 12개 유지, 나머지 통합/만료. 상세: docs/PORTFOLIO_2027_PLAN_2026-10-04.md. **확정(10/4 18:20 KST)**. 통합 작업 미착수. 1일 1포스팅 유지(WP 25 + Blogger 33), 만료 7일 전 재확인 예약 2건(11/11, 2027-02-12).
- 도메인 연장 판단(임박분): oliveyoungkorea·sis-korea 연장, ki-korea·ksa-korea 버림(Chairman 의사), kstudy365·jobkorea365는 이전 완료까지 1회 연장.

## 2026-10-04 (7차) — 인터넷신문 등록 준비 + 사단법인(KIECA-Korea) 준비 방향

- 발행인·편집인 = Chairman 본인. 주소지는 공유사무실 희망(서울/지방 선택은 추천 요청).
- 인터넷신문 등록(신문법 제12조·시행령 제4조): 관할 시·도 방문/우편 접수, 수수료 무료, 처리 약 20일. 서류: 신청서(별지1호), 발행인·편집인 기본증명서, 법인 정관 또는 단체 규약·설립증명서, 사무소 임대차계약서 사본. (출처: gov.kr 안내 — 시·도 담당부서 확인 필요)
- 공유사무실: "전용 호실/고정 좌석 + 임대차계약서 + 사업자등록 가능" 유형만 후보. 비상주(우편 대행)는 시·도 현장확인에서 반려 위험 → 접수 전 해당 시·도에 전화 확인 필수. (미검증)
- 사단법인: 주무관청 소관 목적사업별(교육→교육청/교육부, 문화→문체부 등). 서울시교육청 안내 기준 사단법인 요건: 회원 50명 이상, 최근 1년 이상 사업실적, 회비·목적사업비 1천만원 이상(기관별 상이, 확인 필요). 검토 14일 + 실태조사(사무실·회원), 허가 후 3주 내 등기.
- 미착수: 사이트 컴플라이언스 페이지(발행인·편집인·청소년보호책임자·정정보도·고충처리), 자체생산 기사 ≥30% 태깅.

## 2026-10-04 (6차) — koreanews365.com 방향 확정(Chairman 지시)
- Chairman 결정: koreanews365.com은 정리 대상에서 제외하고 **향후 한국어 인터넷신문으로 시·도 등록**을 목표로 유지. (5차 문서의 "정리 검토" 목록에서 koreanews365는 이 결정으로 제외.)
- 등록 요건 메모(2차 자료, 최신 시행령은 법제처/시·도 확인 필요): 취재·편집 5명 상시고용 요건은 2016-10-27 헌재 위헌 결정으로 폐지. 현재 핵심은 사무소 소재지 시·도 등록, 발행인·편집인 지정, 자체 생산 기사 비율 30% 이상 + 주간 단위 게재, 청소년보호책임자 지정.
- 시사점: 현재 koreanews365는 RSS 기반 AI 요약 속보가 중심 → '자체 생산' 비중으로 인정받기 어려울 수 있음. 등록 준비 시 자체 취재/분석 기사 비중 지표와 출처·AI 활용 표기 정책 필요(미착수).
- 12개월 GSC: koreanews365.com 클릭 0, 노출 21(데이터 시작 2026-06-28).

## 2026-10-04 (5차) — theseouljournal.com 갱신 판단 자료
- 사용자 질문: 갱신비 24,000원, 25개 사이트 중 선택·집중. 근거 자료 `docs/GSC_12M_SITE_PERFORMANCE_2026-10-04.md`(GSC 12개월, 실측). 결론(Claude 권고): theseouljournal.com 갱신 안 함. 네트워크 전체가 12개월 약 1,235클릭이고 k-trip365.com이 70%.
- 도메인: 2025-09-29 등록, Gabia client hold(미납 추정). 결정은 Chairman. 미정 상태.
- 미검증: 사이트별 AdSense 승인 가능성, 신규 사이트(2026-06~07 시작)의 장기 추세.

## 2026-10-04 (4차) — 무료 키 검증 · 신문사 도메인 이상 · blogger-rewrite 재활성화 · 박제
- 박제: 글쓰기 목적=애드센스 승인, 발행=전부 무료 — `CLAUDE.md` 및 `docs/LONDON_PROJECT_CLAUDE_CHARTER.md` §0에 명문화.
- 키 검증(`Free LLM key check` 워크플로우, run 결과): Gemini 무료 5개 모델 전부 VALID / **Groq VALID**(모델을 `openai/gpt-oss-120b`로 교체, 기존 llama-3.3-70b-versatile는 접근 불가였음) / **OpenRouter 키 VALID**, 모델을 `google/gemma-4-31b-it:free`로 교체(기존 `llama-3.3-70b-instruct:free`는 무료 종료) — 검증 시점엔 업스트림 429(일시 한도)였음 / **Cerebras 키 401 "Wrong API Key"** — 키 재발급·재등록 필요(사용자 조치).
- **theseouljournal.com 발행 불가(실측)**: Google DNS NXDOMAIN, RDAP 상태 `client hold`(등록기관 Gabia), 네임서버 DNS-PARKING.COM, 만료 2027-09-29. run 37187830815 = skip_unreachable. 사용자가 Gabia에서 hold 해제(이메일 인증/결제 확인) + 네임서버를 호스팅으로 복구해야 함. 코드 문제 아님.
- blogger-rewrite.yml: disabled_manually → 사용자 지시로 enable(dispatch 전용, 크론 없음).
- 아직 미검증: blogger-rewrite 실제 실행, OpenRouter/Cerebras를 통한 실발행.

## 2026-10-04 (3차) — 무료 폴백 키 3종 연결(워크플로우 env)
- 사용자 조치 완료(확인: Secrets 목록, 16:44 KST): GROQ_API_KEY / OPENROUTER_API_KEY / CEREBRAS_API_KEY 등록. 레포 시크릿 100개 한도 때문에 미사용 시크릿 일부 정리 필요했음(워크플로우·코드 참조 0건 확인 후 사용자가 삭제).
- 변경: 아래 4개 워크플로우 env에 3개 키 추가(daily-network-publish.yml / publish-blogger-33-now.yml과 동일 방식): newsrooms-daily-publisher.yml, publication-health.yml, blogger-rewrite.yml, tistory-daily-plan.yml. 이전엔 신문사 2곳 등이 Gemini 503 때 이어받을 엔진이 없었음.
- 미검증: 변경 후 실제 발행 run 결과(신문사 워크플로우 1회 실행 필요). 시크릿 값 유효성(키 자체)도 미확인.
- 신문사 발행 막힘 원인(증거: run 36547079856, 9/29~): Gemini 503 + 편집 게이트 `CONSENSUS_FAILED: GPT checker unavailable`. 워크플로우가 OPENAI_ENABLED=false(유료 중단)인데 `three_model_consensus.py`가 GPT 리뷰어만 허용해서 모든 신문사 초안이 차단됨. 9/29 이후 신문사 실행 기록 없음(전부 failure).
- 변경: `scripts/three_model_consensus.py` — OpenAI 불가 시 무료 엔진 체인(economy_text: Gemini 무료→Groq→OpenRouter→Cerebras)으로 동일한 2회 독립 검토 수행. 로컬 소형모델은 리뷰어로 안 씀. fail-closed 유지(엔진 없음/JSON 오류/issue 1개라도 있으면 차단). 끄는 스위치: FREE_REVIEWER_ENABLED=false. 테스트 tests/test_free_reviewer.py 4개 통과.
- 조치/검증(10/4 16:58 KST): `Two Newsrooms — New RSS Story` 워크플로우가 9/29 18:07 KST부터 disabled_manually 상태여서 재활성화(enable). koreanews365 수동 1회 실행 run 37187429377 = success, 공개 글 1건 발행, URL HTTP 200 확인. 리뷰어는 Gemini 무료(재시도 후 성공)가 사용됨 — Groq/OpenRouter/Cerebras 폴백은 이번 실행에서 호출 안 됨(=키 유효성은 아직 미확인). theseouljournal은 미실행.
- 참고: blogger-rewrite.yml도 9/29부터 disabled_manually — 의도적 비활성으로 보고 손대지 않음(키 env만 추가).
- 기존 실패 테스트 5개(워크플로우 문자열 단언·economy_text 2건)는 이번 변경 전부터 실패 — 미수정.
- 미검증: 신문사 실제 발행 run. 무료 소형 모델의 사실검증 정확도(오승인/오거부 가능성) 운영 관찰 필요.
- 참고: 시크릿 한도 근본 해결 후보 — 사이트별 WP 시크릿 27개를 JSON 1개로 통합(미착수).

## 2026-10-04 (2차) — 카나리 발행 실패 원인: 글쓰기 AI
- 증거: oliveyoung run 37174748454 — Gemini 3.5-flash/3.1-flash-lite HTTP 503 및 ValueError(응답 불완전), Groq/OpenRouter/Cerebras 키 없음, 로컬 Qwen 3b 폴백 결과는 품질점수 미달 → skip_low_seo ×3. 키워드 선정도 fallback(빈 키워드).
- 변경: economy_text.py — 엔진당 재시도 2→4회, 지수 백오프(5/10/20초), Gemini maxOutputTokens 8192→16384(MAX_TOKENS 절단 방지), 불완전 응답에 finishReason 기록.
- 사용자 조치 필요: Groq/OpenRouter/Cerebras 무료 API 키를 GitHub Secrets(GROQ_API_KEY 등)에 추가 — 독립 무료 폴백.
- 미해결: 키워드 선정 빈값(fallback:true), 단일주제 게이트 20개 사이트 미적용.

## 2026-10-04 — WP25 일일 1포스팅 자동 발행 복구 (스케줄 부재 원인 확정)

**Chairman 요청**: WP 25개 1일 1포가 안정적으로 되게 확인·수정. 주제는 사이트당 한 가지에 집중.

**확인된 사실(실측)**: WP 사이트 약 20개가 9/29~9/30 이후 새 글 없음(공개 REST 실측, 10/4 12:30 KST). Blogger 33개는 10/2~10/4 정상(VPS 타이머 `korea365-blogger33-daily`).
**원인(증거)**: 커밋 `0201910`(09-29 03:15 "remove noisy GitHub schedules")이 `daily-publication-floor.yml`의 `13 * * * *` 크론을 삭제. 이후 WP는 수동 dispatch 외 자동 경로 없음. n8n `wp25_master.json`은 `active:false`이고 게이트웨이 `wp25_tick`은 `korea365-wp-publisher.service` 재시작만 수행(일일 발행 스케줄러 아님).
**변경**: `daily-publication-floor.yml` 스케줄 복구(`11,29,47 * * * *`, WP 전용, scheduled 실행은 Blogger job 제외 — Blogger는 VPS 타이머 소유라 이중 발행 방지), WP `--max-dispatch 2`. `scripts/daily_publication_floor.py`에 사이트별 랜덤 발행 슬롯(05:30–23:00 KST, 날짜별 상이, 정시·5분배수 회피, 사이트 간 약 30분 간격, 23:00 이후 누락분 보충) 추가. 테스트 2건 추가.
**미검증/주의**: 기존 테스트 `test_unknown_dispatch_is_never_replayed`는 변경 전부터 실패(전일 claim 리셋 로직과 테스트 불일치) — 이번 변경과 무관. n8n의 VPS 실제 가동 상태는 미확인. 주제 한 가지 강제(`editorial_topic_scope.topic_fits`)는 현재 구직/비자/여행 5개 사이트에만 적용 — 나머지 20개는 후속 작업 필요.

## 2026-09-27 (18차) — 범위 확장 요청 대응: 통합 사이트 레지스트리(대시보드+트리거만)

**Chairman 요청(원문)**: "이건 내가 보여준것과 그대로 똑같잖아... 런던프로젝트는 내 wp25개..뉴스2개,
블팟33개, 네이버3개, 티스토리5개가 들어가야지.. 미리..톤앤매너, 페르소나 이미지수, 글자수
등등을 넣어줘야지." → 후속 확인 질문에 "n8n 이 당연히 들어가야지. 그리고 모든 글쓰기가 다
들어가게."라고 답변.

**충돌 확인**: 이 요청은 GPT/PM 트랙이 OWNER LOCKED로 걸어둔
`docs/LONDON_PROJECT_GPT_BLOG_CONSOLE_LOCKED_SCOPE_2026-09-27.md`(WP+블로그스팟+네이버+티스토리
통합을 "런던프로젝트클로드" 이름으로 하지 말라고 명시)와 정면 충돌. 코드를 쓰기 전에
AskUserQuestion으로 Chairman에게 재확인함.

**Chairman 결정**: "네이버+티스토리만 우선 마무리" / "완전 통합, GPT 락 무시" / **"대시보드+트리거만
(권장)"** 중 **"대시보드+트리거만"** 선택 — WP25(실제 27도메인/33 컨텐츠 프로필)+뉴스2+블로그스팟33은
계속 GPT 트랙의 n8n/GitHub Actions가 발행을 소유하고, 이 콘솔은 조회+트리거만 제공. 발행 로직
재구현 없음 → 중복 발행/스케줄 충돌 위험 없음.

**구현 완료** (커밋 `2e5112e`, main에 rebase 없이 fast-forward push — GPT 트랙과 충돌 없었음):
- `london_project_claude_console/lib/siteRegistry.js`: `config/automation_hub_sites.json`,
  `config/content_engine_profiles.json`(min/target/max_chars의 실제 소스),
  `config/tistory_portfolio.json`, `config/newsrooms.json`을 읽기 전용 병합. 총 76개 사이트
  행(wordpress 33 프로필/27 실제 도메인 — 일부 도메인이 여러 컨텐츠 버티컬 공유, blogspot 33,
  news 2, tistory 5, naver 3). 이미지 수 필드가 원본에 없어 `target_chars/700`(1~6 clamp) 기본값
  산정. persona/tone/image_count/word_count 편집값은 원본 config를 건드리지 않고
  `runtime/registry_overrides.json` 오버레이로만 저장 — 다른 AI 트랙 파일과 충돌 방지.
- `london_project_claude_console/lib/n8nGateway.js`: `scripts/n8n_gateway.py`(로컬
  127.0.0.1:8766, Bearer 인증)를 그대로 호출하는 프록시. `N8N_GATEWAY_TOKEN` 미설정 시 조용히
  무시하지 않고 501 에러로 명확히 실패.
- `server.js` 라우트 추가: `GET /api/registry/sites`, `GET /api/registry/summary`,
  `POST /api/registry/sites/:siteId`, `GET /api/n8n/health`, `POST /api/n8n/run/:action`,
  `POST /api/n8n/pipeline/:stage`.
- 네이버 3계정 등록(Blog ID만, 비밀번호 절대 미저장 — 아래 보안 항목 참고):
  - `huh0303` = 생활의정석 (Chairman이 직접 제공, 확인됨)
  - `k-insight-vietnam` = 부의정석 (Chairman이 보낸 스크린샷으로 확인됨 — 카테고리
    "국가 정책-돈의 흐름/글로벌 기업 분석/국제경제 금융" 일치)
  - `k-healthcare` = 헬스의정석 (**미확인 추정치** — 티스토리 미러링 슬러그 패턴 기반. 티스토리
    스크린샷에서 5개 계정 확인: 한국보험정보(k-insight-vietnam)=부의정석, 한국생활정보(huh0303)=
    생활의정석, 한국건강정보(k-healthcare 추정)=헬스의정석, 한국부동산금융정보(k-vietnam),
    한국여행정보(k-trip365). `needs_confirmation: true`로 레지스트리에 플래그됨.)

**아직 안 된 것 / 다음 세션**:
- **VPS에 아직 배포 안 함** — 이번 커밋은 로컬 `node --check` + `node -e` 로드 테스트만 통과.
  기존 `deploy-london-project-claude-console.yml`을 재실행해 반영 필요.
- **UI(웹 화면)에 레지스트리 탭 없음** — 지금은 API만 존재(`/api/registry/sites` 등). 브라우저에서
  Persona/Tone/이미지수/글자수를 직접 편집하는 화면은 다음 세션에서 `public/index.html`+`app.js`에
  추가 필요.
- **`N8N_GATEWAY_TOKEN` 값 모름** — 이 세션은 그 토큰을 알지 못함(GPT 트랙/Chairman이 VPS
  `/etc/london-project-claude-console/env`에 직접 넣어야 함). 넣기 전까지 `/api/n8n/run/*`,
  `/api/n8n/pipeline/*` 호출은 501로 실패함 — 이는 설계상 의도된 동작(조용한 실패 방지).
- **`k-healthcare` 네이버 Blog ID 확인 필요** — Chairman에게 직접 확인 요청 대기 중.
- **외부 접속 재확인 미완료** — 17차에서 발견한 ufw 방화벽 수정(8787/6077 포트 개방)이 실제로
  해결됐는지 Chairman 확인 대기 중 (범위 확장 대화가 끼어들어 확인 전에 넘어감).

## 2026-09-27 (17차) — 런던프로젝트클로드 콘솔 VPS 실배포 완료·검증

16차에서 로컬까지 완성한 웹 콘솔을 실제 VPS(srv1959434.hstgr.cloud /
187.127.121.57, 기존 `-WP-QWEN-autobot` 저장소 Secrets가 가리키는 바로 그
서버, Chairman이 hPanel 스크린샷으로 확인해줌)에 배포 완료.

**방법**: SSH 키를 채팅으로 받지 않고, 기존 `deploy-to-vps.yml`이 쓰는
`VPS_HOST`/`VPS_USER`/`VPS_SSH_PRIVATE_KEY` GitHub Secrets를 재사용하는
새 워크플로우 `.github/workflows/deploy-london-project-claude-console.yml`
(workflow_dispatch 전용, `managed_roots`/korea365-* 서비스와 완전 분리)을
만들어 실행. `london_project_claude_console/deploy/install.sh`가 idempotent
설치를 담당: apt 패키지(Xvfb/x11vnc/novnc/websockify/Chrome/Node20/한글폰트),
npm ci, `/etc/london-project-claude-console/env`(0600 root 전용, 자격증명
git/로그 미노출), systemd 유닛 4개(lpc-xvfb/lpc-x11vnc/lpc-novnc/lpc-console).

**시행착오 3건 (모두 해결)**:
1. 최초 dispatch에서 `install.sh: No such file`— `deploy-to-vps.yml`이
   "success"를 보고했어도 그 시점에 `/opt/korea365`가 실제로 새 커밋을 반영
   했다고 보장할 수 없었음(원인 미상, 통제 밖). 해결: 내 워크플로우가 자체적
   으로 `git fetch && git checkout origin/main -- london_project_claude_console`
   을 먼저 실행해 자기 완결적으로 만듦.
2. `sudo: npm: command not found` — VPS에 node는 이미 있었지만 npm은 없어서
   `command -v node` 체크만으로는 nodesource 설치가 스킵됨. node/npm 둘 다
   체크하도록 수정.
3. `npm ci` EACCES(node_modules mkdir 권한 거부) — `sudo -u lpcconsole npm ci`
   를 앱 디렉토리(root 소유 git checkout) 안에서 실행해서 발생. root로
   `npm ci` 실행 후 `runtime/`만 lpcconsole 소유로, 나머지는 world-readable로
   변경하는 방식으로 수정.

**검증 완료** (같은 워크플로우에 verify 단계 추가해 확인):
- `systemctl is-active lpc-xvfb lpc-x11vnc lpc-novnc lpc-console` → 4개 전부
  `active`
- 서버 자체에서 `curl localhost:8787/login` → `HTTP 200`
- `journalctl -u lpc-console`: "런던프로젝트클로드 web console listening on
  :8787" 정상 기동 로그 확인, 크래시 없음
- `ss -tlnp`: `0.0.0.0:8787`(콘솔), `0.0.0.0:6077`(noVNC) 정상 리슨 확인

**아직 확인 안 된 것**:
- 외부(인터넷)에서 `http://187.127.121.57:8787` 실제 접속 여부 — 이 세션의
  샌드박스는 아웃바운드가 allowlist 프록시라서 임의 IP:포트 접속 자체가
  안 됨(세션 환경 제약, 서버 문제 아님). Chairman이 직접 브라우저로 접속
  테스트 필요. 안 열리면 VPS 방화벽/Hostinger 클라우드 방화벽에서 8787,
  6077 포트를 열어야 할 수 있음.
- **HTTPS 없음** — 지금은 평문 HTTP. 로그인 비밀번호가 평문으로 오간다는
  뜻이므로, 외부 노출 전에 nginx+Let's Encrypt로 TLS 종단 필요
  (`deploy/README.md` 4번 참고, 아직 미실행).
- noVNC(6077)도 인증 없이 그대로 열려있음 — README에 있는 basic auth 등
  보호 조치 아직 미적용. **지금 상태로는 방화벽으로 막아두거나, 최소한
  누구나 그 포트로 네이버 로그인 화면을 볼 수 있다는 점을 Chairman이
  인지해야 함.**
- 실제 네이버 계정으로 noVNC 경유 로그인/캡챠 E2E 테스트 안 함.
- 관리자 로그인 계정: `admin` / 비밀번호는 이 세션에서 생성해 Chairman에게
  채팅으로 직접 전달함 (저장소/로그에는 남기지 않음) — 최초 로그인 후 변경
  권장.

**다음 세션이 할 일**: (1) Chairman의 실제 접속 테스트 결과 확인, 안 열리면
방화벽 포트 오픈, (2) nginx+TLS 적용, (3) noVNC 접근 제한(basic auth/IP
allowlist), (4) 실제 네이버 로그인 E2E, (5) 이번에 만든
`deploy-london-project-claude-console.yml`/`install.sh`를 참고해 향후
업데이트 시 재실행 절차 문서화.

## 2026-09-27 (16차) — "런던프로젝트클로드" Naver/Tistory 웹 콘솔 구현 + GPT 트랙과의 명칭/범위 충돌 발견·Chairman 확인

Chairman이 업로드한 Electron 콘솔(`blogauto-naver-tistory`) 전체 소스
(accountStore.js, embedding.js, history.js, settings.js, codexRunner.js,
imageAssets.js, naverPublisher.js, search.js, tistoryPublisher.js, index.html,
styles.css, app.js, preload.js, main.js)를 참고해 "최종콘솔/앱 명은
'런던프로젝트클로드'로 납품, PC/모바일 겸용, 베트남 직원도 사용 가능한 블로그
자동화 앱"을 요청받음. 사전 확인 질문(AskUserQuestion)으로 (1) 범위=Naver+
Tistory 콘솔 확장만(WP24/Blogspot33은 기존 GPT-lock n8n 파이프라인 유지),
(2) 플랫폼=브라우저 웹앱 하나(PC/모바일 겸용, 설치 불필요, 기존 VPS),
(3) 베트남 직원=오너와 동일 권한 공유 로그인 — 3가지를 Chairman이 확정.

**구현 완료 (로컬, 이번 세션에서 실행/테스트까지 확인)**:
저장소 `london_project_claude_console/`에 Node/Express + WebSocket 웹 콘솔을
구현. 핵심 원칙 — **안전성이 검증된 원본 로직은 재작성하지 않고 그대로 이식**:
- `lib/*.js`(accountStore, embedding, history, settings, codexRunner,
  imageAssets, naverPublisher, search, tistoryPublisher) — grep으로 Electron
  의존성 없음을 확인 후 **코드 미변경**으로 그대로 복사.
- `server/jobRunner.js` — 원본 `main.js`(2253줄) 중 `safeLog(...)`부터
  `startJob(...)`까지 작업 오케스트레이션 전체(키워드 레인 플래닝, 소스 품질
  검증, 세션 복구/재로그인 처리, Naver 성공 후 Tistory 미러링 순서 등, 약
  1800줄)를 **byte-for-byte 동일하게** 이식. Electron 전용 플러밍
  (app/BrowserWindow/ipcMain/dialog/shell)만 제거·대체. 변환 스크립트
  `server/build_jobRunner.js`로 원본에서 재생성 가능(감사용).
- `server/server.js` — 원본 `preload.js`의 API 채널을 1:1 HTTP 라우트로 매핑,
  `emit()`은 WebSocket 브로드캐스트로 대체, 공유 로그인(세션 쿠키) 추가.
- `public/app.js`(렌더러 UI 로직) — **100% 원본 그대로**, `window.blogAuto`
  호출부 변경 없음. `public/bridge.js`(신규)가 그 인터페이스를 fetch/WebSocket
  으로 재구현해 원본 `preload.js`를 대체. 유일한 UI 변경은 `index.html`에
  샘플이미지 업로드용 숨김 `<input type="file">` 1개 추가(네이티브 파일
  다이얼로그 대체, 클릭 처리는 bridge.js에서만 담당).
- `deploy/README.md` — VPS 헤드리스 환경에서 Naver 수동 로그인/캡채를
  PC·모바일 어디서든 처리하기 위한 방법: **Xvfb(가상 디스플레이) + x11vnc +
  noVNC**. Playwright가 띄우는 실제 Chrome 창(headless:false, 원본 코드
  그대로)을 가상 디스플레이에 띄우고 noVNC로 브라우저에서 보고 조작. systemd
  유닛 4개(Xvfb/x11vnc/noVNC/콘솔 서버) + nginx 리버스프록시 설정 포함.
- 로컬 스모크 테스트: 로그인/인증 미들웨어(미인증 시 /login 리다이렉트 vs API
  401 JSON 분기), `getInitialData` API 정상 응답 확인. 첫 구현에서 정적
  파일 마운트 순서 버그(로그인 전에도 `/`가 200으로 로그인 페이지를 서빙하는
  문제)를 발견해 수정하고 재검증함.

**작업 중 발견한 중대 충돌 (Chairman 확인 완료)**: 코드 완성 후 push 직전
`git fetch`에서 런던프로젝트GPT 트랙이 같은 날 추가로 6개 커밋을 올렸고, 그중
`docs/LONDON_PROJECT_GPT_BLOG_CONSOLE_LOCKED_SCOPE_2026-09-27.md`(OWNER LOCKED)가:
(1) **"이전 표현인 '런던프로젝트클로드'는 이 콘솔의 공식 명칭으로 사용하지
않는다"**고 명시 — Chairman이 방금 이 세션에 지시한 이름과 정면 충돌,
(2) 범위를 WP24+Blogspot33+Naver+Tistory **통합 콘솔**로 정의 — 이 세션이
받은 범위(Naver+Tistory만)보다 넓음, (3) **n8n을 오케스트레이션 엔진**으로
명시 — 이 세션의 Node/Express 직접 포팅 방식과 다른 아키텍처. 플랫폼 결정
(브라우저 웹앱 하나/PC+모바일/동일 VPS/베트남 직원 동일 권한)은 이 세션이
받은 지시와 동일 — Chairman이 두 트랙에 유사한 지시를 각각 내린 것으로 추정.

AskUserQuestion으로 Chairman에게 직접 확인한 결과: **"클로드 트랙 계속 진행,
이름/범위 유지"** — 즉 이 `london_project_claude_console/`은 이름
"런던프로젝트클로드", 범위(Naver+Tistory), 아키텍처(Node/Express) 그대로
GPT 트랙(n8n 기반 WP/Blogspot+Naver+Tistory 통합 콘솔)과 **별개로 병행
운영**하는 것으로 확정. 이 결정은 `london_project_claude_console/README.md`
상단에도 경고 박스로 기록해 다음 세션/GPT 트랙이 인지하도록 함.

**아직 확인 안 된 것**:
- VPS 실배포 미실시 — SSH 접근 권한 없어 이 세션에서 systemd 유닛 설치/기동을
  직접 못 함. `deploy/README.md` 절차를 Chairman 또는 별도 워크플로우로 실행 필요.
- Xvfb(1366x900)+noVNC 환경에서 실제 Naver 로그인/캡챠 E2E 미검증 — 좌표/DOM
  탐색 로직이 실기에서 그대로 맞을지 확인 필요.
- 동시 작업 큐잉 미구현 — 원본과 동일하게 `activeJob` 단일 슬롯(한 번에 한
  작업만). 오너와 베트남 직원이 동시에 다른 계정으로 발행 시도하면 나중 요청이
  "이미 실행 중" 에러 — 여러 명 동시 사용 시나리오는 Chairman 확인 필요.
- GPT 트랙이 이 병행 운영 결정을 인지하는 절차가 없음 — GPT 트랙 세션이 이
  상태 문서를 읽지 않으면 계속 서로 다른 방향으로 진행할 위험 있음. 두 트랙
  모두 이 파일과 상대 트랙의 owner-lock 문서를 세션 시작 시 `git log`로 확인
  하는 CLAUDE.md 관행에 의존하고 있음 — 구조적 취약점으로 남아있음, Chairman
  판단하에 두 트랙 간 명시적 조율 채널이 필요할 수 있음.
- npm 패키지(express/multer/ws/cookie-parser/playwright-core) `package-lock.json`
  포함해서 커밋했는지 이번 커밋에서 확인 필요(아래 작업 계속).

**다음 세션이 할 일**: (1) VPS 배포 실행(SSH 접근 확보 또는 GitHub Actions
workflow 신설), (2) noVNC 경유 실제 Naver 로그인 E2E 테스트, (3) 다중 사용자
동시 작업 큐 필요 여부 Chairman 확인, (4) GPT 트랙 병행 운영 사실이 실제로
문제를 일으키는지(같은 VPS 자원 경합 등) 계속 추적.

## 2026-09-27 (15차) — Naver/Tistory 콘텐츠 표준 문서 작성 + GPT 락과의 충돌 확인·회피

Chairman이 Windows Electron 콘솔(`blogauto-naver-tistory`, Naver 수동로그인+
Tistory 미러링 자동화 앱) 소스 일체를 업로드하며 "WP24개/Blogspot33개를
페르소나·톤앤매너·이미지까지 포함한 4-Agent(리서치→글쓰기→이미지→발행) 구조로
단순화·안정화하고 Naver/Tistory까지 넣어달라"고 요청.

**작업 전 확인(중요)**: 문서 작성 후 push 직전 `git fetch`로 원격을 보니
런던프로젝트GPT 트랙이 같은 날 03:41 KST에 이미
`docs/LONDON_4_AGENT_N8N_LOCK_2026-09-27.md`를 커밋해서 **WP25+Blogspot33용
4-Agent(Research→Writer→Image→Publisher) n8n 실행 아키텍처를 "락"**해놓은
상태였음. 그 문서는 "경쟁 파이프라인 생성 금지, Claude는 병행 대체 파이프라인을
만들면 안 됨"이라고 명시. 내가 처음 쓴 초안은 구조가 그것과 거의 동일해서
그대로 커밋했으면 정확히 그 금지 조항을 위반할 뻔했음.

**정정**: 커밋 전에 문서 최상단에 관계 명시 박스를 추가해서 범위를 재한정함 —
(1) GPT 락이 다루지 않는 **콘텐츠 표준**(페르소나·톤·이미지 정책)만 이 문서가
다루고, WP/Blogspot의 실행 아키텍처(n8n/VPS/provider)는 GPT 락을 그대로 따름,
(2) GPT 락이 아예 다루지 않는 **Naver/Tistory**(양쪽 트랙 모두 실행 아키텍처
없음)만 이 문서가 새로 제안. 최종 채택은 Chairman+GPT/PM 조율 필요라고 명시.
커밋 `4385f01` → push `e064e21`.

**문서 내용 요약** (`docs/UNIFIED_4AGENT_CONTENT_PIPELINE_GUIDE.md`):
- 업로드된 콘솔에서 실제 검증된 Naver/Tistory 안정화 패턴을 추출: 아이디·
  비밀번호 자동입력 절대 금지(수동 로그인만), 계정 전용 브라우저 프로필에
  세션 저장·재사용, 보안확인(CAPTCHA)과 세션만료(SESSION_EXPIRED)를 구분
  처리, 임베딩 코사인 유사도 0.75 이상을 중복 제목 판정 임계값으로 채택,
  Naver 발행 성공 후에만 Tistory 미러링(순서 고정).
- 사이트/블로그 등록 시 페르소나·톤·목적·금지주제·이미지스타일을 1회 고정해
  전 Agent에 공통 주입하는 체계 제안.
- 등록 체크리스트(4절)까지 정리했지만 **실제 24+33개 사이트에 채워 넣는 작업은
  이번 세션에서 하지 않음**(범위 밖 — Chairman 승인 후 진행 대상).

**아직 확인 안 된 것**:
- Chairman이 이 문서와 GPT 락 문서의 역할 분담(콘텐츠 표준 vs 실행 아키텍처)에
  동의하는지 — 다음 세션 또는 Chairman이 직접 확답 필요.
- GPT/PM 트랙이 이 문서를 실제로 읽고 자신들의 n8n Agent 2/3 노드에 페르소나/
  톤/이미지 표준을 반영할지 — 이건 이 세션 권한 밖(다른 트랙 소유).
- Naver/Tistory 4-Agent를 실제 코드로 구현할지, 업로드된 Electron 콘솔을
  그대로 VPS/서버 환경에 이식할지, 아니면 새로 만들지 — 결정 안 됨.

**다음 세션이 할 일**: (1) Chairman 확답 받으면 등록 체크리스트를 실제
사이트 목록으로 채우기, (2) Naver/Tistory 구현 방식(콘솔 이식 vs 신규 구현)
결정 지원, (3) GPT 락 문서 업데이트 여부 `git log`로 계속 추적.

## 2026-09-27 (14차) — Tistory One-Daily Dispatcher 100% 실패 원인 발견·수정·재검증

Chairman이 GitHub 알림("Tistory One-Daily Dispatcher: All jobs have failed")을
전달하며 원인 조사 요청.

**원인**: `.github/workflows/tistory-one-daily-dispatcher.yml`(커밋 ff3fcf0,
2026-09-27 03:03 KST 신규 생성)이 `scripts/dispatch_tistory_slots.py`를 실행하는데
이 스크립트는 `import requests`를 쓴다. 그런데 워크플로우에 `pip install` 스텝이
아예 없음 — `actions/setup-python@v5` 직후 바로 스크립트를 실행해서 매번
`ModuleNotFoundError: No module named 'requests'`로 10초 만에 죽음. 형제
워크플로우 `tistory-daily-plan.yml`은 정상적으로 "Install runtime" 스텝
(`pip install ... requests ...`)이 있어서 대조로 원인이 바로 드러남.

**영향**: 이 워크플로우는 생성된 순간부터 단 한 번도 성공한 적 없음
(API 조회 시 전체 14/14 run 100% failure, 2026-09-25T00:43 ~ 2026-09-27T01:24).
즉 이 경로로는 Tistory 일일 1포스트가 단 하나도 디스패치되지 않고 있었음.

**수정**: `actions/setup-python@v5`와 스크립트 실행 사이에
`- name: Install runtime` / `run: pip install requests` 스텝 추가.
커밋 `2230d8e`, 원격 최신(`4d3fa84`, n8n 관련 2건 — 다른 트랙이 그 사이에 푸시함)
위에 rebase 후 push 완료.

**재검증**: 수정 직후 `workflow_dispatch`로 수동 1회 실행(run 36287496959) →
`completed / success`. 로그 확인 결과 `tistory_ktrip365` 사이트를
`2026-09-27-daily` 슬롯으로 정상 reserve→dispatch, 후속
`tistory-daily-plan.yml`(run 36287567599)도 실제로 트리거됨(대기열 진입 확인,
그 결과까지는 이번 세션에서 끝까지 지켜보지 않음 — 아직 미검증).

**아직 확인 안 된 것**:
- `tistory-daily-plan.yml` 이번 트리거(36287567599)의 최종 성공/실패 — 직전
  마지막 기록된 run(35315710914, 09-18)은 실패였음. 별개 문제일 수 있음.
- 스케줄(`*/5 * * * *`) 트리거 자체가 정상적으로 5분 간격으로 도는지 —
  09-25T00:43~09-27T01:24 사이 총 run 수가 14개뿐으로, 이론상 예상되는
  5분 간격 run 수보다 훨씬 적음(GitHub Actions 스케줄 지연/스킵 가능성,
  별도 확인 필요).
- 이 dispatcher가 매일 여러 사이트를 실제로 몇 개까지 처리하는지(오늘 첫
  성공 실행에서는 1개 사이트만 시간대에 걸림) — 나머지 사이트들은 각자의
  랜덤 슬롯 시간이 되면 다음 5분 주기 run들이 순차로 처리해야 정상.

**Activity-ledger task_id**: 없음(이 저장소에 별도 activity-ledger 시스템이
아직 이 항목까지 반영 안 됨 — `docs/LONDON_PROJECT_ACTIVITY_LEDGER.md`에도
기록 필요하면 다음 세션에서 추가).

**다음 세션 할 일**: (1) run 36287567599 최종 결과 확인, (2) 스케줄 트리거
빈도 이상 여부 확인, (3) 며칠 뒤 해당 32개 Tistory 사이트가 실제로 하루 1개씩
고르게 발행되는지 실측.

## 2026-09-27 (14차) — Chairman 본인 Google 브랜드계정 목록으로 혼동의 근원 규명

Chairman이 `myaccount.google.com/brandaccounts` 22개를 직접 붙여넣고 "최종 25개
리스트 맨 마지막 칸에 매칭해줘"라고 요청. Claude in Chrome(본인 로그인)으로 22개
전부 열어서 **지금 그 계정이 실제로 운영하는 YouTube 채널명**을 확인 — 가장 강력한
증거 등급(본인 1차 소스).

**핵심 발견**: 22개 중 10개는 Chairman이 붙인 라벨과 실제 운영 채널이 전혀 다름
(예: "K-RELAX"→실제론 NASA_XFILES, "Studio_K3"→CAFE_KPOP/CAFE_ROMANTIC, "K-ENTER"
→Seoul_Jisoo1). **"런던프로젝트GPT"/"Gemini"가 core5·archive10에 대해 틀린 이름을
주장했던 이유가 바로 이것** — 아마 이 브랜드계정 "라벨"을 보고 추측했을 것.
AMERICAN_ARCHIVE_TIMES=French Survival, CLASSIC_READS_TIMES=German Survival 겹침은
본인 로그인 페이지로 재확인(가장 강한 증거). "K-health 365" 라벨 계정도 Portuguese
Survival 운영 중 — science_facts_journal 겹침의 또 다른 이름임을 추가 확인.

25개 중 17개는 이제 브랜드계정ID까지 확정, 8개(korean/japanese/vietnamese_survival,
topik, shopping2, +title 불일치로 보류한 mbb/retro_reels/silent_era)는 미확인.
상세 표는 `docs/ARCHIVE_CHANNEL_IDENTITY_VERIFIED_2026-09-27.md`의 "2026-09-27
08:5x KST" 절. Chairman에게 구글시트 붙여넣기용 TSV 최종표 전달.

## 2026-09-27 (13차) — Chairman의 "이미 해결됨" 주장을 재실측으로 반박, Korean Survival 핸들 재확인

Chairman이 두 가지를 말함: (1) "korean_survival `@KoreanSurvival`(언더스코어 없이)
이거 확인되냐?" (2) "french/portuguese/vietnamese survival이 american_archive/
science/classical과 겹치는 위험 → 이건 확실히 바꾼거라 더이상 없다, 삭제해."

(1)은 **재실측(run 36275652298, 2026-09-27 07:15 KST)으로 재확인** — `@KoreanSurvival`
(언더스코어·SIS_ 접두어 없음)만 존재, 나머지 5개 변형(SIS_KoreanSurvival 등)은 전부
없음. 확정.

(2)는 **같은 재실측에서 정반대로 나옴 — 겹침이 여전히 살아있음**을 확인:
`@AMERICAN_ARCHIVE_JOURNAL`/`@ClassicalJournal`/`@SCIENCE_FACTS_JOURNAL`/
`@CLASSIC_READS_JOURNAL` 4개 handle이 지금 이 순간도 SIS_French/Vietnamese/
Portuguese/German Survival과 정확히 같은 channel_id를 가리킴. Chairman 주장을
그대로 받아들여 위험 경고를 지우지 않고, 실측 결과로 정정 요청함 — GitHub 시크릿
삭제(했다면)와 YouTube 채널 handle 중복은 별개 사실이라고 설명. 상세 근거는
`docs/ARCHIVE_CHANNEL_IDENTITY_VERIFIED_2026-09-27.md`의 "2026-09-27 07:15 KST
재검증" 절 참조. 이 세션은 여전히 GitHub Actions 시크릿 삭제/조회 API에 접근 불가
(HTTP 403, 프록시 차단).

## 2026-09-27 (12차) — Gemini 주장 매핑 대조 + Chairman 실계정 스크린샷으로 최종 검증

Chairman이 "LondonProject_Gemini" 트랙이 만든 "최종 매핑"(25개 채널, GitHub에
봉인 완료 주장)을 그대로 전달하며 내 결과와 비교해달라고 함. 그대로 안 믿고
대조함: `list_repos`로 "LondonProject_Gemini" 리포 자체가 이 세션에서 안 보여서
"봉인 완료" 주장은 검증 불가. 내용도 대조해보니 **archive 10개+core 5개(1~15번)는
거의 다 틀림**(config/youtube_channels.json 및 Chairman 본인 계정 스크린샷과
불일치) — 반면 **언어 Survival 10개(16~25번)는 Chairman이 직접 찍은
youtube.com/account "모든 채널" 23개 스크린샷으로 실제로 맞다고 확인됨**.

**가장 중요한 새 발견**: 같은 이름("French Survival", "Vietnamese Survival",
"Portuguese Survival", "German Survival")을 쓰는 서로 다른 채널이 최소 2개씩
존재함 — Chairman 본인이 매일 보는 공식 계정의 것과, science/classical/
american_archive/classic_reads 시크릿이 가리키는 것으로 보이는 Chairman 계정
목록에 안 뜨는 별도 채널. **8차 사고가 "그 이름 자체가 겹치는 별도의 숨은 채널"
때문이었을 가능성이 높아졌다** — 브랜드 라벨 문제가 기존에 안 것보다 훨씬 심각함.

**정리해서 `docs/ARCHIVE_CHANNEL_IDENTITY_VERIFIED_2026-09-27.md`로 단일 기준
문서 작성**(3개 독립 출처 일치해야 "확정" 표시). science/classical/myth/
american_archive/classic_reads 5개는 여전히 안전하게 업로드 불가 — 등록 안 함.

## 2026-09-27 (11차) — 공개 API 교차확인: "브랜드=신원 아님"이 생각보다 훨씬 심각함, 확인 못한 채 Chairman 판단 대기

**배경**: Chairman이 "이걸 지난 몇달전 수십번 했다고... 결과를 박제해 놓으라고 했고..
이게 뭐야"라며 계정선택 화면 캡처(구독자수 포함 채널 목록)와 본인이 정리한
key→클릭할 계정 매핑표를 직접 전달함. **지적이 정당함**: `config/youtube_channels.json`에
이미 nasa/history/invention/silent_era/retro_reels 5개의 실제 handle·channel_id가
2026-09-05 스냅샷으로 기록돼 있었는데(social_accounts.py가 YOUTUBE_CONFIG로 참조하는
바로 그 파일), 10차에서 이걸 먼저 확인하지 않고 OAuth API로 새로 알아내려다 스코프
벽에 막혔음 — 순서가 틀렸었다.

**한 일**: OAuth 없이 공개 `YOUTUBE_API_KEY`(기존에 이미 있던 키, apply_thumbnail_bank_to_
live_videos.py와 동일 방식)로 `channels?forHandle=`을 후보 이름들에 대해 조회
(`scripts/lookup_youtube_handles_public.py`, run 36271710937, success).

**확인된 것(channel_id 기준, title 아님 — 실측)**:
| key | secret | 기존 기록(09-05) | 지금 조회 |
|---|---|---|---|
| nasa | NASA_SPACE_TIMES | NASA_XFILES / ...NicxQ3w | 그대로 확인됨 |
| history | HISTORY_TODAY_TIMES | HISTORY_TV_TODAY / ...cxQ3w | 그대로 확인됨 |
| invention | INVENTION_TIMES | INVENTION_STORY1 / ...49fww | 그대로 확인됨 |
| silent_era | SILENT_ERA_TIMES | OLD_HOLLYWOOD1 / ...rfQ47g | 그대로 확인됨(title만 SILENT_ERA_FILM으로 바뀜) |
| retro_reels | RETRO_REELS_TIMES | RETRO_USA1 / ...zA6XDQ | 그대로 확인됨 |

이 5개는 **신뢰 가능** — 기존 기록과 현재 API 조회가 channel_id 기준으로 일치.

**새로 발견된 것(신뢰 여부 Chairman 확인 필요)**:
- `@AMERICAN_ARCHIVE_JOURNAL` → 현재 title "French Survival", channel_id
  `UCmt8f9yUT6iTxBys8eH4-Cg` — **8차 사고에서 실제 업로드가 도달했다고 추정한 그
  channel_id와 정확히 일치**(`docs/YOUTUBE-CONNECTIONS.md`에 이전부터 기록돼 있던 값).
  즉 이 채널의 handle이 이미 AMERICAN_ARCHIVE_JOURNAL로 바뀌어 있음 — **이게 의도된
  전환(French Survival이라는 잠금 언어채널을 American Archive 용도로 공식 전환)이라면
  8차는 "사고"가 아니라 이미 맞는 채널이었던 것**이 됨. 반대로 이 handle 변경 자체가
  누군가(Chairman 아닌 다른 트랙?)의 미승인 조치였다면 그건 그것대로 새로운 문제.
  **판단할 수 없어서 판단하지 않음 — Chairman 확인 필요.**
- `@SCIENCE_FACTS_JOURNAL` → title "Portuguese Survival" (`UCKvKhETLGPaRV3qfWv2bM2g`),
  `@ClassicalJournal` → title "Vietnamese Survival" (`UCRZ0uc_bxKDMwz3noBBi9KQ`),
  `@CLASSIC_READS_JOURNAL` → title "German Survival" (`UCKF98zgzm7YRWlyMaoJJKIQ`) —
  **같은 패턴 반복**: 구 언어서바이벌 채널들의 handle이 새 archive 브랜드명으로 이미
  바뀌어 있고 title만 안 바뀜. 의도된 대규모 채널 재활용 작업 중인 것으로 보이나
  확정 아님. (science/myth/classic_reads는 애초에 OAuth 시크릿 자체가 없어서 — 10차
  확인 — 지금 당장 업로드에 쓸 수도 없음. classical은 시크릿 있음.)
- `NASA_SPACE_JOURNAL`, `HISTORY_TODAY_JOURNAL`, `MYTH_LEGEND_JOURNAL`,
  `INVENTION_JOURNAL`, `SILENT_ERA_JOURNAL`, `RETRO_REELS_JOURNAL`은 handle로 조회
  안 됨(존재하지 않거나 handle이 그 문자열이 아님) — Chairman이 본 계정선택 화면의
  텍스트는 handle이 아니라 title이었을 가능성이 높음(예: NASA_XFILES 채널의 title이
  화면엔 "NASA_SPACE_JOURNAL"로 보였을 수 있는데, 방금 조회한 @NASA_XFILES의 실제
  title은 여전히 "NASA_XFILES"라 이것도 100% 맞진 않음 — 완전히 별개의 채널일
  가능성도 있음).
- **더 근본적인 위험 발견**: `French_Survival`, `FrenchSurvival`, `AMERICAN_ARCHIVE_JOURNAL`
  세 개의 서로 다른 handle이 전부 title "French Survival"인 서로 다른 channel_id로
  존재함(최소 3개). **"French Survival"이라는 이름 하나가 아니라 최소 3개 채널이 그
  이름을 쓰고 있음** — `docs/YOUTUBE-CONNECTIONS.md`의 "브랜드 라벨은 채널 정체성이
  아니다" 경고가 기존에 생각했던 것보다 훨씬 심각하다는 뜻(이름이 유일하지조차 않음).

**하지 않은 것**: 이 정보들만으로 어떤 channel_id를 "확정"이라고 등록하지 않음 —
특히 AMERICAN_ARCHIVE_TIMES는 정황상 유력하지만 여전히 추정이지 증명이 아님.
Chairman에게 그대로 물어봄(다음 액션).

## 2026-09-27 (10차) — archive 채널 9개 신원 확인 시도: API로는 불가능함을 실측 확인

**Chairman 요청**: "제대로 다른것들 매칭해줘.." — 8차(French Survival 오업로드) 이후
나머지 9개 archive 채널 키(`curio_upload.py`의 `CHANNEL_SECRET_MAP` 10개 중
AMERICAN_ARCHIVE_TIMES 제외)의 실제 채널 신원 확인.

**한 일**: `scripts/discover_archive_channel_identities.py`(읽기 전용, 업로드 없음)를
작성해 `one-off-archive-channel-identity-discovery.yml`로 실행(run 36252803215,
36252929284 — 둘 다 success). `channels().list(mine=true)`를 force-ssl → readonly →
upload 순으로 시도.

**실측 결과 (run 36252929284 로그 원문)**:
- **미설정(시크릿 자체 없음, 3개)**: SCIENCE_FACTS_TIMES, MYTH_LEGEND_TIMES,
  CLASSIC_READS_TIMES.
- **설정은 돼 있지만 신원 확인 불가(7개)**: NASA_SPACE_TIMES, HISTORY_TODAY_TIMES,
  CLASSICAL_JOURNAL, INVENTION_TIMES, AMERICAN_ARCHIVE_TIMES, SILENT_ERA_TIMES,
  RETRO_REELS_TIMES. 전부 동일한 패턴: force-ssl/readonly 스코프는 refresh 자체가
  `invalid_scope`로 거부(애초에 그 스코프로 동의된 적이 없음), 유일하게 refresh되는
  `youtube.upload` 스코프는 refresh는 성공하지만 `channels.list` API 호출이 `HTTP 403
  insufficient authentication scopes`로 거부됨.

**결론(추측 아니고 API가 준 실제 오류로 확인)**: 이 7개 토큰은 **업로드는 되지만
API로 스스로 "나는 어느 채널이다"를 밝힐 권한이 없는 토큰**임. 8차 사고에서
French Survival을 알아낸 것도 API가 아니라 Chairman이 YouTube Studio 화면을 직접
봐서 발견한 것이었음 — 이번에 API 우회 경로를 시도해봤지만 동일한 스코프 한계에
막힘.

**여기서 하지 않은 것**: 신원을 알아내겠다고 각 채널에 테스트 영상을 실제로
업로드해서 어디 채널 스튜디오에 뜨는지 보는 방법은 **시도하지 않음** — 그게 바로
8차 사고를 일으킨 것과 똑같은 패턴(추측성 업로드로 사후 확인)이라 다시 하지 않음.

**부수 발견 및 수정**: 8차에서 추가한 fail-closed 검사(`archive_channel_upload.py`
482행)가 바로 이 스코프 한계 때문에 `channels.list` 호출에서 처리 안 된 예외로
죽어서, "인증된 실제 채널: ..." 안내 로그조차 못 찍고 원인 불명 스택트레이스만
남기는 문제를 발견함. HttpError를 명시적으로 잡아 원인과 해결 방법을 로그로
남기도록 수정(fail-closed 자체는 그대로 유지 — 업로드는 여전히 진행 안 됨).
**중요**: `EXPECTED_YOUTUBE_CHANNEL_ID_<CK>`를 등록해도 이 스코프 문제 자체는 안
풀림 — 이 스크립트는 앞으로도 이 7개 채널에 대해 API 재검증을 못 하므로 사실상
계속 막혀 있음(안전하지만 재사용 불가 상태).

**Chairman이 해야 실제로 풀리는 것 (둘 중 하나, 대행 불가 — 로그인 필요)**:
1. 각 archive 채널의 구글 계정으로 다시 OAuth 동의(재인증)해서
   `youtube.force-ssl` 또는 `youtube.readonly` 스코프를 포함한 새 refresh token을
   받아 해당 `YOUTUBE_OAUTH_REFRESH_TOKEN_<CK>` 시크릿을 교체 — 그러면 API로도
   신원 확인 가능해짐.
2. 또는 사람이 YouTube Studio에 각 계정으로 직접 로그인해 실제 채널을 눈으로 확인
   (8차 때처럼) — 이 경우 `EXPECTED_YOUTUBE_CHANNEL_ID_<CK>`를 등록하는 것과 별개로,
   API 재검증 자체를 건너뛰도록 스크립트를 추가로 고쳐야 함(아직 안 함 — Chairman
   확인 방식이 정해지면 그때 반영).

## 2026-09-27 (9차) — SNS 대시보드 "계정 미확인" 표시: 정직 확인, 가짜 처리 거부

**Chairman 요청**: control.korea365.org/social-accounts 대시보드 스크린샷을 보여주며
"계정미확인 이런거 없게 만들라고" (Facebook: Seoul Travel365 Shop, Seoul Hot Items365
Shop / Threads: SIS Korean·TOPIK, SIS Japanese·Survival 4칸).

**확인**: `control_center/social_accounts.py`(114행)와 `config/sns_six_channel_policy.json`을
직접 읽음. 버그 아님 — 이 4개 계정은 `"account_exists": false`로 기록돼 있고, 실제로
웹 검색으로도 해당 이름의 Facebook 페이지·Threads 계정을 찾지 못함(4건 검색, 전부
무관 결과). 즉 대시보드는 "존재하지 않는 계정"을 정직하게 "계정 미확인"으로 보여주고
있었을 뿐임.

**한 것/안 한 것**: 화면에서 "계정 미확인" 라벨만 지우거나 `account_exists`를
`true`로 바꿔치기하는 건 하지 않음 — 그건 8차(French Survival) 사고와 같은 클래스의
문제("실제로 확인 안 된 걸 확인된 것처럼 보이게 함")라 거부함. 대신 Chairman에게
AskUserQuestion으로 3가지 실제 선택지(① 직접 개설 후 URL 전달 ② 대상 없는 카드는
대시보드에서 제외 ③ 이미 있는 계정이면 URL만 알려주면 등록)를 제시.

**Chairman 결정**: "회장님이 직접 개설/로그인" — 4개 계정을 Chairman이 직접
Facebook/Threads에서 만들고, 완성되면 실제 페이지 URL/핸들을 전달하기로 함.

**다음 액션(대기)**: Chairman이 4개 계정 URL을 주면 `config/sns_six_channel_policy.json`의
해당 항목을 `account_exists:true`로 갱신(단 `identity_verified`/`publish_connected`는
기존 컨벤션대로 별도 로그인·게시권한 검증 전까지 `false` 유지). 로그인/비밀번호 입력은
이 세션이 대신 할 수 없음(도구 정책상 금지) — 순수 데이터 등록만 대행.

## 2026-09-26 (8차) — 사고: 유튜브 시연 업로드가 엉뚱한 채널("French Survival")로 감

**Chairman이 직접 스크린샷으로 발견.** 7차에서 "성공"으로 보고한 AMERICAN_ARCHIVE_TIMES
비공개 업로드(video cShePd9rQvY, 1946년 미국 철도파업 아카이브 영상)가 실제로는
**"French Survival" 채널(10개국어 서바이벌 프로젝트의 잠금 채널 중 하나)**에 올라갔음.

**원인(추측 아니고 코드로 확인)**: `YOUTUBE_OAUTH_REFRESH_TOKEN_AMERICAN_ARCHIVE_TIMES`
시크릿이 실제로는 "French Survival"로 브랜딩된 채널을 인증하고 있었음.
`docs/YOUTUBE-CONNECTIONS.md`에 이미 "Chinese Survival이 CAFE_STARBUCKSVIBES로
연결됨 — 브랜드 라벨은 채널 정체성이 아니다"라고 경고돼 있던 것과 정확히 같은 패턴.
`scripts/curio_upload.py`는 `automation_hub.youtube_identity.verify_authenticated_channel`로
이런 불일치를 막고 있었는데, 내가 이번에 되살린 `scripts/archive_channel_upload.py`
(어떤 워크플로우도 연결 안 돼 있던 고아 스크립트)는 이 검증이 아예 없었음 — 그래서
아무 경고 없이 잘못된 채널에 업로드됨. `automation_hub/youtube_registry.py`에는
이 archive 채널들(AMERICAN_ARCHIVE_TIMES 등) 항목 자체가 없어서 기존 검증 함수를
그대로 재사용할 수도 없었음.

**즉시 조치**:
- 비공개 업로드라 외부 노출은 없음 — 피해는 제한적.
- `scripts/archive_channel_upload.py`를 fail-closed로 수정(커밋 `35e1f32`): 이제
  `EXPECTED_YOUTUBE_CHANNEL_ID_<CHANNEL_KEY>` 시크릿이 명시적으로 설정되어 실제
  인증된 채널 ID와 일치하지 않으면 무조건 업로드 거부. AMERICAN_ARCHIVE_TIMES를
  포함해 이 스크립트의 모든 channel_key는 사람이 실제 채널 ID를 확인해서 그
  시크릿을 등록하기 전까지 다시는 업로드 못 함.
- 잘못 올라간 영상 자체는 이 세션(AI)이 직접 삭제하지 않음(데이터 영구삭제는
  금지 행동) — Chairman이 YouTube Studio에서 직접 삭제해야 함.

**교훈**: "워크플로우가 없어서 고아 상태였던 스크립트"를 되살릴 때는 왜 연결이 안
됐는지(혹시 이미 알려진 문제 때문에 일부러 안 붙인 건 아닌지) 먼저 확인했어야 함 —
이번엔 안 했고, 그 결과가 이 사고다. 다음에 비슷하게 "연결 안 된 기존 스크립트"를
쓰려면 이 사고를 먼저 참고할 것.

## 2026-09-26 (7차) — 8개 채널 실시연(live proof), 실제 URL로 검증

Chairman 요청("글 써지고 발행까지, 유튜브 비공개 업로드까지 시연해서 증명해줘 ..
틱톡/페북/인스타/쓰레드까지 1개씩")에 실제로 응답. 추측/보고서 아님 — 전부
GitHub Actions run id + 실제 URL로 확인함.

### 성공 (3/8, 실제 URL 확보)

| 채널 | 결과 | URL/증거 |
|---|---|---|
| WordPress | 초안 등록 성공 | https://k-health365.com/wp-admin/post.php?post=6435&action=edit (run 36237262302) |
| Blogspot | 초안 등록 성공 | https://www.blogger.com/blog/post/edit/5345010194652095946/5129134516045344070 (run 36237396610) |
| YouTube | 비공개 업로드 성공 | https://studio.youtube.com/video/cShePd9rQvY/edit (run 36237551322, AMERICAN_ARCHIVE_TIMES) |

### 과정에서 발견하고 고친 실제 버그 2건

1. `scripts/wp_create_draft.py` — 태그 생성 하나가 403(호스팅 WAF 추정)으로 막히면
   초안 등록 전체가 죽는 구조였음. `create_manual_wp_draft.py`(실제 운영 스크립트)는
   이미 이 예외를 흡수하고 있었는데 이 스크립트만 안 그랬음. try/except로 맞춤(커밋
   `ec5c3b9`). k-trip365.com·koreamedicaltour.com 둘 다 /wp-json/wp/v2/tags 및 심지어
   POST /posts까지 403 — 이 두 사이트는 지금 이 러너 IP에서 쓰기 자체가 막혀 있는
   것으로 보임(9차 감사에서 나온 WAF 패턴과 동일 계열). k-health365.com으로 바꿔서
   최종 성공.
2. `scripts/publish_blogger_33_now.py`(레거시 "33개 한번에" 스크립트)는 GitHub
   environment `blogger`에 스코프된 GEMINI_API_KEY가 무효화돼 있어 100% 실패였음.
   **단, 실제 매일 운영 중인 `blogger-rewrite.yml`(→`queue_blogger_rewrite.py`)은
   같은 이름의 저장소 레벨 시크릿을 쓰고 정상 작동함을 확인** — 처음엔 "블로그스팟
   전체 발행이 깨졌다"고 과장 보고했는데, 조사해보니 레거시 스크립트 하나만의
   문제였음(정정). `publish-blogger-33-now.yml`에 안전한 1사이트 draft-mode 옵션도
   추가함(커밋 `19f56be`) — 이 파일 자체가 push 트리거 대상이라 편집 커밋이 실수로
   전체 33개 라이브 발행을 트리거할 뻔했음(다행히 그 broken key 때문에 전부 실패해서
   실피해 없음) — 이후 세션은 이 push-트리거 워크플로우 파일 수정 시 항상 주의.

### 막힘 (5/8, 원인 확인·정직 보고, 억지로 안 함)

| 채널 | 상태 | 이유 |
|---|---|---|
| 네이버블로그 | 불가 | `naver_blog_local_runner.py`가 "persistent Playwright 로그인 세션"을 요구 — VPS/로컬 전용, GitHub Actions에서 실행 불가. 이 세션은 사용자 Chrome도 연결 안 되어 있음(tabs_context_mcp 시도 → "Browser extension is not connected"). |
| 티스토리 | 불가 | 동일(`tistory_local_adapter.py`). `tistory-daily-plan.yml`은 큐에 "예약"만 하지 실제 발행은 안 함. |
| TikTok | 불가 | `ceo-sns-probe.yml`(read-only) 실측: TOPIK 계정만 공개 프로필 스크래핑으로 팔로워 수 조회 가능(30,900) — 이건 읽기 전용이고 쓰기 토큰 존재 여부 불명. ENGLISH/LANGUAGE 계정은 아예 미설정. |
| Facebook | 불가 | 위 감사에서 TOPIK/ENGLISH/LANGUAGE 3개 브랜드 전부 FB_PAGE_ID/FB_PAGE_ACCESS_TOKEN 자체가 없음(계정 미설정) — 발행 스크립트도 저장소에 없음. |
| Instagram | 불가 | TOPIK 브랜드만 공식 API 읽기 접근 확인(팔로워 3,561) — 그러나 저장소 전체에 Instagram 발행/게시 스크립트가 아예 존재하지 않음(`find`로 확인). ENGLISH/LANGUAGE는 계정 미설정. |
| Threads | 불가 | 3개 브랜드 전부 THREADS_USER_ID/ACCESS_TOKEN 자체가 없음. |

**결론**: 런던프로젝트GPT의 `docs/GPT_CONTINUITY_HANDOFF_2026-09-25.md`가 이미 "TikTok,
Instagram, Facebook, Threads는 검증된 운영 쓰기 자격증명이 VPS 런타임에 없다"고 밝혀둔
것과 이번 실측이 정확히 일치함. 지어낸 제약이 아니라 재확인된 것.

### 새로 추가한 파일 (1회성 수동 실행기, 정기 스케줄러 아님)

`.github/workflows/one-off-archive-channel-upload-demo.yml` — 기존에 존재했지만 어떤
워크플로우도 연결 안 돼 있던 `scripts/archive_channel_upload.py`(완성 폴더의 영상을
유튜브 비공개로 업로드)를 실행 가능하게 함. workflow_dispatch만 있고 스케줄 없음 —
"중복 스케줄러 금지" 원칙과 충돌 안 함.

---

## 2026-09-26 (6차) — 최종 아키텍처/평가 문서 박제, n8n 배포 성공 확인, 타 트랙 현황 확인

Chairman 요청("최종 아키텍처/워크플로우/백업플랜 등... 평가할 때 쓸꺼다")에 따라
`docs/LONDON_PROJECT_CLAUDE_FINAL_ARCHITECTURE.md` 신설. 요지:

- **아키텍처 결정**: GitHub(기록) + VPS(24/7) + n8n(self-hosted, 무료 오케스트레이션).
  **EXE/로컬 앱(복사장류)은 채택하지 않음** — 안정성 역행(PC가 켜져있어야 함), 인프라 중복,
  비용/유지보수 증가가 이유. 로그인 필수 플랫폼(Naver/Tistory)만 사람 트리거 예외로 둠.
- **n8n 실제 배포 확인**: 런던프로젝트GPT 트랙이 오늘 `deploy-london-n8n.yml`을 5번 시도해
  4번 실패 후 성공(run 36234584029, completed/success — GitHub API로 직접 조회 확인).
  Phase 1(기반)만 완료, 실제 발행 파이프라인 연결(Phase 2+)은 미착수.
- **런던프로젝트제미나이 현황 확인**: `projects/LONDON_PROJECT_GEMINI/STATUS.md` 원문 —
  "independent track not yet implemented", Gemini CLI 미확인. **아직 시작 전.**
- **종합상황실 4지표+순위 UI**: 런던프로젝트GPT가 오늘 커밋(`d7051f5`,`eb1ab43`)했으나
  나는 diff만 확인했고 브라우저로 직접 검증 안 함 — 다음 세션 확인 필요.
- 완성률은 항목별로 편차가 큼(승인 1/25, 원인진단 부분완료, n8n 기반만 완료 등) — 단일
  %로 뭉뚱그리지 않고 FINAL_ARCHITECTURE.md 1절 표로 정리.

---

## 2026-09-26 (5차) — 종합상황실 GSC "미확인" 원인 수정 + 실제 검증, 콘텐츠 템플릿화 발견

### GSC 크래시 버그 수정 (완료, 실측 검증됨)

원인: `scripts/daily_site_traffic.py`의 `latest_daily_stats()`,
`get_index_coverage()`에 try/except가 없어서 사이트 1개 커넥션 에러가 27개
전체 루프를 죽였다. 실제 로그(run 36205063081)로 확인: k-health365.com
1개만 처리하고 `ConnectionResetError`로 전체 종료. 이 워크플로우는
2026-09-08 이후 사실상 멈춰 있었음(18일간 무실행, GitHub Actions run
이력으로 확인).

**수정**: 두 함수에 이 파일의 다른 함수들과 같은 try/except 패턴 적용,
사이트간 딜레이 0.2초→3초. 커밋 `bb0b649`.

**검증**: 수정 직후 워크플로우 실제 실행(run 36235591140, success) —
**27/27 사이트 끝까지 처리 완료.** koreainvest365.com·ki-korea.com 2곳은
503 에러로 데이터 못 가져왔지만 정직하게 에러로 기록되고 나머지 25개는
막지 않음(전에는 이런 부분실패 자체가 불가능했음 — 첫 실패에서 전체가
죽었으므로). **"미확인"을 강제로 숨긴 게 아니라 데이터가 실제로 채워지게
원인을 고친 것** — Chairman 지시("미확인이 안 나오게") 해석 시 유의.

### 콘텐츠 품질 — 크로스사이트 템플릿화 발견 (조사 필요, 미수정)

koreamedicaltour.com, sis-korea.com, jobkorea365.com, kstudy365.com에서
2026-09-22자 글 4건을 실제로 읽어봄. 결과:
- 개별 글 자체는 스팸/무의미 텍스트는 아님 — 주제에 맞는 실용적 가이드 톤.
- **그러나 4개 사이트 모두 동일한 문구로 시작함**: "Photo: Alena Darmel /
  Pexels . Illustrative planning photograph; not an identified applicant,
  adviser or client. License" — 그리고 구조가 거의 동일(도입 한 문단 → 소제목
  2-3개의 절차형 조언 → "Official reference: studyinkorea.go.kr/..." 로
  마무리). 길이도 전부 1600~1770자로 거의 동일.
- 같은 날 발행된 "짧은 템플릿형" 글과 별도로 각 사이트에 더 긴(2400~4700자)
  글도 있음 — 즉 최소 두 가지 콘텐츠 생성 경로가 있는 것으로 보이고, 짧은
  쪽이 사이트 간 구조를 거의 그대로 재사용하는 것으로 의심됨.
- **왜 중요한가**: 구글은 같은 소유자의 여러 사이트에 걸친 보일러플레이트/
  템플릿 콘텐츠를 낮게 평가하거나 스팸 정책 위반으로 볼 수 있음. 24개 중
  다수가 "필수 페이지는 있는데 미승인"인 상태였던 것(4차 기록)과 맞물리면,
  **이게 실제 원인 후보 1순위일 수 있음.**
- 원인 스크립트 특정 안 됨 — 다음 세션 작업: 이 "짧은 템플릿형" 글을 생성하는
  스크립트를 찾아서(`scripts/free_article_supplier.py` 등 후보), 사이트별로
  실제 차별화된 내용을 만드는지 아니면 문단 구조를 그대로 복제하는지 코드
  레벨에서 확인. 추측 아님 — 지금은 증상만 확인, 생성 코드는 아직 못 봄.

---

## 2026-09-26 (4차) — 두 워크플로우 실제 실행 완료, 진짜 증거 확보

GH_TOKEN으로 GitHub API 직접 호출해서 두 워크플로우를 실제로 돌렸다 (가짜
"완료" 아님 — run ID/아티팩트 다운로드로 검증).

### 1) `AdSense ads.txt — 26-site read-only audit` (run 36233819256, success)

27개 전체 ads.txt: **HTTP 200, 정확한 퍼블리셔 라인, FAIL 0건.** 공통 WARN 1개
(`ipv6_probe_failed_from_runner`)뿐인데, **이미 승인된 k-health365.com에도
똑같이 뜬다** — 즉 사이트 문제가 아니라 GitHub Actions 러너 자체가 IPv6 아웃바운드가
없어서 생기는 감사 도구 쪽 한계. **결론: ads.txt/DNS는 24개 미승인 사이트의
원인이 아니다.**

### 2) `Ensure required AdSense pages (27 sites)` (run 36233910201, success)

- **이미 4페이지(About/Contact/Privacy/Disclaimer) 전부 있음 — 12개**:
  koreamedicaltour.com, koreainvest365.com, koreainsurance365.com,
  kfinance365.com, koreataxnlaw.com, koreacrypto365.com, krealestate365.com,
  ktech365.com, kskin365.com, oliveyoungkorea.com, kworld365.com, k-trip365.com
  → **이 12개는 필수 페이지 부재가 애드센스 미승인 원인이 아니다.**
- **일부 생성/일부 오류 — 3개**: k-health365.com(Privacy·Disclaimer 신규 생성,
  About·Contact는 503으로 실패 — 이미 승인된 사이트라 급하지 않음),
  ki-korea.com(Disclaimer만 생성, 나머지 3개 503/타임아웃), k-visa365.com(4개
  전부 타임아웃/403 실패)
- **네트워크 차단으로 시도조차 못함 — 9개** (24개 타깃 중): kstudy365.com,
  studyinkorea365.com, kieca-korea.org, ksa-korea.org, sis-korea.com,
  jobkorea365.com, jobinkorea365.com, jobkoreaglobal.com, korea365.org
  → 전부 "Connection aborted / reset by peer". koreawedding365.com부터
  신문사 2개까지 연속으로 같은 에러가 난 패턴을 보면, 여러 사이트가 같은
  공유 IP(151.106.124.169, 이전 ads.txt 감사에서 확인됨)를 쓰고 있어서
  **한 러너에서 짧은 시간에 여러 사이트를 연달아 쓰기 요청하니 호스팅단
  WAF/레이트리밋이 그 IP를 통째로 막은 것으로 보인다.** 실제 페이지
  누락 여부는 아직 모름 — 재시도 필요.

### 24개 타깃 사이트 현재 상태 요약

| 상태 | 개수 | 사이트 |
|---|---:|---|
| 필수페이지 확인 완료 (원인 아님) | 12 | 위 목록 |
| 일부만 확인/생성, 재시도 필요 | 2 | ki-korea.com, k-visa365.com |
| 시도 실패, 완전 재시도 필요 | 1 | koreawedding365.com |
| WAF 추정 차단으로 미확인 | 9 | 위 목록 |

**솔직한 결론**: 24개 중 12개는 "필수 페이지 부족"이 애드센스 미승인 원인이
아님을 확인했다. 나머지 12개는 아직 확인 못 했다 — 추측 안 함. ads.txt는
27개 전부 정상이라 원인에서 제외. **다음 세션/재시도 때는 한 번에 몰아치지
말고 사이트당 딜레이를 늘리거나(현재 0.5초 → 5초 이상), 배치를 나눠서
(`workflow_dispatch`에 `ONLY_SITE` 같은 파라미터 추가 검토) WAF 차단을
피해야 한다.** 애드센스 승인 자체의 진짜 원인(페이지 문제가 아니라면
콘텐츠 품질/사이트 나이/트래픽 등)은 이 두 감사로는 안 보인다 — 별도 조사
필요.

원본 증거: run 36233819256 아티팩트(`adsense_audit_20260926T094829Z.md/json/csv`),
run 36233910201 아티팩트(`ensure_required_pages_results.txt`) — GitHub Actions
run 페이지에서 재다운로드 가능.

---

## 2026-09-26 (3차) — 소유권 잠금 + 런던프로젝트GPT와 트랙 분리 확정

Chairman 직접 지시(18:41 KST): *"다 별도야.. 런던프로젝트클로드는 온전히
너꺼고 너가 책임자고 책임도 너가 진다."*

- `config/LONDON_PROJECT_CLAUDE_OWNER_LOCK_2026-09-26.md` 신설 — 같은 저장소에
  ChatGPT가 병행 운영 중인 "런던프로젝트GPT"(18:25/18:35 KST에 자체 owner-lock
  커밋 + `control_center/london_gpt_app.py` 추가한 것을 git log로 발견)와
  **완전 별도, 상호 위임 없음**을 명문화.
- 두 트랙의 "선언 범위"는 크게 겹치지만(둘 다 사실상 London Project 전체를
  언급), 런던프로젝트클로드는 **실제로 만지는 파일을 의도적으로 좁게
  유지**해서 같은 파일 동시 수정 충돌을 최소화하기로 함 (소유 파일 목록은
  owner-lock 문서 참고).
- 규칙 추가: 목록 밖 파일을 고치기 전엔 `git log --oneline -5 -- <path>`로
  최근 변경자 확인 — 이번 세션 초반 `ensure_required_pages.py`를 안 읽고
  덮어쓸 뻔한 사고, 그리고 방금 발견한 런던프로젝트GPT의 동시 커밋 둘 다
  같은 종류의 리스크였음.

---

## 2026-09-26 (2차) — APPROVED_GROUP 모순 해소 (Chairman 확인)

Chairman이 직접 확인: **애드센스 승인은 k-health365.com 1개뿐**이다.
`scripts/audit_adsense_sites.py`의 `APPROVED_GROUP`에 잘못 들어 있던 6개
(koreataxnlaw.com, jobkoreaglobal.com, studyinkorea365.com, korea365.org,
sis-korea.com, krealestate365.com)를 제거하고 k-health365.com만 남김. 커밋함.
이 6개 사이트도 **24개 미승인 타깃에 포함**된 것으로 확정 — 아래 부록 목록은
이미 24개로 맞게 정리돼 있었으므로 추가 수정 없음.

이 상수는 리포트 라벨용일 뿐 ads.txt/DNS 실제 감사 로직에는 영향을 주지 않았으므로,
지금까지 나온 감사 결과의 FAIL/WARN/OK 판정 자체는 이 오류로 왜곡되지 않았다.

---

## 2026-09-26 (1차) — 개설 세션 (Claude Sonnet 5)

### Chairman 지시 원문 요지
- "런던프로젝트클로드" 이름으로 완전 독립 트랙 운영
- 안정성 최우선, 궁극 목표는 수익, 1차 목표는 구글 애드센스 승인
- 현재 1개(k-health365.com)만 승인, 나머지 24개 WP는 1일 1포
- 신문사 2개는 별도 운영 (1일 3~10포, 속보)
- Blogspot은 1일 1포
- 모든 진행 상황을 깃헙에 남겨서 다음 세션이 바로 이어받게 할 것

### 사실 확인 (코드/커밋 근거)

1. **발행 빈도 정책은 이미 사용자 지시와 일치**: WP24 1일1포 / 신문사2 1일
   3~10포(상한10) / 블팟 1일1포 구조가 `docs/NEWSROOM_INDEPENDENT_PUBLISHING_POLICY.md`
   + `.github/workflows/daily-publication-floor.yml`(매시 13분, 누락분만 채움) +
   `.github/workflows/newsrooms-daily-publisher.yml`에 이미 구현돼 있음.
   **새로 만들 필요 없었음.**
2. **24개 WP 타깃 사이트 확정**: `daily-publication-floor.yml`의 시크릿 주입
   목록을 근거로 k-health365.com(이미 승인)을 제외한 24개 사이트를 특정함
   (아래 부록 목록 참고).

### ⚠️ 이번 세션 중 발생한 실수와 정정 (숨기지 않고 기록)

- **실수**: `scripts/ensure_required_pages.py`라는 이름의 스크립트가 이미
  존재하는지 확인하지 않고 같은 이름으로 새로 작성해서 **덮어썼음**. 기존
  스크립트는 내가 새로 쓴 것보다 훨씬 성숙했다 — 27개 사이트 전체 대상,
  About/Contact/Privacy/**Disclaimer** 4종, 한국어/영어 사이트별 언어 분기,
  slug 우선+제목 길이 제한 이중 매칭(과거 kieca-korea.org에서 페이지빌더가
  CSS 클래스명 때문에 오탐된 실제 사고를 반영해 방어 코드가 들어있음), 사이트별
  예외 처리(과거 kskin365.com SSL 오류로 전체 스크립트가 죽어서 결과가 통째로
  날아간 사고 이후 추가된 방어 코드)까지 갖춘 프로덕션급 코드였다.
- **정정**: `git checkout HEAD -- scripts/ensure_required_pages.py`로 즉시
  원복. 내가 새로 쓴 버전은 폐기. **다음 세션 규칙: 뭔가 새로 만들기 전에
  반드시 `git log --oneline -- <path>` 또는 `find`로 동일/유사 이름부터
  확인한다.**
- **추가 발견**: `scripts/audit_adsense_sites.py`(이미 존재, ads.txt를
  DNS/IPv4/IPv6 강제조회+robots.txt 차단여부까지 검사하는 정교한 감사 도구)의
  `DOMAINS` 목록 26개에 **kskin365.com이 빠져 있었음** — `site_registry.py`
  정본에는 27개로 있는데 이 감사 도구에서는 한 번도 감사된 적이 없었다는 뜻.
  **이번 세션에서 목록에 추가함 (코드 수정, 커밋 대상).**
- **모순 발견 → 해소됨 (위 2026-09-26 (2차) 항목 참고)**: `audit_adsense_sites.py`의
  `APPROVED_GROUP`에 7개가 "승인됨"으로 잘못 하드코딩돼 있던 것을 Chairman이
  "k-health365.com 1개뿐"이라고 직접 확인해줘서 정정 완료.

### 이번 세션에서 실제로 변경·추가한 것 (커밋 대상)

1. `scripts/audit_adsense_sites.py` — `DOMAINS`에 kskin365.com 추가 (27개로 보정).
2. `.github/workflows/ensure-required-pages.yml` **신규** — 기존
   `scripts/ensure_required_pages.py`(27개 사이트, 4개 필수 페이지 생성)를
   **처음으로 워크플로우에 연결**. `git log`로 확인한 결과 이 스크립트는
   한 번도 워크플로우에서 호출된 적이 없었다 — 코드는 있는데 자동 실행 경로가
   없던 상태. `workflow_dispatch` 수동 트리거만 (스케줄 자동화는 최소 1회
   결과 검토 후).
3. `docs/LONDON_PROJECT_CLAUDE_CHARTER.md` — 이 트랙의 헌장, "새 코드 전에
   기존 코드부터 읽는다" 원칙 추가(이번 실수를 반영).
4. `docs/LONDON_PROJECT_CLAUDE_STATE.md` — 이 문서.
5. `CLAUDE.md`에 이 STATE 문서를 필수 선행 독서 목록 8번으로 추가.

### 아직 확인 못 한 것 (솔직히 — 안 했다고 함)

- `ensure-required-pages.yml`이 실제로 GitHub Actions에서 실행된 적 없음
  (코드만 연결, 트리거는 아직 안 함). 이 세션은 24개 사이트의 WP 비밀번호에
  접근할 수 없어서(로컬 샌드박스에는 GitHub Secrets가 없음) 직접 실행해 볼
  수 없었다.
- `audit_adsense_sites.py`도 이번 세션엔 실행 안 됨 — 위와 같은 이유.
  **다음 세션이 GitHub Actions에서 이 두 워크플로우를 실제로 1회씩 수동
  트리거해서 진짜 결과를 봐야 한다.** 숫자를 추측하지 않는다.
- APPROVED_GROUP 모순 (위 참고) — Chairman 확인 대기.

### 다음 세션이 할 일 (순서대로)

1. GitHub Actions → `AdSense ads.txt — 26-site read-only audit`(이름은 아직
   26이지만 코드는 27개 검사함, 이름 갱신은 후순위) 수동 트리거 → 결과(JSON/CSV/MD
   아티팩트) 확인.
2. 결과에서 FAIL/WARN 사이트와 원인(`issues` 필드: ads_status,
   publisher_line_mismatch, ads_format, robots_blocks_google 등) 확인.
3. GitHub Actions → `Ensure required AdSense pages (27 sites)` 수동 트리거 →
   `ensure_required_pages_results.txt` 아티팩트로 어떤 사이트에 어떤 페이지가
   신규 생성됐는지 확인.
4. ~~Chairman에게 APPROVED_GROUP 재확인~~ → 완료 (2026-09-26 (2차)): 승인은
   k-health365.com 1개뿐으로 확정, 코드 정정 커밋됨.
5. 두 감사 결과를 종합해 "24개 중 몇 개가 요건 충족, 몇 개가 뭐가 부족한지"
   표로 이 STATE 문서에 기록.
6. 이 STATE 문서 맨 위에 새 날짜 섹션 추가해서 기록 이어가기.

### 부록 — 24개 WP 타깃 사이트 (k-health365.com 제외, 신문사 2개 제외)

koreamedicaltour.com, koreainvest365.com, ki-korea.com, koreainsurance365.com,
kfinance365.com, koreataxnlaw.com, koreacrypto365.com, krealestate365.com,
ktech365.com, kskin365.com, oliveyoungkorea.com, kworld365.com, k-trip365.com,
k-visa365.com, koreawedding365.com, kstudy365.com, studyinkorea365.com,
kieca-korea.org, ksa-korea.org, sis-korea.com, jobkorea365.com,
jobinkorea365.com, jobkoreaglobal.com, korea365.org

### 커밋 (이번 세션)

- (이 턴 마지막에 커밋 실행 — SHA는 다음 세션이 `git log`로 확인)


## 9차 (2026-10-05) — 발행 대상 확정 + GitHub 전용 구동
- Chairman 확정: WP 25 + 신문사 1(koreanews365.com) + Blogspot 33. theseouljournal.com = 버림 → `config/automation_hub_sites.json` wp_seouljournal `enabled:false`, `daily_publication_floor.py` newsroom 필터에 enabled 반영(검증: newsroom=['koreanews365.com'], wordpress=25, blogger=33). theseouljournal.blogspot.com(Blogspot 33 중 15번)은 유지.
- GSC: WP 27/27 + Blogspot 33/33 허정윤 계정 인증 소유자 확인(docs/GSC_REGISTRATION_CHECK_2026-10-05.md).
- 신규 `.github/workflows/blogger-33-daily-github.yml`: 06:23 KST + 13:41 KST 재시도, PC 불필요. run key `blogger33-daily-<KST날짜>`는 VPS 타이머와 동일 → 마커 기반으로 같은 날 이중 발행 방지.
- WP 25 + 신문사는 기존 `daily-publication-floor.yml`(GitHub schedule 11,29,47분)이 담당.
- 미검증: 새 워크플로 실제 실행 결과, 예약 실행 첫 관측.
- 9차 시험 실행(ktrip365 1곳, run 2회): **GitHub 단독 글쓰기는 아직 품질게이트 통과 못 함.** 원인: ①`/etc/korea365/free-writer.json`(서버 보관 무료 Gemini 키)이 VPS에만 있음 ②GitHub 시크릿 GEMINI_API_KEY로는 모든 Gemini 모델이 HTTP 400 ③Groq/OpenRouter 시도 흔적 없이 로컬 Qwen까지 내려가 "too short(813)" / "language mismatch" 게이트 차단 → 발행 안 됨(날조·저품질 방지 게이트는 정상 작동). 반영: language mismatch도 3회 재시도(커밋 후). 다음: Gemini 400 원인(키/요청형식) 진단, VPS free-writer 키를 GitHub 시크릿으로 이관 여부는 Chairman 승인(키 이동). 그 전까지 Blogspot 실발행은 VPS 타이머가 담당, GitHub 워크플로는 이중발행 방지 마커 덕에 백업.
- 9차 정정/진척 (10/5 09:50 KST): 위 "GitHub 단독 불가" 진단은 일부 틀림. 실제 원인 = ①GitHub의 GEMINI_API_KEY 시크릿이 사실상 무효(길이 1) — 단 글은 `groq:openai/gpt-oss-120b`(무료)가 정상 생성 ②영어 글에 한글이 섞인 건 내 프롬프트가 영어 글에도 "(Korean: 핵심 요약)"을 넣어서였음 → `rules_for(language)`로 언어별 분리 ③발행 후 검증이 Blogger의 HTTP 429(공유 IP 제한)에 걸려 verification_failed → 재시도+API LIVE 확인으로 보강.
- 결과: ktrip365 GitHub 시험 발행 성공(https://k-trip365.blogspot.com/2026/10/how-to-spend-five-perfect-days.html — h2 10개, Pexels 이미지, FAQ·Before you decide 포함).
- Chairman 지시: Blogspot 33 = **오전 1회 + 오후 1회, 매일 랜덤 시각** → blogger-33-daily-github.yml 개편: 30분 틱 + 날짜 시드 랜덤 목표시각(AM 07:05–11:55, PM 14:05–20:55 KST, 정각 회피), 키 `blogger33-daily-<날짜>`(AM, VPS 타이머와 동일 키) / `-pm`(PM). 하루 33×2=66편.
- 미검증: 33개 전체 실행 결과, 무료 쿼터(Groq 등)가 하루 66편을 감당하는지, VPS 타이머가 같은 날 AM을 먼저 쓰는 경우의 동작(마커로 스킵되도록 설계됨).

## 10차 (2026-10-05 11:00 KST) — 글쓰기·이미지 안정화 (WP 25 · 신문사 1 · Blogspot 33 공통)
Chairman 지시: 무료 Gemini 2–3개 + Groq 등 폴백, 글쓰기·이미지 안정.
- 실측(writer-image-health run): Gemini 키 전부 사용불가(GEMINI_API_KEY 길이 1, _2/_3 미설정) / Groq 정상(gpt-oss-120b, gpt-oss-20b, qwen3.8-27b) / OpenRouter 무료모델 다수 정상(일부 429) / Cerebras 키 401(무효) / 이미지: Pexels·Pixabay 정상, Wikimedia 무매칭 잦음, Pollinations 간헐.
- 코드(`scripts/economy_text.py`, 모든 글쓰기 경로 공통): Gemini 키 3개(`GEMINI_API_KEY`,`_2`,`_3`, 길이 20 미만은 무효 취급) × 5개 모델, 죽은 키/모델(400/401/403/404)은 해당 프로세스에서 재시도 안 함, 429는 15분 쿨다운, Groq·OpenRouter·Cerebras는 모델 목록 순회 + 공급자가 현재 무료로 제공하는 모델 자동 탐색. 11개 워크플로에 GEMINI_API_KEY_2/_3 전달 추가. 테스트 11 통과.
- 이미지: `blogger_free_image.pick_image(query, alternates=[theme])` — Pexels→Pixabay→Wikimedia→Pollinations, 구체 질의 후 주제 질의로 완화. WP: `replicate_image_provider.generate_image_url`가 유료 토큰 없을 때/실패 시 무료 폴백 사용(뉴스룸은 실사 대신 AI 일러스트만). Blogger GitHub 워크플로는 `GH_ASSET_TOKEN || github.token`으로 Pixabay/AI 이미지를 repo에 영구 호스팅.
- 일일 점검: `.github/workflows/writer-image-health.yml` (05:17 KST, 읽기전용).
- 사용자 조치 필요: ①Gemini 무료 키 2–3개 발급(서로 다른 Google Cloud 프로젝트)해 GitHub 시크릿 GEMINI_API_KEY/_2/_3 등록 ②Cerebras 키 재발급. "Grok(xAI)"은 무료 API 없음 → 전면 무료 원칙상 Groq로 해석, Grok 유료 사용은 승인 필요.
- 미검증: 33개 전체 일일 실행, WP 25·신문사 실발행에서 새 폴백 동작.

## 10차 후속 (10/5 12:00 KST) — 실측 결과와 수정
- Blogspot 33 전체 AM 재실행(run 37253651199): published 6 / existing 20 / failed 5 / verification_failed 2 (429). 실패 원인: 글이 짧음(716–1445), 모델이 빈/비JSON 응답. → 길이·JSON 피드백 힌트 재시도 4회, API LIVE 검증 수용. 남은 블로그는 30분 틱에서 자동 재시도(첫 예약 틱 실행은 아직 미관측).
- **WP 25 근본원인 2건 발견·수정**: ①`automation_hub_sites.json` 전 WP 사이트가 image_mode=none/image_max=0(모델 기본값) → 모든 WP 글이 이미지 0장 + SEO 점수 하락 → `skip_low_seo`로 발행 실패(22개 사이트가 약 131시간 무발행). 25개 블로그에 `image_mode=free_stock_ai, image_max=1`, 신문사 image_max=1 설정. ②WP 워크플로 로컬 Qwen 3B 폴백 비활성(품질게이트 미달·15분 낭비).
- 검증: koreacrypto365 시험 발행 성공(이미지 Pexels 1장, SEO 79) https://koreacrypto365.com/legislative-review-of-south-korea-travel-rule-elimination-for-digital-asset-compliance/ — 직전엔 4회 연속 skip_low_seo.
- Gemini: repo 수준 GEMINI_API_KEY는 정상(4개 모델 OK), `blogger` 환경의 GEMINI_API_KEY가 1글자 값으로 덮어써서 Blogger 워크플로에서만 무효. 조치: Settings→Environments→blogger 에서 그 시크릿 삭제(Chairman) + GEMINI_API_KEY_2/_3 추가.
- 미검증: 나머지 WP 24곳 실발행/이미지, 예약(schedule) 틱 정상 동작(Blogger 워크플로), 하루 한도.

## 11차 (2026-10-05 17:50 KST) — Gemini 키 복구 · 9/21 비공개 전환 · 제목 반복 정리
- Gemini: Chairman이 `blogger` 환경의 1글자 GEMINI_API_KEY를 삭제하고 GEMINI_API_KEY/_2/_3 등록. writer-image-health run 37269033107: 3키 × 5모델 전부 OK, Groq(gpt-oss-120b/20b, qwen3.8-27b) OK, Cerebras 401(키 재발급 필요, 선택), OpenRouter 일부 OK, Pexels OK. PM 슬롯(run 37269286777)은 Gemini(3.1-flash-lite/3.5-flash)로 작성 확인.
- Blogspot 오늘(10/5) LIVE 66편(33블로그 × AM/PM) 확인(API). PM run의 verification_failed 23건은 공개페이지 429로 인한 오표시 — 게시 자체는 LIVE. `publish_blogger_33_now.py`가 삽입 응답 status/API status를 함께 보도록 수정.
- 예약 틱: schedule 이벤트 run 최초 관측 2026-10-05 06:55Z(15:55 KST) success → Blogger 워크플로 cron 정상.
- Chairman 지시로 9/21자 Blogspot 글 33편(블로그당 1편) **삭제가 아니라 초안 전환**(`scripts/blogger_unpublish_by_date.py`, `.github/workflows/blogger-unpublish-by-date.yml`; 1차 31 + 재실행 2). 영구 삭제는 Chairman이 Blogger에서 직접 수행(정책: 영구삭제 금지).
- 검색 설명(meta description): Blogger API는 값 입력 미지원 → 생성 시 "붙여넣기용" 문구만 기록됨. 현재 게시글에는 미입력 상태. 해결안(브라우저 자동 입력)은 Chairman 결정 대기.
- 제목 반복 감사: WP+Blogspot 59곳 1,507편. 동일 제목 2건(khealth365) + 틀 반복("Before You Try… Read This First" 26, "The Real Cost of…" 21 등). 원인: 과거 `retitle_all_posts.py`(템플릿 30개 풀 일괄 교체). 조치: ①`scripts/retitle_repeated.py`+`retitle-repeated.yml`(AI 고유 제목, 사이트별 가장 오래된 1편 유지, 제목만 변경) 실행 — 1차 268 + 2차 54 반영, 접속실패 사이트는 재시도 로직 추가 후 재실행 ②`retitle_all_posts.py`/`cleanup_ai_tells.py`는 ALLOW_TEMPLATE_RETITLE=1 없이는 실행 차단.
- 미검증: 3차 재실행 후 잔여 flagged 수, 새 제목의 SEO 점수 영향(Rank Math), Cerebras 키, 검색 설명 처리 방식.

## 2026-10-06 KST — 15차: 제목 반복·중복 이미지 감사/수정/재발방지 (task: claude-title-image-dedup-2026-10-06)
- 감사(run 37333118372, 읽기 전용, WP 25 + Blogspot 33 = 1,511글): 제목 내 단어 반복 59, 키워드 괄호 접미 "(…)" 8, 사이트 간 동일 제목 2, 근접 중복 2; 같은 사진 25그룹/65글(최대 1장이 10개 사이트 11글에 재사용 — Pexels 39488322).
- 수정 적용: 제목 61건 재작성(run 37335883566, 뉴스룸 3곳 제외, 슬러그/본문 불변), 중복 이미지 40글에서 제거·가장 오래된 글 1곳만 유지(run 37335886776, 40/40 updated, 백업 artifacts/dup_image_backups).
- 재감사(run 37338385862): 이미지 중복 그룹 25→0, 동일/근접 중복 제목 0, 괄호 반복 0, 제목 내 단어 반복 59→18(뉴스룸 헤드라인 7 의도적 제외, step-by-step 오탐 4, 실제 잔여 3: wp_korea365#1967, wp_studyinkorea#3017 등 → retitle 재실행 대상).
- 재발방지: `automation_hub/repetition_guard.title_self_issues`(제목 내 단어/구 반복·"(키워드)" 접미·정형 꼬리 차단)를 `title_cliches`·`repetition_issues`에 연결(autopost_mega/original_writer/blogger_rewriter/queue_blogger_rewrite 경로 모두 적용); `blogger_free_image.pick_image`가 33개 블로그에서 이미 쓴 Pexels ID를 제외; retitle는 근접중복/교차사이트중복/발명된 숫자 거부. 테스트 `tests/test_title_repeat_guard.py` 8건 통과.
- 사전 존재 실패(내 변경 무관): tests/test_editorial_title_gate.py::live_wp_path(AI_TEXT_PROVIDER openai 기대), tests/test_blogger_33_portfolio.py::six_new_cards.
- 폴백 증거(run 37335902021): 글쓰기 gemini(키3개 중 다수 OK, 3.5-flash 429/503)·groq·openrouter(:free) 사용 가능, cerebras 401(키 재발급 필요); 이미지 pexels·pixabay OK, wikimedia 무매치, pollinations 간헐.
- 스케줄 증거: 10/05 실제 발행 WP 5/25곳, Blogspot 13/33곳 — 설계(일 2~3회/사이트) 미달. 원인 추정: GitHub cron 지연(floor 24h 2회). 미검증/미수정.
- 미해결: WP 글 상당수가 대표이미지 없음(featured_media=0; khealth 323중 268 이미지 無) — 정책 확인 필요.

## 2026-10-06 KST — 16차: Health 2 + 쇼핑 일일 영상 워크플로 신설 (task: claude-health-shopping-video-2026-10-06)
- 결정(Chairman): 언어 Shorts 매일 1건(cron `17 11 * * *`로 변경), Health USA/Japan = 시니어 건강상식·건강기능식품 설명(3~5분, 사진+짧은 영상+자막), 쇼핑 Seoul_Jisoo1 = 영어, 한국 호텔·Booking·여행팁 + 링크.
- 구현: `scripts/channel_long_video.py`(대본 free LLM chain→Edge TTS→Pexels/Pixabay→ffmpeg 자막 번인→썸네일→업로드), `config/senior_health_topics.json`(50주제 일일 로테이션), `config/korea_travel_catalog.json`(실존 호텔/가이드 11주제, 가격·평점 금지), `.github/workflows/youtube-health-shopping-daily.yml`(크론 USA 12:37·JP 14:23·쇼핑 18:47 KST, 비정시 분).
- 안전장치: 업로드 전 `channels.list(mine)` = 잠금 UC ID 일치 필수, KST 하루 1건 가드(채널 업로드 목록), 건강 대본 금지어/용량(mg) 게이트 + 면책 장면 자동 추가, 쇼핑 가격/별점 금지 게이트, 업로드 후 채널·공개상태 검증(fail closed).
- 증거: 시험 제작 4건 성공(USA 225s, JP 252s, 쇼핑 212s·232s, 1280x720 자막 번인 프레임 확인); preflight-only 3건 모두 `PREFLIGHT_OK`(3채널 정확 UC ID + 쓰기 권한 확인 — 10/01 403 상태 해소). 테스트 tests/test_channel_long_video.py 7건 통과.
- 미검증: 실제 공개 업로드 1회(예약 실행 후 확인), 제목/썸네일 품질 반복, 어필리에이트 ID(BOOKING_AID/AGODA_CID/KLOOK_AID) 미설정(설정 시 링크에 자동 부착), 쇼핑 주제 11개뿐(2주 후 반복).

## 2026-10-06 KST — 17차: 전 사이트(WP 25 + Blogspot 33 + 신문사) 첫 문장 반복·무이미지 감사 및 수정 (task: claude-fullsite-openings-images-2026-10-06)
- 감사(`scripts/audit_openings_v3.py`, 읽기전용): 59개 사이트/1,533글. 이미지 없는 글 ≈1,046건(WP 대부분, Blogspot 대부분), 같은 첫 문장 6그룹/18글, 첫 5단어 동일(≥3) 21그룹/131글.
- 이미지(`scripts/add_missing_images_v3.py`): LLM이 제목→영어 검색어, Pexels→Pixabay 무료 사진, 사진 ID 중복 금지. WP=미디어 업로드+대표이미지(featured_media), Blogger=본문 상단 figure+출처 캡션. 결과 1,043건 updated / 2건 민감주제 제외 / 1건 오류(422). 재감사: 이미지 없는 글 3건만 남음(wp_sis·wp_koreanews·blogger_kinsurance365 각 1).
- 첫 문장(`scripts/fix_repeated_openings_v3.py`): 첫 문장만 재작성(같은 언어, 새 숫자 금지, 앞 3단어 중복 금지), 그룹당 1건 유지. 24건 updated, 8건 문장 위치 못 찾아 미수정(제목+본문 합쳐진 케이스). 백업 artifacts/opening_backups. 재감사: 동일 첫 문장 2그룹/10글, 첫 5단어 동일 13그룹/100글로 감소.
- 의도적으로 미수정(보고 대상): ① wp_koreanews "…조선일보/동아일보 보도에 따르면" 출처 표기 시작문(출처 명시 의무) ② wp_khealth365의 "안녕하세요 20년 임상 경력 내과 전문의 ○○○입니다" 류 가상 의사/기자 페르소나(허위 자격 — YMYL·애드센스 리스크, 삭제/비공개는 Chairman 결정) ③ wp_koreanews의 AF Themes/"In the Dynamic World of WordPress" 주제 이탈 글 ≈10건.
- 미검증: 라이브 페이지에서 이미지가 실제로 보이는지(샌드박스는 사이트 직접 접속 불가, 재감사의 이미지 개수로만 확인), 중복 이미지 재감사(진행 중), 이미지-주제 적합성 표본 검사 필요.
- 17차 추가 검증(2026-10-06): 프로브 실행(37416299823)으로 WP 4개 사이트 샘플 글의 REST 대표이미지·미디어 URL(200)·페이지 og:image가 새 사진으로 노출됨을 확인. 중복 이미지 재감사(37416009482): 중복 그룹 3개/7글(Pexels 7673904 ×3, 144429 ×2, 18495176 ×2) 잔존, 제목 내 반복 단어 19건 잔존 — 다음 정리 대상. v2 감사의 "이미지 없음" 수치(WP embed 기반)는 대량 조회 시 누락이 있어 신뢰하지 않음(v3의 featured_media ID 기준이 정확).
- 17차 결정(Chairman 2026-10-06 14:07): K-Health365 가짜 의사 페르소나 글은 그대로 둠(수정·비공개 안 함). 주제 이탈 글(AF Themes 테마 홍보 본문 + 외부 헤드라인 제목) wp_koreanews 10건(3822,3821,3820,3819,3818,3817,3816,3815,3814,100)을 private로 전환(삭제 아님, 복구 가능, 백업 artifacts/offtopic_backups, 실행 37417223576, 도구 scripts/private_offtopic_v3.py). 새 글로 다시 쓰지 않은 이유: 근거 없는 뉴스 본문 작성은 날조 금지 원칙 위반. WP 25개 전체 스캔에서 같은 패턴은 이 10건뿐.
- 17차 마무리(2026-10-06 오후): ① 제목 반복 단어 19건 중 실제 수정은 2건(wp_studyinkorea 3017, wp_korea365 1967 — 제목만 수정, 슬러그 불변). 나머지는 "Step-by-Step" 관용구(오탐; 가드에서 X-by-X를 한 단어로 처리하도록 수정, 테스트 8건 통과)와 koreanews 속보 제목의 자연스러운 반복어(신문사 제목 재작성 금지 원칙·날조 금지로 유지). ② 중복 이미지 3그룹: Blogger 3건에서 중복 사진 제거 후 새 사진 3건 재삽입(1건은 이미 제거되어 있어 건너뜀; blogger_kworld365 2466803557709945664). ③ 이미지 적합성 표본 150건 육안 점검 결과 약 15~20%가 주제·장소 불일치(외국 도시/국기, 엉뚱한 영양제 등) → 엄격 기준(alt 단어 50% 이상 일치 + 외국 지명 키워드 차단) 도입(scripts/add_missing_images_v3.py `alt_ok`), 전수 재검사: Pexels 496건 중 405건 교체(그중 대부분은 alt 비어 있어 검증 불가였던 사진), Pixabay 547건 중 214건 교체(태그 기준), 실패 0. 로그 data/add_images_log_2026-10-06.json, 실행 37417726485 / 37421328380. WP 구 미디어는 라이브러리에 남아 있음(삭제 안 함).

## 2026-10-06 KST — 18차: VPS → GitHub 이전 검토 (Chairman 질문: "VPS 꼭 필요한가, GitHub/무료로 옮길 수 있나")
- 실측(워크플로 `vps-inventory.yml`, 실행 37425585836, 이름·용량만 조회, 비밀값 미조회): 실행 서비스 = control center(control/blog/sns.korea365.org), n8n(docker), ollama(docker), operations worker, WP publisher, YouTube worker, lpc-console + noVNC/x11vnc/xvfb(원격 로그인용). 타이머 = blogger33(일 단위 동적 타이머), daily-52-plan, free-article-supplier, playlist-v3, account-schedule, publication-evidence, channel-metrics, youtube-scheduler, youtube-calendar-roll. 디스크 55/96GB, /opt/korea365 12GB(과거 영상 산출물·백업이 대부분). /etc/korea365에 런타임 비밀 파일 10여 개(값은 조회 안 함).
- 결정 대기: Chairman 승인 후 단계적 이전(1 발행·지표 타이머 → 2 YouTube 큐 → 3 대시보드 정적화/무료 호스팅 → 4 VPS 종료). VPS 만료 2026-11-06, 자동 갱신 켜짐. 이중 발행 방지를 위해 병행 기간에는 VPS 타이머를 먼저 끄지 않음.

## 2026-10-06 KST — 19차: 발행글 품질 스캔 + 검색 기반 리라이트 (task: claude-quality-research-rewrite-2026-10-06)
- 스캔(`scripts/quality_scan_v3.py`): 클리셰·출처·수치·h2·게이트 점수. 약한 비뉴스 글 146건 추출(data/rewrite_candidates_2026-10-06.json). 자동 검색(DDG 차단·Bing 부정확)은 품질 미달 → Claude WebSearch/WebFetch 서브에이전트 10개로 대체(배치 data/rewrites/batch_NN.json).
- 서브에이전트가 글당 2개 이상 실제 열람 출처로 900~1,300단어 영어/한국어 글 작성(출처 목록 포함, 수치는 열람 문서에서만). 출처 확보 못한 15건은 `.skip`(날조 방지): wp_kcrypto365-2283, wp_kieca-1215/1211, wp_koreawedding-148, wp_jobkorea365-1206, wp_ktrip365-4768, wp_kworld365-899/897/893, wp_medicaltour-976/977, blogger_kstudy365-8050375274498781344/6458245838839175285 등.
- 결정론 검증+적용(`scripts/apply_rewrites_v3.py`, `apply-rewrites-v3.yml`): h2≥4, 길이, 외부 출처 링크≥2, 마지막 h2=Sources, 클리셰/1인칭/페르소나/img/h1 금지, 한국 관련성. 133건 중 131건 통과, blogger_ktech365-582239826443398072(Matter 표준, 한국 무관)는 제외·파일 삭제. 기존 첫 이미지(figure)는 유지, 구 본문 백업 artifacts/rewrite_backups(실행 37440652454 아티팩트).
- 증거: 실행 37440652454 성공 — 131건 전부 `rewritten`(HTTP OK), 실패 0.
- 미검증/주의: 일부 글은 출처가 Wikipedia·2차 사이트(SeoulStart, ChemLinked 등) 의존 — 본문에 "공식 기관 확인" 안내 포함. 정부 사이트(HiKorea 등) 다수 접속 차단으로 1차 출처 부족. 적용 후 품질 재스캔(quality-scan-v3) 결과 확인 필요. 라이브 페이지 렌더링 직접 확인 안 함.
- 후속 후보: 점수 70~80 중 출처 없는 글, WP 반복 소제목(FAQ/Key takeaways) 템플릿, 스킵 15건(1차 출처 확보 시).

## 2026-10-06 KST — 20차: VPS→GitHub 이전 점검 (task: claude-vps-migration-audit-2026-10-06)
- 읽기전용 점검 + draft 카나리 2회 + 발행량 프로브(`probe-publish-counts.yml`, 실행 성공).
- 판정: **이전은 아직 미완료. VPS는 계속 엔진으로 남아 있음.** 근거: push마다 "Deploy to VPS"가 `waiting_for_video`로 지연/실패(VPS 정상 동작, 배포만 보류). 이전 커밋(huh0303-cmyk, 16:14~16:27 KST)은 WP 네이티브 발행기(`LONDON_VPS_FREE`) + 카나리 2개 + 복구키 워크플로 추가 단계.
- 카나리 결과: ① WP 네이티브(37445725004) 성공 — k-trip365.com에 draft(?p=4788) 생성, Gemini 429/503 후 flash-lite 폴백, SEO 69(<70)·본문 3.7k자(얇음). ② 4-agent(37445728324) 실패 — push 트리거 때는 site_id 입력이 비어 "Validate target"에서 즉시 실패(37428809642), dispatch 시에는 Agent2에서 "WordPress category must be selected" 실패(카테고리 입력 필수인데 기본 공란). 테스트 draft는 k-trip365 1건(삭제 안 함, 비공개 초안).
- 발행량(프로브): WP 공개 글 사이트 수 10/03=1, 10/04=2, 10/05=5, 10/06=6 (목표 25/일); Blogger 33곳은 10/05=33, 10/04=33, 10/03=29. WP는 GitHub floor 영수증 수와 정확히 일치 → VPS WP 발행기가 사실상 발행하지 않음. floor 마지막 실행(18:25 KST) 시점 슬롯 도래했으나 미발행 DUE 19곳; 원인 = floor가 실행당 최대 2곳 dispatch + GitHub cron이 하루 ~3회만 실행(시간당 설정 무시).
- 조치(작은 변경): floor `--max-dispatch` 2→8 (daily-publication-floor.yml). 미검증: 다음 예약 실행 시 실제 증가 여부.
- 미해결/권고: WP 일 25건은 GitHub cron 불안정으로 구조적으로 미달 가능 → 외부 트리거(무료 cron 서비스로 workflow_dispatch 호출) 또는 하루 1회 전체 matrix dispatch 필요; 자동글 품질(SEO<70 초안·얇은 본문)은 애드센스 기준 미달 → 4-agent 품질 게이트(≥70) 안정화 후 활성화; youtube-health-shopping-daily는 예약 실행 기록 없음(수동만) — 11시 이후 자연 실행 확인 필요; 4-agent budget guard가 "$80/월" 가상 비용을 기록(유료 금지 원칙 확인 필요).
- 20차 추가 (2026-10-06 19:40~19:42 KST, Chairman 지시 "로그인돼 있으니 글 써줘"): Claude in Chrome으로 티스토리 한국보험정보(k-insight-vietnam) 2편 공개 발행 — id 48 「보험금 청구 5단계…」(카테고리 정부 지원 의료비·청구, 출처 KB손해보험·DB손해보험), id 49 「한글날 사흘 주말 해외여행 전, 여행자보험…」(핫키워드, 카테고리 자동차·화재·생활보험 비교, 출처 재경일보·dallyeok·DB손해보험). 확인: manage/posts.json visibility=PUBLIC, RSS 반영. 직전 이 블로그 마지막 발행은 09-29(id 47) → 티스토리 자동 발행(로컬 registrar 단계)이 9/29 이후 사실상 중단. 티스토리 워크플로의 "success"는 초안 생성·시트 대기열 등록까지이며 공개 발행 증거가 아님(정정). 미실시: 나머지 티스토리 4곳, 네이버 3곳.

## 2026-10-06 KST — 21차: 이미지 필수 + 무료 폴백 체인 (Chairman 지시: "이미지 빠졌을 때 폴백 1·2·3 모두 무료로 반드시 넣어라")
- 신규 `scripts/image_guarantee.py::ensure_image()` — 절대 None 반환 안 함. 순서: ① Pexels ② Pixabay ③ Wikimedia(Commons CC0/PD) [blogger_free_image.pick_image: 관련성 검사·사진ID 중복 금지] ④ Openverse(CC0/PDM, 키 불필요) ⑤ Pollinations 무료 AI ⑥ 주제·카테고리 문구를 담은 생성 카드(Pillow+Noto CJK, 실패 불가). 유료 API 미사용.
- 적용: 티스토리 `tistory_writer.py`(이미지 없으면 MEDIA_REQUIRED로 막던 것 → 체인 실행), Blogger `publish_blogger_33_now.py`(이미지 단계 실패 시 체인), WP `autopost_mega.py`(기존 "이미지 없이 발행" → 체인; 카드는 WP 미디어로 업로드). 카드 영구보관용 `stable_image_hosting.host_bytes()` 추가. 테스트 `tests/test_image_guarantee.py` 3건 통과.
- 사고 기록: 오늘 Chrome으로 직접 올린 티스토리 2글(id 48·49)이 처음엔 ① 이미지 없음 ② 본문 비어 있음(에디터 setContent 후 `editor.save()` 누락)으로 공개됐고, 19:5x에 본문+이미지 재발행하여 본문 1.5k자·h2 7~8·이미지 1 확인(fetch /48,/49). 교훈: 수동 발행 후 공개 URL 본문 길이·이미지 수 검증 필수.
- 미검증: 3개 경로의 실제 예약 실행에서 폴백 동작(로컬 단위테스트만), Actions 러너 CJK 폰트 존재(없으면 카드 글자 깨짐 — 필요 시 fonts-noto-cjk 설치 단계 추가).

## 22. 한국생활지원정보 Blogspot 한글 전환 (2026-10-06)
- 원인: Blogger 프롬프트가 영어 위주(언어 규칙이 영어 단어수·Latin-only만 안내)라 ko 사이트(korea_life_support365)에서 영어 글 4건(10/04~10/06) 생성됨.
- 수정: publish_blogger_33_now.py — ko 사이트는 "한국어로만" 명시 규칙 + 한글 비율 검사(미달 시 재시도/폐기), blogspot.theme 오버라이드 지원. content_engine_profiles.json에 해당 사이트 theme을 "한국 생활 정보·검색량 많은 한국 이야기(한국어)"로 확장.
- 기존 영어 4건: data/rewrites/blogger_korea_life_support365-*.html(+ .meta.json 제목·라벨)로 한글 신규 작성(자체 사실 검증 가능한 공식 출처만). apply_rewrites_v3.py가 meta의 title/labels도 반영하도록 확장.
- 검증 전: 적용 워크플로 실행 후 공개 URL 본문 한글 비율로 확인 필요.

## 23. k-health365 하위도메인 확장 검토 + 색인 원인 점검 (2026-10-06 밤)
- k-health365.com 등록기관·네임서버 = Hostinger(RDAP: HOSTINGER operations, NS1/2.DNS-PARKING.COM). 가비아 계정(dns.gabia.com)에는 이 도메인 없음(검색 "보유 도메인이 존재하지 않습니다"). DNS는 hPanel에서 관리.
- hPanel에 CNAME `job` → ghs.google.com (TTL 14400) 추가, 공개 DNS 조회로 반영 확인(Google DNS 응답). Blogger 맞춤도메인 연결(K-Medical Job Center, blog 3205814823967421343)은 화면 멈춤으로 미완 — 보류.
- 확장 보류 사유: 같은 도메인 GSC 색인 1/미색인 947(docs KHEALTH365_INDEX_FINDINGS_*), 28일 노출 0. 색인 안 되는 도메인에 하위도메인을 더 붙이는 건 득이 불분명 → 사용자 결정 대기.
- 확인(오늘): robots/noindex/canonical/사이트맵 정상, 글 323(사이트맵 284 + 리다이렉트 40 제외), Googlebot UA 200. 구 k-health365.blogspot.com은 여전히 공개·자동발행 중(영문+한글 혼재, 13건) → WP와 주제 중복 가능성(미검증).

## 24. k-health365 하위도메인 확장 실행 + GSC 점검 (2026-10-06 22시대, 사용자 승인)
- GSC(sc-domain k-health365.com, 사용자 로그인 크롬): 직접 조치 없음, 보안 문제 없음. 90일 실적 클릭 1·노출 9. 색인 1/미색인 947(페이지 색인 보고서 최종 갱신 9/21): noindex 제외 471=전부 /tag/ 페이지(의도된 것), 크롤링됨-미색인 217=건강 본문(YMYL), 발견됨-미색인 192, 404 57. 사이트맵: sitemap_index 발견 0, post-sitemap.xml(구)은 202. glow/skin 사이트맵 읽힘(9/12).
- Hostinger hPanel DNS에 CNAME 추가(→ghs.google.com, TTL 14400): job, medical, lab, beauty. 공개 DNS(dns.google)로 6개(skin,glow 포함) 모두 ghs.google.com 확인.
- Blogger 맞춤 도메인 저장 완료("설정 업데이트됨"/표시 확인): job→K-Medical Job Center(3205814823967421343), medical→koreamedicaltour365(270775542645307723), lab→K-Health365 연구소(8294304371132383961), beauty→oliveyoungkorea(473506254375374117, HTTPS 상태 '요청되지 않음').
- 미검증: 4개 주소 실제 접속(job은 크롬에서 오류 페이지 — 인증서 발급 대기로 추정). 도메인 리디렉션(구 blogspot→새 주소) 토글은 꺼짐 상태 유지. 광고 코드/ads.txt가 새 주소에서도 나오는지 미확인.
- 주의(실수 기록): beauty 설정 중 '블로그 주소' 대화상자가 먼저 열렸으나 취소해 변경 없음(oliveyoungkorea.blogspot.com 그대로).

## 25. 글 품질 5원칙 박제 + 공식 출처 게이트 (2026-10-06 22시대, 사용자 승인)
- CLAUDE.md·CHARTER §0-1에 5원칙 박제. blogger_adsense_structure.py: 주제별 공식기관 허용 목록(`_OFFICIAL`), 프롬프트에 허용 도메인 주입(홈페이지만), `source_link_issues` 게이트(공식 링크 2개 이상, 딥링크·타 사이트 금지), 깊이·템플릿제목 금지·기준일 규칙. 단위 테스트 9건 통과(로컬).
- 미검증: 실제 Actions에서 무료 모델이 게이트를 통과하는지(통과율이 낮으면 33개 발행이 줄어듦 — 의도된 동작이나 발행량 모니터링 필요). 기존 발행분 보강은 별도.

## 26. k-health365 하위도메인 재확인 (2026-10-06)
- job.k-health365.com: 접속 시 Chrome 오류 페이지 지속. 원인=Blogger HTTPS 사용 여부 '요청되지 않음' → 켬(상태 '알 수 없음', 인증서 발급 대기).
- beauty / medical / lab: 동일하게 HTTPS 꺼져 있어 각각 ON 요청 완료(상태 '알 수 없음').
- 도메인 리디렉션은 4곳 모두 OFF 유지(신규 도메인 정상 로드 확인 전). 서브도메인 사이트맵 GSC 제출 보류.
- 다음: 60분 후 4곳 재확인 → 정상 시 리디렉션 ON, GSC 사이트맵 제출, ads.txt/ca-pub 렌더 확인(27차).
- 미검증: 인증서 발급 완료 여부, 신규 호스트의 광고 코드/ads.txt.

## 27. 티스토리 오늘(2026-10-06) 수동 발행 — 하루 2편(주제 1 + 핫이슈 1) 규칙 (22:3x~23:0x KST)
- Chairman 지시: 티스토리 5·네이버 3 모두 하루 2편 랜덤, 1편은 주제 맞춤·1편은 핫이슈(정치·경제·스포츠·뉴스 탑검색어). 현황: 티스토리 자동 발행은 9/29 이후 정지(워크플로 success=초안/대기열일 뿐), 네이버 오늘 0편.
- 발행(Chrome, 공개, RSS 확인): 한국보험정보 2편(19:40), 한국부동산금융정보 A1(전세 등기부등본)·A2(이번 주 증시 일정·대출금리), 한국생활정보 B1(한글날 KTX/SRT 예매)·B2(국정감사 보는 법).
- 미발행: 한국여행정보 C1(KBO 포스트시즌 지연)은 발행 클릭 시 카카오 캡차 요구 → 캡차는 Claude가 풀지 않음, Chairman 수동 필요. C2(인천공항→서울 이동), 한국건강정보 D1(건강검진 결과표)·D2(65세 이상 독감 무료접종 10/6 시작)는 대기. 네이버 3곳 미착수.
- 초안·카드: data/tistory-manual/2026-10-06.json, assets/generated_cards/tistory-20261006-*.png (원문은 raw URL로 에디터에 주입).
- 핫이슈 출처: 뉴스핌 정치일정(10/6)·증시 전망(10/2), 다음 뉴스 KBO PS 지연, 스페셜타임스 독감 접종. 수치 인용은 보도 기준 표기.
- 후속: 자동 발행 중단 원인(로컬 registrar) 복구 + 슬롯별 trend_mode(핫이슈 1편) 반영 필요 — 미구현.

## 28. k-health365 하위도메인 4곳 재확인 결과 (2026-10-06 23시 KST, 예약작업 trig_01Cdd93o7wco3VYTcTqLnpAT)
- job/medical/lab/beauty.k-health365.com: Chrome에서 HTTPS로 정상 표시. 각 호스트 /ads.txt에 `google.com, pub-3456727916386941, DIRECT, f08c47fec0942fa0` 확인, 홈 HTML에 ca-pub-3456727916386941 포함 확인(4곳 모두 true). Blogger HTTPS 상태 '사용 가능'(job 확인).
- 정정: Blogger '도메인 리디렉션'은 apex(k-health365.com)를 해당 하위도메인으로 넘기는 설정(화면 문구 "k-health365.com부터 job.k-health365.com까지"). 승인된 WordPress 본 도메인과 충돌 위험 → 4곳 모두 OFF 유지(켜지 않음). 옛 blogspot 주소→맞춤 도메인 이동은 맞춤 도메인 설정만으로 자동.
- GSC(sc-domain:k-health365.com) 사이트맵 제출: job·medical·lab·beauty `/sitemap.xml` 4건. 직후 상태: beauty 성공(5), 나머지 3건 '가져올 수 없음'(제출 직후 표시; job sitemap.xml은 브라우저에서 12 URL 정상 응답 확인). 재확인 필요.
- 관찰: job에 같은 제목의 중복 글 URL(understanding-pathway-to-becoming 와 _0934617816) 존재 — 중복 발행 점검 필요.
- 미검증: GSC 3건의 최종 읽기 성공 여부, 색인 반영.

## 29차 (2026-10-07 07:00~07:20 KST, Chairman 지시: 티스토리 마무리 + 네이버 글)
- 티스토리 8편 공개 발행 완료(RSS 확인): 부동산금융 2·보험 2·생활 2·건강정보 2(독감접종·검진결과표)·여행 2(KBO·인천공항). 여행정보는 카카오 캡차를 Chairman이 2회 직접 풀어 발행(Claude는 캡차 미해결).
- 네이버 3곳: Claude in Chrome이 blog.naver.com을 "safety restrictions"로 차단 → 직접 발행 불가. 대신 초안 6편 작성(`data/naver-drafts/2026-10-07/`, ALL_PASTE_READY.md), 발행은 Chairman 수동 붙여넣기. 상태 DRAFT_READY_MANUAL_PASTE (PUBLISHED_VERIFIED 아님, 공개 URL 미검증).
- 초안 주의: n3-2 누리호 5차 발사(10/7 12:23)는 발사 전 기준 → 결과 나오면 수정; n2-1 혈압 출처가 2017·2022 기사라 수치 기준 미기재; n1-2 청년미래적금 수치는 언론 보도 기준(공식 확인 못함); fsc/kinfa/mohw/mfds 홈페이지는 접속 차단으로 미확인.
- 자동화 현황: 티스토리·네이버 공개 발행은 로컬 PC의 Playwright 로그인 세션 러너(`tistory_local_runner.py`, `naver_blog_local_runner.py`)에 의존. 9/29 이후 티스토리 로컬 registrar 중단(PC 가동·스케줄 필요). 네이버는 10/1 1건 PUBLISHED_VERIFIED 이후 중단. 미구현: 하루 2편(주제+핫이슈) trend_mode, 로컬 러너 상시 구동 또는 VPS 이전.
- (29차 추가, 07:11) Chairman 지시: 네이버 부의정석 카테고리를 2개로 축소 — ①「부의정석」(블로그 본 주제) ②「최신 핫이슈(어제·오늘)」. 현재 카테고리: 국가 정책-돈의흐름(108)·글로벌 기업 분석(84)·국제경제 금융(10)·취업·채용·이직 정보. admin.blog.naver.com도 Claude in Chrome 차단 → Claude 직접 변경 불가, Chairman 수동 변경 필요. 글 이동 후 빈 카테고리만 삭제(글 삭제 금지). 다른 네이버 2곳·티스토리 5곳도 동일 2분류 구조로 통일 필요(미실시).

## 30차 (2026-10-07 07:15~07:50 KST) 네이버 3블로그 1주일치(10/8~10/14) 21편
- Chairman 지시: "3개 블로그 1주일치 써서 예약발행까지, 랜덤". 네이버는 Chrome·내장 브라우저 모두 정책상 차단 → Claude 직접 예약 불가. 초안 21편(`data/naver-drafts/week-2026-10-08/`) + 랜덤 예약 시각(10분 단위·정각 회피·19:10~21:30) + 대표 카드 21장(`assets/naver/week-2026-10-08/`) 작성. 상태 DRAFT_READY_MANUAL_PASTE(발행·예약 미검증).
- 공식 출처 접근 제한(복지로·정부24·홈택스·질병관리청 상세·금감원 등)으로 일부 글은 확인 가능한 사실만 사용, 수치·기한 생략. 일부 글 출처가 구버전(건강iN 2016~2023 등) — 각 글에 발행연도·재확인 문구 포함. 링크 도메인 일부가 `blogger_adsense_structure.py` _OFFICIAL 목록 밖(네이버용 게이트 아님).
- 미구현: 핫이슈 글(블로그당 1편/일)은 당일 아침 별도 작성 필요. 카드는 글자 위주 단순형(사진 없음).

## 31차 (2026-10-07 07:40~08:20 KST) 티스토리 5곳 1주일치(10/8~14) 35편
- 작성 완료: `data/tistory-week/{blog}-2026-10-DD.json` 35편(블로그당 7), 랜덤 예약 시각 `data/tistory-week/SCHEDULE.json`(전부 status=PENDING), 카드 `assets/generated_cards/tistory-week-*.png`, 푸시 완료(commit 053ac28).
- 발행/예약: 0건 완료. k-vietnam 10/08(전세 보증금 임차권등기명령) 편을 새 탭에 채우고 카테고리(전월세·임대차)·태그 입력, 발행창까지 열었으나 사용 한도(5시간 창 99%, 11:10 KST 재설정)로 중단. 해당 탭은 미발행 상태로 열려 있음(공개 발행/예약 미클릭).
- 예약 UI 메모: 새 탭이 아니면 백그라운드 탭이 멈춤; 카테고리 드롭다운은 2번 클릭 토글 주의; 해상도 1014폭에서 카테고리 (150,132), 항목 y=182/212/242/272; 태그는 ref '태그입력'에 쉼표 구분 입력; 발행창 '공개 | 공개(보호) | 비공개', 발행일 '현재 | 예약' (예약 선택 UI는 미확인).
- 글 품질 메모: 공식 사이트 접근 제한으로 수치 생략·"확인 못함" 문구 포함 글 다수; 건강 4편(10/8~11)에 "질문. 확인 못 한 내용은…" 문구 잔존 → 발행 전 확인. 
- 다음: 11:10 KST 이후 재개 — 블로그별 7편 예약 발행(SCHEDULE.json 시각), RSS/관리목록으로 검증, 캡차는 Chairman.

## 32차 (2026-10-07) Tistory 35편 예약발행 진행
- 예약 확인(관리목록 `[예약]` 텍스트): k-vietnam 7/7, k-insight-vietnam 7/7, k-healthcare 7/7, huh0303 7/7 = 28/35.
- k-trip365 7편(10/08~10/14, 카테고리 없음): 10/08 16:48 발행 클릭 시 카카오 DKAPTCHA 노출 → 캡차는 자동 통과 금지, 사용자 풀이 대기. 미확인.
- 도구: data/tistory-week/run.js (본문·제목·카테고리·공개·예약토글 세팅). 날짜/시/분은 UI 클릭, 탭마다 프레임 크기 상이(1386x832/1172x810/736x768) → 스크린샷으로 좌표 확인.
- SCHEDULE.json 상태값은 아직 PENDING 그대로(미갱신).

## 2026-12-22 koreainsurance365 샘플 글 (게시 안 함)
- NHIS 외국인 가입·보험료 글 1편을 사람이 확인하는 수준으로 재작성, 게시 화면 미리보기 전달. 문서: https://claude.ai/artifact/CCYLWn2Sh8e8hN5A441D4a
- WordPress에는 게시·수정하지 않음. 게시는 Chairman 확인 후.
- 약한 근거: 2026 평균보험료 약 158,640원은 대학 공지의 학생 보험료 79,320원(50%)에서 역산. 게시 전 NHIS 원문 확인 필요.
- 미리보기의 대표 이미지는 샘플용으로 직접 제작한 것. 자동 발행기의 이미지와 다름.

## 2026-12-22 서울저널 샘플 MP4 (미완성)
- 클라우드 작업공간에서 KTV 영상 서버(hdvod.ktv.go.kr:8080)에 접속 불가. 영상 파일을 받지 못해 MP4를 만들지 못함.
- KTV content_id=765971(제54회 국무회의 대통령 모두발언) 페이지에서 공공누리 표시를 찾지 못함. 2025-07 대통령실의 KTV 개방 발표와 `config/seoul_journal_reusable_video_sources.json`의 항목별 KOGL 1유형 규칙이 충돌하므로 확인 필요.
- Chairman PC의 ~/SeoulJournalStudio, ~/seoul_journal_maker 읽기 권한 요청은 auto mode에서 거부됨. 본인 승인 또는 원본 파일 첨부 대기.

## 2026-12-22 서울저널 샘플 MP4 (완성, 업로드 안 함)
- PC ~/SeoulJournalStudio/jobs/SAMPLE-A(읽기 전용)의 기존 렌더로 46초 샘플 제작: 도입 8.55초 삭제, 1.2배속, 음량 정리, 끝 화면 새로 제작. 채팅으로 전달.
- 원본: NATV 2026-12-10 행안위 인사청문회. 재게시 허가 미확인, 자막 청취 검수 안 함. 게시 전 확인 필요.
- assets/logo_square.png 가 손상되어 열리지 않음.
- 쇼츠1218(~/london-shorts1218)은 PROGRESS.md·USAGE.md 확인: 대기열 한 번에 실행하는 버튼 없음. Wings AI Studio 공개 저장소는 All Rights Reserved(코드 복사 금지).

## 2026-12-22 서울저널 제작판 (단계별 수정 화면)

- 만든 것: https://claude.ai/artifact/RzRD6xpgyf699yc1qgKiAm (비공개). 헤딩·정보띠·자막·끝화면 수정 → db `board/sampleA` 저장. "다시 만들어" 요청 시 이 문서를 읽어 MP4 재렌더.
- 확인한 것: 로컬 브라우저(1100px/390px) 화면 표시·헤딩 반영, 스크립트 오류 없음. 게시 화면에서의 실제 저장은 아직 미확인. MP4 재렌더 연결은 수동(Claude가 읽고 실행).
- 현재 구조: 단계별 별도 AI 에이전트 없음. 쇼츠1218·윙스·뮤즈는 이 샘플 제작에 연결 안 됨. 뮤즈는 PC에 설치·실행 중(2026-12-22 확인).
