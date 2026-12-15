# Cel-shorts format (pipeline 3): fast-cut painted cartoon true stories, free and local

Decided by Reyan on 2026-12-12 after reading a write-up of a fast-growing AI history Shorts channel: adopt that format's
**grammar** (pace, structure, captions, friendly cartoon look) as a third pipeline next to the Blender cut-out episodes and
the depth-parallax episodes, **at zero cost** (no paid image-to-video), **under 60 seconds**, and prove it on one pilot
(`episodes/ep06-signalman-baboon-claude`) before changing any studio-wide rule. We copy the grammar, never that channel's
stories, characters or designs (house rule).

What we cannot match without paid video generation: characters that really walk, chew or turn. We replace that with
**pose swaps**: two drawings of the same shot, the second an edit of the first, swapped on a spoken word.

## 1. The nine format rules (ours, adapted)

1. **Length 50-59 s, 130-150 words, about 160 words a minute** (edge-tts rate about -8%). The reference runs 77-106 s; we keep Reyan's limit.
2. **Cold open mid-scene.** Frame 1 is the impossible image, with the first word. No intro, no title card.
3. **A new picture every 1.5-2.0 s** (hard limit 2.2 s average; no shot under 0.8 s or over 3.5 s). 28-36 pictures per episode.
4. **A question near second 15** that the rest of the episode answers.
5. **The hero's name arrives about a third of the way in**, or never.
6. **One moral line at the end, then a hard stop.** No outro, no "follow for more". The last picture rhymes with picture 1.
7. **Captions: two words, yellow with a thick black outline, sentence case**, in the shared safe zone (Y 1130-1270).
   Set `"caption_style": "cel"` in `episode.json`; stressed words turn white.
8. **Calm narrator**, no hype voice. Music bed under the voice from the first second; SFX only on physical events.
9. **Title: 5-8 words, one emoji, no name.**

Still in force from STUDIO_RULES: true stories only, every claim in `sources.md` (a disputed fact is spoken as "they say" or
"it is said"), 1080x1920 at 30 fps on ones, 12+ samples, 8+ Mbps, all gates in the playbook section 6, review before Reyan sees it,
never publish without being asked. Not in force for this pipeline: Blender sets, cut-out rigs, real 3D hero prop.

## 2. The look

One style line per episode, pasted at the end of every prompt, plus a character sheet for every recurring character,
attached to every frame prompt. Our house cel style (deliberately not the reference channel's palette or character design):

> hand-painted cel animation frame, clean dark-brown ink outlines of even weight, flat colour fills with one soft shadow tone,
> warm amber and ochre sunlight against deep teal shadows, painted gouache backgrounds with simple shapes, friendly rounded
> character design, expressive eyes and eyebrows, vertical 9:16, main subject in the upper two thirds, lower third simple.
> No text, no letters, no numbers, no captions, no signs with writing, no watermark, no border.

- The main subject sits in the upper two thirds: captions cover Y 1130-1270 and the app covers the bottom fifth.
- No writing inside pictures. Dates, places and numbers are callouts (`"callouts"` in the shot table), fixed to the camera.
- A `b` picture is an **edit** of its `a` picture (give the image model the finished `a` and ask for one change), so the
  background, framing and colours stay identical. A fresh generation jumps and reads as a cut, not as movement.
- Violence and injury are implied, never shown.

## 3. Files in an episode

    script.md  sources.md  caption.txt  episode.json      as in every episode
    captions/voice.json  audio/voice.wav                  from voiceover.py
    prompts.md           style line, character sheets, one prompt per picture (for Nano Banana / Antigravity)
    characters/*_sheet.png
    frames/sNN.png  frames/sNNb.png                       1080x1920 pictures
    frames/depth/  frames/normal/                         from make_depth_maps.py --dir frames --pattern "s*.png"
    cel_shots.json                                        the shot table (format in scripts/build_cel_scene.py)

## 4. Steps

1. Story: true, little known, one moment that sounds impossible. Reyan picks or approves it.
2. `new_episode.py epNN-<topic>-claude "<Title>"`, write `script.md` (keep comments on one line each: multi-line comments
   get read aloud) and `sources.md`.
3. Voice: `voiceover.py --script ... --engine edge --voice en-US-AndrewMultilingualNeural --rate="-8%" --edge-chunks pause --captions-out captions/voice.json`.
   Check 50-59 s and that the question lands near second 15.
4. Shot table `cel_shots.json`: cut on word starts from `voice.json`; one idea per shot; give the long shots a pose.
   Vary the move (the builder refuses a third identical move in a row). `build_cel_scene.py --check` must report only missing files.
5. `prompts.md` -> pictures (Antigravity / Nano Banana; character sheets first). Look at every picture: hands, eyes,
   stray text, subject inside the upper two thirds.
6. `make_depth_maps.py <episode> --dir frames --pattern "s*.png"`, then `build_cel_scene.py`, then three test stills per
   new kind of shot, the 10-second motion test, and the full `render.py ... --samples 12 --no-raytrace --motion-blur`.
7. `motion_check.py`, `compose.py` (captions + music), `review_sheets.py`, spec and loudness gates, contact-sheet review, fix the 3 worst.

Moves: `push pull pan_l pan_r tilt_up tilt_down orbit_l orbit_r`, each with `focus: [u, v]` (what to look at, v from the
top) and `strength` (1.0 default), or an explicit `cam` list. Relief defaults to 0.55: cel outlines bend if the relief is
higher. `flat: true` shows the picture as painted (no relighting). Effects (`fx`) and `flow` water masks work as in ep05 v3.

## 5. Memory and time on this laptop

About 2.4 s a frame at 12 samples: a 53 s episode renders in a little over an hour. Close browsers before `compose.py`.
Run render and compose as separate steps so either can be resumed.

## 5b. Motion inside a still — IMPORTANT UPDATE (2026-12-15)

- **DO NOT use elliptical UV `"warps"` (`cel_warp.py`)**: Tested in `ep06-signalman-baboon-claude` v2 and explicitly rejected by Reyan as `"very bad"` on 2026-12-15 (Reyan shipped clean **v1** instead). Rubber-sheet UV stretching breaks hand-painted cel line integrity.
- **USE HappyWan 1080p Image-to-Video (`fal.ai`) instead**: `studio/scripts/generate_happywan.py` is wired to `alibaba/happy-wan/image-to-video` (**`$0.025/sec` native 1080p**, `2–45s`, supports BOTH **`start_image_url` AND `end_image_url`**!).
  - Feed `a → b` pose-swap pairs (`s01.png` as `start_image_url` + `s01b.png` as `end_image_url`) so HappyWan animates smooth cel motion cleanly between our locked drawings, or single keyframes for camera/character action!
  - Hybrid budget tip: animate hero action shots with HappyWan (`~$0.05–$0.12` per 2–5s shot) and render clean calm beats with `build_cel_scene.py` (Ep 6 v1 style, zero warps), or animate the full episode for `~$1.45`.

## 6. Open questions for after the pilot

- Does the pose swap read as movement on a phone, or as a glitch? If it reads badly, try a 3-frame cross-fade or a third in-between drawing.
- Is 0.55 relief enough parallax for cel art, or do we need a cut-out foreground layer (subject mask + filled background)?
- Whether to adopt the format studio-wide and whether to allow 75-90 s episodes (both are Reyan's decisions).
