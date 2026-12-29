# LF04 build brief (read this, then your rows in script.md / shots_raw.json, then research/visuals.md)
Reyan approved script, title, voices and the horse charge on 2026-12-24. Spoken words and timing are LOCKED: 20,825 frames, 30 fps, 1920x1080 (narration rows end at 20357, then end screen).
`shots_raw.json` = 68 rows (s01..s68): kind, `note` (picture direction), start_frame/end_frame/frames, spoken text with a time for every word. `audio/timeline.json`: chapters, quotes, words, end screen.
Facts: `sources.md` (D numbers). Look and history: `research/visuals.md`. Method and faults to beat: `/.claude/skills/blender-longform-3d/SKILL.md` in the repo root.
The bar: better than LF03, Reyan's favourite film so far. LF03 folder: `../lf03-constantinople-1453-claude/` (READ ONLY; copy ideas from its blender/shots_*.py).

## Rules for everyone
- One picture lasts about 4-6 s. A row over ~7 s needs 2-4 setups (new angle, new subject or a clear reveal), cut on a word start. A deliberately long hold named in the script stays one shot.
  Sub-shots are s01a, s01b... and add up EXACTLY to the row's frames. Pictures illustrate the words being spoken at that moment. Moves are eased and never stop dead.
- **No gore, no torture, no visible wounds or bodies.** Deaths happen off screen. The field of stakes is only thin vertical shapes in fog, unreadable, never a figure on one. Children are never shown harmed.
- Fair to both sides. Disputed facts look disputed. No invented names, numbers or dates on screen. No placards or boxes for armies.
- Sultan's tents: red with gold, inside a janissary ring. Ministers' tents: large, plain pale cloth, OUTSIDE the ring. Ordinary tents: undyed cream, grey, brown. Moon: none until s41, then low, orange, lopsided, about 70% lit.
- Vlad: Bishop Modrussa's description (visuals.md 1.3), never the film Dracula, never a copy of the Ambras painting. Radu's face is NEVER visible: from behind, or hidden. Final shot singles out no tent.
- Only edit files you own. Never touch git, script.md, kit.py, shotlib.py, build_soldiers.py, build_rider.py, build_ships.py, build_walls.py, build_cannon.py, render_3d.py, voice files or another agent's files. Never commit, push, upload,
  delete anything you did not make, or start a full-length render. Never send the user's name, e-mail or project name to an outside service (generic User-Agent). Only free, licence-clean material; write credits down.
- 16 GB RAM and a 2 GB GPU shared by all. EVERY Blender run goes through `blender/run_blender.py` (two slots; you may wait minutes: background command or timeout 600000), one per agent at a time.
  EVERY Remotion or tsc run goes through `run_heavy.py <cwd> <command...>` (one slot), --concurrency=1. Do not re-render what did not change; split long jobs; measuring scripts take about a minute.
  Python: `../../.venv/Scripts/python.exe` from the episode folder, PYTHONIOENCODING=utf-8. ffmpeg folder: `ffmpeg_dir` in the repo's config.json (read that key only, print nothing else from it).
- LOOK at your pictures (Read tool) and fix the worst faults before reporting. Report honestly, in plain short English, what is weak and what you did not check.

## Gates taken from LF03's faults and from the charge test
1. People do what the words say: calm, frightened, waiting, sitting. No fighting loop in a calm scene. 2. No jumps between poses: watch each close figure as a `low` moving preview.
3. Dark and foggy fades clean at final quality (1080p, 12 samples). 4. Faces and hands: closer than 5 m only with the hero figures; otherwise silhouettes, backs, props.
5. No two neighbouring shots share light, height and lens. Keep a table in your notes file.
6. GPU: Blender can print VK_ERROR_DEVICE_LOST and still exit 0. Read the log of every run; a picture after that message is worthless. No see-through card fills the frame or stands within 6 m of a wide lens; bake noise into textures.
7. Cost at 1080p, 12 samples: aim under 4 s a frame, never over 7. One shadow-casting lamp; torch light is calculated in the material (see build_cavalry.py). Measure with `time`.
8. Riders: 60 in close shots, up to 150 wide; nearer than 4 m for at most half a second; long lenses 20-30 degrees off the axis (head-on looks like a parade); sky black, not brown.

## Two stages, with a stop between them
**Stage 1, models and look (3D agents):** build your module, its docstring (functions, sizes in metres, example call), and look at previews. Deliver `review/models_<group>.png` (one sheet) plus ONE finished 1080p test still of your hardest shot. Then STOP and report. The main session reviews.
**Stage 2, shots:** `blender/shots_<group>.py` on the shotlib harness (its docstring shows use; import `shotlib` first). You may import every group's module. Per sub-shot: stills at first, middle, last frame; `low` preview for anything that moves; one `time`.
Finish = contact sheet `review/sheet_shots_<group>.png` and `review/notes_<group>.md`: table (sub-shot, frames, s/frame, light, height, lens), free areas for on-screen text (x, y, w, h, frames), and exact FILM frames of physical events for sound.
The main session alone runs the final render.

## Ownership
| Agent | Stage 1 files | Stage 2 rows (`shots_<group>.py`) |
|---|---|---|
| night | build_cavalry.py: fix the weak points in review/charge/report.md; add walk, stand, turn-away and rear clips, 1-2 hero horses, Ottoman horsemen, a rider without a horse and a horse without a rider | s01 s02 s04 s33 s37 s38 s41 s42 s44 s53 s57 |
| camp | build_camp.py: sultan's red complex with cloth screen, ministers' pale pavilions, soldiers' tents (lit from inside, one that collapses), ring layout as one function `camp()`, camp fires, camels, horses at pickets, market, black forest edge (solid leaves, no see-through cards), low lopsided moon, stars | s34 s35 s36 s39 s40 s43 s45 s46 s47 s48 s68 |
| cast | build_cast.py: hero Vlad (head, hands, moustache, plain court coat and night cloak), hero heads for a janissary, an old villager, a prisoner, Mahmud; village men, women, children, boyars, hooded spy; poses and blends: sit, wait in line, startled, hold still, talk, bow, kneel at a well, lead by the hand, bound walk, turn head, look past us | s03 s13 s14 s19 s24 s31 s32 s50 s59 s61 |
| court | build_court.py: tall gate, palace corridor with carved screen, long hall with table and prince's chair, palace window and garden, Giurgiu gate (from inside, snow), frozen river, barred window, snow road | s05 s07 s08 s11 s12 s16 s17 s22 s65 s67 |
| land | build_land.py: village (whole and burnt) with cart and cow, dry well, June plain with heat, marching column, mountains and pass, dark river with plain open boats, Targoviste walls, fog field with stakes and flowers, riverside camp | s23 s25 s27 s28 s29 s30 s49 s51 s52 s54 s55 s58 |
| maps | src/dracula/maps.tsx, mapdata.ts, maps_src/ | s10 s18 s26 s56 s60, and the labels for s35's camp plan |
| cards | src/dracula/{types.ts, cards.tsx, overlays.tsx, DraculaFull.tsx}, one composition in src/Root.tsx, fetch_plates.py, plates/, render_full.py | s06 s09 s15 s19 s20 s21 s28 s32 s43 s46 s53 s62 s63 s64 s66; labels on 3D rows, chapter banners, end screen |
| sound | build_mix.py, audio/ (not voice.wav, timeline*.json, _chunks, check_voice.py), captions.srt, description.txt, episode.json | whole film |

- s19 s28 s32 s43 s46 s53 are cards over our own 3D: the 3D agent renders the whole row with the figure on one side and calm dark space on the other; the cards agent puts the words there (default: words on the LEFT, x 96-1000, subject right of x 1050).
- s46 is three equal clips s46a/b/c (136 frames each) of the same dawn camp, one per witness: heavy losses (many empty places and fallen tents, no bodies) / loose and missing animals only / almost nothing changed. The cards agent shows them side by side, each starting when its witness is named.
- s01 and s37 are the same moment from outside and inside; s02, s40, s47 and s68 show the same `camp()` layout; s34-s48 must agree on where the red tents, the ring and the ministers stand. `camp()` returns those positions.
- s27, s30, s58, s59: the same family, old man and cart. s07, s08, s14: the same two small shadows. s12, s33, s67: Radu's robe and turban are identical (cast supplies `radu_back`).

## Remotion (`studio/remotion/src/dracula/`, assets in `studio/remotion/public/dracula/`)
- cards agent writes `types.ts` first (`RowProps = { f; dur; row }`, f = frame inside the row, word-time helpers). maps exports `mapRows`; cards exports `cardRows`, `overlays`, and the composition `DraculaFull`
  (3D rows play `public/dracula/shots/<sub-shot>.mp4`; a missing file shows a labelled grey frame). Start from `src/constantinople/`, do not edit it. Canvas drawing in useLayoutEffect; all motion from the frame number.
- Text at least 30 px, safe margins 96/64 px, no emoji. Palette: ink night #0E1118, parchment #EFE3C8, Ottoman red #A3231F, ember #E2863B, forest #2C3B2E, gold #C99A3C. Serif titles, clean sans labels. Wallachia = forest green, Ottomans = red, Hungary = steel blue.

## Sound
Reyan's rules: NO creaks, NO pen or quill scratching, NO synthetic fire crackle, no thin repeating noise. Voice, music, wind, distant voices, hooves for visible hooves. s39 ("They were the wrong tents") = every sound stops. s51 = almost silence. Writing on screen is silent.

## Free space for words (added 2026-12-24, binding for all 3D agents)
`review/notes_cards.md`, section "Free space I need from the 3D agents", lists which part of the picture must stay calm for each row (quotes, date tags, chapter titles, s07 names, s46 centre strip). Read it before framing a shot.
No face, lamp or bright edge there during those frames. If that hurts the picture, write "tag right" with the row in your notes file and keep the mirrored area free instead.
