# 11개 브랜드 × 5플랫폼 원소스 멀티유즈 — 검수용 구현

- 기준: 2026-12-24 총장님 개설 현황 FB 11/11, IG 11/11, Threads 8/11, TikTok 4/11, X 3/11 = 37/55. 부족 총 18(3+7+8). **개설 수는 총장님 제공 수치**이며 관리자/API 권한 확인 수와 다르다.
- 승인 11개 브랜드만 사용한다. 동일 브랜드의 콘텐츠 원본 1개를 정확한 다섯 목적지별 카드/릴스/영상/텍스트 검수 자료로 구분한다. 기존 ID를 보존하며 후보 핸들은 연결하지 않는다.
- 이 브랜치는 신규 운영 정책/검수 CLI만 추가한다. 실제 예약, 신규 계정 생성, 웹사이트 로그인, API 호출, 비용, 게시, 기존 배치 작업 변경은 하지 않는다. Metricool 새 발행·유료 호출은 금지한다.
- 현재 확인된 고정 ID 7개는 **과거 등록/인증 근거**이며 현재 API 쓰기 권한 보장이 아니다. 인스타 3개는 12/22 공개 API 영수증이 있고, 12/24 로그인 전환 목록에서 인스타 6개 핸들을 확인했다. Threads 2개 구형 ID는 최신 스레드 API401 상태라 네이티브 재확인이 필요하다. X/TikTok 서울토픽 핸들은 알려져 있지만 이 매니페스트에 검증된 네이티브 고정 ID가 없다. X 12/24 브라우저 접근 HTTP403으로 현 시점 무료 예약 UI도 미검증이다.

## 기존 엔진을 중복 구축하지 않는 이유

| 플랫폼 | 현재 재사용 경로 | 남은 실제 전환 작업 |
|---|---|---|
| IG / Threads | `scripts/meta_12_publisher.py` + `meta_language_course.py` + 날짜/목적지별 영수증 | 6+6 고정 정책/기존 소비자에 신규 브랜드가 들어가지 않는다. 기존 정책 유지. 순서대로 소유·고정 ID·현재 쓰기 권한 검증 후 독립 입력 인터페이스와 중복 방지 통합 필요. |
| Facebook | `scripts/facebook_daily_lessons.py` (English 및 기존 다국어), `scripts/social_publish.py` (TOPIK·English·Language 초안 경로), `facebook_page_preflight.py` | 11개 신규 페이지의 고정 ID 및 CREATE_CONTENT/게시 권한 검증; 기존 다국어 페이지를 Japanese/Chinese로 임의 매핑 금지. |
| TikTok | 기존 `social_publish.py` + `tiktok_publishing_preflight.inspect` + 상태 조회 | TOPIK 및 기존 SIS 영어 계정만 제약 지원. 다른 7 신규 계정과 실제 사용자 ID/공식 posting scope, 비용/공개 privacy 확인. 기본 SELF_ONLY 유지. |
| X | 공식 웹 예약 (현재 403) | 고정 ID 및 계정 소유 권한 검증. 추가 비용 없이 가능한 경로만 재확인; 별도 유료 API나 우회 없음. |

기존 live scheduler와 새 입력 라우터를 동시에 활성화하면 이중 발행 위험이 있어 현재는 dispatch를 아예 제공하지 않는다. 새 원본 멀티유즈 명령은 승인된 내용을 플랫폼별 입력으로만 만들며 원본 ID/해시를 그대로 공유한다. 수동 검수 후 동일 계정/미디어/권한에 대한 재확인을 하고, 실제 발행 경로의 기존 영수증과 원본 키를 하나로 묶을 수 있을 때마다 목적지별로 운영 전환한다.

## 검수 방법

```sh
python scripts/sns_11_source_plan.py
python scripts/sns_11_source_plan.py --source tests/fixtures/sns_11_review_source.json --output /tmp/sns-review.json
python -m unittest discover -s tests -p 'test_sns_11_source_plan.py' -v
```

검수 fixture는 가상 주소 example.invalid이며 실제 게시물·라이선스 증명으로 사용하지 않는다. 입력은 하나의 brand/source_id/asset SHA-256/날짜/권리·편집 승인, 플랫폼별 별도 검수형 caption/format/media/digest/제휴 고지이다. 스레드 2~4줄·180자, 다른 플랫폼 글자 제한 및 미디어 검사, 정치/건강의 검수한 원출처 HTTPS URL, 다른 브랜드나 다른 원본으로 섞인 변형 거부. URL이나 선언만으로 저작권/내용 품질이 자동 확인되는 게 아니므로 사용자 또는 담당자 검수 필요.

검수 결과는 기존 영수증에 대해 동일 목적지+원본 ID/asset hash 또는 날짜가 겹치면 중단하고, 공개 영수증이 이미 있을 때만 중복 발행 없이 건너뛴다. 불확실·예약·초안은 조회/조정 후에만 재검토한다. 영수증 없음도 발행 허가를 뜻하지 않는다. 모든 결과에 publication_attempted=false, dispatch_enabled=false, paid_calls=0가 들어간다.

## 결과 및 운영 시작 조건

- 55/55 **목표 슬롯** 매니페스트 검증, 사용자 개설 37/55 대장 기록, 부족 18.
- IG 3 고정 ID/Threads 2 과거 고정 ID/FB 2 과거 고정 ID의 정확한 검수 경로 확보(총 7). 다른 브랜드에 복사·교차 발행 금지. 알려진 핸들 10 중 일부는 ID 미확인으로 차단.
- 테스트 17개 모두 통과, Python compile 통과. 검수 실행에서 게시 시도 0·금액 0.
- 현재 운영 전환 **미완료**. 계정 개설·연결은 별개 작업이며 관리자 로그인, 소유 고정 ID, 현재 API 권한/review 승인 및 안정된 기존 scheduler handoff, 독립 적법한 무료 발행·readback이 필요하다.
