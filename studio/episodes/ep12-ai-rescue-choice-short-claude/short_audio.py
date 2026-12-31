"""python short_audio.py <episode folder>   reads audio.json {n, frames, seg, music, from}: the film's voice, effects and room tone in a new order, one unbroken piece of music under all of it.
music "film" = the film's own music, for a short that keeps the order of the film. -> audio/short.wav, remotion/public/aether/short<n>/short.wav"""
import json, re, shutil, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
EP = Path(__file__).resolve().parents[1] / sys.argv[1]; Q = json.loads((EP / "audio.json").read_text()); LF = EP.parents[1] / "longform/lf05-ai-superintelligence-agy"; FF = Path(json.loads((EP.parents[2] / "config.json").read_text())["ffmpeg_dir"]) / "ffmpeg.exe"; R, S = 48000, 1600
SEG, N = Q["seg"], Q["frames"] * S
rd = lambda f, a, b: sf.read(LF / f, start=a * S, stop=b * S, dtype="float32")[0]
a, b = min(x[0] for x in SEG), max(x[1] for x in SEG); m, v, e = rd("audio/master.wav", a, b), rd("audio/voice.wav", a, b), sum(rd(f"out/audio_qa/{x}.wav", a, b) for x in ("sfx", "amb")); mu = rd("out/audio_qa/music.wav", a, b)
k = np.linalg.lstsq(np.stack([v.ravel(), (e + mu).ravel()], 1), m.ravel(), rcond=None)[0]; res = m - k[0] * v - k[1] * (e + mu); print("gains voice, bed", k.round(3), "rest dB", round(20 * np.log10(res.std() / m.std()), 1))
V, X, p, h = np.zeros((N, 2), np.float32), np.zeros((N, 2), np.float32), 0, 240
for i, (s, t) in enumerate(SEG):
    vv, xx = rd("audio/voice.wav", s, t) * k[0], sum(rd(f"out/audio_qa/{q}.wav", s, t) for q in ("sfx", "amb")) * k[1]; n = len(vv); g = np.ones(n); g[:h] = np.linspace(0, 1, h); g[-h:] = np.linspace(1, 0, h)
    if i == len(SEG) - 1: g[-R // 2:] *= np.linspace(1, 0, R // 2)
    V[p:p + n] += vv * g[:, None]; X[p:p + n] += xx * g[:, None]; p += n
print("voice ends at frame", p / S)
if Q["music"] == "film": M = rd("out/audio_qa/music.wav", SEG[0][0], SEG[0][0] + Q["frames"]) * k[1]
else: subprocess.run([FF, "-y", "-v", "error", "-ss", str(Q["from"]), "-t", str(N / R + 1), "-i", LF / f"audio/music_src/{Q['music']}.mp3", "-ar", str(R), "-ac", "2", EP / "audio/music.wav"], check=True); M, _ = sf.read(EP / "audio/music.wav", dtype="float32")
M = np.pad(M, ((0, max(0, N - len(M))), (0, 0)))[:N]
act = (uniform_filter1d(np.abs(V).mean(1), 2400) > .006).astype(np.float32); act = uniform_filter1d(maximum_filter1d(act, int(.5 * R)), int(.35 * R)); 
if Q["music"] != "film": M = M * 10 ** (-(5.5 * act) / 20)[:, None]; w = act > .9; M = M * V[w].std() / M[w].std() * 10 ** (-17 / 20)      # as in the film: the voice 17 dB over the music, 5.5 dB lift in the pauses
t = np.arange(N) / R; M = M * (np.clip(t / .15, 0, 1) * np.clip((N / R - t) / .6, 0, 1))[:, None]; y = V + X + M
def loud(q):
    s = subprocess.run([FF, "-hide_banner", "-nostats", "-i", q, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; s = s[s.rfind("Summary"):]; return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1])
o = EP / "audio/short.wav"; c = 10 ** (-2.4 / 20)
for _ in range(3):
    sf.write(o, y, R, "PCM_24"); y = y * 10 ** ((-14 - loud(o)[0]) / 20); q = np.abs(y); y = np.where(q > c * .75, np.sign(y) * (c * .75 + c * .25 * np.tanh((q - c * .75) / (c * .25))), y)
sf.write(o, y, R, "PCM_24"); w = act > .9; print("effects under the voice", round(20 * np.log10(V[w].std() / X[w].std()), 1), "| loudness, peak", loud(o), "voice over the rest", round(20 * np.log10(V[w].std() / (X + M)[w].std()), 1), "dB")
d = EP.parents[1] / f"remotion/public/aether/short{Q['n']}"; d.mkdir(exist_ok=True); shutil.copy(o, d)
