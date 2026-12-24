import math,os,sys,urllib.request,concurrent.futures as cf
import numpy as np
from PIL import Image
D=sys.argv[1]
def xy(lon,lat,z):
    n=2**z; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
def get(a):
    z,x,y=a; p=f"{D}/{z}_{x}_{y}.png"
    if not os.path.exists(p):
        for k in range(4):
            try:
                r=urllib.request.Request(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",headers={"User-Agent":"map-tool/1.0"})
                b=urllib.request.urlopen(r,timeout=40).read(); open(p,"wb").write(b); break
            except Exception as e: err=e
        else: raise err
    return a,p
def mosaic(name,w,s,e,n,z):
    x0,y0=xy(w,n,z); x1,y1=xy(e,s,z)
    X0,X1,Y0,Y1=int(x0),int(x1),int(y0),int(y1)
    todo=[(z,x,y) for x in range(X0,X1+1) for y in range(Y0,Y1+1)]
    out=np.zeros(((Y1-Y0+1)*256,(X1-X0+1)*256),np.float32)
    with cf.ThreadPoolExecutor(12) as ex:
        for (z_,x,y),p in ex.map(get,todo):
            a=np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
            out[(y-Y0)*256:(y-Y0+1)*256,(x-X0)*256:(x-X0+1)*256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
    # crop exactly (mercator pixels)
    cx0,cy0,cx1,cy1=[int(round(v)) for v in((x0-X0)*256,(y0-Y0)*256,(x1-X0)*256,(y1-Y0)*256)]
    out=out[cy0:cy1,cx0:cx1]
    np.save(f"{D}/{name}.npy",out); print(name,out.shape,len(todo),out.min(),out.max())
mosaic("region",15.5,33.6,37.5,46.2,7)
mosaic("aegean",21.6,35.0,29.6,41.4,9)
mosaic("thrace",25.6,40.2,30.0,42.4,10)
mosaic("bos",28.72,40.90,29.36,41.30,13)
mosaic("city",28.885,40.975,29.045,41.07,15)
