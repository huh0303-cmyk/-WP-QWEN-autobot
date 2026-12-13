"""Make one already-uploaded SeoulTopik lesson PUBLIC (owner's decision only).

usage: python make_public.py <video_id> <state.json>
Only videos that this pipeline uploaded (listed in state receipts) on the TOPIK channel.
"""
import json, sys, datetime as dt

from upload_private import service, EXPECTED_CHANNEL


def main():
    vid, state_p = sys.argv[1].strip(), sys.argv[2]
    state = json.load(open(state_p, encoding="utf-8"))
    rec = next((r for r in state["receipts"] if r.get("video_id") == vid), None)
    if not rec:
        raise SystemExit("this video was not uploaded by the TOPIK long-form pipeline")
    svc = service()
    rows = svc.videos().list(part="snippet,status", id=vid).execute().get("items", [])
    if len(rows) != 1 or rows[0]["snippet"]["channelId"] != EXPECTED_CHANNEL:
        raise SystemExit("video not found on the TOPIK channel")
    st = rows[0]["status"]
    body = {k: st[k] for k in ("license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids") if k in st}
    body["privacyStatus"] = "public"
    if "containsSyntheticMedia" in st:
        body["containsSyntheticMedia"] = st["containsSyntheticMedia"]
    svc.videos().update(part="status", body={"id": vid, "status": body}).execute()
    now = svc.videos().list(part="status", id=vid).execute()["items"][0]["status"]["privacyStatus"]
    if now != "public":
        raise SystemExit(f"privacy is {now}")
    rec["privacy"] = "public"
    rec["made_public_at_kst"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat()
    json.dump(state, open(state_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"public: https://youtu.be/{vid}")


if __name__ == "__main__":
    main()
