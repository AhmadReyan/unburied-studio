"""Unattended final render of all 3D sub-shots -> out/frames/<id>/%04d.png. Resumable: run it again after any stop.
  render_3d.py run [--only s01a,s02a] [--workers 1]     render what is missing
  render_3d.py status                                   frames done, remaining, seconds per frame so far
  render_3d.py verify [--only ...]                      missing, blank or odd frames
Guards: a GPU driver reset (DEVICE_LOST) makes Blender save wrong pictures and a hang saves none. Both kill the process;
every frame that attempt wrote in its last 10 minutes is deleted and rendered again. The PC is kept awake while running."""
import argparse, ctypes, json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
EP = Path(__file__).resolve().parent; sys.path.insert(0, str(EP / "blender"))
from run_blender import BLENDER, acquire
FR, LOG = EP / "out/frames", EP / "out/logs"
BAD = ("DEVICE_LOST", "Failed to create", "Out of memory", "out of memory", "EXCEPTION_ACCESS")
STALL = 420                                              # seconds without a new frame (scene builds take up to ~2 min)
GROUPS = ("haul", "walls", "guns", "sea", "assault")


def shots():
    c = EP / "out/shots_list.json"; files = [EP / f"blender/shots_{g}.py" for g in GROUPS]
    if not c.exists() or c.stat().st_mtime < max(f.stat().st_mtime for f in files):
        out = []
        for g, f in zip(GROUPS, files):
            t = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", str(f), "--", "list"], capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert t.returncode == 0, t.stdout[-1500:] + t.stderr[-1500:]
            out += [dict(s, group=g) for s in json.loads(next(l for l in t.stdout.splitlines() if l.startswith("[{")))]
        c.parent.mkdir(exist_ok=True); c.write_text(json.dumps(sorted(out, key=lambda s: (s["row"], s["at"])), indent=1))
    L = json.loads(c.read_text()); rows = {r["id"]: r for r in json.loads((EP / "shots_raw.json").read_text(encoding="utf-8")) if r["kind"] == "3D"}
    for r, row in rows.items():
        at = 0
        for s in (s for s in L if s["row"] == r):
            assert s["at"] == at, f"{s['id']} starts at {s['at']}, expected {at}"; at += s["frames"]
        assert at == row["frames"], f"{r}: {at} frames, needs {row['frames']}"
    return L


def missing(s): return [f for f in range(1, s["frames"] + 1) if not ((p := FR / s["id"] / f"{f:04d}.png").exists() and p.stat().st_size > 20000)]


def attempt(s):
    LOG.mkdir(parents=True, exist_ok=True); t0 = last = time.time(); n0 = len(missing(s)); bad = None; lock = acquire()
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
            time.sleep(3); k = len(missing(s))
            if k != n: n, last = k, time.time()
            if hit: bad = hit[0]
            elif time.time() - last > STALL: bad = f"no new frame for {STALL} s"
            if bad: p.kill(); break
        p.wait(); th.join(5); bad = bad or (hit[0] if hit else None)
    lock.close()
    if bad:
        cut = max(t0, time.time() - 600)
        for f in (FR / s["id"]).glob("*.png"):
            if f.stat().st_mtime >= cut: f.unlink()
        time.sleep(20)                                   # let the driver recover
    elif p.returncode: bad = f"exit code {p.returncode}"
    done = n0 - len(missing(s)); dt = time.time() - t0
    print(f"{time.strftime('%H:%M')} {s['id']} +{done} frames {dt/60:.1f} min {dt/max(1,done):.1f} s/frame {'PROBLEM: ' + bad if bad else 'ok'}", flush=True)
    return not bad


def one(s):
    for _ in range(4):
        if not missing(s): return None
        attempt(s)
    return s["id"] if missing(s) else None


def verify(L):
    import numpy as np
    from PIL import Image
    ok = True
    def small(p):
        try: return np.asarray(Image.open(p).convert("RGB").resize((96, 54)), float)
        except Exception: return None
    for s in L:
        m = missing(s)
        if m: ok = False; print(s["id"], "MISSING", len(m), m[:8]); continue
        with ThreadPoolExecutor(4) as ex: A = list(ex.map(small, [FR / s["id"] / f"{f:04d}.png" for f in range(1, s["frames"] + 1)]))
        if any(a is None for a in A): ok = False; print(s["id"], "UNREADABLE", [i + 1 for i, a in enumerate(A) if a is None][:8]); continue
        d = np.array([np.abs(b - a).mean() for a, b in zip(A, A[1:])])
        for i in range(1, len(A) - 1):                   # a frame unlike both neighbours, which resemble each other
            if min(d[i - 1], d[i]) > 4 and np.abs(A[i + 1] - A[i - 1]).mean() < .5 * min(d[i - 1], d[i]): ok = False; print(s["id"], "ODD FRAME", i + 1)
        z = np.where(d == 0)[0]
        if len(z): print(s["id"], "identical neighbours at", (z[:8] + 1).tolist())
    print("VERIFY", "PASS" if ok else "FAIL"); return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["run", "status", "verify"]); ap.add_argument("--only"); ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args(); L = shots()
    if a.only: L = [s for s in L if s["id"] in a.only.split(",")]
    if a.cmd == "verify": sys.exit(not verify(L))
    todo = sum(len(missing(s)) for s in L); print(f"{len(L)} sub-shots, {sum(s['frames'] for s in L)} frames, {todo} to do", flush=True)
    if a.cmd == "run":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        with ThreadPoolExecutor(a.workers) as ex: failed = [x for x in ex.map(one, L) if x]
        print("FAILED: " + ", ".join(failed) if failed else "ALL DONE", flush=True); sys.exit(bool(failed))
