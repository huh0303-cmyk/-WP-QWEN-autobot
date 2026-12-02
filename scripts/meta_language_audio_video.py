"""Build a spoken card from three actual Pinokio-generated WAV files.

No model/API endpoint is assumed. The connected PC must first generate each
phrase using its verified installed TTS engine. No silent video counts as TTS.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import wave


def build(card, audio_paths, output, portrait=False):
    if len(audio_paths) != 3 or not Path(card).is_file():
        raise ValueError('A card and exactly three generated phrase WAV files are required')
    with tempfile.TemporaryDirectory(prefix='language-audio-') as folder:
        work = Path(folder)
        normalized = []
        for i, audio in enumerate(audio_paths):
            if not Path(audio).is_file():
                raise ValueError('Pinokio speech file missing: '+str(audio))
            target = work/f'phrase-{i}.wav'
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(audio),'-ar','24000','-ac','1',str(target)],check=True)
            with wave.open(str(target)) as reader:
                if reader.getnframes()/reader.getframerate() < 0.2:
                    raise ValueError('Generated speech is empty or too short')
            normalized.append(target)
        silence = work/'pause.wav'
        with wave.open(str(silence),'wb') as writer:
            writer.setnchannels(1); writer.setsampwidth(2); writer.setframerate(24000)
            writer.writeframes(b'\0\0'*24000)
        combined = work/'lesson.wav'
        with wave.open(str(combined),'wb') as writer:
            writer.setnchannels(1); writer.setsampwidth(2); writer.setframerate(24000)
            for phrase in normalized:
                for _ in range(3):
                    for chunk in (phrase,silence):
                        with wave.open(str(chunk)) as reader:
                            writer.writeframes(reader.readframes(reader.getnframes()))
        output = Path(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        video_filter = 'scale=1080:1350' + (',pad=1080:1920:0:285:color=0xF4F2ED' if portrait else '')
        subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-framerate','24','-i',str(card),
                        '-i',str(combined),'-vf',video_filter,'-c:v','libx264','-preset','veryfast',
                        '-tune','stillimage','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',
                        '-shortest','-movflags','+faststart',str(output)],check=True)
        info = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(output)],text=True))
        if not any(s.get('codec_type') == 'audio' for s in info['streams']):
            raise RuntimeError('Final card video has no audio stream')
    return output


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--card',required=True)
    parser.add_argument('--audio',required=True,nargs=3)
    parser.add_argument('--output',required=True)
    parser.add_argument('--portrait',action='store_true')
    args=parser.parse_args()
    print(build(args.card,args.audio,args.output,portrait=args.portrait))
