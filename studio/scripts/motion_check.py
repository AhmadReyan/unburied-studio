"""Mechanical motion QA gate for a PNG render sequence and/or an episode mp4.

Usage: motion_check.py <episode_dir> [--renders-dir renders_v2] [--video out/picture.mp4] [--frames 500-800]
Frames are 0-based (shots.json); --frames is inclusive; PNG for frame f is frame_%05d.png with f+1.
Exit 0 = MOTION_OK, 1 = MOTION_FAIL, 2 = nothing checked.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_sheets import find_bin  # noqa: E402

SIG = (54, 96)
MAX_MEAN_DIFF = 0.5


class Timeline:
    def __init__(self, shots: list[dict], total: int):
        self.total = total
        self.ids = [str(s.get("id")) for s in shots]
        self.owner: list[int | None] = [None] * total
        self.dissolve: set[int] = set()
        self.hold: set[int] = set()
        self.shake: set[int] = set()  # camera `shake +N` wobbles reverse direction, which looks like an A-B-A pop
        self.cont: set[int] = set()  # `cont` rows continue the previous camera move: their first frame is not a cut
        for i, s in enumerate(shots):
            st, en = int(s["start_frame"]), min(int(s["end_frame"]), total)
            self.owner[st:en] = [i] * (en - st)
            if re.match(r"\s*cont", s.get("camera", ""), re.I):
                self.cont.add(i)
            for m in re.finditer(r"shake\s*\+(\d+)", s.get("camera", "")):
                n = int(m.group(1))
                self.shake.update(range(st + n - 2, min(st + n + 16, en)))
            tr = s.get("transition") or {}
            if tr.get("type") == "dissolve":
                self.dissolve.update(range(st, st + int(tr.get("frames", 0))))
            tokens = s.get("camera", "").split("(", 1)[0].lower().split()  # grammar tokens only, not the (reason)
            if "hold" in tokens and not s.get("character", "").strip():
                self.hold.add(i)

    def shot(self, f: int) -> str:
        o = self.owner[f] if 0 <= f < self.total else None
        return self.ids[o] if o is not None else "?"

    def exempt(self, f: int) -> bool:
        """Identical pair (f-1, f) that is an intended dissolve or lies inside a hold shot."""
        if f in self.dissolve or f - 1 in self.dissolve:
            return True
        o = self.owner[f]
        return o is not None and o in self.hold and self.owner[f - 1] == o

    def classify(self, ident: list[int]) -> tuple[list[int], list[int]]:
        """ident: frames identical to frame f-1. Returns (unintended, cut_stalls)."""
        unintended, cuts = [], []
        for f in ident:
            if f < 1 or self.owner[f] is None or self.owner[f - 1] is None:
                continue
            if self.owner[f] != self.owner[f - 1] and self.owner[f] not in self.cont:
                cuts.append(f)
            if not self.exempt(f):
                unintended.append(f)
        return unintended, cuts

    def still_ok(self, f: int) -> bool:
        return f in self.dissolve or (self.owner[f] is not None and self.owner[f] in self.hold)


def load_shots(ep: Path) -> tuple[list[dict], int]:
    data = json.loads((ep / "shots.json").read_text(encoding="utf-8"))
    shots = data["shots"] if isinstance(data, dict) else data
    total = int(data.get("total_frames", 0) if isinstance(data, dict) else 0) or max(int(s["end_frame"]) for s in shots)
    return shots, total


def png_sig(path: Path) -> bytes:
    # full-resolution luma; a duplicated frame (the on-twos copy bug) is byte-identical, while a slow push
    # differs by a fraction of a grey level per pixel, so only exact equality counts as a duplicate
    with Image.open(path) as im:
        return im.convert("L").tobytes()


def same(x: bytes, y: bytes) -> bool:
    return x == y


def check_png(tl: Timeline, rdir: Path, a: int, b: int) -> tuple[list[int], list[int]]:
    missing, ident, prev = [], [], None
    for f in range(max(a - 1, 0), b + 1):
        p = rdir / f"frame_{f + 1:05d}.png"
        if not p.exists():
            if f >= a:
                missing.append(f)
            prev = None
            continue
        cur = png_sig(p)
        if prev is not None and f >= a and same(prev, cur):
            ident.append(f)
        prev = cur
    return missing, ident


def small_luma(path: Path) -> "np.ndarray":
    # 135x240 box-downsampled luma (portrait 1080x1920 / 8)
    with Image.open(path) as im:
        return np.asarray(im.convert("L").resize((135, 240), Image.BOX), dtype=np.float32)


def check_flicker(tl: Timeline, rdir: Path, a: int, b: int) -> list[int]:
    """Frames f where L(f) differs a lot from both neighbours but the neighbours match each other (A-B-A pop)."""
    cache: dict[int, "np.ndarray | None"] = {}

    def luma(f: int):
        if f not in cache:
            p = rdir / f"frame_{f + 1:05d}.png"
            cache[f] = small_luma(p) if p.exists() else None
            cache.pop(f - 4, None)
        return cache[f]

    bad = []
    for f in range(max(a, 1), min(b, tl.total - 2) + 1):
        o = tl.owner[f]
        if o is None or tl.owner[f - 1] != o or tl.owner[f + 1] != o or f in tl.shake:
            continue
        p, c, n = luma(f - 1), luma(f), luma(f + 1)
        if p is None or c is None or n is None:
            continue
        d1, d2 = float(np.abs(p - c).mean()), float(np.abs(c - n).mean())
        if d1 > 3 and d2 > 3 and float(np.abs(p - n).mean()) < 0.6 * min(d1, d2):
            bad.append(f)
    return bad


def ff_stderr(video: Path, vf: str) -> str:
    cmd = [find_bin("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video), "-vf", vf, "-an", "-f", "null", "-"]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def show(tl: Timeline, unintended: list[int], cuts: list[int]) -> None:
    print(f"  (a) unintended identical pairs (f-1,f): {len(unintended)}")
    for f in unintended:
        print(f"     frame {f} shot {tl.shot(f)} (prev {tl.shot(f - 1)}){'  CUT-STALL' if f in cuts else ''}")
    print(f"  (b) cut-stalls (first frame of shot == last frame of previous): {len(cuts)}")
    for f in cuts:
        print(f"     boundary {tl.shot(f - 1)} -> {tl.shot(f)} at frame {f}")


def check_video(tl: Timeline, video: Path, a: int, b: int) -> tuple[list[int], list[int], int]:
    cmd = [find_bin("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
           "stream=width,height,pix_fmt,color_range,r_frame_rate,nb_frames,bit_rate:format=bit_rate",
           "-of", "json", str(video)]
    d = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
    st = d["streams"][0]
    num, den = st["r_frame_rate"].split("/")
    fps = int(num) / int(den)
    nb = st.get("nb_frames")
    if str(nb).isdigit():
        b = min(b, int(nb) - 1)
    mbps = float(st.get("bit_rate") or d.get("format", {}).get("bit_rate") or 0) / 1e6
    print(f"[video] {video} {st.get('width')}x{st.get('height')} pix_fmt={st.get('pix_fmt')} "
          f"color_range={st.get('color_range')} r_frame_rate={st['r_frame_rate']} nb_frames={nb}")
    print(f"  frames {a}-{b}; bitrate {mbps:.2f} Mbps")
    if video.name.lower() == "episode.mp4" and mbps < 8.0:
        print(f"  WARNING: bitrate {mbps:.2f} Mbps is below 8 Mbps for the final episode")

    err = ff_stderr(video, f"select='between(n,{a},{b})',mpdecimate,showinfo")
    kept = {round(float(m.group(1)) * fps) for m in re.finditer(r"pts_time:([\d.]+)", err)}
    dropped = [f for f in range(a, b + 1) if f not in kept]
    print(f"  mpdecimate dropped {len(dropped)} of {b - a + 1} frames")
    unintended, cuts = tl.classify(dropped)
    dset = set(dropped)
    singles = [f for f in unintended if f - 1 not in dset and f + 1 not in dset and f not in cuts]
    if singles:
        print(f"  isolated single near-duplicate frames (info, not counted): {len(singles)} {singles[:20]}")
    unintended = [f for f in unintended if f not in singles]
    show(tl, unintended, cuts)

    err = ff_stderr(video, f"select='between(n,{a},{b})',freezedetect=n=0.003:d=0.3")
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", err)]
    print(f"  freezes longer than 0.2 s: {len(starts)}")
    bad = 0
    for i, t0 in enumerate(starts):
        t1 = ends[i] if i < len(ends) else b / fps
        f0, f1 = max(round(t0 * fps), 0), min(round(t1 * fps), tl.total - 1)
        outside = any(not tl.still_ok(f) for f in range(f0, f1 + 1))
        bad += outside
        tag = "OUTSIDE dissolve/hold" if outside else "INTENDED (dissolve/hold)"
        print(f"     {t0:.2f}-{t1:.2f} s (frames {f0}-{f1}, shot {tl.shot(f0)}) {tag}")
    return unintended, cuts, bad


def main() -> int:
    ap = argparse.ArgumentParser(description="Motion QA gate for PNG renders and/or an episode mp4.")
    ap.add_argument("episode_dir", type=Path)
    ap.add_argument("--renders-dir", default=None, help="default: the newest renders* dir in the episode")
    ap.add_argument("--video", type=Path)
    ap.add_argument("--frames", help="inclusive 0-based frame range, e.g. 500-800")
    args = ap.parse_args()

    ep = args.episode_dir.resolve()
    if args.renders_dir is None:
        cands = sorted((d for d in ep.glob('renders*') if d.is_dir()), key=lambda d: d.stat().st_mtime)
        args.renders_dir = cands[-1].name if cands else 'renders'
    shots, total = load_shots(ep)
    tl = Timeline(shots, total)
    a, b = (int(x) for x in args.frames.split("-", 1)) if args.frames else (0, total - 1)
    a, b = max(a, 0), min(b, total - 1)
    unintended_n = cuts_n = freeze_n = missing_n = flicker_n = 0
    checked = False

    rdir = ep / args.renders_dir
    if rdir.is_dir():
        checked = True
        missing, ident = check_png(tl, rdir, a, b)
        unintended, cuts = tl.classify(ident)
        print(f"[png] {rdir} frames {a}-{b} ({b - a + 1} frames)")
        print(f"  missing PNGs in range: {len(missing)} {missing[:10]}")
        show(tl, unintended, cuts)
        unintended_n, cuts_n, missing_n = len(unintended), len(cuts), len(missing)
        flick = check_flicker(tl, rdir, a, b)
        flicker_n = len(flick)
        print(f"  (c) flicker frames (A-B-A luma pop): {flicker_n}")
        for f in flick[:20]:
            print(f"     frame {f} shot {tl.shot(f)}")
    else:
        print(f"[png] skipped: {rdir} not found")

    video = args.video if args.video is None or args.video.is_absolute() else ep / args.video
    if video is not None and video.is_file():
        checked = True
        u, c, fb = check_video(tl, video, a, b)
        unintended_n, cuts_n, freeze_n = unintended_n + len(u), cuts_n + len(c), fb
    elif video is not None:
        print(f"[video] skipped: {video} not found")

    if not checked:
        print("nothing to check: no renders dir and no video found")
        return 2
    ok = unintended_n == 0 and cuts_n == 0 and freeze_n == 0 and flicker_n == 0
    print(f"{'MOTION_OK' if ok else 'MOTION_FAIL'} cut_stalls={cuts_n} unintended_duplicates={unintended_n} "
          f"freezes_outside_dissolve={freeze_n} missing_pngs={missing_n} flicker_frames={flicker_n} frames={a}-{b}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
