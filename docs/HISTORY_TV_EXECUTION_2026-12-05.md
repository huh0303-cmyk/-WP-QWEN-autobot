# HISTORY TV execution — December 5, 2026 KST

Task: `history-tv-20261205`. Execution owner: current Codex assistant.

## Scope and preserved identity

- Existing operational engine: `huh0303-cmyk/-WP-QWEN-autobot`, not a new repository.
- History channel: `UCVBvZwodUF4s57KeNicxQ3w`; existing `HISTORY_TODAY_TIMES` OAuth profile.
- Other channel settings, existing account tokens, unrelated local edits and cost settings preserved.
- Explicit current authorization: English 1–15 minute longform plus Shorts, Qwen first, thumbnail/captions, randomized daily including weekends, first actual episode private.

## Evidence before production

- Prior content run [47497192101](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/47497192101) failed in archival renderer after exact OAuth preflight. Existing worker hid subprocess output in a queue log omitted from its artifact. This change archives that log.
- Four dated-package sources and item photograph were fetched HTTP200 locally; source-content/rights terms passed. Stanford and National Archives establish the boycott chronology; avoid conflicting court/formation dates in a separate NPS article.
- Photograph P73346-1a, White House Photograph Office, June15 1999. [Item-level rights](https://docsteach.org/document/parks-congressional-gold-medal/) expressly Public Domain. The film and thumbnail label it as a later-life ceremony, not 1955 footage. No commercial press photo or speech recording is reused.
- Original explanatory graphics show bus/leaflets/carpools/timeline; no false archival moving footage. Date is prominent in opening, transitions and thumbnail. One event means no cross-event chronology is invented.
- Qwen official 0.6B CustomVoice model is [Apache-2.0](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice), stock Ryan voice. No paid API, celebrity voice clone, silent narration or arbitrary footage fallback.

## Implementation and checks

- Dated factual/rights packages; source-change gate; measured 60–900s longform/30–60s portrait Short; ASR word checks and timed English captions; standalone SRT; thumbnail.
- Review binds the rendered package and five media hashes. Upload reservation precedes external POST; accepted ID is saved before thumbnail/readback; uncertain state blocks reupload. Existing IDs are reconciled with required privacy and exact channel. Thumbnail can be retried without uploading the video again.
- Existing randomized daily calendar includes all seven days; remove duplicate fixed09:23 trigger. Select a due channel before installing History-only CPU speech tools. Missing reviewed History package is isolated so healthy channels can continue.
- Local targeted checks:62 passed,2 Linux-only worker checks skipped on Windows; subsequent private-reconciliation check added and14 History-specific checks pass. Both workflow YAML, compilation and diff checks pass.
- PR [351](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/pull/351). Initial GitHub CI, free-TTS policy and owner-pool checks succeeded. Later-commit checks and final production verification pending.

## Actual production status

- Render run [47508690665](https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/runs/47508690665) dispatched on the isolated feature branch. CPU speech/model installation in progress at this checkpoint.
- No new actual episode video ID or upload success claimed yet. Existing four-second private technical diagnostics are not a completed editorial episode.

## Known limitations

- Installed Pinokio started successfully, but its version lacks the `/pinokio/path/pterm` route (404); configured-home/PATH executable checks also found no pterm. Do not claim working launcher automation or update/install without authorization. This run uses the same official Qwen model on the GitHub CPU runner; does not depend on keeping the PC open.
- A reviewed package currently exists only for December5. Later daily slots stop with `WAITING_REVIEWED_PACKAGE` until sourced scripts/assets are available. Year-round autonomous research/factual approval is not complete.
- Actual audio/frame review and authenticated private upload must be appended before reporting first-episode completion.
