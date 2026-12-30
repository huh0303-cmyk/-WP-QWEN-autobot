#!/usr/bin/env python3
"""Exact, reversible correction of three already-public articles only."""
import base64, argparse, hashlib, json, os, re, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit
import requests
from bs4 import BeautifulSoup

SPEC=json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))
s=requests.Session()
s.headers["User-Agent"]="LondonPublicationQA/1.0"
RE=re.compile(r"(<(p|li|td|th)\b[^>]*>)(.*?)(</\2\s*>)",re.I|re.S)

def normalize(x):
    return " ".join(BeautifulSoup(x,"html.parser").get_text(" ",strip=True).split())

def images(x):
    return [(i.get("src"),i.get("alt")) for i in BeautifulSoup(x,"html.parser").find_all("img")]

def headings(x):
    return [h.get_text(" ",strip=True) for h in BeautifulSoup(x,"html.parser").select("h1,h2,h3,h4")]

def signature(x): return hashlib.sha256(x.encode()).hexdigest()

def patch_content(content, target):
    old=content
    changed=0
    for prefix,replacement in target["patches"]:
        expected=target["expected"][prefix]
        matches=[m for m in RE.finditer(content) if normalize(m[3])==expected]
        if len(matches)==1:
            m=matches[0]
            content=content[:m.start()]+m[1]+replacement+m[4]+content[m.end():]
        elif not matches:
            # Exact public paragraph without wpautop wrappers. Match only
            # full public text and stop before a structural block boundary.
            own=[]
            for m in re.finditer(re.escape(prefix),content):
                z=m.start()
                if z and content[z-1] not in "\n\r": continue
                boundary=re.search(r"(?i)</?(?:p|div|h[1-6]|table|tr|td|th|li|ul|ol)\b",content[z:])
                limit=z+boundary.start() if boundary else len(content)
                segment=content[z:limit].rstrip()
                if segment and normalize(segment)==expected:
                    own.append((z,z+len(segment)))
                # If a line ends before the structural boundary, require
                # the same complete expected text; preserve all other lines.
                for line in re.finditer(r"\r?\n",content[z:limit]):
                    piece=content[z:z+line.start()].rstrip()
                    if piece and normalize(piece)==expected:
                        own.append((z,z+len(piece)))
            own=list(set(own))
            if len(own)!=1: raise ValueError("Exact public-to-raw paragraph match failed: "+prefix+" count="+str(len(own)))
            a,b=own[0]; content=content[:a]+replacement+content[b:]
        else: raise ValueError("Multiple exact public paragraphs: "+prefix)
        changed+=1
    if images(old)!=images(content) or headings(old)!=headings(content):
        raise ValueError("Unexpected media or heading change")
    if changed!=len(target["patches"]) or old==content: raise ValueError("Incomplete changes")
    return content

def req(method,url,**kw):
    r=s.request(method,url,timeout=25,**kw)
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code} at {urlsplit(url).hostname}")
    return r

def same_url(a,b):
    a,b=urlsplit(a),urlsplit(b)
    return a.hostname==b.hostname and a.path.rstrip("/") == b.path.rstrip("/")

def backup(key,content):
    # Local workflow temp only; no source, token or backup in public logs/artifacts.
    d=Path(tempfile.gettempdir())/"exact-public-qa-20261230-1150_e9"
    d.mkdir(exist_ok=True)
    p=d/(key+"-"+signature(content)+".html")
    if not p.exists():
        p.write_text(content,encoding="utf-8")
    if signature(p.read_text(encoding="utf-8"))!=signature(content):
        raise ValueError("Backup hash mismatch")

def check_public(key,target,expected=None):
    r=req("GET",target["url"])
    if not same_url(r.url,target["url"]): raise ValueError("Wrong public URL")
    soup=BeautifulSoup(r.content,"html.parser")
    body=soup.select_one(".entry-content" if key=="wpvisa" else ".post-body")
    if body is None: raise ValueError("Missing public body")
    text=normalize(str(body))
    if expected:
        for _,v in target["patches"]:
            if normalize(v) not in text: raise ValueError("Public readback missing: "+normalize(v)[:45])
    else:
        for p,_ in target["patches"]:
            if p not in text: raise ValueError("Public original no longer matches: "+p)
    return len(body.select("img")),len(body.select("h2,h3"))

def blogger_headers():
    names=["BLOGGER_GOOGLE_CLIENT_ID","BLOGGER_GOOGLE_CLIENT_SECRET","BLOGGER_GOOGLE_REFRESH_TOKEN"]
    if any(not os.getenv(n) for n in names): raise RuntimeError("Dedicated Blogger credential unavailable")
    r=req("POST","https://oauth2.googleapis.com/token",data={"client_id":os.environ[names[0]],"client_secret":os.environ[names[1]],"refresh_token":os.environ[names[2]],"grant_type":"refresh_token"})
    return {"Authorization":"Bearer "+r.json()["access_token"]}

def blogger(key,target,apply):
    h=blogger_headers()
    base="https://www.googleapis.com/blogger/v3/blogs"
    u=urlsplit(target["url"])
    blog=req("GET",base+"/byurl",headers=h,params={"url":"https://"+u.hostname}).json()
    if urlsplit(blog.get("url","")).hostname!=u.hostname: raise ValueError("Blog identity mismatch")
    blog_id=str(blog["id"])
    post=req("GET",f"{base}/{blog_id}/posts/bypath",headers=h,params={"path":u.path,"view":"ADMIN"}).json()
    endpoint=f"{base}/{blog_id}/posts/{post['id']}"
    original=req("GET",endpoint,headers=h,params={"view":"ADMIN"}).json()
    if original.get("status") not in ("LIVE",None) or not original.get("published") or not same_url(original["url"],target["url"]) or normalize(original["title"])!=target["title"]: raise ValueError("Post identity or visibility mismatch")
    raw=original["content"]
    new=patch_content(raw,target)
    if target.get("snapshot") and os.environ.get("PC_PROOF")=="VERIFIED_1150_e9":
        print("PUBLIC_VERIFIED_BY_OWNER_PC_SNAPSHOT",flush=True)
    else: check_public(key,target)
    backup(key,raw)
    print(json.dumps({"key":key,"mode":"apply" if apply else "dry-run","id":str(original["id"]),"url":target["url"],"before_sha256":signature(raw),"changes":len(target["patches"]),"images_preserved":len(images(raw))}),flush=True)
    if not apply: return
    if expected_hashes().get(key)!=signature(raw): raise ValueError("Dry-run hash missing or different")
    # Recheck current content just before the single write.
    again=req("GET",endpoint,headers=h,params={"view":"ADMIN"}).json()
    if again.get("content")!=raw or again.get("url")!=original.get("url") or again.get("title")!=original.get("title"): raise ValueError("Changed since review")
    req("PATCH",endpoint,headers=h,json={"content":new})
    done=req("GET",endpoint,headers=h,params={"view":"ADMIN"}).json()
    if done.get("content")!=new or done.get("title")!=original["title"] or done.get("url")!=original["url"] or done.get("published")!=original["published"] or done.get("status")!=original.get("status"): raise ValueError("Admin readback mismatch; do not retry blindly")
    print(json.dumps({"key":key,"state":"ADMIN_VERIFIED","url":target["url"]}),flush=True)

def wordpress(key,target,apply):
    if not os.getenv("KVISA365COM"): raise RuntimeError("Dedicated KTrip credential unavailable")
    endpoint="https://k-visa365.com/wp-json/wp/v2/posts/"+str(target["id"])
    auth=("huh0303@gmail.com",os.environ["KVISA365COM"])
    original=req("GET",endpoint,auth=auth,params={"context":"edit"}).json()
    if original["id"]!=target["id"] or original["status"]!="publish" or not same_url(original["link"],target["url"]) or normalize(original["title"]["raw"])!=target["title"]: raise ValueError("Wrong WP destination")
    raw=original["content"]["raw"]
    new=patch_content(raw,target)
    if target.get("snapshot") and os.environ.get("PC_PROOF")=="VERIFIED_1150_e9":
        print("PUBLIC_VERIFIED_BY_OWNER_PC_SNAPSHOT",flush=True)
    else: check_public(key,target)
    backup(key,raw)
    print(json.dumps({"key":key,"mode":"apply" if apply else "dry-run","id":original["id"],"url":target["url"],"before_sha256":signature(raw),"changes":len(target["patches"]),"featured_media":original["featured_media"]}),flush=True)
    if not apply: return
    if expected_hashes().get(key)!=signature(raw): raise ValueError("Dry-run hash missing or different")
    again=req("GET",endpoint,auth=auth,params={"context":"edit"}).json()
    if again["content"]["raw"]!=raw or any(again[x]!=original[x] for x in ["id","link","status","title","featured_media","date"]): raise ValueError("Changed since review")
    req("POST",endpoint,auth=auth,json={"content":new})
    done=req("GET",endpoint,auth=auth,params={"context":"edit"}).json()
    if done["content"]["raw"]!=new or any(done[x]!=original[x] for x in ["id","link","status","title","featured_media","date"]): raise ValueError("Admin readback mismatch; do not retry blindly")
    print(json.dumps({"key":key,"state":"ADMIN_VERIFIED","url":target["url"]}),flush=True)

def expected_hashes():
    return json.loads(base64.b64decode(os.environ.get("EXPECTED_HASHES", "e30=") or "e30=", validate=True))

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--local-snapshots",type=Path)
    a.add_argument("--target",choices=list(SPEC)+["all"],default="all")
    a.add_argument("--apply",action="store_true")
    ns=a.parse_args()
    keys=list(SPEC) if ns.target=="all" else [ns.target]
    fail=0
    for key in keys:
        if ns.apply and not expected_hashes().get(key):
            print(key,"SKIP_NO_REVIEW_HASH",flush=True); continue
        try:
            if ns.local_snapshots:
                data=(ns.local_snapshots/(key+"-public-before.html")).read_bytes()
                if hashlib.sha256(data).hexdigest()!=SPEC[key]["snapshot"]: raise ValueError("PC snapshot hash mismatch")
                b=BeautifulSoup(data,"html.parser")
                body=b.select_one(".entry-content" if key=="wpvisa" else ".post-body")
                patch_content(body.decode_contents(),SPEC[key])
                print(key,"LOCAL_SNAPSHOT_PASS",len(SPEC[key]["patches"]),flush=True)
            else:
                (wordpress if key=="wpvisa" else blogger)(key,SPEC[key],ns.apply)
        except Exception as exc:
            fail+=1
            print(key,"BLOCKED",type(exc).__name__,str(exc) if isinstance(exc,(ValueError,RuntimeError)) else "",flush=True)
    return 1 if fail else 0

if __name__=="__main__": sys.exit(main())
