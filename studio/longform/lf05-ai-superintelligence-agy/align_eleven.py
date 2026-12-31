"""ElevenLabs takes (audio/eleven/*.mp3) -> one clip per script line + word times (audio/eleven/<take>.json).
Whisper hears the take, its words are matched to the script words, and each cut falls in the quietest spot between two lines."""
import difflib, json, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel
EP = Path(__file__).resolve().parent; sys.path.insert(0, str(EP.parents[1] / "scripts"))
from build_varna_v4_audio import FFMPEG, SR
D = EP / "audio/eleven"; norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
rows = json.loads((EP / "shots_raw.json").read_text(encoding="utf-8"))
takes = {f"ch{c}": [p["text"] for r in rows if r["chapter"] == c for p in r["paras"] if not p["speaker"]] for c in range(1, 7)}
takes["aether"] = [p["text"] for r in rows for p in r["paras"] if (p["speaker"] or "").startswith("AETHER")]
for v in "ab": takes[f"vance_{v}"] = [p["text"] for r in rows for p in r["paras"] if (p["speaker"] or "").startswith("VANCE")]
want = sys.argv[1:] or [k for k in takes if (D / f"{k}.mp3").exists()]
m = None
for k in want:
    out = {}
    raw = subprocess.run([str(FFMPEG), "-v", "error", "-i", str(D / f"{k}.mp3"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
    a = np.frombuffer(raw, "f4").astype(float); sf.write(str(D / f"{k}.wav"), a, SR, subtype="PCM_24")
    hf = D / f"{k}.heard"                                  # what whisper heard is kept: a new cut does not need a new listen
    if not hf.exists():
        m = m or WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=4)
        seg, _ = m.transcribe(str(D / f"{k}.mp3"), language="en", word_timestamps=True, beam_size=1, condition_on_previous_text=False)
        hf.write_text(json.dumps([(norm(w.word), float(w.start), float(w.end)) for s in seg for w in s.words if norm(w.word)]))
    heard = json.loads(hf.read_text())
    toks = [(i, w) for i, t in enumerate(takes[k]) for w in t.split()]; ws = [norm(w) for _, w in toks]
    q = difflib.SequenceMatcher(None, ws, [h[0] for h in heard], autojunk=False); T = [None] * len(toks)
    for op, i0, i1, j0, j1 in q.get_opcodes():
        if op == "equal":
            for i, j in zip(range(i0, i1), range(j0, j1)): T[i] = [heard[j][1], heard[j][2]]
        else:
            print(f"  {k}: script '{' '.join(ws[i0:i1])}' heard '{' '.join(h[0] for h in heard[j0:j1])}'")
            if i1 > i0 and j1 > j0:                       # same place, other spelling: share the heard span by word length
                s, e = heard[j0][1], heard[j1 - 1][2]; L = np.cumsum([0] + [max(1, len(w)) for w in ws[i0:i1]]) / sum(max(1, len(w)) for w in ws[i0:i1])
                for n, i in enumerate(range(i0, i1)): T[i] = [s + (e - s) * L[n], s + (e - s) * L[n + 1]]
    for i, t in enumerate(T):                             # never heard: squeeze between the neighbours
        if t is None:
            p = T[i - 1][1] if i else 0; n = next((x[0] for x in T[i + 1:] if x), len(a) / SR); T[i] = [p, max(p + .05, min(n, p + .3))]
    h = int(.01 * SR); e = np.sqrt(np.convolve(a ** 2, np.ones(4 * h) / (4 * h), "same"))[::h]
    sent = [i for i in range(1, len(toks)) if toks[i - 1][1][-1] in ".,?!:"]; first = {next(i for i, (l, _) in enumerate(toks) if l == n) for n in range(1, len(takes[k]))}; cuts = [0.]
    for f in sent:                                         # after a stop, the next word starts where the sound starts, not where whisper guesses
        lo, hi = T[f - 1][0] + .08, (T[f + 1][0] if f + 1 < len(T) else len(a) / SR); x0 = int(lo * 100); q0 = np.r_[0, (e[x0:max(x0 + 5, int(hi * 100))] < .006).astype(int), 0]; d = np.diff(q0)
        r0, r1 = np.where(d == 1)[0], np.where(d == -1)[0]
        if len(r0):
            j = np.argmax(r1 - r0); s0, s1 = (x0 + r0[j]) / 100, (x0 + r1[j]) / 100
            if s1 - s0 > .12: T[f - 1][1] = min(T[f - 1][1], s0 + .03) if T[f - 1][1] > s0 else T[f - 1][1]; T[f][0] = s1 - .01; T[f][1] = max(T[f][1], min(s1 + .08, hi))
        if f in first: assert len(r0), f"no silence before: {toks[f]}"; cuts.append(max((s0 + s1) / 2, s1 - .25))
    cuts.append(len(a) / SR); worst = 0
    for n, text in enumerate(takes[k]):
        s, z = cuts[n], cuts[n + 1]; idx = [i for i, (l, _) in enumerate(toks) if l == n]; lvl = e[min(len(e) - 1, int(s * 100))]; worst = max(worst, lvl if n else 0)
        out[f"{k}|{text}"] = {"wav": f"{k}.wav", "s": round(s, 3), "e": round(z, 3), "words": [[toks[i][1], round(max(0, T[i][0] - s), 3), round(T[i][1] - s, 3)] for i in idx]}
    print(k, f"{len(a)/SR:.1f}s lines {len(takes[k])} heard {len(heard)}/{len(toks)} match {q.ratio():.3f} loudest cut {worst:.4f}", flush=True)
    (D / f"{k}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
