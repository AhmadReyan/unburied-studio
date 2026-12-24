"""LF03 thumbnail 1280x720 from a finished film frame, drawn at 2x. Text stays clear of YouTube's time badge (bottom right)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
import numpy as np
EP = Path(__file__).resolve().parent; W, H = 2560, 1440
def make(frame, box, lines, xy, size, out, chip):
    im = Image.open(EP / frame).convert("RGB").crop(box).resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(float) / 255
    a = np.clip((a - .5) * 1.28 + .52, 0, 1) * np.array([1.07, 1.0, .92])               # contrast and warmth
    yy, xx = np.mgrid[0:H, 0:W]; v = 1 - .38 * np.clip(np.hypot((xx / W - .45) / .75, (yy / H - .5) / .75) - .45, 0, 1) * 1.6
    im = Image.fromarray((np.clip(a * v[..., None], 0, 1) * 255).astype("uint8")); im = ImageEnhance.Color(im).enhance(1.4).filter(ImageFilter.UnsharpMask(4, 70, 2))
    f = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", size); sh = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sh); y = xy[1]
    for t, _ in lines: d.text((xy[0], y), t, font=f, fill=255, anchor="rt", stroke_width=26); y += int(size * .98)
    im = Image.composite(Image.new("RGB", (W, H), (12, 9, 7)), im, sh.filter(ImageFilter.GaussianBlur(26)).point(lambda p: int(p * .8)))
    d = ImageDraw.Draw(im); y = xy[1]
    for t, c in lines: d.text((xy[0], y), t, font=f, fill=c, anchor="rt", stroke_width=12, stroke_fill=(14, 10, 8)); y += int(size * .98)
    g = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", 104); cw = d.textlength(chip, font=g); x = xy[0] - cw - 70; y += 44
    d.rounded_rectangle((x, y, xy[0], y + 150), 18, fill=(163, 28, 24)); d.text((x + 35 + cw / 2, y + 73), chip, font=g, fill=(255, 246, 226), anchor="mm")
    im = im.resize((1280, 720), Image.LANCZOS); im.save(EP / out, optimize=True); print(out, (EP / out).stat().st_size // 1024, "KB")
make("out/frames/s01a/0120.png", (0, 0, 1920, 1080), [("SHIPS", (255, 248, 232)), ("UPHILL", (255, 205, 62))], (2490, 60), 300, "review/thumb_a.png", "1453")
make("out/frames/s01a/0090.png", (0, 0, 1920, 1080), [("SHIPS", (255, 248, 232)), ("UPHILL", (255, 205, 62))], (2490, 60), 300, "review/thumb_b.png", "1453")
make("out/frames/s01a/0120.png", (0, 130, 1440, 940), [("OVER", (255, 248, 232)), ("A HILL", (255, 205, 62))], (2490, 60), 300, "review/thumb_c.png", "1453")
