"""Sound of the short: the film's mix until the question is asked (voice, music, effects), then the film's voice-free bed under the ending. -> audio/short1.wav and remotion/public/aether/short1/short1.wav
Needs pyloudnorm-free tools only: ffmpeg for loudness."""
import json, re, shutil, subprocess
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import correlate
EP = Path(__file__).resolve().parent; LF = EP.parents[1] / "longform/lf05-ai-superintelligence-agy"; FF = Path(json.loads((EP.parents[2] / "config.json").read_text())["ffmpeg_dir"]) / "ffmpeg.exe"
R, N = 48000, 1365 * 1600; a, r = sf.read(LF / "audio/master.wav", frames=60 * R, dtype="float32"); assert r == R
subprocess.run([FF, "-y", "-v", "error", "-t", "60", "-i", LF / "audio/bed_only_final.mp3", "-ar", str(R), "-ac", "2", EP / "audio/bed.wav"], check=True); b, _ = sf.read(EP / "audio/bed.wav", dtype="float32")
i, j = int(39.0 * R), int(39.8 * R)                                  # line the bed up with the mix where nobody speaks (after "die.", before "Nobody")
i, j = int(37.4 * R), int(38.85 * R); q = correlate(b[i - 4800:j + 4800].mean(1), a[i:j].mean(1), "valid"); lag = int(np.argmax(q)) - 4800; b = np.roll(b, -lag, 0)
g = np.sqrt((a[i:j] ** 2).mean() / (b[i:j] ** 2).mean()); print("bed lag", lag, "samples, level", round(20 * np.log10(g), 2), "dB, match", round(float(np.corrcoef(a[i:j].mean(1), b[i:j].mean(1))[0, 1]), 3))
t = np.arange(N) / R; k = np.clip((t - 42.32) / .35, 0, 1)[:, None]; lift = 10 ** (np.clip((t - 42.5) / 1.2, 0, 1) * 4 / 20)[:, None]
x = a[:N] * np.cos(k * np.pi / 2) ** 2 + b[:N] * g * lift * np.sin(k * np.pi / 2) ** 2; x *= np.clip((N / R - t) / .45, 0, 1)[:, None] ** .7
def loud(p):
    e = subprocess.run([FF, "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; e = e[e.rfind("Summary"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", e)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", e)[1])
o = EP / "audio/short1.wav"; sf.write(o, x, R, "PCM_24"); l, _ = loud(o); y = x * 10 ** ((-14 - l) / 20); c = 10 ** (-2.2 / 20); m = np.abs(y); y = np.where(m > c * .8, np.sign(y) * (c * .8 + c * .2 * np.tanh((m - c * .8) / (c * .2))), y)
sf.write(o, y, R, "PCM_24"); print("loudness, peak", loud(o), "length", len(y) / R)
d = EP.parents[1] / "remotion/public/aether/short1"; d.mkdir(exist_ok=True); shutil.copy(o, d)
