"""Finds single wrong pictures in the 1080p frames of one sub-shot: false glow, slightly wrong light, black frames. An overloaded graphics card saves them without any message.
Plain Python, no Blender:   python blender/check_frames.py <sub-shot> [--dir FOLDER] [--log FILE] [--expect 15,44] [--move]
  --dir      other folder with 0001.png ... (default out/frames/<sub-shot>)
  --log      other render log (default out/logs/<sub-shot>.log)
  --expect   frames where a sudden change is right (a door slam, a lamp that is switched); jumps there are listed, not counted
  --move     moves the suspects to out/check_frames/<sub-shot>/, so the next render of the sub-shot makes only those again; a suspect that comes out
             the same the second time is real (fast movement) and does not count any more
Four tests, on 96x54 thumbnails:
  jump       the frame differs from both neighbours while they agree with each other (mean colour, and the worst of 9x16 blocks); also the coarse tests of frame_check.py
  preview    the frame differs from the same frame of out/low in another way than the rest of the shot does (every second frame has a preview)
  time       the render took more than 3 times the median of the shot (the first frame of a run compiles shaders: listed, not counted), or far less than
             the median: then the card left objects out (s01 frames 2 and 3: a grey veil, saved in 3 s instead of 6)
  black      nearly no light in the frame although the shot has some
Exit 0 = clean, 1 = suspects, 2 = frames missing. frame_check.py (used by render_3d.py) finds larger faults and settles them; this one is finer and knows the render times."""
import argparse, re, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
EP = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(EP))
import frame_check as fc

MEAN, BLOCK, SLOW, FAST = .7, 14., 3., .62                         # smallest single-frame change that counts, in levels of 255: whole picture, one block; render time over / under the median
PRE_MEAN, PRE_BLOCK = 2.5, 14.                            # the same against the preview (270 lines and 6 samples, so coarser)


def times(log):
    """{frame: seconds} of the last render of each frame, and the first frames of each run."""
    t, first, new, old = {}, set(), False, None
    if log.exists():
        for l in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if l.startswith("BUILD "): new = True
            s = re.search(r"(?:(\d+):)?(\d+):(\d+\.\d+) .*Saved: .*[\\/](\d{4})\.tmp\.png", l)       # Blender's own clock: also there when the run was stopped before Python wrote its lines
            if s:
                now = int(s[1] or 0) * 3600 + int(s[2]) * 60 + float(s[3]); f = int(s[4])
                if old is not None and now > old: t[f] = now - old; first.discard(f)
                old = now
            m = re.search(r"(\d{4})\.tmp 1920x1080 ([\d.]+)s", l)
            if "Blender 5." in l or "Read prefs" in l: old = None
            if m: f = int(m[1]); t[f] = float(m[2]); first.add(f) if new else first.discard(f); new = False
    return t, first


def lone(X, floor, k=6.):
    """Score per frame: distance from the middle of both neighbours, against the usual distance round it. Above 1 = stands alone. X: (n, ...) values; the last axes are reduced by max."""
    n = len(X); d = np.zeros(X.shape)
    d[1:-1] = np.abs(X[1:-1] - (X[:-2] + X[2:]) / 2); d[0], d[-1] = np.abs(X[0] - 2 * X[1] + X[2]) / 2, np.abs(X[-1] - 2 * X[-2] + X[-3]) / 2      # the ends: against the line through the next two
    apart = np.zeros(X.shape); apart[1:-1] = np.abs(X[2:] - X[:-2]); s = np.zeros(n)
    for i in range(n):
        w = [j for j in range(max(0, i - 8), min(n, i + 9)) if abs(j - i) > 1]
        lim = np.maximum(floor, k * np.median(d[w], 0)); lim = np.maximum(lim, 1.2 * apart[i]); s[i] = float((d[i] / lim).max())
    return s


def check(sid, folder=None, log=None, expect=()):
    folder, log = Path(folder or EP / "out/frames" / sid), Path(log or EP / "out/logs" / f"{sid}.log"); files = sorted(folder.glob("[0-9][0-9][0-9][0-9].png")); num = [int(p.stem) for p in files]; n = len(num)
    if n < 5 or num != list(range(1, n + 1)): print(f"{sid}: frames missing in {folder} ({n} found)"); return None
    with ThreadPoolExecutor(4) as ex: A = np.array(list(ex.map(fc.small, files)), np.float32)
    C, B = A.mean((1, 2)), A.reshape(n, 9, 6, 16, 6, 3).mean((2, 4)); found = {}; note = lambda f, t: found.setdefault(f, []).append(t)
    a, b = lone(C, MEAN), lone(B, BLOCK)
    for i in range(n):
        near = [j for j in (i - 1, i + 1) if 0 <= j < n]     # the frame beside a wrong one also stands apart, but less
        if a[i] > 1 and a[i] >= max(a[j] for j in near): note(i + 1, f"jump, whole picture {a[i]:.1f}")
        if b[i] > 1 and b[i] >= max(b[j] for j in near): note(i + 1, f"jump, one area {b[i]:.1f}")
    for p in fc.screen(A) + fc.blinks(A):
        for f in p if len(p) <= 3 else (p[0], p[-1]): note(f, "jump (frame_check)" if len(p) <= 3 else f"step at the end of piece {p[0]}-{p[-1]} (frame_check)")
    y = A @ fc.LUMA; m = y.mean((1, 2))
    for i in np.where((m < .25 * np.median(m)) | (y.max((1, 2)) < 6))[0]: note(int(i) + 1, f"black, light {m[i]:.1f} against {np.median(m):.1f}")
    low = EP / "out/low" / sid; have = [f for f in range(1, n + 1, 2) if (low / f"{f // 2 + 1:04d}.png").exists()]; pre = "no preview"
    if len(have) == (n + 1) // 2:
        P = np.array([fc.small(low / f"{f // 2 + 1:04d}.png") for f in have], np.float32); i = [f - 1 for f in have]; dc = C[i] - P.mean((1, 2)); db = B[i] - P.reshape(len(P), 9, 6, 16, 6, 3).mean((2, 4)); pre = f"preview: usual difference {np.abs(np.median(dc, 0)).max():.1f}"
        roll = lambda D: np.array([np.median(D[max(0, j - 6):j + 7], 0) for j in range(len(D))])      # what this part of the shot usually differs by
        sc, sb = np.abs(dc - roll(dc)).max(1) / PRE_MEAN, np.abs(db - roll(db)).max((1, 2, 3)) / PRE_BLOCK
        for f, u, v in zip(have, sc, sb):
            if max(u, v) > 1: note(f, f"preview {max(u, v):.1f}")
        if np.abs(np.median(dc, 0)).max() > 6: print(f"{sid}: the WHOLE shot differs from its preview by {np.abs(np.median(dc, 0)).max():.0f} levels")
    t, first = times(log); t = {f: s for f, s in t.items() if f <= n}; med = float(np.median(list(t.values()))) if t else 0.
    for f, s in t.items():
        if s < FAST * med: note(f, f"time only {s:.1f} s, median {med:.1f}")
        if s > SLOW * med: note(f, f"{'first of a run, ' if f in first else ''}time {s:.0f} s, median {med:.1f}")
    twice = {f for f in found if (q := EP / "out/check_frames" / sid / f"{f:04d}.png").exists() and np.abs(fc.small(q) - A[f - 1]).max() < 4}      # moved away by --move, rendered again, same picture: real
    for f in twice: note(f, "same picture in two renders: real")
    fine = twice | {f for f, w in found.items() if all(x.startswith(("first of a run", "step")) for x in w) or (f in expect and all(x.startswith(("jump", "step", "first")) for x in w))}
    print(f"{sid}: {n} frames, median {med:.1f} s per frame ({len(t)} timed), strongest jump {a.max():.2f} whole, {b.max():.2f} area, {pre}")
    for f in sorted(found): print(f"  {'listed  ' if f in fine else 'SUSPECT '} {f:4d}  {'; '.join(found[f])}")
    S = sorted(set(found) - fine); print(f"{sid}: {'CLEAN' if not S else f'{len(S)} SUSPECT: ' + ','.join(map(str, S))}"); return S


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("sid"); ap.add_argument("--dir"); ap.add_argument("--log"); ap.add_argument("--expect", default=""); ap.add_argument("--move", action="store_true"); a = ap.parse_args()
    S = check(a.sid, a.dir, a.log, {int(x) for x in a.expect.split(",") if x})
    if S is None: sys.exit(2)
    if S and a.move:
        d = EP / "out/check_frames" / a.sid; d.mkdir(parents=True, exist_ok=True)
        for f in S: shutil.move(Path(a.dir or EP / "out/frames" / a.sid) / f"{f:04d}.png", d / f"{f:04d}.png")
        print(f"moved to {d}")
    sys.exit(bool(S))
