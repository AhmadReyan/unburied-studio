"""Measure every music candidate in 5 s steps: level, brightness, and 'thin' tones (narrow lines above 1.2 kHz that hold for over 0.6 s).
usage: scan_music.py <folder> [name ...]"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import signal, ndimage
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
from build_varna_v4_audio import load_audio_stereo, SR
def thin(m, sr=SR):
    """per 0.1 s: how far the strongest narrow line above 1.2 kHz stands over its surroundings, weighted by its level against the total (dB)"""
    f, t, S = signal.stft(m, sr, nperseg=4096, noverlap=0, boundary=None, padded=False); P = np.abs(S) ** 2
    k = (f > 1200) & (f < 9000); H = P[k]; med = ndimage.median_filter(H, (41, 1)) + 1e-14
    prom = 10 * np.log10(H / med + 1e-9); rel = 10 * np.log10(H / (P.sum(0) + 1e-12) + 1e-12)
    line = (prom > 15) & (rel > -22); keep = ndimage.uniform_filter1d(line.astype(float), 7, axis=1) > .8   # same bin for 0.6 s
    return t, keep.any(0), f[k][np.where(line, H, 0).argmax(0)]
if __name__ == "__main__":
    d = Path(sys.argv[1]); want = sys.argv[2:]
    for p in sorted(d.glob("*.mp3")):
        if want and p.stem not in want: continue
        m = load_audio_stereo(p).mean(1); t, bad, fr = thin(m); f, tt, S = signal.stft(m[::3], SR // 3, nperseg=2048, noverlap=0); P = np.abs(S) ** 2
        cen = lambda a, b: (P[:, a:b].sum(1) * f).sum() / (P[:, a:b].sum() + 1e-12); q = 5 * SR; rows = []
        dt = tt[1] - tt[0]
        for i in range(0, len(m) - q // 2, 2 * q):
            s = m[i:i + 2 * q]; a, b = int(i / SR / dt), int((i / SR + 10) / dt); w = (t >= i / SR) & (t < i / SR + 10)
            rows.append(f"{i // SR}:{20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-6):.0f}/{cen(a, b):.0f}" + (f"!{100 * bad[w].mean():.0f}" if bad[w].mean() > .05 else ""))
        print(f"{p.stem} [{len(m) / SR:.0f}s] thin {100 * bad.mean():.0f}% | " + " ".join(rows), flush=True)
