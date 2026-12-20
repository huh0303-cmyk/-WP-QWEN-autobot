"""Generate/verify course speech using the installed Pinokio Qwen environment.

Run with that app's Python. Uses cached models only, never downloads or publishes.
"""
import argparse
import difflib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import threading
import unicodedata


def normalized(value):
    value = unicodedata.normalize('NFKC', value).translate(str.maketrans('興認識謝幫', '兴认识谢帮'))
    return ''.join(c for c in value.casefold() if c.isalnum())


def speech_matches(text, transcript):
    variants = {'はじめまして': ['初めまして', '始めまして'],
                'よろしくお願いします': ['宜しくお願いします']}
    return normalized(transcript) in {normalized(x) for x in [text] + variants.get(text, [])}


def write_receipt(path, receipt):
    """Keep the previous checkpoint intact if storage fails mid-write."""
    temporary = path.with_name(path.name + '.tmp')
    try:
        temporary.write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def start_runtime_deadline(seconds):
    """Secondary worker timer; the parent enforces the process-tree deadline."""
    def expired():
        sys.stderr.write('Pinokio speech runtime budget exhausted; saved checkpoints preserved.\n')
        sys.stderr.flush()
        os._exit(124)
    timer=threading.Timer(seconds,expired)
    timer.daemon=True
    timer.start()
    return timer


def run_bounded(command, seconds):
    """Supervise native inference from a separate, standard-library process.

    Check wall time after every short wait so a suspended PC cannot extend the
    budget on resume. The worker's GIL cannot prevent this parent from stopping
    its own process tree, including Windows venv launcher descendants.
    """
    started = time.time()
    worker = subprocess.Popen(command, start_new_session=os.name != 'nt')
    while True:
        remaining = seconds - (time.time() - started)
        if remaining <= 0:
            if worker.poll() is not None:
                return worker.returncode
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(worker.pid), '/T', '/F'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW,
                               timeout=10, check=False)
                if worker.poll() is None:
                    worker.kill()
            else:
                os.killpg(worker.pid, signal.SIGKILL)
            worker.wait(timeout=10)
            sys.stderr.write('Pinokio speech runtime budget exhausted; process tree stopped; saved checkpoints preserved.\n')
            return 124
        try:
            return worker.wait(timeout=min(1.0, remaining))
        except subprocess.TimeoutExpired:
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app-dir', required=True)
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--seed-offset', type=int, default=0,
                        help='Deterministic alternate seed for a reviewed failed phrase retry')
    parser.add_argument('--precision', choices=('float32', 'bfloat16'), default='float32',
                        help='Use bfloat16 for a bounded lower-memory CPU retry')
    parser.add_argument('--max-runtime-seconds', type=int, default=600)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.max_runtime_seconds<=0:parser.error('Runtime budget must be positive')
    if not args.worker:
        return run_bounded([sys.executable, str(Path(__file__).resolve()),
                            *sys.argv[1:], '--worker'], args.max_runtime_seconds)
    start_runtime_deadline(args.max_runtime_seconds)
    app = Path(args.app_dir).resolve()
    if not (app/'qwen_tts').is_dir():
        raise RuntimeError('Verified Pinokio Qwen app directory is required')
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    sys.path.insert(0, str(app))
    import torch
    import numpy as np
    import soundfile as sf
    import whisper
    from huggingface_hub import snapshot_download
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(min(6, os.cpu_count() or 1))
    model_path = snapshot_download('Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice', local_files_only=True)
    whisper_path = Path.home()/'.cache/whisper/tiny.pt'
    if not whisper_path.is_file():
        raise RuntimeError('Cached speech verifier is missing; no download attempted')
    started = time.time()
    tts = Qwen3TTSModel.from_pretrained(model_path, device_map='cpu', dtype=getattr(torch, args.precision), attn_implementation='sdpa')
    verifier = whisper.load_model(str(whisper_path), device='cpu')
    manifest = json.loads(Path(args.manifest).read_text(encoding='utf-8'))
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    voices = {'korean_sos1': ('Korean','ko','sohee'), 'english_sos1': ('English','en','ryan'),
              'japanese_sos1': ('Japanese','ja','ono_anna'), 'chinese_sos1': ('Chinese','zh','vivian')}
    alternatives = {'はじめまして': ['初めまして'], 'よろしくお願いします': ['宜しくお願いします']}
    results = []
    for lesson in manifest['prepared_lessons']:
        key = lesson['account_key']
        language, iso, speaker = voices[key]
        folder = output/key
        folder.mkdir(exist_ok=True)
        for index, text in enumerate(lesson['tts']['texts'], 1):
            row = {'account_key':key, 'lesson_number':lesson['lesson_number'], 'phrase':index,
                   'text':text, 'speaker':speaker, 'status':'FAILED'}
            target = folder/f'phrase-{index}.wav'
            try:
                if not target.is_file():
                    torch.manual_seed(int(manifest['day_kst'].replace('-', '')) + len(results) + args.seed_offset)
                    wavs, sr = tts.generate_custom_voice(text=text, language=language, speaker=speaker,
                        non_streaming_mode=True, max_new_tokens=192, do_sample=True)
                    wav = np.asarray(wavs[0])
                    seconds = len(wav)/sr
                    rms = float(np.sqrt(np.mean(wav**2)))
                    if not np.isfinite(wav).all() or not 0.4 < seconds < 15 or rms <= 0.001:
                        raise RuntimeError('Speech waveform quality check failed')
                    sf.write(target, wav, sr)
                wav, sr = sf.read(target)
                if not len(wav) or not np.isfinite(wav).all() or not 0.4 < len(wav)/sr < 15 or float(np.sqrt(np.mean(wav**2))) <= 0.001:
                    raise RuntimeError('Cached speech waveform quality check failed')
                transcript = verifier.transcribe(str(target), language=iso, fp16=False, temperature=0)['text'].strip()
                expected = [text] + alternatives.get(text, [])
                score = max(difflib.SequenceMatcher(None, normalized(x), normalized(transcript)).ratio() for x in expected)
                row.update(audio_path=str(target), sample_rate=sr, duration_seconds=len(wav)/sr,
                           transcript=transcript, transcript_similarity=score,
                           status='ASR_VERIFIED' if speech_matches(text, transcript) else 'AUDIO_REVIEW_NEEDED')
            except Exception as exc:
                row['error'] = type(exc).__name__ + ': ' + str(exc)[:180]
            results.append(row)
            write_receipt(output/'receipt.json', {'provider':'Pinokio-installed Qwen3-TTS',
                'day_kst':manifest['day_kst'], 'model':'Qwen3-TTS-12Hz-0.6B-CustomVoice',
                'precision':args.precision,
                'paid_calls':0,'remote_downloads':False,'elapsed_seconds':time.time()-started,
                'verification':'Waveform validation and cached Whisper tiny transcription; not a human listening claim',
                'phrases':results})
            print(json.dumps(row, ensure_ascii=True), flush=True)
    return 0 if all(r['status']=='ASR_VERIFIED' for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
