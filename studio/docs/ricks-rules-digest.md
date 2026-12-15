# Ricks Clips rules digest (Blender pipeline only)

Source: `studio/finn-x-blender-mcp.md` (FB), 3 shorts of about 65 s measured.

**1. Fewer, longer takes; about one hard cut per video.** 1 hard cut, 13 dissolves, average shot 4.2 s (3.4-5.0); camera travels between subjects instead of cutting. FB 2981-3011, 3051-3057.
- Change: a shot becomes a take of 2-3 beats; add `beat +N` to the shotlist. Cut only at location/time change or punchline.
- Conflict: STUDIO_RULES "1.5-3 s per shot". New: "One idea per camera target (1.5-3 s); a take chains 2-3 targets by camera travel; average shot 3.5-4.5 s."

**2. The camera is never still.** Moving over 10 %/s for 77 % of the time, drifting 97 %, a move every 2.2 s, holds about 0.4 s. FB 2991-3000, 3056.
- Change: build_scene.py adds a default creep (focal +2-4 %) when a shot has no push/dolly.
- Conflict: "no random drift". New: "Constant motivated creep-in is mandatory; sideways wander is banned."

**3. Move mix, landing on the word.** Push-in 53 %, pull-back 22 %, tilt 13 %, lateral 12 %; moves 0.6-1.3 s landing on the narration noun/verb. FB 2996-3017, 3054-3055.
- Change: grammar `push 1.0-1.4 land +N` (N from the Whisper word start); lint warns if push share is under 45 % or a move lands off a word.
- Conflict: none.

**4. Ease and blur.** Ramp about 0.3 s, velocity peak at 40 % of the move, longer settle; no linear moves; real motion blur on fast moves. FB 3002-3003, 3021-3022, 2417-2421.
- Change: one fixed bezier for push/dolly (peak 0.4); Eevee motion blur only on fast-move frames.
- Conflict: none; check blur cost on the MX250.

**5. 3-6 frame dissolves at location/time changes only.** About 13 per video. FB 2971-2972, 3007-3009.
- Change: token `x dissolve 4`; blend neighbouring shots with ffmpeg `xfade` at assembly, not in the scene.
- Conflict: Banned "everything fading". New: "No fade to black; a 3-6 frame cross-dissolve only at a location/time change, max 4 per episode."

**6. Hook: one contradiction sentence in the first 1.7-5 s.** Strange action by He/She, paradox, or conditional promise; no year, no "once upon a time". FB 2910-2916.
- Change: script.md gets `hook_type:` and a lint (hook under 5 s, no year); frame 1 shows the hero prop.
- Conflict: "The [object] That..." stays as one allowed type.

**7. Story arc and pace.** Looks stupid, laughed at, worse, he was right, laughers pay. Exact small numbers, threes, result first then reason; 3.3-3.8 words/s, longest pause 0.4 s, end 0.1-0.5 s after the last word. FB 2918-2934.
- Change: script template slots for the five beats plus one "three"; tail pad 3-15 frames in episode.json.
- Conflict: none (our 0.35 s pause fits); add the end-pad rule.

**8. Gate every render with code, then one still.** Hard gates: head cut by frame, camera inside geometry or under 0.5 m from a head, subject hidden 5+ frames, props sinking (v2 had 7,906 errors, v3 had 0). Fix order: composition, light, materials, atmosphere, finish. FB 3197-3218, 199-205, 2382-2390.
- Change: `scripts/check_frames.py` (bpy, start/mid/end per shot, plus the 220-1240 safe box) before any render.
- Conflict: none; extends the Mandatory Review Loop.

**9. Light is the biggest gap; measure it.** Reference vs ours: brightness 62 vs 78 /100, shadow area 23 % vs 8 %; fix the biggest column, remeasure. Only real lights glow. FB 3243-3263.
- Change: `scripts/measure_look.py` (luma, % shadow, saturation over 20 frames); targets about 60/100 and 20-25 % shadow; bloom threshold above non-emissive surfaces.
- Conflict: "characters never get 3D shading" stays; faces Emit near-white with 20 % scene tint. An optional soft chin gradient toward the key is the "Full" tier (FB 3265-3266).

**10. Character read and constant motion.** Heavy tapered brows carry expression; outline thick bottom-right (34 of 38 heads), 2-5 % of head width; small off-level mouth; resting 3/4 turn, never dead-front; something moves in about 90 % of frames. FB 3099-3125, 3144, 3164-3167, 2941-2943.
- Change: rig.json outline offset down-right and brow wedges; default look-at nearest partner; every acting.md shot needs an action.
- Conflict: "no idle bouncing". New: "No bounce loops; continuous low gaze/lean motion required."

## Lighting recipe (F07/F08)

The doc gives principles, not Blender numbers; (ours) marks my suggestions.
- **Key:** one sun/area key, front-side, about 40 degrees up, same direction every shot; warm white (ours: 4500-5500 K).
- **Fill:** cool soft sky fill so shadows read slightly blue (ours: about 4:1 key:fill). Never crush blacks.
- **Rim:** not specified; rescue table says add one for separation (FB 2397), (ours) weak and cool.
- **Shadows:** about 23 % of the frame, bottom of frame in shade, middle lit like a stage; hero prop brightest.
- **Sunsets:** deep orange and dark violet, not pastel pink.
- **DoF:** shallow focus for depth; keep our FSTOP table.
- **Grade:** mean about 62/100, darker mids, soft highlight roll-off, glow only on lamps/windows, saturated brick/wood; AgX plus a contrast bump (ours).
