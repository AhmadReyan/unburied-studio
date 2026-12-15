"""Lint a shot list against the camera rules: shotlist_lint.py <episode_dir> [--dark set1,set2] [--no-blender]

Reads <ep>/shotlist.md (header + rows), <ep>/shots.json (frame timing, made by shotlist_timing.py), <ep>/captions/voice.json
and <ep>/cues.md, then prints PASS/FAIL per rule and exits 1 if any rule fails:
  R1  every explicit move row (dolly|pan|push|cont together with @ or >) carries `land +N` or `thru`
      (rows in a --dark set are exempt)
  R2  each `land +N` lands within +-1 frame of a word start (row start_frame + N)
  R3  hard cuts <= 13 (a hard cut = a row after the first that is neither `cont` nor `xfade`)
  R4  `xfade` rows <= 4
  R5  average shot length 3.5-4.5 s
  R6  the header (text above the table) states the first/last frame rhyme (the word "rhyme")
  R7  every row's set exists in studio/sets/<set>.blend (or is "room")
  R8  every prop named exists in studio/props/<name>.blend and has objects <name>__<variant>* for a named variant
      (a tiny `blender -b` run lists the object names; --no-blender only checks that the .blend file exists)
  R9  every row with characters has an acting entry
  R10 every file in cues.md exists under studio/assets/sfx (music:* cues are skipped)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
COLS = ["id", "words", "set", "camera", "character", "acting", "prop", "sound"]
MOVE = re.compile(r"\b(dolly|pan|push|cont)\b", re.I)
LAND = re.compile(r"\bland\s*\+?(\d+)", re.I)
XFADE = re.compile(r"\bxfade\s+\d+", re.I)

LIST_PY = """import bpy, json, sys
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]
out = {}
for n in json.loads(a[0]):
    try:
        with bpy.data.libraries.load(str(Path(a[1]) / (n + '.blend'))) as (s, d):
            out[n] = list(s.objects)
    except Exception:
        out[n] = []
Path(a[2]).write_text(json.dumps(out))
"""


def plain(cam: str) -> str:
    """Camera text without (reason) notes and quoted strings."""
    return re.sub(r'"[^"]*"', " ", re.sub(r"\([^)]*\)", " ", cam or ""))


def rows_of(md: str) -> list[dict]:
    out = []
    for line in md.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or cells[0].lower() == "id" or set(cells[0]) <= {"-", ":"}:
            continue
        out.append(dict(zip(COLS, cells + [""] * (len(COLS) - len(cells)))))
    return out


def prop_refs(prop: str) -> list[tuple[str, str | None]]:
    text = re.sub(r'callout\s+"[^"]*"[^;]*', " ", prop or "")
    out = []
    for part in text.split(";"):
        part = part.strip()
        if not part or part == "-":
            continue
        head = re.split(r"[@*\s]", part, maxsplit=1)[0]
        name, _, variant = head.partition(":")
        if name:
            out.append((name.lower(), variant.lower() or None))
    return out


def blend_objects(names: list[str]) -> dict[str, list[str]]:
    """Object names of each props/<name>.blend, read by one tiny `blender -b` run."""
    with tempfile.TemporaryDirectory() as td:
        py, res = Path(td) / "ls.py", Path(td) / "res.json"
        py.write_text(LIST_PY, encoding="utf-8")
        subprocess.run([BLENDER, "-b", "--python", str(py), "--", json.dumps(names), str(STUDIO / "props"), str(res)],
                       capture_output=True, check=False)
        return json.loads(res.read_text(encoding="utf-8")) if res.exists() else {}


def main() -> int:
    argv = sys.argv[1:]
    dark: set[str] = set()
    if "--dark" in argv:
        i = argv.index("--dark")
        dark = {x.strip().lower() for x in argv[i + 1].split(",") if x.strip()}
        del argv[i:i + 2]
    no_blender = "--no-blender" in argv
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    ep = Path(args[0]).resolve()
    md = (ep / "shotlist.md").read_text(encoding="utf-8") if (ep / "shotlist.md").exists() else ""
    header = re.split(r"^\|\s*id\b", md, maxsplit=1, flags=re.I | re.M)[0]
    shots = json.loads((ep / "shots.json").read_text(encoding="utf-8"))["shots"] if (ep / "shots.json").exists() else []
    rows = shots or rows_of(md)
    vp = ep / "captions" / "voice.json"
    voice = json.loads(vp.read_text(encoding="utf-8")) if vp.exists() else {"words": [], "total_frames": 0}
    starts = [int(w["start_frame"]) for w in voice["words"]]
    results: list[tuple[str, bool, list[str]]] = []

    def rule(name: str, bad: list[str], note: str = "") -> None:
        results.append((name, not bad, ([note] if note and not bad else []) + bad))

    if not rows:
        rule("R0 shots.json / shotlist.md rows present", ["no rows found (run shotlist_timing.py first)"])
    # R1 / R2
    bad1, bad2 = [], []
    for r in rows:
        cam = plain(r["camera"])
        explicit = MOVE.search(cam) and ("@" in cam or ">" in cam)
        land = LAND.search(cam)
        if explicit and r["set"].lower() not in dark and not land and not re.search(r"\bthru\b", cam, re.I):
            bad1.append(f"row {r['id']}: explicit move without `land +N` or `thru`")
        if land:
            if "start_frame" not in r:
                bad2.append(f"row {r['id']}: no start_frame (run shotlist_timing.py)")
                continue
            f = int(r["start_frame"]) + int(land.group(1))
            near = min(starts, key=lambda s: abs(s - f)) if starts else None
            if near is None or abs(near - f) > 1:
                bad2.append(f"row {r['id']}: land +{land.group(1)} = frame {f}, nearest word start {near}")
    rule("R1 explicit moves carry land/thru", bad1)
    rule("R2 land +N within +-1 f of a word start", bad2)
    # R3 / R4
    hard = [r["id"] for k, r in enumerate(rows)
            if k > 0 and not re.search(r"\bcont\b", plain(r["camera"]), re.I) and not XFADE.search(r["camera"] or "")]
    rule("R3 hard cuts <= 13", [f"{len(hard)} hard cuts: {', '.join(hard)}"] if len(hard) > 13 else [], f"{len(hard)} hard cuts")
    xf = [r["id"] for r in rows if XFADE.search(plain(r["camera"]))]
    rule("R4 xfade <= 4", [f"{len(xf)} xfades: {', '.join(xf)}"] if len(xf) > 4 else [], f"{len(xf)} xfades")
    total = int(voice.get("total_frames") or (rows[-1].get("end_frame", 0) if rows else 0))
    avg = total / len(rows) / 30 if rows else 0.0
    rule("R5 average shot 3.5-4.5 s", [] if 3.5 <= avg <= 4.5 else [f"average {avg:.2f} s over {len(rows)} shots"], f"average {avg:.2f} s")
    rule("R6 first/last rhyme stated in header", [] if re.search(r"rhym", header, re.I) else ["header has no `rhyme` statement"])
    # R7
    bad7 = [f"row {r['id']}: set '{r['set']}' has no sets\\{r['set']}.blend" for r in rows
            if r["set"].strip().lower() not in ("room", "") and not (STUDIO / "sets" / f"{r['set'].strip()}.blend").exists()]
    rule("R7 sets exist", bad7)
    # R8
    refs = {(n, v): r["id"] for r in rows for n, v in prop_refs(r.get("prop", ""))}
    bad8 = []
    names = sorted({n for n, _ in refs if (STUDIO / "props" / f"{n}.blend").exists()})
    listing = {} if no_blender or not names else blend_objects(names)
    for (n, v), rid in sorted(refs.items(), key=lambda kv: kv[1]):
        if not (STUDIO / "props" / f"{n}.blend").exists():
            bad8.append(f"row {rid}: props\\{n}.blend missing")
        elif v and not no_blender:
            objs = listing.get(n, [])
            if not any(re.sub(r"\.\d+$", "", o).startswith(f"{n}__{v}") for o in objs):
                bad8.append(f"row {rid}: variant '{v}' has no {n}__{v}* object in {n}.blend")
    rule("R8 props and variants exist" + (" (file check only)" if no_blender else ""), bad8)
    # R9
    bad9 = [f"row {r['id']}: characters but no acting entry" for r in rows
            if (r.get("character") or "").strip() not in ("", "-") and (r.get("acting") or "").strip() in ("", "-")]
    rule("R9 acting entry per character row", bad9)
    # R10
    bad10, cues = [], ep / "cues.md"
    if cues.exists():
        have = {p.name for p in (STUDIO / "assets" / "sfx").rglob("*") if p.is_file()}
        for line in cues.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
            if len(cells) >= 2 and cells[0].isdigit() and not cells[1].startswith("music:") and cells[1] not in have:
                bad10.append(f"cue frame {cells[0]}: {cells[1]} not under assets\\sfx")
    else:
        bad10.append("cues.md missing")
    rule("R10 cue files exist", bad10)

    for name, ok, notes in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({notes[0]})" if ok and notes else ""))
        if not ok:
            for n in notes:
                print(f"        {n}")
    failed = sum(1 for _, ok, _ in results if not ok)
    print(f"{len(results) - failed}/{len(results)} rules pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
