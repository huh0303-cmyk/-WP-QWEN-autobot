# Blogger33 daily audit — 2026-12-13 KST

- Check time: 2026-12-14 03:34:14 +09:00 (2026-12-14 KST; delayed scheduled check of the completed December 13 publication day).
- Target: root@187.127.121.57, using BatchMode and StrictHostKeyChecking with the established SSH identity.
- Result: connection rejected before any remote command with REMOTE HOST IDENTIFICATION HAS CHANGED. Presented ED25519 fingerprint: SHA256:xGz5BAS5YPG5zrRx8d/ugCTdNg10MhDFavjKmUrXGQg; local known_hosts reports an offending ECDSA key at line 3. This is the same unverified replacement fingerprint recorded in earlier audits.
- Unverified: korea365-blogger33-daily.timer enabled/active state; exact 33 unique targets in /opt/korea365/data/blogger33-schedules/2026-12-13.json and the new December 14 schedule; all 33 transient service outcomes; /opt/korea365/artifacts/blogger-33-public-results.json; publication-key duplicates; OAuth/API errors and public post receipts. Failed blog keys cannot be identified.
- No GitHub Actions publish-blogger-33-now.yml dispatch, publication retry, manual publication, host-key bypass, or known_hosts change.
- Next action: independently verify the VPS SSH fingerprint through the hosting provider console or another trusted server channel; restore a trusted strict SSH path; rerun the read-only audit. Before any selective recovery, verify the date's publication markers and public URLs to prevent duplicates.
