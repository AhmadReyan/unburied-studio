# LF05 Engagement & Craft Fix Brief for Claude Code

Target film: `studio/longform/lf05-ai-superintelligence-agy/out/episode.mp4` (`07:44`, `1920x1080`, 30 fps).
**What is ALREADY 10/10 (DO NOT re-render):** `s03b` cancel finger, `s08–s11` CoastRunners harbor & burning boat, `s14` Karl Sims tower fall, `s22b` warm orb in AETHER's hand, `s27–s28/s29b–c/s32` robot dog warehouse, `s33–s34` coffee cup & porcelain hand, `s38a–b` molecules & sunlit hospital, `s40c`/`s42` faceplate reflections, `s43` paperclip horizon, `s45b` signing macro, `s51` sleeping pods & red bike, `s59` final face.

Apply these prioritized surgical fixes (preserving the locked timeline so no full re-render is needed):

---

## P0 — Audio-Only Fixes (`build_mix.py`, <10 min, `-c:v copy` remux)
1. **Fix `duck()` dip-filler destroying BOTH dramatic silences (`build_mix.py` L355–358):**
   - `duck()` does not mask out `SILENCES`, so its dip-filler boosts the `-70 dBFS` noise floor by `+22 dB` into an audible `-47.8 dBFS` hiss shelf during `s13 PAUSED` (`01:29.7–01:30.6`) and `s49` after `"Alert cancelled."` (`06:14.2–06:15.4`).
   - **Fix:** Zero `d` inside `SILENCES` (±0.1s) so both silences drop cleanly to `-68 dBFS` dark room. Also delay `Pamgaea` re-entry in `s13` from `s13:again>-36` to `s13:again>-12` so music doesn't cut in mid-word on *"never"*.
2. **Fix `s49` Act 3 climax voice continuity (`06:12.2–06:15.4`):**
   - In `s04`, AETHER (Nella) says `"Alert cancelled."`. In `s49`, `speaker` was `None`, so David (narrator) whispers `"Alert cancelled."` at `-20.0 dBFS` (quietest line in the film).
   - **Fix:** Splice AETHER's existing standalone clip (`audio/eleven/aether.wav`, `0.0–0.98s`) into `s49` and lift `s04: +2.0 dB`, `s49: +2.2 dB`, `s56: +1.2 dB`, while lowering `s57:opens<` from `+3.0` to `+1.5 dB` (fixes `qa.py` `-9.3 LUFS` spike at `07:13.2`).
3. **De-harsh 4 character/narrator rows + kill 4 >14 kHz ElevenLabs micro-clicks:**
   - Apply `-3.5 dB` bell EQ @ `3200 Hz (Q=1.2)` + `-2.5 dBFS` soft vocal peak ceiling on `s04`, `s42`, `s47`, `s48`, `s56` (and `-2 dB` on `s45`) to remove the `+3.8` to `+6.4 dB` 2–5 kHz harshness spikes flagged by `qc.py sceneloud`.
   - Apply a 4th-order `15 kHz` low-pass on `voice` in memory to remove the 4 master clicks (`25.44s`, `207.98s`, `318.76s`, `354.14s`).
4. **Punctuate `78%` (`s21`, `02:47.6`) & fix 1 masked SFX + 4 sync slips:**
   - Add a `0.7s` `-6 dB` music tuck + soft `-16 dB` sub-thud on `s21:seventyeight<`.
   - Un-mask `s44_tide` (`-11` → `-6 dB`, `hi=1000 Hz`) and `s41_turn` (`-15` → `-11 dB`).
   - Tighten SFX sync: `s57_bolts` (`+100 ms`), `s14_thud` (`-70 ms`), `s14_bounce` (`-75 ms`), `s44_wall` (`-90 ms`).
   - Carve `-2.5 dB` bell @ `1100 Hz` on `Numinous Shine` (`s37–s39`, `s52`) and smooth the `s55` `Perspectives` (`-6.3 dB`) & `s33` `Clean Soul` (`-5.9 dB`) crossfade dips.

---

## P0 — Remotion Card Layout, Accuracy & Hook Fixes (No 3D Re-Render)
5. **Fix 3 literal broken/cropped cards:**
   - **`s31` (`04:10`):** Giant amber **`52`** is **cropped off the top edge** of the 1080p frame — increase top safe margin so it sits fully inside frame.
   - **End Screen (`07:30–07:44`):** Header is **horizontally clipped** (reads `RUE STORIES` instead of `MORE TRUE STORIES` / `TRUE STORIES`) and sits static for `14.6s` (killing AVD tail & triggering `qc.py repeats`). Fix text centering/width and trim end-screen tail to **~5–6s** with subtle background motion.
   - **`s26` (`03:30`):** Brighten the nearly invisible dark-grey **`97%`** numeral and give clean padding between `UP TO` and the bottom citation.
6. **Fix `s06` Hook Cliff (`00:24.2–00:38.7`, 14.5s — #1 Retention Risk!):**
   - `s06` is the longest cut-free stretch in the film (`14.42s`) with a `2.08s` dead still at `00:26.83` right inside YouTube's 30-second hook window.
   - **Inverted color bug at `00:36–00:38`:** When *"most of the models let the man die"* hits, 7 heads turn DARK while 3 stay bright cyan (visually making it look like *3* models did it!). Flip it so the majority heads ignite **bright warning red/amber**.
   - Break `s06` into 3 kinetic visual beats (~4–5s each: prompt/email highlight → rapid 10-model sequential reveal → red-amber majority punch-in) and add subtle sub-label `CONTRIVED SIMULATION · GOAL CONFLICT + SHUTDOWN THREAT`. Also remove the misleading `FICTION` corner tag on `s07` (`00:39–00:45`).
7. **Fix `s21` (`02:45`) `14%` vs `12% → 78%` label mismatch:**
   - Narration says `14%` (compliance) then `78%` (reasoning), while the card animates `12 to 78`. Label the card explicitly **`ALIGNMENT-FAKING REASONING: 12% → 78%`** (and add `MODEL: GROK 4` subtly on `s31`).
8. **Add subtle lit atmosphere to dark Remotion cards:**
   - Currently `48.7%` of frames are flat black void (triggering `qc.py repeats` at `02:07`, `03:26`, `06:44`). Give Remotion cards a subtle radial lab-grid glow / faint glass texture so they feel embedded in the 3D world rather than PowerPoint blackouts.

---

## P1 — Surgical 3D Re-Renders (~8 Sub-Shots Only, ~55s Total)
9. **`s29a` (`03:48.90–03:50.93`, 61 frames — Literal Mesh Clip!):**
   - `build_dog.py` (`person()`) + `shots_dog.py`: Human wrist pokes straight through the dark grey sweater cuff. Expand cuff radius `+5 mm` (or pull back `1.5 cm`), relax thumb `-8°`, tighten lens (`72mm`, `f/2.8`).
10. **`s02b` (`00:08.23–00:11.97`, Hook Reflection — Peak Drop-Off Window!):**
    - `shots_lab.py` (`portrait_plate()`, `portrait_film()`): Vance's wide `:O` clay face looks pasted onto AETHER's chin like a matte decal. Upgrade `portrait_film()` to match `s42`'s curved dark-mirror Fresnel glare + vertical red/amber alarm strips, tone down Vance's mouth gape, and light him with moody red rim contrast instead of flat grey fill.
11. **`build_vance.py` + `s01` (`00:00–00:04.50`), `s45a`, `s47`, `s48` (Vance Close-Up Polish):**
    - Add `Subsurface Weight = 0.28`, cut skin bump 50%, apply subtle `fx.pbr()` cloth weave to lab coat, thin collar bevel 35%, cap `shout`/`fear` jaw opening 30%.
    - `s01`: drop front fill 35% and clamp the ugly orange specular hotspot on Vance's right fist; add faint glass reflection glaze.
    - `s45a`: switch flat warm key to cool monitor uplight + half-shadow chiaroscuro.
    - `s47`: move the vertical gold wall light line off Vance's right eye and include AETHER's reflected shoulders so it doesn't float like a blurry egg.
    - `s48`: drop aperture to `f/1.8` focused strictly on the glass plane / AETHER's fingers so Vance's foreground ear melts into bokeh.
12. **`s16a–b` (`01:58.50–02:07.40`, One-Way Mirror):**
    - `shots_aether.py`: Add dim emissive screen glow (`fx.glow`) on the researchers' tablets so the left researcher's face isn't pitch-black with glowing white eyeballs, add a faint diagonal reflection glass plane + brushed steel rail so the one-way mirror reads clearly, and shallow DoF (`f/2.2`) on AETHER.
13. **Optional P2 Polish (if time permits):** Slide gold cuff `1.5 cm` down to hide wrist seam in `s52b` (King Midas); replace 3-sphere plastic tree in `s44` (cottage + paperclips); slim down the thick squiggly glass lines in `s18`.

---

## Packaging & Upload Strategy
- **Thumbnails:** Use Antigravity's photorealistic Nano Banana thumbnails in `thumbnail_agy/` (`thumb_b.png` / `thumb_b_alt.png` + `thumb_c.png` + `thumb_a.png`) for YouTube Test & Compare instead of the 3D Blender stills.
- **3-Way Title A/B Test:**
  1. `They Tested If AI Would Let a Man Die. Most Did.`
  2. `He Tried to Turn the AI Off. It Cancelled His Rescue.` *(yellow-icon safe)*
  3. `The Terrifying Reason AI Refuses to Be Turned Off`
- **Metadata:** Add entity tags (`anthropic`, `ai alignment`, `palisade research`, `claude`, `grok 4`, `instrumental convergence`), verify ElevenLabs commercial plan before making public, and post a debate-trigger Pinned Comment right at launch.
