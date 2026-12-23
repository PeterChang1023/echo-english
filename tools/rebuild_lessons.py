#!/usr/bin/env python3
"""Re-synthesize lessons from the text already in their data.json.

    .venv/bin/python tools/rebuild_lessons.py gd-07-qa-member-refuses gd-06-qa-your-role ...

Use it after editing a lesson's "text" by hand (e.g. adding " / " breaths, "? / ! " Mock Speak lines or "~ " outline points).
Lessons are rebuilt in the order given; the index lists the most recently built first.
Runs on the Mac (needs edge-tts network access and afconvert/afinfo).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402


def main():
    ids = sys.argv[1:]
    if not ids:
        raise SystemExit(__doc__)
    for lesson_id in ids:
        d = json.loads((server.LESSONS / lesson_id / "data.json").read_text(encoding="utf-8"))
        server.generate({"id": lesson_id, "title": d["title"], "text": d["text"], "voice": d["voice"], "category": d.get("category")})
        new = json.loads((server.LESSONS / lesson_id / "data.json").read_text(encoding="utf-8"))
        n = sum(len(it.get("segments", [])) for it in new["items"])
        print(f"{lesson_id}: {new['duration']}s, {n} segments")


if __name__ == "__main__":
    main()
