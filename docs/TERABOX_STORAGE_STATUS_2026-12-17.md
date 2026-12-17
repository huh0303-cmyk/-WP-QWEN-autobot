# TeraBox storage connection — 2026-12-17 KST

Task ID: terabox-storage-20261217
Status: IN PROGRESS — installation wizard pending; no cloud drive mounted or verified.

## Request
The owner asked to make the existing TeraBox account usable as a Windows storage drive to relieve limited local storage. This was requested independently of work previously assigned to Dot. No existing project record of a completed TeraBox mount was found.

## Local evidence
- Official TeraBox desktop application version 1.49.5.183 is installed and running. Its startup entries are present. A local per-user application data directory exists, but this alone does not verify a current authenticated session.
- Windows currently reports only C: (local NTFS, about 15.6 GB free of 237 GB) and D: (removable FAT32, about 393 GB free of 494 GB). Get-PSDrive, Win32_LogicalDisk, Get-SmbMapping, and Win32_NetworkConnection show no mounted TeraBox drive.
- Neither rclone nor a TeraBox-capable drive mounter was installed at the initial check.
- The official TeraBox PC app documents upload and folder backup. It does not itself provide the requested Windows drive-letter mount. See https://blog.terabox.com/how-to-upload-photos-to-terabox/ .
- Air Live Drive's official documentation says version 3.0.0+ can mount TeraBox as a Windows drive with on-demand file access, free for one TeraBox account within its three-drive free tier. It uses the TeraBox sign-in page and keeps an encrypted local session. See https://www.airlivedrive.com/en/how-to-mount-terabox-as-a-drive/ .
- The Air Live Drive installer was downloaded from https://www.airlivedrive.com/downloads/AirLiveDrive-Installer.exe . Windows Authenticode reported a valid signature from Iniciativas Informaticas y de Comunicacion SL. The owner approved the Windows administrator prompt. The elevated installer then showed its language selection dialog. Installation completion has not yet been verified.

## Next action
Finish the Air Live Drive installer, launch it, add TeraBox, and have the owner complete any TeraBox sign-in directly in its own authentication page. Select an available drive letter (T: if available), connect, and verify the mount in File Explorer and PowerShell. Test a small non-sensitive file end to end and verify cloud readback before treating it as storage. Do not move or delete any existing local files merely because a drive appears. Check cache settings so the mount does not consume scarce C: space.

Never record passwords, cookies, tokens, private credentials, or session data in GitHub.
