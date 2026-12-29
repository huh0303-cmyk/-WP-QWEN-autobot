"""Read-only official Instagram public/profile metrics for exact owned IDs."""
import json
from meta_system_user import _get,system_token
rows=[("seoultopik","17841410825136018","seoultopik1"),("english","17841441355349874","english_express3"),("chinese","17841411010918367","chinese_express1"),("kbeauty365","17841404970616486","kbeauty365"),("globalpick365","17841449179626171","globalpick365"),("ktrip365","17841411813216531","k_trip365"),("kdrama365","17841470391557713","koreadrama365"),("seouljournal","17841465979670150","seouljournal2")]
token=system_token(); assert token
out=[]
for brand,id_,handle in rows:
    r={"brand":brand,"expected_id":id_,"expected_handle":handle}
    try:
        x=_get("/"+id_,token,fields="id,username,name,followers_count,media_count")
        r["exact_match"]=str(x.get("id"))==id_ and x.get("username")==handle
        if r["exact_match"]:r.update(display_name=x.get("name"),username=x.get("username"),followers=x.get("followers_count"),media_count=x.get("media_count"))
    except RuntimeError as e:r["error"]=str(e)
    out.append(r)
print(json.dumps({"instagram":out,"revenue":"NOT_MEASURED","publication_attempted":False},ensure_ascii=False,indent=2))
