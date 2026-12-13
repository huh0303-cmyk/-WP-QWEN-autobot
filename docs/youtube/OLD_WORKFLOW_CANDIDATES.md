# 옛 유튜브 워크플로 정리 (2026-12-13)

## 처리 결과 (2026-12-13, 총장님 지시 "Edge 쓰는 것·말한 것과 어긋나는 것 싹 다 바꿔")

- **끔(GitHub에서 disable, 파일은 그대로):** k365-daily-card-shorts.yml(쇼핑 6채널, Edge), youtube-github-scheduler.yml(매시간, Edge), history-six-stage-private.yml(Edge 설치 + 옛 날짜별 형식). 셋 다 Qwen3-TTS로 다시 만들기 전에는 켜지 않음.
- **Qwen3-TTS로 전환:** youtube-health-shopping-daily.yml + scripts/channel_long_video.py — 작업 안에서 무료 Qwen3-TTS 서버(scripts/tts/qwen3_local_server.py)를 띄워 사용. Edge 완전 제거. ElevenLabs는 ALLOW_ELEVENLABS=1일 때만(유료라 총장님 승인 필요). Fish Audio는 ALLOW_FISH_AUDIO=1일 때만.
- **규칙 맞춤:** 건강 채널 업로드는 비공개만(수동 실행의 public 선택지 제거), 매일 → 약 2~3일에 한 번 랜덤.
- **공용 TTS 모듈:** scripts/tts_provider_priority.py에서 Edge 제거.
- **검사 뒤집기:** tts-free-policy.yml — 이제 Edge를 설치하는 워크플로가 있으면 실패.
- **보관:** 아래 C·D 목록 48개를 `archive/youtube-workflows-2026-12-13/`로 옮김(삭제 아님, 그 폴더에서는 실행되지 않음). 테스트 3개의 경로도 보관 폴더로 바꿈.
- **서울몰 링크:** 실제 링크는 전부 서울샵(…/s/seoulshop). 'seoulmall'은 코드 안 변수 이름으로만 남아 있음.

---

새 기준: [CURRENT.md](CURRENT.md) (29개 채널, 2026-12-13 통화 확정).
**이 목록은 후보일 뿐입니다. 총장님이 목록을 보고 "지워"라고 하시기 전에는 아무것도 지우거나 끄지 않았습니다.**

조사 방법: `.github/workflows/*.yml` 271개 중 유튜브·영상·TTS 관련 파일을 골라 상태(켜짐/꺼짐), 자동 실행(cron), 마지막 실행, `pip install edge-tts` 여부를 GitHub API와 파일 내용으로 확인. "Edge"는 워크플로가 edge-tts를 설치하거나 대체 목소리로 쓰는 경우.

## A. 지금 켜져 있고 Edge TTS를 쓰는 것 — 가장 먼저 처리할 것

| 파일 | 하는 일 | 자동 실행 | 마지막 실행 | 메모 |
|---|---|---|---|---|
| k365-daily-card-shorts.yml | 쇼핑 6채널(Global Pick, K-life, K-health, K-trip, K-Beauty, Seoul Jisoo) 카드 쇼츠 | 하루 6번 | 12-13 실패 | edge-tts로 목소리 생성 (`scripts/k365_card_shorts.py`). 시트 규칙과 전혀 다름 |
| youtube-github-scheduler.yml | 유튜브 캘린더 예약 실행기 | 매시간 17분 | 12-12 성공 | edge-tts 설치 |
| youtube-health-shopping-daily.yml | Health Clinic USA / Japan 롱폼 | 매일 2번 | 12-12 성공 | 목소리 순서 Fish Audio → Qwen3-TTS → **Edge 대체**가 남아 있음. 업로드는 비공개. 시트는 2~3일 랜덤·4명 목소리 → **지우지 말고 고칠 대상** |

## B. 켜져 있고 새 기준과 대체로 맞는 것 — 유지

| 파일 | 채널 | 메모 |
|---|---|---|
| topik-longform-daily.yml | 서울국제대학-TOPIK센터 | Qwen3-TTS, 비공개, 매일 19:07 KST |
| city-walk.yml | K-trip 도시 롱폼 | 비공개. 시트상 K-trip 주력은 이제 호텔 쇼츠(도시 롱폼 유지 여부 확인 중) |
| cafe-mozart-publish.yml | CAFE_CLASSIC1 (옛 핸들 cafe_mozart) | 퍼블릭 도메인 연주, 비공개 강제 검사 있음. 시트상 공통 음파 추가 필요 |
| history-six-stage-private.yml | HISTORY_TV2 (추정) | 날짜별 'TODAY IN HISTORY' 방식 → 시트는 '주요 사건별 3분 스팟'으로 바뀜. 다시 만들 대상 |
| audit-youtube15.yml | 15채널 읽기 전용 점검 | 매일. 유지 |
| emergency-privacy-lockdown.yml | 비상시 전 채널 비공개 전환 | **안전장치라 유지 권장** |

## C. 이미 꺼진 것 — 지워도 되는 후보 (Edge 표시는 Edge 사용)

| 파일 | 하는 일 | 마지막 실행 |
|---|---|---|
| seoul-journal-political-shorts.yml (Edge) | 서울저널 정치 쇼츠 하루 3편 | 12-12 |
| seoul-journal-celebrity-shorts.yml (Edge) | 서울저널 연예 쇼츠 | 12-12 실패 |
| seoul-journal-daily-shorts.yml (Edge) | 서울저널 일일 쇼츠 | 11-17 |
| seoul-journal-auto-publish.yml (Edge) | 서울저널 자동 정치 쇼츠 | 실행 기록 없음 |
| seoul-jisoo-daily-shorts.yml (Edge) | Seoul Jisoo 이슈 카드 쇼츠 | 12-10 실패 |
| youtube-language-adjectives-daily.yml (Edge) | 9개 언어 SOS 단어 쇼츠 | 12-12 실패 |
| youtube-github-worker.yml | 캘린더 작업 실행기 | 12-05 |
| youtube-fleet-watchdog.yml | 채널 인증 감시 | 12-11 실패 |
| cafe-healing-publish.yml | CAFE HEALING 발행 | 11-04 실패 |
| cafe-healing-github-scheduler.yml | CAFE HEALING 예약 | 11-06 실패 |
| london-social-affiliate-10-links.yml | SNS·유튜브 제휴 링크 10개 | 12-08 |

## D. 켜져 있지만 손으로만 돌리는 것(점검·테스트·일회성) — 정리 후보

Edge 사용: github-only-youtube-worker-tests, seoul-journal-kimjongin-remake, seoul-journal-korean-voice-test, seoul-journal-randomized-shorts(공개 전환용), topik-longform-weekly(8-23 실패), topik-quiz-daily(9-09 실패), youtube-language-privacy-batch, youtube-prepared-topik-lesson.

**주의 — tts-free-policy.yml:** 이 검사는 코드에 `edge_tts`가 **있어야** 통과합니다. 새 규칙(Edge 금지)과 정반대라 고치거나 지워야 합니다.

Edge 없음: audit-clean-language-duplicates(매주 월요일 자동, 12-07 실패, 언어 쇼츠 중복 정리), diag-youtube-scope, elevenlabs-voice-audition, fish-audio-smoke-test, japanese-survival-duplicate-cleanup, language-beginner-quiz, one-off-archive-channel-identity-discovery, one-off-archive-channel-upload-demo, one-off-final-25-channel-report, one-off-youtube-handle-lookup, one-off-youtube-recent-uploads, playlist-metadata-regression, private-existing-health-videos-2026-10-24, seoul-jisoo-youtube-auth-preflight, seoul-journal-exact-auth-preflight, seoul-journal-oauth-diagnosis, seoul-journal-oauth-reauthorize, seoul-journal-studio-check, youtube-calendar-forensic, youtube-calendar-prepare-one, youtube-calendar-quarantine, youtube-description-scope-preflight, youtube-health-auth-preflight, youtube-language-auth-preflight, youtube-ten-auth-preflight, cafe-romantic-calendar-audit, cafe-romantic-calendar-seed, cafe-romantic-preflight, cafe-romantic-thumbnail-refresh.

## 스크립트 (scripts/)

`scripts/`의 파일 666개 중 edge-tts를 쓰는 파이썬 16개:
build_topik_sns_lesson.py, channel_long_video.py(건강 롱폼, Edge 대체), curio_longform.py, health_clinic/src/tts_free.py, health_longform.py, k365_card_shorts.py, seoul_jisoo_news_shorts.py, seoul_journal_news_shorts.py, seoul_journal_shorts_pipeline.py, seoul_journal_voice_test.py, sj_av.py, survival_adjective_short.py, topik_quiz_longform.py, topik_quiz_shorts.py, tts_provider_priority.py, youtube_video_pipeline_legacy.py.

유튜브 업로드 코드가 있는데 워크플로가 직접 부르지 않는 스크립트(정리 후보, 다른 스크립트가 불러 쓰는지는 지우기 전에 다시 확인): apply_thumbnail_bank_to_live_videos.py, curio_upload.py, health_clinic/src/drive_utils.py, health_clinic/src/script_queue.py, health_clinic/src/youtube_uploader.py, render_romantic_review.py, revise_romantic_single_couple.py, seoul_journal_news_shorts.py, seoul_journal_publish_package.py, upload_mbb_kpop_ready.py, youtube_playlist_maker_legacy.py.

## 제안 순서

1. A의 k365-daily-card-shorts, youtube-github-scheduler를 먼저 끄기(지우기 전 단계).
2. youtube-health-shopping-daily의 Edge 대체를 빼고 2~3일 랜덤으로 고치기.
3. tts-free-policy를 "Edge가 있으면 실패"로 뒤집기.
4. C·D를 `archive/` 폴더로 옮기거나 지우기 — 총장님 답 받은 뒤.
