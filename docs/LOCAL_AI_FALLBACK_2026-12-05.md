# Local AI fallback — December5, 2026 KST

Owner intent: reduce token usage and forced waiting by automatically trying other existing subscriptions/free capacity during real work. A recurring router audit is not requested.

## Saved and tested

- Existing9Router0.5.123 runs on loopback port20128; documented Windows login autostart enabled. No tunnel enabled. CLI Claude/Codex and Aside use this gateway. This does not migrate an already-running Codex desktop conversation.
- Strategy `fallback`; RTK enabled; Codex effort low. Work order: own Claude Sonnet → own Codex Sol → Antigravity Claude Sonnet → Antigravity Gemini Carbon → OpenRouter free. Draft order: own Claude Haiku → own Codex Luna → Antigravity Gemini Carbon → OpenRouter free. Paid API fallback was not added to these chains.
- Aside default/standard use `9router/london-work`, fast uses `9router/london-draft`; deep stays on work with medium effort. Native Aside work/draft response tests completed.
- Real exhausted-provider test at2026-12-05T12:54:41.592Z: temporary combo Antigravity Claude → own Claude returned HTTP200, actual response model `claude-sonnet-5-5`, text `FALLBACK_OK`. A second request returned the requested structured `confirm_route` tool call with READY. Temporary combo removed; production chains fetched back. This verifies those fallback hops, not every possible provider outage or every application's stream recovery.
- No route guarantees unlimited usage. If every connected provider is exhausted or unavailable, requests can still fail. Provider limits remain in effect. Existing conversations that fail during initialization/compaction can require a fresh task; the old history is preserved.
- After saving the expanded chains, native Aside task `alcNJHdx2Hm7Nie8` completed `ASIDE_FALLBACK_READY`. Additional direct readiness calls returned HTTP200/READY from own `cx/gpt-6-luna` and OpenRouter free (resolved model `particle-ai/particle-1:free`). These are current availability checks, not future capacity guarantees.

## Aside recurring checks stopped

- Owner rejected the newly created independent audit. Both routine `g9eenky96LZE5NIB` and old `5BtRxktwBbU5x1Va` are now `paused`, nextRunAt null, verified by supported routine readback. Contents/history preserved. No replacement GitHub router audit was created. Routine publication belongs to existing GitHub workflows.

## Native Antigravity app remains unconnected

- Actual2.36.0 Models & Usage screen: Google AI Pro; Gemini weekly remaining0%, Claude/GPT weekly remaining0%, additional credits0. Claude/GPT reset displayed about10h38m at observation. Do not claim available Gemini quota merely because its five-hour meter shows100%.
- The inspected native model settings expose native models, quota/credits and orchestrator/executor choices, not a custom gateway endpoint. Connecting its account as a9Router PROVIDER did not connect the native app as a CLIENT.
- Verified9Router status: proxy stopped, certificate absent/untrusted, all per-tool DNS redirects false, current server not Administrator. Do not label native app fallback complete.
-9Router's documented native-app bridge installs a Windows trusted root certificate and redirects `daily-cloudcode-pa.googleapis.com` plus `cloudcode-pa.googleapis.com` to a local TLS proxy, then maps model requests into the gateway. It can read those requests. This requires specific security-change approval and Administrator access before activation; approval is pending. Compatibility with the currently installed native app must be tested, not assumed.
- Proposed mappings: native Claude/Gemini work aliases → `london-work`, native Flash aliases → `london-draft`. Leave unrelated tools/hosts unchanged. Before activation, back up existing mapping/hosts state privately. Rollback uses documented per-tool DNS disable/stop and removal of only the new exact certificate if newly installed. No certificate validation disabling, no public tunnel, no account/password changes.
- Sources: [Antigravity bridge UI](https://github.com/decolua/9router/blob/master/src/app/(dashboard)/dashboard/cli-tools/components/AntigravityToolCard.js), [bridge API](https://github.com/decolua/9router/blob/master/src/app/api/cli-tools/antigravity-mitm/route.js), [target hosts](https://github.com/decolua/9router/blob/master/src/shared/constants/mitmToolHosts.js).

Private credentials, local authorization values and billing records are excluded from this public operational record.
