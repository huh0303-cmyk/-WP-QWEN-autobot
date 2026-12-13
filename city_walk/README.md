# City walk long-form videos (K-trip channel, private only)

Chairman request 2026-12-13: keep making long, recent, high-quality city-walk videos (Seoul, London, Paris,
New York, Bangkok), music only, magazine-cover city name in the dead centre, small verified location captions,
big uppercase ending. Upload every video **PRIVATE** to YouTube @Ktrip365 (`UCiZ3ICOVk7W7p5vWeX9OJ7A`).
The Chairman reviews and makes videos public himself. Free sources only.

## Who does what
| Step | Who | Why |
|---|---|---|
| Curate clips (season, masks, quality, true location) | Claude, from `review` contact sheets | needs eyes on the frames; done in batches, not daily |
| Build + private upload | GitHub Actions `city-walk.yml` (no AI, no tokens) | runs even when the PC is off; free minutes on this repo |
| Public transition | Chairman in YouTube Studio | review gate |
Codex and Aside are not used: nothing needs a sign-in and there is no coding gap a second agent would fill.

## Flow
1. `review` (manual): `review.py` searches Pexels + Pixabay with hard rules (landscape, >=1920 px, >=8 s, Pexels id >= 14M /
   Pixabay id >= 150k = recent uploads, no COVID-era footage, title/tags must name the city, no summer/beach/mask/drone words)
   and makes contact sheets -> draft release (internal).
2. Claude checks the sheets and writes `library/<city>.json`: `ok`, `hero` (opening scene = thumbnail), `light`
   (day/dusk/night order), `start`, and `loc` + `loc_ev` only when the clip title names the place **and** the frames match.
   Uncertain place = no caption.
3. `build` (daily when `config.json` `daily` is true, or manual): `pick_city.py` picks the city uploaded longest ago that still has
   enough unused clips; `build.py` makes a ~10 min 1080p video (crossfades, grade, centre cover, labels, ending, music),
   thumbnail from the opening scene, credits. `upload.py` uploads PRIVATE after an exact channel check, sets the thumbnail,
   verifies channel + privacy, writes `receipts/<date>_<city>.json` and marks the clips in `used.json` (never reused).
4. Music (`library/music.json`): public domain / CC0 recordings from Wikimedia Commons; in December a Christmas jazz track
   opens the video. Sources and licences go in the video description.

Fonts in `fonts/` are SIL Open Font License (licence files alongside).

## Runbook (enough for Codex or any agent to run alone)
Prerequisites already in place (names only, never put values in files): environment `youtube-channels-2` with
`YOUTUBE_OAUTH_CLIENT_ID`, `YOUTUBE_OAUTH_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN_KTRIP365`; repo secrets `PEXELS_API_KEY`,
`PIXABAY_KEY` (fallback `PIXABAY_API_KEY`).

1. Review a city: `gh workflow run city-walk.yml -f mode=review -f city=paris`
   (only one run at a time: the `city-walk` concurrency group cancels an older *pending* run, so dispatch one, wait, then the next).
   Output = draft release `citywalk-review-<city>-<run_id>` with `review_<city>.zip` (contact sheets + `<city>_cands.json`).
   Download assets with `gh api -H "Accept: application/octet-stream" repos/<owner>/<repo>/releases/assets/<id>`.
2. Look at every sheet. Reject: summer clothes/green trees, masks, drones, timelapse, blurry, wrong city, people's faces in close-up.
   Write `picks.json`, then `python city_walk/make_library.py <city>_cands.json picks.json city_walk/library/<city>.json`.
3. PR + merge, then build and upload PRIVATE:
   `gh workflow run city-walk.yml -f mode=build -f city=paris -f upload=true -f review_copy=true`
   Success lines in the log: `intro: hyperframes`, `IDENTITY_OK`, `PUBLISH_OK ... private`. The receipt goes to `receipts/`,
   used clip ids to `used.json` (a clip is never used twice). `review_copy=true` adds a draft release with `preview_720p.mp4`.
4. Delete the draft releases once copied.

What each file does: `cities.json` (title, font, search words per city), `config.json` (daily on/off, minutes, rotation),
`review.py` (search + contact sheets), `make_library.py` (curation -> library), `build.py` (render), `hf_intro.py`
(HyperFrames 6 s magazine-cover intro; falls back to a still cover), `overlays.py` (cover, labels, shop card, ending),
`upload.py` (Korean-first title/description/tags, private upload, receipt), `library/music.json` (PD/CC0 tracks),
`library/shop_links.json` (Coupang Partners links + disclosure; city hotel links are empty until made in the Partners portal).

Known limits: the K-trip OAuth token only uploads (no title edits, no pinned comment); custom thumbnails fail until the channel
is phone-verified, so the cover sits at the very start for YouTube's auto-thumbnail. Never switch a video to public.
Replaced: the PC-only New York scripts in `D:\nyc_xmas_pov\` (not in this repo) are superseded by this folder.
