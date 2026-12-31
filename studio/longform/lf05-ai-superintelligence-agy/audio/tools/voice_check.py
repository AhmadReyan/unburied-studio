"""Voice alone: harsh s sounds and the 'Alert cancelled' line. voice_check.py [other_voice.wav ...] measures the others with the same ruler."""
import json, sys; from pathlib import Path; import numpy as np, soundfile as sf; from scipy import signal
EP = Path(__file__).resolve().parents[2]
def sib(p, parts=None):
    x, sr = sf.read(str(p), dtype="float32", always_2d=True); m = x.mean(1); h = sr // 100; n = len(m) // h
    B = lambda lo, hi: np.sqrt((signal.sosfilt(signal.butter(4, (lo, hi), "band", fs=sr, output="sos"), m)[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9
    a, s, mid = B(100, 14000), B(5000, 10000), B(300, 4000); talk = a > np.sqrt(np.mean(a[a > a.max() * .03] ** 2)) * .1; V = 20 * np.log10(np.sqrt(np.mean(a[talk] ** 2))); L = 20 * np.log10(s) - V
    hot = talk & (s > mid * 1.4); pk = L[hot]; f, S = signal.welch(m, sr, nperseg=8192); tot = S[(f > 100)].sum()
    over = np.where(hot & (L > 3))[0]; t = [round(float(i) / 100, 2) for k, i in enumerate(over) if k == 0 or i - over[k - 1] > 15]
    return dict(file=Path(p).name if Path(p).parent.name != "audio" else Path(p).parents[1].name, speaking_dbfs=round(float(V), 1), s_share_of_talk_pct=round(100 * float(hot.sum() / talk.sum()), 1), s_level_vs_speech_db=dict(median=round(float(np.median(pk)), 1), p95=round(float(np.percentile(pk, 95)), 1), max=round(float(pk.max()), 1)), energy_5_10k_pct=round(100 * float(S[(f >= 5000) & (f < 10000)].sum() / tot), 2), over_3db_count=len(t), over_3db_at_s=t[:20])
if __name__ == "__main__":
    for p in [EP / "audio/voice.wav"] + sys.argv[1:]: print(json.dumps(sib(p)))
    x, sr = sf.read(str(EP / "audio/voice.wav"), always_2d=True); m = x.mean(1)
    for r in json.loads((EP / "shots_raw.json").read_text(encoding="utf-8")):
        for p in r["paras"]:
            if p["speaker"] or r["id"] in ("s01", "s02", "s49"): a, b = p["words"][0][1], p["words"][-1][2]; s = m[int(a * sr):int((b + .3) * sr)]; bg = m[int((a - .25) * sr):int((a - .05) * sr)]; print(r["id"], p["speaker"] or "narrator", p["text"][:30], "level", round(20 * np.log10(np.sqrt((s ** 2).mean())), 1), "peak", round(20 * np.log10(np.abs(s).max()), 1), "noise before", round(20 * np.log10(np.sqrt((bg ** 2).mean()) + 1e-7), 1))
