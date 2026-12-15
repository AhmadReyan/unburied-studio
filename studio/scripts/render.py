"""Render an episode (or only the frames that changed) with Blender Eevee, then encode picture.mp4.

  render.py <episode_dir> [--shot 07 [--shot 08]] [--frames 1248-1266] [--samples 24] [--force] [--no-encode]
            [--step 2] [--renders-dir renders_v2] [--motion-blur] [--no-raytrace]

Frames already in the renders dir are skipped unless --force, so a crashed or interrupted render resumes where it
stopped and a scoped fix re-renders only its range. Frame numbers are Blender frames (shots.json start_frame + 1).

--step N (animate on N's) is aligned per shot: each shot renders start, start+N, ... and duplicates forward only
inside the shot, so a cut is never a repeated frame. Shots with a camera move render at step 1 (with a warning).
Shots with "transition": {"type": "dissolve", "frames": N} get an N-frame cross-dissolve in the picture encode.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
MOVE_RE = re.compile(r"\b(dolly|push|pan|shake|cont|creep)", re.I)


def find_ffmpeg() -> str:
    cfg = STUDIO.parent / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / "ffmpeg.exe").exists():
            return str(Path(d) / "ffmpeg.exe")
    return "ffmpeg"


def runs(frames: list[int], step: int = 1) -> list[tuple[int, int]]:
    """Group frames into contiguous strides so each Blender launch renders a whole block (startup costs ~8 s)."""
    out: list[tuple[int, int]] = []
    for f in sorted(frames):
        if out and f == out[-1][1] + step:
            out[-1] = (out[-1][0], f)
        else:
            out.append((f, f))
    return out


def has_move(camera: str) -> bool:
    """True if the camera string describes a move. The "(comment)" tail is ignored."""
    return bool(MOVE_RE.search(camera.split("(")[0]))


def plan_frames(shots: list[dict], total: int, wanted: set[int], step: int) -> dict:
    """Pure frame planner (Blender frames, 1-based).

    Returns {"render": {frame: step_used}, "copies": {dst: src}, "warnings": [...]}.
    Within each shot (Blender frames start_frame+1 .. end_frame) step blocks start at the shot's first frame and
    duplicates only point backwards inside the same shot. Move shots use step 1. Frames outside any shot use step 1.
    """
    render: dict[int, int] = {}
    copies: dict[int, int] = {}
    warnings: list[str] = []
    covered: set[int] = set()
    for s in shots:
        a, b = int(s["start_frame"]) + 1, min(int(s["end_frame"]), total)
        st = step
        if step > 1 and has_move(s.get("camera", "")):
            st = 1
            warnings.append(f"shot {s['id']}: camera move ({s['camera'].split('(')[0].strip()}) -> rendering at step 1, not {step}")
        for f in range(a, b + 1):
            covered.add(f)
            if f not in wanted:
                continue
            src = a + ((f - a) // st) * st
            render[src] = st
            if src != f:
                copies[f] = src
    for f in sorted(wanted - covered):
        render[f] = 1
    return {"render": render, "copies": copies, "warnings": warnings}


def block_runs(render: dict[int, int]) -> list[tuple[int, int, int]]:
    """Group {frame: step} into (start, end, step) Blender launches."""
    out: list[tuple[int, int, int]] = []
    for f in sorted(render):
        st = render[f]
        if out and out[-1][2] == st and f == out[-1][1] + st:
            out[-1] = (out[-1][0], f, st)
        else:
            out.append((f, f, st))
    return out


def blend_plan(shots: list[dict], total: int) -> dict[int, tuple[int, int, float]]:
    """{output frame: (prev-shot last frame, new-shot frame, alpha of the new shot)} for dissolve transitions."""
    out: dict[int, tuple[int, int, float]] = {}
    for k, s in enumerate(shots):
        t = s.get("transition")
        if k == 0 or not t or t.get("type") != "dissolve":
            continue
        n = int(t.get("frames", 0))
        first = int(s["start_frame"]) + 1
        last_prev = first - 1  # previous shot's final frame
        n = min(n, int(s["end_frame"]) - int(s["start_frame"]))
        for i in range(n):
            f = first + i
            if f <= total:
                out[f] = (last_prev, f, (i + 1) / (n + 1))
    return out


def encode_picture(renders: Path, out: Path, total: int, shots: list[dict], ffmpeg: str) -> tuple[int, list[str]]:
    """Encode renders/frame_%05d.png to out; dissolve frames are PIL-blended into a temp sequence first."""
    blends = blend_plan(shots, total)
    src_dir, tmp = renders, None
    if blends:
        from PIL import Image
        tmp = Path(tempfile.mkdtemp(prefix="dissolve_"))
        for f in range(1, total + 1):
            dst = tmp / f"frame_{f:05d}.png"
            if f in blends:
                pa, pb, alpha = blends[f]
                ia = Image.open(renders / f"frame_{pa:05d}.png").convert("RGB")
                ib = Image.open(renders / f"frame_{pb:05d}.png").convert("RGB")
                Image.blend(ia, ib, alpha).save(dst)
            else:
                try:
                    os.link(renders / f"frame_{f:05d}.png", dst)
                except OSError:
                    shutil.copyfile(renders / f"frame_{f:05d}.png", dst)
        src_dir = tmp
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg, "-y", "-framerate", "30", "-start_number", "1", "-i", str(src_dir / "frame_%05d.png"),
           "-frames:v", str(total), "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p",
           "-r", "30", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        print(r.stderr[-1500:])
    return r.returncode, cmd


def keep_awake() -> None:
    """Stop Windows from sleeping while this process runs (no persistent power-setting change)."""
    try:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    except Exception:  # noqa: BLE001
        pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--shot", action="append", default=[])
    ap.add_argument("--frames")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-encode", action="store_true")
    ap.add_argument("--blend")
    ap.add_argument("--step", type=int, default=1, help="2 = animate on twos, aligned per shot (move shots stay at step 1)")
    ap.add_argument("--no-raytrace", action="store_true", help="disable Eevee ray-tracing (much faster, flatter glass)")
    ap.add_argument("--renders-dir", default="renders", help="output dir relative to the episode (e.g. renders_v2)")
    ap.add_argument("--motion-blur", action="store_true", help="enable Eevee motion blur (shutter 0.5, 1 step)")
    args = ap.parse_args()
    ep = Path(args.episode).resolve()
    data = json.loads((ep / "shots.json").read_text(encoding="utf-8"))
    total = int(data["total_frames"])
    blend = Path(args.blend) if args.blend else ep / "out" / "episode.blend"
    renders = ep / args.renders_dir
    renders.mkdir(parents=True, exist_ok=True)

    wanted: set[int] = set()
    if args.shot:
        for s in data["shots"]:
            if s["id"] in args.shot:
                wanted.update(range(s["start_frame"] + 1, s["end_frame"] + 1))
    if args.frames:
        a, b = (int(x) for x in args.frames.split("-"))
        wanted.update(range(a, b + 1))
    if not wanted:
        wanted = set(range(1, total + 1))
    plan = plan_frames(data["shots"], total, wanted, args.step)
    for w in plan["warnings"]:
        print("WARN", w, flush=True)
    todo = {f: st for f, st in plan["render"].items() if args.force or not (renders / f"frame_{f:05d}.png").exists()}
    expr = f"import bpy; bpy.context.scene.eevee.taa_render_samples={args.samples}"
    if args.no_raytrace:
        expr += "; bpy.context.scene.eevee.use_raytracing=False"
    if args.motion_blur:
        expr += ("; r=bpy.context.scene.render; e=bpy.context.scene.eevee"
                 "; [setattr(o,k,v) for o,k,v in ((r,'use_motion_blur',True),(r,'motion_blur_shutter',0.5),"
                 "(e,'motion_blur_steps',1)) if hasattr(o,k)]")
    print(f"{len(wanted)} frames requested, {len(todo)} to render, samples={args.samples}, step={args.step}, "
          f"raytrace={not args.no_raytrace}, motion_blur={args.motion_blur}, dir={renders.name}", flush=True)
    t0 = time.time()
    keep_awake()
    for a, b, st in block_runs(todo):
        cmd = [str(BLENDER), "-b", str(blend), "--python-expr", expr,
               "-o", str(renders / "frame_#####"), "-F", "PNG", "-s", str(a), "-e", str(b)]
        if st > 1:
            cmd += ["-j", str(st)]
        cmd += ["-a"]
        t = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        n = (b - a) // st + 1
        print(f"  frames {a}-{b} step {st}: {n} in {time.time() - t:.0f}s ({(time.time() - t) / n:.1f} s/frame) rc={r.returncode}", flush=True)
        if r.returncode:
            print(r.stdout[-1500:], r.stderr[-1500:])
            return r.returncode
    # fill skipped frames with copies of the shot-local source frame (never across a cut)
    for dst_f, src_f in plan["copies"].items():
        dst = renders / f"frame_{dst_f:05d}.png"
        src = renders / f"frame_{src_f:05d}.png"
        if src.exists() and (args.force or not dst.exists()):
            shutil.copyfile(src, dst)
    missing = [f for f in range(1, total + 1) if not (renders / f"frame_{f:05d}.png").exists()]
    print(f"render done in {time.time() - t0:.0f}s; {len(missing)} of {total} frames still missing")
    if args.no_encode:
        return 0
    if missing:
        print("not encoding: missing frames", missing[:20])
        return 1
    out = ep / "out" / "picture.mp4"
    rc, _ = encode_picture(renders, out, total, data["shots"], find_ffmpeg())
    if rc:
        return rc
    print(f"PICTURE_OK {out} ({out.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
