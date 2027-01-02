"""Guarded one-site, one-ID code-only review. Default dry. No GSC or AdSense."""
from __future__ import annotations
import argparse, hashlib, json, os, re, tempfile, time, unittest
from pathlib import Path
from xml.etree import ElementTree as ET
import requests

SITE="https://jobkorea365.com"
ENDPOINT=SITE+"/wp-json/code-snippets/v1/snippets/16"
ROUTE=r"/code-snippets/v1/snippets/(?P<id>[\d]+)"
PLUGIN=SITE+"/wp-json/wp/v2/plugins/code-snippets/code-snippets"
ROBOTS=SITE+"/robots.txt"
SITEMAP=SITE+"/sitemap_index.xml"
NAME="Block junk search-query URLs (robots.txt) v1"
OLD_SHA="e614bb4decf232674e45e81b71181b3b50c75f388d51cd85676a7dbf107ce4ad"
HERE=Path(__file__).resolve().parent
OLD=HERE/"block_junk_search_urls_robots.php"
NEW=HERE/"jobkorea365_robots_snippet16_review.php"
VERSIONS={"3.10.1","3.10.2","4.0.0","4.1.1","4.2.0"}
WRITE_FIELDS={"name","desc","code","tags","scope","condition_id","active","locked","public_source","run_php","process_shortcodes","priority","network","shared_network"}
# Only documented time/modifier metadata may legitimately change on save; all other returned fields compared.
VOLATILE={"code","modified","modified_by"}
RULES=["# Block internal search / search+feed combo URLs (crawl budget waste)","Disallow: /*?s=","Disallow: /*?*&s=","# Block other low-value auto-generated URLs (crawl budget waste)","Disallow: /*?attachment_id=","Disallow: /*/trackback/","Disallow: /*?replytocom="]

class Block(Exception): pass

def need(ok,reason):
    if not ok: raise Block(reason)

def sha(value):
    return hashlib.sha256(value).hexdigest()
def code_hash(code):
    return sha(code.replace("\r\n","\n").strip().encode("utf-8"))
def fingerprint(value):
    return sha(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8"))
def stable(row):
    return {k:v for k,v in row.items() if k not in VOLATILE}
def lines(text):
    return [line for line in text.splitlines() if line.strip()]
def expected_robots(before):
    ls=lines(before)
    need(len(ls)==len(RULES)+1 and re.fullmatch(r"#DaumWebMasterTool:[^\r\n]+",ls[0]) is not None and ls[1:]==RULES,"unexpected_robots_shape")
    return ["User-agent: *",*ls,"Sitemap: "+SITEMAP]
def validated_sitemap(data):
    try: root=ET.fromstring(data)
    except ET.ParseError: raise Block("invalid_sitemap_xml")
    ns="{http://www.sitemaps.org/schemas/sitemap/0.9}"
    locs=[e.text or "" for e in root.findall(ns+"sitemap/"+ns+"loc")]
    need(root.tag==ns+"sitemapindex" and bool(locs) and all(u.startswith(SITE+"/") for u in locs),"unexpected_sitemap_index")
    return len(locs)
def check_schema(index):
    eps=index.get("routes",{}).get(ROUTE,{}).get("endpoints",[])
    ed=[e for e in eps if "PATCH" in e.get("methods",[])]
    need(len(ed)==1,"patch_not_registered_exact_route")
    args=ed[0].get("args",{})
    need(set(args)==WRITE_FIELDS and all("default" not in v and not v.get("required") for v in args.values()) and args["code"].get("type")=="string","patch_schema_unexpected")
def validate_old(row):
    need(isinstance(row,dict) and row.get("id")==16 and row.get("name")==NAME and row.get("active") is True and row.get("network") is False and row.get("locked") is False,"snippet_identity_or_scope_unexpected")
    need(WRITE_FIELDS.issubset(row),"snippet_fields_incomplete")
    need(row.get("scope")=="global" and isinstance(row.get("code"),str) and code_hash(row["code"])==OLD_SHA,"snippet_old_code_or_scope_mismatch")

class Client:
    def __init__(self):
        user=os.environ.get("WP_USER"); pw=os.environ.get("JOBKOREA365COM")
        need(bool(user and pw),"missing_existing_credentials")
        self.auth=(user,pw)
    def get(self,url,auth=False):
        try:
            r=requests.get(url,auth=self.auth if auth else None,timeout=20,allow_redirects=False,headers={"Cache-Control":"no-cache"})
        except requests.RequestException: raise Block("get_network_failure")
        need(r.status_code==200 and r.url==url,"get_not_exact_http200")
        return r
    def json(self,url,auth=False):
        try: return self.get(url,auth).json()
        except ValueError: raise Block("get_not_json")
    def snippet(self): return self.json(ENDPOINT,True)
    def patch(self,code):
        # One exact URL, no verb override, no other fields. Never follow redirects.
        try: r=requests.patch(ENDPOINT,json={"code":code},auth=self.auth,timeout=25,allow_redirects=False)
        except requests.RequestException: return False
        return r.status_code==200 and r.url==ENDPOINT

def preflight(c):
    old=OLD.read_text(encoding="utf-8"); new=NEW.read_text(encoding="utf-8")
    need(code_hash(old)==OLD_SHA,"immutable_old_blob_mismatch")
    index=c.json(SITE+"/wp-json/"); check_schema(index)
    plugin=c.json(PLUGIN,True)
    need(plugin.get("plugin") in ("code-snippets/code-snippets","code-snippets/code-snippets.php") and plugin.get("status")=="active","plugin_identity_unverified")
    version=plugin.get("version")
    need(version in VERSIONS,"plugin_version_not_reviewed")
    row=c.snippet(); validate_old(row)
    rb=c.get(ROBOTS).content.decode("utf-8")
    expected=expected_robots(rb)
    sm=c.get(SITEMAP).content; count=validated_sitemap(sm)
    c.get(SITE+"/")
    evidence={"site":SITE,"snippet_id":16,"old_code_sha256":OLD_SHA,"new_code_sha256":code_hash(new),"metadata_sha256":fingerprint(stable(row)),"public_robots_sha256":sha(rb.encode("utf-8")),"public_sitemap_sha256":sha(sm),"sitemap_children":count,"plugin_version":version}
    return row,rb,expected,new,evidence

def verify_new(c,oldrow,expected,new):
    now=c.snippet()
    need(stable(now)==stable(oldrow),"metadata_changed")
    need(isinstance(now.get("code"),str) and code_hash(now["code"])==code_hash(new),"new_code_readback_mismatch")
    # Bounded public reread only to allow caches; no additional writes.
    for _ in range(3):
        rb=c.get(ROBOTS).content.decode("utf-8")
        if lines(rb)==expected: break
        time.sleep(2)
    else: raise Block("public_robots_readback_mismatch")
    validated_sitemap(c.get(SITEMAP).content)
    c.get(SITE+"/")

def rollback_if_safe(c,oldrow,oldrobots,new):
    try: current=c.snippet()
    except Block: return "manual_required_cannot_read"
    if stable(current)!=stable(oldrow): return "manual_required_metadata_changed"
    if not isinstance(current.get("code"),str): return "manual_required_unknown_code"
    current_hash=code_hash(current["code"])
    if current_hash==OLD_SHA: return "old_code_already_present"
    if current_hash!=code_hash(new): return "manual_required_concurrent_code"
    if not c.patch(oldrow["code"]): return "manual_required_rollback_request_failed"
    try:
        after=c.snippet()
        same=stable(after)==stable(oldrow) and code_hash(after["code"])==OLD_SHA
        if not same: return "manual_required_rollback_readback"
        for _ in range(3):
            if lines(c.get(ROBOTS).content.decode("utf-8"))==lines(oldrobots): return "rolled_back_verified"
            time.sleep(2)
        return "manual_required_rollback_public_readback"
    except (Block,KeyError): return "manual_required_rollback_readback"

def run(mode,approval):
    c=Client()
    oldrow,oldrobots,expected,new,evidence=preflight(c)
    dry_digest=fingerprint(evidence)
    print(json.dumps({"status":"dry_preflight_pass","dry_evidence":dry_digest,**evidence},sort_keys=True))
    if mode=="dry": return
    need(re.fullmatch(r"[0-9a-f]{64}",approval or "") is not None and approval==dry_digest,"apply_requires_matching_prior_dry_evidence")
    # Exact authenticated fields and old raw code in restrictive temporary storage; never emitted/uploaded.
    # Durable code-only rollback is the immutable checked-in OLD blob, verified above.
    with tempfile.TemporaryDirectory(prefix="jobkorea-snippet16-") as td:
        os.chmod(td,0o700)
        backup=Path(td)/"snippet.json"
        fd=os.open(backup,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(oldrow,f,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
        # Narrow race check immediately before the only requested write.
        need(c.snippet()==oldrow,"snippet_changed_after_backup")
        need(c.get(ROBOTS).content.decode("utf-8")==oldrobots,"robots_changed_after_backup")
        need(sha(c.get(SITEMAP).content)==evidence["public_sitemap_sha256"],"sitemap_changed_after_backup")
        try:
            need(c.patch(new),"patch_not_confirmed_http200")
            verify_new(c,oldrow,expected,new)
        except Exception:
            saved=json.loads(backup.read_text(encoding="utf-8"))
            print(json.dumps({"status":"apply_not_verified","rollback":rollback_if_safe(c,saved,oldrobots,new)}))
            raise Block("apply_not_verified")
    print(json.dumps({"status":"code_only_apply_verified","snippet_id":16,"metadata_unchanged":True,"robots_and_sitemap_verified":True}))

class Tests(unittest.TestCase):
    def test_exact_robots(self):
        old="#DaumWebMasterTool:fixture\n"+"\n".join(RULES)
        self.assertEqual(expected_robots(old),["User-agent: *",*old.splitlines(),"Sitemap: "+SITEMAP])
    def test_robots_fail_closed(self):
        for s in ["", "#DaumWebMasterTool:x\nDisallow: /", "User-agent: *\n#DaumWebMasterTool:x\n"+"\n".join(RULES)]:
            with self.assertRaises(Block): expected_robots(s)
    def test_stable_hash(self):
        self.assertEqual(fingerprint(stable({"id":16,"code":"a","modified":"1","name":"x"})),fingerprint(stable({"id":16,"code":"b","modified":"2","name":"x"})))
        self.assertNotEqual(fingerprint(stable({"id":16,"name":"x"})),fingerprint(stable({"id":16,"name":"y"})))
    def test_public_blob(self): self.assertEqual(code_hash(OLD.read_text(encoding="utf-8")),OLD_SHA)
    def test_schema(self):
        args={k:{"type":"string"} for k in WRITE_FIELDS}
        ix={"routes":{ROUTE:{"endpoints":[{"methods":["PATCH"],"args":args}]}}}
        check_schema(ix)
        args["scope"]["default"]="global"
        with self.assertRaises(Block): check_schema(ix)
    def test_old_identity(self):
        row={k:None for k in WRITE_FIELDS}
        row.update(id=16,name=NAME,active=True,network=False,locked=False,scope="global",code=OLD.read_text(encoding="utf-8"))
        validate_old(row)
        row["id"]=17
        with self.assertRaises(Block): validate_old(row)
    def test_sitemap(self):
        sm=b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>https://jobkorea365.com/post-sitemap.xml</loc></sitemap></sitemapindex>'
        self.assertEqual(validated_sitemap(sm),1)
        with self.assertRaises(Block): validated_sitemap(sm.replace(b"jobkorea365.com",b"other.example"))
    def test_mismatched_code(self):
        row={k:None for k in WRITE_FIELDS}
        row.update(id=16,name=NAME,active=True,network=False,locked=False,scope="global",code="changed")
        with self.assertRaises(Block): validate_old(row)

    def test_patch_exact_code_only(self):
        from unittest.mock import patch, Mock
        c=Client.__new__(Client); c.auth=("synthetic-user","synthetic-password")
        resp=Mock(status_code=200,url=ENDPOINT)
        with patch("requests.patch",return_value=resp) as method:
            self.assertTrue(c.patch("candidate"))
            method.assert_called_once_with(ENDPOINT,json={"code":"candidate"},auth=c.auth,timeout=25,allow_redirects=False)
    def test_dry_has_no_patch_and_wrong_evidence_refused(self):
        from unittest.mock import patch, Mock
        fake=Mock()
        evidence={"fixture":"only"}
        with patch(__name__+".Client",return_value=fake), patch(__name__+".preflight",return_value=({},"",[],"candidate",evidence)), patch("builtins.print"):
            run("dry","")
            with self.assertRaises(Block): run("apply","0"*64)
        fake.patch.assert_not_called()
    def test_rollback_refuses_metadata_change_or_concurrent_code(self):
        from unittest.mock import Mock
        old={"id":16,"name":"expected","code":OLD.read_text(encoding="utf-8")}
        c=Mock()
        c.snippet.return_value=dict(old,name="changed",code="candidate")
        self.assertEqual(rollback_if_safe(c,old,"","candidate"),"manual_required_metadata_changed")
        c.snippet.return_value=dict(old,code="someone else")
        self.assertEqual(rollback_if_safe(c,old,"","candidate"),"manual_required_concurrent_code")
        c.patch.assert_not_called()

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--mode",choices=["dry","apply"],default="dry")
    ap.add_argument("--dry-evidence",default="")
    ap.add_argument("--self-test",action="store_true")
    a=ap.parse_args()
    if a.self_test:
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
        raise SystemExit(0 if result.wasSuccessful() else 1)
    try: run(a.mode,a.dry_evidence)
    except Block as e:
        print(json.dumps({"status":"blocked","reason":str(e)}))
        raise SystemExit(1)
    except Exception:
        print(json.dumps({"status":"blocked","reason":"unexpected_error_no_raw_details"}))
        raise SystemExit(1)
