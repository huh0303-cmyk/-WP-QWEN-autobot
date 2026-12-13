# CAFE_CLASSIC1 (channel_key mbb, @cafe_classic1) — Studio restriction check 2026-12-13

Checked in YouTube Studio (owner's Chrome), channel UC7jOhyMa-FIrzZuea97z1Pw, 27 videos.

## What the two labels mean on this channel
- **수익 창출 제한** (grey "i"): Content ID audio claims. The channel is not monetized yet, so Studio says it has
  no effect now; once monetized, claimants take the ad revenue of these videos. Not an advertiser-friendly issue.
- **부분적으로 차단됨**: the same kind of Content ID claim, plus the claimant blocks viewing in Russia/Belarus.
  All 5 of these videos are private.

## Per video (claims / claimed audio vs length)
| video | state | label | claims | claimed / length |
|---|---|---|---|---|
| QbZwooX-_Z0 | public | limited | 10 | 63m of 64m |
| QLBGaQDJJMQ | public | limited | 6 | 39m of 67m |
| HUnxnM7RRS4 | public | limited | 9 | 57m of 81m |
| dZYbcPPZFZg | public | limited | 7 | 35m of 87m |
| s_rA1MYtgoM | public | limited | 5 | 30m of 39m |
| wLimrlkWsRQ | public | limited | 8 | 51m of 83m |
| Nv1Npar2Hu4 | public | limited | 6 | 41m of 76m |
| fhsTNULqqN8 | public | limited | 1 | 7.6m of 23m (6:00-13:36) |
| aXowfYGmMFg | public | limited | 3 | 18m of 28m |
| mdEAxGfAHuY | public | limited | 1 | whole (6.7m) |
| 1lvFqa2bVqo | public | limited | 4 | whole (24m) |
| fhTLjA5QqF4 | public | limited | 1 | 4m of 76m (39:30-43:33) |
| RVzKg8KPvO8 | public | limited | 2 | 12m of 55m (23:12-30:03, 31:47-37:06) |
| dpexgjCfUOI | public | limited | 7 | 45m of 61m |
| lYnCDPg2j3I | public | limited | 3 | 32m of 33m |
| GFdRZ_mumH0 | public | limited | 4 | 20m of 24m |
| jihSVqaWnR8 | public | limited | 1 | whole (8m) |
| VdxkNVRal8w | public | limited | 8 | 61m of 75m |
| ZEq-xWGG6tc | private | blocked RU/BY | 3 | 22m of 55m |
| -zeSwQzyBhg | private | blocked RU/BY | 7 | 34m of 53m |
| Adn84SJJXAE | private | blocked RU/BY | 15 | 56m of 63m |
| yHvcGLdGfjA | private | blocked RU | 11 | 53m of 85m |
| ap8JXoFfP5Q | private | blocked RU/BY | 6 | 23m of 73m |

Claimants include WMG (Nar International, PLG UK Classics, WM France), SME (Sony Classical), UMG (Decca),
ORFIUM/Hexacorp (Pantheon Classics), Naxos, Kontor/Membran, Merlin labels. Performers include Artur Schnabel,
Bruno Walter/NY Philharmonic, Angela Hewitt, Django Reinhardt.

## Root cause
`scripts/youtube_playlist_maker.py` took any archive.org audio whose uploader set a public-domain license.
Those are mostly commercial recordings: the composition is public domain, the recording is not.
Fixed on branch claude/project-thread-xag5w2: only Musopen / Open Goldberg CC0 or PD-mark releases; fail closed otherwise.

## Metadata fixed in Studio (2026-12-13)
- QbZwooX-_Z0, ZEq-xWGG6tc: removed "Owner-approved ..." from title and first description line.
- QLBGaQDJJMQ: removed "licensed or public-domain classical recordings; ..." from title/description (it was false).
- Nv1Npar2Hu4: title/description were a file name (2026_8_13_1742.mp4); replaced.
Same internal wording source fixed in `scripts/seed_playlist_calendar.py` and `config/youtube_channels.json` (mbb tone).

## Not done (needs owner decision)
- Studio "세그먼트 자르기" is permanent (Studio: cannot be undone). Not applied.
- No disputes filed. No video deleted or made private.
