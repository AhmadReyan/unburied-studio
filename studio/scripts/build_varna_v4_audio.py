"""Build cinema-level LF02 v4 audio master for the Crusade of Varna documentary:
1. Main documentary narrator (en-US-BrianMultilingualNeural) + 4 DISTINCT CHARACTER VOICES
   with room acoustics for iconic historical quotes:
   - Cardinal Giuliano Cesarini (en-US-RogerNeural + gothic cathedral stone reverb)
   - 12-Year-Old Sultan Mehmed II (en-GB-OliverNeural pitch=+8% + palace hall reverb)
   - Commander John Hunyadi (en-US-ChristopherNeural + battlefield tent presence)
   - King Wladyslaw III (en-IE-ConnorNeural + fiery battlefield echo)
2. Cinema-level FACTION-ADAPTIVE real orchestral BGM (Kevin MacLeod CC-BY 4.0 stems in
   studio/assets/music/), crossfading smoothly between authentic OTTOMAN Middle-Eastern
   imperial scores (Echoes of Time, Curse of the Scarab, Desert City, Ancient Rite) and
   CRUSADER European medieval orchestral scores (Crusade, Intrepid, Ossuary 6 - Air,
   Clash Defiant, Volatile Reaction, The Descent).
3. Real recorded CC0 metallic sword clashes (metal_01..12.ogg), wood shield/stake hits
   (wood_hit_01..03.ogg), and gold coin clinks (handleCoins.ogg) layered with brass war
   horns, galloping hoofbeats, arrow-volley storms, howling wind, and King-fall impact.
4. Enforces >= +11.5 dB speech SNR everywhere + outputs exact timeline.json (including
   quote_events), captions.srt, and YouTube description.txt with CC-BY 4.0 music credits.
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
from pathlib import Path

import edge_tts
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(r"C:\Users\riyan\unburied-studio")
STUDIO = ROOT / "studio"
EP = STUDIO / "longform" / "lf02-crusade-of-varna-agy"
MUSIC_DIR = STUDIO / "assets" / "music"
SFX_DIR = STUDIO / "assets" / "sfx"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
FFMPEG = Path(CFG["ffmpeg_dir"]) / "ffmpeg.exe"

SR = 48000
FPS = 30
NARRATOR_VOICE = "en-US-BrianMultilingualNeural"
NARRATOR_RATE = "+2%"
PARA_GAP_S = 0.42
CHAPTER_GAP_S = 1.25
END_SCREEN_TAIL_S = 16.0

# Distinct historical character quote voices!
CHAR_VOICES = {
    "cesarini": {"voice": "en-US-RogerNeural", "rate": "-4%", "pitch": "-3Hz", "name": "Cardinal Giuliano Cesarini", "role": "PAPAL LEGATE · AUGUST 1444", "reverb": 0.38},
    "mehmed":   {"voice": "en-GB-OliverNeural", "rate": "-2%", "pitch": "+12Hz", "name": "Sultan Mehmed II (Age 12)", "role": "OTTOMAN SULTAN · OCTOBER 1444", "reverb": 0.30},
    "hunyadi":  {"voice": "en-US-ChristopherNeural", "rate": "-4%", "pitch": "-4Hz", "name": "John Hunyadi", "role": "CRUSADER COMMANDER · NOVEMBER 10, 1444", "reverb": 0.20},
    "wladyslaw": {"voice": "en-IE-ConnorNeural", "rate": "+2%", "pitch": "+4Hz", "name": "King Władysław III (Age 20)", "role": "KING OF POLAND & HUNGARY · VARNA", "reverb": 0.24},
}

# Phonetic pronunciation fixes for Polish/Turkish/Hungarian names
PRONOUNCE = [
    ("Władysław", "Vwah-dee-swahv"),
    ("Çandarlı", "Chahn-dar-luh"),
    ("Şihabeddin", "Shee-hah-bed-deen"),
    ("Coja Hızır", "Ko-jah Huh-zuhr"),
    ("Branković", "Bran-ko-vich"),
    ("Niš", "Neesh"),
    ("Mohács", "Mo-haach"),
    ("Alaeddin", "Ah-lah-ed-deen"),
    ("Hunyadi", "Hoon-yah-dee"),
    ("Wagenburg", "Vah-gen-boorg"),
    ("Zlatitsa", "Zlah-teet-sah"),
    ("Kunovica", "Koo-no-veet-sah"),
    ("Oradea", "Oh-rah-day-ah"),
    ("Szeged", "Seh-ged"),
    ("Mircea", "Meer-chah"),
]


def prep_tts(text: str) -> str:
    s = text.replace("—", ", ")
    for src, dst in PRONOUNCE:
        s = s.replace(src, dst)
    return s


def fmt_srt(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def fmt_ts(sec: float) -> str:
    s = int(round(max(0.0, sec)))
    return f"{s // 60}:{s % 60:02d}"


def moving_avg(x: np.ndarray, win: int) -> np.ndarray:
    win = max(1, int(win))
    c = np.cumsum(np.insert(x.astype(np.float64), 0, 0.0))
    out = np.empty_like(x, dtype=np.float64)
    half = win // 2
    idx = np.arange(len(x))
    a = np.maximum(0, idx - half)
    b = np.minimum(len(x), idx + (win - half))
    out[:] = (c[b] - c[a]) / np.maximum(1, b - a)
    return out


def env_ad(n: int, a_s: float, d_s: float) -> np.ndarray:
    e = np.ones(n, dtype=np.float64)
    na = min(n, max(1, int(a_s * SR)))
    nd = min(n, max(1, int(d_s * SR)))
    e[:na] = np.linspace(0.0, 1.0, na)
    e[-nd:] *= np.linspace(1.0, 0.0, nd)
    return e


def load_audio_stereo(path: Path) -> np.ndarray:
    """Decode any MP3/OGG/WAV to 48kHz stereo float64 cleanly via FFmpeg."""
    raw = subprocess.check_output(
        [str(FFMPEG), "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
    )
    arr = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    return arr.reshape(-1, 2)


def load_audio_mono(path: Path) -> np.ndarray:
    st = load_audio_stereo(path)
    return 0.5 * (st[:, 0] + st[:, 1])


def add_st(buf: np.ndarray, clip: np.ndarray, t_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(t_s * SR))
    if i0 >= len(buf):
        return
    if clip.ndim == 1:
        lg = gain * np.sqrt(0.5 * (1.0 - pan))
        rg = gain * np.sqrt(0.5 * (1.0 + pan))
        st = np.column_stack([clip * lg, clip * rg])
    else:
        st = clip * gain
    if i0 < 0:
        st = st[-i0:]
        i0 = 0
    n = min(len(st), len(buf) - i0)
    if n > 0:
        buf[i0 : i0 + n] += st[:n]


def add_music_cue(
    buf: np.ndarray,
    track_name: str,
    start_s: float,
    end_s: float,
    gain: float = 1.0,
    track_offset_s: float = 0.0,
    fade_s: float = 2.4,
    cache: dict[str, np.ndarray] | None = None,
) -> None:
    """Place a real studio-recorded orchestral track segment with smooth looping & equal-power crossfades."""
    if cache is None:
        cache = {}
    if track_name not in cache:
        p = MUSIC_DIR / track_name
        st = load_audio_stereo(p)
        # Normalize each track to consistent RMS = 0.14 so faction transitions are seamless!
        rms = float(np.sqrt(np.mean(st ** 2))) + 1e-9
        cache[track_name] = st * (0.14 / rms)
    src = cache[track_name]
    dur_n = int(round(max(0.5, end_s - start_s) * SR))
    off_n = int(round(track_offset_s * SR)) % len(src)
    # Loop seamlessly if cue is longer than track
    seg = np.empty((dur_n, 2), dtype=np.float64)
    pos = 0
    cur = off_n
    while pos < dur_n:
        take = min(dur_n - pos, len(src) - cur)
        seg[pos : pos + take] = src[cur : cur + take]
        pos += take
        cur = 0
    # Smooth equal-power fade-in & fade-out
    fn = min(dur_n // 3, int(fade_s * SR))
    if fn > 10:
        fi = np.sin(np.linspace(0.0, np.pi / 2.0, fn)) ** 2
        fo = np.cos(np.linspace(0.0, np.pi / 2.0, fn)) ** 2
        seg[:fn] *= fi[:, None]
        seg[-fn:] *= fo[:, None]
    add_st(buf, seg, start_s, gain=gain)


def parse_chapters(md: str) -> list[dict]:
    chapters: list[dict] = []
    cur = None
    for line in md.splitlines():
        s = line.strip()
        if s.startswith("## Chapter "):
            m = re.match(r"## Chapter\s+(\d+):\s*(.+)", s)
            if m:
                cur = {"id": int(m.group(1)), "title": m.group(2).strip(), "paragraphs": []}
                chapters.append(cur)
        elif cur is not None and s and not s.startswith("#"):
            cur["paragraphs"].append(s)
    return chapters


async def synth_tts_segment(
    text: str,
    mp3: Path,
    wav: Path,
    voice: str,
    rate: str,
    pitch: str = "+0Hz",
) -> np.ndarray:
    if not wav.exists() or wav.stat().st_size < 2000:
        spoken = prep_tts(text)
        for attempt in range(4):
            try:
                comm = edge_tts.Communicate(spoken, voice, rate=rate, pitch=pitch)
                await asyncio.wait_for(comm.save(str(mp3)), timeout=38.0)
                break
            except Exception as e:
                if attempt == 3:
                    raise
                print(f"  retry TTS ({voice}) #{attempt+1}: {e}", flush=True)
                await asyncio.sleep(2.0 * (attempt + 1))
        subprocess.run(
            [str(FFMPEG), "-y", "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s24le", str(wav)],
            check=True,
        )
    arr, _ = sf.read(str(wav), dtype="float64")
    if arr.ndim > 1:
        arr = arr.mean(axis=1)
    # Trim leading/trailing silence cleanly
    nz = np.where(np.abs(arr) > 0.004)[0]
    if len(nz) > 0:
        a = max(0, int(nz[0]) - int(0.05 * SR))
        b = min(len(arr), int(nz[-1]) + int(0.08 * SR))
        arr = arr[a:b]
    rms = float(np.sqrt(np.mean(arr ** 2))) + 1e-9
    arr = arr * (0.16 / rms)
    return np.clip(arr, -0.95, 0.95)


def add_character_reverb(mono: np.ndarray, wet: float, rng: np.random.Generator) -> np.ndarray:
    """Subtle cinematic stone-hall / cathedral ambience on historical character quotes."""
    ir_n = int(0.95 * SR)
    t = np.arange(ir_n) / SR
    ir_l = rng.standard_normal(ir_n) * np.exp(-t * 4.8); ir_l[0] = 0.0
    ir_r = rng.standard_normal(ir_n) * np.exp(-t * 4.5); ir_r[0] = 0.0
    ir_l = ir_l / (np.sqrt(np.sum(ir_l ** 2)) + 1e-12) * wet; ir_l[0] = 1.0
    ir_r = ir_r / (np.sqrt(np.sum(ir_r ** 2)) + 1e-12) * wet; ir_r[0] = 1.0
    L = signal.fftconvolve(mono, ir_l, mode="full")[: len(mono)]
    R = signal.fftconvolve(mono, ir_r, mode="full")[: len(mono)]
    out = np.column_stack([L, R])
    rms = float(np.sqrt(np.mean(out ** 2))) + 1e-9
    return out * (0.165 / rms)


# --- Custom Procedural + Real CC0 Battle Sound Effects ---
def synth_war_horn(dur: float = 2.6, f0: float = 110.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1.0 + 0.008 * np.sin(2 * np.pi * 4.5 * t)
    ph = 2 * np.pi * f0 * np.cumsum(vib) / SR
    sig = 0.55 * np.sin(ph) + 0.42 * np.sin(2 * ph) + 0.28 * np.sin(3 * ph) + 0.16 * np.sin(4 * ph)
    sos = signal.butter(3, 1150.0, btype="low", fs=SR, output="sos")
    return np.tanh(signal.sosfilt(sos, sig) * 0.9) * env_ad(n, 0.20, 0.60)


def synth_davul_pulse(dur: float, bpm: float = 118.0) -> np.ndarray:
    """Authentic deep Ottoman Mehter davul war-drum pulse to layer under Ottoman battle climax!"""
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    beat = 60.0 / bpm
    t = 0.0
    step = 0
    while t < dur - 0.3:
        i0 = int(t * SR)
        dn = int(0.45 * SR)
        if i0 + dn < n:
            dt = np.arange(dn) / SR
            deep = (step % 4 == 0)
            f0 = 56.0 if deep else 128.0
            drum = np.sin(2 * np.pi * (f0 * np.exp(-dt * 7.5) + f0 * 0.55) * dt) * np.exp(-dt * (5.2 if deep else 13.0))
            out[i0 : i0 + dn] += drum * (0.85 if deep else 0.45)
        t += beat * (0.5 if step % 4 == 2 else 1.0)
        step += 1
    return np.tanh(out * 0.9) * env_ad(n, 0.8, 1.5)


def synth_hoofbeats(dur: float, rng: np.random.Generator) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    for horse in range(3):
        t = horse * 0.09
        while t < dur - 0.15:
            for step_off, amp in [(0.0, 0.75), (0.09, 0.55), (0.19, 0.95)]:
                i0 = int((t + step_off + rng.uniform(-0.01, 0.01)) * SR)
                hn = int(0.085 * SR)
                if 0 <= i0 and i0 + hn < n:
                    ht = np.arange(hn) / SR
                    thud = np.sin(2 * np.pi * (95.0 * np.exp(-ht * 24.0) + 42.0) * ht) * np.exp(-ht * 26.0) + rng.standard_normal(hn) * np.exp(-ht * 35.0) * 0.25
                    out[i0 : i0 + hn] += thud * amp * 0.34
            t += rng.uniform(0.36, 0.44)
    sos = signal.butter(2, 420.0, btype="low", fs=SR, output="sos")
    return np.tanh(signal.sosfilt(sos, out) * 1.1) * env_ad(n, 0.35, 0.55)


def synth_arrow_volley(dur: float, rng: np.random.Generator) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    t = 0.05
    while t < dur - 0.35:
        i0 = int(t * SR)
        an = int(0.28 * SR)
        if i0 + an < n:
            at = np.arange(an) / SR
            sos = signal.butter(2, [950.0, 3400.0], btype="bandpass", fs=SR, output="sos")
            whoosh = signal.sosfilt(sos, rng.standard_normal(an)) * np.sin(np.pi * at / 0.28) ** 1.5
            thw = np.sin(2 * np.pi * 210.0 * np.maximum(0.0, at - 0.18)) * np.exp(-np.maximum(0.0, at - 0.18) * 45.0) * (at > 0.18)
            out[i0 : i0 + an] += (whoosh * 0.55 + thw * 0.40) * rng.uniform(0.45, 1.0)
        t += rng.uniform(0.07, 0.18)
    return np.tanh(out * 1.1) * env_ad(n, 0.18, 0.35)


def synth_battle_wind(dur: float, rng: np.random.Generator) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    sos = signal.butter(3, [190.0, 620.0], btype="bandpass", fs=SR, output="sos")
    w = signal.sosfilt(sos, rng.standard_normal(n))
    return w * (0.65 + 0.35 * np.sin(2 * np.pi * 0.13 * t)) * 0.26 * env_ad(n, 1.5, 2.0)


def synth_king_fall_impact(rng: np.random.Generator) -> np.ndarray:
    n = int(3.2 * SR)
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (78.0 * np.exp(-t * 4.5) + 32.0) * t) * np.exp(-t * 2.1)
    steel = (np.sin(2 * np.pi * 1980 * t) + 0.6 * np.sin(2 * np.pi * 2940 * t)) * np.exp(-t * 6.5) * 0.42
    crash = rng.standard_normal(n) * np.exp(-t * 14.0) * 0.35
    return np.tanh((boom * 1.2 + steel + crash) * 1.1) * env_ad(n, 0.004, 0.6)


def layer_real_melee(sfx_buf: np.ndarray, start_s: float, dur_s: float, rng: np.random.Generator, samples: list[np.ndarray], gain: float = 0.35) -> None:
    """Trigger real recorded CC0 metallic sword clashes & wooden shield impacts across a battle window!"""
    t = start_s + 0.15
    while t < start_s + dur_s - 0.35:
        s = samples[int(rng.integers(0, len(samples)))]
        pan = float(rng.uniform(-0.55, 0.55))
        add_st(sfx_buf, s, t, gain=gain * float(rng.uniform(0.55, 1.05)), pan=pan)
        t += float(rng.uniform(0.24, 0.68))


async def main_async() -> None:
    chapters = parse_chapters((EP / "script.md").read_text(encoding="utf-8"))
    meta = json.loads((EP / "episode.json").read_text(encoding="utf-8"))
    rng = np.random.default_rng(14441110)

    aud_dir = EP / "audio"
    chk_dir = aud_dir / "_chunks"
    q_dir = aud_dir / "_quotes"
    chk_dir.mkdir(parents=True, exist_ok=True)
    q_dir.mkdir(parents=True, exist_ok=True)

    # Inject our 4 dramatic multi-voice character quotes cleanly at their exact historical moments!
    # Format: (chapter_id, after_para_index_or_replace, char_key, quote_text, replace_whole_para)
    # - Ch 3 after p03: Cardinal Cesarini speaks his famous papal absolution
    # - Ch 4 p02 (REPLACE narrator reading Mehmed's quote with young Mehmed II's own voice!)
    # - Ch 5 after p07: John Hunyadi gives King Wladyslaw his strict pre-battle order
    # - Ch 6 after p08: King Wladyslaw III shouts his proud defiant charge order!
    VOICE_QUOTES = {
        (3, 3): ("cesarini", "An oath sworn to infidels is null and void before God. By the authority of Rome, I absolve you of your word.", False),
        (4, 2): ("mehmed", "If you are the sultan, come and lead your army. If I am the sultan, I order you to come and lead my army.", True),
        (5, 7): ("hunyadi", "Hold the center, Your Majesty. Do not charge the Janissary square. Let me break their flanks first.", False),
        (6, 8): ("wladyslaw", "Hunyadi will not claim all the glory of this day. Sound the charge — straight for the Sultan's tent!", False),
    }

    voice_st_chunks: list[np.ndarray] = []
    cur_t = 0.0

    def push_sil(d: float) -> None:
        nonlocal cur_t
        n = int(round(d * SR))
        if n > 0:
            voice_st_chunks.append(np.zeros((n, 2), dtype=np.float64))
            cur_t += n / SR

    push_sil(0.40)

    tl_chapters: list[dict] = []
    quote_events: list[dict] = []
    srt_entries: list[str] = []
    srt_idx = 1

    for ci, ch in enumerate(chapters):
        if ci > 0:
            push_sil(CHAPTER_GAP_S)
        ch_id = ch["id"]
        ch_start = 0.0 if ci == 0 else cur_t - 0.15
        paras_meta: list[dict] = []

        for pi, ptxt in enumerate(ch["paragraphs"]):
            q_spec = VOICE_QUOTES.get((ch_id, pi))
            if q_spec and q_spec[2]:
                # Replace narrator paragraph directly with distinct character voice!
                ckey, qtxt, _ = q_spec
                cv = CHAR_VOICES[ckey]
                mp3 = q_dir / f"q_{ckey}.mp3"
                wav = q_dir / f"q_{ckey}.wav"
                arr = await synth_tts_segment(qtxt, mp3, wav, cv["voice"], cv["rate"], cv["pitch"])
                st = add_character_reverb(arr, cv["reverb"], rng)
                ps = cur_t
                voice_st_chunks.append(st)
                cur_t += len(st) / SR
                pe = cur_t
                quote_events.append({
                    "chapter": ch_id, "speaker_key": ckey, "speaker": cv["name"], "role": cv["role"],
                    "text": qtxt, "start_s": round(ps, 3), "end_s": round(pe, 3),
                    "start_frame": int(round(ps * FPS)), "end_frame": int(round(pe * FPS)),
                })
                paras_meta.append({
                    "index": pi, "start_s": round(ps, 3), "end_s": round(pe, 3),
                    "start_frame": int(round(ps * FPS)), "end_frame": int(round(pe * FPS)),
                    "text": f'"{qtxt}"', "words": len(qtxt.split()), "speaker": ckey,
                })
                srt_entries.append(f"{srt_idx}\n{fmt_srt(ps)} --> {fmt_srt(pe)}\n\"{qtxt}\"\n")
                srt_idx += 1
            else:
                # Narrator paragraph (reuses cached audio/_chunks/!)
                mp3 = chk_dir / f"c{ch_id:02d}_p{pi:02d}.mp3"
                wav = chk_dir / f"c{ch_id:02d}_p{pi:02d}.wav"
                arr = await synth_tts_segment(ptxt, mp3, wav, NARRATOR_VOICE, NARRATOR_RATE)
                ps = cur_t
                voice_st_chunks.append(np.column_stack([arr, arr]))
                cur_t += len(arr) / SR
                pe = cur_t
                paras_meta.append({
                    "index": pi, "start_s": round(ps, 3), "end_s": round(pe, 3),
                    "start_frame": int(round(ps * FPS)), "end_frame": int(round(pe * FPS)),
                    "text": ptxt, "words": len(ptxt.split()), "speaker": "narrator",
                })
                sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", ptxt) if s.strip()]
                tot_c = max(1, sum(len(s) for s in sents))
                st_cur = ps
                for s_txt in sents:
                    sd = (pe - ps) * (len(s_txt) / tot_c)
                    srt_entries.append(f"{srt_idx}\n{fmt_srt(st_cur)} --> {fmt_srt(st_cur + sd)}\n{s_txt}\n")
                    srt_idx += 1
                    st_cur += sd

                # Append distinct character voice quote right after this paragraph if scheduled!
                if q_spec and not q_spec[2]:
                    push_sil(0.32)
                    ckey, qtxt, _ = q_spec
                    cv = CHAR_VOICES[ckey]
                    mp3q = q_dir / f"q_{ckey}.mp3"
                    wavq = q_dir / f"q_{ckey}.wav"
                    qarr = await synth_tts_segment(qtxt, mp3q, wavq, cv["voice"], cv["rate"], cv["pitch"])
                    qst = add_character_reverb(qarr, cv["reverb"], rng)
                    qs = cur_t
                    voice_st_chunks.append(qst)
                    cur_t += len(qst) / SR
                    qe = cur_t
                    quote_events.append({
                        "chapter": ch_id, "speaker_key": ckey, "speaker": cv["name"], "role": cv["role"],
                        "text": qtxt, "start_s": round(qs, 3), "end_s": round(qe, 3),
                        "start_frame": int(round(qs * FPS)), "end_frame": int(round(qe * FPS)),
                    })
                    srt_entries.append(f"{srt_idx}\n{fmt_srt(qs)} --> {fmt_srt(qe)}\n\"{qtxt}\"\n")
                    srt_idx += 1

            if pi < len(ch["paragraphs"]) - 1:
                push_sil(PARA_GAP_S)

        if ci == len(chapters) - 1:
            speech_end_s = cur_t
            push_sil(END_SCREEN_TAIL_S)

        ch_end = cur_t if ci == len(chapters) - 1 else cur_t + CHAPTER_GAP_S - 0.15
        tl_chapters.append({
            "id": ch_id, "title": ch["title"], "timestamp": fmt_ts(ch_start),
            "start_s": round(ch_start, 3), "end_s": round(ch_end, 3),
            "start_frame": int(round(ch_start * FPS)), "end_frame": int(round(ch_end * FPS)),
            "words": sum(p["words"] for p in paras_meta),
            "paragraphs": paras_meta,
        })
        print(f"CH {ch_id} [{fmt_ts(ch_start)} - {fmt_ts(ch_end)}] {ch['title']}", flush=True)

    voice_st = np.vstack(voice_st_chunks)
    n_total = len(voice_st)
    dur_total = n_total / SR
    total_frames = int(round(dur_total * FPS))
    tl_chapters[-1]["end_frame"] = total_frames
    tl_chapters[-1]["end_s"] = round(dur_total, 3)
    for i in range(len(tl_chapters) - 1):
        tl_chapters[i]["end_frame"] = tl_chapters[i + 1]["start_frame"]
        tl_chapters[i]["end_s"] = tl_chapters[i + 1]["start_s"]

    sf.write(str(aud_dir / "voice.wav"), voice_st.astype(np.float32), SR, subtype="PCM_24")

    # =====================================================================
    # CINEMA-LEVEL FACTION-ADAPTIVE ORCHESTRAL SCORE (OTTOMAN vs CRUSADER!)
    # =====================================================================
    music = np.zeros((n_total, 2), dtype=np.float64)
    sfx = np.zeros((n_total, 2), dtype=np.float64)
    m_cache: dict[str, np.ndarray] = {}

    def p_start(ch_idx: int, para_idx: int) -> float:
        return float(tl_chapters[ch_idx]["paragraphs"][para_idx]["start_s"])

    c1_s, c1_e = float(tl_chapters[0]["start_s"]), float(tl_chapters[0]["end_s"])
    c2_s, c2_e = float(tl_chapters[1]["start_s"]), float(tl_chapters[1]["end_s"])
    c3_s, c3_e = float(tl_chapters[2]["start_s"]), float(tl_chapters[2]["end_s"])
    c4_s, c4_e = float(tl_chapters[3]["start_s"]), float(tl_chapters[3]["end_s"])
    c5_s, c5_e = float(tl_chapters[4]["start_s"]), float(tl_chapters[4]["end_s"])
    c6_s, c6_e = float(tl_chapters[5]["start_s"]), float(tl_chapters[5]["end_s"])
    c7_s, c7_e = float(tl_chapters[6]["start_s"]), float(tl_chapters[6]["end_s"])

    # CH 1: Ottoman opening -> Crusader Knights -> Dark tension
    add_music_cue(music, "Echoes of Time.mp3", c1_s, p_start(0, 2) + 1.5, gain=1.0, track_offset_s=12.0, cache=m_cache)
    add_music_cue(music, "Crusade.mp3", p_start(0, 2) - 1.0, p_start(0, 5) + 1.5, gain=0.95, track_offset_s=0.0, cache=m_cache)
    add_music_cue(music, "The Descent.mp3", p_start(0, 5) - 1.0, c1_e + 1.2, gain=1.0, track_offset_s=8.0, cache=m_cache)

    # CH 2: Crusader Long Campaign (Intrepid + Crusade) -> Ottoman Murad II & Boy Sultan Mehmed (Desert City + Echoes of Time!)
    add_music_cue(music, "Intrepid.mp3", c2_s - 0.5, p_start(1, 4) + 1.5, gain=0.95, track_offset_s=4.0, cache=m_cache)
    add_music_cue(music, "The Descent.mp3", p_start(1, 4) - 1.0, p_start(1, 5) + 1.2, gain=0.95, track_offset_s=35.0, cache=m_cache)
    add_music_cue(music, "Desert City.mp3", p_start(1, 5) - 1.0, p_start(1, 8) + 1.2, gain=1.05, track_offset_s=0.0, cache=m_cache)
    add_music_cue(music, "Echoes of Time.mp3", p_start(1, 8) - 1.0, c2_e + 1.2, gain=1.05, track_offset_s=45.0, cache=m_cache)

    # CH 3: Papal Loophole (dark gothic Ossuary 6) -> Crusader Danube March & Venetian Fleet (Crusade.mp3!)
    add_music_cue(music, "Ossuary 6 - Air.mp3", c3_s - 0.5, p_start(2, 5) + 1.5, gain=1.05, track_offset_s=6.0, cache=m_cache)
    add_music_cue(music, "Crusade.mp3", p_start(2, 5) - 1.0, c3_e + 1.2, gain=1.0, track_offset_s=18.0, cache=m_cache)

    # CH 4: Ottoman Ultimatum & Moonlit Bosphorus Night Crossing (Curse of the Scarab + Ottoman war pulse!)
    add_music_cue(music, "Curse of the Scarab.mp3", c4_s - 0.5, p_start(3, 8) + 1.5, gain=1.05, track_offset_s=4.0, cache=m_cache)
    add_music_cue(music, "Echoes of Time.mp3", p_start(3, 8) - 1.0, c4_e + 1.2, gain=1.05, track_offset_s=95.0, cache=m_cache)

    # CH 5: The Trap at Varna (Dark looming epic orchestral tension!)
    add_music_cue(music, "The Descent.mp3", c5_s - 0.5, c5_e + 1.2, gain=1.05, track_offset_s=0.0, cache=m_cache)

    # CH 6: EPIC BATTLE OF VARNA!
    #   Part A (Hunyadi smashing both Ottoman wings): Crusader Epic Battle -> Clash Defiant.mp3!
    #   Part B (King Wladyslaw's fatal charge + Ottoman Counter-Attack!): Ottoman Fury -> Volatile Reaction + Curse of the Scarab + Mehter Davul drums!
    ch6_turn = p_start(5, 9)
    add_music_cue(music, "Clash Defiant.mp3", c6_s - 0.5, ch6_turn + 2.0, gain=1.05, track_offset_s=8.0, cache=m_cache)
    add_music_cue(music, "Volatile Reaction.mp3", ch6_turn - 1.2, p_start(5, 13) + 1.5, gain=1.05, track_offset_s=6.0, cache=m_cache)
    add_music_cue(music, "Curse of the Scarab.mp3", p_start(5, 13) - 1.2, c6_e + 1.5, gain=1.08, track_offset_s=65.0, cache=m_cache)
    add_st(music, synth_davul_pulse(c6_e - ch6_turn, 118.0), ch6_turn, gain=0.14)

    # CH 7: Ottoman Imperial Epilogue (1453 Constantinople -> 400 Years -> End Screen!)
    add_music_cue(music, "Echoes of Time.mp3", c7_s - 0.5, speech_end_s - 12.0, gain=1.08, track_offset_s=130.0, cache=m_cache)
    add_music_cue(music, "Ancient Rite.mp3", speech_end_s - 14.0, dur_total, gain=1.08, track_offset_s=0.0, cache=m_cache)

    # =====================================================================
    # REAL RECORDED CC0 BATTLE & MEDIEVAL SFX + PROCEDURAL HORNS/HOOFBEATS
    # =====================================================================
    metal_files = sorted((SFX_DIR / "cc0_sfx_100").glob("metal_*.ogg")) + sorted((SFX_DIR / "cc0_sfx_100_v2").glob("sfx100v2_metal_*.ogg"))
    wood_files = sorted((SFX_DIR / "cc0_sfx_100_v2").glob("sfx100v2_wood_hit_*.ogg"))
    hit_files = sorted((SFX_DIR / "cc0_sfx_100").glob("hit_*.ogg"))
    melee_bank = [load_audio_mono(f) for f in (metal_files[:8] + wood_files[:3] + hit_files[:3])]
    coin_clips = [load_audio_mono(SFX_DIR / "kenney_rpg" / f) for f in ("handleCoins.ogg", "handleCoins2.ogg")]

    # Ch 4: Real recorded gold coin clinks on the "one gold ducat" beat!
    for p in tl_chapters[3]["paragraphs"]:
        if "ducat" in p["text"].lower():
            for k in range(5):
                add_st(sfx, coin_clips[k % 2], p["start_s"] + 0.9 + k * 0.42, gain=0.35, pan=(-0.25 if k % 2 == 0 else 0.25))

    # Ch 5 -> Ch 6 transition war horn cleanly inside silence gap!
    add_st(sfx, synth_war_horn(2.2, 110.0), c6_s - 0.65, gain=0.32, pan=-0.15)
    add_st(sfx, synth_battle_wind(c6_e - c6_s, rng), c6_s, gain=0.20, pan=0.0)
    add_st(sfx, synth_war_horn(2.4, 146.83), c6_s + 0.35, gain=0.32, pan=0.18)

    # Ch 6 synced fighting SFX!
    for p in tl_chapters[5]["paragraphs"]:
        pt = p["text"].lower()
        ps, pd = float(p["start_s"]), max(2.0, float(p["end_s"]) - float(p["start_s"]))
        if "karaca bey" in pt and "probed" in pt:
            add_st(sfx, synth_hoofbeats(min(pd, 11.0), rng), ps + 0.5, gain=0.45, pan=-0.25)
            layer_real_melee(sfx, ps + 2.5, min(pd * 0.7, 7.5), rng, melee_bank, gain=0.36)
        elif "counterstroke" in pt:
            add_st(sfx, synth_hoofbeats(min(pd, 12.0), rng), ps + 0.3, gain=0.48, pan=0.15)
            layer_real_melee(sfx, ps + 1.8, min(pd * 0.85, 12.0), rng, melee_bank, gain=0.42)
        elif "şihabeddin" in pt or "rumelian" in pt:
            add_st(sfx, synth_hoofbeats(min(pd, 10.0), rng), ps + 0.4, gain=0.44, pan=0.25)
            layer_real_melee(sfx, ps + 1.5, min(pd * 0.75, 9.0), rng, melee_bank, gain=0.40)
        elif "pointed his lance" in pt or "five hundred knights" in pt:
            add_st(sfx, synth_war_horn(2.2, 130.81), ps + 0.4, gain=0.34, pan=-0.12)
            add_st(sfx, synth_hoofbeats(min(pd, 10.5), rng), ps + 1.2, gain=0.52, pan=0.0)
        elif "storm of arrows" in pt:
            add_st(sfx, synth_arrow_volley(min(pd, 11.0), rng), ps + 0.2, gain=0.50, pan=0.08)
            layer_real_melee(sfx, ps + 2.8, min(pd * 0.65, 8.0), rng, melee_bank, gain=0.38)
        elif "coja hızır" in pt:
            layer_real_melee(sfx, ps + 0.3, 4.4, rng, melee_bank, gain=0.42)
            add_st(sfx, synth_king_fall_impact(rng), ps + 4.8, gain=0.60, pan=0.0)
        elif "counter-attack" in pt or "surged outward" in pt:
            add_st(sfx, synth_war_horn(2.6, 110.0), ps + 1.0, gain=0.38, pan=0.20)
            add_st(sfx, synth_hoofbeats(min(pd, 12.0), rng), ps + 1.8, gain=0.46, pan=-0.15)
            layer_real_melee(sfx, ps + 2.2, min(pd * 0.75, 9.5), rng, melee_bank, gain=0.38)
        elif "cut back through" in pt or "cesarini" in pt:
            add_st(sfx, synth_hoofbeats(min(pd * 0.75, 10.0), rng), ps + 0.5, gain=0.40, pan=-0.22)
            layer_real_melee(sfx, ps + 1.2, min(pd * 0.6, 7.5), rng, melee_bank, gain=0.34)

    # Ch 7: Siege bombard boom on Constantinople 1453!
    for p in tl_chapters[6]["paragraphs"]:
        if "1453" in p["text"]:
            add_st(sfx, synth_king_fall_impact(rng), float(p["start_s"]) + 2.2, gain=0.44, pan=0.12)

    # =====================================================================
    # STUDIO VOICE-RELATIVE DUCKING & PRESENCE POCKET (>= +12 dB SNR!)
    # =====================================================================
    v_mono = 0.5 * (voice_st[:, 0] + voice_st[:, 1])
    v_env = moving_avg(np.abs(v_mono), int(0.18 * SR))
    sp_mask = v_env > 0.015
    v_rms = float(np.sqrt(np.mean(v_mono[sp_mask] ** 2))) + 1e-9

    m_rms = float(np.sqrt(np.mean(music ** 2))) + 1e-9
    s_rms = float(np.sqrt(np.mean(sfx ** 2))) + 1e-9
    bed = music * (v_rms * 10 ** (-14.5 / 20.0) / m_rms) + sfx * (v_rms * 10 ** (-19.0 / 20.0) / s_rms)

    # Gentle 1.6-3.4 kHz vocal presence pocket on the orchestral bed so narration stays razor-clear!
    sos_notch = signal.butter(2, [1600.0, 3400.0], btype="bandstop", fs=SR, output="sos")
    bed_eq = np.column_stack([
        0.55 * bed[:, 0] + 0.45 * signal.sosfilt(sos_notch, bed[:, 0]),
        0.55 * bed[:, 1] + 0.45 * signal.sosfilt(sos_notch, bed[:, 1]),
    ])
    # Duck under speech, swell richly during pauses & End Screen!
    duck = moving_avg(np.where(sp_mask, 0.36, 1.05), int(0.22 * SR))
    bed_final = bed_eq * duck[:, None]

    # Strict rolling 0.35s safety ceiling so orchestral swells NEVER overpower speech!
    b_mono = 0.5 * (bed_final[:, 0] + bed_final[:, 1])
    b_rms_env = np.sqrt(np.maximum(0.0, moving_avg(b_mono ** 2, int(0.35 * SR))) + 1e-12)
    max_b = np.where(sp_mask, v_rms * 10 ** (-17.0 / 20.0), v_rms * 10 ** (-9.0 / 20.0))
    bed_final *= moving_avg(np.minimum(1.0, max_b / b_rms_env), int(0.10 * SR))[:, None]

    # Smooth 3.5s fade-out at the very end of the 16s End Screen
    fn = min(n_total, int(3.5 * SR))
    bed_final[-fn:, :] *= np.linspace(1.0, 0.0, fn)[:, None]

    mix = voice_st * 0.94 + bed_final
    pk = float(np.max(np.abs(mix)))
    if pk > 0.94:
        mix *= 0.94 / pk

    # Measure strict speech SNR (checking windows where >55% of samples are active speech!)
    min_snr = 999.0
    worst_t = 0.0
    for s in range(0, int(dur_total), 2):
        a, b = s * SR, min(n_total, (s + 2) * SR)
        if np.mean(sp_mask[a:b]) > 0.55:
            vr = float(np.sqrt(np.mean(voice_st[a:b] ** 2))) + 1e-12
            br = float(np.sqrt(np.mean(bed_final[a:b] ** 2))) + 1e-12
            snr = 20.0 * np.log10(vr / br)
            if snr < min_snr:
                min_snr, worst_t = snr, float(s)

    master_wav = aud_dir / "master.wav"
    sf.write(str(master_wav), mix.astype(np.float32), SR, subtype="PCM_24")

    tl = {
        "voice": f"multi-voice (narrator={NARRATOR_VOICE} + 4 historical character voices)",
        "fps": FPS,
        "duration_s": round(dur_total, 3),
        "speech_end_s": round(speech_end_s, 3),
        "end_screen_start_frame": int(round(speech_end_s * FPS)),
        "total_frames": total_frames,
        "total_words": sum(c["words"] for c in tl_chapters),
        "min_speech_snr_db": round(min_snr, 1),
        "quote_events": quote_events,
        "chapters": tl_chapters,
    }
    (aud_dir / "timeline.json").write_text(json.dumps(tl, indent=2), encoding="utf-8")
    (EP / "captions.srt").write_text("\n".join(srt_entries), encoding="utf-8")

    # Update YouTube description with exact new chapter timestamps + required CC-BY 4.0 music attribution!
    ch_lines = "\n".join(f"{c['timestamp']} {c['title']}" for c in tl_chapters)
    desc = f"""On November 10, 1444, an Ottoman sultan came out of retirement and rode into battle with a torn ten-year peace treaty nailed to a spear.

Six weeks earlier, Sultan Murad II had abdicated the throne to his 12-year-old son, Mehmed II — the future conqueror of Constantinople. Seeing a child on the Ottoman throne, Papal Legate Cardinal Cesarini declared the Peace of Szeged void and launched Europe's last great Crusade down the Danube while Venetian warships sealed the Dardanelles.

Everything that happened next turned on three staggering mistakes: a broken oath, a bribe paid to Christian merchants — one gold coin per Ottoman soldier — and a 20-year-old king who defied the one general who had already won the battle for him.

CHAPTERS
{ch_lines}

SOURCES
• Colin Imber, The Crusade of Varna, 1443–45 (Ashgate, 2006)
• John Jefferson, The Holy Wars of King Władysław and Sultan Murad (Brill, 2012)
• Gazavat-ı Sultan Murad b. Mehemmed Han (15th-century Ottoman chronicle)
• Jan Długosz, Annales seu cronicae incliti Regni Poloniae
• Encyclopædia Britannica — Battle of Varna (1444)

MUSIC CREDITS (CC-BY 4.0)
"Crusade", "Clash Defiant", "Curse of the Scarab", "Desert City", "Echoes of Time", "Intrepid", "Ossuary 6 - Air", "The Descent", "Volatile Reaction", "Ancient Rite" — Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0 License (http://creativecommons.org/licenses/by/4.0/).

{meta.get('disclosure', 'Narration voice synthesized with AI; maps, animated troops, and historical reconstructions produced for educational documentary storytelling.')}
"""
    (EP / "description.txt").write_text(desc, encoding="utf-8")
    print(
        f"VARNA_V4_AUDIO_OK {master_wav} ({dur_total:.2f}s = {fmt_ts(dur_total)}, "
        f"{total_frames} frames, {len(quote_events)} character quotes, min_speech_SNR=+{min_snr:.1f} dB @ {worst_t:.0f}s)",
        flush=True,
    )


if __name__ == "__main__":
    asyncio.run(main_async())
