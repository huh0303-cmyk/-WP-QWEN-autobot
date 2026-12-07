import json,subprocess,torch,numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
from qwen_tts import Qwen3TTSModel
S=["연예인 내돈내산템으로 소문난 립틴트가 있다고요?",
   "화장품 브랜드 포렌코즈가 공식 채널에 공개한 영상입니다.",
   "조회수 93만 회를 넘긴 바로 그 제품,",
   "어떤 색인지 영상에서 직접 확인해 보세요.",
   "제품 정보는 설명란 링크에 정리해 뒀고,",
   "원본 영상 출처도 함께 남겼습니다."]
m=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",device_map="cpu",dtype=torch.float32)
w,sr=m.generate_custom_voice(text=S,speaker=["sohee"]*len(S),language=["korean"]*len(S),instruct=["밝고 경쾌한 쇼핑 소개 톤"]*len(S))
gap=np.zeros(int(sr*0.25),dtype=np.float32);parts=[];cues=[];t=0.4;parts.append(np.zeros(int(sr*0.4),dtype=np.float32))
for s,a in zip(S,w):
    d=len(a)/sr;cues.append((t,t+d,s));parts+= [a.astype(np.float32),gap];t+=d+0.25
sf.write("voice.wav",np.concatenate(parts),sr);json.dump(cues,open("cues.json","w"),ensure_ascii=False);print(t)
