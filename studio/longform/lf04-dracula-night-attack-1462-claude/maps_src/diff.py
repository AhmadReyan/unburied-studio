import subprocess,sys,numpy as np
ff,*vs=sys.argv[1:]
for v in vs:
    b=subprocess.run([ff,"-v","error","-i",v,"-vf","scale=480:270,format=gray","-f","rawvideo","-"],capture_output=True).stdout
    a=np.frombuffer(b,np.uint8).reshape(-1,270,480).astype(np.float32); d=np.abs(np.diff(a,axis=0)).mean((1,2))
    med=np.array([np.median(d[max(0,i-4):i+5]) for i in range(len(d))]); 
    print(v.split("/")[-1],len(a),"min",d.min().round(2),"at",d.argmin()+1,"med",np.median(d).round(2),"spikes",[(i+1,round(float(x),1)) for i,x in enumerate(d) if x>1.8*med[i]+.5],"max",d.max().round(1),d.argmax()+1)
