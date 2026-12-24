import numpy as np,sys
from PIL import Image
D=sys.argv[1]
ims=[]
for n in("region","aegean","thrace","bos","city"):
    a=np.load(f"{D}/{n}.npy"); 
    r=np.zeros(a.shape+(3,),np.uint8)
    land=a>0; m=np.percentile(a[land],99)
    r[...,0]=np.where(land,60+190*np.clip(a/m,0,1),0); r[...,1]=np.where(land,160,np.where(a==0,0,60)); r[...,2]=np.where(land,60,np.where(a==0,255,140))
    im=Image.fromarray(r); im.thumbnail((950,620)); ims.append(im)
W=Image.new("RGB",(1920,1900))
for i,im in enumerate(ims): W.paste(im,((i%2)*960,(i//2)*630))
W.save(f"{D}/look.png")
