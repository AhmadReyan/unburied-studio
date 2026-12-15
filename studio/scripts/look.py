"""Director's look sheet: one small frame per shot, tiled on one image.

  look.py <episode_dir> [--scale 33] [--samples 8]

Renders the middle frame of every shot from out/episode.blend at a reduced resolution into review/look/ and
writes review/look_sheet.png. Fast way to check framing, lighting and visibility before a full render.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--scale", type=int, default=33)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--shot", action="append", default=[])
    args = ap.parse_args()
    ep = Path(args.episode).resolve()
    shots = json.loads((ep / "shots.json").read_text(encoding="utf-8"))["shots"]
    if args.shot:
        shots = [s for s in shots if s["id"] in args.shot]
    look = ep / "review" / "look"
    look.mkdir(parents=True, exist_ok=True)
    expr = (f"import bpy; s=bpy.context.scene; s.render.resolution_percentage={args.scale}; "
            f"s.eevee.taa_render_samples={args.samples}")
    for s in shots:
        mid = (s["start_frame"] + s["end_frame"]) // 2 + 1
        out = look / f"shot_{s['id']}_f{mid:05d}"
        cmd = [str(BLENDER), "-b", str(ep / "out" / "episode.blend"), "--python-expr", expr, "-o", str(out),
               "-F", "PNG", "-f", str(mid)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            print(f"shot {s['id']} failed:", r.stderr[-800:])
            return 1
        print(f"shot {s['id']} frame {mid} ok")
    tiles = sorted(look.glob("shot_*.png"))
    if not tiles:
        return 1
    w, h = Image.open(tiles[0]).size
    cols = 6
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    for i, t in enumerate(tiles):
        im = Image.open(t).convert("RGB")
        x, y = (i % cols) * w, (i // cols) * h
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 150, y + 22], fill=(0, 0, 0))
        d.text((x + 4, y + 4), t.stem, fill=(255, 255, 255))
    sheet.save(ep / "review" / "look_sheet.png")
    print("LOOK_OK", ep / "review" / "look_sheet.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
