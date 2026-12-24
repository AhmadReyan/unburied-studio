"""Text cards for LF01 (claude cut). Every figure on them is in sources.md. Run: python gfx/make_gfx.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
OUT = Path(__file__).parent
INK, RED, AMBER, CREAM, TEAL = (38, 30, 24), (168, 48, 36), (214, 150, 40), (240, 226, 196), (40, 98, 110)


def F(size, face="impact"):
    for p in {"impact": ["impact.ttf", "ariblk.ttf"], "bold": ["arialbd.ttf"], "reg": ["arial.ttf"]}[face]:
        fp = Path(r"C:\Windows\Fonts") / p
        if fp.exists():
            return ImageFont.truetype(str(fp), size)
    return ImageFont.load_default()


def base():
    im = Image.new("RGB", (W, H), CREAM)
    # warm vignette so the card sits with the ochre illustrations
    v = Image.new("L", (W, H), 0)
    ImageDraw.Draw(v).ellipse([-300, -260, W + 300, H + 260], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(220))
    im = Image.composite(im, Image.new("RGB", (W, H), (206, 176, 128)), v)
    d = ImageDraw.Draw(im)
    d.rectangle([44, 44, W - 44, H - 44], outline=INK, width=6)
    d.rectangle([62, 62, W - 62, H - 62], outline=INK, width=2)
    return im, d


def center(d, y, text, font, fill=INK):
    bb = d.textbbox((0, 0), text, font=font)
    d.text(((W - bb[2] + bb[0]) // 2 - bb[0], y), text, font=font, fill=fill)
    return y + bb[3] - bb[1]


def card(name, kicker, big, lines, big_fill=RED, big_size=190):
    im, d = base()
    n = len(lines)
    y = 250 - 30 * n
    if kicker:
        center(d, y, kicker, F(54, "bold"), fill=INK)
    y += 100
    f = F(big_size)
    while d.textbbox((0, 0), big, font=f)[2] > W - 260:
        big_size -= 8
        f = F(big_size)
    bb = d.textbbox((0, 0), big, font=f)
    d.text(((W - bb[2] + bb[0]) // 2 - bb[0], y - bb[1]), big, font=f, fill=big_fill)
    y += bb[3] - bb[1] + 50
    d.rectangle([W // 2 - 220, y, W // 2 + 220, y + 8], fill=AMBER)
    y += 50
    for ln in lines:
        center(d, y, ln, F(64, "bold"))
        y += 96
    im.save(OUT / f"{name}.png")


card("gfx_strychnine", "SOLD OVER THE COUNTER AS", "RAT POISON", ["STRYCHNINE"])
card("gfx_tonic", "IN 1904, ALSO PRESCRIBED AS", "A TONIC", ["in tiny doses, as a nerve stimulant"], big_fill=TEAL)
card("gfx_dose1", "DOSE ONE  ·  7 MILES FROM THE FINISH", "1/60 GRAIN", ["of strychnine sulphate", "+ the white of one egg"])
card("gfx_dose2", "DOSE TWO  ·  THE 20-MILE POST", "1/60 GRAIN", ["+ two more eggs", "+ a sip of French brandy"])
card("gfx_1908", "FOUR YEARS LATER", "LONDON 1908", ["afternoon heat, again", "stimulants, again"], big_fill=INK)
card("gfx_1928", "THE FIRST DOPING BAN IN ATHLETICS", "1928", ["24 years after St. Louis"])

# End screen: room for a video element (left) and a subscribe element (right), last 16 s
im, d = base()
center(d, 110, "MORE TRUE STORIES", F(120), fill=RED)
center(d, 250, "UNBURIED", F(54, "bold"))
d.rounded_rectangle([170, 380, 170 + 800, 380 + 450], radius=18, outline=INK, width=6, fill=(226, 208, 172))
d.ellipse([1290, 430, 1290 + 350, 430 + 350], outline=INK, width=6, fill=(226, 208, 172))
center(d, 900, "Every source for this story is in the description.", F(46, "reg"))
im.save(OUT / "gfx_end.png")
print("GFX_OK", sorted(p.name for p in OUT.glob("gfx_*.png")))
