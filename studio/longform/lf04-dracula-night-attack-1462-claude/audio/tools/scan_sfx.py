import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np; from scan_music import *
for p in sys.argv[1:]:
    m = load_audio_stereo(Path(p)).mean(1); f, t, S = signal.stft(m, SR, nperseg=2048, noverlap=0); P = (np.abs(S) ** 2); tot = P.sum()
    b = [100 * P[(f >= a) & (f < c)].sum() / tot for a, c in ((0, 100), (100, 400), (400, 1500), (1500, 4000), (4000, 24000))]
    l = 20 * np.log10(np.sqrt([np.mean(m[i:i + SR] ** 2) for i in range(0, max(1, len(m) - SR), SR)]) + 1e-9)
    _, bad, fr = thin(m); print(Path(p).name[:44], f"{len(m)/SR:.1f}s level {np.median(l):.0f} (min {l.min():.0f} max {l.max():.0f}) bands<100/400/1500/4000/up", [round(x) for x in b], f"thin {100*bad.mean():.0f}%", f"{np.median(fr[bad]) if bad.any() else 0:.0f}Hz")
