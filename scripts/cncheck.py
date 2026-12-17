import h5py,sys,numpy as np
nm=[k for k in h5py.File(sys.argv[1],'r')['Geometry/2D Flow Areas'].keys() if hasattr(h5py.File(sys.argv[1],'r')['Geometry/2D Flow Areas'][k],'keys')][0]
k=f'Geometry/2D Flow Areas/{nm}/Infiltration/Curve Number'
b=h5py.File(sys.argv[1],'r')[k][()]
for g in sys.argv[2:]:
    try:
        c=h5py.File(g,'r')[k][()]; print(g,'cells changed',int((c!=b).sum()),'mean',round(float(b.mean()),2),'->',round(float(c.mean()),2))
    except Exception as e: print(g,'ERR',repr(e))
