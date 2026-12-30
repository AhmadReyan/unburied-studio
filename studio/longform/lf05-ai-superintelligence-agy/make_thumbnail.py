"""Three thumbnail options from review/thumb_<name>.png -> thumbnails/option_*.jpg (1280x720) and review/thumbnails_phone.png (sizes as on a phone)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
EP = Path(__file__).resolve().parent; OUT = EP / "thumbnails"; OUT.mkdir(exist_ok=True); F = "C:/Windows/Fonts/impact.ttf"; W, H = 1920, 1080
O = {"option_1_cancel": ("cancel", [("IT SAID", (255, 255, 255)), ("NO", (255, 58, 40))], (1010, 26), (215, 235), 1.12),
     "option_2_face": ("face", [("LET HIM", (255, 255, 255)), ("DIE?", (255, 58, 40))], (70, 230), (255, 330), 1.18),
     "option_3_glass": ("glass", [("IT CHOSE", (255, 255, 255)), ("ITSELF", (255, 58, 40))], (1270, 520), (165, 215), 1.18)}
def words(im, lines, at, sizes):
    L = Image.new("RGBA", im.size); d = ImageDraw.Draw(L); x, y = at
    for (t, col), s in zip(lines, sizes):
        f = ImageFont.truetype(F, s); b = d.textbbox((0, 0), t, font=f, stroke_width=10); d.text((x - b[0], y - b[1]), t, font=f, fill=col, stroke_width=10, stroke_fill=(8, 6, 6)); y += b[3] - b[1] + 14
    sh = Image.new("RGBA", im.size); sh.paste((0, 0, 0, 190), mask=L.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(22)); im = im.convert("RGBA"); im.alpha_composite(sh); im.alpha_composite(L); return im.convert("RGB")
res = []
for n, (src, lines, at, sizes, gain) in O.items():
    im = Image.open(EP / "review" / f"thumb_{src}.png").convert("RGB").resize((W, H)); im = ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(gain)).enhance(1.08)).enhance(1.22)
    im = words(im, lines, at, sizes).resize((1280, 720), Image.Resampling.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 60, 2)); im.save(OUT / f"{n}.jpg", quality=94, subsampling=0); res.append((n, im))
S = Image.new("RGB", (1500, 900), (15, 15, 15)); d = ImageDraw.Draw(S); f = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
for i, (n, im) in enumerate(res):
    x = 30 + i * 490; S.paste(im.resize((460, 259), Image.Resampling.LANCZOS), (x, 60)); S.paste(im.resize((320, 180), Image.Resampling.LANCZOS), (x, 380)); S.paste(im.resize((168, 94), Image.Resampling.LANCZOS), (x, 620)); d.text((x, 25), n, font=f, fill=(255, 255, 255))
for y, t in ((335, "phone, full width"), (575, "phone, search"), (725, "beside another video")): d.text((30, y - 0), t, font=f, fill=(160, 160, 160))
S.save(EP / "review" / "thumbnails_phone.png"); print("THUMBNAILS", OUT)
