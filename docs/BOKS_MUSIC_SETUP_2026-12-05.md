# Boks Music identification and installation preflight — December 5, 2026 KST

Task: `boks-music-kpop-20261205`, additional owner request during HISTORY production.

## Identified program

The owner described Boksajang's downloaded music program and asked to verify
unlimited song generation/downloads, install it, and support K-pop production.
Found `Downloads/boks-music-main/boks-music-main`, package version
`0.1.0-beta.7`, source only. Folder modification timestamp is November28; do not
claim that an installation happened yesterday. No app-data, node_modules, installed
Boks Music app or running Boks Music process was found in the checked locations.
The separately downloaded Boks YouTube Finder is a different product.

Official sources:
- [Boks Music product page](https://www.boksajang.com/projects/boks-music/)
- [Source](https://github.com/boksajang/boks-music)
- [Current portable release](https://github.com/boksajang/boks-music/releases/tag/v0.1.0-beta.7-portable)
- [YuE2 model license](https://github.com/dsmpd/YuE2/blob/main/MODEL_LICENSE)

Release API readback: asset `Boks.Music-0.1.0-beta.7-portable-win-x64.zip`,
134,990,350 bytes, declared SHA256
`7e8935b7691456891bb6fe9a4087d1252f9dca3e7e6fa7a118c8887a3c5ab3be`.
This is release metadata, not a claimed downloaded/checksummed installation.

## Generation, downloads and commercial use

- Music runs locally through YuE2/yue2.cpp. The application song-count input accepts
  positive whole numbers without a fixed upper cap; each is a queued local job.
  No Suno-style service credit purchase is required by that local generation path.
  Compute time, memory, disk capacity and failures still limit actual throughput.
- Generated tracks can be exported to files; stems, artwork and subtitles also have
  export actions. Source UI inspection confirms these actions, but no actual
  generated song/export is verified on this PC.
- Optional Claude/Codex lyric/planning agents use subscription login and retain
  their own usage limits. Local music generation does not make those unlimited.
- App source is MIT, which does not license every engine/model or input recording.
- YuE2's September16 individual-creator permission permits personal creators and
  musicians to generate/publish/sell/license/monetize outputs without model
  royalties, subject to its terms. Commercial model use by companies needs a
  separate license. This does not grant rights in third-party input/output music.
- SheetSage2 cover analysis has separate CC BY-NC terms without the same individual
  creator exception. Do not equate original-song permission with unrestricted
  commercial covers, model redistribution, or company use.

## Actual installation preflight

The app's own `inspectHostSystem`, `installationOptions` and
`installationRecommendation` were run read-only with Node on the existing source.

- Windows x64, Intel i5-1135G7, RAM16GB, Intel Iris Xe; no NVIDIA GPU detected.
- Only C drive is available. Measured remaining space fluctuated around0.8–1.0GB;
  the app floors this to `0 GB`.
- All four bundled music configurations return `supported:false` and
  `recommendation.available:false`: the current Windows integrated bundle requires
  NVIDIA CUDA; a complete bundle for this Intel-only PC is not registered.
- Public README gives35–39GB; the actual downloaded beta7 model catalog is more
  conservative: Q5/Q6 need47GiB, Q8 needs48GiB, BF16 needs51GiB. The smallest
  supported Windows configuration also requires at least6GB NVIDIA VRAM under the
  app's installation policy.
- Another registered desktop was offline. The owner explicitly answered that
  only the current PC can be used. No other-device installation is assumed.

Status: `BLOCKED_CURRENT_PC_GPU_AND_STORAGE`. No full engine/model download,
unsafe disk-filling installation, paid GPU purchase, file cleanup/deletion or
driver/security bypass was performed. A source folder is not an installed working
music service. No K-pop track or download receipt is claimed.

Next practical prerequisites for this particular local bundle: supported NVIDIA
hardware and sufficient model/project storage. With current-PC-only unchanged,
do not report Boks local unlimited K-pop generation as available. Existing Suno
access, credits and any alternate cloud music workflow need their own actual
verification; they were not consumed by this preflight.


## Superseding CPU route and owner steering

The owner explicitly requires the best workable current-PC-only setup for French/Japanese sweet romantic acoustic, Korean K-pop and cafe jazz, and authorizes necessary compression/cleanup without repeated storage questions. The Boks CUDA auto-installer restriction is not a general ban on CPU music generation. Official YuE2 Studio supports processor/Vulkan, and now integrates native ACE-Step.

Installed current YuE2 Studio5.5.0 portable after verifying the release hash above in the session; actual release hash b866b66d0d5a0961054a2b7acf948d0e8e378bf565175c76f6505a400072b431. CPU/Vulkan files178,566,949bytes installed at the standard local app path, only CUDA DLLs omitted. The official MCP service actually responds on loopback; version5.5.0 and CPU backend read back. Native ACE-Step runtime revision5a4759d24d30c6172e19233b5a6c120acae4f6b8 installed and verified by Studio. Profile minimal is3,277,122,816bytes, weights not yet complete and no song/sample/export claimed. CPU speed and French/Japanese/Korean singing remain actual-test items.

Exact browser-cache deletion was blocked by automatic policy despite user approval; no bypass or deletion. Used file-preserving compression and official npm package-download-cache cleaning instead. Stored songs, account configurations and user documents remain available.

## Actual CPU results and owner correction (supersedes pending weights above)

- All four minimal ACE-Step GGUF files completed, total3,277,122,816bytes. Studio reports profile ready; pinned model revision `666ac70204440867d8c01ba4b119cc79c95b370a`.
- Four30-second local MP3s generated/exported (French, Japanese, Korean K-pop, instrumental cafe jazz), followed by two90-second French/Japanese files. Actual export is a stable copy of original local MP3. No Suno or paid music API used. ACE-Step base and GGUF distribution cards state MIT; third-party input rights remain separate.
- These files are technical samples, NOT accepted completed romantic songs. Owner heard guitar without singing and explicitly rejected90-second output. Previous duration/level checks did not verify vocals or lyric coverage; do not infer vocals from a prompt or claim the requested song complete.
- Current required result: two original love songs, Japanese and French,150–180seconds each, prominent audible female singing, unplugged/acoustic romantic ballad, full original lyrics supplied separately. No copyrighted song/artist imitation. Verify vocal presence, language and lyric coverage before delivery or publication.
- Found the prior `think:false` requests bypassed ACE-Step semantic LM planning when duration was supplied. Enabling the supported planner is the next test, not proof of a fix. RAM paging and nearly full system disk remain real CPU constraints. No new heavy job should be started without adequate working space.
- User authorizes file-preserving compression/necessary cleanup; automated deletion review still blocks the previously identified paths. No bypass. No unlimited performance or singing-quality claim.
