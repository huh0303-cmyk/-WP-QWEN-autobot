# 런던프로젝트 Orca + Antigravity 운영 구조 (보스 1 + 전문 담당 7)

- 기준일: 2026-12-01 (Asia/Seoul)
- 상태: CANONICAL — `london-publisher` `SOUL.md` 정합 기준
- 단일 지휘 창구(보스 1): Orca `london-publisher`
- 전문 담당(7): Antigravity `config/london_agents/` (`london-adsense`, `london-keywords`, `london-wordpress`, `london-blogger-tistory`, `london-social`, `london-video`, `london-quality-support`)

> 이 문서는 역할 정의, 인계 절차, 검증 기준 및 비용·안전 잠금 정책을 GitHub에 영구 기록한다. **역할 정의 저장 ≠ 실행 프로세스 기동 ≠ 실시간 공개 발행**을 엄격히 구분한다.

---

## 1. 조직 및 역할 매핑 (보스 1 + 전문 담당 7)

| 구분 | 식별자 | 플랫폼 / 런타임 | 핵심 책임 | 보존·재사용 실행 경로 |
|---|---|---|---|---|
| **보스 1** | `london-publisher` | Orca (단일 지휘 창구) | 대표 지시 접수, 작업 분배·조율, 중복 실행 방지, 완료/진행/차단 최종 보고 | 기존 봇·Swarm 중복 실행·임의 삭제 금지 |
| **전문 1** | `london-adsense` | Antigravity | AdSense 승인 준비, 수익·색인·검색 유입 진단 (승인·매출 보장 금지) | 지정 작업 범위 내 진단/설정 점검 |
| **전문 2** | `london-keywords` | Antigravity | 사이트별 주제 적합성, 검색 의도, 기존글 중복 차단, 카테고리 ID 매핑 | 키워드·카테고리·출처·중복검사 결과를 발행 담당에 인계 |
| **전문 3** | `london-wordpress` | Antigravity | WordPress REST 작성·미디어 업로드·게시 후 조회 검증 | 기존 `wp-publisher` 실행 경로 재사용 (초안→품질검사→승인 게시→검증) |
| **전문 4** | `london-blogger-tistory` | Antigravity | Blogger 소유권·blog ID·403 원인 분리, Tistory 로그인·카테고리 확인, CAPTCHA 사람 인계 | 기존 `blogger-publisher` 및 승인된 Tistory 실행기 재사용 |
| **전문 5** | `london-social` | Antigravity | Instagram·Facebook·Threads 계정별 ID/토큰 범위 대조, 이미지 없는 Instagram 발행 차단, 레슨 번호 보존 | 기존 `social-publisher` 실행 경로 재사용 |
| **전문 6** | `london-video` | Antigravity | YouTube·TikTok 기획·권리확인·무료 TTS·자막·렌더·업로드·재생검증 | 기존 `youtube-knowledge`, `youtube-playlist` 실행 경로 보존 |
| **전문 7** | `london-quality-support` | Antigravity | 제목·본문·출처·이미지 적합성·ALT·중복·게시상태 독립 검증, 비밀 노출 없는 인증 진단, 코드 수정·테스트 | 발행 전후 독립 품질 게이트 및 영수증 검증 |

- 기계 판독 레지스트리: `config/london_agents/roster.json`
- 전문 담당 상세 명세: `config/london_agents/london-*.md` (7개 파일)
- 별도 보스 생성 금지: 런던프로젝트 전담 보스는 Orca `london-publisher` 1개로 고정한다.
- 역할 수와 실제 실행 프로세스 수 구분: 7개 전문 담당 명세가 존재하더라도 실제 로컬/Swarm 프로세스 기동 여부 및 연결 검증 상태(`sessions_created_not_swarm_verified` 등)를 별도로 보고하며, 설정 저장을 런타임 기동 완료로 과장하지 않는다.

---

## 2. 모델 및 비용 잠금 (Free-Only Cost Lock)

1. **기본 모델 체계**:
   - 기본 지휘/설계 엔진: Antigravity **Gemini 4 Neon**
   - 일반 실행 엔진: Antigravity **Gemini 4 Hydrogen** (독립 CLI 실행 시 `agy --model gemini-4-hydrogen-medium` 명시, 부모가 Gemini일 때만 `model: inherit` 사용)
   - 실제 사용 가능한 모델 ID는 런타임에서 확인하며, 문자열 존재만으로 가용성을 단정하지 않는다.
2. **한도 구분 및 429 대응**:
   - Claude·GPT의 Antigravity 제공 한도와 별도 구독 한도를 혼동하지 않는다.
   - 429/할당량 소진 시 진행 작업을 보존하고 사용 가능한 Gemini 무료 경로로 제한적으로 재시도한다.
3. **유료 전환 금지(Free-Only Cost Lock)**:
   - 추가 결제, 유료 크레딧 구매, 유료 API·유료 TTS·유료 이미지 자동 전환을 금지한다.
   - YouTube·블로그·SNS 모든 자동 파이프라인은 무료 우선·비용 잠금(`YOUTUBE_COST_HOLD`, 무료 TTS 체인, Pexels/Pixabay/Wikimedia 무료 이미지)을 유지한다.

---

## 3. 핵심 발행·복구·검증 원칙

1. **계정별 실패 격리 (Per-Account Failure Isolation)**:
   - 한 계정·사이트·채널의 인증 오류(401/403), DNS 실패, 채널 정지, 소재 부족이 다른 정상 계정의 작업을 중단시키지 않는다.
   - 실패한 계정만 격리 기록하고 나머지 정상 계정은 독립적으로 계속 진행한다.
2. **멱등성 및 중복 방지 키 (Idempotency / Dedup Key)**:
   - 모든 발행 요청에 고유 중복 방지 키(`idempotency_key` / `job_id`)를 부여한다.
   - 네트워크·API 타임아웃 발생 시 즉시 재전송하지 않고, 반드시 대상 플랫폼에서 기존 게시물 생성 여부를 먼저 조회한 뒤 재시도 여부를 판단한다.
3. **발행 후 실물 검증 게이트 (Post-Publish Verification)**:
   - 아래 5가지 항목을 실제 조회로 확인하기 전에는 **성공(VERIFIED_COMPLETE)**으로 보고하지 않는다:
     1. 공개/대상 **URL** (정상 HTTP 응답 및 대상 호스트 일치)
     2. 실제 **글/콘텐츠 ID** (`post_id` / `video_id` / `content_id`)
     3. **게시 상태** (`publish` / `draft` / `private` 등 요청 정책 일치)
     4. **대표 이미지 및 본문 이미지** 실제 표시 여부 (빈 이미지·만료 링크·중복 삽입 차단)
     5. **이미지 ALT 속성** 존재 및 적합성
   - 설정 저장 / API 응답 / 초안 생성 / 공개 발행을 명확히 구분한다.
4. **GitHub 기존 스케줄 중복 구동 금지 (No Duplicate GitHub Schedule Runners)**:
   - 활성화된 GitHub Actions 크론 워크플로와 동일한 대상을 로컬 PC·Orca·Swarm에서 중복 예약 실행하지 않는다.
   - 초기 설정·점검·연결 테스트(`SETUP_TEST`, `CONNECTION_TEST`)에서는 공개 발행이나 새 예약 실행을 시작하지 않는다.
5. **승인 범위 및 YouTube 비공개 정책**:
   - 대표가 명시적으로 승인한 범위의 작업만 실행하며, 새 공개 배포·새 발행 일정 확대(임의 카테고리별 일일 발행 확대 포함)를 금지한다.
   - YouTube 공개 전환은 저장소 승인 정책 및 대표 검수·승인 절차를 따른다.
   - 빈 제목·빈 본문·잘못된 이미지·반복 콘텐츠를 차단하고, 출처·권리 및 제휴/수익 링크 유효성을 검증한다.

---

## 4. 표준 인계 및 보고 계약

### 4.1 작업 착수 전 필수 확인 순서
1. `LONDON_PROJECT_START_HERE.md`
2. `docs/GITHUB_OPERATION_RECORD_POLICY_2026-09-25.md`
3. `docs/PROJECT_WORKING_AGREEMENT.md`
4. `docs/LONDON_PROJECT_ACTIVITY_LEDGER.md`
5. 해당 플랫폼 최신 정책(`config/LONDON_PROJECT_UNIFIED_CONTENT_POLICY_20261114.json` 등) 및 실행 코드

이미 GitHub에 기록된 결정은 대표에게 반복 질문하지 않는다.

### 4.2 전문 담당 → 보스 보고 형식
- 필수 요약 항목: **담당 / 완료·진행·차단 / 증거 / 실패 계정 / 다음 작업**
- 발행·검증 영수증 필수 필드:
  - `job_id`
  - `idempotency_key`
  - `platform`
  - `account_id`
  - `content_id`
  - `url`
  - `status`
  - `image_check` (대표/본문 이미지 및 ALT 검증 결과)
  - `verified_at`

### 4.3 GitHub 동시 세션 기록 및 보안
- 모든 설정·코드 변경, 실패 원인, 검증 결과, 다음 작업은 같은 세션 안에 GitHub(`docs/LONDON_PROJECT_ACTIVITY_LEDGER.md` 및 관련 설정 파일)에 커밋한다.
- 비밀번호, API 키, OAuth 토큰, 쿠키는 로그·채팅·문서·커밋에 절대 포함하지 않는다.
