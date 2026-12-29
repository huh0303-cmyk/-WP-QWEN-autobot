# Shorts 1218 Chrome extension reload update

- Task ID: `shorts1218-extension-reload-20261229`
- Request: upgrade the unpacked extension while leaving the Chrome **Reload** click to the user.
- Chrome extension ID reported by the user: `olgfelmomeplhbbbfdmkbmklmigcjold`.
- Installed folder: `C:\Users\huh03\OneDrive\Desktop\shorts1218_extension`.
- Canonical runtime source: `tools/shorts1218_extension/` on this branch. Only files referenced by the manifest or HTML are included.

## State and change

Chrome showed 0.3.1 in the user's extension details. During this session the installed folder advanced to 0.5.1 before the user reloaded Chrome. That build included the 11 brand matrix, link capture, local queue, command copy, MP4 review, and PC production controls for K-Beauty, K-Health, and K-Life. The local `127.0.0.1:12180/ping` endpoint responded with support for `beauty`, `health`, and `hotitem`; `GET /jobs` returned an empty list. No production job was submitted.

Version 0.5.2 keeps those functions and corrects two issues found in the installed files:

1. `popup.html` loaded both `popup.js` and `pc.js`, creating two PC production controls. It now loads only `popup.js`, which owns the visible PC control.
2. The queue rendered user supplied titles and links as HTML. It now inserts them as text nodes.

The review screen reads its version from `chrome.runtime.getManifest()`, so its label matches the installed manifest. The Chrome service worker being inactive between events is normal for Manifest V3; the popup and review page are the user entry points.

## Deployment and check

The seven runtime files in `tools/shorts1218_extension/` match the installed folder byte for byte after deployment. The installed path was kept. Chrome keeps the same unpacked extension ID when the existing folder is reloaded. The user then opens `chrome://extensions`, finds `olgfelmomeplhbbbfdmkbmklmigcjold`, and presses **Reload**. The card should show 0.5.2. A second installation is unnecessary.

Verification: manifest JSON parsed as 0.5.2; every referenced script and page exists; `node --check` passed for all four runtime JavaScript files; all seven installed files match source SHA-256 hashes; runtime source totals 30,839 bytes; the duplicate `pc.js` script reference is absent. Desktop Commander with PowerShell independently read the installed version as 0.5.2 and reported `node_exit=0`. The initial Desktop Commander manifest parse failed because Windows PowerShell decoded UTF-8 with its default encoding; repeating the read with `-Encoding UTF8` passed. Read only PC checks used `/ping` and `/jobs`. This session did not press Reload, submit a production job, approve an MP4, or publish content. Chrome UI verification after the user's Reload remains open.

## Later read-only inspection of 0.6.0

After the 0.5.2 deployment and draft PR, another local update changed the installed folder's manifest to 0.6.0. This branch's runtime source remains 0.5.2 and must not be treated as a snapshot of 0.6.0. The newer local files add `accounts.js`, `matrix.html`, and `matrix.js` for an 11-brand by 6-platform account matrix, revise account labels and states, and show PC connectivity in the popup. No 0.6.0 files were edited in this inspection. Syntax checks for its six loaded JavaScript files and HTML script existence checks passed; no Chrome Reload or account ownership verification was performed.

The 0.6.0 popup hard-codes a matrix summary of confirmed 20, recorded 38, duplicate 8, unopened 0. Counting the actual `accounts.js` data gives confirmed 19, recorded 39, duplicate 6, unopened 2. The displayed summary is therefore inaccurate. Its account-handle and verification claims require independent evidence before any publishing decision. As inspected, pressing Reload on the existing unpacked extension will load the local 0.6.0 files, not this branch's 0.5.2 snapshot.

## 0.6.1 connection and display correction

The user approved a Facebook OAuth connection for the **서울저널** Page only. Earlier, the sole connected Chinese Express Page was disconnected to free the plan seat; the Facebook Page itself was not deleted. After the user's final Save, a fresh vidIQ account-list read returned Page `1427883437085721`, display name `서울저널`, `connectionActive=true`, `canPublish=true`, and `pages_manage_posts` scope. The current account list contains one connected Facebook Page. The user selected all current/future business access and one Page for Page content permissions. No payment or post was made. Other Facebook Pages remain outside this vidIQ publishing connection.

The same vidIQ read showed Seoul TOPIK YouTube, TikTok, and X active and publishable; its Threads connection and unrelated Instagram connection were inactive. These reads are dated snapshots, not a live publishing authorization inside the extension. Version 0.6.1 marks only the four active vidIQ connections green with the verification date. All other cells explicitly say that publishing is unverified. `확인` from the original account matrix is relabeled `주소 확인` to avoid implying a publishing connection. Seoul TOPIK Facebook shows the intended SIS TOPIK Center Page name rather than an Instagram-style handle. The popup now counts status values from the matrix instead of using the incorrect literal totals. The full matrix uses the same green criterion.

Before any actual publication, recheck the exact target account and current `canPublish` value. The extension still only prepares commands and does not publish automatically.

Deployment: the installed unpacked folder remained at 0.6.0 before replacement. Five changed runtime files were copied into the same installed folder, and all five installed SHA-256 hashes matched their source files afterward. The installed manifest parses as 0.6.1. `node --check` passed for `popup.js`, `accounts.js`, and `matrix.js`; a data-level assertion passed for 19 address-confirmed, 39 recorded, 6 duplicate, 2 unopened, 4 publishable connection snapshots, and the exact 서울저널 Page ID. `git diff --check` passed. Chrome's Reload click and popup visual check remain for the user.
