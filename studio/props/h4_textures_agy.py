"""Painted textures for props/build_h4_agy.py -> props/h4_tex_agy/*.png.

  studio/.venv/Scripts/python.exe props/h4_textures_agy.py [outdir]

Upgrades over h4_textures.py:
- h4_dial.png / h4_dial_plain.png: warm rich enamel (236, 230, 208) preventing highlight blowout,
  bolder flower scrolls (w = max(4, int(size * 0.11))), and crisp 2x-supersampled Roman & Arabic numerals.
- h4_label.png: dark patinated bronze museum plaque (28, 25, 22) with gold double-line border (224, 192, 124)
  and bold gold serif text ("H4 — 1759", "John Harrison", "Royal Observatory Greenwich").
- h4_back.png: subtle concentric engine-turned guilloche rings + small central crest mask for the closed silver lid/caseback.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = Path("C:/Windows/Fonts")
ENAMEL = (245, 241, 230)      # luminous ivory porcelain enamel — crisp contrast for blued hands & black numerals
ENAMEL_EDGE = (212, 204, 184)
INK = (10, 10, 12)


def font(name, size, fallback="times.ttf"):
    for n in (name, fallback):
        try:
            return ImageFont.truetype(str(FONTS / n), size)
        except OSError:
            continue
    return ImageFont.load_default()


def radial_text(img, text, font_name, pt_size, cx, cy, r, ang_deg, fill=INK, upright_bottom=False):
    """Draw crisp 2x-supersampled text centred at polar (r, ang) (0 deg = 12 o'clock, clockwise)."""
    fnt2 = font(font_name, pt_size * 2)
    d0 = ImageDraw.Draw(img)
    bb = d0.textbbox((0, 0), text, font=fnt2)
    w, h = bb[2] - bb[0] + 16, bb[3] - bb[1] + 16
    tile = Image.new("L", (w, h), 0)
    ImageDraw.Draw(tile).text((8 - bb[0], 8 - bb[1]), text, font=fnt2, fill=255)
    rot = -ang_deg
    if upright_bottom and 90 < ang_deg % 360 < 270:
        rot += 180
    tile = tile.rotate(rot, resample=Image.BICUBIC, expand=True)
    tile = tile.resize((max(1, tile.size[0] // 2), max(1, tile.size[1] // 2)), resample=Image.LANCZOS)
    a = math.radians(ang_deg)
    x, y = cx + r * math.sin(a), cy - r * math.cos(a)
    solid = Image.new("RGB", tile.size, fill)
    img.paste(solid, (int(round(x - tile.size[0] / 2)), int(round(y - tile.size[1] / 2))), tile)


def ring(d, cx, cy, r, width, fill=INK):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=fill, width=width)


def scroll(d, x, y, ang, size, rng, depth=0, fill=INK, maxdepth=1):
    """One acanthus C-scroll with bolder strokes throwing off smaller scrolls, leaves, and a flower."""
    pts = []
    turns = rng.uniform(1.1, 1.6)
    sgn = rng.choice((-1, 1))
    for i in range(60):
        t = i / 59
        a = ang + sgn * t * turns * 2 * math.pi
        rr = size * (1 - 0.82 * t)
        pts.append((x + rr * math.cos(a) - size * math.cos(ang), y + rr * math.sin(a) - size * math.sin(ang)))
    w = max(4, int(size * 0.11))
    d.line(pts, fill=fill, width=w, joint="curve")
    for k in range(4, 40, 7):
        px, py = pts[k]
        qx, qy = pts[k + 1]
        ta = math.atan2(qy - py, qx - px) + sgn * math.pi / 2
        L = size * rng.uniform(0.24, 0.40)
        tip = (px + L * math.cos(ta), py + L * math.sin(ta))
        side = (px + 0.46 * L * math.cos(ta + 0.62), py + 0.46 * L * math.sin(ta + 0.62))
        side2 = (px + 0.46 * L * math.cos(ta - 0.62), py + 0.46 * L * math.sin(ta - 0.62))
        d.polygon([(px, py), side, tip, side2], outline=fill, fill=None, width=max(2, int(w * 0.55)))
        d.line([(px, py), tip], fill=fill, width=max(2, int(w * 0.4)))
    if depth < maxdepth:
        px, py = pts[22]
        scroll(d, px, py, ang + rng.uniform(-1.4, 1.4), size * 0.52, rng, depth + 1, fill, maxdepth)
    else:
        flower(d, *pts[-1], size * 0.52, fill)


def flower(d, x, y, r, fill=INK):
    """Five-petal flower with crisp bold outlines and solid center."""
    pw = max(3, int(r * 0.16))
    for k in range(5):
        a = k * 2 * math.pi / 5
        px, py = x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a)
        d.ellipse((px - r * 0.39, py - r * 0.39, px + r * 0.39, py + r * 0.39), outline=fill, width=pw)
    d.ellipse((x - r * 0.22, y - r * 0.22, x + r * 0.22, y + r * 0.22), fill=fill)


def dial(path: Path, flowers: bool, S=2048):
    img = Image.new("RGB", (S, S), ENAMEL)
    d = ImageDraw.Draw(img)
    c = S / 2
    R = S / 2                                   # = 51 mm
    mm = R / 51.0
    ring(d, c, c, R - 3, 9, ENAMEL_EDGE)
    ring(d, c, c, 0.40 * R, max(6, int(0.36 * mm)))
    ring(d, c, c, 0.610 * R, max(7, int(0.42 * mm)))
    ring(d, c, c, 0.666 * R, max(7, int(0.42 * mm)))
    for i in range(60):
        a = math.radians(i * 6)
        r0, r1 = 0.610 * R, 0.666 * R
        w = int(0.82 * mm) if i % 5 == 0 else int(0.44 * mm)
        d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))],
               fill=INK, width=w)
    romans = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    for h, s in enumerate(romans):
        radial_text(img, s, "timesbd.ttf", int(9.2 * mm), c, c, 0.512 * R, h * 30)
    for k in range(1, 13):
        radial_text(img, str(k * 5), "timesbd.ttf", int(5.0 * mm), c, c, 0.720 * R, k * 30)
    if flowers:
        rng = random.Random(1759)
        for ang in (45, 135, 225, 315, 0, 180):
            a = math.radians(ang)
            big = ang % 90 == 45
            rr = (0.875 if big else 0.885) * R
            x, y = c + rr * math.sin(a), c - rr * math.cos(a)
            sz = (3.45 if big else 2.45) * mm
            out = math.atan2(y - c, x - c)
            for side in (-1, 1):
                tx, ty = math.cos(out + side * math.pi / 2), math.sin(out + side * math.pi / 2)
                for j, off in enumerate((4.5, 10.0) if big else (4.0,)):
                    bx, by = x + tx * off * mm, y + ty * off * mm
                    scroll(d, bx, by, out + side * 0.9 + j * 0.5, sz * (1 - 0.25 * j), rng, maxdepth=1)
            flower(d, x, y, (2.25 if big else 1.75) * mm)
        for k in (1, 3, 5, 7, 9, 11, 13, 15):
            a = math.radians(k * 22.5)
            rr = 0.945 * R
            flower(d, c + rr * math.sin(a), c - rr * math.cos(a), 1.25 * mm)
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).ellipse((c - 0.975 * R, c - 0.975 * R, c + 0.975 * R, c + 0.975 * R), fill=255)
        clean = Image.new("RGB", (S, S), ENAMEL)
        ImageDraw.Draw(clean).ellipse((c - R + 3, c - R + 3, c + R - 3, c + R - 3), outline=ENAMEL_EDGE, width=7)
        img = Image.composite(img, clean, mask)
    img.save(path)


def plate(path: Path, S=2048):
    """Engraving mask for the back plate seen from the back (white = engraved line). R = 56 mm -> S/2."""
    img = Image.new("RGB", (S, S), (0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    mm = (S / 2) / 56.0
    rng = random.Random(1761)
    W = (255, 255, 255)
    for r, w in ((54.5, 4), (52.5, 2)):
        d.ellipse((c - r * mm, c - r * mm, c + r * mm, c + r * mm), outline=W, width=w)
    for i in range(44):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(14, 47) * mm
        x, y = c + rr * math.cos(a), c + rr * math.sin(a)
        if x < c + 18 * mm and y > c + 12 * mm:
            continue
        scroll(d, x, y, rng.uniform(0, 6.3), rng.uniform(4, 6.5) * mm, rng, fill=W, maxdepth=1)
    fs = font("ITCEDSCR.TTF", int(7.5 * mm), "MTCORSVA.TTF")
    d.text((c - 41 * mm, c + 20 * mm), "John Harrison & Son", font=fs, fill=W)
    d.text((c - 30 * mm, c + 30 * mm), "A.D. 1759", font=fs, fill=W)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(path)


def caseback(path: Path, S=2048):
    """Subtle concentric engine-turned guilloche rings + small central crest mask for the silver caseback (R = 56 mm)."""
    img = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(img)
    c = S / 2
    mm = (S / 2) / 56.0

    # Concentric outer border rings
    for r_mm, w, val in ((51.5, 3, 180), (49.5, 2, 130), (46.8, 3, 200), (31.2, 3, 195), (29.4, 2, 135), (21.5, 2, 165)):
        r = r_mm * mm
        d.ellipse((c - r, c - r, c + r, c + r), outline=val, width=w)

    # Fine engine-turned radial pearl / milled band between 46.8 and 49.5 mm
    for i in range(144):
        a = 2 * math.pi * i / 144
        r0, r1 = 47.2 * mm, 49.1 * mm
        d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)),
                (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=150, width=2)

    # Engine-turned guilloche basket/wave rings between 32.0 and 45.8 mm
    steps = 720
    for k in range(11):
        r_base = 32.6 + k * 1.25
        pts = []
        phase = (k % 2) * math.pi
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            rr = (r_base + 0.95 * math.sin(40 * a + phase)) * mm
            pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
        d.line(pts, fill=140, width=2)

    # Inner engine-turned rosette ring between 22.4 and 28.6 mm
    for k in range(5):
        r_base = 23.0 + k * 1.25
        pts = []
        phase = (k % 2) * math.pi
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            rr = (r_base + 0.70 * math.sin(28 * a + phase)) * mm
            pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
        d.line(pts, fill=135, width=2)

    # Small central engraved crest / shield medallion (r <= 17 mm)
    # Symmetrical curved laurel wreath sprigs around the central shield
    for sgn in (-1, 1):
        arc_pts = []
        for i in range(32):
            t = i / 31
            ang = math.radians(18 + t * 138)
            rr = (15.0 - 1.5 * math.sin(t * math.pi)) * mm
            arc_pts.append((c + sgn * rr * math.sin(ang), c + rr * math.cos(ang)))
        d.line(arc_pts, fill=210, width=3, joint="curve")
        for i in range(4, 28, 4):
            px, py = arc_pts[i]
            ang = math.atan2(py - c, px - c)
            for side_ang in (ang - 0.65, ang + 0.65):
                L = 3.2 * mm
                tip = (px + L * math.cos(side_ang), py + L * math.sin(side_ang))
                m1 = (px + 0.45 * L * math.cos(side_ang + 0.35), py + 0.45 * L * math.sin(side_ang + 0.35))
                m2 = (px + 0.45 * L * math.cos(side_ang - 0.35), py + 0.45 * L * math.sin(side_ang - 0.35))
                d.polygon([(px, py), m1, tip, m2], outline=200, fill=125)

    # Central cartouche oval & engraved royal/watchmaker crest motif
    d.ellipse((c - 9.0 * mm, c - 10.5 * mm, c + 9.0 * mm, c + 10.5 * mm), outline=225, width=3)
    d.ellipse((c - 7.6 * mm, c - 9.1 * mm, c + 7.6 * mm, c + 9.1 * mm), outline=160, width=2)
    # Delicate crown crest at top of cartouche
    crown_pts = [
        (c - 4.2 * mm, c - 11.2 * mm), (c - 5.2 * mm, c - 14.5 * mm), (c - 2.2 * mm, c - 12.8 * mm),
        (c, c - 15.8 * mm), (c + 2.2 * mm, c - 12.8 * mm), (c + 5.2 * mm, c - 14.5 * mm),
        (c + 4.2 * mm, c - 11.2 * mm), (c - 4.2 * mm, c - 11.2 * mm),
    ]
    d.line(crown_pts, fill=220, width=3, joint="curve")
    for px, py in ((c - 5.2 * mm, c - 14.9 * mm), (c, c - 16.2 * mm), (c + 5.2 * mm, c - 14.9 * mm)):
        d.ellipse((px - 0.9 * mm, py - 0.9 * mm, px + 0.9 * mm, py + 0.9 * mm), fill=225)
    # Crisp Georgian serif monogram "JH" inside the cartouche
    f_crest = font("timesbd.ttf", int(6.0 * mm))
    d.text((c, c + 0.2 * mm), "JH", font=f_crest, fill=230, anchor="mm")

    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    img.convert("RGB").save(path)


def label(path: Path):
    """Dark patinated bronze museum plaque (28, 25, 22) with gold double-line border (224, 192, 124)."""
    W, H = 1024, 384
    BG = (28, 25, 22)
    GOLD = (224, 192, 124)
    GOLD_SUB = (210, 178, 114)
    GOLD_RULE = (176, 146, 88)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # Double-line gold border
    d.rectangle((12, 12, W - 13, H - 13), outline=GOLD, width=5)
    d.rectangle((24, 24, W - 25, H - 25), outline=GOLD, width=2)
    for rx, ry in ((36, 36), (W - 37, 36), (36, H - 37), (W - 37, H - 37)):
        d.ellipse((rx - 4, ry - 4, rx + 4, ry + 4), fill=GOLD)
    # Bold gold serif museum inscription
    d.text((W // 2, 92), "H4 \u2014 1759", font=font("georgiab.ttf", 88, "timesbd.ttf"), fill=GOLD, anchor="mm")
    d.line([(230, 152), (W - 230, 152)], fill=GOLD_RULE, width=2)
    d.text((W // 2, 208), "John Harrison", font=font("georgiab.ttf", 56, "timesbd.ttf"), fill=GOLD, anchor="mm")
    d.text((W // 2, 292), "Royal Observatory Greenwich", font=font("georgiab.ttf", 38, "timesbd.ttf"), fill=GOLD_SUB, anchor="mm")
    img.save(path)


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    dial(out / "h4_dial.png", True)
    dial(out / "h4_dial_plain.png", False)
    plate(out / "h4_plate.png")
    caseback(out / "h4_back.png")
    label(out / "h4_label.png")
    print("TEX_OK", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "h4_tex_agy")
