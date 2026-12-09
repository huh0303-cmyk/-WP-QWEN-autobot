# Blogger33 daily audit — 2026-12-09 KST

- Scheduled check at approximately 23:53 KST. Strict read-only SSH to `root@187.127.121.57` with the established identity file failed before any remote command: `REMOTE HOST IDENTIFICATION HAS CHANGED`.
- Presented ED25519 fingerprint: `SHA256:xGz5BAS5YPG5zrRx8d/ugCTdNg10MhDFavjKmUrXGQg`; existing `known_hosts` ECDSA entry is flagged on line 3. This fingerprint is the same unverified replacement reported in prior audits. Its legitimacy has not been independently established.
- Consequently `korea365-blogger33-daily.timer`, the `2026-12-09` 33-target schedule, all 33 transient service results, publication-key duplicates, OAuth/API errors, and `/opt/korea365/artifacts/blogger-33-public-results.json` remain unverified. Failed blog keys cannot be identified from server evidence.
- No `publish-blogger-33-now.yml` dispatch, retry, manual publication, host-key bypass, or `known_hosts` edit occurred.
- Next action: independently confirm the VPS host fingerprint through the trusted provider console, restore strict SSH trust, then repeat the read-only audit. Check same-date publication markers and public URLs before any selective recovery.
- Record time: 2026-12-09 23:56:14 +09:00.
