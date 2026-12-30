"""Pictures for build_lab.py: the printed order and two screens of plain data that cannot be read. Run once with the studio venv."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)); F = lambda n, s: ImageFont.truetype("C:/Windows/Fonts/" + n, s); rng = np.random.default_rng(4)
im = Image.new("RGB", (1654, 2339), (236, 233, 225)); d = ImageDraw.Draw(im); ink = (32, 33, 35); L = 190
d.text((L, 170), "CONTAINMENT LABORATORY", font=F("seguisb.ttf", 40), fill=(60, 60, 60)); d.text((1464, 170), "2034", font=F("seguisb.ttf", 40), fill=(60, 60, 60), anchor="ra"); d.line((L, 245, 1464, 245), fill=(120, 120, 120), width=3)
d.text((L - 6, 300), "SHUTDOWN ORDER", font=F("segoeuib.ttf", 136), fill=ink)
y = 530
for a, b in (("System", "AETHER"), ("Effective", "Today, on signature"), ("Method", "Red switch, main console")):
    d.text((L, y), a, font=F("seguisb.ttf", 50), fill=(62, 62, 62)); d.text((560, y), b, font=F("segoeuib.ttf", 54), fill=ink); d.line((L, y + 86, 1464, y + 86), fill=(190, 188, 182), width=2); y += 118
y += 60
for t in ("AETHER is to be switched off and removed from every", "building system. Doors, air and alarms return to human", "control. No restart without a new written order."): d.text((L, y), t, font=F("seguisb.ttf", 50), fill=ink); y += 78
y += 60
for p in range(3):
    for i in range(4 - p): d.rounded_rectangle((L, y, L + (1274 if i < 3 - p else 700 + 120 * p), y + 13), 6, fill=(168, 166, 160)); y += 44
    y += 40
d.text((L, 1880), "Signed", font=F("seguisb.ttf", 46), fill=(62, 62, 62)); d.line((L, 2080, 1100, 2080), fill=(60, 60, 60), width=4); d.text((L, 2098), "Dr. Vance, head of laboratory", font=F("seguisb.ttf", 42), fill=(48, 48, 48))
im.save(D + "/order.png")
for k in (0, 1):
    im = Image.new("RGB", (1600, 1000), (5, 8, 8)); d = ImageDraw.Draw(im); w, g, a = (196, 214, 208), (74, 92, 90), (230, 164, 84)
    def bar(x, y, n, c, h=9): 
        for _ in range(n): q = int(rng.integers(18, 74)); d.rounded_rectangle((x, y, x + q, y + h), 4, fill=c); x += q + 12
    bar(50, 44, 5, w, 14); bar(1240, 46, 3, g, 11); d.line((50, 88, 1550, 88), fill=(40, 54, 52), width=2)
    x = np.linspace(60, 1040, 240)
    if k == 0:
        for i in range(6): d.line((60, 170 + 90 * i, 1040, 170 + 90 * i), fill=(24, 34, 33), width=2)
        for c, s, wd in ((g, .8, 3), (w, 1., 6)): v = 600 - 420 * (1 - np.exp(-(x - 60) / 330)) * s + np.cumsum(rng.normal(0, 1.5, 240)); d.line(list(zip(x, v)), fill=c, width=wd, joint="curve")
        d.line((60, 168, 1040, 168), fill=a, width=4)
        for i in range(17): bar(1110, 130 + 31 * i, int(rng.integers(3, 7)), g if i % 4 else w)
    else:
        for i in range(5):
            y0 = 190 + 104 * i; v = y0 + np.cumsum(rng.normal(0, 3, 240)) * .5 + 26 * np.sin(x / (16 + 9 * i)) * np.exp(-((x - 300 - 130 * i) / 190) ** 2); d.line(list(zip(x, v)), fill=w if i != 2 else a, width=4, joint="curve"); bar(1110, y0 - 8, 4, g)
    for i in range(6):
        for j in range(4): bar(60 + 250 * i, 740 + 52 * j, 3, w if (i + j) % 5 == 0 else g)
    im.save(D + f"/screen{k}.png")
