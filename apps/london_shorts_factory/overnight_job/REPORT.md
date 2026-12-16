# London AI Shorts Factory consolidation — execution record

Task ID: `shorts-factory-consolidation-20261217`
Requested: 2026-12-17 KST, user-directed overnight continuation
Status: IN PROGRESS — no public publishing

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
- A private production smoke test from a copied travel job is running; outcome pending.

## Limits and next action

No real user reference URL has been supplied yet. Caption position/font ratio, animated emphasis and speech-versus-music balance are not yet measured by the analyzer. The URL-to-style-to-output comparison loop is incomplete. No finished new sample or nine-mode end-to-end validation is claimed. The foreign-reaction and political-news render paths deliberately hold until original speech and subtitle/context checks exist. K-drama requires license evidence and local clips. Current local app has stock API keys but no Gemini/Groq key; no paid service was invoked. No public content was posted.

Next: complete the reference analyzer and output comparison, validate a private sample, review all five tool capabilities against verified licensing, strengthen mode templates and safety gates, then re-run regression tests. Use a real user-supplied reference URL for fidelity measurement; record gaps honestly.
