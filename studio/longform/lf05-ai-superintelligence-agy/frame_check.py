"""Finds frames that do not belong in a shot. The graphics card can save a wrong picture without any message (s17d frame 60: blue fog over the whole frame).

  screen()    pictures only: jumps in colour, contrast or a small thumbnail that cut out a run of up to 15 frames (also at the first and last frame),
              then a test against the trend of the frames on both sides
  blinks()    1 to 3 frames far darker or brighter than both sides: held for a person even when both renders are the same (s37b: the light dropped out)
  preview()   whole shot against its reference stills in out/refs ('render_3d.py refs'), or, without current ones, against the preview in out/low
  settle()    suspects are moved aside and rendered once more; the two versions decide. Everything is kept in out/frame_check/<id>/: NNNN_old.png = first render,
              NNNN_new.png = a second render that lost, NNNN.jpg = the strip for the contact sheet, state.json = verdicts
Thumbnails are 96x54 RGB, the same that render_3d.verify uses.
"""
from __future__ import annotations

import hashlib
import math
import os
import shutil
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import clip_store as store

RUN = 15                    # longest run of wrong frames that can be told from a real change
SIDE = 8                    # frames on each side that make the trend
LUMA = np.array([.2126, .7152, .0722], np.float32)
FLOOR = np.array([1.6, 1.6, 1.6, 1.8], np.float32)         # red, green, blue means and contrast, in levels of 255
FLOOR_T = 2.6                                              # mean difference of the blurred thumbnails


def features(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(n, 4) colour means + contrast, (n, 9, 16, 3) blurred thumbnail"""
    A = np.asarray(A, np.float32)
    F = np.concatenate([A.mean((1, 2)), (A @ LUMA).reshape(len(A), -1).std(1, keepdims=True)], 1)
    return F, A.reshape(len(A), 9, 6, 16, 6, 3).mean((2, 4))


def _steps(F, T, i, j):
    return np.abs(F[j] - F[i]), float(np.abs(T[j] - T[i]).mean())


def jumps(F: np.ndarray, T: np.ndarray) -> np.ndarray:
    """score[i] > 1: the step from frame i to i+1 (0-based) is far larger than the steps around it"""
    dF, dT = np.abs(np.diff(F, axis=0)), np.abs(np.diff(T, axis=0)).mean((1, 2, 3))
    n = len(dT)
    out = np.zeros(n)
    for i in range(n):
        w = np.r_[max(0, i - 12):i, i + 1:min(n, i + 13)]
        if len(w):
            out[i] = max(float((dF[i] / np.maximum(FLOOR, 5 * np.median(dF[w], 0))).max()), dT[i] / max(FLOOR_T, 4 * float(np.median(dT[w]))))
    return out


def misfit(F: np.ndarray, T: np.ndarray, k: int, good: np.ndarray, f=None, t=None) -> float:
    """How far frame k (or another version of it: f, t) is from the trend of the nearest good frames on both sides. Above 1 = does not belong."""
    f, t = (F[k] if f is None else f), (T[k] if t is None else t)
    a, b = good[good < k][-SIDE:], good[good > k][:SIDE]
    g = np.r_[a, b]
    if len(g) < 3:
        return 99.0
    x = (g - k).astype(np.float32)
    i, j = np.triu_indices(len(g), 1)
    slope = np.median((F[g][j] - F[g][i]) / (x[j] - x[i])[:, None], 0)      # robust line (Theil-Sen)
    base = np.median(F[g] - slope * x[:, None], 0)
    spread = np.median(np.abs(F[g] - slope * x[:, None] - base), 0)
    m = float((np.abs(f - base) / np.maximum(FLOOR, 5 * spread)).max())
    if len(a) and len(b):                                                    # thumbnail: between the nearest good frames of each side
        u = (k - a[-1]) / (b[0] - a[-1])
        ref, own = T[a[-1]] * (1 - u) + T[b[0]] * u, float(np.abs(T[b[0]] - T[a[-1]]).mean())
    else:
        e = a[-1] if len(a) else b[0]
        ref, own = T[e], float(np.abs(T[g[1:]] - T[g[:-1]]).mean()) * abs(k - e)
    return max(m, float(np.abs(t - ref).mean()) / max(FLOOR_T, 1.5 * own))


def screen(A: np.ndarray) -> list[list[int]]:
    """Suspect pieces: lists of neighbouring 1-based frame numbers that a jump separates from the shot. No jump inside a piece, so one frame speaks for it.
    Pieces longer than RUN are real changes most of the time (a lamp is lit and stays lit)."""
    F, T = features(A)
    n = len(F)
    cut = [0, *(np.where(jumps(F, T) > 1)[0] + 1).tolist(), n]
    seg = [np.arange(a, b) for a, b in zip(cut, cut[1:]) if b > a]
    if len(seg) < 2:
        return []

    def fits(part, good):
        near = part[np.argsort(np.abs(part[:, None] - good[None]).min(1), kind="stable")[:5]]
        return float(np.median([misfit(F, T, int(k), good) for k in near])) <= 1

    best: list[int] = []                                  # the largest set of pieces that belong together is the shot, the rest is suspect
    for s in sorted(range(len(seg)), key=lambda s: -len(seg[s]))[:6]:
        group = [s]
        for _ in range(2):                                # a second round: a piece may fit once its other neighbour has joined
            for q in sorted((q for q in range(len(seg)) if q not in group), key=lambda q: abs(q - s)):
                if fits(seg[q], np.sort(np.concatenate([seg[g] for g in group]))):
                    group.append(q)
        if sum(len(seg[g]) for g in group) > sum(len(seg[g]) for g in best):
            best = group
    good = np.sort(np.concatenate([seg[g] for g in best]))
    odd = [[int(k) + 1 for k in seg[q]] for q in range(len(seg)) if q not in best]
    return [p for p in odd if max(misfit(F, T, k - 1, good) for k in (p[0], p[len(p) // 2], p[-1])) > 1]


def blinks(A: np.ndarray) -> list[list[int]]:
    """Runs of 1 to 3 frames (1-based) whose brightness is off by about half from both sides, while the sides agree: a light that drops out or flares up."""
    y = (np.asarray(A, np.float32) @ LUMA).mean((1, 2))
    out, n = [], len(y)
    for size in (1, 2, 3):
        for i in range(1, n - size):
            a, b, run = float(y[i - 1]), float(y[i + size]), y[i:i + size]
            lo, hi = min(a, b), max(a, b)
            if hi - lo <= max(.20 * hi, 1.) and (run.max() < min(.55 * lo, lo - 2) or run.min() > max(1.45 * hi, hi + 2)):
                out.append([int(k) + 1 for k in range(i, i + size)])
    return out


# ---------------------------------------------------------------- the shot against its preview
PREVIEW_MEAN, PREVIEW_THUMB = 6.0, 8.0                    # 183 stills against their previews: 95% within 2 levels; the real bad frame is 28 off
LOW_DIR, REF_DIR, HOME, SHEET = store.EP / "out" / "low", store.EP / "out" / "refs", store.EP / "out" / "frame_check", store.EP / "review" / "suspect_frames.png"


def small(p) -> np.ndarray:
    return np.asarray(Image.open(p).convert("RGB").resize((96, 54)), np.float32)


def ref_frames(frames: int) -> list[int]:
    return sorted({1, frames // 2 + 1, frames})


def ref_current(sid: str, frames: int) -> bool:
    """Reference stills exist and were made with today's code."""
    r = store._read(REF_DIR / sid / "ref.json")
    return bool(r) and r.get("frames") == frames and r.get("code") == store.code_print(sid) and all((REF_DIR / sid / f"{f:04d}.png").exists() for f in ref_frames(frames))


def _apart(A, B) -> tuple[np.ndarray, float]:
    """Above 1 = the same frame does not look the same; and the largest colour difference."""
    (a, ta), (b, tb) = features(A), features(B)
    return np.maximum(np.abs(a - b)[:, :3].max(1) / PREVIEW_MEAN, np.abs(ta - tb).mean((1, 2, 3)) / PREVIEW_THUMB), float(np.abs(a - b)[:, :3].max())


def picture_of(sid: str, frames: int, k: int) -> tuple[str, Path]:
    if ref_current(sid, frames):
        return "reference still", REF_DIR / sid / f"{k:04d}.png"
    return "preview in out/low", LOW_DIR / sid / f"{k // 2 + 1:04d}.png"


def preview(sid: str, A: np.ndarray) -> tuple[str, str, list[int]]:
    """("ok" | "warn" | "bad", text, frames that differ). out/low holds frames 1, 3, 5, ..."""
    n, d = len(A), LOW_DIR / sid
    if ref_current(sid, n):                               # same code: every reference has to match
        pick = ref_frames(n)
        score, worst = _apart(A[[f - 1 for f in pick]], np.array([small(REF_DIR / sid / f"{f:04d}.png") for f in pick]))
        off = [f for f, x in zip(pick, score) if x > 1]
        return ("bad", f"colours differ from the reference stills at frames {off} (worst {worst:.0f} levels)", off) if off else ("ok", "", [])
    have = [f for f in range(1, n + 1, 2) if (d / f"{f // 2 + 1:04d}.png").exists()]
    count = len(list(d.glob("[0-9]*.png"))) if d.exists() else 0
    if count != (n + 1) // 2 or len(have) != count:
        return "warn", f"no usable preview ({count} pictures, {(n + 1) // 2} expected): the whole shot was not compared", []
    mid = (n // 2) | 1
    pick = sorted({1, min(mid, have[-1]), have[-1]} | set(have[:: max(1, len(have) // 12)]))
    score, worst = _apart(A[[f - 1 for f in pick]], np.array([small(d / f"{f // 2 + 1:04d}.png") for f in pick]))
    ends = [f for f in (1, min(mid, have[-1]), have[-1]) if score[pick.index(f)] > 1]
    if not ends and np.median(score) <= 1:
        return "ok", "", []
    old = min(p.stat().st_mtime for p in d.glob("[0-9]*.png")) < store.code_time(sid)
    whole = len(ends) >= 2 or np.median(score) > 1
    text = f"colours differ from the preview at frames {ends or 'in between'} (worst {worst:.0f} levels)" + (", but the preview is older than the shot's code" if old else "")
    return ("bad" if whole and not old else "warn"), text, ends or [pick[int(np.argmax(score))]]


# ---------------------------------------------------------------- settling suspects
SAME_F, SAME_T, SAME_BLOCK = 1.0, 1.5, 8.0                # the same frame rendered twice


def cap(frames: int) -> int:
    return max(4, math.ceil(.10 * frames))


def _load(sid: str) -> dict:
    return store._read(HOME / sid / "state.json")


def _save(sid: str, st: dict) -> None:
    store._write(HOME / sid / "state.json", st)


def _state(sid: str) -> dict:
    """Verdicts for the PNGs now in out/frames. Those of older PNGs are moved aside with their pictures."""
    code, st = store.frames_code(sid), _load(sid)
    if (HOME / sid).exists() and (st.get("code") != code or st.get("closed")):   # closed: these are PNGs of a later render, old verdicts do not count
        os.replace(HOME / sid, HOME / f"{sid}_{time.strftime('%Y%m%d_%H%M%S')}")
        st = {}
    return st or {"code": code, "done": {}, "rounds": 0, "hold": "", "notes": []}


def _print_of(sid: str) -> str:
    return hashlib.sha256("".join(f"{p.name}{(s := p.stat()).st_size}{s.st_mtime_ns}" for p in store.pngs(sid)).encode()).hexdigest()


def known(sid: str, frames: int) -> set[int]:
    """Frames that look odd but were proved real, or were accepted by eye."""
    st = _load(sid)
    if not st or st.get("code") != store.frames_code(sid):
        return set()
    if st.get("accepted") == _print_of(sid):
        return set(range(1, frames + 1))
    return {int(k) for k, v in st["done"].items() if v["verdict"] == "real"}


def _single_odd(A) -> list[int]:
    """render_3d.verify's ODD FRAME rule"""
    d = [float(np.abs(b - a).mean()) for a, b in zip(A, A[1:])]
    return [i + 1 for i in range(1, len(A) - 1) if min(d[i - 1], d[i]) > 4 and np.abs(A[i + 1] - A[i - 1]).mean() < .5 * min(d[i - 1], d[i])]


def open_pieces(sid: str, A: np.ndarray) -> list[list[int]]:
    """Suspect pieces that are not settled yet. One frame proved real settles its whole piece."""
    P = screen(A)
    P += [b for b in blinks(A) if not any(set(b) & set(p) for p in P)]
    P += [[k] for k in _single_odd(A) if not any(k in p for p in P)]
    ok = known(sid, len(A))
    return [p for p in P if not ok & set(p)]


def _strip(sid: str, k: int, cells: list[tuple[str, object]], verdict: str) -> None:
    w, h = 320, 180
    im = Image.new("RGB", (w * len(cells), h + 22), (24, 24, 28))
    d = ImageDraw.Draw(im)
    for i, (label, src) in enumerate(cells):
        if src is not None and Path(src).exists():
            im.paste(Image.open(src).convert("RGB").resize((w, h)), (i * w, 22))
        d.text((i * w + 5, 26), label, fill=(120, 255, 140), stroke_width=1, stroke_fill=(0, 0, 0))
    d.text((5, 5), f"{sid} frame {k}: {verdict}", fill=(255, 225, 120))
    im.save(HOME / sid / f"{k:04d}.jpg", quality=90)


def settle(sid: str, frames: int, A: np.ndarray) -> tuple[str, np.ndarray]:
    """"pass" | "render" (suspects were moved aside, render the holes, then come again) | "hold" (a person has to look; nothing was deleted)."""
    folder = store.real_folder(sid)
    st, home = _state(sid), HOME / sid
    png = lambda k: folder / f"{k:04d}.png"
    if st.get("accepted") == _print_of(sid):
        return "pass", A
    home.mkdir(parents=True, exist_ok=True)
    A, say = np.array(A, np.float32), lambda t: print(f"{sid}: {t}", flush=True)

    # 1. frames that came back: first render against second render
    back = sorted(int(p.name[:4]) for p in home.glob("*_old.png") if p.name[:4] not in {f"{int(k):04d}" for k in st["done"]})
    if back:
        F, T = features(A)
        odd = {k for p in screen(A) for k in p} | set(back) | {int(k) for k in st["done"]} | set(st.get("suspects", []))
        good = np.array([i for i in range(frames) if i + 1 not in odd])
        blink = {k for p in blinks(A) for k in p}
        for k in back:
            old, new = home / f"{k:04d}_old.png", home / f"{k:04d}_new.png"
            (fo, to), i = [x[0] for x in features(small(old)[None])], k - 1
            blocks = np.abs(to - T[i]).mean(-1)
            if np.abs(fo - F[i]).max() <= SAME_F and blocks.mean() <= SAME_T and blocks.max() <= SAME_BLOCK:
                verdict, text = "real", "both renders are the same, so it is real content: kept"
                if k in blink:
                    verdict, text = "blink", "both renders are the same, but the brightness jumps by about half and back: a person has to decide"
            else:
                mo, mn = misfit(F, T, i, good, fo, to), misfit(F, T, i, good)
                fit = f"distance from the neighbours: first {mo:.1f}, second {mn:.1f}"
                if min(mo, mn) > 1:
                    verdict, text = "unclear", f"the renders differ and neither fits ({fit})"
                elif mn <= mo:
                    verdict, text = "second", f"the first render was wrong, second kept ({fit})"
                else:
                    verdict, text = "first", f"the second render was wrong, first kept ({fit})"
            before, after = good[good < i], good[good > i]
            shutil.copy2(png(k), new)
            _strip(sid, k, [(f"before: {before[-1] + 1}" if len(before) else "no frame before", png(before[-1] + 1) if len(before) else None), ("first render", old), ("second render", new),
                            (f"after: {after[0] + 1}" if len(after) else "no frame after", png(after[0] + 1) if len(after) else None)], text)
            if verdict == "first":
                tmp = home / "back.tmp"
                shutil.copy2(old, tmp)
                os.replace(tmp, png(k))
                A[i] = small(old)
            else:
                new.unlink()
            st["done"][str(k)] = {"verdict": verdict, "text": text}
            _save(sid, st)
            say(f"frame {k}: {text}")

    # 2. what is still open?
    unclear = [int(k) for k, v in st["done"].items() if v["verdict"] == "unclear"]
    blink = [int(k) for k, v in st["done"].items() if v["verdict"] == "blink"]
    P = open_pieces(sid, A)
    hold, order = "", []
    if unclear:
        hold = f"frames {unclear} were rendered twice, differ, and neither version fits"
    elif blink:
        hold = f"frames {blink} are far darker or brighter than both sides, twice the same"
    elif P:
        again = [k for p in P for k in p if str(k) in st["done"]]
        left = cap(frames) - len(st["done"])
        full = [k for p in P for k in (p if len(p) <= RUN else [p[len(p) // 2]])]
        probe = [p[len(p) // 2] for p in P]                      # one frame speaks for its piece
        size = f"{sum(map(len, P))} suspect frames in {len(P)} pieces ({', '.join(f'{p[0]}-{p[-1]}' if len(p) > 1 else str(p[0]) for p in P[:8])}{' ...' if len(P) > 8 else ''})"
        if again:
            hold = f"frames {again[:8]} were rendered again and still do not fit"
        elif st["rounds"] >= 3:
            hold = f"three rounds done and still {size}"
        elif len(full) <= left:
            order = full
        elif len(probe) <= left:
            order = probe
        else:
            hold = f"{size}, more than the limit of {cap(frames)} frames that may be rendered again"
    if order:
        st["suspects"] = sorted({*st.get("suspects", []), *(k for p in P for k in p)})
        st["rounds"] += 1
        st["hold"] = ""
        _save(sid, st)
        for k in order:
            os.replace(png(k), home / f"{k:04d}_old.png")
        say(f"{size}: {len(order)} moved aside and rendered again")
        return "render", A
    if not hold:
        level, text, at = preview(sid, A)
        if text:
            say(("PREVIEW: " if level == "bad" else "WARNING: ") + text)
            st["notes"] = [text]
            for k in at:
                _strip(sid, k, [("this render", png(k)), picture_of(sid, frames, k)], ("HOLD, " if level == "bad" else "warning, ") + text)
        if level == "bad":
            hold = text
    else:
        for p in P[:12]:
            k = p[len(p) // 2]
            if not (home / f"{k:04d}.jpg").exists():
                _strip(sid, k, [(f"before: {p[0] - 1}", png(p[0] - 1)), (f"suspect: {k}", png(k)), (f"after: {p[-1] + 1}", png(p[-1] + 1))], "HOLD, " + hold)
    st["hold"] = hold
    if hold or st["done"] or st["notes"]:
        _save(sid, st)
    else:
        home.rmdir() if not any(home.iterdir()) else None
    if hold:
        say(f"HOLD, look at it: {hold}. If the pictures are right: render_3d.py accept --only {sid}   If they are wrong: render_3d.py again --only {sid}")
        return "hold", A
    return "pass", A


def closed(sid: str) -> None:
    """The clip is made and checked: verdicts stay for the record only."""
    if (HOME / sid / "state.json").exists():
        _save(sid, {**_load(sid), "closed": True})


def accept(sid: str) -> None:
    """A person looked at the frames of this sub-shot and found them right. Valid for exactly these files."""
    st = _state(sid)
    (HOME / sid).mkdir(parents=True, exist_ok=True)
    st.update(accepted=_print_of(sid), hold="")
    _save(sid, st)


def again(sid: str) -> None:
    """The sub-shot is wrong: all its PNGs and verdicts are moved aside, the next run renders it from the start."""
    folder, t = store.real_folder(sid), time.strftime("%Y%m%d_%H%M%S")
    old = store.EP / "out" / "frames_old" / f"{sid}_{t}"
    old.parent.mkdir(parents=True, exist_ok=True)
    os.replace(folder, old)
    if (HOME / sid).exists():
        os.replace(HOME / sid, HOME / f"{sid}_{t}")
    print(f"{sid}: PNGs moved to {old} (delete them by hand)", flush=True)


def sheet(ids: list[str]) -> list[Path]:
    """Every suspect of these sub-shots on one contact sheet (more pages when it gets long)."""
    strips = [p for i in ids for p in sorted((HOME / i).glob("[0-9]*.jpg"))]
    for old in SHEET.parent.glob(SHEET.stem + "*.png"):
        old.unlink()
    out = []
    for n in range(0, len(strips), 32):
        part = [Image.open(p) for p in strips[n:n + 32]]
        im = Image.new("RGB", (1280 * (1 if len(part) < 9 else 2) + 10, 206 * math.ceil(len(part) / (1 if len(part) < 9 else 2))), (10, 10, 12))
        cols = 1 if len(part) < 9 else 2
        for i, s in enumerate(part):
            im.paste(s, (i % cols * 1290, i // cols * 206))
        f = SHEET if n == 0 else SHEET.with_name(f"{SHEET.stem}_{n // 32 + 1}.png")
        im.save(f)
        out.append(f)
    return out
