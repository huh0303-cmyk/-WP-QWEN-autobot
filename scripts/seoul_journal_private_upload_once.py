"""서울저널 비공개 업로드 1회 실행기 (쇼츠1218 샘플).

- 정확한 채널(UChRUdHZlXSjftAqBtdDNEWA)로 인증될 때만 올린다.
- privacyStatus=private, 아동용 아님으로만 올리고, 올린 뒤 다시 읽어 채널·비공개·아동용 아님을 확인한다.
- 설명란의 키로 이미 올린 영상은 다시 올리지 않는다. 재실행(run attempt>1)은 업로드하지 않는다.
- 토큰 값은 출력하지 않는다.
"""
import json, os, subprocess, sys, time
from pathlib import Path
import requests

CHANNEL_ID = "UChRUdHZlXSjftAqBtdDNEWA"
REQ = Path("ops/seoul_journal_upload_request.json")
OUT = Path("ops/seoul_journal_upload_result.json")
API = "https://www.googleapis.com/youtube/v3"
UPLOAD_SCOPES = {"https://www.googleapis.com/auth/youtube", "https://www.googleapis.com/auth/youtube.upload",
                 "https://www.googleapis.com/auth/youtube.force-ssl"}


def save(result):
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("```json\n" + json.dumps(result, ensure_ascii=False, indent=1) + "\n```\n")


def token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    d = r.json()
    if not r.ok:
        raise SystemExit(f"oauth_failed:{d.get('error')}")
    if not set(d.get("scope", "").split()) & UPLOAD_SCOPES:
        raise SystemExit("upload_scope_missing")
    return {"Authorization": "Bearer " + d["access_token"]}


def main():
    req = json.loads(REQ.read_text(encoding="utf-8"))
    result = {"requested_at": req.get("requested_at"), "run_id": os.environ.get("GITHUB_RUN_ID"),
              "channel_id": CHANNEL_ID, "videos": []}
    if os.environ.get("GITHUB_RUN_ATTEMPT", "1") != "1":
        result["status"] = "refused_rerun"; save(result); sys.exit(1)
    h = token()
    me = requests.get(f"{API}/channels", params={"part": "id,snippet,contentDetails", "mine": "true"}, headers=h, timeout=30).json()
    items = me.get("items", [])
    if [i["id"] for i in items] != [CHANNEL_ID]:
        result["status"] = "channel_mismatch"; result["got"] = [i.get("id") for i in items]; save(result); sys.exit(1)
    result["channel_title"] = items[0]["snippet"]["title"]
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    recent = requests.get(f"{API}/playlistItems", params={"part": "snippet", "playlistId": uploads, "maxResults": 50},
                          headers=h, timeout=30).json().get("items", [])
    work = Path("sj_upload"); work.mkdir(exist_ok=True)
    for v in req["videos"]:
        key = f"[SJ1218-{v['key']}]"
        row = {"key": v["key"], "title": v["title"]}
        dup = next((i for i in recent if key in i["snippet"].get("description", "")), None)
        if dup:
            row["video_id"] = dup["snippet"]["resourceId"]["videoId"]; row["upload"] = "skipped_already_uploaded"
        else:
            subprocess.run(["gh", "release", "download", req["release_tag"], "-p", v["asset"], "-D", str(work), "--clobber"], check=True)
            path = work / v["asset"]
            body = {"snippet": {"title": v["title"], "description": v["description"].rstrip() + "\n\n" + key,
                                "tags": v.get("tags", []), "categoryId": "25", "defaultLanguage": "ko",
                                "defaultAudioLanguage": "ko"},
                    "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "embeddable": True}}
            init = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
                                 params={"uploadType": "resumable", "part": "snippet,status"},
                                 headers={**h, "Content-Type": "application/json; charset=UTF-8",
                                          "X-Upload-Content-Type": "video/mp4",
                                          "X-Upload-Content-Length": str(path.stat().st_size)},
                                 data=json.dumps(body), timeout=60)
            if not init.ok:
                row["upload"] = f"init_failed:{init.status_code}:{init.text[:300]}"; result["videos"].append(row); continue
            with open(path, "rb") as f:
                up = requests.put(init.headers["Location"], headers={**h, "Content-Type": "video/mp4"}, data=f, timeout=600)
            if not up.ok:
                row["upload"] = f"upload_failed:{up.status_code}:{up.text[:300]}"; result["videos"].append(row); continue
            row["video_id"] = up.json()["id"]; row["upload"] = "uploaded"
        time.sleep(3)
        got = requests.get(f"{API}/videos", params={"part": "snippet,status", "id": row["video_id"]}, headers=h, timeout=30).json().get("items", [])
        if got:
            s, st = got[0]["snippet"], got[0]["status"]
            row.update({"verified_channel_id": s.get("channelId"), "verified_channel_title": s.get("channelTitle"),
                        "privacyStatus": st.get("privacyStatus"), "madeForKids": st.get("madeForKids"),
                        "selfDeclaredMadeForKids": st.get("selfDeclaredMadeForKids"), "uploadStatus": st.get("uploadStatus"),
                        "studio_url": f"https://studio.youtube.com/video/{row['video_id']}/edit",
                        "ok": s.get("channelId") == CHANNEL_ID and st.get("privacyStatus") == "private" and st.get("selfDeclaredMadeForKids") is False and st.get("madeForKids") in (False, None)})
        else:
            row["ok"] = False; row["verify"] = "not_found_yet"
        result["videos"].append(row)
    result["status"] = "ok" if result["videos"] and all(r.get("ok") for r in result["videos"]) else "check"
    save(result)
    sys.exit(0 if result["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
