"""Run a Blender script through a two-slot queue. Usage: python run_blender.py script.py [args...]"""
import msvcrt, os, subprocess, sys, tempfile, time
from pathlib import Path
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
SLOTS = 2

def acquire():
    d = Path(tempfile.gettempdir())
    while True:
        for i in range(SLOTS):
            fh = open(d / f"unburied_blender_{i}.lock", "a+")
            try:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)   # released by the OS if we die
                return fh
            except OSError:
                fh.close()
        time.sleep(1)

if __name__ == "__main__":
    script = Path(sys.argv[1]).resolve()
    lock = acquire()
    t = time.time()
    r = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", str(script), "--", *sys.argv[2:]],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    out = r.stdout.splitlines()
    print("\n".join(out if r.returncode else [l for l in out if not l.startswith(("Fra:", "Blender 5"))][-60:]))
    print(f"[run_blender] exit={r.returncode} {time.time()-t:.1f}s")
    lock.close()
    sys.exit(r.returncode)
