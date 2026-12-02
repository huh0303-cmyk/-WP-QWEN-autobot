# Daily 100-lesson course continuity — December 2, 2026 KST

Owner instruction: continue the existing Korean, English, Japanese and Chinese
beginner series, one lesson per day at randomized times including weekends.
Use prominent N강/100강, friendly emoji, three readable phrase blocks, original
script, Latin romanization, Korean pronunciation, Korean and English meanings.
Share the daily lesson and card between Instagram and Threads. Politics and
shopping retain their existing roles and two daily slots.

## Findings
The actual repository is huh0303-cmyk/-WP-QWEN-autobot. Main inspected at
2a2c285. The account policy had two posts daily for all accounts; no lesson
counter or 100-topic curriculum existed. The independent Threads publisher used
TEXT media, discarding card content. Two independently locked publishers could
reserve the same destination. Saved verified receipts contain unnumbered Korean
and Japanese lessons on December 2, but do not establish the last lesson numbers
for any of the four languages. No historical lesson number is invented.

## Prepared change
- Four language brands: one slot in 08:10–22:50 KST per platform/day.
- 100 ordered beginner topics, shared durable daily content cache and number.
- Advance from a verified published lesson, never reset automatically after 100.
- Three light phrase panels, course label and counter, emojis in captions.
- Threads uses the shared image publisher, identity checks and receipts.
- Shared scheduled-workflow lock; daily guard includes reserved/uncertain/manual
  attempts, while a failing destination does not block other accounts.
- Existing main publication remains unchanged while this draft awaits baseline.

## Initial validation and remaining work (superseded below)
18 targeted tests passed (language scheduling/progression/daily guards and Meta
identity validation); multilingual three-panel PNG rendered and visually checked.
Python compilation and git diff whitespace checks passed. No new live publication
was attempted. Local gh is unauthenticated; GitHub connector and git remote work.
PC devices were offline, but no PC is needed for this code change.

Required input: last published lesson number for each of the four languages,
from the owner or an authenticated inspection of the existing numbered posts.
Set config/meta_language_course.json last_verified_lesson accordingly; test and
merge this prepared change, then verify workflow runs and actual publication URLs.
Null baselines deliberately block the new numbered publisher, so do not merge
before establishing them. No request for a new paid service is needed.

## Owner confirmed start and requested visual/audio upgrade — December 2 KST

Owner instructed all four languages to start at 3강/100강. Set the starting offset
to 2; this is an owner-selected offset, not a claim that historical posts proved
lesson 2. Ready to merge after the tests below.

Replaced the first renderer with editorial flashcards: brand-specific colors,
large original text, separate romanization, Korean pronunciation/meaning, English
meaning, numbered panels and visible course progress. Added reviewed lesson 3
(self-introduction) for all four languages so the first lesson does not depend on
text-generation API availability. Subsequent lessons follow the 100-topic course.
Fixed cross-platform duplicate gating (same lesson is allowed on both platforms,
repeat in the same destination is blocked) and legacy null counter compatibility.

TTS request: use the engine installed inside Pinokio. Both registered PCs were
offline at the time of checking; no Pinokio engine/endpoint/voice is verified.
Do not claim TTS is connected or replace it silently with another provider.
Receipts now contain original-script TTS phrase manifests, 3 repetitions each.
scripts/meta_language_audio_video.py builds an MP4 from a rendered card and three
actual generated WAV files, with a pause after each repetition; it requires real
audio files and checks that the output has an audio stream. This is preparation,
not proof of spoken output. No audio video is auto-published in this revision.
Next step when PC reconnects: inspect the installed Pinokio engine, run all four
language voice checks, generate/listen to actual speech, then connect verified
video output to platform publication. Static cards continue independently.

Validation: 21 tests passed, including all four card renders, null legacy counter,
shared lesson progression, destination identity and required real audio inputs.
Pinokio-generated speech and live numbered publication remain unverified.

## Deployment evidence
PR #326 merged to main as eef49154a4038a6ef7be1a7f4dfddad051a59042.
Fetched main config confirms all four offsets are 2. Public PR UI also showed
Merged. No numbered publication receipts existed at the verification point.
Manual workflow dispatch was unavailable in the cloud browser's logged-out
session; no sign-in/credential changes were attempted. Existing scheduled
workflows remain configured. Pinokio connection still awaits the offline PC.
