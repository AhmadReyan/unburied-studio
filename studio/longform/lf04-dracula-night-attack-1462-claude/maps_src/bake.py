"""LF04 map bake (adapted from LF03 maps_src/bake.py). Usage: bake.py <data dir> <out dir> wal winter cross wide common
Data dir holds <map>.npy from tiles.py, gsw.npy (JRC Global Surface Water occurrence, 20-30E 40-50N) and rivers.json (rivers.py)."""
import numpy as np, math, sys, json, os
from PIL import Image, ImageDraw
from scipy import ndimage as ni
D,OUT=sys.argv[1],sys.argv[2]; which=sys.argv[3:]
os.makedirs(OUT,exist_ok=True)
Z={"wide":(20.0,40.2,31.6,47.6,9),"wal":(21.9,43.2,29.0,46.1,10),"winter":(23.4,43.3,27.8,44.95,11),"cross":(24.2,43.45,25.6,44.15,12)}
EX={"wide":6,"wal":5.0,"winter":4.6,"cross":4.5}
def merc(lon,lat,z):
    n=256*2**z; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
def frame(name):
    w,s,e,n,z=Z[name]; x0,y0=merc(w,n,z); return round(x0),round(y0),z
def pxf(name):
    x0,y0,z=frame(name); return lambda lon,lat:(merc(lon,lat,z)[0]-x0,merc(lon,lat,z)[1]-y0)
def noise(shape,scale,seed,octs=4):
    r=np.random.default_rng(seed); o=np.zeros(shape,np.float32); amp=1
    for k in range(octs):
        s=max(2,scale/2**k); g=r.random((int(shape[0]/s)+4,int(shape[1]/s)+4)).astype(np.float32)
        yy=np.arange(shape[0],dtype=np.float32)/s+1; xx=np.arange(shape[1],dtype=np.float32)/s+1
        z=ni.zoom(g,s,order=1)[:shape[0],:shape[1]] if s<6 else ni.map_coordinates(g,np.meshgrid(yy,xx,indexing="ij"),order=2,output=np.float32)
        o+=amp*(z-.5); amp*=.5
    return o/o.std()
def ramp(v,stops):
    xs=[s[0] for s in stops]; return np.stack([np.interp(v,xs,[s[1][c] for s in stops]) for c in range(3)],-1).astype(np.float32)
LAND=[(0,(172,172,112)),(.10,(182,174,114)),(.25,(178,164,106)),(.45,(156,140,96)),(.7,(146,124,98)),(.88,(176,164,150)),(1,(232,228,222))]
SNOW=[(0,(196,204,210)),(.3,(208,214,218)),(.6,(198,204,212)),(1,(236,240,244))]
def water(name,H,W,a):
    """True where the Danube (with its islands) or the sea is. Modern reservoirs on other rivers are dropped."""
    x0,y0,z=frame(name); n=256*2**z
    g=np.load(f"{D}/gsw.npy",mmap_mode="r")
    lon=(np.arange(W)+.5+x0)/n*360-180; lat=np.degrees(np.arctan(np.sinh(math.pi*(1-2*(np.arange(H)+.5+y0)/n))))
    ci=((lon-20)*4000).astype(int); ri=((50-lat)*4000).astype(int)
    step=max(1,int(round(360/n*4000))); m=np.zeros((H,W),np.float32); k=0
    for dy in range(-(step//2),step-step//2):
        for dx in range(-(step//2),step-step//2):
            v=g[np.clip(ri+dy,0,39999)][:,np.clip(ci+dx,0,39999)]; m+=((v>45)&(v<=100)); k+=1
    m/=k; m[:,(ci<0)|(ci>=40000)]=0
    sea=a<=(-.5 if name=="wide" else -30)
    if name=="wide": sea=ni.binary_opening(sea,iterations=2); lab,_=ni.label(sea); sz=np.bincount(lab.ravel()); sea&=sz[lab]>4000
    riv=ni.gaussian_filter(m,.6)>(.30 if name=="wide" else .42)
    # Danube: everything that touches the OSM centre line, joined over the modern dams
    P=pxf(name); im=Image.new("L",(W,H)); d=ImageDraw.Draw(im); lw={"wide":3,"wal":4,"winter":7,"cross":14}[name]
    for w_ in json.load(open(f"{D}/rivers.json",encoding="utf8"))["danube"]:
        nm=w_["n"]
        if "anal" in nm or ("Bra" in nm and "Borcea" not in nm): continue   # canals and small side arms
        d.line([P(*q) for q in w_["p"]],fill=255,width=lw)
    line=np.asarray(im)>0
    allw=riv|line|sea; lab,_=ni.label(allw,np.ones((3,3))); keep=np.zeros(lab.max()+1,bool); keep[np.unique(lab[line|sea])]=True; keep[0]=False
    w_=keep[lab]
    # keep only water near the line (drops lakes and lower courses of side rivers that touch it), or the sea
    near=ni.distance_transform_edt(~line)<{"wide":7,"wal":17,"winter":32,"cross":60}[name]
    bs=np.zeros((H,W),bool)
    if name=="wal":   # the Black Sea coast and lagoons, east of Dobruja
        im=Image.new("L",(W,H)); ImageDraw.Draw(im).polygon([P(*q) for q in[(28.52,43.1),(28.52,43.6),(28.6,44.1),(28.62,44.45),(28.78,44.75),(28.9,45.0),(29.2,45.0),(29.2,43.1)]],fill=255); bs=(np.asarray(im)>0)&((m>.4)|(a<=-1))
    out=(w_&near)|sea|bs
    return ni.gaussian_filter(out.astype(np.float32),.8)>.45
def trib(name,W,H):
    P=pxf(name); im=Image.new("L",(W,H)); d=ImageDraw.Draw(im); R=json.load(open(f"{D}/rivers.json",encoding="utf8")); u={"wide":.55,"wal":1,"winter":1.9,"cross":3.4}[name]
    for w_ in R["big"]+R["south"]:
        k=1.0
        if any(s in w_["n"] for s in("Olt","Siret","Prut","Mureș","Марица","Meriç","Έβρος")): k=1.9
        elif any(s in w_["n"] for s in("Jiu","Argeș","Ialomița","Buzău","Искър","Янтра","Тунджа")): k=1.45
        d.line([P(*q) for q in w_["p"]],fill=255,width=max(1,round(2.4*u*k)),joint="curve")
    return ni.gaussian_filter(np.asarray(im).astype(np.float32)/255,.7)
def forest(H,W,dens,seed,size):
    """small tree dots, denser where dens (0..1) is high: decoration, not a survey"""
    r=np.random.default_rng(seed); n=int(H*W/(size*size*1.1)); y=r.integers(0,H,n); x=r.integers(0,W,n); ok=r.random(n)<dens[y,x]; y,x=y[ok],x[ok]
    b=np.zeros((H,W),np.float32); np.add.at(b,(y,x),1.0)
    s=size*.30; k=2*math.pi*s*s
    dot=np.clip(ni.gaussian_filter(b,s)*k*1.25,0,1)
    o=max(1,int(round(size*.28))); hi=np.clip(ni.gaussian_filter(np.roll(np.roll(b,-o,0),-o,1),s*.62)*k*.42,0,1); sh=np.clip(ni.gaussian_filter(np.roll(np.roll(b,o+1,0),o+1,1),s)*k,0,1)
    return dot,hi,sh
def bake(name):
    snow=name=="winter"
    w,s,e,n,z=Z[name]; a=np.load(f"{D}/{name}.npy"); H,W=a.shape; P=pxf(name)
    mpp=156543.03*math.cos(math.radians((s+n)/2))/2**z
    wat=water(name,H,W,a); land=~wat
    if name=="cross":                       # low islands and sand banks stay, specks go
        lab,_=ni.label(land); sz=np.bincount(lab.ravel()); land&=sz[lab]>260
    soft=ni.gaussian_filter(land.astype(np.float32),.8)
    el=np.maximum(a,0); ex=EX[name]
    e2=ni.gaussian_filter(el,{"wide":.8,"wal":1.0,"winter":1.6,"cross":3.2}[name]); gy,gx=np.gradient(e2,mpp)
    big=ni.gaussian_filter(el,9); by,bx=np.gradient(big,mpp); gx=(gx+.8*bx)*ex; gy=(gy+.8*by)*ex   # broad forms read at a distance
    nz=1/np.sqrt(gx*gx+gy*gy+1); sh=0
    for az,wt in((315,.62),(270,.2),(10,.18)):
        A=math.radians(az); lx,ly=math.sin(A),-math.cos(A); al=math.radians(42)
        sh=sh+wt*np.clip((-gx*lx-gy*ly)*nz*math.cos(al)+nz*math.sin(al),0,1)
    sh/=math.sin(math.radians(42)); del nz,bx,by,big
    ref=2150 if name in("wal","wide") else 420
    t=np.clip(el/ref,0,1)**.62; t=np.clip(t+.02*noise((H,W),120,3,4),0,1)
    col=ramp(t,SNOW if snow else LAND)
    if not snow:
        pl=np.clip(1-t*2.2,0,1)*np.clip(.5+.4*noise((H,W),220,9,5),0,1); col=col*(1-.40*pl[...,None])+np.array([126,142,82],np.float32)*(.40*pl[...,None])
    size={"wide":3.6,"wal":4.0,"winter":7,"cross":11}[name]
    n2=noise((H,W),{"wide":70,"wal":120,"winter":190,"cross":330}[name],21,4); slope=np.hypot(gx,gy)/ex
    hill=np.interp(el,[60,180,420,1350,1650,1750],[0,.25,.8,.85,.35,0]) if name in("wal","wide") else np.interp(slope,[0,.05,.12],[.1,.35,.7])
    dens=np.clip(hill*(.75+.35*n2)+np.clip((n2-.55)*.9,0,.75)*(el<400),0,.92)*ni.binary_erosion(land,iterations=int(size)); 
    dot,hi,shd_=forest(H,W,dens,1462,size)
    col*=(1-.40*shd_*(1-dot))[...,None]
    tc=np.array([92,100,104],np.float32) if snow else np.array([72,92,52],np.float32); hc=np.array([214,222,228],np.float32) if snow else np.array([122,138,74],np.float32)
    col=col*(1-.72*dot[...,None])+tc*(.72*dot[...,None]); col=col*(1-.55*(hi*dot)[...,None])+hc*(.55*(hi*dot)[...,None])
    f=np.clip(.26+.76*sh,.20,1.36)[...,None]
    shade=np.array([.96,.98,1.10],np.float32)*(1-f)+np.array([1,1,1],np.float32)*f
    col=col*f*np.clip(shade,0,1.2); col=col*(1+.028*noise((H,W),3,11,2)[...,None])
    U=max(W,H)/3700
    tr=trib(name,W,H)[...,None]; bank=np.clip(ni.gaussian_filter(tr[...,0],2.2*U)*2,0,1)[...,None]
    col=col*(1-.34*bank); wc=np.array([176,196,208],np.float32) if snow else np.array([74,122,134],np.float32); col=col*(1-.92*tr)+wc*.92*tr
    din=ni.distance_transform_edt(land); dout=ni.distance_transform_edt(~land)
    rim=np.exp(-(din/(5*U))**1.2)[...,None]; col=col*(1-.26*rim)+(np.array([236,240,244],np.float32) if snow else np.array([240,222,172],np.float32))*.26*rim
    ink=(np.exp(-((din-1.2)/1.3)**2)*land)[...,None]; col=col*(1-.62*ink)+np.array([38,34,32],np.float32)*.62*ink
    off=int(4*U); shw=ni.gaussian_filter(np.roll(np.roll(land.astype(np.float32),off,0),off,1),3*U)*.5*(1-soft)
    al=soft+(1-soft)*shw; deep=np.array([10,24,32],np.float32)
    rgb=np.where(soft[...,None]>.02,col,deep); rgb=(rgb*soft[...,None]+deep*((1-soft)*shw)[...,None])/np.maximum(al,1e-3)[...,None]
    Image.fromarray(np.dstack([np.clip(rgb,0,255),al*255]).astype(np.uint8),"RGBA").save(f"{OUT}/{name}_land.webp",quality=86,method=4)
    # water
    if snow:   # river ice: pale, with darker leads and long cracks
        v=noise((H,W),90,33,5); sea=ramp(np.clip(.5+.28*v,0,1),[(0,(112,136,152)),(.4,(150,172,184)),(1,(186,204,212))]); cr=np.exp(-(np.abs(noise((H,W),46,35,3))/.05)**2)[...,None]; sea=sea*(1-.35*cr)+np.array([232,240,244],np.float32)*.35*cr
    else:
        dep=np.clip(ni.gaussian_filter(-np.minimum(a,0),3)/1600,0,1)**.6; dep=np.maximum(dep,np.clip(dout/(120*U),0,.35)*(a<=0))
        sea=ramp(dep,[(0,(58,106,120)),(.18,(48,90,106)),(.5,(34,70,88)),(1,(20,46,62))]); gl=np.exp(-dout/(8*U)); sea+=np.array([70,70,54],np.float32)*(gl*.5)[...,None]
        sea*=1+.05*noise((H,W),340,21,4)[...,None]
    # only a tight strip is needed at full quality; JPEG keeps it small
    Image.fromarray(np.clip(sea,0,255).astype(np.uint8)).save(f"{OUT}/{name}_sea.jpg",quality=86)
    x0,y0,_=frame(name); print(name,dict(zoom=z,x0=x0,y0=y0,w=W,h=H),"mpp",round(mpp,1),flush=True)
    if name=="wal": districts(land,P,W,H)
    if name=="wide": wideland(land,P,W,H)
CREST=[(22.05,44.62),(22.42,44.71),(22.52,44.95),(22.62,45.2),(22.9,45.32),(23.38,45.29),(23.6,45.36),(24.0,45.5),(24.28,45.54),(24.62,45.61),(25.0,45.59),(25.25,45.53),(25.36,45.44),(25.47,45.43),(25.58,45.49),(25.95,45.52),(26.2,45.52),(26.42,45.64),(26.55,45.78),(26.9,45.82),(27.2,45.66),(27.38,45.58),(27.62,45.47),(28.05,45.40),(28.2,45.42)]
SOUTH=[(28.25,45.3),(28.25,44.7),(28.1,44.2),(27.3,43.95),(26.2,43.6),(25.2,43.4),(24.0,43.45),(22.7,43.7),(22.4,44.3)]
def wall(P,land,h,w,k):
    """Wallachia about 1462, simplified: north of the Danube, up to the mountain crest, east to the Milcov and Siret."""
    im=Image.new("L",(w,h)); ImageDraw.Draw(im).polygon([(P(*q)[0]/k,P(*q)[1]/k) for q in CREST+SOUTH],fill=255); m=np.asarray(im)>0
    L=land[:h*k:k,:w*k:k]; lab,_=ni.label(ni.binary_erosion(L)&m); keep=np.zeros((h,w),bool); at=lambda lo,la: lab[int(P(lo,la)[1]/k),int(P(lo,la)[0]/k)]
    south=at(25.2,43.5)
    for q in((25.6,44.6),(27.75,44.35),(27.95,44.7),(28.0,44.95),(27.6,44.25)):   # the country, and the marsh islands between the river arms
        v=at(*q)
        if v and v!=south: keep|=lab==v
    return ni.binary_dilation(keep,iterations=2)&L&m
SEEDS=[(22.95,44.75),(23.35,45.08),(23.35,44.2),(23.85,44.75),(24.05,45.2),(24.35,44.15),(24.75,44.5),(24.85,45.15),(25.35,44.05),(25.4,44.95),(25.25,44.45),(25.95,45.1),(26.1,44.4),(26.75,45.25),(26.95,44.55),(27.3,45.3),(27.5,44.9)]
def districts(land,P,W,H):
    """R = district number*14 (0 = outside), G = distance from the middle of the district outwards (0..255), B = border line. ILLUSTRATIVE shapes."""
    k=3; h,w=H//k,W//k; m=wall(P,land,h,w,k); yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    wx=16*noise((h,w),110,5,5); wy=16*noise((h,w),110,6,5); ds=[]
    for lo,la in SEEDS:
        c=P(lo,la); ds.append(np.hypot(xx+wx-c[0]/k,(yy+wy-c[1]/k)*1.12))
    ds=np.stack(ds); idx=ds.argmin(0); lab=np.where(m,idx+1,0)
    e=np.zeros((h,w),bool); e[1:]|=lab[1:]!=lab[:-1]; e[:,1:]|=lab[:,1:]!=lab[:,:-1]; e&=m
    B=np.clip(ni.gaussian_filter(e.astype(np.float32),.8)*2.2,0,1)
    g=ds.min(0)+7*noise((h,w),24,8,3); G=np.zeros((h,w),np.float32)
    for i in range(1,len(SEEDS)+1):
        q=lab==i; lo,hi=g[q].min(),g[q].max(); G[q]=(g[q]-lo)/(hi-lo)
    Image.fromarray(np.dstack([lab*14,G*255,B*255]).astype(np.uint8)).save(f"{OUT}/wal_districts.png",optimize=True); print("districts",w,h,[int((lab==i+1).sum()) for i in range(len(SEEDS))])
def wideland(land,P,W,H):
    k=3; h,w=H//k,W//k; m=wall(P,land,h,w,k); s=ni.gaussian_filter(m.astype(np.float32),1.2)
    d=ni.distance_transform_edt(m); rim=np.exp(-(d/7)**2)*m
    Image.fromarray(np.dstack([s*255,rim*255,ni.gaussian_filter(m.astype(np.float32),16)*255]).astype(np.uint8)).save(f"{OUT}/wide_wallachia.png",optimize=True)
def common():
    import shutil
    src=os.path.join(OUT,"..","..","constantinople","maps")
    for f in("ripple1.webp","ripple2.webp","clouds.webp","paper.jpg"): shutil.copy(os.path.join(src,f),OUT)
if "winter" in which and not os.path.exists(f"{D}/winter.npy"): raise SystemExit("run tiles.py winter first")
if which[0]=="masks":     # only the Wallachia outline and districts, from the finished pictures
    for n,fn in(("wal",districts),("wide",wideland)):
        a=np.asarray(Image.open(f"{OUT}/{n}_land.webp"))[...,3]>150; fn(a,pxf(n),a.shape[1],a.shape[0])
    which=[]
for n in which: common() if n=="common" else bake(n)
