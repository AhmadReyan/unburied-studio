---
name: cartoon-studio
description: Produce one 2.5D animated true-story Reel end to end in this repo's studio/ (script -> sources -> narration -> shot list -> Blender scene -> render -> captions/mix -> review loop -> publish). Use for any "new episode", "render episode", "review episode" or "publish episode" request.
---

# Cartoon studio: one episode, start to finish

Read `studio/STUDIO_RULES.md` first. Every path below is relative to the repo root. Python is always
`studio\.venv\Scripts\python.exe`; Blender is `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.
Log hours per stage in `episode.json` -> `hours`.

## 1. Story (status: scripted)
1. `python studio/scripts/new_episode.py <slug> "<Title>"`.
2. Pick the story: 5 candidates in the "The [object] That [did X]" / "Why [thing] Always [does X]" shape, each with
   one line, why a 12-year-old and a 50-year-old would both repeat it, and two sources. Choose the one that makes
   you say "wait, really?".
3. Write `script.md`: 130-150 spoken words, one narrator, short sentences, `[pause=0.3]` beats. Line 1 is the
   hook and makes a promise; twist near second 40; last line pays off the hook.
4. Write `sources.md`: one entry per claim, with a URL. Reyan checks every link before step 2 runs.

## 2. Narration and timing (status: voiced)
```
python studio/scripts/voiceover.py --script studio/episodes/<slug>/script.md --voice historian_uk ^
  --out studio/episodes/<slug>/audio/voice.wav --captions-out studio/episodes/<slug>/captions/voice.json --whisper-model base.en
```
Voices: `narrator`, `historian_uk`, `storyteller_us`, `storyteller_f`. Duration must be 50-59 s (never 60 s or more); otherwise edit the script.

## 3. Shot list and acting (status: built)
1. Fill `shotlist.md` (one shot per idea, 1.5-3 s, 3-5 sets, `words` = first words of the shot). Columns:
   `id | words | set | camera | character | prop | sound`. Camera = `WS|MS|MCU|CU|ECU, move a-b (reason)`.
   Character = `name: expression` (sprite `name_expression.png` in the episode's `characters/sprites/` or
   `studio/assets/<name>/`). Hero prop is always 3D (`studio/props/<name>.blend`, otherwise a placeholder is built).
2. `python studio/scripts/shotlist_timing.py studio/episodes/<slug>` -> `shots.json`; fix every WARN.
3. Write `acting.md` (thought / anticipation / action / hold per shot, in frames) and `cues.md`
   (`frame | file | gain_db | note`; `music:drop` ducks the music for 20 frames).
4. `blender -b --python studio/scripts/build_scene.py -- --episode studio/episodes/<slug>` -> `out/episode.blend`
   with CAM_<id> per shot bound to markers, lens push-ins, character planes keyed per shot, props, default rooms.
5. Open `out/episode.blend` in Blender with the MCP addon running and dress the sets in passes:
   BLOCK (grey shapes, cameras placed, `look` on each) -> LIGHT (one motivated key, warm practicals, Poly Haven HDRI
   fill, no 3-point) -> DRESS (worn materials, props, DoF on every camera). Stop after each pass and show a sheet.
   Save reusable sets to `studio/sets/<set>.blend` and props to `studio/props/<name>.blend`.

## 4. Render (status: rendered)
`python studio/scripts/render.py studio/episodes/<slug> --samples 16` renders missing frames only and encodes
`out/picture.mp4`. Scoped fixes: `--shot 07` or `--frames 1248-1266 --force`. Expect 5-15 s per frame on this laptop;
close browsers first. Never lower the resolution; lower samples instead.

## 5. Compose (status: composed)
`python studio/scripts/compose.py studio/episodes/<slug> --music "Teller of the Tales"` -> `out/episode.mp4`
(captions cut on word frames, music with drops, SFX at cue frames, -14 LUFS, faststart). Music names are the files in
`studio/assets/music/` (CC BY: add the attribution line from `studio/assets/LICENSES.md` to the caption).

## 6. Review loop (status: reviewed)
1. `python studio/scripts/review_sheets.py studio/episodes/<slug>/out/episode.mp4` -> `review/contact.png`,
   `phone.png`, `ig_safe.png` + spec gate.
2. Review as a critic, not the author: contact shadows, characters lit like 3D, shots >3 s without a new idea,
   phone-size caption legibility, safe-zone collisions, any on-screen claim missing from `sources.md`.
3. List every problem with a timestamp. Fix the three worst with scoped edits (WHERE / PROBLEM / CHANGE / KEEP),
   re-render only those frames, re-compose, repeat until clean.
4. Watch it once at normal speed on a phone with sound, once with eyes closed.

## 7. Publish (status: approved -> posted)
Write `caption.txt` (hook, 2-line summary, Sources list, "Animated in 3D with an AI narrator.", music credit,
5-8 hashtags). Then:
```
python studio/scripts/publish_reel.py studio/episodes/<slug>/out/episode.mp4 --caption-file studio/episodes/<slug>/caption.txt --dry-run
python studio/scripts/publish_reel.py studio/episodes/<slug>/out/episode.mp4 --caption-file studio/episodes/<slug>/caption.txt
```
Max one post per day. After 48 h, read the retention graph in Instagram Insights and write the second people
leave into the next episode's notes.
