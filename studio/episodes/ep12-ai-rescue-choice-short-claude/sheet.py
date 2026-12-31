"""python sheet.py out.jpg a.png b.png ...  one row of pictures, 300 px wide each"""
import sys
from PIL import Image
n = sys.argv[2:]; o = Image.new("RGB", (302 * len(n), 533))
for i, x in enumerate(n): o.paste(Image.open(x).convert("RGB").resize((300, 533)), (i * 302, 0))
o.save(sys.argv[1], quality=92)
