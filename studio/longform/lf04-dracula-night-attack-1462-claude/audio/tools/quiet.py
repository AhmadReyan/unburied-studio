"""Quiet stretches of a background file: quiet.py <file> [level dB] [seconds]. 0.1 s steps, up to the end screen's final fade."""
import sys; from pathlib import Path; import numpy as np; sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
from build_varna_v4_audio import load_audio_stereo, SR
def stretches(x, thr, secs, end=None):
    q = SR // 10; n = len(x) // q; l = 20 * np.log10(np.sqrt((x[:n * q].reshape(n, q) ** 2).mean(1)) + 1e-9); n = n if end is None else min(n, int(end * 10)); o = []; i = 0
    while i < n:
        j = i
        while j < n and l[j] < thr: j += 1
        if j > i and (j - i) / 10 >= secs: o.append((round(i / 10, 1), round((j - i) / 10, 1), round(float(l[i:j].min()), 1)))
        i = max(j, i + 1)
    return o
def dips(x, lim, end=None):
    """Places where the 0.1 s level is more than lim dB under the median of the 4 s around it: (time s, depth dB)."""
    q = SR // 10; n = len(x) // q; l = 20 * np.log10(np.sqrt((x[:n * q].reshape(n, q) ** 2).mean(1)) + 1e-9); n = n if end is None else min(n, int(end * 10)); o = []
    for i in range(20, n - 20):
        d = float(np.median(l[i - 20:i + 21]) - l[i])
        if d > lim:
            if o and i / 10 - o[-1][0] < .7: o[-1] = max(o[-1], (i / 10, round(d, 1)), key=lambda v: v[1])
            else: o.append((i / 10, round(d, 1)))
    return o
if __name__ == "__main__":
    x = load_audio_stereo(Path(sys.argv[1])).mean(1); print([s for s in stretches(x, float(sys.argv[2]), float(sys.argv[3]), 688)]); print('dips over 10 dB:', dips(x, 10, 688))
