"""quick look at baked maps: prev.py <maps dir> <out.png> <name> [x0 y0 x1 y1 as fractions]"""
import sys
from PIL import Image
O,out,n=sys.argv[1:4]; a=Image.open(f"{O}/{n}_sea.jpg").convert("RGB"); l=Image.open(f"{O}/{n}_land.webp"); a.paste(l,(0,0),l)
if len(sys.argv)>4: q=[float(v) for v in sys.argv[4:8]]; a=a.crop((int(q[0]*a.width),int(q[1]*a.height),int(q[2]*a.width),int(q[3]*a.height)))
a.thumbnail((1900,1500)); a.save(out)
