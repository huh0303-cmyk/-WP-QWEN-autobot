"""Owner-private Drive handoff worker, review-only. No trigger/workflow.
Public stdout is status codes only; all media/metadata/receipts stay private.
"""
import argparse,hashlib,json,os,re,sys,tempfile,uuid
from pathlib import Path
from urllib.parse import quote
import requests
import youtube_brand_batch as yt

FOLDER_NAME="쇼츠1218 비공개 발행 대기열"
FOLDER_SHA="4a2c75ee8e0f9252db7d4b7a47c17daa6ac6f70cdc76ab994535c2c6ef245c17"
API="https://www.googleapis.com/drive/v3/files"
UPLOAD="https://www.googleapis.com/upload/drive/v3/files"
TOKEN="https://oauth2.googleapis.com/token"
FILE_FIELDS="id,name,parents,mimeType,trashed,shared,ownedByMe,driveId,size,sha256Checksum,permissions(type,role,deleted),capabilities(canAddChildren,canListChildren)"
LIMIT=512*1024*1024
class Blocked(Exception):pass
def need(ok,code):
 if not ok:raise Blocked(code)
def digest(x):return hashlib.sha256(x).hexdigest()
def job_ok(x):return isinstance(x,str) and re.fullmatch(r"[a-f0-9]{24}",x)
def private(f,parent=None):
 perms=f.get("permissions",[])
 return bool(f.get("ownedByMe") is True and f.get("shared") is False and f.get("trashed") is False and not f.get("driveId") and len(perms)==1 and perms[0].get("type")=="user" and perms[0].get("role")=="owner" and not perms[0].get("deleted") and (parent is None or f.get("parents")==[parent]))
def safe_json(response,code):
 need(response.ok,code)
 try:return response.json()
 except Exception:raise Blocked(code) from None
class Drive:
 def __init__(self,http=requests):
  self.http=http;d={k:os.getenv("GOOGLE_OAUTH_"+k.upper(),"") for k in ("client_id","client_secret","refresh_token")}
  need(all(d.values()),"missing_drive_oauth")
  j=safe_json(http.post(TOKEN,data=dict(d,grant_type="refresh_token"),timeout=20),"drive_refresh_failed")
  need("https://www.googleapis.com/auth/drive" in j.get("scope","").split() and bool(j.get("access_token")),"drive_scope_missing")
  self.h={"Authorization":"Bearer "+j["access_token"]}
  q="name = '"+FOLDER_NAME+"' and 'root' in parents and trashed = false and mimeType = 'application/vnd.google-apps.folder'"
  fs=self.list_exact(q);matches=[f for f in fs if digest(f.get("id","").encode())==FOLDER_SHA]
  need(len(matches)==1 and private(matches[0]) and matches[0].get("mimeType")=="application/vnd.google-apps.folder" and matches[0].get("capabilities",{}).get("canAddChildren") is True,"private_folder_identity_or_scope_failed")
  self.folder=matches[0]["id"]
 def list_exact(self,q):
  r=safe_json(self.http.get(API,params={"q":q,"fields":"files("+FILE_FIELDS+"),nextPageToken","pageSize":10},headers=self.h,timeout=20),"drive_metadata_failed")
  need(not r.get("nextPageToken"),"duplicate_or_ambiguous_filename")
  return r.get("files",[])
 def find(self,name,required=True):
  need(re.fullmatch(r"group-[a-f0-9]{24}(?:[a-z0-9.-]+)?\.(?:json|mp4)",name) is not None,"invalid_stage_filename")
  q="name = '"+name+"' and '"+self.folder+"' in parents and trashed = false"
  a=self.list_exact(q)
  if not a and not required:return None
  need(len(a)==1 and private(a[0],self.folder) and a[0].get("name")==name,"private_file_missing_or_ambiguous")
  return a[0]
 def download(self,f,p,limit):
  need(private(f,self.folder),"private_file_unverified")
  try:n=int(f.get("size","-1"))
  except Exception:raise Blocked("private_file_size_invalid") from None
  need(0<n<=limit,"private_file_size_invalid")
  h=hashlib.sha256();count=0
  r=self.http.get(API+"/"+quote(f["id"],safe=""),params={"alt":"media"},headers=self.h,timeout=90,stream=True,allow_redirects=False)
  try:
   need(r.status_code==200,"private_download_failed")
   with p.open("xb") as out:
    for chunk in r.iter_content(1024*1024):
     count+=len(chunk);need(count<=n,"private_download_size_mismatch");h.update(chunk);out.write(chunk)
  finally:r.close()
  need(count==n,"private_download_size_mismatch")
  need(not f.get("sha256Checksum") or f["sha256Checksum"]==h.hexdigest(),"drive_checksum_mismatch")
  return h.hexdigest()
 def write_private_json(self,name,obj):
  # Only claim/receipt, never media; private owner folder verified above.
  need(name.endswith((".claim.json",".result.json",".stage-verified.json")),"receipt_filename_invalid")
  folder=safe_json(self.http.get(API+"/"+quote(self.folder,safe=""),params={"fields":FILE_FIELDS},headers=self.h,timeout=20),"folder_recheck_failed")
  need(digest(folder.get("id","").encode())==FOLDER_SHA and private(folder),"folder_owner_permission_changed")
  need(self.find(name,False) is None,"durable_claim_or_receipt_exists")
  content=json.dumps(obj,ensure_ascii=False).encode()
  need(len(content)<=1024*1024,"receipt_too_large")
  boundary=uuid.uuid4().hex
  meta=json.dumps({"name":name,"parents":[self.folder],"mimeType":"application/json"}).encode()
  body=b"--"+boundary.encode()+b"\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"+meta+b"\r\n--"+boundary.encode()+b"\r\nContent-Type: application/json\r\n\r\n"+content+b"\r\n--"+boundary.encode()+b"--\r\n"
  j=safe_json(self.http.post(UPLOAD,params={"uploadType":"multipart","fields":"id"},headers={**self.h,"Content-Type":"multipart/related; boundary="+boundary},data=body,timeout=30),"private_receipt_create_uncertain")
  f=self.find(name)
  need(f["id"]==j.get("id") and private(f,self.folder),"receipt_owner_readback_failed")
  with tempfile.TemporaryDirectory() as t:
   need(self.download(f,Path(t)/"receipt.json",1024*1024)==digest(content),"receipt_digest_readback_failed")
def parse_handoff(raw,job,brand):
 try:j=json.loads(raw)
 except Exception:raise Blocked("handoff_json_invalid") from None
 need(j.get("version")==1 and j.get("job_id")==job and digest(str(j.get("folder_id","")).encode())==FOLDER_SHA and j.get("visibility")=="private" and j.get("authorization")=="private_stage_only_no_social_write","handoff_contract_invalid")
 rows=j.get("items",[]);need(isinstance(rows,list) and 1<=len(rows)<=11,"handoff_items_invalid")
 chosen=[r for r in rows if r.get("brand")==brand];need(len(chosen)==1,"exact_brand_not_in_handoff")
 row=dict(chosen[0]);h=row.get("sha256","")
 need(brand in yt.REGISTRY and re.fullmatch(r"[a-f0-9]{64}",h) and row.get("channel_id")==yt.REGISTRY[brand][0] and row.get("filename")==f"group-{job}-{brand}-{h}.mp4","handoff_media_or_channel_mismatch")
 return row
def approval(raw,job,brand,h):
 try:j=json.loads(raw)
 except Exception:raise Blocked("approval_json_invalid") from None
 need(j.get("version")==1 and j.get("job_id")==job and j.get("manifest_sha256")==h and j.get("authorization")=="private_upload_approved" and brand in j.get("approved_brands",[]),"exact_private_approval_missing")
def local_dry(folder,job,brand):
 f=folder/f"group-{job}.handoff.json";raw=f.read_bytes();r=parse_handoff(raw,job,brand)
 r["media_path"]=r["filename"];yt.validate_item(r,folder)
def remote(job,brand,execute):
 d=Drive()
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)
  manifest=d.find(f"group-{job}.handoff.json");m=p/"handoff.json";mh=d.download(manifest,m,1024*1024);row=parse_handoff(m.read_bytes(),job,brand)
  media=d.find(row["filename"]);mp=p/row["filename"];need(d.download(media,mp,LIMIT)==row["sha256"],"approved_media_hash_mismatch")
  row["media_path"]=mp.name;row=yt.validate_item(row,p)
  stage_name=f"group-{job}-{brand}.stage-verified.json"
  stage_record={"version":1,"job_id":job,"manifest_sha256":mh,"stage_verified":True,"items":[{"brand":brand,"channel_id":row["channel_id"],"sha256":row["sha256"],"owner_only":True,"exact_parent":True}],"run_id":os.getenv("GITHUB_RUN_ID","")}
  def check_stage():
   sf=d.find(stage_name);local=p/"stage.json";d.download(sf,local,1024*1024)
   got=json.loads(local.read_bytes());need(all(got.get(k)==stage_record[k] for k in ("version","job_id","manifest_sha256","stage_verified","items")),"stage_receipt_mismatch")
  if not execute:
   if d.find(stage_name,False):check_stage()
   else:d.write_private_json(stage_name,stage_record)
   return "private_remote_stage_verified"
  check_stage()
  need(os.getenv("YOUTUBE_BRAND_BATCH_ENABLE")=="private-only" and os.getenv("YOUTUBE_COST_HOLD","true").lower() in {"false","0","no","off"} and os.getenv("WORKER_EXPECTED_BRAND")==brand and os.getenv("PRIVATE_DRIVE_WORKER_SERIALIZED")=="true","private_execution_disabled")
  a=d.find(f"group-{job}.approval.json");ap=p/"approval.json";d.download(a,ap,1024*1024);approval(ap.read_bytes(),job,brand,mh)
  claim=f"group-{job}-{brand}.claim.json";result=f"group-{job}-{brand}.result.json"
  need(d.find(claim,False) is None and d.find(result,False) is None,"durable_claim_or_receipt_exists")
  d.write_private_json(claim,{"job_id":job,"brand":brand,"manifest_sha256":mh,"sha256":row["sha256"],"status":"claimed_reconcile_before_retry"})
  try:receipt=yt.execute_one(row,p/"local-state")
  except yt.Blocked: receipt={"status":"blocked_reconcile_required","brand":brand}
  except Exception:receipt={"status":"blocked_reconcile_required","brand":brand}
  receipt.update(job_id=job,manifest_sha256=mh)
  d.write_private_json(result,receipt)
  return receipt["status"] if receipt["status"] in {"private_verified","blocked_reconcile_required"} else "blocked_reconcile_required"
def main():
 p=argparse.ArgumentParser();p.add_argument("--job-id",required=True);p.add_argument("--brand",required=True);p.add_argument("--dry-run-local",type=Path);p.add_argument("--remote-stage-check",action="store_true");p.add_argument("--execute-private",action="store_true")
 a=p.parse_args()
 try:
  need(job_ok(a.job_id) and a.brand in yt.REGISTRY,"job_or_brand_invalid")
  need(sum(bool(x) for x in [a.dry_run_local,a.remote_stage_check,a.execute_private])==1,"explicit_mode_required")
  if a.dry_run_local:local_dry(a.dry_run_local.resolve(),a.job_id,a.brand);status="local_dry_run_verified"
  else:status=remote(a.job_id,a.brand,a.execute_private)
  print(json.dumps({"status":status,"mode":"dry_run" if a.dry_run_local else "private_worker"}));return 0 if status in {"local_dry_run_verified","private_remote_stage_verified","private_verified"} else 2
 except Blocked as e:print(json.dumps({"status":"blocked","code":str(e)}));return 2
 except yt.Blocked:print(json.dumps({"status":"blocked","code":"asset_or_route_validation_failed"}));return 2
 except Exception:print(json.dumps({"status":"blocked","code":"runtime_or_transport_failure"}));return 2
if __name__=="__main__":sys.exit(main())
