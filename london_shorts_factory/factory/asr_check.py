# -*- coding: utf-8 -*-
"""듣기 검사 (faster-whisper). Qwen 가상환경에 whisper 가 없을 때 공장 파이썬에서 따로 실행.
python asr_check.py job.json  → job["out"] 에 결과 json"""
import difflib
import json
import re
import sys


def norm(s):
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def main():
    job = json.load(open(sys.argv[1], encoding="utf-8"))
    from faster_whisper import WhisperModel
    asr = WhisperModel(job.get("whisper", "small"), device="cpu", compute_type="int8")
    res = {}
    for it in job["items"]:
        segs, _ = asr.transcribe(it["wav"], language="ko", beam_size=5, vad_filter=False, condition_on_previous_text=False)
        heard = " ".join(s.text for s in segs).strip()
        r = difflib.SequenceMatcher(None, norm(it["text"]), norm(heard)).ratio()
        res[it["id"]] = {"heard": heard, "match": round(r, 3)}
    json.dump(res, open(job["out"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
