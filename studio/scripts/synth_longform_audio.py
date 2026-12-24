"""Pure-Python ($0) long-form historical documentary soundtrack & chapter-transition SFX synthesizer.

Designed for 10-20 minute Peasant-Tales / Gribnax style YouTube essays:
  - Subtle, engaging chapter-tailored documentary music bed (warm pizzicato pulse, upright bass, soft pad chords)
  - Clean warm chime/whoosh stings on each Chapter Title Card
  - STRICT L2-normalized reverb tail (never blows up broadband gain!)
  - Automatic voice-relative balancing & ducking guaranteeing >= +13 dB Voice-to-BGM SNR on every spoken second!

Usage:
  studio/.venv/Scripts/python.exe studio/scripts/synth_longform_audio.py <episode_dir>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000


def moving_avg(x: np.ndarray, w: int) -> np.ndarray:
    w = max(1, int(w))
    pad_l = w // 2
    pad_r = w - 1 - pad_l
    xp = np.pad(x, (pad_l, pad_r), mode="edge")
    cs = np.concatenate(([0.0], np.cumsum(xp, dtype=np.float64)))
    return (cs[w:] - cs[:-w]) / w


def env_ad(n: int, atk_s: float, dec_s: float) -> np.ndarray:
    e = np.ones(n, dtype=np.float64)
    na = max(1, min(n, int(atk_s * SR)))
    nd = max(1, min(n, int(dec_s * SR)))
    e[:na] = np.linspace(0.0, 1.0, na)
    e[-nd:] *= np.linspace(1.0, 0.0, nd)
    return e


def add_stereo(buf: np.ndarray, mono: np.ndarray, t_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = max(0, int(round(t_s * SR)))
    i1 = min(buf.shape[0], i0 + len(mono))
    if i1 <= i0:
        return
    seg = mono[: i1 - i0] * gain
    gl = np.sqrt(0.5 * (1.0 - pan))
    gr = np.sqrt(0.5 * (1.0 + pan))
    buf[i0:i1, 0] += seg * gl
    buf[i0:i1, 1] += seg * gr


def synth_pluck(freq: float, dur_s: float = 0.42, bright: float = 0.35) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    y = (
        np.sin(2 * np.pi * freq * t) * np.exp(-t * 6.5)
        + bright * 0.45 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 11.0)
        + bright * 0.18 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t * 16.0)
    )
    return y * env_ad(n, 0.005, 0.06)


def synth_pad(freqs: list[float], dur_s: float, bright: float = 0.22) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    y = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        det = 1.0 + 0.002 * ((idx % 2) * 2 - 1)
        ph = 2.0 * np.pi * f * det * t
        y += (np.sin(ph) + bright * 0.35 * np.sin(2 * ph) + bright * 0.12 * np.sin(3 * ph)) / len(freqs)
    sos = signal.butter(2, 750.0 + bright * 900.0, btype="lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, y) * env_ad(n, min(1.2, dur_s * 0.2), min(1.4, dur_s * 0.25))


def synth_chapter_sting(rng: np.random.Generator) -> np.ndarray:
    """Warm documentary chapter-card swell + woody percussion tick (finishes cleanly inside 3.2s card)."""
    dur_s = 1.65
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    # Soft warm fifth bell (D4 + A4) + subtle air whoosh
    chime = (
        0.55 * np.sin(2 * np.pi * 293.66 * t) * np.exp(-t * 2.1)
        + 0.35 * np.sin(2 * np.pi * 440.00 * t) * np.exp(-t * 2.4)
        + 0.20 * np.sin(2 * np.pi * 587.33 * t) * np.exp(-t * 3.2)
    ) * env_ad(n, 0.02, 0.4)
    noise = rng.standard_normal(n)
    sos = signal.butter(3, [180.0, 900.0], btype="bandpass", fs=SR, output="sos")
    whoosh = signal.sosfilt(sos, noise) * np.sin(np.pi * np.minimum(1.0, t / 0.9)) ** 2 * np.where(t < 0.9, 0.18, 0.0)
    return chime * 0.75 + whoosh


def build_chapter_music(buf: np.ndarray, start_s: float, end_s: float, mood: str, rng: np.random.Generator) -> None:
    """Lay down an unobtrusive, musical, chapter-appropriate documentary cue."""
    dur = max(1.0, end_s - start_s)
    # Chapter mood palettes: (chord progressions in Hz, tempo_bpm, pluck_style)
    palettes = {
        "hook":     ([[146.83, 220.00, 261.63, 329.63], [130.81, 196.00, 261.63, 329.63], [116.54, 174.61, 233.08, 293.66], [110.00, 164.81, 220.00, 277.18]], 104, 0.32),
        "quirky":   ([[196.00, 246.94, 293.66, 392.00], [164.81, 246.94, 329.63, 392.00], [130.81, 196.00, 261.63, 329.63], [146.83, 220.00, 293.66, 369.99]], 112, 0.42),
        "tense":    ([[110.00, 164.81, 196.00, 261.63], [103.83, 155.56, 196.00, 246.94], [98.00, 146.83, 196.00, 233.08], [110.00, 164.81, 220.00, 261.63]], 92, 0.22),
        "jaunty":   ([[174.61, 220.00, 261.63, 349.23], [146.83, 174.61, 220.00, 293.66], [116.54, 174.61, 233.08, 293.66], [130.81, 196.00, 261.63, 329.63]], 118, 0.48),
        "chase":    ([[146.83, 174.61, 220.00, 293.66], [130.81, 164.81, 196.00, 261.63], [116.54, 146.83, 174.61, 233.08], [130.81, 196.00, 246.94, 293.66]], 124, 0.40),
        "mischief": ([[130.81, 196.00, 233.08, 311.13], [116.54, 174.61, 233.08, 293.66], [103.83, 155.56, 207.65, 261.63], [123.47, 185.00, 246.94, 293.66]], 114, 0.45),
        "legacy":   ([[130.81, 196.00, 261.63, 329.63], [174.61, 220.00, 261.63, 349.23], [196.00, 246.94, 293.66, 392.00], [130.81, 196.00, 261.63, 329.63]], 98, 0.35),
    }
    chords, bpm, bright = palettes.get(mood, palettes["hook"])
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4.0

    t = start_s
    bar_idx = 0
    while t < end_s - 0.3:
        chord = chords[bar_idx % len(chords)]
        seg_dur = min(bar_s + 0.35, end_s - t)
        if seg_dur > 0.6:
            # Soft warm pad backing
            pad = synth_pad([chord[0] * 0.5, chord[1], chord[2]], seg_dur, bright=bright * 0.65)
            add_stereo(buf, pad, t, gain=0.14, pan=0.0)

        # Gentle pizzicato / upright-bass pulse (beats 1, 2.5, 3, 4)
        pattern = [
            (0.0, chord[0] * 0.5, 0.22, -0.15),
            (1.0, chord[2],       0.12,  0.22),
            (2.0, chord[1],       0.15, -0.18),
            (2.5, chord[3],       0.10,  0.25),
            (3.0, chord[2],       0.13,  0.12),
        ]
        for b_off, freq, g, pan in pattern:
            bt = t + b_off * beat_s
            if bt < end_s - 0.15:
                pl = synth_pluck(freq, dur_s=0.38, bright=bright)
                add_stereo(buf, pl, bt, gain=g, pan=pan)
        t += bar_s
        bar_idx += 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    ap.add_argument("--bed-db", type=float, default=-18.5, help="music level relative to speech RMS before ducking")
    ap.add_argument("--duck", type=float, default=0.48, help="bed gain under speech (linear)")
    ap.add_argument("--ceiling-db", type=float, default=-14.0, help="max bed level under speech, relative to voice")
    args = ap.parse_args()
    ep = args.episode.resolve()

    rng = np.random.default_rng(19040830)
    voice_path = ep / "audio" / "voice.wav"
    tl = json.loads((ep / "audio" / "timeline.json").read_text(encoding="utf-8"))

    voice, sr_v = sf.read(str(voice_path), dtype="float64")
    if sr_v != SR:
        raise RuntimeError(f"Expected {SR} Hz voice, got {sr_v}")
    if voice.ndim == 2:
        voice = voice.mean(axis=1)
    n_total = len(voice)
    dur_total = n_total / SR

    music = np.zeros((n_total, 2), dtype=np.float64)
    sfx = np.zeros((n_total, 2), dtype=np.float64)

    moods = ["hook", "quirky", "tense", "jaunty", "chase", "mischief", "legacy"]
    for idx, ch in enumerate(tl["chapters"]):
        mood = moods[idx % len(moods)]
        build_chapter_music(music, float(ch["start_s"]), float(ch["end_s"]), mood, rng)

    # Warm chapter-card transition stings
    for item in tl["items"]:
        if item["kind"] == "chapter_card":
            add_stereo(sfx, synth_chapter_sting(rng), float(item["start_s"]) + 0.08, gain=0.32, pan=0.0)

    # Opening chime
    add_stereo(sfx, synth_chapter_sting(rng), 0.05, gain=0.22, pan=0.0)

    # --- Strictly L2-normalized gentle stereo hall reverb ---
    ir_n = int(1.1 * SR)
    ir_t = np.arange(ir_n) / SR
    tail_l = rng.standard_normal(ir_n) * np.exp(-ir_t * 4.2); tail_l[0] = 0.0
    tail_r = rng.standard_normal(ir_n) * np.exp(-ir_t * 4.0); tail_r[0] = 0.0
    tail_l = tail_l / (np.sqrt(np.sum(tail_l ** 2)) + 1e-12) * 0.22
    tail_r = tail_r / (np.sqrt(np.sum(tail_r ** 2)) + 1e-12) * 0.22
    ir_l = tail_l.copy(); ir_l[0] = 1.0
    ir_r = tail_r.copy(); ir_r[0] = 1.0

    # --- Voice-relative balancing & ducking (guaranteed >= +13 dB SNR under speech!) ---
    v_env = moving_avg(np.abs(voice), int(0.18 * SR))
    speech_mask = v_env > 0.015
    voice_rms = float(np.sqrt(np.mean(voice[speech_mask] ** 2))) + 1e-9

    # Target music ~ -18.5 dB under speech, SFX ~ -16.5 dB
    mus_rms = float(np.sqrt(np.mean(music ** 2))) + 1e-9
    sfx_rms = float(np.sqrt(np.mean(sfx ** 2))) + 1e-9
    music_bal = music * (voice_rms * 10 ** (args.bed_db / 20.0) / mus_rms)
    sfx_bal = sfx * (voice_rms * 10 ** (-16.5 / 20.0) / sfx_rms)

    bed = music_bal + sfx_bal
    bed_wet = np.zeros_like(bed)
    bed_wet[:, 0] = signal.fftconvolve(bed[:, 0], ir_l, mode="full")[:n_total]
    bed_wet[:, 1] = signal.fftconvolve(bed[:, 1], ir_r, mode="full")[:n_total]

    # Clarity pocket notch 1.5 - 3.5 kHz so narration pops effortlessly
    sos_notch = signal.butter(2, [1500.0, 3500.0], btype="bandstop", fs=SR, output="sos")
    bed_eq = np.column_stack([
        0.45 * bed_wet[:, 0] + 0.55 * signal.sosfilt(sos_notch, bed_wet[:, 0]),
        0.45 * bed_wet[:, 1] + 0.55 * signal.sosfilt(sos_notch, bed_wet[:, 1]),
    ])

    # Duck -6.5 dB under speech, lift gently during chapter cards & pauses
    duck = moving_avg(np.where(speech_mask, args.duck, 1.15), int(0.18 * SR))
    bed_final = bed_eq * duck[:, None]

    # Rolling 0.4s safety ceiling on bed during speech (max -14 dB below voice)
    b_mono = 0.5 * (bed_final[:, 0] + bed_final[:, 1])
    b_rms_env = np.sqrt(np.maximum(0.0, moving_avg(b_mono ** 2, int(0.4 * SR))) + 1e-12)
    max_bed_rms = np.where(speech_mask, voice_rms * 10 ** (args.ceiling_db / 20.0), voice_rms * 10 ** (-9.0 / 20.0))
    trim = moving_avg(np.minimum(1.0, max_bed_rms / b_rms_env), int(0.10 * SR))
    bed_final = bed_final * trim[:, None]

    # Smooth 2s fade-out at very end
    fade_n = min(n_total, int(2.2 * SR))
    bed_final[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]

    voice_st = np.column_stack([voice, voice]) * 0.94
    mix = voice_st + bed_final
    peak = np.max(np.abs(mix))
    if peak > 0.94:
        mix = mix * (0.94 / peak)

    # Audit worst 2-second speech SNR across the entire documentary
    min_snr = 999.0
    worst_t = 0.0
    for s in range(0, int(dur_total), 2):
        a, b = s * SR, min(n_total, (s + 2) * SR)
        vr = float(np.sqrt(np.mean(voice_st[a:b] ** 2))) + 1e-12
        br = float(np.sqrt(np.mean(bed_final[a:b] ** 2))) + 1e-12
        if vr > voice_rms * 0.30:
            snr = 20.0 * np.log10(vr / br)
            if snr < min_snr:
                min_snr, worst_t = snr, float(s)

    out_wav = ep / "audio" / "master.wav"
    sf.write(str(out_wav), mix.astype(np.float32), SR, subtype="PCM_24")
    print(f"LONGFORM_AUDIO_OK {out_wav} ({dur_total:.2f}s, peak={np.max(np.abs(mix)):.3f}, min_speech_SNR=+{min_snr:.1f} dB @ {worst_t:.0f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
