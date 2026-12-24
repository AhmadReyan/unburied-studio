import numpy as np, math, sys, json, os
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ni
D,OUT=sys.argv[1],sys.argv[2]; which=sys.argv[3:]
os.makedirs(OUT,exist_ok=True)
Z={"region":(15.2,33.6,37.2,46.2,8),"aegean":(21.6,35.0,29.6,41.4,9),"thrace":(25.6,40.2,30.0,42.4,10),"bos":(28.72,40.90,29.36,41.30,13),"city":(28.885,40.975,29.045,41.07,15)}
def merc(lon,lat,z):
    n=256*2**z; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
def pxf(name):
    w,s,e,n,z=Z[name]; x0,y0=merc(w,n,z); x0,y0=round(x0),round(y0)
    return lambda lon,lat:(merc(lon,lat,z)[0]-x0,merc(lon,lat,z)[1]-y0)
def noise(shape,scale,seed,octs=4):
    r=np.random.default_rng(seed); o=np.zeros(shape,np.float32); amp=1
    for k in range(octs):
        s=max(2,scale/2**k); g=r.random((int(shape[0]/s)+4,int(shape[1]/s)+4)).astype(np.float32)
        z=ni.zoom(g,s,order=3)[:shape[0],:shape[1]]; o+=amp*(z-.5); amp*=.5
    return o/o.std()
def ramp(v,stops):
    xs=[s[0] for s in stops]; return np.stack([np.interp(v,xs,[s[1][c] for s in stops]) for c in range(3)],-1).astype(np.float32)
LAND=[(0,(176,172,118)),(.12,(188,176,120)),(.3,(194,168,112)),(.55,(176,138,92)),(.8,(166,128,96)),(1,(222,206,184))]
CITY_WALL=[(40.9880,28.9196),(40.9890,28.9202),(40.9915,28.9219),(40.9942,28.9221),(41.0000,28.9205),(41.0061,28.9218),(41.0141,28.9221),(41.0192,28.9244),(41.0242,28.9291),(41.0287,28.9340),(41.0306,28.9356),(41.0334,28.9400),(41.0365,28.9394),(41.0390,28.9410),(41.0412,28.9428)]
def bake(name):
    w,s,e,n,z=Z[name]; a=np.load(f"{D}/{name}.npy"); H,W=a.shape; P=pxf(name)
    mpp=156543.03*math.cos(math.radians((s+n)/2))/2**z
    if name in("city","bos"):
        a=ni.gaussian_filter(a,3 if name=="city" else 1.2)
        land=a>(1.2 if name=="city" else .8)
    else: land=ni.gaussian_filter(a,.7)>.4
    # clean specks
    lab,k=ni.label(land); sz=np.bincount(lab.ravel()); land&=(sz[lab]>(400 if name in("city","bos") else 10))
    lab,k=ni.label(~land); sz=np.bincount(lab.ravel()); land|=(~land)&(sz[lab]<(4000 if name=="city" else 900 if name!="region" else 250))
    if name=="city":
        # MEDIEVAL SHORE, APPROXIMATE: the modern coast roads and quays along the Marmara, the Golden Horn and Galata are fill.
        # We trim about 55 m off those shores and open the small Kontoskalion harbour. (The DEM predates the 2013 Yenikapi fill.)
        im=Image.new("L",(W,H)); d=ImageDraw.Draw(im)
        d.polygon([P(*q) for q in[(28.9195,40.984),(28.9195,41.0),(28.93,41.03),(28.938,41.047),(28.965,41.040),(28.975,41.034),(28.992,41.036),(28.996,41.0),(28.98,40.99),(28.95,40.985)]],fill=255)
        dist=ni.distance_transform_edt(land); cut=(np.asarray(im)>0)&(dist<55/mpp)
        land&=~cut
        c=P(28.9625,41.0035); yy,xx=np.mgrid[0:H,0:W]; land&=~(((xx-c[0])/34)**2+((yy-c[1])/26)**2<1)
        land=ni.gaussian_filter(land.astype(np.float32),5)>.5
    soft=ni.gaussian_filter(land.astype(np.float32),.8)
    el=np.where(land,np.maximum(a,0),0)
    # relief: three-light hillshade
    ex={"region":7,"aegean":4.2,"thrace":7,"bos":3.4,"city":3.2}[name]
    e2=ni.gaussian_filter(el,1.0)
    if name=="city": e2=e2+ni.gaussian_filter(noise((H,W),46,5,4),2)*.7*land
    gy,gx=np.gradient(e2,mpp); gx*=ex; gy*=ex
    nz=1/np.sqrt(gx*gx+gy*gy+1); sh=0
    for az,wt in((315,.62),(270,.2),(10,.18)):
        A=math.radians(az); lx,ly=math.sin(A),-math.cos(A); al=math.radians(42)
        sh=sh+wt*np.clip((-gx*lx-gy*ly)*nz*math.cos(al)+nz*math.sin(al),0,1)
    sh=sh/math.sin(math.radians(42))
    ref=np.percentile(el[land],98.5); t=np.clip(el/ref,0,1)**.8
    t=np.clip(t+.035*noise((H,W),120,3,4),0,1)
    col=ramp(t,LAND if name in('region','aegean') else LAND[:4]+[(.8,(172,136,96)),(1,(190,160,118))])
    # vegetation wash in low, gentle ground
    veg=np.clip(1-t*1.9,0,1)*np.clip(.5+.4*noise((H,W),200,9,5),0,1)
    col=col*(1-.42*veg[...,None])+np.array([128,140,84],np.float32)*(.42*veg[...,None])
    f=np.clip(.30+.72*sh,.24,1.34)[...,None]
    shade=np.array([.97,.98,1.08],np.float32)*(1-f)+np.array([1,1,1],np.float32)*f
    col=col*f*np.clip(shade,0,1.2)
    col=col*(1+.030*noise((H,W),3,11,2)[...,None]); col*=1.04
    din=ni.distance_transform_edt(land); dout=ni.distance_transform_edt(~land)
    U=max(W,H)/3700
    # warm light rim just inside the coast, then ink line
    rim=np.exp(-(din/(7*U))**1.2)[...,None]; col=col*(1-.30*rim)+np.array([240,222,172],np.float32)*.30*rim
    ink=np.exp(-((din-1.2)/1.5)**2)*land; col=col*(1-.62*ink[...,None])+np.array([44,34,26],np.float32)*.62*ink[...,None]
    if name=="city": col=fabric(col,land,P,W,H)
    # shadow of the land on the water
    off=int(6*U); shd=ni.gaussian_filter(np.roll(np.roll(land.astype(np.float32),off,0),off,1),4*U)*.55*(1-soft)
    al=soft+(1-soft)*shd
    rgb=np.where(soft[...,None]>.02,col,np.array([10,24,32],np.float32))
    rgb=(rgb*soft[...,None]+np.array([10,24,32],np.float32)*((1-soft)*shd)[...,None])/np.maximum(al,1e-3)[...,None]
    img=Image.fromarray(np.dstack([np.clip(rgb,0,255),al*255]).astype(np.uint8),"RGBA")
    img.save(f"{OUT}/{name}_land.webp",quality=88,method=4)
    # sea
    if name in("region","aegean","thrace"): dep=np.clip(ni.gaussian_filter(-np.minimum(a,0),3)/({"region":2400,"aegean":1200,"thrace":1300}[name]),0,1)**.6
    else: dep=np.clip(dout/(420*U),0,1)**.7
    sea=ramp(dep,[(0,(70,112,120)),(.18,(52,92,106)),(.5,(34,70,88)),(1,(20,46,62))])
    gl=np.exp(-dout/(26*U)); g2=np.exp(-dout/(90*U))
    sea+=np.array([92,88,66],np.float32)*(gl*.62)[...,None]+np.array([36,46,40],np.float32)*(g2*.55)[...,None]
    for k,r0 in enumerate((13,27,43)):  # engraved water lines
        ln=np.exp(-((dout-r0*U)/(1.3*U))**2)*(.30-.08*k); sea+=np.array([210,220,196],np.float32)*ln[...,None]*.42
    sea*=1+.05*noise((H,W),340,21,4)[...,None]
    Image.fromarray(np.clip(sea,0,255).astype(np.uint8)).save(f"{OUT}/{name}_sea.jpg",quality=88)
    print(name,W,H,"mpp",round(mpp,2),"ref",ref)
    if name=="city": np.save(f"{D}/city_land.npy",land)
    if name=="region": states(land,P,W,H)
    return land
def fabric(col,land,P,W,H):
    """Houses, churches, gardens inside the walls and in Galata: decoration, NOT a survey. The 15th-century city was half empty,
    with fields between clusters of houses, so clusters thin out toward the land walls."""
    r=np.random.default_rng(1453)
    peri=Image.new("L",(W,H)); d=ImageDraw.Draw(peri)
    d.polygon([P(lo,la) for la,lo in CITY_WALL]+[P(28.965,41.034),P(28.976,41.0205),P(28.995,41.02),P(28.99,40.995),P(28.93,40.984)],fill=255)
    ins=(np.asarray(peri)>0)&land; ins=ni.distance_transform_edt(ins)>26
    g=Image.new("L",(W,H)); d=ImageDraw.Draw(g)
    d.polygon([P(*q) for q in[(28.9685,41.0245),(28.9742,41.0259),(28.9815,41.0258),(28.982,41.021),(28.969,41.021)]],fill=255)
    gal=(np.asarray(g)>0)&land; gal=ni.distance_transform_edt(gal)>10
    im=Image.fromarray(np.clip(col,0,255).astype(np.uint8)); d=ImageDraw.Draw(im,"RGBA")
    # fields
    n1=noise((H,W),70,77,3)
    for _ in range(2600):
        x,y=r.integers(0,W),r.integers(0,H)
        if not ins[y,x]: continue
        lon=28.885+x/W*.16; 
        if r.random()<np.clip((lon-28.925)/.06,0,1)**.7: continue
        an=r.random()*3.14; a_,b_=r.integers(16,40),r.integers(10,22); c,s_=math.cos(an),math.sin(an)
        q=[(x+c*u*a_-s_*v*b_,y+s_*u*a_+c*v*b_) for u,v in((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
        d.polygon(q,fill=[(120,134,70,60),(168,150,84,64),(98,116,62,64)][r.integers(3)])
        for k in range(-3,4):
            v=k/7; d.line([(x-c*a_*.5-s_*v*b_,y-s_*a_*.5+c*v*b_),(x+c*a_*.5-s_*v*b_,y+s_*a_*.5+c*v*b_)],fill=(70,70,36,46),width=1)
    items=[]
    centers=[(28.9790,41.0095,1),(28.9700,41.0125,1),(28.9640,41.0100,.9),(28.9700,41.0055,.7),(28.9560,41.0220,.8),(28.9490,41.0195,.7),(28.9470,41.0310,.8),(28.9425,41.0360,.8),(28.9380,41.0290,.4),(28.9280,41.0200,.35),(28.9240,40.9945,.45),(28.9350,41.0010,.4),(28.9470,41.0055,.5),(28.9600,41.0170,.9),(28.9840,41.0070,.8),(28.9330,41.0110,.3)]
    for lo,la,wt in centers:
        cx,cy=P(lo,la)
        for _ in range(int(330*wt)):
            x,y=cx+r.normal()*84,cy+r.normal()*66
            if 0<=x<W and 0<=y<H and ins[int(y),int(x)]: items.append((y,x,0))
    cx,cy=P(28.975,41.0238)
    for _ in range(1350):
        x,y=cx+r.normal()*130,cy+r.normal()*50
        if 0<=x<W and 0<=y<H and gal[int(y),int(x)]: items.append((y,x,0))
    for _ in range(9000):
        x,y=r.integers(0,W),r.integers(0,H)
        if land[y,x] and (ins[y,x] and r.random()<.8 or not ins[y,x] and n1[y,x]>.55): items.append((float(y),float(x),1))
    items.sort()
    for y,x,k in items:
        if k==1:
            R=r.integers(3,6); d.ellipse([x-R+3,y-R+3,x+R+4,y+R+3],fill=(20,22,12,80)); g_=int(r.integers(-10,14))
            d.ellipse([x-R,y-R,x+R,y+R],fill=(74+g_,92+g_,48+g_//2,235)); d.ellipse([x-R*.7,y-R*.8,x+R*.2,y],fill=(112+g_,126+g_,66,200)); continue
        an=.5*math.sin(x/130)+.6*math.cos(y/110)+r.normal()*.22+(1.57 if r.random()<.4 else 0); a_,b_=r.integers(7,14),r.integers(6,10); c,s_=math.cos(an),math.sin(an)
        R=lambda u,v:(x+c*u*a_-s_*v*b_,y+s_*u*a_+c*v*b_)
        d.polygon([(px+4,py+4) for px,py in(R(-.5,-.5),R(.5,-.5),R(.5,.5),R(-.5,.5))],fill=(24,16,10,110))
        k=int(r.integers(-20,20)); T=((186,134,100),(136,90,66)) if r.random()<.62 else ((196,170,134),(146,118,86)); 
        d.polygon([R(-.5,-.5),R(.5,-.5),R(.5,0),R(-.5,0)],fill=tuple(v+k for v in T[0])+(255,)); d.polygon([R(-.5,0),R(.5,0),R(.5,.5),R(-.5,.5)],fill=tuple(v+k for v in T[1])+(255,))
    return np.asarray(im).astype(np.float32)
def states(land,P,W,H):
    """Borders about 1452, SIMPLIFIED. R = Ottoman (value = order in which the wash arrives), G = Byzantine."""
    h,w=H//2,W//2
    def poly(ps):
        im=Image.new("L",(w,h)); ImageDraw.Draw(im).polygon([(P(*q)[0]/2,P(*q)[1]/2) for q in ps],fill=255); return np.asarray(im)>0
    L=land[:h*2:2,:w*2:2]
    eu=poly([(29.3,41.6),(28.4,42.6),(28.6,43.6),(29.8,45.1),(28.9,45.25),(28.1,45.2),(27.9,44.2),(27.3,44.1),(26.0,43.75),(25.2,43.68),(24.2,43.72),(23.2,43.83),(22.9,43.98),(22.55,43.75),(22.4,43.3),(22.45,42.8),(21.9,42.35),(21.3,42.2),(20.9,42.1),(20.75,41.6),(20.5,41.15),(20.1,40.95),(19.6,40.75),(19.2,40.6),(19.2,40.2),(19.95,39.75),(20.15,39.55),(20.7,39.0),(20.7,38.75),(21.1,38.3),(21.9,38.33),(22.45,38.32),(22.75,38.5),(23.1,38.72),(23.05,38.9),(23.4,39.25),(23.9,39.8),(24.6,40.05),(24.3,40.5),(24.7,40.85),(25.9,40.7),(26.1,40.3),(25.95,39.95),(26.4,40.1),(27.0,40.6),(27.6,40.85),(28.05,40.95),(28.05,41.2),(28.6,41.42),(29.3,41.45)])
    asia=poly([(29.02,41.02),(29.14,41.12),(29.10,41.25),(29.6,41.4),(31.0,41.4),(32.2,41.62),(32.25,41.35),(32.95,41.15),(34.2,41.1),(35.0,41.45),(35.45,41.8),(36.4,41.6),(37.4,41.3),(37.4,39.6),(36.3,39.3),(35.0,39.35),(33.8,39.25),(32.8,38.9),(31.9,38.4),(31.55,37.7),(31.75,37.2),(31.9,36.6),(30.7,36.1),(29.6,35.9),(28.4,36.45),(27.95,36.55),(27.2,36.9),(26.9,37.6),(26.95,37.9),(26.2,38.15),(26.15,38.7),(26.75,38.95),(26.55,39.28),(25.9,39.45),(26.0,39.95),(26.6,40.35),(27.4,40.75),(28.9,40.7),(29.0,40.85)])
    yy,xx=np.mgrid[0:h,0:w]; ex=np.zeros((h,w),bool)
    for lo,la,rr in((26.76,38.66,11),(27.42,37.04,10),(26.08,40.73,9)):  # Phocaea (Genoese), Bodrum (Knights of Rhodes), Ainos (Gattilusio)
        qx,qy=P(lo,la); ex|=np.hypot(xx-qx/2,yy-qy/2)<rr
    lab,_=ni.label(L); isl=np.bincount(lab.ravel()); big=isl[lab]>9000     # Aegean and Marmara islands stay unshaded
    ott=(eu|asia)&~ex&L&big
    byz=poly([(28.05,40.9),(28.05,41.2),(28.6,41.42),(29.05,41.32),(29.12,41.2),(29.05,41.08),(29.02,41.03),(29.0,40.95)])&L
    byz|=poly([(27.68,42.62),(27.78,42.62),(27.78,42.74),(27.68,42.74)])&L  # Mesembria
    mo=poly([(21.0,38.15),(21.75,38.34),(22.3,38.25),(22.95,37.98),(23.05,37.9),(23.05,37.72),(22.62,37.66),(22.75,37.38),(23.0,37.25),(23.3,36.4),(22.4,36.3),(22.0,36.7),(21.98,36.98),(21.75,36.93),(21.55,37.1),(21.0,37.6)])&L&big
    yy,xx=np.mgrid[0:h,0:w]; cx,cy=P(28.97,41.02); mx,my=P(22.3,37.4)
    d1=np.hypot(xx-cx/2,yy-cy/2); d2=np.hypot(xx-mx/2,yy-my/2)*1.25
    sm=lambda m:(ni.gaussian_filter(m.astype(np.float32),5)>.5)
    byz=(sm(byz|~L)&L&ni.binary_dilation(byz,iterations=4)); ott=ott&~byz
    dd=np.minimum(d1,d2); dd=1-np.clip(dd/760,0,1); dd=dd+.05*noise((h,w),60,4,4); dd=(dd-dd[ott].min())/(np.ptp(dd[ott]))
    R=np.where(ott,1+np.clip(dd,0,1)*254,0); G=np.where(byz,255,np.where(mo,170,0))
    # border line: B = ottoman edge that is a LAND border
    er=ott&~ni.binary_erosion(ott,iterations=2); nearsea=ni.binary_dilation(~L,iterations=4); B=np.where(er&~nearsea,255,0)
    Image.fromarray(np.dstack([R,G,B]).astype(np.uint8)).save(f"{OUT}/region_states.png",optimize=True)
def common():
    # seamless ripples via periodic FFT noise ridges
    def per(n,f0,f1,seed,stretch=1.9):
        r=np.random.default_rng(seed); F=np.fft.fft2(r.normal(size=(n,n))); k=np.fft.fftfreq(n)*n; kx,ky=np.meshgrid(k,k); q=np.hypot(kx*stretch,ky)
        F*=np.exp(-((q-f0)/f1)**2); v=np.fft.ifft2(F).real; return v/v.std()
    for i,(f0,f1,sd) in enumerate(((22,8,1),(34,12,2))):
        v=per(768,f0,f1,sd)+.5*per(768,f0*1.9,f1*2,sd+9); c=np.clip(1-np.abs(v)*1.5,0,1)**2.2*np.clip(.55+.5*per(768,3,2,sd+20,1),0,1)
        Image.fromarray(np.dstack([np.full((768,768,3),(226,240,232)),c*150]).astype(np.uint8),"RGBA").save(f"{OUT}/ripple{i+1}.webp",quality=80)
    v=per(1024,3,2.2,40,1)+.45*per(1024,8,4,41,1); c=np.clip((v-.15)*.55,0,1); c=c*c*(3-2*c)
    Image.fromarray(np.dstack([np.full((1024,1024,3),(12,16,26)),c*120]).astype(np.uint8),"RGBA").save(f"{OUT}/clouds.webp",quality=70)
    g=np.random.default_rng(3); H,W=1080,1920
    n=.5*noise((H,W),2,1,1)+.5*noise((H,W),9,2,2)+.7*noise((H,W),300,5,4); fib=ni.gaussian_filter(g.normal(size=(H,W)),(0.6,7)); fib/=fib.std()
    v=128+n*7+fib*5
    Image.fromarray(np.clip(np.dstack([v+4,v,v-6]),0,255).astype(np.uint8)).save(f"{OUT}/paper.jpg",quality=82)
for n in which: common() if n=="common" else bake(n)
