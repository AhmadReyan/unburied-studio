"""Thumbnail from still s33 (Hicks held up by his handlers). Run: python gfx/make_thumbnail.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageFilter

EP = Path(__file__).resolve().parent.parent
src = Image.open(EP.parent / "lf01-1904-olympic-marathon-agy" / "frames" / "s33.png").convert("RGB")
W, H = 1920, 1080
x, y, w = 440, 262, 1040
im = src.crop((x, y, x + w, y + w * 9 // 16)).resize((W, H), Image.Resampling.LANCZOS)
im = im.filter(ImageFilter.UnsharpMask(radius=3, percent=60, threshold=2))
im = ImageEnhance.Color(im).enhance(1.25)
im = ImageEnhance.Contrast(im).enhance(1.12)
# darken the top band and the edges so the text and the grey face separate at small size
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
for yy in range(0, 430):
    d.line([(0, yy), (W, yy)], fill=(20, 10, 6, int(200 * (1 - yy / 430) ** 1.3)))
im = Image.alpha_composite(im.convert("RGBA"), ov)
vig = Image.new("L", (W, H), 0)
ImageDraw.Draw(vig).ellipse([-200, -150, W + 200, H + 250], fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(160))
im = Image.composite(im, Image.new("RGBA", (W, H), (18, 10, 6, 255)), vig)
d = ImageDraw.Draw(im)
f = ImageFont.truetype(r"C:\Windows\Fonts\impact.ttf", 250)
text = "RAT POISON?"
bb = d.textbbox((0, 0), text, font=f, stroke_width=16)
tx, ty = (W - (bb[2] - bb[0])) // 2 - bb[0], 34 - bb[1]
d.text((tx + 8, ty + 10), text, font=f, fill=(0, 0, 0, 255), stroke_width=16, stroke_fill=(0, 0, 0, 255))
d.text((tx, ty), text, font=f, fill=(255, 214, 40, 255), stroke_width=16, stroke_fill=(12, 8, 6, 255))
im.convert("RGB").save(EP / "thumbnail.png")
im.convert("RGB").resize((320, 180), Image.Resampling.LANCZOS).save(EP / "review" / "thumbnail_320.png")
print("THUMB_OK")
