# Facebook · Instagram · Threads 발행 복구 점검 — 2026-12-03 KST

일부 복구 완료. Facebook 3개·Instagram 6개·Threads 6개를 확인했다. 이번 실행에서 Facebook 두 페이지에 실제 수업을 게시했다. Instagram 직접 연결과 일부 Threads 계정은 소유자 인증이 필요하며 전체 정상화 완료로 보고하지 않는다.

## Facebook

| 페이지 | 확인·수정 | 실제 결과 |
|---|---|---|
| TOPIK | 누락된 구형 Page ID 설정을 확정된 레지스트리 ID로 보완. 실제 /me HTTP200, 정확한 Page 일치. | 기존 Metricool 09:34 예약 유지. 점검 당시 PENDING; 신규 게시 아님. |
| 영어 센터 | 매일 1강 예약·JPEG 카드·기존 글 확인·발행 전 예약 기록·API 게시물 재조회 연결. 실제 공개 발행 성공. | [실제 게시물](https://www.facebook.com/122131407963415236/posts/122131407933415236) · 게시 ID `1247951015067104_122131407933415236` |
| 다국어 센터 | 매일 1강 예약·JPEG 카드·기존 글 확인·발행 전 예약 기록·API 게시물 재조회 연결. 실제 공개 발행 성공. | [실제 게시물](https://www.facebook.com/122131084941435236/posts/122131084905435236) · 게시 ID `1236641259534475_122131084905435236` |

Facebook 재검증 실행에서 두 게시물을 다시 조회했고 새 글을 만들지 않았다. 다국어 센터는 일본어/중국어 수업을 교대로 제공하며 일본어 전용 페이지로 변경하지 않았다.

## Instagram

| 계정 | 직접 API 확인 | 수정·잔여 작업 |
|---|---|---|
| @english_sos1 | HTTP401 / OAuth190로 저장 인증키 거부 | 소유자 재연결 필요; 정확한 만료/폐기 원인은 이 코드만으로 단정 불가 |
| @japanese_sos1 | HTTP401 / OAuth190로 저장 인증키 거부 | 소유자 재연결 필요; 정확한 만료/폐기 원인은 이 코드만으로 단정 불가 |
| @chinese.sos1 | 인증키 없음 | 정확한 계정 연결·소유자 동의 필요 |
| @korean_sos1 | HTTP401 / OAuth190로 저장 인증키 거부 | 소유자 재연결 필요; 정확한 만료/폐기 원인은 이 코드만으로 단정 불가; 기존 Metricool 13:07 예약은 보존 |
| @seoul_jisoo1 | HTTP401 / OAuth190로 저장 인증키 거부 | 소유자 재연결 필요; 정확한 만료/폐기 원인은 이 코드만으로 단정 불가 |
| @seoul_journal1 | HTTP401 / OAuth190로 저장 인증키 거부 | 소유자 재연결 필요; 정확한 만료/폐기 원인은 이 코드만으로 단정 불가 |

실제 Instagram 게시 성공은 이번 작업에서 0건이다. 세 언어 계정은 매일 1강·주말 포함 계획을 유지하며, Instagram JPEG 형식·같은 날 지연 실행 복구·계정별 오류 격리·중복 차단·실패 보고를 수정했다. 매일06:23KST 인증 점검 및 정상 장기 토큰의 제한적 자동 갱신 경로를 설치했다. 현재 키는 거부되므로 갱신 성공이나 재인증 완료를 주장하지 않는다. 기존 후보 키도 정확한 현재 계정으로 확인되는 유효 키가 없었다.

## Threads — 반말

| 계정 | 현재 인증 | 실제 게시·반말 확인 |
|---|---|---|
| @english_sos1 | HTTP401 | 신규 게시 없음; 소유자 연결 필요 |
| @japanese_sos1 | 정확한 계정 일치 | [게시물](https://www.threads.com/@japanese_sos1/post/DgdxM_alqUq) · API HTTP200 · 본문 일치 · 반말 통과 |
| @chinese.sos1 | 인증키 없음 | 신규 게시 없음; 소유자 연결 필요 |
| @korean_sos1 | 정확한 계정 일치 | [게시물](https://www.threads.com/@korean_sos1/post/DgdxOaDlkIr) · API HTTP200 · 본문 일치 · 반말 통과 |
| @seoul_jisoo1 | 정확한 계정 일치 | [게시물](https://www.threads.com/@seoul_jisoo1/post/DgdxPqJlkxt) · API HTTP200 · 본문 일치 · 반말 통과 |
| @seoul_journal1 | 인증키 없음 | 신규 게시 없음; 소유자 연결 필요 |

위 3건은 앞선 실행에서 게시된 오늘 글을 실제 API로 다시 읽어 검증한 결과다. 이번 점검에서 반복 게시하지 않았다. 구형 경로도 공통 발행기를 사용하며, 최종 게시 직전 짧은 한국어 반말 검사를 적용한다. 과거 존댓말 게시물은 임의 삭제/수정하지 않았다.

## 코드와 운영 검증

- PR [332](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/pull/332), [333](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/pull/333), [334](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/pull/334) 병합·GitHub 원본 재조회 완료.
- 관련 테스트61개, Python/JavaScript 구문, YAML 파싱, diff 검사 통과. 신규 Facebook 카드2개 시각 확인.
- [Facebook 실제 발행 실행](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/47001041888), [중복 없는 재조회](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/47001660516).
- [전체15개 인증 점검](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/47001654655)은 Facebook3개 인증 통과, IG/Threads 잔여 인증 차단 때문에 실패로 표시된다. 이 실패는 숨기지 않는다.
- [실제 Threads 본문·반말 및 구형 인증 후보 점검](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/47001649207). 반말3건 검증, 인증 후보 복구0건.
- 이미지 수업에는 음성을 새로 합성하지 않았다. 기존 Pinokio Qwen3-TTS 자산·이미지 품질 및 출처 규칙 유지. 유료 모델·대체 TTS 사용 없음.
- 새 로그인/동의 전 단계의 Meta Developers 로그인 화면을 확인했다. 소유자 로그인 후 해당 계정 재연결이 필요하며 비밀번호·토큰을 채팅으로 요구하지 않는다.

## 최초 요청의 블로그·YouTube 조사 — 미해결 상태 포함

실제 운영 저장소는 `huh0303-cmyk/-WP-QWEN-autobot`이다. 요청한 `London-Project` 이름은 인증된 GitHub 조회에서 발견되지 않았다. 관제센터는 GitHub Pages이며 기존 VPS/SSH 실행은 10월26일 정책으로 폐기되어 있다. 과거 SSH 주소의 호스트 키 불일치는 우회하지 않았다.

공개 레지스트리60행(WordPress27/Blogger33)을 읽어 4개 비활성 WordPress를 구분했다. 활성 WordPress23개 중22개, Blogger33개 중23개는 최신 글 URL의 대상 호스트·HTTP·제목을 이번 PC에서 확인했다. 나머지는 연결/검증 한계로 성공 처리하지 않았다. 해당 점검 시각의 오늘 새 글 검증은0건이며 아침 랜덤 슬롯 전인 사이트도 포함하므로 전부 당일 발행 실패로 단정하지 않는다.

| 영역 | 최근 실행에서 확인된 원인 | 이번 작업 결과·잔여 작업 |
|---|---|---|
| WordPress | korea365.org 원고 SEO69/70으로 차단, Gemini 일부429; jobkorea365.com 공개 REST SSL 오류 | 품질 게이트 우회 안 함. 계정별 공개 URL·마지막 일자 아래 표 및 JSON. 전체 블로그 발행 복구 미완료 |
| Blogger | 최근 전체 배치의 다수 원고 길이·구조 게이트 실패. 과거 일반 권한 감사는 별도 OAuth 키 이름 누락 | 아래 표에 개별 실패 원문을 최신 배치 기준으로 표시. 현재 API 권한으로 단정하지 않음 |
| Tistory/Naver | 현재 GitHub 전용 정책상 인증된 브라우저 HOLD. 최근 Tistory 원고 길이·공식 출처 게이트 실패 | 큐/원고 준비를 실제 게시로 표시하지 않음; 전수 실제 게시 복구 미완료 |
| YouTube | NASA invalid_grant, shopping invalid_client; History 아카이브 제작 자식 프로세스 실패; Journal 적합한 재사용 사진0/5 | 앞선 오늘 TOPIK 공개 영상 및9언어 기존 영상 보존. 이번에 OAuth/영상 전체 복구했다고 보고하지 않음 |

## 사이트별 공개 재조회와 최근 원인

| site_id | 마지막 공개일 KST | URL 검증 | 최근 배치 실패 원인 또는 상태 |
|---|---|---|
| wp_korea365 | 2026-12-01 | [확인](https://korea365.org/essential-steps-for-the-korea-digital-id-application-2026-public-services-for-foreign-residents/) | SEO69/70 차단 (46766367306) |
| wp_kstudy365 | 2026-11-19 | [확인](https://kstudy365.com/korean-university-admission-test-center-logistics-and-on-site-verification-procedures-for-international-applicants/) | public_post_found |
| wp_oliveyoung | 2026-11-30 | [확인](https://oliveyoungkorea.com/olive-young-k-beauty-ingredient-selection-and-international-shopping-guidance/) | public_post_found |
| wp_jobkorea365 | 미확인 | 미확인 | 공개 REST SSL 연결 오류; 우회하지 않음 |
| wp_kvisa365 | 2026-12-02 | [확인](https://k-visa365.com/e-7-1-kcci-training-waiver-eligibility-and-documentation-for-foreign-professionals/) | public_post_found |
| wp_khealth365 | 2026-11-29 | [확인](https://k-health365.com/%ec%8b%9c%eb%8b%88%ec%96%b4-%ea%b1%b4%ea%b0%95%ec%9d%84-%ec%9c%84%ed%95%9c-%ed%99%8d%ec%82%bc-%ec%84%ad%ec%b7%a8-%ed%94%bc%eb%a1%9c%ed%9a%8c%eb%b3%b5-%ed%9a%a8%eb%8a%a5%ea%b3%bc-%ec%95%88%ec%a0%84/) | public_post_found |
| wp_kskin365 | 2026-12-02 | [확인](https://kskin365.com/sustainable-k-beauty-brands-guide-evaluating-ethical-formulations-and-eco-friendly-packaging/) | public_post_found |
| wp_ktrip365 | 2026-11-26 | [확인](https://k-trip365.com/seoul-climate-card-transit-attractions-pass/) | public_post_found |
| wp_kfinance365 | 2026-11-30 | [확인](https://kfinance365.com/koreas-%ec%a6%9d%ec%95%88%ed%8e%80%eb%93%9c-purpose-activation-and-market-impact/) | public_post_found |
| wp_kinsurance365 | 2026-11-29 | [확인](https://koreainsurance365.com/e-9-visa-holders-must-meet-mandatory-korean-health-insurance-rules/) | public_post_found |
| wp_koreataxlaw | 2026-11-24 | [확인](https://koreataxnlaw.com/foreign-businesses-must-obtain-sector-approvals-prior-to-korean-tax-registration/) | public_post_found |
| wp_medicaltour | 2026-11-30 | [확인](https://koreamedicaltour.com/overseas-patient-preparation-for-elective-surgery-in-south-korea/) | public_post_found |
| wp_studyinkorea | 2026-11-30 | [확인](https://studyinkorea365.com/academic-verification-and-course-registration-procedures-for-new-korean-university-students/) | public_post_found |
| wp_jobinkorea | 2026-11-29 | [확인](https://jobinkorea365.com/landing-professional-roles-across-competitive-korean-sectors-through-verified-credentials/) | public_post_found |
| wp_kworld365 | 2026-11-30 | [확인](https://kworld365.com/k-pop-agencies-coordinate-verified-releases-and-stadium-touring-plans-for-2026/) | public_post_found |
| wp_koreawedding | 2026-11-30 | [확인](https://koreawedding365.com/2026/11/30/international-weddings-in-korea-more-than-just-the-ceremony-and-documents/) | public_post_found |
| wp_jobglobal | 2026-12-01 | [확인](https://jobkoreaglobal.com/strategic-sourcing-how-global-talent-fair-korea-employers-can-navigate-sponsorship-and-compliance/) | public_post_found |
| wp_kinvest365 | 2026-11-30 | [확인](https://koreainvest365.com/korean-pooled-investments-attract-international-portfolio-capital/) | public_post_found |
| wp_krealestate | 2026-11-30 | [확인](https://krealestate365.com/%ec%a6%9d%ec%95%88%ed%8e%80%eb%93%9c-%ec%9a%b4%ec%9a%a9-%eb%8f%99%ed%96%a5%ea%b3%bc-%ec%97%b0%ea%b3%84%eb%90%9c-%ec%99%b8%ea%b5%ad%ec%9d%b8-%eb%b6%80%eb%8f%99%ec%82%b0-%eb%a7%a4%ec%9e%85-%eb%b0%8f/) | public_post_found |
| wp_kcrypto365 | 2026-11-30 | [확인](https://koreacrypto365.com/fsc-enforces-strict-compliance-for-high-volume-digital-asset-platforms/) | public_post_found |
| wp_ktech365 | 2026-11-30 | [확인](https://ktech365.com/korean-ai-chatbot-development-drives-national-ai-infrastructure-and-semiconductor-strategy/) | public_post_found |
| wp_kieca | 2026-11-30 | [확인](https://kieca-korea.org/%ed%8f%ac%ec%b2%9c%ec%8b%9c-%ed%95%9c%ea%b5%ad-%eb%8c%80%ed%95%99-%ec%99%b8%ea%b5%ad%ec%9d%b8-%ec%9c%a0%ed%95%99%ec%83%9d-%ec%9c%a0%ec%b9%98-%eb%b0%8f-%ea%b5%ad%ec%a0%9c-%ea%b5%90%ec%9c%a1-%ed%98%91/) | public_post_found |
| wp_ksa | 미확인 | 미확인 | 레지스트리 비활성; 발행 실패로 집계 안 함 |
| wp_sis | 미확인 | 미확인 | 레지스트리 비활성; 발행 실패로 집계 안 함 |
| wp_kikorea | 미확인 | 미확인 | 레지스트리 비활성; 발행 실패로 집계 안 함 |
| wp_koreanews | 2026-11-30 | [확인](https://koreanews365.com/%ec%84%b8%eb%84%a4%ea%b0%88-%ec%82%ac%eb%b2%95%ea%b0%9c%ed%98%81-%ec%82%ac%eb%b2%95%eb%b6%80-%eb%82%b4%ec%97%90%ec%84%a0-%ec%a7%84%ec%a0%84-%ec%b5%9c%ea%b3%a0%ec%9c%84%ec%b8%b5%ec%97%90/) | public_post_found |
| wp_seouljournal | 미확인 | 미확인 | 레지스트리 비활성; 발행 실패로 집계 안 함 |
| blogger_ktrip365 | 2026-12-02 | [확인](https://k-trip365.blogspot.com/2026/12/optimizing-your-korail-pass-for-5-day.html) | body length quality gate: 5352 visible characters; required 2500-4500 |
| blogger_kworld365 | 2026-11-14 | [확인](https://kworld365seoul.blogspot.com/2026/11/k-pop-exhibition-spaces-and-pop-up.html) | adsense structure gate: too short (648) |
| blogger_jobkorea365 | 2026-11-14 | 미확인 | adsense structure gate: too short (599) |
| blogger_kstudy365 | 2026-11-14 | [확인](https://kstudy365.blogspot.com/2026/11/international-student-tuition-fee.html) | body length quality gate: 5339 visible characters; required 2500-4500 |
| blogger_kinsurance365 | 2026-11-14 | 미확인 | body length quality gate: 5185 visible characters; required 2500-4500 |
| blogger_kfinance365 | 2026-11-14 | 미확인 | body length quality gate: 4595 visible characters; required 2500-4500 |
| blogger_medicaltour | 2026-11-14 | [확인](https://medical.k-health365.com/2026/11/international-patient-intake-procedures.html) | body length quality gate: 4846 visible characters; required 2500-4500 |
| blogger_kvisa365 | 2026-12-01 | [확인](https://k-visa365.blogspot.com/2026/12/transit-tourist-k-eta-entry.html) | title quality gate: mass-produced/repetitive headline rejected: TITLE_TEMPLATE: repetitive/how-to headline template; lead with the concrete subject or outcome |
| blogger_koreanews | 2026-12-01 | [확인](https://koreanews365daily.blogspot.com/2026/11/blog-post_30.html) | published |
| blogger_kinvest365 | 2026-11-14 | 미확인 | body length quality gate: 5335 visible characters; required 2500-4500 |
| blogger_oliveyoung | 2026-11-14 | [확인](https://beauty.k-health365.com/2026/11/amino-acid-surfactants-and-low-ph.html) | adsense structure gate: too short (555) |
| blogger_kcrypto365 | 2026-11-14 | 미확인 | body length quality gate: 4518 visible characters; required 2500-4500 |
| blogger_jobinkorea | 2026-11-14 | 미확인 | adsense structure gate: too short (634) |
| blogger_koreawedding | 2026-11-14 | [확인](https://koreawedding365.blogspot.com/2026/11/dual-language-communication-strategies.html) | adsense structure gate: too short (594) |
| blogger_seouljournal | 2026-11-14 | [확인](https://theseouljournal.blogspot.com/2026/11/verifying-english-language-korea-news.html) | body length quality gate: 5023 visible characters; required 2500-4500 |
| blogger_ktech365 | 2026-11-14 | [확인](https://ktech365.blogspot.com/2026/11/edge-ai-inference-acceleration-on.html) | adsense structure gate: too short (560) |
| blogger_kieca | 2026-12-01 | [확인](https://kieca-korea.blogspot.com/2026/11/blog-post_30.html) | published |
| blogger_kikorea | 2026-11-14 | 미확인 | body length quality gate: 4820 visible characters; required 2500-4500 |
| blogger_ksa | 2026-12-02 | [확인](https://ksa-korea.blogspot.com/2026/12/blog-post.html) | published |
| blogger_koreataxlaw | 2026-11-14 | [확인](https://koreataxnlaw.blogspot.com/2026/11/foreign-invested-enterprise-liquidation.html) | body length quality gate: 4741 visible characters; required 2500-4500 |
| blogger_jobglobal | 2026-11-14 | 미확인 | body length quality gate: 5183 visible characters; required 2500-4500 |
| blogger_studyinkorea | 2026-11-14 | [확인](https://studyinkorea365.blogspot.com/2026/11/public-library-and-quiet-study-space.html) | adsense structure gate: too short (714) |
| blogger_korea365 | 2026-11-14 | 미확인 | body length quality gate: 4684 visible characters; required 2500-4500 |
| blogger_sis | 2026-11-14 | [확인](https://sis-korea.blogspot.com/2026/11/international-student-guide-to-topik.html) | body length quality gate: 5254 visible characters; required 2500-4500 |
| blogger_krealestate | 2026-11-14 | [확인](https://krealestate365.blogspot.com/2026/11/seoul-apartment-real-transaction-price_01073290733.html) | body length quality gate: 4835 visible characters; required 2500-4500 |
| blogger_khealth365 | 2026-12-01 | [확인](https://lab.k-health365.com/2026/12/blog-post.html) | published |
| blogger_kskin365 | 2026-11-14 | 미확인 | body length quality gate: 8350 visible characters; required 2500-4500 |
| blogger_kwellness_lab | 2026-12-01 | [확인](https://glow.k-health365.com/2026/12/blog-post.html) | published |
| blogger_kmedical_job_center | 2026-11-28 | [확인](https://job.k-health365.com/2026/11/blog-post_28.html) | published |
| blogger_korea_life_support365 | 2026-12-01 | [확인](https://korea-life-support365.blogspot.com/2026/11/blog-post_30.html) | published |
| blogger_koreamedicaltour1 | 2026-11-14 | [확인](https://koreamedicaltour1.blogspot.com/2026/11/prescription-medication-transport-and.html) | body length quality gate: 4849 visible characters; required 2500-4500 |
| blogger_kworld365_kpop | 2026-11-14 | [확인](https://kworld365.blogspot.com/2026/11/global-k-pop-fan-club-membership.html) | body length quality gate: 4742 visible characters; required 2500-4500 |
| blogger_seoul_intl_school_guide | 2026-11-14 | [확인](https://seoulintlschoolguide.blogspot.com/2026/11/international-admissions-and-topik.html) | body length quality gate: 4615 visible characters; required 2500-4500 |

기계 판독 증거: [Meta 전체](evidence/meta-all-recovery-2026-12-03.json), [사이트별 공개 URL](evidence/network-public-inventory-2026-12-03.json). 비밀값은 포함하지 않는다.

## 관제센터 최종 실화면 검증 추가

PR336 병합 후 실제 Chrome 화면에서 Facebook3개 인증 확인, 두09:11 게시 링크, 언어계정 하루1강, Threads3개 인증·08:47 게시 링크, 나머지 계정 재연결 필요 표시를 확인했다. Run47002776510에서 일부 인증 검사 실패와 무관하게 상태 통합·GitHub 저장은 성공했다. 최종 관련 테스트는63개 통과다. 통계 미집계는 발행 인증과 분리해 그대로 미확인으로 표시한다.
