"""Framing sheet: start+1, middle and end-1 frame of every shot at 25 % res, tiled 3 per row.

  framing_sheet.py <episode_dir> [--samples 8] [--out review/framing_sheet.png]

One Blender launch renders all stills into <episode>/review/framing_frames/, then PIL tiles them with the row id and
frame number stamped. Output is split into framing_sheet.png, _2.png, _3.png when taller than 8000 px.
"""
from __future__ import annotations
import argparse, json, subprocess, sys, time
from pathlib import Path

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

INNER = r'''
import bpy, sys, json
a = sys.argv[sys.argv.index("--") + 1:]
frames = json.loads(a[0]); outdir = a[1]; samples = int(a[2])
sc = bpy.context.scene
sc.render.resolution_percentage = 25
sc.eevee.taa_render_samples = samples
sc.eevee.use_raytracing = False
sc.render.image_settings.file_format = "PNG"
import os
for f in frames:
    if os.path.exists(f"{outdir}/f_{f:05d}.png"):
        continue
    sc.frame_set(f)
    sc.render.filepath = f"{outdir}/f_{f:05d}.png"
    bpy.ops.render.render(write_still=True)
print("STILLS_DONE")
'''

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--blend")
    ap.add_argument("--out", default="review/framing_sheet.png")
    args = ap.parse_args()
    from PIL import Image, ImageDraw, ImageFont
    ep = Path(args.episode).resolve()
    data = json.loads((ep / "shots.json").read_text(encoding="utf-8"))
    blend = Path(args.blend) if args.blend else ep / "out" / "episode.blend"
    fdir = ep / "review" / "framing_frames"
    fdir.mkdir(parents=True, exist_ok=True)
    picks = []
    for s in data["shots"]:
        a, b = int(s["start_frame"]) + 1, int(s["end_frame"])
        picks.append((s["id"], [a + 1, (a + b) // 2, b - 1]))
    allf = sorted({f for _, fs in picks for f in fs})
    script = ep / "out" / "_stills.py"
    script.write_text(INNER, encoding="utf-8")
    t = time.time()
    r = subprocess.run([BLENDER, "-b", str(blend), "--python", str(script), "--", json.dumps(allf), str(fdir).replace("\\", "/"), str(args.samples)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(f"{len(allf)} stills in {time.time()-t:.0f}s rc={r.returncode}")
    if r.returncode or "STILLS_DONE" not in r.stdout:
        print(r.stdout[-2000:], r.stderr[-1500:]); return 1
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    ims = {f: Image.open(fdir / f"f_{f:05d}.png").convert("RGB") for f in allf}
    w, h = next(iter(ims.values())).size
    rows = []
    for sid, fs in picks:
        row = Image.new("RGB", (w * 3 + 8, h), (20, 20, 20))
        d = ImageDraw.Draw(row)
        for i, f in enumerate(fs):
            row.paste(ims[f], (i * (w + 4), 0))
            d.rectangle((i * (w + 4), 0, i * (w + 4) + 170, 28), fill=(0, 0, 0))
            d.text((i * (w + 4) + 4, 2), f"row {sid}  f{f}", fill=(255, 255, 0), font=font)
        rows.append(row)
    out = ep / args.out
    per = max(1, 8000 // (h + 4))
    chunks = [rows[i:i + per] for i in range(0, len(rows), per)]
    for k, ch in enumerate(chunks):
        sheet = Image.new("RGB", (w * 3 + 8, (h + 4) * len(ch)), (0, 0, 0))
        for j, rw in enumerate(ch):
            sheet.paste(rw, (0, j * (h + 4)))
        p = out if k == 0 else out.with_name(f"{out.stem}_{k+1}{out.suffix}")
        sheet.save(p); print("saved", p, sheet.size)
    return 0

if __name__ == "__main__":
    sys.exit(main())
