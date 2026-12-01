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

## Live private-test attempt and additional corrections

- Sanitized per-channel audit run `46655513025` reproduced 2/10 identity successes and eight `invalid_grant` failures, and persisted all ten results to `docs/youtube_workflow_status.json` on main. Its overall failure is intentional because eight channels failed; successful channels remain preserved.
- First private canary `46655689708` authenticated Healing, then stopped at `render_failed` before the durable upload marker or upload. Added explicit ffmpeg installation to the diagnostic workflow and a separate missing-render-tool error code. Retrying this pre-upload failure is safe; no YouTube video ID was returned.
- Local real renderer produced a 385,934-byte MP4; ffprobe verified 4.000000 seconds. This is a diagnostic, not a full editorial episode.
- Fixed the existing interactive OAuth helper: removed full authorization URL printing and token-in-process-arguments writes, enforced exact registry identity with no alternate-channel writes, verified state, bounded owner interaction, and saved the matching client pair plus token to the existing youtube-channels environment using stdin. Existing installed OAuth client JSON in Downloads is reused without reading its contents into chat or GitHub.
- Remote Desktop Commander started the headful Playwright OAuth repair at History; observed `AUTH_SCREEN_READY`, expected UC ID verified against registry. Owner must complete account selection/login/consent. PyAutoGUI desktop accessibility check reports 1920x1080; no credential screenshots were taken.
- History malformed JSON handling now requests at most two complete, schema-checked narration/metadata responses; invalid responses block rendering/upload rather than salvaging fragments. Corrected the remaining group dispatcher reference to a retired queue.
- Local focused suite now passes 49 tests, including wrong-channel/no-secret-write, token via stdin, malformed JSON, private override, upload timeout/no-retry, durable pre-upload marker and preserved video ID on post-upload verification failure.

## Verified private upload receipt

- Corrected diagnostic run `46656443185` completed successfully. YouTube returned video `mTre0-Twe38`; exact channel `UC7yEsLM-HoXudngrD-4FIqg`, privacy `private`, and `processingDetails.processingStatus=succeeded` were read back through the authenticated API. Studio: https://studio.youtube.com/video/mTre0-Twe38/edit . No public release was requested or performed.
- Fetched back the GitHub status file and independently checked the persisted matching ID, channel, private visibility, processing success, publication key `2026-12-01:healing` and run URL. This proves the diagnostic render/upload/verification path, not longform editorial production or all 23 accounts.
- OAuth repair first headful Playwright window ended with TargetClosedError. Switched to the owner's normal browser to reuse existing Google sign-in. A completed History consent returned a different channel; the strict identity guard rejected it and saved no secrets. Reopened the same exact History target; owner authentication remains pending. Historical mapping: HISTORY_TV_TODAY, former brand label Spanish Survival. Do not infer identity from either label.
- Extended production playlist/knowledge uploaders to preserve the returned video ID before thumbnail or verification can fail. Unverified receipts cannot pass calendar validation; invalid final receipts now make the worker fail instead of producing a false successful workflow.
- Production worker status is now synced to the existing Pages status document, with local receipts retained if dashboard sync fails. Raw worker logs are no longer uploaded as public workflow artifacts; only result/dashboard JSON is retained.

## Final pre-deployment checks

- GitHub CI `46657726304` passes 74 tests, including both Linux-only worker failure-path checks. Local focused suite: 53 passed, two Linux-only skips. Metadata, free TTS policy, and owner-music/thumbnail asset preflight `46657563072` also passed. No additional content upload was performed by these checks.
- Live duplicate test `46658072966` was intentionally blocked with `prior_upload_requires_reconciliation_or_already_verified`; no new upload call occurred and the existing verified Healing receipt remains intact.
- Separate read-only workflow checks: Health Clinic Japan/USA pass (`46658183921`); TOPIK unauthorized_client and Japanese SOS invalid_grant (`46658178377`); Seoul Jisoo unauthorized_client (`46658189419`). The five exact UC IDs match the locked 23-channel registry and are recorded in `docs/youtube_additional_auth_status.json` for dashboard display. Across the 15 checked channels, four passed and eleven failed; eight additional language channels remain untested.
- Playwright desktop/mobile preview confirmed the panel, correct workflow links and status rows; mobile panel width 374px at a 390px viewport. The initial preview used an older cached Pages snapshot; a cache-busted live JSON check now confirms the successful Healing video mTre0-Twe38. Public Pages deployment was explicitly requested; the final code deployment/live panel check follows PR #312 merge.
- Full editorial longform render/upload remains unverified. Eight core-channel reauthorizations remain owner-assisted/pending; the current History consent must return the exact registry ID before any secret is saved. Remaining language/shopping auth failures and eight untested language destinations require separate repair/tests. No secret values, callback URLs, resumable URLs or credentials are in tracked evidence.

## Complete registry audit coverage (supersedes the eight-untested checkpoint)

- PR #312 merged as c45e05678cc8f573033941da3021815d4df86215. Pages deployment is in progress and live panel verification remains pending.
- Read-only language audit `46659140823` checks the remaining eight language destinations using the currently deployed shared-client plus LANGUAGE_* token combination. All eight return unauthorized_client. Combined coverage now exactly matches all 23 locked UC IDs: 4 pass, 19 deployed-credential failures. This is runtime-configuration evidence, not proof that every stored alternative triplet is invalid.
- Existing unmerged PR #311 records newer per-language *_SOS/SEOUL_TOPIK triplets and routes them ahead of legacy LANGUAGE_* tokens. It was discovered during the current GitHub review, not merged or overwritten. Read-only preflight `46659361871` on that existing branch is now checking those alternatives before any further reauthorization recommendation. Other recovery PRs #302/#293 also remain unmerged and are not claimed as deployed.
- Added a separate read-only language_audit mode and dashboard section, preserving the ten-channel production registry. An exact-set test checks combined 10+8+5 audit targets against all 23 locked UC IDs. No additional video was uploaded and no secret was changed.

## Alternative credential recheck result

- Run `46659361871` finished: all ten language targets failed even after selecting the existing newer alternative triplets. Chinese/French/Spanish/Italian/Portuguese/German *_SOS and SEOUL_TOPIK returned invalid_grant; English/Vietnamese legacy fallback returned unauthorized_client, Japanese fallback invalid_grant. This supersedes PR #311's earlier assumption that stored newer triplets are currently valid. Neither secret existence nor its update date proves current validity. No secret was changed.
- Current exact coverage remains four authenticated destinations (Romantic, Healing, Health Japan, Health USA) and nineteen blocked. Public release and full editorial production were not attempted on blocked destinations. Owner-assisted History authorization remains pending; the earlier wrong-channel consent saved nothing.

## Live deployment and account-selection diagnosis

- PR #313 merged at c760bb470c841613060544e77d0b1ee038b6fadc; Pages build reports built at 2026-12-01T13:46:46Z. Live Playwright navigation returns HTTP 200, title 런던프로젝트 통제실. Panel shows core 2/10, supplementary 2/13, untested 0, private diagnostic verified 1; all 23 identities plus one diagnostic are rendered as 24 status rows, with two direct workflow links. Mobile panel width 374px at 390px viewport. Desktop/mobile screenshots retained locally without credentials. CI 46659544100 passes 76 tests.
- Owner reported History absent from the OAuth chooser and seeing Seoul Journal. API confirmed the completed consent resolved to Seoul Journal UChRUdHZlXSjftAqBtdDNEWA; the identity guard saved no secrets. Never replace History's ID or store that token under its profile.
- Read-only inspection in the owner's signed-in Chrome proves HISTORY_TV_TODAY brand account 106734459301129845742 exists. Direct Studio access to locked History UC ID works; current Studio display name is HISTORY._TV2. Preserve locked UC identity and distinguish live Studio title from the legacy brand label.
- History Studio Settings > Permissions shows the Studio channel-permissions model, current owner, two managers, and an option to opt out to Brand Account permissions. No invite, removal, role change, opt-out or settings save was performed.
- Google documentation/official issue explanation describes API limitations with Studio delegated permissions: https://support.google.com/youtube/answer/9481328 and https://issuetracker.google.com/issues/576738616 . This matches a plausible cause of the missing OAuth brand choice; it is a diagnosis to test, not proof that an opt-out will repair every channel. Do not change permission models globally.
- Requested owner approval for a History-only permission-model transition because existing manager access may be affected. The exact current permissions screen is retained for review; dependent changes are paused pending that decision. No new credential was saved.
- Hardened the local OAuth callback page to remove its one-time code/query from the visible address bar after receipt, preventing future browser-title/inventory exposure. Credentials still remain only in memory and approved GitHub Secrets stdin writes.

## Permission recommendation correction — preserve Studio permissions

- Owner asked what the permission transition means and which is better long term; this is not approval to change permissions. No opt-out is authorized.
- Further official guidance recommends Studio channel permissions and says switching back to Brand Account roles requires inviting users again: https://support.google.com/youtube/answer/4628007 . https://support.google.com/youtube/answer/9367690 limits YouTube API use by invited delegates; it does not prove that the true primary owner must migrate all permissions.
- Corrected recommendation: retain Studio permissions, verify the actual primary-owner/account-selection path first, and consider a History-only exception only if an owner-token attempt is conclusively blocked and the owner approves the precise access effects. The earlier permission-transition suggestion was premature; do not execute it from this record.
- Added login_hint from the existing canonical owner mapping to steer reauthorization toward the recorded Google account, without changing scopes, roles, or channel IDs. The wrong-channel guard remains mandatory.

## Confirmed chooser diagnosis — supersedes permission-model hypothesis

- Owner accepted the recommendation to retain existing permissions and asked to display the owner authorization screen. Opened a fresh existing-client authorization with the recorded owner login hint; current scopes remain upload+readonly.
- Direct signed-in Chrome inspection showed the heading “SEOUL JOURNAL(으)로 이동” is the OAuth APPLICATION name. The actual account/brand list includes HISTORY_TV_TODAY, as well as the other existing brand accounts. Selected HISTORY_TV_TODAY; the Google authorization route then identified brand 106734459301129845742. The earlier hypothesis that Studio permissions hid History was not supported by this observed chooser and must not be used to justify opt-out.
- The next page is Google's unverified-app warning; developer is the existing owner account. Did not click Advanced, bypass the warning, accept consent, or alter any roles. Prepare user takeover of this exact warning/consent flow. The owner decides whether to proceed with their existing app. No new token/secret has been verified or saved at this checkpoint.
- Other work remains: after owner consent, verify channels.list exact UC ID, save matching client pair/token via stdin to existing environment, rerun read-only identity audit and update dashboard. Then repeat bounded authorization for other blocked targets and validate complete editorial production. No public upload is authorized by this diagnostic session.

## Owner-driven remaining-channel authorization batch

- Owner requested all remaining failed channels now and requires exact names/handles before each screen. Continue the original workflow repair after this authentication phase; no public release is authorized by this batch.
- History owner consent completed: exact UCVBvZwodUF4s57KeNicxQ3w verified and matching CLIENT_ID/CLIENT_SECRET/REFRESH_TOKEN stored in existing youtube-channels environment at 2026-12-01T13:54:00Z. No manager roles changed. Read-only recheck run 46661538809 was dispatched.
- Invention @INVENTION_STORY1 consent completed: exact UCgNj-yS93A_fOHXXvG49fww verified and matching triplet saved at 2026-12-01T14:00:16Z.
- NASA @NASA_XFILES consent was received, but exact-channel API query raised HttpError before any secret write; cause was not captured by the old generic handler. Mark unresolved, not complete. Added safe Google reason-code diagnostics for the next attempt.
- During Silent Era @OLD_HOLLYWOOD1 authorization the owner selected Retro UCwh49EokdWFJqYFE_zA6XDQ instead. Guard stored nothing under Silent Era. Reordered the remaining batch to Retro, Silent Era, Starbucks, Mozart, KPOP, keeping exact UC checks.
- Current active batch local process: scripts/interactive_oauth_refresh.py --channels retro_reels silent_era starbucks mbb kpop --timeout 1800. Retro chooser was explicitly selected as RETRO_REELS_TIMES / @RETRO_USA1; Google unverified-app warning is displayed. Prepare owner takeover of the warning/consent. Do not call it saved until local exact-ID receipt and GitHub recheck succeed.
- Extended helper supports all ten locked language profiles plus shopping, writes matching client pairs and tokens using stdin, updates supported language alias profiles, and isolates a failure while proceeding to the next explicitly selected target. Existing healthy credentials/shared client values remain untouched.
- Language/shopping runner paths now receive per-channel client pairs so a fresh token cannot be paired with an unrelated shared client. Health paths remain isolated. No public schedule or scope was expanded.
- Validation: 37 relevant local tests passed, six workflow YAML definitions parsed. Initial collection required PYTHONPATH to include scripts. The broader existing test_channel_long_video suite has one pre-existing four-voice expectation conflicting with the six-voice implementation (also noted in PR #311); excluded only that unrelated test from the focused credential run. Do not claim this entire broad suite passes.

## Previous naming and token work revalidation

- Owner explicitly requested a complete recheck of prior wrong results, OAuth and tokens. Public /channel/UC-ID metadata lookup verified 22 exact IDs and current titles/handles; NASA did not return verifiable public metadata and is left unresolved, not declared deleted.
- Historical handles were stale: Mozart now @cafe_classic1, History @HISTORY_TV2, Invention @INVENTION_TV2, English @english_sos1, Japanese @japanese_sos, Chinese @Chinese_SOS, Vietnamese @Vietnamese_SOS, Spanish @Spanish_SOS, French @french_sos, German @german_sos, Italian @Italian_SOS, Portuguese @Portuguese_SOS, shopping @rosiespicks. Exact UC IDs never changed. The earlier chat labels from the September master are superseded as public-handle evidence; they did not change the exact-ID auth guard.
- Saved dated public identity evidence, added live fields to the OAuth mapping and corrected control-room YouTube navigation to canonical /channel/UC URLs. Historical locked inventory roles/IDs are preserved. The chooser brand labels remain independent from these live public handles.
- Silent Era @OLD_HOLLYWOOD1 / UCLvy6kSpC8-7o3hnSrfQ47g restored at 14:13:31Z; Starbucks @Starbucksvibes / UC_e-sbLkVgwJNYEeobolNog restored at 14:15:28Z; TOPIK @seoul_topik1 / UCdA24IuR-JE7qButWv5jLqA restored at 14:17:39Z; English @english_sos1 / UCrjkKWMHzAAvpLIFgHnwcWg restored at 14:18:54Z. All exact-ID checks passed before paired secret writes; language aliases were updated together.
- KPOP exact-ID restoration at 14:12:34Z is also confirmed. Current owner step is Japanese @japanese_sos; canonical prior mapping identifies the personal Google account entry, with exact ID still mandatory before storage.
- Dispatched fresh saved-token core audit 46665165790 and a read-only calendar forensic check before any full editorial private-production retry. Added a supplementary audit for TOPIK/Japanese/shopping so their current results can replace the older static snapshot. No extra uploads or public releases occurred.
- Focused added identity/auth tests: 26 pass. The public names snapshot does not prove upload credentials; each saved token must refresh and return the exact UC ID independently.

## Revalidation phase progress and forensic correction

- Japanese personal-account selection verified exact UCOWoNH_d6p45ywQ6W0Z1Jng and saved both supported profiles at 14:21:39Z. Chinese UCGTd7RhfaUaGGbVRsNPUN6Q saved at 14:22:57Z; Vietnamese UCRZ0uc_bxKDMwz3noBBi9KQ saved at 14:24:57Z. Current owner step is Spanish @Spanish_SOS / Google Spanish Survival; use single-target flows.
- Fresh saved-token core audit `46666611745` now passes 9/10 exact identities including Starbucks. Only NASA remains invalid_grant. The earlier `46665165790` captured Starbucks before its new secret was available and must not be used as its latest status. Supplementary recheck `46667195447` completed with the expected still-unrepaired shopping failure; TOPIK/Japanese evidence is in its persisted per-channel receipts.
- Read-only forensic run `46666449445` succeeded, but code review found its script only inspected historical row 2593. It does not establish today's History duplicate state. Replaced that stale diagnostic with explicit channel/KST-date filtering, duplicate/claim/upload markers, existing-output checks and sanitized video URLs. It still performs only Sheets values.get, never a mutation.
- Three meaningful forensic tests pass; added them and their source paths to CI. A corrected current-date read-only forensic run must pass before the full private editorial retry.
- Existing local OAuth client belongs to project seoul-journal-1781766889586. The unverified-app warning does not prove Testing/Production state; inspect the actual OAuth audience state before claiming durable unattended token lifetime. No OAuth publication status was changed.
