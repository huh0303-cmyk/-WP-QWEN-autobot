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

## Repair phase and focused validation
- Reproduced affiliate validator AssertionError on shared policy version 11. Updated validator to require v11 plus the approved weekly-rotation/category invariants; policy values unchanged. Validator and preflight now execute locally. Preflight's old social inventory still reports historical zero connections; it is not live credential evidence.
- Found a real editorial defect in today's newly published JobInKorea post 1716: the fallback selector replaced a US work-visa topic with a UK Skilled Worker topic. Added a Korea-specific jurisdiction check at both topic selection and final WordPress write. It preserves Korea/UK comparisons with actual Korea context. The exact post will be backed up and moved to draft by publishing-recovery-check.yml; no post/media deletion.
- Blogger pilots: 47466813799 published post 4890931888428215965 at https://koreawedding365.blogspot.com/2026/12/understanding-korean-wedding-costs-and.html ; 47466818969 published post 7231794512623329967 at https://glow.k-health365.com/2026/12/blog-post_05.html . Both report public HTTP200 and marker/title check. Independent current HTTP verification remains required.
- WordPress pilots: 47466823278 returned JobInKorea post 1716 (off-topic, requires hold); 47466827565 returned a Koreainvest365 post. Workflow success alone does not satisfy editorial acceptance.
- New TikTok creator-info preflight compares the exact two canonical handles and checks video.publish availability without uploads. TikTok upload path now persists an init reservation and publish_id beside the video, checks exact creator/available privacy before init, polls final status, and distinguishes processing/inbox/private/public. Only PUBLISH_COMPLETE plus public post IDs satisfies public result. An uncertain receipt prevents blind reupload. Existing SELF_ONLY default unchanged. Receipts must be restored from workflow artifacts across ephemeral runners; this is not a newly enabled unattended TikTok schedule.
- Official TikTok status contract: https://developers.tiktok.com/docs/en/content-posting-api-reference-get-video-status ; creator check: https://developers.tiktok.com/docs/en/content-posting-api-reference-query-creator-info .
- Validation: 32 focused Blogger/scheduler/scope tests passed. Additional TikTok/status/language-routing/scope/scheduler tests 27 passed; Python compilation, YAML parse and git diff --check passed. These are overlapping focused suites, not 59 unique tests.
- london-web-publisher branch codex/publish-state-repair-20261205 fixes Blogger draft-then-publishDate scheduling and post-create status readback for both Blogger and WordPress. Its 6 Node tests pass after an initial CRLF patch mismatch was caught and corrected. Actual UI publication remains distinct from these tests.
- Latest YouTube production failures: shopping 47429538110 incomplete OAuth client pair; Journal 47425541672 zero of five reusable politician photos; nine-language 47412001095 Fish HTTP401 and Spanish native-voice service returned no audio. Do not bypass source-rights or voice-policy checks to fill a quota.
