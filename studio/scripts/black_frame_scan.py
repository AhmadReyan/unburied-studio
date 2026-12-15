"""List rendered frames that are (near) black, e.g. GPU glitches.

  black_frame_scan.py <renders_dir> [--threshold 2]

Prints the frame numbers whose mean luma (0-255 scale) is below the threshold. Exit 1 if any, else 0.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageStat


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("renders_dir")
    ap.add_argument("--threshold", type=float, default=2.0)
    a = ap.parse_args()
    bad = []
    pngs = sorted(Path(a.renders_dir).glob("frame_*.png"))
    for p in pngs:
        m = re.search(r"(\d+)", p.stem)
        with Image.open(p) as im:
            im = im.convert("L")
            im.draft("L", (im.width // 8, im.height // 8))
            mean = ImageStat.Stat(im.resize((max(1, im.width // 8), max(1, im.height // 8)))).mean[0]
        if mean < a.threshold:
            bad.append(int(m.group(1)))
            print(f"BLACK frame {int(m.group(1))} mean={mean:.2f}")
    print(f"scanned {len(pngs)} frames, {len(bad)} below {a.threshold}")
    if bad:
        print("frames: " + ",".join(map(str, bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
