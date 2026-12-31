"""Listen to the narration with Whisper and compare with the script, line by line.  check_voice.py <part> <parts> [text the line must contain ...]"""
import json, re, sys, difflib, numpy as np, soundfile as sf
from pathlib import Path
from faster_whisper import WhisperModel
from scipy.signal import resample_poly
A = Path(__file__).resolve().parent; P, N = int(sys.argv[1]), int(sys.argv[2])
rows = [p for r in json.loads((A.parent / "shots_raw.json").read_text(encoding="utf-8")) for p in r["paras"]][P::N]
if sys.argv[3:]: rows = [p for p in rows if any(k in p["text"] for k in sys.argv[3:])]
a, sr = sf.read(str(A / "voice.wav")); a = a.mean(1); m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=2)
norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower().replace("-", " ")).split()
for p in rows:
    x = resample_poly(a[int((p["start_s"] - .1) * sr):int((p["end_s"] + .25) * sr)], 1, sr // 16000).astype("f4")
    h = " ".join(s.text for s in m.transcribe(x, beam_size=1)[0]); u, v = norm(p["text"]), norm(h)
    d = [f"{' '.join(u[i:j])!r}->{' '.join(v[k:l])!r}" for t, i, j, k, l in difflib.SequenceMatcher(None, u, v).get_opcodes() if t != "equal"]
    if d: print(f"{p['start_s']:7.1f}", "; ".join(d), flush=True)
print("done", len(rows))
