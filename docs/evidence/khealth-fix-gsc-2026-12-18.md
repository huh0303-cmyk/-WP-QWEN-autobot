# k-health365 fixes + GSC index numbers (2026-12-18)

## Fixes (khealth-qc-patch runs 50199983214, 50201536448; backups in artifacts)
- 18786 retitled 유산균 제품 고르는 법… (was near-duplicate of 17091); new excerpt/intro, H2 + 2 FAQ reworded, 2 unsupported sentences removed, tags 5177/5833 removed.
- 16693 excerpt: quoted other-post title rewritten.
- comma-joined junk tags removed from 9 posts (19022,18786,17942,17091,17089,16693,15522,15521,13992).
- extra publish: 19031 겨울철 노로바이러스 식중독 예방… (run 50200382750, SEO 75/70); 3 typos fixed.
- root cause of repeated gut topic fixed on branch (editorial_topic_scope regex, keyword-only recent check, shuffle).

## GSC numbers

WP = URL Inspection API on published posts (daily metrics 2026-12-17). Korean-slug sites (k-health365, kieca-korea) were under-reported: lowercase %-encoding → 'unknown'. Fixed in core_metrics_gsc.py.
Search Analytics = pages with ≥1 impression, 2026-11-18..2026-12-15 (probe run 50200344264). UI = Page indexing report 2026-11-09.

| site | indexed/posts (API 12-17) | UI 11-09 | pages w/ impressions 28d |
|---|---|---|---|
| korea365.org | 168/198 | 174 | 71 |
| studyinkorea365.com | 112/154 | 114 | 0 |
| koreainsurance365.com | 101/129 | 111 | 55 |
| koreawedding365.com | 95/166 | 95 | 55 |
| ktech365.com | 91/114 | 83 | 25 |
| kskin365.com | 86/142 | 69 | 0 |
| kworld365.com | 25/92 | 63 | 2 |
| koreataxnlaw.com | 23/99 | 18 | 11 |
| jobinkorea365.com | 22/65 | 23 | 17 |
| k-visa365.com | 11/75 | 13 | 10 |
| koreainvest365.com | 6/163 | 13 | 0 |
| kfinance365.com | 5/130 | 12 | 1 |
| k-trip365.com | 3/101 | 6 | 4 |
| kieca-korea.org | 2/113 | 79 | 40 |
| jobkoreaglobal.com | 2/128 | 9 | 1 |
| koreamedicaltour.com | 1/117 | 5 | 1 |
| oliveyoungkorea.com | 1/96 | 2 | 11 |
| kstudy365.com | 1/97 | 3 | 0 |
| k-health365.com | 0/403 | 1 | 1 |
| koreacrypto365.com | 0/116 | 10 | 1 |
| krealestate365.com | 0/90 | 5 | 1 |
| jobkorea365.com | 0/102 | 10 | None |
| koreanews365.com | 0/161 | 30 | 0 |
| k-trip365.blogspot.com | None/None | 31 | 1 |
| kworld365seoul.blogspot.com | None/None | 4 | 0 |
| kstudy365.blogspot.com | None/None | 15 | 0 |
| koreainsurance365.blogspot.com | None/None | 2 | 0 |
| kfinance365.blogspot.com | None/None | 41 | 0 |
| k-visa365.blogspot.com | None/None | 15 | 4 |
| koreanews365daily.blogspot.com | None/None | 1 | 0 |
| koreainvest365.blogspot.com | None/None | 34 | 1 |
| koreacrypto365.blogspot.com | None/None | 3 | 0 |
| jobinkorea365.blogspot.com | None/None | 21 | 0 |
| koreawedding365.blogspot.com | None/None | 5 | 0 |
| theseouljournal.blogspot.com | None/None | 14 | 0 |
| ktech365.blogspot.com | None/None | 32 | 0 |
| kieca-korea.blogspot.com | None/None | 5 | 0 |
| ki-korea.blogspot.com | None/None | 37 | 0 |
| ksa-korea.blogspot.com | None/None | 4 | 0 |
| koreataxnlaw.blogspot.com | None/None | 10 | 8 |
| jobkoreaglobal.blogspot.com | None/None | 12 | 0 |
| studyinkorea365.blogspot.com | None/None | 13 | 0 |
| korea365guide.blogspot.com | None/None | 9 | 10 |
| sis-korea.blogspot.com | None/None | 20 | 3 |
| krealestate365.blogspot.com | None/None | 8 | 8 |
| skin.k-health365.com | None/None | 0 | 0 |
| glow.k-health365.com | None/None | 0 | 0 |
| korea-life-support365.blogspot.com | None/None | 11 | 2 |
| koreamedicaltour1.blogspot.com | None/None | 25 | 0 |
| kworld365.blogspot.com | None/None | 2 | 0 |
| seoulintlschoolguide.blogspot.com | None/None | 31 | 0 |

k-health365 URL-form check (15 newest posts): 0 indexed; 5 'Crawled - currently not indexed' (last crawl 2026-12-11) when written in uppercase/plain form, 10 unknown.
