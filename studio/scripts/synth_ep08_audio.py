"""Pure-Python ($0) FROM-style eerie survival thriller soundscape & word-locked physics SFX for Episode 8
("The Hand 100 Feet Underwater That Grabbed Back" — Harrison Okene, 2013).

Synthesizes:
  - Word-locked physics SFX from captions/voice.json:
      * Underwater diver bubbles & muffled abyssal sonar pings (0-8s & 43-50s)
      * Sudden sub-bass SHOCK THUD + violent bubble burst on `s03 -> s03b` ("the hand grabs him back", f=200)
      * Pre-dawn Atlantic storm roar, groaning steel hull, massive rogue wave crash & submerging low-pass plunge (8.3-18.5s)
      * Claustrophobic rising heartbeat (lub-dub) + icy water lapping + distant hull creaks (25-40s)
      * Resonant HOLLOW METALLIC KNOCK-KNOCK-KNOCK on the steel hull right on "heard knocking on the steel hull" (f=1246, s15 -> s15b!)
      * Dead 0.4s silence drop right before "and grabbed the diver's hand" (f=1480) + deep emotional swell
  - Original eerie C-minor / Phrygian bowed-cello & sub-bass thriller score (resolving warm C-major on "became a deep-sea diver")
  - Shared stereo metallic/underwater hall reverb + open-films 1.5-3.5 kHz narration clarity pocket EQ

Outputs:
  episodes/ep08-sunken-air-pocket-agy/audio/master_ep08.wav (48 kHz stereo float32/PCM24)
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
ROOT = Path(__file__).resolve().parent.parent.parent
EP = ROOT / "studio" / "episodes" / "ep08-sunken-air-pocket-agy"


def moving_avg(x: np.ndarray, w: int) -> np.ndarray:
    """O(N) centered boxcar moving average via cumsum."""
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


def bp_noise(n: int, lo: float, hi: float, rng: np.random.Generator) -> np.ndarray:
    x = rng.standard_normal(n)
    sos = signal.butter(4, [lo, hi], btype="bandpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp_noise(n: int, cutoff: float, rng: np.random.Generator) -> np.ndarray:
    x = rng.standard_normal(n)
    sos = signal.butter(4, cutoff, btype="lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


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


def synth_shock_thud(dur_s: float = 1.6) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    f = 95.0 * np.exp(-t * 4.5) + 32.0
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-t * 2.2)
    punch = np.sin(2 * np.pi * 160 * t) * np.exp(-t * 26.0) * 0.65
    return np.tanh((sub + punch) * 1.4) * env_ad(n, 0.004, 0.2)


def synth_bubbles(dur_s: float, rng: np.random.Generator, density: int = 16) -> np.ndarray:
    n = int(dur_s * SR)
    out = np.zeros(n, dtype=np.float64)
    for _ in range(density):
        b_dur = rng.uniform(0.035, 0.095)
        bn = int(b_dur * SR)
        bt = np.arange(bn) / SR
        f0 = rng.uniform(220.0, 680.0)
        f1 = f0 * rng.uniform(1.6, 2.5)
        f = np.linspace(f0, f1, bn)
        ph = 2.0 * np.pi * np.cumsum(f) / SR
        bub = np.sin(ph) * np.sin(np.pi * bt / b_dur) ** 1.5 * rng.uniform(0.18, 0.5)
        pos = int(rng.uniform(0, max(1, n - bn)))
        out[pos : pos + bn] += bub
    sos = signal.butter(3, [180, 1400], btype="bandpass", fs=SR, output="sos")
    return signal.sosfilt(sos, out)


def synth_sonar_ping(freq: float = 1180.0, dur_s: float = 1.8) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    sig = (np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 2.003 * t)) * np.exp(-t * 2.6)
    return sig * env_ad(n, 0.006, 0.2)


def synth_steel_knock(rng: np.random.Generator) -> np.ndarray:
    """Hollow resonant metallic knock heard from inside a submerged steel ship hull."""
    dur_s = 0.55
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    # Clank transient + metallic shell modes (in-water damped steel frequencies)
    modes = [(148.0, 1.0, 9.0), (262.0, 0.8, 12.0), (419.0, 0.65, 16.0), (685.0, 0.45, 22.0), (1090.0, 0.25, 32.0)]
    y = np.zeros(n, dtype=np.float64)
    for f, amp, dec in modes:
        y += amp * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
    hit = bp_noise(n, 300, 2200, rng) * np.exp(-t * 45.0) * 0.8
    return np.tanh((y + hit) * 1.1) * env_ad(n, 0.002, 0.12)


def synth_hull_groan(dur_s: float, rng: np.random.Generator) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    f = 68.0 + 18.0 * np.sin(2 * np.pi * 0.22 * t)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    groan = (np.sin(ph) * 0.6 + np.sin(2.03 * ph) * 0.35 + np.sin(3.07 * ph) * 0.2)
    creak = bp_noise(n, 140, 420, rng) * 0.35
    return (groan + creak) * env_ad(n, 0.45, 0.75)


def synth_heartbeat(t_dur: float = 0.55) -> np.ndarray:
    n = int(t_dur * SR)
    t = np.arange(n) / SR
    lub = np.sin(2 * np.pi * (56.0 * np.exp(-t * 8.0) + 28.0) * t) * np.exp(-t * 16.0)
    t2 = np.maximum(0.0, t - 0.17)
    dub = np.where(t >= 0.17, np.sin(2 * np.pi * (48.0 * np.exp(-t2 * 9.0) + 24.0) * t2) * np.exp(-t2 * 18.0) * 0.75, 0.0)
    return (lub + dub) * env_ad(n, 0.008, 0.08)


def synth_pad_chord(freqs: list[float], dur_s: float, bright: float = 0.25) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    y = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        det = 1.0 + 0.0025 * ((idx % 2) * 2 - 1)
        vib = 1.0 + 0.002 * np.sin(2 * np.pi * (3.2 + 0.3 * idx) * t)
        ph = 2.0 * np.pi * np.cumsum(f * det * vib) / SR
        # Warm cello/string harmonic stack
        y += (np.sin(ph) + bright * 0.45 * np.sin(2 * ph) + bright * 0.22 * np.sin(3 * ph)) / len(freqs)
    sos = signal.butter(2, 900.0 + bright * 1400.0, btype="lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, y) * env_ad(n, min(0.9, dur_s * 0.22), min(1.1, dur_s * 0.28))


def main() -> int:
    rng = np.random.default_rng(20130526)
    voice_path = EP / "audio" / "voice.wav"
    voice, sr_v = sf.read(str(voice_path), dtype="float64")
    if sr_v != SR:
        raise RuntimeError(f"Expected {SR} Hz voice, got {sr_v}")
    if voice.ndim == 2:
        voice = voice.mean(axis=1)
    n_total = len(voice)
    dur_total = n_total / SR

    music = np.zeros((n_total, 2), dtype=np.float64)
    sfx = np.zeros((n_total, 2), dtype=np.float64)

    # --- 1. Eerie FROM-style C-minor / Phrygian Thriller Score ---
    # Deep abyssal sub-cello drone (C2 = 65.41 Hz) through the dark acts, dropping out cleanly before 48.9s hand-grab!
    sections = [
        # (start_s, end_s, freqs, gain, bright)
        (0.0, 6.4, [65.41, 130.81, 155.56, 196.00], 0.17, 0.18),          # Cold open dread (Cm)
        (6.7, 18.4, [65.41, 98.00, 138.59, 196.00], 0.20, 0.25),          # Storm & sinking (Cm b2 Phrygian tension)
        (18.5, 29.0, [65.41, 130.81, 146.83, 196.00], 0.16, 0.16),        # Mystery question & trapped pocket (Cm sus2)
        (29.0, 41.2, [61.74, 123.47, 130.81, 185.00], 0.19, 0.20),        # Pitch darkness & oxygen failing (dissonant half-step tension!)
        (41.5, 48.7, [65.41, 130.81, 155.56, 207.65], 0.21, 0.28),        # Knocking + divers approaching (building suspense)
        # DEAD SILENCE 48.75s - 49.30s right before "and grabbed the diver's hand" (49.32s)!
        (49.35, 53.0, [77.78, 155.56, 196.00, 233.08], 0.20, 0.34),       # Grabbed hand — sudden breathtaking Eb major relief!
        (53.0, dur_total, [65.41, 130.81, 164.81, 196.00, 261.63], 0.24, 0.45),  # Triumphant warm C major resolve ("became a deep-sea diver")
    ]
    for s0, s1, freqs, gain, bright in sections:
        pad = synth_pad_chord(freqs, max(0.5, s1 - s0), bright=bright)
        add_stereo(music, pad, s0, gain=gain, pan=0.0)

    # Eerie high tense violin harmonic shimmer during claustrophobic darkness (29-41s)
    t_sh = np.arange(int(11.5 * SR)) / SR
    shimmer = np.sin(2 * np.pi * 783.99 * t_sh) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * t_sh)) * env_ad(len(t_sh), 1.5, 1.5)
    add_stereo(music, shimmer, 29.5, gain=0.032, pan=0.25)

    # --- 2. Word-Locked Physics SFX (synced to captions/voice.json) ---
    # Deep muffled underwater rumble bed (0-8.2s & 13.5-50.8s)
    add_stereo(sfx, lp_noise(int(8.2 * SR), 120.0, rng) * env_ad(int(8.2 * SR), 0.3, 0.5), 0.0, gain=0.14)
    add_stereo(sfx, lp_noise(int(36.0 * SR), 110.0, rng) * env_ad(int(36.0 * SR), 0.8, 1.0), 14.5, gain=0.12)

    # Sonar pings + scuba bubbles in cold open
    add_stereo(sfx, synth_sonar_ping(1180.0, 1.6), 0.35, gain=0.09, pan=-0.2)
    add_stereo(sfx, synth_bubbles(2.8, rng, density=14), 1.8, gain=0.16, pan=-0.15)
    add_stereo(sfx, synth_sonar_ping(1180.0, 1.5), 4.2, gain=0.07, pan=0.2)

    # f=200 (6.67s): "and the hand grabs him back." — SHOCK THUD + violent bubble burst!
    add_stereo(sfx, synth_shock_thud(1.7), 6.65, gain=0.52, pan=0.0)
    add_stereo(sfx, synth_bubbles(1.3, rng, density=24), 6.68, gain=0.28, pan=0.1)

    # Storm swell + steel tugboat flip + wave crash (8.3-17.5s)
    storm_n = int(6.5 * SR)
    storm = bp_noise(storm_n, 160, 950, rng) * env_ad(storm_n, 0.6, 1.0)
    add_stereo(sfx, storm, 8.3, gain=0.16, pan=0.0)
    add_stereo(sfx, synth_hull_groan(3.0, rng), 11.8, gain=0.24, pan=-0.15)
    # Massive rogue wave impact + plunge underwater at 12.6s ("flipped")
    crash_n = int(2.6 * SR)
    crash = lp_noise(crash_n, 580.0, rng) * np.exp(-np.arange(crash_n) / (SR * 0.9))
    add_stereo(sfx, crash, 12.55, gain=0.32, pan=0.1)
    add_stereo(sfx, synth_bubbles(3.2, rng, density=26), 14.0, gain=0.22, pan=0.0)

    # Flooded cabin hull creaks + rising rhythmic heartbeat (29.0s - 40.5s, accelerating slightly as oxygen runs out!)
    add_stereo(sfx, synth_hull_groan(2.8, rng), 26.5, gain=0.16, pan=0.2)
    hb_times = [29.2, 30.35, 31.45, 32.5, 33.5, 34.45, 35.35, 36.2, 37.0, 37.75, 38.45, 39.15, 39.8]
    for idx, ht in enumerate(hb_times):
        add_stereo(sfx, synth_heartbeat(0.55), ht, gain=0.20 + 0.012 * idx, pan=0.0)
    add_stereo(sfx, synth_hull_groan(2.5, rng), 35.0, gain=0.15, pan=-0.25)

    # f=1246 (41.54s): "he heard knocking on the steel hull." — ICONIC HOLLOW KNOCK-KNOCK-KNOCK!!
    for k_t, k_g in [(41.45, 0.46), (41.88, 0.42), (42.32, 0.48)]:
        add_stereo(sfx, synth_steel_knock(rng), k_t, gain=k_g, pan=0.35)

    # Divers approaching underwater (43.3-48.5s)
    add_stereo(sfx, synth_sonar_ping(1180.0, 1.5), 43.4, gain=0.08, pan=-0.25)
    add_stereo(sfx, synth_bubbles(3.8, rng, density=20), 44.0, gain=0.16, pan=-0.1)

    # f=1480 (49.32s): "and grabbed the diver's hand." — emotional bass impact + bright bubbles!
    add_stereo(sfx, synth_shock_thud(1.5), 49.30, gain=0.40, pan=0.0)
    add_stereo(sfx, synth_bubbles(2.2, rng, density=22), 49.35, gain=0.22, pan=0.05)

    # Final calm ocean swell + gentle dive bubbles on payoff (51.5-57.4s)
    surf_n = int(4.0 * SR)
    add_stereo(sfx, bp_noise(surf_n, 180, 720, rng) * env_ad(surf_n, 0.8, 1.2), 51.3, gain=0.08, pan=0.0)
    add_stereo(sfx, synth_bubbles(2.4, rng, density=12), 55.0, gain=0.14, pan=0.0)

    # --- 3. Normalized Shared Stereo Hall Reverb (dry=1.0, normalized wet tail=0.28 -> ZERO +24dB noise blowup!) ---
    ir_n = int(1.4 * SR)
    ir_t = np.arange(ir_n) / SR
    tail_l = rng.standard_normal(ir_n) * np.exp(-ir_t * 3.6)
    tail_r = rng.standard_normal(ir_n) * np.exp(-ir_t * 3.4)
    tail_l[0] = 0.0
    tail_r[0] = 0.0
    tail_l = tail_l / (np.sqrt(np.sum(tail_l ** 2)) + 1e-12) * 0.28
    tail_r = tail_r / (np.sqrt(np.sum(tail_r ** 2)) + 1e-12) * 0.28
    ir_l = tail_l.copy(); ir_l[0] = 1.0
    ir_r = tail_r.copy(); ir_r[0] = 1.0

    # Balance music & SFX cleanly relative to active narrator speech RMS
    v_abs = np.abs(voice)
    v_env = moving_avg(v_abs, int(0.18 * SR))
    speech_mask = v_env > 0.015
    voice_rms = float(np.sqrt(np.mean(voice[speech_mask] ** 2))) + 1e-9

    # Target music ~ -17.5 dB under speech, SFX ~ -14.5 dB under speech (punchy hits still read clearly!)
    mus_rms = float(np.sqrt(np.mean(music ** 2))) + 1e-9
    sfx_rms = float(np.sqrt(np.mean(sfx ** 2))) + 1e-9
    music_bal = music * (voice_rms * 10 ** (-17.5 / 20.0) / mus_rms)
    sfx_bal = sfx * (voice_rms * 10 ** (-14.5 / 20.0) / sfx_rms)

    # Cap any instantaneous SFX burst (e.g., 12.6-16s storm/wave crash or 6.65s thud) so it never eclipses the narrator
    sfx_peak_cap = voice_rms * 1.15
    sfx_bal = np.tanh(sfx_bal / sfx_peak_cap) * sfx_peak_cap

    bed = music_bal + sfx_bal
    bed_wet = np.zeros_like(bed)
    bed_wet[:, 0] = signal.fftconvolve(bed[:, 0], ir_l, mode="full")[:n_total]
    bed_wet[:, 1] = signal.fftconvolve(bed[:, 1], ir_r, mode="full")[:n_total]

    # --- 4. Open-Films 1.5-3.5 kHz Narration Clarity Pocket EQ + Voice-Keyed Ducking (-7 dB under speech) ---
    sos_notch = signal.butter(2, [1500.0, 3500.0], btype="bandstop", fs=SR, output="sos")
    bed_eq = np.column_stack([
        0.45 * bed_wet[:, 0] + 0.55 * signal.sosfilt(sos_notch, bed_wet[:, 0]),
        0.45 * bed_wet[:, 1] + 0.55 * signal.sosfilt(sos_notch, bed_wet[:, 1]),
    ])

    # Smooth voice-keyed ducking: -7 dB (0.45x) while narrator speaks, 1.0x in pauses between sentences
    duck = moving_avg(np.where(speech_mask, 0.45, 1.0), int(0.14 * SR))

    # Dead silence cut right before 49.30s hand-grab for maximum goosebumps!
    sil0, sil1 = int(48.75 * SR), int(49.28 * SR)
    duck[sil0:sil1] *= np.linspace(0.05, 0.02, max(1, sil1 - sil0))

    bed_final = bed_eq * duck[:, None]

    # Rolling 0.4s safety limiter on bed ONLY so bed NEVER exceeds -12 dB below voice in any second
    b_mono = 0.5 * (bed_final[:, 0] + bed_final[:, 1])
    b_rms_env = np.sqrt(np.maximum(0.0, moving_avg(b_mono ** 2, int(0.4 * SR))) + 1e-12)
    max_bed_rms = np.where(speech_mask, voice_rms * 10 ** (-12.0 / 20.0), voice_rms * 10 ** (-7.5 / 20.0))
    trim = moving_avg(np.minimum(1.0, max_bed_rms / b_rms_env), int(0.10 * SR))
    bed_final = bed_final * trim[:, None]

    # Crisp centered narration + clean subordinate bed
    voice_st = np.column_stack([voice, voice]) * 0.94
    mix = voice_st + bed_final
    peak = np.max(np.abs(mix))
    if peak > 0.94:
        mix = mix * (0.94 / peak)

    # Report per-2s Voice vs Bed SNR audit
    min_snr = 999.0
    worst_t = 0.0
    for s in range(0, int(dur_total), 2):
        a, b = s * SR, min(n_total, (s + 2) * SR)
        vr = float(np.sqrt(np.mean(voice_st[a:b] ** 2))) + 1e-12
        br = float(np.sqrt(np.mean(bed_final[a:b] ** 2))) + 1e-12
        if vr > voice_rms * 0.25:
            snr = 20.0 * np.log10(vr / br)
            if snr < min_snr:
                min_snr, worst_t = snr, float(s)
            if 10 <= s <= 18 or snr < 14.0:
                print(f"  t={s:02d}-{s+2:02d}s: voice={20*np.log10(vr):.1f} dBFS | bed={20*np.log10(br):.1f} dBFS | SNR=+{snr:.1f} dB")

    out_wav = EP / "audio" / "master_ep08.wav"
    sf.write(str(out_wav), mix.astype(np.float32), SR, subtype="PCM_24")
    print(f"SYNTH_EP08_AUDIO_OK {out_wav} ({dur_total:.3f}s, peak={np.max(np.abs(mix)):.3f}, min_speech_SNR=+{min_snr:.1f} dB @ {worst_t:.0f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
