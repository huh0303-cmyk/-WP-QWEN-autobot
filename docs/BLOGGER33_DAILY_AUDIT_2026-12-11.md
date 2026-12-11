# Blogger33 2026-12-11 daily audit — SSH identity unverified

- Task ID: `blogger33-daily-audit-20261211-2350-kst`.
- Check time: 2026-12-11 23:49–23:53 KST (Asia/Seoul).
- A strict, read-only SSH attempt to `root@187.127.121.57` used `BatchMode=yes`, `StrictHostKeyChecking=yes`, and an 8-second connection timeout. It failed before any remote command with `REMOTE HOST IDENTIFICATION HAS CHANGED`.
- The server presented ED25519 fingerprint `SHA256:xGz5BAS5YPG5zrRx8d/ugCTdNg10MhDFavjKmUrXGQg`; the client reported an offending ECDSA key at `known_hosts:3`. This matches the still-unverified fingerprint in prior daily audits. No independent provider confirmation was available in this run. Host-key checking and `known_hosts` were not changed.
- Therefore the `korea365-blogger33-daily.timer` enabled/active state, the 2026-12-11 schedule's exact 33 unique targets, all 33 transient service outcomes, same-date publication-key duplicates, OAuth/API errors, and `/opt/korea365/artifacts/blogger-33-public-results.json` remain unverified. Failed or missing blog keys cannot be identified from server evidence.
- No `publish-blogger-33-now.yml` dispatch, retry, manual publication, or production mutation occurred.
- Next: independently verify the VPS SSH fingerprint through the trusted provider/server console, restore strict SSH, repeat the complete read-only audit, and verify same-date publication markers and public post URLs before any selective recovery.
