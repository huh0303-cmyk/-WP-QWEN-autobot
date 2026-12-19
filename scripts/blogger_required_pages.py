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
if __name__=="__main__": main()
