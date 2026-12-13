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


def texts(cfg, meta):
    name = cfg["title"].title() if cfg["title"] != "NEW YORK" else "New York"
    mins = round(meta["seconds"] / 60)
    season = "Winter " if cfg.get("season") == "winter" else ""
    title = "%s %sCity Walk 2026 | %d-Minute Relaxing Street Walk with Music" % (name, season, mins)
    d = ["A calm %d-minute walk through %s, %s, with music and no talking." % (mins, name, cfg["country"].title()),
         "Recent high-quality street footage, edited into one relaxing city walk.", ""]
    if meta.get("chapters") and len(meta["chapters"]) >= 3:
        d.append("Places")
        d += ["%s %s" % (t, loc) for t, loc in meta["chapters"]]
        d.append("")
    d.append("Music")
    d += ["- %s - %s (%s, via Wikimedia Commons)" % (m["title"], m["artist"], m["license"]) for m in meta["music"]]
    d += ["", "Video footage (free stock, used under their licenses)"]
    users = []
    for c in meta["clip_credits"]:
        tag = "%s (%s)" % (c["user"], "Pexels" if "Pexels" in c["license"] else "Pixabay")
        if tag not in users:
            users.append(tag)
    d.append("Filmed by " + ", ".join(users) + ".")
    d += ["", "#%scitywalk #citywalk #walkingtour #travel #%s" % (name.replace(" ", "").lower(), name.replace(" ", "").lower())]
    tags = [name, "%s walk" % name, "city walk", "walking tour", "%s travel" % name, "relaxing walk",
            "%s street" % name, "travel video", "Ktrip365"]
    return title[:100], "\n".join(d)[:4900], tags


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
                        "defaultLanguage": "en", "defaultAudioLanguage": "zxx"},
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
