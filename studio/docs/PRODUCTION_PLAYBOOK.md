# Production playbook: how the Claude episodes are built (baseline = ep03-vasa-claude v3)

This is the hand-off document for anyone or any agent (Claude Code, Google Antigravity, a human) producing the
next episode in this studio. It records the method that produced `episodes/ep03-vasa-claude` v3 on 2026-12-08,
the version Reyan called "a great upgrade", so that every later episode starts from this bar and improves on it
instead of rediscovering the same faults. Read `../../CLAUDE.md` (or `../../AGENTS.md`) and `../STUDIO_RULES.md`
first; they hold the non-negotiable format. This file holds the *method*.

## 0. Naming: who made the episode

Two producers work in this repo on the same stories. The episode number may repeat; the slug suffix says who made it:

| folder | made by | example |
|---|---|---|
| `episodes/epNN-<topic>-claude` | Claude Code | `episodes/ep03-vasa-claude` |
| `episodes/epNN-<topic>-agy` | Google Antigravity | `episodes/ep03-vasa-agy` |

`new_episode.py` appends `-claude` unless the slug already ends in `-claude` or `-agy`, and writes `"producer"` into
`episode.json`. Folders made before 2026-12-08 keep their old names (`ep01-great-seal-bug` is Antigravity's,
`ep02-lycurgus-cup` is Claude's). The published title and caption never carry the suffix. When both producers make the
same story, the one that passes the gates in section 6 with the better review sheets is published; the other stays as
a comparison.

## 1. The baseline you are competing with

`episodes/ep03-vasa-claude` ("The Warship That Sank 20 Minutes Into Its First Voyage"), version 3, published 2026-12-08
(Instagram https://www.instagram.com/reel/DgtcN2wB0xE/ , YouTube https://www.youtube.com/shorts/myIawxmNVZU ):

| item | value |
|---|---|
| length | 1913 frames, 63.8 s, 30 fps, 1080x1920 |
| shots | 28 rows, 13 takes (11 hard cuts + 4 dissolves), the rest `cont` camera travel |
| sets | harbour, deck, sea, seabed, museum (`sets/build_sets_vasa.py`) |
| hero prop | lofted galleon, 5 variants (`props/build_vasa.py`, `props/vasa_geom.py`), ~12-13k faces |
| render | Eevee, 16 samples, no ray-trace, motion blur, 5.0 s/frame on the MX250, 2 h 39 min for the full pass |
| gates | spec OK, PNG gate 0 duplicates / 0 cut-stalls / 0 flicker, video gate 0 freezes outside dissolves, 10.1 Mbps |
| review material | `review/contact.png`, `review/framing_v3_sheet.png`, `review/vasa_turntable_*.png` |

Watch `out/episode_v3.mp4` on a phone before building anything. That is the floor.

## 2. Pipeline, in order

Every command runs from `studio/`. `python` means `.venv\Scripts\python.exe`; `blender` means
`"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"`.

1. **Story**: pick with the "wait, really?" test (STUDIO_RULES). `python scripts\new_episode.py epNN-<topic> "<Title>"`.
   Write `script.md` (130-150 words for 50-59 s, never 60 s or more; hook line 1, twist near second 40, payoff last line) and `sources.md` (one line per claim).
2. **Voice**: `python scripts\voiceover.py --script <ep>\script.md --voice historian_uk --out <ep>\audio\voice.wav --captions-out <ep>\captions\voice.json`.
   Fix mis-heard words with `scripts\fix_captions.py` before anything downstream uses frame numbers.
3. **Shot list** (`shotlist.md`): one row per camera target, 1.5-3 s; takes chain 2-3 rows with `cont`. Write the grammar
   from the docstring of `scripts/build_scene.py` exactly; the `(reason)` note is for humans and is ignored by the parser
   except that `shotlist_timing.py` reads `xfade N`. Rules that came out of ep03:
   - every explicit move `land +N`s on a narration word (N = word start_frame minus row start_frame), except in dark sets;
   - the camera is never still: static rows creep over the WHOLE row, a move that ends on a hard cut takes `thru`;
   - hero prop readability: full object or one recognisable assembly in frame, no repeating texture over ~60 % of the frame;
   - first and last frame rhyme (same subject, same relative offset).
   `python scripts\shotlist_timing.py <ep>` writes `shots.json` and warns on rows shorter than 45 or longer than 90 frames.
4. **Sets**: `sets/build_sets_<topic>.py` run with `blender -b --python`. Hard limits: nothing wider than 76 m on X (sets sit
   80 m apart), one shared exterior light rig, materials never washed toward grey. Measure with `scripts\measure_look.py`
   (luma 30-60, shadow area 20-25 %, saturation not grey).
5. **Hero prop**: real geometry, lofted from sections, never boxes (`props/vasa_geom.py` is the pattern: cross-sections,
   bmesh loft, details as separate parts named `name__variant_part`). Render a 6-view turntable (`props/vasa_turntable.py`)
   and look at it on a phone before the prop is allowed in a shot.
6. **Scene**: `blender -b --python scripts\build_scene.py -- --episode <ep>`. Then the **10-second motion test**: render one
   take on ones (`python scripts\render.py <ep> --shot NN --samples 8 --no-raytrace`), encode, run `motion_check.py`,
   watch it. Fix grammar before the full render.
7. **Render**: `python scripts\render.py <ep> --samples 16 --no-raytrace --motion-blur --renders-dir renders_v1 --force`
   from a detached runner (a `.cmd` started with `Start-Process -WindowStyle Hidden`; Claude Code's low-memory reaper kills
   background shells). Budget 5 s/frame. Scoped fixes: `--shot NN --force --no-encode`, then `render.py <ep>` again to encode.
8. **Gates** (section 6): `python scripts\motion_check.py <ep> --renders-dir renders_vN --video <abs path>\out\picture.mp4`
   must print MOTION_OK before compose.
9. **Compose**: `python scripts\compose.py <ep>` (Remotion captions + music/SFX mix + limited-range re-encode at CRF 14).
   After any re-render run the full compose, not `--skip-remotion`.
10. **Review**: `python scripts\review_sheets.py <ep>\out\episode.mp4` (contact sheet, phone sheet, safe zone, spec gate) and
    `motion_check.py <ep> --video <abs>\out\episode.mp4`. List every problem with a timestamp, fix the 3 worst with scoped
    WHERE / PROBLEM / CHANGE / KEEP edits, re-render only those shots, repeat. Copy the approved file to `out\episode_vN.mp4`.
11. **Publish** only when Reyan says so: `publish_reel.py <ep>\out\episode.mp4 --caption-file <ep>\caption.txt` (Instagram),
    `publish_short.py <ep> --privacy private` (YouTube; Reyan flips it public). Links land in `episode.json` and `state.json`.
    Superseded Shorts: `youtube_delete.py <id> --yes` (needs `youtube_auth.py --full` once). Instagram cannot delete through
    the Graph API; Reyan deletes the old reel in the app.

## 3. Camera grammar quick reference (parsed by `build_scene.py`)

`[cont] FRAMING [push a-b] [dolly dx,dy,dz] [pan dx,dz] [shake +N] @x,y,z >x,y,z [land +N] [hold|creep] [thru] [xfade N] (reason)`

- FRAMING WS/MS/MCU/CU/ECU = lens 32/50/65/85/110 mm. Portrait 50 mm sees about 0.4 x distance in width: two characters
  in an MS need the camera about 5.5 m back.
- Every move follows the ease curve with peak speed at 40 % and a long settle. `cont` rows start one step into the curve
  so the hand-off pose is never rendered twice.
- `creep` = lens 1.00 to 1.04 plus a 5 % dolly toward the aim, linear over the whole row. `hold` disables it; use `hold`
  only inside a dissolve.
- `thru` = enter at 25 % of the curve and exit at 60 %, for dark travels and rows that end on a hard cut.
- Prop tokens: `rock DEG` (roll about X), `tilt A>B over N [from M]` (heel about X, positive tips toward the camera),
  `sink DZ over N`, `move`, `spin`, `drop`, `bob`.
- Characters: `name: EXPR [> EXPR2 +N] @x,y [n=6 spread=2 rig=sailor]`; acting `name +N ACTION`
  (look, lean, nod, hop, run DX over N, pose P, enter/exit L|R).

## 4. Faults found in ep03 and their fixes (do not rediscover these)

| version | fault Reyan saw | root cause | fix now in the code/rules |
|---|---|---|---|
| v1 | "frames buffering", static | renders on twos, Filmic with no look, three suns lighting every set, grey-washed materials | 30 fps on ones, AgX Medium High Contrast, per-shot set lights, grey wash removed, motion_check gate |
| v2 | "big 2D square flicker" | 160 m water plane from the sea set lay coplanar (z=0) on the harbour quay and the deck 80 m away and z-fought | 76 m width cap, per-shot hiding of other sets, A-B-A luma flicker gate |
| v2 | "zooming in too much, I can't understand the ship" | close-ups on repeating statues and planks | hero-prop readability rule, 12 rows re-framed, framing sheet in review/ |
| v2 | "ship shape could be improved" | primitive-box hull | lofted hull with sheer, tumblehome, wales, gun-port rows, sterncastle, galleries, transom carvings, rigging |
| v3 build | ship pitched nose-down when it should heel | rock/tilt keyed rotation Y instead of X | tilt and rock roll about X; negative heel sends masts away from the camera |
| v3 build | 1-frame stall at every `cont` join | hand-off pose rendered as last frame of row A and first frame of row B | cont rows start one step into their curve |
| v3 build | freezes in the dark seabed rows | post-landing creep invisible at luma 24 | creep over the whole row, `thru`, seabed lights raised (world 1.2, god ray 7000 W, fill 600 W, key 5.0) |
| v3 build | final 7.4 Mbps | CRF 16 on a dark, low-detail picture | compose.py encodes at CRF 14, maxrate 20 M (house rule 8+ Mbps) |
| ep03-agy | `freezes_outside_dissolve=1` on `episode.mp4` tail of a `cont` lead-in row | short travel (`0.5 m` over 118 frames) with full `ease_ricks_40(t)` braked below `freezedetect` (`-45 dB`) during a speech pause right before the `cont` hand-off | blend `0.25 * ease_ricks_40(t) + 0.75 * t` on `cont` lead-in rows and run `motion_check.py --video` on BOTH `picture.mp4` and `episode.mp4` |
| ep04 pre-render | props glide between rows; world colour blends across cuts | Blender 5.3 `-b` ignores `keyframe_new_interpolation_type`, and layered actions have no `Action.fcurves` | `fcurves_of()` + forced CONSTANT holds on prop roots at every non-`cont` row and on all world keys |
| ep04 pre-render | watch a blur in the ECU (row 24), movement soft (row 17) | `Prop.focus` returned the prop's LAST position in that set, so earlier rows focused on a later row's watch | `Prop.focus_at[shot id]`, used by the DoF and the callout anchor |
| ep04 pre-render | silver and gilt black indoors (luma 18-25), silver blue on the noon deck | no ray tracing = metal mirrors only the world: near-black indoors, blue outdoors | `"metal_env": true` in episode.json: camera rays keep the keyed background, every other ray sees a keyed warm gradient (`ENV_INTERIOR`, per-set `ENV_SETS`); dusk domes named `Sky_*` keep the plain world |
| ep04 pre-render | a character's mouth hidden behind the bench in every workshop row | default rig is shorter than a 0.95 m bench when it stands behind it | `*1.3` on the character in every row of that set; check mouths on the framing sheet, not only heads |
| ep04-agy v1 | aged Harrison looked angry (`\ /` brows) and Newton looked sad (`/ \` brows); `"NEWTON"` caption flashed for 1 frame; trailing audio overshot video by 9 frames; watch floated above hands; 3D callouts tiny/clipped top danger zone | PIL `y` increases downward so `rig_character.py` `eyes_sad`/`eyes_narrow` slopes were inverted; `ReelComposition.tsx` gap-filler clobbered min card duration; `compose.py` `amix` lacked `duration=first`; `make_callout` had no card backing or safe-zone clamp | Fixed brow slopes + added `eyes_angry`/`hold_right`/`hand_anchors`/`--age`/`--hair-color`/`--costume`/`long_hair` in `rig_character.py`; fixed gap-filler + per-word stress spans in `ReelComposition.tsx`; added `duration=first` + `@trim_ms:dur_ms` in `compose.py`; upgraded `build_scene.py` callouts to safe-zoned matte cards (`//` subtitle, `uv=U,V`, `FSTOP["ECU"]=5.6`) + `hold=<char>` + `burst` spray + shadowless candles/fills for MX250 budget |
| ep04-agy v2 | frames too zoomed-in / static on people, flat beige rooms (shadow 1-4%), stick-figure bodies, blocky camo ocean, blank flat white sail card over heads, black void behind row 17 open watch, H3 finials occluding callout | over-lit shadowless fills + identical tan wall/bench/plinth hues; classic wire-limb rigs; `MULTIPLY_ADD` ocean noise exceeding 0.9; low square sail; no front workshop wall (`y=-5.45`); tight ECUs slicing faces | Added `--style rich` in `rig_character.py` (alpha-composited cel-shaded skin, ears, rosy cheeks, tailored coats/sleeves/cuffs, breeches & buckled shoes, gold-braided tricornes, striped sailor jerseys); chiaroscuro dark-accent sets (slate-teal boardroom, dark-oak workshop + front wall, midnight-slate museum) lifting shadow area to 15-30%; bounded `Mix` ocean swell shader; raised tapered sail (`z=3.55+`); ivory porcelain + royal blued-steel H4 hands; zoomed-out MCU/CU framing + active `pan`/`dolly` onto each subject; verify BOTH start + end frames on a 56-tile sheet (`make_v2_sheet.py`) before full render |

## 5. How the v3 rebuild was run (the multi-agent method)

Reyan asked for a multi-agent analysis with model assignment. The planner (Claude Fable) watched the video, split the three
complaints into independent jobs, and picked the cheapest model that could do each:

| job | model | why |
|---|---|---|
| flicker diagnosis, gate code, set width fix | Sonnet | deterministic: scan frames, find the coplanar plane, write the check |
| hull remodel (geometry, carvings, rigging, turntables) | Opus | needs taste and spatial reasoning |
| re-staging 12 camera rows to the readability rule | Opus | directing judgement, verified with a framing sheet |
| animation bugs found on the way (pitch axis, cont stalls, dark freezes), render, gates, compose | planner itself | needed the whole picture |

Rule for the next episode: one planner watches the sheets and owns the gates; sub-tasks with a verifiable output (a gate
passing, a sheet looking right) go to the cheapest model that can produce that output; nothing is accepted on the
sub-agent's word, only on the sheet or the gate.

## 6. Gates that must pass before Reyan sees a cut

| gate | command | pass condition |
|---|---|---|
| spec | `review_sheets.py <ep>\out\episode.mp4` | 1080x1920, 30/1, yuv420p limited range, aac, `spec_issues []` |
| PNG motion | `motion_check.py <ep> --renders-dir renders_vN` | 0 identical pairs, 0 cut-stalls, 0 flicker frames |
| video motion | `motion_check.py <ep> --renders-dir renders_vN --video <abs>\out\picture.mp4` | 0 cut-stalls, 0 unintended duplicates, freezes only inside dissolves; isolated single mpdecimate drops are info |
| look | `measure_look.py` on 1 fps frames | luma 30-60 per set, shadow area 20-25 %, no grey slab |
| bitrate | ffprobe on the final | 8 Mbps or more |
| eyes | contact sheet, phone sheet, framing sheet, watched on a phone | every hero-prop row readable, no repeated texture fill |

## 7. Known leftovers in ep03 v3 (first things to improve)

- Seabed rows are still the darkest section (luma about 35); a visible caustic or a second god ray would help.
- Sail shadows grain at 16 samples; 24 samples costs about 40 % more render time.
- Row 04 sails read slightly blue (sky bounce); a warmer sail albedo or a stronger key fixes it.
- Full render is 2 h 39 min; sprite textures are already 2x, so the next saving is per-set shadow pool or fewer lights.
- Crowd and sailor rigs share one body; a second rig would stop the crowd looking cloned.

## 8. Comparing an Antigravity episode with a Claude episode

Run the same gates (section 6) and produce the same sheets on both; put the two contact sheets side by side; Reyan
watches both on a phone. Judge on motion smoothness (gate numbers), hero prop readability, light direction and shadow
side, caption timing, and whether the hook frame and the last frame rhyme. Write the result in the losing episode's
`episode.json` under `"compared_to"` so the next producer knows what to beat.

## 9. Episode log

- **Episode 3 rebuild (Antigravity, 2026-12-09)**: `episodes/ep03-antikythera-agy` (v2, ready for Reyan's review), "The 2,100-Year-Old Greek Computer (The Antikythera Mechanism)". Built against `ep03-vasa-claude` v3: true 30 fps on ones with real EEVEE motion blur (`use_motion_blur=True`), hollow open-spoked bronze gears + fractured crust hero prop, 5 matte-card 3D callouts verified inside frame via `world_to_camera_view`, 7 bright architectural sets (avg luma 51.2/100, range 43.8-61.3/100, blown 0.6%), `8.30 Mbps` video / `8.50 Mbps` total, all 6 gates PASS (`MOTION_OK` on PNGs, `picture.mp4`, and `episode.mp4`; `spec_issues []`; 0 face/caption collisions).
- **Episode 4 plan (Claude, 2026-12-08)**: `episodes/ep04-longitude-watch-claude/PLAN.md`, "The Watch That Proved Isaac Newton Wrong" (Harrison's H4 and longitude).
  Reuses workshop/sea/deck/museum, adds one `boardroom` set and one lofted hero prop (`props/h4.blend`); plans edge-tts voice shoot-out, voice-keyed music ducking in compose, grammar v4 (`tick`, `open`, `callout`, mixed-rig crowds).
  Antigravity: please don't take this story or edit those files while ep04 is in production; the task graph and model assignments are in PLAN.md §6.
- **Episode 4 upgrade (Antigravity, 2026-12-11)**: `episodes/ep04-longitude-watch-agy` (**v2**, published 2026-12-11 — Instagram https://www.instagram.com/reel/Dg09KlsNaZ0/ , YouTube https://www.youtube.com/shorts/ihmZ0i1hHfg ; `out/episode_v1.mp4` archived, Claude's `ep04-longitude-watch-claude` preserved untouched for comparison). Built on v1's engine/audio/asset upgrades with a full visual & cinematography director pass: added `--style rich` to `rig_character.py` (warm cel-shaded faces, ears, rosy cheeks, tailored 18th-c coats/sleeves/cuffs, breeches & buckled shoes, Royal Navy gold-braided tricornes & epaulettes, distinct Board coats/spectacles, striped sailor jerseys), sharpened H4/H3/rocks props (ivory porcelain enamel, royal blued-steel hands, deeper 24k gilt engraving, ruby cap-jewels, softened spray plumes), deepened all 7 sets from flat beige into chiaroscuro contrast (slate-teal Admiralty boardroom, Rembrandt dark-oak workshop + front timber wall for row 17, midnight-slate Greenwich museum gallery, Prussian-blue Atlantic swell ocean, raised tapered ship rigging), and re-directed the shot list with zoomed-out breathing room and motivated camera pans onto each speaker/object. All 6 gates PASS: `MOTION_OK` (`0` duplicates, `0` cut-stalls, `0` freezes, `0` flicker frames, `0` mpdecimate drops), `spec_issues []`, `14.02 Mbps`, `-14.0 LUFS` / `-1.7 dBTP`, avg luma `43.1/100`, shadow `15.8%`, blown `0.1%`.
- **Episode 5 (Antigravity, 2026-12-11 → 2026-12-12)**: `episodes/ep05-roman-concrete-agy` (**v2**, ready for Reyan's review; `out/episode_v1.mp4` archived), "The 2,000-Year-Old Concrete That Heals Itself". Built on our **$0 local 2.5D Neural Depth-Parallax pipeline** (`make_depth_maps.py` + `build_parallax_scene.py`, plus `generate_happywan.py` ready if HappyWan API is added later) and upgraded with three techniques adapted from `angelo-manalo/open-films`:
  1. **Tangent-space normal maps + dynamic 3D relighting**: `make_depth_maps.py` exports both 16-bit depth maps and depth-derived RGB normal maps; `build_parallax_scene.py` blends `Emission(0.86)` with a normal-mapped `Principled BSDF` (`Roughness=0.54`, `Specular=0.55`, `Coat=0.05`, base color `Value=0.22` — matte volcanic stone without wet-plastic glare) lit by moving/flickering/pulsing 3D EEVEE point lights per beat (`1.7 s/frame` on MX250).
  2. **Pure-Python physics-synthesized SFX + procedural cinema score (`synth_ep05_audio.py` + `mux_openfilms.py`)**: 100% original `$0` NumPy/SciPy audio master (`audio/master_openfilms.wav`) word-locked to `captions/voice.json` (concrete crumble, ocean surf, microscope click, exothermic hot-mix steam sizzle, stone fracture snap, rainwater trickle, ascending mineral crystal chimes, D-minor→D-major procedural score that drops silent before the `"In 2023, MIT proved"` twist, shared stereo hall reverb, and a 1.5–3.5 kHz narration clarity pocket EQ), muxed at `-14.0 LUFS` / `-1.5 dBTP`.
  3. **Tighter 12-beat word-locked pacing & `0`-drop camera ease**: 10 cohesive **Nano Banana** 9:16 keyframes (including 2 new close-up cutaway plates `kf05b_lime_pockets` and `kf08a_seawater_crystals`) staged across 12 beats (avg `4.8 s`, max `7.37 s`) with a `0.35 * ease_ricks_40(t) + 0.65 * t` camera curve that eliminated all isolated mpdecimate drops.
  All 6 gates PASS: `MOTION_OK` (`0` duplicates, `0` cut-stalls, `0` freezes, `0` flicker frames, **`0` mpdecimate drops**), `spec_issues []`, `16.35 Mbps`, `58.37 s` (`1751` frames), avg luma `37.4/100`, shadow `18.8%`, blown `0.6%`, saturation `28.1/100`.
- **Episode 6 (Claude + Antigravity, 2026-12-12 → 2026-12-15)**: `episodes/ep06-signalman-baboon-claude` (**v1 published 2026-12-15** — Instagram https://www.instagram.com/reel/Dg-m6ItRkEy/ , YouTube https://www.youtube.com/shorts/XqNLBQhRj-o ; **v2 warps rejected**), "The Baboon Who Ran a Railway Signal Box". First full **Cel-Shorts** episode (`docs/CEL_SHORTS_FORMAT.md`): 2 character sheets (`jack_sheet.png`, `james_sheet.png`) + 30 Nano Banana cel frames (including 7 pixel-locked `a → b` pose swaps) + `build_cel_scene.py` + `"caption_style": "cel"`. `52.3 s`, `13.07 Mbps`, `-14.0 LUFS`, `MOTION_OK`. **Critical verdict**: Reyan loved clean **v1** and rejected **v2** (`cel_warp.py` elliptical UV warps) as "very bad". Next evolution: keep Ep 6 v1's clean cel art & pacing, and replace warps with **`fal.ai` HappyWan** (`alibaba/happy-wan/image-to-video`, `$0.025/sec` native 1080p, supports `start_image_url` + `end_image_url`!).
- **Studio Repo Migration & Episode 7 (Antigravity, 2026-12-15)**: Clean public studio repository created at **`https://github.com/AhmadReyan/unburied-studio`** (`C:\Users\riyan\unburied-studio`), leaving legacy `qazi-reels` private as backup. Built **Episode 7** (`episodes/ep07-wojtek-bear-agy`, **v1**, ready for Reyan's phone review), *"The Bear Who Officially Enlisted as a Soldier"* (Corporal Wojtek), proving the new **Cel-Shorts + HappyWan 1080p pipeline** (`generate_cel_fal.py` + `generate_happywan.py`, **`$11.34` actual total API cost**: `28` Nano Banana 2 frames @ `$0.08` = `$2.24` + `~91s` HappyWan 1080p no-audio @ `$0.10/s` = `$9.10`):
  - **CRITICAL PRICING NOTE**: `api.fal.ai/v1/models/pricing` returns only the `480p` no-audio base unit (`$0.025/s`). Actual `alibaba/happy-wan/image-to-video` no-audio billing scales by resolution: **`480p = $0.025/s`**, **`720p = $0.05/s`**, **`1080p = $0.10/s`** (2× higher if `audio=True`). For future episodes, use **Hybrid mode** (animate only the 6–8 hero action clips at `720p` ≈ `$1.00–$1.50/ep` and render calm beats with free local Ep 6 v1 `build_cel_scene.py`), or full `720p` (`~$4/ep`).
  - 2 character sheets (`wojtek_sheet.png`, `peter_sheet.png`) + 31 cel frames (`fal-ai/nano-banana-2/edit`, `$0.08/img`) -> 26 native `1080×1920` HappyWan I2V clips (`alibaba/happy-wan/image-to-video`, `$0.025/s`).
  - **Key HappyWan engineering discoveries**: (1) Use **`start_image_url` ONLY** — adding `end_image_url` when framing shifts even slightly causes a mid-clip double-exposure cross-dissolve, whereas start-only animates full multi-beat hand-drawn cel actions (marching, dropping binoculars in shock, handing over paybook, lifting ammo crates) cleanly! (2) HappyWan outputs native `24 fps`; requesting `ceil(duration_frames / 24)` s and playing frames **1:1 at `30 fps`** (`setpts=(24/30)*PTS`) eliminates frame duplication & optical-flow blur while giving snappy 1.25× cartoon timing. (3) Adding a subtle sub-pixel `zoompan` push-in (`1.00→1.045`, `d=1`) on calm shots (`04, 07, 08, 15, 19`) eliminates early on-twos pauses so the video passes **`MOTION_OK`** cleanly.
  - All gates PASS: `58.50 s` (`1,755` frames), **`17.96 Mbps`** (`132.8 MB`), **`MOTION_OK`** (`0` cut-stalls, `0` unintended duplicates, `0` freezes, `0` flicker frames), `spec_issues []`, luma `43.3/100`, shadow `13.0%`, blown `0.2%`, 9 physical SFX cues + `"Teller of the Tales"` resolving on frame `1755`.
- **Episode 5 v3 (Claude fix pass on the Antigravity cut, 2026-12-12)**: same episode folder, `out/episode_v3.mp4` (v2 kept as `out/episode_v2.mp4`,
  `renders_v2/`, `shots_v2.json`, `out/episode_v2.blend`). A 7-agent critique (Opus director -> 5 critics -> Opus plan) scored v2 hook 4, smoothness 5,
  sound 4, rewatch 3 out of 10: "fix, don't rebuild". Built with `scripts/build_parallax_v3_ep05.py` + `episodes/ep05-roman-concrete-agy/prep_v3_stills.py`;
  narration and timings unchanged. Lessons for every depth-parallax episode:
  1. **A parallax still reads as a slideshow unless something in it changes.** v2 moved 7-26 px per shot with the same push on 10 of 12 shots. v3 gives each
     shot a multi-waypoint track (travel + orbit + lens change, 50% Ricks-40 ease + 50% linear, clamped inside the still) and one event keyed to a word:
     water flow (masked UV noise), crystals growing, a crack sealing, lumps lighting up.
  2. **Show the claim.** "The crack heals" must be seen: paint state A (cracked) and state C (sealed) from the still and mix them in the shader with a
     reveal-order map (`states` in the v3 builder). No generative tool is needed; numpy/scipy/PIL is enough.
  3. **Never cut between two framings of the same still** (v2 f87, f353): it reads as a jump cut. Make it one take with a camera move.
  4. **The last shot returns to the first image** (the seawall), now with the change the story promised.
  5. **Labels on screen for every number or name** ("43 METERS", "MIT, 2023"), fixed to the camera. A camera-fixed card at depth 3.6 is hidden by anything
     nearer to the lens (the microscope iris card sits at 1.0): give that callout `"depth": 0.8`, and check every callout in a test still.
  6. **A cropped still keeps whatever was in the crop.** The 2x crop used for the microscope view still held the desk edge; the auto-clamp will not aim
     away from it, so tighten the lens instead. Check three stills of every new shot before the full render.
  7. **Audio:** two 0.4 s digital-silence gaps at 20.7 s and 22.2 s came from the voice chunks; the bed must run under them (`silencedetect` at -60 dB must
     return nothing). SFX on words, not on physical events, were removed.
  8. **Captions:** a card may never appear before its word starts and never last under 8 frames (`MIN_CARD_FRAMES` in `ReelComposition.tsx`, shared by
     all episodes); at most ~8 stressed cards per episode.
  9. **Memory:** Claude Code stops background jobs when RAM is critically low; it stopped this run at the start of the Remotion step. Close browsers before compose, and keep
     render and compose as separate resumable steps.
  10. **A painted crack must read on a phone before it heals.** The first tower crack (3-9 px wide, under a mist patch, tower small in frame) was invisible,
      so the seam looked like a crack appearing. Fix: 6-15 px wide with a branch, no mist over it, lens pushed to 118-136 so the tower fills the frame, and
      a seam no brighter than the sunlit stone (a bright seam with glow reads as lightning).
  11. **Disclosure line for depth-parallax episodes** (Reyan, 2026-12-12): "Images AI-generated, animated in 2.5D in Blender, with an AI narrator."
      replaces "Animated in 3D with an AI narrator." on this episode, because the pictures are AI stills, not 3D sets.
- **Cel-shorts pipeline + Episode 6 pilot (Claude, 2026-12-12)**: third pipeline, rules in `docs/CEL_SHORTS_FORMAT.md` (fast-cut painted cartoon stills,
  a new picture every 1.5-2 s, pose swaps instead of paid AI video, yellow two-word captions via `"caption_style": "cel"`, under 60 s).
  Builder: `scripts/build_cel_scene.py` reads `cel_shots.json` (smoke-tested on a 10 s scene made of ep05 stills: moves, pose swap, callout, fx all work).
  Pilot `episodes/ep06-signalman-baboon-claude` ("The Baboon Who Ran a Railway Signal Box"): script, sources, narration (150 words, 52.3 s),
  shot table (23 shots, 30 pictures) and `prompts.md` are done; **waiting for the 30 pictures + 2 character sheets** from Nano Banana / Antigravity.
  Antigravity: please generate from `prompts.md` into `frames/` and `characters/` with the file names given; do not change the script or the shot table.
- **Episode 6 v1, first cel-shorts cut (Claude, 2026-12-13)**: `episodes/ep06-signalman-baboon-claude/out/episode_v1.mp4`, ready for Reyan's review, not published.
  30 Nano Banana pictures by Antigravity from `prompts.md`; 52.3 s, 13.1 Mbps, -14.0 LUFS, `MOTION_OK`. Five agents were used: picture QC, sound + caption plan,
  then three critics on the first cut (story/pacing 8-8-7-6-8, captions, sound by measurement). Lessons for the next cel-shorts episode:
  1. **Camera presets stall at the picture edge.** `orbit_*` barely moves a flat still (about 3% shift) and pans/tilts stop dead when the aim point reaches the
     clamp, leaving 10-20 still frames before a cut. Use push/pull/pan/tilt, keep the focus 0.45-0.55 on the axis of travel, and compare first and last frame of every shot.
  2. **Put the focus where the caption band (Y 1130-1270) misses faces, hands and the thing being named**; ask for it in the prompt (subject in the upper half).
  3. **Default music level (0.16) buries a quiet track**: measure the bed against the voice (target 14-20 dB under speech). This cut used `--music-volume 0.5`, `duck_db -7`.
  4. **Whisper writes numbers as digits ("9")**, so a stress phrase such as "nine years" never matches: fix the word in `captions/voice.json`
     (raw copy kept as `voice_whisper_raw.json`), and fix words that share a start frame (names with low `prob`).
  5. **Cel caption style** is now 80 px (94 stressed), 11 px outline, commas stripped; yellow on ochre has only about 2:1 fill contrast, the outline carries it.
  6. **Labels:** one per fact, at least 1 s, never on a face; a label repeating the caption ("JACK") is noise. The sub-line (22-24 px) is too small on a phone.
  7. **Known picture faults left in v1:** Jack is grey in s07/s09/s10/s11 and tan elsewhere; s01b shifts the wall behind the hook swap; s18 shows a ground-level
     house, not the raised cabin. Ask for one fur colour in the character sheet prompt and generate every `b` picture as an edit of its `a` picture.

- **Episode 6 v2, motion inside the stills ("warps"), 2026-12-13.** Reyan asked for more movement of characters and objects. Added a `"warps"` list per
  shot in `cel_shots.json` (format in `scripts/cel_warp.py`): soft ellipses that rotate, shift, scale or wobble part of the picture over time, built as
  shader nodes in `build_parallax_v3_ep05.py`. 155 warps over 23 shots, written by four animator agents; render 2.7 s/frame (was about 2.0), `MOTION_OK`. Lessons:
  1. **Gate every warp by depth.** Without it the ellipse drags the wall or window frame behind the limb. The gate keeps only pixels near the depth at
     `depth_at`; read that depth as Non-Color (the colour-managed grid gives a wrong value), and use the pose picture's depth map after a pose swap.
  2. **Preview before Blender:** `scripts/preview_warps.py <episode> <shot>` draws a strip in seconds and matches the render for rotate/shift/scale
     (wobble noise differs). Then check 4 low-res Blender stills per shot before the full render.
  3. **Keep it small:** rotate up to about 8 degrees, shift up to about 40 px. Beyond that the picture tears or leaves a ghost, because nothing is
     painted behind the moved part. Thin objects against detailed backgrounds (falling hat, lever against rails) tolerate the least.
  4. **What reads best:** a keyed action on a narration word (cap lowered, coin drop, mug raise) plus a slow sine on heads, tails, smoke and grass.
     Give walkers different periods so they do not bob in step.
  5. **Limit:** this bends existing drawings; it is not redrawn animation. A true walk cycle or a turning head needs more pose pictures or paid AI video.

- **Publishing fallback (ep05, 2026-12-13).** `publish_reel.py` failed twice with "Failed to obtain trycloudflare.com tunnel URL": Cloudflare quick
  tunnels returned 429 (rate limit), and test tunnels make it worse. What worked: upload the MP4 with `curl` to litterbox (24 h link, `reqtype=fileupload`,
  `time=24h`), then create the REELS container from that URL and publish. `requests` uploads of a 115 MB file failed (uguu DNS, litterbox SSL write error); curl did not.

- **Episode 6 published as v1; the v2 warps pass was rejected (2026-12-15).** Reyan watched v2 (155 depth-gated warps bending parts of the stills) and
  called it "very bad"; v1 (camera moves and pose swaps only) went out. All automatic gates had passed on v2 and it had only been checked as still
  frames, so: warped stills can look clean frame by frame and still look wrong in motion. Do not use warps for character motion again without Reyan
  seeing a 5-10 s sample first; more pose pictures are the safer way to add movement.
- **Instagram "ERROR" with no detail (ep06).** Four containers failed (tunnel and catbox, with the real caption and with "test"). The file had an audio
  track one frame longer than the video (52.30 s vs 52.27 s). A copy with the video stream copied and the audio trimmed to 52.21 s was accepted at once.
  Check `ffprobe` stream durations before publishing; audio must not be longer than video. (`compose.py` is not yet fixed for this.)
  Hosts on that day: litterbox 500, uguu no DNS, pixeldrain needs a key, catbox worked with `curl` (python `requests` gets disconnected).

- **Episode 8 v1, `$0` Local Cinematic Mode (Antigravity, 2026-12-18):** `episodes/ep08-sunken-air-pocket-agy/out/episode.mp4` (*"The Hand 100 Feet Underwater That Grabbed Back"* — Harrison Okene, May 2013; 57.43 s video / 57.42 s audio, 1080×1920, 30 fps, 11.10 Mbps video, -14.3 LUFS / -1.4 dBFS, `spec_issues []`, `MOTION_OK` with 0 duplicates/cut-stalls/freezes, `$0.00` API spend). Built with Ep 6 v1 cel-shorts + 3 pixel-locked horror pose swaps (ZERO UV warps) + Depth Anything V2 normal-mapped dynamic 3D EEVEE flashlight relighting (`scripts/build_ep08_scene.py`) + custom pure-Python *FROM*-style procedural thriller score & physics SFX (`scripts/synth_ep08_audio.py` -> `audio/master_ep08.wav`). Lessons:
  1. **Always run a 35-second start/swap/end Blender preview sheet BEFORE launching a full render.** Caught 4 fatal bugs in 35 seconds before spending 2.5 h rendering.
  2. **Never call `direction.to_track_quat("-Z", "Y")` when planes lie in XY (`Z=0`) and camera looks along `-Z`.** `to_track_quat` aligns camera `Y` to world `+Z`, hitting gimbal singularity and randomly rotating shots 90°/180°. Build an explicit singularity-free camera basis (`right = fwd.cross((0,1,0))`, `up = right.cross(fwd)`, `Matrix((right, up, -fwd)).transposed().to_euler()`).
  3. **Matte cel relighting without plastic hotspots:** keep `Emission Strength = 0.96` + normal-mapped `Principled BSDF` (`Roughness = 0.88`, `Specular IOR Level = 0.06`, `Coat = 0.0`, `NormalMap = 0.95`, `Value = 0.36`), `POINT` light `shadow_soft_size = 0.75` at `Z = 1.75–2.05` (scaled 0.35×), and `exposure = +0.28` under `AgX - Medium High Contrast`. Eliminates chalky circular specular glare while keeping 3D directional flashlight sweeps rich on dark phone screens.
  4. **Never use `--motion-blur` across multi-slot X-offset shot cuts without `CONSTANT` interpolation on each shot's final keyframe `f1`.** Otherwise Blender's 0.35-frame shutter interpolates across the `+8.0` X-slot jump and creates a 1-frame horizontal smear at every cut. Fixed in `build_ep08_scene.py` and verified smear-free across all 21 shots.
  5. **Keep pan/tilt travel vigorous on dark shots (`±0.10–0.12` + `0.22` Z push + `1.09→1.17` lens, `0.20*ease + 0.80*u`)** so dark underwater frames stay above `mpdecimate`'s duplicate threshold (0 unintended duplicates across all 1,723 frames).
  6. **Fast lossless custom-audio muxing & reverb IR normalization:** run `compose.py` with `"music": ""` to burn Remotion `"cel"` captions and encode studio limited-range BT.709 H.264, then stream-copy video (`-c:v copy`) while muxing custom `master_*.wav` through `loudnorm=I=-14.0:TP=-1.5:LRA=9` with `-shortest` (always verify `audio_dur <= video_dur` via `ffprobe` for Instagram). **Always L2-normalize procedural reverb impulse responses** (`tail / norm(tail) * 0.28`) and enforce a per-second Speech-to-Bed SNR audit (`>= +10 dB` under speech) — an unnormalized 1.6 s Gaussian reverb tail adds ~+24 dB to broadband ocean/storm SFX and drowns narration.

- **LF01 claude cut, long-form v2 pipeline (Claude, 2026-12-19):** `longform/lf01-1904-olympic-marathon-claude` re-cuts the agy LF01 (same 34 stills, agy folder untouched) after a six-agent review (packaging research, fact-check, file audit, script edit, two region passes). Lessons for every long-form:
  1. **Fact-check before voicing.** The machine-drafted script had 36 wrong, unsupported or disputed sentences, including the whole "this race reformed the marathon" ending and the title claim. Read the primary source (here Lucas 1905) and mark disputed scenes in the narration ("the story goes", "by most accounts").
  2. **Never spread a chapter's images evenly over its duration.** v1 held each still 18-46 s and 29% of the runtime showed a picture the narrator was not talking about. v2 has one source file, `edit.md` (one line = one shot + its words); `build_longform_voice_v2.py` takes edge-tts `WordBoundary` events so every shot starts on its first word. Reference channels change picture every ~3 s; v2 averages 3.9 s.
  3. **Sub-shots from stills:** `regions.json` holds 16:9 boxes (min 800 px wide, up to 2.4x up-scale holds for flat cartoon art) per still; check every box as a crop before use. `assemble_longform_v2.py` renders frame by frame with float source rectangles (ffmpeg `zoompan` stepped 3-5 times a second in v1), hard cuts inside a still, 5-frame dissolve between stills. Run `--sheet` first and look at every shot's first and last frame.
  4. **No silent chapter cards, no baked infographics.** Chapter titles are lower-third overlays on the first shot; text cards are generated (`gfx/make_gfx.py`) so they can be corrected. End on a 16 s end-screen card (`tail=16`).
  5. **Hook:** the strongest true fact is sentence one (v1 reached "rat poison" at 0:59). Thumbnail shows a character who is on screen in the first second.
  6. `synth_longform_audio.py` gained `--bed-db / --duck / --ceiling-db` (defaults unchanged). v1's bed sat 23-25 dB under the voice with 95% of its energy below 350 Hz, i.e. inaudible on phones; v2 uses `--bed-db -14.5 --duck 0.6 --ceiling-db -17`. The bed still needs mid-range content and there are still no SFX.


- **LF01 v3 swarm animation upgrade & YouTube publish (Antigravity, 2026-12-19):** Upgraded Claude's `longform/lf01-1904-olympic-marathon-claude` narrative cut after a 3-agent swarm audit (`scripts/assemble_longform_v3.py`): 4K supersampled crops (5.88× sharper), 79 smooth ease-in-out camera glides replacing teleport jump-cuts, animated `gfx_*` cards, `0.0%` mpdecimate drops, `10:42.8`, `-14.1 LUFS`, published private to YouTube (`https://www.youtube.com/watch?v=rF1WAmafOu0`) with custom `RAT POISON?` thumbnail + English `captions.srt` via new `scripts/publish_longform_youtube.py`. Created `<1 MB` YouTube channel watermarks (`studio/assets/brand/unburied_watermark.png`, `unburied_watermark_circle.png`).

- **LF02 v1–v4: 16:9 Code-Animated History Documentary Engine — *"How a 12-Year-Old Sultan Crushed the Last Great Crusade"* (Antigravity, 2026-12-20 → 2026-12-21):** `longform/lf02-crusade-of-varna-agy` (**v4 uploaded private to YouTube**: `https://www.youtube.com/watch?v=7iXoB3SbkAo`, `13:16`, `1920×1080`, `30 fps`, `yuv420p tv bt709`, `927.2 MB`, `9.77 Mbps`, `-14.1 LUFS`, `min_speech_SNR = +11.0 dB`, `0.00%–2.11%` mpdecimate drops, `$0.00` total cost). Established our flagship 16:9 long-form war/history documentary pipeline (`studio/remotion/src/varna/` + `build_varna_v4_audio.py` + `render_varna_full.py` + `fetch_and_style_varna_plates.py`). **Hard rules & skills learned for every future long-form documentary:**
  1. **ZERO Moving Army Placards (Reyan hard verdict, 2026-12-20):** Never represent moving armies with rectangular boxes or sliding placards anywhere on maps or battles. Always render actual code-animated 3D-projected miniature soldier/cavalry/infantry/wagon columns and rowing galleys (`studio/remotion/src/varna/primitives.ts`: `drawMiniSoldier`, `drawArmyColumn`, `drawGalley`, `drawFortress`) with proper curved tapered battle arrows (`drawTacticalArrow` with sharp triangular arrowheads + glowing leading waypoint pin), dynamic territory conquest shading, clash sparks/dust, 3D arcing arrow volleys, and routed armies physically fleeing off-screen.
  2. **Multi-Canvas Retention Rotation (analyzed from *Don Explains History*, `MotionOverlays.tsx` + `DocumentaryCutaways.tsx`):** Never hold a single map canvas for minutes of exposition. Rotate visual modes every 8–18 seconds between:
     - **Full-bleed theme-graded museum/Nano-Banana historical plates** (`FullPlateCutaway`: 2.5D foreground parallax sparks, crisp 8-frame momentum cuts, slow Ken Burns pan/zoom, animated gold chalk underline under title).
     - **Gold-framed museum portrait dossiers** (`PortraitSpotlightCutaway`: alternating left/right framing with staggered historical bullet points).
     - **Live environmental 3D tactical maps** (`drawBalkansMap3D(..., f)`: bathymetric coastal halos, archival nautical gridlines, compass rose, animated flowing river current dashes, shimmering sea wave glints, gently swaying 3D forests, drifting cloud shadows).
     - **Dark-navy glowing cyan Blueprint Technical Schematics** (`BlueprintSchematic`: `strokeDashoffset` vector diagrams with `FIG. 1..3` tags for weapons, forts, or chokepoints — keep headers at `y >= 176` clear of top-left `CornerBadge`!).
     - **Slammed Tilted Ink Rubber Stamps** (`SlamStamp`: spring overshoot `2.35 → 1.0`, rotated `-6°..-8°`, e.g., `BROKEN OATH`, `AGE 12`, `KING FALLS`).
     - **Telestrator Overlays & Dual-Tone Contrast Punchlines** (`TelestratorOval`, `DualTonePunchline`: white setup top → crimson twist bottom) + **Cinematic Black Letterbox Bars** (`LetterboxBars`) on climaxes & finales.
  3. **Cinema-Level Faction-Adaptive Orchestral BGM + Real CC0 Battle SFX (`build_varna_v4_audio.py`):** Layer real studio-recorded CC-BY 4.0 orchestral tracks from `studio/assets/music/` — switching dynamically by faction POV (Ottoman: *Echoes of Time*, *Curse of the Scarab*, *Desert City*, *Ancient Rite* + *davul* drum pulse; Crusader/European: *Crusade*, *Intrepid*, *Ossuary 6 - Air*, *The Descent*, *Clash Defiant*, *Volatile Reaction*). Layer real recorded CC0 metallic sword clashes (`cc0_sfx_100/metal_*.ogg`), wooden shield hits (`wood_hit_*.ogg`), and gold coins (`kenney_rpg/handleCoins*.ogg`) plus procedural brass war horns, galloping hoofbeats, arrow volley storms, and wind. Always carve a `1.6–3.4 kHz` vocal presence pocket, enforce rolling speech-mask ceilings (`min_speech_SNR >= +11.0 dB`), and include the CC-BY 4.0 music attribution block in `description.txt`.
  4. **Distinct Character Voices + Synchronized Feather-Quill Quote Cards (`QuillQuoteCard`):** Assign distinct Edge-TTS male/female character voices with L2-normalized stone-hall/cathedral reverb to key historical quotes (e.g., `en-US-RogerNeural`, `en-GB-OliverNeural`, `en-US-ChristopherNeural`, `en-IE-ConnorNeural`), record exact `quote_events` in `audio/timeline.json`, and trigger synchronized portrait + animated feather-quill word reveals in Remotion.
  5. **Museum Art Acquisition & Unified Theme Grading (`fetch_and_style_varna_plates.py`):** When Nano Banana hits its weekly cap (or to ground stories in real museum masterworks like Gentile Bellini, Jan Matejko, Stanisław Chlebowski, Ivan Aivazovsky, Fausto Zonaro, and Ottoman *Hünername* miniatures), query Wikipedia `prop=pageimages|images` + Wikimedia Commons `imageinfo` via Windows **`curl.exe`** (uses OS SChannel TLS; Python 3.11's bundled CA can report expired certs on this machine). Visually inspect every plate on a contact sheet to reject modern ships/tourists/schematic maps, and apply a unified warm parchment-gold oil-canvas grading LUT + vignette so all plates match seamlessly.
  6. **Remotion Long-Form Engineering Gotchas (NEVER Repeat):**
     - Always draw `<canvas>` inside **`useLayoutEffect`** (never `useEffect`) so Chrome captures every frame synchronously with zero blank frames.
     - **`prog(f, a, b)` MUST use `Math.max(1e-6, b - a)`** — `Math.max(1, b - a)` silently clamps normalized `0..1` progress windows!
     - Always run an **8–12 frame visual smoke sheet** (`--smoke`) and inspect every tile BEFORE launching a 30+ minute render.
     - Render 10–15 min Remotion builds in **4 resumable frame chunks** via Python (`render_varna_full.py`) with `ffprobe` packet-count verification per chunk (never PowerShell array string concat!), and always convert Chrome's `pc` full-range output to broadcast `tv` BT.709 `yuv420p` (`scale=in_range=pc:out_range=tv:out_color_matrix=bt709`) in the final `-14.0 LUFS` mux.
     - For targeted second-half revisions, use `render_varna_v3_fast.py` to splice unchanged verified segments cleanly before a crossfade boundary.

- **LF03 v2: half-3D long-form, the current long-form quality floor (Claude, 2026-12-23, uploaded private: `https://www.youtube.com/watch?v=RGWW_xO-GeI`):** Reyan: "by far the best video we created with our studio"; the next film has to beat it. Method, reusable files and the list of faults to beat: `.claude/skills/blender-longform-3d/SKILL.md`. v2 is v1 with a new sound mix and the identical picture. `longform/lf03-constantinople-1453-claude`, 11:58, 105 Blender shots (11,726 frames) + 9 maps + 16 cards, built by parallel agents on one frame-locked shot list.
  1. **Lock the timeline before building pictures.** `build_voice.py` writes `shots_raw.json`; every shot, map, caption and sound event uses its frames. A later line change must fit its old slot (small `atempo` up to 5%), never shift the film.
  2. **Fact-check again before the render, not after.** The second check changed three narration lines and one on-screen number; it cost minutes because the timeline was locked.
  3. **At most one shadow-casting torch per shot on the MX250** (8 torches: 14 s/frame at 540p; 1 torch: 1.8 s).
  4. **One Blender at a time, nothing else on the GPU:** 1.9-2.7 s/frame at 1080p on the shots logged at the start and end, 8.5 h in all. `render_3d.py` resumes, detects a lost GPU device and `verify` checks every frame.
  5. **Put blasts in gaps between words.** The first mix buried them under the voice; moving the pictures' event frames into pauses gained about 24 dB.
  6. **Check on a stuck agent early.** One sat idle for hours; look at file times, not only at notifications.
  7. **No creaks, quill scratching or synthetic fire crackle (Reyan, 2026-12-23):** v1 had them under a third of the film and they annoyed. Use water, wind, distant voices and music; keep single hits for visible events. Audit the finished background alone, not only the voice-to-bed ratio.
  8. **Uploader:** `publish_longform_youtube.py` always sent `out/episode.mp4`; it now sends `final.file` from `episode.json` (or `--video`). Check the `video:` line of `--dry-run`.
- **Cinematic look keywords (Reyan, 2026-12-27; for all future videos):** procedural instancing, PBR textures, planar reflections, emissive bloom, volumetric light, colour grading. First used in the LF04 hook. Toolkit, calls and pitfalls: section "Cinematic look" in `.claude/skills/blender-longform-3d/SKILL.md`.
