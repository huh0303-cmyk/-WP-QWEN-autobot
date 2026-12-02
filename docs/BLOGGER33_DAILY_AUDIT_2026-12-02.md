# Blogger33 daily audit — 2026-12-02 23:52 KST

- Strict read-only SSH to `root@187.127.121.57` failed with `REMOTE HOST IDENTIFICATION HAS CHANGED`. Presented ED25519 fingerprint: `SHA256:xGz5BAS5YPG5zrRx8d/ugCTdNg10MhDFavjKmUrXGQg`, matching the still-unverified fingerprint observed November 16–23. The client reports the conflicting ECDSA entry at `known_hosts:3`. Host-key checking and `known_hosts` were not changed.
- Timer enabled/active state, exact 33-target 2026-12-02 schedule, transient service outcomes, publication-key duplicates, OAuth/API errors, and `/opt/korea365/artifacts/blogger-33-public-results.json` remain unverified. Failed blog keys cannot be identified from trusted server evidence.
- No GitHub Actions dispatch, retry, manual publication, or production mutation occurred.
- Next: independently verify the VPS host fingerprint through a trusted provider/server channel, restore trusted SSH, and repeat the read-only audit. Check same-date markers and public posts before selective recovery. Never dispatch `publish-blogger-33-now.yml`.
