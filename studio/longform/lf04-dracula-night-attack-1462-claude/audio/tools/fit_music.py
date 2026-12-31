"""Choose where each cue enters its track: near the wanted place, but where (1) the notes of the two overlapping pieces agree, (2) the track itself has no hole, (3) no thin tone sits in it.
Reads WANT below, prints the CUES table for build_mix.py. Row: switch frame, track, wanted place in the track at the switch (s), level, overlap (s), share of the overlap before the switch, search range (s), why."""
import os, sys, json
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
from pathlib import Path; import numpy as np; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = sys.argv[:1]
import scan_keys as K, build_mix as B; from scan_music import thin; from scipy import signal, ndimage
SR = B.SR; WANT = json.loads(Path(__file__).with_name("music_want.json").read_text(encoding="utf-8")); NF = 20825
D = {}
def track(nm):
    if nm not in D:
        m = B.load_audio_stereo(B.EP / "audio/music_src" / (nm + ".mp3")).mean(1).astype(np.float32); q = SR // 10; n = len(m) // q; l = 10 * np.log10(ndimage.uniform_filter1d((m[:n * q].reshape(n, q) ** 2).mean(1), 8) + 1e-9)
        f, t, S = signal.stft(m[::4], SR // 4, nperseg=8192, noverlap=8192 - SR // 40); P = np.abs(S); k = (f > 60) & (f < 2000); pc = np.round(12 * np.log2(f[k] / 261.63)).astype(int) % 12; p = np.sqrt(P[k]); p = np.maximum(p - np.median(p, 0), 0); C = np.array([p[pc == i].sum(0) for i in range(12)])
        tt, bad, _ = thin(m); D[nm] = (len(m) / SR, l, C, np.interp(np.arange(n) / 10, tt, bad.astype(float)))   # chroma every 0.1 s
    return D[nm]
def ch(nm, a, b): c = track(nm)[2][:, max(0, int(a * 10)):int(b * 10) + 1].mean(1); c = c - c.mean(); return c / (np.linalg.norm(c) + 1e-9)
def main():
    out = []; prev = None
    for i, (T, nm, want, lev, ov, r, rng, why) in enumerate(WANT):
        a = max(0, T - r * ov * 30); nx = WANT[i + 1] if i + 1 < len(WANT) else None; b = nx[0] + (1 - nx[5]) * nx[4] * 30 if nx else NF; L = (b - a) / 30
        if want == "END": best = ("END", 0, 0); 
        else:
            ln, l, C, bad = track(nm); best = None
            for d in np.arange(-rng, rng + .01, .2):
                o = want - (T - a) / 30 + d
                if o < 0 or o + L > ln - 1: continue
                x = l[int(o * 10):int((o + L) * 10)]; med = np.median(x); hole = np.mean(np.maximum(0, med - 9 - x)); start = max(0, med - 7 - x[:20].mean()); th = bad[int(o * 10):int((o + L) * 10)].mean()
                agree = float(ch(prev[0], prev[1] + (a - prev[2]) / 30, prev[1] + (a - prev[2]) / 30 + ov) @ ch(nm, o, o + ov)) if prev and prev[1] != "END" else 0
                s = agree - .5 * hole - .06 * start - 1.5 * th - .02 * abs(d)
                if best is None or s > best[3]: best = (round(float(o), 1), round(agree, 2), round(float(hole), 2), s)
            assert best, (T, nm, "track too short", L, ln)
        if best[0] == "END": o = track(nm)[0] - L; print(f"    # END agreement {ch(prev[0], prev[1] + (a - prev[2]) / 30, prev[1] + (a - prev[2]) / 30 + ov) @ ch(nm, o, o + ov):.2f}")
        h = lambda n_, o_: K.hits(np.zeros(SR)) if o_ == "END" else 0
        print(f'    ({T}, "{nm}", {json.dumps(best[0])}, {lev}, {ov}, {r}, "{why}"),   # notes agree {best[1]}, holes {best[2]}'); prev = (nm, best[0], a)
main()
