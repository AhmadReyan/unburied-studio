# 2.5D Instagram Reels Studio — House Rules (`@qazikstan`)

## Format (Instagram Reels Optimized)
- **Canvas**: `1080x1920`, `30 fps`, `50-59 seconds`, never 60 or more (`130-150 words`). Render at exact size—never crop or upscale.
- **2.5D Signature**: Flat 2D cartoon characters (thick dark outline, dot eyes, flat solid fills, **Emit/Shadeless** material, floor contact shadow) inside **cinematically lit 3D Blender sets**. Characters NEVER receive 3D shading.
- **Hero Props**: The central object of every episode is ALWAYS a real beveled, worn **3D prop** in Blender—never a flat 2D drawing.
- **Pacing**: A new shot on every new idea in the script (**1.5–3.0 seconds** per shot). Reuse **3–5 sets** per episode.
- **Camera**: Slow purposeful push-in, pull-back, or dolly motivated by the beat. No random drift, no constant orbit.
- **Seamless Loop**: Final sentence resolves the opening hook and flows cleanly back into frame 1.

## Instagram Safe Zones (1080x1920)
- **Top danger zone**: `Y = 0..180` (Reels header)
- **Bottom danger zone**: `Y = 1570..1920` (username, caption, audio pill)
- **Right danger zone**: `X = 930..1080` (like, comment, share, save buttons)
- **Safe action box**: `X = 80..900`, `Y = 220..1240` (all character faces & hero props)
- **Captions box**: Centered horizontally (`X = 120..900`), **`Y = 1280..1390`**, 1–2 words at a time, bold white with dark outline/shadow, cut strictly on Whisper word timestamps, pop animation ONLY on stressed words.

## Story & Fact Integrity
- **True stories only**: Verifiable global history & science objects (`"The [object] That [surprising thing]"` / `"Why [thing] Always [does X]"`).
- Every factual claim, date, and number in `script.md` MUST have a verifiable source URL in `sources.md`.
- **Structure**:
  - `0-3s`: Hook line makes an irresistible promise + visual hook on frame 1 (no logo intro).
  - `3-38s`: Setup & mystery, building curiosity every 2 seconds.
  - `~38-48s`: Twist / mechanical or scientific reveal (hero 3D prop close-up).
  - `48-65s`: Payoff answering the hook ("a fact they immediately DM to a friend").

## Look & Hardware Rules (NVIDIA MX250 2 GB VRAM)
- **Render Engine**: **Blender EEVEE Next** (raytracing enabled, soft shadows, AgX color management, subtle compositor bloom/vignette, DOF focused on character/prop plane). Keep Poly Haven CC0 textures at `1K-2K` to stay comfortably under 2 GB VRAM.
- **Lighting**: One motivated key light (window, torch, skylight) + warm practicals (candles, lanterns, museum spots) + subtle Poly Haven HDRI fill. No sterile 3-point studio lighting.
- **Materials**: Imperfections, bevels, subtle roughness/wear variation. Nothing plasticky or perfectly clean.
- **Hero prop readability**: a lofted, recognisable model (never primitive boxes); every row that shows it keeps the whole object or one recognisable assembly in frame; no repeating texture over ~60% of the frame.
- **Set layout**: sets sit 80 m apart on X; no set object wider than 76 m (coplanar overlap z-fights into a flickering rectangle). build_scene hides the other sets per shot; `motion_check.py` (duplicates, cut stalls, flicker) must pass on the PNGs before compose.
- **Acting**: Write an acting line per shot (`thought`, `anticipation`, `action`, `hold`). Eyes react 3–4 frames before body moves. No idle bouncing. Swap mouths only on stressed syllables/beats.

## Audio Rules
- **Narrator**: Local open-source **Kokoro-82M (`kokoro-onnx`)** blended storytelling voice processed through our studio voice chain (`-16 LUFS` stem), with intentional beat pauses (`[pause=0.35]`).
- **Sound Design**: Voice always clearly dominant on phone speakers. Physical SFX ONLY when something physical happens, waveform transient aligned to the exact impact frame. Music sits softly underneath, drops out briefly on big twists, and resolves cleanly on the final frame. Final mix normalized to `-14 LUFS`.

## Banned ("AI Slop" List)
- Centered title card on a gradient.
- Corner watermarks, timecodes, fake film borders.
- Everything fading in/out.
- A whoosh sound on every cut (max 2 per episode).
- Any claim or date on screen not backed by `sources.md`.
- Copying another channel's character designs, scripts, or shot-for-shot compositions.

## Producers & Baseline
- Episode folders end in `-claude` (Claude Code) or `-agy` (Google Antigravity); the number may repeat for the same story. `episode.json` carries `producer`.
- `docs/PRODUCTION_PLAYBOOK.md` is the method and the quality floor (ep03-vasa-claude v3). Both producers run the same gates and sheets; the better cut is published, the other is kept for comparison.

## Mandatory Review Loop (Before Publishing)
1. Approve Blender `look` sheets after `BLOCK`, `LIGHT`, and `DRESS`, plus 6-angle turntable of hero 3D prop.
2. Generate `review/contact.png` (1 fps), `review/phone.png` (360px wide), and `review/ig_safe.png` (with IG UI masks).
3. Critique ruthlessly as an animation director (not author): contact shadows, flat 2D vs 3D separation, >3s static shots, phone caption legibility, IG safe-zone collisions, fact check.
4. Fix the **3 worst problems** using scoped 4-field edits (`WHERE` / `PROBLEM` / `CHANGE` / `KEEP`), re-rendering ONLY affected frame ranges. Repeat until clean.
5. Verify `ffprobe` spec gate (`1080x1920`, `30/1 fps`, H.264 `yuv420p`, AAC `48kHz`, `+faststart`) before uploading to `@qazikstan`.
