"""Measure the look of rendered frames the way the Ricks Clips digest does (studio/docs/ricks-rules-digest.md rule 9).

  measure_look.py <episode_dir> [--renders-dir renders_v2] [--frames A-B] [--every 10]

Per sampled frame and overall: mean luma (0-100), % of pixels in shadow (luma < 20/100), % blown (luma > 95/100),
mean saturation (0-100). Reference targets from the digest: brightness about 60-62/100, shadow area 20-25 %.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageStat


def measure(path: Path) -> dict:
    with Image.open(path) as im:
        im = im.convert("RGB").resize((270, 480), Image.Resampling.BOX)
        hsv = im.convert("HSV")
        l = im.convert("L")
        hist = l.histogram()
        n = sum(hist)
        shadow = sum(hist[: int(0.20 * 255)]) / n * 100
        blown = sum(hist[int(0.95 * 255):]) / n * 100
        return {"luma": ImageStat.Stat(l).mean[0] / 2.55, "shadow": shadow, "blown": blown,
                "sat": ImageStat.Stat(hsv.split()[1]).mean[0] / 2.55}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--renders-dir", default="renders")
    ap.add_argument("--frames")
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    ep = Path(args.episode).resolve()
    rdir = ep / args.renders_dir
    files = sorted(rdir.glob("frame_*.png"))
    if args.frames:
        a, b = (int(x) for x in args.frames.split("-"))
        files = [f for f in files if a <= int(f.stem.split("_")[1]) <= b]
    files = files[:: max(1, args.every)]
    if not files:
        raise SystemExit(f"no frames in {rdir}")
    rows = [(int(f.stem.split("_")[1]), measure(f)) for f in files]
    if args.json:
        print(json.dumps(rows))
        return 0
    print(f"{'frame':>6} {'luma':>6} {'shadow%':>8} {'blown%':>7} {'sat':>6}")
    for fr, m in rows:
        print(f"{fr:>6} {m['luma']:>6.1f} {m['shadow']:>8.1f} {m['blown']:>7.1f} {m['sat']:>6.1f}")
    avg = {k: sum(m[k] for _, m in rows) / len(rows) for k in rows[0][1]}
    print(f"\nOVERALL ({len(rows)} frames): luma {avg['luma']:.1f}/100 (target ~60-62), shadow {avg['shadow']:.1f}% "
          f"(target 20-25), blown {avg['blown']:.1f}%, saturation {avg['sat']:.1f}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
