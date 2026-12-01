# Image usage follow-up — 2026-12-01 KST

Task: ddalkkak-image-limits-20261201
Findings: Chrome Web Store 2.0.31 says one rewarded advertisement grants one hour of extension access; membership removes extension advertising/access restrictions, not upstream AI quotas. Image generation uses signed-in Gemini/ChatGPT accounts. No guaranteed free daily image count established. OpenAI Free Tier FAQ states separate image limits and in-product reset notices. Current Gemini personal-account help describes compute-based five-hour windows and weekly limits; no fixed daily image count should be promised. Account-specific remaining allowance was not inspected.

Proposal: use browser-assisted generated visuals for selected London posts; save approved images and metadata to an asset queue, let existing API workers consume them, maintain stock/local fallback. Language cards should use deterministic text overlays on approved backgrounds, shopping should preserve actual product photos, political reporting should use verified documentary visuals. Proposed first pilot: six brand posts with one image each (six required assets, not a provider quota claim). Integration remains unimplemented and untested; no generation/publication/config changes occurred.

Sources:
https://chromewebstore.google.com/detail/easy-peasy-sns-%E2%80%94-blogger/jgfdeppnjijgddbledcbhgiinddkcjem?hl=ko
https://help.openai.com/en/articles/9275245-chatgpt-free-tier-faq
https://support.google.com/gemini/answer/16275805?hl=en
