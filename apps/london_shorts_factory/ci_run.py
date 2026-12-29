# -*- coding: utf-8 -*-
"""GitHub Actions 에서 샘플 만들기: jobs/queue.json 의 대본들을 만들어 out 폴더로 복사."""
import json
import shutil
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factory import pipeline, writer  # noqa: E402
from factory.common import ROOT, load_json, save_json  # noqa: E402
import make  # noqa: E402


def main():
    q = load_json(sys.argv[1])
    out = Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    s = make.settings()
    summary = []
    for item in q.get("write_test", []):  # 무료 작가 시험 (영상은 안 만듦)
        try:
            sc = writer.write(item, make.catalog(), validate=pipeline.validate)
            save_json(out / f"writer_test_{item}.json", sc)
            summary.append({"writer_test": item, "ok": True, "engine": sc.get("writer")})
        except Exception as e:
            summary.append({"writer_test": item, "ok": False, "error": str(e)[:300]})
    for job in q.get("jobs", []):
        script = load_json(ROOT / "jobs" / job)
        script.setdefault("id", Path(job).stem)
        try:
            project, dest = pipeline.produce(script, s, out_root=out)
            if not project["qc"]["pass"]:
                d = out / f"불합격_{script['id']}"
                d.mkdir(exist_ok=True)
                for f in Path(dest).glob(f"{script['id']}*"):
                    if f.suffix in (".mp4", ".jpg"):
                        shutil.copy(f, d / f.name)
                shutil.copy(Path(dest) / "project.json", d / "project.json")
            summary.append({"job": job, "pass": project["qc"]["pass"], "qc": project["qc"],
                            "voice": project.get("voice_used"), "seconds": project.get("made_seconds")})
        except Exception as e:
            traceback.print_exc()
            summary.append({"job": job, "pass": False, "error": str(e)[:1500]})
    save_json(out / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
