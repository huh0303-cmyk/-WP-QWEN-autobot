"""Non-publishing audit of existing approved Meta system token. No secrets in output."""
import os,json,urllib.request,urllib.parse,urllib.error
TOKEN=os.environ.get("META_SYSTEM_USER_TOKEN","").strip()
assert TOKEN
BASE="https://graph.facebook.com/v25.0"
def get(path, **params):
    req=urllib.request.Request(BASE+path+"?"+urllib.parse.urlencode(params),headers={"Authorization":"Bearer "+TOKEN})
    try:
        with urllib.request.urlopen(req,timeout=20) as res:
            return json.loads(res.read())
    except urllib.error.HTTPError as e:
        try: err=json.loads(e.read()).get("error",{})
        except Exception: err={}
        return {"status": e.code, "code": err.get("code"),"subcode":err.get("error_subcode")}
    except Exception as e:return {"error_type":type(e).__name__}
def slim(d,keys):
    return {k:d[k] for k in keys+["status","code","subcode","error_type"] if k in d}
dbg=get("/debug_token",input_token=TOKEN)
data=dbg.get("data",{})
out={"publication_attempted":False,"auth_changed":False,"debug":slim(data or dbg,["is_valid","app_id","application","type","user_id","scopes","expires_at"])}
out["me"]=slim(get("/me",fields="id,name"),["id","name"])
biz=get("/me/businesses",fields="id,name",limit=100)
out["businesses"]=[slim(x,["id","name"]) for x in biz["data"]] if "data" in biz else slim(biz,[])
if str(data.get("app_id","")).isdigit():
    app=get("/"+str(data["app_id"]),fields="id,name,owner_business")
    out["app"]=slim(app,["id","name","owner_business"])
print(json.dumps(out,ensure_ascii=False,indent=2))
