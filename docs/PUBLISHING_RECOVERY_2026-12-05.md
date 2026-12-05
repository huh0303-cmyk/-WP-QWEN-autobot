# All-platform publishing recovery — 2026-12-05 KST

## Owner request
Repair WordPress, Blogger, YouTube, TikTok, Instagram, Threads and Facebook publishing for the destinations shown on control.korea365.org. Preserve destination identities, paid-service restrictions, quality gates and duplicate protection.

## Verified repository identity
- `huh0303-cmyk/london-web-publisher` (repository ID 1478965502, main) is the owner's current default London Project identity, explicitly recorded in its AGENTS.md on December 3. Earlier December 3 recovery text calling only `-WP-QWEN-autobot` the operating repository is incomplete and superseded by this verified mapping.
- GitHub Pages API confirms control.korea365.org is still served by `huh0303-cmyk/-WP-QWEN-autobot`, main:/docs.
- Actual multi-platform scheduled publisher workflows and credentials are in `-WP-QWEN-autobot`; london-web-publisher currently has only Pages deployments and browser-driven Blogger/WordPress modules. Do not claim moving a project label moves production jobs or secrets.
- Working checkout: codex/all-publishers-recovery-20261205 from origin/main d085eba4a. Original LondonProject contains unrelated local changes and was left intact.

## WordPress and Blogger
- Daily floor run 47347149904: WordPress 4 public verified /22, Blogger 5/33 at its check time, not a final whole-day count. Other destinations were due/dispatched/running. jobkorea365.com inventory failed TLS verification; no insecure bypass.
- Most recent sampled WP child runs 47347239525, 47347230197, 47346634350, 47346618970 succeeded; Blogger 47347225758, 47347214093 succeeded, 47346606853 failed. Public receipts still require inspection.
- Current generation code already repairs rejected Blogger length drafts and removed the legacy English 800-word minimum. Do not reintroduce that conflict.
- Shared affiliate policy is version 11, while affiliate-engine/validate_config.py asserts version 9; this causes nightly preflight 47460604437 to fail before producing its report. Repair validator against current approved policy, not policy rollback.
- Daily floor recovery dispatched: 47466774466. Its own success is dispatch evidence only.

## Instagram, Threads and Facebook
- Auth run 47444762225: Instagram 0/6 exact identities verified (five HTTP401/OAuth190; Chinese missing token). Threads english_sos1, japanese_sos1 and seoul_jisoo1 verified; Korean and Chinese HTTP401; Journal token missing. These are dated observations, not permanent account state.
- Publisher 47464241367 fails visibly for Instagram Journal HTTP401 and missing Threads Journal. Per-account isolation already exists; do not remove it or suppress incomplete results.
- Facebook daily run 47430500720: both English and multilingual Page authentication failed. Prior December 3 successful receipts do not prove current credentials valid.
- Connected Metricool brand query now exposes TikTok seoultopik and YouTube UCdA24IuR-JE7qButWv5jLqA only; do not assume old Facebook/Instagram connections persist.

## YouTube and TikTok
- Fleet OAuth run 47461089184: 19 sampled channels verified; NASA invalid_grant, shopping invalid_client. No new video from this read-only run.
- TikTok supported API path exists in scripts/social_publish.py but is wired to a manual review-only TOPIK workflow; it defaults to SELF_ONLY and reports file upload acceptance without final publishing status. A queued upload must not be called public.

## Execution tools
Desktop Commander plus PowerShell used for local work. Orca command was found but its native launcher cannot be located: `Unable to locate the native Orca CLI launcher ... resources/bin/orca.exe`. Current Codex/GitHub execution continues under the documented fallback; no Orca workers are claimed running.

## Pending
Inspect newly triggered read-only auth/health outputs; repair confirmed code defects; run focused tests and deployed pilot; reconcile per-destination public receipts. Owner-controlled OAuth consent may be required for API-rejected credentials; never request secrets in chat or commit them.
