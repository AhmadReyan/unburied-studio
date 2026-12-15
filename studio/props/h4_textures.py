"""Painted textures for props/build_h4.py (run with the venv python; build_h4.py calls it and packs the PNGs).

  studio/.venv/Scripts/python.exe props/h4_textures.py [outdir]

h4_dial.png        2048^2 H4 enamel dial as seen from the front: off-white enamel (linear ~0.92, never pure white),
                   radial black Roman hours, double minute track with 60 ticks, Arabic 5..60 outer ring, inner circle,
                   black scroll-and-flower spandrels (the "painted flowers") at the four diagonals and top/bottom.
h4_dial_plain.png  the same layout without the flowers/scrolls (H5, King's test; H3's front dial).
h4_plate.png       2048^2 engraving mask for the gilt back plate as seen from the back (white = cut line):
                   scroll engraving + "John Harrison & Son / A.D. 1759" in script, lower left.
h4_label.png       museum label card (1024x384).
The dial disc is UV-mapped u = x/(2R)+0.5, v = z/(2R)+0.5 (front view, +X = screen right); the plate
u = -x/(2R)+0.5 (seen from +Y, so screen right is -X).
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = Path("C:/Windows/Fonts")
ENAMEL = (245, 241, 222)      # sRGB of linear (0.92, 0.88, 0.74): warm off-white enamel
INK = (16, 14, 14)


def font(name, size, fallback="times.ttf"):
    for n in (name, fallback):
        try:
            return ImageFont.truetype(str(FONTS / n), size)
        except OSError:
            continue
    return ImageFont.load_default()


def radial_text(img, text, fnt, cx, cy, r, ang_deg, fill=INK, upright_bottom=False):
    """Draw text centred at polar (r, ang) (0 deg = 12 o'clock, clockwise), its baseline tangent, tops outward."""
    d0 = ImageDraw.Draw(img)
    bb = d0.textbbox((0, 0), text, font=fnt)
    w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
    tile = Image.new("L", (w, h), 0)
    ImageDraw.Draw(tile).text((4 - bb[0], 4 - bb[1]), text, font=fnt, fill=255)
    rot = -ang_deg
    if upright_bottom and 90 < ang_deg % 360 < 270:
        rot += 180
    tile = tile.rotate(rot, resample=Image.BICUBIC, expand=True)
    a = math.radians(ang_deg)
    x, y = cx + r * math.sin(a), cy - r * math.cos(a)
    solid = Image.new("RGB", tile.size, fill)
    img.paste(solid, (int(x - tile.size[0] / 2), int(y - tile.size[1] / 2)), tile)


def ring(d, cx, cy, r, width, fill=INK):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=fill, width=width)


def scroll(d, x, y, ang, size, rng, depth=0, fill=INK, maxdepth=1):
    """One acanthus-ish C-scroll: a spiralling stroke that throws off smaller scrolls, leaves and a flower."""
    pts = []
    turns = rng.uniform(1.1, 1.6)
    sgn = rng.choice((-1, 1))
    for i in range(60):
        t = i / 59
        a = ang + sgn * t * turns * 2 * math.pi
        rr = size * (1 - 0.82 * t)
        pts.append((x + rr * math.cos(a) - size * math.cos(ang), y + rr * math.sin(a) - size * math.sin(ang)))
    w = max(2, int(size * 0.07))
    d.line(pts, fill=fill, width=w, joint="curve")
    # leaves along the stroke
    for k in range(4, 40, 7):
        px, py = pts[k]
        qx, qy = pts[k + 1]
        ta = math.atan2(qy - py, qx - px) + sgn * math.pi / 2
        L = size * rng.uniform(0.22, 0.38)
        tip = (px + L * math.cos(ta), py + L * math.sin(ta))
        side = (px + 0.45 * L * math.cos(ta + 0.6), py + 0.45 * L * math.sin(ta + 0.6))
        side2 = (px + 0.45 * L * math.cos(ta - 0.6), py + 0.45 * L * math.sin(ta - 0.6))
        d.polygon([(px, py), side, tip, side2], outline=fill, fill=None, width=max(1, w // 2))
        d.line([(px, py), tip], fill=fill, width=max(1, w // 3))
    if depth < maxdepth:
        px, py = pts[22]
        scroll(d, px, py, ang + rng.uniform(-1.4, 1.4), size * 0.5, rng, depth + 1, fill, maxdepth)
    else:
        flower(d, *pts[-1], size * 0.5, fill)


def flower(d, x, y, r, fill=INK):
    """Five-petal flower (outlined petals, solid heart)."""
    for k in range(5):
        a = k * 2 * math.pi / 5
        px, py = x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a)
        d.ellipse((px - r * 0.38, py - r * 0.38, px + r * 0.38, py + r * 0.38), outline=fill, width=max(2, int(r * 0.12)))
    d.ellipse((x - r * 0.2, y - r * 0.2, x + r * 0.2, y + r * 0.2), fill=fill)


def dial(path: Path, flowers: bool, S=2048):
    img = Image.new("RGB", (S, S), ENAMEL)
    d = ImageDraw.Draw(img)
    c = S / 2
    R = S / 2                                   # = 51 mm
    mm = R / 51.0
    # faint warm vignette at the very edge (enamel thickens towards the bezel)
    ring(d, c, c, R - 3, 6, (228, 224, 214))
    # inner circle, minute track, outer border of the numeral ring
    ring(d, c, c, 0.40 * R, max(3, int(0.22 * mm)))
    ring(d, c, c, 0.612 * R, max(4, int(0.28 * mm)))
    ring(d, c, c, 0.662 * R, max(4, int(0.28 * mm)))
    for i in range(60):
        a = math.radians(i * 6)
        r0, r1 = 0.612 * R, 0.662 * R
        w = int(0.55 * mm) if i % 5 == 0 else int(0.3 * mm)
        d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))],
               fill=INK, width=w)
    # radial Roman hours (tops outward, like H4), serif face
    romans = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    fr = font("times.ttf", int(8.3 * mm))
    for h, s in enumerate(romans):
        radial_text(img, s, fr, c, c, 0.515 * R, h * 30)
    # Arabic minutes 5..60 outside the track
    fa = font("times.ttf", int(4.4 * mm))
    for k in range(1, 13):
        radial_text(img, str(k * 5), fa, c, c, 0.715 * R, k * 30)
    if flowers:
        rng = random.Random(1759)
        # spandrel bouquets: diagonals and top/bottom/sides, between the numerals and the bezel
        for ang in (45, 135, 225, 315, 0, 180):
            a = math.radians(ang)
            big = ang % 90 == 45
            rr = (0.875 if big else 0.885) * R
            x, y = c + rr * math.sin(a), c - rr * math.cos(a)
            sz = (3.4 if big else 2.4) * mm
            out = math.atan2(y - c, x - c)                   # outward direction in image space
            for side in (-1, 1):
                tx, ty = math.cos(out + side * math.pi / 2), math.sin(out + side * math.pi / 2)
                for j, off in enumerate((4.5, 10.0) if big else (4.0,)):
                    bx, by = x + tx * off * mm, y + ty * off * mm
                    scroll(d, bx, by, out + side * 0.9 + j * 0.5, sz * (1 - 0.25 * j), rng, maxdepth=1)
            flower(d, x, y, (2.2 if big else 1.7) * mm)
        # small flower sprigs along the band between the bouquets
        for k in (1, 3, 5, 7, 9, 11, 13, 15):
            a = math.radians(k * 22.5)
            rr = 0.945 * R
            flower(d, c + rr * math.sin(a), c - rr * math.cos(a), 1.2 * mm)
        # keep the bezel lip clean
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).ellipse((c - 0.975 * R, c - 0.975 * R, c + 0.975 * R, c + 0.975 * R), fill=255)
        clean = Image.new("RGB", (S, S), ENAMEL)
        ImageDraw.Draw(clean).ellipse((c - R + 3, c - R + 3, c + R - 3, c + R - 3), outline=(228, 224, 214), width=6)
        img = Image.composite(img, clean, mask)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(path)


def plate(path: Path, S=2048):
    """Engraving mask for the back plate seen from the back (white = engraved line). R = 56 mm -> S/2."""
    img = Image.new("RGB", (S, S), (0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    mm = (S / 2) / 56.0
    rng = random.Random(1761)
    W = (255, 255, 255)
    # border lines
    for r, w in ((54.5, 3), (52.5, 2)):
        d.ellipse((c - r * mm, c - r * mm, c + r * mm, c + r * mm), outline=W, width=w)
    # scrolls scattered over the plate (the wheels/cock cover some, like on the real one)
    for i in range(44):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(14, 47) * mm
        x, y = c + rr * math.cos(a), c + rr * math.sin(a)
        if x < c + 18 * mm and y > c + 12 * mm:            # keep the inscription field clear (lower left)
            continue
        scroll(d, x, y, rng.uniform(0, 6.3), rng.uniform(4, 6.5) * mm, rng, fill=W, maxdepth=1)
    # inscription, lower left as on H4: "John Harrison & Son" / "A.D. 1759"
    fs = font("ITCEDSCR.TTF", int(7.5 * mm), "MTCORSVA.TTF")
    d.text((c - 41 * mm, c + 20 * mm), "John Harrison & Son", font=fs, fill=W)
    d.text((c - 30 * mm, c + 30 * mm), "A.D. 1759", font=fs, fill=W)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(path)


def label(path: Path):
    img = Image.new("RGB", (1024, 384), (236, 230, 216))
    d = ImageDraw.Draw(img)
    d.rectangle((14, 14, 1009, 369), outline=(60, 52, 44), width=4)
    d.text((60, 60), "H4", font=font("timesbd.ttf", 110), fill=(30, 26, 22))
    d.text((60, 200), "John Harrison, 1759", font=font("times.ttf", 64), fill=(30, 26, 22))
    d.text((60, 280), "Marine timekeeper", font=font("timesi.ttf", 48), fill=(70, 62, 54))
    img.save(path)


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    dial(out / "h4_dial.png", True)
    dial(out / "h4_dial_plain.png", False)
    plate(out / "h4_plate.png")
    label(out / "h4_label.png")
    print("TEX_OK", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "h4_tex")
