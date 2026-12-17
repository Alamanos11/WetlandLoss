# Adds the outlet BC line (from <Name>.g<NN>.bctxt or text geom) to the geometry HDF and rewrites the text geometry
# 2D point list / perimeter from the HDF mesh so Ras.exe sees a consistent geometry.
import h5py, numpy as np, sys, datetime
U,NAME,GN=sys.argv[1:4]; T=f"{U}/{NAME}.g{GN}"; H=T+".hdf"
L=open(T).read().splitlines()
def f16(v):
    s=f"{v:.{max(0,15-len(str(int(v))))}f}"[:16]; return s.rjust(16)
i=[k for k,l in enumerate(L) if l.startswith('BC Line Arc=')][0]; n=int(L[i].split('=')[1]); vals=[]; j=i+1
while len(vals)<2*n:
    s=L[j]; vals+=[float(s[k:k+16]) for k in range(0,len(s),16) if s[k:k+16].strip()]; j+=1
P=np.array(vals).reshape(-1,2)
with h5py.File(H,'a') as f:
    g=f['Geometry'].require_group('Boundary Condition Lines')
    for k in list(g.keys()): del g[k]
    g['Attributes']=np.array([(b'Outlet',NAME.encode(),b'External',np.hypot(*np.diff(P,axis=0).T).sum())],dtype=[('Name','S32'),('SA-2D','S16'),('Type','S8'),('Length','<f4')])
    for nm,data,cols,extra in [('Polyline Info',np.array([[0,len(P),0,1]],'i4'),[b'Point Starting Index',b'Point Count',b'Part Starting Index',b'Part Count'],{'Feature Type':b'Polyline','Row':b'Feature'}),
                               ('Polyline Parts',np.array([[0,len(P)]],'i4'),[b'Point Starting Index',b'Point Count'],{'Row':b'Part'}),
                               ('Polyline Points',P,[b'X',b'Y'],{'Row':b'Points'})]:
        d=g.create_dataset(nm,data=data); d.attrs['Column']=np.array(cols,dtype=f'S{max(len(c) for c in cols)}')
        for k,v in extra.items(): d.attrs[k]=v
    a=f['Geometry/2D Flow Areas/Attributes'][0]; nc=int(a['Cell Count'])
    C=f[f'Geometry/2D Flow Areas/{NAME}/Cells Center Coordinate'][:nc]
    Per=f[f'Geometry/2D Flow Areas/{NAME}/Perimeter'][()]
# rewrite text: perimeter + points from HDF
s0=[k for k,l in enumerate(L) if l.startswith('Storage Area Surface Line=')][0]; e0=[k for k,l in enumerate(L) if l.startswith('Storage Area Type=')][0]
s1=[k for k,l in enumerate(L) if l.startswith('Storage Area 2D Points=')][0]; e1=[k for k,l in enumerate(L) if l.startswith('Storage Area 2D PointsPerimeterTime=')][0]
flat=[f16(v) for p in C for v in p]
pts=[f"Storage Area 2D Points= {len(C)} "]+["".join(flat[q:q+4]) for q in range(0,len(flat),4)]
per=[f"Storage Area Surface Line= {len(Per)} "]+[f16(x)+f16(y)+" "*16 for x,y in Per]
L=L[:s0]+per+L[e0:s1]+pts+[f"Storage Area 2D PointsPerimeterTime={datetime.datetime.now().strftime('%d%b%Y %H:%M:%S')}"]+L[e1+1:]
open(T,'w',newline='\r\n').write("\n".join(L)+"\n"); print('BC line added; text geometry synced:',len(C),'cells,',len(Per),'perimeter pts')
