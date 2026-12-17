# TeraBox storage connection — 2026-12-17 KST

Task ID: terabox-storage-20261217
Status: CONNECTED AND TESTED; reboot reconnection and independent provider-side file check not tested.

## Request
The owner asked to make the existing TeraBox account usable as a Windows storage drive to relieve limited local storage. This was requested independently of work previously assigned to Dot. No previous completed TeraBox mount was documented.

## Initial local evidence
- Official TeraBox desktop application version 1.49.5.183 was installed and running, but Windows had only C: and removable D: mounted. C: had about 15.6 GB free at inspection.
- Get-PSDrive, Win32_LogicalDisk, Get-SmbMapping, and Win32_NetworkConnection showed no TeraBox mount before this task.
- The official TeraBox PC app documents upload and folder backup. Air Live Drive documents an on-demand Windows drive-letter mount for TeraBox in version 3.0.0 and later. Sources: https://blog.terabox.com/how-to-upload-photos-to-terabox/ and https://www.airlivedrive.com/en/how-to-mount-terabox-as-a-drive/ .

## Connection and verification
- Downloaded Air Live Drive from its official download page. Windows Authenticode reported a valid installer signature from Iniciativas Informaticas y de Comunicacion SL. The owner approved Windows administrator elevation and finished the installer. Installed version verified as 3.0.2.
- In Air Live Drive, added TeraBox. The owner completed the TeraBox sign-in directly in the provider sign-in window; no password, token, cookie, or session data was handled or saved in this repository.
- Air Live Drive showed one connected TeraBox disk. Windows Explorer opened the mount at E:. PowerShell Get-PSDrive and Win32_LogicalDisk both confirmed E: as readable, with about 774.4 GB free at the time of inspection.
- Wrote a 50-byte non-sensitive connection-check text file to E:, read it back successfully, and observed the Air Live Drive upload entry change to Completed. The official TeraBox website was not independently checked, and the test file was left in place.
- Enabled Air Live Drive to run at login, minimize to tray, and start minimized. Reconnection after a reboot remains untested. No existing local file was moved or deleted, so the mount alone has not increased free space on C:.
- The owner chose to handle future file uploads. Use File Explorer copy/paste into E:; the Air Live Drive upload list shows transfer status. Verify important files are complete in the cloud before removing local originals.

## Remaining check
After the next Windows sign-in, confirm E: reconnects and is readable. Inspect the Air Live Drive cache location and size before moving large files so cloud access does not fill C:. The provider's current plan limits still apply, including its per-file upload limit. Do not treat E: as an offline disk.

Never record passwords, cookies, tokens, private credentials, or session data in GitHub.
