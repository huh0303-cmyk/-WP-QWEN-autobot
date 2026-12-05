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

## Deployed verification and follow-up
- PR343 merged as 7ebc407dae1baa08b5b8ed2367cfdf61b7adbd45; london-web-publisher PR2 merged as 22797ddbd57bdc9cb087c2d4bcd43788a46e0bd7. Both fetched/queried back. Web Pages deployment 47468868560 succeeded; public lib/blogger.js HTTP200 contains publishDate and saved-state validation.
- Exact corrective run 47468873717 backed up JobInKorea1716, changed only its status to draft, and verified content/featured media preserved. Public GET subsequently returned401. The exact daily claim for run47466823278 was marked FAILED with the verified hold reason by commit b78aa71f93adcb86ff51c229d8bd76c665a01459, permitting its one bounded in-scope retry (47469197001). No other site's daily state was reset.
- The fixed affiliate preflight passed in deployed run47468877631. Its legacy inventory-only connection/catalog counts must not be read as live auth results.
- New Threads publications verified by API receipts: seoul_jisoo1 https://www.threads.com/@seoul_jisoo1/post/DgjOY8MIdaw (47468690135; other accounts still failed); English https://www.threads.com/@english_sos1/post/DgjOzdFERrD and Japanese https://www.threads.com/@japanese_sos1/post/DgjO1AhEb4B (47469032790, successful bootstrap). No duplicate second language lesson was posted.
- TikTok correction: connected Metricool brand7080348 confirms its EXISTING December5 09:33 KST public TOPIK lesson4, post7715611497778384149: https://www.tiktok.com/@seoultopik/video/7715611497778384149 . This session did not create it. Do not duplicate it. Direct posting tokens are absent in the checked social-publish path for both canonical TikTok handles; English is not in the current Metricool brand.
- Fresh auth47469243758 confirms Facebook0/3, all HTTP401/OAuth190 subcode460; Instagram0/6; Threads3/6. Existing Chrome profile reaches the Facebook login form with empty credentials, so owner login is required before Meta credential recovery. No passwords requested/read or credentials saved through the browser.
- Independently fetched all public URLs from downloaded successful child receipts. Snapshot currently confirms at least WordPress6 and Blogger12 accepted new posts; full evidence is docs/evidence/publishing-receipts-recovery-2026-12-05.json. This count excludes rejected draft1716. More completed receipts may be added before final report.
- YouTube exact-channel public-feed inventory saved for24 registered channels: 23 feeds observed, NASA unavailable. Feed author URL and each entry's full UC ID are checked; the outer channelId can omit the UC prefix, so an initial overly strict outer-ID diagnostic was corrected before saving evidence. Public feed results are not OAuth/upload proof.
- Scheduler47463913095 has AUTO_ENABLED=true and COST_HOLD=false but no due row. Read-only forensic47469455034 confirms no December5 Romantic row; 47469458390 confirms History row2680 at10:00 remains ready/unclaimed. Do not manufacture an upload success from scheduler green status.
- Follow-up code: accept current-day unclaimed YouTube slots for60minutes to match the hourly :17 scheduler (old30minutes dropped :45 slots at next :17). Never dispatch previous-day dated content. Restore missing future-only playlist rows through13days, with canonical keys,3/week cap, configured minimum spacing, stable distributed weekdays and per-date random clock. Preserve every existing row/claim; no immediate upload or paid source from planning.
- Follow-up daily-floor code requests one successor only after a bounded batch actually dispatched work and still has current-day due DUE rows. Future/blocked/running/error rows cannot trigger loops. Per-site daily and two-attempt limits remain. This recovers due backlog between unreliable cron deliveries without pretending dispatch is publication.
- Follow-up tests57 pass (calendar/planner/floor/continuation). Test development caught a wrong History fixture alias, legacy roll-helper daily cadence conflict and import-path isolation; corrected before deployment. YAML and diff checks pass.
- Remaining production blockers include Meta reauthentication, NASA/shopping OAuth, licensed Journal politician photos, denied Fish/native voice failures, and jobkorea365.com TLS/connectivity. Future playlist plans are not proof of complete video production. No paid overage enabled.

- Additional observed reconciliation defect: run47469202658's outer API conclusion was success while its `publish (koreataxnlaw.com)` job and publish step were failure; artifact records SEO69/70 and no URL after three attempts. Added completed-job reconciliation before accepting a green run summary, so the floor can use its existing bounded retry instead of waiting all day for a nonexistent public post. Preserve actual public verification and uncertain-write guards. Final focused follow-up suite60 passes; previous57 count is superseded.
- Playlist planner tests rejected the old roll helper's forced daily cadence. The deployed replacement uses only enabled playlist channels, canonical channel keys, three distributed weekdays per week with cyclic2/2/3-day spacing, per-date random non-round times and existing minimum spacing; existing rows and claims remain untouched. This is future planning, not an upload receipt.

## Final deployment observations
- PR344 merged and fetched back at a3b5f462627d102d9434672d1b5a03e3b18d840d. Deployed daily-floor validation47470716704 succeeded; YouTube scheduler47470720145 is being inspected for actual planning/production outcome.
- Current Meta dashboard persistence failed in control-status job47469243758 because two other writers advanced main again after the single safe rebase retry. This was a receipt-save race, distinct from the expected auth failures. Increased the existing atomic git receipt push to five bounded fetch/rebase/push attempts with backoff. A real rebase conflict still aborts immediately and never force-pushes. Two targeted race/conflict tests and Meta/Facebook regressions23 pass.
