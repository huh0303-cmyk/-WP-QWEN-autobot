"""Upload one rendered SeoulTopik lesson to YouTube as PRIVATE and record it.

usage: python upload_private.py <lesson.json> <video_dir> <state.json>

Safety: privacy is hard-wired to private; the authenticated channel must be
exactly the TOPIK channel; the same lesson is never uploaded twice.
"""
import json, os, sys, time, datetime as dt
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

EXPECTED_CHANNEL = "UCdA24IuR-JE7qButWv5jLqA"  # 서울국제대학-TOPIK센터 @seoul_topik1
PRIVACY = "private"


def env(*names):
    for n in names:
        v = os.environ.get(n, "").strip()
        if v:
            return v
    raise SystemExit(f"missing secret: {names[0]}")


def service():
    creds = Credentials(
        token=None,
        refresh_token=env("YOUTUBE_OAUTH_REFRESH_TOKEN_LANGUAGE_KO"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=env("YOUTUBE_OAUTH_CLIENT_ID_LANGUAGE_KO", "YOUTUBE_OAUTH_CLIENT_ID"),
        client_secret=env("YOUTUBE_OAUTH_CLIENT_SECRET_LANGUAGE_KO", "YOUTUBE_OAUTH_CLIENT_SECRET"),
    )
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def description(L, chapters_txt):
    lines = [
        f"{L['title_ko']} | {L.get('title_en', '')} | {L.get('theme_vi', '')}".strip(" |"),
        "",
        f"서울국제대학-TOPIK센터 {L['series']} {L['lesson']}강입니다. 단어를 듣고, 예문을 따라 하고, TOPIK 듣기 유형 문제로 확인해 보세요.",
        f"Học {len(L['words'])} từ vựng tiếng Hàn, luyện nói theo câu mẫu và làm bài nghe dạng TOPIK.",
        f"Learn {len(L['words'])} Korean words, repeat example sentences and try TOPIK-style listening questions.",
        "",
        "⏱ Chapters",
        chapters_txt.strip(),
        "",
        "📚 Từ vựng / 단어 / Vocabulary",
    ]
    for w in L["words"]:
        lines.append(f"• {w['ko']} — {w['vi']} — {w['en']}")
    lines += ["", "#TOPIK #học tiếng Hàn #한국어 #LearnKorean #TOPIKvocabulary"]
    text = "\n".join(lines)
    return text[:4900]


def wait_verified(svc, vid):
    last = None
    for _ in range(10):
        rows = svc.videos().list(part="snippet,status", id=vid).execute().get("items", [])
        if rows:
            v = rows[0]
            if v["snippet"]["channelId"] != EXPECTED_CHANNEL:
                raise SystemExit("wrong channel after upload")
            if v["status"]["privacyStatus"] != PRIVACY:
                raise SystemExit(f"privacy is {v['status']['privacyStatus']}, expected private")
            return v
        last = "not readable yet"
        time.sleep(3)
    raise SystemExit(f"uploaded video not verified: {last}")


def main():
    lesson_p, vdir, state_p = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    L = json.load(open(lesson_p, encoding="utf-8"))
    state = json.load(open(state_p, encoding="utf-8"))
    key = L["id"]
    if any(r.get("id") == key and r.get("video_id") for r in state["receipts"]):
        print(f"already uploaded: {key}; skipping")
        return
    svc = service()
    mine = svc.channels().list(part="id", mine=True).execute().get("items", [])
    if [c["id"] for c in mine] != [EXPECTED_CHANNEL]:
        raise SystemExit(f"authenticated channel mismatch: {[c['id'] for c in mine]}")
    # duplicate guard against the channel itself (last 50 uploads)
    up = svc.channels().list(part="contentDetails", id=EXPECTED_CHANNEL).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items = svc.playlistItems().list(part="snippet", playlistId=up, maxResults=50).execute().get("items", [])
    norm = lambda x: "".join(ch for ch in x.casefold() if ch.isalnum())
    if any(norm(i["snippet"]["title"]) == norm(L["youtube_title"]) for i in items):
        raise SystemExit(f"a video titled like this already exists on the channel: {L['youtube_title']}")
    chapters = (vdir / "chapters.txt").read_text(encoding="utf-8")
    body = {
        "snippet": {"title": L["youtube_title"], "description": description(L, chapters), "categoryId": "27",
                    "defaultLanguage": "ko", "defaultAudioLanguage": "ko",
                    "tags": ["TOPIK", "TOPIK vocabulary", "học tiếng Hàn", "từ vựng tiếng Hàn", "한국어", "Learn Korean",
                             f"어휘 {L['lesson']}강", L["series"]]},
        "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    assert body["status"]["privacyStatus"] == "private"
    req = svc.videos().insert(part="snippet,status", body=body,
                              media_body=MediaFileUpload(str(vdir / "lesson.mp4"), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    v = wait_verified(svc, vid)
    extras = {}
    try:
        svc.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(vdir / "thumbnail.jpg"), mimetype="image/jpeg")).execute()
        extras["thumbnail"] = "set"
    except Exception as e:
        extras["thumbnail"] = f"failed: {str(e)[:160]}"
    for lang, name in (("ko", "한국어"), ("en", "English"), ("vi", "Tiếng Việt")):
        p = vdir / f"{lang}.srt"
        if not p.exists() or p.stat().st_size < 10:
            continue
        try:
            svc.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": lang, "name": name, "isDraft": False}},
                                  media_body=MediaFileUpload(str(p), mimetype="application/octet-stream")).execute()
            extras[f"captions_{lang}"] = "ok"
        except Exception as e:
            extras[f"captions_{lang}"] = f"failed: {str(e)[:160]}"
    kst = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat()
    rec = {"id": key, "series": L["series_key"], "lesson": L["lesson"], "title": L["youtube_title"], "theme": L["title_ko"],
           "video_id": vid, "privacy": v["status"]["privacyStatus"], "uploaded_at_kst": kst,
           "studio_url": f"https://studio.youtube.com/video/{vid}/edit", **extras}
    state["receipts"].append(rec)
    state["next_lesson"][L["series_key"]] = L["lesson"] + 1
    state["used_words"].setdefault(L["series_key"], []).extend(w["ko"] for w in L["words"])
    json.dump(state, open(state_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False))
    gh_out = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"### TOPIK long-form uploaded (PRIVATE)\n\n- {L['youtube_title']}\n- https://studio.youtube.com/video/{vid}/edit\n- {extras}\n")


if __name__ == "__main__":
    main()
