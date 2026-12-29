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
