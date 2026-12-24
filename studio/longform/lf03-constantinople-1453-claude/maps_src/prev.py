import sys
from PIL import Image
O=sys.argv[1]; W=Image.new("RGB",(1920,1560))
for i,n in enumerate(sys.argv[3:]):
    a=Image.open(f"{O}/{n}_sea.jpg").convert("RGB"); l=Image.open(f"{O}/{n}_land.webp"); a.paste(l,(0,0),l); a.thumbnail((956,770)); W.paste(a,((i%2)*960,(i//2)*780))
W.save(sys.argv[2])
