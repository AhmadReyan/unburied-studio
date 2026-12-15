"""Contact sheet for props/vasa_turntable.py (run with the venv python): sheet.png variant img1 img2 ..."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

out, variant, files = Path(sys.argv[1]), sys.argv[2], [Path(f) for f in sys.argv[3:]]
ims = [Image.open(f).convert("RGB") for f in files]
w, h = ims[0].size
cols = 3
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows + 40), (20, 20, 22))
d = ImageDraw.Draw(sheet)
d.text((10, 12), f"vasa:{variant}", fill=(230, 230, 230))
for i, (im, f) in enumerate(zip(ims, files)):
    x, y = (i % cols) * w, (i // cols) * h + 40
    sheet.paste(im, (x, y))
    d.text((x + 8, y + 8), f.stem, fill=(255, 255, 0))
sheet.save(out)
print("SHEET", out)
