"""LF04 sound mix: audio/voice.wav (locked, never altered) + music + ambience + event sounds.
  ../../.venv/Scripts/python.exe build_mix.py [--draft 5] -> audio/master_draft5.wav, audio/bed_only_draft5.mp3, audio/mix_report_draft5.json, audio/bed_audit_draft5.json, review/audio_bed_draft5.png, audio/sfx_credits.json
                                                             (drafts 1 to 4 are kept, never written again; draft 5 = new opening, frames 0-1274; from JOIN on the film sound is draft 4, sample by sample; the build ends with an error if the background or the music has a hole, see QUIET)
  ../../.venv/Scripts/python.exe build_mix.py --final  -> audio/master.wav and the same files ending in _final; the build stops if an event in EVENTS_WAITING has no frame yet
  ../../.venv/Scripts/python.exe build_mix.py --text   -> only captions.srt, description.txt, episode.json
Adapted from LF03. Every time is a FILM FRAME (30 fps). Levels are dB against the narrator's speaking level; under words the bed is also held CAP_DB below the voice.
Reyan's rules: no creaks, no pen or quill, no fire crackle, no thin, whistling or repeating noise. Writing on screen is silent. Fire is soft low air."""
import ctypes, json, os, re, subprocess, sys, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_v] = "1"
if sys.platform == "win32":  # 2 of the 8 threads and low priority: 3D renders may be running
    _k = ctypes.windll.kernel32; _k.GetCurrentProcess.restype = ctypes.c_void_p; _k.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]; _k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    _k.SetProcessAffinityMask(_k.GetCurrentProcess(), 0b11); _k.SetPriorityClass(_k.GetCurrentProcess(), 0x4000)
from pathlib import Path
import numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from scipy import ndimage, signal
EP = Path(__file__).resolve().parent; STUDIO = EP.parents[1]
sys.path.insert(0, str(STUDIO / "scripts")); sys.path.insert(0, str(EP / "audio/tools"))
from build_varna_v4_audio import FFMPEG, FPS, SFX_DIR, SR, load_audio_stereo

TAG = "_final" if "--final" in sys.argv else "_draft" + (sys.argv[sys.argv.index("--draft") + 1] if "--draft" in sys.argv else "5")
assert TAG not in ("_draft1", "_draft2", "_draft3", "_draft4"), "drafts 1 to 4 are kept as they were"
CAP_DB, LUFS, TP = 13.7, -14.0, -1.7   # gate for speech over bed is 11
P2_BLOWS, P2_TAIL = (11055, 11075, 11091, 11115, 11141, 11161, 11317, 11331, 11351, 11374, 11848, 11875, 11888, 11920, 11992, 12017, 12400), 75   # duels added 2026-12-27: only from 6 frames before to 75 after each of these may the mix differ from draft 4
JOIN = (1300, 1330)   # new opening (approved 2026-12-25): over these frames the mix crosses into master_draft4.wav, whose music the user approved. The voice is the same in both from 1244 on
V4 = 0.1612518302786487   # speaking level of the draft 4 voice: every level hangs on it, so it stays fixed and nothing after the join moves
CRESTS = [(778, 811, 829, -1.0),   # end of s02, after "They charged.": the same fall as below, 4 dB smaller; cut at 819
          (11369, 11384, 11406, 3.0)]   # end of s38, after the last word: the attack rises to full size (dB against the voice), then falls away over 0.7 s to its place under the first word of s39. The cut (11399) is inside the fall
QUIET = dict(bed=(-42, .7), music=(-46, .7))   # the build fails if the background, or the music alone, stays under this level (dBFS, 0.1 s steps) for longer than this (s) before the end screen's last fade

# ------------------------------------------------------------------ MUSIC: one unbroken line under the whole film (user: no long silence, smooth transitions). None of these tracks was in LF03.
# Every change is an overlap with equal-power fades. The places in the tracks come from audio/tools/fit_music.py: near the wanted passage, where the notes of the two pieces agree best and the track has no hole.
# Themes: Bittersweet = the brothers / Heavy Heart = the villagers / Lost Time = the dead / Angevin = the throne / Mary Celeste = the empty place (wrong tent, silent treeline)
# (film frame of the change, track, second in the track where the overlap starts, level, overlap s, share of the overlap before the change, why)
CUES = [
    (0, "Black Vortex", 84.8, -17, .02, 0, "s00 THE PLAN: starts on its own strong beat; this track is heard nowhere else, so the imagined blow has its own sound"),
    (276, "Drums of the Deep", 37.3, -18, .62, .6, "s01 what really happened: the drum beat falls on the cut"),   # notes agree 0.31
    (616, "Stormfront", 77.63, -17, .8, .7, "s02 the riders come in: the strong beat falls on the cut"),   # notes agree 0.55
    (819, "Mary Celeste", 21.9, -20, 1.0, .6, "s03 EMPTY theme: the same held piece as at the wrong tent in s39"),   # notes agree 0.09
    (1046, "Angevin", 169.4, -20, 2.4, 0.5, "s04 THRONE theme: the man who would take it"),   # notes agree 0.6, with Bittersweet 0.47
    (1268, "Bittersweet", 4.4, -19.5, 2, 0.5, "BROTHERS theme: two boys and a father"),   # notes agree 0.3, holes 0.0
    (1838, "Dark Times", 100.9, -19.5, 2.4, 0.55, "darkens as 'dragon' turns to 'devil'"),   # notes agree 0.41, holes 0.0
    (1975, "Bittersweet", 21.7, -19.5, 2.4, 0.55, "the theme comes back as the sons are handed over"),   # notes agree 0.32, holes 0.0
    (2378, "Mystery Bazaar", 4.9, -20.5, 2.6, 0.5, "the palace: what nobody knows"),   # notes agree 0.61, holes 0.0
    (2700, "Lost Time", 9.7, -19.5, 2.6, 0.5, "LOSS theme: father and brother killed"),   # notes agree 0.73, holes 0.0
    (3082, "Angevin", 94.6, -20, 2.4, 0.5, "THRONE theme: won, lost, won again"),   # notes agree 0.57, holes 0.0
    (3626, "Bittersweet", 101.1, -19.5, 2.6, 0.5, "Radu stayed behind"),   # notes agree 0.49, holes 0.0
    (3932, "The Pyre", 7.8, -19.5, 2.4, 0.5, "ch 3: the demand and the answer"),   # notes agree 0.36, holes 0.0
    (4502, "Lost Time", 38.3, -20, 2.6, 0.5, "Hunyadi's son: the loss theme again"),   # notes agree 0.38, holes 0.0
    (4846, "Oppressive Gloom", 17.7, -18.5, 2.6, 0.5, "the frozen river and Giurgiu"),   # notes agree 0.75, holes 0.0
    (5734, "Grim League", 39.1, -18.5, 1.8, 0.6, "the far bank burns"),   # notes agree 0.26, holes 0.0
    (5960, "Dark Times", 130.1, -18, 3, 0.5, "the letter, the count, the courier: low strings, very quiet, no break"),   # notes agree -0.05, holes 0.32
    (6752, "Drums of the Deep", 48.6, -19, 2.6, 0.55, "the sultan comes"),   # notes agree 0.4, holes 0.0
    (7186, "Plaint", 55.2, -20.5, 3, 0.55, "boats without a sound: a thin quiet layer over the river"),   # notes agree 0.37, holes 0.0
    (7612, "Tabuk", 77.0, -18.5, 2.4, 0.6, "ch 4: the whole army comes over"),   # notes agree 0.3, holes 0.0
    (7926, "Heavy Heart", 36.3, -19.5, 2.6, 0.5, "VILLAGERS theme: loading the cart"),   # notes agree 0.69, holes 0.0
    (8236, "Oppressive Gloom", 43.7, -20, 2.6, 0.5, "nothing to eat, nothing to drink"),   # notes agree 0.75, holes 0.0
    (8690, "Heavy Heart", 69.5, -19.5, 2.6, 0.5, "the burnt village"),   # notes agree 0.27, holes 0.0
    (8992, "The Escalation", 27.7, -20, 2.6, 0.5, "the nights: a low pulse of fear"),   # notes agree 0.47, holes 0.0
    (9203, "Bittersweet", 58.7, -19, 2.6, 0.5, "Radu has come home"),   # notes agree 0.32, holes 0.0
    (9448, "Mystery Bazaar", 15.1, -20.5, 2.6, 0.5, "ch 5: spies and stories"),   # notes agree 0.79, holes 0.0
    (9964, "The Pyre", 69.7, -19, 2.6, 0.5, "Vlad studies the tents"),   # notes agree 0.73, holes 0.0
    (10330, "Dark Times", 59.5, -20, 3, 0.5, "the lamps go out: low held notes, no pulse"),   # notes agree 0.81, holes 0.0
    (10538, "Stormfront", 27.1, -17.5, 1.5, 0.75, "torches, horns, panic"),   # notes agree 0.11, holes 0.0
    (10970, "Hitman", 52.1, -15.5, 1.5, 0.8, "the attack at its fullest"),   # notes agree -0.25, holes 0.0
    (11397, "Mary Celeste", 21.9, -20, 1.6, 0.6, "EMPTY theme: the climax falls away into one low held piece; the wrong tent, the empty seat"),   # notes agree 0.33, holes 0.0
    (11585, "Grim League", 1.5, -19.5, 3, 0.5, "the camp wakes: slow drums"),   # notes agree 0.43, holes 0.0
    (11760, "Stormfront", 100.3, -17.5, 1.8, 0.6, "the second try, and the line that does not break"),   # notes agree 0.05, holes 0.0
    (12374, "Lost Time", 89.5, -20, 2.6, 0.5, "killing one another"),   # notes agree 0.01, holes 0.0
    (12590, "Mary Celeste", 53.6, -20.5, 3, 0.5, "EMPTY theme again: the treeline where nothing moves"),   # notes agree 0.14, holes 0.0
    (12935, "Oppressive Gloom", 98.3, -20, 3, 0.5, "grey dawn, three witnesses"),   # notes agree 0.69, holes 0.0
    (13596, "Tabuk", 85.3, -19.5, 2.6, 0.5, "the sultan is alive"),   # notes agree 0.66, holes 0.0
    (13840, "Heart of Nowhere", 68.1, -20, 2.6, 0.5, "ch 6: the prisoner who would not tell"),   # notes agree 0.66, holes 0.0
    (14330, "Grim League", 73.7, -20, 2.6, 0.5, "the march"),   # notes agree 0.18, holes 0.03
    (14715, "Lost Time", 58.4, -20.5, 4, 0.5, "LOSS theme, one held piece from the faces in the fog to the sultan at the field: no drums, no change of music"),   # notes agree -0.18, holes 0.0
    (15702, "Drums of the Deep", 93.0, -20, 3.5, 0.5, "the army turns for home"),   # notes agree -0.26, holes 0.0
    (16370, "Angevin", 148.7, -20, 2.6, 0.5, "it looked as if Vlad had won"),   # notes agree 0.2, holes 0.01
    (16702, "Bittersweet", 58.7, -19.5, 2.6, 0.5, "ch 7: he had left Radu"),   # notes agree 0.28, holes 0.0
    (16836, "Heavy Heart", 2.7, -20, 2.6, 0.5, "families bought back; the offer and the threat"),   # notes agree 0.91, holes 0.0
    (17424, "The Pyre", 97.9, -19.5, 2.6, 0.5, "district by district"),   # notes agree 0.58, holes 0.0
    (17900, "Lost Time", 178.9, -19.5, 2.6, 0.5, "one more rider turns away"),   # notes agree 0.02, holes 0.0
    (18134, "Angevin", 38.9, -20, 2.6, 0.5, "the two crowns"),   # notes agree 0.78, holes 0.0
    (18536, "Lost Time", 38.5, -20, 2.6, 0.5, "Hunyadi's son"),   # notes agree 0.64, holes 0.0
    (18950, "Dark Times", 158.5, -18.5, 3, 0.5, "a forgery; Vlad's light goes down"),   # notes agree 0.5, holes 0.0
    (19094, "Immersed", 16.3, -20.5, 2.6, 0.5, "prison, snow, an empty saddle"),   # notes agree 0.08, holes 0.0
    (19366, "Plaint", 70.9, -20.5, 2.6, 0.5, "four centuries later"),   # notes agree 0.87, holes 0.0
    # END agreement 0.76
    (19874, "Bittersweet", "END", -19, 3.5, 0.6, "the brother: lonely ending, on the track's own last notes"),   # notes agree 0, holes 0
]
def cues():
    out = []
    for c, nx in zip(CUES, CUES[1:] + [None]): out.append((max(0, round(c[0] - c[5] * c[4] * FPS)), round(nx[0] + (1 - nx[5]) * nx[4] * FPS) if nx else 20825, c[1], c[2], c[3], c[4], nx[4] if nx else .01, c[6]))
    return out
MUSIC = cues()
# ------------------------------------------------------------------ AMBIENCE BEDS (start, end, kind, level, fade s, note)
# Hooves of a few horses are EVENTS (set out by gait and distance); "herd" is only for the great charges.
BEDS = [
    (0, 280, "fight", -20, .1, "s00 the burning camp: a mass of voices, no word, no cry"), (0, 280, "fog", -28, .1, "s00 low air of the fires"),
    (270, 516, "night", -26, .5, "s01 forest edge"), (366, 512, "herd", -20, .5, "s01b hundreds of horses run out of the wood"), (500, 625, "night", -28, .8, "above the camp"), (506, 625, "camp", -28, .8, "the sleeping camp, far below"),
    (614, 718, "herd", -18, .3, "s02 riding in between the tents"), (614, 819, "fight", -23, .4, "s02 the camp wakes: a mass of voices, no word, no cry"), (710, 760, "herd", -27, .3, "s02 riders gather before the great tent"), (753, 820, "herd", -16, .2, "s02 the charge"),
    # s03: music only
    (900, 1062, "night", -27, 1.0, "s04 Vlad in the dark"), (1046, 1290, "wind", -28, 1.0, "s04 open plain, then the gate"),
    (1274, 1460, "wind", -28, 1.0, "morning at the gate"), (1971, 2371, "wind", -28, 1.5, "the gate"),
    *[(a, b, "wind", -35, 1.5, "very soft air under a card, so that a change of music never leaves a hole") for a, b in ((1440, 1990), (2350, 3645), (3905, 4860), (5945, 6520), (13835, 13900), (16350, 16715), (17410, 17915), (18115, 18550), (19345, 20010))],
    (3623, 3928, "leaves", -31, 1.5, "garden behind the glass"),
    (4842, 5215, "snow", -22, 1.2, "frozen river"), (5205, 5732, "snow", -25, 1.0, "fortress gate"), (5732, 5966, "snow", -26, 1.0, "the far bank"),
    (6503, 6797, "snow", -23, 1.0, "courier in the snow, then the empty pass"), (6785, 6872, "march", -20, .4, "boots on the road: only while they are in the picture"),
    (6867, 7190, "fog", -31, 1.0, "the fire outside the picture: low air"), (5496, 5612, "fog", -20, .6, "s17d: the burning fort, low air"), (8160, 8238, "fog", -23, .6, "s27d: the burning haystack, low air"),
    (3190, 3285, "march", -33, .8, "s10 map: a column far below"),
    (6867, 7190, "night", -27, 1.0, "by the fire"), (6867, 7190, "camp", -29, 1.0, "men round the fires"),
    (7183, 7620, "river", -22, 1.2, "boats on the current, no other sound"),
    (7609, 7930, "march", -25, 1.2, "the column"), (7924, 8236, "wind", -27, 1.0, "village"), (8233, 8440, "march", -25, 1.0, "column in the heat"),
    (8436, 8690, "leaves", -26, 1.0, "dry air at the well"), (8687, 8998, "wind", -25, 1.0, "burnt village"),
    (8990, 9210, "night", -23, 1.0, "the wall of trees"), (8994, 9062, "insects", -32, .8, "only here and in s36, dulled"),
    (9201, 9450, "wind", -28, 1.0, "hills"),
    (9446, 9965, "camp", -24, 1.5, "market in the evening"), (9962, 10335, "wind", -27, 1.2, "the wooded rise"), (9962, 10335, "camp", -32, 1.2, "camp a long way down"),
    (10325, 10540, "night", -21, 1.2, "the lamps go out"), (10330, 10536, "insects", -30, 1.2, "stops when the attack begins"), (10330, 10480, "camp", -31, 1.0, "last voices"),
    (10573, 10790, "fight", -26, 1.2, "s37 voices outside, heard through the cloth"), (10768, 10980, "fight", -21, .8, "s37c the camp wakes"),
    (10950, 11412, "herd", -16, .9, "s38 the charge"), (10950, 11412, "fight", -16, .9, "s38 the camp in uproar: a mass of voices"),
    # s39: music only
    (11535, 11765, "camp", -24, 2.5, "the whole camp awake"), (11535, 11765, "night", -26, 2.0, "above the tents"), (11512, 11762, "march", -31, 1.5, "men running with torches, seen from above"),
    (11758, 11952, "herd", -20, .5, "s41a s41b riders sweep past and turn; none in s41c"), (11755, 12380, "fight", -19, .8, "the second try"),
    (12370, 12600, "wind", -24, 1.2, "smoke"), (12504, 12934, "wind", -23, 1.5, "treeline: nothing moves"), (12504, 12934, "night", -26, 1.5, ""),
    (12928, 13600, "wind", -26, 1.5, "grey dawn"), (13090, 13190, "march", -33, .6, "s45c: one file of men walking, far off"), (13595, 13840, "camp", -28, 1.2, "morning camp"),
    (13835, 14334, "wind", -29, 1.2, "torn tent"), (14329, 14645, "march", -24, 1.4, "the column; stops as the men stop in s49c"), (14329, 14740, "wind", -27, 1.2, "haze"),
    (14725, 14915, "fog", -25, 1.2, "faces in fog"), (14905, 15262, "fog", -33, 1.5, "the field: almost silence"), (15250, 15470, "fog", -28, 1.5, "grass, an unused road"),
    (15465, 15700, "wind", -27, 1.2, "before the field"), (15696, 16155, "march", -26, 1.0, "column going home; not over the king's riders (s55c) or the empty road (s55d)"), (15696, 16372, "wind", -28, 1.5, "dust"),
    (16369, 16505, "march", -32, 1.0, "s56 map: the column goes home"), (17765, 17868, "march", -33, .8, "s60 map: three small columns"),
    (16697, 16826, "wind", -25, 1.0, "the dust settles"), (16822, 17284, "river", -28, 1.5, "riverside camp"), (16822, 17284, "camp", -30, 1.5, "people waiting"),
    (17281, 17430, "wind", -26, 1.0, "the old man"), (17899, 18138, "wind", -22, 1.2, "ridge at dusk"),
    (18535, 19084, "wind", -33, 1.5, "cold room"), (19084, 19146, "snow", -22, 1.0, "barred window, snow"), (19112, 19200, "leaves", -24, 1.0, "the same window, leaves"), (19158, 19366, "snow", -22, 1.2, "snow again, then the winter road"),
    (19990, 20700, "night", -25, 2.5, "the camp at night again"), (19990, 20360, "camp", -31, 2.0, "far voices, gone when the lamps go out"),
]
# ================================================================== EVENT SOUNDS, from review/notes_<group>.md, checked against the shot code and the previews in out/low ==========
# (film frame, kind, level, pan -1..1, note, {settings}). Only visible, physical events. Hooves: speeds in m/s by film frame (walk 1.5, trot 3.6, canter 5.6, 0 = standing), the same numbers as in the 3D scenes,
# so the beats follow the gait and end when the horses stop. near = loudness by film frame in dB (distance). Rows with nothing here on purpose: s39, s44, s51, s53, s50, s57, s52, s20, s21, s48, s68.
def halt(f): return [(f, 1.5), (f + 6, 1.5), (f + 36, 0)]   # the halt clip in blender/build_cavalry.py
def passby(f, level, pan, note, ground="dry", w=14):   # one galloping horse, nearest at frame f
    return (f - w, "hooves", level, pan, note, dict(speed=[(f - w, 10), (f + w, 10)], horses=1, ground=ground, near=[(f - w, -16), (f - 4, -2), (f, 0), (f + 4, -2), (f + w, -16)]))
EVENTS = [
    # night
    # s00, the fight (2026-12-27): the clash comes before the first word; every blow sits on its film frame
    (0, "drum", -4, 0, "s00a first frame: one deep drum"), (3, "blade", -9, .1, "s00a the janissary's blade comes down", dict(secs=.5, peak=.75)), (28, "stab", -10, .1, "s00a the thrust lands"), (37, "blade", -16, 0, "s00a the blade comes free", dict(secs=.6, peak=.4)), (61, "thud", -14, .3, "s00a he falls"),
    (80, "blade", -13, 0, "s00a the camera whips round past a torch, fastest at 92", dict(secs=.85, peak=.47)), (97, "blade", -14, -.2, "s00b the sultan's parrying cut", dict(secs=.5, peak=.5)), (106, "shield", -8, .1, "s00b the shield strike meets his blade"), (107, "clash", -11, .1, "s00b the same blow: iron rim"), (130, "thud", -11, .3, "s00b the man goes down"),
    (156, "blade", -14, .2, "s00c the janissary cuts from above", dict(secs=.5, peak=.55)), (164, "clash", -9, 0, "s00c Dracula's hard parry"), (174, "blade", -13, 0, "s00c the lunge", dict(secs=.4, peak=.5)), (181, "stab", -11, .1, "s00c the thrust lands"), (188, "blade", -17, 0, "s00c the blade comes free", dict(secs=.6, peak=.4)), (207, "thud", -12, .3, "s00c he falls"),
    (222, "clash", -10, 0, "s00d the blades bind"), (245, "clash", -11, 0, "s00d Dracula beats the sultan's blade aside"), (248, "blade", -9, 0, "s00d the thrust, cut off by the freeze at 262", dict(secs=.7, peak=.62, until=262)), (262, "drum", -6, 0, "s00d time stops: one deep drum, no metal"),
    (280, "air", -25, 0, "s01a the first torch lights: a soft low puff", dict(secs=.9, peak=.25)), (305, "fires", -26, 0, "s01a torches light one after another, 306-336, running together", dict(at=(307, 312, 316, 322, 327, 331, 336))),
    *[passby(f, -10, p, "s02 a horse crosses close in front") for f, p in ((686, .3), (706, -.2))], (692, "tent", -20, 0, "s02 a tent sinks; gone at the cut", dict(until=714)),
    (948, "air", -25, 0, "s04 a torch is carried past, nearest at 968", dict(secs=1.5, peak=.45)),
    (1052, "hooves", -18, 0, "s04 five riders at a walk, seen from behind", dict(speed=[(1052, 1.5), (1146, 1.5)], horses=5, ground="dry", until=1146)),
    (9201, "hooves", -17, 0, "s33 Radu's troop at a walk", dict(speed=[(9201, 1.5), (9445, 1.5)], horses=12, ground="dry")),
    *[passby(f, -16, (-1) ** i * .25, "s37 muffled hooves as a rider's shadow crosses the cloth", "cloth") for i, f in enumerate((10604, 10624, 10638, 10654, 10670, 10686, 10704, 10720, 10736, 10752, 10909, 10929, 10945, 10961))],
    (10775, "steps", -19, .1, "s37c the herald runs towards us, nearest at 10872", dict(secs=3.3, people=1, gap=.34, peak=.95)), (10902, "cloth", -25, 0, "s37d a hand closes on a shoulder", dict(secs=.6)),
    passby(10994, -4, .5, "s38a horses burst past the lens on the right"), passby(11035, -4, .5, "s38a again"), passby(11333, -6, .5, "s38d the torch rider leaves close on the right"), (11337, "thud", -10, 0, "s38d the rearing horse comes down, up at 11323"),
    (11055, "clash", -14, .2, "s38b first duel: parry"), (11075, "stab", -15, 0, "s38b the thrust lands"), (11091, "shield", -13, .1, "s38b a shield strike is beaten back"), (11115, "clash", -14, .2, "s38b blades lock"), (11141, "clash", -15, .3, "s38b last duel: parry"), (11161, "stab", -15, 0, "s38b the thrust lands"),
    (11317, "clash", -18, .4, "s38d the duel on the right"), (11331, "clash", -13, -.1, "s38d the duel before the tent: parry"), (11351, "stab", -14, -.1, "s38d the thrust lands"), (11374, "thud", -15, 0, "s38d the guard goes down"),
    (11848, "shield", -19, -.3, "s41b far off: a guard beats a shield back"), (11875, "clash", -20, .1, "s41b far off"), (11888, "clash", -19, .3, "s41b far off"), (11920, "clash", -20, .1, "s41b far off"),
    (11992, "shield", -11, -.1, "s41c the last man at the line strikes with his shield and is thrown back"), (12017, "thud", -14, .3, "s41c he falls"),
    (12400, "clash", -17, .3, "s43 two janissaries strike at each other in the smoke, their blades lock"),
    (11963, "wave", -21, 0, "s41c the shields come up and lock in a wave down the rank, 11963-12010: one soft rustle of leather and wood going away from us, no single knocks"),
    (12134, "steps", -18, 0, "s42b men run towards us, nearest at 12242", dict(secs=3.9, people=9, gap=.33, peak=.92)),
    *[(f, "thud", -19, p, "s42c a guard steps into the gap and stands") for f, p in ((12333, -.2), (12336, .2), (12366, 0))],
    # court
    (1274, "heave", -20, .1, "s05a gate swings open, 1274-1317: weight only, no hinges", dict(secs=1.5)),
    (1276, "steps", -25, 0, "s05 two children walk on stone, to 1459", dict(secs=6.0, people=2, gap=.5)),
    (2230, "heave", -25, 0, "s07c gate closing, 2230-2355", dict(secs=4.1)),
    (2355, "gate", -9, 0, "s07c gate shut"),
    (2560, "cloth", -27, -.2, "s08b robed figure behind the screen"),
    (4842, "hooves", -16, .3, "s16a Hamza's five riders walk in on ice, then stop", dict(speed=[(4842, 1.5)] + halt(4950), horses=5, ground="ice")),
    (5210, "hooves", -15, 0, "s17a nine riders close the ring, then stop", dict(speed=[(5210, 1.5)] + halt(5254), horses=9, ground="ice")),
    (5288, "hooves", -16, 0, "s17b six riders walk on snow", dict(speed=[(5288, 1.5), (5400, 1.5)], horses=6, ground="snow", near=[(5288, 0), (5400, -4)])),
    (5401, "heave", -17, 0, "s17c gate opens, 5401-5446: weight only", dict(secs=1.5)),
    (5401, "hooves", -11, 0, "s17c four riders trot up and through the arch", dict(speed=[(5401, 3.6), (5500, 3.6)], horses=4, ground="snow", near=[(5401, -12), (5425, -9), (5470, -1), (5500, 0)], arch=True)),
    (5501, "hooves", -17, .2, "s17d last rider turns, then walks to the open gate", dict(speed=[(5501, .8), (5530, .9), (5556, 1.5), (5606, 1.5)], horses=1, ground="snow", near=[(5501, 0), (5606, -6)])),
    (6503, "hooves", -14, .2, "s22a one horse trots across the picture on snow, 15 m away", dict(speed=[(6503, 3.6), (6606, 3.6)], horses=1, ground="snow", near=[(6503, -3), (6555, 0), (6606, -2)])),
    (6607, "hooves", -13, 0, "s22b the same horse from close behind, going away", dict(speed=[(6607, 3.6), (6700, 3.6)], horses=1, ground="snow", near=[(6607, 0), (6700, -7)])),
    (19208, "hooves", -16, .2, "s65b one horse walks on snow", dict(speed=[(19208, 1.5), (19280, 1.5)], horses=1, ground="snow")),
    (19281, "hooves", -17, .1, "s65c horse without a rider walks in; stands from about 19340", dict(speed=[(19281, 1.5)] + halt(19307), horses=1, ground="snow")),
    (19290, "steps", -28, .4, "s65c the man walks up, stops at 19347", dict(secs=1.8, people=1, gap=.6)),
    (19343, "leather", -26, .2, "s65c he takes the rein"),
    # land
    *[(7399 + i * 7 + (i * 7) % 4, "shield", -18 - 1.1 * i, .1 + .06 * i, "s25c a wooden shield comes upright, each one further away (the first, at 7399, is outside the picture)") for i in range(1, 10)],
    (7494, "gun", -8, -.2, "s25d flash at 7477, 190 m: sound 17 frames later"), (7550, "gun", -10, .25, "s25d flash at 7533, sound 17 frames later"),
    (7992, "cart", -20, 0, "s27b ox cart rolls out of the gate: ground rumble only", dict(secs=3.2)),
    (8638, "air", -25, 0, "s29 dry dust falls", dict(secs=1.1, peak=.3)),
    (14534, "gun", -9, .1, "s49b smoke on the town wall at 14514, 230 m: sound 20 frames later"),
    (15816, "hooves", -20, 0, "s54b ten horses walk away from us", dict(speed=[(15816, 1.5), (15928, 1.5)], horses=10, ground="dry", near=[(15816, 0), (15928, -4)])),
    (16024, "hooves", -25, 0, "s55b tired horses led by hand", dict(speed=[(16024, 1.2), (16148, 1.2)], horses=8, ground="dry")),
    (16149, "hooves", -14, 0, "s55c the king's horsemen trot over the ridge towards us", dict(speed=[(16149, 3.6), (16283, 3.6)], horses=26, ground="dry", near=[(16149, -7), (16283, 0)])),
    (17065, "cloth", -27, 0, "s58c the rope is untied", dict(secs=.8)),
    # cast
    (4055, "cloth", -28, 0, "s13b his hand closes on his knee", dict(secs=.7)),
    (17330, "cloth", -26, .2, "s59 the banner in the wind"),
    (18066, "hooves", -16, -.2, "s61b one horse turns on the spot, then walks off", dict(speed=[(18062, 0), (18088, .75), (18132, .9)], horses=1, ground="dry", near=[(18066, 0), (18095, 0), (18132, -9)])),
    # camp (rows that are final)
    (13017, "hooves", -17, 0, "s45b about 26 horsemen canter past, left to right, 35-50 m away", dict(speed=[(13017, 5.6), (13093, 5.6)], horses=26, ground="dry", near=[(13017, -3), (13055, 0), (13093, -3)], sweep=(-.6, .6))),
    (13353, "hooves", -28, 0, "s46b one loose horse walks and stops (the clip starts at 13353, with 'A Greek')", dict(speed=[(13353, 1.5)] + halt(13413), horses=1, ground="dry")),
    (13727, "cloth", -27, 0, "s47b the banner climbs its pole, far off", dict(secs=2.6)),
    # maps
    (3277, "crown", -15, 0, "s10 the crown lands"), (3386, "thud", -20, .3, "s10 the crown is knocked away: another sound than the landing"), (17870, "crown", -15, 0, "s60 the crown lands again"),
    (5735, "hooves", -25, -.1, "s18 bands of riders cross the ice, seen from far above", dict(speed=[(5735, 3.6), (5810, 3.6)], horses=14, ground="ice", near=[(5735, -6), (5750, 0), (5800, 0), (5810, -8)])),
    (5794, "fires", -19, 0, "s18 eight places catch fire: 5796 5805 5814 5823 5831 5840 5849 5858, one low breath each, running together", dict(at=(5796, 5805, 5814, 5823, 5831, 5840, 5849, 5858))),
    # cards
    (1464, "air", -23, 0, "s06 the seal comes out of the dark", dict(secs=2.6, peak=.7, hi=320)),
    (19072, "thud", -9, 0, "s64 bars close over Vlad's flame: one low, dull thud"),
]
LATE = [(15, "clash", 1, .1, "s00a the two blades meet, 5 frames before the first word: full size, not held down for the voice"), (11247, "blade", -19, .1, "s38 the fight of the opening comes back: the blade comes down", dict(secs=.5, peak=.75)), (11260, "clash", -13, .1, "s38 the blades meet"), (11273, "stab", -17, .1, "s38 the thrust lands")]
# Offered in the notes and left out on purpose: paper unrolling (3941), breaths at 3025 and 3052, metal tone at 18513, air at 19449, the rope and bucket of the well (the man takes the bucket in his hands, it never lands), clashes in s60 (17815-17837): thin, ringing or violent sounds.
EVENTS_WAITING = []
# =====================================================================================================================================================================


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

_cache, USED = {}, set()
def raw(name):
    if name not in _cache:
        if name.startswith("src/"): p = EP / "audio/sfx_src" / name[4:]
        elif name.startswith("k/"): p = SFX_DIR / "kenney_rpg" / (name[2:] + ".ogg")
        elif name.startswith("v2/"): p = SFX_DIR / "cc0_sfx_100_v2" / f"sfx100v2_{name[3:]}.ogg"
        else: p = SFX_DIR / "cc0_sfx_100" / (name + ".ogg")
        USED.add(name); x = load_audio_stereo(p).mean(1)
        if name == "src/crowd_chatter.mp3": x = x[3 * SR:-3 * SR]   # its own fades
        _cache[name] = fades(filt(x, 25), .001, min(.05, len(x) / SR / 4))
    return _cache[name]


# ================================================================== event sounds (mono or stereo, any scale). All from real recordings.
SOFT = dict(gate=1400, thud=1400, tent=2200, roar=2400, gun=1800, launch=2500, hoofpass=1800, steps=900, crown=1100, hooves=1500, heave=320, cloth=1100, leather=1000, shield=800, wave=900, cart=420, air=520, fires=600, drum=420, blade=2600)   # gentle top per kind
def event(f0, kind, note_o):
    """One event sound at loudest-300-ms level 1, stereo."""
    o = dict(note_o[0]) if note_o else {}; end = o.pop("until", None); x = unit(filt(fx(kind, np.random.default_rng([f0, len(kind)]), **o), hi=SOFT.get(kind))); x = x if x.ndim > 1 else np.column_stack([x, x])
    return fades(x[:(end - f0) * SR // FPS], .001, min(.3, (end - f0) / FPS / 3)) if end else fades(x, .001, .05)
GROUND = dict(snow=(60, 520), ice=(70, 1300), dry=(55, 950), cloth=(50, 330))
def wave(rng):
    n = int(2.3 * SR); o = np.zeros((n, 2))
    for i in range(70):
        u = min(1, max(0, (i + rng.normal(0, 3)) / 69)); d = (1 - .8 * u) * rng.uniform(.35, 1); nm, r = (("k/dropLeather", rng.uniform(.5, .8)), ("k/cloth3", rng.uniform(.5, .75)), (f"v2/wood_hit_0{int(rng.integers(1, 4))}", rng.uniform(.4, .6)))[int(rng.choice(3, p=(.4, .42, .18)))]
        c = unit(filt(speed(raw(nm), r), 70, 900 - 450 * u)); c = fades(c[:int(.5 * SR)], .035, .2) * d; q = .5 * u; put(o, np.column_stack([c * np.sqrt(.75 - q), c * np.sqrt(.25 + q)]), int((.05 + 1.55 * u) * SR))
    return o
def hoof_hits():
    """Single hoof beats cut out of the two gallop recordings: 80 different ones, so that no beat has to come back soon."""
    if "hits" not in _cache:
        out = []
        for nm in ("src/gallop_01.ogg", "src/gallop_02.ogg"):
            x = raw(nm); H = 240; q = len(x) // H; e = ndimage.gaussian_filter1d(np.sqrt((filt(x, 60, 3000)[:q * H].reshape(q, H) ** 2).mean(1)), 1.2)
            for k in signal.find_peaks(e, distance=12, prominence=e.max() * .12)[0]: c = x[max(0, k * H - 900):k * H + 4300]; out.append(fades(c / (np.abs(c).max() + 1e-9), .004, .055))
        _cache["hits"] = out
    return _cache["hits"]
def hooves(rng, speed=((0, 1.5), (90, 1.5)), horses=1, ground="dry", near=None, sweep=None, arch=False):
    """Real hoof beats set out by gait: four beats a stride at a walk, two at a trot, three at a canter. Quieter as a horse slows, none when it stands."""
    f0, f1 = speed[0][0], speed[-1][0]; n = int((f1 - f0) / FPS * SR); o = np.zeros((n + SR // 4, 2)); H = hoof_hits(); T = lambda v: np.interp(v, [0, 1.5, 3.6, 5.6, 10], [1.3, 1.1, .70, .667, .5]); V_ = lambda t: np.interp(f0 + t * FPS, *zip(*speed)); vm = max(v for _, v in speed)
    for j in range(horses):
        d = 1 if horses == 1 else rng.uniform(.35, 1); k = rng.uniform(.94, 1.06); t = rng.uniform(0, 1) * T(max(V_(0), .3)) * (.3 if horses == 1 else 1); last = -1; p0 = .5 if horses == 1 else rng.uniform(.15, .85); r = rng.uniform(.78, .98)
        while t < n / SR - .02:
            v = V_(t); stride = T(v) * k; beats = (0, .26, .5, .77) if v < 2.4 else (0, .5) if v < 4.6 else (0, .32, .5) if v < 7.5 else (0, .2, .42, .6)
            for b in beats:
                q = t + b * stride + rng.normal(0, .016); w = V_(q) if q < n / SR else 0
                if q < 0 or w < .3 or q > n / SR - .03: continue
                i = int(rng.integers(len(H))); i = (i + 1) % len(H) if i == last else i; last = i; g = d * rng.uniform(.6, 1) * (min(1, w / min(vm, 1.5))) ** .7 * (db(np.interp(f0 + q * FPS, *zip(*near))) if near else 1); p = np.clip(p0 + (np.interp(q * SR / n, [0, 1], sweep) / 2 if sweep else 0), .05, .95)
                c = speed_(H[i], round(r * rng.uniform(.94, 1.06), 2)) * g; put(o, np.column_stack([c * np.sqrt(1 - p), c * np.sqrt(p)]), int(q * SR))
            t += stride
    o = filt(o, *GROUND[ground]); return reverb(o.mean(1), rng, .7, .25, 900, .01) if arch else o
def speed_(x, r): return np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x)
def hump(n, peak): u = np.linspace(0, 1, n); return np.where(u < peak, np.sin(np.pi / 2 * u / peak) ** 2, np.cos(np.pi / 2 * (u - peak) / (1 - peak)) ** 2)
def fx(kind, rng, **o):
    if kind == "hooves": return hooves(rng, **o)
    if kind == "wave": return wave(rng)
    if kind == "heave":  # something very heavy moving: low part of a storm, no wood, no iron
        n = int(o.get("secs", 1.5) * SR); return filt(seg("src/storm_arwen.mp3", n, rng), 45, 300) * hump(n, .4)
    if kind == "air": n = int(o.get("secs", 2) * SR); return np.column_stack([filt(seg("src/storm_arwen.mp3", n, rng), 60, o.get("hi", 520)) for _ in "lr"]) * hump(n, o.get("peak", .5))[:, None]
    if kind == "drum":   # one deep drum: a slowed slam in a large room
        x = layer((speed(raw("slam_04"), .42), 1, 0), (speed(raw("slam_02"), .4), .7, 0)); x = filt(x, 35, 420); x = x[max(0, int(np.argmax(np.abs(x) > .3 * np.abs(x).max())) - 700):]; return reverb(x, rng, 1.6, .4, 500, .02)
    if kind == "blade":  # a movement of air that gets brighter as it is faster: wind below, a recorded rush of air above. No metal
        n = int(o.get("secs", .85) * SR); pk = o.get("peak", .5); q = .5 if o.get("slow") else 1; a = seg("src/storm_arwen.mp3", n, rng); c = speed(raw("v2/air_02"), .3); c = c[int(.1 * SR):]; assert len(c) >= n, (len(c), n); N = lambda y: y / rms(y)
        return N(filt(a, 120, 600)) * hump(n, pk) + N(filt(c[:n], 500, 1500)) * .55 * q * hump(n, pk) ** 2 + N(filt(c[:n], 1100, 2400)) * .28 * q * hump(n, pk) ** 4
    if kind == "fires":
        at = o.get("at", (0, 9, 18)); f0 = at[0] - 2; x = np.zeros((int(((at[-1] - f0) / FPS + 1.7) * SR), 2))
        for i, f in enumerate(at): n = int(rng.uniform(1.1, 1.6) * SR); p = .2 + .6 * i / max(1, len(at) - 1); c = filt(seg("src/storm_arwen.mp3", n, rng, round(rng.uniform(.8, 1.1), 2)), 70, 600); c = c / rms(c) * hump(n, rng.uniform(.2, .35)) * rng.uniform(.6, 1); put(x, np.column_stack([c * np.sqrt(1 - p), c * np.sqrt(p)]), int((f - f0) / FPS * SR))
        return x
    if kind == "cloth": n = int(o.get("secs", 1.2) * SR); x = layer((speed(raw("k/cloth1"), .42), 1, 0), (speed(raw("k/cloth3"), .48), .7, .35)); return fades(x[:max(n, SR // 2)], .06, .25)
    if kind == "leather": return fades(speed(raw("k/handleSmallLeather"), .6), .03, .1)
    if kind == "shield": return layer((speed(raw(f"v2/wood_hit_0{int(rng.integers(1, 4))}"), rng.uniform(.42, .56)), 1, 0), (speed(raw("k/dropLeather"), rng.uniform(.5, .65)), .8, .01))
    if kind == "cart":  # wheels on earth: many slowed stones run together, only their low end
        n = int(o.get("secs", 3) * SR); x = np.zeros(n); k = 0.
        while (k := k + rng.exponential(1 / 14)) < n / SR - .2: put(x, speed_(raw(f"v2/stones_0{int(rng.integers(1, 4))}"), round(rng.uniform(.3, .5), 1)) * rng.exponential(.5), int(k * SR))
        return filt(x[:n], 45, 420) * np.interp(np.arange(n), [0, .25 * n, .7 * n, n], [.4, 1, 1, .0])
    if kind == "crown": q = o.get("lower", 1); return layer((speed(raw("k/bookPlace1"), .55 * q), 1, 0), (speed(raw("k/dropLeather"), .55 * q), .8, .012))
    if kind == "gate": return reverb(layer((speed(raw("slam_02"), .5), 1, 0), (speed(raw("v2/wood_hit_02"), .5), .5, .04)), rng, 1.3, .3, 1200)   # a slam only: no hinges
    if kind == "clash":  # two blades: a short real metal hit, slowed so that it is low, no long ring, nothing thin above 5 kHz
        x = layer((speed(raw("v2/metal_hit_01"), .86), 1, 0), (speed(raw("v2/metal_04"), .62), .42, .004), (speed(raw("slam_02"), .75), .55, 0)); x = filt(x, 70, 5000); x = x * np.exp(-np.maximum(0, np.arange(len(x)) / SR - .08) / .09); return reverb(x, rng, .7, .16, 2000, .02)
    if kind == "stab": return layer((speed(raw("k/dropLeather"), .62), 1, 0), (speed(raw("k/cloth3"), .7), .7, .01), (speed(raw("slam_02"), .8), .4, .01))
    if kind == "thud": return layer((speed(raw("slam_02"), .6), 1, 0), (speed(raw("k/dropLeather"), .7), .6, .01))
    if kind == "tent": return layer((speed(raw("k/cloth1"), .45), 1, 0), (speed(raw("k/cloth3"), .5), .9, .3), (speed(raw("k/cloth2"), .45), .8, .65), (speed(raw("k/dropLeather"), .5), .7, .8))
    if kind == "roar":
        c = voices("src/crowd_shouting.ogg", int(3.6 * SR), rng, .6, .85, 6); t = tt(3.6)
        return fades(reverb(layer((c * np.minimum(1, t / .4) * np.exp(-np.maximum(0, t - 1.2)), 1, 0), (speed(raw("src/battlecry.wav"), .8), .35, .1), (speed(raw("src/battlecry.wav"), .68), .3, .35)), rng, 1.6, .35, 2000), .12, 1.4)
    if kind == "gun":  # a cannon some way off, with its echo
        x = layer((raw("src/cannon_fire.ogg"), .7, 0), (speed(raw("src/bangs/cannon_02.ogg"), .6), .8, 0), (speed(raw("src/bangs/bang_03.ogg"), .6), .5, .01)); return fades(reverb(filt(x, 40, 1200), rng, 3.0, .55, 900, .07), .001, 1.2)
    if kind == "launch": return layer((speed(raw("splash_01"), .45), 1, 0), (speed(raw("splash_02"), .55), .7, .12))
    if kind == "hoofpass": x = herd(int(4 * SR), rng, 2); return fades(x * np.interp(np.arange(len(x)), [0, 1.6 * SR, 4 * SR], [.1, 1, .05])[:, None], .3, 1)
    if kind == "steps":
        n = int(o.get("secs", 3.5) * SR); x = np.zeros(n)
        for m in range(o.get("people", 1)):
            q = rng.uniform(0, .3); gap = o.get("gap", .58) * (1 + .13 * m)
            while q < n / SR - .3: put(x, filt(speed(raw(f"k/footstep0{int(rng.integers(0, 10))}"), rng.uniform(.62, .78)), 50, 700) * rng.uniform(.55, 1), int(q * SR)); q += gap * rng.uniform(.92, 1.08)
        return x * (.15 + .85 * hump(n, o["peak"])) if "peak" in o else x
    raise KeyError(kind)


# ================================================================== ambience beds (stereo, unit RMS). Only recordings; layers never line up twice.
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
def herd(n, rng, horses=11):
    """One recorded horse (two takes) as many: each at its own speed, place and distance, coming and going."""
    o = np.zeros((n, 2)); t = np.arange(n) / SR
    for j in range(horses):
        x = seg(f"src/gallop_0{1 + j % 2}.ogg", n, rng, round(rng.uniform(.74, 1.06), 2)); d = rng.uniform(.3, 1); x = filt(x, 45, 500 + 1300 * d) * d * (1 + .6 * np.sin(2 * np.pi * rng.uniform(.05, .16) * t + rng.uniform(0, 6)))
        p = rng.uniform(.1, .9); o += np.column_stack([x * np.sqrt(1 - p), x * np.sqrt(p)])
    return o
def amb(kind, n, rng):
    t = np.arange(n) / SR; N = lambda x: x / rms(x)
    slow = lambda: sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) for f in (.043, .071, .113)) / 3
    pair = lambda f: np.column_stack([f(), f()])
    wind = lambda lo, hi: N(filt(seg("src/storm_arwen.mp3", n, rng), lo, hi)) * (1 + .4 * slow()) + N(filt(seg("src/park_wind.wav", n, rng), lo * 1.5, hi)) * .35 * (1 + .5 * slow())
    if kind == "wind": return pair(lambda: wind(90, 900))
    if kind == "snow": return pair(lambda: wind(110, 1300))
    if kind == "fog": return pair(lambda: wind(70, 380))
    if kind == "leaves": return pair(lambda: N(filt(seg("src/autumn_forest.mp3", n, rng), 150, 1500)) * .8 + wind(100, 700) * .6)
    if kind == "night": return pair(lambda: N(filt(seg("src/night_forest.mp3", n, rng), 90, 1000)) * .6 + wind(80, 500) * .8)
    if kind == "insects": return pair(lambda: N(filt(seg("src/night_river_insects.mp3", n, rng), 1200, 3400)) * (1 + .3 * slow()))
    if kind == "river": return pair(lambda: N(filt(seg("src/river_flow.mp3", n, rng), 110, 1300)) * .7 + N(filt(seg("src/river_waves.mp3", n, rng), 90, 1000)) * .8)
    if kind == "camp": return pair(lambda: N(filt(voices("src/crowd_chatter.mp3", n, rng, .66, .84, 4), 140, 850)) * (1 + .3 * slow()))
    if kind == "fight": return pair(lambda: N(filt(voices("src/crowd_shouting.ogg", n, rng, .58, .86, 6), 140, 1500)) * (1 + .35 * slow()) + N(filt(voices("src/crowd_chatter.mp3", n, rng, .6, .8, 3), 120, 900)) * .4)
    if kind == "herd": return herd(n, rng)
    if kind == "march":  # a mass of feet, no step in front of the others
        o = np.zeros((n, 2)); k = 0.0
        while (k := k + rng.exponential(1 / 26)) < n / SR - .3: c = _step(int(rng.integers(0, 10)), round(rng.uniform(.45, .7), 1)); p = rng.uniform(.1, .9); put(o, np.column_stack([c * np.sqrt(1 - p), c * np.sqrt(p)]) * rng.exponential(.5), int(k * SR))
        return filt(o, 50, 900) / rms(o) + pair(lambda: N(filt(voices("src/crowd_chatter.mp3", n, rng, .6, .75, 3), 130, 600))) * .5
    raise KeyError(kind)
def _step(i, r):
    if (i, r) not in _cache: _cache[(i, r)] = speed(raw(f"k/footstep0{i}"), r)
    return _cache[(i, r)]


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
def duck(pv, pt, pm, act, word, capc, V, keep, stop):
    """Gain of the background in dB (10 ms steps). In the middle of phrases exactly as in draft 3. Around phrase ends: only words count as speech, not their fading tails, the gain moves slowly, and a dip that is much deeper than its surroundings is filled as far as the 11 dB allow.
    pv, pt, pm = power of voice, background, background in mono. keep = stretches left as they were (the fall into s39)."""
    nc = len(act); hann = lambda k: np.hanning(k) / np.hanning(k).sum(); bs = np.sqrt(np.maximum(pt, ndimage.uniform_filter1d(pt, 20)))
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
        l = 10 * np.log10(ndimage.uniform_filter1d(pm * 10 ** (h / 10), 10) + 1e-12); med = ndimage.median_filter(l[::10], 41); d = np.clip(np.interp(np.arange(nc), np.arange(len(med)) * 10, med) - l - 7.5, 0, 4); d[:200] = 0
        h = h + np.convolve(ndimage.maximum_filter1d(d, 9), hann(25), "same")
        for _ in range(4): h = h + np.convolve(need(word, 11.15, h, 3), hann(15), "same")
    return old * (1 - free) + h * free


def main():
    T0 = time.time(); log = lambda *a: print(f"[{time.time() - T0:5.0f}s]", *a, flush=True); final = "--final" in sys.argv
    if final: assert not EVENTS_WAITING, "events still without a frame: " + ", ".join(f"{r} {k}" for r, _, k, *_ in EVENTS_WAITING)
    tl = json.loads((EP / "audio/timeline.json").read_text(encoding="utf-8")); shots = json.loads((EP / "shots_raw.json").read_text(encoding="utf-8")); NF = tl["total_frames"]
    inrow = lambda f: next((r["id"] for r in shots if r["start_frame"] <= f < r["end_frame"]), "end")
    for f0, kind, *_ in EVENTS: assert inrow(f0) not in ("s39", "s44", "s51", "s53"), (f0, kind, "in a row that must have no event")
    for f0, kind, *_ in EVENTS: assert 0 <= f0 < NF , (f0, kind, "outside the film")
    voice, sr = sf.read(str(EP / "audio/voice.wav"), dtype="float32"); assert sr == SR; n = len(voice); frame = SR // FPS
    # --- speech activity (10 ms steps): pauses under 0.2 s belong to the phrase
    H = SR // 100; vm = voice.mean(1); nc = n // H; lev = np.sqrt((vm[:nc * H].reshape(nc, H) ** 2).mean(1)); act = lev > db(-42)
    for a, b in intervals(~act):
        if b - a < 20: act[a:b] = True
    for a, b in intervals(act):
        if b - a < 5: act[a:b] = False
    V = V4; log(f"voice {n / SR:.3f}s, speaking level {20 * np.log10(V):.1f} dBFS, talking {act.mean() * 100:.0f}% of the time")
    cs = lambda f: int(round(f / FPS * 100))
    # --- lift curve: how far the bed may rise in each pause
    lift = np.zeros(nc); para = {round(p["start_s"], 2) for s in shots for p in s["paras"]}
    for a, b in intervals(~act):
        g = (b - a) / 100; up_ = 15.0 if a > nc - 1700 else 6.5 if g > 1.1 else 5.0 if any(abs(b / 100 - p) < .12 for p in para) else 2.0
        lift[a + 14:max(a + 14, b - 14)] = up_
    r = slice(cs(11430), cs(11515)); lift[r] = np.minimum(lift[r], 3)   # s39: the held note stays level
    k = np.hanning(27); k /= k.sum(); lift = np.convolve(lift, k, "same"); lift[act & (lift < 1.0)] *= .5
    end_i = int(tl["speech_end_s"] * 100); ramp = np.clip((np.arange(nc) - end_i) / 160, 0, 1); lift = np.where(np.arange(nc) > end_i, 9 * np.sin(ramp * np.pi / 2) ** 2, lift)
    for a, b, e, g in CRESTS: lift[cs(a):cs(e)] = 14 * np.interp(np.arange(cs(a), cs(e)), [cs(a), cs(a) + 25, cs(b), cs(e)], [0, 1, 1, 0])
    up = lambda c: np.interp(np.arange(n), np.arange(nc) * H + H / 2, c).astype(np.float32)

    # --- music
    music = np.zeros((n, 2), np.float32); report = []; pool = ThreadPoolExecutor(2)
    for name in dict.fromkeys(m[2] for m in MUSIC):
        src = load_audio_stereo(EP / "audio/music_src" / (name + ".mp3")).astype(np.float32); m = src.mean(1)
        for a, b, nm, off, level, fi, fo, why in MUSIC:
            if nm != name: continue
            i0, i1 = a * frame, min(n, b * frame); Ln = i1 - i0; s2 = src
            if off == "END":  # the track's last audible note lands 0.5 s before the end of the film
                last = np.where(ndimage.uniform_filter1d(np.abs(m), 4800) > db(-52))[0][-1]; o = last - (Ln - SR // 2); s2 = np.vstack([src[:last + 1], np.zeros((SR, 2), np.float32)])
            else:
                o = int(off * SR)
                if fi <= .6 and o > SR:  # hard entries start just before a strong beat
                    e = np.sqrt(ndimage.uniform_filter1d(m[o - SR:o + SR] ** 2, 960)); d = e[1440:] - e[:-1440]; o = o - SR + int(np.argmax(d)) + 480
            assert o >= 0 and o + Ln <= len(s2) + 10, (name, o / SR, Ln / SR, len(s2) / SR); sg = s2[o:o + Ln].copy(); sg -= (filt(sg, hi=95, order=1) * .45).astype(np.float32)   # less sub-bass, so that the cue is still there on a phone
            q = Ln // H; r = np.sqrt(ndimage.uniform_filter1d((sg.mean(1)[:q * H].reshape(q, H) ** 2).mean(1), 700, mode="nearest")); r = np.maximum(r, r.max() * .12)  # ride slow swings by 70%
            sg *= np.interp(np.arange(Ln), np.arange(q) * H, (np.median(r) / r) ** (.7 if off != "END" else .25)).astype(np.float32)[:, None]; sg *= V / rms(sg.mean(1)) * db(level + 1.5)
            e = np.sqrt(ndimage.uniform_filter1d((sg.mean(1)[:q * H].reshape(q, H) ** 2).mean(1), 90, mode="nearest")); lack = np.median(e) * db(-4) / np.maximum(e, 1e-9); lift_ = ndimage.uniform_filter1d(np.clip(lack, 1, db(14)), 60)   # a thin place inside a track comes up by at most 14 dB
            if off == "END": lift_[-1200:] = 1   # the last 12 s die away as written
            sg *= np.interp(np.arange(Ln), np.arange(q) * H, lift_).astype(np.float32)[:, None]; na, nb = int(max(fi, .01) * SR), int(max(fo, .01) * SR)
            sg[:na] *= np.sin(np.linspace(0, np.pi / 2, na))[:, None].astype(np.float32); sg[-nb:] *= np.cos(np.linspace(0, np.pi / 2, nb))[:, None].astype(np.float32); put(music, sg, i0); report.append({"track": name, "in_s": round(a / FPS, 1), "out_s": round(b / FPS, 1), "from_s": round(o / SR, 1), "why": why})
        del src, m
    report.sort(key=lambda r: r["in_s"])
    b_, a_ = signal.iirpeak(2300, .9, fs=SR); music -= (signal.lfilter(b_, a_, music, axis=0) * (1 - db(-4.5))).astype(np.float32)  # room for consonants
    lc = up(lift); music *= (10 ** (lc / 20))[:, None]; log("music", len(MUSIC), "cues")

    # --- ambience: rises half as much as music in pauses. A very low air tone runs under everything except the full stop
    bed = np.zeros((n, 2), np.float32); rng = np.random.default_rng(1462)
    for i in range(0, n, SR * 60): m = min(SR * 60, n - i); bed[i:i + m] += (filt(rng.standard_normal((m, 2)), 80, 1200) * db(-66) * 3).astype(np.float32)
    def one(row):
        a, b, kind, level, fd, note = row; x = filt(np.nan_to_num(amb(kind, (min(b, NF) - a) * frame, np.random.default_rng([a, b, len(kind)]))), 40); return a, fades(x / rms(x.mean(1)) * V * db(level), fd, fd)
    for a, x in map(one, BEDS): put(bed, x, a * frame)
    bed *= (10 ** (lc * .5 / 20))[:, None]; f = int(6 * SR); bed[-f:] *= np.linspace(1, .15, f)[:, None]; bed[-SR // 5:] *= np.linspace(1, 0, SR // 5)[:, None]; log("ambience", len(BEDS), "beds")

    # --- events
    EV_LEN = {}; ev = np.zeros((n, 2), np.float32)
    for f0, kind, level, pan, note, *o in EVENTS:
        x = event(f0, kind, o) * V * db(level); x *= np.sqrt([1 - pan, 1 + pan]); put(ev, x.astype(np.float32), f0 * frame); EV_LEN[(f0, kind)] = len(x) / SR
    es = np.sqrt((ev.mean(1)[:nc * H].reshape(nc, H) ** 2).mean(1)); es = ndimage.maximum_filter1d(es, 15); near = ndimage.maximum_filter1d(act.astype(np.uint8), 15) > 0   # under words an event is set to its own place first, so that it never pushes the music down with it
    ev *= up(ndimage.uniform_filter1d(np.where(near, np.minimum(1, V * db(-CAP_DB - 3) / (es + 1e-9)), 1), 15))[:, None]
    es = np.sqrt((ev.mean(1)[:nc * H].reshape(nc, H) ** 2).mean(1)); push = np.clip(20 * np.log10(ndimage.maximum_filter1d(es, 25) / V + 1e-9) + 8, 0, 3); music *= (10 ** (-up(ndimage.uniform_filter1d(push, 21)) / 20))[:, None]
    log("events", len(EVENTS), "placed,", len(EVENTS_WAITING), "waiting for a frame")

    # --- hold the whole bed under the words
    amb_ = bed + ev; plain = amb_.mean(1) / (10 ** (lc * .5 / 20)); mplain = music.mean(1) / (10 ** (lc / 20)); tot = music + amb_; del music, bed, ev; W = 20; P = lambda x: (x[:nc * H].astype(np.float32).reshape(nc, H, -1) ** 2).mean((1, 2))
    vp = P(voice) * act; vs = np.sqrt(ndimage.uniform_filter1d(vp, 50) / np.maximum(ndimage.uniform_filter1d(act.astype(float), 50), .02)); vs = ndimage.minimum_filter1d(np.where(act, np.clip(vs, V * db(-6), V * 1.3), V), 25)
    bs = np.sqrt(np.maximum(P(tot), ndimage.uniform_filter1d(P(tot), W))); nxt = np.full(nc, 999.0); idx = np.where(act)[0]; q = np.searchsorted(idx, np.arange(nc)); ok = q < len(idx); nxt[ok] = (idx[q[ok]] - np.arange(nc)[ok]) / 100
    capc = np.where(act, vs * db(-CAP_DB), V * db(np.minimum(8, -CAP_DB + 48 * nxt)))
    for a, b, e, g in CRESTS: r = slice(cs(a), cs(e)); capc[r] = np.where(act[r], capc[r], V * db(np.interp(np.arange(cs(a), cs(e)), [cs(b), cs(e)], [g, -CAP_DB])))
    level = 10 * np.log10(ndimage.uniform_filter1d(P(voice), 5) + 1e-12); word = words(act, level, 20 * np.log10(V))
    h = duck(P(voice), P(tot), (tot[:nc * H].mean(1).reshape(nc, H) ** 2).mean(1), act, word, capc, V, [(cs(a) - 130, cs(e) + 230) for a, _, e, _ in CRESTS], int((n / SR - 14) * 100)); held = 100 * np.mean(h[act] < -3); gg = up(10 ** (h / 20))[:, None]; tot *= gg; amb_ *= gg
    log(f"bed held back by more than 3 dB in {held:.0f}% of speech time")

    # --- master
    # From the join on draft 4 is the film sound. Its gain is measured from it (100 ms blocks the limiter left alone), so the opening sits at the same height
    d4, sr = sf.read(str(EP / "audio/master_draft4.wav"), dtype="float32"); assert sr == SR and len(d4) == n; j0, j1 = (f * frame for f in JOIN); q = SR // 10; k = (n - j1) // q * q; X = (voice + tot)[j1:j1 + k].reshape(-1, q * 2); Y = d4[j1:j1 + k].reshape(-1, q * 2); e = (X * X).sum(1); r = ((X * Y).sum(1) / (e + 1e-12))[e > np.median(e)]; gain = float(np.median(r)); del X, Y
    out, red = limit((voice + tot) * gain, db(TP)); W = np.zeros(n, np.float32)          # 1 = the new mix, 0 = draft 4
    for f in P2_BLOWS: W[(f - 6) * frame:(f + P2_TAIL) * frame] = 1.
    keep = W[j1:] == 0; dif = np.abs(out[j1:] - d4[j1:]).max(1); dif[~keep] = 0; at = int(dif.argmax()) + j1; print("largest difference outside the new blows: frame", at / frame); far = 20 * np.log10(dif.max() + 1e-9); same = dict(gain_db=round(20 * np.log10(gain), 3), new_mix_against_draft4_after_join_max_dbfs=round(float(far), 1)); log("join", same); assert far < -50, "the new mix is not the same as draft 4 after the join"
    w = np.linspace(0, 1, j1 - j0, dtype=np.float32)[:, None]; out[j0:j1] = out[j0:j1] * (1 - w) + d4[j0:j1] * w; r_ = 5 * frame; W = (lambda c: ((c[np.minimum(np.arange(n) + r_ // 2, n - 1)] - c[np.maximum(np.arange(n) - r_ // 2, 0)]) / r_).astype(np.float32)[:, None])(np.cumsum(W, dtype=np.float64)); out[j1:] = d4[j1:] * (1 - W[j1:]) + out[j1:] * W[j1:]; del d4
    late = np.zeros_like(out)   # the fight comes back in s38d: these few sounds are laid over the finished mix
    for f0, kind, level, pan, note, *o in LATE: x = event(f0, kind, o) * V * db(level) * gain * np.sqrt([1 - pan, 1 + pan]); put(late, x.astype(np.float32), f0 * frame)
    for a, b in ((0, 75), (11237, 11363)): a, b = a * frame, b * frame; seg, _ = limit(out[a:b] + late[a:b], db(TP)); w = np.clip(np.arange(b - a)[::-1] / SR * 20, 0, 1)[:, None].astype(np.float32); w = w if a == 0 else w * np.clip(np.arange(b - a) / SR * 20, 0, 1)[:, None].astype(np.float32); out[a:b] = out[a:b] * (1 - w) + seg * w
    p = EP / ("audio/master.wav" if final else f"audio/master{TAG}.wav"); sf.write(str(p), np.clip(out, -.98, .98), SR, subtype="PCM_24"); log(p.name, "written")
    G = (gain * red)[:, None]; b2 = (tot * G).astype(np.float32); a2 = (amb_ * G).astype(np.float32); v2 = voice * G; del tot, amb_; b2 += late; a2 += late; del late
    tmp = EP / "audio/_bed.wav"; sf.write(str(tmp), b2, SR, subtype="PCM_24"); subprocess.run([str(FFMPEG), "-y", "-v", "error", "-i", str(tmp), "-b:a", "192k", str(EP / f"audio/bed_only{TAG}.mp3")], check=True); tmp.unlink()

    # --- gates (voice and bed after the same gain and limiter)
    pv, pb = P(v2), P(b2); res = {}
    def snr(win, mask=None):
        o = []
        for i in range(0, nc - win, max(1, win // 4)):
            m = (word if mask is None else mask)[i:i + win]
            if m.mean() >= .5: o.append((10 * np.log10(pv[i:i + win][m].mean() / (pb[i:i + win][m].mean() + 1e-15)), i / 100))
        return sorted(o)
    s5, s2 = snr(50), snr(200); strict = snr(50, act)   # s5, s2: words only; strict: the old measure, fading tails counted as speech
    eb = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(p), "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]; val = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", eb)[1])
    joins = sorted({f for r in (MUSIC, BEDS) for x in r for f in x[:2] if 0 < f < NF - 20}); bm = b2.mean(1); clicks = []   # biggest sample step within 15 ms of every cue edge, against the 20th biggest within 3 s around it (drum hits are as steep as that everywhere)
    for f in joins:
        c = f * frame; h = min(3 * SR, c, len(bm) - c); d = np.abs(np.diff(bm[c - h:c + h])); w = int(.015 * SR); near = d[h - w:h + w].max(); far = np.sort(np.concatenate([d[:h - w], d[h + w:]]))[-20]
        if near > 2 * far and near > .01: clicks.append((f, round(float(near), 3)))
    L = lambda x, f, g: round(20 * np.log10(rms(x[int(f * frame):int(g * frame)]) + 1e-9), 1)
    res["join_with_draft_4"] = same; res.update(file=p.name, draft=not final, duration_s=round(n / SR, 3), same_length=len(out) == n, speech_over_bed_min_db_500ms=round(s5[0][0], 1), at_s=s5[0][1], windows_checked=len(s5), windows_below_11db=sum(a < 11 for a, _ in s5), five_worst=[(round(a, 1), b) for a, b in s5[:5]], median_db=round(s5[len(s5) // 2][0], 1), strict_min_db_500ms=round(strict[0][0], 1), strict_windows=len(strict), strict_windows_below_11db=[(round(a, 1), b) for a, b in strict if a < 11], tails_left_out_s=round(float((act & ~word).sum()) / 100, 1),
               speech_over_bed_min_db_2s=round(s2[0][0], 1), integrated_lufs=val("I"), true_peak_dbtp=val("Peak"), lra=val("LRA"), samples_at_full_scale=int((np.abs(out) >= .98).sum()), limiter_max_reduction_db=round(-20 * np.log10(red.min()), 1), limiter_active_pct=round(100 * float(np.mean(red < .98)), 2),
               joins_checked=len(joins), clicks_at_joins=clicks, levels={"end of s02, 795-811, bed dBFS": L(b2, 795, 811), "s03 bed dBFS": L(b2, 832, 900), "end of s38, 11372-11384, bed dBFS": L(b2, 11372, 11384), "s39 bed dBFS": L(b2, 11412, 11505), "s50-s53 bed dBFS": L(b2, 14760, 15690), "typical bed dBFS (median row)": None},
               events_placed=len(EVENTS), events_waiting=[f"{r}: {k} ({w}) from notes_{g}.md" for r, g, k, _, w in EVENTS_WAITING], used_sfx=sorted(USED), music=report)
    rows = audit(b2, a2, plain, shots, NF); top = tops(b2, a2, plain, mplain, act, shots, EV_LEN); res["levels"]["typical bed dBFS (median row)"] = float(np.median([r["bed_dbfs"] for r in rows])); res["audit_flags"] = [f"{r['row']}: {', '.join(r['flags'])}" for r in rows if r["flags"]]
    from quiet import stretches, dips
    fade0 = n / SR - 6; mu = (b2 - a2).mean(1); res["quiet_limits"] = QUIET; res["quiet_background"] = stretches(b2.mean(1), *QUIET["bed"], fade0); res["quiet_music_alone"] = stretches(mu, *QUIET["music"], fade0)
    res["longest_under_-42_s"] = max([x[1] for x in stretches(b2.mean(1), -42, .1, fade0)] + [0]); res["longest_under_-38_s"] = max([x[1] for x in stretches(b2.mean(1), -38, .1, fade0)] + [0]); res["music_alone_longest_under_-42_s"] = max([x[1] for x in stretches(mu, -42, .1, fade0)] + [0])
    res["dips_over_10_db_under_the_median_of_4_s"] = dips(b2.mean(1), 10, fade0)
    gate = {"no hole in the background": not res["quiet_background"], "no hole in the music": not res["quiet_music_alone"], "speech>=11": s5[0][0] >= 11, "lufs": abs(res["integrated_lufs"] + 14) <= .3, "tp": res["true_peak_dbtp"] <= -1.5, "len": res["same_length"], "clip": res["samples_at_full_scale"] == 0, "no clicks": not clicks, "s39 drop is felt (12 dB or more)": res["levels"]["end of s38, 11372-11384, bed dBFS"] - res["levels"]["s39 bed dBFS"] >= 12, "audit clean": not res["audit_flags"]}
    res["gates"] = {k: bool(v) for k, v in gate.items()}; (EP / f"audio/mix_report{TAG}.json").write_text(json.dumps(res, indent=1, default=float, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("music", "used_sfx", "events_waiting")}, indent=1, default=float)); credits(); text(shots, tl, res); picture(b2, shots, NF); subprocess.run([str(FFMPEG), "-y", "-v", "error", "-i", str(p), "-b:a", "192k", str(p.with_name(p.stem + "_preview.mp3"))], check=True)
    bad = [k for k in ("no hole in the background", "no hole in the music", "speech>=11", "lufs", "tp", "clip") if not res["gates"][k]]; log("FAILED: " + ", ".join(bad) if bad else "gates that stop the build: all passed", "done"); sys.exit(1 if bad else 0)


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
def audit(b2, a2, plain, shots, NF):
    frame = SR // FPS; rows = []; edges = [(s["id"], s["start_frame"], s["end_frame"]) for s in shots] + [("end screen", shots[-1]["end_frame"], NF)]
    for rid, a, b in edges:
        x = b2[a * frame:b * frame].mean(1); y = a2[a * frame:b * frame].mean(1); f, S = signal.welch(x, SR, nperseg=8192); T = S.sum(); band = [round(100 * S[(f >= lo) & (f < hi)].sum() / T) for lo, hi in ((0, 120), (120, 500), (500, 2000), (2000, 5000), (5000, 24000))]
        th, hz = lines(x); ra = repeat(plain[a * frame:b * frame]);   # before the ducking: the voice's own rhythm would otherwise count as a repeat
        lv = 20 * np.log10(np.sqrt((x[:len(x) // 4800 * 4800].reshape(-1, 4800) ** 2).mean(1)) + 1e-9); fl = []
        if th > 5: fl.append(f"thin tone {hz:.0f} Hz in {th:.0f}% of the row")
        if ra[0] > .45 and rms(y) > db(-55): fl.append(f"effects repeat every {ra[1]:.2f} s ({ra[2]}, {ra[0]:.2f})")
        if band[3] + band[4] > 12: fl.append(f"{band[3] + band[4]}% of the energy is above 2 kHz")
        rows.append({"row": rid, "start_s": round(a / FPS, 1), "bed_dbfs": round(20 * np.log10(rms(x) + 1e-9), 1), "loudest_100ms_dbfs": round(float(lv.max()), 1), "ambience_dbfs": round(20 * np.log10(rms(y) + 1e-9), 1), "bands_pct_120_500_2k_5k_up": band, "thin_pct": round(float(th), 1), "thin_hz": round(hz), "repeat": round(ra[0], 2), "repeat_lag_s": ra[1], "flags": fl})
    T34 = next(s for s in shots if s["id"] == "s34")
    # do the detectors work? the same bed with a whistle and with a repeating tick must both be caught
    x = b2[T34["start_frame"] * frame:T34["end_frame"] * frame].mean(1).astype(float); y = plain[T34["start_frame"] * frame:T34["end_frame"] * frame].astype(float); t = np.arange(len(x)) / SR
    w = x + np.sin(2 * np.pi * 3100 * t) * db(-50); tick = np.array(y); [put(tick, raw("k/creak1") * db(-30) / unit_rms(raw("k/creak1")), int(k * SR)) for k in np.arange(.2, len(x) / SR - 1, 1.7)]; USED.discard("k/creak1")
    fast = np.array(y); [put(fast, raw("k/footstep05") * db(-34) / unit_rms(raw("k/footstep05")), int(k * SR)) for k in np.arange(.2, len(x) / SR - 1, 1 / 6)]
    test = {"whistle at -53 dBFS, share of time found (%)": round(float(lines(w)[0])), "a creak every 1.7 s, repeat score": round(repeat(tick)[0], 2), "a clatter 6 times a second, repeat score": round(repeat(fast)[0], 2), "same row clean": [round(float(lines(x)[0])), round(repeat(y)[0], 2)]}
    (EP / f"audio/bed_audit{TAG}.json").write_text(json.dumps({"how": "Measured on the background without the voice, at its level in the film. Music pulses are not counted as repetition; ambience and event sounds are, measured before the ducking under the voice.", "limits": "thin > 5% of a row, repeat > 0.45, more than 12% of energy above 2 kHz", "detector_test": test, "rows": rows}, indent=1, default=float), encoding="utf-8")
    print("detector test:", test)
    for r in rows: print(f"{r['row']:>10} {r['start_s']:6.1f}s bed {r['bed_dbfs']:6.1f} amb {r['ambience_dbfs']:6.1f} bands {r['bands_pct_120_500_2k_5k_up']} thin {r['thin_pct']} ({r['thin_hz']}) repeat {r['repeat']} @{r['repeat_lag_s']}", "  <<< " + "; ".join(r["flags"]) if r["flags"] else "")
    return rows
def tops(b2, a2, plain, mplain, act, shots, EV_LEN):
    """The 10 loudest and the 10 most repetitive places of the background alone, at least 4 s apart, and what is playing there."""
    ts = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"; mb = b2.mean(1); ma = a2.mean(1)
    def what(t, w):
        a, b = t * FPS, (t + w) * FPS; hit = lambda x, y: x < b and y > a
        return {"time": ts(t), "film_frame": round(a), "row": next((s["id"] for s in shots if s["start_frame"] <= a + (b - a) / 2 < s["end_frame"]), "end screen"), "music": [m[2] for m in MUSIC if hit(m[0], m[1])], "beds": [f"{x[2]} ({x[5]})" for x in BEDS if hit(x[0], x[1])], "events": [f"{e[1]}: {e[4]}" for e in EVENTS if hit(e[0], e[0] + EV_LEN[(e[0], e[1])] * FPS)]}
    def pick(sc, hop):
        out = []
        for i in np.argsort(sc)[::-1]:
            if sc[i] <= 0 or len(out) == 10: break
            if all(abs(i - j) * hop >= 4 for j in out): out.append(int(i))
        return out
    K = np.square(k_weight(b2)).sum(1); w, h = SR, SR // 10; c = np.concatenate([[0], np.cumsum(K)]); i = np.arange(0, len(K) - w, h); lv = -.691 + 10 * np.log10((c[i + w] - c[i]) / w + 1e-12); loud = []
    for j in pick(lv + 200, .1):
        a = j * h; talk = act[j * 10:j * 10 + 100].mean(); r = 20 * np.log10(rms(ma[a:a + w]) / rms(mb[a:a + w] - ma[a:a + w])); loud.append({**what(j / 10, 1), "loudness_lufs_1s": round(float(lv[j]), 1), "narrator_talking_pct": round(100 * float(talk)), "effects_minus_music_db": round(float(r), 1)})
    rep, both, W, hop = [], [], 8, 1; n = len(plain) // SR; sc = np.zeros((3, n - W)); lag = np.zeros((3, n - W)); vis = np.array([20 * np.log10(rms(mb[k * SR:(k + W) * SR])) > -58 for k in range(n - W)])
    for k in range(n - W):
        for q, x in enumerate((plain + mplain, plain, mplain)): z = repeat(x[k * SR:(k + W) * SR]) if vis[k] else (0, 0, ""); sc[q, k], lag[q, k] = z[0], z[1]
    row = lambda q, k: {**what(k, W), "score": round(float(sc[q, k]), 2), "every_s": round(float(lag[q, k]), 2), "effects_alone": round(float(sc[1, k]), 2), "music_alone": round(float(sc[2, k]), 2)}
    both = [row(0, k) for k in pick(sc[0], hop)]; rep = [row(1, k) for k in pick(sc[1], hop)]
    p = EP / f"audio/bed_audit{TAG}.json"; j = json.loads(p.read_text(encoding="utf-8")); j["ten_loudest"] = loud; j["ten_most_repetitive_whole_background"] = both; j["ten_most_repetitive_effects_only"] = rep; p.write_text(json.dumps(j, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    for nm, l in (("LOUDEST", loud), ("REPETITIVE, WHOLE BACKGROUND", both), ("REPETITIVE, EFFECTS ONLY", rep)):
        print("---", nm); [print({k: v for k, v in x.items()}) for x in l]
    return j
def unit_rms(x): return rms(x)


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


# ================================================================== credits, captions, description, episode.json
OGA = "https://opengameart.org/content/"; CC0 = "CC0 1.0"
SRC = {"cannon_fire": ("battle-at-sea", "Thimras", CC0), "crowd_shouting": ("crowd-shoutingspeaking-ambience", "StarNinjas", CC0), "storm_arwen": ("storm-arwen-2022", "Tsorthan Grove", CC0), "river_waves": ("sea-and-river-wave-sounds", "RandomMind", CC0), "bangs/": ("25-cc0-bang-firework-sfx", "rubberduck", CC0),
       "park_wind": ("park-ambiences", "Thimras", CC0), "crowd_chatter": ("free-crowd-cheering-sounds", "Gregor Quendel", "CC BY 4.0"), "gallop_0": ("horse-gallop-loop", "Alan McKinney (alanmcki)", "CC BY 3.0"), "battlecry": ("battlecry", "spookymodem", "CC BY 3.0")}
AUS = ("cc0-nature-rain-water-ambiences-11-long-field-recordings-%C2%B7-52-min", "AustralWaves, curated by yorgen", CC0)
def credits():
    [fx(k, np.random.default_rng(1)) for k in {e[2] for e in EVENTS_WAITING}]   # sounds that are ready but not placed yet are credited too
    out = []
    for u in sorted(USED):
        if u.startswith("src/"): page, who, lic = next((v for k, v in SRC.items() if u[4:].startswith(k)), AUS); url, f = OGA + page, "audio/sfx_src/" + u[4:]
        else:
            lic = CC0; url, who, f = (("https://opengameart.org/sites/default/files/RPGsounds_Kenney.zip", "Kenney", f"studio/assets/sfx/kenney_rpg/{u[2:]}.ogg") if u.startswith("k/") else ("https://opengameart.org/sites/default/files/sfx_100_v2.zip", "rubberduck", f"studio/assets/sfx/cc0_sfx_100_v2/sfx100v2_{u[3:]}.ogg") if u.startswith("v2/")
                                      else ("https://opengameart.org/sites/default/files/100-CC0-SFX_0.zip", "rubberduck", f"studio/assets/sfx/cc0_sfx_100/{u}.ogg"))
        out.append({"file": f, "source_url": url, "author": who, "licence": lic})
    mus = [{"track": t, "author": "Kevin MacLeod (incompetech.com)", "licence": "CC BY 4.0", "source_url": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/" + t.replace(" ", "%20") + ".mp3"} for t in dict.fromkeys(m[2] for m in MUSIC)]
    (EP / "audio/sfx_credits.json").write_text(json.dumps({"attribution_required": True, "note": "Every ambience and event is a recording. The only generated sound is a very low air tone (about -70 dBFS) so that pauses are not digital silence.", "music": mus, "files": out}, indent=1, ensure_ascii=False), encoding="utf-8")


def captions(shots):
    """Script spelling with real word times: the spoken tokens (phonetic names, '1453', 'By 1478') are aligned to the script's words."""
    import difflib
    leads = {round(q["start_s"], 2): len(q["lead"].split()) for q in json.loads((EP / "audio/timeline.json").read_text(encoding="utf-8"))["quotes"]}
    norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace("ò", "o")); cues = []
    say = {"doukas": "dookas", "mircea": "meercha", "hunyadi": "hoonyadi", "hunyadis": "hoonyadis", "radu": "rahdoo", "dracul": "drahkool", "giurgiu": "joorjoo", "laonikos": "lahonikos", "chalkokondyles": "halkokondeelees", "mihailovi": "mihailovich", "trgovite": "turgovishteh"}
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


DESC = """In June 1462, Dracula rode into a camp of tens of thousands of men, to kill one of them.

His target was Sultan Mehmed II, who had taken Constantinople. This Dracula was no vampire: he was Vlad III, prince of Wallachia, once a hostage at the Ottoman court with his younger brother Radu. This is the story of the night attack, of the wrong tents, of the people on both sides who paid for it, and of the brother who took the throne.

CHAPTERS
{chapters}

WHERE THE SOURCES DISAGREE
All dates are Julian. These points are disputed or rest on one writer, and the film says so where it matters:
- The date of the attack: 17 June 1462 is the most likely night, worked out from the witnesses and the moon
- The size of both armies: writers of the time gave the sultan 150,000 to 300,000 men
- Who set the trap at Giurgiu, and how Hamza died
- The wrong tents: one Greek historian, who was not there
- The losses that night: three witnesses, three answers
- The field of stakes: "twenty thousand" was hearsay when it was written down
- The letter in which Vlad offers to help the sultan: most historians think it was forged

SHOWN OR SIMPLIFIED
The 3D models of tents, towns, clothes and faces are reconstructions. The crowds are staging, not a count. The colours of the sultan's camp follow a description of an earlier sultan's tents; the colour of the ministers' tents is our guess. Vlad's face follows the one eyewitness description. No portrait of Radu is known, so his face is never shown.

SOURCES
- Vlad's letter to King Matthias, 11 February 1462 (Latin), in I. Bogdan, 1896: https://archive.org/details/bogdan-ioan-vlad-tepes-si-naratiunile-germane-si-rusesti-asupra-lui
- Laonikos Chalkokondyles, book 9, English extracts by A. Kaldellis: https://www.medievalists.net/2015/01/impalings-vlad-impaler/
- Doukas, trans. H. J. Magoulias: https://archive.org/details/doukas_decline_fall_byzantium_to_ottoman_turks
- Konstantin Mihailović (Old Polish), ed. J. Łoś, 1912: https://archive.org/details/pamietnikijancza00mihauoft
- Kritoboulos, trans. C. T. Riggs: http://macedonia.kroraina.com/en/kmc/kmc_4.htm
- Tursun Beg and Enveri, in Cronici turcești I, 1966 (Romanian)
- Bishop Nicholas of Modruš, in C. Manea-Grgin, 2005: https://hrcak.srce.hr/file/19561
- Venetian reports from Buda, 1462: https://archive.org/details/magyardiplomacz01mattgoog
- Ș. Andreescu, Vlad Țepeș (Dracula): https://archive.org/details/andreescu-stefan-vlad-tepes-dracula.-intre-legenda-si-adevar-istoric-scan-istor
- Bram Stoker, Dracula, 1897: https://www.gutenberg.org/ebooks/345
The words of Vlad and of Konstantin Mihailović are our own translations.

MUSIC
{tracks} by Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0. https://creativecommons.org/licenses/by/4.0/ (edited and mixed)

SOUND
Crowd ambience: Gregor Quendel, CC BY 4.0. Horses: Alan McKinney, CC BY 3.0. https://creativecommons.org/licenses/by/3.0/ All edited. Other recordings are CC0, via OpenGameArt.

PICTURES
- Matthias Corvinus, from a Corvina codex. Attributed to Ambrogio de Predis, 1486-1490. Public domain, via Wikimedia Commons
- Statue of John Hunyadi, Heroes' Square, Budapest. Photo: Karelj, 2009. Public domain, via Wikimedia Commons
The dragon seal is our own drawing from a written description, not a copy. The book pages are typeset by us (W. Wilkinson, 1820, p. 19; Stoker, ch. 3).

MAPS
- Rivers: © OpenStreetMap contributors, ODbL, https://www.openstreetmap.org/copyright
- Water: Global Surface Water, source: EC JRC/Google (Pekel et al., Nature, 2016)
- Elevation: Terrain Tiles (Mapzen, AWS Open Data): SRTM and GMTED2010 courtesy of the U.S. Geological Survey; ETOPO1, NOAA; EU-DEM, produced using Copernicus data and information funded by the European Union
District shapes and their order are illustration only.

Animated in 3D with an AI narrator.
"""
def text(shots, tl, res=None):
    n_cap = captions(shots); stamp = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"; first = {}
    for s in shots: first.setdefault(s["chapter"], s["start_frame"] / FPS)   # chapter = first frame of its first row, as the picture cuts there
    names = {c["id"]: c["title"] for c in tl["chapters"]}
    body = DESC.format(chapters="\n".join(f"{stamp(first[k])} {names[k]}" for k in sorted(first)), tracks=", ".join(f'"{t}"' for t in dict.fromkeys(m[2] for m in MUSIC)))
    assert not re.search("[<>]", body) and len(body) <= 5000, len(body); (EP / "description.txt").write_text(body, encoding="utf-8"); print("description", len(body), "characters (limit 5000)")
    p = EP / "episode.json"; ep = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    base = {"slug": EP.name, "format": "youtube_longform_16x9", "title": "Dracula Went to Kill the Sultan. He Found the Wrong Tent.", "title_alternates": ["Dracula Terrified an Army. His Brother Took His Throne.", "The Night Dracula Rode Into the Sultan's Camp"], "thumbnail_text": "WRONG TENT", "producer": "claude",
            "style": "Blender 3D scenes + Remotion maps, portraits and quote cards (1920x1080, 30 fps)", "status": "in_production", "created": "2026-12-23",
            "voice": "edge:en-US-BrianMultilingualNeural rate=+2% (narrator) + 4 quote voices: ChristopherNeural (Vlad), RogerNeural (Doukas), ConnorNeural (Konstantin Mihailović), OliverNeural (Laonikos)",
            "tags": ["vlad the impaler", "vlad iii", "dracula history", "real dracula", "night attack at targoviste", "wallachia", "mehmed the conqueror", "mehmed ii", "radu the handsome", "ottoman empire", "ottoman history", "janissaries", "matthias corvinus", "1462", "medieval warfare", "animated history", "history documentary", "unburied"],
            "disclosure_line": "Animated in 3D with an AI narrator."}
    for k, v in base.items(): ep.setdefault(k, v)   # never overwrites what another step wrote
    ep["planned"] = {"duration_s": tl["duration_s"], "frames": tl["total_frames"], "resolution": "1920x1080", "fps": FPS, "chapters": len(first), "captions": n_cap, "music_tracks": len({m[2] for m in MUSIC})}
    if res: ep["audio_draft" if res["draft"] else "audio_final"] = {"file": "audio/" + res["file"], "integrated_lufs": float(res["integrated_lufs"]), "true_peak_dbtp": float(res["true_peak_dbtp"]), "min_speech_over_bed_db": float(res["speech_over_bed_min_db_500ms"]), "events_placed": res["events_placed"], "events_waiting": len(res["events_waiting"])}
    p.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    if "--text" in sys.argv: text(json.loads((EP / "shots_raw.json").read_text(encoding="utf-8")), json.loads((EP / "audio/timeline.json").read_text(encoding="utf-8")))
    else: main()
