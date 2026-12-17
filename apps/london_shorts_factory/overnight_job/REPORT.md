# London AI Shorts Factory consolidation — execution record

Task ID: `shorts-factory-consolidation-20261217`
Requested: 2026-12-17 KST, user-directed overnight continuation
Status: IMPLEMENTED AND PRIVATE-SMOKE-TESTED — reference fidelity pending user URL

GitHub continuity: source-only mirror on branch `codex/shorts-factory-consolidation-20261217`; draft PR #460. The Desktop folder remains the executing application. GitHub excludes `vendor/`, secrets, media, downloaded references and private preview outputs.

## Confirmed intent

Build one stronger existing London AI Shorts Factory by examining the installed tools, then independently integrating reusable capabilities. A supplied short-video URL should inform measurable pacing, hook timing, caption geometry, palette, scene structure and audio balance. The new output must use authorized footage, original writing and branding. Nine modes: celebrity shopping, general shopping, beauty, health, travel/hotel, foreign reactions, animals, K-drama and political news.

## Installed-tool inventory and provenance

| Tool | Observed location and capabilities | Reuse decision |
| --- | --- | --- |
| London AI Shorts Factory | This folder. Existing stock search, product matching, Qwen/ElevenLabs TTS, FFmpeg render, QC and private upload pack. | Upgrade in place. |
| AI쇼츠공장 | Sibling desktop folder. Read-only inspection found URL metadata/frame analysis, outlier search, four style guides and editable render project. | No source copied; code license not verified. General techniques implemented independently. |
| 딸깍 쇼츠 스튜디오 | `Auto_hongkong/shorts_studio`, running local app. Read-only inspection found source search, product match, several TTS providers, kinetic cards, ASS captions and one-click render. | No source copied; code license not verified. |
| ShoppingShorts | Installed app v1.3.55 under `AppData/Local/Programs/ShoppingShorts`, process running. Core is compiled `.pyc`; features include analysis, scripting, captions, media, funnels, sourcing and publishing. OCR model has its own Apache 2.0 license. | No proprietary application code or assets copied. |
| Wings AI Lite | Browser app, based on user-provided Aside report: Gemini connected, one project and YouTube analysis confirmed; TikHub needed for actual source search. TTS, templates, MP4 and costs unverified. | No direct source access or imported code. |

Aside's `REPORT.md` and `SHORTS_FACTORY_DAILY_PIPELINE.md` were mentioned in chat but were not found in the searched Desktop or LondonProject filesystem. No concurrent Aside edits to this London factory were observed at the time of inspection.

## Backups and changes

Before editing, ten source/config files were copied to `overnight_job/backup` and SHA256-matched; `factory/stock.py` was separately copied and matched before its edit. Secrets and media were excluded. No existing backup files were overwritten elsewhere.

- Added nine editable style profiles, legacy travel/hotel aliases and a source-rights gate.
- Added a local Windows Korean voice path; `settings.json` now chooses `system` rather than Qwen by default. Qwen remains selectable. Windows Heami Desktop was detected.
- Added URL reference metadata and temporary low-resolution analysis, measuring scene-change timing, palette and integrated loudness where video is available. Source media is not used in output.
- Added category selection and reference commands, review packets for original-voice-sensitive modes, and editable draft fallback when local Gemini/Groq keys are absent.
- Added nine distinct editable script-structure templates. The existing app now also serves a local-only dashboard (`python make.py ui`, menu 10) for mode selection, optional URL analysis, draft editing and private render status. It binds to 127.0.0.1 and has no publication endpoint.
- Preserved existing affiliate link matching; videos with no shown products no longer receive an unrelated SeoulShop link or affiliate disclosure.
- Allowed animal stock terms in animal mode only; kept other stock avoidance rules.

## Verification so far

- `python -m compileall -q make.py factory`: PASS.
- `python -m unittest discover -s tests -v`: 6/6 PASS.
- `python make.py modes`: 9 modes shown; travel/hotel label fixed after initial encoding issue.
- `python make.py mode --category reaction`: generated a review-required packet, did not render.
- `python make.py mode --category shopping --topic test`: generated an editable draft because local Gemini/Groq keys are absent; did not render.
- `python make.py reference https://example.invalid/test --file <existing local sample>`: measured a 32.63-second, 1080x1920 local sample, 9 threshold-detected cuts, average scene 3.26 seconds, integrated loudness -14.8 LUFS. Fake URL metadata failed as expected; this was an offline measurement smoke test, not a verified online reference.
- Windows system TTS: first smoke input was corrupted by terminal encoding and yielded an empty WAV; a second Unicode-codepoint test produced a 1.724-second Korean WAV and completed. Human voice-quality review is still pending.
- A private production smoke test from a copied travel job passed automatic QC: 31.2 seconds, -14.3 LUFS, 1080x1920, no black-screen or duplicate-ID failure. Result: `업로드대기/private_style_smoke_20261217/`. A contact sheet was visually inspected: title, numeric `100ml` text and cyan emphasis render correctly; the first scene is quite dark and adjacent bottle scenes look similar even though the clip IDs differ. Human listening to the Korean voice and factual review of the travel/product claims remain pending. No upload occurred.
- Installed RapidOCR 3.10.1 and dependencies under this app's `vendor/` only (not the system Python and not the Git mirror). Official project and model notices identify Apache 2.0 licensing: https://github.com/RapidAI/RapidOCR and https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md . It was not copied from ShoppingShorts.
- On the private sample, recurring caption-box OCR estimated center x=0.499, center y=0.665 and text-box height=0.049 of frame height, present in 12 of 16 sampled frames. These are layout estimates, not exact font metrics or verified text transcription.
- Added a `compare` command. An internal comparison between the pre-existing sample and the new private travel sample reported output duration -1.43 seconds, average scene +1.20 seconds, threshold cut count -3 and integrated loudness +0.5 LUFS. The two videos cover different subjects; this only validates the comparison command, not reference matching.
- Local dashboard HTTP smoke: page 200, nine modes returned, eight-scene draft created, and an empty-scene private render request stopped with `failed` and no output. Browser automation timed out, and a later headless Chrome launch was automatically rejected by local command review, so visual browser layout is unverified.
- Current focused unit suite: 10/10 PASS in both the source mirror and Desktop runtime. Python compile and nine-mode CLI PASS.
- The product-specific renderer had a hard-coded Qwen selection; removed it so the selected default `system` voice applies there too. Updated app instructions and usage guide.
- Tightened the local-footage rights gate: a script-supplied `clip_info.src=pexels` label no longer bypasses proof for a preselected local file. The pipeline fetches its own stock clips after this gate. Added a regression test.
- The dashboard now avoids returning unexpected backend exception text to its HTTP client, releases its render lock if thread startup fails, and re-enables its render button when status polling fails. Video downloads for temporary reference analysis now set yt-dlp's 200 MB `max_filesize` option as well as checking the resulting file size; the installed yt-dlp downloader recognizes this option. A real online download has not yet been exercised.

## Limits and next action

No real user reference URL has been supplied yet. Caption position/text-box height are now OCR estimates; exact font identity, animated emphasis and speech-versus-music balance are not measured. The URL-to-style-to-output comparison command has a local smoke result, not a real matched-reference result. One private legacy travel preview passed; nine-mode end-to-end validation is not claimed. The foreign-reaction and political-news render paths deliberately hold until original speech and subtitle/context checks exist. K-drama requires license evidence and local clips. Current local app has stock API keys but no Gemini/Groq key; no paid service was invoked. No public content was posted.

Next: when the user supplies a public short-video URL and any required media permission, measure it, generate an original private preview in the relevant mode, compare timing/layout/audio measurements, and revise until the agreed visual target is met. Listen to the system voice and fact-check before any publication decision. Browser visual layout remains unverified because automation failed and local headless launch was auto-review rejected.

## TeraBox storage request — 2026-12-17 KST

The user requested a TeraBox storage connection. No TeraBox connector was available in the plugin directory, and the PC initially had no TeraBox client or rclone command. Installed the official Flextech Inc. Windows client through winget package `Baidu.TeraBox` 1.49.5; winget verified the installer SHA256 and reported success. `winget list` confirmed installation, and the running application was observed at `C:\Users\huh03\AppData\Roaming\TeraBox\TeraBox.exe` with the TeraBox sign-in window open. No account was connected, no folder was configured, and no file was uploaded. The sign-in flow displayed a Google account prompt, Windows Hello prompt and service-agreement checkbox; the account owner must complete authentication and any agreement acceptance. After sign-in, inspect the app's actual storage/backup controls, choose the intended folder, enable backup if available, and verify a harmless test file appears remotely before connecting the Shorts Factory output directory. Do not assume it provides a Windows drive letter; the official guide documents selected-folder backup: https://blog.terabox.com/how-to-upload-photos-to-terabox/ .

Follow-up in the same session: the live TeraBox app subsequently showed an authenticated cloud account with 249.6 GB / 1024 GB used and existing cloud folders. Its `Back up` control opened a `Folder auto-backup` setup dialog. No local folder has yet been selected or uploaded; a destination preference question was sent to the user. The existing Shorts Factory `업로드대기` folder contains 20 files totaling about 0.08 GB. Windows listed only `C:` and `D:` filesystem drives, with no TeraBox drive letter. The official client therefore has a verified backup workflow, while drive mounting remains unverified. Do not install an unrecognized third-party virtual-drive bridge without a separate review and approval.

Completion checkpoint: with no destination preference reply, selected an empty dedicated folder to avoid uploading existing project files. Created `C:\Users\huh03\TeraBox_Link` and registered it through the official client's folder auto-backup wizard. The client displayed `(1/5) folders backed up` and `0GB / 10GB` monthly free backup traffic. Created a harmless 46-byte `connection_test_20261217.txt` in the local folder; the TeraBox cloud UI subsequently showed the same file under `All Files / From：PC / TeraBox_Link`, confirming actual automatic upload. This is a folder backup connection, not a mounted Windows drive letter. No Shorts Factory output path or existing output files were uploaded. Next: apply the user's destination choice if they want a different folder or a drive-like view; do not treat the local folder as a two-way virtual filesystem.
