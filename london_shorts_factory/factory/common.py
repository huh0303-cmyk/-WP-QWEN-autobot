# -*- coding: utf-8 -*-
"""런던 AI 쇼츠 공장 공용 함수 (Windows PC / GitHub Actions(Linux) 공용)."""
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # 런던AI쇼츠공장/
DATA = ROOT / "data"
WORK = ROOT / "작업"            # 영상 1편 = 폴더 1개
READY = ROOT / "업로드대기"      # 완성본 + 업로드 문구 (업로드는 사람이 결정)
SFX = ROOT / "sfx"
BGM = ROOT / "bgm"
FONTS = ROOT / "fonts"

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


class FactoryError(RuntimeError):
    """품질·설정 문제로 멈춰야 할 때. 반쯤 된 영상은 업로드대기로 가지 않는다."""


def env_key(*names):
    """환경변수 → 공장 루트 .env 순서로 키를 찾는다. 값은 절대 출력하지 않는다."""
    for n in names:
        if os.environ.get(n):
            return os.environ[n].strip()
    envf = ROOT / ".env"
    if envf.exists():
        for line in envf.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            for n in names:
                if line.startswith(n + "="):
                    v = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if v:
                        return v
    return None


def need(binary: str) -> str:
    path = shutil.which(binary)
    if not path:
        raise FactoryError(f"'{binary}' 프로그램을 찾을 수 없습니다 (ffmpeg 설치 확인).")
    return path


def run(cmd, cwd=None):
    res = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8",
                         errors="replace", cwd=cwd)
    if res.returncode != 0:
        tail = "\n".join((res.stderr or res.stdout or "").splitlines()[-25:])
        raise FactoryError(f"명령 실패: {' '.join(map(str, cmd[:6]))} ...\n{tail}")
    return res


def probe_duration(path) -> float:
    res = run([need("ffprobe"), "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", str(path)])
    try:
        return float(res.stdout.strip())
    except ValueError:
        return 0.0


def probe_size(path):
    res = run([need("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=width,height", "-of", "csv=p=0:s=x", str(path)])
    try:
        w, h = res.stdout.strip().split("x")[:2]
        return int(w), int(h)
    except Exception:
        return 0, 0


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def font(kind="title") -> str:
    """kind: title(굵은 제목) / body(자막)."""
    sysname = platform.system()
    title = [FONTS / "BlackHanSans-Regular.ttf", FONTS / "BlackHanSans.ttf"]
    body = [FONTS / "Pretendard-ExtraBold.otf", FONTS / "NotoSansKR-Bold.ttf", FONTS / "NotoSansKR.ttf"]
    if sysname == "Windows":
        windir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        body += [windir / "malgunbd.ttf", windir / "malgun.ttf"]
    else:
        body += [Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
                 Path("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf")]
    if kind == "en":
        for c in [FONTS / "Poppins-Bold.ttf", FONTS / "Poppins-SemiBold.ttf"]:
            if Path(c).exists():
                return str(c)
    order = (title + body) if kind == "title" else body
    for c in order:
        if Path(c).exists():
            return str(c)
    raise FactoryError("한글 폰트를 찾지 못했습니다. fonts 폴더에 BlackHanSans-Regular.ttf / NotoSansKR-Bold.ttf 를 넣어 주세요.")
