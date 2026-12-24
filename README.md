<p align="center">
  <img src="examples/banner.jpg" alt="Unburied Studio Banner" width="100%" />
</p>

# Unburied Studio

**An open-source, code-driven animated documentary & short-form film studio for both `1920×1080` YouTube Long-Form Documentaries (10–15 min) and `1080×1920` (30 fps, <60s) true-story Reels & YouTube Shorts.**

Unburied Studio combines a **Remotion 3D-projected miniature-army & multi-canvas documentary engine** (live animated 3D maps, 200+ unit battles, cyan blueprint schematics, slammed verdict stamps, feather-quill character quotes, and theme-graded museum art), **Blender 5.3 (EEVEE)**, **Nano Banana character-consistent cel art**, **Depth Anything V2 (ONNX)** neural depth/normal maps, **HappyWan 1080p Image-to-Video (`fal.ai`)**, **multi-voice Edge-TTS / Kokoro-82M + Whisper timing**, and **faction-adaptive cinema orchestral audio + CC0/procedural physics SFX** — engineered to run cleanly even on a modest **2 GB VRAM laptop GPU** (NVIDIA MX250) and co-operated by **Claude Code** and **Google Antigravity**.

---

## Published Examples & Visual Showcase

### Long-Form YouTube Documentaries (`1920×1080`, 16:9, `$0` Local)

| Episode | Title | Pipeline | Status / Link | Metrics |
|---|---|---|---|---|
| **LF03 (v2)** | *They Sailed Warships Over a Hill: The Fall of Constantinople, 1453* | **Half real Blender 3D (105 shots: ships, walls, guns, crowds) + relief maps, portraits and quote cards in Remotion + 5 voices on one frame-locked timeline** | [YouTube](https://www.youtube.com/watch?v=RGWW_xO-GeI) (private until release) | `11:58`, `17.2 Mbps`, `-14.1 LUFS`, `$0` |
| **LF02 (v4)** | *How a 12-Year-Old Sultan Crushed the Last Great Crusade* (Varna, 1444) | **3D Miniature-Armies Remotion Engine + Multi-Canvas Overlays (Blueprints, Stamps, Quill Quotes, Telestrator) + 26 Museum Plates + 4 Character Voices + Faction-Adaptive Cinema BGM** | [YouTube](https://www.youtube.com/watch?v=7iXoB3SbkAo) | `13:16`, `9.77 Mbps`, `-14.1 LUFS`, `0.0–2.1%` drops, `$0` |
| **LF01 (v3)** | *The Olympic Marathon Where a Runner Was Given Rat Poison* (1904) | **4K Supersampled Ken Burns + 79 Smooth Camera Glides + Animated Stat Cards + Word-Locked Narration** | [YouTube](https://www.youtube.com/watch?v=rF1WAmafOu0) | `10:43`, `-14.1 LUFS`, `0.0%` drops, `$0` |

<p align="center">
  <img src="examples/lf03_constantinople_showcase.jpg" alt="LF03 Constantinople 1453: Blender 3D ships, walls, great gun, night assault, relief map and quote card" width="100%" />
</p>

<p align="center">
  <img src="examples/lf02_varna_showcase.jpg" alt="LF02 v4 Crusade of Varna animation showcase: stamps, cyan blueprints, quill-pen character quotes, telestrator overlays & 202-unit 3D battle" width="100%" />
</p>

<p align="center">
  <img src="examples/lf02_varna_contact.jpg" alt="LF02 v4 full 16-frame documentary contact sheet" width="100%" />
</p>

### Short-Form Vertical Reels & Shorts (`1080×1920`, 9:16, <60s)

| Episode | Title | Pipeline | Watch Live | Metrics |
|---|---|---|---|---|
| **Ep 06** | *The Baboon Who Ran a Railway Signal Box* | **Cel-Shorts v1** (Character sheets + 30 cel frames + locked pose swaps + 2.5D camera moves) | [Instagram Reel](https://www.instagram.com/reel/Dg-m6ItRkEy/) · [YouTube Short](https://www.youtube.com/shorts/XqNLBQhRj-o) | `52.3s`, `13.07 Mbps`, `MOTION_OK`, `-14.0 LUFS` |
| **Ep 05** | *The 2,000-Year-Old Concrete That Heals Itself* | **2.5D Neural Depth + Normal Relighting + Procedural Physics Audio** (`$0` local) | Contact sheet below | `58.4s`, `16.35 Mbps`, `0` drops, `MOTION_OK` |
| **Ep 04** | *The Watch That Proved Isaac Newton Wrong* | **Rich 2D Cutout Rigs + Chiaroscuro 3D Blender EEVEE Sets + Hero 3D Watch** | [Instagram Reel](https://www.instagram.com/reel/Dg09KlsNaZ0/) · [YouTube Short](https://www.youtube.com/shorts/ihmZ0i1hHfg) | `56.8s`, `14.02 Mbps`, `0` drops, `MOTION_OK` |
| **Ep 03** | *The Warship That Sank 20 Minutes Into Its First Voyage* | **Lofted 3D Galleon Hero Prop + Layered Cutout Rigs** | [Instagram Reel](https://www.instagram.com/reel/DgtcN2wB0xE/) · [YouTube Short](https://www.youtube.com/shorts/myIawxmNVZU) | `63.8s`, `10.10 Mbps`, `MOTION_OK` |

### 1. Cel-Shorts Pipeline — Episode 6 (*The Baboon Who Ran a Railway Signal Box*)
Character sheets (`jack_sheet.png`, `james_sheet.png`) anchor all 30 hand-painted cel frames across recurring cast, locations, and an opening/closing visual rhyme (`s01` ↔ `s23`):

<p align="center">
  <img src="examples/ep06_cel_storyboard.jpg" alt="Episode 6 full 32-frame cel storyboard" width="100%" />
</p>

**Locked `a → b` Pose Swaps (also HappyWan First+Last-Frame Ready):** Every `b` frame directly edits its `a` frame so backgrounds, lighting, and framing stay pixel-locked — reading as clean animation on cut or driving seamless **HappyWan** first-to-last-frame video interpolation:

<p align="center">
  <img src="examples/ep06_pose_swaps.jpg" alt="Episode 6 pose swap pairs" width="100%" />
</p>

### 2. Neural 2.5D Depth-Parallax + Normal Relighting — Episode 5 (*Roman Concrete*)
9:16 stylized keyframes → local **Depth Anything V2 Small ONNX** 16-bit depth + tangent-space normal maps → dynamic 3D EEVEE point-light relighting (`1.7 s/frame` on MX250) + pure-Python NumPy/SciPy word-locked physics SFX & procedural score:

<p align="center">
  <img src="examples/ep05_parallax_contact.jpg" alt="Episode 5 contact sheet" width="85%" />
</p>

### 3. Rich 2.5D Cutouts in 3D Blender Sets — Episode 4 (*Harrison's H4*) & Episode 3 (*Vasa*)
Flat illustrated 2D period character rigs (`rig_character.py --style rich`) staged inside chiaroscuro 3D Blender EEVEE sets with real lofted 3D hero props and motivated camera pans:

<p align="center">
  <img src="examples/ep04_25d_contact.jpg" alt="Episode 4 contact sheet" width="48%" />
  <img src="examples/ep03_vasa_contact.jpg" alt="Episode 3 contact sheet" width="48%" />
</p>

---

## Architecture & Production Pipelines

```mermaid
flowchart LR
    A["1. Script & Sources\n(script.md + sources.md)"] --> B["2. Voice & Word Timing\n(voiceover.py -> voice.wav + voice.json)"]
    B --> C{"3. Visual Pipeline"}
    C -->|"Cel-Shorts + HappyWan"| D1["Character Sheets + Cel Frames\n+ HappyWan 1080p I2V / 2.5D Camera"]
    C -->|"Neural 2.5D Parallax"| D2["Depth Anything V2 ONNX\n+ Normal-Mapped 3D Relighting"]
    C -->|"2.5D Cutout Studio"| D3["2D Cutout Rigs\n+ 3D Blender EEVEE Sets & Hero Props"]
    D1 --> E["4. Motion & Look Gates\n(motion_check.py + measure_look.py)"]
    D2 --> E
    D3 --> E
    E --> F["5. Remotion Compose & Mix\n(Safe-Zone Captions + SFX + -14 LUFS)"]
    F --> G["6. Phone & Safe-Zone Review\n(review_sheets.py -> publish)"]
```

| Pipeline | Core Builder | Best For | Cost |
|---|---|---|---|
| **Half-3D Long-Form (LF03)** | `studio/longform/lf03-constantinople-1453-claude/` (`blender/`, `render_3d.py`, `render_full.py`, `build_mix.py`) + `studio/remotion/src/constantinople/` | 10–15 min history films with real 3D ships, walls, guns and crowds ([skill](.claude/skills/blender-longform-3d/SKILL.md)) | `$0` local |
| **16:9 Long-Form Documentary (v4)** | `studio/remotion/src/varna/` + `build_varna_v4_audio.py` + `render_varna_full.py` | 10–15 min YouTube history/war documentaries: 3D miniature armies (zero placards), cyan blueprints, slammed stamps, feather-quill character quotes, museum plates & faction-adaptive orchestral BGM | `$0` local |
| **Cel-Shorts v1** | `studio/scripts/build_cel_scene.py` | Fast-cut painted cartoon true stories (1.5–2.2s shots, locked pose swaps) | `$0` local |
| **Cel-Shorts + HappyWan** | `studio/scripts/generate_happywan.py` | Smooth 1080p character & action animation via `fal.ai` (`alibaba/happy-wan/image-to-video`, `480p=$0.025/s`, `720p=$0.05/s`, `1080p=$0.10/s`) | `$1–$11`/ep |
| **2.5D Neural Depth + Relighting** | `studio/scripts/make_depth_maps.py` + `build_parallax_scene.py` | Atmospheric science/engineering stories with moving 3D lights + procedural physics audio | `$0` local |
| **2.5D Cutouts + 3D Sets** | `studio/scripts/rig_character.py` + `build_scene.py` | Multi-character dialogue scenes with real lofted 3D hero props | `$0` local |

---

## Automated Quality Gates (Zero "AI Slop")

Every cut must pass 6 automated gates before publishing (see [studio/docs/PRODUCTION_PLAYBOOK.md](studio/docs/PRODUCTION_PLAYBOOK.md) and [studio/STUDIO_RULES.md](studio/STUDIO_RULES.md)):

1. **Spec Gate (`review_sheets.py`)**: Exact `1080×1920`, `30/1 fps`, `H.264 yuv420p` limited-range `bt709`, `AAC 48 kHz stereo`, `+faststart`, `< 60.0 s`, `spec_issues []`.
2. **PNG & Video Motion Gate (`motion_check.py`)**: `0` duplicate pairs, `0` cut-stalls, `0` unintended freezes, `0` A-B-A flicker frames.
3. **Bitrate Gate**: `>= 8.0 Mbps` (encoded at `CRF 14`).
4. **Look Gate (`measure_look.py`)**: Balanced luminance (`30–60`), chiaroscuro shadow depth (`15–30%`), `< 1%` blown highlights.
5. **Audio Loudness Gate**: Normalized to `-14.0 LUFS` / `-1.5 dBTP`, narration clearly dominant on phone speakers.
6. **Human Phone & Safe-Zone Sheets**: `review/contact.png`, `review/phone.png` (360px preview), and `review/ig_safe.png` (Instagram Reels & YouTube Shorts UI overlay masks).

---

## Quickstart

### Prerequisites
- **Python 3.11+**
- **Blender 5.3+** (for EEVEE rendering, 2.5D camera moves, and depth-parallax relighting)
- **Node.js 20+** (for Remotion captions & compositing in `studio/remotion/`)
- **FFmpeg / FFprobe** (on `PATH`, or set `ffmpeg_dir` in `config.json`)

### 1. Setup
```powershell
git clone https://github.com/AhmadReyan/unburied-studio.git
cd unburied-studio

# Python virtual environment
python -m venv studio\.venv
studio\.venv\Scripts\pip install -r studio\requirements.txt

# Remotion compositor
cd studio\remotion
npm install
cd ..\..

# Local config & API keys (gitignored)
copy .env.example .env
copy config.example.json config.json
```

### 2. Optional: Enable HappyWan 1080p Video Generation (`fal.ai`)
Add your `fal.ai` key to `.env` (`$0.025/sec` native `1080p` via `alibaba/happy-wan/image-to-video`, supports both `start_image_url` and `end_image_url`):
```env
FAL_KEY=your_fal_api_key
FAL_HAPPYWAN_MODEL=alibaba/happy-wan/image-to-video
```

### 3. Produce an Episode
```powershell
# 1. Scaffold a new episode
studio\.venv\Scripts\python.exe studio\scripts\new_episode.py ep07-my-story "Title Here"

# 2. Generate voiceover + frame-exact Whisper word timestamps
studio\.venv\Scripts\python.exe studio\scripts\voiceover.py `
  --script studio\episodes\ep07-my-story\script.md `
  --engine edge --voice en-US-AndrewMultilingualNeural --rate="-8%" --edge-chunks pause `
  --out studio\episodes\ep07-my-story\audio\voice.wav `
  --captions-out studio\episodes\ep07-my-story\captions\voice.json

# 3. Depth + normal maps (for 2.5D parallax or cel-shorts camera moves)
studio\.venv\Scripts\python.exe studio\scripts\make_depth_maps.py studio\episodes\ep07-my-story --dir frames --pattern "s*.png"

# 4. Animate hero clips with HappyWan (optional; supports --dry-run and --clip 01)
studio\.venv\Scripts\python.exe studio\scripts\generate_happywan.py studio\episodes\ep07-my-story --dry-run

# 5. Compose Remotion captions + music/SFX + limited-range H.264 encode
studio\.venv\Scripts\python.exe studio\scripts\compose.py studio\episodes\ep07-my-story

# 6. Run automated gates & generate phone/safe-zone review sheets
studio\.venv\Scripts\python.exe studio\scripts\motion_check.py studio\episodes\ep07-my-story --video studio\episodes\ep07-my-story\out\episode.mp4
studio\.venv\Scripts\python.exe studio\scripts\review_sheets.py studio\episodes\ep07-my-story\out\episode.mp4
```

---

## Repository Layout

```text
unburied-studio/
├── README.md                        # Overview, visual showcase & quickstart
├── CLAUDE.md                        # Non-negotiable studio rules & paths
├── AGENTS.md                        # Multi-agent handoff protocol (Claude Code + Antigravity)
├── examples/                        # Web-optimized visual showcase panels
├── .claude/skills/                  # Agent workflow skills (incl. longform-documentary)
└── studio/
    ├── STUDIO_RULES.md              # Format, safe zones, pacing & fact integrity rules
    ├── docs/
    │   ├── PRODUCTION_PLAYBOOK.md   # Step-by-step method, gates & episode lessons log
    │   └── CEL_SHORTS_FORMAT.md     # Fast-cut cel-shorts + HappyWan format spec
    ├── scripts/                     # Voice, multi-voice BGM, depth/normal, Blender, HappyWan, gates, publish
    ├── sets/ & props/               # Procedural 3D Blender sets & lofted hero prop builders
    ├── remotion/                    # React/Remotion 1920x1080 documentary engine (src/varna/) & 1080x1920 Shorts compositor
    ├── longform/                    # 16:9 YouTube documentary episodes (LF01, LF02, LF03)
    └── episodes/                    # 9:16 Reels/Shorts episodes, scripts, verified sources & storyboards
```

---

## Multi-Agent Workflow
This studio is co-operated by **Claude Code** and **Google Antigravity** working in turns via shared playbooks ([AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md), [studio/docs/PRODUCTION_PLAYBOOK.md](studio/docs/PRODUCTION_PLAYBOOK.md)). Every lesson learned, gate threshold, and rejected experiment (such as UV frame-warping in Ep 6 v2) is logged so neither producer repeats the same mistake.

## License
Studio code and original documentation are MIT-licensed. Episode historical scripts cite primary sources in each episode's `sources.md`.
