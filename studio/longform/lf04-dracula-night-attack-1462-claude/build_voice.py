"""LF04 narration: script.md -> audio/voice.wav + audio/timeline.json (paragraphs, words, quotes) + shots_raw.json.
Each picture direction (*[KIND: ...]*) covers the spoken paragraphs before it that have no direction yet.
Clips are cached by a hash of voice + text, so changing one line re-records one line."""
import asyncio, hashlib, json, re, subprocess, sys
from pathlib import Path
import edge_tts, numpy as np, soundfile as sf
EP = Path(__file__).resolve().parent; STUDIO = EP.parents[1]
sys.path.insert(0, str(STUDIO / "scripts"))
from build_varna_v4_audio import add_character_reverb, FFMPEG, SR
FPS = 30; GAP, CH_GAP, TAIL = .42, 1.25, 16.0
NARR = ("en-US-BrianMultilingualNeural", "+2%", "+0Hz")
CHAR = {  # speaker label prefix -> key, voice, rate, pitch, reverb
    "VLAD III": ("vlad", "en-US-ChristopherNeural", "-6%", "-4Hz", .28),
    "DOUKAS": ("doukas", "en-US-RogerNeural", "-5%", "-2Hz", .20),
    "KONSTANTIN": ("konstantin", "en-IE-ConnorNeural", "-6%", "+0Hz", .12),
    "LAONIKOS": ("laonikos", "en-GB-OliverNeural", "-4%", "-2Hz", .20)}
SAY = {"Doukas": "Dookas", "Kritoboulos": "Kritovoolos", "Chalkokondyles": "Halko-kondeelees", "Laonikos": "Lah-onikos", "Mihailović": "Mihailovich",
       "Târgoviște": "Turgovishteh", "Giurgiu": "Joorjoo", "Mircea": "Meercha", "Radu": "Rahdoo", "Hunyadi": "Hoonyadi", "Whoever": "Who ever", "Dracul.": "Drah-kool.", "Dracul\"": "Drah-kool\""}

# Silence that the story needs: start of the line -> (extra seconds before, extra seconds after)
HOLD = {"His riders came in": (0, .8), "And he counted.": (.5, 1.1), "By his own count": (0, .6), "Spring came.": (0, .5), "But one Wallachian": (0, .6),
        "They came in the first watch": (.4, 0), "They were the wrong tents.": (.7, 1.8), "They cannot all be right.": (0, .5), "One of the prisoners": (0, .5),
        "It was a field of stakes.": (.5, 1.5), "And an Ottoman writer": (0, .6), "It was an offer.": (.2, .5), "The sultan was supposed": (0, .6),
        "He was a prisoner": (0, .5), "So even the vampire": (.2, .6), "That night in June, Vlad rode": (.6, 1.0)}
RATE = {"They were the wrong tents.": "-14%", "It was a field of stakes.": "-9%", "And then there were the nights.": "-8%", "We do not want to flee": "-13%",
        "The sultan was seized": "-11%", "Until dawn broke": "-9%", "They came in the first watch": "-4%", "That night in June, Vlad rode": "-4%", "And he counted.": "-8%"}
def hold(p): return next((v for k, v in HOLD.items() if p["text"].startswith(k)), (0, 0))


def say(t):
    for a, b in SAY.items(): t = t.replace(a, b)
    return t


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


async def tts(text, voice, rate, pitch, sem):
    key = hashlib.sha1("|".join((say(text), voice, rate, pitch)).encode()).hexdigest()[:14]
    d = EP / "audio/_chunks"; wav, js = d / f"{key}.wav", d / f"{key}.json"
    if not js.exists():
        async with sem:
            for k in range(5):
                try:
                    mp3, words = bytearray(), []
                    async def go():
                        async for c in edge_tts.Communicate(say(text), voice, rate=rate, pitch=pitch, boundary="WordBoundary").stream():
                            if c["type"] == "audio": mp3.extend(c["data"])
                            elif c["type"] == "WordBoundary": words.append([c["text"], c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7])
                    await asyncio.wait_for(go(), 60); assert words and mp3; break
                except Exception as e:
                    if k == 4: raise
                    print("retry", k, e, flush=True); await asyncio.sleep(2 * k + 2)
            subprocess.run([str(FFMPEG), "-y", "-v", "error", "-i", "-", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s24le", str(wav)], input=bytes(mp3), check=True)
            js.write_text(json.dumps(words))
    a, _ = sf.read(str(wav)); nz = np.where(np.abs(a) > .004)[0]
    i, j = max(0, nz[0] - int(.05 * SR)), min(len(a), nz[-1] + int(.08 * SR))
    a = a[i:j]; a = np.clip(a * .16 / np.sqrt(np.mean(a ** 2)), -.95, .95)
    return a, [[w, s - i / SR, e - i / SR] for w, s, e in json.loads(js.read_text())]


async def main():
    # hook_voice.py runs this file's text without its last line, so the stop has to stay inside main()
    sys.exit("STOPPED, nothing written: audio/voice.wav, audio/timeline.json and shots_raw.json hold the new opening approved on 2026-12-25 (made by hook_voice.py) and are locked. "
             "This script would overwrite them, and its line times (shots_raw_v1.json) belong to the old opening. To record again on purpose, change hook_voice.py, or remove this stop after a backup.")
    (EP / "audio/_chunks").mkdir(parents=True, exist_ok=True)
    items = parse(); sem = asyncio.Semaphore(6); paras = [p for it in items for p in it["paras"]]
    def spec(p):
        v = NARR if not p["speaker"] else next(v for k, v in CHAR.items() if p["speaker"].startswith(k))[1:4]
        q = next((q for k, q in RATE.items() if p["text"].startswith(k)), None); return (v[0], q or v[1], v[2])
    clips = await asyncio.gather(*(tts(p["text"], *spec(p), sem) for p in paras))
    rng = np.random.default_rng(1462); buf = [np.zeros((int(.4 * SR), 2))]; t = .4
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
                key, *_, wet = next(v for n, v in CHAR.items() if p["speaker"].startswith(n)); st = add_character_reverb(a, wet, rng)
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
asyncio.run(main())
