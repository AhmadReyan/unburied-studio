"""For every track, in 10 s steps: level dB, key (note names by chroma, m = minor), hits per second (sharp attacks) and lowest 0.5 s level. scan_keys.py [name ...]"""
import os, sys
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
from pathlib import Path; import numpy as np; from scipy import signal
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import build_mix as B
from scan_music import thin
SR = B.SR; N = "C Db D Eb E F Gb G Ab A Bb B".split(); MA = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]); MI = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
def chroma(m):
    f, t, S = signal.stft(m[::4], SR // 4, nperseg=8192, noverlap=4096); P = np.abs(S); k = (f > 60) & (f < 2000); pc = np.round(12 * np.log2(f[k] / 261.63)).astype(int) % 12; p = np.sqrt(P[k]).mean(1); p = np.maximum(p - np.median(p), 0); return np.array([p[pc == i].sum() for i in range(12)])
def key(c):
    r = [(np.corrcoef(np.roll(q, i), c)[0, 1], N[i] + s) for q, s in ((MA, ""), (MI, "m")) for i in range(12)]; return max(r)
def hits(m):
    q = len(m) // 480; y = B.filt(m, 80, 6000)[:q * 480].reshape(q, 480); e = 10 * np.log10((y ** 2).mean(1) + 1e-9); d = e[3:] - e[:-3]; return len(signal.find_peaks(d, height=7, distance=8)[0]) / (len(m) / SR)
if __name__ == "__main__":
    for p in sorted((B.EP / "audio/music_src").glob("*.mp3")):
        if sys.argv[1:] and p.stem not in sys.argv[1:]: continue
        m = B.load_audio_stereo(p).mean(1); o = []; bad = thin(m); 
        for i in range(0, len(m) - 5 * SR, 10 * SR):
            x = m[i:i + 10 * SR]; r, k = key(chroma(x)); h = len(x) // 24000; lo = 10 * np.log10((x[:h * 24000].reshape(h, -1) ** 2).mean(1).min() + 1e-9); w = (bad[0] >= i / SR) & (bad[0] < i / SR + 10); o.append(f"{i // SR}:{20 * np.log10(B.rms(x)):.0f}/{lo:.0f} {k} h{hits(x):.1f}" + (f" !{100 * bad[1][w].mean():.0f}" if bad[1][w].mean() > .05 else ""))
        print(p.stem, "|", " | ".join(o), flush=True)
