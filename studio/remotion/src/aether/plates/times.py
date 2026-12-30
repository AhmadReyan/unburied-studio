"""The seven small pictures of s36 (timeline) -> public/aether/plates/times_low (from the 480 px previews) or, with `full`, public/aether/plates/times (from the finished clips in shots/).
Run from the episode folder: ../../.venv/Scripts/python.exe ../../remotion/src/aether/plates/times.py [full]. Then set TIMES in cards.tsx to "times"."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve(); STUDIO = HERE.parents[4]; PUB = STUDIO / "remotion/public/aether"; EP = STUDIO / "longform/lf05-ai-superintelligence-agy"; FULL = "full" in sys.argv
FF = json.loads((STUDIO.parent / "config.json").read_text(encoding="utf-8"))["ffmpeg_dir"] + "/ffmpeg"; OUT = PUB / "plates" / ("times" if FULL else "times_low"); OUT.mkdir(parents=True, exist_ok=True)
# year: source (clip id, frame of the clip) or a finished card still, middle of the crop (0..1), height of the crop (share of the picture)
P = {1994: (("s14c", 72), .50, .52, .98), 2013: ("s13_a", .492, .30, .60), 2016: (("s11b", 40), .47, .50, .95), 2024: (("s22b", 60), .42, .50, 1.), 2025: ("s25_b", .362, .46, .86), 2026: (("s28b", 60), .47, .48, .92), 2034: (("s07", 14), .55, .40, .80)}
for y, (src, cx, cy, h) in P.items():
    if isinstance(src, str): im = Image.open(EP / "review/cards" / f"{src}.jpg").convert("RGB")
    else:
        t = OUT / f"_{y}.png"; subprocess.run([FF, "-y", "-v", "error", "-i", str(PUB / ("shots" if FULL else "preview") / f"{src[0]}.mp4"), "-vf", f"select=eq(n\\,{src[1]})", "-frames:v", "1", str(t)], check=True); im = Image.open(t).convert("RGB"); im.load(); t.unlink()
    H = im.height * h; W = H * 3 / 4; x = min(max(cx * im.width - W / 2, 0), im.width - W); yy = min(max(cy * im.height - H / 2, 0), im.height - H); im = im.crop((int(x), int(yy), int(x + W), int(yy + H))).resize((480, 640), Image.Resampling.LANCZOS)
    if y == 2034: im = im.point(lambda v: int(max(0, v - 26) * .95))          # only the visor is left of it
    im.save(OUT / f"{y}.jpg", quality=93)
print(OUT)
