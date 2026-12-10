# Blogger33 daily audit — 2026-12-10 KST

- Task: blogspot-33-1; check time: 2026-12-10 23:52 KST.
- Strict read-only SSH to root@187.127.121.57 used BatchMode=yes and StrictHostKeyChecking=yes. It failed before any remote command: REMOTE HOST IDENTIFICATION HAS CHANGED. The offered ED25519 fingerprint was SHA256:xGz5BAS5YPG5zrRx8d/ugCTdNg10MhDFavjKmUrXGQg; known_hosts reports an offending ECDSA key at line 3. This is the same replacement fingerprint documented in recent audits, still not independently verified.
- Therefore the korea365-blogger33-daily.timer enabled/active state, /opt/korea365/data/blogger33-schedules/2026-12-10.json exact 33 unique targets, 33 transient service outcomes, /opt/korea365/artifacts/blogger-33-public-results.json, same-date publication keys, and OAuth/API errors are unverified. Failed or unpublished blog keys cannot be identified from evidence.
- No host-key bypass, known_hosts edit, GitHub Actions publish-blogger-33-now.yml dispatch, retry, or manual publication occurred.
- Next: independently verify the VPS fingerprint through a trusted provider console, restore strict SSH, then perform the full read-only audit. Check publication-key markers and public URLs before any selective recovery to avoid duplicate posts.
