"""Measure a public short's visual grammar without reusing its footage or script."""
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

from .common import FactoryError, ROOT, WORK, need, probe_duration, probe_size

REFERENCE_HOSTS = ("youtube.com", "youtu.be", "tiktok.com", "instagram.com",
                   "facebook.com", "fb.watch", "threads.net", "x.com", "twitter.com",
                   "douyin.com", "xiaohongshu.com", "bilibili.com", "vimeo.com")


def _public_url(value):
    url = urlsplit(value)
    host = (url.hostname or "").lower()
    if (url.scheme != "https" or not host or url.username or url.password or
            not any(host == allowed or host.endswith("." + allowed) for allowed in REFERENCE_HOSTS)):
        raise FactoryError("A supported public video-platform HTTPS URL is required")
    return value


def _metadata(url):
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True,
                           "noplaylist": True, "socket_timeout": 20}) as ydl:
        info = ydl.extract_info(url, download=False)
    return {"title": info.get("title"), "creator": info.get("uploader") or info.get("channel"),
            "upload_date": info.get("upload_date"), "view_count": info.get("view_count"),
            "duration_seconds": info.get("duration"), "webpage_url": info.get("webpage_url") or url}


def _download_for_analysis(url, folder):
    import yt_dlp
    template = str(folder / "reference.%(ext)s")
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noplaylist": True,
                           "socket_timeout": 20, "format": "worst[height<=480]/best[height<=480]/worst",
                           "outtmpl": template, "overwrites": True,
                           "max_filesize": 200_000_000}) as ydl:
        ydl.download([url])
    media = next((p for p in folder.glob("reference.*") if p.suffix.lower() in {".mp4", ".webm", ".mkv"}), None)
    if not media:
        raise FactoryError("The reference could not be downloaded for temporary analysis")
    if media.stat().st_size > 200_000_000:
        raise FactoryError("Reference exceeds the 200 MB analysis limit")
    return media


def _cuts(media, duration):
    cmd = [need("ffmpeg"), "-hide_banner", "-i", str(media), "-vf",
           r"select=gt(scene\,0.28),showinfo", "-an", "-f", "null", "-"]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise FactoryError("Cut analysis failed: " + p.stderr[-300:])
    return sorted(set(round(float(x), 2) for x in re.findall(r"pts_time:([\d.]+)", p.stderr)
                      if 0 < float(x) < duration))


def _frames(media, folder, duration):
    step = max(2, int(round(duration / 30)))
    out = folder / "frame_%03d.jpg"
    p = subprocess.run([need("ffmpeg"), "-hide_banner", "-y", "-i", str(media), "-vf",
                        f"fps=1/{step},scale=540:-2", "-q:v", "4", str(out)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise FactoryError("Reference frame sampling failed: " + p.stderr[-300:])
    return sorted(folder.glob("frame_*.jpg"))[:35]


def _palette(frames):
    from PIL import Image
    colors = Counter()
    for path in frames:
        with Image.open(path) as sample:
            quantized = sample.convert("RGB").resize((60, 100)).quantize(colors=8).convert("RGB")
            for count, rgb in quantized.getcolors(6000) or []:
                if 15 < max(rgb) and min(rgb) < 240:
                    rounded = tuple(int(round(x / 32) * 32) for x in rgb)
                    colors[rounded] += count
    return ["#" + "".join(f"{min(x, 255):02X}" for x in rgb) for rgb, _ in colors.most_common(5)]


def _caption_metrics(frames):
    """Estimate recurring caption band and text-box height, not transcription."""
    vendor = ROOT / "vendor"
    if vendor.is_dir() and str(vendor) not in sys.path:
        sys.path.insert(0, str(vendor))
    try:
        from rapidocr import RapidOCR
    except ImportError:
        return None
    engine = RapidOCR()
    candidates = []
    for frame_no, path in enumerate(frames):
        from PIL import Image
        with Image.open(path) as image:
            width, height = image.size
        result = engine(str(path))
        if result.boxes is None:
            continue
        for box in result.boxes:
            xs, ys = [float(point[0]) for point in box], [float(point[1]) for point in box]
            cx, cy = (min(xs) + max(xs)) / (2 * width), (min(ys) + max(ys)) / (2 * height)
            bw, bh = (max(xs) - min(xs)) / width, (max(ys) - min(ys)) / height
            if 0.28 <= cy <= 0.88 and 0.08 <= bw and 0.012 <= bh <= 0.14:
                candidates.append((frame_no, cx, cy, bh, int(cy / 0.06)))
    if not candidates:
        return None
    bands = Counter(item[4] for item in candidates)
    band, _ = bands.most_common(1)[0]
    selected = [item for item in candidates if item[4] == band]
    seen = len({item[0] for item in selected})
    if seen < max(2, len(frames) // 6):
        return None
    return {"center_x_ratio": round(median(item[1] for item in selected), 3),
            "center_y_ratio": round(median(item[2] for item in selected), 3),
            "text_box_height_ratio": round(median(item[3] for item in selected), 3),
            "frames_with_band": seen, "frames_sampled": len(frames),
            "method": "RapidOCR recurring text-box estimate; visually verify before using as a template"}


def _loudness(media):
    p = subprocess.run([need("ffmpeg"), "-hide_banner", "-i", str(media), "-af", "ebur128",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    values = re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr)
    return float(values[-1]) if values else None


def _measure(media, folder):
    duration = probe_duration(media)
    if not 0 < duration <= 180:
        raise FactoryError("Reference must be a short video of at most 180 seconds")
    width, height = probe_size(media)
    cuts = _cuts(media, duration)
    frames = _frames(media, folder, duration)
    captions = _caption_metrics(frames)
    spans = [b - a for a, b in zip([0.0] + cuts, cuts + [duration])]
    return {"duration_seconds": round(duration, 2), "frame_size": [width, height],
            "cut_count": len(cuts), "cuts_seconds": cuts,
            "average_scene_seconds": round(sum(spans) / len(spans), 2),
            "hook_first_cut_seconds": cuts[0] if cuts else None,
            "palette_approx": _palette(frames), "audio_lufs": _loudness(media),
            "caption_position": ({k: captions[k] for k in ("center_x_ratio", "center_y_ratio")}
                                 if captions else None),
            "caption_font_ratio": captions["text_box_height_ratio"] if captions else None,
            "caption_detection": captions,
            "measurement_limits": ["Scene cuts are FFmpeg threshold estimates; review punch-ins and dissolves manually.",
                                   "Palette is sampled and quantized, not a brand color specification.",
                                   "Caption geometry is an OCR text-box estimate and requires visual review; it is not exact font size.",
                                   "Integrated audio loudness does not separate speech from music."]}


def analyze(url, local_video=None):
    url = _public_url(url)
    report = {"reference_url": url, "status": "unmeasured", "metadata": None,
              "measurements": None, "errors": [],
              "reuse_policy": "Analysis only; source footage, voice, captions and scripts are excluded from output."}
    try:
        report["metadata"] = _metadata(url)
    except Exception as exc:
        report["errors"].append("metadata: " + str(exc)[:240])
    media = Path(local_video).resolve() if local_video else None
    if media and (not media.is_file() or media.suffix.lower() not in {".mp4", ".mov", ".webm"}):
        raise FactoryError("Local reference video must be MP4, MOV or WebM")
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ref_analysis_", dir=WORK) as tmp:
        folder = Path(tmp)
        if not media:
            duration = (report["metadata"] or {}).get("duration_seconds")
            if duration and duration > 180:
                raise FactoryError("Reference is longer than 180 seconds")
            try:
                media = _download_for_analysis(url, folder)
            except Exception as exc:
                report["errors"].append("video: " + str(exc)[:240])
        if media:
            report["measurements"] = _measure(media, folder)
            report["status"] = "measured"
    return report


def measure_local(local_video):
    media = Path(local_video).resolve()
    if not media.is_file() or media.suffix.lower() not in {".mp4", ".mov", ".webm"}:
        raise FactoryError("Output video must be a local MP4, MOV or WebM file")
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="output_analysis_", dir=WORK) as tmp:
        return {"reference_url": None, "status": "measured",
                "measurements": _measure(media, Path(tmp))}


def compare(reference_report, output_report):
    a, b = reference_report.get("measurements"), output_report.get("measurements")
    if not a or not b:
        raise FactoryError("Both reference and output need measured video reports")
    a_caption, b_caption = a.get("caption_position") or {}, b.get("caption_position") or {}
    return {"duration_difference_seconds": round(b["duration_seconds"] - a["duration_seconds"], 2),
            "average_scene_difference_seconds": round(b["average_scene_seconds"] - a["average_scene_seconds"], 2),
            "cut_count_difference": b["cut_count"] - a["cut_count"],
            "audio_lufs_difference": (round(b["audio_lufs"] - a["audio_lufs"], 1)
                                      if a["audio_lufs"] is not None and b["audio_lufs"] is not None else None),
            "reference_palette": a["palette_approx"], "output_palette": b["palette_approx"],
            "caption_center_y_difference_ratio": (round(b_caption["center_y_ratio"] - a_caption["center_y_ratio"], 3)
                                                  if "center_y_ratio" in a_caption and "center_y_ratio" in b_caption else None),
            "caption_box_height_difference_ratio": (round(b["caption_font_ratio"] - a["caption_font_ratio"], 3)
                                                    if a.get("caption_font_ratio") and b.get("caption_font_ratio") else None),
            "limits": "OCR caption geometry is approximate; animation, font identity and narration context require manual comparison."}
