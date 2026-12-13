"""Step 3 (automatic): upload a finished city-walk video to the K-trip YouTube channel as PRIVATE.

Safety: refuses unless channels?mine=true is exactly the locked K-trip channel id; always privacyStatus=private;
verifies the uploaded video's channel and privacy before writing a receipt and marking the clips as used.
Never makes anything public (public transition = Chairman decision in YouTube Studio).

usage: python upload.py <city> <out_dir>
env  : YOUTUBE_OAUTH_CLIENT_ID_KTRIP365, YOUTUBE_OAUTH_CLIENT_SECRET_KTRIP365, YOUTUBE_OAUTH_REFRESH_TOKEN_KTRIP365
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import mark_used  # noqa: E402

CHANNEL_ID = "UCiZ3ICOVk7W7p5vWeX9OJ7A"   # @Ktrip365 (config/youtube_token_only_channels.json)
PROFILE = "KTRIP365"


def service():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build as gbuild

    cid = os.getenv(f"YOUTUBE_OAUTH_CLIENT_ID_{PROFILE}", "")
    csec = os.getenv(f"YOUTUBE_OAUTH_CLIENT_SECRET_{PROFILE}", "")
    tok = os.getenv(f"YOUTUBE_OAUTH_REFRESH_TOKEN_{PROFILE}", "")
    if not (cid and csec and tok):
        raise RuntimeError("K-trip OAuth secrets unavailable; refusing upload")
    creds = Credentials(None, refresh_token=tok, token_uri="https://oauth2.googleapis.com/token",
                        client_id=cid, client_secret=csec)
    svc = gbuild("youtube", "v3", credentials=creds, cache_discovery=False)
    rows = svc.channels().list(part="id", mine=True).execute().get("items", [])
    if len(rows) != 1 or rows[0].get("id") != CHANNEL_ID:
        raise RuntimeError("authenticated channel is not the locked K-trip channel; refusing upload")
    print("IDENTITY_OK ktrip", CHANNEL_ID, flush=True)
    return svc


KO = {"SEOUL": ("서울", "한국"), "LONDON": ("런던", "영국"), "PARIS": ("파리", "프랑스"),
      "NEW YORK": ("뉴욕", "미국"), "BANGKOK": ("방콕", "태국")}


def texts(cfg, meta):
    """Korean first (main audience), English alongside for foreign viewers."""
    en = "New York" if cfg["title"] == "NEW YORK" else cfg["title"].title()
    ko, ko_country = KO[cfg["title"]]
    mins = round(meta["seconds"] / 60)
    dec = meta["date_kst"][4:6] == "12"
    winter = cfg.get("season") == "winter"
    ko_mood = "겨울 " if winter else ""
    en_mood = "Winter " if winter else ""
    title = "%s %s거리 걷기 %d분 | %s %sCity Walk 2026" % (ko, ko_mood, mins, en, en_mood)
    d = []
    if meta.get("shop"):
        d.append("\U0001F6D2 여행 준비 추천 · Travel Picks (링크 · links)")
        d += ["\u25B6 %s\n%s" % (c["label"], c["url"]) for c in meta["shop"]]
        d += [meta.get("disclosure", ""), ""]
    d += ["%s(%s) %s거리를 %d분 동안 천천히 걷는 영상이에요. 말소리 없이 음악만 깔았어요." % (ko, ko_country, ko_mood, mins),
         "최근에 촬영된 고화질 거리 영상만 골라 한 편으로 이었어요. 여행 전 미리 걸어 보기, 공부·휴식 배경으로 좋아요.", "",
         "A calm %d-minute %swalk through %s, %s. Music only, no talking. Recent high-quality street footage."
         % (mins, en_mood.lower(), en, (cfg["country"] if len(cfg["country"]) <= 3 else cfg["country"].title())), ""]
    if meta.get("chapters") and len(meta["chapters"]) >= 3:
        d.append("장소 Places")
        d += ["%s %s" % (t, loc) for t, loc in meta["chapters"]]
        d.append("")
    d.append("음악 Music")
    d += ["- %s - %s (%s, Wikimedia Commons)" % (m["title"], m["artist"], m["license"]) for m in meta["music"]]
    d += ["", "영상 출처 Video footage (Pexels / Pixabay free licenses)"]
    users = []
    for c in meta["clip_credits"]:
        tag = "%s (%s)" % (c["user"], "Pexels" if "Pexels" in c["license"] else "Pixabay")
        if tag not in users:
            users.append(tag)
    d.append(", ".join(users))
    slug = en.replace(" ", "").lower()
    d += ["", "#%s여행 #%s걷기 #%s #citywalk #walkingtour #%s #K트립365" % (ko, ko, ko, slug)]
    tags = ["%s 여행" % ko, "%s 걷기" % ko, "%s 거리" % ko, "해외여행", "도시 걷기", "산책 영상", "%s walk" % en,
            "%s city walk" % en, "walking tour", "%s travel" % en, "K트립365", "Ktrip365"]
    if dec and winter:
        tags += ["연말", "%s 연말" % ko]
    clean = lambda x: x.replace("<", "").replace(">", "")
    return clean(title)[:100], clean("\n".join(d))[:4900], [clean(t)[:30] for t in tags]


def main():
    from googleapiclient.http import MediaFileUpload

    city, outd = sys.argv[1], sys.argv[2]
    cfg = json.load(open(os.path.join(HERE, "cities.json"), encoding="utf-8"))[city]
    meta = json.load(open(os.path.join(outd, "meta.json"), encoding="utf-8"))
    if meta.get("preview"):
        raise SystemExit("preview builds are never uploaded")
    title, desc, tags = texts(cfg, meta)
    svc = service()
    body = {"snippet": {"title": title, "description": desc, "tags": tags, "categoryId": "19",
                        "defaultLanguage": "ko"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}}
    req = svc.videos().insert(part="snippet,status", body=body,
                              media_body=MediaFileUpload(os.path.join(outd, "video.mp4"), mimetype="video/mp4",
                                                         chunksize=16 * 1024 * 1024, resumable=True))
    res = None
    while res is None:
        _, res = req.next_chunk()
    vid = res.get("id")
    if not vid:
        raise RuntimeError("YouTube returned no video id")
    thumb = "set"
    try:
        svc.thumbnails().set(videoId=vid, media_body=MediaFileUpload(os.path.join(outd, "thumbnail.jpg"),
                                                                     mimetype="image/jpeg")).execute()
    except Exception as e:  # custom thumbnails need a verified channel; the video stays private either way
        thumb = "failed: %s" % str(e)[:200]
        print("THUMBNAIL_WARN", thumb, flush=True)
    chk = svc.videos().list(part="snippet,status", id=vid).execute().get("items", [])
    if len(chk) != 1 or chk[0]["snippet"]["channelId"] != CHANNEL_ID or chk[0]["status"]["privacyStatus"] != "private":
        raise RuntimeError("post-upload verification failed; do not retry blindly (video %s)" % vid)
    receipt = dict(status="VERIFIED_PRIVATE", city=city, video_id=vid, url="https://www.youtube.com/watch?v=%s" % vid,
                   channel_id=CHANNEL_ID, channel="@Ktrip365", privacy="private", title=title, thumbnail=thumb,
                   seconds=meta["seconds"], date_kst=meta["date_kst"], clips=meta["clips"])
    os.makedirs(os.path.join(HERE, "receipts"), exist_ok=True)
    json.dump(receipt, open(os.path.join(HERE, "receipts", "%s_%s.json" % (meta["date_kst"], city)), "w"), indent=1)
    mark_used(city, meta, vid)
    print("PUBLISH_OK", json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
