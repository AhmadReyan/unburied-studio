"""Decode any sound file to 48 kHz stereo; paths. Light on purpose: no import of the speech libraries."""
import json, subprocess; from pathlib import Path; import numpy as np
SR, FPS = 48000, 30; STUDIO = Path(__file__).resolve().parents[4]; SFX_DIR = STUDIO / "assets/sfx"
FFMPEG = Path(json.loads((STUDIO.parent / "config.json").read_text(encoding="utf-8"))["ffmpeg_dir"]) / "ffmpeg.exe"
def load_audio_stereo(p): return np.frombuffer(subprocess.check_output([str(FFMPEG), "-v", "error", "-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]), dtype=np.float32).astype(np.float64).reshape(-1, 2)
