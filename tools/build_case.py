#!/usr/bin/env python3
"""Build a drill case: cases/<id>/source.json -> cases/<id>/case.json (+ audio.m4a).

    .venv/bin/python tools/build_case.py pacific-island          # only re-synthesizes when new sentences changed
    .venv/bin/python tools/build_case.py pacific-island --force  # always re-synthesize

Items with "from": "<lesson id>" reuse that lesson's audio (matched by text); all other
items are spoken by edge-tts into one audio.m4a for the case. Runs on the Mac (needs
edge-tts network access and afconvert/afinfo).
"""
import json
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402  (reuses parse_text/synthesize/afconvert pipeline)

CASES = ROOT / "cases"


def lesson_segments(lesson_id, cache={}):
    if lesson_id not in cache:
        data = json.loads((ROOT / "lessons" / lesson_id / "data.json").read_text(encoding="utf-8"))
        rows = []
        for it in data["items"]:
            segs = it.get("segments")
            if segs:
                rows.append((server.norm("".join(s["text"] for s in segs)), segs[0]["start"], segs[-1]["end"]))
        cache[lesson_id] = (data["version"], rows)
    return cache[lesson_id]


def reused_audio(item):
    version, rows = lesson_segments(item["from"])
    want = server.norm(item["text"])
    for text, start, end in rows:
        if text == want:
            return {"src": f"lessons/{item['from']}/audio.m4a?v={version}", "start": start, "end": end}
    raise SystemExit(f"找不到沿用句（{item['from']}）：{item['text']!r}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    if len(args) != 1:
        raise SystemExit(__doc__)
    case_id = args[0]
    folder = CASES / case_id
    src = json.loads((folder / "source.json").read_text(encoding="utf-8"))
    voice = src.get("voice", "en-US-BrianNeural")
    new_items = [it for it in src["items"] if "from" not in it]
    for it in new_items:
        if "/" in it["text"] or it["text"].lstrip().startswith(("#", ">")):
            raise SystemExit(f"句子不能含 / 或以 # > 開頭：{it['text']!r}")

    out_path = folder / "case.json"
    old = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else None
    old_times = {}
    if old and not force and old.get("voice") == voice and old.get("spoken") == [it["text"] for it in new_items] \
            and (folder / "audio.m4a").exists():
        version = old["audioVersion"]
        old_times = {it["text"]: it["audio"] for it in old["items"] if it["audio"]["src"].startswith("cases/")}
        print("新句子沒變，沿用現有音檔")
    else:
        print(f"生成 {len(new_items)} 句新音檔（{voice}）…")
        text = "\n".join(it["text"] for it in new_items)
        tmp = Path(tempfile.mkdtemp(prefix=".tmp-", dir=folder))
        try:
            data = server.build_lesson(case_id, src["title"], text, voice, tmp, "interview")
            shutil.move(str(tmp / "audio.m4a"), str(folder / "audio.m4a"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        version = data["version"]
        spoken = [it for it in data["items"] if "segments" in it]
        for it, row in zip(new_items, spoken):
            s = row["segments"]
            old_times[it["text"]] = {"start": s[0]["start"], "end": s[-1]["end"]}

    items = []
    for it in src["items"]:
        out = {k: v for k, v in it.items()}
        if "from" in it:
            out["audio"] = reused_audio(it)
        else:
            t = old_times[it["text"]]
            out["audio"] = {"src": f"cases/{case_id}/audio.m4a?v={version}", "start": t["start"], "end": t["end"]}
        items.append(out)

    now = datetime.now().isoformat(timespec="seconds")
    case = {
        "id": case_id, "title": src["title"], "voice": voice, "updated": now,
        "audioVersion": version, "spoken": [it["text"] for it in new_items],
        "brief": src["brief"], "items": items,
    }
    server.write_json(out_path, case)

    index_path = CASES / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
    index = [e for e in index if e["id"] != case_id]
    index.append({"id": case_id, "title": src["title"], "count": len(items), "updated": now})
    server.write_json(index_path, sorted(index, key=lambda e: e["id"]))
    print(f"完成：{out_path.relative_to(ROOT)}（{len(items)} 句）")


if __name__ == "__main__":
    main()
