"""Generate a razor-sharp 2x-supersampled 16:9 YouTube thumbnail for LF02 (Crusade of Varna).

Visual formula: dark war-map tension, torn Peace of Szeged parchment impaled on an iron lance,
Ottoman emerald vs Crusader crimson curved tactical battle arrows, glowing golden crescent &
red seal, and massive bold high-contrast headline: "BROKE THE TREATY" (readable on phone!).
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

EP = Path(r"C:\Users\riyan\unburied-studio\studio\longform\lf02-crusade-of-varna-agy")
OUT = EP / "thumbnail.png"

W, H = 2560, 1440  # 2x supersampled -> downscaled cleanly to 1280x720


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    cands = (
        [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\ariblk.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
    )
    for c in cands:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def draw_thick_arrow(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], color, outline, w: int) -> None:
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=outline, width=w + 18, joint="curve")
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=color, width=w, joint="curve")
    x1, y1 = pts[-2]
    x2, y2 = pts[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    hl = w * 2.4
    hw = w * 1.45
    tip = (x2 + math.cos(ang) * hl * 0.65, y2 + math.sin(ang) * hl * 0.65)
    left = (x2 - math.cos(ang) * hl * 0.45 - math.sin(ang) * hw, y2 - math.sin(ang) * hl * 0.45 + math.cos(ang) * hw)
    right = (x2 - math.cos(ang) * hl * 0.45 + math.sin(ang) * hw, y2 - math.sin(ang) * hl * 0.45 - math.cos(ang) * hw)
    notch = (x2 - math.cos(ang) * hl * 0.15, y2 - math.sin(ang) * hl * 0.15)
    draw.polygon([tip, left, notch, right], fill=color, outline=outline)


def main() -> None:
    img = Image.new("RGBA", (W, H), (16, 14, 12, 255))
    d = ImageDraw.Draw(img)

    # Rich dramatic warm parchment-to-obsidian radial battlefield backdrop
    for y in range(0, H, 4):
        t = y / H
        r = int(42 + 24 * (1 - abs(t - 0.45)))
        g = int(32 + 16 * (1 - abs(t - 0.45)))
        b = int(22 + 10 * (1 - abs(t - 0.45)))
        d.rectangle([0, y, W, y + 4], fill=(r, g, b, 255))

    # Subtle golden cartography gridlines & Black Sea coast silhouette
    for gx in range(0, W, 160):
        d.line([(gx, 0), (gx, H)], fill=(229, 180, 73, 28), width=3)
    for gy in range(0, H, 160):
        d.line([(0, gy), (W, gy)], fill=(229, 180, 73, 28), width=3)
    d.polygon([(1920, 0), (2560, 0), (2560, 1440), (1850, 1440), (2060, 780), (1880, 320)], fill=(24, 52, 68, 220), outline=(229, 180, 73, 90))

    # Dramatic fiery amber/emerald radial glow behind the central torn treaty!
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([1140, 80, 2460, 1360], fill=(229, 150, 42, 110))
    gd.ellipse([980, 200, 2200, 1280], fill=(22, 138, 92, 95))
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)

    # Sweeping tactical war arrows colliding behind the torn treaty
    draw_thick_arrow(d, [(130, 1280), (540, 960), (960, 780), (1380, 690)], (220, 48, 48, 240), (58, 10, 10, 255), 34)
    draw_thick_arrow(d, [(2420, 240), (2050, 440), (1750, 620), (1540, 740)], (28, 165, 110, 245), (10, 52, 34, 255), 36)

    # Diagonal Iron War Lance impaling the torn treaty on the right-center!
    d.line([(1230, 1360), (2350, 190)], fill=(48, 34, 22, 255), width=42)
    d.line([(1230, 1360), (2350, 190)], fill=(120, 88, 56, 255), width=14)
    # Gleaming steel spearhead
    d.polygon([(2290, 250), (2495, 42), (2385, 315), (2320, 275)], fill=(225, 234, 242, 255), outline=(24, 30, 36, 255))

    # Torn Parchment Scroll (Left & Right jagged ripped halves right on the spear!)
    left_poly = [
        (1340, 255), (1835, 255), (1805, 420), (1865, 560), (1795, 730),
        (1855, 890), (1815, 1070), (1340, 1070),
    ]
    right_poly = [
        (1930, 295), (2395, 295), (2395, 1110), (1910, 1110), (1950, 930),
        (1890, 770), (1960, 600), (1900, 460),
    ]
    # Drop shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.polygon([(x + 18, y + 24) for x, y in left_poly], fill=(0, 0, 0, 175))
    sd.polygon([(x + 18, y + 24) for x, y in right_poly], fill=(0, 0, 0, 175))
    sh = sh.filter(ImageFilter.GaussianBlur(24))
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)

    d.polygon(left_poly, fill=(238, 220, 182, 255), outline=(34, 24, 17, 255))
    d.polygon(right_poly, fill=(224, 198, 148, 255), outline=(34, 24, 17, 255))

    # Treaty lettering & torn red wax seal!
    f_sub = load_font(56, bold=False)
    f_seal = load_font(58, bold=True)
    d.text((1400, 340), "PEACE OF", fill=(48, 32, 18, 255), font=f_sub)
    d.text((1400, 425), "SZEGED", fill=(166, 30, 30, 255), font=load_font(86, bold=True))
    d.text((1965, 390), "10-YEAR", fill=(48, 32, 18, 255), font=f_sub)
    d.text((1965, 470), "TRUCE", fill=(48, 32, 18, 255), font=f_sub)
    # Torn wax seal halves
    d.pieslice([1735, 760, 1945, 970], start=90, end=270, fill=(172, 28, 28, 255), outline=(72, 12, 12, 255), width=8)
    d.pieslice([1845, 800, 2055, 1010], start=270, end=90, fill=(172, 28, 28, 255), outline=(72, 12, 12, 255), width=8)
    d.text((1765, 835), "14", fill=(255, 214, 112, 255), font=f_seal)
    d.text((1955, 875), "44", fill=(255, 214, 112, 255), font=f_seal)

    # Dramatic miniature Janissary & Crusader silhouette banners along bottom-right
    for i, bx in enumerate(range(1340, 2420, 86)):
        by = 1235 + (i % 2) * 28
        is_otto = bx >= 1860
        col = (20, 107, 72, 255) if is_otto else (166, 38, 38, 255)
        d.ellipse([bx - 24, by + 30, bx + 24, by + 50], fill=(0, 0, 0, 110))
        d.rounded_rectangle([bx - 16, by - 28, bx + 16, by + 36], radius=8, fill=col, outline=(20, 14, 10, 255), width=4)
        if is_otto:
            # Iconic tall white Janissary bork hat!
            d.polygon([(bx - 12, by - 30), (bx - 8, by - 68), (bx + 14, by - 58), (bx + 12, by - 30)], fill=(250, 242, 223, 255), outline=(20, 14, 10, 255))
        else:
            d.ellipse([bx - 14, by - 56, bx + 14, by - 28], fill=(200, 212, 222, 255), outline=(20, 14, 10, 255), width=4)
        # Gleaming angled pike/lance
        dx = -44 if is_otto else 44
        d.line([(bx, by - 12), (bx + dx, by - 110)], fill=(235, 240, 245, 255), width=6)

    # Dark left-side contrast vignette for razor-sharp headline legibility at mobile size!
    left_grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lgd = ImageDraw.Draw(left_grad)
    for x in range(0, 1500, 6):
        a = int(218 * max(0.0, 1.0 - x / 1480.0) ** 1.15)
        lgd.rectangle([x, 0, x + 6, H], fill=(10, 8, 7, a))
    img = Image.alpha_composite(img, left_grad)
    d = ImageDraw.Draw(img)

    # Top pill tag: "12-YEAR-OLD SULTAN · 1444"
    d.rounded_rectangle([110, 128, 970, 232], radius=18, fill=(20, 107, 72, 245), outline=(255, 214, 112, 255), width=6)
    d.text((150, 152), "12-YEAR-OLD SULTAN · 1444", fill=(255, 214, 112, 255), font=load_font(56, bold=True))

    # MASSIVE 3-LINE HIGH-CTR YOUTUBE HEADLINE ("THEY BROKE / THE TREATY")
    def draw_outlined(xy: tuple[int, int], txt: str, font, fill, stroke_w: int = 16):
        x, y = xy
        # Soft drop shadow
        d.text((x + 12, y + 14), txt, font=font, fill=(0, 0, 0, 220))
        d.text((x, y), txt, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=(14, 10, 8, 255))

    f_big = load_font(235, bold=True)
    draw_outlined((110, 285), "BROKE", f_big, (255, 214, 112, 255))
    draw_outlined((110, 535), "THE", f_big, (250, 242, 223, 255))
    draw_outlined((110, 785), "TREATY", f_big, (238, 62, 54, 255))

    # Punchy bottom stat bar: "20,000 vs 60,000  ·  VARNA"
    d.rounded_rectangle([110, 1125, 1140, 1275], radius=16, fill=(18, 20, 26, 235), outline=(229, 180, 73, 255), width=6)
    d.text((150, 1166), "20,000 vs 60,000 · CRUSADE OF VARNA", fill=(250, 242, 223, 255), font=load_font(54, bold=True))

    # Downsample cleanly 2x -> 1280x720 RGB PNG (<1.8 MB YouTube limit!)
    final = img.convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    final.save(OUT, optimize=True)
    kb = OUT.stat().st_size / 1024.0
    print(f"THUMBNAIL_OK {OUT} ({kb:.1f} KB)", flush=True)


if __name__ == "__main__":
    main()
