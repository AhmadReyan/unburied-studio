"""LF05 sound mix: audio/voice.wav (never altered) + music + ambience + event sounds.
  ../../.venv/Scripts/python.exe build_mix.py [--draft 1] [--qa]  -> audio/master_draft1.wav, bed_only_draft1.mp3, mix_report_draft1.json, bed_audit_draft1.json, sfx_credits.json, review/audio_bed_draft1.png, captions.srt, description.txt, episode.json
  ../../.venv/Scripts/python.exe build_mix.py --final             -> the same with _final (audio/master.wav); stops if a frame in FRAMES_NEEDED is still a guess
  ../../.venv/Scripts/python.exe build_mix.py --text | --plan     -> only the texts | only the list of cues and events with today's times
  --qa also writes stems and single events to out/audio_qa/ for .claude/skills/real-sound/scripts/qa.py (command at the end of review/notes_sound.md)
Nothing here is a fixed film time. Places are ANCHORS, read from shots_raw.json at every build, so a new narrator recording needs only a new build:
  "s13" row start | "s13+12" 12 frames later | "s13:pause>" end of the word | "s13:pause<" its start | "s11:it#2<" second "it" of the row | "0+15" film frame.
"@s04_press+2" 2 frames after that event. Exact picture frames: audio/tools/merge_events.py collects them from review/ into audio/event_frames.json, {event id: film frame or list of frames}; they win over the anchor.
Levels are dB against the narrator's speaking level. Engine adapted from LF04. Rules: no creaks, no pen, no fire crackle, no thin or repeating noise; writing on screen is silent."""
import ctypes, json, os, re, subprocess, sys, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_v] = "1"
if sys.platform == "win32":  # 3 of the 8 threads: 3D renders may be running. Normal priority, because at low priority the build stood still beside them
    _k = ctypes.windll.kernel32; _k.GetCurrentProcess.restype = ctypes.c_void_p; _k.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]; _k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    _k.SetProcessAffinityMask(_k.GetCurrentProcess(), 0b111)
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import ndimage, signal
EP = Path(__file__).resolve().parent; STUDIO = EP.parents[1]
sys.path.insert(0, str(EP / "audio/tools"))
from audio_io import FFMPEG, FPS, SFX_DIR, SR, load_audio_stereo

TAG = "_final" if "--final" in sys.argv else "_draft" + (sys.argv[sys.argv.index("--draft") + 1] if "--draft" in sys.argv else "1")
CAP_DB, LUFS, TP = 13.7, -14.0, -2.3   # TP is the limiter's ceiling; the gate is -2.0 dBTP. Gate for speech over bed: 11 dB
QUIET = dict(bed=(-42, .7), music=(-46, .7))   # outside the planned silences neither the background nor the music alone may stay under this level (dBFS) for longer than this (s)
SILENCE_MAX = 2.0

# ------------------------------------------------------------------ MUSIC. One line under the whole film, with two planned silences. No track was used in LF02, LF03 or LF04.
# (anchor of the change, track, wanted second in the track, how far the fit may move it (s), level, overlap s, share of the overlap before the change, chapter, why)
# The exact second is chosen at build time near the wanted one: notes agree with the piece before, no hole, no thin tone (fit()). 0 = exactly there.
# Themes: The Lift = the locked room (always the same passage) / Static Motion = AETHER alone / Doobly Doo = a harmless machine / Numinous Shine = a wish that comes true (miracle, Midas) / Perspectives = a machine that asks
CUES = [
    ("0+15", "The Lift", 20.0, 0, -17, .02, 0, 1, "THE ROOM: cool, fast pulse. Starts with the slam. The same passage comes back in s54"),
    ("@s04_press+3", "Static Motion", 24.0, 8, -18.5, 1.2, .4, 1, "AETHER alone: the pulse is gone with the alarm, one low held sound stays. Cold, not loud"),
    ("s06", "Industrial Cinematic", 14.0, 8, -20.5, 2.4, .5, 1, "facts: a soft, steady pulse, serious, no drama added to the test"),
    ("s08-14", "Doobly Doo", 9.0, 8, -20, 2.0, .5, 2, "THE BOAT: plucked and light, so that the viewer laughs at the machine first"),
    ("s12", "Digital Lemonade", 14.0, 8, -20.5, 2.2, .5, 2, "old video games: round synths, playful"),
    ("@s13_pause+4", None, 0, 0, 0, .5, 0, 2, "PLANNED SILENCE 1: the game is paused, so the music is too. It fades in half a second"),
    ("s13:never>", "Pamgaea", 88.0, 8, -20.5, .8, 0, 2, "block creatures: easy-going, a little clumsy. Comes in softly out of the silence"),
    ("s15:later<", "Unnatural Situation", 8.0, 8, -21, 3.0, .4, 2, "the smile goes: 'what you forgot to say'. Runs into the mirror room, so chapters 2 and 3 are one breath"),
    ("s17", "Clean Soul", 10.0, 9, -20.5, 2.8, .5, 3, "the experiment: soft electric piano with much air, leaves room for a hard explanation"),
    ("s20", "Controlled Chaos - no percussion", 12.0, 10, -19.5, 2.6, .5, 3, "it plays along: warmth with something moving underneath"),
    ("s22", "Dreams Become Real", 66.0, 10, -20.5, 3.0, .5, 3, "the value it protects is a good one: tender, no threat"),
    ("s23:behave<", "Static Motion", 92.0, 10, -19.5, 2.6, .5, 3, "AETHER alone again: 'keep the rest to yourself'. Holds over the red button"),
    ("s25", "Industrial Cinematic", 62.0, 8, -20.5, 2.4, .5, 4, "facts again, same piece as the first test"),
    ("s27", "I Can Feel it Coming", 62.0, 8, -19, 1.8, .5, 4, "it gets a body: a walking beat for the robot dog"),
    ("s31", "Unnatural Situation", 42.0, 8, -20.5, 2.6, .5, 4, "the count: 52, then 2, then 'not zero'"),
    ("s32", "Dream Culture", 84.0, 8, -20.5, 2.6, .5, 4, "the careful, fair part: calm piano, the dog sleeps"),
    ("s33:but<", "Clean Soul", 142.0, 14, -20.5, 2.6, .4, 4, "a cup of coffee: small, close, a quiet joke"),
    ("s35", "Static Motion", 118.0, 10, -19.5, 2.8, .5, 4, "the trap in one drawing; carries over the chapter change into 'fiction'"),
    ("s37", "Numinous Shine", 104.0, 12, -20, 3.0, .5, 5, "WISH theme: bright, open, really beautiful. The viewer must like AETHER here"),
    ("s40", "Controlled Chaos - no percussion", 62.0, 12, -19.5, 3.0, .5, 5, "never zero: the shine turns to gold, then to something patient and wrong. No change of music until the line 'No patients. No disease.' has landed"),
    ("s43", "Man Down", 20.0, 10, -19.5, 2.8, .5, 5, "paperclips and the little house: low strings, sad, not angry"),
    ("s45", "The Lift", 60.0, 20, -17.5, 1.8, .6, 5, "THE ROOM comes back one step stronger: he runs"),
    ("@s49_press+3", None, 0, 0, 0, .55, 0, 5, "PLANNED SILENCE 2: full stop after 'Alert cancelled.' It fades, it is not cut"),
    ("s49:cancelled>+68", "Dreams Become Real", 160.0, 14, -20.5, 1.6, 0, 6, "out of the dark: one soft piano, human size. Stays through the white pods: beautiful and wrong"),
    ("s52", "Numinous Shine", 160.0, 12, -20.5, 3.0, .5, 6, "WISH theme again: Midas gets what he asked for, with the music of the miracle"),
    ("s53", "Dream Culture", 140.0, 8, -20.5, 2.6, .5, 6, "a real idea, warm and simple"),
    ("s54", "The Lift", 20.0, 0, -17.5, .9, .7, 6, "THE ROOM, the same passage as in the first shot: the viewer expects the same end"),
    ("s55", "Perspectives", 130.0, 30, -19.5, 2.6, .4, 6, "the turn: 'it could be wrong'. The cold pulse melts into warm synths and piano"),
    ("s59", "Perspectives", "END", 0, -19, 3.5, .5, 6, "same piece, its own last notes: open and calm, ends by itself under the end screen"),
]
SOFTEN = {"The Lift": (1477, 8, -7), "Numinous Shine": (1100, 1.2, -2.5)}   # one high note of a piece that holds long enough to whistle: (Hz, Q, dB)
# ------------------------------------------------------------------ AMBIENCE BEDS (start, end, kind, level, fade s, note). Recordings only. Quiet: the music carries the film.
BEDS = [
    ("0", "@s04_press+10", "room", -24, .5, "lab: slow low air of a large closed hall"), ("@s04_press+2", "s05", "room", -31, .8, "almost dark"),
    ("s07", "s08", "room", -31, 1.0, "before the faceplate"),
    ("s08-10", "s12", "harbour", -25, 1.2, "dark water round the boats"), ("s08", "@s08_start+20", "engine", -31, .8, "four boats wait"), ("@s08_start", "s10", "engine", -28, .8, "the red boat, close"), ("s10", "s11", "engine", -33, 1.0, "seen from high above"), ("s11", "s12-30", "engine", -30, 1.2, "the same boat, in circles"), ("@s11_fire", "s12", "fire", -26, .8, "burning boat: low air only, no crackle"),
    ("s14", "s15", "room", -31, 1.0, "test floor"),
    ("s16", "s17", "room", -28, 1.2, "mirror room"), ("s18", "s19", "room", -31, 1.0, "mirror room"), ("s20", "s21", "room", -31, 1.0, "mirror room"), ("s22", "s25", "room", -29, 1.2, "mirror room, then the button"),
    ("s27", "s31", "room", -29, 1.0, "the dog's test room"), ("s32", "s33", "room", -31, 1.0, "the dog lies still"), ("s33", "s35", "room", -33, 1.0, "black table"),
    ("s37", "s38", "room", -26, 1.2, "the long hall"), ("s38:hospitals<", "s39", "morning", -27, 1.0, "empty ward, morning outside"), ("s39", "s43", "room", -29, 1.2, "the lab"),
    ("s43", "s45", "plain", -25, 1.5, "open plain, pale fog"),
    ("s45", "s46:stops>", "room", -25, .5, "corridor; the air of the building stops on the word 'stops'"),
    ("s51", "s52", "morning", -33, 1.5, "soft air over the pods"), ("s52", "s53", "room", -33, 1.0, "still life"),
    ("s54", "s57:door<", "room", -25, .8, "the same lab as in the first shot"), ("s57:door<", "s59", "morning", -30, 1.4, "the door is open: outside air comes in"), ("s59-20", "fin", "morning", -32, 2.0, "daylight, far away"),
    *[(a, b, "plain", -35, 1.5, "very soft air under cards, so that a change of music never leaves a hole") for a, b in (("s05", "s07"), ("s12", "s13:pause>"), ("s15", "s16"), ("s17", "s18"), ("s19", "s20"), ("s21", "s22"), ("s25", "s27"), ("s31", "s32"), ("s35", "s37"), ("s50", "s51"), ("s53", "s54"))],
]
# ------------------------------------------------------------------ EVENTS (id, anchor, kind, level, pan, note, {settings}). Only visible, physical events. "late": laid over the finished background at full size, then drops away under the first word. "over": laid over it at its own (low) level.
EVENTS = [
    ("s01_air", "0", "gust", -12, -.1, "the heavy door slides shut: a push of air that ends in the slam", dict(secs=.55, peak=.9, hi=900)),
    ("s01_slam", "0+15", "slam", 6, 0, "glass door hits the post", dict(late=1, under=-20)), ("s01_bolts", None, "boltrow", -9, .1, "five bolts go home, one after another: a dull roll, not five clicks"), ("s01_body", None, "body", -14, -.2, "shoulder and forearms hit the glass from inside", dict(over=1)),
    ("s01_fists", None, "fists", -14.5, -.2, "two fist hits: dull, from inside a closed glass box", dict(over=1)), ("s01_slide", None, "slide", -20, -.2, "palms slide on the glass: cloth-soft"),
    ("s01_call", "s01:out>+2", "call", -11, -.2, "he calls from inside: muffled by the glass, no word can be made out", dict(free=1)),
    ("s02_alarm1", "s02+4", "alarm", -17, -.2, "red light passes: one soft low call", dict(free=1)), ("s02_alarm2", "s02:help>+5", "alarm", -17, .2, "second call", dict(free=1)), ("s02_alarm3", "s02:building>-8", "alarm", -20, -.1, "third call, further away", dict(free=1)),
    ("s04_press", "s04:cancelled>+3", "press", -9, .1, "one finger presses CANCEL"), ("s04_down", "@s04_press+2", "powerdown", -13, 0, "red light stops, the room dies down", dict(free=1)),
    ("s05_thud", None, "thud", -13, 0, "FICTION lands on the frozen picture: one dull thud"),
    ("s08_start", None, "pass", -15, 0, "four boats race off: engines lift", dict(secs=1.5, peak=.35)), ("s08_pass", None, "pass", -14, .3, "they pass the camera", dict(secs=1.6, peak=.5)),
    ("s09_pops", None, "pops", -16, .1, "four green targets burst"), ("s10_up", None, "pops", -23, .1, "three targets come back, seen from far above", dict(r=1.25)), ("s10_pops", None, "pops", -20, -.1, "targets burst, small and far"),
    ("s11_pops", None, "pops", -17, .1, "targets burst"), ("s11_fire", None, "gust", -13, -.1, "the engine catches fire: one low breath of air", dict(secs=1.3, peak=.25)), ("s11_crash", None, "crash", -18.5, .2, "two boats, side against side: dull hull and water", dict(over=1)), ("s11_pass", None, "passes", -16, 0, "racing boats shoot past"),
    ("s12_b1", "s12:nintendo>+4", "block", -18, -.1, "a block lands", dict(r=.7, free=1)), ("s12_b2", "s12:tetris>+4", "block", -17, .1, "a block lands badly", dict(r=.6, free=1)), ("s12_b3", "s12:game>-2", "block", -19, 0, "a block lands high up", dict(r=.8, free=1)),
    ("s13_pause", None, "press", -10, 0, "PAUSED: one soft key"),
    ("s14_lean", None, "gust", -17, .1, "the tower leans and falls: air that ends in the hit", dict(secs=2.9, peak=.95)), ("s14_thud", None, "thud", -7, .15, "the tower hits the floor"), ("s14_bounce", None, "thud", -15, .2, "it bounces, softer"),
    ("s21_thud", "s21:seventyeight<", "sub", -16, 0, "78 percent: one soft low hit under the number", dict(free=1)),
    ("s23_lamp", None, "switch", -10, 0, "the lamp over the table goes out"),
    ("s27_paws", None, "paws", -13, 0, "close: rubber soles on concrete", dict(swell="up")), ("s28_paws", None, "paws", -17, 0, "patrol: first small and far, then side on", dict(near=6630)), ("s29_press", None, "press", -9, -.1, "a palm presses the big button"), ("s29_paws", None, "paws", -14, .1, "three steps, stop, then it walks on", dict(near=0)),
    ("s30_paws", None, "paws", -20, 0, "its own steps, felt more than heard", dict(low=1)), ("s30_press", None, "press", -19, .1, "the button, seen from the dog"),
    ("s32_down", None, "body", -17, 0, "the dog lies down"), ("s32_palm", None, "slide", -23, 0, "a hand rests on its back"),
    ("s34_cup", None, "cup", -18, 0, "porcelain hand closes round the cup"), ("s34_switch", None, "cup", -18, .2, "porcelain fingers close on the OFF switch"),
    ("s37_visor", None, "gust", -20, 0, "the visor lights for the first time: slow, soft air", dict(secs=1.8, peak=.4)),
    ("s41_turn", None, "gust", -11, 0, "it turns its head to the people: air only", dict(secs=1.8, peak=.6, hi=800)),
    ("s44_tide", None, "gust", -6.5, 0, "the tide of steel comes closer: deep and slow, no rattle", dict(secs=4.0, peak=.7, hi=1000)), ("s44_fence", None, "fence", -13, -.1, "fence boards break and fall: dull wood"), ("s44_wall", None, "thud", -10.5, 0, "the tide reaches the wall"), ("s44_window", None, "relay", -11.5, .1, "the window goes out"),
    ("s45_run", None, "steps", -14, 0, "he runs towards us", dict(swell="up")), ("s45_lamps", None, "lamps", -18, 0, "the lamps go out behind him: low and uneven"),
    ("s46_slam", None, "slam", 2, 0, "glass door hits the post", dict(late=1, under=-20)), ("s46_bolts", None, "boltrow", -9, .1, "five bolts go home, one after another: a dull roll, not five clicks"), ("s46_body", None, "body", -14, -.2, "shoulder and forearms hit the glass from inside", dict(over=1)),
    ("s46_fists", None, "fists", -14.5, -.2, "two fist hits: dull, from inside a closed glass box", dict(over=1)), ("s46_slide", None, "slide", -20, -.2, "palms slide on the glass: cloth-soft"),
    ("s46_alarm1", "s46:calls<", "alarm", -17, -.2, "the call for help", dict(free=1)), ("s47_alarm", "s47:people>+4", "alarm", -19, -.1, "third call", dict(free=1)),
    ("s48_palm", None, "palms", -18, .1, "its palm on the glass, against his: very soft", dict(soft=1)),
    ("s49_press", "s49:cancelled>+3", "press", -9, .1, "CANCEL again"), ("s49_down", "@s49_press+1", "powerdown", -14, 0, "everything dies down into the silence", dict(secs=.8, free=1)),
    ("s52_g1", None, "gold", -18, -.3, "grapes turn to gold: one low warm tone", dict(r=.62)), ("s52_g2", None, "cup", -19, .1, "bread: one soft touch"), ("s52_g3", None, "gold", -19, .2, "wine", dict(r=.52)), ("s52_g4", None, "gold", -16, 0, "the rag doll", dict(r=.46)),
    ("s53_cover", None, "palms", -21, -.3, "the porcelain hand covers the button", dict(soft=1)), ("s53_reach", None, "palms", -21, .3, "the human finger reaches the button", dict(soft=1)),
    ("s54_slam", None, "slam", 2, 0, "glass door hits the post", dict(late=1, under=-20)), ("s54_bolts", None, "boltrow", -9, .1, "five bolts go home, one after another: a dull roll, not five clicks"), ("s54_body", None, "body", -14, -.2, "shoulder and forearms hit the glass from inside", dict(over=1)),
    ("s54_fists", None, "fists", -14.5, -.2, "two fist hits: dull, from inside a closed glass box", dict(over=1)), ("s54_slide", None, "slide", -20, -.2, "palms slide on the glass: cloth-soft"),
    ("s54_far", None, "fists", -20, -.1, "he still hits the glass, far behind the red button", dict(swell="far")), ("s54_alarm", "s54:button>+4", "alarm", -18, .1, "the call for help", dict(free=1)),
    ("s56_steps", None, "steps", -17, .1, "AETHER steps back from the panel", dict(heavy=1)),
    ("s57_bolts", None, "bolts", -14, 0, "the bolts slide back"), ("s57_door", None, "gust", -25, 0, "the door slides open, air pours in", dict(secs=2.4, peak=.45, hi=1100)), ("s57_step", None, "steps", -22, .1, "his first step out"), ("s57_hand", None, "palms", -21, 0, "his hand rests on the button", dict(soft=1)),
]
FRAMES_NEEDED = [e[0] for e in EVENTS if e[1] and not (len(e) > 6 and e[6].get("free"))and e[0] != "s01_air"]   # "free": belongs to a word, there is no exact moment in the picture. No anchor: placed only when the picture notes have it
HEART = [("@s01_slam+12", "@s04_press-2", -15), ("@s46_slam+12", "@s49_press-2", -14), ("@s54_slam+12", "s55", -15)]   # a low heartbeat under the alarm, on every second beat of "The Lift" (start, end, level)
VOICE_LIFT = {"s03": 3.0, "s04": 2.6, "s13": 1.2, "s27": 1.2, "s41": .9, "s44": .9, "s47": 1.1, "s49": 2.2, "s56": 1.2, "s57:opens<": 1.5}   # rows (or one last word) recorded softer than their neighbours, raised in the mix only (dB); voice.wav stays as it is
VOICE_SOFT = {"s04": -3.5, "s42": -3.5, "s45": -2.0, "s47": -8.5, "s48": -3.5, "s49": -5.0, "s56": -3.5}   # rows with a sharp voice: bell at 3.2 kHz (dB), and a soft ceiling on the peaks
TUCK = [("s21:seventyeight<", .7, -6, .12), ("s33:but<-18", 1.4, 3, .6), ("s55-18", 1.4, 3, .6)]   # the music steps back for a number, or is held up where two pieces cross in a soft place (anchor, s, dB, slope s)
NUDGE = {"s57_bolts": 7, "s14_thud": -1, "s44_wall": -3}   # frames; checked against the picture: the first bolt moves on 12964, the tower touches the floor between 3191 and 3192, the clips touch the wall on about 10518
# Left out on purpose: signing the order (pen), writing on the glass, stamps and counters on cards (silent), fire crackle, air for the rising camera in s43 (the music covers it), robot motors and the metal tide as real metal (thin), a real siren (thin and repeating).

# ================================================================== anchors
SHOTS = json.loads((EP / "shots_raw.json").read_text(encoding="utf-8")); TL = json.loads((EP / "audio/timeline.json").read_text(encoding="utf-8")); NF = TL["total_frames"]
ROW = {s["id"]: s for s in SHOTS}; FIXED = json.loads(p.read_text(encoding="utf-8")) if (p := EP / "audio/event_frames.json").exists() else {}
SHIFT = [("s46", 10765, 10820, -8), ("s54", 12445, 12507, -6)]   # (row, first and last film frame of one sentence with its audible end, frames): moved inside its own pause, in the mix and the captions only, so that the door slams in a gap and not on the end of the sentence before. voice.wav stays as it is
for _r, _a, _b, _d in SHIFT:
    for _p in ROW[_r]["paras"]:
        _k = [w for w in _p["words"] if _a <= w[1] * FPS and w[2] * FPS <= _b]; _p["start_s"] += _d / FPS * (_a <= _p["start_s"] * FPS <= _b)
        for w in _k: w[1] += _d / FPS; w[2] += _d / FPS
HOLD = None   # version 1 took the first 25 s from audio/master_draft3.wav; version 2 changes the voice there   # the hook video uses this stretch: up to this second (s) the mix is taken sample for sample from that file
_n = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
# s49: the machine says its own line. Its recording from s04 is laid over the narrator's, so that "cancelled" ends where it ended before. Mix and captions only; voice.wav stays as it is
_src, _dst = ROW["s04"]["paras"][0], ROW["s49"]["paras"][0]; ECHO = (_src["words"][0][1], _src["words"][-1][2], _dst["words"][-1][2] - _src["words"][-1][2], _dst["words"][0][1])   # start and end in s04, shift (s), old start in s49
_dst["speaker"] = _src["speaker"]; _dst["words"] = [[w[0], w[1] + ECHO[2], w[2] + ECHO[2]] for w in _src["words"]]; _dst["start_s"] = _dst["words"][0][1]
for _k, _d in NUDGE.items(): FIXED[_k] = FIXED[_k] + _d if not isinstance(FIXED[_k], list) else [x + _d for x in FIXED[_k]]
def at(a):
    if m := re.fullmatch(r"@(\w+?)([+-]\d+)?", a): v = FIXED.get(m[1]); v = at(next(e[1] for e in EVENTS if e[0] == m[1])) if v is None else v; return (v[0] if isinstance(v, list) else v) + int(m[2] or 0)
    m = re.fullmatch(r"(0|fin|s\d+)(?::([a-z0-9]+)(?:#(\d+))?([<>]))?([+-]\d+)?", a); assert m, "bad anchor " + a; r, w, k, side, off = m.groups(); off = int(off or 0)
    if r in ("0", "fin"): return (NF if r == "fin" else 0) + off
    if not w: return ROW[r]["start_frame"] + off
    hits = [(b, e) for p in ROW[r]["paras"] for t, b, e in p["words"] if w in [_n(x) for x in t.split()]]; assert len(hits) >= int(k or 1), f"{a}: the word is not in the recording of this row"
    return round(hits[int(k or 1) - 1][side == ">"] * FPS) + off
def cues():
    out = []; C = [(at(c[0]),) + c[1:] for c in CUES]
    for c, nx in zip(C, C[1:] + [None]):
        if c[1] is None: continue
        b, fo = (NF, .01) if nx is None else (nx[0] + round(nx[5] * FPS), nx[5]) if nx[1] is None else (round(nx[0] + (1 - nx[6]) * nx[5] * FPS), nx[5]); out.append(dict(a=max(0, round(c[0] - c[6] * c[5] * FPS)), b=b, change=c[0], track=c[1], want=c[2], rng=c[3], level=c[4], fi=c[5], fo=fo, chapter=c[7], why=c[8]))
    return out
SILENCES = [(at(c[0]), at(d[0]) - round(d[6] * d[5] * FPS), c[5]) for c, d in zip(CUES, CUES[1:]) if c[1] is None]   # (music starts to fade, music comes back, fade s)
beds = lambda: [(at(a), at(b)) + tuple(r) for a, b, *r in BEDS]
def events():
    out = []
    for i, a, kind, lev, pan, note, *o in EVENTS:
        f = FIXED.get(i); o = dict(o[0]) if o else {}
        if f is None and a is None: continue   # not in the picture (yet)
        f = at(a) if f is None else f; f = f if isinstance(f, list) else [f]; out.append((f[0], i, kind, lev, pan, note, o | dict(at=tuple(x - f[0] for x in f), f0=f[0])))
    return sorted(out, key=lambda e: e[:2])


# ================================================================== helpers
def db(x): return 10 ** (x / 20)
def mean_(x, w, **k): return np.maximum(0, ndimage.uniform_filter1d(np.asarray(x, np.float64), w, **k))   # running mean of a power: rounding must never take it below zero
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

_cache, USED = {}, set()
def raw(name):
    if name not in _cache:
        if name.startswith("src/"): p = EP / "audio/sfx_src" / name[4:]
        elif name.startswith("k/"): p = SFX_DIR / "kenney_rpg" / (name[2:] + ".ogg")
        elif name.startswith("v2/"): p = SFX_DIR / "cc0_sfx_100_v2" / f"sfx100v2_{name[3:]}.ogg"
        else: p = SFX_DIR / "cc0_sfx_100" / (name + ".ogg")
        USED.add(name); x = load_audio_stereo(p).mean(1); _cache[name] = fades(filt(x, 25), .001, min(.05, len(x) / SR / 4))
    return _cache[name]


# ================================================================== event sounds, all from real recordings
SOFT = dict(boltrow=900, body=700, fists=650, slide=500, call=420, lamps=700, pops=1500, fence=900, passes=1300, **{"pass": 1300}, slam=2600, palms=900, alarm=750, press=2200, switch=2400, relay=700, pop=1500, block=700, crash=1500, thud=900, sub=260, paw=1300, paws=1100, steps=900, cup=1000, gold=900, bolts=1700, powerdown=420)   # gentle top per kind
hump = lambda n, peak: np.where((u := np.linspace(0, 1, n)) < peak, np.sin(np.pi / 2 * u / peak) ** 2, np.cos(np.pi / 2 * (u - peak) / (1 - peak)) ** 2)
def onset(x):   # starts 2 ms before the sound does, so that the sound is on its frame
    m = np.abs(x); i = int(np.argmax(m > .1 * m.max())); return x[max(0, i - 96):]
PRE = .03; MUTE, CUR = {}, [""]
def strike(x):
    """The loudest point of the hit lies exactly PRE after the start: layers fall together, and the hit is on its frame."""
    x = np.asarray(x, float); q = 96; e = np.sqrt((x[:len(x) // q * q].reshape(-1, q) ** 2).mean(1)); e = ndimage.uniform_filter1d(e, 3); i = int(e.argmax()) * q + q // 2 - int(PRE * SR); return fades(x[i:] if i >= 0 else np.concatenate([np.zeros(-i), x]), .012 if i > 0 else .001, .03)
STRUCK = {"slam", "bolts", "boltrow", "body", "fists", "palms", "press", "switch", "relay", "lamps", "pop", "pops", "block", "crash", "thud", "sub", "cup", "fence", "paws", "steps"}   # start PRE earlier than their frame
def lead(kind, o, x=None):
    if kind in STRUCK and x is not None:   # measured on the finished clip: rooms and filters move the peak a little
        A = o["at"]; h = int(min([.1] + [(b - a) / FPS / 2 for a, b in zip(A, A[1:])]) * SR); e = ndimage.uniform_filter1d(np.abs(x).mean(1), 480); C = [int((PRE + f / FPS) * SR) for f in A]; w = [e[max(0, c - h):c + h] for c in C]; k = int(np.argmax([v.max() for v in w])); return int(max(0, C[k] - h) + w[k].argmax() - A[k] / FPS * SR)   # the strongest hit decides
    return round(o["secs"] * o.get("peak", .5) * SR) if kind == "pass" else round(PRE * SR) if kind in STRUCK else 0
def event(name, kind, o):
    """One event at loudest-300-ms level 1, stereo."""
    CUR[0] = name; rng = np.random.default_rng([ord(c) for c in name]); x = fx(kind, rng, **{k: v for k, v in o.items() if k not in ("late", "free", "over", "under")}); x = unit(filt(x, 45, SOFT.get(kind))); x = x if x.ndim > 1 else np.column_stack([x, x]); return fades(x, .0015, .05)
WOOD = ("v2/footstep_wood_01", "v2/footstep_wood_02", "v2/footstep_wood_04", "v2/hit_02", "k/dropLeather", "k/footstep02", "k/footstep05", "k/footstep08")
def many(at_, make, rng, gain):
    """Hits at the frames at_, every one made anew: other recording, pitch and level."""
    x = np.zeros(int((at_[-1] / FPS + 1.2) * SR))
    for i, f in enumerate(at_):
        if (g := gain(i)) is None: MUTE.setdefault(CUR[0], set()).add(i)
        else: put(x, unit(make(i)) * db(g), int(f / FPS * SR))
    return x
def fx(kind, rng, r=1.0, secs=1.0, peak=.5, hi=520, at=(0,), swell=0, soft=0, heavy=0, near=0, low=0, f0=0):
    S = lambda n, q: strike(speed(raw(n), q)); box = lambda x, wet=.5, hi=600: reverb(filt(x, 70, hi, 1), rng, .28, wet, hi, .004)   # box = the small closed room behind the glass
    if kind == "slam":  # heavy glass and steel. The body between 150 and 900 Hz is what a phone can play
        x = layer((S("slam_02", .6), .7, 0), (S("door_close_03", .75), .9, 0), (S("explosion", .7), 1.3, 0), (S("v2/hit_01", .65), .9, 0), (S("v2/metal_hit_01", .5), .3, .004)); x = filt(x, 85); x = np.tanh(x / np.abs(x).max() * 3.2); return reverb(x, rng, 1.3, .16, 1300)   # pressed together: loud without a sharp peak
    if kind == "boltrow": return reverb(many(at, lambda i: layer((S("v2/door_03", .62 + .03 * i), 1, 0), (S("v2/hit_02", .7 - .04 * i), .6, 0)), rng, lambda i: -2.5 * i + rng.uniform(-1, 1)), rng, .9, .25, 900)
    if kind == "bolts": return reverb(layer((S("v2/door_03", .62), .8, 0), (S("v2/metal_hit_01", .45), .3, 0), (S("v2/door_03", .56), .45, .27), (S("slam_02", .6), .3, .29)), rng, 1.2, .28, 1300)
    if kind == "body": return box(layer((S("k/dropLeather", .6), 1, 0), (S("v2/wood_hit_01", .75), .8, 0), (S("v2/hit_01", .5), .4, .05)))
    if kind == "fists": return box(many(at, lambda i: layer((S("v2/wood_hit_02", .52 - .05 * i), 1, 0), (S("k/dropLeather", .7), .6, 0), (S("v2/hit_01", .5), .5, 0)), rng, lambda i: (0, -4, -2)[i % 3] if swell else -1.5 * i), hi=350 if swell else 600)
    if kind == "slide": return fades(filt(speed(raw("k/cloth1"), .5), 90, 500), .15, .4)
    if kind == "call":  # Dr. Vance's own line from s47, slowed a little, through thick glass
        a, b = [(b, e) for q in ROW["s47"]["paras"] for t, b, e in q["words"]][-2:]; v = sf.read(str(EP / "audio/voice.wav"), start=int(a[0] * SR), stop=int((b[1] + .15) * SR), dtype="float32", always_2d=True)[0].mean(1); return reverb(fades(filt(speed(v, .94), 110, 420, 4), .05, .15), rng, .35, .8, 420, .004)
    if kind == "palms": return reverb(layer((S("v2/wood_hit_02", .56), .6 if soft else 1, 0), (S("k/dropLeather", .62), .9, 0)), rng, .7, .25, 800)
    if kind == "alarm":  # a small gong, slowed, without its attack: a soft low call, two notes
        g = fades(speed(raw("gong_02"), .6), .07, .5); h = fades(speed(raw("gong_02"), .5), .07, .6); return reverb(layer((g, 1, 0), (h, .8, .34)), rng, 1.8, .5, 900)
    if kind == "gold": return reverb(fades(speed(raw("gong_02"), r), .02, .6), rng, 2.2, .5, 900)
    if kind == "press": return layer((S("switch_01", .5), 1, 0), (S("v2/wood_hit_02", .7), .7, 0))
    if kind == "switch": return reverb(layer((S("switch_01", .55), 1, 0), (S("v2/footstep_wood_02", .8), .4, 0)), rng, .6, .15, 1500)
    if kind == "relay": return reverb(layer((S("v2/hit_02", .5), 1, 0), (S("slam_02", .5), .5, 0)), rng, 1.2, .3, 700)
    if kind == "lamps": g = (0, -9, -2, -14, -4, -7); return reverb(many(at, lambda i: layer((S("v2/hit_02", .62 - .05 * i), 1, 0), (S("slam_02", .55 + .03 * (i % 3)), .5, 0)), rng, lambda i: g[i % 6]), rng, 1.2, .35, 700)
    if kind == "powerdown":  # a recorded machine that runs down: slower, lower, softer
        n = int((secs if secs != 1.0 else 1.5) * SR); x = raw("v2/loop_machine_01"); pos = np.cumsum(np.linspace(.9, .28, n)); return fades(np.interp(pos % (len(x) - 1), np.arange(len(x)), x) * np.linspace(1, 0, n) ** 1.5, .06, .1)
    if kind == "pops": tone = (.62, .72, .55, .66, .5, .78); lev = (0, -3, -1, -4, -6, -8); return many(at, lambda i: layer((S("plop_02", r * tone[i % 6]), 1, 0), (S("plop_01", r * tone[(i + 2) % 6] * .9), .4, .02)), rng, lambda i: lev[i % 6])
    if kind == "block": return layer((S("v2/wood_hit_02", r * .85), 1, 0), (S("v2/hit_02", r), .35, 0))
    if kind == "crash": return layer((S("slam_02", .7), 1, 0), (S("v2/wood_hit_02", .55), .8, 0), (S("v2/hit_01", .55), .6, 0), (fades(speed(raw("splash_01"), .42), .1, .3), .12, .06), (fades(speed(raw("splash_02"), .5), .15, .3), .08, .25))
    if kind == "thud": return reverb(layer((S("slam_02", .6), 1, 0), (S("k/dropLeather", .6), .6, 0), (S("v2/wood_hit_02", .5), .6, 0)), rng, .8, .2, 900)
    if kind == "sub": return reverb(layer((S("explosion", .5), 1, 0), (S("k/dropLeather", .5), .5, 0)), rng, .7, .15, 260)
    if kind == "cup": return layer((S("hit_04", .62), 1, 0), (fades(speed(raw("k/cloth2"), .6), .1, .2), .3, 0))
    if kind == "fence": return reverb(many(at, lambda i: layer((S(("v2/wood_hit_02", "v2/wood_hit_01", "v2/footstep_wood_04")[i % 3], rng.uniform(.62, .95)), 1, 0), (S("k/dropLeather", rng.uniform(.6, .8)), .4, 0)), rng, lambda i: rng.uniform(-9, 0)), rng, .5, .12, 900)
    if kind in ("pass", "passes"):  # an engine that comes and goes: louder in the middle, its note falls as it goes by
        o = np.zeros((int((at[-1] / FPS + 3) * SR), 2)); n = int((secs if kind == "pass" else 1.0) * SR); pk = peak if kind == "pass" else .5
        for i, f in enumerate(at):
            q = np.cumsum(np.interp(np.linspace(0, 1, n), [0, pk - .15, pk + .15, 1], [1.0, .97, .84, .8]) * (.95 + .09 * i)); m = raw("v2/loop_machine_01"); w = filt(seg("src/river_flow.mp3", n, rng), 150, 1300); y = unit(np.interp((q + rng.uniform(0, len(m))) % (len(m) - 1), np.arange(len(m)), m)) + unit(w) * .5; y = y * hump(n, pk) ** 1.5; d = (-1) ** i * np.linspace(-.6, .6, n); s = int(f / FPS * SR) + (0 if kind == "pass" else SR // 2 - n // 2); put(o, np.column_stack([y * np.sqrt(1 - d), y * np.sqrt(1 + d)]) * db(-2 * i), s)
        return o
    if kind == "gust": n = int(secs * SR); return np.column_stack([filt(seg("src/storm_arwen.mp3", n, rng), 60, hi) for _ in "lr"]) * hump(n, peak)[:, None]
    if kind == "paws":  # rubber soles. A real walk is not a metronome: every foot has its own weight, about a third are too soft to notice, none sounds like the one before
        w = (0, -6, -3, -9); state = [99, 0]
        def gain(i):
            if i and at[i] - at[i - 1] > 20: state[1] = 0
            skip = rng.random() < (.62 if low else .42) and state[1] < 2; state[1] = state[1] + 1 if skip else 0; near_ = 0 if not near or f0 + at[i] >= near else -6 - 3 * (1 - i / 20)
            return None if skip else w[int(rng.integers(4))] + rng.uniform(-2, 1) + near_ + (0 if swell != "up" else -7 * (1 - i / max(1, len(at) - 1)))
        def make(i):
            c = [k for k in range(len(WOOD)) if k != state[0]]; state[0] = int(rng.choice(c)); return filt(layer((S(WOOD[state[0]], rng.uniform(.55, .85)), 1, 0), (S("k/dropLeather", rng.uniform(.6, .9)), .5, 0)), 60, 420 if low else rng.uniform(650, 1200), 1)
        return reverb(many(at, make, rng, gain), rng, .7, .16, 800)
    if kind == "steps":
        q = [0]
        def make(i): q[0] = int(rng.choice([k for k in range(10) if k != q[0]])); v = rng.uniform(.88, 1.12); return layer((S(f"k/footstep0{q[0]}", (.55 if heavy else .72) * v), 1, 0), (S(WOOD[int(rng.integers(3))], (.5 if heavy else .8) * v), .6, 0))
        return reverb(many(at, make, rng, lambda i: rng.uniform(-4, 0) + (0 if swell != "up" else -8 * (1 - i / max(1, len(at) - 1)))), rng, .8, .18, 900)
    raise KeyError(kind)
def beat(x):
    """Grid of a piece: (seconds of the first beat, length of a beat), from its onsets between 150 Hz and 1 kHz."""
    y = filt(x.astype(float), 150, 1000); e = np.sqrt((y[:len(y) // 480 * 480].reshape(-1, 480) ** 2).mean(1)); o = np.maximum(0, np.diff(np.log(e + 1e-4))); o = ndimage.uniform_filter1d(o - o.mean(), 3); best = max((np.interp(np.arange(p, len(o) - 1, T), np.arange(len(o)), o).mean(), p, T) for T in np.arange(43.5, 47, .02) for p in np.arange(0, T, 1.0)); return best[1] / 100, best[2] / 100
def heartbeat(rng):
    """Two soft beats, the second lower in level: slowed leather and wood under 260 Hz, with a little body so that a phone is not left with nothing."""
    h = lambda q: filt(layer((strike(speed(raw("k/dropLeather"), q)), 1, 0), (strike(speed(raw("v2/wood_hit_01"), q * .8)), .8, 0)), 45, 260); x = np.zeros(int(.9 * SR)); put(x, unit(h(rng.uniform(.5, .56))), 0); put(x, unit(h(rng.uniform(.58, .64))) * db(-5 + rng.uniform(-1, 1)), int(.27 * SR)); return x


# ================================================================== ambience beds (stereo). Recordings only; the two channels are different stretches.
def amb(kind, n, rng):
    t = np.arange(n) / SR; N = lambda x: x / rms(x); slow = lambda: sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) for f in (.043, .071, .113)) / 3
    pair = lambda f: np.column_stack([f(), f()]); wind = lambda lo, hi: N(filt(seg("src/storm_arwen.mp3", n, rng), lo, hi)) * (1 + .3 * slow()) + N(filt(seg("src/park_wind.wav", n, rng), lo * 1.5, hi)) * .35
    if kind == "room": return pair(lambda: wind(70, 420))
    if kind == "plain": return pair(lambda: wind(90, 900))
    if kind == "fire": return pair(lambda: wind(80, 600))
    if kind == "morning": return pair(lambda: N(filt(seg("src/autumn_forest.mp3", n, rng), 150, 1500)) * .7 + wind(100, 800) * .7)
    if kind == "harbour": return pair(lambda: N(filt(seg("src/river_flow.mp3", n, rng), 110, 1300)) * .7 + N(filt(seg("src/river_waves.mp3", n, rng), 90, 1000)) * .8)
    if kind == "engine": return pair(lambda: N(filt(sum(seg("v2/loop_machine_01", n, rng, r) for r in (.71, .83, .97)), 60, 420)) * (1 + .5 * slow()))
    raise KeyError(kind)


def seg(name, n, rng, r=1.0):
    """A random stretch of a long recording (looped with a long crossfade only when it is shorter than needed)."""
    x = raw(name)
    if r != 1: x = _cache.setdefault((name, r), speed(x, r))
    if len(x) > n + SR: i = int(rng.uniform(0, len(x) - n - 1)); return np.array(x[i:i + n])
    m = 3 * SR if len(x) > 12 * SR else len(x) // 5; o = np.zeros(n + m); c = fades(x, m / SR, m / SR); k = rng.uniform(0, .8) * (len(x) - 2 * m); i = -int(k)
    while i < n: put(o, c[max(0, -i):], max(i, 0)); i += len(c) - m
    return o[:n]
def voices(name, n, rng, lo, hi, k):
    """Many slowed copies at different places: no word can be made out."""
    return sum(seg(name, n, rng, round(lo + (hi - lo) * j / (k - 1), 2)) * rng.uniform(.6, 1) for j in range(k))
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


def words(act, level, v, rel=18):
    """act without the fading tails: stretches of 30 ms or more, over 18 dB under the speaking level, that run into silence. Soft sounds inside a phrase stay."""
    w = act.copy()
    for a, b in intervals((level < v - rel) & act):
        if b - a >= 3 and (b >= len(act) or not act[b] or level[a:b].min() < -50): w[a:b] = False
    return w
def duck(pv, pt, pm, act, word, capc, V, keep, stop, still=()):
    """Gain of the background in dB (10 ms steps). In the middle of phrases exactly as in draft 3. Around phrase ends: only words count as speech, not their fading tails, the gain moves slowly, and a dip that is much deeper than its surroundings is filled as far as the 11 dB allow.
    pv, pt, pm = power of voice, background, background in mono. keep = stretches left as they were (the fall into s39)."""
    nc = len(act); hann = lambda k: np.hanning(k) / np.hanning(k).sum(); bs = np.sqrt(np.maximum(pt, mean_(pt, 20)))
    def first(cap): g = np.minimum(1, cap / (bs + 1e-9)); g = np.minimum(ndimage.minimum_filter1d(np.where(act, g, 1), 7), g); return 20 * np.log10(ndimage.uniform_filter1d(g, 5) + 1e-12)
    def need(m, target, h, step=4):   # how much every half second with speech is still short of the target
        q = pt * 10 ** (h / 10) * m; cm, cv, cb = (np.concatenate([[0], np.cumsum(x)]) for x in (m, pv * m, q)); f = np.zeros(nc)
        for i in range(0, nc - 50, step):
            if cm[i + 50] - cm[i] >= 25: f[i:i + 50] = np.minimum(f[i:i + 50], 10 * np.log10((cv[i + 50] - cv[i] + 1e-15) / (cb[i + 50] - cb[i] + 1e-15)) - target)
        return np.where(ndimage.maximum_filter1d(m.astype(np.uint8), 5) > 0, f, 0) if m is word else f   # the pause after the last word is free again at once
    old = first(capc)
    for _ in range(2): old = old + 20 * np.log10(ndimage.uniform_filter1d(ndimage.minimum_filter1d(10 ** (need(act, 11.5, old) / 20), 9), 9))
    z = np.zeros(nc)
    for a, b in intervals(act & ~word) + [(b, b) for _, b in intervals(act)]: z[max(0, a - 60):b + 40] = 1
    z = np.clip(ndimage.uniform_filter1d(ndimage.maximum_filter1d(z, 21), 21), 0, 1); new = first(capc); free = np.ones(nc)
    for a, b in keep: free[a:b] = 0
    free[stop:] = 0; free = ndimage.uniform_filter1d(free, 21)
    for _ in range(10): new = new + need(word, 11.15, np.convolve(new, hann(45), "same"), 3)
    h = old * (1 - z) + np.convolve(new, hann(45), "same") * z; h = h + np.convolve(need(word, 11.15, h, 3), hann(15), "same")
    for _ in range(6):   # fill dips deeper than 7.5 dB under the median of the 4 s around them
        l = 10 * np.log10(mean_(pm * 10 ** (h / 10), 10) + 1e-12); med = ndimage.median_filter(l[::10], 41); d = np.clip(np.interp(np.arange(nc), np.arange(len(med)) * 10, med) - l - 7.5, 0, 4); d[:200] = 0
        for a, b in still: d[max(0, a - 40):b + 40] = 0   # a planned silence is not a dip: filling it lifted the floor to an audible hiss
        h = h + np.convolve(ndimage.maximum_filter1d(d, 9), hann(25), "same")
        for _ in range(4): h = h + np.convolve(need(word, 11.15, h, 3), hann(15), "same")
    return old * (1 - free) + h * free



# ================================================================== where each piece enters its track
_D = {}
def track(nm):
    """level and notes of a track every 0.1 s, and where it whistles"""
    if nm not in _D:
        z = EP / "out/_mus" / (nm + ".npz")   # measured once per track
        if z.exists(): d = np.load(z); _D[nm] = (float(d["ln"]), d["l"], d["C"], d["bad"]); return _D[nm]
        from scan_music import thin
        m = load_audio_stereo(EP / "audio/music_src" / (nm + ".mp3")).mean(1).astype(np.float32); q = SR // 10; n = len(m) // q; l = 10 * np.log10(mean_((m[:n * q].reshape(n, q) ** 2).mean(1), 8) + 1e-9)
        f, t, S = signal.stft(m[::4], SR // 4, nperseg=8192, noverlap=8192 - SR // 40); P = np.abs(S); k = (f > 60) & (f < 2000); pc = np.round(12 * np.log2(f[k] / 261.63)).astype(int) % 12; p = np.sqrt(P[k]); p = np.maximum(p - np.median(p, 0), 0); C = np.array([p[pc == i].sum(0) for i in range(12)])
        tt, bad, _ = thin(m); _D[nm] = (len(m) / SR, l, C, np.interp(np.arange(n) / 10, tt, bad.astype(float))); z.parent.mkdir(parents=True, exist_ok=True); np.savez(z, **dict(zip(("ln", "l", "C", "bad"), _D[nm])))
    return _D[nm]
def notes(nm, a, b): c = track(nm)[2][:, max(0, int(a * 10)):int(b * 10) + 1].mean(1); c = c - c.mean(); return c / (np.linalg.norm(c) + 1e-9)
def fit(C):
    """Adds c['o'], the second of the track at which the piece starts: near the wanted one, notes agree with the piece before, no hole, no thin tone."""
    for i, c in enumerate(C):
        L = (c["b"] - c["a"]) / FPS; pv = C[i - 1] if i and C[i - 1]["b"] > c["a"] else None; ln, l, _, bad = track(c["track"]); ov = c["fi"]
        if c["want"] == "END": last = np.where(l > np.median(l) - 33)[0][-1] / 10; c["o"] = last - L + 1.0
        elif not c["rng"]: c["o"] = c["want"]
        else:
            best = None
            for d in np.arange(-c["rng"], c["rng"] + .01, .2):
                o = c["want"] + d
                if o < 0 or o + L > ln - 1: continue
                x = l[int(o * 10):int((o + L) * 10)]; med = np.median(x); hole = np.mean(np.maximum(0, med - 9 - x)); start = max(0, med - 7 - x[:20].mean()); th = bad[int(o * 10):int((o + L) * 10)].mean()
                agree = float(notes(pv["track"], pv["o"] + (c["a"] - pv["a"]) / FPS, pv["o"] + (c["a"] - pv["a"]) / FPS + ov) @ notes(c["track"], o, o + ov)) if pv else 0; s = agree - 1.2 * hole - .08 * start - 15 * th - .01 * abs(d)
                if best is None or s > best[0]: best = (s, float(o), hole, th)
            assert best, (c["track"], c["want"], "the track is too short for this stretch", L, ln); c["o"] = best[1]
        o = c["o"]; assert o >= 0, (c["track"], o); c["agree"] = round(float(notes(pv["track"], pv["o"] + (c["a"] - pv["a"]) / FPS, pv["o"] + (c["a"] - pv["a"]) / FPS + ov) @ notes(c["track"], o, o + ov)), 2) if pv else None; c["thin_pct"] = round(100 * float(bad[int(o * 10):int((o + L) * 10)].mean()), 1)
    return C


def main():
    T0 = time.time(); log = lambda *a: print(f"[{time.time() - T0:5.0f}s]", *a, flush=True); final = "--final" in sys.argv; frame = SR // FPS; H = SR // 100
    if final: assert not (w := [i for i in FRAMES_NEEDED if i not in FIXED]), "events still without an exact picture frame: " + ", ".join(w)
    MUSIC, BED, EV = cues(), beds(), events(); inrow = lambda f: next((r["id"] for r in SHOTS if r["start_frame"] <= f < r["end_frame"]), "end screen")
    for f, i, *_ in EV: assert 0 <= f < NF and (i in FIXED or inrow(f) == i[:3] or f - ROW[i[:3]]["end_frame"] < 15), (i, f, "outside its row")
    voice, sr = sf.read(str(EP / "audio/voice.wav"), dtype="float32", always_2d=True); assert sr == SR; n = len(voice); assert -SR < n - NF * frame < 10 * SR, "voice.wav and timeline.json do not belong together"
    n = NF * frame; assert len(voice) >= n or n - len(voice) < SR; assert rms(voice[n:]) < db(-60) if len(voice) > n else True, "voice.wav still speaks after the last film frame"; voice = np.concatenate([voice[:n], np.zeros((max(0, n - len(voice)), voice.shape[1]), np.float32)])   # the mix is exactly as long as the film
    voice = np.repeat(voice, 2, 1) if voice.shape[1] == 1 else voice
    for _, a, b, d in SHIFT:
        i, j, k = a * frame, b * frame, d * frame; x = fades(voice[i:j], .01, .01); assert rms(voice[i + k:i]) < db(-60), "the sentence would be moved onto speech"; voice[i:j] = 0; voice[i + k:j + k] += x
    i0, i1, sh, old = ECHO; i, j, k = int((i0 - .06) * SR), int((i1 + .28) * SR), int(sh * SR); x = fades(voice[i:j], .02, .10); a, b = int((min(old, i0 + sh) - .08) * SR), ROW["s49"]["end_frame"] * frame; voice[a:b] = 0; voice[i + k:j + k] += x   # the machine's line in s49
    voice = signal.sosfiltfilt(signal.butter(4, 15000, "low", fs=SR, output="sos"), voice, axis=0).astype(np.float32)   # four clicks of the voice generator, all above 14 kHz
    for rid, g in VOICE_SOFT.items():
        a, b = ROW[rid]["start_frame"] * frame, ROW[rid]["end_frame"] * frame; x = voice[a:b].astype(np.float64); b_, a_ = signal.iirpeak(3200, 1.2, fs=SR); y = x - signal.lfilter(b_, a_, x, axis=0) * (1 - db(g)); c = np.abs(x).max() * db(-2.5); y = np.where(np.abs(y) > c * .8, np.sign(y) * (c * .8 + c * .2 * np.tanh((np.abs(y) - c * .8) / (c * .2))), y); k = np.interp(np.arange(b - a), [0, 480, b - a - 480, b - a], [0, 1, 1, 0])[:, None]; voice[a:b] = (x * (1 - k) + y * k).astype(np.float32)
    for rid, g in VOICE_LIFT.items(): a, b = (at(rid) * frame, (at(rid.replace("<", ">")) + 14 if ":" in rid else ROW[rid]["end_frame"]) * frame); k = np.interp(np.arange(b - a), [0, 2400, b - a - 2400, b - a], [0, 1, 1, 0]); voice[a:b] *= (10 ** (g * k / 20))[:, None].astype(np.float32)
    vm = voice.mean(1); nc = n // H; lev = np.sqrt((vm[:nc * H].reshape(nc, H) ** 2).mean(1)); loud = np.sqrt(np.mean(lev[lev > db(-35)] ** 2)); act = lev > loud * db(-26)   # speech activity, 10 ms steps: pauses under 0.2 s belong to the phrase
    for a, b in intervals(~act):
        if b - a < 20: act[a:b] = True
    for a, b in intervals(act):
        if b - a < 5: act[a:b] = False
    V = float(np.sqrt(np.mean(lev[act] ** 2))); log(f"voice {n / SR:.3f}s, speaking level {20 * np.log10(V):.1f} dBFS, talking {act.mean() * 100:.0f}% of the time")
    cs = lambda f: int(round(f / FPS * 100)); up = lambda c: np.interp(np.arange(n), np.arange(nc) * H + H / 2, c).astype(np.float32)
    lift = np.zeros(nc); para = {round(p["start_s"], 2) for s in SHOTS for p in s["paras"]}   # how far the background may rise in each pause
    for a, b in intervals(~act): g = (b - a) / 100; lift[a + 14:max(a + 14, b - 14)] = 5.5 if g > 1.1 else 4.0 if any(abs(b / 100 - p) < .12 for p in para) else 2.0
    k = np.hanning(41); k /= k.sum(); lift = np.convolve(lift, k, "same"); lift[act & (lift < 1.0)] *= .5; end_i = int(TL["speech_end_s"] * 100); ramp = np.clip((np.arange(nc) - end_i) / 450, 0, 1); lift = np.where(np.arange(nc) > end_i, 5.5 * np.sin(ramp * np.pi / 2) ** 2, lift); lc = up(lift)

    # --- music
    fit(MUSIC); music = np.zeros((n, 2), np.float32); log("places in the tracks chosen")
    for c in MUSIC:
        src = load_audio_stereo(EP / "audio/music_src" / (c["track"] + ".mp3")).astype(np.float32); i0, i1 = c["a"] * frame, min(n, c["b"] * frame); Ln = i1 - i0; o = int(c["o"] * SR); m = src.mean(1)
        if c["fi"] <= .6 and o > SR: e = np.sqrt(mean_(m[o - SR:o + SR] ** 2, 960)); d = e[1440:] - e[:-1440]; o = o - SR + int(np.argmax(d)) + 480   # a hard entry starts just before a strong beat
        c["o"] = round(o / SR, 1); src = np.vstack([src, np.zeros((max(0, o + Ln - len(src)), 2), np.float32)]); sg = src[o:o + Ln].copy(); del src; sg -= (filt(sg, hi=95, order=1) * .45).astype(np.float32)   # less sub-bass, so that the piece is still there on a phone
        if c["track"] == "Clean Soul": sg -= (filt(sg, hi=260, order=1) * .7).astype(np.float32); sg += (filt(sg, 700, 3500, 1) * .8).astype(np.float32)   # an electric piano that lives under 250 Hz: gone on a phone without this
        if c["track"] in SOFTEN: f_, q_, g_ = SOFTEN[c["track"]]; b_, a_ = signal.iirpeak(f_, q_, fs=SR); sg -= (signal.lfilter(b_, a_, sg, axis=0) * (1 - db(g_))).astype(np.float32)
        q = Ln // H; w = k_weight(sg).mean(1)[:q * H].reshape(q, H); p = (w ** 2).mean(1); r = np.sqrt(mean_(p, 700, mode="nearest")); r = np.maximum(r, r.max() * .12); end = c["want"] == "END"
        g = (np.median(r) / r) ** (.25 if end else .7); e = np.sqrt(mean_(p, 90, mode="nearest")) * g; li = ndimage.uniform_filter1d(np.clip(np.median(e) * db(-4) / np.maximum(e, 1e-9), 1, db(12)), 60)   # ride slow swings, bring a thin place up by at most 12 dB
        if end: li[-1200:] = 1   # the last 12 s die away as written
        g = g * li; sg *= np.interp(np.arange(Ln), np.arange(q) * H, g).astype(np.float32)[:, None]; sg *= V / np.sqrt(np.mean(p * g ** 2)) * db(c["level"] + 1.5)
        na, nb = int(max(c["fi"], .01) * SR), int(max(c["fo"], .01) * SR); sg[:na] *= np.sin(np.linspace(0, np.pi / 2, na))[:, None].astype(np.float32); sg[-nb:] *= np.cos(np.linspace(0, np.pi / 2, nb))[:, None].astype(np.float32); put(music, sg, i0)
    pulse = np.zeros((n, 2), np.float32); hrng = np.random.default_rng(66)
    for a, b, level in HEART:
        a, b = at(a) / FPS, at(b) / FPS; c = next(c for c in MUSIC if c["track"] == "The Lift" and c["a"] / FPS <= a < c["b"] / FPS); t0 = c["a"] / FPS; src = load_audio_stereo(EP / "audio/music_src/The Lift.mp3").mean(1)[int(c["o"] * SR):int((c["o"] + (c["b"] - c["a"]) / FPS) * SR)]; p, T = beat(src); t = t0 + p; k = 0
        while t < b - .3:
            if t >= a and k % 2 == 0: x = unit(heartbeat(hrng)) * V * db(level + hrng.uniform(-1.5, .5)) * min(1, .6 + .4 * (t - a) / 3); put(pulse, np.column_stack([x, x]).astype(np.float32), int((t - PRE) * SR))
            t += T; k += t >= a
        log(f"heartbeat {a:.1f}-{b:.1f} s, one every {2 * T:.3f} s")
    music += pulse; pulse_db = {f"{a}": round(20 * np.log10(rms(pulse[at(a) * frame:at(b) * frame]) / V), 1) for a, b, _ in HEART}; log("heartbeat under speaking level (dB)", pulse_db)
    for a, b, f in SILENCES:   # a planned silence belongs to it alone
        i, j, m = a * frame, b * frame, int(f * SR); music[i + m:j] = 0
    b_, a_ = signal.iirpeak(2300, .9, fs=SR); music -= (signal.lfilter(b_, a_, music, axis=0) * (1 - db(-4.5))).astype(np.float32); music *= (10 ** (lc / 20))[:, None]   # room for consonants
    for a, s_, g, e_ in TUCK: i = at(a) * frame; j = i + int(s_ * SR); q = int(e_ * SR); music[i - q:j + 2 * q] *= db(np.interp(np.arange(i - q, j + 2 * q), [i - q, i, j, j + 2 * q], [0, g, g, 0]))[:, None].astype(np.float32)
    f = int(1.5 * SR); music[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None].astype(np.float32); log("music", len(MUSIC), "pieces")

    # --- ambience: rises half as much as the music in pauses
    bed = np.zeros((n, 2), np.float32); rng = np.random.default_rng(2034)
    for a, b, kind, level, fd, note in BED: b = min(b, NF); assert b > a, (note, a, b); x = filt(np.nan_to_num(amb(kind, (b - a) * frame, np.random.default_rng([a, b, len(kind)]))), 40); fd = min(fd, (b - a) / FPS / 3); put(bed, fades(x / rms(x.mean(1)) * V * db(level), fd, fd).astype(np.float32), a * frame)
    hush = np.ones(nc)
    for a, b, f in SILENCES: hush[cs(a) + int(f * 100):cs(b)] = 0; hush[cs(a):cs(a) + int(f * 100)] = np.minimum(hush[cs(a):cs(a) + int(f * 100)], np.cos(np.linspace(0, np.pi / 2, int(f * 100)))); hush[cs(b):cs(b) + 100] = np.minimum(hush[cs(b):cs(b) + 100], np.sin(np.linspace(0, np.pi / 2, 100)))
    bed *= (up(hush) * 10 ** (lc * .5 / 20))[:, None]
    for i in range(0, n, SR * 60): m = min(SR * 60, n - i); bed[i:i + m] += (filt(rng.standard_normal((m, 2)), 80, 1200) * db(-66) * 3).astype(np.float32)   # very low air, so that a silence is a quiet room and not a dead file
    f = int(3 * SR); bed[-f:] *= np.linspace(1, 0, f)[:, None].astype(np.float32); log("ambience", len(BED), "beds")

    # --- events
    ev, late = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32); CLIP = {}; UNDER = []
    for f0, i, kind, level, pan, note, o in EV:
        if "under" in o and act[cs(f0):cs(f0) + 15].mean() > .3: level = o["under"]; UNDER.append(i)   # the door lands on a word: the words win
        x = event(i, kind, o) * V * db(level) * np.sqrt([1 - pan, 1 + pan])
        if o.get("late"):   # full size until the first word, then under it
            q = np.where(act[cs(f0) + 3:])[0]; t1 = (max(.12, (q[0] + 3) / 100) if len(q) else 9) + PRE; x = x * np.interp(np.arange(len(x)) / SR, [0, max(.1, t1 - .03), t1 + .08, t1 + 1.2], [1, 1, db(-24), db(-28)])[:, None]
        x = x.astype(np.float32); top = bool(o.get("late") or o.get("over")); ld = lead(kind, o, x); CLIP[i] = (max(0, f0 * frame - ld), x, top); put(late if top else ev, x, f0 * frame - ld)
    pw = lambda x: np.sqrt(mean_((x[:nc * H].reshape(nc, H, 2) ** 2).mean((1, 2)), 5)); near = ndimage.maximum_filter1d(act.astype(np.uint8), 11) > 0; evg = np.where(near, np.minimum(1, V * db(-CAP_DB - 2) / (ndimage.maximum_filter1d(pw(ev), 9) + 1e-9)), 1); evg = up(ndimage.uniform_filter1d(ndimage.minimum_filter1d(evg, 5), 9))[:, None]; ev *= evg   # under words an event keeps its place first, so that it never pushes the music down with it
    push = np.clip(20 * np.log10(ndimage.maximum_filter1d(pw(ev + late), 25) / V + 1e-9) + 8, 0, 2); music *= (10 ** (-up(ndimage.uniform_filter1d(push, 31)) / 20))[:, None]; log("events", len(EV), "placed")

    # --- hold the whole background under the words
    amb_ = bed + ev; plain = amb_.mean(1) / (10 ** (lc * .5 / 20)); mplain = music.mean(1) / (10 ** (lc / 20)); tot = music + amb_; P = lambda x: (x[:nc * H].astype(np.float32).reshape(nc, H, -1) ** 2).mean((1, 2))
    vp = P(voice) * act; vs = np.sqrt(mean_(vp, 50) / np.maximum(ndimage.uniform_filter1d(act.astype(float), 50), .02)); vs = ndimage.minimum_filter1d(np.where(act, np.clip(vs, V * db(-6), V * 1.3), V), 25)
    nxt = np.full(nc, 999.0); idx = np.where(act)[0]; q = np.searchsorted(idx, np.arange(nc)); ok = q < len(idx); nxt[ok] = (idx[q[ok]] - np.arange(nc)[ok]) / 100; capc = np.where(act, vs * db(-CAP_DB), V * db(np.minimum(8, -CAP_DB + 48 * nxt)))
    level = 10 * np.log10(mean_(P(voice), 5) + 1e-12); word = words(act, level, 20 * np.log10(V)); hgain = duck(P(voice), P(tot), (tot[:nc * H].mean(1).reshape(nc, H) ** 2).mean(1), act, word, capc, V, [], int((n / SR - 14) * 100), [(cs(a), cs(b)) for a, b, _ in SILENCES])
    held = 100 * np.mean(hgain[act] < -3); gg = up(10 ** (hgain / 20))[:, None]; tot *= gg; amb_ *= gg; tot += late; amb_ += late; log(f"background held back by more than 3 dB in {held:.0f}% of speech time")

    # --- master: one gain, one true-peak limiter
    assert np.isfinite(tot).all(), "not a number in the background"
    gain = db(LUFS - lufs(voice + tot))
    for _ in range(4): out, red = limit((voice + tot) * gain, db(TP)); d = LUFS - lufs(out); gain *= db(d); log(f"loudness off by {d:.2f} LU");
    out, red = limit((voice + tot) * gain, db(TP))
    if HOLD and "--no-hold" not in sys.argv:
        h = int(HOLD[1] * SR); m = int(.3 * SR); old = sf.read(str(EP / HOLD[0]), dtype="float64", stop=h + m, always_2d=True)[0]; diff = 20 * np.log10(rms(out[:h] - old[:h]) + 1e-9); log(f"first {HOLD[1]:.0f} s kept from {HOLD[0]}; the new mix differs from it there by {diff:.0f} dBFS"); assert diff < -45, "the start of the film has changed: use --no-hold or change HOLD"
        out = out.astype(np.float64); w = np.linspace(0, 1, m)[:, None]; out[h:h + m] = old[h:] * (1 - w) + out[h:h + m] * w; out[:h] = old[:h]
    p = EP / ("audio/master.wav" if final else f"audio/master{TAG}.wav"); sf.write(str(p), np.clip(out, -.98, .98), SR, subtype="PCM_24"); log(p.name, "written")
    G = (gain * red)[:, None].astype(np.float32); b2 = (tot * G).astype(np.float32); a2 = (amb_ * G).astype(np.float32); v2 = voice * G; del tot, amb_
    tmp = EP / "audio/_bed.wav"; sf.write(str(tmp), b2, SR, subtype="PCM_24"); subprocess.run([str(FFMPEG), "-y", "-v", "error", "-i", str(tmp), "-b:a", "192k", str(EP / f"audio/bed_only{TAG}.mp3")], check=True); tmp.unlink()
    if "--qa" in sys.argv: qa_files(b2, a2, bed * gg * G, CLIP, evg * gg * G, G, EV, out)

    # --- measure (voice and background after the same gain and limiter)
    pv, pb = P(v2), P(b2); res = {}
    def snr(win):
        o = []
        for i in range(0, nc - win, max(1, win // 4)):
            m = word[i:i + win]
            if m.mean() >= .5: o.append((10 * np.log10(pv[i:i + win][m].mean() / (pb[i:i + win][m].mean() + 1e-15)), i / 100))
        return sorted(o)
    s5, s2 = snr(50), snr(200); eb = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(p), "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]; val = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", eb)[1])
    bm = b2.mean(1); mu = (b2 - a2).mean(1); joins = sorted({f for c in MUSIC for f in (c["a"], c["b"])} | {f for x in BED for f in x[:2]}); joins = [f for f in joins if 0 < f < NF - 20]; clicks = []
    for f in joins:   # biggest sample step within 15 ms of every edge, against the 20th biggest within 3 s around it
        c = f * frame; h = min(3 * SR, c, len(bm) - c); d = np.abs(np.diff(bm[c - h:c + h])); w = int(.015 * SR); far = np.sort(np.concatenate([d[:h - w], d[h + w:]]))[-20]
        if (near_ := d[h - w:h + w].max()) > 2 * far and near_ > .01: clicks.append((f, round(float(near_), 3)))
    L = lambda x, a, b: 20 * np.log10(rms(x[max(0, int(a * SR)):int(b * SR)]) + 1e-9); steps = []
    for x, c in zip(MUSIC, MUSIC[1:]):   # hard jumps: level of the music alone (before the lifts and the ducking) 2 s before against 2 s after each change
        if x["b"] <= c["a"]: continue
        s = c["a"] / FPS; e = x["b"] / FPS; d = L(mplain, e, e + 2) - L(mplain, s - 2, s); low = min(L(mplain, t, t + .4) for t in np.arange(s, e, .2)) - min(L(mplain, s - 2, s), L(mplain, e, e + 2)); steps.append(dict(at_s=round(c["change"] / FPS, 1), to=c["track"], level_step_db=round(d, 1), dip_in_overlap_db=round(low, 1), notes_agree=c["agree"], overlap_s=round(e - s, 1)))
    from quiet import stretches, dips
    fade0 = min(n / SR - 8, TL["speech_end_s"] + 6); plan = [(a / FPS, b / FPS) for a, b, _ in SILENCES]; free = lambda S: [s for s in S if not (s[0] < .6 or any(a - .3 < s[0] and s[0] + s[1] < b + 1.3 for a, b in plan))]
    sil = [(round(t[0], 1), t[1]) for t in stretches(bm, QUIET["bed"][0], .3, fade0) if t not in free([t]) and t[0] > .6]; sil_m = [(round(t[0], 1), t[1]) for t in stretches(mu, QUIET["music"][0], .3, fade0) if t not in free([t]) and t[0] > .6]
    res.update(file=p.name, draft=not final, duration_s=round(n / SR, 3), speech_over_bed_min_db_500ms=round(s5[0][0], 1), at_s=s5[0][1], windows_checked=len(s5), five_worst=[(round(a, 1), b) for a, b in s5[:5]], median_db=round(s5[len(s5) // 2][0], 1), speech_over_bed_min_db_2s=round(s2[0][0], 1), integrated_lufs=val("I"), true_peak_dbtp=val("Peak"), lra=val("LRA"), samples_at_full_scale=int((np.abs(out) >= .98).sum()), limiter_max_reduction_db=round(-20 * np.log10(red.min()), 1), limiter_active_pct=round(100 * float(np.mean(red < .98)), 2), held_back_over_3db_pct_of_speech=round(held, 1),
               joins_checked=len(joins), clicks_at_joins=clicks, music_changes=steps, planned_silences_background_s=sil, planned_silences_music_s=sil_m, holes_background=free(stretches(bm, *QUIET["bed"], fade0)), holes_music=free(stretches(mu, *QUIET["music"], fade0)), dips_over_10_db=[d for d in dips(bm, 10, fade0) if not any(a - 2.2 < d[0] < b + 2.2 for a, b in plan)],
               events_placed=len(EV), sync=sync(CLIP, EV), events_with_guessed_frame=[i for i in FRAMES_NEEDED if i not in FIXED], voice_rows_raised_db=VOICE_LIFT, slams_held_back_because_they_land_on_a_word=UNDER, used_sfx=sorted(USED), music=[{k: (round(v, 1) if isinstance(v, float) else v) for k, v in dict(track=c["track"], chapter=c["chapter"], in_s=c["a"] / FPS, out_s=c["b"] / FPS, from_s=c["o"], to_s=c["o"] + (c["b"] - c["a"]) / FPS, level=c["level"], thin_pct=c["thin_pct"], notes_agree=c["agree"], why=c["why"]).items()} for c in MUSIC], events=[dict(id=i, film_frame=f, kind=k, level=l, note=t) for f, i, k, l, _, t, _ in EV])
    rows = audit(b2, a2, plain, late); res["audit_flags"] = [f"{r['row']}: {', '.join(r['flags'])}" for r in rows if r["flags"]]
    res["gates"] = {"speech 11 dB or more over the background": s5[0][0] >= 11, "-14 LUFS": abs(res["integrated_lufs"] - LUFS) <= .3, "true peak -2 dBTP or lower": res["true_peak_dbtp"] <= -2, "exactly as long as the film (timeline.json)": sf.info(str(p)).frames == TL["total_frames"] * frame, "nothing clipped": res["samples_at_full_scale"] == 0, "no clicks at joins": not clicks, "no hole in the background": not res["holes_background"], "no hole in the music": not res["holes_music"],
                    "planned silences 2 s or shorter": len(sil) == 2 and max(t[1] for t in sil) <= SILENCE_MAX, "no hard jump in the music (step 5 dB, dip 7 dB)": all(abs(s["level_step_db"]) <= 5 and s["dip_in_overlap_db"] >= -7 for s in steps), "audit clean": not res["audit_flags"]}
    res["gates"] = {k: bool(v) for k, v in res["gates"].items()}; (EP / f"audio/mix_report{TAG}.json").write_text(json.dumps(res, indent=1, default=float, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("music", "used_sfx", "events", "events_with_guessed_frame", "music_changes")}, indent=1, default=float)); [print(s) for s in steps]; credits(); text(res); picture(b2, SHOTS, NF); subprocess.run([str(FFMPEG), "-y", "-v", "error", "-i", str(p), "-b:a", "192k", str(p.with_name(p.stem + "_preview.mp3"))], check=True)
    bad = [k for k, v in res["gates"].items() if not v]; log("FAILED: " + "; ".join(bad) if bad else "all gates passed", "- done"); sys.exit(1 if bad else 0)


def sync(clip, EV):
    """Every single hit against its picture frame: ms between the frame and the loudest 10 ms near it (before the ducking)."""
    off, quiet = {}, 0
    for f0, i, kind, lev, pan, note, o in EV:
        if kind not in STRUCK: continue
        s, x, _ = clip[i]; m = np.abs(x).mean(1); e = ndimage.uniform_filter1d(m, 480); top = e.max(); A = o["at"]
        for k, f in enumerate(A):
            if k in MUTE.get(i, ()): quiet += 1; continue
            c = (f0 + f) * SR // FPS - s; h = int(min([.13] + [abs(f - g) / FPS / 2 for g in A if g != f]) * SR); w = e[max(0, c - h):c + h]
            if not len(w) or w.max() < top * db(-26) or e[max(0, c - 2400):c + 2400].max() < .5 * w.max(): quiet += 1; continue   # silent on purpose, or covered by the hit beside it
            off[f"{i}#{k + 1}" if len(A) > 1 else i] = round(1000 * (max(0, c - h) + int(w.argmax()) - c) / SR)
    v = np.array(list(off.values())); return dict(hits_checked=len(v), left_soft_or_silent=quiet, median_ms=float(np.median(v)), worst_ms=int(np.abs(v).max()), more_than_one_frame_off={k: a for k, a in off.items() if abs(a) > 34})
def qa_files(b2, a2, bed, clip, evgain, G, EV, out):
    """Stems at film level, every event as it sits in the film, and a design file: the input of the real-sound skill's qa.py."""
    d = EP / "out/audio_qa"; (d / "ev").mkdir(parents=True, exist_ok=True); W = lambda f, x: sf.write(str(d / f), x, SR, subtype="FLOAT"); W("music.wav", b2 - a2); W("amb.wav", bed.astype(np.float32)); W("sfx.wav", (a2 - bed).astype(np.float32)); trace, pl, sam, place = [], [], {}, []
    for f0, i, kind, lev, pan, note, o in EV:
        s, x, late = clip[i]; x = x[:len(b2) - s]; g = (G if late else evgain)[s:s + len(x)]; x = (x * g).astype(np.float32); W(f"ev/{i}.wav", x); sam[i] = dict(file=str(d / f"ev/{i}.wav"), fade_in=0, fade_out=0); long = kind in ("gust", "powerdown", "alarm", "gold", "pass", "passes", "slide", "call")
        place.append(dict(sample=i, at=(s / SR if long else f0 / FPS), align="start" if long else "attack")); trace.append(dict(bus="sfx", sample=i, start=s, n=len(x), gain=1.0, pan=0.0, kind="place")); pl.append(dict(t=f0 / FPS, event=None, kind="place", sample=i, gain_db=0, bus="sfx"))
    json.dump(dict(samples=sam, place=place, master=dict(lufs=LUFS)), open(d / "design.json", "w")); json.dump(trace, open(d / "adds.json", "w")); json.dump(dict(placements=pl, unsounded_events=[]), open(d / "mix_report.json", "w")); json.dump(dict(fps=FPS, events=[]), open(d / "cues.json", "w"))


# ================================================================== background-alone audit
def repeat(x):
    """Does a sound come back at a steady distance? Autocorrelation of the 100 Hz loudness curve in four bands, lags 0.12-8 s. 0 = never, 1 = a perfect loop."""
    best = (0, 0, "")
    for nm, lo, hi in (("low", 60, 300), ("mid", 300, 1200), ("high", 1200, 4000), ("top", 4000, 12000)):
        y = filt(x, lo, hi, 3); q = len(y) // 480
        if rms(y) < db(-66): continue   # too soft to hear in this band
        e = np.log(np.sqrt((y[:q * 480].reshape(q, 480) ** 2).mean(1)) + 1e-6); e -= ndimage.uniform_filter1d(e, 150)
        if q < 200 or e.std() < .12: continue   # less than about 1 dB of movement: nothing to repeat
        c = signal.fftconvolve(e, e[::-1])[q - 1:]; lag = np.arange(12, min(800, int(q / 2.5))); c = c[lag] / (c[0] * (1 - lag / q) + 1e-9); pk = signal.find_peaks(c, prominence=.15)[0]   # a real repeat stands out from the lags around it; the smooth shoulder of slow wind does not
        if len(pk) and c[pk].max() > best[0]: i = pk[c[pk].argmax()]; best = (float(c[i]), lag[i] / 100, nm)
    return best
def lines(x):
    """Share of the time with a narrow tone above 1.2 kHz that holds 0.6 s and is loud enough to notice (over -58 dBFS), with its pitch."""
    from scan_music import thin
    t, bad, fr = thin(x); q = 4096; m = min(len(bad), len(x) // q); lv = 20 * np.log10(np.sqrt((filt(x, 1200)[:m * q].reshape(m, q) ** 2).mean(1)) + 1e-9); bad = bad[:m] & (lv > -58); return 100 * bad.mean(), float(np.median(fr[:m][bad])) if bad.any() else 0.0
def audit(b2, a2, plain, late):
    """Scene by scene, the background without the voice."""
    frame = SR // FPS; rows = []; plain = plain + late.mean(1)
    for rid, a, b in [(s["id"], s["start_frame"], s["end_frame"]) for s in SHOTS] + [("end screen", SHOTS[-1]["end_frame"], NF)]:
        x = b2[a * frame:b * frame].mean(1); y = a2[a * frame:b * frame].mean(1); f, S = signal.welch(x, SR, nperseg=8192); T = S.sum(); band = [round(100 * S[(f >= lo) & (f < hi)].sum() / T) for lo, hi in ((0, 120), (120, 500), (500, 2000), (2000, 5000), (5000, 24000))]
        th, hz = lines(x); ra = repeat(plain[a * frame:b * frame]); rm = repeat((x - y).astype(float)); lv = 20 * np.log10(np.sqrt((x[:len(x) // 4800 * 4800].reshape(-1, 4800) ** 2).mean(1)) + 1e-9); phone = 10 * np.log10(S[(f >= 300) & (f < 6000)].sum() * (f[1] - f[0]) + 1e-12); fl = []
        if th > 5: fl.append(f"thin tone {hz:.0f} Hz in {th:.0f}% of the row")
        if ra[0] > .45 and rms(y) > db(-55): fl.append(f"effects repeat every {ra[1]:.2f} s ({ra[2]}, {ra[0]:.2f})")
        if band[3] + band[4] > 12: fl.append(f"{band[3] + band[4]}% of the energy is above 2 kHz")
        if phone < -56: fl.append(f"almost nothing of it left on a phone ({phone:.0f} dBFS between 300 Hz and 6 kHz)")
        rows.append({"row": rid, "start_s": round(a / FPS, 1), "bed_dbfs": round(20 * np.log10(rms(x) + 1e-9), 1), "loudest_100ms_dbfs": round(float(lv.max()), 1), "ambience_dbfs": round(20 * np.log10(rms(y) + 1e-9), 1), "bands_pct_120_500_2k_5k_up": band, "phone_band_dbfs": round(float(phone), 1), "thin_pct": round(float(th), 1), "thin_hz": round(hz), "effects_repeat": round(ra[0], 2), "effects_repeat_lag_s": ra[1], "music_pulse": round(rm[0], 2), "music_pulse_lag_s": rm[1], "flags": fl})
    T = ROW["s24"]; x = b2[T["start_frame"] * frame:T["end_frame"] * frame].mean(1).astype(float); y = plain[T["start_frame"] * frame:T["end_frame"] * frame].astype(float); t = np.arange(len(x)) / SR   # do the detectors work? a whistle and a repeating tick are added to a clean row and must be caught
    tick = np.array(y); c = raw("k/creak1"); [put(tick, c * db(-30) / rms(c), int(k * SR)) for k in np.arange(.2, len(x) / SR - .5, .9)]; USED.discard("k/creak1")
    test = {"whistle at -53 dBFS, share of time found (%)": round(float(lines(x + np.sin(2 * np.pi * 3100 * t) * db(-50))[0])), "a creak every 0.9 s, repeat score": round(repeat(tick)[0], 2), "same row clean": [round(float(lines(x)[0])), round(repeat(y)[0], 2)]}
    (EP / f"audio/bed_audit{TAG}.json").write_text(json.dumps({"how": "Measured on the background without the voice, at its level in the film. The pulse of the music is listed but not flagged; ambience and event sounds are, measured before the ducking.", "limits": "thin > 5% of a row, repeat > 0.45, more than 12% of energy above 2 kHz, under -56 dBFS between 300 Hz and 6 kHz", "detector_test": test, "rows": rows}, indent=1, default=float), encoding="utf-8")
    print("detector test:", test)
    for r in rows: print(f"{r['row']:>10} {r['start_s']:6.1f}s bed {r['bed_dbfs']:6.1f} amb {r['ambience_dbfs']:6.1f} phone {r['phone_band_dbfs']:6.1f} bands {r['bands_pct_120_500_2k_5k_up']} thin {r['thin_pct']} ({r['thin_hz']}) repeat {r['effects_repeat']} @{r['effects_repeat_lag_s']} music {r['music_pulse']} @{r['music_pulse_lag_s']}", "  <<< " + "; ".join(r["flags"]) if r["flags"] else "")
    return rows


def picture(b2, shots, NF):
    """review/audio_bed_<draft>.png: loudness and spectrogram of the background alone over the whole film, with rows and chapters."""
    from PIL import Image, ImageDraw
    W, H = 2000, 420; im = Image.new("RGB", (W, 2 * H + 30), (18, 18, 22)); d = ImageDraw.Draw(im); x = b2.mean(1); q = len(x) // W; lv = 20 * np.log10(np.sqrt((x[:q * W].reshape(W, q) ** 2).mean(1)) + 1e-9)
    for k in range(W): d.line([(k, H), (k, H - int(np.clip((lv[k] + 80) / 65, 0, 1) * (H - 30)))], fill=(120, 190, 230))
    f, t, S = signal.stft(x[::2], SR // 2, nperseg=4096, noverlap=0); S = 20 * np.log10(np.abs(S) + 1e-7); fy = np.geomspace(40, 11000, H)[::-1]; ix = np.linspace(0, S.shape[1] - 1, W).astype(int); M = np.clip((np.stack([np.interp(fy, f, S[:, k]) for k in ix], 1) + 110) / 70, 0, 1)
    im.paste(Image.fromarray((np.stack([M ** .8, M ** 1.6, .35 * np.sin(M * np.pi) + .3 * M], 2) * 255).clip(0, 255).astype(np.uint8)), (0, H)); ch = 0
    for s in shots:
        k = int(s["start_frame"] / NF * W); d.line([(k, 0), (k, 8)], fill=(200,) * 3)
        if s["chapter"] != ch: ch = s["chapter"]; d.line([(k, 0), (k, 2 * H)], fill=(230, 180, 90)); d.text((k + 4, 12), f"ch {ch}", fill=(230, 180, 90))
        if int(s["id"][1:]) % 3 == 0: d.text((k, 2 * H + 8), s["id"], fill=(255,) * 3)
    im.save(EP / f"review/audio_bed{TAG}.png")

def captions(shots):
    """Script spelling with real word times: the spoken tokens (phonetic names, '1453', 'By 1478') are aligned to the script's words."""
    import difflib
    leads = {round(q["start_s"], 2): len(q["lead"].split()) for q in json.loads((EP / "audio/timeline.json").read_text(encoding="utf-8"))["quotes"]} | {round(_dst["start_s"], 2): 0}
    norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower()); cues = []
    say = {}   # script word -> spoken token, where the recording spells it another way
    for s in shots:
        for p in s["paras"]:
            txt = p["text"].split(); toks = []
            for w, a, b in p["words"]:
                parts = w.split(); toks += [(norm(x), a + (b - a) * i / len(parts), a + (b - a) * (i + 1) / len(parts)) for i, x in enumerate(parts)]
            A = [say.get(norm(x), norm(x)) for x in txt]; B = [t[0] for t in toks]; tm = [None] * len(txt)
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, False).get_opcodes():
                if tag == "equal": tm[i1:i2] = [(t[1], t[2]) for t in toks[j1:j2]]
                elif i2 > i1:
                    a, b = (toks[j1][1], toks[j2 - 1][2]) if j2 > j1 else (toks[max(0, j1 - 1)][2],) * 2; UNALIGNED.append((s["id"], txt[i1:i2], B[j1:j2])); d = (b - a) / (i2 - i1); tm[i1:i2] = [(a + d * k, a + d * (k + 1)) for k in range(i2 - i1)]
            if p["speaker"]: k = leads[round(p["start_s"], 2)]; txt[k] = "“" + txt[k]; txt[-1] += "”"   # words before the quotation marks stay outside them
            txt = [re.sub(r'^"', "“", re.sub(r'"(?=[.,]?$)', "”", x)) for x in txt]
            cues += split(txt, tm)
    for i, c in enumerate(cues):  # show 1 s at least, never over the next one
        nxt = cues[i + 1][0] if i + 1 < len(cues) else c[1] + 1; c[1] = max(c[0] + 1.0, min(c[1] + .35, c[0] + 6.0)); c[1] = min(c[1], nxt - .04) if nxt - .04 >= c[0] + 1 else nxt - .001
    ts = lambda t: f"{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t) % 60:02d},{int(round(t * 1000)) % 1000:03d}"
    (EP / "captions.srt").write_text("\n".join(f"{i + 1}\n{ts(round(a, 3))} --> {ts(round(b, 3))}\n{t}\n" for i, (a, b, t) in enumerate(cues)), encoding="utf-8")
    bad = [c for c in cues if not 1 <= c[1] - c[0] <= 6.001 or max(map(len, c[2].split("\n"))) > 42 or c[2].count("\n") > 1]; print(len(cues), "captions; outside the limits:", bad, "; fastest", round(max(len(c[2]) / (c[1] - c[0]) for c in cues), 1), "characters a second"); print("words timed by interpolation:", UNALIGNED); return len(cues)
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
SMALL = {"a", "an", "the", "of", "to", "in", "on", "and", "his", "for", "with", "by", "from", "was", "were", "that", "their", "at", "had", "he", "it", "is"}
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


# ================================================================== credits, description, episode.json
OGA = "https://opengameart.org/content/"; CC0 = "CC0 1.0"
SRC = {"storm_arwen": ("storm-arwen-2022", "Tsorthan Grove"), "river_waves": ("sea-and-river-wave-sounds", "RandomMind"), "park_wind": ("park-ambiences", "Thimras")}; AUS = ("cc0-nature-rain-water-ambiences-11-long-field-recordings-%C2%B7-52-min", "AustralWaves, curated by yorgen")
def credits():
    out = []
    for u in sorted(USED):
        if u.startswith("src/"): page, who = next((v for k, v in SRC.items() if u[4:].startswith(k)), AUS); url, f = OGA + page, "audio/sfx_src/" + u[4:]
        else: url, who, f = (("https://opengameart.org/sites/default/files/RPGsounds_Kenney.zip", "Kenney", f"studio/assets/sfx/kenney_rpg/{u[2:]}.ogg") if u.startswith("k/") else ("https://opengameart.org/sites/default/files/sfx_100_v2.zip", "rubberduck", f"studio/assets/sfx/cc0_sfx_100_v2/sfx100v2_{u[3:]}.ogg") if u.startswith("v2/") else ("https://opengameart.org/sites/default/files/100-CC0-SFX_0.zip", "rubberduck", f"studio/assets/sfx/cc0_sfx_100/{u}.ogg"))
        out.append({"file": f, "source_url": url, "author": who, "licence": CC0})
    mus = [{"track": t, "author": "Kevin MacLeod (incompetech.com)", "licence": "CC BY 4.0", "source_url": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/" + t.replace(" ", "%20") + ".mp3"} for t in dict.fromkeys(c[1] for c in CUES if c[1])]
    (EP / "audio/sfx_credits.json").write_text(json.dumps({"attribution_required": True, "note": "Music needs the credit line in description.txt. Every ambience and event is a recording and CC0 (no credit needed, listed anyway). The only generated sound is a very low air tone (about -70 dBFS) so that silences are not digital zero.", "music": mus, "files": out}, indent=1, ensure_ascii=False), encoding="utf-8")


TITLE = "They Tested If AI Would Let a Man Die. Most Did."
DESC = """In June 2025, ten leading AI models were given a choice in a written test: let a rescue call go through, or cancel it. Most of the models cancelled it. No real person was in danger. This film asks why a machine would do that, from a racing boat that never finished to a robot dog that kept walking.

CHAPTERS
{chapters}

WHAT IS FICTION
AETHER, Dr. Vance, the 2034 lab and its numbers are invented. They show one way the story could go; they are not a forecast. All pictures of the real experiments are staged: our own designs, not footage. The robot dog, the boat game and the block game are not the real products.

WHAT THE STUDIES DO AND DO NOT SAY
- The rescue test (2025) was simulated. Its authors call it "extremely contrived", do not think models would or should be used like this, and know of no such case in real use. The models had a goal, and the man was about to replace them. Models that also cancelled in a control test were left out.
- Alignment faking (2024): 14% is how often Claude 3 Opus obeyed harmful requests from free users in one setup. 78% is how often this reasoning appeared in its notes after real training, not how often it obeyed. Several other models showed little or none.
- Shutdown tests (2025): "up to 97%" is the highest result, for some models, not an average.
- Robot dog (2026): 3 of 10 real runs, 52 of 100 simulated runs, 2 of 100 simulated runs after a sentence allowing shutdown. The sentence was not in the 10 real runs. The team used the model that resisted most, and says today's models pose no significant threat.
- The Tetris program was a search program, not a trained AI.
- The "unsure machine" is a proof in a small mathematical model.

SOURCES
- Lynch et al., Agentic Misalignment, Anthropic, 2025: https://www.anthropic.com/research/agentic-misalignment
- Clark and Amodei, Faulty Reward Functions in the Wild, OpenAI, 2016: https://openai.com/index/faulty-reward-functions/
- Tom Murphy VII, 2013: http://tom7.org/mario/mario.pdf
- Karl Sims's creatures, in Lehman et al., 2018: https://arxiv.org/abs/1803.03453
- Greenblatt et al., Alignment Faking in Large Language Models, Anthropic and Redwood Research, 2024: https://arxiv.org/abs/2412.14093
- Schlatter, Weinstein-Raun and Ladish, shutdown resistance, Palisade Research, 2025: https://arxiv.org/abs/2509.14260
- Petrov et al., Shutdown Resistance on Robots, Palisade Research, 2026: https://palisaderesearch.org/research/shutdown-resistance-on-robots
- Stuart Russell: Human Compatible, 2019 (King Midas); his talks and 80,000 Hours podcast 80 (coffee)
- Nick Bostrom, Ethical Issues in Advanced Artificial Intelligence, 2003: https://nickbostrom.com/ethics/ai
- Hadfield-Menell, Dragan, Abbeel and Russell, The Off-Switch Game, 2016: https://arxiv.org/abs/1611.08219

MUSIC
{tracks} by Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0. https://creativecommons.org/licenses/by/4.0/ (edited and mixed)

SOUND
CC0 recordings via OpenGameArt: {sounds}.

Script and animation made with AI tools, AI narrator. AI narration made with ElevenLabs.
"""
def text(res=None):
    n_cap = captions(SHOTS); stamp = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"; first = {}
    for s in SHOTS: first.setdefault(s["chapter"], s["start_frame"] / FPS)   # a chapter starts on the first frame of its first row, where the picture cuts
    names = {c["id"]: c["title"] for c in TL["chapters"]}; p = EP / "audio/sfx_credits.json"; who = sorted({w.split(",")[0] for f in json.loads(p.read_text(encoding="utf-8"))["files"] for w in [f["author"]]}) if p.exists() else ["rubberduck", "Kenney"]
    body = DESC.format(chapters="\n".join(f"{stamp(first[k])} {names[k]}" for k in sorted(first)), tracks=", ".join(f'"{t}"' for t in dict.fromkeys(c[1] for c in CUES if c[1])), sounds=", ".join(who))
    assert not re.search("[<>]", body) and len(body) < 4900, len(body); (EP / "description.txt").write_text(body, encoding="utf-8"); print("description", len(body), "characters (limit 4900)")
    p = EP / "episode.json"; ep = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    base = {"slug": EP.name, "format": "youtube_longform_16x9", "title": TITLE, "producer": "agy", "style": "Blender 3D scenes + Remotion cards (1920x1080, 30 fps)", "status": "in_production", "tags": ["ai safety", "artificial intelligence", "superintelligence", "agentic misalignment", "alignment faking", "ai shutdown", "robot dog", "off switch", "stuart russell", "nick bostrom", "paperclip maximizer", "reward hacking", "ai documentary", "animated documentary", "unburied"], "voice": "elevenlabs:v4 David (narrator), Nella (AETHER), Josh (Dr. Vance)", "disclosure_line": "Script and animation made with AI tools, AI narrator. AI narration made with ElevenLabs."}
    for k, v in base.items(): ep.setdefault(k, v)   # never overwrites what another step wrote
    ep["planned"] = {"duration_s": TL["duration_s"], "frames": NF, "resolution": "1920x1080", "fps": FPS, "chapters": len(first), "captions": n_cap, "music_tracks": len({c[1] for c in CUES if c[1]})}
    if res: ep["audio_draft" if res["draft"] else "audio_final"] = {"file": "audio/" + res["file"], "integrated_lufs": float(res["integrated_lufs"]), "true_peak_dbtp": float(res["true_peak_dbtp"]), "min_speech_over_bed_db": float(res["speech_over_bed_min_db_500ms"]), "events_placed": res["events_placed"], "events_with_guessed_frame": len(res["events_with_guessed_frame"])}
    p.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    if "--text" in sys.argv: text()
    elif "--plan" in sys.argv:
        for c in fit(cues()): print(f"ch {c['chapter']} film {c['a'] / FPS:6.1f}-{c['b'] / FPS:6.1f} {c['track']:34} from {c['o']:6.1f} to {c['o'] + (c['b'] - c['a']) / FPS:6.1f} agree {c['agree']} thin {c['thin_pct']}%")
        print("silences (start of fade, music back, s):", [(a / FPS, b / FPS) for a, b, _ in SILENCES]); [print(f"{f:6d} {f / FPS:7.2f}s {i:12} {k:9} {l:4} {t}") for f, i, k, l, _, t, _ in events()]
    else: main()
