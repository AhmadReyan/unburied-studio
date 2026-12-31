"""Contact strip of a low preview with film frame numbers. strip.py <out.png> <sub-shot> <first film frame> <from> <to> <step> [more groups of 5]"""
import sys, subprocess, io; from pathlib import Path; from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts")); from build_varna_v4_audio import FFMPEG
EP = Path(__file__).resolve().parents[2]; W, H, C = 320, 180, 6; rows = []; a = sys.argv[2:]
for k in range(0, len(a), 5):
    s, f0, x, y, st = a[k], *map(int, a[k + 1:k + 5]); raw = subprocess.run([str(FFMPEG), "-v", "error", "-i", str(EP / f"out/low/{s}.mp4"), "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout; n = len(raw) // (W * H * 3)
    fs = list(range(x, y + 1, st)); im = Image.new("RGB", (C * W, -(-len(fs) // C) * H)); d = ImageDraw.Draw(im)
    for i, f in enumerate(fs):
        j = min(n - 1, max(0, (f - f0) // 2)); p = Image.frombytes("RGB", (W, H), raw[j * W * H * 3:(j + 1) * W * H * 3]); im.paste(p, (i % C * W, i // C * H)); d.rectangle((i % C * W, i // C * H, i % C * W + 90, i // C * H + 12), fill=(0, 0, 0)); d.text((i % C * W + 2, i // C * H), f"{s} {f}", fill=(255, 255, 0))
    print(s, "preview frames", n); rows.append(im)
o = Image.new("RGB", (C * W, sum(r.height for r in rows))); y = 0
for r in rows: o.paste(r, (0, y)); y += r.height
o.save(sys.argv[1])
