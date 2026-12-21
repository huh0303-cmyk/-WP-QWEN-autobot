#!/bin/bash
set -e
cd /home/user/kd
rm -rf out && git clone -q --depth 1 -b kdrama/munmu-out https://github.com/huh0303-cmyk/-WP-QWEN-autobot.git out
TTS=out/tts
python3 tools/timing.py /home/user/-wp-qwen-autobot/kdrama/munmu/script.json $TTS/lines.json
python3 - <<'PY'
import json, subprocess
L = json.load(open('/home/user/kd/munmu/timing.json'))
T = L[-1]['start'] + L[-1]['dur'] + 5
inputs = []; filt = []
for k, ln in enumerate(L):
    inputs += ['-i', f'/home/user/kd/out/tts/{ln["i"]:03d}.wav']
    ms = int(ln['start'] * 1000)
    filt.append(f'[{k}:a]aresample=44100,atempo=1.06,highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=5:release=80,adelay={ms}|{ms},apad[a{k}]')
mix = ''.join(f'[a{k}]' for k in range(len(L)))
filt.append(f'{mix}amix=inputs={len(L)}:normalize=0,atrim=0:{T:.2f},loudnorm=I=-16:TP=-1.5:LRA=11[out]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + inputs + ['-filter_complex', ';'.join(filt), '-map', '[out]', '-ac', '2', '-ar', '44100', '/home/user/kd/munmu/assets/audio/narration.wav'], check=True)
open('/tmp/T', 'w').write(f'{T:.2f}')
PY
T=$(cat /tmp/T)
python3 tools/bgm.py /tmp/bgm_raw.wav $T
ffmpeg -y -loglevel error -i /tmp/bgm_raw.wav -af "aecho=0.8:0.6:60|120|240:0.3|0.25|0.15,loudnorm=I=-31,afade=t=out:st=$(python3 -c "print($T-4)"):d=4" -ar 44100 -c:a pcm_s16le munmu/assets/audio/bgm.wav
python3 tools/gen.py
cd munmu && hyperframes lint | tail -2
