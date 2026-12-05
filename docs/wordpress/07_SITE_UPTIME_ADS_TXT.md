# 7. 사이트 접속·ads.txt 담당 (Site Uptime & ads.txt)

**기준일 2026-12-06** · "사이트를 찾을 수 없음/다운" 판정과 ads.txt "찾을 수 없음"을 막는다.

## 매일 확인 (GitHub Actions + 어사이드 화면 확인)
| 항목 | 통과 기준 |
|---|---|
| `https://도메인/` | 200, 리디렉션 1회 이하, 최종 호스트가 애드센스에 등록한 도메인과 같음 |
| `http://` → `https://` | 301 |
| `www` ↔ 루트 | 둘 중 하나로 301 통일, 둘 다 살아 있음 |
| SSL 인증서 | 유효, 만료 14일 이상 남음, 호스트명 일치 |
| `https://도메인/ads.txt` | 200, `text/plain`, `google.com, pub-3456727916386941, DIRECT, f08c47fec0942fa0` 한 줄 포함, 리디렉션 없이 |
| robots.txt | Googlebot·Mediapartners-Google 차단 없음 |
| 응답 시간 | 5초 이하 |

## 지금 걸린 곳
- **jobkorea365.com**: 2026-12-05 ConnectTimeout / SSLError, 2026-11-24 DNS NXDOMAIN 기록. 애드센스 ads.txt "찾을 수 없음", 상태 "준비 중(리뷰 요청됨)". → 기술실장이 DNS·호스팅·인증서 원인 확인, 고칠 때까지 이 사이트 발행 중지 권장.
- ki-korea.com, sis-korea.com: 은퇴 사이트인데 애드센스 목록에 남아 ads.txt "찾을 수 없음". → 애드센스에서 삭제 후보(삭제는 총장 확인 후).

## 고친 뒤
- 접속 정상 72시간 유지 확인 → ads.txt는 구글 재수집까지 며칠 걸릴 수 있음. 애드센스 표에서 "승인됨"으로 바뀌는지 매일 기록.
