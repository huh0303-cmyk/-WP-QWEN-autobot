# YouTube control workflow repair — 2026-12-01 KST

## Scope and evidence checkpoint

- User authorized inspection, code/config repairs, OAuth/channel verification and a real private upload test; no new public release is authorized by this session. Never print or commit credentials.
- `huh0303-cmyk/London-Project` could not be resolved by the existing GitHub CLI identity or GitHub connector repository search. The existing working copy, live control-page links and GitHub Pages configuration identify `huh0303-cmyk/-WP-QWEN-autobot`. Reuse its existing secrets and channel registry.
- Isolated branch `codex/youtube-private-workflow-20261201` starts at fetched main `88860a8b`; unrelated uncommitted changes in the user's older working copy are preserved.
- Read current entrypoint, AGENTS.md, operation policy, working agreement and relevant activity records. Current execution is GitHub-only; retired VPS queues and SSH are not recovery targets.
- Remote Desktop Commander confirms ChrisHUH online and runs PowerShell. Python Playwright, PyAutoGUI, pytest and Google API client packages are available locally.
- Live Playwright navigation to `https://control.korea365.org/` returns HTTP 200, title `런던프로젝트 통제실`. GitHub Pages API confirms `main:/docs`. The page displays 23 YouTube accounts but lacks a direct YouTube workflow entry in top navigation; social rows link to generic SNS settings.
- Current core executor registry has ten distinct locked channel IDs. Other thirteen displayed channels use separate executors; ten verified core channels must not be reported as all 23 verified.
- Environment read-only evidence: `YOUTUBE_AUTO_PUBLISH_ENABLED=true`, `YOUTUBE_COST_HOLD=false` (updated November 9). Older outage notes saying these are unknown are historical. No variables or secrets were changed; no secret values were read.
- Worker runs `46384255848`, `46350237578`, `46342764516`, `46333519744` failed. Latest run failed in execution; root cause remains under inspection.
- Code findings: generic dispatch sends `confirm_publication=true`; only History has a private-only override. Worker OAuth refresh does not prove exact identity before rendering. Missing calendar rows bypass duplicate checks. Dashboard writer does not insert a missing job item. Uploaded-but-unverified evidence needs preservation before retry.

## Next actions

Implement an explicit private-only test path reusing channel profiles and secrets, verify OAuth and locked identity before rendering, preserve ambiguous upload evidence, publish sanitized workflow state to the existing Pages dashboard, run focused failure-path tests and live private canary. Record live results separately from code completion.

## Repair checkpoint and live OAuth evidence

- Existing read-only audit run `46654482747`: GLOBALMUSIC and HEALING passed; NASA_SPACE_TIMES, KPOP, RETRO_REELS_TIMES, STARBUCKS, MBB, INVENTION_TIMES, SILENT_ERA_TIMES, HISTORY_TODAY_TIMES all returned `invalid_grant`. These eight need exact-channel reauthorization; do not bypass or substitute another channel token.
- Latest History failure artifact identifies malformed generated JSON (`JSONDecodeError: Expecting comma delimiter`) in the archive production path, before upload. This is separate from current OAuth failure.
- Implemented a private diagnostic flow with original four-second color bars and silence, locked channel verification, explicit confirmation, a durable pre-upload marker, preserved video ID and post-upload exact-channel/private/processing verification. Ambiguous attempts block future uploads, including across dates. It reuses existing environment secrets; no paid generation APIs.
- Manual production workflow now defaults to private. Dashboard dispatch explicitly requests private and accepts existing caller signatures. Exact identity check now precedes calendar claim and render. Unpersisted fallback/missing calendar rows no longer bypass duplicate protection. Worker dashboard inserts missing job records. Existing approved scheduled-public policy is unchanged; none was dispatched in this session.
- Added a Pages status panel and sanitized durable per-channel status. Credential/request/session-URL data is never written to the dashboard.
- Local focused verification: 40 tests passed; JavaScript syntax, workflow YAML parse and diff checks passed. Live diagnostic and production/editorial rendering remain unverified at this checkpoint.
- Owner confirmed availability to complete Google account selection/login when a reauthorization screen is prepared.
