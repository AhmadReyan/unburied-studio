"""Episode 5 procedural score + SFX, v3 mix (2026-12-12 audio rework).

Pure NumPy/SciPy synthesis, word-locked to captions/voice.json and frame-locked to the v3 picture cuts.
v3 changes against v2 (kept as synth_ep05_audio_v2.bak.py):
- One designed drop before "In 2023, MIT": bed fades to about -40 dBFS by 20.58 s, a room-tone floor (~-50 dBFS) runs
  through the whole file (no digital silence anywhere), riser 22.1 s -> true "MIT" onset (from voice energy),
  sub hit + 90-180 Hz body on the onset, 120 ms bed fade-in after it.
- Music bus is levelled against a target arc (quiet 0-22 s, +6 dB across 26-53 s, brightness opens with it),
  glass layer (2-5 kHz) from the first "crystals", riser into the 53.13 s cut, soft hit on "They built",
  bell chord on "itself" ringing out to the floor by 58.3 s. No wrap-around tails.
- Smooth 3.5 dB speech duck (about 80 ms ramps) instead of level holes; presence pocket kept at -3 dB.
- Low whoosh/thud on every v3 picture cut, about -18 dB under the voice.
- Physical SFX on visual events with swells placed in narration pauses (see cues.md).

Usage:
  studio/.venv/Scripts/python.exe studio/scripts/synth_ep05_audio.py studio/episodes/ep05-roman-concrete-agy
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, minimum_filter1d
from scipy.signal import butter, fftconvolve, sosfilt

RATE = 48000


def n(sec: float) -> int:
    return max(1, int(round(sec * RATE)))


def db(val_db: float) -> float:
    return 10.0 ** (val_db / 20.0)


def hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


def band(x: np.ndarray, lo: float, hi: float, order: int = 3) -> np.ndarray:
    nyq = RATE * 0.5
    if lo <= 1.0 and hi < nyq - 100:
        sos = butter(order, min(hi / nyq, 0.99), btype="low", output="sos")
    elif hi >= nyq - 100 and lo > 1.0:
        sos = butter(order, max(lo / nyq, 1e-4), btype="high", output="sos")
    else:
        sos = butter(order, [max(lo / nyq, 1e-4), min(hi / nyq, 0.99)], btype="band", output="sos")
    return sosfilt(sos, x)


def panned(x: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Equal-power stereo pan (-1 left .. +1 right)."""
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * (math.pi / 4.0)
    return np.vstack([x * math.cos(ang), x * math.sin(ang)])


def make_reverb_ir(rt60: float = 1.6, predelay: float = 0.018, brightness: float = 4200.0, seed: int = 7) -> np.ndarray:
    """Rich stereo algorithmic hall impulse response (shared room acoustic across the whole film)."""
    rng = np.random.default_rng(seed)
    L = n(rt60 * 1.15)
    t = np.arange(L) / RATE
    decay = np.exp(-6.91 * t / max(0.2, rt60))
    ir = np.zeros((2, L), dtype=np.float64)
    for ch in range(2):
        w = rng.standard_normal(L) * decay
        # Early reflections for realistic stone/room space
        for er_t, er_g in ((0.012 + ch * 0.004, 0.45), (0.029 - ch * 0.003, 0.30), (0.052 + ch * 0.006, 0.20)):
            idx = n(er_t)
            if idx < L:
                w[idx] += er_g * (1.0 if ch == 0 else -0.9)
        w = band(w, 90.0, brightness, order=2)
        ir[ch] = np.roll(w, n(predelay))
        ir[ch, : n(predelay)] = 0.0
    ir /= max(1e-9, np.sqrt((ir ** 2).sum(axis=1).mean()))
    return ir


class RingCanvas:
    """Seamless stereo timeline canvas (`open-films` Paper): tails at the end wrap gently into t=0."""

    def __init__(self, total_samples: int):
        self.L = total_samples
        self.x = np.zeros((2, total_samples), dtype=np.float64)

    def put(self, t_sec: float, sig: np.ndarray, gain_db: float = 0.0, pan: float = 0.0) -> None:
        st = panned(sig, pan) if sig.ndim == 1 else sig.copy()
        st *= db(gain_db)
        i = int(round(t_sec * RATE)) % self.L
        m = min(st.shape[1], self.L)
        a = min(m, self.L - i)
        self.x[:, i : i + a] += st[:, :a]
        if m > a:
            self.x[:, : m - a] += st[:, a:m]

    def apply_hall(self, ir: np.ndarray, wet_mix: float = 0.28) -> np.ndarray:
        pad = ir.shape[1]
        out = np.zeros_like(self.x)
        for ch in range(2):
            wrapped = np.concatenate([self.x[ch, -pad:], self.x[ch]])
            conv = fftconvolve(wrapped, ir[ch], mode="full")[pad : pad + self.L]
            out[ch] = self.x[ch] + wet_mix * conv
        return out


# ----------------------------------------------------------------------------- Physics-Synthesized SFX
def synth_ocean_bed(dur_s: float, intensity: float = 1.0, seed: int = 11) -> np.ndarray:
    """Rolling Mediterranean ocean swells (two out-of-phase wave surges + sparkling foam spray)."""
    rng = np.random.default_rng(seed)
    L = n(dur_s)
    t = np.arange(L) / RATE
    white = rng.standard_normal(L)
    brown = np.cumsum(white)
    brown = band(brown, 35.0, 280.0, order=2)
    brown /= max(1e-9, np.std(brown))

    spray = band(white, 700.0, 5800.0, order=2)
    spray /= max(1e-9, np.std(spray))

    # Slow stereo wave surges
    env_l = (0.55 + 0.45 * np.sin(2 * math.pi * 0.24 * t + 0.3)) ** 1.4
    env_r = (0.55 + 0.45 * np.sin(2 * math.pi * 0.21 * t + 1.5)) ** 1.4
    fade = np.minimum(t / 0.45, 1.0) * np.clip((dur_s - t) / 0.55, 0.0, 1.0)
    left = (0.72 * brown * env_l + 0.28 * spray * (env_l ** 1.8)) * fade * intensity
    right = (0.72 * brown * env_r + 0.28 * spray * (env_r ** 1.8)) * fade * intensity
    return np.vstack([left, right])


def synth_concrete_crumble(dur_s: float = 1.3, seed: int = 21) -> np.ndarray:
    """Concrete fracture thud + granular stone rubble impacts."""
    rng = np.random.default_rng(seed)
    L = n(dur_s)
    t = np.arange(L) / RATE
    # Deep masonry thump
    thump = np.sin(2 * math.pi * (88.0 * np.exp(-t * 9.0) + 42.0) * t) * np.exp(-t * 14.0)
    crack = band(rng.standard_normal(L), 400.0, 3800.0) * np.exp(-t * 32.0)
    out = 0.75 * thump + 0.55 * crack
    # Scattered falling rubble pebbles (16 stone clicks decaying over dur_s)
    for k in range(16):
        dt = rng.uniform(0.05, dur_s * 0.85)
        f0 = rng.uniform(320.0, 1800.0)
        amp = rng.uniform(0.08, 0.28) * math.exp(-dt * 1.4)
        idx = n(dt)
        plen = min(n(0.06), L - idx)
        if plen > 4:
            tp = np.arange(plen) / RATE
            peb = (np.sin(2 * math.pi * f0 * tp) + 0.5 * np.sin(2 * math.pi * f0 * 1.63 * tp)) * np.exp(-tp * 95.0)
            out[idx : idx + plen] += amp * peb
    out /= max(1e-9, np.max(np.abs(out)))
    return out


def synth_microscope_click(seed: int = 33) -> np.ndarray:
    """Crisp brass-and-steel precision microscope detent click."""
    rng = np.random.default_rng(seed)
    L = n(0.14)
    t = np.arange(L) / RATE
    sig = (
        0.7 * np.sin(2 * math.pi * 2420.0 * t) * np.exp(-t * 110.0)
        + 0.45 * np.sin(2 * math.pi * 4180.0 * t) * np.exp(-t * 145.0)
        + 0.30 * band(rng.standard_normal(L), 1800.0, 7500.0) * np.exp(-t * 240.0)
    )
    return sig / max(1e-9, np.max(np.abs(sig)))


def synth_hotmix_steam(dur_s: float = 3.8, seed: int = 44) -> np.ndarray:
    """Volcanic quicklime + water exothermic sizzle & rising steam plume."""
    rng = np.random.default_rng(seed)
    L = n(dur_s)
    t = np.arange(L) / RATE
    white = rng.standard_normal(L)
    # Billowing steam hiss
    hiss = band(white, 1100.0, 6200.0, order=2)
    hiss /= max(1e-9, np.std(hiss))
    # Exothermic lime-water crackle bursts
    crackle = np.zeros(L)
    for _ in range(int(dur_s * 55)):
        idx = rng.integers(0, L - 60)
        plen = rng.integers(12, 55)
        tp = np.arange(plen) / RATE
        crackle[idx : idx + plen] += rng.uniform(0.3, 1.0) * np.sin(2 * math.pi * rng.uniform(2200, 6800) * tp) * np.exp(-tp * 190.0)
    crackle /= max(1e-9, np.std(crackle) + 1e-6)
    surge = 0.6 + 0.4 * np.sin(2 * math.pi * 0.45 * t)
    env = np.minimum(t / 0.25, 1.0) * np.clip((dur_s - t) / 0.6, 0.0, 1.0) * surge
    sig = (0.72 * hiss + 0.28 * crackle) * env
    return sig / max(1e-9, np.max(np.abs(sig)))


def synth_stone_crack(seed: int = 55) -> np.ndarray:
    """Sharp mineral fracture snap inside solid Roman stone."""
    rng = np.random.default_rng(seed)
    L = n(0.45)
    t = np.arange(L) / RATE
    # Double-stage brittle stone split
    s1 = band(rng.standard_normal(L), 600.0, 5200.0) * np.exp(-t * 65.0)
    s2 = np.roll(band(rng.standard_normal(L), 900.0, 6800.0) * np.exp(-t * 90.0), n(0.032))
    s2[: n(0.032)] = 0.0
    low = np.sin(2 * math.pi * 135.0 * t) * np.exp(-t * 28.0)
    sig = 0.7 * s1 + 0.55 * s2 + 0.45 * low
    return sig / max(1e-9, np.max(np.abs(sig)))


def synth_crystal_bell(freq_hz: float, dur_s: float = 1.4, bright: float = 1.0) -> np.ndarray:
    """Resonant mineral/calcite modal crystal chime (inharmonic glassy partials like real calcite/quartz)."""
    L = n(dur_s)
    t = np.arange(L) / RATE
    sig = np.zeros(L, dtype=np.float64)
    # Real mineral crystal partial ratios (fundamental + non-integer glassy overtones)
    for ratio, amp, damp in ((1.0, 1.0, 2.4), (2.756, 0.42 * bright, 4.2), (5.404, 0.18 * bright, 7.5)):
        f = freq_hz * ratio
        if f < RATE * 0.45:
            sig += amp * np.sin(2 * math.pi * f * t) * np.exp(-t * damp)
    sig *= np.minimum(t / 0.004, 1.0) * np.clip((dur_s - t) / 0.08, 0.0, 1.0)
    return sig / max(1e-9, np.max(np.abs(sig)))


def synth_water_trickle(dur_s: float = 3.5, seed: int = 66) -> np.ndarray:
    """Sparkling rainwater droplets & stream percolating into stone fissure."""
    rng = np.random.default_rng(seed)
    L = n(dur_s)
    t = np.arange(L) / RATE
    stream = band(rng.standard_normal(L), 900.0, 4800.0) * 0.25
    out = stream.copy()
    # Minnaert-bubble resonant water droplets (chirping upward in pitch!)
    for _ in range(int(dur_s * 18)):
        idx = rng.integers(0, L - n(0.08))
        plen = n(rng.uniform(0.025, 0.065))
        tp = np.arange(plen) / RATE
        f0 = rng.uniform(650.0, 2200.0)
        f_inst = f0 * (1.0 + 0.55 * (tp / (plen / RATE)))
        drop = np.sin(2 * math.pi * np.cumsum(f_inst) / RATE) * np.exp(-tp * 75.0)
        out[idx : idx + plen] += rng.uniform(0.25, 0.9) * drop
    env = np.minimum(t / 0.2, 1.0) * np.clip((dur_s - t) / 0.4, 0.0, 1.0)
    out *= env
    return out / max(1e-9, np.max(np.abs(out)))


# ----------------------------------------------------------------------------- Procedural Word-Locked Cinema Score
def synth_warm_pad_chord(midi_notes: list[float], dur_s: float, attack: float = 0.45, release: float = 0.9) -> np.ndarray:
    """Lush stereo cinematic strings/brass-pad chord synthesized in pure Python."""
    L = n(dur_s)
    t = np.arange(L) / RATE
    left = np.zeros(L, dtype=np.float64)
    right = np.zeros(L, dtype=np.float64)
    for idx, mn in enumerate(midi_notes):
        f0 = hz(mn)
        for det_cents, ch_w in ((-5.5, (0.85, 0.35)), (0.0, (0.65, 0.65)), (6.0, (0.35, 0.85))):
            f = f0 * (2.0 ** (det_cents / 1200.0))
            vib = 1.0 + 0.0028 * np.sin(2 * math.pi * (4.8 + idx * 0.3) * t + idx)
            ph = 2 * math.pi * np.cumsum(f * vib) / RATE
            # Warm saw-like bowed string harmonic rolloff (rich low-mids, silky top)
            voice = (
                1.00 * np.sin(ph)
                + 0.48 * np.sin(2 * ph + 0.4)
                + 0.24 * np.sin(3 * ph + 0.9)
                + 0.11 * np.sin(4 * ph + 1.3)
                + 0.05 * np.sin(5 * ph + 1.8)
            )
            left += ch_w[0] * voice
            right += ch_w[1] * voice
    env = np.minimum(t / max(0.02, attack), 1.0) * np.clip((dur_s - t) / max(0.05, release), 0.0, 1.0)
    st = np.vstack([band(left, 55.0, 2600.0, order=2), band(right, 55.0, 2600.0, order=2)]) * env
    st /= max(1e-9, np.max(np.abs(st)))
    return st


def synth_bass_pulse(midi_note: float, dur_s: float = 0.55) -> np.ndarray:
    """Deep cinematic Hans-Zimmer-style warm plucked cello/synth bass pulse (`open-films` pulse)."""
    L = n(dur_s)
    t = np.arange(L) / RATE
    f = hz(midi_note)
    sig = (
        0.95 * np.sin(2 * math.pi * f * t) * np.exp(-t * 4.5)
        + 0.42 * np.sin(2 * math.pi * 2 * f * t + 0.3) * np.exp(-t * 7.5)
        + 0.18 * np.sin(2 * math.pi * 3 * f * t + 0.8) * np.exp(-t * 11.0)
    )
    sig = np.tanh(1.6 * sig) * np.minimum(t / 0.006, 1.0) * np.clip((dur_s - t) / 0.04, 0.0, 1.0)
    return sig / max(1e-9, np.max(np.abs(sig)))


def build_voice_activity_mask(voice_mono: np.ndarray, total_L: int) -> np.ndarray:
    """Smooth 0..1 envelope indicating when the narrator is actively speaking (for 1.5–3.5 kHz presence pocket)."""
    win = n(0.06)
    rms = np.sqrt(np.convolve(voice_mono[:total_L] ** 2, np.ones(win) / win, mode="same") + 1e-12)
    if len(rms) < total_L:
        rms = np.pad(rms, (0, total_L - len(rms)))
    active = np.clip((rms - 0.015) / 0.045, 0.0, 1.0)
    # Smooth release so EQ pocket glides transparently with zero audible pumping
    smooth = np.convolve(active, np.ones(n(0.14)) / n(0.14), mode="same")
    return np.clip(smooth, 0.0, 1.0)


def apply_presence_pocket(bus_stereo: np.ndarray, voice_mask: np.ndarray, dip_db: float = -4.5) -> np.ndarray:
    """Open-Films vocal clarity trick: carve 1.5–3.5 kHz gently ONLY when the narrator speaks, keeping bass & air full."""
    mid = np.vstack([band(bus_stereo[0], 1450.0, 3600.0, order=2), band(bus_stereo[1], 1450.0, 3600.0, order=2)])
    attenuation = 1.0 - (1.0 - db(dip_db)) * voice_mask
    return (bus_stereo - mid) + mid * attenuation[None, :]


# ----------------------------------------------------------------------------- v3 helpers
FPS = 30
CUT_FRAMES = (204, 454, 632, 759, 962, 1062, 1283, 1396, 1594)  # hard cuts that remain in the v3 picture


def fr(frame: float) -> float:
    return frame / FPS


def fades(x: np.ndarray, fin: float = 0.01, fout: float = 0.02) -> np.ndarray:
    """Raised-cosine fade in/out on the last axis (every element gets one: no clicks)."""
    y = np.array(x, dtype=np.float64, copy=True)
    L = y.shape[-1]
    a = min(n(fin), L // 2)
    b = min(n(fout), L // 2)
    y[..., :a] *= 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, a))
    y[..., L - b :] *= 0.5 + 0.5 * np.cos(np.linspace(0.0, math.pi, b))
    return y


def smooth(x: np.ndarray, sec: float) -> np.ndarray:
    """Zero-phase Hann smoothing with edge compensation."""
    w = np.hanning(max(3, n(sec)) | 1)
    num = fftconvolve(x, w, mode="same")
    den = fftconvolve(np.ones_like(x), w, mode="same")
    return num / np.maximum(den, 1e-12)


def rms_of(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x)) + 1e-20))


def norm_rms(x: np.ndarray) -> np.ndarray:
    return x / max(1e-9, rms_of(x))


def norm_peak(x: np.ndarray) -> np.ndarray:
    return x / max(1e-9, float(np.max(np.abs(x))))


def bp_env(points: list[tuple[float, float]], total_L: int) -> np.ndarray:
    """Breakpoint gain automation, linear in dB between (seconds, dB) points; zero outside the points."""
    t = np.arange(total_L) / RATE
    ts = np.array([p[0] for p in points])
    ds = np.array([p[1] for p in points])
    g = 10.0 ** (np.interp(t, ts, ds) / 20.0)
    g[(t < ts[0]) | (t > ts[-1])] = 0.0
    return g


class Canvas:
    """Linear stereo timeline (no wrap-around: the ending must ring out, not leak into frame 0)."""

    def __init__(self, total_samples: int):
        self.L = total_samples
        self.x = np.zeros((2, total_samples), dtype=np.float64)

    def put(self, t_sec: float, sig: np.ndarray, gain_db: float = 0.0, pan: float = 0.0) -> None:
        st = panned(sig, pan) if sig.ndim == 1 else sig
        i = int(round(t_sec * RATE))
        s0 = 0
        if i < 0:
            s0, i = -i, 0
        m = min(st.shape[1] - s0, self.L - i)
        if m > 0:
            self.x[:, i : i + m] += st[:, s0 : s0 + m] * db(gain_db)

    def hall(self, ir: np.ndarray, wet_mix: float) -> np.ndarray:
        out = np.empty_like(self.x)
        for ch in range(2):
            out[ch] = self.x[ch] + wet_mix * fftconvolve(self.x[ch], ir[ch], mode="full")[: self.L]
        return out


def stereo_noise(L: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.standard_normal((2, L))


def band2(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return np.vstack([band(x[0], lo, hi, order), band(x[1], lo, hi, order)])


def synth_room_tone(L: int, seed: int = 3) -> np.ndarray:
    """Soft low room air (brown-ish, 50-1500 Hz), decorrelated stereo. This is the floor of the whole mix."""
    w = stereo_noise(L, seed)
    low = band2(np.cumsum(w, axis=1), 50.0, 400.0)
    mid = band2(w, 300.0, 1500.0)
    return norm_rms(norm_rms(low) + 0.35 * norm_rms(mid))


def synth_sea(dur_s: float, seed: int = 11) -> np.ndarray:
    """Sea against a wall: low swell + mid wash + spray, slow surges that never fall to nothing."""
    L = n(dur_s)
    t = np.arange(L) / RATE
    w = stereo_noise(L, seed)
    low = norm_rms(band2(np.cumsum(w, axis=1), 40.0, 300.0))
    mid = norm_rms(band2(w, 280.0, 1500.0))
    spray = norm_rms(band2(w, 1500.0, 6000.0))
    out = np.empty((2, L))
    for ch, (f, ph) in enumerate(((0.24, 0.3), (0.21, 1.5))):
        surge = (0.70 + 0.30 * np.sin(2 * math.pi * f * t + ph)) ** 1.2
        out[ch] = (0.50 * low[ch] + 0.36 * mid[ch]) * surge + 0.22 * spray[ch] * surge ** 2.5
    return norm_rms(out)


def synth_spray(dur_s: float = 0.36, seed: int = 13) -> np.ndarray:
    """One spray burst (soft 70 ms attack, fast decay) sized to sit inside a narration pause."""
    L = n(dur_s)
    t = np.arange(L) / RATE
    w = band2(stereo_noise(L, seed), 1400.0, 7000.0)
    env = np.where(t < 0.07, 0.5 - 0.5 * np.cos(math.pi * t / 0.07), np.exp(-(t - 0.07) / 0.085))
    return fades(norm_peak(w * env), 0.005, 0.04)


def synth_stone_room(dur_s: float, seed: int = 17) -> np.ndarray:
    """Pantheon interior air: broad low-mid noise plus a few soft room modes with slow drift."""
    L = n(dur_s)
    t = np.arange(L) / RATE
    w = stereo_noise(L, seed)
    out = 0.8 * norm_rms(band2(w, 110.0, 800.0))
    for k, f0 in enumerate((138.0, 207.0, 331.0, 466.0)):
        m = norm_rms(band2(w, f0 * 0.94, f0 * 1.06))
        lfo = 0.6 + 0.4 * np.sin(2 * math.pi * (0.11 + 0.05 * k) * t + k * 1.3)
        out += 0.45 * m * lfo
    return norm_rms(out)


def synth_steam(dur_s: float, seed: int = 44) -> np.ndarray:
    """Steam hiss with sparse lime crackle, stereo."""
    a = synth_hotmix_steam(dur_s, seed)
    b = synth_hotmix_steam(dur_s, seed + 1)
    st = norm_rms(np.vstack([a, 0.8 * b + 0.2 * a]))
    return norm_rms(1.8 * np.tanh(st / 1.8))  # tame the crackle crest (no spiky transients)


def synth_underwater(dur_s: float, seed: int = 71) -> np.ndarray:
    """Muffled underwater pressure rumble with slow movement and a few small bubbles."""
    rng = np.random.default_rng(seed + 100)
    L = n(dur_s)
    t = np.arange(L) / RATE
    w = stereo_noise(L, seed)
    low = norm_rms(band2(np.cumsum(w, axis=1), 45.0, 260.0))
    muff = norm_rms(band2(w, 250.0, 650.0))
    out = np.empty((2, L))
    for ch in range(2):
        lfo = 0.75 + 0.25 * np.sin(2 * math.pi * (0.17 + 0.04 * ch) * t + ch * 2.0)
        out[ch] = (low[ch] + 0.4 * muff[ch]) * lfo
    out = norm_rms(out)
    bub = np.zeros((2, L))
    for _ in range(int(dur_s * 5)):
        plen = n(rng.uniform(0.03, 0.07))
        idx = int(rng.integers(0, L - plen - 1))
        tp = np.arange(plen) / RATE
        f_inst = rng.uniform(380.0, 1000.0) * (1.0 + 0.5 * tp / (plen / RATE))
        blip = np.sin(2 * math.pi * np.cumsum(f_inst) / RATE) * np.sin(math.pi * tp / (plen / RATE)) ** 2
        pan = rng.uniform(-0.7, 0.7)
        bub[:, idx : idx + plen] += panned(blip * rng.uniform(0.3, 0.9), pan)
    return norm_rms(out + 0.5 * bub)


def synth_riser(dur_s: float, stab: np.ndarray, ir: np.ndarray, seed: int = 81, steep: float = 5.0) -> np.ndarray:
    """Noise sweep (low band to high band) + reverse-reverb of a chord stab, swelling into its last sample."""
    L = n(dur_s)
    t = np.arange(L) / RATE
    w = stereo_noise(L, seed)
    bands = ((150.0, 500.0), (400.0, 1300.0), (1000.0, 3000.0), (2400.0, 6000.0))
    pos = (t / dur_s) * (len(bands) - 1)
    noise = np.zeros((2, L))
    for k, (lo, hi) in enumerate(bands):
        noise += norm_rms(band2(w, lo, hi)) * np.clip(1.0 - np.abs(pos - k), 0.0, 1.0)
    amp = np.exp(steep * (t / dur_s - 1.0))
    wet = np.vstack([fftconvolve(stab[ch], ir[ch], mode="full") for ch in range(2)])
    wet = wet[:, n(0.05) : n(0.05) + L]
    if wet.shape[1] < L:
        wet = np.pad(wet, ((0, 0), (0, L - wet.shape[1])))
    rev = norm_rms(wet[:, ::-1] / np.maximum(smooth(np.abs(wet[0, ::-1]) + np.abs(wet[1, ::-1]), 0.08), 1e-6))
    sig = (0.8 * noise + 0.6 * rev) * amp
    sig = fades(sig, 0.04, 0.03)
    tail = sig[:, -n(0.1) :]
    return sig / max(1e-9, rms_of(tail))


def synth_sub_hit(sub_hz: float = 45.0, dur_s: float = 0.62, seed: int = 91) -> np.ndarray:
    """Sub hit (~300 ms) with a 90-180 Hz body so it still reads on phone speakers. Soft 5 ms attack."""
    rng = np.random.default_rng(seed)
    L = n(dur_s)
    t = np.arange(L) / RATE
    f = sub_hz + 22.0 * np.exp(-t * 28.0)
    sub = np.sin(2 * math.pi * np.cumsum(f) / RATE) * np.exp(-t / 0.11)
    body = 0.55 * np.sin(2 * math.pi * 108.0 * t) * np.exp(-t * 15.0) + 0.32 * np.sin(2 * math.pi * 162.0 * t + 0.5) * np.exp(-t * 21.0)
    thump = 0.25 * band(rng.standard_normal(L), 80.0, 500.0, order=2) * np.exp(-t * 38.0)
    return fades(norm_peak(sub + body + thump), 0.005, 0.08)


def synth_whoosh(pre: float = 0.30, post: float = 0.26, seed: int = 101) -> np.ndarray:
    """Low whoosh rising into a cut plus a soft thud on the cut. The cut sits `pre` seconds in."""
    L = n(pre + post)
    t = np.arange(L) / RATE
    w = stereo_noise(L, seed)
    hi = norm_rms(band2(w, 180.0, 700.0))
    lo = norm_rms(band2(w, 70.0, 300.0))
    x = np.clip(t / pre, 0.0, 1.0)
    amp = np.where(t < pre, x ** 2.5, np.exp(-(t - pre) * 14.0))
    sig = (hi * (1.0 - 0.8 * x) + lo * (0.4 + 0.6 * x)) * amp * 0.7
    tau = np.clip(t - pre, 0.0, None)
    thud = (
        0.9 * np.sin(2 * math.pi * (58.0 * tau + (25.0 / 30.0) * (1.0 - np.exp(-30.0 * tau)))) * np.exp(-16.0 * tau)
        + 0.5 * np.sin(2 * math.pi * 122.0 * tau) * np.exp(-22.0 * tau)
    ) * np.clip(tau / 0.005, 0.0, 1.0)
    sig = fades(sig + thud[None, :] * 1.6, 0.03, 0.06)
    p = smooth(np.mean(sig ** 2, axis=0), 0.1)
    return sig / max(1e-9, math.sqrt(float(np.max(p))))


def synth_seal(seed: int = 111) -> np.ndarray:
    """Soft 'seal' on the crack closing: low thump (120/175 Hz) with a small mineral tick on top."""
    rng = np.random.default_rng(seed)
    L = n(0.34)
    t = np.arange(L) / RATE
    thump = np.sin(2 * math.pi * 120.0 * t) * np.exp(-t * 20.0) + 0.5 * np.sin(2 * math.pi * 175.0 * t + 0.4) * np.exp(-t * 27.0)
    tick = 0.3 * band(rng.standard_normal(L), 1800.0, 4500.0, order=2) * np.exp(-t * 160.0)
    return fades(norm_peak(thump + tick), 0.004, 0.06)


def synth_growth_shimmer(dur_s: float, seed: int = 121) -> np.ndarray:
    """Crystal growth: a dense cloud of very small glass pings that thickens and climbs over its length."""
    rng = np.random.default_rng(seed)
    L = n(dur_s)
    out = np.zeros((2, L))
    count = int(dur_s * 26)
    for k in range(count):
        u = (k / count) ** 0.8
        t0 = u * (dur_s - 0.3) + rng.uniform(0.0, 0.05)
        f0 = rng.choice([1175.0, 1480.0, 1760.0, 2349.0, 2960.0, 3520.0]) * (1.0 + 0.35 * u) * rng.uniform(0.985, 1.015)
        plen = n(rng.uniform(0.09, 0.22))
        tp = np.arange(plen) / RATE
        ping = (np.sin(2 * math.pi * f0 * tp) + 0.3 * np.sin(2 * math.pi * f0 * 2.76 * tp)) * np.exp(-tp * rng.uniform(18.0, 34.0))
        ping *= np.clip(tp / 0.004, 0.0, 1.0)
        i = n(t0)
        m = min(plen, L - i)
        if m > 8:
            out[:, i : i + m] += panned(ping[:m] * rng.uniform(0.3, 1.0) * (0.4 + 0.6 * u), rng.uniform(-0.8, 0.8))
    out = norm_rms(fades(out, 0.05, 0.3))
    return norm_rms(2.5 * np.tanh(out / 2.5))  # keep single pings from poking out


def synth_glass_layer(dur_s: float, freqs: tuple[float, ...], seed: int = 131) -> np.ndarray:
    """Sustained 2-5 kHz glass layer: detuned sine pairs with slow random shimmer plus a little band air."""
    rng = np.random.default_rng(seed)
    L = n(dur_s)
    t = np.arange(L) / RATE
    out = np.zeros((2, L))
    for f0 in freqs:
        lfo = smooth(rng.standard_normal(L), 1.6)
        lfo = np.clip(0.5 + 0.5 * lfo / max(1e-9, np.std(lfo)), 0.05, None) ** 2
        for cents, pan in ((-5.0, -0.6), (4.0, 0.6)):
            f = f0 * 2.0 ** (cents / 1200.0)
            trem = 1.0 + 0.15 * np.sin(2 * math.pi * rng.uniform(3.0, 6.0) * t + rng.uniform(0, 6.28))
            out += panned(np.sin(2 * math.pi * f * t + rng.uniform(0, 6.28)) * lfo * trem * (2300.0 / f0), pan)
    out = norm_rms(out) + 0.35 * norm_rms(band2(stereo_noise(L, seed + 1), 2200.0, 5000.0))
    return norm_rms(out)


def onset_time(v: np.ndarray, t0: float, t1: float, thr_db: float = -35.0) -> float:
    """First 5 ms block between t0 and t1 whose RMS crosses thr_db (true word onset from the waveform)."""
    w = n(0.005)
    for i in range(int(t0 * RATE), int(t1 * RATE), w):
        if rms_of(v[i : i + w]) > db(thr_db):
            return i / RATE
    raise ValueError(f"no onset between {t0} and {t1}")


def speech_mask(v: np.ndarray) -> np.ndarray:
    """0..1 speech activity: 20 ms RMS gate, gaps under 150 ms closed, then ~80 ms raised-cosine ramps."""
    r = np.sqrt(np.maximum(smooth(v ** 2, 0.02), 0.0))
    act = (r > db(-42.0)).astype(np.float64)
    k = n(0.15)
    act = minimum_filter1d(maximum_filter1d(act, k), k)
    return np.clip(smooth(act, 0.16), 0.0, 1.0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    args = ap.parse_args()
    ep = args.episode.resolve()

    voice_json = json.loads((ep / "captions" / "voice.json").read_text(encoding="utf-8"))
    words = voice_json["words"]
    dur_s = float(voice_json["duration"])
    total_L = n(dur_s)
    T = np.arange(total_L) / RATE

    def word_time(substr: str, after_s: float = 0.0) -> float:
        sub = substr.lower()
        for w in words:
            if w["start"] >= after_s - 0.01 and sub in w["word"].lower():
                return float(w["start"])
        raise KeyError(f"Word '{substr}' not found after {after_s:.2f}s in voice.json")

    # ---- voice (never altered)
    v_data, v_sr = sf.read(str(ep / "audio" / "voice.wav"), dtype="float64")
    assert v_sr == RATE, v_sr
    v_mono = v_data.mean(axis=1) if v_data.ndim == 2 else v_data
    v_mono = np.pad(v_mono, (0, max(0, total_L - len(v_mono))))[:total_L]
    mask = speech_mask(v_mono)
    voice_rms_db = 20 * math.log10(rms_of(v_mono[mask > 0.9]))

    # ---- word clock (Whisper) and true onsets (waveform) for the three hits
    t_pantheon = word_time("Pantheon")
    t_decades = word_time("decades", t_pantheon)
    t_mit_w = word_time("MIT", t_decades)
    t_hotmix = word_time("hot-mixed", t_mit_w)
    t_crack = word_time("cracks", t_hotmix)
    t_grows = word_time("grows", t_crack)
    t_crystals = word_time("crystals", t_grows)
    t_sealing = word_time("sealing", t_crystals)
    t_harbors = word_time("harbors", t_sealing)
    t_they_w = word_time("They", t_harbors)
    t_itself = word_time("itself", t_they_w)
    t_mit = onset_time(v_mono, t_mit_w - 0.45, t_mit_w + 0.1)
    t_they = onset_time(v_mono, t_they_w - 0.3, t_they_w + 0.2)
    t_drop_end = 20.58
    t_riser = 22.10
    t_cut_payoff = fr(1594)
    print(
        f"WORD_CLOCK: MIT whisper={t_mit_w:.3f}s onset={t_mit:.3f}s (f{t_mit * FPS:.1f}) | grows={t_grows:.2f}s (f{t_grows * FPS:.0f}) "
        f"crystals={t_crystals:.2f}s sealing={t_sealing:.2f}s (f{t_sealing * FPS:.0f}) | They whisper={t_they_w:.2f}s onset={t_they:.3f}s "
        f"itself={t_itself:.2f}s | voice speech RMS={voice_rms_db:.1f} dBFS"
    )

    hall_ir = make_reverb_ir(rt60=1.65, predelay=0.020, brightness=4400.0, seed=7)

    # ================================================================= 1. MUSIC BUS
    score = Canvas(total_L)
    pad = synth_warm_pad_chord
    score.put(0.0, pad([38, 50, 57, 62, 65], t_pantheon + 0.8, attack=0.05), gain_db=-19.0)
    score.put(t_pantheon, pad([41, 53, 57, 60, 69], t_decades - t_pantheon + 0.6), gain_db=-18.5)
    score.put(t_decades, pad([38, 50, 55, 62, 67], t_mit - t_decades + 0.4, release=0.5), gain_db=-19.0)
    score.put(t_mit - 0.05, pad([46, 58, 62, 65, 74], t_crack - t_mit + 0.6, attack=0.12), gain_db=-18.0)
    score.put(t_crack, pad([43, 55, 62, 67, 74], t_harbors - t_crack + 0.5, attack=0.35), gain_db=-17.5)
    score.put(t_crack, pad([67, 74, 79], t_harbors - t_crack + 0.5, attack=1.5), gain_db=-27.0)
    score.put(t_harbors - 0.1, pad([38, 50, 57, 66, 69, 76], t_they - t_harbors + 0.6, attack=0.7, release=0.6), gain_db=-16.5)
    score.put(t_harbors - 0.1, pad([69, 74, 78, 81], t_they - t_harbors + 0.6, attack=2.0, release=0.6), gain_db=-24.0)
    # payoff bloom on "They built", then the last chord on "itself"
    score.put(t_they - 0.03, pad([38, 50, 57, 62, 66, 69, 76, 81], dur_s - t_they + 0.1, attack=0.12, release=0.05), gain_db=-15.5)
    score.put(t_itself - 0.02, pad([62, 69, 74, 78], dur_s - t_itself + 0.1, attack=0.06, release=0.05), gain_db=-19.0)

    # bass pulse: act 1 (stops before the drop), then from just after "MIT" to the breath before the last line
    t_b, k = 0.0, 0
    while t_b < 20.2:
        note = 38 if t_b < t_pantheon else (41 if t_b < t_decades else 38)
        score.put(t_b, synth_bass_pulse(note, 0.45), gain_db=-20.5 if k % 4 == 0 else -24.5, pan=-0.12 if k % 2 == 0 else 0.12)
        t_b += 0.50
        k += 1
    t_b, k = t_mit + 0.48, 0
    while t_b < 54.9:
        note = 46 if t_b < t_crack else (43 if t_b < t_harbors else 38)
        score.put(t_b, synth_bass_pulse(note, 0.42), gain_db=-20.0 if k % 4 == 0 else -24.0, pan=0.10 if k % 2 == 0 else -0.10)
        t_b += 0.48
        k += 1
    # soft arpeggio from the lab-test beat to the breath: momentum toward the payoff
    t_b, k = fr(1283), 0
    while t_b < 54.9:
        notes = (67, 70, 74, 79) if t_b < t_harbors else (66, 69, 74, 78, 81)
        g = -29.0 + 5.0 * min(1.0, (t_b - fr(1283)) / 10.0)
        score.put(t_b, synth_bass_pulse(notes[k % len(notes)], 0.30), gain_db=g, pan=0.35 if k % 2 == 0 else -0.35)
        t_b += 0.24
        k += 1

    music = score.hall(hall_ir, wet_mix=0.34)
    # brightness arc: dark for act 1, opening across 26-53 s
    dark = band2(music, 0.5, 800.0)
    bright = np.interp(T, [0.0, 22.0, 26.0, 53.0], [0.30, 0.30, 0.42, 1.0])
    music = dark + (music - dark) * bright[None, :]
    # level the bus against the target arc (dBFS RMS before the speech duck): quiet, then +6 dB over 26-53 s
    target_db = np.interp(T, [0.0, 22.0, 26.0, 53.0], [-30.5, -30.5, -30.0, -24.0])
    env = np.sqrt(np.maximum(smooth(np.mean(music ** 2, axis=0), 1.5), 1e-14))
    agc = smooth(np.clip((10.0 ** (target_db / 20.0)) / env, db(-30.0), db(14.0)), 0.4)
    music *= agc[None, :]
    # Drop depth: the music bus sits near -30.5 dBFS RMS before it, so -10 dB leaves it at about -40 dBFS,
    # resting on the -50 dBFS room tone (a held breath, not a hole). Use -40.0 for a drop to the bare room tone.
    DROP_DB = -10.0
    # the designed drop, the breath dip before the last line and the bloom on "They built"
    music_auto = bp_env(
        [
            (0.0, 0.0), (t_drop_end - 0.25, 0.0), (t_drop_end, DROP_DB), (t_mit, DROP_DB), (t_mit + 0.12, 0.0),
            (55.10, 0.0), (55.42, -5.0), (t_they - 0.04, -5.0), (t_they + 0.08, 0.5), (dur_s + 1.0, 0.5),
        ],
        total_L,
    )
    music *= music_auto[None, :]

    # ================================================================= 2. SUSTAINED LAYERS (levels in dBFS RMS)
    amb = Canvas(total_L)

    def layer(sig: np.ndarray, t0: float, points: list[tuple[float, float]]) -> None:
        c = Canvas(total_L)
        c.put(t0, sig)
        amb.x += c.x * bp_env(points, total_L)[None, :]

    # sea + spray: opening seawall (frames 0-204) and the return to it (1594-1751)
    layer(synth_sea(fr(204) + 0.4, seed=11), 0.0,
          [(0.0, -29.5), (6.30, -29.5), (6.48, -26.0), (6.70, -27.0), (fr(204) + 0.15, -70.0)])
    layer(synth_sea(dur_s - t_cut_payoff + 0.3, seed=19), t_cut_payoff - 0.1,
          [(t_cut_payoff - 0.08, -70.0), (t_cut_payoff + 0.22, -27.0), (53.6, -29.5), (dur_s + 1.0, -29.5)])
    # Pantheon stone-room tone swell (204-454), lifted in the 11.3-11.7 s pause
    layer(synth_stone_room(fr(454) - fr(204) + 0.3, seed=17), fr(204) - 0.1,
          [(fr(204) - 0.05, -70.0), (fr(204) + 0.8, -33.0), (11.20, -33.0), (11.32, -30.0), (11.60, -30.0), (11.75, -33.0),
           (14.75, -33.0), (14.85, -31.0), (15.02, -31.0), (fr(454) + 0.1, -70.0)])
    # steam hiss, shot 759-962: enters in the pause before "Romans hot-mixed", swells in the pause before the cut
    layer(synth_steam(5.0, seed=44), 27.35,
          [(27.42, -70.0), (27.56, -30.0), (27.80, -30.0), (28.02, -35.0), (31.72, -35.0), (31.84, -30.0), (31.98, -30.0), (fr(962) + 0.05, -70.0)])
    # rainwater trickle from frame 1062 until the crack seals
    tr = synth_water_trickle(6.2, seed=66)
    tr2 = synth_water_trickle(6.2, seed=67)
    tr_st = norm_rms(np.vstack([tr, 0.75 * tr2 + 0.25 * tr]))
    layer(norm_rms(2.0 * np.tanh(tr_st / 2.0)), fr(1062) - 0.05,  # soft-limit droplet peaks
          [(fr(1062) - 0.03, -70.0), (fr(1062) + 0.12, -31.0), (37.98, -31.0), (38.08, -28.0), (38.34, -28.0), (38.48, -31.0),
           (40.92, -31.0), (41.02, -29.0), (41.20, -29.0), (41.32, -70.0)])
    # crystal growth shimmer from "grows" (frame 1186) until the wall is shut
    layer(synth_growth_shimmer(3.1, seed=121), t_grows,
          [(t_grows, -70.0), (t_grows + 0.15, -38.0), (40.95, -34.0), (41.05, -31.0), (41.22, -31.0), (41.40, -34.0), (42.35, -38.0), (42.65, -70.0)])
    # underwater ambience, shot 1396-1594
    layer(synth_underwater(fr(1594) - fr(1396) + 0.5, seed=71), fr(1396) - 0.1,
          [(fr(1396) - 0.08, -70.0), (fr(1396) + 0.25, -30.5), (fr(1594) - 0.05, -30.5), (fr(1594) + 0.18, -70.0)])
    amb_wet = amb.hall(hall_ir, wet_mix=0.20)

    # glass / crystal layer (2-5 kHz) from the first "crystals" to the end, rising with the arc
    gl = Canvas(total_L)
    gl_a = synth_glass_layer(t_harbors - t_crystals + 1.2, (2349.3, 3136.0, 3520.0, 4698.6), seed=131)
    gl_b = synth_glass_layer(dur_s - t_harbors + 0.8, (2349.3, 2637.0, 2960.0, 3520.0, 4698.6), seed=141)
    gl.put(t_crystals - 0.1, fades(gl_a, 0.6, 1.2))
    gl.put(t_harbors - 0.4, fades(gl_b, 1.2, 0.02))
    glass = gl.hall(hall_ir, wet_mix=0.45) * bp_env(
        [(t_crystals - 0.1, -70.0), (t_crystals + 0.7, -39.0), (t_harbors, -37.0), (53.0, -35.0), (t_they + 0.1, -34.0), (dur_s + 1.0, -34.0)],
        total_L,
    )[None, :] / 1.2

    # smooth speech duck on everything sustained: 3.5 dB, ~80 ms ramps (no gating)
    duck = 10.0 ** (-3.5 * mask / 20.0)
    sustained = (music + amb_wet + glass) * duck[None, :]
    sustained = apply_presence_pocket(sustained, mask, dip_db=-3.0)

    # ================================================================= 3. ONE-SHOTS (peak levels in dBFS, not ducked)
    one = Canvas(total_L)   # goes through a light hall
    dry = Canvas(total_L)   # risers / hits stay dry so nothing smears over a word onset
    # spray bursts inside narration pauses of the two seawall shots
    one.put(2.40, synth_spray(0.34, seed=13), gain_db=-21.0)
    one.put(6.36, synth_spray(0.32, seed=14), gain_db=-22.0)
    one.put(t_cut_payoff + 0.07, synth_spray(0.36, seed=15), gain_db=-21.0)
    # stone crack opening on the cut to the crack shot (frame 1062), inside the 35.05-35.44 s pause
    one.put(fr(1062) - 0.05, fades(synth_stone_crack(seed=55), 0.002, 0.05), gain_db=-21.0)
    # climbing calcite chimes from "grows", loudest in the pause before "sealing"
    for j, mn in enumerate([74, 78, 81, 86, 88, 90, 93, 98]):
        one.put(t_grows + 0.02 + j * 0.215, synth_crystal_bell(hz(mn), 1.2, bright=0.7), gain_db=-33.0 + j * 0.9, pan=-0.4 + j * 0.11)
    # seal thump + tick on "sealing" (frame 1238), placed 1 frame early so it sits in the pause
    dry.put(fr(1238) - 0.033, synth_seal(seed=111), gain_db=-21.0)
    # cut whooshes: -18 dB under the voice (100 ms RMS at the loudest point)
    for j, f in enumerate(CUT_FRAMES):
        dry.put(fr(f) - 0.30, synth_whoosh(0.30, 0.26, seed=101 + j), gain_db=voice_rms_db - 18.0, pan=0.0)
    # riser into the true "MIT" onset, sub hit on it
    stab_bb = fades(pad([58, 62, 65, 70, 74], 0.35, attack=0.02, release=0.2), 0.01, 0.05)
    rz = synth_riser(t_mit - t_riser - 0.012, stab_bb, hall_ir, seed=81, steep=5.0)
    dry.put(t_riser, rz, gain_db=-26.0)
    dry.put(t_mit - 0.004, panned(synth_sub_hit(45.0, 0.62, seed=91), 0.0) * math.sqrt(2.0), gain_db=-16.0)
    # riser into the payoff cut (frame 1594), soft hit on "They built"
    stab_d = fades(pad([62, 66, 69, 74, 78], 0.35, attack=0.02, release=0.2), 0.01, 0.05)
    rz2 = synth_riser(1.75, stab_d, hall_ir, seed=83, steep=4.2)
    dry.put(t_cut_payoff - 1.75, rz2, gain_db=-29.0)
    dry.put(t_they - 0.03, panned(synth_sub_hit(49.0, 0.55, seed=93), 0.0) * math.sqrt(2.0), gain_db=-19.5)
    # final bell chord (D major) on "itself"
    bells = Canvas(n(1.3))
    for j, (mn, pan) in enumerate(((74, -0.25), (81, 0.25), (86, -0.1), (90, 0.1))):
        bells.put(j * 0.022, synth_crystal_bell(hz(mn), 1.2, bright=0.55), gain_db=-2.0 * j, pan=pan)
    one.put(t_itself, norm_peak(bells.x), gain_db=-20.0)
    oneshots = one.hall(hall_ir, wet_mix=0.22) + dry.x

    # ================================================================= 4. BED = everything but the voice
    bed = sustained + oneshots
    bed[:, : n(0.02)] *= np.linspace(0.0, 1.0, n(0.02))[None, :]
    # ring-out: everything falls 34 dB between 57.40 and 58.30 s and keeps falling; the room tone carries the end
    bed *= 10.0 ** (np.interp(T, [57.40, 58.30, dur_s], [0.0, -34.0, -36.5]) / 20.0)[None, :]
    bed = bed + synth_room_tone(total_L, seed=3) * db(-48.5)

    master = np.vstack([v_mono, v_mono]) + bed
    peak = float(np.max(np.abs(master)))
    scale = 0.89 / peak if peak > 0.89 else 1.0
    master *= scale

    # ---- diagnostics
    def lvl(x: np.ndarray, a: float, b: float, sel: np.ndarray | None = None) -> float:
        seg = x[:, int(a * RATE) : int(b * RATE)]
        if sel is not None:
            seg = seg[:, sel[int(a * RATE) : int(b * RATE)]]
        return 20 * math.log10(rms_of(seg)) if seg.size else float("nan")

    sp = mask > 0.9
    pa = mask < 0.1
    print("BED vs VOICE (speech-only RMS, 3 s windows): t | voice | bed in speech | margin | bed in pauses")
    worst = 99.0
    for a in range(0, 57, 3):
        vv = lvl(v_mono[None, :], a, a + 3, sp)
        bb = lvl(bed, a, a + 3, sp)
        worst = min(worst, vv - bb)
        print(f"  {a:2d}-{a + 3:2d}s  {vv:6.1f}  {bb:6.1f}  {vv - bb:5.1f}  {lvl(bed, a, a + 3, pa):6.1f}")
    print(f"WORST_MARGIN {worst:.1f} dB")
    p50 = np.sqrt(np.maximum(smooth(np.mean(master ** 2, axis=0), 0.05), 1e-20))
    i_min = int(np.argmin(p50[n(0.05) : -n(0.05)])) + n(0.05)
    print(f"MIN 50 ms RMS of master: {20 * math.log10(p50[i_min]):.1f} dBFS at {i_min / RATE:.2f}s; exact-zero samples: {int(np.sum(np.all(master == 0.0, axis=0)))}")
    print(f"DROP floor 21.6-22.1 s bed={lvl(bed, 21.6, 22.1):.1f} dBFS | end 58.25-58.35 s master={lvl(master, 58.25, 58.35):.1f} dBFS")

    bed_path = ep / "audio" / "procedural_bed.wav"
    sf.write(str(bed_path), (bed * scale).T.astype(np.float32), RATE, subtype="PCM_24")
    master_path = ep / "audio" / "master_openfilms.wav"
    sf.write(str(master_path), master.T.astype(np.float32), RATE, subtype="PCM_24")
    print(f"SYNTH_AUDIO_OK {master_path} ({total_L} samples, {dur_s:.3f}s, peak={peak:.3f}, scale={scale:.3f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
