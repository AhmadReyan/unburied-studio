"""Synthesize 45s word-locked narration + original Hijaz/Ottoman documentary score & SFX for LF02 Varna Demo.

Outputs (under studio/longform/lf02-crusade-of-varna-agy/audio/):
  demo_voice.wav     (48 kHz mono PCM24)
  demo_timeline.json (exact frame boundaries for all 5 animated beats + word timings)
  demo_master.wav    (48 kHz stereo PCM24: narration + Hijaz cello/oud + davul war drums + synced SFX, >=+14dB SNR)
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import tempfile
from pathlib import Path

import edge_tts
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
FPS = 30
VOICE = "en-US-BrianMultilingualNeural"
RATE = "+2%"
ROOT = Path(__file__).resolve().parent.parent.parent
EP = ROOT / "studio" / "longform" / "lf02-crusade-of-varna-agy"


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


def parse_beats(md: str) -> list[dict]:
    beats, cur = [], None
    for raw in md.splitlines():
        ln = raw.strip()
        if ln.startswith("## "):
            if cur:
                beats.append(cur)
            cur = {"title": ln[3:].strip(), "lines": []}
        elif ln and not ln.startswith("# ") and cur is not None:
            cur["lines"].append(ln)
    if cur:
        beats.append(cur)
    for b in beats:
        b["text"] = " ".join(b["lines"])
    return beats


async def tts_beat(text: str, mp3: Path, wav: Path, ffmpeg: str) -> tuple[np.ndarray, list[dict]]:
    # Pronounce Polish king name smoothly for TTS while keeping display text accurate
    spoken = text.replace("Władysław", "Vladislav")
    words: list[dict] = []
    for attempt in range(4):
        try:
            words = []
            comm = edge_tts.Communicate(spoken, voice=VOICE, rate=RATE)
            with open(mp3, "wb") as f:
                async for chunk in comm.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        s = chunk["offset"] / 1e7
                        d = chunk["duration"] / 1e7
                        words.append({"w": chunk["text"], "s": s, "e": s + d})
            break
        except Exception as e:
            print(f"  tts retry {attempt+1}: {type(e).__name__}", flush=True)
            if attempt == 3:
                raise
            await asyncio.sleep(1.5)
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s24le", str(wav)],
        check=True,
    )
    y, _ = sf.read(str(wav), dtype="float64")
    nz = np.where(np.abs(y) > 0.004)[0]
    trim_lead = 0.0
    if len(nz) > 0:
        a = max(0, int(nz[0]) - int(0.03 * SR))
        b = min(len(y), int(nz[-1]) + int(0.08 * SR))
        trim_lead = a / SR
        y = y[a:b]
    for w in words:
        w["s"] = max(0.0, w["s"] - trim_lead)
        w["e"] = max(w["s"] + 0.05, w["e"] - trim_lead)
    return y, words


# --- Ottoman Hijaz Score & Tactile SFX Synthesizers ---

def synth_oud_pluck(freq: float, dur_s: float = 0.75) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    # Warm woody plucked string harmonics (oud character)
    y = (
        1.00 * np.sin(2 * np.pi * freq * t) * np.exp(-t * 4.5)
        + 0.55 * np.sin(2 * np.pi * freq * 2.002 * t) * np.exp(-t * 7.5)
        + 0.28 * np.sin(2 * np.pi * freq * 3.005 * t) * np.exp(-t * 12.0)
        + 0.14 * np.sin(2 * np.pi * freq * 4.01 * t) * np.exp(-t * 17.0)
    )
    return y * env_ad(n, 0.004, 0.08)


def synth_davul_hit(deep: bool = True) -> np.ndarray:
    dur_s = 0.52 if deep else 0.24
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    if deep:
        f = 105.0 * np.exp(-t * 12.0) + 52.0
        ph = 2 * np.pi * np.cumsum(f) / SR
        return np.tanh(np.sin(ph) * np.exp(-t * 5.8) * 1.3) * env_ad(n, 0.003, 0.08)
    else:
        f = 240.0 * np.exp(-t * 25.0) + 125.0
        ph = 2 * np.pi * np.cumsum(f) / SR
        return np.sin(ph) * np.exp(-t * 15.0) * 0.55 * env_ad(n, 0.002, 0.04)


def synth_hijaz_drone(freqs: list[float], dur_s: float) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    y = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        vib = 1.0 + 0.0025 * np.sin(2 * np.pi * (4.1 + 0.2 * idx) * t)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        y += (np.sin(ph) + 0.40 * np.sin(2 * ph) + 0.18 * np.sin(3 * ph)) / len(freqs)
    sos = signal.butter(2, 950.0, btype="lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, y) * env_ad(n, 0.9, 1.2)


def synth_coin_clinks(rng: np.random.Generator) -> np.ndarray:
    dur_s = 1.5
    n = int(dur_s * SR)
    out = np.zeros(n, dtype=np.float64)
    for k in range(7):
        t0 = k * 0.17 + rng.uniform(0.0, 0.04)
        cn = int(0.32 * SR)
        ct = np.arange(cn) / SR
        f0 = rng.uniform(3100.0, 4400.0)
        clink = (np.sin(2 * np.pi * f0 * ct) + 0.6 * np.sin(2 * np.pi * f0 * 1.48 * ct)) * np.exp(-ct * 24.0)
        i0 = int(t0 * SR)
        i1 = min(n, i0 + cn)
        out[i0:i1] += clink[: i1 - i0] * rng.uniform(0.25, 0.45)
    return out


def synth_parchment_rip(rng: np.random.Generator) -> np.ndarray:
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    sos = signal.butter(3, [900.0, 4800.0], btype="bandpass", fs=SR, output="sos")
    rip = signal.sosfilt(sos, x) * np.sin(np.pi * t / 0.45) ** 1.3 * (0.6 + 0.4 * np.sin(2 * np.pi * 24 * t))
    return rip * 0.5


def synth_clash_impact(rng: np.random.Generator) -> np.ndarray:
    n = int(0.95 * SR)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * (88.0 * np.exp(-t * 6.0) + 36.0) * t) * np.exp(-t * 3.5)
    ring = (np.sin(2 * np.pi * 1680 * t) + 0.5 * np.sin(2 * np.pi * 2540 * t)) * np.exp(-t * 14.0) * 0.35
    noise = signal.sosfilt(signal.butter(3, [500, 3200], btype="bandpass", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t * 18.0) * 0.35
    return np.tanh((sub + ring + noise) * 1.2) * env_ad(n, 0.003, 0.15)


async def main_async() -> None:
    ffmpeg = find_ffmpeg()
    beats = parse_beats((EP / "demo_script.md").read_text(encoding="utf-8"))
    chunks: list[np.ndarray] = []
    all_words: list[dict] = []
    beat_meta: list[dict] = []
    cur_t = 0.0

    def push_sil(d: float) -> None:
        nonlocal cur_t
        n = int(round(d * SR))
        chunks.append(np.zeros(n, dtype=np.float64))
        cur_t += n / SR

    push_sil(0.35)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for bi, b in enumerate(beats):
            b_start = 0.0 if bi == 0 else cur_t - 0.12
            arr, b_words = await tts_beat(b["text"], td_p / f"b{bi}.mp3", td_p / f"b{bi}.wav", ffmpeg)
            speech_s = cur_t
            chunks.append(arr)
            for w in b_words:
                all_words.append({"w": w["w"], "s": round(speech_s + w["s"], 3), "e": round(speech_s + w["e"], 3), "beat": bi})
            cur_t += len(arr) / SR
            push_sil(0.45 if bi < len(beats) - 1 else 2.8)  # 2.8s dramatic closing title card sustain!
            b_end = cur_t if bi == len(beats) - 1 else cur_t - 0.12
            beat_meta.append({
                "id": bi + 1,
                "title": b["title"],
                "start_s": round(b_start, 3),
                "end_s": round(b_end, 3),
                "start_frame": int(round(b_start * FPS)),
                "end_frame": int(round(b_end * FPS)),
                "speech_s": round(speech_s, 3),
            })
            print(f"BEAT {bi+1}: [{b_start:.2f}s - {b_end:.2f}s] {b['title']} ({len(b_words)} words)", flush=True)

    voice = np.concatenate(chunks)
    n_total = len(voice)
    dur_total = n_total / SR
    total_frames = int(round(dur_total * FPS))
    beat_meta[-1]["end_frame"] = total_frames

    # Locate exact keyword timestamps for razor-sharp visual + SFX triggers!
    def find_word_t(sub: str, default_s: float) -> float:
        sub_l = sub.lower()
        for w in all_words:
            if sub_l in w["w"].lower():
                return float(w["s"])
        return default_s

    triggers = {
        "tear_treaty_s": find_word_t("tore", beat_meta[0]["start_s"] + 4.5),
        "seal_strait_s": find_word_t("sealed", beat_meta[1]["start_s"] + 4.5),
        "gold_ducat_s": find_word_t("ducat", beat_meta[2]["start_s"] + 5.0),
        "spear_s": find_word_t("spear", beat_meta[3]["end_s"] - 1.5),
        "flanks_s": find_word_t("shattered", beat_meta[4]["start_s"] + 1.5),
        "charge_s": find_word_t("charged", beat_meta[4]["start_s"] + 6.0),
        "unhorsed_s": find_word_t("unhorsed", beat_meta[4]["start_s"] + 8.5),
        "title_card_s": round(dur_total - 2.6, 3),
    }

    aud_dir = EP / "audio"
    aud_dir.mkdir(parents=True, exist_ok=True)
    sf.write(str(aud_dir / "demo_voice.wav"), voice.astype(np.float32), SR, subtype="PCM_24")

    # --- Synthesize Original Hijaz Ottoman Documentary Score & Synced SFX ---
    rng = np.random.default_rng(14441110)
    music = np.zeros((n_total, 2), dtype=np.float64)
    sfx = np.zeros((n_total, 2), dtype=np.float64)

    # D Hijaz drone (D2=73.42, A2=110.0, D3=146.83, Eb3=155.56, F#3=185.00, A3=220.0)
    add_st(music, synth_hijaz_drone([73.42, 110.00, 146.83], beat_meta[1]["end_s"]), 0.0, gain=0.18)
    add_st(music, synth_hijaz_drone([73.42, 110.00, 155.56, 185.00], beat_meta[3]["end_s"] - beat_meta[2]["start_s"]), beat_meta[2]["start_s"], gain=0.22)
    add_st(music, synth_hijaz_drone([73.42, 110.00, 146.83, 185.00, 220.00], dur_total - beat_meta[4]["start_s"]), beat_meta[4]["start_s"], gain=0.25)

    # Hijaz Oud Motif & Davul War Drum Pulse (108 BPM = 0.555s/beat)
    hijaz_mel = [293.66, 311.13, 369.99, 392.00, 369.99, 311.13, 293.66, 220.00]
    beat_s = 60.0 / 108.0
    step = 0
    t = 0.4
    while t < dur_total - 2.6:
        # Pause drums briefly right on "unhorsed him" for maximum shock!
        in_drop = abs(t - triggers["unhorsed_s"]) < 0.8
        if not in_drop:
            # Oud motif every 2 beats
            if step % 2 == 0:
                f = hijaz_mel[(step // 2) % len(hijaz_mel)]
                add_st(music, synth_oud_pluck(f, 0.72), t, gain=0.13, pan=0.22 if (step % 4 == 0) else -0.22)
            # Davul war drums kick in from Beat 2 onward, intensifying in Beat 4-5!
            if t >= beat_meta[1]["start_s"]:
                inten = 0.24 if t >= beat_meta[3]["start_s"] else 0.14
                if step % 4 == 0:
                    add_st(music, synth_davul_hit(deep=True), t, gain=inten, pan=0.0)
                elif step % 4 in (2, 3):
                    add_st(music, synth_davul_hit(deep=False), t, gain=inten * 0.65, pan=-0.12)
        t += beat_s
        step += 1

    # Word-locked Tactile SFX
    add_st(sfx, synth_parchment_rip(rng), triggers["tear_treaty_s"] - 0.05, gain=0.45)
    add_st(sfx, synth_davul_hit(deep=True), triggers["seal_strait_s"], gain=0.45)
    add_st(sfx, synth_coin_clinks(rng), triggers["gold_ducat_s"] - 0.15, gain=0.38, pan=0.18)
    add_st(sfx, synth_clash_impact(rng), triggers["flanks_s"], gain=0.42)
    add_st(sfx, synth_clash_impact(rng), triggers["unhorsed_s"], gain=0.58)
    add_st(sfx, synth_davul_hit(deep=True), triggers["title_card_s"], gain=0.50)

    # Strictly L2-normalized hall reverb (dry=1.0, wet=0.24)
    ir_n = int(1.2 * SR)
    ir_t = np.arange(ir_n) / SR
    tl_ir = rng.standard_normal(ir_n) * np.exp(-ir_t * 3.8); tl_ir[0] = 0.0
    tr_ir = rng.standard_normal(ir_n) * np.exp(-ir_t * 3.6); tr_ir[0] = 0.0
    tl_ir = tl_ir / (np.sqrt(np.sum(tl_ir ** 2)) + 1e-12) * 0.24; tl_ir[0] = 1.0
    tr_ir = tr_ir / (np.sqrt(np.sum(tr_ir ** 2)) + 1e-12) * 0.24; tr_ir[0] = 1.0

    # Voice-relative balancing & ducking (>= +14 dB SNR under speech!)
    v_env = moving_avg(np.abs(voice), int(0.16 * SR))
    sp_mask = v_env > 0.015
    v_rms = float(np.sqrt(np.mean(voice[sp_mask] ** 2))) + 1e-9

    m_rms = float(np.sqrt(np.mean(music ** 2))) + 1e-9
    s_rms = float(np.sqrt(np.mean(sfx ** 2))) + 1e-9
    bed = music * (v_rms * 10 ** (-17.5 / 20.0) / m_rms) + sfx * (v_rms * 10 ** (-15.0 / 20.0) / s_rms)

    bed_wet = np.column_stack([
        signal.fftconvolve(bed[:, 0], tl_ir, mode="full")[:n_total],
        signal.fftconvolve(bed[:, 1], tr_ir, mode="full")[:n_total],
    ])
    sos_notch = signal.butter(2, [1500.0, 3500.0], btype="bandstop", fs=SR, output="sos")
    bed_eq = np.column_stack([
        0.45 * bed_wet[:, 0] + 0.55 * signal.sosfilt(sos_notch, bed_wet[:, 0]),
        0.45 * bed_wet[:, 1] + 0.55 * signal.sosfilt(sos_notch, bed_wet[:, 1]),
    ])
    duck = moving_avg(np.where(sp_mask, 0.48, 1.25), int(0.14 * SR))
    bed_final = bed_eq * duck[:, None]

    # Rolling 0.35s safety clamp so bed NEVER eclipses voice
    b_mono = 0.5 * (bed_final[:, 0] + bed_final[:, 1])
    b_rms_env = np.sqrt(np.maximum(0.0, moving_avg(b_mono ** 2, int(0.35 * SR))) + 1e-12)
    max_b = np.where(sp_mask, v_rms * 10 ** (-13.5 / 20.0), v_rms * 10 ** (-8.0 / 20.0))
    bed_final *= moving_avg(np.minimum(1.0, max_b / b_rms_env), int(0.08 * SR))[:, None]

    # Smooth tail fade
    fn = min(n_total, int(1.4 * SR))
    bed_final[-fn:, :] *= np.linspace(1.0, 0.0, fn)[:, None]

    v_st = np.column_stack([voice, voice]) * 0.94
    mix = v_st + bed_final
    pk = float(np.max(np.abs(mix)))
    if pk > 0.94:
        mix *= 0.94 / pk

    min_snr = 999.0
    for s in range(0, int(dur_total), 2):
        a, b = s * SR, min(n_total, (s + 2) * SR)
        vr = float(np.sqrt(np.mean(v_st[a:b] ** 2))) + 1e-12
        br = float(np.sqrt(np.mean(bed_final[a:b] ** 2))) + 1e-12
        if vr > v_rms * 0.3:
            min_snr = min(min_snr, 20.0 * np.log10(vr / br))

    master_wav = aud_dir / "demo_master.wav"
    sf.write(str(master_wav), mix.astype(np.float32), SR, subtype="PCM_24")

    tl = {
        "duration_s": round(dur_total, 3),
        "total_frames": total_frames,
        "fps": FPS,
        "beats": beat_meta,
        "triggers": triggers,
        "triggers_frames": {k: int(round(v * FPS)) for k, v in triggers.items()},
        "words": all_words,
    }
    (aud_dir / "demo_timeline.json").write_text(json.dumps(tl, indent=2), encoding="utf-8")
    print(f"VARNA_DEMO_AUDIO_OK {master_wav} ({dur_total:.2f}s = {total_frames} frames, min_speech_SNR=+{min_snr:.1f} dB)")
    print("TRIGGERS_FRAMES:", tl["triggers_frames"])


if __name__ == "__main__":
    asyncio.run(main_async())
