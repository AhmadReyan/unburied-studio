import numpy as np,sys,math
from PIL import Image
from scipy import ndimage as ni
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
im=np.asarray(Image.open(sys.argv[1]).split()[3]); land=im>200; H,W=land.shape
q=6; L=land[::q,::q]; d=ni.distance_transform_edt(~L); h,w=L.shape
z=13;n=256*2**z
m=lambda lo,la:((lo+180)/360*n,(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n)
x0,y0=[round(v) for v in m(28.72,41.30)]
idx=lambda lo,la:(lambda p:int((p[1]-y0)/q)*w+int((p[0]-x0)/q))(m(lo,la))
cost=np.where(L,1e4,1+260/np.maximum(d,.7)**2)
I=np.arange(h*w).reshape(h,w); r=[];c=[];v=[]
for dy,dx in((0,1),(1,0),(1,1),(1,-1)):
    a=I[:h-dy,max(0,-dx):w-max(0,dx)]; b=I[dy:,max(0,dx):w+min(0,dx)]
    ww=(cost.ravel()[a.ravel()]+cost.ravel()[b.ravel()])*.5*math.hypot(dx,dy); r+= [a.ravel(),b.ravel()]; c+=[b.ravel(),a.ravel()]; v+=[ww,ww]
G=coo_matrix((np.concatenate(v),(np.concatenate(r),np.concatenate(c)))).tocsr()
s,e=idx(29.19,41.285),idx(28.975,40.96); D,pr=dijkstra(G,indices=s,return_predecessors=True)
p=[e]
while p[-1]!=s: p.append(pr[p[-1]])
p=np.array(p[::-1]); xy=np.stack([(p%w)*q,(p//w)*q],1).astype(float)
xy=ni.gaussian_filter1d(xy,9,axis=0,mode="nearest")
sel=xy[np.linspace(0,len(xy)-1,34).round().astype(int)]
print("["+", ".join("[%.5f, %.5f]"%((x+x0)/n*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*(y+y0)/n))))) for x,y in sel)+"]")
