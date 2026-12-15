"""Snap the shot list to the narration: shotlist_timing.py <episode_dir>

Reads <ep>/shotlist.md and <ep>/captions/voice.json (from voiceover.py) and writes <ep>/shots.json with
start_frame / end_frame per shot, matched by the first words of each shot. Warns about shots shorter than
45 or longer than 90 frames (house rule: 1.5-3 s, one idea per shot).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MIN_F, MAX_F = 45, 90
MOVE_RE = re.compile(r"\b(dolly|push|pan|shake|cont|creep)", re.I)
XFADE_RE = re.compile(r"\bxfade\s+(\d+)", re.I)
COLS = ["id", "words", "set", "camera", "character", "acting", "prop", "sound"]


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower())


def parse_shotlist(md: str) -> list[dict]:
    rows = []
    for line in md.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or cells[0].lower() == "id" or set(cells[0]) <= {"-", ":"}:
            continue
        row = dict(zip(COLS, cells + [""] * (len(COLS) - len(cells))))
        if row["id"]:
            rows.append(row)
    return rows


def find_start(words: list[dict], phrase: str, from_idx: int) -> int | None:
    target = [norm(w) for w in phrase.split() if norm(w)][:3]
    if not target:
        return None
    n = len(target)
    for i in range(from_idx, len(words) - n + 1):
        if [norm(words[j]["word"]) for j in range(i, i + n)] == target:
            return i
    # fall back to the first word only
    for i in range(from_idx, len(words)):
        if norm(words[i]["word"]) == target[0]:
            return i
    return None


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    ep = Path(sys.argv[1]).resolve()
    voice = json.loads((ep / "captions" / "voice.json").read_text(encoding="utf-8"))
    words = voice["words"]
    total = int(voice["total_frames"])
    rows = parse_shotlist((ep / "shotlist.md").read_text(encoding="utf-8"))
    if not rows:
        print("no shots found in shotlist.md")
        return 1
    shots, idx, problems = [], 0, []
    for r in rows:
        i = find_start(words, r["words"], idx)
        if i is None:
            problems.append(f"shot {r['id']}: words {r['words']!r} not found after word #{idx}")
            continue
        shots.append({**r, "word_index": i, "start_frame": int(words[i]["start_frame"])})
        idx = i + 1
    shots[0]["start_frame"] = 0
    for k, s in enumerate(shots):
        s["end_frame"] = shots[k + 1]["start_frame"] if k + 1 < len(shots) else total
        s["duration_frames"] = s["end_frame"] - s["start_frame"]
        s["seconds"] = round(s["duration_frames"] / 30, 2)
        m = XFADE_RE.search(s["camera"])  # "xfade N" = N-frame dissolve at this shot's start (token stays in camera)
        if m:
            s["transition"] = {"type": "dissolve", "frames": int(m.group(1))}
        if s["duration_frames"] < MIN_F:
            problems.append(f"shot {s['id']}: only {s['duration_frames']} frames (<{MIN_F}); merge it")
        if s["duration_frames"] > MAX_F:
            problems.append(f"shot {s['id']}: {s['duration_frames']} frames (>{MAX_F}); split it on a new idea")
    # step_hint: render.py --step 2 is safe on "twos" shots; "ones" shots have a camera move and render at step 1.
    hint = {"twos": [s["id"] for s in shots if not MOVE_RE.search(s["camera"].split("(")[0])],
            "ones": [s["id"] for s in shots if MOVE_RE.search(s["camera"].split("(")[0])]}
    out = {"fps": 30, "total_frames": total, "duration": voice["duration"], "step_hint": hint, "shots": shots}
    (ep / "shots.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"{len(shots)} shots, {total} frames ({voice['duration']} s) -> {ep / 'shots.json'}")
    for s in shots:
        print(f"  {s['id']:>3}  {s['start_frame']:>5}-{s['end_frame']:<5} {s['seconds']:>5}s  {s['set']:<16} {s['words'][:40]}")
    for p in problems:
        print("WARN", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
