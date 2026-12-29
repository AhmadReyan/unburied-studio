"""One-at-a-time queue for memory-hungry non-Blender work (Remotion stills/renders, tsc). Usage: run_heavy.py <cwd> <command...>"""
import msvcrt, shutil, subprocess, sys, tempfile, time
from pathlib import Path
fh = open(Path(tempfile.gettempdir()) / "unburied_heavy.lock", "a+")
while True:
    try: fh.seek(0); msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1); break
    except OSError: time.sleep(1)
cmd = sys.argv[2:]; cmd[0] = shutil.which(cmd[0]) or cmd[0]; t = time.time()
r = subprocess.run(cmd, cwd=sys.argv[1]); print(f"[run_heavy] exit={r.returncode} {time.time()-t:.1f}s"); sys.exit(r.returncode)
