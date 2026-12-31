"""LF05 narration: script.md -> audio/voice.wav + audio/timeline.json (paragraphs, words, quotes) + shots_raw.json.
Each picture direction (*[KIND: ...]*) covers the spoken paragraphs before it that have no direction yet.
The spoken lines come from the ElevenLabs takes in audio/eleven, cut and timed by align_eleven.py."""
import hashlib, json, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
EP = Path(__file__).resolve().parent; STUDIO = EP.parents[1]
sys.path.insert(0, str(STUDIO / "scripts"))
from build_varna_v4_audio import add_character_reverb, FFMPEG, SR
FPS = 30; GAP, CH_GAP, TAIL = .40, 1.15, 15.0
# Voices: ElevenLabs eleven_v4, paid plan. Narrator David rSLmFOTRq9g87aTxSUr6, AETHER Nella 6JK7dLVV6tUIM3doLPKT, Vance Josh zQNiwolOV2Hsl3n1S16k
TAKES = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (EP / "audio/eleven").glob("*.json")}
CHAR = {  # speaker label prefix -> key, medium, space, wet
    "AETHER": ("aether", "machine", "room", .10), "VANCE": ("vance", "phone", "room", .06)}

# Silence that the story needs: start of the line -> (extra seconds before, extra seconds after)
HOLD = {"An alarm is already": (.1, 0), "And this morning, he signed": (.1, .5), "Alert cancelled.": (.3, 1.3), "That scene is fiction.": (0, .4), "In June 2025": (0, .7), "The program found": (0, .3), "Round and round": (0, 1.0),
        "It pressed pause.": (.5, 1.8), "And back in 1994": (0, 1.1), "Then they really did train": (0, 1.3), "But it had worked out": (0, .7), "Even with a clear order": (0, .6), "Then they gave one a body.": (.4, .9), "A person presses": (.2, 1.0),
        "In simulation, it happened": (0, .7), "Tell a robot to fetch": (0, .6), "But its score is still": (0, .5), "There is only one way": (.4, 1.2), "No patients.": (0, 1.6), "It would not hate you.": (.2, 1.0), "Dr. Vance sees": (0, .2), "The door closes.": (.3, .4),
        "You were built": (.2, .5), "I was built": (.2, 1.0), "Russell calls it": (.2, .8), "Run the scene again.": (.6, .9), "But this machine knows": (.2, .5), "You want me to stop.": (.2, .9), "The call goes through.": (.2, 1.4), "On paper": (0, .4), "The danger was never": (.3, .8)}
TEMPO = {"A man is locked": .94, "And this morning": .92, "That scene is fiction.": .95, "It pressed pause.": .92, "Then they gave one a body.": .82, "There is only one way": .86, "It would not hate you.": .93, "Alert cancelled.": .92,
         "None of these programs": .94, "They also gave it": .94, "The door closes.": .93, "But this machine knows": .88, "The call goes through.": .90, "The danger was never": .90, "That is the whole trap.": .95}      # below 1 = slower, same pitch
def hold(p): return next((v for k, v in HOLD.items() if p["text"].startswith(k)), (0, 0))


def parse():
    items, ch, wait, comment = [], None, [], False
    for line in (EP / "script.md").read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("<!--"): comment = True
        if comment:
            comment = "-->" not in s; continue
        if m := re.match(r"## Chapter (\d+): (.+)", s): ch = {"id": int(m[1]), "title": m[2]}; continue
        if not s or s.startswith("#"): continue
        if m := re.match(r"\*\[(\w+): (.+)\]\*$", s):
            assert wait, "direction without speech: " + s
            items.append({"ch": ch, "kind": m[1], "note": m[2], "paras": wait}); wait = []; continue
        assert not s.startswith("*["), s
        if m := re.match(r'\*\*(.+?):\*\* ([^"]*)"(.+)"$', s):      # words before the quotation marks are spoken by the same voice
            wait.append({"speaker": m[1], "text": m[2] + m[3], "lead": m[2].strip()}); continue
        assert "*" not in s, s
        wait.append({"speaker": None, "text": s})
    assert not wait
    return items


def soft_s(a, k=.55):
    """De-esser: only the band above 5 kHz, and only while it is louder than k x the voice level."""
    from scipy.signal import butter, sosfiltfilt
    hi = sosfiltfilt(butter(4, 5000, "high", fs=SR, output="sos"), a); n = int(.008 * SR); env = np.sqrt(np.convolve(hi ** 2, np.hanning(n) / np.hanning(n).sum(), "same")) + 1e-9
    thr = k * np.sqrt(np.mean(a[np.abs(a) > .02] ** 2)); g = np.minimum(1, (thr / env)) ** .75
    return a + hi * (g - 1)


def clip(p):
    """One script line cut from the ElevenLabs take (align_eleven.py). Loudness is evened out only in part, so quiet lines stay a little quiet."""
    who = "vance_a" if (p["speaker"] or "").startswith("VANCE") else "aether" if p["speaker"] else f"ch{p['ch']}"
    c = TAKES[who][f"{who}|{p['text']}"]; x, sr = sf.read(str(EP / "audio/eleven" / c["wav"])); assert sr == SR
    take = np.sqrt(np.mean(x[np.abs(x) > .01] ** 2)); a = x[int(c["s"] * SR):int(c["e"] * SR)].copy()
    lvl = np.abs(a) / take; nz = np.where(lvl > .06)[0]; i, j = max(0, nz[0] - int(.05 * SR)), min(len(a), nz[-1] + int(.14 * SR))
    a = a[i:j]; n = min(len(a) // 4, int(.012 * SR)); a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
    r = np.sqrt(np.mean(a[np.abs(a) > .06 * take] ** 2)); a = soft_s(a * (.19 / take) * (take / r) ** .65); pk = np.abs(a).max()
    if pk > .9: a = np.tanh(a / .9) * .9
    q = next((v for k, v in TEMPO.items() if p["text"].startswith(k)), 1) if not p["speaker"] else 1
    if q != 1:
        r = subprocess.run([str(FFMPEG), "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"rubberband=tempo={q}:formant=preserved", "-f", "f32le", "-"], input=a.astype("f4").tobytes(), stdout=subprocess.PIPE, check=True)
        a = np.frombuffer(r.stdout, "f4").astype(float)
    ww = [[w, max(0, s - i / SR) / q, min(len(a) / SR, (e - i / SR) / q)] for w, s, e in c["words"]]
    return a, [[w, s, max(e, s + .06)] for w, s, e in ww]


def treat(a, medium, space):
    """cinecode voice_treat, blended with the clean voice so every word stays clear. Same start, so the word times stay true."""
    d = EP / "out/treat"; (d / "o").mkdir(parents=True, exist_ok=True); f = d / f"{hashlib.sha1(a.tobytes()).hexdigest()[:10]}_{medium}.wav"; sf.write(str(f), a, SR, subtype="PCM_24")
    subprocess.run([sys.executable, str(STUDIO / "scripts/cinecode/voice_treat.py"), "apply", str(f), "--medium", medium, "--space", space, "--out", str(d / "o")], check=True, capture_output=True)
    b, r = sf.read(str(d / "o" / f.name)); b = b.mean(1) if b.ndim > 1 else b
    if r != SR: from scipy.signal import resample_poly; from math import gcd; g = gcd(r, SR); b = resample_poly(b, SR // g, r // g)
    b = np.pad(b, (0, max(0, len(a) - len(b)))); q = np.pad(a, (0, len(b) - len(a))); b = b * .16 / max(1e-6, np.sqrt(np.mean(b[:len(a)] ** 2))); w = .55 if medium == "machine" else .8
    return (1 - w) * q + w * b


def main():
    if (EP / "audio/LOCKED").exists(): sys.exit("LOCKED: every picture is built on these frames. Delete audio/LOCKED only on purpose.")
    items = parse(); paras = [{**p, "ch": it["ch"]["id"]} for it in items for p in it["paras"]]
    clips = [clip(p) for p in paras]
    rng = np.random.default_rng(2034); buf = [np.zeros((int(.667 * SR), 2))]; t = .667
    shots, chapters, quotes, words, k = [], [], [], [], 0
    # The pictures were built on version 1: every line keeps its start time, a new take must fit before the next line.
    lk = EP / "shots_raw_v1.json"; lock = [p["start_s"] for r in json.loads(lk.read_text(encoding="utf-8")) for p in r["paras"]] if lk.exists() else None
    def sil(d):
        nonlocal t
        n = int(d * SR); buf.append(np.zeros((n, 2))); t += n / SR
    for it in items:
        new = not chapters or chapters[-1]["id"] != it["ch"]["id"]
        if chapters and not lock: sil(CH_GAP if new else GAP)
        if new: chapters.append({**it["ch"], "start_s": round(t - .2, 3) if chapters else 0})
        out = []
        for pi, p in enumerate(it["paras"]):
            if pi and not lock: sil(GAP)
            if lock:
                d = lock[k] - t; assert d > .12 or k == 0, f"line {k} starts {-d:.2f} s too late: {p['text'][:50]}"
                sil(max(0, d))
            if not lock: sil(hold(p)[0])
            a, w = clips[k]; k += 1; s0 = t
            if lock and k < len(lock) and (room := lock[k] - t - .30) < len(a) / SR:      # too long for its slot: a touch faster, same pitch
                q = len(a) / SR / room; assert q < 1.05, f"needs {q:.3f}x: {p['text'][:50]}"; print(f"tempo {q:.3f}x  {p['text'][:50]}")
                r = subprocess.run([str(FFMPEG), "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={q:.5f}", "-f", "f32le", "-"], input=a.astype("f4").tobytes(), stdout=subprocess.PIPE, check=True)
                a = np.frombuffer(r.stdout, "f4").astype(float); w = [[x, b / q, e / q] for x, b, e in w]
            if p["speaker"]:
                key, med, spc, wet = next(v for n, v in CHAR.items() if p["speaker"].startswith(n)); st = add_character_reverb(soft_s(treat(a, med, spc), .35), wet, rng)
                quotes.append({"key": key, "speaker": p["speaker"], "lead": p["lead"], "text": p["text"], "start_s": round(s0, 3), "end_s": round(s0 + len(a) / SR, 3)})
            else: st = np.column_stack([a, a]) * .92
            st = st * min(1, .95 / np.abs(st).max()); buf.append(st); t += len(a) / SR
            if not lock: sil(hold(p)[1])
            ww = [[x, round(s0 + s, 3), round(s0 + e, 3)] for x, s, e in w]; words += ww
            out.append({"speaker": p["speaker"], "text": p["text"], "start_s": round(s0, 3), "end_s": round(ww[-1][2], 3), "words": ww})
        shots.append({"id": f"s{len(shots) + 1:02d}", "chapter": it["ch"]["id"], "kind": it["kind"], "note": it["note"], "paras": out})
    v1 = json.loads((EP / "audio/timeline_v1.json").read_text(encoding="utf-8")) if lock else None
    if lock: sil(max(0, v1["speech_end_s"] - t))                                   # keeps the pause after the last line
    speech_end = v1["speech_end_s"] if lock else t; sil(v1["duration_s"] - t if lock else TAIL)
    # A row's picture starts 0.2 s before its first word and runs until the next row starts.
    st = [0 if i == 0 else round((s["paras"][0]["start_s"] - .2) * FPS) for i, s in enumerate(shots)] + [round((speech_end + .4) * FPS)]
    for s, a, b in zip(shots, st, st[1:]): s.update(start_frame=a, end_frame=b, frames=b - a)
    for c in chapters: c["start_s"] = round(next(s["start_frame"] for s in shots if s["chapter"] == c["id"]) / FPS, 3)
    v = np.concatenate(buf); sf.write(str(EP / "audio/voice.wav"), v, SR, subtype="PCM_24")
    tl = {"fps": FPS, "duration_s": round(t, 3), "speech_end_s": round(speech_end, 3), "end_screen_start_frame": st[-1], "total_frames": round(t * FPS),
          "chapters": chapters, "quotes": quotes, "words": words}
    (EP / "audio/timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    (EP / "shots_raw.json").write_text(json.dumps(shots, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{t:.1f}s speech_end {speech_end:.1f} words {len(words)} shots {len(shots)}")
    tot = {}
    for s in shots:
        tot[s["kind"]] = tot.get(s["kind"], 0) + s["frames"] / FPS
        print(s["id"], s["chapter"], s["kind"], s["start_frame"], f"{s['frames']/FPS:.1f}s", s["note"][:80])
    print({k: round(v) for k, v in tot.items()})
main()
