# unburied-studio: Animated True-Story Reels & Shorts Studio

Clean standalone public studio repo (`https://github.com/AhmadReyan/unburied-studio`, local path `C:\Users\riyan\unburied-studio`; legacy private repo `C:\Users\riyan\qazi-reels` kept as backup). Produces original animated true stories from history and science for **Unburied** (`@qazikstan`).
**PUBLIC REPO WARNING:** Never commit `.env`, `config.json`, `youtube secrets/`, `youtube_token.json`, or any API keys.

## Where things are
- All studio work lives in `studio/`. Rules: `studio/STUDIO_RULES.md` (read it before any episode work).
- Python: always `studio\.venv\Scripts\python.exe` (kokoro-onnx, faster-whisper, pillow, soundfile, requests, onnxruntime, scipy).
- Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (Eevee, 1080x1920, 30 fps). Use `-b` for renders.
- uv/uvx: `C:\Users\riyan\AppData\Roaming\Python\Python311\Scripts\uvx.exe` (pip-installed, not on PATH).
- ffmpeg/ffprobe: path in `config.json` `ffmpeg_dir` (gitignored locally; see `config.example.json`).
- Remotion caption/mix composition: `studio/remotion/` (`npx remotion render src/index.ts Reel out.mp4 --props=props.json`).
- Episodes: `studio/episodes/<slug>/` with `script.md`, `sources.md`, `shotlist.md`, `acting.md`, `cues.md`, `caption.txt`, `episode.json`.
- Episode slugs end in the producer: `epNN-<topic>-claude` (Claude Code) or `epNN-<topic>-agy` (Antigravity); the same episode
  number may exist for both. `new_episode.py` adds `-claude` by default and writes `producer` into `episode.json`.
- Method and quality baseline: `studio/docs/PRODUCTION_PLAYBOOK.md` (gates, faults already fixed, episode baselines). Read it before starting an episode; update it when a new lesson is learned.
- **Half-3D long-form (quality floor for every new long-form, 2026-12-23)**: `studio/longform/lf03-constantinople-1453-claude` (v2, uploaded private: `https://www.youtube.com/watch?v=RGWW_xO-GeI`, 11:58, about half real Blender 3D). Reyan's best film so far; the next one has to beat it. Read `.claude/skills/blender-longform-3d/SKILL.md` first. **Sound: no creaks, no quill or pen scratching, no synthetic fire crackle.**
- **16:9 YouTube Long-Form Documentary Pipeline (Remotion-only method, LF02, 2026-12-21)**: `studio/longform/lf02-crusade-of-varna-agy` (**v4 uploaded private**: `https://www.youtube.com/watch?v=7iXoB3SbkAo`, `13:16`, `1920×1080`, `30 fps`, `$0` local). Uses modular Remotion 3D-projected miniature-army/galley maps (`studio/remotion/src/varna/` — **ZERO moving army placards**), multi-canvas retention switching (`MotionOverlays.tsx`: cyan Blueprint schematics, slammed ink rubber stamps, feather-quill character quotes, telestrator ovals, dual-tone contrast punchlines, letterbox bars), 26 theme-graded Nano Banana + Wikimedia museum plates (`fetch_and_style_varna_plates.py`), **4 distinct Edge-TTS character voices**, and **faction-adaptive CC-BY 4.0 orchestral BGM** (`studio/assets/music/` + real CC0 battle SFX in `build_varna_v4_audio.py`). See `.claude/skills/longform-documentary/SKILL.md` and `studio/docs/PRODUCTION_PLAYBOOK.md` §9.
- **Shorts & Reels — Cel-Shorts + HappyWan pipeline (2026-12-15)**: fast-cut hand-painted cel stills + locked pose swaps (`ep06-signalman-baboon-claude` **v1** proved the look; **v2 UV warps were rejected — do NOT use `cel_warp.py`**) upgraded with **`fal.ai` HappyWan** (`alibaba/happy-wan/image-to-video`, `480p=$0.025/s`, `720p=$0.05/s`, `1080p=$0.10/s`, `generate_happywan.py`, `FAL_KEY` in `.env`). Rules: `studio/docs/CEL_SHORTS_FORMAT.md`; still builder `studio/scripts/build_cel_scene.py`. For `$0` local cinematic Shorts, see `ep08-sunken-air-pocket-agy` (cel + Depth Anything V2 flashlight relighting).
- Reyan builds in this repo with both Claude Code and Google Antigravity. Before installing or creating anything, check whether it already exists.
- **YouTube Long-Form Uploader**: `studio/scripts/publish_longform_youtube.py <ep_dir> --privacy private` (uploads `final.file` from `episode.json`, else `out/episode.mp4`; 16:9 MP4, auto-compressed `<1.8 MB` thumbnail, `description.txt` chapters + CC-BY credits, and `captions.srt`).

## Format (non-negotiable, from STUDIO_RULES.md)
- 1080x1920, 30 fps, 50-59 s (never 60 s or more: Reyan, 2026-12-09), 130-150 spoken words. Render at exact size; never crop or upscale.
- Flat 2D cut-out characters (Emit shader planes, contact shadow, swap eyes/mouths) inside lit 3D Blender sets. Hero prop is always real 3D.
- One idea per camera target (1.5-3 s); a take chains 2-3 targets by camera travel (`cont`), average shot 3.5-4.5 s, at most ~13 hard cuts per episode. The camera is never still: every move is eased (peak speed at 40%) and lands on a narration word; static rows get an automatic creep, and the creep runs over the whole row (never a zero-speed frame at a cut or a landing). A move that ends on a hard cut may carry `thru` (exit still moving); a `land +N` hold in a dark set reads as a freeze, so dark travels run the whole row. 3-6 frame dissolves only at a change of place or time. Timing is written in frames.
- True stories only; every claim in `sources.md`. Hook on line 1, twist near second 40, last line pays off the hook.
- Captions: 1-2 words cut on Whisper word starts, inside the shared safe zone (Y 1130-1270, clear of both the Reels overlay and the Shorts title band). SFX only on physical events, keyed by frame.
- Review before Reyan sees anything: contact sheet -> list every problem with a timestamp -> fix the 3 worst with scoped
  WHERE / PROBLEM / CHANGE / KEEP edits -> re-render only those frames -> ffprobe spec gate.
- Every caption ends with a "Sources:" list and the line "Animated in 3D with an AI narrator."
- Copy the grammar of reference channels, never their stories, characters or designs.
- Hero prop readability: in every row that shows the hero prop, the whole object or one recognisable assembly (for a ship: full hull, whole stern, or bow) is in frame; no repeating texture (statues, planks, ports) over ~60% of the frame. Primitive-box props do not survive close-ups; loft them (see props/vasa_geom.py).
- Sets sit 80 m apart on X; no set object may be wider than 76 m (coplanar overlap z-fights and flickers). build_scene hides the other sets per shot; motion_check.py has a flicker gate that must pass on the PNGs before compose.

## Hardware
i7-10510U, NVIDIA MX250 2 GB, 16 GB RAM. Eevee samples 16-24, textures at 1K-2K, shadow pool 256.
Close browsers during renders (the low-memory reaper has killed ffmpeg before). Re-render frame ranges where possible.
Never publish a render made on twos (--step 2 is for previews only): motion must be 30 fps, 12+ samples, zero duplicated frames at cuts, final bitrate 8+ Mbps. Run the 10-second motion test and the visual critique before any full render.
