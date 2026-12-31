"""Unattended final render of all 3D sub-shots -> out/frames/<id>/%04d.png -> checked clip, then the PNGs are deleted. Resumable: run it again after any stop.
  render_3d.py run [--only s01a,s02a] [--workers 1]     render what is missing
  render_3d.py status                                   frames done, remaining, seconds per frame so far
  render_3d.py verify [--only ...]                      missing, blank or odd frames
Guards: a GPU driver reset (DEVICE_LOST) makes Blender save wrong pictures and a hang saves none. Both kill the process;
every frame that attempt wrote in its last 10 minutes is deleted and rendered again. The PC is kept awake while running.
Disk: each finished sub-shot is verified, encoded and checked by 'render_full.py finish' in the run_heavy queue while Blender goes on with the next one.
Its PNGs are deleted only after that (see clip_store.py; rows in render_full.KEEP_PNG_ROWS keep theirs). "Good clip, no PNGs" = done. A clip older than its
shot's code is rendered again. Below 8 GB free the run stops cleanly (exit 3); run it again after making room.
Wrong pictures: the card can also save a bad frame without a message. frame_check.py looks for frames that do not fit their neighbours or the preview; they are
moved to out/frame_check and rendered once more, and the two versions decide. A sub-shot on HOLD keeps its PNGs until a person looks at review/suspect_frames.png:
  render_3d.py accept --only s25d                       the frames are right, go on with this sub-shot
  render_3d.py again --only s25d                        they are wrong: move them to out/frames_old, the next run renders the sub-shot from the start
  render_3d.py refs [--only ...]                        3 small stills per sub-shot from today's code, the reference for whole-shot errors; current ones are skipped
  render_3d.py sheet                                    write the contact sheet again"""
import argparse, ctypes, json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
EP = Path(__file__).resolve().parent; sys.path.insert(0, str(EP / "blender"))
from run_blender import BLENDER, acquire
import clip_store as store, frame_check as check
FR, LOG = EP / "out/frames", EP / "out/logs"
BAD = ("DEVICE_LOST", "Failed to create", "Out of memory", "out of memory", "EXCEPTION_ACCESS")
STALL = 420                                              # seconds without a new frame (scene builds take up to ~2 min)
GROUPS = ("lab", "aether", "world", "dog")
BG = ()        # quote cards that play over our own 3D


def shots():
    c = EP / "out/shots_list.json"; groups = [g for g in GROUPS if (EP / f"blender/shots_{g}.py").exists()]; files = [EP / f"blender/shots_{g}.py" for g in groups]
    if not c.exists() or c.stat().st_mtime < max([f.stat().st_mtime for f in files], default=0):
        out = []
        for g, f in zip(groups, files):
            t = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", str(f), "--", "list"], capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert t.returncode == 0, t.stdout[-1500:] + t.stderr[-1500:]
            out += [dict(s, group=g) for s in json.loads(next(l for l in t.stdout.splitlines() if l.startswith("[{")))]
        c.parent.mkdir(exist_ok=True); c.write_text(json.dumps(sorted(out, key=lambda s: (s["row"], s["at"])), indent=1))
    L = json.loads(c.read_text()); rows = {r["id"]: r for r in json.loads((EP / "shots_raw.json").read_text(encoding="utf-8")) if r["kind"] == "3D" or r["id"] in BG}
    none = [r for r in rows if not any(s["row"] == r for s in L)]
    if none: print("ROWS WITHOUT SHOTS YET:", " ".join(none), flush=True)
    for r, row in rows.items():
        if r in none: continue
        at = 0
        for s in (s for s in L if s["row"] == r):
            assert s["at"] == at, f"{s['id']} starts at {s['at']}, expected {at}"; at += s["frames"]
        assert at == row["frames"], f"{r}: {at} frames, needs {row['frames']}"
    return L


CLIPS = EP.parents[1] / "remotion/public/aether/shots"
stop = threading.Event()                                 # set when the disk is nearly full


def clip(s): return store.clip_state(s["id"], s["frames"], CLIPS / f"{s['id']}.mp4")


def missing(s):
    """Frames still to render. A good clip needs none; PNGs made with older code do not count."""
    if clip(s) == "good": return []
    return list(range(1, s["frames"] + 1)) if store.frames_stale(s["id"]) else png_missing(s)


def png_missing(s): return [f for f in range(1, s["frames"] + 1) if not ((p := FR / s["id"] / f"{f:04d}.png").exists() and p.stat().st_size > 20000)]


def attempt(s):
    LOG.mkdir(parents=True, exist_ok=True); t0 = last = time.time(); n0 = len(png_missing(s)); bad = None; lock = acquire()
    with open(LOG / f"{s['id']}.log", "a", encoding="utf-8", errors="replace") as log:
        p = subprocess.Popen([BLENDER, "-b", "--python-exit-code", "1", "-P", str(EP / f"blender/shots_{s['group']}.py"), "--", "anim", s["id"]],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        hit = []
        def read():
            for l in p.stdout:
                log.write(l); log.flush()
                if any(b in l for b in BAD): hit.append(l.strip())
        th = threading.Thread(target=read, daemon=True); th.start(); n = n0
        while p.poll() is None:
            time.sleep(3); k = len(png_missing(s))
            if k != n: n, last = k, time.time()
            if hit: bad = hit[0]
            elif time.time() - last > STALL: bad = f"no new frame for {STALL} s"
            if bad: p.kill(); break
            if store.free_gb() < store.MIN_FREE_GB: stop.set(); p.kill(); break
        p.wait(); th.join(5); bad = bad or (hit[0] if hit else None)
    lock.close()
    if bad:
        cut = max(t0, time.time() - 600)
        for f in (FR / s["id"]).glob("*.png"):
            if f.stat().st_mtime >= cut: f.unlink()
        time.sleep(20)                                   # let the driver recover
    elif stop.is_set(): bad = "stopped, the disk is nearly full"
    elif p.returncode: bad = f"exit code {p.returncode}"
    done = n0 - len(png_missing(s)); dt = time.time() - t0
    print(f"{time.strftime('%H:%M')} {s['id']} +{done} frames {dt/60:.1f} min {dt/max(1,done):.1f} s/frame {'PROBLEM: ' + bad if bad else 'ok'}", flush=True)
    return not bad


def one(s):
    for _ in range(4):
        if not missing(s): break
        if not room(s): return None
        try: store.begin_frames(s["id"])
        except PermissionError as e: print(f"{s['id']}: NOT RENDERED, {e}", flush=True); return s["id"]
        attempt(s)
        if stop.is_set(): return None
    if missing(s): return s["id"]
    import render_full as R
    again = store.pngs(s["id"]) and not png_missing(s) and s["row"] not in R.KEEP_PNG_ROWS   # stopped between check and delete: encode and check again, then delete
    if clip(s) != "good" or again: closing.append((s, closer.submit(close, s)))
    return None


# ---- finished sub-shots: one at a time, in the background
closer, closing, redo = ThreadPoolExecutor(1), [], []       # redo: sub-shots with suspect frames to render once more, before the next new one
PNG_GB = 3.4e-3                                          # largest frame measured, with a little to spare


def room(s):
    """Enough disk for this sub-shot? Waits for clips that are still being closed first: they free space."""
    need = store.MIN_FREE_GB + len(png_missing(s)) * PNG_GB
    while store.free_gb() < need and not stop.is_set():
        if all(f.done() for _, f in closing):
            if store.free_gb() < need:
                stop.set(); print(f"{s['id']}: needs {need - store.MIN_FREE_GB:.1f} GB plus {store.MIN_FREE_GB:.0f} GB in reserve, only {store.free_gb():.1f} GB free", flush=True)
            break
        time.sleep(3)
    return not stop.is_set()


def close(s):
    """verify -> encode -> check -> delete PNGs, as one job in the run_heavy queue."""
    code = store.frames_code(s["id"])
    if code is None: print(f"{s['id']}: PNGS KEPT, made with older or unknown code", flush=True); return False
    r = subprocess.run([sys.executable, str(EP / "run_heavy.py"), str(EP), sys.executable, "render_3d.py", "close", "--only", json.dumps(dict(s, code=code))],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"}, creationflags=store.LOW)
    print("\n".join(l for l in (r.stdout + r.stderr[-800:]).splitlines() if l.strip() and not l.startswith("[run_heavy]")), flush=True)
    if r.returncode == 5: redo.append(s)
    return r.returncode in (0, 5)


def settle(s):
    """The check for wrong pictures, before verify. Returns its answer and the thumbnails."""
    import numpy as np
    m = png_missing(s)
    if m: return "missing", None
    try:
        with ThreadPoolExecutor(4) as ex: A = np.array(list(ex.map(check.small, [FR / s["id"] / f"{f:04d}.png" for f in range(1, s["frames"] + 1)])))
    except OSError: return "unreadable", None            # verify names the frames
    return check.settle(s["id"], s["frames"], A)


def strict(s):
    """Second, finer check (blender/check_frames.py). Suspects are moved away and rendered again; a right frame comes out the same twice. 0 clean, 5 render again, 4 hold."""
    d = EP / "out/check_frames" / s["id"]; note = d / "rounds.txt"; n = int(note.read_text()) if note.exists() else 0
    last = n >= 3
    r = subprocess.run([sys.executable, str(EP / "blender/check_frames.py"), s["id"], *([] if last else ["--move"])], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    lines = r.stdout.strip().splitlines(); print("\n".join([l for l in lines if "SUSPECT" in l] or lines[-1:] or [r.stderr[-400:]]), flush=True)
    if r.returncode == 0: note.unlink(missing_ok=True); return 0
    if r.returncode != 1 or not lines or last: print(f"{s['id']}: PNGS KEPT, strict check not settled", flush=True); return 4
    d.mkdir(parents=True, exist_ok=True); note.write_text(str(n + 1)); return 5


def refs(L):
    """First, middle and last frame, 480x270, one Blender per sub-shot through the queue. A note with the code's fingerprint makes them valid."""
    todo = [s for s in L if not check.ref_current(s["id"], s["frames"])]; failed = []; t0 = time.time()
    print(f"{len(L) - len(todo)} references current, {len(todo)} to render", flush=True); LOG.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(todo):
        d = check.REF_DIR / s["id"]; want = check.ref_frames(s["frames"]); code = store.code_print(s["id"]); lock = acquire(); t = time.time()
        d.mkdir(parents=True, exist_ok=True); (d / "ref.json").unlink(missing_ok=True); [p.unlink() for p in d.glob("*.tmp.png")]
        try:
            r = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", str(EP / "blender/refs.py"), "--", f"shots_{s['group']}", s["id"], ",".join(map(str, want))],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", timeout=900)
            out = r.stdout; bad = next((l.strip() for l in out.splitlines() if any(b in l for b in BAD)), None) or (f"exit code {r.returncode}" if r.returncode else None)
        except subprocess.TimeoutExpired as e: out, bad = str(e.stdout or ""), "no result after 900 s"
        lock.close(); (LOG / f"{s['id']}.refs.log").write_text(out, encoding="utf-8")
        new = [d / f"{f:04d}.tmp.png" for f in want]
        if not bad and not all(p.exists() for p in new): bad = "a still is missing"
        if not bad and store.code_print(s["id"]) != code: bad = "the code changed during the render"
        if bad: failed.append(s["id"])
        else:
            for f, p in zip(want, new): os.replace(p, d / f"{f:04d}.png")
            store._write(d / "ref.json", {"code": code, "frames": s["frames"]})
        print(f"{i + 1}/{len(todo)} {s['id']} {time.time() - t:.0f}s {'PROBLEM: ' + bad if bad else 'ok'}", flush=True)
    print(f"REFERENCES {'FAILED: ' + ', '.join(failed) if failed else 'READY'}, {(time.time() - t0) / 60:.0f} min", flush=True); return not failed


def work(L):
    """Suspects first, then the next sub-shot; at the end wait for the last checks, they may ask for frames again."""
    L, bad, gate = list(L), [], threading.Lock()
    def loop():
        while not stop.is_set():
            with gate: s = redo.pop(0) if redo else L.pop(0) if L else None
            if s: x = one(s); bad.extend([x] if x else [])
            elif all(f.done() for _, f in closing) and not redo: return
            else: time.sleep(1)
    return loop, bad


def verify(L):
    import numpy as np
    from PIL import Image
    ok = True
    def small(p):
        try: return np.asarray(Image.open(p).convert("RGB").resize((96, 54)), float)
        except Exception: return None
    for s in L:
        if clip(s) == "good" and png_missing(s):         # PNGs deleted after the check: the clip is the original now
            import render_full as R
            bad = store.decode_problem(CLIPS / f"{s['id']}.mp4", s["frames"], R.FFMPEG, R.FFPROBE)
            if bad: ok = False; print(s["id"], "CLIP", bad)
            continue
        m = missing(s)
        if m: ok = False; print(s["id"], "MISSING", len(m), m[:8]); continue
        with ThreadPoolExecutor(4) as ex: A = list(ex.map(small, [FR / s["id"] / f"{f:04d}.png" for f in range(1, s["frames"] + 1)]))
        if any(a is None for a in A): ok = False; print(s["id"], "UNREADABLE", [i + 1 for i, a in enumerate(A) if a is None][:8]); continue
        d = np.array([np.abs(b - a).mean() for a, b in zip(A, A[1:])]); real = check.known(s["id"], len(A))   # rendered twice and the same, or accepted by eye
        for i in range(1, len(A) - 1):                   # a frame unlike both neighbours, which resemble each other
            if min(d[i - 1], d[i]) > 4 and np.abs(A[i + 1] - A[i - 1]).mean() < .5 * min(d[i - 1], d[i]) and i + 1 not in real: ok = False; print(s["id"], "ODD FRAME", i + 1)
        P = check.open_pieces(s["id"], np.array(A))
        if P: ok = False; print(s["id"], "SUSPECT", ", ".join(f"{p[0]}-{p[-1]}" for p in P))
        z = np.where(d == 0)[0]
        if len(z): print(s["id"], "identical neighbours at", (z[:8] + 1).tolist())
    print("VERIFY", "PASS" if ok else "FAIL"); return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["run", "status", "verify", "close", "accept", "again", "refs", "sheet"]); ap.add_argument("--only"); ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    if a.cmd == "close":                                 # internal: called by close() through run_heavy.py
        import render_full as R
        s = json.loads(a.only); r, _ = settle(s)
        if r == "render": sys.exit(5)
        if r == "hold": print(f"{s['id']}: PNGS KEPT", flush=True); sys.exit(4)
        x = strict(s)
        if x: sys.exit(x)
        if not verify([s]): print(f"{s['id']}: PNGS KEPT, verify did not pass", flush=True); sys.exit(4)
        if not R.finish(s["id"], s["frames"], s["row"], s["code"]): sys.exit(4)
        check.closed(s["id"]); sys.exit()
    L = every = shots()
    if a.only: L = [s for s in L if s["id"] in a.only.split(",")]
    if a.cmd in ("accept", "again") and not a.only: sys.exit(f"{a.cmd} needs --only")
    if a.cmd == "again":
        for s in L: check.again(s["id"])
        sys.exit()
    if a.cmd == "accept":
        for s in L: check.accept(s["id"]); print(f"{s['id']}: accepted, 'run' goes on with it")
        sys.exit()
    if a.cmd == "sheet": print(*check.sheet([s["id"] for s in L]) or ["no suspect frames"]); sys.exit()
    if a.cmd == "refs": sys.exit(not refs(L))
    if a.cmd == "verify": sys.exit(not verify(L))
    todo = sum(len(missing(s)) for s in L); print(f"{len(L)} sub-shots, {sum(s['frames'] for s in L)} frames, {todo} to do", flush=True)
    st = {s["id"]: clip(s) for s in L}; wait = [s["id"] for s in L if st[s["id"]] != "good" and not missing(s)]; left = [i for i in st if st[i] == "good" and store.pngs(i)]
    print(f"{sum(v == 'good' for v in st.values())} clips good, {store.free_gb():.1f} GB free", flush=True)
    for name, ids in (("rendered, clip not made yet", wait), ("clip older than its code, will be rendered again", [i for i in st if st[i] == "stale"]), ("good clip, PNGs still on disk", left)):
        if ids: print(f"{name}: {' '.join(ids)}", flush=True)
    old = [s["id"] for s in L if st[s["id"]] != "good" and not check.ref_current(s["id"], s["frames"])]
    if old: print(f"{len(old)} sub-shots without current reference stills (render_3d.py refs), whole-shot errors there may only give a warning: {' '.join(old)}", flush=True)
    if a.cmd == "run":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        loop, failed = work(L)
        with ThreadPoolExecutor(a.workers) as ex: [f.result() for f in [ex.submit(loop) for _ in range(a.workers)]]
        kept = [i for i, r in {s["id"]: f.result() for s, f in closing}.items() if not r]   # waits for the last clips
        pages = check.sheet([s["id"] for s in every]); print("SUSPECT FRAMES, please look: " + ", ".join(map(str, pages)) if pages else "no suspect frames", flush=True)
        if kept: print("CLIP NOT ACCEPTED, PNGs kept: " + ", ".join(kept), flush=True)
        if stop.is_set(): print(f"STOPPED: {store.free_gb():.1f} GB free, {store.MIN_FREE_GB:.0f} GB is the limit. Nothing is lost: make room, then start the same command again.", flush=True); sys.exit(3)
        print("FAILED: " + ", ".join(failed) if failed else "ALL DONE" if not kept else "ALL RENDERED", flush=True); sys.exit(bool(failed or kept))
