---
name: blender-longform-3d
description: Produce a 10-15 minute 16:9 Unburied documentary that is about half real Blender 3D (ships, walls, guns, crowds) and half Remotion maps, portraits and quote cards, built by parallel agents on one frame-locked timeline. This is the current quality floor for long-form (LF03 Constantinople). Use for the next long-form episode, for any 3D scene in a long-form film, or when asked to beat LF03.
---

# Half-3D long-form documentary (LF03 method)

Reyan on LF03, 2026-12-23: "by far the best video we created with our studio ... the next episode has to be better than this one."
Reference build: `studio/longform/lf03-constantinople-1453-claude/` (11:58, 105 Blender shots, 9 maps, 16 cards).
Read `longform-documentary` too: its script structure, museum plates and Remotion rules still apply. Where the two differ, this file wins.

## Order of work (each step is a gate)
1. **Script and facts.** Every claim gets a row in `sources.md`. Disputed facts are spoken and shown as disputed. Run a second, independent fact check BEFORE voicing.
2. **Reyan approves the script.** Then the words are locked.
3. **Voice locks the timeline.** `build_voice.py` writes `shots_raw.json`: every row with start frame, end frame and a time per word. Pictures, maps, captions
   and sound all use those frames. A line changed later must fit its old slot (`atempo` under 5%); it never moves the film.
4. **Models, then one look test.** One `build_<thing>.py` per model on the shared `kit.py`; previews are looked at, not only rendered.
5. **Shots.** Each row over ~7 s is split into 2-4 setups cut on word starts; sub-shots add up exactly to the row.
   Per shot: stills at first, middle and last frame; then a low-res moving preview for every crowd, rope, oar or weapon.
6. **10-second motion test, Reyan's OK, full render.** `render_3d.py run` (resumable), `status`, `verify`. Then `render_full.py manifest / encode / smoke / render / check`.
7. **Sound**, then the **background-alone audit** (below).
8. **Reyan watches the whole film.** Upload only after that OK: `publish_longform_youtube.py <ep> --privacy private`. It uploads `final.file` from `episode.json`,
   so set that to the approved version and read the `video:` line of `--dry-run` first.

## Swarm set-up that worked
- One brief (`SWARM.md`) with rules, exact file ownership and row numbers per agent. Groups: one per 3D location, plus maps, cards, sound, facts.
- Nobody edits another agent's files, the kit, the script or git. The main session alone runs the final render.
- All Blender runs go through `blender/run_blender.py` (a two-slot queue). One Blender during the final render, browsers closed.
- Check file times for a quiet agent; one sat idle for hours.
- Each shot group writes `review/notes_<group>.md`: free areas for text and exact film frames of physical events. The sound agent works from those frames.

## Reuse before building (in the LF03 folder)
| File | Gives you |
|---|---|
| `blender/kit.py`, `shotlib.py`, `run_blender.py` | mesh builder with UVs in metres, sky/sun/haze looks, eased camera, shot harness, queue |
| `blender/build_soldiers.py`, `build_rider.py`, `build_rowers.py` | posed 1.70 m figures, instanced crowds, horse and rider, rowers whose hands stay on the oars |
| `blender/build_ships.py`, `build_walls.py`, `build_cannon.py` | galley, round ship, sea, chain; walls with damage and cutaway; the great gun |
| `render_3d.py`, `render_full.py` | resumable render with GPU-loss detection, chunked film assembly and checks |
| `build_voice.py`, `build_mix.py` | locked timeline, mix tables in film frames, speech-over-bed gate |
| `studio/remotion/src/constantinople/` | relief maps, portrait and quote cards, chapter banners, end screen |

These carry LF03 settings (paths, row ids, shot groups). Copy them into the new episode folder and adapt; do not edit the LF03 copies.

## Cinematic look (Reyan, 2026-12-27): use these in every new film, first in the hook
Toolkit: `studio/longform/lf04-dracula-night-attack-1462-claude/blender/fx.py`. Working example: `blender/shots_hook.py` in the same folder (s00a-s00c). Copy both into the new episode.

| Keyword | What it does | Call |
|---|---|---|
| **Procedural instancing** | many copies for the memory of one: lamps, cushions, sparks, tents, crowds | `fx.instances(c, name, source, points)`, `fx.embers(...)` |
| **PBR textures** | real velvet, silk, linen, wool, leather, carpet (colour + roughness + relief) | `fx.pbr(name, texture, colour)`; on a moving hero `fx.dress(hero, body, head)` |
| **Planar reflections** | people and lights mirrored in still water or polished metal | `fx.water()` + `fx.reflections()` |
| **Emissive bloom** | lamps, flames and sparks really glow | `fx.glow(name, colour, strength)`; the bloom is in `fx.finish()` |
| **Volumetric light** | light beams in smoky air | `a = fx.air(...)`, `fx.beam(...)` |
| **Colour grading** | cool shadows, warm lights, soft dark corners | `fx.finish(bloom, lift, gamma, gain, saturation, vignette)`, last call of the shot |

Learned while building it:
- Textures: `studio/assets/textures/` (Poly Haven, CC0, 1K). Tint them; the texture only gives light and dark.
- Do not use a light probe PLANE: in background renders of Blender 5.3 it gives black and blocks the working mirror. Screen reflections only show what is inside the frame, so frame the mirrored thing too.
- Light linking does not keep a lamp out of the air. `fx.air()` sets the volume factor of all other lamps to 0; create the face lamps before it.
- Link a beam only to the air box, or it paints stage spotlight circles on the floor. Dark room, few warm lights: an evenly bright red room looks like a theatre.
- Cost with everything on: 5-6 s a frame at 1080p on the MX250 (LF03 averaged 1.9-2.7 s). Use fog and beams for hero shots, not for every shot.
- Test one frame with `time` at 1080p, not only stills at 540p, and search the output for "Shadow buffer full". When it is full, beams vanish and shadows change from render to render. Turn off shadows on beams and small lamps first.
- `render_3d.py` may hold a foggy shot because its small reference still has slightly other colours. Look at the frames, then `accept`.
- A threat must stop in time: look at the last frames before the cut. The first version of the falling blade crossed the sultan's face.

## Fight scenes and the hook (Reyan, 2026-12-27; LF04 `blender/fight.py` + `shots_hook.py`)
- Reyan rejected a hook of four posed figures: the arm looked wrong, nobody fought, and the scene never came back in the film. **The hook is an action scene, and its first shot returns where the story reaches it** (LF04: s00a again in s38). If it did not really happen, the narrator says so ("That was the plan").
- `fight.py` is the toolkit: `Keys` (eased poses), `Clock` (2-frame stop on every blow), `Feet` (planted steps), `Cloth` (cape and coats), `clash()` (moves one blade until both really touch, prints the gap), `sparks_at`, `handheld`. Check the gap of every clash in the log.
- An arm that points at the camera looks cut off. Move the hand target or the elbow direction (`eR`, `eL`) until upper arm, elbow, forearm and hand all show.
- Start coats with the legs straight down inside the cloth, then walk them into the first pose. Otherwise a bare leg stays outside for the whole shot.
- Put the first blow before the first word: hit at frame 15, voice from frame 20. Mix that hit outside the voice ducking (`LATE` in build_mix.py).
- On the MX250 render hook shots **one at a time**: two together took 45 s a frame instead of 9.
- **Check a fight before rendering it** (LF04 `blender/fight_check.py`, seconds, no render; `fight_draw.py` draws stick figures): wrist angle over 108 degrees, blade over the fighter's own face or the other man's face on screen, blade turning over 50 degrees a frame, contact gap at every clash. Fix these to near zero first; it costs seconds instead of a 45-minute render.
- **Wrist and grip**: limit the angle between forearm and blade (`wrist`), and limit how fast the grip may roll (`Fighter._edge`), or the sword spins in the hand and the arm looks wrung.
- **One blow = wind-up, hips first, contact, 2-frame stop, follow-through.** Show it from the side with full figures. After a thrust the blade is pulled straight back and stays low; swinging it up crosses both faces. In a deep lunge lower the sword hand with the body, or it ends above the head.
- **Hits need a result**: a man who is knocked back must be on the ground about 20 frames later, inside the frame.
- **Eevee drops lights in single frames** (LF04: 12 of 92): make a sheet of every frame, move the bad PNGs away, render only those again. Sparks within 1 m of the camera's path become big bars: remove them.

## Speed on the MX250
- At most 1-2 shadow-casting torches in a shot (8 torches: 14 s a frame at 540p; 1 torch: 1.8 s). The rest are glow only.
- LF03 rendered 11,726 frames at 1080p, 12 samples, in about 8.5 h. Plan the render for one night.
- Shared meshes, lower detail with distance, hide what the camera cannot see. Bake maps to clips where possible.

## Sound rules (Reyan, 2026-12-23)
- **Never:** wood creaks, quill or pen scratching, synthetic fire crackle, or any thin repeating noise. v1 had them under a third of the film and they annoyed.
- **Use:** water, wind, distant voices, music. A quote gets the voice, music and at most soft air. Writing on screen is silent.
- Single sounds only for a visible event, softened at the top (`SOFT` low-pass table in `build_mix.py`).
- Put blasts in pauses between words (move the picture's event frame, not the narration) and leave them loud.
- Listen for thin, whistling music cues too, and choose another section of the track.
- **Background-alone audit:** export the bed without the voice (`build_mix.py --stem x.npy`) and check it scene by scene. The speech-over-bed gate (11 dB or more)
  passed on the version that annoyed Reyan, so it does not prove the bed is pleasant.
- A sound-only fix needs no render: rebuild the mix, mux with `-c:v copy`, and prove the picture is unchanged by comparing video stream MD5s.

## Honesty rules
- Models of lost things are labelled reconstructions; crowds are staging, not a count. Say so in the description.
- No placards for armies, no gore, the dead shown with restraint, name nobody on screen whom the sources do not name.
- Credit every plate, map source and music track in `description.txt`. Name AI-generated pictures.

## What the next film must do better than LF03
Faults left in LF03. Treat each as a gate for the next one:
1. **Crowds must do what the scene says.** 7:35 uses fighting motion in a camp; at 7:40 the icon bearers stay calm while the icon slips. Build calm, frightened and celebrating poses first.
2. **No jumps between poses.** A weapon jumps at 9:00. Watch every close figure as a moving preview.
3. **Clean dark fades.** 9:36 and 11:20 are grainy. Test dark and foggy fades at final quality before the full render.
4. **Faces and hands.** Figures read well at middle distance but are simple up close. Build one or two better hero figures for close shots, or frame closer shots on props and silhouettes.
5. **Fewer look-alike shots in a row.** Give each scene its own light, height and lens; list them side by side before rendering.
6. **Sound right the first time.** Do the background-alone audit before Reyan hears the first version.
7. **Use the audience data.** Before writing, read the retention graphs of LF02 and LF03 in YouTube Studio: where people leave, which scenes hold them. Write the drops into the new `PLAN.md`.

Score the finished film against LF03 on hook, story, 3D, motion, sound and thumbnail, with timestamps. If any one is weaker, fix it before showing Reyan.
- **Flickering wall patches = two faces in the same plane** (LF04 gate, found by Reyan after the full render): arch stones level with the wall blink as the camera moves. Set one 1.5 cm in front of the other (`steady_gate` in `shots_court.py`) and compare neighbouring frames of every wall shot before the full render.
