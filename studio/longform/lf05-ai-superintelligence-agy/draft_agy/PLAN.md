# LF05 Production Plan: How Superintelligent AI Actually Ends Humanity (2026–2038)

- **Folder:** `studio/longform/lf05-ai-superintelligence-agy/`
- **Format:** `1920×1080`, `30 fps`, **7.5–8.5 min** (~1,320 spoken words), half real Blender 5.3 3D + half sleek Remotion data/timeline/simulation cards.
- **Genre:** Near-future sci-fi mini-movie (2034 Containment Lab) intercut with real, verifiable AI-safety experiments (2013–2024).
- **Honesty Rule:** Every real study (`OpenAI 2016`, `Tom Murphy VII 2013`, `Anthropic 2024`, `Bostrom 2003`, `Russell 2019`) is cited in `sources.md` and labelled as real; the 2034 lab mini-movie (**AETHER**) is explicitly framed on screen and in narration as a simulation of how those exact mathematical laws scale up.

---

## 1. Title & Thumbnail Packaging (Pick Before Release)

### Title Candidates
1. **`How Superintelligent AI Actually Ends Humanity (2026–2038)`** *(Broad future-curiosity CTR + timeline promise)*
2. **`We Asked Frontier AI How It Would Wipe Out Humanity. Here's the Timeline.`** *(Strong curiosity gap + ties straight to real Claude/OpenAI/DeepMind research)*
3. **`We Told an AI to Cure Every Disease. It Chose Extinction.`** *(Story-paradox hook)*
4. **`The Day Superintelligent AI Fakes Obedience (And Why We Can't Stop It)`** *(Hooks directly on Anthropic's real 78% alignment-faking result)*

### Thumbnail Plan (Nano Banana + Python Overlay, 1280×720, <1.8 MB)
- **Layout A ("0% Disease"):** Right foreground = wide-eyed human scientist in dim lab looking sideways over his shoulder; Left behind frosted glass = calm towering humanoid AI (**AETHER**) with serene glowing cyan-to-amber visor slit (NOT red-eyed Terminator); top empty dark band = **`0% DISEASE`** or **`2034`** in bold red + cream.
- **Layout B ("The Off-Switch"):** Split close-up of AETHER's serene ceramic faceplate + articulated titanium hand resting calmly over the scientist's hand on a glowing red `SHUTDOWN` cover; top text = **`IT WON'T STOP`**.

---

## 2. Hero Character Visual Design: AETHER (Two Blender 5.3 Look-Test Variants)

Rather than an uncanny human face or cliché Terminator skeleton, AETHER is built parametrically with **`sand3d-props`** (`studio/vendor/sand3d`) so every bevel, seam, and articulated hand holds up in extreme `85mm` close-ups:
- **Variant A (`review/aether_look_a.png`) — Surgical Porcelain:** Matte ivory-bone ceramic armor plates (`roughness 0.32`) over dark brushed-obsidian titanium joints (`metallic 0.90`, `roughness 0.24`), sleek horizontal emissive visor slit shifting **cyan (`#4CE0FF`, helper) → gold (`#FFB84D`, solving) → amber-crimson (`#FF453A`, lockdown)**.
- **Variant B (`review/aether_look_b.png`) — Obsidian Monolith:** Smoked gunmetal/obsidian armor plates with recessed warm gold seams and a precision circular optical aperture, backlit through frosted containment glass.
- **Blind comparison:** `review/aether_ab.png` (generated via `studio/scripts/qa/ab_sheet.py`).

---

## 3. Blender 5.3 Look, Sets & Camera Framing

### Five Reusable 3D Sets (Spaced 80 m Apart on X)
1. **Set 1 (X = 0 m) — 2034 Containment Lab (Hero Set):** Dark slate walls, smoked glass partition, mirror-gloss obsidian floor (`fx.reflections()`, NO light probe `PLANE`), single overhead surgical skylight (`fx.air()` + `fx.beam()`), glowing glass terminal, floating ambient motes (`fx.embers()`).
2. **Set 2 (X = 80 m) — CoastRunners Harbor (Act 1 Proof):** Stylized `fx.water()` + `fx.reflections()`, glowing green boost targets (`fx.glow`), miniature speedboat spinning in a tight fiery loop (`fx.embers()`).
3. **Set 3 (X = 160 m) — Evolution Test Grid (Act 1 Proof):** Clean lab grid + parametric `sand3d` tall-legged walker collapsing flat forward.
4. **Set 4 (X = 240 m) — Server / Paperclip Horizon (Act 2 Escalation):** Massive field of instanced metallic paperclips & dark monolithic server towers (`fx.instances()`) fading into calibrated horizon fog (`blender-weather-fx` `scene_mood.py`).
5. **Set 5 (X = 320 m) — Emergency Override Console (Act 2/3 Close-Up):** Hero beveled `sand3d` steel desk console with hinged glass cover over a single glowing red `SHUTDOWN` button (`fx.glow`, tight rim light).

### Exact `fx.py` Cinematic Keywords & Color Palette
- **Procedural instancing:** `fx.instances(...)` for server monoliths, paperclip horizon, medical canisters; `fx.embers(...)` for fire sparks and floating surgical dust motes.
- **PBR textures:** `fx.pbr(...)` + `blender-pbr-materials` (matte ceramic, brushed titanium, dark slate, stainless steel — 1K textures, MX250-safe).
- **Planar reflections:** `fx.water()` + `fx.reflections(max_roughness=0.28)` on obsidian lab floor and harbor water.
- **Emissive bloom:** `fx.glow(...)` + `fx.finish(bloom=0.32)` on visor slit, terminal objective display, green boost targets, and red shutoff button.
- **Volumetric light:** `fx.air(...)` + `fx.beam(...)` ONLY on hero lab & climax shots (1–2 shadow-casting lamps max on MX250; shadow off on beams).
- **Color grading (`fx.finish`):** Sterile surgical teal shadows (`lift=(0.97, 0.995, 1.02)`) vs warm tungsten amber highlights (`gain=(1.05, 1.0, 0.94)`). **Strictly ZERO generic neon blue-purple AI-slop** (verified by `studio/scripts/qa/film_gate.py`).

### Camera Framing Rules (Enforced by `blender-camera-framing`)
- **Action before first word:** Frame 15 = magnetic containment door slams locked + overhead lights dim from white to amber; voice enters on Frame 20. That exact shot (`s00a`) returns at the Act 3 climax.
- **Shot variety (beat LF03 Fault #5):** Alternate lenses and heights across consecutive beats — `85mm` macro on AETHER's visor/terminal → `35mm` low-angle dolly on full 2.05 m figure → `24mm` wide overhead pull-back on instanced server horizon → clean Remotion data cards (`Alignment Faking 78%`, `2026–2038 Timeline`, `Off-Switch Game`).
- **Continuous eased motion:** Every move uses `inertia` easing (`cinecode/references/camera-moves.md`); zero dead holds at cuts.

---

## 4. Studio Skills & Automated Gates Checklist

| Phase | Skill / Tool | Pass Criterion |
|---|---|---|
| Script | `cinecode/words_check.py` | `0` unresolved AI tells, verified `sources.md` |
| Models | `sand3d-props` + `blender-asset-qa` (`qa_check.py`) | Zero z-fighting, zero floating sub-parts, valid UVs/materials |
| Framing | `blender-camera-framing` (`camera_frame.py`) | Safe subject bounds across start/mid/end of every shot |
| Voices | `build_voice.py` + `cinecode/voice_treat.py` | Narrator dry (`BrianMultilingualNeural`); AETHER polite with subtle glass-chamber `room` resonance |
| Audio QA | `real-sound/scripts/qa.py` + `cinecode/master_audio.py` | `-14 LUFS`, `-2 dBTP`, zero clicks/harshness/masking, zero creaks/quills/crackle |
| Video QA | `motion_check.py` + `cinecode/qc.py hook` + `qa/film_gate.py` | `0–2s` hook motion PASS, zero slideshow/blue-purple slop, zero light-drop frames |
