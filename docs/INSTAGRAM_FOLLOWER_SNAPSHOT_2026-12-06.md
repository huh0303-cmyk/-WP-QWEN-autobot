# Instagram 6개 계정 팔로워 스냅샷 — 2026-12-06 KST

- 조회 시각: 2026-12-06 03:05~03:08 KST (공개 프로필 페이지의 og:description 값, 로그인된 브라우저에서 읽음)
- 계정 기준: `config/SNS_SIX_BRAND_IDENTITY_LOCK_2026-11-21.json`, `config/SOCIAL_ACCOUNT_MASTER_2026-12-02.json`
- 공식 API 수집(`data/social_metrics_history/2026-12-05.json`)은 6개 모두 `auth_needed`(토큰 401/누락)라 팔로워가 비어 있음. 아래 값은 공식 인사이트가 아닌 공개 프로필 표시값.

| 브랜드 | URL | Meta 프로필 ID | 표시 이름 | 팔로워 | 팔로잉 | 게시물 |
|---|---|---:|---|---:|---:|---:|
| Korean SOS | https://www.instagram.com/korean_sos1/ | 17841410825136018 | Seoul Topik | 3,414 | 5 | 581 |
| English SOS | https://www.instagram.com/english_sos1/ | 17841441355349874 | english_pick | 7 | 5 | 2 |
| Japanese SOS | https://www.instagram.com/japanese_sos1/ | 17841411813216531 | Japanese SOS | 9 | 5 | 1 |
| Chinese SOS | https://www.instagram.com/chinese.sos1/ | 17841411010918367 | chinese_sos1 | 4 | 7 | 0 |
| Seoul Jisoo | https://www.instagram.com/seoul_jisoo1/ | 17841404970616486 | Seoul_Jisoo1 | 8 | 5 | 2 |
| 서울저널 | https://www.instagram.com/seoul_journal1/ | 17841449179626171 | (없음) | 4 | 6 | 6 |

합계 팔로워: 3,446

## 운영 대상이 아닌 옛 핸들 (2026-11-21 잠금에서 폐기)
- 공개 프로필 응답이 있었던 것: `@english_pick`(팔로워 1), `@seoul_health365`(2), `@seoul_life365`(1)
- 프로필 메타데이터가 나오지 않은 것(이름 변경/비활성 여부 미확인): seoul_topik, sis_topik1, seoul_jisoo, japanese_pick, japanese_survival1, englishsurvival1, english_pick1, seoul_chris1, seoul_chris, seoul_trip365, seoul_item365, sis_language, sis_english1, sis__topik

## 미해결
- 6개 계정 모두 Graph API 토큰 재발급 필요(korean/english/japanese/seoul_jisoo/seoul_journal: 401, chinese: 키 누락). 재발급 전에는 자동 팔로워 수집 불가.
