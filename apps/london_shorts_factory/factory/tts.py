# -*- coding: utf-8 -*-
"""장면별 내레이션 음성.

엔진 순서 (settings.json 의 tts.engine):
  system      Windows 한국어 음성 (무료, 기본).
  qwen        Qwen3-TTS (무료, 선택). PC는 Pinokio 가상환경 파이썬으로 실행.
  elevenlabs  ElevenLabs (크레딧 사용). settings.json 에서 allow_paid=true 일 때만.
Edge TTS 는 쓰지 않는다 (요청 시 즉시 중단).

결과: 작업폴더/audio/<장면id>.wav (속도·음량 맞춤), project.json 의 scene.audio / duration 채움.
"""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from .common import FactoryError, env_key, load_json, need, probe_duration, run, save_json

FORBIDDEN = {"edge", "edge-tts", "edge_tts", "msedge"}
WORKER = Path(__file__).resolve().parent / "qwen_worker.py"
SYSTEM_WORKER = Path(__file__).resolve().parent / "system_tts.ps1"


def speak_text(sc):
    return (sc.get("tts_text") or sc["text"]).strip()


def line_id(i, sc, voice):
    raw = f"{speak_text(sc)}|{voice.get('engine')}|{voice.get('speaker')}|{voice.get('speed')}"
    return f"s{i:02d}_" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:8]


def qwen_python():
    """Qwen3-TTS 가 설치된 파이썬 찾기."""
    if os.environ.get("QWEN_PYTHON"):
        return os.environ["QWEN_PYTHON"]
    if platform.system() == "Windows":
        for p in (r"C:\pinokio\api\Qwen3-TTS-Pinokio\app\venv\Scripts\python.exe",):
            if Path(p).exists():
                return p
    try:  # 지금 파이썬에 qwen_tts 가 있으면 그대로 (GitHub Actions)
        import importlib.util
        if importlib.util.find_spec("qwen_tts"):
            return sys.executable
    except Exception:
        pass
    raise FactoryError("Qwen3-TTS 파이썬을 찾지 못했습니다 (Pinokio Qwen3-TTS 설치 확인).")


def qwen_env():
    env = dict(os.environ)
    if platform.system() == "Windows" and "HF_HOME" not in env:
        hf = Path(r"C:\pinokio\cache\HF_HOME")
        if hf.exists():
            env["HF_HOME"] = str(hf)
        elif hf.is_symlink() or os.path.lexists(hf):
            raise FactoryError("Qwen3-TTS 모델 폴더(HF_HOME)가 D: 드라이브(USB)에 있는데 연결되어 있지 않습니다. "
                               "USB를 꽂거나 settings.json 의 tts.hf_home 을 C: 폴더로 바꿔 주세요.")
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_qwen(lines, out_dir: Path, voice):
    job = {"out_dir": str(out_dir / "_raw"), "speaker": voice.get("speaker", "sohee"),
           "size": voice.get("size", "0.6B"), "qc": voice.get("qc", True), "attempts": voice.get("attempts", 6),
           "readonly_cpu": voice.get("readonly_cpu", False), "lines": lines}
    jf = out_dir / "_qwen_job.json"
    jf.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    env = qwen_env()

    # Pinokio 배포본은 패키지를 venv 옆의 app/qwen_tts 에 둔다.
    app_dir = Path(qwen_python()).resolve().parents[2]
    if (app_dir / "qwen_tts" / "__init__.py").is_file():
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(app_dir), env.get("PYTHONPATH")]))
    if voice.get("hf_home"):
        env["HF_HOME"] = voice["hf_home"]
    print(f"  Qwen3-TTS ({job['speaker']}) {len(lines)}줄 생성 중... (CPU라 몇 분 걸립니다)", flush=True)
    p = subprocess.run([qwen_python(), str(WORKER), str(jf)], env=env, text=True, encoding="utf-8", errors="replace")
    rep_f = out_dir / "_raw" / "report.json"
    if not rep_f.exists():
        raise FactoryError(f"Qwen3-TTS 실행 실패 (코드 {p.returncode})")
    return load_json(rep_f)


def run_elevenlabs(lines, out_dir: Path, voice, settings):
    if not settings.get("tts", {}).get("allow_paid"):
        raise FactoryError("ElevenLabs 는 크레딧을 씁니다. settings.json 에서 tts.allow_paid 를 true 로 바꾼 뒤에만 사용합니다.")
    key = env_key("ELEVENLABS_API_KEY")
    if not key:
        raise FactoryError("ELEVENLABS_API_KEY 가 없습니다.")
    import urllib.request
    vid = voice.get("elevenlabs_voice_id")
    if not vid:
        raise FactoryError("settings.json 에 tts.elevenlabs_voice_id 를 넣어 주세요.")
    raw = out_dir / "_raw"
    raw.mkdir(parents=True, exist_ok=True)
    rep = {"lines": {}, "failed": []}
    for ln in lines:
        body = json.dumps({"text": ln["text"], "model_id": voice.get("elevenlabs_model", "eleven_multilingual_v2")}).encode()
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128",
                                     data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
        mp3 = raw / f"{ln['id']}.mp3"
        with urllib.request.urlopen(req, timeout=120) as r:
            mp3.write_bytes(r.read())
        wav = raw / f"{ln['id']}.wav"
        run([need("ffmpeg"), "-y", "-i", mp3, "-ar", "24000", "-ac", "1", wav])
        rep["lines"][ln["id"]] = {"text": ln["text"], "ok": True, "dur": probe_duration(wav), "why": "elevenlabs"}
    return rep


def run_system(lines, out_dir: Path, voice):
    """Use the locally installed, free Korean Windows speech voice."""
    if platform.system() != "Windows":
        raise FactoryError("Windows Korean system voice is available only on Windows")
    raw = out_dir / "_raw"
    raw.mkdir(parents=True, exist_ok=True)
    jf = out_dir / "_system_job.json"
    jf.write_text(json.dumps({"out_dir": str(raw), "lines": lines}, ensure_ascii=False), encoding="utf-8")
    p = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(SYSTEM_WORKER), str(jf)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise FactoryError("Windows Korean voice failed: " + (p.stderr or p.stdout)[-500:])
    rep = {"lines": {}, "failed": []}
    for ln in lines:
        wav = raw / f"{ln['id']}.wav"
        duration = probe_duration(wav)
        if not duration or duration < 0.2 or duration > 30:
            raise FactoryError(f"System voice duration failed: {ln['id']}")
        rep["lines"][ln["id"]] = {"text": ln["text"], "ok": True, "dur": duration, "why": "길이만 확인"}
    return rep


def second_listen(report, adir: Path, voice):
    """Qwen 쪽에 whisper 가 없어 길이만 본 줄은 공장 파이썬의 whisper 로 다시 듣는다."""
    todo = [(lid, i) for lid, i in report.get("lines", {}).items() if i.get("why") == "길이만 확인"]
    if not todo:
        return report
    import importlib.util
    if not importlib.util.find_spec("faster_whisper"):
        print("  [알림] whisper 가 없어 발음 검사는 건너뜁니다 (길이 검사만 통과)")
        return report
    jf = adir / "_asr_job.json"
    out = adir / "_asr_out.json"
    jf.write_text(json.dumps({"out": str(out), "items": [{"id": lid, "wav": str(adir / "_raw" / f"{lid}.wav"),
                                                           "text": i["text"]} for lid, i in todo]}, ensure_ascii=False),
                  encoding="utf-8")
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "asr_check.py"), str(jf)])
    if out.exists():
        for lid, r in load_json(out).items():
            info = report["lines"][lid]
            info.update(r)
            ok = r["match"] >= 0.75
            info["ok"], info["why"] = ok, ("ok" if ok else "발음 불일치")
    return report


def finish_line(src: Path, dst: Path, speed: float):
    """속도(음정 유지) + 음량 고르게 + 48k 스테레오."""
    af = []
    if abs(speed - 1.0) > 0.01:
        af.append(f"atempo={speed:.3f}")
    af += ["highpass=f=70", "acompressor=threshold=-20dB:ratio=3:attack=5:release=80",
           "loudnorm=I=-15:TP=-1.5:LRA=7", "aresample=48000"]
    run([need("ffmpeg"), "-y", "-i", src, "-af", ",".join(af), "-ac", "2", "-c:a", "pcm_s16le", dst])


def make_voice(project, pdir: Path, settings):
    voice = {**settings.get("tts", {}), **project.get("voice", {})}
    engine = str(voice.get("engine", "system")).lower()
    if engine in FORBIDDEN:
        raise FactoryError("Edge TTS 는 사용 금지입니다.")
    voice["engine"] = engine
    speed = float(voice.get("speed", 1.12))
    adir = pdir / "audio"
    adir.mkdir(exist_ok=True)
    todo, ids = [], []
    for i, sc in enumerate(project["scenes"], 1):
        lid = line_id(i, sc, voice)
        ids.append(lid)
        if not (adir / f"{lid}.wav").exists():
            todo.append({"id": lid, "text": speak_text(sc)})
    report = {"lines": {}, "failed": []}
    if todo:
        if engine == "qwen":
            report = run_qwen(todo, adir, voice)
        elif engine == "system":
            report = run_system(todo, adir, voice)
        elif engine == "elevenlabs":
            report = run_elevenlabs(todo, adir, voice, settings)
        else:
            raise FactoryError(f"알 수 없는 음성 엔진: {engine}")
        report = second_listen(report, adir, voice)
        bad = []
        for lid, info in report["lines"].items():
            # 듣기 검사: 끝까지 맞지 않거나(0.6 미만) 길이가 이상하면 이 영상은 만들지 않는다
            if not info.get("ok") and (info.get("match", 0) < 0.7 or info.get("why") == "길이 이상"):
                bad.append(f"{info['text']} → 들린 말: {info.get('heard', '?')}")
        if bad:
            raise FactoryError("음성 듣기 검사 불합격 (영상 만들지 않음):\n  " + "\n  ".join(bad))
        for t in todo:
            finish_line(adir / "_raw" / f"{t['id']}.wav", adir / f"{t['id']}.wav", speed)
    for i, (sc, lid) in enumerate(zip(project["scenes"], ids), 1):
        sc["audio"] = f"audio/{lid}.wav"
        sc["duration"] = round(probe_duration(adir / f"{lid}.wav"), 3)
        if lid in report.get("lines", {}):
            sc["tts_check"] = {k: report["lines"][lid].get(k) for k in ("heard", "match", "why", "attempt")}
    project["voice_used"] = {"engine": engine, "speaker": voice.get("speaker"), "speed": speed}
    return project
