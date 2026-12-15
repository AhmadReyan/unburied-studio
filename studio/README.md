# 2.5D Instagram Reels Studio (`@qazikstan`)

Local production pipeline for high-craft `1080x1920` 30 fps 2.5D animated Reels (flat 2D cartoon characters inside cinematically lit 3D Blender EEVEE Next sets, Kokoro-82M storytelling voiceover, Whisper word-timed Remotion captions, and multi-pass critic review).

See [STUDIO_RULES.md](STUDIO_RULES.md) for the non-negotiable quality constitution and
[docs/PRODUCTION_PLAYBOOK.md](docs/PRODUCTION_PLAYBOOK.md) for the production method and the current quality baseline (ep03-vasa-claude v3).

## Toolchain Installed
- **3D Engine**: Blender 5.3.0 (`EEVEE Next`, optimized for NVIDIA MX250 2 GB VRAM)
- **Voiceover**: Local `kokoro-onnx` (Kokoro-82M v1.0, Apache 2.0) with custom blended voices (`narrator`, `storyteller_us`, `historian_uk`, `storyteller_f`) + FFmpeg studio vocal chain (`-16 LUFS`)
- **Word Timestamps**: `faster-whisper` (CTranslate2 INT8 on CPU -> 30 fps frame-exact word JSON)
- **Compositor & Captions**: Remotion 4 (`studio/remotion/`) with Instagram Safe-Zone captions (`Y = 1280..1390`)
- **Publishing**: `studio/scripts/publish_reel.py` reuses the existing `@qazikstan` Graph API credentials in `../.env` **without refreshing the token**.

## Common Commands
```powershell
# 1. Generate voiceover + Whisper word-level JSON
studio\.venv\Scripts\python.exe studio\scripts\voiceover.py `
  --script studio\episodes\ep01\script.md `
  --voice narrator `
  --out studio\episodes\ep01\audio\voice.wav `
  --captions-out studio\episodes\ep01\captions\voice.json

# 2. Generate contact sheet (1fps), phone test (360px), IG safe-zone sheet + ffprobe gate
studio\.venv\Scripts\python.exe studio\scripts\review_sheets.py studio\episodes\ep01\out\episode.mp4

# 3. Dry-run publish to @qazikstan (validates specs without uploading)
studio\.venv\Scripts\python.exe studio\scripts\publish_reel.py studio\episodes\ep01\out\episode.mp4 --caption-file studio\episodes\ep01\caption.txt --dry-run

# 4. Publish live to @qazikstan (uses existing token as-is)
studio\.venv\Scripts\python.exe studio\scripts\publish_reel.py studio\episodes\ep01\out\episode.mp4 --caption-file studio\episodes\ep01\caption.txt
```
