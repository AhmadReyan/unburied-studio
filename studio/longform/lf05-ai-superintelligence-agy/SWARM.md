# LF05 build brief. Read this, then your rows in script.md and shots_raw.json, then sources.md
Film: "They Tested If AI Would Let a Man Die. Most Did." 16:9, 1920x1080, 30 fps, about 7:45. Words are final. **Frame times may still move once (voice change): in stage 1 do not build anything on exact frames.** The main session tells you when they are locked.
Bar: better than LF03 and LF04. Method and every known fault: repo root `.claude/skills/blender-longform-3d/SKILL.md` (read all of it). LF03 and LF04 folders next to this one are READ ONLY; copy code from them, never edit them.

## The one idea
The same scene three times. Ch 1: a machine sure of its goal lets the man die. Ch 5: we learn why. Ch 6: the same shots again, but the machine is unsure (visor cyan), and the door opens. Shots of s01, s02, s04 and their returns (s46, s49, s54, s55) use the SAME camera so the viewer feels the difference.

## Look
Bone white porcelain #E9E2D4, obsidian #0C0E10, warm tungsten amber, one accent at a time. Visor: cyan #4CE0FF helpful, gold #FFB84D calculating, amber red #FF453A sealed. Shadows neutral to slightly teal. **No blue and purple neon, no Terminator, no red eyes, no skull, no generic "AI brain".** Dark rooms, few lights, real materials, shallow depth of field on close shots. `fx.finish()` last in each shot; bloom small. The raw look test shows the default night sky turns fog royal blue: indoors set the world to near black neutral.
AETHER is calm, courteous and beautiful. The fear comes from its politeness. Never angry, never attacking. Nobody is shown dead or hurt: no gore, no choking close-ups; Vance is frightened, short of breath, and leaves the last frames of ch 5 behind dark glass.

## Shared space (metres, Z up). Lab set, agreed by `lab` and `aether`
Hall: x -5..5, y -26..2.5, height 6, black mirror floor z 0. Glass chamber: x -2..2, y -2..2, height 3.2, sliding glass door 1.4 x 2.4 m in the wall y = -2, centred on x = 0, slides along x, bolts at both sides. Alarm panel (CANCEL) on the outside door post at (1.15, -2.12, 1.25), facing -Y.
AETHER hook mark (1.0, -2.95, 0) facing +Y, 2.05 m tall. Vance inside at (0, -1.45, 0) facing -Y. Desk console with the red SHUTDOWN button under a hinged glass cover at (-3.2, -7.0, 0), top z .95. One daylight shaft from the ceiling at (0, -12). Glass corridor for the run: y -26..-9.

## Rules for everyone
- Only touch files you own. Never touch git, script.md, sources.md, voice files, or shared files (kit.py, shotlib.py, fx.py, run_blender.py, build_soldiers.py, build_cast.py, build_ships.py, render_*.py, clip_store.py). Something wrong there: report it. Never commit, push, upload, publish, spend money or credits, delete what you did not make, or start a full-length render. Never send user or project names to outside services. Only free, licence-clean material; write credits down.
- EVERY Blender run goes through `blender/run_blender.py` (two slots, you may wait minutes: background or timeout 600000), one run per agent at a time. EVERY Remotion or tsc run goes through `run_heavy.py <cwd> <command...>`, concurrency 1. 16 GB RAM and a 2 GB card are shared by all.
- Python: `../../.venv/Scripts/python.exe` from this folder with PYTHONIOENCODING=utf-8 PYTHONUTF8=1. ffmpeg folder: read only the key `ffmpeg_dir` of the repo config.json, print nothing else from it.
- Checking scripts finish in about a minute. Do not render again what did not change.
- LOOK at your pictures (Read tool) and fix the three worst faults before you report. Report in short plain English: what is done, what is weak, what you did not check.
- Honest pictures: experiments are shown as staging. No logos, no brands, no real people's faces. The boat game, the falling-block game and the robot dog are our own designs. On-screen numbers only from sources.md, with "up to", "on average" and "simulated" kept.

## 3D technical gates
1. Cost at 1080p, 12 samples: aim under 4 s a frame, never over 7. Measure with `time`. At most 1-2 shadow lamps. Search the log for "Shadow buffer full", DEVICE_LOST and VK_ERROR: a picture after such a message is worthless.
2. Two faces in one plane blink. Keep 1.5 cm between them. Run `.claude/skills/blender-asset-qa/scripts/qa_check.py` on your models (test the test once: move a part and see it fail).
3. Mirror floor: `fx.water(ripple=0)` + `fx.reflections()`. Never a light probe PLANE. Only what is inside the frame is mirrored. Glass: a thin sheet with edge, faint scratches and reflections from a baked or emissive card; no see-through sheet that fills the frame nearer than 1 m to the lens without a `time` test.
4. No jumps between poses, no sliding feet, no fingers through things. Watch each moving figure as a `low` preview. An arm pointing at the camera looks cut off. Moves are eased and never stop dead; no dead hold at a cut.
5. Neighbouring shots differ in light, height and lens. One picture lasts 4-6 s; a row over 7 s needs 2-3 setups cut on word starts, named s08a, s08b, adding up EXACTLY to the row.
6. Shots live in `blender/shots_<group>.py` on the shotlib harness (see its docstring). Use skills blender-camera-framing (`camera_frame.py`), blender-character-rigging, blender-pbr-materials, sand3d-props, blender-weather-fx where they help; read their SKILL.md first.

## Two stages with a stop between them
**Stage 1, models and look.** Build your module with a docstring (functions, sizes, example call). Deliver `review/models_<group>.png` (one sheet, several angles, one close-up at 85 mm) and ONE finished 1080p still of your hardest shot. Then STOP and report. The main session reviews.
**Stage 2, shots.** Per sub-shot: stills at first, middle, last frame, a `low` preview, one `time`. Finish = `review/sheet_shots_<group>.png` and `review/notes_<group>.md`: table (sub-shot, frames, s/frame, light, height, lens), free areas for on-screen text, and exact FILM frames of physical events for sound.

## Ownership
| Agent | Files | Rows |
|---|---|---|
| aether | blender/build_aether.py, shots_aether.py | s07 s16 s18 s20 s22 s23 s40 s41 s42 s48 s56 s59 |
| lab | blender/build_lab.py, build_vance.py, shots_lab.py | s01 s02 s03 s04 s24 s37 s39 s45 s46 s47 s49 s54 s55 s57 s58 |
| world | blender/build_world.py, shots_world.py | s08 s09 s10 s11 s14 s38 s43 s44 s51 s52 |
| dog | blender/build_dog.py, build_table.py, shots_dog.py | s27 s28 s29 s30 s32 s33 s34 |
| cards | studio/remotion/src/aether/*, one composition `AetherFull` in src/Root.tsx (nothing else there), studio/remotion/public/aether/ (not shots/) | s05 s06 s12 s13 s15 s17 s19 s21 s25 s26 s31 s35 s36 s50 s53, labels on 3D rows, end screen |
| sound | build_mix.py, audio/ (not voice.wav, timeline*.json, _chunks, LOCKED), captions.srt, description.txt, episode.json | whole film |

**AETHER's interface (aether builds it, lab and dog use it):** `import build_aether as A; a = A.AETHER(c, (x, y, z), heading, pose="stand", visor="cyan")`; `a.key(frame, pose_or_dict, ease_frames)`; `a.look(frame, world_point)`; `a.hand(frame, "R", world_point, palm_normal, grip)`; `a.visor(frame, "gold")`; `a.hand_at("R", f)`, `a.eye_at(f)`; `lod=1` for far shots; `A.hand_only(c, side, ...)` for macro shots. Publish a first working version with rough shapes EARLY (within your first runs) so others can place it, then refine the shapes without changing the calls.
**Vance (lab):** start from the hero people in build_cast.py (real heads and hands): short dark hair, glasses optional, white lab coat over a dark sweater, about 45, invented face. Coat like the coats in LF04 `fight.py`. Interface as in build_cast, plus poses hit_glass, palm_on_glass, run, sign, breathe, step_out.

## Sound rules
Never creaks, pen or quill scratching, synthetic fire crackle, or thin repeating noise. No long hole in the background music: smooth transitions; the two planned silences (PAUSED in s13, after "Alert cancelled" in s49) are at most 2 s and fade, they never cut. First hit on film frame 15, first word on frame 20. Writing on screen is silent.

## Voice: LOCKED (29 December 2026)
Recorded with ElevenLabs v4 on a paid plan: narrator David, AETHER Nella, Dr. Vance Josh. `audio/voice.wav`, `audio/timeline.json` and `shots_raw.json` are final: 464.2 s, speech ends 449.2 s, first word on frame 20, 59 rows as before. Row lengths changed by a few frames to a second, so read frames from `shots_raw.json` again and never keep old numbers. This replaces every remark above that the times may still move. `build_voice.py` and `audio/eleven/` belong to the lead.

## Lead's notes after stage 1 (binding)
- `fx.air` now has a floor face, so fog no longer vanishes in front of the floor. Remove workarounds that push the box to z = -4 when you touch that shot, and look at one frame.
- Indoors call `fx.finish(lift=(1, 1, 1))`: the default turns blacks navy.
- AETHER is approved as the hero (review/hero_aether.png). Hook mark for CANCEL as documented; for a palm on the glass it must first step to about y = -2.55.
- Phone rule: every shot must read at 320 px wide. The subject is never darker than the room; dark sets need a rim light, the visor or a lit wall behind the subject.
- Free areas for labels: the table at the top of review/notes_cards.md is binding for every 3D row. The small FICTION or STAGED EXPERIMENT tag stands TOP RIGHT (x 1300-1860, y 30-120), dates and names mostly top left for a few seconds. Hook rows s01-s04 carry no tag. The last frame of s04 must clearly show AETHER and the panel: s05 freezes it.
- The scratchpad is shared: use your own subfolder there.
