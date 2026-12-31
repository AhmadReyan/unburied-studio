"""python oddframes.py s01 ...  frames that do not fit between their neighbours (the graphics card sometimes saves a wrong picture)"""
import os, sys
from pathlib import Path
import numpy as np
from PIL import Image
for s in sys.argv[1:]:
    F = sorted(Path(os.environ.get("SHORT", Path(__file__).parent)).joinpath("out", "frames", s).glob("[0-9][0-9][0-9][0-9].png"))
    A = np.stack([np.asarray(Image.open(f).convert("RGB").resize((108, 192), Image.BOX), np.float32) for f in F]); n = len(A)
    e = np.array([0] + [np.abs(A[i] - (A[i - 1] + A[i + 1]) / 2).reshape(16, 12, 12, 9, 3).mean((1, 3, 4)).max() for i in range(1, n - 1)] + [0]); m = np.median(e)
    d = np.abs(np.diff(A, axis=0)).mean((1, 2, 3)); print(s, n, "frames, median", round(float(m), 2), "odd:", [(int(i) + 1, round(float(e[i]), 1)) for i in np.argsort(-e)[:6] if e[i] > max(3 * m, 1.5)], "ends", d[:2].round(2), d[-2:].round(2), "min step", d.min().round(3))
