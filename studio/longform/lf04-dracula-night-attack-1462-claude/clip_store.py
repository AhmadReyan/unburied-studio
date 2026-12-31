"""Finished clips stand in for their PNG frames (used by render_3d.py and render_full.py).

  out/clip_state/<id>.json          written only after a clip passed every check: size, time and SHA-256 of the clip, and the fingerprint of the shot's code
  out/clip_state/<id>.frames.json   fingerprint of the code that made the PNGs now in out/frames/<id>

Fingerprint = the shot's own function, every helper it reaches in its shots_<group>.py, that file's top-level lines, and the whole of each blender/*.py module
they import (also through other modules). Comments, docstrings and layout do not count. NOT covered: Blender itself and data files that are not code (out/cast_cache).
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

EP = Path(__file__).resolve().parent
BL, FRAMES, STATE = EP / "blender", EP / "out" / "frames", EP / "out" / "clip_state"
GROUPS = ("night", "camp", "cast", "court", "land", "hook")
MIN_FREE_GB = 8.0
SHOT_ID = re.compile(r"s\d\d[a-z]?")
FRAME_FILE = re.compile(r"\d{4}(\.tmp)?\.png")                # .tmp.png: left by Blender when it is stopped while saving
LOW = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)   # encoding gives way to Blender


def free_gb() -> float:
    return shutil.disk_usage(EP).free / 1e9


# ---------------------------------------------------------------- fingerprint of a shot's code
def _strip(tree: ast.AST) -> ast.AST:
    for n in ast.walk(tree):
        b = getattr(n, "body", None)
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
            n.body = b[1:] or [ast.Pass()]
    return tree


@lru_cache(maxsize=None)
def _parse(path: str, mtime: int, size: int) -> ast.Module:
    return _strip(ast.parse(Path(path).read_text(encoding="utf-8")))


def _tree(p: Path) -> ast.Module:
    s = p.stat()
    return _parse(str(p), s.st_mtime_ns, s.st_size)


@lru_cache(maxsize=None)
def _file_facts(path: str, mtime: int, size: int) -> tuple[str, frozenset]:
    t = _parse(path, mtime, size)
    return hashlib.sha256(ast.dump(t).encode()).hexdigest(), frozenset(_imports([t]))


def _facts(p: Path) -> tuple[str, frozenset]:
    s = p.stat()
    return _file_facts(str(p), s.st_mtime_ns, s.st_size)


def _imports(nodes) -> set[str]:
    out = set()
    for top in nodes:
        for n in ast.walk(top):
            if isinstance(n, ast.Import):
                out |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                out.add(n.module.split(".")[0])
    return {m for m in out if (BL / f"{m}.py").exists()}


def _shot_name(n: ast.AST) -> str | None:
    for d in getattr(n, "decorator_list", []):
        if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "shot" and d.args and isinstance(d.args[0], ast.Constant):
            return d.args[0].value
    return None


def _shot_code(sid: str) -> tuple[list[ast.AST], set[Path]]:
    for g in GROUPS:
        f = BL / f"shots_{g}.py"
        if not f.exists():
            continue
        body = _tree(f).body
        start = next((n for n in body if _shot_name(n) == sid), None)
        if start is None:
            continue
        defs = {n.name: n for n in body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        reach = [n for n in body if not isinstance(n, (ast.FunctionDef, ast.ClassDef))] + [start]
        seen, i = {start.name}, 0
        while i < len(reach):                                  # helpers used by the shot, and helpers of those helpers
            for n in ast.walk(reach[i]):
                if isinstance(n, ast.Name) and n.id in defs and n.id not in seen:
                    seen.add(n.id)
                    reach.append(defs[n.id])
            i += 1
        mods, todo = set(), sorted(_imports(reach))
        while todo:
            m = todo.pop()
            if m not in mods:
                mods.add(m)
                todo += sorted(_facts(BL / f"{m}.py")[1] - mods)
        return sorted(reach, key=lambda n: n.lineno), {f} | {BL / f"{m}.py" for m in mods}
    raise KeyError(f"no @shot(\"{sid}\") in blender/shots_*.py")


def code_print(sid: str) -> str:
    nodes, files = _shot_code(sid)
    h = hashlib.sha256()
    for n in nodes:
        h.update(ast.dump(n).encode())
    for f in sorted(files):
        if not any(_shot_name(n) == sid for n in _tree(f).body):   # the shot's own file is covered by the nodes above
            h.update((f.name + _facts(f)[0]).encode())
    return h.hexdigest()


def code_time(sid: str) -> float:
    return max(f.stat().st_mtime for f in _shot_code(sid)[1])


# ---------------------------------------------------------------- state files
def _read(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write(p: Path, d: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(".tmp")
    with open(t, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(t, p)


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        while b := fh.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def clip_state(sid: str, frames: int, clip: Path) -> str:
    """good = checked, unchanged since, and made with today's code | stale = made with older code | unchecked | none"""
    if not clip.exists():
        return "none"
    s, st = _read(STATE / f"{sid}.json"), clip.stat()
    if not s or s.get("frames") != frames or s.get("size") != st.st_size:
        return "unchecked"
    if s.get("mtime_ns") != st.st_mtime_ns:                    # copied or touched: the content decides
        if s.get("sha256") != _sha(clip):
            return "unchecked"
        _write(STATE / f"{sid}.json", {**s, "mtime_ns": st.st_mtime_ns})
    try:
        return "good" if s.get("code") == code_print(sid) else "stale"
    except KeyError:                                           # the shot no longer exists
        return "stale"


def mark_clip(sid: str, frames: int, clip: Path, code: str) -> None:
    st = clip.stat()
    _write(STATE / f"{sid}.json", {"id": sid, "frames": frames, "size": st.st_size, "mtime_ns": st.st_mtime_ns, "sha256": _sha(clip), "code": code, "checked": time.strftime("%Y-%m-%d %H:%M:%S")})


def pngs(sid: str) -> list[Path]:
    return sorted((FRAMES / sid).glob("*.png"))


def frames_code(sid: str) -> str | None:
    """Fingerprint of the code behind the PNGs. PNGs without a note count as today's code only when all are newer than it. None = older or unknown."""
    s = _read(STATE / f"{sid}.frames.json")
    if s:
        return s["code"]
    p = pngs(sid)
    return code_print(sid) if p and min(f.stat().st_mtime for f in p) > code_time(sid) else None


def frames_stale(sid: str) -> bool:
    return bool(pngs(sid)) and frames_code(sid) != code_print(sid)


def begin_frames(sid: str) -> None:
    """Before a render: PNGs of older code are moved aside (never deleted, never mixed with new ones), and today's code is noted."""
    if os.path.lexists(FRAMES / sid):
        real_folder(sid)                                       # refuses a link: Blender would write through it
    if frames_stale(sid):
        old = EP / "out" / "frames_old" / f"{sid}_{time.strftime('%Y%m%d_%H%M%S')}"
        old.parent.mkdir(parents=True, exist_ok=True)
        os.replace(FRAMES / sid, old)
        print(f"{sid}: the shot's code changed. Old PNGs moved to {old} (delete them by hand)", flush=True)
    _write(STATE / f"{sid}.frames.json", {"code": code_print(sid)})


# ---------------------------------------------------------------- checks
def _run(cmd: list[str], **k) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, creationflags=LOW, **k)


def decode_problem(clip: Path, frames: int, ffmpeg: str, ffprobe: str) -> str | None:
    """Reads every frame. Returns what is wrong, or None."""
    if not clip.exists():
        return "clip is missing"
    r = _run([ffmpeg, "-v", "error", "-xerror", "-err_detect", "explode", "-i", str(clip), "-map", "0:v:0", "-f", "null", "-"], text=True)
    if r.returncode or r.stderr.strip():
        return "does not decode cleanly: " + (r.stderr.strip().splitlines() or ["?"])[0][:160]
    r = _run([ffprobe, "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
              "stream=nb_read_frames,width,height,r_frame_rate,avg_frame_rate,pix_fmt,color_range,color_space,color_primaries,color_transfer", "-of", "json", str(clip)], text=True)
    try:
        s = json.loads(r.stdout)["streams"][0]
    except (ValueError, KeyError, IndexError):
        return "ffprobe cannot read it"
    want = dict(nb_read_frames=str(frames), width=1920, height=1080, r_frame_rate="30/1", avg_frame_rate="30/1", pix_fmt="yuv420p", color_range="tv", color_space="bt709", color_primaries="bt709", color_transfer="bt709")
    bad = [f"{k} {s.get(k)} (want {v})" for k, v in want.items() if s.get(k) != v]
    return "; ".join(bad) or None


LUMA = np.array([.2126, .7152, .0722], np.float32)


def picture_problem(sid: str, clip: Path, frames: int, ffmpeg: str) -> str | None:
    """First, middle and last frame of the clip against their PNGs: fine detail, colour, and that no neighbouring PNG fits better."""
    png = lambda n: np.asarray(Image.open(FRAMES / sid / f"{n:04d}.png").convert("RGB"), np.float32)
    shift = {-1: 0.0, 1: 0.0}                                  # over all sampled frames: error against the neighbour minus error against its own PNG
    for n in sorted({1, frames // 2 + 1, frames}):
        r = _run([ffmpeg, "-v", "error", "-i", str(clip), "-vf", f"select=eq(n\\,{n - 1}),scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24", "-frames:v", "1", "-f", "rawvideo", "-"])
        if len(r.stdout) != 1920 * 1080 * 3:
            return f"frame {n} could not be read back"
        a, b = np.frombuffer(r.stdout, np.uint8).reshape(1080, 1920, 3).astype(np.float32), png(n)
        err = float(np.mean(((a - b) @ LUMA) ** 2))
        psnr = 10 * np.log10(255 ** 2 / max(err, 1e-6))
        blocks = lambda x: x.reshape(27, 40, 48, 40, 3).mean((1, 3))
        colour = float(np.abs(blocks(a) - blocks(b)).max())
        if psnr < MIN_PSNR or colour > MAX_COLOUR:
            return f"frame {n} differs from its PNG: {psnr:.1f} dB (want {MIN_PSNR}+), colour off by up to {colour:.1f} (want {MAX_COLOUR} or less)"
        for d in shift:
            if not 1 <= n + d <= frames:
                continue
            c = png(n + d)
            other, step = (float(np.mean(((x - c) @ LUMA) ** 2)) for x in (a, b))
            shift[d] += other - err
            if other < err * .98 and step >= err:              # a step smaller than the compression noise proves nothing (s13b frame 66: step 1.1, noise 2.9)
                return f"frame {n} looks more like PNG {n + d}"
    for d, extra in shift.items():
        if extra < 0:                                          # slow shots: the sampled frames together must still fit their own PNGs best
            return f"the sampled frames fit the PNGs {'before' if d < 0 else 'after'} them better: clip shifted?"
    return None


MIN_PSNR, MAX_COLOUR = 38.0, 5.0                              # 116 finished 1080p stills: 41.6 dB and 3.9 at worst; a wrong colour range gives 14 or more


# ---------------------------------------------------------------- deleting
def _is_link(p: Path) -> bool:
    s = os.lstat(p)
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def real_folder(sid: str) -> Path:
    """out/frames/<id> of this film, or an error: no links or junctions on the way, nothing in it but frame files."""
    if not SHOT_ID.fullmatch(sid):
        raise PermissionError(f"'{sid}' is not a sub-shot id")
    d = FRAMES / sid
    for p in (EP / "out", FRAMES, d):
        if _is_link(p):
            raise PermissionError(f"{p} is a link")
    if os.path.normcase(os.path.realpath(d)) != os.path.normcase(str(EP / "out" / "frames" / sid)):
        raise PermissionError(f"{d} really is {os.path.realpath(d)}")
    for p in d.iterdir():
        if _is_link(p) or not p.is_file() or not FRAME_FILE.fullmatch(p.name):
            raise PermissionError(f"{d} holds something that is not a frame: {p.name}")
    return d


def delete_pngs(sid: str) -> float:
    """Deletes the frame files one by one, then the empty folder. Returns GB freed. Call only for a clip that was just encoded and checked."""
    d = real_folder(sid)
    size = 0
    for p in list(d.iterdir()):
        size += p.stat().st_size
        p.unlink()
    d.rmdir()
    (STATE / f"{sid}.frames.json").unlink(missing_ok=True)
    return size / 1e9
