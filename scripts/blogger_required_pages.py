#!/usr/bin/env python3
"""Create missing About/Privacy/Contact/Disclaimer pages on Blogger sites.
Also reports ads.txt status. Never edits existing pages. Mode via env MODE=preview|apply, ONLY_HOST optional."""
import os, json, time, urllib.parse
import requests

CID=os.environ["BLOGGER_GOOGLE_CLIENT_ID"]; CS=os.environ["BLOGGER_GOOGLE_CLIENT_SECRET"]; RT=os.environ["BLOGGER_GOOGLE_REFRESH_TOKEN"]
MODE=os.environ.get("MODE","preview"); ONLY=os.environ.get("ONLY_HOST","").strip()
PUB="pub-3456727916386941"
KO_HOSTS={"koreanews365daily.blogspot.com","kieca-korea.blogspot.com","ksa-korea.blogspot.com","lab.k-health365.com","glow.k-health365.com","job.k-health365.com","korea-life-support365.blogspot.com"}

def token():
    r=requests.post("https://oauth2.googleapis.com/token",data={"client_id":CID,"client_secret":CS,"refresh_token":RT,"grant_type":"refresh_token"},timeout=30)
    r.raise_for_status(); return r.json()["access_token"]
H={"Authorization":"Bearer "+token()}
API="https://www.googleapis.com/blogger/v3"

def pages_content(name,host,ko):
    email="huh0303@gmail.com"
    if ko:
        return {
        "소개":f"<p>{name}은 한국 생활·정책·교육 정보를 정확하고 쉽게 전하는 정보 사이트입니다. 공식 기관 자료를 확인해 독자가 바로 활용할 수 있게 정리합니다.</p><p>문의: {email}</p>",
        "개인정보처리방침":f"<p>{name}은 방문자의 개인정보를 소중히 다룹니다.</p><h2>쿠키와 광고</h2><p>이 사이트는 Google AdSense 광고를 게재할 수 있으며, Google을 비롯한 제3자 광고 사업자는 쿠키를 사용해 방문자의 이전 방문 기록을 바탕으로 광고를 표시할 수 있습니다. Google의 광고 쿠키 사용으로 Google과 파트너는 이 사이트 및 다른 사이트 방문 기록을 기반으로 광고를 게재할 수 있습니다. 사용자는 <a href='https://www.google.com/settings/ads'>Google 광고 설정</a>에서 맞춤 광고를 해제할 수 있으며, <a href='https://www.aboutads.info/choices/'>aboutads.info</a>에서 제3자 쿠키를 관리할 수 있습니다.</p><h2>수집 정보</h2><p>댓글·문의 시 제공한 정보는 답변 목적에만 사용합니다. 법령상 요구가 없는 한 제3자에게 판매하지 않습니다.</p><h2>문의</h2><p>{email}</p>",
        "문의":f"<p>기사 정정, 제휴, 기타 문의는 이메일로 보내 주세요.</p><p>{email}</p><p>보통 2~3일 안에 답변드립니다.</p>",
        "면책":f"<p>{name}의 정보는 일반 정보 제공 목적이며 법률·의료·금융 자문이 아닙니다. 정책과 수치는 바뀔 수 있으므로 중요한 결정 전 공식 기관에서 최신 정보를 확인하세요. 외부 링크의 내용에 대해 책임지지 않습니다.</p>"}
    return {
        "About":f"<p>{name} publishes practical, source-checked guides about living, studying, working, and traveling in Korea. We verify facts against official sources and update pages when rules change.</p><p>Contact: {email}</p>",
        "Privacy Policy":f"<p>{name} respects your privacy.</p><h2>Cookies and advertising</h2><p>This site may display Google AdSense ads. Google and third-party vendors use cookies to serve ads based on your prior visits to this and other websites. Google's use of advertising cookies enables it and its partners to serve ads based on your visits. You may opt out of personalized advertising in <a href='https://www.google.com/settings/ads'>Google Ads Settings</a> and manage third-party cookies at <a href='https://www.aboutads.info/choices/'>aboutads.info</a>.</p><h2>Information we collect</h2><p>Information you send by email or comments is used only to respond. We do not sell personal information.</p><h2>Contact</h2><p>{email}</p>",
        "Contact":f"<p>For corrections, partnerships, or questions, email us:</p><p>{email}</p><p>We usually reply within 2-3 business days.</p>",
        "Disclaimer":f"<p>Content on {name} is for general information only and is not legal, medical, financial, or immigration advice. Rules and figures change; confirm current details with official sources before making decisions. We are not responsible for external linked sites.</p>"}

def main():
    r=requests.get(f"{API}/users/self/blogs",headers=H,timeout=30); r.raise_for_status()
    blogs=r.json().get("items",[])
    print(f"blogs found: {len(blogs)} mode={MODE}")
    report=[]
    for b in blogs:
        url=b.get("url",""); host=urllib.parse.urlparse(url).netloc
        if ONLY and host!=ONLY: continue
        name=b.get("name",host); ko=host in KO_HOSTS
        pr=requests.get(f"{API}/blogs/{b['id']}/pages",headers=H,params={"maxResults":50},timeout=30)
        existing=[]
        if pr.ok: existing=[p.get("title","") for p in pr.json().get("items",[])]
        want=pages_content(name,host,ko)
        created=[]
        for title,body in want.items():
            if any(title.lower() in t.lower() or t.lower() in title.lower() for t in existing if t):
                continue
            if MODE=="apply":
                cr=requests.post(f"{API}/blogs/{b['id']}/pages",headers=H,json={"kind":"blogger#page","title":title,"content":body},timeout=30)
                created.append(f"{title}:{cr.status_code}")
                time.sleep(1)
            else:
                created.append(f"{title}:would-create")
        try:
            ads=requests.get(url.rstrip("/")+"/ads.txt",timeout=15).text
            ads_ok=PUB in ads
        except Exception:
            ads_ok=False
        report.append({"host":host,"name":name,"existing_pages":existing,"created":created,"ads_txt_ok":ads_ok})
        print(host,"existing",existing,"created",created,"ads_txt",ads_ok)
    os.makedirs("artifacts",exist_ok=True)
    json.dump(report,open("artifacts/blogger-required-pages-report.json","w"),ensure_ascii=False,indent=1)
CORE={
"k-trip365.blogspot.com":["Korea Travel","Seoul","Busan","Jeju","Itinerary","Transportation","Travel Tips","Korea Food","Festivals","Accommodation","Hiking","Cultural Heritage"],
"kfinance365.blogspot.com":["Personal Finance","Korea Finance","Pension","Retirement","Debt Management","Banking","Savings","Mortgage","Tax","Investment","Housing","Korea Economy"],
"medical.k-health365.com":["Medical Tourism","Korea Healthcare","Patient Safety","Healthcare Planning","Medical Visa","Patient Guide","Travel Logistics","Hospital Accreditation","International Patients","Korea Travel"],
"k-visa365.blogspot.com":["Visa Guide","Korea Immigration","Work Visa","K-ETA","Residency","Student Visa","Family Visa","Business Visa","Legal Procedures","Expat Life","Travel Guide"],
"koreanews365daily.blogspot.com":["한국뉴스","정부정책","공공데이터","경제통계","행정서비스","법령정보","지방자치","복지정보","미디어비평","생활정보","정책검증","시사해설"],
"jobinkorea365.blogspot.com":["Jobs in Korea","Career Advice","Expat Life","Work Visa","Workplace Culture","Workplace Rights","Job Search","Teaching in Korea","Tech Jobs","Internships","Employment Law"],
"koreawedding365.blogspot.com":["International Marriage","Korean Wedding","Wedding Planning","Marriage Visa","Korean Culture","International Couples","International Dating","Family Life","Legal Procedures","TOPIK"],
"theseouljournal.blogspot.com":["Korea News","Politics","Public Policy","Korea Immigration","Expat Life","Data Analysis","Media Analysis","Legal Guide","World News","Research","Living in Korea"],
"ktech365.blogspot.com":["Technology","Semiconductors","Manufacturing","IoT","Infrastructure","AI and Software","Data Center","Networking","Smart Manufacturing","Cybersecurity","Engineering"],
"ki-korea.blogspot.com":["Foreign Investment","FDI Policy","Market Entry","Regulatory Compliance","Tax Incentives","Korea Economy","Business Setup","Capital Markets","Compliance","Investment Policy"],
"ksa-korea.blogspot.com":["한국유학","유학준비","유학비자","대학입학","D2비자","장학금","등록금","입학서류","유학생활","Study in Korea"],
"studyinkorea365.blogspot.com":["Study in Korea","Student Life","Student Budget","Housing","Part-Time Work","Visa","Banking","Health","Living in Korea","International Students"],
"krealestate365.blogspot.com":["Korea Real Estate","Jeonse","Property Investment","Housing Market","Housing Policy","Property Law","Seoul Real Estate","Expat Living","Rental Guide","Property Tax"],
"skin.k-health365.com":["K-Beauty","Skincare Science","Skin Barrier","Skincare Ingredients","Dermatology","Barrier Repair","Fermentation","Sensitive Skin","Cosmetic Chemistry","K-Beauty Safety"],
"kworld365.blogspot.com":["K-pop","Music Industry","Trainee Life","Auditions","Fan Guides","Entertainment Industry","Music Production","Copyright","Concerts","Fandom","Culture"],
"seoulintlschoolguide.blogspot.com":["TOPIK","Study in Korea","Korean Language","Korean Education","International Schools","Online Korean Classes","University Admission","International Students","Expat Education"],
}
# host-specific keyword -> core (checked in order)
KEYS={
"k-trip365.blogspot.com":[("seoul","Seoul"),("busan","Busan"),("jeju","Jeju"),("food","Korea Food"),("festival","Festivals"),("accommodation","Accommodation"),("hotel","Accommodation"),("rental","Accommodation"),("stay","Accommodation"),("apartment","Accommodation"),("hiking","Hiking"),("seoraksan","Hiking"),("naejangsan","Hiking"),("nature","Hiking"),("heritage","Cultural Heritage"),("hanok","Cultural Heritage"),("cultural","Cultural Heritage"),("history","Cultural Heritage"),("subway","Transportation"),("transit","Transportation"),("transport","Transportation"),("ktx","Transportation"),("rail","Transportation"),("airport","Transportation"),("itinerary","Itinerary"),("itineraries","Itinerary"),("trip","Itinerary"),("day trip","Itinerary"),("fall","Itinerary"),("autumn","Itinerary"),("coastal","Itinerary"),("walking","Itinerary"),("tips","Travel Tips"),("planning","Travel Tips"),("budget","Travel Tips"),("practical","Travel Tips"),("first time","Travel Tips"),("guide","Korea Travel"),("travel","Korea Travel"),("korea","Korea Travel")],
}
GENERIC=[("visa","Visa"),("pension","Pension"),("retirement","Retirement"),("debt","Debt Management"),("bank","Banking"),("saving","Savings"),("mortgage","Mortgage"),("tax","Tax"),("invest","Investment"),("housing","Housing"),("economy","Korea Economy"),("finance","Personal Finance"),("financial","Personal Finance")]
def map_label(host,label):
    core=CORE[host]; low=label.lower()
    for c in core:
        if low==c.lower(): return c
    for kw,c in KEYS.get(host,[]):
        if kw in low and c in core: return c
    # token overlap
    lt=set(low.replace('-',' ').split())
    best=None;score=0
    for c in core:
        ct=set(c.lower().replace('-',' ').split())
        s=len(lt&ct)
        if s>score: score=s;best=c
    if score>=1: return best
    return label  # ambiguous keep
_orig=map_label
def map_label(host,label):
    r=_orig(host,label)
    if r!=label: return r
    core=CORE[host]; low=label.lower().replace(' ','')
    for c in core:
        for tok in c.lower().replace('-',' ').split():
            if len(tok)>=4 and tok in low: return c
        if c.replace(' ','') in label.replace(' ',''): return c
    # korean core substring parts
    for c in core:
        if len(c)>=3 and c[:2] in label: return c
    return label
BROAD=[
 (["gyeongju","andong","daegu","gangneung","gapyeong","jindo","sokcho","suwon","jeonju"],"Korea Travel"),
 (["financial planning","asset","emergency","fixed rates","variable rates","jeonse"],"Personal Finance"),
 (["legal"],"Legal Procedures"),
 (["official support","recovery"],"Patient Guide"),
 (["consular","procedural","change of status"],"Legal Procedures"),
 (["corporate investment"],"Business Visa"),
 (["employment"],"Work Visa"),
 (["developer","foreign talent","professional","resume"],"Career Advice"),
 (["labor"],"Employment Law"),
 (["cultural","ceremony","sanggyeonrye"],"Korean Culture"),
 (["paperwork"],"Legal Procedures"),
 (["administration","administrative","diplomacy","journalism","pension"],"Public Policy"),
 (["hardware","connectivity","5g","batteries","ev","foldable","memory","display","mobile","samsung"],"Technology"),
 (["digital","foundation models","quantum","software","data"],"AI and Software"),
 (["edge","network"],"Networking"),
 (["supply","sustainability","thermal","energy"],"Manufacturing"),
 (["privacy","security","regulation","risk","governance","standards"],"Compliance"),
 (["economic"],"Korea Economy"),
 (["비자","visa"],"유학비자"),
 (["education","university","higher"],"대학입학"),
 (["생활","아포스티유"],"유학생활"),
 (["financial planning","university support"],"Student Budget"),
 (["due diligence","apartment","foreign","foreigner","redevelopment","finance"],"Korea Real Estate"),
 (["ingredient","antioxidant","centella","azelaic","botanical","ceramide","peptide","hydration","allergen","exfoliation","hyperpigmentation","mfds","cosmetic","product","regulatory","consumer","packing"],"Skincare Ingredients"),
 (["tourism","travel","shipping"],"Culture"),
 (["career","education","idol","training","global","platform","mental","streaming","ticketing","tour","concert","album","merch","fan"],"Entertainment Industry"),
 (["curriculum","school life"],"International Schools"),
 (["news","media","journalism","current affairs","governance","public policy","civic","south korea","데이터","저널리즘","정책","공공","정부","행정","경제","통계","복지","생활","법령","지방","시사","한국"],"한국뉴스"),
]
_prev=map_label
def map_label(host,label):
    r=_prev(host,label)
    if r!=label: return r
    low=label.lower()
    for kws,c in BROAD:
        if c in CORE[host] and any(k in low for k in kws): return c
    return label
_prev2=map_label
def map_label(host,label):
    r=_prev2(host,label)
    if r!=label: return r
    if host=="koreanews365daily.blogspot.com":
        if any(k in label for k in ["연금","근로","노후","복지","세금","융자","중소기업","양극화"]): return "복지정보"
        if any(k in label for k in ["물가","지표"]): return "경제통계"
        if any(k in label for k in ["법률","의안","국회","정치","외교","미중","균형"]): return "정부정책"
        if any(k in label for k in ["뉴스비평"]): return "미디어비평"
        if any(k in label for k in ["사회","주민","정보활용"]): return "생활정보"
    if label in ("Legal",): return CORE[host][0]
    if "Travel" in label and "K-Beauty" in CORE[host]: return "K-Beauty"
    if "Stage" in label: return "Concerts"
    if "K" in label and "Pop" in label and "K-pop" in CORE[host]: return "K-pop"
    return label

def label_main(target):
    r=requests.get(f"{API}/users/self/blogs",headers=H,timeout=30); r.raise_for_status()
    blogs=r.json().get("items",[])
    print(f"label mode blogs={len(blogs)} mode={MODE} target={target or 'ALL16'}")
    report=[]; backup=[]
    for b in blogs:
        host=urllib.parse.urlparse(b.get("url","")).netloc
        if host not in CORE: continue
        if target and host!=target: continue
        posts=[]; token_page=None
        while True:
            params={"maxResults":50,"status":"live","fetchBodies":"false"}
            if token_page: params["pageToken"]=token_page
            pr=requests.get(f"{API}/blogs/{b['id']}/posts",headers=H,params=params,timeout=30)
            if not pr.ok:
                print(host,"posts error",pr.status_code,pr.text[:200]); break
            j=pr.json(); posts+=j.get("items",[]); token_page=j.get("nextPageToken")
            if not token_page: break
        changed=0; failed=0; before=set(); after=set(); kept=set()
        for p in posts:
            old=p.get("labels",[]) or []
            before.update(old)
            new=[]
            for l in old:
                m=map_label(host,l)
                if m==l and l not in CORE[host]: kept.add(l)
                if m not in new: new.append(m)
            after.update(new)
            if new!=old:
                backup.append({"host":host,"blog_id":b["id"],"post_id":p["id"],"title":p.get("title",""),"old_labels":old,"new_labels":new})
                if MODE=="apply":
                    ur=requests.patch(f"{API}/blogs/{b['id']}/posts/{p['id']}",headers=H,json={"labels":new},timeout=30)
                    if ur.ok: changed+=1
                    else: failed+=1; print(host,p["id"],"patch",ur.status_code,ur.text[:200])
                    time.sleep(0.5)
                else:
                    changed+=1
        rec={"host":host,"posts":len(posts),"labels_before":len(before),"labels_after":len(after),"changed_posts":changed,"failed":failed,"kept_ambiguous":sorted(kept)}
        report.append(rec); print(rec)
    os.makedirs("artifacts",exist_ok=True)
    json.dump({"report":report,"backup":backup},open("artifacts/blogger-label-consolidate-report.json","w"),ensure_ascii=False,indent=1)
    print("SUMMARY",json.dumps(report,ensure_ascii=False))

if __name__=="__main__":
    if ONLY.startswith("labels:"):
        label_main(ONLY.split(":",1)[1].strip())
    elif ONLY=="labels":
        label_main("")
    else:
        main()

