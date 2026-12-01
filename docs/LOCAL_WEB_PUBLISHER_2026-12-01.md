# 배치 설치형 런던 웹 발행기 0.2.0

## 요청과 선택

사용자는 직원도 사용할 수 있는 배치 설치파일과 최소 클릭 웹 콘솔을 요청했다. 처음 한 번 입력할 정보는 WordPress 주소·사용자명·REST API용 애플리케이션 비밀번호임을 직접 확인했다. 이어 딸깍 SNS 실제 코드 분석 및 앱/웹앱/Chrome 확장의 설치·업데이트 비교를 요청했다. 초기 요청을 유지하면서 이 설명을 반영했다.

현재 구현은 **로컬 웹앱 + BAT 설치/실행기**다. 로그인된 AI 웹을 활용하므로 별도 AI API 키는 요구하지 않는다. 원본 딸깍 확장이나 코드를 설치/복사하지 않는다. 서버 웹앱은 중앙 업데이트가 편하지만 로그인된 외부 AI 웹 화면을 제어하려면 별도의 PC 연결 기능이 필요하다. 로컬 웹앱은 초기에 실행환경 설치가 필요하고 현재 버전의 업데이트는 새 ZIP의 INSTALL.bat 재실행 방식이다. 정식 자동 업데이트/Chrome 스토어 배포는 구현하지 않았다.

## 산출물

- 소스: apps/london_web_publisher/
- ZIP: artifacts/London-Web-Publisher-0.2.0.zip
- 빌드: python scripts/package_local_wp_publisher.py
- 직원 안내: ZIP 내부 README_KO.md
- 코드 분석: docs/DDALKKAK_CODE_FLOW_REVIEW_2026-12-01.md
- 화면: docs/assets/local-wp-publisher-preview.png (모의 계정 화면)

INSTALL.bat은 Python 3.11 이상을 찾고, 없으면 가능한 경우 winget 사용자 설치로 Python 3.12를 설치한다. 전용 venv와 필요한 라이브러리를 설치하며 바탕화면 아이콘을 만든다. 기존 Google Chrome이 필요하다. ZIP 압축 해제 후 실행해야 한다. 설치에는 인터넷이 필요하다.

## 사용

1. INSTALL.bat 실행.
2. 처음 한 번 WordPress 주소/사용자명/애플리케이션 비밀번호 등록. 실제 users/me 권한과 카테고리를 읽기 요청으로 확인하고 저장.
3. AI 브라우저 열기 → Gemini/ChatGPT 로그인. 평소 Chrome 프로필과 다른 앱 전용 프로필이므로 첫 로그인이 필요하다.
4. 다음부터 바탕화면 실행 → 사이트·카테고리 선택 → 키워드 입력 → AI/이미지 수/공개 또는 초안 선택 → 딸깍.

선택값은 저장한다. 글 길이/형식과 중복을 검사하고, 요청한 이미지 수가 준비돼야 진행한다. 미디어 업로드·ALT·카테고리·초안을 확인한 뒤 공개 전환하고 공개 URL·제목·이미지를 확인한다. 전문 검토 필요 주제는 초안으로 저장한다. 동일 작업 키로 중복 접수를 막고 프로세스 재시작 시 진행 중 작업은 자동 재발행하지 않는다.

## 보관과 보안

- 프로그램: LocalAppData/LondonPublisher.
- 데이터: LocalAppData/LondonPublisherData. 접속정보는 DPAPI current-user 암호화 파일, 작업은 SQLite, AI 로그인은 앱 전용 Chrome 프로필.
- 설치기는 데이터 폴더 ACL을 현재 사용자 SID와 SYSTEM으로 제한한다. 기존 데이터 폴더를 삭제하지 않는다.
- 웹은 127.0.0.1:8847만 바인딩한다. 정확한 Host, 브라우저 접근 nonce, HttpOnly/SameSite 세션, 변경 요청 CSRF, 동일 Origin 및 보수적인 CSP를 적용한다.
- 접속 비밀번호는 bootstrap/작업응답으로 반환하지 않는다. 일반 WP 로그인 비밀번호 대신 애플리케이션 비밀번호를 사용한다.
- 자동 실행 등록/시스템 서비스/관리자 권한/보안 우회/AI 비밀번호·쿠키·토큰 추출을 추가하지 않았다. 접속정보와 계정 데이터는 배포 ZIP과 GitHub에 포함하지 않는다.

## 기존 발행기와 구분

이전 0.1 확장은 서버 API 및 GitHub worker 배포가 필요했지만 아직 운영되지 않았다. 현재 통제실이 GitHub Pages라는 CURRENT_OPERATING_RULES의 설명을 확인했으므로 그 정적 사이트에 Flask API를 배포할 수 있다고 가정하지 않는다. 이번 로컬 앱은 해당 서버 배포 대기를 없앴다. 기존 주기발행·Secrets·SNS 토큰은 변경하지 않았다.

독립적인 사용자 요청 글에는 제휴상품 footer를 넣지 않는다. 기존 만료 footer catalog를 연장/우회하거나 기존 worker를 수정하지 않았다. 기존 발행 엔진의 문제는 그대로 별도 과제로 남는다.

## 확인한 검증과 한계

- 로컬 앱 단위 테스트 24개 통과. 이전 직원용 확장 26개와 합쳐 50개 통과. WordPress/AI는 모의 응답이다. DPAPI 실제 Windows round-trip과 암호문에 비밀번호 평문이 없는 것을 검사했다.
- 별도 headless Chrome/실제 로컬 HTTP UI 시험 통과: 첫 연결, 비밀번호 입력값 제거, 드롭다운·키워드/이미지 수 전달, 결과 링크, 새로고침 복원, 다음 글, 좁은 화면.
- Windows PowerShell 5.1에서 배포 ZIP을 시험 폴더에 설치하는 실제 실행 통과. Python 3.14 환경에 의존성 설치가 완료됐다. NoLaunch/NoShortcut 시험으로 사용자의 실제 바탕화면을 바꾸지 않았다.
- 설치된 run.ps1을 NoBrowser로 실행하고 실제 HTTP health에서 application=london-local-publisher, version=0.2.0, busy=false를 확인했다. 실제 WordPress 연결정보나 AI 로그인은 입력하지 않았다.
- 처음 설치 시험에서 icacls SID 표기 오류를 발견해 *SID 방식으로 수정했다. UI 시험에서 CSP와 테스트용 문자열 eval 충돌, SQLite 연결 미종료를 발견해 CSP 완화 없이 테스트와 연결 종료를 수정했다. HTTPS 입력 오류도 테스트로 발견해 수정했다.
- Python/JS 구문과 git diff 검사를 수행했다. 본인 AI 계정의 실제 생성·이미지 수집, 실제 WordPress 초안/공개 글은 아직 검증되지 않았다. 설치가 가능하다는 결과와 실제 계정 발행 완료를 구분한다.
- AI 웹 UI 변경/한도/로그인 상태에 영향을 받으며 작업 중 PC와 AI 창을 켜 두어야 한다. 원격 무인 24시간 발행이나 자동 업데이트를 보장하지 않는다.
