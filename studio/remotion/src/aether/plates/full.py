"""Full-size plates, one Blender at a time: render a scene to public/aether/plates_full, check every picture (size, black, empty, same picture as the preview), and only then replace the previews in plates/.
Run from the episode folder: ../../.venv/Scripts/python.exe ../../remotion/src/aether/plates/full.py [force] [scene ...]. Can be stopped and run again."""
import os, re, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve(); EP = HERE.parents[4] / "longform" / "lf05-ai-superintelligence-agy"; P = HERE.parents[3] / "public/aether/plates"; Q = P.with_name("plates_full"); Q.mkdir(exist_ok=True)
DIG = [f"digit_{i}" for i in range(10)]
S = dict(heads=["heads_off", "heads_on"], well=["well"], blocks=["cell_bone", "cell_smoke", "cell_clay", "cell_ember", "bars"], bust=["bust_off", "bust_on"], doors=["doors_off", "doors_L", "doors_R"], climb=["climb_off", "climb_on"], digits=DIG, p97=["p97_off", "p97_on"],
         dogs=["dogs_white", "dogs_amber"], dogs2=["dogs2_off", "dogs2_on"], goals=["goals_off", "goals_on"], rule=["rule_off", "rule_on"], paths=80, tiles2=["tiles2_off", "tiles2_on"], screen=["screen_off", "screen_on"], timeline=["timeline_off", "timeline_on"], endwall=["endwall_off", "endwall_on"], trio=60)
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)
def names(sc): return [f"{sc}/{i:03d}.jpg" for i in range(S[sc])] if isinstance(S[sc], int) else [f"{n}.png" for n in S[sc]]
def fault(n, sc=""):
    """'' or what is wrong with a full-size picture, judged against its preview"""
    f, d = Q / n, P / n
    if not f.exists(): return "missing"
    try: a = Image.open(f).convert("RGB"); a.load(); b = Image.open(d).convert("RGB")
    except Exception as e: return f"unreadable {e}"
    if a.width < 1.0 * b.width or (b.width < 1000 and a.width < 2 * b.width): return f"size {a.size}"
    x, y = (np.asarray(i.resize((192, 108), Image.Resampling.BOX)).astype(float) for i in (a, b)); m = x.mean()
    if m < .35 * y.mean() or x.std() < .35 * y.std(): return f"dark or empty: mean {m:.1f} against {y.mean():.1f}"
    e = np.abs(x - y).mean()
    return f"differs from the preview by {e:.1f}" if e > (.6 if sc == "paths" and "strict" in sys.argv else 6) else ""
def run(sc):
    p = subprocess.Popen([sys.executable, "blender/run_blender.py", str(HERE.with_name("make_plates.py")), sc], cwd=EP, stdout=open(EP / f"out/full_{sc}.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    t = time.time()
    while p.poll() is None:
        time.sleep(5); new = max([f.stat().st_mtime for f in Q.rglob("*") if f.is_file()] + [t])
        if time.time() - new > 45 * 60: subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True); log(sc, "no new picture for 45 min, stopped"); return
def bad_log(sc): return [l[:160] for l in (EP / f"out/full_{sc}.log").read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"DEVICE_LOST|VK_ERROR|BLACK FRAME|SCENE FAILED|out of memory", l, re.I)]
for sc in [a for a in sys.argv[1:] if a in S] or list(S):
    if "force" not in sys.argv and all((P / n).exists() and Image.open(P / n).width >= (2112 if sc not in ("blocks", "digits") else 160 if "cell" in n else 400) for n in names(sc)): log(sc, "already full size"); continue
    for go in range(3):
        t = time.time(); run(sc); w = {n: q for n in names(sc) if (q := fault(n, sc))}; b = bad_log(sc); log(sc, f"try {go + 1}: {time.time() - t:.0f}s,", len(names(sc)) - len(w), "good,", len(w), "bad", list(w.items())[:4], "LOG", b[:3])
        if not w and not b: break
        for n, q in w.items():
            if q != "missing" and not q.startswith("differs"): (Q / n).unlink()
    if w: log(sc, "LEFT AS PREVIEW"); continue
    for n in names(sc) + [f"{sc}.json"]:
        if (Q / n).exists(): (P / n).parent.mkdir(exist_ok=True); os.replace(Q / n, P / n)
    log("SWAPPED", sc)
log("ALL DONE")
