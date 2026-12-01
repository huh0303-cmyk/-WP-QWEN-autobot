# 딸깍 SNS 2.0.31 실제 코드 흐름 분석

대상 ID: jgfdeppnjijgddbledcbhgiinddkcjem. 설치된 Chrome Default 프로필의 2.0.31_0 배포 파일을 읽기 전용으로 조사했다. 정적 분석이며 원본 확장의 실제 생성·작성창 입력·최종 게시는 실행하지 않았다. 독립 보안 감사나 성공률 측정이 아니다.

## 실제 구조

| 파일 | 확인한 역할 |
|---|---|
| manifest.json | Manifest V3, background service worker, sidePanel, AI별 content script 및 사이트 권한 |
| sidepanel.js / html | 사용자 입력·생성·이미지·플랫폼 입력을 제어하는 화면 |
| background.js:58 | NB_OPEN_AI, NB_SUBMIT_AI, NB_INSERT_POST 등의 메시지 분배 |
| background.js:232 | 라이선스/프롬프트/멤버십 요청을 허용 목록으로 제한하는 GAS 호출 |
| gemini-content.js:148 / 238 | 웹 입력·전송·새 응답·생성 종료·안정화 확인 |
| chatgpt-content.js:154 / 332 | 웹 입력·전송 단계 보고·응답 완료 확인 |
| chatgpt-content.js:864 / 874 | 기존 응답/이미지 baseline과 새 생성 이미지를 구분 |
| chatgpt-content.js:935 / 954 | 응답 이미지 수집 및 data URL 변환; HTTPS 이미지는 background fetch로 전달 |
| image-batch-background.js:27 / 79 | 이미지 작업 소유자·batch ID·취소·팝업 상태 관리 |
| instagram-editor.js / threads-editor.js | 작성창에 이미지와 글을 넣고 내용 확인; stagedOnly / published:false 반환 |
| naver-content.js / tistory-editor.js | 플랫폼 편집기별 입력 처리 |
| reward-fallback.js:12 | deviceId, 이용권 종류·발급/만료시각·tier를 GAS 모니터링 요청으로 전송 |

핵심은 독자적인 AI 엔진이나 별도 생성 API가 아니라 **사용자가 로그인한 AI 웹 UI를 움직이는 브라우저 자동화**다. Claude는 글·사진 분석 bridge이며 이미지 생성 담당은 Gemini/ChatGPT다. 원본 확장은 최종 게시를 사용자에게 맡긴다.

## 좋은 구현

- ChatGPT/Gemini 모두 생성 중에는 응답 안정 횟수를 초기화하며, 내용/이미지 수가 연속으로 안정된 경우만 완료로 판단한다. 기본 대기는 240초, 폴링은 1200ms다.
- ChatGPT는 기존 메시지 ID·이미지 element·source를 baseline으로 기록해 예전 이미지/사용자 첨부 이미지를 새 생성 결과로 착각하는 일을 줄인다.
- 이미지 작업은 sender id/documentId에 소유권을 묶고 중복 진행·취소·탭 이동·팝업 닫힘을 처리한다. 취소 tombstone을 보존하고 자신이 연 AI 팝업만 정리한다.
- Instagram의 Lexical 편집기는 붙여넣기 이후 native edit/blur/지연 확인을 수행한다. 화면상 글이 보이는 것과 내부 게시 상태에 반영되는 차이를 고려했다.
- 생성·입력 오류를 기록하고 기존 작성글을 무조건 덮어쓰지 않는다.

## 한계와 미확인

- 브라우저 DOM selector와 로그인, 웹 계정 한도에 의존하므로 사이트 변경이나 계정 제한이 발생하면 수정이 필요하다.
- 이미지 batch 상태는 메모리 Map을 사용한다. service worker 재시작 이후 복구 범위는 별도 동작 시험이 필요하다. 이 관찰만으로 실제 오류 발생을 단정하지 않는다.
- background.js 약 294KB, sidepanel.js 약 303KB다. 큰 모듈에 기능이 모여 있어 유지보수 시 회귀 범위가 넓다. 파일 크기만으로 성능을 단정하지 않는다.
- 조사한 JavaScript에서 WordPress/wp-json/wp/v2/애플리케이션 비밀번호 연동을 찾지 못했다. 원본만 설치해 요청한 WordPress 자동발행을 바로 할 수 있다는 근거가 없다.
- 개발자 서버와 광고·멤버십 연결이 있다. 서버의 내부 구현과 전체 네트워크 payload는 감사하지 않았으므로 완전 오프라인/무전송/정보유출이라고 단정하지 않는다.
- 읽을 수 있는 JavaScript가 곧 오픈소스라는 뜻은 아니다. 조사 디렉터리에서 LICENSE/COPYING 파일을 찾지 못했으며 복제 권한을 확인하지 못했다. 원본을 수정·재배포하거나 유료권한을 우회하지 않았다.

## 이번 발행기에 반영한 설계

원본 코드를 복사하지 않고 apps/london_web_publisher에 별도의 구현을 추가했다. 설치 BAT → 로컬 웹 콘솔 → 전용 Chrome 프로필의 AI 웹 생성 → Windows DPAPI로 저장한 WordPress 애플리케이션 비밀번호를 통한 REST 업로드·게시 검증으로 연결한다. 다른 확장이나 GitHub dispatch 서버를 필수로 사용하지 않는다.

최초 한 번 사이트 접속정보와 AI 웹 로그인은 필요하다. 이후 선택값을 기억하고 사이트·카테고리·키워드·이미지 수·공개/초안 선택으로 실행한다. 웹 계정 한도, 로그인, 화면 변경 영향을 그대로 받으며 실제 계정 성공률은 아직 검증되지 않았다.
