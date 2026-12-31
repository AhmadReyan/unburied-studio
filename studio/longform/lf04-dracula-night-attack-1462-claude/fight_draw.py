import json, sys
from PIL import Image, ImageDraw
D = json.load(open("review/hook3/check.json"))
for sid in sys.argv[1:] or D:
    fr = D[sid]; st = 2; L = list(range(0, len(fr), st)); n = 7; W, H = 300, 169; S = Image.new("RGB", (n * W, -(-len(L) // n) * H))
    for q, f in enumerate(L):
        im = Image.new("RGB", (W * 2, H * 2), (18, 18, 28)); d = ImageDraw.Draw(im); k = W * 2 / 1920
        for i, b in enumerate(fr[f]):
            c = ((255, 90, 90), (90, 190, 255))[i]; x, y, r = [v * k for v in b["head"]]; d.ellipse((x - r, y - r, x + r, y + r), outline=c, width=3)
            for nm, P in b["pts"].items(): d.line([(p[0] * k, p[1] * k) for p in P], fill=(255, 255, 255) if nm == "blade" else c if nm[-1] != "L" else tuple(v // 2 for v in c), width=3 if nm != "spine" else 7)
        d.text((5, 5), str(f + 1), fill=(255, 255, 0)); S.paste(im.resize((W, H)), (q % n * W, q // n * H))
    S.save(f"review/hook3/stick_{sid}.png")
