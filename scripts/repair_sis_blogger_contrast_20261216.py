import os, re, sys, json, hashlib, pathlib, html, urllib.parse
import urllib.request, urllib.error

REPO="huh0303-cmyk/-WP-QWEN-autobot"
BLOG="6436826795706658249"
BRANCH="codex/sis-blogger-contrast-20261216"
HOST="sis-korea.blogspot.com"
ROUTES={
 "1260638758161880277":"/2026/12/effective-topik-preparation-steps-and.html",
 "4456781279003062404":"/2026/12/vietnam-student-pathway-to-korea-online.html",
 "4536572904016985784":"/2026/12/mastering-topik-preparation-through.html",
 "943899933966237205":"/2026/12/achieving-academic-entry-in-korea.html",
 "7304648369920750820":"/2026/12/structured-topik-study-plans-and-online.html",
 "6072157534151777118":"/2026/12/topik-preparation-and-online-classes.html",
}
ORIGIN=f"https://www.googleapis.com/blogger/v3/blogs/{BLOG}/posts"
ROOT=re.compile(r"""<div\b(?=[^>]*\bdata-london-readability\s*=\s*["']1["'])[^>]*>""",re.I)
STYLE=re.compile(r"""\bstyle\s*=\s*(["'])(.*?)\1""",re.I|re.S)
ANCHOR=re.compile(r"""<a\b[^>]*>""",re.I)
MARK='data-sis-contrast="20261216"'
PATH=pathlib.Path("artifacts/sis-blogger-contrast")
FINGERPRINT=lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
def adjust(content):
 if MARK in content: return content
 matches=list(ROOT.finditer(content))
 if len(matches)!=1: raise ValueError("Expected exactly one formatter root")
 m=matches[0]; tag=m[0]; st=STYLE.search(tag)
 if not st or not re.search(r'(?:^|;)\s*color\s*:\s*#1f2937(?:;|$)',st[2],re.I):
  raise ValueError("Formatter text color changed")
 if re.search(r"(?:^|;)\s*background(?:-color)?\s*:",st[2],re.I):
  raise ValueError("Formatter background already customized")
 style=st[2].rstrip(";")+";background-color:#ffffff;padding:clamp(12px,3vw,24px);box-sizing:border-box;border-radius:8px;"
 tag=tag[:st.start(2)]+style+tag[st.end(2):]
 tag=tag[:-1]+" "+MARK+">"
 def tint(a):
  t=a[0]; s=STYLE.search(t)
  if re.search(r"lp-coupang-cta|role=[\"']button",t,re.I): return t
  if s:
   if re.search(r"(?:^|;)\s*(?:background(?:-color)?|color)\s*:",s[2],re.I):return t
   return t[:s.start(2)]+s[2].rstrip(";")+";color:#075985;text-decoration:underline;"+t[s.end(2):]
  return t[:-1]+' style="color:#075985;text-decoration:underline;">'
 fixed=content[:m.start()]+tag+ANCHOR.sub(tint,content[m.end():])
 a=lambda s: re.findall(r"""\b(?:href|src|id)\s*=\s*(['"])(.*?)\1""",s,re.I)
 strip=lambda s: html.unescape(re.sub(r"(?s)<[^>]*>","",s))
 if strip(content)!=strip(fixed) or a(content)!=a(fixed):
  raise ValueError("Presentation-only invariants failed")
 return fixed

def main():
 if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/"+BRANCH:
  raise SystemExit("Wrong repository/branch")
 if os.environ.get("SITE_KEY")!="sis" or os.environ.get("LIMIT")!="6":
  raise SystemExit("Must explicitly select SIS and its six verified posts")
 apply=sys.argv[1]=="apply"
 if apply and os.environ.get("APPLY_CHANGES")!="true": raise SystemExit("Apply not selected")
 form=urllib.parse.urlencode(dict(client_id=os.environ["BLOGGER_GOOGLE_CLIENT_ID"],client_secret=os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"],refresh_token=os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"],grant_type="refresh_token")).encode()
 with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token",data=form),timeout=25) as f:
  access=json.load(f)["access_token"]
 def call(pid, body=None):
  endpoint=f"{ORIGIN}/{pid}"+("?view=ADMIN" if body is None else "")
  req=urllib.request.Request(endpoint,data=None if body is None else json.dumps(body).encode(),method="GET" if body is None else "PATCH",headers={"Authorization":"Bearer "+access,"Content-Type":"application/json"})
  try:
   with urllib.request.urlopen(req,timeout=25) as f:return json.load(f)
  except urllib.error.HTTPError as e:
   raise RuntimeError(f"Blogger API status {e.code} for {pid}") from None
 def validate(pid,p):
  u=urllib.parse.urlsplit(p.get("url",""))
  if str(p.get("id"))!=pid or str(p.get("blog",{}).get("id"))!=BLOG or u.hostname!=HOST or u.path!=ROUTES[pid] or p.get("status") not in ("LIVE","live"):
   raise ValueError(f"Target not exactly verified as live for {pid}")
 plan=[]
 for pid in ROUTES:
  p=call(pid); validate(pid,p)
  original=p["content"]; fixed=adjust(original)
  plan.append({"id":pid,"url":p["url"],"title":p["title"],"published":p["published"],
               "content":original,"source_hash":FINGERPRINT(original),"changed":fixed!=original})
 PATH.mkdir(parents=True,exist_ok=True)
 backup=PATH/"six-live-posts-before.json"
 if not apply:
  backup.write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
  print(f"PRECHECK: {len(plan)} live posts verified, {sum(x['changed'] for x in plan)} candidates",flush=True)
  return
 prior=json.loads(backup.read_text(encoding="utf-8"))
 if [x["id"] for x in prior]!=list(ROUTES) or any(a["source_hash"]!=b["source_hash"] for a,b in zip(prior,plan)):
  raise ValueError("Post changed after backup, no patch made")
 result=[]
 for x in plan:
  p=call(x["id"]);validate(x["id"],p)
  if FINGERPRINT(p["content"])!=x["source_hash"]:raise ValueError("Post changed, stopped rather than overwrite")
  if x["changed"]:
   call(x["id"],{"content":adjust(p["content"])})
  q=call(x["id"]);validate(x["id"],q)
  if MARK not in q["content"] or q["title"]!=x["title"] or q["published"]!=x["published"]:
   raise ValueError(f"Readback mismatch {x['id']}")
  result.append({"url":x["url"],"id":x["id"],"changed":x["changed"],"confirmed_live":True})
  (PATH/"result.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
  print("VERIFIED_LIVE "+x["url"],flush=True)
 print(f"REPAIR COMPLETE {len(result)}",flush=True)
if __name__=="__main__":main()
