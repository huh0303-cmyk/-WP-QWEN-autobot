import numpy as np, soundfile as sf, sys
SR=44100; dur=float(sys.argv[2]); N=int(SR*dur); out=np.zeros((N,2),np.float32)
rng=np.random.default_rng(7)
def lp(x,a):
    y=np.empty_like(x); s=0.0
    # vectorized one-pole via lfilter-like cumulative approach (simple loop on chunks)
    from math import exp
    b=1-a; acc=0.0
    for i in range(len(x)):
        acc=acc*a+b*x[i]; y[i]=acc
    return y
def saw(f,t,det=0.0):
    ph=(f*(1+det))*t; return 2*(ph-np.floor(ph+0.5))
bpm=76; beat=60/bpm; bar=beat*4
def note(n): return 440*2**((n-69)/12)
# chords (midi) Dm Bb F C, 2 bars each
chords=[[50,57,62,65],[46,53,58,62],[41,53,57,60],[48,55,60,64]]
t_all=np.arange(N)/SR
pad=np.zeros(N,np.float32)
seg=2*bar; k=0; t0=0.0
while t0<dur:
    ch=chords[k%4]; s=int(t0*SR); e=min(N,int((t0+seg)*SR)); t=np.arange(e-s)/SR
    env=np.minimum(1,t/1.8)*np.minimum(1,(seg-t)/1.2)
    sig=sum(saw(note(m),t,d)*0.25 for m in ch for d in (-0.004,0.004))
    pad[s:e]+= (sig*env).astype(np.float32); t0+=seg; k+=1
# soften pad with cheap lowpass: moving average
ker=np.ones(40)/40; pad=np.convolve(pad,ker,'same'); pad=np.convolve(pad,ker,'same')
drone=(np.sin(2*np.pi*note(38)*t_all)*0.5+np.sin(2*np.pi*note(45)*t_all)*0.25)*(0.6+0.4*np.sin(2*np.pi*t_all/16))
# drums
dr=np.zeros(N,np.float32)
def hit(at,amp,f0=58):
    s=int(at*SR); L=int(1.2*SR)
    if s>=N: return
    t=np.arange(min(L,N-s))/SR
    f=f0*(1+1.8*np.exp(-t*18)); ph=2*np.pi*np.cumsum(f)/SR
    body=np.sin(ph)*np.exp(-t*4.5); nz=rng.standard_normal(len(t))*np.exp(-t*40)*0.35
    dr[s:s+len(t)]+=amp*(body+nz)
pattern=[0,1.5,2,3,3.5]
b=0.0
while b<dur:
    for p in pattern: hit(b+p*beat, 0.9 if p in (0,2) else 0.55)
    b+=bar
# small high toms every 2 bars
b=bar*2-beat
while b<dur: hit(b,0.35,140); hit(b+beat/2,0.3,120); b+=bar*2
# intensity envelope
def env_at(t):
    e=np.interp(t,[0,8,16,dur*0.55,dur*0.6,dur-12,dur],[0,0.6,1,1,1.25,1,0])
    return e
E=env_at(t_all)
D=np.interp(t_all,[0,14,16,dur-10,dur],[0,0,1,1,0])
mono_l=pad*0.35+drone*0.18; mono_r=pad*0.35+drone*0.18
out[:,0]=(mono_l*E+dr*0.55*D*E); out[:,1]=(mono_r*E+dr*0.55*D*E)
out/=np.max(np.abs(out))+1e-6; out*=0.8
sf.write(sys.argv[1],out,SR)
