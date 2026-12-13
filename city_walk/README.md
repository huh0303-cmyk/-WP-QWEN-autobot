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
