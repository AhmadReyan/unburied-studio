import sys
from PIL import Image,ImageDraw
out,cols,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); fs=sys.argv[4:]
h=w*9//16; W=Image.new("RGB",(cols*w,-(-len(fs)//cols)*h))
for i,f in enumerate(fs):
    im=Image.open(f).convert("RGB").resize((w,h),Image.LANCZOS); ImageDraw.Draw(im).text((6,4),f.replace("\\","/").split("/")[-1][:-4],fill=(255,255,0)); W.paste(im,((i%cols)*w,i//cols*h))
W.save(out,quality=90)
