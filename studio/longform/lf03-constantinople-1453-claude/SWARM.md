# LF03 build brief (read PLAN.md, then this, then your part of script.md / shots_raw.json)
Reyan approved the script on 2026-12-22: spoken words and narration are LOCKED. Film: 21,553-ish frames, 30 fps, 1920x1080.
`shots_raw.json` = 61 rows (s01..s61): kind, picture direction, exact start_frame/end_frame, spoken text with a time for every word.
Those frames are fixed. `audio/timeline.json` has chapters, quotes, words, end screen. Facts: `sources.md` (row numbers in brackets).

## Rules for everyone
- One picture lasts about 4-6 s. A row longer than ~7 s needs 2-4 setups (new angle, new subject or a clear reveal), cut on a word start.
  Sub-shots of a row are named s01a, s01b... and must add up EXACTLY to the row's frames, no gap, no overlap.
- Pictures illustrate the words being spoken at that moment. Every move is eased and never stops dead. No placards or boxes standing in for armies.
- Disputed facts are shown as disputed. No invented numbers, names or dates on screen. No gore; the dead are shown with restraint.
- Only edit files you own. Do not touch other agents' files, `kit.py`, `shotlib.py`, script.md, git, or anything outside the ownership list. Never commit, push, upload,
  or start a full-length render. Never send the user's name, e-mail or project name to an outside service.
- The laptop has 16 GB RAM and a 2 GB GPU, shared by all agents. ALL Blender runs go through `blender/run_blender.py` (two slots, you may wait minutes: use a
  background command or a timeout of 600000). One Blender process per agent at a time. Remotion: one process at a time per agent, --concurrency=1.
  Keep commands short; do not re-render what did not change. Python: `../../.venv/Scripts/python.exe` from the episode folder; set PYTHONIOENCODING=utf-8.
- LOOK at your own pictures (Read tool) and fix the worst faults before reporting. Report honestly what you did not check.

## 3D shot files (`blender/shots_<group>.py`)
- Harness: `blender/shotlib.py` (docstring shows use; `shots_selftest.py` is a working example; `shots_test.py` is the approved look for hill and assault).
- Import order: the sys.path line, then `from shotlib import *`. `at` = frames after the row's start_frame. Declare every sub-shot with @shot.
- Speed target at 1080p, 12 samples: under 5 s per frame, never over 8 s. Measure one frame per shot with `time`. At most 1-2 shadow-casting torches (8 took 14 s a frame).
  Use lod, hide what the camera cannot see, share meshes. Keep object animation keyed per frame or by drivers (no frame handlers).
- Keep build_walls x0/x1/detail/damage constant across a scene (they reseed rubble). damage is tuned only for 0 and 1.
- Check every sub-shot at first, middle and last frame with `still`; then run `low` on moving-crowd shots and view a contact sheet of the frames for pops, sliding, figures
  inside walls, ropes or oars through people. Fix, then re-check that shot.
- People must read as people: pull the light, contrast and distance so faces/clothes separate from the background, on a phone screen.
- Leave clean space where row directions ask for on-screen text; write it down in `review/notes_<group>.md` as: sub-shot id, text wanted, free area (x, y, w, h in 1920x1080), frames.
  Text itself is drawn in Remotion, never in Blender.
- Finish = all sub-shots pass `still` review, a contact sheet `review/sheet_shots_<group>.png`, notes file, and a table of sub-shot, frames, s/frame at 1080p.
  The main session runs the final render (`anim`).

## Remotion (`studio/remotion/src/constantinople/`, assets in `studio/remotion/public/constantinople/`)
- `types.ts` (owner: portraits/assembly agent) is written first: `RowProps = { f: number; dur: number; row: Row }` where f is the frame inside the row, plus helpers for word times.
- Maps agent exports `mapRows: Record<string, React.FC<RowProps>>` from `maps.tsx`; portraits agent exports `cardRows` from `cards.tsx`, `overlays` from `overlays.tsx`, and the
  composition `ConstantinopleFull` in `ConstantinopleFull.tsx` (3D rows play `public/constantinople/shots/<sub-shot>.mp4`; a missing file shows a labelled grey frame).
- Reuse ideas from `src/varna/` but do not edit it. Canvas drawing in useLayoutEffect. All motion comes from the frame number. No emoji. Text min 30 px, safe margins 96/64 px.
- Palette: parchment cream #EFE3C8, ink #1D1A16, Ottoman red #A3231F, Byzantine purple #5B2A6E, gold #C99A3C, sea #22475A. Serif for titles, clean sans for labels.

## Ownership
| Agent | Files | Rows |
|---|---|---|
| haul | build_ships.py, build_rowers.py (new, seated rowing), shots_haul.py | s01 s02 s03 s05(2nd sentence shot: empty track) s32 s61 |
| walls | build_walls.py, shots_walls.py | s05(3rd: lone soldier on wall-walk) s07 s08 s09 s20 s21 s41 s42 s52 s60 |
| guns | build_cannon.py, shots_guns.py | s05(1st: muzzle, plus the lead-in sentence "This is the story... three things") s14 s16 s17 s18 s26 s27 s28 |
| sea | build_rider.py (new, one horse and rider), shots_sea.py | s29 s30 s34 s36 |
| assault | build_soldiers.py, shots_assault.py | s40 s45 s46 s47 s48 s49 s51 s53 s54 s57 |
| maps | src/constantinople/maps.tsx, mapdata.ts | s06 s11 s15 s19 s24 s33 s35 s37 s59 |
| cards | src/constantinople/{types.ts,cards.tsx,overlays.tsx,ConstantinopleFull.tsx}, src/Root.tsx (add one composition), render_full.py | s04 s10 s12 s13 s22 s23 s25 s31 s38 s39 s43 s44 s50 s55 s56 s58, overlays on 3D rows, chapter banners, end screen |
| sound | build_mix.py, audio/ (not voice.wav, timeline.json, _chunks), captions.srt, description.txt, episode.json | whole film |
| facts | review/fact_recheck.md | claims with weak sources |
