# Ddalkkak SNS 2.0.31 review and activity record

Date: 2026-12-01 KST
Task: ddalkkak-sns-review-20261201
Status: static review completed; runtime publishing and full security audit not performed.

## Evidence
Official listing: https://chromewebstore.google.com/detail/easy-peasy-sns-%E2%80%94-blogger/jgfdeppnjijgddbledcbhgiinddkcjem?hl=ko
Installed Chrome Default extension ID jgfdeppnjijgddbledcbhgiinddkcjem, directory 2.0.31_0, manifest version 2.0.31. Read-only inspection through Desktop Commander. No extension changes, AI submissions, login changes, or publications.

## Findings
- Manifest V3, sidepanel.html, background.js service worker. Separate ChatGPT/Gemini/Claude content bridges and Naver/Tistory/Instagram/Threads editor modules.
- Claude bridge uses page DOM selectors and runtime messages; API-free here means signed-in web usage, not unlimited model usage or conversion of subscription into API credits.
- background.js injects insertInstagramDraft/insertThreadsDraft with chrome.scripting.executeScript. These editor functions return stagedOnly:true,published:false. Threads validates 1-10 posts, <=500 Unicode code points per post, <=10 images and aggregate encoded image size. Instagram and Threads check existing drafts and use in-page locks and insertion verification.
- Instagram includes Lexical paste/native editing reconciliation and delayed caption checks; useful evidence of editor-specific engineering, not runtime reliability proof.
- Permissions: activeTab, sidePanel, scripting, storage, tabs, windows; broad but named AI/social/image/developer hosts. Manifest does not request cookies permission. Page content access still merits care.
- reward-fallback.js contains POST to developer Google Apps Script backend with action RECORD_LOCAL_AUTH_EVENT, deviceId, and payload record. Other licensing/reward requests exist. Backend implementation, actual network behavior and complete data flows were not audited; do not claim zero external communication or proven data theft.
- Store describes manual final publishing and ad-based one-hour access/membership/license options. No complete WordPress adapter or unattended multi-account scheduler was established by this scoped inspection.

## Recommendation (proposal, not approved implementation)
Use installed extension first for Naver/Tistory assisted drafting, relevant shopping cards and language lesson card preparation. Keep WordPress/Blogger/Meta official API workers for unattended scheduling, independent per-account failures, identity checks, deduplication and verified publication receipts. Web sessions depend on running browser/computer and provider quotas.
Build original London browser helper if needed: structured content package (task_id, account, title, body, media, tags), platform-specific adapters, account verification, staged-only result, independent queue, and post-publication URL/media validation. Preserve source-rights rules; inspect extension license before copying code. No direct universal integration endpoint was established.

## Activity / limitations / next action
Required local continuity files and latest GitHub working agreement/activity ledger were read; remote ledger has newer November 25 facts than local checkout. Existing local modifications were not overwritten. Local gh network request failed; connected GitHub read tools worked. A first remote PowerShell inventory command failed quoting and was corrected; a guessed instagram-content.js filename was absent; actual instagram-editor.js was then read. No claim of full source audit.
Next: stage one Naver and one Tistory draft plus one relevant Korean SOS card through normal UI; verify actual image/text input before expanding. This is recommended future work, not an executed test. Review full outbound payloads before sensitive use.
