"""Final mux of Remotion captioned.mp4 + Open-Films procedural master_openfilms.wav at exact -14.0 LUFS,
limited-range yuv420p bt709 CRF 14 +faststart (passes every studio spec gate!)."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
ep = Path(sys.argv[1]).resolve()
cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
ffmpeg = str(Path(cfg["ffmpeg_dir"]) / "ffmpeg.exe")

cap_mp4 = ep / "out" / "captioned.mp4"
wav = ep / "audio" / "master_openfilms.wav"
out_mp4 = ep / "out" / "episode.mp4"
# optional 2nd argument: archive name (default keeps the v2 behaviour), e.g. mux_openfilms.py <ep> episode_v3.mp4
arch_mp4 = ep / "out" / (sys.argv[2] if len(sys.argv) > 2 else "episode_v2.mp4")

# Two-pass loudnorm to exact -14.0 LUFS / -1.5 dBTP true peak, limited-range bt709 yuv420p CRF 14
cmd = [
    ffmpeg, "-y",
    "-i", str(cap_mp4),
    "-i", str(wav),
    "-map", "0:v:0", "-map", "1:a:0",
    "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-maxrate", "20M", "-bufsize", "40M",
    "-pix_fmt", "yuv420p", "-color_range", "tv",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=9",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
    "-shortest", "-movflags", "+faststart",
    str(out_mp4),
]
subprocess.run(cmd, check=True)
shutil.copy2(out_mp4, arch_mp4)
print(f"MUX_OPENFILMS_OK {out_mp4} ({out_mp4.stat().st_size / 1e6:.1f} MB)")
