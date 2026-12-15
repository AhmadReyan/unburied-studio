"""Local motion inside a still ("warps") for the cel-shorts pipeline. Pure Python: shared by the Blender builder
(build_parallax_v3_ep05.build_relief) and the numpy previewer (preview_warps.py), so both move the same way.

A warp moves the picture only inside a soft ellipse. In cel_shots.json, per shot:

  "warps": [
    {"kind": "rotate", "center": [0.42, 0.30], "radius": [0.16, 0.10], "pivot": [0.44, 0.38],
     "amp": 3.0, "period": 40, "phase": 0.0},                       # head nods +-3 degrees, one cycle per 40 frames
    {"kind": "shift", "center": [0.6, 0.5], "radius": [0.1, 0.12], "dir": [0, -1],
     "keys": [[700, 0], [712, 14], [720, 10]]},                      # arm lifts 14 px then settles at 10 px
    {"kind": "scale", "center": [0.4, 0.5], "radius": [0.2, 0.15], "pivot": [0.4, 0.6], "amp": 0.012, "period": 55},
    {"kind": "wobble", "center": [0.5, 0.15], "radius": [0.5, 0.2], "amp": 9, "scale": 5, "speed": 0.5}
  ]

u, v are picture coordinates 0..1 with v from the TOP. `radius` is the ellipse half-size in the same units; `inner`
(default 0.5) is the part of the radius that moves fully, the rest fades to no movement.
  rotate: value in degrees, positive = clockwise on screen, about `pivot` (a joint: neck, shoulder, tail root).
  shift:  value in pixels (of the 1080-wide picture) along `dir` [x, y], y positive = down.
  scale:  value is a fraction (0.015 = 1.5 % bigger) about `pivot` (breathing: pivot at the hips or feet).
  wobble: drifting noise, `amp` px, `scale` noise cells across the width, `speed` drift per second (steam, smoke, grass).
Value over time = keys (smooth between [frame, value] pairs, held outside them; frames are global) + amp * sin(2*pi*(f - f0)/period + phase).
`from` / `to` (global frames) switch a warp off outside that window (use them around a pose swap).
"""
from __future__ import annotations

import math

KINDS = ("rotate", "shift", "scale", "wobble")


def warp_value(w: dict, f: int, f0: int) -> float:
    if f < int(w.get("from", -10**9)) or f > int(w.get("to", 10**9)):
        return 0.0
    val = 0.0
    keys = w.get("keys")
    if keys:
        ks = sorted((int(a), float(b)) for a, b in keys)
        if f <= ks[0][0]:
            val = ks[0][1]
        elif f >= ks[-1][0]:
            val = ks[-1][1]
        else:
            for (fa, va), (fb, vb) in zip(ks, ks[1:]):
                if fa <= f <= fb:
                    t = (f - fa) / max(1, fb - fa)
                    t = t * t * (3.0 - 2.0 * t)
                    val = va + (vb - va) * t
                    break
    if w.get("period"):
        val += float(w.get("amp", 0.0)) * math.sin(2.0 * math.pi * (f - f0) / float(w["period"]) + float(w.get("phase", 0.0)))
    elif not keys:
        val = float(w.get("amp", 0.0))
    return val


def check_warps(warps: list, sid: str) -> list[str]:
    out = []
    for i, w in enumerate(warps):
        k = w.get("kind")
        if k not in KINDS:
            out.append(f"shot {sid}: warp {i} kind '{k}' (use one of {KINDS})")
            continue
        for key in ("center", "radius"):
            if key not in w:
                out.append(f"shot {sid}: warp {i} needs '{key}'")
        if k in ("rotate", "scale") and "pivot" not in w:
            out.append(f"shot {sid}: warp {i} ({k}) needs 'pivot'")
        if k == "shift" and "dir" not in w:
            out.append(f"shot {sid}: warp {i} (shift) needs 'dir'")
        peak = abs(float(w.get("amp", 0.0))) + max([abs(float(b)) for _, b in w.get("keys", [])] or [0.0])
        lim = {"rotate": 14.0, "shift": 60.0, "scale": 0.08, "wobble": 30.0}[k]
        if peak > lim:
            out.append(f"shot {sid}: warp {i} ({k}) peak {peak:g} is over {lim:g}: it will smear the background")
    return out
