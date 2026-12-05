# HISTORY TV execution — December 5, 2026 KST

Task: `history-tv-20261205`. Execution owner: current Codex assistant.

## Scope and preserved identity

- Existing operational engine: `huh0303-cmyk/-WP-QWEN-autobot`, not a new repository.
- History channel: `UCVBvZwodUF4s57KeNicxQ3w`; existing `HISTORY_TODAY_TIMES` OAuth profile.
- Other channel settings, existing account tokens, unrelated local edits and cost settings preserved.
- Explicit current authorization: English longform (latest owner limit:50–840seconds) plus Shorts, Qwen first, thumbnail/captions, randomized daily including weekends, first actual episode private.

## Evidence before production

- Prior content run [47497192101](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/47497192101) failed in archival renderer after exact OAuth preflight. Existing worker hid subprocess output in a queue log omitted from its artifact. This change archives that log.
- Four dated-package sources and item photograph were fetched HTTP200 locally; source-content/rights terms passed. Stanford and National Archives establish the boycott chronology; avoid conflicting court/formation dates in a separate NPS article.
- Photograph P73346-1a, White House Photograph Office, June15 1999. [Item-level rights](https://docsteach.org/document/parks-congressional-gold-medal/) expressly Public Domain. The film and thumbnail label it as a later-life ceremony, not 1955 footage. No commercial press photo or speech recording is reused.
- Original explanatory graphics show bus/leaflets/carpools/timeline; no false archival moving footage. Date is prominent in opening, transitions and thumbnail. One event means no cross-event chronology is invented.
- Qwen official 0.6B CustomVoice model is [Apache-2.0](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice), stock Ryan voice. No paid API, celebrity voice clone, silent narration or arbitrary footage fallback.

## Implementation and checks

- Dated factual/rights packages; source-change gate; measured50–840s longform/30–60s portrait Short; ASR word checks and timed English captions; standalone SRT; thumbnail.
- Review binds the rendered package and five media hashes. Upload reservation precedes external POST; accepted ID is saved before thumbnail/readback; uncertain state blocks reupload. Existing IDs are reconciled with required privacy and exact channel. Thumbnail can be retried without uploading the video again.
- Existing randomized daily calendar includes all seven days; remove duplicate fixed09:23 trigger. Select a due channel before installing History-only CPU speech tools. Missing reviewed History package is isolated so healthy channels can continue.
- Local targeted checks:62 passed,2 Linux-only worker checks skipped on Windows; subsequent private-reconciliation check added and14 History-specific checks pass. Both workflow YAML, compilation and diff checks pass.
- PR [351](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/pull/351). Initial GitHub CI, free-TTS policy and owner-pool checks succeeded. Later-commit checks and final production verification pending.

## Actual production status

- PR351 merged at9c7df5ae; PR353 merged at5c1c3f74. Main worker CI47513305152 and free-TTS47513305285 succeeded.
- Render47508690665 and corrected rerender47511432461 SUCCESS. Long124.553s, Short41.974s; all9 speech checks pass. Actual frames/thumbnail and corrected caption clearance reviewed. Audio analysis and canonical-source caption reconciliation completed; no human-listening claim.
- First paired PRIVATE upload47512190659 accepted both actual videos. Long [Hw7WzoIArmY](https://www.youtube.com/watch?v=Hw7WzoIArmY) PT2M5S; Short [vMKLsrH0EoY](https://www.youtube.com/watch?v=vMKLsrH0EoY) PT42S. Both authenticated exact-channel/processing-success/private readbacks verified. No duplicate upload.
- Upload and existing-only repair47512729610 were red solely because thumbnails/set returned403 forbidden: authenticated user lacks permission to set custom video thumbnails. Actual Studio feature screen requires phone verification. No verification request/SMS submitted.
- Owner now explicitly defers phone verification, sets regular videos50seconds–14minutes, accepts automatic YouTube thumbnail, then explicitly requests PUBLIC release of both actual HISTORY videos. Standalone reviewed JPG remains archived; old403 receipt remains recorded separately. New explicit release_existing stage changes only stored IDs' status, preserves writable status settings, verifies exact identity and final privacy; it cannot upload another video. Public release run/readback remains pending at this checkpoint.
- Official length rule checked: https://support.google.com/youtube/answer/71673 : default upload up to15minutes; verification for longer videos.50seconds does not have to be extended to one minute for a landscape regular video.

## Known limitations

- Installed Pinokio started successfully, but its version lacks the `/pinokio/path/pterm` route (404); configured-home/PATH executable checks also found no pterm. Do not claim working launcher automation or update/install without authorization. This run uses the same official Qwen model on the GitHub CPU runner; does not depend on keeping the PC open.
- A reviewed package currently exists only for December5. Later daily slots stop with `WAITING_REVIEWED_PACKAGE` until sourced scripts/assets are available. Year-round autonomous research/factual approval is not complete.
- Public release has since completed as recorded below. Future reviewed packages remain outstanding.

## Verified public release (supersedes pending status above)

- Owner explicitly changed the first episode requirement from private to PUBLIC. API-only release run47516204765 failed403 because the current token cannot update status; it did not upload replacement videos.
- Used the existing signed-in YouTube Studio to save Public on the two stored IDs, then ran existing-ID reconciliation. Final [Actions47518059436](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/47518059436) SUCCESS.
- Final receipt readback: long `Hw7WzoIArmY` PUBLIC/processing succeeded/PT2M5S and Short `vMKLsrH0EoY` PUBLIC/processing succeeded/PT42S, both exact channel `UCVBvZwodUF4s57KeNicxQ3w`. Receipt: `data/history_tv_receipts/history-2026-12-05-montgomery.json`; workflow dashboard reconciled. No new upload during repair/release.
- PR354 merged at `fd33b28b37d1db382043bc9cc7cd342311591888`. Custom thumbnail remains explicitly deferred by owner, automatic YouTube thumbnail accepted. Phone verification was not attempted. Daily source-reviewed packages beyond December5 are still outstanding.
- Additional public cafe-jazz receipt already exists: `2yECC4BktVc`, run47470720145. Avoid duplicate publication. Healing run47515755708 failed before upload: verified natural field recording required. Preserve this gate; no synthetic rain is approved. Invention publication is not yet verified. NASA remains excluded while suspended; owner appeal already submitted, cause not independently established.
