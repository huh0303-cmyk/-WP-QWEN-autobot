import json,subprocess
from PIL import Image,ImageDraw,ImageFont
B="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc";R="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
f=lambda p,s:ImageFont.truetype(p,s,index=1)
W,H=1080,1920;cues=json.load(open("cues.json"))
def wrap(d,t,font,mw):
    lines,cur=[], ""
    for wd in t.split(" "):
        c=(cur+" "+wd).strip()
        if d.textlength(c,font=font)>mw and cur: lines.append(cur);cur=wd
        else: cur=c
    return lines+[cur]
def frame(sub,i):
    im=Image.new("RGB",(W,H),(18,18,24));d=ImageDraw.Draw(im)
    d.rectangle([0,0,W,330],fill=(255,77,141))
    d.text((W/2,120),"연예인 내돈내산 꿀템",font=f(B,84),fill="white",anchor="mm")
    d.text((W/2,235),"입소문 난 립틴트, 직접 확인!",font=f(R,58),fill=(255,240,120),anchor="mm")
    y0=420;d.rectangle([0,y0,W,y0+608],fill=(45,45,55))
    d.text((W/2,y0+260),"[ 원본 CC BY 영상 구간 ]",font=f(B,56),fill=(200,200,210),anchor="mm")
    d.text((W/2,y0+350),"PC 연결 후 실제 클립으로 자동 교체",font=f(R,40),fill=(150,150,165),anchor="mm")
    d.text((24,y0+575),"영상: 포렌코즈 FORENCOS · CC BY",font=f(R,30),fill=(230,230,230),anchor="lm")
    if sub:
        ft=f(B,66);ls=wrap(d,sub,ft,940);y=1210
        for l in ls:
            for dx in(-4,0,4):
                for dy in(-4,0,4): d.text((W/2+dx,y+dy),l,font=ft,fill="black",anchor="mm")
            d.text((W/2,y),l,font=ft,fill="white",anchor="mm");y+=92
    d.rounded_rectangle([60,1560,W-60,1760],30,fill=(255,255,255))
    d.text((110,1625),"쇼핑 태그  포렌코즈 립틴트",font=f(B,52),fill=(30,30,30),anchor="lm")
    d.text((110,1705),"설명란 링크에서 제품 정보 보기  ›",font=f(R,40),fill=(255,77,141),anchor="lm")
    d.text((W/2,1840),"AI 음성 내레이션 · 원저작자 표시(CC BY)",font=f(R,30),fill=(140,140,150),anchor="mm")
    im.save(f"f{i:02d}.png")
seq=[];t=0;i=0
for s,e,txt in cues:
    if s>t: frame("",i);seq.append((i,s-t));i+=1
    frame(txt,i);seq.append((i,e-s));i+=1;t=e
frame("",i);seq.append((i,1.0))
with open("list.txt","w") as fl:
    for n,dur in seq: fl.write(f"file f{n:02d}.png\nduration {dur:.3f}\n")
    fl.write(f"file f{seq[-1][0]:02d}.png\n")
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i","list.txt","-i","voice.wav","-vf","fps=30,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","20","-c:a","aac","-b:a","160k","-shortest","sample_celeb_cc_honeytem.mp4"],check=True)
