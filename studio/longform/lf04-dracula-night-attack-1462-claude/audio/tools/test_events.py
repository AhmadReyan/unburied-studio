"""Every event as placed in the mix: does it build, how long, how bright, any thin tone, does it repeat? And do hooves end when the horse stands?"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from build_mix import *
W = [(0, k, l, 0, r + " waiting") for r, _, k, l, _ in EVENTS_WAITING]
for f0, kind, level, pan, note, *o in EVENTS + W:
    x = event(f0, kind, o); m = x.mean(1); f, S = signal.welch(m, SR, nperseg=4096)
    e = np.abs(m); last = np.where(e > e.max() * .03)[0][-1] / SR * FPS + f0; r = repeat(m * .05); print(f"{f0:6d} {kind:8s} {len(m)/SR:4.1f}s ends {last:7.0f} finite {np.isfinite(x).all()} >2kHz {100*S[f>2000].sum()/S.sum():3.0f}% thin {lines(m*.05)[0]:3.0f} crest {20*np.log10(e.max()/rms(m)):3.0f} repeat {r[0]:.2f}@{r[1]} {note[:60]}")
