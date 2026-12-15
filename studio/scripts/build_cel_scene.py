"""Cel-shorts scene builder (pipeline 3): many short shots of painted cartoon stills, built from a shot table.

  blender -b --python studio/scripts/build_cel_scene.py -- --episode studio/episodes/<slug> [--check]

Reads  <episode>/cel_shots.json  and  <episode>/captions/voice.json, writes  shots.json  and  out/episode.blend
(the same outputs as the other builders, so render.py / motion_check.py / compose.py work unchanged).
Format and rules: studio/docs/CEL_SHORTS_FORMAT.md. The scene code is shared with build_parallax_v3_ep05.py.

cel_shots.json
{
  "defaults": {"relief": 0.55, "flat": true, "strength": 1.0},
  "shots": [
    {"id": "01", "start_frame": 0, "end_frame": 48, "words": "A bear is carrying",
     "image": "frames/s01.png",                       # 1080x1920 still; depth in frames/depth/s01.png
     "poses": [{"image": "frames/s01b.png", "at": 30}], # optional: same shot, next pose, swapped in on frame `at`
     "move": "push", "focus": [0.50, 0.40], "strength": 1.0,   # or "cam": [[frame, u, v, lens, ox, oz], ...]
     "warps": [...],                                   # optional: parts of the picture that move (see cel_warp.py)
     "fx": null,                                       # any add_scene_fx kind (water_mist, sunbeam_dust, hotmix_steam, ...)
     "callouts": [{"text": "1943 // ITALY", "on": 10, "off": 48, "uv": [0.5, 0.85], "ref": 20}]}
  ]
}
start_frame/end_frame follow shots.json: a shot shows frames start_frame+1 .. end_frame; shots must tile 0..total_frames.
u, v are picture coordinates of what the camera looks at (0..1, v from the top).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import build_parallax_v3_ep05 as base  # noqa: E402
from build_parallax_scene import argv_after_dashes  # noqa: E402
from cel_warp import check_warps  # noqa: E402

MOVES = ("push", "pull", "pan_l", "pan_r", "tilt_up", "tilt_down", "orbit_l", "orbit_r")
DEFAULT_LIGHT = {"col": (1.0, 0.9, 0.75), "e0": 100, "e1": 100, "p0": (-0.6, -1.8, 0.8), "p1": (0.6, -1.8, 0.8)}


def preset_cam(move: str, f0: int, f1: int, focus, s: float) -> list[dict]:
    """Two camera targets for a short shot. Every preset travels AND changes parallax side, so layers separate."""
    fu, fv = float(focus[0]), float(focus[1])
    mu, mv = 0.5 + (fu - 0.5) * 0.45, 0.5 + (fv - 0.5) * 0.45          # a wider framing that still favours the focus
    w = base.wp
    if move == "push":
        return [w(f0, mu, mv, 57, -0.14 * s, 0.06 * s), w(f1, fu, fv, 57 + 15 * s, 0.14 * s, 0.0)]
    if move == "pull":
        return [w(f0, fu, fv, 57 + 15 * s, 0.14 * s, 0.0), w(f1, mu, mv, 57, -0.14 * s, 0.06 * s)]
    if move in ("pan_l", "pan_r"):
        d = -1.0 if move == "pan_l" else 1.0
        return [w(f0, fu - d * 0.11 * s, fv, 66, -d * 0.26 * s, 0.03), w(f1, fu + d * 0.11 * s, fv, 68, d * 0.26 * s, 0.0)]
    if move in ("tilt_up", "tilt_down"):
        d = -1.0 if move == "tilt_up" else 1.0
        return [w(f0, fu, fv - d * 0.10 * s, 66, -0.10 * s, -d * 0.16 * s), w(f1, fu, fv + d * 0.10 * s, 68, 0.10 * s, d * 0.16 * s)]
    if move in ("orbit_l", "orbit_r"):
        d = -1.0 if move == "orbit_l" else 1.0
        return [w(f0, fu, fv, 62, -d * 0.36 * s, 0.05), w(f1, fu, fv, 66, d * 0.36 * s, 0.0)]
    raise SystemExit(f"unknown move '{move}' (use one of {MOVES} or give \"cam\")")


def load_shots(ep: Path, total_frames: int) -> tuple[list[dict], list[str]]:
    cfg = json.loads((ep / "cel_shots.json").read_text(encoding="utf-8"))
    dflt = {"relief": 0.55, "flat": True, "strength": 1.0, **cfg.get("defaults", {})}
    shots, problems = [], []
    prev_end, prev_move, run = 0, None, 0
    for raw in cfg["shots"]:
        sid = str(raw["id"])
        a, b = int(raw["start_frame"]), int(raw["end_frame"])
        f0, f1 = a + 1, b
        if a != prev_end:
            problems.append(f"shot {sid}: starts at {a}, previous shot ended at {prev_end} (shots must tile)")
        if b - a < 24:
            problems.append(f"shot {sid}: {b - a} frames is under 0.8 s (too short to read)")
        if b - a > 105:
            problems.append(f"shot {sid}: {b - a} frames is over 3.5 s (add a pose or split it)")
        prev_end = b
        img = ep / raw["image"]
        dep = img.parent / "depth" / img.name
        for pth in [img, dep] + [ep / p["image"] for p in raw.get("poses", [])]:
            if not pth.exists():
                problems.append(f"shot {sid}: missing file {pth.relative_to(ep)}")
        move = raw.get("move", "push")
        if raw.get("cam"):
            cam = [base.wp(*c) for c in raw["cam"]]
            move = "custom"
        else:
            cam = preset_cam(move, f0, f1, raw.get("focus", (0.5, 0.45)), float(raw.get("strength", dflt["strength"])))
        run = run + 1 if move == prev_move and move != "custom" else 1
        if run > 2:
            problems.append(f"shot {sid}: third '{move}' in a row (vary the move)")
        prev_move = move
        states = []
        for p in raw.get("poses", []):
            at = int(p["at"])
            if not (f0 + 8 <= at <= f1 - 8):
                problems.append(f"shot {sid}: pose at {at} must be 8+ frames inside {f0}-{f1}")
            if p.get("order"):      # soft reveal through a map (growth, healing): at = first frame, over = length
                states.append({"image": p["image"], "order": p["order"], "f0": at, "f1": at + int(p.get("over", 30)), "soft": 0.15})
            else:                   # pose swap: the new drawing is fully on at frame `at`
                states.append({"image": p["image"], "order": None, "f0": at - 2, "f1": at, "soft": 0.05})
        problems += check_warps(raw.get("warps", []), sid)
        shots.append({
            "id": sid, "start_frame": a, "end_frame": b, "words": raw.get("words", ""),
            "keyframe": raw["image"], "depth": str(dep.relative_to(ep)).replace("\\", "/"),
            "normal": str((img.parent / "normal" / img.name).relative_to(ep)).replace("\\", "/"),
            "relief": float(raw.get("relief", dflt["relief"])), "flat": bool(raw.get("flat", dflt["flat"])),
            "states": states, "flow": raw.get("flow"), "glow": raw.get("glow"), "cam": cam, "fx": raw.get("fx"),
            "light": raw.get("light", DEFAULT_LIGHT),
            "warps": raw.get("warps", []),
            "callouts": [{**c, "uv": tuple(c["uv"])} for c in raw.get("callouts", [])],
        })
    if prev_end != total_frames:
        problems.append(f"last shot ends at {prev_end}, narration has {total_frames} frames")
    n = len(shots)
    avg = total_frames / 30.0 / max(1, n)
    pictures = n + sum(len(s["states"]) for s in shots)
    print(f"CEL_SHOTS {n} shots, {pictures} pictures, average shot {avg:.2f} s, a new picture every {total_frames / 30.0 / max(1, pictures):.2f} s")
    if total_frames / 30.0 / max(1, pictures) > 2.2:
        problems.append("fewer than one new picture every 2.2 s: add shots or poses")
    return shots, problems


def main() -> int:
    args = argv_after_dashes()
    ep = Path(args[args.index("--episode") + 1]).resolve()
    voice = json.loads((ep / "captions" / "voice.json").read_text(encoding="utf-8"))
    shots, problems = load_shots(ep, int(voice["total_frames"]))
    for p in problems:
        print("CEL_PROBLEM", p)
    if "--check" in args:
        print("CEL_CHECK_OK" if not problems else f"CEL_CHECK_FAIL {len(problems)} problems")
        return 1 if problems else 0
    if any("missing file" in p or "must tile" in p or "narration has" in p for p in problems):
        print("CEL_BUILD_STOPPED fix the problems above first")
        return 1
    base.SHOTS = shots
    sys.argv = [sys.argv[0], "--", "--episode", str(ep)]
    rc = base.main()
    print("CEL_SCENE_OK" if rc == 0 else "CEL_SCENE_ERROR")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
