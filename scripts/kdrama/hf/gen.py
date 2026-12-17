import json, re, os, sys, html
P = "/home/user/kd/munmu"
L = json.load(open(f"{P}/timing.json", encoding="utf-8"))   # list of {i,s,t,start,dur}
IM = json.load(open(f"{P}/images.json", encoding="utf-8"))   # per line index -> [img paths]
TOTAL = L[-1]["start"] + L[-1]["dur"] + 5.0
E = html.escape
clips = []; tweens = []; css = []
z = [10]
def nid(p, c=[0]): c[0] += 1; return f"{p}{c[0]}"

# ---------- background shots ----------
shots = []
for ln in L:
    imgs = IM[str(ln["i"])]
    n = len(imgs); seg = ln["dur"] + ln["gap"]
    for k, src in enumerate(imgs):
        st = ln["start"] + seg * k / n
        shots.append([st, seg / n, src])
for k, s in enumerate(shots):
    st, d, src = s
    st0 = 0 if k == 0 else st - 0.5
    end = TOTAL if k == len(shots) - 1 else shots[k+1][0] + 0.5
    s[0], s[1] = st0, end - st0
for k, (st, d, src) in enumerate(shots):
    i = f"sh{k}"
    clips.append(f'<div id="{i}" class="clip shot" data-start="{st:.2f}" data-duration="{d:.2f}" style="z-index:{2+k%2}"><div id="{i}w" class="shotw"><img id="{i}i" src="{src}" alt=""/></div></div>')
    fx = [(1.06, 1.18, -30, 30), (1.18, 1.06, 30, -30), (1.08, 1.2, 25, -20), (1.2, 1.08, -25, 20)][k % 4]
    tweens.append(f'tl.fromTo("#{i}i",{{scale:{fx[0]},x:{fx[2]}}},{{scale:{fx[1]},x:{fx[3]},duration:{d:.2f},ease:"none"}},{st:.2f});')
    if k > 0:
        tweens.append(f'tl.fromTo("#{i}w",{{opacity:0}},{{opacity:1,duration:0.5,ease:"power1.inOut"}},{st:.2f});')

def at(i, off=0.0): return L[i]["start"] + off
def span(i, j, pre=0.0, post=0.0):
    a = L[i]["start"] - pre; b = L[j]["start"] + L[j]["dur"] + L[j]["gap"] + post
    return a, b - a
def add(id_, a, d, inner, cls="ov"):
    clips.append(f'<div id="{id_}" class="clip {cls}" data-start="{a:.2f}" data-duration="{d:.2f}">{inner}</div>')
def fadein(sel, a, y=30, dur=0.6, delay=0):
    tweens.append(f'tl.fromTo("{sel}",{{opacity:0,y:{y}}},{{opacity:1,y:0,duration:{dur},ease:"power3.out"}},{a+delay:.2f});')
def fadeout(sel, a, d, dur=0.4):
    tweens.append(f'tl.fromTo("{sel}",{{opacity:1}},{{opacity:0,duration:{dur},ease:"power1.in",immediateRender:false}},{a+d-dur-0.02:.2f});')

idx = {}
for ln in L: idx.setdefault(ln["s"], []).append(ln["i"])

# section chip
chips = [("hook", "프롤로그"), ("info", "작품 정보"), ("era", "시대 배경"), ("cast_beopmin", "등장인물"), ("story1", "줄거리"), ("twist", "핵심 갈등"), ("points", "관전 포인트"), ("legend", "역사 한 스푼"), ("outro", "마무리")]
order = [c[0] for c in chips]
for n, (sec, label) in enumerate(chips):
    if sec in ("hook",): continue
    a = at(idx[sec][0]); nxt = chips[n+1][0] if n+1 < len(chips) else None
    b = at(idx[nxt][0]) if nxt else TOTAL
    if sec == "cast_beopmin": b = at(idx["story1"][0])
    i = f"chip{n}"
    add(i, a, b - a, f'<div id="{i}c" class="chip"><span class="chipbar"></span>{E(label)}</div>', cls="ov chipwrap")
    fadein(f"#{i}c", a, y=-20)

# hook overlays
a, d = span(0, 0)
add("yr642", a, d, '<div id="yr642c" class="bigyear"><small>서기</small>642<small>년</small></div>')
fadein("#yr642c", a, y=40, dur=0.9)
a, d = span(1, 1)
add("daeya", a, d, '<div id="daeyac" class="tagl"><b>대야성 함락</b><span>백제의 공격, 신라 서쪽 요새가 무너지다</span></div>')
fadein("#daeyac", a, delay=0.3)
# title
a, d = span(3, 3, pre=0.0, post=0.0)
add("title", a, d, '<div id="titlec" class="title"><div id="tkbs" class="tkbs">KBS 2TV 대하드라마</div><div id="thanja" class="thanja">文武</div><div id="tko" class="tko">문 무</div><div id="tline" class="tline"></div></div>', cls="ov full dim")
tweens.append(f'tl.fromTo("#thanja",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:1.6,ease:"power3.out"}},{a:.2f});')
fadein("#tkbs", a, delay=0.6); fadein("#tko", a, delay=1.0)
tweens.append(f'tl.fromTo("#tline",{{scaleX:0}},{{scaleX:1,duration:1.2,ease:"power2.inOut"}},{a+0.8:.2f});')
fadeout("#titlec", a, d, 0.6)

# info card
i0, i1, i2 = idx["info"]
a, d = span(i0, i2)
fields = [("방송", "KBS 2TV"), ("첫 방송", "2026년 11월 14일"), ("편성", "토·일 밤 9시 20분"), ("분량", "28부작"), ("제작비", "약 300억 원"), ("연출 · 극본", "김영조 · 김리헌, 홍진이")]
rows = "".join(f'<div id="if{k}" class="frow"><span>{E(x)}</span><b>{E(y)}</b></div>' for k, (x, y) in enumerate(fields))
add("info", a, d, f'<div id="infoc" class="panel right"><div class="ptitle">작품 정보</div>{rows}</div>')
fadein("#infoc", a, y=0, dur=0.6)
reveal = [at(i0, .3), at(i1, .2), at(i2, .3), at(i1, 1.5), at(i1, .8), at(i2, 2.2)]
for k, t in enumerate(reveal): fadein(f"#if{k}", t, y=16, dur=0.45)
fadeout("#infoc", a, d)

# era
e = idx["era"]
a, d = span(e[0], e[-1])
cards = [("高句麗", "고구려", "c1"), ("百濟", "백제", "c2"), ("新羅", "신라", "c3"), ("唐", "당", "c4")]
inner = "".join(f'<div id="era{k}" class="ecard {c}"><div class="eh">{h}</div><div class="ek">{k2}</div></div>' for k, (h, k2, c) in enumerate(cards))
add("era", a, d, f'<div id="erac" class="erow">{inner}</div><div id="eraq" class="question">가장 작은 나라 신라는<br/>어떻게 마지막 승자가 됐을까?</div><div id="erayr" class="tagl"><b>7세기</b><span>600년 전쟁의 끝자락</span></div>')
fadein("#erayr", at(e[0], .2))
for k in range(3): fadein(f"#era{k}", at(e[0], 1.0 + k*0.7), y=40)
fadein("#era3", at(e[1], .6), y=40)
tweens.append(f'tl.fromTo("#erac",{{opacity:1}},{{opacity:0,duration:0.4,immediateRender:false}},{at(e[2])-0.1:.2f});')
fadein("#eraq", at(e[2], .2), y=20, dur=0.8)
tweens.append(f'tl.fromTo("#eraq",{{opacity:1}},{{opacity:0,duration:0.4,immediateRender:false}},{at(e[3])-0.1:.2f});')
tweens.append(f'tl.fromTo("#erac",{{opacity:0}},{{opacity:1,duration:0.6,immediateRender:false}},{at(e[3])+0.2:.2f});')
fadeout("#erayr", a, d)

# cast cards
cast = [("cast_beopmin", "신라 제30대 왕 · 훗날 문무왕", "김법민", "金法敏", "이현욱"),
        ("cast_chunchu", "신라 제29대 왕 · 태종무열왕", "김춘추", "金春秋", "김강우"),
        ("cast_yusin", "신라의 대장군", "김유신", "金庾信", "박성웅"),
        ("cast_yeon", "고구려의 실권자", "연개소문", "淵蓋蘇文", "장혁")]
for k, (sec, role, name, hj, actor) in enumerate(cast):
    li = idx[sec][0]; a, d = span(li, li)
    i = f"cast{k}"
    add(i, a, d, f'<div id="{i}c" class="castcard"><div class="crole">{E(role)}</div><div class="cname">{E(name)}<span>{hj}</span></div><div class="cline"></div><div class="cactor">배우 <b>{E(actor)}</b></div></div>', cls="ov castside")
    tweens.append(f'tl.fromTo("#{i}c .cname",{{opacity:0,x:60}},{{opacity:1,x:0,duration:0.9,ease:"power3.out"}},{a+0.15:.2f});')
    fadein(f"#{i}c .crole", a, y=16, delay=0.05)
    tweens.append(f'tl.fromTo("#{i}c .cline",{{scaleX:0}},{{scaleX:1,duration:0.8,ease:"power2.out"}},{a+0.5:.2f});')
    fadein(f"#{i}c .cactor", a, y=16, delay=0.9)
    fadeout(f"#{i}c", a, d)
li = idx["cast_others"][0]; a, d = span(li, li)
others = [("백제 의자왕", "고영빈"), ("당 태종 이세민", "양현민"), ("선덕여왕", "최수린")]
inner = "".join(f'<div id="oc{k}" class="ocard"><div class="orole">{E(r)}</div><div class="oact">{E(n)}</div></div>' for k, (r, n) in enumerate(others))
add("others", a, d, f'<div class="orow">{inner}</div>')
for k in range(3): fadein(f"#oc{k}", a, y=30, delay=[0.4, 1.9, 3.5][k])
fadeout(".orow", a, d)

# story tags
st = [("story1", "642", "적국 고구려로"), ("story2", "", "의자왕의 공세"), ("story3", "648", "나당 동맹"), ("story4", "660", "황산벌로")]
for k, (sec, yr, txt) in enumerate(st):
    ids = idx[sec]; a, d = span(ids[0], ids[-1])
    i = f"st{k}"
    yrh = f"<b>{yr}</b>" if yr else ""
    add(i, a, d, f'<div id="{i}c" class="tagl story">{yrh}<span class="big">{E(txt)}</span></div>')
    fadein(f"#{i}c", a, delay=0.2); fadeout(f"#{i}c", a, d)

# twist
t = idx["twist"]
a, d = span(t[0], t[0])
add("tw1", a, d, '<div id="tw1c" class="center"><div class="big1">하지만 진짜 싸움은<br/><em>그다음</em>입니다</div></div>', cls="ov full dim")
fadein("#tw1c", a, y=0, dur=0.8); fadeout("#tw1c", a, d)
a, d = span(t[2], t[2])
add("tw2", a, d, '<div id="tw2c" class="center"><div class="big1">어제의 동맹,<br/><em class="red">오늘의 적</em></div></div>', cls="ov full dim")
tweens.append(f'tl.fromTo("#tw2c",{{opacity:0,scale:1.15}},{{opacity:1,scale:1,duration:0.9,ease:"power3.out"}},{a:.2f});')
fadeout("#tw2c", a, d)

# points
p = idx["points"]
a, d = span(p[0], p[-1])
pts = [("01", "대규모 전투"), ("02", "김춘추의 외교전"), ("03", "왕으로 성장하는 김법민")]
inner = "".join(f'<div id="pt{k}" class="prow"><span>{n}</span><b>{E(x)}</b></div>' for k, (n, x) in enumerate(pts))
add("points", a, d, f'<div id="ptc" class="panel left"><div class="ptitle">관전 포인트</div>{inner}</div>')
fadein("#ptc", a, y=0)
for k in range(3): fadein(f"#pt{k}", at(p[k+1], .1), y=20)
fadeout("#ptc", a, d)

# legend
g = idx["legend"]; a, d = span(g[0], g[-1])
add("legend", a, d, '<div id="legc" class="quote">“죽어서 바다의 용이 되어<br/>나라를 지키리라”<small>문무왕 이야기, 경주 대왕암</small></div>')
fadein("#legc", a, y=20, dur=1.0, delay=0.4); fadeout("#legc", a, d)

# outro
o = idx["outro"]
a = at(o[1]) ; d = TOTAL - a
add("end", a, d, '<div id="endc" class="title"><div class="tq">결말이 궁금하다면,<br/><em>직접 보세요</em></div><div class="thanja small">文武</div><div class="tkbs">KBS 2TV 대하드라마 〈문무〉 · 토·일 밤 9시 20분</div><div class="credit">사진: 위키미디어 공용(자유 이용 허락 이미지) · 배경음악: 자체 제작 · KBS 공식 영상이 아닌 소개 콘텐츠입니다</div></div>', cls="ov full dim")
fadein("#endc .tq", a, y=20, dur=0.9); fadein("#endc .thanja", a, y=0, dur=1.2, delay=0.8); fadein("#endc .tkbs", a, delay=1.4); fadein("#endc .credit", a, delay=2.0)

# ---------- subtitles ----------
def chunks(text, maxc=24):
    parts = re.split(r"(?<=[,.?!])\s+", text)
    out = []
    for p in parts:
        while len(p) > maxc:
            cut = p.rfind(" ", 0, maxc)
            cut = cut if cut > 6 else maxc
            out.append(p[:cut].strip()); p = p[cut:].strip()
        if p: out.append(p)
    # merge tiny pieces
    m = []
    for c in out:
        if m and len(m[-1]) + len(c) + 1 <= maxc and len(c) < 9: m[-1] += " " + c
        else: m.append(c)
    return m
subs = []
for ln in L:
    cs = chunks(ln["t"]); w = [max(1, len(re.sub(r"\s", "", c))) for c in cs]; tot = sum(w); t0 = ln["start"]
    for c, ww in zip(cs, w):
        dd = ln["dur"] * ww / tot
        subs.append((t0, dd, c.rstrip(".")))
        t0 += dd
sub_html = "".join(f'<div id="sb{k}" class="clip sub" data-start="{a:.2f}" data-duration="{d+0.05:.2f}"><span>{E(c)}</span></div>' for k, (a, d, c) in enumerate(subs))

FONTS = """@font-face{font-family:'NSKR';src:url('assets/fonts/NotoSansKR.ttf');font-weight:100 900;}
@font-face{font-family:'NSerifBlack';src:url('assets/fonts/NotoSerifKR-Black.ttf');font-weight:900;}
@font-face{font-family:'NSerif';src:url('assets/fonts/NotoSerifKR-600.ttf');font-weight:600;}"""
film = f"""<template>
<style>
{FONTS}
#root{{position:absolute;inset:0;background:#050406;overflow:hidden;font-family:'NSKR';color:#f4ecdc;}}
.shot{{position:absolute;inset:0;overflow:hidden;}}
.shotw{{position:absolute;inset:0;}}
.shotw img{{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;}}
#grade{{position:absolute;inset:0;z-index:5;background:radial-gradient(ellipse 85% 75% at 50% 45%,rgba(0,0,0,0) 40%,rgba(0,0,0,.65) 100%),linear-gradient(180deg,rgba(0,0,0,.35) 0%,rgba(0,0,0,0) 30%,rgba(0,0,0,.15) 60%,rgba(0,0,0,.75) 100%);}}
#tint{{position:absolute;inset:0;z-index:6;background:rgba(40,18,8,.18);mix-blend-mode:multiply;}}
.bar{{position:absolute;left:0;width:1920px;height:64px;background:#000;z-index:40;}}
.ov{{position:absolute;inset:0;z-index:20;}} .chipwrap{{z-index:30;}}
.dim{{background:rgba(5,3,4,.62);}}
.chip{{position:absolute;left:96px;top:100px;font-size:30px;font-weight:700;letter-spacing:.12em;color:#e9cf8f;display:flex;align-items:center;gap:16px;text-shadow:0 2px 12px rgba(0,0,0,.8);}}
.chipbar{{display:inline-block;width:48px;height:3px;background:#c9302c;}}
.bigyear{{position:absolute;left:110px;bottom:230px;font-family:'NSerifBlack';font-size:210px;line-height:1;color:#f4ecdc;text-shadow:0 10px 40px rgba(0,0,0,.8);}}
.bigyear small{{font-family:'NSerif';font-size:60px;margin:0 14px;color:#e9cf8f;}}
.tagl{{position:absolute;left:110px;bottom:240px;display:flex;flex-direction:column;gap:12px;text-shadow:0 4px 24px rgba(0,0,0,.9);}}
.tagl b{{font-family:'NSerifBlack';font-size:96px;line-height:1;color:#f4ecdc;}}
.tagl span{{font-size:38px;font-weight:500;color:#e9cf8f;}}
.tagl.story b{{font-size:120px;color:#e9cf8f;}}
.tagl.story span.big{{font-family:'NSerifBlack';font-size:84px;color:#f4ecdc;}}
.title{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;}}
.tkbs{{font-size:40px;font-weight:600;letter-spacing:.3em;color:#e9cf8f;margin-bottom:10px;}}
.thanja{{letter-spacing:.12em;font-family:'NSerifBlack';font-size:300px;line-height:1.05;color:#f4ecdc;text-shadow:0 0 60px rgba(201,48,44,.45),0 12px 50px rgba(0,0,0,.9);}}
.thanja.small{{font-size:150px;margin:20px 0 10px;}}
.tko{{font-family:'NSerif';font-size:72px;letter-spacing:.8em;padding-left:.8em;color:#f4ecdc;}}
.tline{{width:900px;height:3px;margin-top:34px;background:linear-gradient(90deg,rgba(201,48,44,0),#c9302c,rgba(201,48,44,0));}}
.tq{{font-family:'NSerifBlack';font-size:96px;line-height:1.3;color:#f4ecdc;}}
.tq em,.big1 em{{font-style:normal;color:#e9cf8f;}}
.big1 em.red{{color:#e04a3f;}}
.credit{{position:absolute;bottom:200px;font-size:28px;color:rgba(244,236,220,.7);}}
.panel{{position:absolute;top:190px;width:760px;padding:44px 52px;background:rgba(8,6,6,.72);border-top:4px solid #c9302c;box-shadow:0 20px 60px rgba(0,0,0,.6);}}
.panel.right{{right:110px;}} .panel.left{{left:110px;}}
.ptitle{{font-family:'NSerifBlack';font-size:58px;color:#e9cf8f;margin-bottom:22px;}}
.frow{{display:flex;justify-content:space-between;gap:24px;padding:16px 0;border-bottom:1px solid rgba(233,207,143,.25);font-size:36px;}}
.frow span{{color:rgba(244,236,220,.7);}} .frow b{{font-weight:700;}}
.prow{{display:flex;align-items:center;gap:28px;padding:20px 0;font-size:46px;border-bottom:1px solid rgba(233,207,143,.25);}}
.prow span{{font-family:'NSerifBlack';color:#c9302c;font-size:56px;}} .prow b{{font-weight:800;}}
.erow{{position:absolute;left:0;right:0;top:300px;display:flex;justify-content:center;gap:44px;}}
.ecard{{width:330px;height:360px;background:rgba(8,6,6,.72);border:2px solid rgba(233,207,143,.5);display:flex;flex-direction:column;align-items:center;justify-content:center;box-shadow:0 20px 60px rgba(0,0,0,.6);}}
.ecard .eh{{font-family:'NSerifBlack';font-size:96px;color:#f4ecdc;}} .ecard .ek{{font-size:42px;font-weight:700;color:#e9cf8f;margin-top:16px;}}
.ecard.c3{{border-color:#c9302c;}} .ecard.c4{{border-color:rgba(160,160,170,.6);}}
.question{{position:absolute;left:0;right:0;top:330px;text-align:center;font-family:'NSerifBlack';font-size:92px;line-height:1.35;text-shadow:0 8px 40px rgba(0,0,0,.95);}}
.castside{{background:linear-gradient(90deg,rgba(0,0,0,0) 30%,rgba(5,3,4,.85) 62%);}}
.castcard{{position:absolute;right:130px;top:250px;width:760px;}}
.crole{{font-size:38px;font-weight:600;color:#e9cf8f;letter-spacing:.06em;}}
.cname{{font-family:'NSerifBlack';font-size:170px;line-height:1.15;color:#f4ecdc;text-shadow:0 10px 40px rgba(0,0,0,.8);}}
.cname span{{display:block;font-family:'NSerif';font-size:48px;letter-spacing:.4em;color:rgba(244,236,220,.6);line-height:1.2;}}
.cline{{width:520px;height:3px;background:#c9302c;margin:26px 0;transform-origin:left center;}}
.cactor{{font-size:48px;color:rgba(244,236,220,.85);}} .cactor b{{color:#fff;font-weight:800;}}
.orow{{position:absolute;left:0;right:0;top:330px;display:flex;justify-content:center;gap:50px;}}
.ocard{{width:470px;padding:46px 30px;background:rgba(8,6,6,.75);border-top:4px solid #c9302c;text-align:center;}}
.orole{{font-size:40px;font-weight:600;color:#e9cf8f;}} .oact{{font-family:'NSerifBlack';font-size:84px;margin-top:14px;}}
.center{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;}}
.big1{{font-family:'NSerifBlack';font-size:120px;line-height:1.3;}}
.quote{{position:absolute;right:120px;top:300px;text-align:right;font-family:'NSerifBlack';font-size:88px;line-height:1.4;text-shadow:0 8px 40px rgba(0,0,0,.95);}}
.quote small{{display:block;font-family:'NSKR';font-size:34px;color:#e9cf8f;margin-top:24px;}}
</style>
<div id="root" data-composition-id="film" data-width="1920" data-height="1080" data-layout-allow-overlap data-layout-allow-overflow>
{''.join(clips)}
<div id="grade"></div><div id="tint"></div>
<div class="bar" style="top:0"></div><div class="bar" style="bottom:0"></div>
</div>
<script>
const tl = gsap.timeline({{paused:true}});
{chr(10).join(tweens)}
window.__timelines["film"] = tl;
</script>
</template>"""
subsc = f"""<template>
<style>
{FONTS}
#root{{position:absolute;inset:0;}}
.sub{{position:absolute;left:0;right:0;bottom:92px;text-align:center;z-index:50;}}
.sub span{{display:inline-block;font-family:'NSKR';font-weight:800;font-size:50px;color:#fff;padding:6px 26px;background:rgba(0,0,0,.45);border-radius:8px;-webkit-text-stroke:1.5px rgba(0,0,0,.6);text-shadow:0 3px 10px rgba(0,0,0,.9);}}
</style>
<div id="root" data-composition-id="subs" data-width="1920" data-height="1080" data-layout-allow-overlap>
{sub_html}
</div>
<script>
const tl = gsap.timeline({{paused:true}});
window.__timelines["subs"] = tl;
</script>
</template>"""
index = f"""<!doctype html>
<html lang="ko">
<head><meta charset="UTF-8"/><meta name="viewport" content="width=1920, height=1080"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>*{{margin:0;padding:0;box-sizing:border-box;}} html,body{{width:1920px;height:1080px;overflow:hidden;background:#000;}} #root{{position:relative;width:100%;height:100%;}}</style>
</head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL:.2f}" data-width="1920" data-height="1080">
<div id="film" data-composition-id="film" data-composition-src="compositions/film.html" data-start="0" data-duration="{TOTAL:.2f}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>
<div id="subs" data-composition-id="subs" data-composition-src="compositions/subs.html" data-start="0" data-duration="{TOTAL:.2f}" data-track-index="2" data-track-kind="captions" data-width="1920" data-height="1080"></div>
<audio id="narr" class="clip" src="assets/audio/narration.wav" data-start="0" data-track-index="3" data-volume="1"></audio>
<audio id="bgm" class="clip" src="assets/audio/bgm.wav" data-start="0" data-duration="{TOTAL:.2f}" data-track-index="4" data-volume="1"></audio>
</div>
<script>window.__timelines["main"] = gsap.timeline({{paused:true}});</script>
</body></html>"""
os.makedirs(f"{P}/compositions", exist_ok=True)
open(f"{P}/compositions/film.html", "w", encoding="utf-8").write(film)
open(f"{P}/compositions/subs.html", "w", encoding="utf-8").write(subsc)
open(f"{P}/index.html", "w", encoding="utf-8").write(index)
print("TOTAL", round(TOTAL, 1), "shots", len(shots), "subs", len(subs))
