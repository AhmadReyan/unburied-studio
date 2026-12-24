"""LF03 sound mix: audio/voice.wav (locked) + music + ambiences + effects -> audio/master.wav (same length to the sample).
Also writes audio/mix_report.json, audio/sfx_credits.json, captions.srt. Deterministic. Run:
  ../../.venv/Scripts/python.exe build_mix.py            full build + measurements
  ../../.venv/Scripts/python.exe build_mix.py --pics     same, plus waveform/spectrogram pictures in review/

Every event time is a FILM FRAME (30 fps) in the three tables below. Levels are dB relative to the narrator's speaking level.
Under words the whole bed is held at least CAP_DB below the voice, so a blast only sounds full size in a gap between words."""
import ctypes, json, os, re, subprocess, sys, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_v] = "1"
if sys.platform == "win32":  # 3 of the 8 threads and low priority, ffmpeg included: a long 3D render may be running
    _k = ctypes.windll.kernel32; _k.GetCurrentProcess.restype = ctypes.c_void_p; _k.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]; _k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    _k.SetProcessAffinityMask(_k.GetCurrentProcess(), 0b111); _k.SetPriorityClass(_k.GetCurrentProcess(), 0x4000)
from pathlib import Path
import numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from scipy import ndimage, signal
EP = Path(__file__).resolve().parent; STUDIO = EP.parents[1]
sys.path.insert(0, str(STUDIO / "scripts"))
from build_varna_v4_audio import FFMPEG, FPS, MUSIC_DIR, SFX_DIR, SR, load_audio_stereo, synth_arrow_volley

CAP_DB = 13.7        # bed at least this far under the voice while words are spoken (gate: 11)
LUFS, TP = -14.0, -1.7
# Big hits that the picture places in a pause: film frame -> how fast (dB/s) the hit falls away towards the next word. They may reach V + 10 dB.
BLASTS = {5779: 80, 8366: 80, 8851: 80, 8917: 75, 11285: 115, 15850: 75}

# ------------------------------------------------------------------ MUSIC (start, end, track, offset s, level, fade in s, fade out s, why)
MUSIC = [
    (0,     806,   "Curse of the Scarab", 1.0,  -18.0, 0.6, 1.6, "haul theme: warships over a hill"),
    (796,   1572,  "Echoes of Time",      47.0, -18.5, 1.6, 1.4, "Mehmed theme"),
    (1566,  2612,  "Lost Frontier",       67.0, -19.0, 1.2, 2.0, "the walls: age, awe"),
    (2602,  3350,  "Intrepid",            42.0, -19.5, 1.8, 2.0, "Constantine, old and short of money"),
    (3338,  4140,  "Echoes of Time",      112.0,-19.0, 2.0, 1.6, "Mehmed awake at night"),
    (4132,  5716,  "Crusade",             0.0,  -18.5, 0.8, 1.2, "the gun; out before the test shot"),
    (5842,  6660,  "Desert City",         0.0,  -19.0, 0.8, 1.6, "the road and the army; out before the emperor's question"),
    (6742,  7888,  "Private Reflection",  0.0,  -20.0, 2.0, 3.0, "the secret number"),
    (7896,  9150,  "Crusade",             96.0, -19.0, 0.8, 2.6, "Giustiniani, the bombardment, the repairs"),
    # s28 (9167-9514): no music, as the script asks
    (9520,  10055, "The Descent",         8.0,  -19.0, 1.6, 1.4, "the chain; stops when the wind dies"),
    (10068, 11078, "Curse of the Scarab", 80.0, -18.0, 0.5, 2.0, "sea fight, then the ships on the hill"),
    (11040, 11600, "Lightless Dawn",      8.0,  -18.5, 1.4, 2.0, "night attack betrayed, the line thins"),
    (11600, 12470, "Ossuary 6 - Air",     62.0, -19.0, 1.6, 2.6, "empty sea; gone before Constantine weeps"),
    # s39 (12492-12632): no music while he weeps
    (12634, 13158, "Crypto",              4.0,  -19.0, 1.0, 1.6, "tunnels"),
    (13150, 14086, "Lightless Dawn",      172.0,-19.0, 2.0, 3.0, "eclipse, omens, fog"),
    (14090, 14862, "Intrepid",            92.0, -20.0, 2.0, 2.6, "the offer and the refusal"),
    (14866, 15062, "Ancient Rite",        0.0,  -19.0, 2.0, 1.0, "before dawn"),
    (15056, 15848, "Clash Defiant",       8.0,  -18.0, 0.5, 0.10,"first and second wave; cut by the big gun"),
    (15870, 16242, "Clash Defiant",       150.0,-17.5, 0.12,0.10,"Janissaries; stops dead when Giustiniani is hit"),
    (16288, 17380, "Crypto",              100.0,-20.0, 2.0, 1.6, "five stories of one wound; the little gate"),
    (17386, 17760, "Clash Defiant",       250.0,-17.5, 0.8, 2.2, "everyone sent in; gone as the emperor dies"),
    # to 18160: no music after the emperor's death
    (18166, 19236, "Private Reflection",  42.0, -19.5, 2.4, 3.0, "sack and slavery"),
    # s57-s58 (from about 19236): no music while Mehmed looks at the city
    (19466, 20236, "Teller of the Tales", 0.0,  -19.0, 1.2, 2.2, "the city filled again"),
    (20246, 21551, "Ancient Rite",        "END",-19.0, 1.6, 0.0, "what the city ran out of; the track's own ending lands under the end screen"),
]
# ------------------------------------------------------------------ AMBIENCE BEDS (start, end, kind, level, fade s, note)
BEDS = [
    (0, 520, "wind", -24, 1.0, "hill"), (0, 760, "haul", -26, .5, "timbers, ropes, grease"),
    (690, 806, "water", -21, .8, "harbour"),
    (1395, 1455, "wind", -23, .3, "empty track"), (1455, 1575, "wind", -23, .5, "lone soldier"),
    (1881, 2612, "wind", -24, 1.2, "along the walls"),
    (3003, 3345, "water", -28, 1.0, "Bosporus"), (3345, 4144, "torch", -34, 1.0, "lamp"),
    (4144, 4334, "forge", -26, .8, "bronze"), (4840, 5194, "forge", -27, .8, "foundry"),
    (5620, 5842, "wind", -25, .8, "test field"),
    (5838, 6263, "carts", -26, .8, "wagons"), (6263, 6664, "army", -22, 1.2, "camp and marching"),
    (6655, 6742, "wind", -22, .6, "empty wall-walk"),
    (8294, 8616, "wind", -27, .8, "battery"), (8610, 9170, "torch", -30, .8, "night repairs"),
    (8610, 9170, "work", -29, .8, "earth, barrels, stakes"),
    (9167, 9516, "wind", -23, 1.0, "ditch edge"), (9185, 9505, "arrows", -31, .5, "arrows still falling round them [P]"), (9250, 9500, "battle_far", -29, 2.0, "wall fire far off"),
    (9512, 10381, "water", -21, .8, "chain and becalmed ships"),
    (9866, 10077, "sail", -22, 1.4, "wind until it dies, 10033-10077 [P]"),
    (10080, 10250, "seafight", -22, .6, "small galleys round four hulls"), (10239, 10381, "battle_far", -26, .4, "the fight seen from the beach [P]"), (10239, 10381, "water", -20, .4, "surf on sand [P]"),
    (10636, 10722, "haul", -25, .5, "the line crossing"), (10718, 11080, "wind", -26, .8, "rollers"),
    (11062, 11420, "water", -22, .8, "the Horn at night"),
    (11607, 12492, "water", -23, 1.0, "small ship, open sea"),
    (12492, 12636, "wind", -27, .8, "room and night air only"),
    (12632, 13160, "tunnel", -26, .8, "drips and picks"),
    (13160, 13663, "wind", -26, 1.0, "night"), (13560, 13668, "camp", -20, 1.2, "celebrations in the camp"),
    (13640, 13950, "wind", -24, 1.0, "procession"), (13822, 13948, "hail", -27, .7, "hail"),
    (13822, 13950, "flood", -20, .8, "floodwater"), (13930, 14096, "fog", -22, 1.4, "fog"),
    (14090, 14516, "torch", -35, 1.0, "lamps"),
    (14866, 15060, "torches", -27, 1.2, "a thousand torches"), (14866, 16262, "wind", -28, 1.5, "before dawn"),
    (14960, 15060, "army", -24, 1.0, "ranks moving"), (15654, 15786, "army", -22, .5, "Janissaries march in step [P]"),
    (15050, 15848, "assault", -18, .12, "first and second wave"),
    (15866, 16246, "assault", -16.5, .25, "Janissaries"),
    (16240, 16420, "battle_far", -25, .6, "the fight goes on behind him"),
    (16765, 17065, "battle_far", -24, 1.0, "men crowd to the gate"), (17065, 17386, "wind", -23, .8, "far corner of the wall"),
    (17380, 17785, "assault", -17, .8, "everyone in"),
    (17700, 18270, "wind", -22, 2.0, "after"), (17750, 17950, "battle_far", -29, 3.0, "moving away into the city"),
    (18130, 18575, "battle_far", -30, 1.5, "the city outside the doors"),
    (19180, 19470, "wind", -23, 1.0, "ruined wall, morning haze"),
    (19466, 20236, "city", -30, 2.0, "voices of a living city"),
    (20239, 20570, "wind", -25, 1.0, "stockade at dawn"),
    (20566, 21120, "water", -23, 1.0, "harbour"),
]
# ------------------------------------------------------------------ EVENTS (frame, kind, level, pan, note)
EVENTS = [  # [P] = frame taken from the picture (review/notes_*.md, final shot scripts, Remotion source, 22 Dec 15:00); [W] = placed on the word
    # s01-s03 haul: the drummer beats twice in each rowing stroke [P]
    *[(f, "drum", -5, -.15, "drummer [P]") for f in (35, 69, 107, 141, 164, 198, 236, 263, 291, 323, 351, 383)], *[(f, "drum", -10, -.3, "drummer, off picture") for f in (419, 455, 491)],
    (243, "sailup", -9, .1, "Sails up [W]"), (436, "rope", -14, -.4, "ropes take the load"),
    (520, "launch", -1, 0, "first hull takes the water [P]"), (640, "chain", -19, .4, "chain, far off"), (728, "launch", 0, 0, "splash [P]"),
    # s12
    (3446, "plan", -18, .2, "drawing the defences [P]"), (3818, "push", -20, .3, "dish pushed aside [P]"),
    # s17 s18
    (5305, "stamp", -8, 0, "LENGTH DISPUTED [P]"), (5489, "roll", -10, .3, "stone ball rolls in [P]"), (5565, "thud", -8, .1, "ball settles [P]"),
    (5746, "fuse", -27, 0, "match to the vent"), (5779, "cannon_big", 11, 0, "test shot at Edirne [P]"),
    # s19
    *[(f, "hammer", -11, p, "carpenters [W]") for f, p in ((6148, .3), (6163, .35), (6177, .3), (6194, -.3), (6209, -.3))],
    # s22
    *[(6745 + 15 * i, "paper", -24, .3 if i % 2 else -.3, "the lists land on the table [P]") for i in (0,)], (6880, "paper", -23, 0, "gathered and tied [P]"), *[(f, "tally", -18, -.1, "tally marks [P]") for f in (7078, 7100, 7122, 7142)], (7164, "stamp", 2, 0, "4,773 [P]"),
    # s26 battery
    (8366, "cannon_big", 11, 0, "the great gun [P]"), (8370, "cannon_mid", 0, -.4, "second gun [P]"), (8374, "cannon_mid", 0, .4, "third gun [P]"),
    (8484, "cannon_mid", 0, -.3, "battery [P]"), (8496, "cannon_mid", -1, .3, "[P]"), (8506, "cannon_mid", -1, 0, "[P]"),
    (8556, "stone", -1, -.2, "ball on the outer wall [P]"), (8568, "stone", 0, .3, "[P]"), (8576, "stone", 4, 0, "wall comes down [P]"), (8604, "rocks", -3, .1, "rubble settles"),
    # s27
    (8746, "rocks", -12, -.2, "basket of earth [P]"), (8851, "crack", 11, .1, "ball into stone [P]"), (8917, "earth", 10, 0, "ball into earth [P]"),
    (9244, "thud", -9, 0, "the Janissary is struck [P]"),
    # s29 s30 s31 
    (9560, "chain", -15, -.3, "irons work [P]"), (9702, "chain", -15, .3, "links work [P]"),
    *[(f, "volley", -22, p, "arrows from the galleys [P]") for f, p in ((10133, -.4), (10141, .4), (10153, -.6), (10163, .6), (10187, -.4), (10197, .4))], *[(f, "volley", -24, p, "arrows from the big ship [P]") for f, p in ((10147, 0), (10175, .1), (10207, 0))],
    *[(f + 30, "rocks", -14, p, "stone hits a galley, a second after its release [P]") for f, p in ((10143, -.2), (10167, -.3), (10192, -.2), (10199, .2))],
    (10298, "wade", -6, .1, "horse pushes through the water, one push a stride [P]"), (10338, "wade", -6, .15, ""), (10533, "seal", -18, .1, "seal breaks [P]"),
    # s32 s33
    (10640, "drum", -8, -.1, "far drummers"), (10676, "drum", -9, .1, ""), (10968, "stamp", -7, -.3, "ROUTE DISPUTED [P]"),
    # s34 s36
    (11285, "cannon_mid", 10, .4, "the gunners were waiting [P]"), (11300, "hullbreak", 0, 0, "ball strikes the lead boat, under the voice [P]"), (11352, "sink", -9, 0, "the halves slide under, gone about 11367 [P]"),
    (11884, "rope", -15, -.1, "line runs [P]"), (11890, "sailup", -8, -.1, "sultan's flag goes up [P]"),
    # s40 s42
    (13077, "ignite", -1, .2, "the gallery burns [P]"), (13764, "icon", -3, 0, "icon hits the ground [P]"), (13780, "thud", -8, .05, "and falls flat [P]"),
    # s45 (the light runs along the line from 14918 to 15023 [P])
    (14874, "ignite", -12, 0, "one torch"), (14918, "ignite", -10, -.2, "the line lights"), (14950, "ignite", -9, .4, ""), (14985, "ignite", -8, -.5, ""),
    # s46 s47
    (15058, "roar", -5, 0, "first wave"), (15240, "rocks", -9, .3, "stones thrown [P]"), (15212, "ladder", -4, -.3, "ladders up [P]"), (15232, "ladder", -6, .3, ""),
    (15410, "roar", -5, .2, "second wave"), (15585, "rocks", -1, -.2, "stones come down [P]"), (15603, "rocks", -1, .3, ""), (15627, "rocks", -2, -.1, ""), (15650, "rocks", -4, 0, "wall holds"),
    # s48: flash 15848, just as the last sound of "stockade" dies (gone at +60 ms); the blast is heard two frames later, as from some 23 m
    (15850, "cannon_big", 11, 0, "great gun [P]"), (15870, "roar", 0, 0, "Janissaries out of the smoke [P]"),
    # s49 s51 s52
    (16242, "wound", 2, 0, "Giustiniani goes down [P]"), (16268, "fall", -2, 0, "he is on the ground [P]"), (16899, "gate", -4, .1, "gate opens [P]"), (17190, "postern", -10, .4, "little gate moves in the wind"), (17307, "stamp", -1, 0, "ONE SOURCE [P]"),
    # s53
    (17574, "roar", -4, -.2, "everyone in [P]"), (17664, "roar", -1, .2, ""),
    # s55 s57
    (18030, "steps", -20, -.2, "two soldiers walk past [P]"), *[(f, "axe", g, p, "axes [P]") for f, g, p in ((18525, 0, -.1), (18536, 0, .1), (18544, 1, -.1), (18558, 3, 0))], (19190, "hooves", -8, 0, "one rider [P]"),
    # s61 (galleys at rest)
]


# ================================================================== helpers
def db(x): return 10 ** (x / 20)
def rms(x): return float(np.sqrt(np.mean(np.square(x, dtype=np.float64))) + 1e-12)
def filt(x, lo=None, hi=None, order=2):
    if lo: x = signal.sosfilt(signal.butter(order, lo, "high", fs=SR, output="sos"), x, axis=0)
    if hi: x = signal.sosfilt(signal.butter(order, hi, "low", fs=SR, output="sos"), x, axis=0)
    return x
def fades(x, a=.004, b=.02):
    x = np.array(x, dtype=np.float32); na, nb = min(len(x) // 2, int(a * SR)), min(len(x) // 2, int(b * SR))
    ra, rb = np.sin(np.linspace(0, np.pi / 2, na)) ** 2, np.cos(np.linspace(0, np.pi / 2, nb)) ** 2
    if x.ndim > 1: ra, rb = ra[:, None], rb[:, None]
    if na: x[:na] *= ra
    if nb: x[-nb:] *= rb
    return x
def speed(x, r):  # r < 1: slower and lower
    if r > 1: x = filt(x, hi=min(20000, 20000 / r))
    return np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x)
def put(buf, x, i):
    if i < 0: x, i = x[-i:], 0
    n = min(len(x), len(buf) - i)
    if n > 0: buf[i:i + n] += x[:n]
def layer(*parts):  # (clip, gain, delay s) -> one mono clip, each part first set to equal loudest-300ms level
    n = max(int(d * SR) + len(c) for c, g, d in parts); o = np.zeros(n)
    for c, g, d in parts: put(o, unit(c) * g, int(d * SR))
    return o
def unit(x):
    m = x if x.ndim == 1 else x.mean(1); w = int(.3 * SR)
    if len(m) <= w: return x / (np.sqrt(np.sum(m ** 2) / w) + 1e-9)
    return x / (np.sqrt(np.max(ndimage.uniform_filter1d(m.astype(float) ** 2, w))) + 1e-9)
def noise(rng, s): return rng.standard_normal(int(s * SR))
def tt(s): return np.arange(int(s * SR)) / SR
def reverb(x, rng, secs, wet, lp=5000, pre=.02):
    n = int(secs * SR); t = np.arange(n) / SR; out = []
    for _ in range(2):
        ir = filt(rng.standard_normal(n) * np.exp(-6.9 * t / secs), 90, lp); ir /= np.sqrt(np.sum(ir ** 2))
        y = np.zeros(len(x) + n + int(pre * SR)); y[:len(x)] = x; w = signal.fftconvolve(x, ir) * wet; put(y, w, int(pre * SR)); out.append(y)
    return np.column_stack(out)

_cache = {}
def raw(name):
    if name not in _cache:
        if name.startswith("src/"): p = EP / "audio/sfx_src" / name[4:]
        elif name[0] == "k" and name[1] == "/": p = SFX_DIR / "kenney_rpg" / (name[2:] + ".ogg")
        elif name[:3] == "v2/": p = SFX_DIR / "cc0_sfx_100_v2" / f"sfx100v2_{name[3:]}.ogg"
        else: p = SFX_DIR / "cc0_sfx_100" / (name + ".ogg")
        USED.add(name); x = load_audio_stereo(p).mean(1)
        _cache[name] = fades(filt(x, 25), .001, min(.05, len(x) / SR / 4))
    return _cache[name]
USED = set()


# ================================================================== one-shot effects (mono or stereo, any scale)
def cannon(rng, size, dist):
    """Deep blast: real recordings + pressure sweep + powder crack, then echoes off the walls, each later and darker."""
    t = tt(2.6); f = (34 + 70 * np.exp(-t * 9)) / size ** .3
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.4)
    body = filt(noise(rng, 2.6), 60, 420) * np.exp(-t * 3.2); crack = filt(noise(rng, .35), 500, 4200) * np.exp(-tt(.35) * 18)
    x = layer((sub, .75, 0), (raw("src/cannon_fire.ogg"), .7, 0), (speed(raw("src/bangs/cannon_02.ogg"), .62), .75, 0),
              (speed(raw("src/bangs/bang_03.ogg"), .7), .6, .01), (body, .8, 0), (crack, .42 * (1 - dist), 0))
    if dist: x = filt(x, 45, 2600 * (1 - dist) + 260)
    out = np.zeros(int((5.0 if size > 1 else 4.0) * SR)); put(out, x, 0); e = filt(x, 50, 900)
    for d, g, hi in ((.42, .34, 1100), (.95, .22, 700), (1.7, .13, 480), (2.6, .07, 330)): put(out, filt(e, hi=hi) * g, int((d + rng.uniform(-.05, .05)) * SR))
    return fades(reverb(np.tanh(unit(out) * .55), rng, 3.2, .35 + .3 * dist, 1500, .06), .001, 1.2)
def debris(rng, secs, n, lo=.55, hi=1.1):
    o = np.zeros(int((secs + .8) * SR))
    for _ in range(n):
        d = min(secs, rng.exponential(secs / 3)); c = speed(raw(f"v2/stones_0{rng.integers(1, 4)}"), rng.uniform(lo, hi))
        put(o, c * rng.uniform(.2, 1) * np.exp(-d * 1.2), int(d * SR))
    return o
def creak(rng, secs=1.7, base=70):
    """Stick-slip: a jittered pulse train through wooden resonances, over real creaks played slower."""
    n = int(secs * SR); t = np.arange(n) / SR; bend = base * (1 + .5 * np.sin(2 * np.pi * t / secs * rng.uniform(.4, .8)) + .06 * filt(rng.standard_normal(n), hi=9) * 40)
    ph = np.cumsum(np.maximum(18, bend)) / SR; imp = np.zeros(n); k = np.where(np.diff(np.floor(ph)) > 0)[0]; imp[k] = rng.uniform(.4, 1, len(k)); y = np.zeros(n)
    for f0, q, g in ((240, 9, 1), (415, 12, .8), (760, 14, .55), (1240, 16, .35), (2100, 14, .15)):
        b, a = signal.iirpeak(f0 * rng.uniform(.9, 1.1), q, fs=SR); y += g * signal.lfilter(b, a, imp)
    y *= np.sin(np.pi * np.clip(t / secs, 0, 1)) ** .7
    tc = raw("src/tree_creak.flac"); i = int(rng.uniform(.2, 3.2) * SR)
    return layer((y, .8, 0), (speed(raw(f"k/creak{rng.integers(1, 4)}"), rng.uniform(.36, .55)), .55, .1), (fades(speed(filt(tc[i:i + int(1.6 * SR)], 120), .7), .08, .3), .6, .05))
def splash(rng, big):
    t = tt(2.8); w = filt(noise(rng, 2.8), 250, 5200) * np.minimum(1, t / .05) * np.exp(-t * 2.3); low = filt(noise(rng, 2.8), 45, 220) * np.minimum(1, t / .04) * np.exp(-t * 3)
    return layer((speed(raw("splash_01"), .45), .8, 0), (speed(raw("splash_02"), .6), .6, .12), (w, .7 * big, .02), (low, .9 * big, 0), (speed(raw("src/wave_1.flac"), .8), .6, .1))
def drum(rng):
    t = tt(.9); d = np.sin(2 * np.pi * np.cumsum(58 + 60 * np.exp(-t * 22)) / SR) * np.exp(-t * 5.5) + .4 * np.sin(2 * np.pi * 122 * t) * np.exp(-t * 10)
    return layer((d, 1, 0), (raw("v2/wood_hit_01"), .45, 0), (filt(noise(rng, .06), 400, 2500) * np.exp(-tt(.06) * 70), .2, 0))
def crowd(rng, secs, lo, hi, voices=5):
    """Many offset, slowed copies of one CC0 shouting crowd, so that no word can be made out."""
    src = raw("src/crowd_shouting.ogg"); n = int(secs * SR); o = np.zeros(n)
    for k in range(voices): o += loop(speed(src[::-1] if k % 3 == 2 else src, .62 + .09 * k), n, rng)
    return filt(o, lo, hi)
def scratch(rng, secs, rate=4.2):
    n = int(secs * SR); o = np.zeros(n); t = .02
    while t < secs - .3:
        d = rng.uniform(.07, .24); m = int(d * SR); e = np.sin(np.pi * np.linspace(0, 1, m)) ** .6 * (1 + .5 * np.sin(2 * np.pi * rng.uniform(35, 70) * np.arange(m) / SR))
        put(o, filt(rng.standard_normal(m), rng.uniform(1500, 2600), rng.uniform(5000, 7500)) * e * rng.uniform(.4, 1), int(t * SR))
        t += d + (rng.uniform(.25, .5) if rng.random() < .16 else rng.uniform(.01, 2 / rate / 4))
    return o
def fire(rng, secs, density):
    n = int(secs * SR); o = filt(rng.standard_normal(n), 60, 380) * .35 * (1 + .5 * filt(rng.standard_normal(n), hi=3) * 60)
    return filt(o, 50, 900) / (rms(o) + 1e-9)
def loop(src, n, rng, xf=.35):
    x = int(min(xf, len(src) / SR / 4) * SR); o = np.zeros(n + x); i = -int(rng.uniform(0, .8) * (len(src) - 2 * x)); c = np.array(src, dtype=float)
    r = np.sin(np.linspace(0, np.pi / 2, x)); c[:x] *= r; c[-x:] *= r[::-1]
    while i < n: put(o, c, i) if i + len(c) > 0 else None; i += len(c) - x
    return o[:n]

SOFT = dict(paper=2500, coins=2500, push=2000, fuse=2500, seal=2500, chain=1200, hammer=2000, ladder=2000, volley=2200, rocks=2500, work=900, tunnel=1200, arrows=1800, hail=2000, army=1200, sailup=2500, sink=1500)  # gentle top per kind
def fx(kind, rng):
    w = lambda n, a=.8, b=1.1: speed(raw(n), rng.uniform(a, b))
    if kind == "cannon_big": return cannon(rng, 1.8, 0)
    if kind == "cannon_mid": return cannon(rng, 1.0, .1)
    if kind == "cannon_far": return cannon(rng, 1.3, .72)
    if kind == "drum": return reverb(drum(rng), rng, .9, .25, 1800)
    if kind == "creak": return reverb(creak(rng), rng, .7, .15)
    if kind == "rope": return filt(speed(raw("k/cloth1"), .6), hi=2000)
    if kind == "sailup": return layer((speed(raw("k/cloth1"), .6), .9, 0), (speed(raw("k/cloth3"), .7), .9, .35), (w("v2/air_01", .5, .6), .25, .1), (speed(raw("k/cloth2"), .6), .7, .7))
    if kind == "chain": return reverb(layer(*[(filt(w(m, .45, .7), 120, 3200), rng.uniform(.4, 1), rng.uniform(0, .5)) for m in ("metal_06", "metal_08", "metal_12", "v2/metal_hit_01")]), rng, 1.0, .2, 2500)
    if kind == "launch": return reverb(layer((splash(rng, 1.3), 1, 0), (raw("v2/wood_hit_01"), .6, 0)), rng, 1.4, .2)
    if kind == "plan": return filt(raw("paper_02"), hi=1500)
    if kind == "paper": return layer((speed(raw(f"k/bookFlip{rng.integers(1, 4)}"), .85), 1, 0), (raw("paper_02"), .5, .05))
    if kind == "push": return layer((fades(filt(noise(rng, 1.3), 180, 1400), .25, .4), .7, 0), (raw("k/handleCoins"), .5, .25), (raw("k/handleCoins2"), .4, .9))
    if kind == "steps": return reverb(layer(*[(speed(raw(f"k/footstep0{k % 10}"), .75), rng.uniform(.5, 1), .55 * k + rng.uniform(-.04, .04)) for k in range(8)]), rng, .8, .15)
    if kind == "tally": return filt(raw("k/bookPlace1"), hi=1500)
    if kind == "coins": return layer((raw("k/handleCoins"), 1, 0), (raw("k/handleCoins2"), .6, .7))
    if kind == "roll":
        t = tt(2.6); r = filt(noise(rng, 2.6), 45, 260) * (1.05 - t / 2.7) * (1 + .7 * np.sin(2 * np.pi * np.cumsum(5.5 - 1.8 * t) / SR)) * np.minimum(1, t / .3)
        return fades(layer((r, 1, 0), (debris(rng, 2.0, 14, .4, .7), .25, 0)), .2, .1)
    if kind == "thud": return layer((speed(raw("slam_02"), .6), 1, 0), (speed(raw("k/dropLeather"), .7), .5, .01), (filt(noise(rng, .5), 60, 700) * np.exp(-tt(.5) * 9), .5, .02), (debris(rng, .5, 6, .5, .7), .12, .08))
    if kind == "crack":  # sharp stone crack first, then the fall of rubble
        t = tt(.3); c = filt(noise(rng, .3), 900, 7000) * np.exp(-t * 34); low = filt(noise(rng, .8), 45, 260) * np.exp(-tt(.8) * 7)
        return reverb(layer((c, .8, 0), (low, .8, 0), (speed(raw("slam_04"), .8), .7, 0), (fades(raw("src/cannon_hit_wall.ogg"), .001, .3), .9, 0), (debris(rng, 2.2, 40), .6, .06), (debris(rng, 1.6, 10, .3, .5), .5, .12)), rng, 1.6, .22, 3000)
    if kind == "earth":  # dull, no ring
        t = tt(1.2); low = np.sin(2 * np.pi * np.cumsum(44 + 50 * np.exp(-t * 18)) / SR) * np.exp(-t * 7); return layer((low, .9, 0), (filt(noise(rng, 1.2), 50, 480) * np.exp(-t * 8), .8, 0), (speed(raw("slam_02"), .5), .7, 0), (filt(debris(rng, 1.2, 26, .35, .6), hi=1400), .3, .08))
    if kind == "volley": return fades(filt(synth_arrow_volley(1.4, rng), 200, 5000), .05, .4)
    if kind == "wade": w = filt(splash(rng, 1.0), 60, 1500); t = np.arange(len(w)) / SR; return fades(w * np.minimum(1, t / .22), .01, .8)
    if kind == "fall": return reverb(layer((speed(raw("k/dropLeather"), .55), 1, 0), (speed(raw("slam_02"), .7), .6, 0), (filt(speed(raw("metal_08"), .6), hi=2500), .35, .03), (speed(raw("k/cloth2"), .7), .3, .1)), rng, .9, .2, 2000)
    if kind == "icon": return layer((raw("v2/wood_hit_02"), 1, 0), (speed(raw("wooden_01"), .7), .4, 0), (speed(raw("k/dropLeather"), .7), .6, .02))
    if kind == "fuse": t = tt(1.05); return fades(filt(noise(rng, 1.05), 2200, 8500) * (.5 + .5 * t) * (1 + .6 * (rng.random(len(t)) > .995)), .15, .03)
    if kind == "hammer": return reverb(layer((raw("k/chop"), .5, 0), (raw(f"v2/wood_hit_0{rng.integers(2, 4)}"), 1, 0)), rng, .6, .2)
    if kind == "stamp": return reverb(layer((raw("slam_02"), 1, 0), (raw("k/bookPlace1"), .8, 0), (raw("door_close_03"), .5, .005)), rng, .5, .18)
    if kind == "stone": return reverb(layer((raw("src/cannon_hit_wall.ogg"), 1, 0), (speed(raw("slam_04"), .6), .6, 0), (debris(rng, 1.9, 34), .75, .03), (debris(rng, 1.5, 9, .3, .5), .6, .1)), rng, 1.6, .25, 2500)
    if kind == "rocks": return layer((debris(rng, 1.1, 16, .35, .7), 1, 0), (speed(raw("hit_03"), .6), .5, .1), (speed(raw("v2/hit_02"), .7), .6, .22), (speed(raw("v2/hit_01"), .7), .5, .5))
    if kind == "ram": return reverb(layer((raw("v2/wood_hit_01"), 1, 0), (speed(raw("k/doorClose_4"), .6), .8, .02), (creak(rng, 1.2, 60), .5, .08), (splash(rng, .5), .4, .1)), rng, 1.0, .2)
    if kind == "hullbreak": return reverb(layer((fades(raw("src/cannon_hit_ship.ogg")[:int(3 * SR)], .002, 1.2), 1, 0), (splash(rng, 1.0), .5, .2)), rng, 1.6, .22)
    if kind == "sink":
        t = tt(3); b = np.zeros(len(t))
        for _ in range(46): put(b, speed(raw("plop_01"), rng.uniform(.3, .8)) * rng.uniform(.2, 1), int(rng.uniform(0, 2.5) * SR))
        return fades(layer((splash(rng, .8), 1, 0), (filt(b, 60, 900), .7, .2)), .02, 1)
    if kind == "horse_sea": return layer(*[(speed(raw("v2/footstep_wet_0%d" % (k % 3 + 1)), .55), .6, .19 * k + rng.uniform(-.03, .03)) for k in range(7)], (splash(rng, .7), .8, .3), (splash(rng, .5), .6, 1.0))
    if kind == "seal": return layer((raw("k/chop"), .5, 0), (raw("paper_02"), .9, .05), (raw("k/bookFlip2"), .6, .45))
    if kind == "ladder": return layer((speed(raw("wooden_01"), .55), .5, 0), (raw("v2/wood_hit_02"), .9, .03), (speed(raw("v2/wood_02"), .7), .6, .2), (raw("v2/wood_hit_03"), .5, .31))
    if kind == "roar":
        t = tt(3.4); return fades(reverb(crowd(rng, 3.4, 180, 2600) * np.minimum(1, t / .5) * np.exp(-np.maximum(0, t - 1.1) * 1.1), rng, 1.6, .35, 2200), .15, 1.2)
    if kind == "wound": return reverb(layer((speed(raw("v2/hit_02"), .75), 1, 0), (raw("k/knifeSlice2"), .22, 0), (speed(raw("metal_08"), .7), .4, .02)), rng, 1.8, .4, 1800)
    if kind == "gate": return reverb(layer((speed(raw("k/doorClose_4"), .5), 1, 0), (speed(raw("slam_02"), .6), .6, .05)), rng, 1.3, .3, 1500)
    if kind == "postern": return reverb(filt(speed(raw("v2/wood_hit_02"), .6), hi=900), rng, 1.0, .25, 1200)
    if kind == "axe": return reverb(layer((raw("k/chop"), .7, 0), (raw("v2/wood_hit_01"), 1, 0), (speed(raw("v2/wood_03"), .7), .5, .03), (raw("slam_02"), .5, 0)), rng, 2.4, .45, 2200)
    if kind == "ignite": t = tt(1.8); return fades(layer((filt(noise(rng, 1.8), 70, 1500) * np.minimum(1, t / .18) * np.exp(-np.maximum(0, t - .2) * 3), 1, 0), (fire(rng, 1.8, 40), .5, .1)), .02, .5)
    if kind == "hooves": return reverb(fades(filt(speed(raw("src/horse_trot.ogg"), .72), 55, 2500)[:int(5.6 * SR)], .5, 1.8), rng, .8, .15)
    raise KeyError(kind)


# ================================================================== ambience beds (stereo, unit RMS)
def pair(f, *a): return np.column_stack([f(*a), f(*a)])
def amb(kind, n, rng):
    s = n / SR; L = lambda name, **k: loop(raw(name), n, rng, 1.0); t = np.arange(n) / SR
    N = lambda x: x / rms(x)
    slow = lambda f, d: 1 + d * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28))
    def grains(rate, make, lo=.3, hi=1):
        o = np.zeros((n, 2)); k = 0.0
        while (k := k + rng.exponential(1 / rate)) < s - .1:
            c = make(); p = rng.uniform(.15, .85); put(o, np.column_stack([c * np.sqrt(1 - p), c * np.sqrt(p)]) * rng.uniform(lo, hi), int(k * SR))
        return o
    if kind in ("wind", "fog", "sail"):
        w = pair(lambda: N(filt(L("src/wind_real.wav"), 90, 1400)) * .5 + N(filt(L("src/wind1.wav"), 100, 2200)) * .8 + N(filt(L("src/storm_arwen.mp3"), 70, 900)) * .5) * slow(.11, .35)[:, None]
        if kind == "fog": w = filt(w, 60, 420)
        if kind == "sail": w = N(w) + N(grains(1.6, lambda: speed(raw(f"k/cloth{rng.integers(1, 4)}"), .55))) * .5
        return w
    if kind == "water": return pair(lambda: N(filt(L("src/river_waves.mp3")[:n], 110, 3800)) + N(filt(L("v2/loop_water_02"), 100, 3500)) * .5) * slow(.17, .25)[:, None]
    if kind == "flood": return pair(lambda: N(filt(speed(L("src/river_waves.mp3"), .999), 80, 5000))[:n - 100])
    if kind == "haul":
        r = pair(lambda: N(filt(rng.standard_normal(n), 60, 340)) * (1 + .4 * np.sin(2 * np.pi * t / 1.6 - .5)))
        return r * .6 + N(pair(lambda: crowd(rng, s, 150, 900, 4)[:n])) * .7
    if kind == "carts": return amb("haul", n, rng) + N(grains(3.2, lambda: speed(raw(f"k/footstep0{rng.integers(0, 10)}"), rng.uniform(.4, .55)))) * .7
    if kind in ("torch", "torches"): return pair(lambda: N(fire(rng, s + .01, 14 if kind == "torch" else 45)[:n]))
    if kind == "forge": return pair(lambda: N(filt(rng.standard_normal(n), 45, 210)) * slow(.23, .3) + .35 * N(fire(rng, s + .01, 6)[:n]))
    if kind == "army": return N(pair(lambda: crowd(rng, s, 150, 900, 4)[:n])) * .7 + N(grains(11, lambda: speed(raw(f"k/footstep0{rng.integers(0, 10)}"), rng.uniform(.45, .7)))) * .8 + N(grains(1.2, lambda: filt(raw(f"v2/metal_0{rng.integers(1, 7)}"), hi=2500))) * .2
    if kind == "camp":
        o = N(pair(lambda: crowd(rng, s, 150, 1100, 5)[:n])); d = np.zeros((n, 2))
        for k, b in enumerate(np.arange(.2, s - .5, .42)): put(d, np.repeat(drum(rng)[:, None], 2, 1) * (1 if k % 4 == 0 else .5), int(b * SR))
        return o + N(filt(d, hi=700)) * .8
    if kind == "city": return N(pair(lambda: crowd(rng, s, 220, 1300, 3)[:n]))
    if kind == "work": return N(grains(3.0, lambda: speed(raw(f"v2/stones_0{rng.integers(1, 4)}"), rng.uniform(.35, .6)))) * .6 + N(grains(1.3, lambda: speed(raw(f"v2/wood_hit_0{rng.integers(1, 4)}"), rng.uniform(.7, 1)))) * .6 + N(pair(lambda: crowd(rng, s, 180, 800, 3)[:n])) * .35
    if kind == "hail": return N(grains(150, lambda: hailstone(rng))) + .5 * N(amb("wind", n, rng))
    if kind == "tunnel":
        dr = N(reverb_bed(grains(.9, lambda: speed(raw("plop_01"), rng.uniform(.9, 1.7))), rng, 1.6, .9, 3500)); pk = np.zeros((n, 2)); k = .5
        while k < s - 1:
            for j in range(int(rng.integers(3, 6))):
                c = layer((speed(raw(f"v2/stones_0{rng.integers(1, 4)}"), .7), 1, .004), (speed(raw("hit_04"), .7), .5, 0)); put(pk, np.column_stack([c * .8, c * .5]) * rng.uniform(.6, 1), int(k * SR)); k += rng.uniform(.62, .78)
            k += rng.uniform(.6, 1.4)
        return dr * .6 + N(reverb_bed(filt(pk, 90, 3000), rng, 1.1, .8, 2000)) * .9 + pair(lambda: N(filt(rng.standard_normal(n), 40, 160))) * .35
    if kind == "seafight": return N(pair(lambda: crowd(rng, s, 200, 1800, 5)[:n])) * .8 + amb("haul", n, rng) * .5 + clash(grains, rng, 1.1) * .4 + N(grains(1.6, lambda: speed(raw(f"splash_0{rng.integers(1, 3)}"), rng.uniform(.4, .7)))) * .6
    if kind == "assault":
        ar = np.zeros((n, 2))
        for k in np.arange(.8, max(1, s - 2.5), 6.5): put(ar, np.column_stack([synth_arrow_volley(1.8, rng)] * 2), int((k + rng.uniform(-.6, .6)) * SR))
        return N(pair(lambda: crowd(rng, s, 170, 2300, 6)[:n])) + clash(grains, rng, 3.4) * .6 + N(grains(8, lambda: speed(raw(f"k/footstep0{rng.integers(0, 10)}"), rng.uniform(.5, .7)))) * .4 + N(ar) * .25
    if kind == "arrows":
        def hit(): m = int(.3 * SR); w = filt(rng.standard_normal(m), 900, 4200) * np.linspace(0, 1, m) ** 3; o = np.zeros(int(.55 * SR)); put(o, w * .5, 0); put(o, speed(raw("v2/wood_hit_02"), 1.3)[:int(.2 * SR)] * .8, m); return o
        return grains(2.4, hit)
    if kind == "battle_far": return filt(amb("assault", n, rng), 80, 650)
    raise KeyError(kind)
def hailstone(rng): m = int(rng.uniform(.003, .012) * SR); return filt(rng.standard_normal(m) * np.exp(-np.linspace(0, 6, m)), 900, 7000) * rng.exponential(.6)
def clash(grains, rng, rate):
    bank = ["metal_02", "metal_05", "metal_11", "v2/metal_01", "v2/metal_02", "v2/metal_04", "v2/metal_05", "v2/metal_hit_01", "hit_01", "v2/wood_hit_02", "v2/wood_hit_03", "v2/hit_01"]
    x = grains(rate, lambda: unit(filt(speed(raw(bank[rng.integers(len(bank))]), rng.uniform(.75, 1.05)), 150, 4800))); return x / rms(x)
def reverb_bed(x, rng, secs, wet, lp):
    m = reverb(x.mean(1), rng, secs, wet, lp)[:len(x)]; return .5 * x + m


# ================================================================== measurement
def k_weight(x):
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]
    b2, a2 = [1, -2, 1], [1, -1.99004745483398, .99007225036621]
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=0), axis=0)
def lufs(x):
    p = np.square(k_weight(x)).sum(1); c = np.concatenate([[0], np.cumsum(p)]); w, h = int(.4 * SR), int(.1 * SR); i = np.arange(0, len(p) - w, h); z = (c[i + w] - c[i]) / w
    l = -.691 + 10 * np.log10(z + 1e-15); z1 = z[l > -70]; g = -.691 + 10 * np.log10(z1.mean()) - 10; return -.691 + 10 * np.log10(z[(l > -70) & (l > g)].mean())
def limit(x, ceil):
    """True-peak limiter: 4x oversampled peaks, 3 ms look-ahead, smooth gain."""
    pk = np.abs(x).max(1); q = 2048; nb = len(x) // q; hot = np.append(pk[:nb * q].reshape(nb, q).max(1) > ceil * .7, True)  # oversample only the loud blocks
    for i, j in intervals(hot):
        i, j = i * q, min(j * q, len(x)); a, b = max(0, i - 256), min(len(x), j + 256)
        up = np.abs(signal.resample_poly(x[a:b], 4, 1, axis=0)).max(1).reshape(-1, 4).max(1); pk[i:j] = up[i - a:j - a]
    need = np.minimum(1, ceil / np.maximum(pk, 1e-9)); w = int(.006 * SR) | 1
    g = ndimage.minimum_filter1d(need, 2 * w + 1); g = ndimage.uniform_filter1d(g, w); g = ndimage.uniform_filter1d(g, w)
    r = ndimage.minimum_filter1d(g, int(.05 * SR)); r = np.minimum(g, ndimage.uniform_filter1d(r, int(.05 * SR)) + (1 - ndimage.uniform_filter1d(r, int(.05 * SR))) * .35)
    return x * r[:, None].astype(np.float32), r
def intervals(mask):
    d = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]])); return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))


def main():
    T0 = time.time(); log = lambda *a: print(f"[{time.time() - T0:5.0f}s]", *a, flush=True)
    tl = json.loads((EP / "audio/timeline.json").read_text(encoding="utf-8")); shots = json.loads((EP / "shots_raw.json").read_text(encoding="utf-8"))
    voice, sr = sf.read(str(EP / "audio/voice.wav"), dtype="float32"); assert sr == SR; n = len(voice); frame = SR // FPS
    # --- speech activity (10 ms steps): pauses under 0.2 s belong to the phrase
    H = SR // 100; vm = voice.mean(1); nc = n // H; lev = np.sqrt((vm[:nc * H].reshape(nc, H) ** 2).mean(1)); act = lev > db(-42)
    for a, b in intervals(~act):
        if b - a < 20: act[a:b] = True
    for a, b in intervals(act):
        if b - a < 5: act[a:b] = False
    V = rms(vm[:nc * H][np.repeat(act, H)]); log(f"voice {n / SR:.3f}s, speaking level {20 * np.log10(V):.1f} dBFS, talking {act.mean() * 100:.0f}% of the time")
    # --- the recorded quotes stop with their hall still ringing: let each one ring out
    tails = np.zeros_like(voice); wet = {"mehmed": .24, "sphrantzes": .22, "sailor": .12, "constantine": .34}
    for q in tl["quotes"]:
        rng = np.random.default_rng(int(q["start_s"] * 1000)); e = int(q["end_s"] * SR); a = e - int(1.2 * SR); m = int(.95 * SR); t = np.arange(m) / SR
        for c, k in ((0, 4.8), (1, 4.5)):
            ir = rng.standard_normal(m) * np.exp(-t * k); ir *= wet[q["key"]] / np.sqrt(np.sum(ir ** 2)); y = signal.fftconvolve(vm[a:e], ir)[e - a:]
            y[:96] *= np.linspace(0, 1, 96); y[-2400:] *= np.linspace(1, 0, 2400); tails[e:e + len(y), c] += y[:max(0, n - e)].astype(np.float32)
    voice += tails

    # --- duck curve in dB above the under-speech level, from the length of each pause
    lift = np.zeros(nc); para = {round(p["start_s"], 2) for s in shots for p in s["paras"]}
    for a, b in intervals(~act):
        g = (b - a) / 100; new_para = any(abs(b / 100 - p) < .12 for p in para)
        up = 15.0 if a > nc - 1700 else 8.0 if g > 1.1 else 5.0 if new_para else 2.0
        lift[a + 14:max(a + 14, b - 14)] = up
    k = np.hanning(27); k /= k.sum(); lift = np.convolve(lift, k, "same"); lift[act & (lift < 1.0)] *= .5
    end_i = int(tl["speech_end_s"] * 100); ramp = np.clip((np.arange(nc) - end_i) / 160, 0, 1); lift = np.where(np.arange(nc) > end_i, 15 * np.sin(ramp * np.pi / 2) ** 2, lift)
    up = lambda c: np.interp(np.arange(n), np.arange(nc) * H + H / 2, c).astype(np.float32)

    # --- music
    music = np.zeros((n, 2), np.float32); report = []
    pool = ThreadPoolExecutor(2); names = list(dict.fromkeys(m[2] for m in MUSIC)); decoded = dict(zip(names, pool.map(lambda q: load_audio_stereo(MUSIC_DIR / (q + ".mp3")).astype(np.float32), names)))
    for a, b, name, off, level, fi, fo, why in MUSIC:
        src = decoded[name]; m = src.mean(1); i0, i1 = a * frame, min(n, b * frame); L = i1 - i0
        if off == "END":  # last audible sample of the track lands 0.5 s before the end of the film
            last = np.where(ndimage.uniform_filter1d(np.abs(m), 4800) > db(-52))[0][-1]; o = last - (L - SR // 2); src = np.vstack([src[:last + 1], np.zeros((SR, 2), np.float32)])
        else:
            o = int(off * SR)
            if fi <= .6 and o > SR:  # hard entries start just before a strong beat
                e = np.sqrt(ndimage.uniform_filter1d(m[o - SR:o + SR] ** 2, 960)); d = e[1440:] - e[:-1440]; o = o - SR + int(np.argmax(d)) + 480
        assert o >= 0 and o + L <= len(src) + 10, (name, o / SR, L / SR, len(src) / SR); seg = src[o:o + L].copy()
        q = L // H; r = np.sqrt(ndimage.uniform_filter1d((seg.mean(1)[:q * H].reshape(q, H) ** 2).mean(1), 700, mode="nearest")); r = np.maximum(r, r.max() * .12)  # ride slow swings by 70%
        seg *= np.interp(np.arange(L), np.arange(q) * H, (np.median(r) / r) ** (.7 if off != "END" else .25)).astype(np.float32)[:, None]; seg *= V / rms(seg.mean(1)) * db(level + 1.5)
        put(music, fades(seg, max(fi, .01), max(fo, .01)), i0); report.append({"track": name, "in_s": round(a / FPS, 1), "out_s": round(b / FPS, 1), "from_s": round(o / SR, 1), "why": why})
    b, a = signal.iirpeak(2300, .9, fs=SR); dip = 1 - db(-4.5); music -= (signal.lfilter(b, a, music, axis=0) * dip).astype(np.float32)  # room for consonants
    lc = up(lift); music *= (10 ** (lc / 20))[:, None]; del decoded; log("music", len(MUSIC), "cues")

    # --- ambience: rises half as much as music in pauses. A very low air tone runs throughout.
    bed = np.zeros((n, 2), np.float32); rng = np.random.default_rng(1453)
    for i in range(0, n, SR * 60):
        m = min(SR * 60, n - i); bed[i:i + m] += (filt(rng.standard_normal((m, 2)), 80, 1200) * db(-66) * 3).astype(np.float32)
    def one(row):
        a, b, kind, level, fd, note = row; x = filt(np.nan_to_num(amb(kind, (min(b, 21551) - a) * frame, np.random.default_rng([a, b, len(kind)]))), 40, SOFT.get(kind)); return a, fades(x / rms(x.mean(1)) * V * db(level), fd, fd)
    for a, x in pool.map(one, BEDS): put(bed, x, a * frame)
    bed *= (10 ** (lc * .5 / 20))[:, None]; f = int(6 * SR); bed[-f:] *= np.linspace(1, .15, f)[:, None]; bed[-SR // 5:] *= np.linspace(1, 0, SR // 5)[:, None]; log("ambience", len(BEDS), "beds")

    # --- events
    ev = np.zeros((n, 2), np.float32)
    for f0, kind, level, pan, note in EVENTS:
        x = unit(filt(fx(kind, np.random.default_rng([f0, len(kind)])), hi=SOFT.get(kind))) * V * db(level); x = fades(x if x.ndim > 1 else np.column_stack([x, x]), .001, .05); x *= np.sqrt([1 - pan, 1 + pan])
        if f0 in BLASTS: x = np.tanh(x / (V * db(13))) * V * db(13)  # round the peaks here, so that the limiter has little left to do
        put(ev, x.astype(np.float32), f0 * frame)
    log("events", len(EVENTS));
    # --- big events push the music down briefly
    es = np.sqrt((ev.mean(1)[:nc * H].reshape(nc, H) ** 2).mean(1)); push = np.clip(20 * np.log10(ndimage.maximum_filter1d(es, 25) / V + 1e-9) + 8, 0, 9); music *= (10 ** (-up(ndimage.uniform_filter1d(push, 21)) / 20))[:, None]

    # --- hold the whole bed under the words
    tot = music + bed + ev; W = 20; P = lambda x: (x[:nc * H].astype(np.float32).reshape(nc, H, -1) ** 2).mean((1, 2))
    vp = P(voice) * act; vs = np.sqrt(ndimage.uniform_filter1d(vp, 50) / np.maximum(ndimage.uniform_filter1d(act.astype(float), 50), .02)); vs = ndimage.minimum_filter1d(np.where(act, np.clip(vs, V * db(-6), V * 1.3), V), 25)
    bs = np.sqrt(np.maximum(P(tot), ndimage.uniform_filter1d(P(tot), W))); nxt = np.full(nc, 999.0); idx = np.where(act)[0]; q = np.searchsorted(idx, np.arange(nc)); ok = q < len(idx); nxt[ok] = (idx[q[ok]] - np.arange(nc)[ok]) / 100
    blast_room = {}; capc = np.where(act, vs * db(-CAP_DB), V * db(np.minimum(8, -CAP_DB + 48 * nxt)))  # in a pause a blast may be loud, then falls 48 dB/s so it has died down by the next word
    for f0, slope in BLASTS.items():  # the hit takes the pause it lands in, then ducks under the next word
        c0 = round(f0 / FPS * 100); c1 = c0 + int(np.argmax(act[c0 + 3:])) + 3; r = slice(c0 - 1, c1); capc[r] = np.where(act[r], capc[r], np.maximum(capc[r], V * db(np.minimum(10, -CAP_DB + slope * nxt[r])))); blast_room[f0] = (c1 - c0) / 100
    g = np.minimum(1, capc / (bs + 1e-9))
    g = np.minimum(ndimage.minimum_filter1d(np.where(act, g, 1), 7), g); g = ndimage.uniform_filter1d(g, 5); held = 100 * np.mean(g[act] < .7); tot *= up(g)[:, None]
    for _ in range(2):
        pv, pb, fix = P(voice), P(tot), np.ones(nc)  # any half second still under 12 dB is turned down by exactly what is missing
        for i in range(0, nc - 50, 4):
            m = act[i:i + 50]
            if m.mean() >= .5: fix[i:i + 50] = np.minimum(fix[i:i + 50], min(1, db(10 * np.log10(pv[i:i + 50][m].mean() / (pb[i:i + 50][m].mean() + 1e-15)) - 12)))
        tot *= up(ndimage.uniform_filter1d(ndimage.minimum_filter1d(fix, 9), 9))[:, None]
    log(f"bed held back by more than 3 dB in {held:.0f}% of speech time")

    # --- master
    mix = voice + tot; gain = db(LUFS - lufs(mix))
    for _ in range(2):
        out, red = limit(mix * gain, db(TP)); e = LUFS - lufs(out)
        if abs(e) < .12: break
        gain *= db(e)
    out = np.clip(out, -.98, .98); p = EP / "audio/master.wav"; sf.write(str(p), out, SR, subtype="PCM_24"); log("master.wav written")

    # --- gates (voice and bed after the same gain and limiter)
    G = (gain * red)[:, None]; v2, b2 = voice * G, tot * G; pv, pb = P(v2), P(b2); res = {}; "--stem" in sys.argv and np.save(sys.argv[sys.argv.index("--stem") + 1], b2.astype(np.float32))
    def snr(win):
        o = []
        for i in range(0, nc - win, max(1, win // 4)):
            m = act[i:i + win]
            if m.mean() >= .5: o.append((10 * np.log10(pv[i:i + win][m].mean() / (pb[i:i + win][m].mean() + 1e-15)), i / 100))
        return sorted(o)
    s5, s2 = snr(50), snr(200); below = sum(a < 11 for a, _ in s5); wins = [(10 * np.log10(pv[i:i + 200].mean() / pb[i:i + 200].mean()), i / 100) for i in range(0, nc - 200, 200) if act[i:i + 200].mean() > .55]
    eb = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(p), "-af", "silencedetect=n=-70dB:d=1,ebur128=peak=true:framelog=verbose", "-f", "null", "-"], capture_output=True, text=True).stderr; sil = eb; eb = eb.split("Summary:")[-1]
    val = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", eb)[1])
    zero = max((b - a for a, b in intervals(np.abs(out).max(1) == 0)), default=0) / SR
    # clicks at joins: the biggest sample step within 15 ms of every cue edge, against the steps in the second around it
    joins = [(a, b) for a, b, *_ in MUSIC] + [(a, b) for a, b, *_ in BEDS]; bm = b2.mean(1); clicks = []
    for f in sorted({f for ab in joins for f in ab if 0 < f < 21540} | {round(q["end_s"] * FPS, 2) for q in tl["quotes"]}):
        c = int(f * frame); d = np.abs(np.diff(bm[c - SR // 2:c + SR // 2])); w = int(.015 * SR); near = d[SR // 2 - w:SR // 2 + w].max(); far = np.sort(np.concatenate([d[:SR // 2 - w], d[SR // 2 + w:]]))[-50]
        if near > 2 * far and near > .01: clicks.append((round(f / FPS, 2), round(float(near), 3)))
    res.update(duration_s=n / SR, samples=n, same_length=len(out) == n, speech_over_bed_min_db_500ms=round(s5[0][0], 1), at_s=s5[0][1], windows_checked=len(s5), windows_below_11db=below, five_worst=[(round(a, 1), b) for a, b in s5[:5]], median_db=round(s5[len(s5) // 2][0], 1),
               speech_over_bed_min_db_2s=round(s2[0][0], 1), lf02_method_min_db=round(min(wins)[0], 1), lf02_method_at_s=min(wins)[1], integrated_lufs=val("I"), true_peak_dbtp=val("Peak"), lra=val("LRA"), sample_peak=round(float(np.abs(out).max()), 4),
               samples_at_full_scale=int((np.abs(out) >= .98).sum()), limiter_max_reduction_db=round(-20 * np.log10(red.min()), 1), limiter_active_pct=round(100 * float(np.mean(red < .98)), 2), silences_over_1s_below_70db=sil.count("silence_start"), longest_digital_zero_s=round(zero, 3), joins_checked=len({f for ab in joins for f in ab}), clicks_at_joins=clicks, used_sfx=sorted(USED), music=report)
    loud = lambda x, f, w: max(20 * np.log10(rms(x[i:i + w]) / (V * gain) + 1e-9) for i in range(int(f * frame), int(f * frame) + int(.35 * SR), 240))
    res["blasts"] = [{"frame": f, "pause_s": blast_room[f], "loudest_100ms_vs_voice_db": round(loud(b2, f, 4800), 1), "peak_dbfs_in_mix": round(20 * np.log10(np.abs(out[f * frame:f * frame + int(.35 * SR)]).max()), 1)} for f in BLASTS]
    gate = {"speech>=11": s5[0][0] >= 11, "lufs": abs(res["integrated_lufs"] + 14) <= .3, "tp": res["true_peak_dbtp"] <= -1.5, "len": res["same_length"], "clip": res["samples_at_full_scale"] == 0, "silence": res["silences_over_1s_below_70db"] == 0 and zero < 1}
    res["gates"] = {k: bool(v) for k, v in gate.items()}; (EP / "audio/mix_report.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("music", "used_sfx")}, indent=1, default=float)); credits(); description(shots); n_cap = captions(shots); log("captions", n_cap)
    if "--pics" in sys.argv: [picture(out, b2, a, b, name) for a, b, name in ((0, 30, "haul"), (186, 200, "test_shot"), (276, 300, "guns"), (328, 382, "sea"), (505, 545, "assault"), (585, 606, "emperor"), (690, 718.3, "ending"))]; log("pictures")


def picture(x, bed, a, b, name):
    from PIL import Image, ImageDraw
    W, H = 1600, 300; im = Image.new("RGB", (W, 3 * H + 40), (18, 18, 22)); d = ImageDraw.Draw(im); i, j = int(a * SR), min(len(x), int(b * SR))
    for r, (s, col) in enumerate(((x, (230, 200, 130)), (bed, (120, 190, 230)))):
        seg = s[i:j].mean(1); q = len(seg) // W; mm = seg[:q * W].reshape(W, q); y = r * H + H // 2
        for k in range(W): d.line([(k, y - mm[k].max() * H / 2), (k, y - mm[k].min() * H / 2)], fill=col)
    seg = x[i:j].mean(1); f, t, S = signal.stft(seg, SR, nperseg=4096, noverlap=4096 - 1024); S = 20 * np.log10(np.abs(S) + 1e-7)
    fy = np.geomspace(30, 14000, H)[::-1]; M = np.stack([np.interp(fy, f, S[:, k]) for k in np.linspace(0, S.shape[1] - 1, W).astype(int)], 1); M = np.clip((M + 95) / 75, 0, 1)
    im.paste(Image.fromarray((np.stack([M ** .8, M ** 1.6, .35 * np.sin(M * np.pi) + .3 * M], 2) * 255).clip(0, 255).astype(np.uint8)), (0, 2 * H))
    step = 1 if b - a <= 30 else 2
    for s in range(int(np.ceil(a)), int(b) + 1, step): k = (s - a) / (b - a) * W; d.line([(k, 3 * H), (k, 3 * H + 8)], fill=(255,) * 3); d.text((k + 2, 3 * H + 12), str(s), fill=(255,) * 3)
    d.text((8, 6), f"{name}: mix", fill=(255,) * 3); d.text((8, H + 6), "bed only (music + ambience + effects)", fill=(255,) * 3); d.text((8, 2 * H + 6), "spectrogram 30 Hz - 14 kHz (log)", fill=(255,) * 3); im.save(EP / f"review/audio_{name}.png")


# ================================================================== credits, captions
OGA = "https://opengameart.org/content/"
SRC = {"src/cannon_": ("battle-at-sea", "Thimras"), "src/crowd_shouting.ogg": ("crowd-shoutingspeaking-ambience", "StarNinjas"), "src/wind1.wav": ("wind1", "Luke.RUSTLTD"),
       "src/wind_real.wav": ("mild-wind-background-noise", "Bashar3A"), "src/storm_arwen.mp3": ("storm-arwen-2022", "Tsorthan Grove"), "src/fire_crackle.wav": ("fire-crackling", "submitted by AntumDeluge"),
       "src/horse_trot.ogg": ("horse-trotting", "EZduzziteh"), "src/tree_creak.flac": ("tree-creaking", "Department64, submitted by AntumDeluge"), "src/wave_": ("beach-ocean-waves", "jasinski, submitted by qubodup"),
       "src/river_waves.mp3": ("sea-and-river-wave-sounds", "RandomMind"), "src/bangs/": ("25-cc0-bang-firework-sfx", "rubberduck")}
def credits():
    out = []
    for u in sorted(USED):
        if u.startswith("src/"): page, who = next(v for k, v in SRC.items() if u.startswith(k)); url, f = OGA + page, "audio/sfx_src/" + u[4:]
        elif u.startswith("k/"): url, who, f = "https://opengameart.org/sites/default/files/RPGsounds_Kenney.zip", "Kenney", f"studio/assets/sfx/kenney_rpg/{u[2:]}.ogg"
        elif u.startswith("v2/"): url, who, f = "https://opengameart.org/sites/default/files/sfx_100_v2.zip", "rubberduck", f"studio/assets/sfx/cc0_sfx_100_v2/sfx100v2_{u[3:]}.ogg"
        else: url, who, f = "https://opengameart.org/sites/default/files/100-CC0-SFX_0.zip", "rubberduck", f"studio/assets/sfx/cc0_sfx_100/{u}.ogg"
        out.append({"file": f, "source_url": url, "author": who, "licence": "CC0 1.0 (as stated on the source page or in studio/scripts/fetch_assets.py)"})
    (EP / "audio/sfx_credits.json").write_text(json.dumps({"attribution_required": False, "note": "Everything not listed here is synthesised in build_mix.py.", "files": out}, indent=1, ensure_ascii=False), encoding="utf-8")



def captions(shots):
    """Script spelling with real word times: the spoken tokens (phonetic names, '1453', 'By 1478') are aligned to the script's words."""
    import difflib
    norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace("ò", "o")); cues = []
    say = {"doukas": "dookas", "giustiniani": "joostinyahnee", "sphrantzes": "sfrantzeez", "kritoboulos": "kritovoolos", "halil": "haleel", "nicolo": "nikoloh", "edirne": "edeerneh"}
    for s in shots:
        for p in s["paras"]:
            txt = p["text"].split(); toks = []
            for w, a, b in p["words"]:
                parts = w.split(); toks += [(norm(x), a + (b - a) * i / len(parts), a + (b - a) * (i + 1) / len(parts)) for i, x in enumerate(parts)]
            A = [say.get(norm(x).removesuffix("s") if norm(x) == "doukass" else norm(x), norm(x)) for x in txt]; B = [t[0] for t in toks]; tm = [None] * len(txt)
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, False).get_opcodes():
                if tag == "equal": tm[i1:i2] = [(t[1], t[2]) for t in toks[j1:j2]]
                elif i2 > i1:
                    a, b = (toks[j1][1], toks[j2 - 1][2]) if j2 > j1 else (toks[max(0, j1 - 1)][2],) * 2; UNALIGNED.append((s["id"], txt[i1:i2], B[j1:j2])); d = (b - a) / (i2 - i1); tm[i1:i2] = [(a + d * k, a + d * (k + 1)) for k in range(i2 - i1)]
            if p["speaker"]: txt[0] = "“" + txt[0]; txt[-1] += "”"
            cues += split(txt, tm)
    for i, c in enumerate(cues):  # show 1 s at least, never over the next one
        nxt = cues[i + 1][0] if i + 1 < len(cues) else c[1] + 1; c[1] = max(c[0] + 1.0, min(c[1] + .35, c[0] + 6.0)); c[1] = min(c[1], nxt - .04) if nxt - .04 >= c[0] + 1 else nxt - .001
    ts = lambda t: f"{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t) % 60:02d},{int(round(t * 1000)) % 1000:03d}"
    (EP / "captions.srt").write_text("\n".join(f"{i + 1}\n{ts(round(a, 3))} --> {ts(round(b, 3))}\n{t}\n" for i, (a, b, t) in enumerate(cues)), encoding="utf-8")
    bad = [c for c in cues if not 1 <= c[1] - c[0] <= 6.001 or max(map(len, c[2].split("\n"))) > 42 or c[2].count("\n") > 1]; print("captions outside the limits:", bad); print("words timed by interpolation:", UNALIGNED); return len(cues)
def description(shots):
    """description.txt: YouTube allows 5000 characters and no angle brackets. Plates are the ones named in the Remotion sources (p04 never)."""
    cr = {c["file"][:3]: c for c in json.loads((EP / "plates/credits.json").read_text(encoding="utf-8"))}; RM = STUDIO / "remotion"
    cards = (RM / "src/constantinople/cards.tsx"); src = "".join(q.read_text(encoding="utf-8") for q in sorted(cards.parent.glob("*.tsx"))); used = []
    for p in sorted((RM / "public/constantinople/art").glob("*.py")):  # the cards agent's script says which plate each art file is made from
        cur = None
        for line in p.read_text(encoding="utf-8").splitlines():
            for m in re.finditer(r'load\("(p\d\d)"|"(\w+)\.(?:jpg|png)"', line):
                if m[1]: cur = m[1]
                elif cur and re.search(r'["/]%s\.(jpg|png)"' % m[2], src): used.append(cur)
    known = bool(used); used = sorted(set(used) - {"p04"}) if known else [k for k in cr if k != "p04"]
    cc = [cr[k]["credit_line"].replace(", via Wikimedia Commons", "") + " " + cr[k]["license_url"] for k in used if cr[k]["license"].startswith("CC")]; pd = [re.sub(r"[.,]? ?(Public domain|Via).*$", "", cr[k]["credit_line"], flags=re.I) for k in used if not cr[k]["license"].startswith("CC")]
    seen = []; pd = [x for x in pd if not (x in seen or seen.append(x))]; stamp = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"
    names = {1: "Ships on Dry Land"}; names.update({int(a): b for a, b in re.findall(r'n: (\d), title: "([^"]+)"', src)}); first = {}  # starts come from the rows, as the title cards do
    for s in shots: first.setdefault(s["chapter"], s["start_frame"] / FPS)
    chapters = [{"start_s": first[k], "title": names[k]} for k in sorted(first)]
    body = DESC.format(chapters="\n".join(f"{stamp(c['start_s'])} {c['title']}" for c in chapters), tracks=", ".join(f'"{t}"' for t in dict.fromkeys(m[2] for m in MUSIC)), cc="\n".join("- " + x for x in cc) or "- none", pd="; ".join(pd))
    assert not re.search("[<>]", body); (EP / "description.txt").write_text(body, encoding="utf-8"); print(f"description {len(body)} characters (limit 5000); plates {'traced from cards.tsx' if known else 'NOT KNOWN YET, all but p04 listed'}: {' '.join(used)}"); assert len(body) <= 5000
DESC = """On 22 April 1453, warships went over a hill. Five weeks later the Roman Empire was gone.

Sultan Mehmed II was twenty-one. The walls of Constantinople were a thousand years old, and a chain closed the harbour. This is how he took the city: a gun one side could not pay for, a hill that became a road, and a number so frightening that the emperor kept it secret.

CHAPTERS
{chapters}

WHERE THE SOURCES DISAGREE
All dates are Julian, as the witnesses wrote them. These points are disputed, and the film says so:
- The size of the Ottoman army: witnesses wrote 160,000 to 400,000. Many modern estimates run from about 60,000 to 100,000, some higher
- The size of the garrison
- The length of the great gun
- The route and distance of the haul over the hill
- How Giustiniani was wounded, or whether he was
- The Kerkoporta, the "little gate left open": one writer only
- How the last emperor died: nobody who described it saw it
- The number of people taken captive

SHOWN LARGER OR SIMPLIFIED
The harbour, the hill and the chain are not to scale: the hill and the water are narrower than in life, and the chain is drawn larger so that it can be seen. The city, the ships and the size of the crowds are staging, not a survey or a count.

SOURCES
- Nicolò Barbaro, Diary of the Siege, trans. J. Melville-Jones: https://deremilitari.org/?p=2848
- Kritoboulos (Kritovoulos), trans. C. T. Riggs: https://deremilitari.org/2016/08/the-siege-of-constantinople-in-1453-according-to-kritovoulos/
- Doukas, trans. H. J. Magoulias: https://archive.org/details/doukas_decline_fall_byzantium_to_ottoman_turks
- George Sphrantzes, trans. M. Philippides: https://deremilitari.org/2016/08/the-siege-of-constantinople-in-1453-according-to-george-sphrantzes/
- A. Pertusi, La caduta di Costantinopoli I: https://archive.org/details/pertusi-la-caduta-di-costantinopoli-i
- E. Pears, The Destruction of the Greek Empire: https://archive.org/details/destructionofgr00pearuoft
- A. van Millingen, Byzantine Constantinople: https://archive.org/details/byzantineconstan00vanm
- S. Yerasimos on the repopulation: https://journals.openedition.org/remmm/2822
- Eclipse of 22 May 1453: https://eclipsewise.com/lunar/LEprime/1401-1500/LE1453May22Pprime.html
Quotations come from these translations. The words of Mehmed and Constantine were written down by historians who were not in the room.

MUSIC
{tracks} by Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0. https://creativecommons.org/licenses/by/4.0/ (edited and mixed)

PICTURES
Via Wikimedia Commons, cropped and colour-graded:
{cc}
Public domain: {pd}.
The Varna battle picture is an AI-generated illustration from our previous film.

MAP DATA
Terrain Tiles (Mapzen / AWS Open Data): SRTM and GMTED2010 (USGS), ETOPO1 (NOAA).
EU-DEM: produced using Copernicus data and information funded by the European Union.
Wall line and gates: © OpenStreetMap contributors, Open Database License (ODbL): https://www.openstreetmap.org/copyright

Animated in 3D with an AI narrator.
"""
UNALIGNED = []
def wrap(words):
    s = " ".join(words)
    if len(s) <= 42: return s
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if len(a) <= 42 and len(b) <= 42:
            c = abs(len(a) - len(b)) - (12 if a[-1] in ",.:;?!" else 0) + (8 if words[i - 1].lower() in SMALL else 0)
            if best is None or c < best[0]: best = (c, a + "\n" + b)
    return best and best[1]
SMALL = {"a", "an", "the", "of", "to", "in", "on", "and", "his", "for", "with", "by", "from", "was", "were", "that", "their", "at", "had", "he"}
def split(w, tm):
    """Best way to cut a paragraph into cues: whole sentences first, then commas and pauses."""
    N = len(w); best = [(0, None)] + [(1e9, None)] * N
    for j in range(1, N + 1):
        for i in range(max(0, j - 18), j):
            t = wrap(w[i:j]); d = tm[j - 1][1] - tm[i][0]; hold = (tm[j][0] if j < N else tm[j - 1][1] + .6) - tm[i][0]
            if not t or d > 5.6 or hold < 1.04: continue
            e = w[j - 1].strip("”\""); c = 6 + (0 if e[-1] in ".?!" else 5 if e[-1] in ",:;" else 14 + (12 if e.lower() in SMALL else 0)) + (3 if d < 1.4 else 0) + sum(4 for x in w[i:j - 1] if x[-1] in ".?!") + max(0, len(t) / max(hold, .1) - 17) * 1.5
            if best[i][0] + c < best[j][0]: best[j] = (best[i][0] + c, i)
    out, j = [], N
    assert best[N][1] is not None, w
    while j: i = best[j][1]; out.append([tm[i][0], tm[j - 1][1], wrap(w[i:j])]); j = i
    return out[::-1]


if __name__ == "__main__": main()
