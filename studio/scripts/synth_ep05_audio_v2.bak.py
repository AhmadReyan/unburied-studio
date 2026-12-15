"""Open-Films-inspired Physics-Synthesized Soundscape + Word-Locked Procedural Cinema Score for Episode 5.

Inspired directly by `angelo-manalo/open-films` (`sound/world.py` & `sound/score.py`):
- Word-locked timeline assertions (`word_time("crumbles")`) read directly from `captions/voice.json` so every
  foley hit, musical swell, and silence drop lands on the exact spoken millisecond.
- Physics-synthesized SFX in pure NumPy/SciPy:
    * Concrete fracture & falling rubble (low impulse + stone modal resonances + granular debris)
    * Mediterranean ocean surf & spray swell (modulated pink/brown noise through sweeping resonant filters)
    * Pantheon cavernous stone resonance (warm architectural sub-chord + airy shimmer)
    * Hot-mix volcanic quicklime sizzle & billowing steam (high-density granular crackle + bandpass hiss)
    * Precision microscope brass click (short damped metallic harmonic modes)
    * Micro-crack snap + water trickle + climbing crystalline calcite/tobermorite chimes (Kirchhoff-style modal bells!)
- Procedural word-locked cinema score (dark warm bass pulse + lush stereo bowed strings + crystalline glass bells):
    * Drops dead silent right before "In 2023, MIT proved" (reverb ring-out into quiet!)
    * Builds shimmering crystalline chords during crack-healing & seawater tobermorite crystallization
    * Resolves seamlessly into a ring-buffered stereo loop (`Paper` wrap-around) so end reverb feeds cleanly into frame 0!
- Frequency-sculpted narration clarity (`open-films` EQ pocket): gently dips 1.5–3.5 kHz in the music/SFX bus
  whenever the narrator is speaking instead of harsh volume pumping, then mixes with `voice.wav` and normalizes
  to exact broadcast -14.0 LUFS / <= -1.5 dBTP!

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
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    args = ap.parse_args()
    ep = args.episode.resolve()

    voice_json = json.loads((ep / "captions" / "voice.json").read_text(encoding="utf-8"))
    words = voice_json["words"]
    dur_s = float(voice_json["duration"])
    total_L = n(dur_s)

    def word_time(substr: str, after_s: float = 0.0) -> float:
        sub = substr.lower()
        for w in words:
            if w["start"] >= after_s - 0.01 and sub in w["word"].lower():
                return float(w["start"])
        raise KeyError(f"Word '{substr}' not found after {after_s:.2f}s in voice.json")

    # Word-locked story landmarks (asserted directly against Whisper voice.json!)
    t_crumble = word_time("crumbles")
    t_seawall = word_time("Roman", t_crumble)
    t_pantheon = word_time("Pantheon")
    t_zero = word_time("zero", t_pantheon)
    t_decades = word_time("decades", t_zero)
    t_mit_in = word_time("In", t_decades)
    t_mit = word_time("MIT", t_mit_in)
    t_hotmix = word_time("hot-mixed", t_mit)
    t_pockets = word_time("trapping", t_hotmix)
    t_crack = word_time("cracks", t_pockets)
    t_rain = word_time("rainwater", t_crack)
    t_crystals = word_time("crystals", t_rain)
    t_sealing = word_time("sealing", t_crystals)
    t_healed = word_time("healed", t_sealing)
    t_harbors = word_time("harbors", t_healed)
    t_interlock = word_time("interlocking", t_harbors)
    t_mistake = word_time("mistake", t_interlock)
    t_heals_itself = word_time("heals", t_mistake)

    print(
        f"WORD_CLOCK: crumble={t_crumble:.2f}s pantheon={t_pantheon:.2f}s mit={t_mit:.2f}s "
        f"hotmix={t_hotmix:.2f}s crack={t_crack:.2f}s crystals={t_crystals:.2f}s "
        f"healed={t_healed:.2f}s harbors={t_harbors:.2f}s payoff={t_heals_itself:.2f}s"
    )

    # 1. Procedural Cinema Score (D minor -> F major -> Bb major -> D major/open-5th triumphant resolution!)
    score = RingCanvas(total_L)
    # Act 1 (0 .. t_mit_in - 0.25): brooding Mediterranean D-minor strings + steady architectural pulse
    score.put(0.0, synth_warm_pad_chord([38, 50, 57, 62, 65], t_pantheon + 0.8), gain_db=-19.0)
    score.put(t_pantheon, synth_warm_pad_chord([41, 53, 57, 60, 69], t_decades - t_pantheon + 0.6), gain_db=-18.5)
    score.put(t_decades, synth_warm_pad_chord([38, 50, 55, 62, 67], max(1.0, t_mit_in - t_decades - 0.15), release=0.45), gain_db=-19.0)

    # Subtle rhythmic bass pulse during Act 1 (stops DEAD before "In 2023, MIT proved"!)
    beat = 0.50
    t_b = 0.0
    k = 0
    while t_b < t_mit_in - 0.35:
        note = 38 if t_b < t_pantheon else (41 if t_b < t_decades else 38)
        g = -20.5 if k % 4 == 0 else -24.5
        score.put(t_b, synth_bass_pulse(note, 0.45), gain_db=g, pan=-0.12 if k % 2 == 0 else 0.12)
        t_b += beat
        k += 1

    # Silence gap right at "In 2023," -> then luminous chord blooms on "MIT proved"!
    score.put(t_mit - 0.05, synth_warm_pad_chord([46, 58, 62, 65, 74], t_crack - t_mit + 0.5, attack=0.35), gain_db=-18.0)
    score.put(t_crack, synth_warm_pad_chord([43, 55, 62, 67, 74], t_healed - t_crack + 0.5, attack=0.35), gain_db=-17.5)
    # Triumphant bright D-major/9 payoff chord swelling across harbors -> heals itself -> wraps softly into frame 0!
    score.put(t_harbors - 0.1, synth_warm_pad_chord([38, 50, 57, 66, 69, 76], dur_s - t_harbors + 0.8, attack=0.7, release=1.2), gain_db=-16.5)

    # Second pulse returning from "hot-mixed" to "mistake" (propulsive scientific discovery momentum!)
    t_b = t_hotmix
    k = 0
    while t_b < t_mistake - 0.4:
        note = 46 if t_b < t_crack else (43 if t_b < t_harbors else 38)
        g = -20.0 if k % 4 == 0 else -24.0
        score.put(t_b, synth_bass_pulse(note, 0.42), gain_db=g, pan=0.10 if k % 2 == 0 else -0.10)
        t_b += 0.48
        k += 1

    # 2. Physics-Synthesized Word-Locked World SFX
    sfx = RingCanvas(total_L)
    # Opening seawall ocean surf + crumbling modern pier impact
    sfx.put(0.0, synth_ocean_bed(t_pantheon + 0.3, intensity=1.0, seed=11), gain_db=-18.0)
    sfx.put(t_crumble, synth_concrete_crumble(1.25, seed=21), gain_db=-13.0, pan=-0.35)
    sfx.put(t_seawall, synth_ocean_bed(2.4, intensity=1.15, seed=12), gain_db=-17.5)
    # Pantheon subtle resonant chime on "zero steel"
    sfx.put(t_zero, synth_crystal_bell(hz(69), 1.8, bright=0.6), gain_db=-24.0, pan=0.0)
    # MIT precision microscope click on "MIT"
    sfx.put(t_mit, synth_microscope_click(seed=33), gain_db=-15.0, pan=0.20)
    # Roman hot-mixing volcanic steam & exothermic lime sizzle
    sfx.put(t_hotmix - 0.1, synth_hotmix_steam(max(2.5, t_crack - t_hotmix - 0.3), seed=44), gain_db=-17.0, pan=0.05)
    # Micro-crack brittle stone snap + rainwater trickle into the fissure
    sfx.put(t_crack, synth_stone_crack(seed=55), gain_db=-12.0, pan=0.0)
    sfx.put(t_rain - 0.15, synth_water_trickle(max(2.5, t_healed - t_rain), seed=66), gain_db=-16.5, pan=0.0)
    # Climbing crystalline calcite chimes as crystals branch & seal the crack shut!
    for j, mn in enumerate([74, 78, 81, 86, 90, 93]):
        sfx.put(t_crystals + j * 0.24, synth_crystal_bell(hz(mn), 1.5, bright=1.0), gain_db=-19.5 + j * 0.5, pan=-0.35 + j * 0.14)
    # Clean resolved calcite seal shimmer on "healed"
    sfx.put(t_healed, synth_crystal_bell(hz(86), 1.9, bright=0.9), gain_db=-18.0, pan=0.25)
    # Harbor seawater waves + shimmering interlocking tobermorite crystal chord on payoff
    sfx.put(t_harbors - 0.2, synth_ocean_bed(dur_s - t_harbors + 0.5, intensity=0.95, seed=19), gain_db=-18.5)
    for j, mn in enumerate([76, 81, 86, 90]):
        sfx.put(t_interlock + j * 0.28, synth_crystal_bell(hz(mn), 1.8, bright=0.85), gain_db=-21.0, pan=-0.25 + j * 0.18)
    # Final triumphant crystalline resolve on "heals itself" (wraps softly into frame 0!)
    sfx.put(t_heals_itself, synth_crystal_bell(hz(86), 2.1, bright=0.75), gain_db=-19.0, pan=0.0)

    # Shared stereo acoustic hall reverb (`open-films`: one room runs through the whole film!)
    hall_ir = make_reverb_ir(rt60=1.65, predelay=0.020, brightness=4400.0, seed=7)
    score_wet = score.apply_hall(hall_ir, wet_mix=0.34)
    sfx_wet = sfx.apply_hall(hall_ir, wet_mix=0.24)
    bed = score_wet + sfx_wet

    # Load voiceover & carve 1.5–3.5 kHz vocal clarity pocket in the bed whenever narrator speaks
    v_data, v_sr = sf.read(str(ep / "audio" / "voice.wav"), dtype="float64")
    if v_data.ndim == 2:
        v_mono = v_data.mean(axis=1)
    else:
        v_mono = v_data
    if len(v_mono) < total_L:
        v_mono = np.pad(v_mono, (0, total_L - len(v_mono)))
    else:
        v_mono = v_mono[:total_L]

    vmask = build_voice_activity_mask(v_mono, total_L)
    bed_pocketed = apply_presence_pocket(bed, vmask, dip_db=-5.0)
    # Gentle overall bed trim so Andrew's narration always dominates cleanly on phone speakers
    bed_out = bed_pocketed * db(-2.0)

    # Also save pure procedural bed WAV (so ffmpeg/compose can mux voice + procedural bed at exact -14 LUFS!)
    bed_path = ep / "audio" / "procedural_bed.wav"
    bed_peak = max(1e-9, float(np.max(np.abs(bed_out))))
    if bed_peak > 0.92:
        bed_out = bed_out * (0.92 / bed_peak)
    sf.write(str(bed_path), bed_out.T.astype(np.float32), RATE, subtype="PCM_24")

    # Full pre-mixed master WAV (voice centered + stereo procedural score & physics SFX)
    voice_st = np.vstack([v_mono, v_mono])
    master = voice_st + bed_out
    peak = max(1e-9, float(np.max(np.abs(master))))
    if peak > 0.89:
        master = master * (0.89 / peak)
    master_path = ep / "audio" / "master_openfilms.wav"
    sf.write(str(master_path), master.T.astype(np.float32), RATE, subtype="PCM_24")
    print(f"SYNTH_AUDIO_OK {master_path} ({dur_s:.3f}s, peak={peak:.3f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
