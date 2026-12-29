"""Private-only YouTube batch dispatcher. Default dry run, no network.
No scheduled triggers or live routes. Exact asset/channel approval required.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlsplit
import requests

REGISTRY = {
 "seoultopik": ("UCdA24IuR-JE7qButWv5jLqA","LANGUAGE_KO"),
 "english": ("UCrjkKWMHzAAvpLIFgHnwcWg","LANGUAGE_EN"),
 "japanese": ("UCOWoNH_d6p45ywQ6W0Z1Jng","LANGUAGE_JA"),
 "chinese": ("UCGTd7RhfaUaGGbVRsNPUN6Q","LANGUAGE_ZH"),
 "khealth365": ("UCDEOzxqqeGxJTHKm9KTK4HQ","KHEALTH365"),
 "kbeauty365": ("UCqxL3ZXZzOpVYaGQj8CUqMQ","KBEAUTY365"),
 "klife365": ("UCH1NozWpSV5fHiEK3hAhhgA","KLIFE365"),
 "ktrip365": ("UCiZ3ICOVk7W7p5vWeX9OJ7A","KTRIP365"),
 "globalpick365": ("UCDzwab28u621kYJ2AfBKOQQ","GLOBALPICK365"),
 "koreadrama365": ("UCzoKQIsvSXxokEEdE0P4YCQ",None),
 "seouljournal": ("UChRUdHZlXSjftAqBtdDNEWA","LOCAL_SEOUL_JOURNAL"),
}
API="https://www.googleapis.com/youtube/v3/"
TOKEN="https://oauth2.googleapis.com/token"
UPLOAD="https://www.googleapis.com/upload/youtube/v3/videos"
SCOPES={"https://www.googleapis.com/auth/youtube.upload","https://www.googleapis.com/auth/youtube","https://www.googleapis.com/auth/youtube.force-ssl"}
class Blocked(Exception): pass
def require(ok,code):
 if not ok: raise Blocked(code)
def sha_file(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
 return h.hexdigest()
def inspect_video(p):
 try:
  r=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(p)],capture_output=True,timeout=30,check=True)
  j=json.loads(r.stdout); streams=j["streams"]; v=next(s for s in streams if s["codec_type"]=="video")
  rotations=[v.get("tags",{}).get("rotate",0)]+[s.get("rotation",0) for s in v.get("side_data_list",[])]
  require((v.get("width"),v.get("height"))==(1080,1920) and v.get("sample_aspect_ratio")=="1:1" and v.get("display_aspect_ratio")=="9:16" and all(int(x)%360==0 for x in rotations),"not_1080x1920_9x16")
  require(any(s.get("codec_type")=="audio" for s in streams),"audio_missing")
  require(0<float(j["format"]["duration"])<=180,"duration_invalid")
 except Blocked: raise
 except Exception: raise Blocked("media_probe_failed") from None
def validate_item(x,base):
 require(isinstance(x,dict),"invalid_item")
 b=x.get("brand"); require(b in REGISTRY,"unknown_brand")
 uid,profile=REGISTRY[b]; require(x.get("channel_id")==uid,"wrong_channel_id")
 require(x.get("privacy","private")=="private","privacy_not_private")
 require(x.get("rights_confirmed") is True and isinstance(x.get("rights_evidence"),str) and bool(x["rights_evidence"].strip()),"rights_not_confirmed")
 require(x.get("legacy_duplicate_checked") is True,"prior_publication_check_missing")
 require(isinstance(x.get("title"),str) and 0<len(x["title"])<=100,"invalid_title")
 require(isinstance(x.get("description"),str) and len(x["description"].encode("utf-8"))<=4700,"invalid_description")
 require(isinstance(x.get("made_for_kids"),bool),"made_for_kids_required")
 path=(base/str(x.get("media_path",""))).resolve()
 require(path.is_file() and path.suffix.lower()==".mp4","mp4_missing")
 require(re.fullmatch("[a-f0-9]{64}",str(x.get("sha256",""))) is not None and sha_file(path)==x["sha256"],"hash_mismatch")
 inspect_video(path)
 return dict(x,brand=b,channel_id=uid,profile=profile,path=path,marker="[LONDON-BATCH:"+uid+":"+x["sha256"]+"]")
def plan(manifest):
 raw=manifest.read_bytes(); j=json.loads(raw)
 require(j.get("version")==1 and isinstance(j.get("items"),list) and 1<=len(j["items"])<=11,"invalid_manifest")
 rows=[validate_item(x,manifest.parent) for x in j["items"]]
 require(len({r["brand"] for r in rows})==len(rows),"duplicate_brand")
 require(len({r["sha256"] for r in rows})==len(rows),"same_asset_cross_brand")
 return hashlib.sha256(raw).hexdigest(),rows
def jresp(response,code):
 require(response.ok,code)
 try:return response.json()
 except Exception:raise Blocked(code) from None
def access(row,http):
 profile=row["profile"]; require(profile is not None,"oauth_route_unverified")
 if profile=="LOCAL_SEOUL_JOURNAL":
  # Existing exact local owner credential; no file values are emitted, persisted or transferred.
  try:
   local=json.loads((Path.home()/"Downloads"/"seoul_journal_oauth_token.json").read_text(encoding="utf-8-sig"))
   data={k:local.get(k,"") for k in ("client_id","client_secret","refresh_token")}
  except Exception:raise Blocked("missing_exact_local_credential") from None
 else:
  data={k:os.getenv("YOUTUBE_OAUTH_"+k.upper()+"_"+profile,"") for k in ("client_id","client_secret","refresh_token")}
 require(all(data.values()),"missing_exact_oauth")
 resp=http.post(TOKEN,data=dict(data,grant_type="refresh_token"),timeout=20)
 if not resp.ok:
  try: err=resp.json().get("error")
  except Exception:err=None
  raise Blocked(err if err in {"invalid_grant","invalid_client","unauthorized_client"} else "oauth_rejected")
 v=jresp(resp,"oauth_response_invalid");token=v.get("access_token")
 require(bool(token) and bool(set(v.get("scope","").split())&SCOPES),"upload_scope_unverified")
 hdr={"Authorization":"Bearer "+token}
 c=jresp(http.get(API+"channels",params={"part":"id,contentDetails","mine":"true"},headers=hdr,timeout=20),"channel_read_failed")
 items=c.get("items",[])
 require([i.get("id") for i in items]==[row["channel_id"]],"channel_identity_mismatch")
 uploads=items[0].get("contentDetails",{}).get("relatedPlaylists",{}).get("uploads")
 require(bool(uploads),"uploads_playlist_missing")
 return hdr,uploads
def remote_dedup(row,http,hdr,uploads):
 # Check all owner upload items for the exact asset marker. Fail closed if paging exceeds bound.
 next_token=None
 for _ in range(100):
  params={"part":"snippet","playlistId":uploads,"maxResults":50}
  if next_token:params["pageToken"]=next_token
  data=jresp(http.get(API+"playlistItems",params=params,headers=hdr,timeout=20),"remote_duplicate_check_failed")
  for i in data.get("items",[]):
   require(row["marker"] not in i.get("snippet",{}).get("description",""),"remote_duplicate")
  next_token=data.get("nextPageToken")
  if not next_token:return
 raise Blocked("remote_duplicate_check_incomplete")
def receipt(p,value):
 tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8");os.replace(tmp,p)
def execute_one(row,state,http=requests):
 # Persistent ledger per brand and asset. Exclusive creation prevents concurrent duplicate uploads.
 require(sha_file(row["path"])==row["sha256"],"hash_changed")
 state.mkdir(parents=True,exist_ok=True)
 f=state/(row["channel_id"]+"_"+row["sha256"]+".json")
 require(not f.exists(),"local_duplicate_or_reconciliation_required")
 hdr,uploads=access(row,http)
 remote_dedup(row,http,hdr,uploads)
 info={"brand":row["brand"],"channel_id":row["channel_id"],"sha256":row["sha256"],"status":"upload_inflight_reconciliation_required"}
 try:
  with f.open("x",encoding="utf-8") as out:json.dump(info,out);out.flush();os.fsync(out.fileno())
 except FileExistsError:raise Blocked("local_duplicate_or_reconciliation_required") from None
 try:
  # Upload same approved bytes, no automatic retry when outcome is uncertain.
  with row["path"].open("rb") as video:
   h=hashlib.sha256()
   for chunk in iter(lambda:video.read(1024*1024),b""):h.update(chunk)
   require(h.hexdigest()==row["sha256"],"hash_changed")
   video.seek(0)
   meta={"snippet":{"title":row["title"],"description":row["description"]+"\n\n"+row["marker"],"categoryId":str(row.get("category_id","22"))},"status":{"privacyStatus":"private","selfDeclaredMadeForKids":row["made_for_kids"]}}
   r=http.post(UPLOAD,params={"uploadType":"resumable","part":"snippet,status"},headers={**hdr,"X-Upload-Content-Type":"video/mp4","X-Upload-Content-Length":str(row["path"].stat().st_size)},json=meta,timeout=30)
   loc=r.headers.get("Location",""); parts=urlsplit(loc)
   require(r.ok and parts.scheme=="https" and parts.netloc in {"www.googleapis.com","upload.youtube.com"} and parts.path.startswith("/upload/youtube/v3/videos"),"upload_start_reconciliation_required")
   accepted=jresp(http.put(loc,data=video,headers={**hdr,"Content-Type":"video/mp4"},timeout=300),"upload_reconciliation_required")
  vid=accepted.get("id","");require(re.fullmatch(r"[A-Za-z0-9_-]{11}",vid) is not None,"upload_reconciliation_required")
  info.update(video_id=vid,status="accepted_pending_readback");receipt(f,info)
  for _ in range(6):
   data=jresp(http.get(API+"videos",params={"part":"id,snippet,status,processingDetails","id":vid},headers=hdr,timeout=20),"readback_reconciliation_required")
   items=data.get("items",[])
   require(len(items)==1 and items[0].get("id")==vid and items[0].get("snippet",{}).get("channelId")==row["channel_id"] and items[0].get("status",{}).get("privacyStatus")=="private","readback_identity_or_privacy_mismatch")
   if items[0].get("processingDetails",{}).get("processingStatus")=="succeeded":
    info.update(status="private_verified",studio_url="https://studio.youtube.com/video/"+vid+"/edit");receipt(f,info);return info
   time.sleep(5)
  raise Blocked("processing_pending_reconciliation_required")
 except Blocked:raise
 except Exception:raise Blocked("upload_reconciliation_required") from None
def main():
 p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--state-dir",type=Path,required=True)
 p.add_argument("--execute-private",action="store_true");p.add_argument("--approved-manifest-sha256",default="")
 a=p.parse_args()
 try:
  digest,rows=plan(a.manifest.resolve())
  if not a.execute_private:
   print(json.dumps({"mode":"dry_run","manifest_sha256":digest,"network_calls":0,"items":[{"brand":r["brand"],"channel_id":r["channel_id"],"sha256":r["sha256"],"privacy":"private","oauth_route":"configured_not_live_checked" if r["profile"] else "unverified_blocked"} for r in rows]},ensure_ascii=False));return 0
  require(a.approved_manifest_sha256==digest,"exact_manifest_approval_required")
  require(os.getenv("YOUTUBE_BRAND_BATCH_ENABLE")=="private-only" and os.getenv("YOUTUBE_COST_HOLD","true").lower() in {"false","0","no","off"},"execution_disabled_or_cost_hold")
  # Fail closed before any upload if a requested route has no approved OAuth registry.
  require(all(r["profile"] for r in rows),"oauth_route_unverified")
  results=[]
  for r in rows:
   try:results.append(execute_one(r,a.state_dir.resolve()))
   except Blocked as e:results.append({"brand":r["brand"],"status":"blocked","error":str(e)})
   except Exception:results.append({"brand":r["brand"],"status":"blocked","error":"transport_or_unknown_failure"})
  print(json.dumps({"mode":"execute_private","results":results},ensure_ascii=False))
  return 0 if all(x["status"]=="private_verified" for x in results) else 2
 except Blocked as e:print(json.dumps({"mode":"blocked","error":str(e)}));return 2
 except Exception:print(json.dumps({"mode":"blocked","error":"invalid_manifest_or_runtime"}));return 2
if __name__=="__main__":sys.exit(main())
