import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from build_mix import *
for a, b, k, r0, r1 in ((6755, 6870, "march", 6755, 6867), (7609, 7930, "march", 7609, 7924), (12370, 12600, "wind", 12376, 12504)):
    x = amb(k, (b - a) * 1600, np.random.default_rng([a, b, len(k)])); x = x / rms(x.mean(1)) * .02; m = x.mean(1)
    print(k, a, "raw bed, no ducking: whole", repeat(m), "row", repeat(m[(r0 - a) * 1600:(r1 - a) * 1600]))
for i in range(10):
    s = raw(f"k/footstep0{i}"); e = ndimage.uniform_filter1d(np.abs(s), 480); print(i, round(len(s) / SR, 2), [round(p / SR, 3) for p in signal.find_peaks(e, height=e.max() * .3, distance=1500)[0]], end=" | ")
