import numpy as np, math, sys
D,out=sys.argv[1],sys.argv[2]
Z={"region":(15.2,33.6,37.2,46.2,8,4005,3004),"aegean":(21.6,35.0,29.6,41.4,9,2913,2968),"thrace":(25.6,40.2,30.0,42.4,10,3204,2133),"bos":(28.72,40.90,29.36,41.30,13,3728,3092),"city":(28.885,40.975,29.045,41.07,15,3729,2934)}
def merc(lon,lat,z):
    n=256*2**z; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
def inv(x,y,z):
    n=256*2**z; return x/n*360-180, math.degrees(math.atan(math.sinh(math.pi*(1-2*y/n))))
O={k:tuple(round(v) for v in merc(a[0],a[3],a[4])) for k,a in Z.items()}
P=lambda lon,lat:(merc(lon,lat,15)[0]-O["city"][0],merc(lon,lat,15)[1]-O["city"][1])
I=lambda x,y:inv(x+O["city"][0],y+O["city"][1],15)
land=np.load(f"{D}/city_land.npy"); H,W=land.shape
LW=[(40.9890,28.9202),(40.9915,28.9219),(40.9942,28.9221),(41.0000,28.9205),(41.0061,28.9218),(41.0141,28.9221),(41.0192,28.9244),(41.0242,28.9291),(41.0287,28.9340),(41.0306,28.9356),(41.0334,28.9400),(41.0365,28.9394),(41.0390,28.9410),(41.0405,28.9423)]
# shore as seen from a point inside the peninsula, one ray per 1.5 degrees
c=P(28.955,41.0135)
def ray(c,a,lim=2600):
    dx,dy=math.cos(a),math.sin(a); last=0
    for r in range(10,lim):
        x,y=int(c[0]+dx*r),int(c[1]+dy*r)
        if not(0<=x<W and 0<=y<H): return None
        if not land[y,x]: return r
    return None
def seg(c,a0,a1,n,inset):
    o=[]
    for i in range(n+1):
        a=a0+(a1-a0)*i/n; r=ray(c,a)
        if r is None: continue
        o.append((c[0]+math.cos(a)*(r-inset),c[1]+math.sin(a)*(r-inset)))
    return o
ang=lambda q:math.atan2(q[1]-c[1],q[0]-c[0])
n0=P(LW[-1][1],LW[-1][0]); s0=P(LW[0][1],LW[0][0])
tip=P(28.9865,41.0155)
horn=seg(c,ang(n0),ang(tip),46,17)           # from Blachernae east to the Acropolis point
mar=seg(c,ang(tip),ang(s0),70,17)      # round the point and west along the Marmara
def smooth(p,k=1):
    a=np.array(p); 
    for _ in range(k): b=a.copy(); b[1:-1]=(a[:-2]+2*a[1:-1]+a[2:])/4; a=b
    return [tuple(v) for v in a]
print("horn",len(horn),"mar",len(mar)); 
def gaps(p): return max(math.dist(a,b) for a,b in zip(p,p[1:]))
print(gaps(horn),gaps(mar))
horn=smooth([n0]+horn[1:],2); mar=smooth(horn[-1:]+mar[1:],1)
mar[-1]=s0
LL=lambda p:"["+", ".join("[%.5f, %.5f]"%I(*q) for q in p)+"]"
# --- lights: one per 10 households
from PIL import Image,ImageDraw
im=Image.new("L",(W,H)); ImageDraw.Draw(im).polygon([P(lo,la) for la,lo in LW]+horn+mar,fill=255)
from scipy import ndimage as ni
ins=(np.asarray(im)>0)&land; di=ni.distance_transform_edt(ins)>22
im=Image.new("L",(W,H)); ImageDraw.Draw(im).polygon([P(*q) for q in[(28.9685,41.0246),(28.9742,41.0260),(28.9815,41.0258),(28.982,41.021),(28.969,41.021)]],fill=255)
gal=(np.asarray(im)>0)&land; gal=ni.distance_transform_edt(gal)>10
r=np.random.default_rng(1478); L=[]
CE=[(28.9790,41.0095,1),(28.9700,41.0125,1),(28.9640,41.0100,1),(28.9700,41.0055,.8),(28.9560,41.0220,.9),(28.9490,41.0195,.9),(28.9470,41.0310,.8),(28.9425,41.0360,.6),(28.9380,41.0290,.6),(28.9290,41.0200,.5),(28.9250,40.9950,.4),(28.9350,41.0010,.5),(28.9470,41.0055,.7),(28.9600,41.0170,1),(28.9840,41.0070,.6),(28.9330,41.0110,.5)]
w=np.array([q[2] for q in CE]); w/=w.sum()
def put(n,com,mask,gala=False):
    # neighbours of one community cluster loosely; the clusters are random, not historical quarters
    k=0; own=[]
    while k<n:
        if own and r.random()<.45: q=own[r.integers(len(own))]; x,y=q[0]+r.normal()*46,q[1]+r.normal()*40
        elif gala: q=P(28.975,41.0238); x,y=q[0]+r.normal()*130,q[1]+r.normal()*48
        elif r.random()<.22: x,y=r.integers(0,W),r.integers(0,H)
        else: q=CE[r.choice(len(CE),p=w)]; q=P(q[0],q[1]); x,y=q[0]+r.normal()*125,q[1]+r.normal()*105
        if 0<=x<W and 0<=y<H and mask[int(y),int(x)] and all((x-a)**2+(y-b)**2>49 for a,b,_ in L): L.append((x,y,com)); own.append((x,y)); k+=1
for n,com in((895,0),(315,1),(165,2),(37,3),(69,4)): put(n,com,di)
for n,com in((53,0),(59,1),(6,3),(33,4)): put(n,com,gal,True)
print("lights",len(L))
flat=",".join("%d,%d,%d"%(round(a),round(b),c_) for a,b,c_ in L)
maps="\n".join(f'  {k}: {{ zoom: {Z[k][4]}, x0: {O[k][0]}, y0: {O[k][1]}, w: {Z[k][5]}, h: {Z[k][6]} }},' for k in Z)
open(out,"w",encoding="utf8").write(f'''// Geography for the Constantinople 1453 maps (owner: maps agent). Coordinates are [longitude, latitude].
//
// DATA AND CREDIT
// - Relief, sea depth and coastlines: "Terrain Tiles" (Mapzen / AWS Open Data, terrarium PNG): SRTM and GMTED2010 (USGS, public domain),
//   ETOPO1 (NOAA, public domain), EU-DEM (produced using Copernicus data and information funded by the European Union).
//   Baked into public/constantinople/maps/*.webp|jpg; raw tiles are not kept in the project.
// - Land wall line and gates: simplified from OpenStreetMap, (c) OpenStreetMap contributors, ODbL. Needs a credit line.
// - State borders about 1452 (region_states.png): drawn by hand, simplified. Venetian, Genoese, Serbian, Albanian, Candar, Karaman,
//   Athenian and Knights' lands are left unshaded.
// - MEDIEVAL SHORE IS APPROXIMATE: modern quays and coast roads are fill, so about 55 m was trimmed off the Marmara, Golden Horn and
//   Galata shores. The elevation data predates the 2013 Yenikapi fill. Houses, fields and trees in the city image are decoration.

export type LL = [number, number];
export type MapName = {" | ".join(f'"{k}"' for k in Z)};

/** Web Mercator pixel frames of the baked images. */
export const MAPS: Record<MapName, {{ zoom: number; x0: number; y0: number; w: number; h: number }}> = {{
{maps}
}};

export const PLACES = {{
  city: [28.965, 41.013],
  edirne: [26.556, 41.677],
  sophia: [28.98, 41.0086],
  apostles: [28.9497, 41.0197],
  galataTower: [28.9742, 41.0256],
  fortress: [29.0530, 41.0852],
}} satisfies Record<string, LL>;

/** Theodosian land wall and Blachernae, south to north. */
export const LAND_WALL: LL[] = [{", ".join("[%.4f, %.4f]"%(lo,la) for la,lo in LW)}];
/** Golden Horn wall, Blachernae to the point. */
export const HORN_SHORE: LL[] = {LL(horn)};
/** Marmara wall, the point round to the land wall. */
export const MARMARA_SHORE: LL[] = {LL(mar)};
/** Genoese walls of Galata (Pera), simplified. */
export const GALATA_WALL: LL[] = [[28.9690, 41.0243], [28.9702, 41.0262], [28.9742, 41.0261], [28.9775, 41.0258], [28.9808, 41.0247]];
/** Harbour barrier: near the Gate of Eugenius to the Galata shore (R22). */
export const CHAIN: LL[] = [[28.9778, 41.0172], [28.9792, 41.0195], [28.9790, 41.0221]];

/** From the palace quarter by the main street to the Adrianople Gate. */
export const ROAD_CITY: LL[] = [[28.9782, 41.0080], [28.9710, 41.0087], [28.9640, 41.0102], [28.9560, 41.0130], [28.9510, 41.0175], [28.9440, 41.0235], [28.9350, 41.0288], [28.9270, 41.0320], [28.9150, 41.0345]];
/** Constantinople to Edirne by the usual road (Selymbria, Corlu, Luleburgaz). Approximate. */
export const ROAD_EDIRNE: LL[] = [[28.935, 41.02], [28.77, 41.02], [28.58, 41.05], [28.40, 41.075], [28.25, 41.085], [28.02, 41.12], [27.80, 41.165], [27.60, 41.29], [27.36, 41.405], [27.10, 41.44], [26.82, 41.55], [26.60, 41.665]];
/** Middle of the Bosporus, Black Sea to the city. */
export const SEA_LANE: LL[] = [[29.18595, 41.28251], [29.17595, 41.27500], [29.16216, 41.26439], [29.15161, 41.25432], [29.14448, 41.24348], [29.13794, 41.23341], [29.12985, 41.22334], [29.12076, 41.21250], [29.11155, 41.20245], [29.09962, 41.19215], [29.08776, 41.18364], [29.07809, 41.17484], [29.06835, 41.16494], [29.06403, 41.15512], [29.06592, 41.14428], [29.07322, 41.13419], [29.07875, 41.12417], [29.07285, 41.11388], [29.06433, 41.10454], [29.06121, 41.09463], [29.05958, 41.08412], [29.05397, 41.07520], [29.04857, 41.06506], [29.04307, 41.05513], [29.03353, 41.04612], [29.01972, 41.03848], [29.00718, 41.03164], [28.99907, 41.02225], [28.99755, 41.01229], [28.99691, 41.00218], [28.99464, 40.99130], [28.98946, 40.98120], [28.98160, 40.97054], [28.97602, 40.96299]];
/** Fortress plan, offsets in map pixels from its centre, enlarged. */
export const FORTRESS: [number, number][] = [[-16, -24], [-3, -26], [13, -20], [21, 0], [12, 17], [-9, 24], [-18, 8]];

/** Overland haul (R27, DISPUTED). Long: Double Columns (Besiktas) to Kasimpasa. Short: Tophane to Kasimpasa. Both are modern suggestions. */
export const ROUTE_LONG: LL[] = [[29.0045, 41.0408], [28.9985, 41.0428], [28.9925, 41.0432], [28.9870, 41.0412], [28.9815, 41.0390], [28.9765, 41.0375], [28.9712, 41.0350], [28.9672, 41.0304]];
export const ROUTE_SHORT: LL[] = [[28.9850, 41.0274], [28.9812, 41.0306], [28.9795, 41.0335], [28.9775, 41.0358], [28.9740, 41.0364], [28.9712, 41.0350], [28.9672, 41.0304]];

/** Example search track: Barbaro says only that they looked for the fleet in the Archipelago. */
export const SEARCH: LL[] = [[26.18, 40.04], [25.75, 39.72], [25.55, 39.45], [25.75, 39.15], [25.90, 38.90], [25.72, 38.55], [25.55, 38.20], [25.42, 37.95], [25.42, 37.70], [25.62, 37.50], [25.92, 37.72], [25.72, 38.10], [25.45, 38.60], [25.50, 39.20], [25.85, 39.70], [26.18, 40.04]];
export const WEST_IDEA: LL[] = [[25.60, 37.47], [25.42, 37.33], [24.90, 37.25], [24.50, 37.28], [23.9, 37.0], [23.45, 36.6], [23.12, 36.38], [22.6, 36.25]];

/** x, y (map pixels), community (0 Muslims, 1 Greeks, 2 Jews, 3 Armenians, 4 others): one light per 10 households, 16,324 in all (R45).
 *  Proportions follow the published 1478 register totals per community as commonly quoted (city 8,951 Muslim, 3,151 Greek, 1,647 Jewish,
 *  372 Armenian, 682 other; Galata 535, 592, 0, 62, 332). POSITIONS ARE RANDOM, not historical quarters. */
export const LIGHTS: number[] = [{flat}];
''')
