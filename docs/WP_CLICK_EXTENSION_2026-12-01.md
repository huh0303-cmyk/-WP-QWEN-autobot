# 런던 딸깍 워드프레스 — 직원용 발행기

상태: 0.1.0 구현·패키징·모의 검증 완료. 운영 서버 배포, 직원 코드 발급, 실제 WordPress 발행 검증은 미완료.

## 사용자 흐름

Chrome 툴바 아이콘 → 사이드패널 → 담당 사이트 드롭다운 → 카테고리 → 주제 키워드 → 이미지 0~4장 → 초안/즉시 공개 → 딸깍 → 결과 URL.

첫 이미지는 대표 이미지이며 나머지는 본문에 배치한다. 대표 이미지를 본문에 다시 넣지 않는다. 사이트와 카테고리는 기존 scripts/london_site_catalog.py를 사용하고 직원별 권한으로 필터링한다.

## 구성과 보안

- extensions/london-wp-click: Manifest V3 사이드패널. 권한은 storage/sidePanel과 통제실 한 도메인이다. 웹페이지 주입·쿠키 접근·다른 확장 코드 복제 없음.
- control_center/wp_click.py: 직원 코드 해시 검증, 담당 사이트, 초안/공개 권한, KST 일일 한도, SQLite 접수 기록과 중복 방지.
- wp-click-publish.yml: 기존 london-project GitHub 환경 사용. 기존 주기 발행 스위치를 바꾸지 않는다. 작업별 concurrency로 다른 직원 요청이 pending 취소로 소실되지 않게 한다.
- wp_click_worker.py: 기존 글쓰기 품질·반복·출처 검증 사용. 이미지 부족/중복 시 중단한다. WordPress 미디어와 ALT 저장, 초안 확인 후 공개 전환, 공개 URL·제목·카테고리·이미지 검증.
- wp_click_staff.py: 직원 코드 발급·회수. 원문은 한 번만 출력하며 서버에는 SHA256만 저장한다. 직원은 WordPress/AI/GitHub 키를 받지 않는다.
- package_wp_click.py: 직원 설명서가 포함된 재현 가능한 ZIP 빌드.

딸깍 SNS와 독립적인 구현이다. ChatGPT/Gemini 웹 구독이나 광고 이용권과 연결되어 있지 않다. 무료 사진을 우선 사용하고, 관리자가 GitHub 변수 WP_CLICK_AI_IMAGES_ENABLED=true를 지정한 경우에만 REPLICATE_API_TOKEN으로 AI 보완한다. 각 이미지 요청은 기존 budget guard를 통과해야 한다. 0~4장 선택은 이번 직원용 요청에 한정되며 공통 provider cap은 변경하지 않았다.

## 배포 준비

1. 이 브랜치를 검토·병합한 뒤 실제 통제실 웹 호스트에 배포한다. 현재 웹 호스트/SSH 신뢰 상태는 이번 작업에서 확인되지 않았으며 추정한 서버에 배포하지 않았다.
2. 웹 서비스에 기존 LONDON_PROJECT_GITHUB_TOKEN 또는 GH_DISPATCH_TOKEN을 제공한다. 해당 저장소 Actions 읽기/쓰기가 필요하다. 기본 worker ref는 main, 검증 환경은 WP_CLICK_GITHUB_REF로 지정한다.
3. WP_CLICK_DB를 영속 저장 경로로 지정하고 WP_CLICK_STAFF_CONFIG를 비공개 직원 설정 경로로 지정한다. 기본값은 data/wp-click.sqlite3와 /etc/korea365/wp-click-staff.json이다. 파일·상위 디렉터리는 서비스 관리자만 접근하도록 설정한다.
4. 서버에서 직원 코드를 발급한다. 정확한 사이트 ID를 기존 카탈로그에서 확인한다.

```bash
python scripts/wp_click_staff.py employee01 --name '직원 1' --site wp_ktrip365 --daily-limit 5 --publish
```

--publish를 생략하면 초안 권한이다. --revoke로 회수한다. 같은 id로 재발급하면 이전 코드가 무효화된다. 코드 출력은 사적으로 전달하고 GitHub에 기록하지 않는다. 공용 PC는 코드 기억을 사용하지 않는다.

5. london-project 환경의 기존 WordPress/글쓰기/사진 Secrets를 확인한다. 이번 작업은 기존 LONDON_PIPELINE_COST_HOLD나 키를 변경하지 않았다.
6. **기존 공통 제휴상품 footer 카탈로그의 만료를 해결해야 한다.** config/affiliate/global-weekly-10.json의 종료일은 2026-11-19 KST여서 현재 apply_footer가 발행을 차단한다. 상품을 확인하지 않고 날짜만 연장하거나 정책을 우회하지 않았다.
7. ZIP을 압축 해제해 Chrome 개발자 모드에서 로드한 뒤 직원 코드로 연결한다. 아직 Chrome 웹 스토어에 게시하지 않았다. 장기 배포에는 비공개 스토어/조직 배포와 자동 업데이트 설정이 필요하다.
8. 실제 사이트 하나에서 초안과 공개 글 각 1건의 URL·제목·이미지·카테고리·권한·재시도를 검증한 뒤 직원들에게 배포한다. 이번 작업은 실제 생성/발행 요청을 하지 않았다.

## 운영과 복구

- 중복 클릭과 통신 시간 초과는 같은 요청 식별자를 재사용한다. 불확실한 작업을 새 요청으로 재발행하지 않는다.
- 기존 WordPress 작업 slug는 덮어쓰거나 중복 생성하지 않고 관리자 확인으로 보낸다.
- source_review_required 주제는 검토 필요로 종료하며 자동 게시하지 않는다.
- 접수 후 실행은 GitHub가 담당하므로 PC/패널을 닫아도 계속된다. 서버와 GitHub 연결은 정상이어야 한다.
- 완료 결과는 서버에 저장되며 미동기화 GitHub 결과 artifact는 90일 보관한다.
- 직원 코드 회수는 API 접근을 차단하지만 이미 접수된 GitHub 실행은 취소하지 않는다. 관리자가 해당 Actions 실행을 취소해야 한다.
- 결과 확인 필요 상태에서는 글이 이미 게시됐을 수 있다. WordPress 작업 slug와 audit.json으로 확인하며 자동 재발행하지 않는다.

## 검증

- 신규 테스트 26개 통과: 권한·사이트 제한, 입력, 중복, 접수 불확실성, 한도, 출처 보류, 0/1/2/4장 배치, 초안→공개 순서.
- 별도 headless Chrome 화면 모의시험 통과: 연결, 실제 카탈로그 드롭다운, 키워드/이미지 수 전달, 결과 URL, 새 글 전환, 가로 넘침 없음. API 응답은 fixture이며 실제 게시가 아니다.
- Python 컴파일, JavaScript 구문, YAML 파싱, git diff --check 통과.
- 인접 기존 테스트 포함 결과 31 passed / 3 failed. 수정하지 않은 기존 경로의 구형 n8n 기대값 2건과 만료된 공통 제휴상품 목록 1건이다. 전체 저장소 통과로 보고하지 않는다.
- 첫 UI 실행은 제한된 실행 환경에서 진행되지 않아 중단했고 승인된 PC의 별도 headless Chrome에서 재실행해 통과했다.

```bash
python -m pytest tests/test_wp_click.py -q
python tests/wp_click_ui_smoke.py
python scripts/package_wp_click.py
```

빌드: artifacts/london-wp-click-0.1.0.zip. 화면 예시: docs/assets/wp-click-ui-preview.png (모의 데이터).
