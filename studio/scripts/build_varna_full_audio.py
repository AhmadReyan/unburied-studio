"""Synthesize full 7-chapter narration + Hijaz Ottoman documentary score + YouTube chapters/SRT for LF02 (Crusade of Varna).

Reads:
  studio/longform/lf02-crusade-of-varna-agy/script.md
  studio/longform/lf02-crusade-of-varna-agy/episode.json

Writes:
  audio/voice.wav       (48 kHz mono PCM24, ~10:30-11:30 including 16s YouTube End Screen tail)
  audio/master.wav      (48 kHz stereo PCM24: narration + evolving 7-chapter Hijaz score + davul drums + synced SFX)
  audio/timeline.json   (exact start/end seconds & frames for all 7 chapters and every paragraph beat!)
  description.txt       (ready-to-paste YouTube description with exact 0:00 chapters & sources)
  captions.srt          (clean timed English subtitles ready for YouTube API upload)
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

SR = 48000
FPS = 30
VOICE = "en-US-BrianMultilingualNeural"
RATE = "+2%"
PARA_GAP_S = 0.42
CHAPTER_GAP_S = 1.15   # smooth breath for live lower-third PART N banner (zero dead-air card!)
END_SCREEN_TAIL_S = 16.0
ROOT = Path(__file__).resolve().parent.parent.parent
EP = ROOT / "studio" / "longform" / "lf02-crusade-of-varna-agy"

# Phonetic pronunciation polish for Edge-TTS (keeps display text untouched in script & SRT!)
PRONOUNCE_MAP = {
    "Władysław": "Vladislav",
    "Şihabeddin": "Shihabeddin",
    "Çandarlı": "Chandarlee",
    "Coja Hızır": "Koja Hizir",
    "Niš": "Nish",
    "Mohács": "Mohach",
    "Branković": "Brankovich",
    "Alaeddin": "Alaa-eddin",
    "Zlatitsa": "Zla-teet-sa",
    "Kunovica": "Koo-no-veet-sa",
    "Wagenburg": "Vah-gen-boorg",
    "Sipahi": "Sih-pah-hee",
    "Mircea": "Meer-cha",
    "Edirne": "Eh-deer-neh",
}


def find_ffmpeg() -> str:
    cfg = ROOT / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / "ffmpeg.exe").exists():
            return str(Path(d) / "ffmpeg.exe")
    return "ffmpeg"


def moving_avg(x: np.ndarray, w: int) -> np.ndarray:
    w = max(1, int(w))
    pl = w // 2
    pr = w - 1 - pl
    xp = np.pad(x, (pl, pr), mode="edge")
    cs = np.concatenate(([0.0], np.cumsum(xp, dtype=np.float64)))
    return (cs[w:] - cs[:-w]) / w


def env_ad(n: int, atk: float, dec: float) -> np.ndarray:
    e = np.ones(n, dtype=np.float64)
    na = max(1, min(n, int(atk * SR)))
    nd = max(1, min(n, int(dec * SR)))
    e[:na] = np.linspace(0.0, 1.0, na)
    e[-nd:] *= np.linspace(1.0, 0.0, nd)
    return e


def add_st(buf: np.ndarray, mono: np.ndarray, t_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = max(0, int(round(t_s * SR)))
    i1 = min(buf.shape[0], i0 + len(mono))
    if i1 <= i0:
        return
    seg = mono[: i1 - i0] * gain
    buf[i0:i1, 0] += seg * np.sqrt(0.5 * (1.0 - pan))
    buf[i0:i1, 1] += seg * np.sqrt(0.5 * (1.0 + pan))


def parse_chapters(md: str) -> list[dict]:
    chs, cur = [], None
    for raw in md.splitlines():
        ln = raw.strip()
        if ln.startswith("## "):
            if cur:
                chs.append(cur)
            title = re.sub(r"^Chapter\s+\d+\s*:\s*", "", ln[3:].strip(), flags=re.I)
            cur = {"title": title, "paragraphs": []}
        elif ln and not ln.startswith("# ") and cur is not None:
            cur["paragraphs"].append(ln)
    if cur:
        chs.append(cur)
    return chs


def to_spoken(text: str) -> str:
    s = text.replace("—", ", ")
    for k, v in PRONOUNCE_MAP.items():
        s = s.replace(k, v)
    return s


async def tts_para(text: str, mp3: Path, wav: Path, ffmpeg: str) -> np.ndarray:
    if not wav.exists():
        spoken = to_spoken(text)
        for attempt in range(5):
            try:
                comm = edge_tts.Communicate(spoken, voice=VOICE, rate=RATE)
                await asyncio.wait_for(comm.save(str(mp3)), timeout=35.0)
                break
            except Exception as e:
                print(f"  tts retry {attempt+1} ({type(e).__name__})", flush=True)
                if attempt == 4:
                    raise
                await asyncio.sleep(1.5)
        subprocess.run(
            [ffmpeg, "-y", "-v", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s24le", str(wav)],
            check=True,
        )
    y, _ = sf.read(str(wav), dtype="float64")
    nz = np.where(np.abs(y) > 0.004)[0]
    if len(nz) > 0:
        a = max(0, int(nz[0]) - int(0.03 * SR))
        b = min(len(y), int(nz[-1]) + int(0.07 * SR))
        y = y[a:b]
    return y


def fmt_ts(sec: float) -> str:
    s = int(round(sec))
    return f"{s // 60}:{s % 60:02d}"


def fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# ---------- Ottoman Hijaz / Medieval Epic Synthesizers ----------

def synth_oud(freq: float, dur_s: float = 0.72) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    y = (
        1.00 * np.sin(2 * np.pi * freq * t) * np.exp(-t * 4.6)
        + 0.52 * np.sin(2 * np.pi * freq * 2.002 * t) * np.exp(-t * 8.0)
        + 0.24 * np.sin(2 * np.pi * freq * 3.005 * t) * np.exp(-t * 13.0)
    )
    return y * env_ad(n, 0.004, 0.08)


def synth_davul(deep: bool = True) -> np.ndarray:
    dur_s = 0.52 if deep else 0.22
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    if deep:
        f = 102.0 * np.exp(-t * 12.0) + 50.0
        ph = 2 * np.pi * np.cumsum(f) / SR
        return np.tanh(np.sin(ph) * np.exp(-t * 5.8) * 1.25) * env_ad(n, 0.003, 0.08)
    f = 230.0 * np.exp(-t * 26.0) + 122.0
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 15.0) * 0.52 * env_ad(n, 0.002, 0.04)


def synth_pad(freqs: list[float], dur_s: float, bright: float = 0.28) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    y = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        vib = 1.0 + 0.0022 * np.sin(2 * np.pi * (3.8 + 0.25 * idx) * t)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        y += (np.sin(ph) + bright * 0.42 * np.sin(2 * ph) + bright * 0.18 * np.sin(3 * ph)) / len(freqs)
    sos = signal.butter(2, 820.0 + bright * 800.0, btype="lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, y) * env_ad(n, min(1.3, dur_s * 0.2), min(1.5, dur_s * 0.25))


def synth_chapter_sting(rng: np.random.Generator) -> np.ndarray:
    dur_s = 1.6
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    bell = (
        0.55 * np.sin(2 * np.pi * 293.66 * t) * np.exp(-t * 2.3)
        + 0.35 * np.sin(2 * np.pi * 440.00 * t) * np.exp(-t * 2.6)
        + 0.22 * np.sin(2 * np.pi * 369.99 * t) * np.exp(-t * 3.0)  # F# Hijaz color!
    ) * env_ad(n, 0.015, 0.3)
    drum = synth_davul(deep=True)
    y = bell.copy()
    y[: len(drum)] += drum * 0.55
    return y


def synth_clash(rng: np.random.Generator) -> np.ndarray:
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * (86.0 * np.exp(-t * 6.0) + 35.0) * t) * np.exp(-t * 3.8)
    ring = (np.sin(2 * np.pi * 1650 * t) + 0.5 * np.sin(2 * np.pi * 2480 * t)) * np.exp(-t * 14.0) * 0.32
    return np.tanh((sub + ring) * 1.15) * env_ad(n, 0.003, 0.14)


def synth_coins(rng: np.random.Generator) -> np.ndarray:
    n = int(1.6 * SR)
    out = np.zeros(n, dtype=np.float64)
    for k in range(8):
        t0 = k * 0.18 + rng.uniform(0, 0.03)
        cn = int(0.28 * SR)
        ct = np.arange(cn) / SR
        f0 = rng.uniform(3100.0, 4400.0)
        cl = (np.sin(2 * np.pi * f0 * ct) + 0.55 * np.sin(2 * np.pi * f0 * 1.48 * ct)) * np.exp(-ct * 24.0)
        i0 = int(t0 * SR)
        i1 = min(n, i0 + cn)
        out[i0:i1] += cl[: i1 - i0] * 0.35
    return out


def synth_war_horn(dur: float = 2.8, f0: float = 110.0) -> np.ndarray:
    """Deep medieval brass war horn / Ottoman battle call."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1.0 + 0.008 * np.sin(2 * np.pi * 4.5 * t)
    ph = 2 * np.pi * f0 * np.cumsum(vib) / SR
    sig = (
        0.55 * np.sin(ph)
        + 0.42 * np.sin(2 * ph)
        + 0.28 * np.sin(3 * ph)
        + 0.16 * np.sin(4 * ph)
        + 0.08 * np.sin(5 * ph)
    )
    sos = signal.butter(3, 1150.0, btype="low", fs=SR, output="sos")
    sig = signal.sosfilt(sos, sig)
    return np.tanh(sig * 0.9) * env_ad(n, 0.22, 0.65)


def synth_hoofbeats(dur: float, rng: np.random.Generator) -> np.ndarray:
    """Thundering medieval cavalry gallop rhythm (layered low dirt thuds)."""
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    # 3-beat gallop bursts across multiple horses
    for horse in range(3):
        t = horse * 0.09
        while t < dur - 0.15:
            for step_off, amp in [(0.0, 0.75), (0.09, 0.55), (0.19, 0.95)]:
                i0 = int((t + step_off + rng.uniform(-0.01, 0.01)) * SR)
                hn = int(0.085 * SR)
                if i0 < 0 or i0 + hn >= n:
                    continue
                ht = np.arange(hn) / SR
                thud = (
                    np.sin(2 * np.pi * (95.0 * np.exp(-ht * 24.0) + 42.0) * ht) * np.exp(-ht * 26.0)
                    + rng.standard_normal(hn) * np.exp(-ht * 35.0) * 0.28
                )
                out[i0 : i0 + hn] += thud * amp * 0.34
            t += rng.uniform(0.36, 0.44)
    sos = signal.butter(2, 420.0, btype="low", fs=SR, output="sos")
    return np.tanh(signal.sosfilt(sos, out) * 1.1) * env_ad(n, 0.35, 0.55)


def synth_melee_clash(dur: float, rng: np.random.Generator, intensity: float = 1.0) -> np.ndarray:
    """Layered steel-on-steel sword clashes, shield impacts, and battle chaos."""
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    t = 0.05
    while t < dur - 0.35:
        i0 = int(t * SR)
        # Metallic sword ring (inharmonic steel partials)
        cn = int(0.36 * SR)
        if i0 + cn < n:
            ct = np.arange(cn) / SR
            f1 = rng.uniform(1750.0, 3200.0)
            f2 = f1 * rng.uniform(1.41, 1.72)
            f3 = f1 * rng.uniform(2.15, 2.55)
            ring = (
                0.55 * np.sin(2 * np.pi * f1 * ct)
                + 0.38 * np.sin(2 * np.pi * f2 * ct)
                + 0.22 * np.sin(2 * np.pi * f3 * ct)
            ) * np.exp(-ct * rng.uniform(11.0, 19.0))
            # Crisp steel impact transient + wooden shield thud
            thud = np.sin(2 * np.pi * (120.0 * np.exp(-ct * 22.0) + 52.0) * ct) * np.exp(-ct * 18.0) * 0.65
            spark = rng.standard_normal(cn) * np.exp(-ct * 60.0) * 0.32
            out[i0 : i0 + cn] += (ring * 0.48 + thud + spark) * rng.uniform(0.45, 1.0) * intensity
        t += rng.uniform(0.16, 0.48)
    return np.tanh(out * 0.85) * env_ad(n, 0.15, 0.45)


def synth_arrow_volley(dur: float, rng: np.random.Generator) -> np.ndarray:
    """Storm of Janissary arrows hissing through air + wooden stake thwacks."""
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    t = 0.05
    while t < dur - 0.35:
        i0 = int(t * SR)
        an = int(0.28 * SR)
        if i0 + an < n:
            at = np.arange(an) / SR
            # Air whoosh (bandpass noise burst)
            noise = rng.standard_normal(an)
            sos = signal.butter(2, [950.0, 3400.0], btype="bandpass", fs=SR, output="sos")
            whoosh = signal.sosfilt(sos, noise) * np.sin(np.pi * at / 0.28) ** 1.5
            # Crisp wooden thwack at end of arrow flight
            thw = np.sin(2 * np.pi * 210.0 * np.maximum(0.0, at - 0.18)) * np.exp(-np.maximum(0.0, at - 0.18) * 45.0) * (at > 0.18)
            out[i0 : i0 + an] += (whoosh * 0.55 + thw * 0.40) * rng.uniform(0.45, 1.0)
        t += rng.uniform(0.07, 0.18)
    return np.tanh(out * 1.1) * env_ad(n, 0.18, 0.35)


def synth_battle_wind(dur: float, rng: np.random.Generator) -> np.ndarray:
    """Low moody howling Varna battlefield wind bed."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    sos = signal.butter(3, [190.0, 620.0], btype="bandpass", fs=SR, output="sos")
    w = signal.sosfilt(sos, noise)
    swell = 0.65 + 0.35 * np.sin(2 * np.pi * 0.13 * t)
    return w * swell * 0.28 * env_ad(n, 1.5, 2.0)


def synth_king_fall_impact(rng: np.random.Generator) -> np.ndarray:
    """Massive cinematic sub-boom + shattering steel ring on King Wladyslaw's death."""
    n = int(3.2 * SR)
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (78.0 * np.exp(-t * 4.5) + 32.0) * t) * np.exp(-t * 2.1)
    steel = (np.sin(2 * np.pi * 1980 * t) + 0.6 * np.sin(2 * np.pi * 2940 * t)) * np.exp(-t * 6.5) * 0.42
    crash = rng.standard_normal(n) * np.exp(-t * 14.0) * 0.35
    return np.tanh((boom * 1.2 + steel + crash) * 1.1) * env_ad(n, 0.004, 0.6)


def score_chapter(buf: np.ndarray, start_s: float, end_s: float, mood: str) -> None:
    """Lay down chapter-tailored Ottoman Hijaz / medieval epic documentary cue."""
    configs = {
        # (chords, mel_notes, bpm, drum_inten, bright)
        "hook":      ([[73.42, 110.00, 146.83, 185.00], [73.42, 110.00, 155.56, 185.00]], [293.66, 311.13, 369.99, 293.66], 96,  0.14, 0.24),
        "winter":    ([[65.41, 98.00, 130.81, 155.56],  [73.42, 110.00, 146.83, 174.61]], [261.63, 293.66, 311.13, 261.63], 92,  0.10, 0.18),
        "march":     ([[73.42, 110.00, 146.83, 174.61], [65.41, 98.00, 130.81, 164.81]],  [293.66, 329.63, 349.23, 293.66], 108, 0.18, 0.26),
        "bosphorus": ([[73.42, 110.00, 155.56, 185.00], [69.30, 110.00, 146.83, 185.00]], [293.66, 369.99, 392.00, 311.13], 112, 0.20, 0.30),
        "trap":      ([[65.41, 98.00, 138.59, 164.81],  [73.42, 110.00, 146.83, 185.00]], [293.66, 311.13, 277.18, 220.00], 98,  0.17, 0.22),
        "battle":    ([[73.42, 110.00, 146.83, 185.00], [77.78, 116.54, 155.56, 185.00]], [293.66, 369.99, 440.00, 392.00], 118, 0.28, 0.36),
        "aftermath": ([[73.42, 110.00, 146.83, 185.00], [82.41, 123.47, 164.81, 220.00]], [293.66, 369.99, 440.00, 587.33], 88,  0.11, 0.30),
    }
    chords, mel, bpm, d_int, bright = configs.get(mood, configs["hook"])
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4.0
    t = start_s
    bar = 0
    while t < end_s - 0.5:
        seg = min(bar_s * 2.0 + 0.4, end_s - t)
        if seg > 0.8:
            add_st(buf, synth_pad(chords[bar % len(chords)], seg, bright=bright), t, gain=0.14)
        for s in range(8):
            bt = t + s * beat_s
            if bt >= end_s - 0.2:
                break
            if s % 2 == 0:
                add_st(buf, synth_oud(mel[(bar * 2 + s // 2) % len(mel)], 0.70), bt, gain=0.11, pan=0.22 if s % 4 == 0 else -0.22)
            if d_int > 0:
                if s % 4 == 0:
                    add_st(buf, synth_davul(deep=True), bt, gain=d_int, pan=0.0)
                elif s % 4 in (2, 3):
                    add_st(buf, synth_davul(deep=False), bt, gain=d_int * 0.62, pan=-0.12)
        t += bar_s * 2.0
        bar += 1


async def main_async() -> None:
    ffmpeg = find_ffmpeg()
    chapters = parse_chapters((EP / "script.md").read_text(encoding="utf-8"))
    meta = json.loads((EP / "episode.json").read_text(encoding="utf-8"))

    aud_dir = EP / "audio"
    chk_dir = aud_dir / "_chunks"
    chk_dir.mkdir(parents=True, exist_ok=True)

    chunks: list[np.ndarray] = []
    cur_t = 0.0

    def push_sil(d: float) -> None:
        nonlocal cur_t
        n = int(round(d * SR))
        if n > 0:
            chunks.append(np.zeros(n, dtype=np.float64))
            cur_t += n / SR

    push_sil(0.40)

    tl_chapters: list[dict] = []
    srt_entries: list[str] = []
    srt_idx = 1

    for ci, ch in enumerate(chapters):
        if ci > 0:
            push_sil(CHAPTER_GAP_S)
        ch_start = 0.0 if ci == 0 else cur_t - 0.15
        paras_meta: list[dict] = []
        for pi, ptxt in enumerate(ch["paragraphs"]):
            mp3 = chk_dir / f"c{ci+1:02d}_p{pi:02d}.mp3"
            wav = chk_dir / f"c{ci+1:02d}_p{pi:02d}.wav"
            arr = await tts_para(ptxt, mp3, wav, ffmpeg)
            ps = cur_t
            chunks.append(arr)
            cur_t += len(arr) / SR
            pe = cur_t
            paras_meta.append({
                "index": pi,
                "start_s": round(ps, 3),
                "end_s": round(pe, 3),
                "start_frame": int(round(ps * FPS)),
                "end_frame": int(round(pe * FPS)),
                "text": ptxt,
                "words": len(ptxt.split()),
            })
            # Split paragraph sentences into clean SRT subtitles
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", ptxt) if s.strip()]
            tot_chars = max(1, sum(len(s) for s in sents))
            st_cur = ps
            for s_txt in sents:
                sd = (pe - ps) * (len(s_txt) / tot_chars)
                srt_entries.append(f"{srt_idx}\n{fmt_srt_time(st_cur)} --> {fmt_srt_time(st_cur + sd)}\n{s_txt}\n")
                srt_idx += 1
                st_cur += sd
            if pi < len(ch["paragraphs"]) - 1:
                push_sil(PARA_GAP_S)

        if ci == len(chapters) - 1:
            speech_end_s = cur_t
            push_sil(END_SCREEN_TAIL_S)
        ch_end = cur_t if ci == len(chapters) - 1 else cur_t + CHAPTER_GAP_S - 0.15
        tl_chapters.append({
            "id": ci + 1,
            "title": ch["title"],
            "timestamp": fmt_ts(ch_start),
            "start_s": round(ch_start, 3),
            "end_s": round(ch_end, 3),
            "start_frame": int(round(ch_start * FPS)),
            "end_frame": int(round(ch_end * FPS)),
            "words": sum(p["words"] for p in paras_meta),
            "paragraphs": paras_meta,
        })
        print(f"CH {ci+1} [{fmt_ts(ch_start)} - {fmt_ts(ch_end)}] {ch['title']} ({len(paras_meta)} paras, {sum(p['words'] for p in paras_meta)} words)", flush=True)

    voice = np.concatenate(chunks)
    n_total = len(voice)
    dur_total = n_total / SR
    total_frames = int(round(dur_total * FPS))
    tl_chapters[-1]["end_s"] = round(dur_total, 3)
    tl_chapters[-1]["end_frame"] = total_frames
    # Ensure contiguous frame boundaries across chapters
    for i in range(len(tl_chapters) - 1):
        tl_chapters[i]["end_frame"] = tl_chapters[i + 1]["start_frame"]
        tl_chapters[i]["end_s"] = tl_chapters[i + 1]["start_s"]

    sf.write(str(aud_dir / "voice.wav"), voice.astype(np.float32), SR, subtype="PCM_24")

    # --- Synthesize Full 7-Chapter Ottoman Hijaz Documentary Score + Synced SFX ---
    rng = np.random.default_rng(14441110)
    music = np.zeros((n_total, 2), dtype=np.float64)
    sfx = np.zeros((n_total, 2), dtype=np.float64)

    moods = ["hook", "winter", "march", "bosphorus", "trap", "battle", "aftermath"]
    for idx, ch in enumerate(tl_chapters):
        score_chapter(music, float(ch["start_s"]), float(ch["end_s"]), moods[idx])
        if idx > 0:
            add_st(sfx, synth_chapter_sting(rng), float(ch["start_s"]) - 0.15, gain=0.34)

    # Synced narrative & BATTLE FIGHTING SFX on key paragraphs!
    # Ch 4: Gold ducat coin clinks on the "one gold ducat" paragraph
    for p in tl_chapters[3]["paragraphs"]:
        if "ducat" in p["text"].lower():
            add_st(sfx, synth_coins(rng), p["start_s"] + 1.2, gain=0.42, pan=0.18)

    # Ch 5: Opening war horn tucked cleanly into the silence gap right before Battle of Varna
    ch5_end = float(tl_chapters[4]["end_s"])
    add_st(sfx, synth_war_horn(2.2, 110.0), ch5_end - 0.55, gain=0.28, pan=-0.15)

    # Ch 6 (Battle of Varna): Layered wind, war horns, cavalry hoofbeats, sword clashes, arrow volleys & King's fall!
    ch6_s = float(tl_chapters[5]["start_s"])
    ch6_e = float(tl_chapters[5]["end_s"])
    add_st(sfx, synth_battle_wind(ch6_e - ch6_s, rng), ch6_s, gain=0.22, pan=0.0)
    add_st(sfx, synth_war_horn(2.6, 146.83), ch6_s + 0.3, gain=0.40, pan=0.18)

    for p in tl_chapters[5]["paragraphs"]:
        pt = p["text"].lower()
        ps, pd = float(p["start_s"]), max(2.0, float(p["end_s"]) - float(p["start_s"]))
        if "karaca bey" in pt and "probed" in pt:
            add_st(sfx, synth_hoofbeats(min(pd, 11.0), rng), ps + 0.5, gain=0.44, pan=-0.25)
            add_st(sfx, synth_melee_clash(min(pd * 0.7, 7.0), rng, 0.8), ps + 3.0, gain=0.36, pan=-0.18)
        elif "counterstroke" in pt:
            add_st(sfx, synth_hoofbeats(min(pd, 12.0), rng), ps + 0.3, gain=0.48, pan=0.15)
            add_st(sfx, synth_melee_clash(min(pd * 0.8, 11.0), rng, 1.0), ps + 2.5, gain=0.44, pan=-0.20)
        elif "şihabeddin" in pt or "rumelian" in pt:
            add_st(sfx, synth_hoofbeats(min(pd, 10.0), rng), ps + 0.4, gain=0.44, pan=0.25)
            add_st(sfx, synth_melee_clash(min(pd * 0.75, 9.0), rng, 0.95), ps + 1.8, gain=0.42, pan=0.22)
        elif "pointed his lance" in pt or "five hundred knights" in pt:
            add_st(sfx, synth_war_horn(2.2, 130.81), ps + 0.6, gain=0.34, pan=-0.12)
            add_st(sfx, synth_hoofbeats(min(pd, 10.0), rng), ps + 1.5, gain=0.52, pan=0.0)
        elif "storm of arrows" in pt:
            add_st(sfx, synth_arrow_volley(min(pd, 11.0), rng), ps + 0.2, gain=0.52, pan=0.08)
            add_st(sfx, synth_melee_clash(min(pd * 0.65, 8.0), rng, 0.9), ps + 3.2, gain=0.42, pan=-0.10)
        elif "coja hızır" in pt:
            add_st(sfx, synth_melee_clash(4.5, rng, 1.0), ps + 0.4, gain=0.42, pan=0.0)
            add_st(sfx, synth_king_fall_impact(rng), ps + 4.8, gain=0.62, pan=0.0)
        elif "counter-attack" in pt or "surged outward" in pt:
            add_st(sfx, synth_war_horn(2.8, 110.0), ps + 1.2, gain=0.40, pan=0.20)
            add_st(sfx, synth_hoofbeats(min(pd, 12.0), rng), ps + 2.0, gain=0.46, pan=-0.15)
            add_st(sfx, synth_melee_clash(min(pd * 0.7, 9.0), rng, 0.9), ps + 2.8, gain=0.40, pan=0.12)
        elif "cut back through" in pt or "cesarini" in pt:
            add_st(sfx, synth_hoofbeats(min(pd * 0.75, 10.0), rng), ps + 0.5, gain=0.40, pan=-0.22)
            add_st(sfx, synth_melee_clash(min(pd * 0.55, 7.0), rng, 0.75), ps + 1.5, gain=0.34, pan=0.18)

    # Ch 7: Distant siege bombard boom on Constantinople 1453!
    for p in tl_chapters[6]["paragraphs"]:
        if "1453" in p["text"]:
            add_st(sfx, synth_king_fall_impact(rng), float(p["start_s"]) + 2.4, gain=0.45, pan=0.12)

    # Strictly L2-normalized hall reverb
    ir_n = int(1.2 * SR)
    ir_t = np.arange(ir_n) / SR
    tl_ir = rng.standard_normal(ir_n) * np.exp(-ir_t * 3.8); tl_ir[0] = 0.0
    tr_ir = rng.standard_normal(ir_n) * np.exp(-ir_t * 3.6); tr_ir[0] = 0.0
    tl_ir = tl_ir / (np.sqrt(np.sum(tl_ir ** 2)) + 1e-12) * 0.24; tl_ir[0] = 1.0
    tr_ir = tr_ir / (np.sqrt(np.sum(tr_ir ** 2)) + 1e-12) * 0.24; tr_ir[0] = 1.0

    # Voice-relative balancing & ducking (>= +14 dB SNR under speech!)
    v_env = moving_avg(np.abs(voice), int(0.18 * SR))
    sp_mask = v_env > 0.015
    v_rms = float(np.sqrt(np.mean(voice[sp_mask] ** 2))) + 1e-9

    m_rms = float(np.sqrt(np.mean(music ** 2))) + 1e-9
    s_rms = float(np.sqrt(np.mean(sfx ** 2))) + 1e-9
    bed = music * (v_rms * 10 ** (-20.0 / 20.0) / m_rms) + sfx * (v_rms * 10 ** (-20.5 / 20.0) / s_rms)

    bed_wet = np.column_stack([
        signal.fftconvolve(bed[:, 0], tl_ir, mode="full")[:n_total],
        signal.fftconvolve(bed[:, 1], tr_ir, mode="full")[:n_total],
    ])
    sos_notch = signal.butter(2, [1500.0, 3500.0], btype="bandstop", fs=SR, output="sos")
    bed_eq = np.column_stack([
        0.45 * bed_wet[:, 0] + 0.55 * signal.sosfilt(sos_notch, bed_wet[:, 0]),
        0.45 * bed_wet[:, 1] + 0.55 * signal.sosfilt(sos_notch, bed_wet[:, 1]),
    ])
    duck = moving_avg(np.where(sp_mask, 0.42, 0.96), int(0.18 * SR))
    bed_final = bed_eq * duck[:, None]

    # Rolling 0.4s safety ceiling so BGM/SFX NEVER overpowers voice (enforces >= +14 dB SNR everywhere!)
    b_mono = 0.5 * (bed_final[:, 0] + bed_final[:, 1])
    b_rms_env = np.sqrt(np.maximum(0.0, moving_avg(b_mono ** 2, int(0.4 * SR))) + 1e-12)
    max_b = np.where(sp_mask, v_rms * 10 ** (-20.5 / 20.0), v_rms * 10 ** (-12.5 / 20.0))
    bed_final *= moving_avg(np.minimum(1.0, max_b / b_rms_env), int(0.10 * SR))[:, None]

    # Smooth 3s fade-out at the very end of the 16s End Screen
    fn = min(n_total, int(3.0 * SR))
    bed_final[-fn:, :] *= np.linspace(1.0, 0.0, fn)[:, None]

    v_st = np.column_stack([voice, voice]) * 0.94
    mix = v_st + bed_final
    pk = float(np.max(np.abs(mix)))
    if pk > 0.94:
        mix *= 0.94 / pk

    min_snr = 999.0
    worst_t = 0.0
    for s in range(0, int(dur_total), 2):
        a, b = s * SR, min(n_total, (s + 2) * SR)
        vr = float(np.sqrt(np.mean(v_st[a:b] ** 2))) + 1e-12
        br = float(np.sqrt(np.mean(bed_final[a:b] ** 2))) + 1e-12
        if vr > v_rms * 0.30:
            snr = 20.0 * np.log10(vr / br)
            if snr < min_snr:
                min_snr, worst_t = snr, float(s)

    master_wav = aud_dir / "master.wav"
    sf.write(str(master_wav), mix.astype(np.float32), SR, subtype="PCM_24")

    tl = {
        "voice": f"edge:{VOICE} rate={RATE}",
        "fps": FPS,
        "duration_s": round(dur_total, 3),
        "speech_end_s": round(speech_end_s, 3),
        "end_screen_start_frame": int(round(speech_end_s * FPS)),
        "total_frames": total_frames,
        "total_words": sum(c["words"] for c in tl_chapters),
        "min_speech_snr_db": round(min_snr, 1),
        "chapters": tl_chapters,
    }
    (aud_dir / "timeline.json").write_text(json.dumps(tl, indent=2), encoding="utf-8")
    (EP / "captions.srt").write_text("\n".join(srt_entries), encoding="utf-8")

    ch_lines = "\n".join(f"{c['timestamp']} {c['title']}" for c in tl_chapters)
    desc = f"""On November 10, 1444, an Ottoman sultan came out of retirement and rode into battle with a torn ten-year peace treaty nailed to a spear.

Six weeks earlier, Sultan Murad II had abdicated the throne to his 12-year-old son, Mehmed II — the future conqueror of Constantinople. Seeing a child on the Ottoman throne, Papal Legate Cardinal Cesarini declared the Peace of Szeged void and launched Europe's last great Crusade down the Danube while Venetian warships sealed the Dardanelles.

Then Genoese merchants secretly ferried 40,000 Ottoman soldiers across the Bosphorus for one gold ducat per man — setting up one of the most dramatic reversals in medieval military history at the Battle of Varna.

Chapters:
{ch_lines}

Sources:
- Colin Imber, The Crusade of Varna, 1443–45 (Ashgate, 2006)
- John Jefferson, The Holy Wars of King Wladislas and Sultan Murad (Brill, 2012)
- Encyclopaedia Britannica, "Battle of Varna (1444)" & "Murad II"
- Contemporary Venetian, Genoese & Ottoman chronicles (Gazavat-i Sultan Murad, Jehan de Wavrin)

{meta.get("disclosure_line", "")}

#OttomanEmpire #CrusadeOfVarna #AnimatedHistory #MedievalHistory #HistoryDocumentary #Unburied
"""
    (EP / "description.txt").write_text(desc, encoding="utf-8")
    print(f"VARNA_FULL_AUDIO_OK {master_wav} ({dur_total:.2f}s = {fmt_ts(dur_total)}, {total_frames} frames, {tl['total_words']} words, min_speech_SNR=+{min_snr:.1f} dB @ {worst_t:.0f}s)")


if __name__ == "__main__":
    asyncio.run(main_async())
