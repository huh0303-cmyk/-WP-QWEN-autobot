"""Current-brand audit: read-only GET requests; never publishes or prints tokens."""
import json
from meta_system_user import _get, known_ids, system_token
EXPECTED={"seoultopik1":"Seoul TOPIK","english_express3":"English Express","japanese_express365":"Japanese Express","chinese_express1":"Chinese Express","khealth_365":"K-Health365","kbeauty365":"K-Beauty365","klife365_kr":"K-Life365","ktrip365":"K-Trip365","k_trip365":"K-Trip365","globalpick365":"Global Pick365","koreadrama365":"K-Drama365","seouljournal2":"Seoul Journal"}
token=system_token()
if not token: raise SystemExit("MISSING_CREDENTIAL")
out={"publication_attempted":False,"pages":[],"instagram":[]}
debug=_get("/debug_token",token,input_token=token).get("data",{})
out["token_valid"]=bool(debug.get("is_valid"))
out["scopes"]=debug.get("scopes",[])
pages=_get("/me/accounts",token,fields="id,name,tasks,instagram_business_account{id,username}",limit=100).get("data",[])
ids={}
for p in pages:
    ig=p.get("instagram_business_account") or {}
    out["pages"].append({"id":p.get("id"),"name":p.get("name"),"tasks":p.get("tasks",[]),"instagram":ig.get("username"),"instagram_id":ig.get("id")})
    if ig.get("id"): ids[str(ig["id"])]=["page_link"]
for old,id_ in known_ids().items():
    if id_: ids.setdefault(str(id_),[]).append(old)
for id_,sources in ids.items():
    row={"recorded_id":id_,"sources":sources}
    try:
        x=_get("/"+id_,token,fields="id,username")
        handle=str(x.get("username","")).casefold()
        row.update(username=handle,identity_confirmed=bool(handle),brand=EXPECTED.get(handle))
        if handle not in EXPECTED:
            row["posting_scope"]="NOT_CHECKED_UNMATCHED_HANDLE"
        else:
            try:
                q=_get("/"+id_+"/content_publishing_limit",token,fields="quota_usage,config")
                row["posting_scope"]="QUOTA_ENDPOINT_OK"
                row["quota"]=q.get("data",[])
            except RuntimeError as e:
                row["posting_scope"]="REJECTED"
                row["error"]=str(e)
    except RuntimeError as e:
        row["identity_confirmed"]=False
        row["error"]=str(e)
    out["instagram"].append(row)
print(json.dumps(out,ensure_ascii=False,indent=2))
