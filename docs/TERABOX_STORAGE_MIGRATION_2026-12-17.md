# TeraBox storage migration — 2026-12-17

## Prior session baseline
The earlier direction was to gather personal files under three root folders. The earlier session created Korean-named folders, moved selected JPG, MP4, and PDF batches, and preserved two PDF name collisions as copies. TeraBox changes displayed modification times on move, so that field does not reliably represent original capture time. D: upload and local cleanup were not started.

## 2026-12-17 correction and execution
- The user explicitly corrected the exact root folder names to lowercase `documents`, `videos`, and `photos`, and instructed that files inside iPhone, SM-G975F, PC, other device folders, and loose root files be placed directly in those three folders by file type. The goal is a flat, browsable structure.
- In the signed-in TeraBox web UI, renamed `문서` to `documents`, `동영상` to `videos`, and `사진` to `photos`. Later root listing showed all three exact spellings.
- Opened `From：iPhone`. Its visible contents included HEIC, JPG, PNG, LIVP live photos, and MOV video. Moved one MOV to `videos` with a success toast. Moved multiple verified image-only batches to `photos`; successful moves and subsequent source-list changes were observed. Batch sizes seen in the UI included 99, 301, 100, 101, and approximately 700 selected images. These are batch observations, not a verified total of unique files.
- A later selection scan found approximately 1,210 selected iPhone files, including 11 MOV files. The attempted deselection of those MOV files failed because the virtualized list re-rendered. The whole selection was moved to `photos`; the dialog closed and source list changed, but destination read-back was not completed. Therefore the 11 MOV files may require correction to `videos`.
- A global `.mov` search selected approximately 301 matching results and a move to `videos` was initiated. The dialog subsequently closed, but a success receipt and source/destination verification were not captured. Treat this batch as unverified; do not count it as completed.
- The root still showed loose JPG files and device folders. An attempt to select root JPGs did not reach a verified move. No source folders were deleted. Browser control then disconnected while a root file was selected.

## Outstanding verification and next actions
1. Restore TeraBox browser control; inspect `photos` and `videos` for the 11 MOV files and the searched 301-file MOV batch. Correct any MOV files remaining in `photos` without overwriting collisions.
2. Finish `From：iPhone`, then inspect each device folder (`From：SM-G975F`, PC variants, other phones) and move its documents, videos, and photos directly into the three root folders. Preserve same-name files.
3. Move loose root images and files by type; inspect and flatten relevant nested photo/video/document folders. Verify remaining files and counts before removing empty source folders.
4. D: migration and local cleanup remain separate pending work. Do not upload credentials, caches, or the entire D: drive blindly.

Cloud-wide completion and exact moved-file totals are **not verified**. No passwords, tokens, or private credentials are recorded here.

## 2026-12-17 access update
- The user requested the prior one-line Desktop Commander connection command. The official Windows PowerShell setup command is `irm -ErrorAction Stop https://mcp.desktopcommander.app/install/remote-windows.ps1 | iex`; the earlier `npx --cache ... NewGuid()` suggestion forced fresh npm downloads and was corrected. Desktop Commander reported the ChrisHUH device online. This does not restore TeraBox browser control.
- TeraBox browser automation became unavailable and two subsequent attempts timed out. The final root JPG selection was not moved. Continue only after the live TeraBox UI can be inspected again; never infer that a pending selection or modal completed.
