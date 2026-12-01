# YouTube persistent connections

## Owner clarification — 2026-12-02 KST

These are three separate destinations, never interchangeable:

| Owner channel name | Editorial purpose | Exact channel ID | Credential destination |
| --- | --- | --- | --- |
| Nasa_Space / NASA_XFILES | Space knowledge | UCtNLZO07Oh3UnXPI2CjOgNg | YOUTUBE_OAUTH_{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN}_NASA_SPACE_TIMES |
| seoul_jisoo1 / Seoul_Jisoo1 | Shopping | UCAizx0tPkRSol8sIhanN_QQ | YOUTUBE_OAUTH_{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN}_SHOPPING_SEOUL_JISOO1 |
| Seoul_Journal1 / 서울저널 | Politics and current affairs | UChRUdHZlXSjftAqBtdDNEWA (prior authenticated API observation, December 1) | Existing SEOUL_JOURNAL_YOUTUBE_* credentials; preserve |

The Google OAuth application's display name `SEOUL JOURNAL` does not identify
the destination channel. The current recovery targets only NASA and shopping;
it must never replace Journal credentials or change channel IDs based on app name.
Require a working refresh token and an exact singleton `channels.list(mine=true)`
ID match before writing the matching dedicated triplet in `youtube-channels`.

Current December 2 checkpoint: owner requires YouTube work to be assigned to the
existing Antigravity Boss and swarm, while this assistant continues SNS. NASA now
requires a separate OAuth application, not just a separate token profile. Cloud
project creation is blocked by the observed project quota. No existing unrelated
project was repurposed and no Journal application was renamed. The old shared-app
loopback flow was stopped; NASA and shopping remain unverified/unsaved by this
recovery session. The local recovery script now rejects NASA configuration that
reuses the shared Journal client or project, with no fallback. Secret metadata
before recovery: NASA triplet last updated November 12; shopping CLIENT_ID
December 1 and REFRESH_TOKEN September 30, with no dedicated CLIENT_SECRET.
These timestamps are metadata, not proof that existing credentials work.

Verified 2026-09-24 KST. Reuse stored connections; do not ask the user to authorize again unless an actual revocation or new scope requires it.

## Verified coverage
Playlist 5 and knowledge 5: all ten channel identities verified with actual API responses. Windsor provides 15 selected channels, plus two direct Analytics connections (romantic UCbJfEtsffpgI5MsKkB7BYvQ and healing UC7yEsLM-HoXudngrD-4FIqg): 17 active collection connections.

- CAFE_MOZART: `UC7jOhyMa-FIrzZuea97z1Pw`
- Spanish Survival: `UC9mvVEdL9Tllkit5v2Qv8UQ`
- Seoul_Jisoo1: `UCAizx0tPkRSol8sIhanN_QQ`
- Italian Survival: `UCK8B-BM09Cz-ockaQYLL5LA`
- German Survival: `UCKF98zgzm7YRWlyMaoJJKIQ`
- CAFE_KPOP: `UCKZsfAWyCmY0jckf4IWZrqw`
- SILENT_ERA_FILM: `UCLvy6kSpC8-7o3hnSrfQ47g`
- HISTORY_TV_TODAY: `UCVBvZwodUF4s57KeNicxQ3w`
- CAFE_STARBUCKSVIBES: `UC_e-sbLkVgwJNYEeobolNog`
- 서울국제대학-TOPIK센터: `UCdA24IuR-JE7qButWv5jLqA`
- INVENTION_STORY1: `UCgNj-yS93A_fOHXXvG49fww`
- French Survival: `UCmt8f9yUT6iTxBys8eH4-Cg`
- English Survival: `UCrjkKWMHzAAvpLIFgHnwcWg`
- NASA_XFILES: `UCtNLZO07Oh3UnXPI2CjOgNg`
- RETRO_USA1: `UCwh49EokdWFJqYFE_zA6XDQ`

## Runtime — GitHub-only target

- VPS systemd collection and server-local runtime files are retired. Do not use /opt/korea365 or /etc/korea365.
- GitHub-hosted workflows must use the youtube-channels environment and scoped GitHub Actions secrets.
- The current youtube-github-worker.yml is manual-only, one channel per run, and blocked unless YOUTUBE_COST_HOLD is explicitly false and the operator confirms publication.
- The worker is not considered production-verified until a read-only OAuth check confirms the exact locked channel ID and a permitted canary returns a verified receipt.
- Analytics collection must be implemented as a GitHub Actions workflow with explicit artifacts/receipts; no old VPS timer should be treated as active.
- Never commit tokens, API keys, full OAuth URLs, or secret JSON. This record lists only public channel IDs and connection metadata.
- This is analytics connection documentation, not publishing authorization. Channel IDs are the identity source; display names are not.

## Recovery
Read this record first, then check the timer and latest evidence. Retry stored credentials before asking for login. Never put tokens, API keys or full OAuth URLs in this repository. Do not claim that a third-party trial is permanent free operation.
