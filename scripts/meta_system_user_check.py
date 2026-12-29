"""Official native Page assignment audit. GET only; never publishes or prints access tokens."""
import json
from meta_system_user import _get, system_token
pages={"Seoul TOPIK":"107816761568723","English Express":"1436980456174440","Japanese Express":"1428355023705379","Chinese Express":"1539459732583650","K-Health365":"1605146799340611","K-Beauty365":"103960881944000","K-Life365":"506143789257995","K-Trip365":"108765758127846","K-Drama365":"1612296035289970","Global Pick365":"1486927167839408","Seoul Journal":"1427883437085721"}
token=system_token(); assert token
results=[]
for brand,id_ in pages.items():
    r={"brand":brand,"expected_id":id_,"publication_attempted":False}
    try:
        x=_get("/"+id_,token,fields="id,name,access_token,instagram_business_account{id,username}")
        r.update(actual_id=str(x.get("id","")),name=x.get("name"),exact_id=str(x.get("id",""))==id_,linked_ig=x.get("instagram_business_account"))
        pt=x.get("access_token")
        r["page_token_returned"]=bool(pt)
        if pt:
            me=_get("/me",pt,fields="id,name")
            db=_get("/debug_token",token,input_token=pt).get("data",{})
            r["page_identity_match"]=str(me.get("id"))==id_
            r["page_token_valid"]=bool(db.get("is_valid"))
            r["pages_manage_posts"]="pages_manage_posts" in (db.get("scopes") or [])
            r["posting_permission_confirmed"]=r["exact_id"] and r["page_identity_match"] and r["page_token_valid"] and r["pages_manage_posts"]
    except RuntimeError as e:
        r["error"]=str(e)
    results.append(r)
print(json.dumps({"pages":results,"publication_attempted":False},ensure_ascii=False,indent=2))
