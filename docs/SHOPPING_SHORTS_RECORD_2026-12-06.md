# Shopping Shorts auto-generator — work record (2026-12-06 KST)

- Requested by: Chairman ("가장 확실한 쇼핑쇼츠 자동프로그램 만들어줘")
- Branch: `claude/project-thread-voyzi5` · Code: `shopping_shorts/` · Workflow: `.github/workflows/shopping-shorts.yml`
- Scope: product JSON -> script -> free TTS -> 9:16 video/SRT/thumbnail/description bundle. **No upload/publication.**

## Decisions
- Free-only: Gemini free (3 keys x KO model chain) -> Groq -> OpenRouter :free -> Cerebras -> fact-only template.
- Voice: Edge TTS (free). espeak-ng offline fallback only with `--allow-offline-voice`; such bundles are `NEEDS_REVIEW`.
- No scraping. Products come from operator JSON or the verified Coupang weekly catalog (lock window enforced).
- Disclosures: on-screen ad badge for the whole video; Coupang Partners exact sentence and price-change note in description; health disclaimer for health category.

## Verification so far
- Local container: 19 pytest tests pass (gates, engine fallthrough, catalog lock, end-to-end render with stub audio, dedupe).
- Local container cannot reach Edge TTS (egress proxy 403), so a sample was rendered with espeak-ng (status NEEDS_REVIEW, 37.2 s, 1080x1920, -15.7 dB mean).
- Real Edge TTS + LLM run: pending GitHub Actions run on this branch.

## Findings
- `config/affiliate/global-weekly-10.json` (set `global-week-2026-11-05`) lock window ended 2026-11-19 00:00 KST; rotation status `pending_verified_account_generated_products`. Catalog mode refuses it until the owner rotates the set.

## Open
- Upload target (file only / YouTube private / multi-channel) awaiting Chairman choice.
