# 프로젝트 스킬 (이 저장소에서 Claude Code가 자동으로 읽음)

2026-12-07 추가. 외부 오픈소스를 그대로 복사했고, 넣기 전에 스크립트의 네트워크 호출·실행 명령을 검토함.

| 폴더 | 출처 (커밋) | 하는 일 | 필요한 것 |
|---|---|---|---|
| `watch/` | bradautomates/claude-video (03ceb42, MIT) | `/watch <URL·파일>` — 영상을 받아 장면 캡처 + 자막/받아쓰기를 Claude에게 넘김 | yt-dlp, ffmpeg. 받아쓰기는 자막 없을 때만 GROQ/OPENAI 키 (선택). GEMINI_API_KEY 있으면 Gemini 엔진 사용 가능 |
| `hyperframes/`, `hyperframes-cli/`, `media-use/` | heygen-com/hyperframes (6dcd8ab, Apache-2.0) | HTML+GSAP로 영상 렌더링 — 자막·상품카드·가격표 애니메이션 쇼츠 | Node 22+, ffmpeg, Chrome(렌더용). 사용 통계 전송은 시작 시 "no"라고 하면 생략 |
| `geo/`, `geo-*/` | zubair-trabzada/geo-seo-claude (989cae0, MIT) | AI 검색(ChatGPT·Perplexity·구글 AI 요약) 노출 점검 + SEO 감사·보고서 | `pip install requests beautifulsoup4 lxml` (PDF 보고서는 playwright 추가) |

뺀 것: claude-video 빌드 스크립트, geo-update(외부에서 자동 업데이트 받는 스킬), geo 웹 대시보드(flask), 각 테스트 폴더.

원칙(CLAUDE.md 우선): 무료 경로만 사용, 유료 키는 Chairman 승인 전 쓰지 않음.
