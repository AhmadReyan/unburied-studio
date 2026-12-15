"""Fast numpy preview of the cel-shorts warps (local motion inside a still), without Blender.

  python preview_warps.py <episode> <shot_id> [--n 6] [--out strip.jpg] [--gif anim.gif] [--warps warps.json]

Writes a strip: panel 1 = the picture with every warp ellipse (yellow) and pivot (red dot) drawn on it, then --n frames
spread over the shot with the warps applied, then a difference panel (where anything moved, brightened).
--warps reads the warp list from a JSON file instead of cel_shots.json (to try a draft without editing the shot table).
Same maths as the Blender material (cel_warp.py); the camera move and depth relief are not shown, and "wobble" noise
is only an approximation of Blender's noise.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cel_warp import check_warps, warp_value  # noqa: E402

W, H = 360, 640


def smooth_mask(u, v, w):
    cu, cv = w["center"]
    ru, rv = max(1e-3, w["radius"][0]), max(1e-3, w["radius"][1])
    d = np.hypot((u - cu) / ru, (v - cv) / rv)
    inner = float(w.get("inner", 0.5))
    t = np.clip((d - inner) / max(1e-6, 1.0 - inner), 0.0, 1.0)
    return 1.0 - t * t * (3.0 - 2.0 * t)


def gate(depth, u, v, ref, tol):
    d = map_coordinates(depth, [np.clip(v, 0, 1) * depth.shape[0] - 0.5, np.clip(u, 0, 1) * depth.shape[1] - 0.5], order=1, mode="nearest")
    t = np.clip((np.abs(d - ref) - tol) / tol, 0.0, 1.0)
    return 1.0 - t * t * (3.0 - 2.0 * t)


def warp_frame(img: np.ndarray, warps: list, f: int, f0: int, f1: int, noise, depth=None) -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    u0, v0 = (xx + 0.5) / W, (yy + 0.5) / H
    su, sv = u0.copy(), v0.copy()                      # sample position (picture coords, v from the top)
    for k, w in enumerate(warps):
        m = smooth_mask(u0, v0, w)
        kind = w["kind"]
        val = warp_value(w, f, f0)
        if kind == "rotate":
            th = math.radians(val)
            qx, qy = (su - w["pivot"][0]) * 1080.0, (sv - w["pivot"][1]) * 1920.0
            rx = qx * math.cos(th) + qy * math.sin(th)
            ry = -qx * math.sin(th) + qy * math.cos(th)
            ou, ov = m * (rx - qx) / 1080.0, m * (ry - qy) / 1920.0
        elif kind == "scale":
            ou, ov = -m * val * (su - w["pivot"][0]), -m * val * (sv - w["pivot"][1])
        elif kind == "shift":
            ou, ov = -m * val * w["dir"][0] / 1080.0, -m * val * w["dir"][1] / 1920.0
        else:
            t = (f - f0) / 30.0 * float(w.get("speed", 0.4))
            nx, ny = noise[k]
            sh = int(t * 40) % H
            a = 2.0 * float(w.get("amp", 8.0))
            ou, ov = m * a * np.roll(nx, sh, axis=0) / 1080.0, m * a * np.roll(ny, sh, axis=0) / 1920.0
        if isinstance(depth, dict):
            dsel = depth[max(k_ for k_ in depth if k_ <= int(w.get("from", -1)) + 1)]
        else:
            dsel = depth
        if dsel is not None and w.get("fg", kind != "wobble"):
            depth_ = dsel
            du, dv = w.get("depth_at", w["center"])
            ref = float(depth_[min(depth_.shape[0] - 1, int(dv * depth_.shape[0])), min(depth_.shape[1] - 1, int(du * depth_.shape[1]))])
            tol = float(w.get("depth_tol", 0.10))
            g = np.maximum(gate(depth_, u0, v0, ref, tol), gate(depth_, u0 + ou, v0 + ov, ref, tol))
            ou, ov = ou * g, ov * g
        su += ou
        sv += ov
    out = np.empty_like(img)
    for c in range(3):
        out[..., c] = map_coordinates(img[..., c], [sv * H - 0.5, su * W - 0.5], order=1, mode="nearest")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    ap.add_argument("shot")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--gif", type=Path)
    ap.add_argument("--warps", type=Path)
    a = ap.parse_args()
    ep = a.episode.resolve()
    cfg = json.loads((ep / "cel_shots.json").read_text(encoding="utf-8"))
    shot = next(s for s in cfg["shots"] if str(s["id"]) == a.shot)
    warps = json.loads(a.warps.read_text(encoding="utf-8")) if a.warps else shot.get("warps", [])
    for p in check_warps(warps, a.shot):
        print("CEL_PROBLEM", p)
    f0, f1 = int(shot["start_frame"]) + 1, int(shot["end_frame"])
    poses = sorted(shot.get("poses", []), key=lambda p: p["at"])

    def picture(f: int) -> np.ndarray:
        name = shot["image"]
        for p in poses:
            if f >= int(p["at"]) - 1:
                name = p["image"]
        return np.asarray(Image.open(ep / name).convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float32)

    dpath = (ep / shot["image"]).parent / "depth" / Path(shot["image"]).name
    depth = np.asarray(Image.open(dpath)).astype(np.float64) / 65535.0 if dpath.exists() else None
    if depth is not None:                   # warps that start after a pose swap use that pose's depth map
        depth = {-10**9: depth}
        for p in poses:
            pp = (ep / p["image"]).parent / "depth" / Path(p["image"]).name
            if pp.exists():
                depth[int(p["at"])] = np.asarray(Image.open(pp)).astype(np.float64) / 65535.0
    rng = np.random.default_rng(7)
    noise = {}
    for k, w in enumerate(warps):
        if w["kind"] == "wobble":
            sig = W / max(1.0, float(w.get("scale", 6.0))) / 2.5
            pair = []
            for _ in range(2):
                g = gaussian_filter(rng.standard_normal((H, W)), sig, mode="wrap")
                pair.append(g / (np.abs(g).max() + 1e-9) * 0.5)
            noise[k] = pair

    guide = Image.fromarray(picture(f0).astype(np.uint8))
    d = ImageDraw.Draw(guide)
    for k, w in enumerate(warps):
        cu, cv = w["center"]; ru, rv = w["radius"]
        d.ellipse(((cu - ru) * W, (cv - rv) * H, (cu + ru) * W, (cv + rv) * H), outline=(255, 235, 0), width=2)
        d.text(((cu - ru) * W + 3, (cv - rv) * H + 2), f"{k}:{w['kind'][:3]}", fill=(255, 235, 0))
        if "pivot" in w:
            px, py = w["pivot"][0] * W, w["pivot"][1] * H
            d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(255, 0, 0))
    frames_idx = [round(f0 + (f1 - f0) * i / max(1, a.n - 1)) for i in range(a.n)]
    outs = [warp_frame(picture(f), warps, f, f0, f1, noise, depth) for f in frames_idx]
    still = [picture(f) for f in frames_idx]
    diff = np.zeros((H, W), np.float32)
    for o, s in zip(outs, still):
        diff = np.maximum(diff, np.abs(o - s).mean(axis=2))
    moved = float((diff > 12).mean())
    dimg = np.clip(still[0] * 0.35 + diff[..., None] * 4.0, 0, 255).astype(np.uint8)
    strip = Image.new("RGB", (W * (a.n + 2), H + 18), (15, 15, 15))
    sd = ImageDraw.Draw(strip)
    strip.paste(guide, (0, 18)); sd.text((4, 3), f"shot {a.shot}: regions", fill=(255, 235, 0))
    for i, (f, o) in enumerate(zip(frames_idx, outs)):
        strip.paste(Image.fromarray(o.astype(np.uint8)), (W * (i + 1), 18))
        sd.text((W * (i + 1) + 4, 3), f"frame {f}  " + " ".join(f"{warp_value(w, f, f0):.3g}" for w in warps if w["kind"] != "wobble"), fill=(255, 255, 255))
    strip.paste(Image.fromarray(dimg), (W * (a.n + 1), 18)); sd.text((W * (a.n + 1) + 4, 3), "what moved", fill=(255, 255, 255))
    out = a.out or (ep / "review" / f"warps_{a.shot}.jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    strip.save(out, quality=88)
    if a.gif:
        seq = [Image.fromarray(warp_frame(picture(f), warps, f, f0, f1, noise, depth).astype(np.uint8)) for f in range(f0, f1 + 1, 2)]
        seq[0].save(a.gif, save_all=True, append_images=seq[1:], duration=66, loop=0)
    print(f"WARP_PREVIEW_OK {out} warps={len(warps)} moved_area={moved * 100:.1f}% frames={f0}-{f1}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
