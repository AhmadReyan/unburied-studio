"""LF04 thumbnail 1280x720: review/thumb/behind.png (blender/thumb_scene.py) plus a few words. Text stays clear of YouTube's time badge (bottom right).
python make_thumbnail.py -> review/thumb_1..3.png; the chosen one is copied to thumbnail.png"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
import numpy as np
EP = Path(__file__).resolve().parent; W, H = 2560, 1440; CREAM, GOLD, RED = (255, 248, 232), (255, 208, 40), (255, 52, 36)

def base():
    a = np.asarray(Image.open(EP / "review/thumb/behind.png").convert("RGB").resize((W, H), Image.LANCZOS)).astype(float) / 255
    a = np.clip(a * 1.12, 0, 1); a = np.clip(a + .055 * np.sin(2 * np.pi * (a - .5)), 0, 1); yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - .55 * np.clip(np.hypot((xx / W - .5) / .72, (yy / H - .62) / .72) - .55, 0, 1); a *= v[..., None]
    return ImageEnhance.Color(Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"))).enhance(1.25).filter(ImageFilter.UnsharpMask(5, 80, 2))

def words(im, parts, y, size):
    wide = lambda z: sum(ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", z).getlength(t) for t, _ in parts) + int(z * .30) * (len(parts) - 1)
    while wide(size) > W * .925: size -= 2                                                # never cut off at the sides
    f = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", size); d = ImageDraw.Draw(im); gap = int(size * .30); L = [d.textlength(t, font=f) for t, _ in parts]; x = (W - sum(L) - gap * (len(L) - 1)) / 2
    sh = Image.new("L", (W, H), 0); q = ImageDraw.Draw(sh); X = x
    for (t, _), l in zip(parts, L): q.text((X, y), t, font=f, fill=255, stroke_width=24); X += l + gap
    im = Image.composite(Image.new("RGB", (W, H), (6, 2, 3)), im, sh.filter(ImageFilter.GaussianBlur(26)).point(lambda p: int(p * .9))); d = ImageDraw.Draw(im)
    for (t, c), l in zip(parts, L): d.text((x, y), t, font=f, fill=c, stroke_width=12, stroke_fill=(10, 4, 5)); x += l + gap
    return im

for i, (parts, size) in enumerate((([("DRACULA", RED), ("WAS REAL", CREAM)], 238), ([("ONE NIGHT.", CREAM), ("ONE KILL.", RED)], 212), ([("KILL", RED), ("THE SULTAN", CREAM)], 252)), 1):
    p = EP / f"review/thumb_{i}.png"; words(base(), parts, 34, size).resize((1280, 720), Image.LANCZOS).save(p, optimize=True); print(p, p.stat().st_size // 1024, "KB")
