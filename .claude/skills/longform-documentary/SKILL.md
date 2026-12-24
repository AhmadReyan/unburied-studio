---
name: longform-documentary
description: Produce a 10-15 minute 16:9 (1920x1080, 30 fps) Unburied YouTube history/war documentary using code-animated 3D isometric miniature armies, multi-canvas visual retention switching (blueprints, slammed stamps, quill quotes, telestrator ovals), theme-graded museum & Nano Banana plates, distinct multi-voice character quotes, and faction-adaptive cinema orchestral BGM + CC0 battle SFX at $0 API cost.
---

# Unburied 16:9 Long-Form Documentary Skill (LF02 v4 Method)

> **LF03 is the newer quality floor.** For a film with real Blender 3D, start from `.claude/skills/blender-longform-3d/SKILL.md`; where the two differ, that file wins.
> Sound rule for both: no creaks, no quill or pen scratching (quill cards are silent), no synthetic fire crackle.

Use this procedure whenever producing a 10–15 minute 16:9 YouTube documentary in `studio/longform/lfNN-<topic>-<producer>/`.

## 1. Historical Fact Verification & Script Structure
- Verify every date, number, commander, place, and quote against primary/academic sources and log them in `sources.md`.
- Structure `script.md` into **7 chapters** (~1,650–2,000 words -> ~11–13 minutes):
  - **Ch 1 (Hook)**: Open on the single most vivid true image/fact in sentence 1; preview the 3 turning-point mistakes.
  - **Ch 2–5 (Escalation)**: Chronological buildup with clear geographic and political stakes.
  - **Ch 6 (Climax)**: Multi-phase animated tactical turning point.
  - **Ch 7 (Aftermath + 16s End Screen)**: Centuries-scale impact transitioning cleanly into a 16-second `UNBURIED` YouTube End Screen.
- Never use silent black chapter cards; use lower-third `PART 2 OF 7` slide-up banners over live animated scenes.

## 2. Multi-Voice Narration + Faction-Adaptive Cinema BGM + Real CC0 Battle SFX
Reference implementation: `studio/scripts/build_varna_v4_audio.py`.
- **Main Narrator**: `en-US-BrianMultilingualNeural` (`rate="+2%"`), cached per paragraph in `audio/_chunks/`, with phonetic pronunciation overrides for foreign names.
- **Distinct Character Voices for Key Quotes (3–5 per episode)**:
  - Assign distinct Edge-TTS voices with subtle L2-normalized stone-hall/cathedral reverb (`en-US-RogerNeural`, `en-GB-OliverNeural`, `en-US-ChristopherNeural`, `en-IE-ConnorNeural`).
  - Record exact `quote_events` (`speaker_key`, `speaker`, `role`, `text`, `start_frame`, `end_frame`) in `audio/timeline.json` to drive synchronized `QuillQuoteCard` overlays.
- **Faction-Adaptive Cinema Orchestral BGM**:
  - Crossfade real CC-BY 4.0 orchestral tracks from `studio/assets/music/` (equal-power 2.4 s fades, RMS-normalized) based on faction POV:
    - Eastern / Ottoman / Imperial: `Echoes of Time.mp3`, `Curse of the Scarab.mp3`, `Desert City.mp3`, `Ancient Rite.mp3` + procedural *davul* war-drum pulse.
    - European / Crusader / Medieval: `Crusade.mp3`, `Intrepid.mp3`, `Ossuary 6 - Air.mp3`, `The Descent.mp3`, `Clash Defiant.mp3`, `Volatile Reaction.mp3`.
  - Always include the Kevin MacLeod CC-BY 4.0 credit block in `description.txt`.
- **Battle & Narrative SFX**:
  - Layer real CC0 recorded samples from `studio/assets/sfx/` (`cc0_sfx_100/metal_*.ogg`, `cc0_sfx_100_v2/sfx100v2_wood_hit_*.ogg`, `kenney_rpg/handleCoins*.ogg`) + procedural war horns, galloping hoofbeats, arrow volley storms, wind, and impact booms.
- **Audio Clarity Gate**:
  - Carve a `1.6–3.4 kHz` vocal presence pocket on the music/SFX bed, L2-normalize all reverb tails, and verify `min_speech_SNR >= +11.0 dB` across active-speech windows.
  - Final master muxed with `loudnorm=I=-14.0:TP=-1.5:LRA=9`, AAC 192k 48 kHz.

## 3. Historical Visuals: Bespoke Plates + Public-Domain Museum Art
Reference implementation: `studio/scripts/fetch_and_style_varna_plates.py`.
- Aim for **20–26 cohesive plates** saved into `studio/remotion/public/<slug>/` covering every key person, place, and battle moment.
- Combine bespoke Nano Banana 16:9 paintings (when quota allows) with public-domain museum art from Wikipedia (`prop=pageimages|images`) and Wikimedia Commons (`imageinfo`) fetched via Windows **`curl.exe`** (OS SChannel TLS).
- **Mandatory Visual QC**: Build a contact sheet (`review/plates_sheet.png`) and inspect every tile via `read_file` to reject modern ships, tourists, clipped heads, or low-res schematics.
- **Unified Documentary Theme Grading**: Grade every external plate with a warm parchment-gold oil-canvas LUT, subtle woven canvas texture, radial dark vignette, and clean framing (`1920×1080` for landscapes, `780×960` top-weighted `centering=(0.5, 0.25)` for portraits).

## 4. Multi-Canvas Remotion Animation Engine (Zero Moving Placards!)
Reference modules: `studio/remotion/src/varna/` (`primitives.ts`, `DocumentaryCutaways.tsx`, `MotionOverlays.tsx`, `Chapters1to4.tsx`, `Chapters5to7.tsx`, `VarnaFullDoc.tsx`).
- **Rule #1 — Zero Moving Placards**: Always animate real miniature soldier/cavalry/infantry/wagon columns (`drawArmyColumn`, `drawMiniSoldier`) and rowing galleys (`drawGalley`) with curved tapered arrows (`drawTacticalArrow` + glowing leading waypoint pin), conquest shading, clash sparks, 3D arrow volleys, and units visibly routing off-screen.
- **Rule #2 — Multi-Canvas Retention Rotation** (every 8–18 s switch modes):
  1. `FullPlateCutaway`: 16:9 museum painting with smooth Ken Burns pan/zoom, 2.5D foreground parallax sparks, crisp 8-frame momentum cuts, and animated gold chalk underline.
  2. `PortraitSpotlightCutaway`: Ornate gold-framed portrait (alternating left/right) + staggered historical bullet dossier.
  3. **Live Environmental 3D Maps** (`drawBalkansMap3D(..., f)`): Bathymetric coastal halos, nautical gridlines, compass rose, animated flowing river currents, shimmering ocean wave glints, swaying 3D forests, and drifting cloud shadows.
  4. `BlueprintSchematic`: Dark-navy glowing cyan `strokeDashoffset` technical diagrams (`FIG. 1..3`) with header at `y >= 176` clear of top-left `CornerBadge`.
  5. `SlamStamp`: Tilted distressed ink rubber stamps with spring overshoot (`2.35 → 1.0`) for verdicts/twists.
  6. `QuillQuoteCard`: Synchronized framed portrait + animated feather quill word-by-word reveal whenever a character voice speaks.
  7. `TelestratorOval`, `DualTonePunchline` (white setup / crimson twist), and `LetterboxBars` on climaxes.
- **Remotion Canvas Rules**:
  - Always draw `<canvas>` in **`useLayoutEffect`** (never `useEffect`).
  - Normalized progress helper `prog(f, a, b)` MUST clamp denominator with `Math.max(1e-6, b - a)` (never `1`).

## 5. Smoke Test, Chunked Render, Gates & Private YouTube Publish
1. **Visual Smoke Sheet First**: Render 8–12 still frames covering every chapter, blueprint, quote card, and battle phase (`--smoke`), and inspect via `read_file` BEFORE launching a full render.
2. **Resumable Chunked Render**: Run `studio/scripts/render_varna_full.py --chunks 4 --concurrency 3` (asserts exact `ffprobe` packet count per chunk, concatenates via Python, converts Chrome `pc` -> broadcast `tv` BT.709 `yuv420p`, muxes `-14.0 LUFS` audio, generates 16-tile `review/contact_16x9.png`).
3. **High-CTR Thumbnail**: Generate 2× supersampled `2560×1440 -> 1280×720` bold 2–4 word thumbnail (`thumbnail.png`, `< 1.8 MB`) and inspect visually.
4. **Final Gates**: Verify `ffprobe` (`1920×1080`, `30 fps`, `yuv420p`, `tv`, `bt709`, `aud_dur <= vid_dur`), `ebur128` (`-14.0 LUFS`), 3×60 s `mpdecimate` (`< 3%` drops), and visually inspect `contact_16x9.png`. Clean up temporary `_chunks/` files.
5. **Upload Only When Approved**: `studio/scripts/publish_longform_youtube.py <ep_dir> --privacy private` (uploads video, thumbnail, chapters/credits description, and English `captions.srt`, and records links in `episode.json`).
