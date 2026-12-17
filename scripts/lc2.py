import h5py, json, numpy as np, sys, uuid
O=sys.argv[1]; SUF=sys.argv[2] if len(sys.argv)>2 else ""; J=json.load(open(O+"/tables.json"))
def base(f,typ):
    f.attrs['File Type']=np.bytes_('HEC Land Cover'); f.attrs['GUID']=np.bytes_(str(uuid.uuid4()))
    f.attrs['LC Type']=np.bytes_(typ); f.attrs['Projection']=np.bytes_(J['prj']); f.attrs['Version']=np.bytes_('2.0')
with h5py.File(O+f"/LandCover{SUF}.hdf","w") as f:
    base(f,'LandCover'); rows=[(0,'NoData',-9999.)]+[tuple(r) for r in J['lc']]
    f['Raster Map']=np.array([(r[0],r[1].encode()) for r in rows],dtype=[('ID','<i4'),('Name','S46')])
    f['Variables']=np.array([(r[1].encode(),r[2],-9999.) for r in rows],dtype=[('Name','S46'),('ManningsN','<f4'),('Percent Impervious','<f4')])
with h5py.File(O+f"/InfiltrationSCS{SUF}.hdf","w") as f:
    base(f,'InfiltrationSCSCurveNumber'); rows=[(0,'NoData',-9999.)]+[tuple(r) for r in J['inf']]
    f['Raster Map']=np.array([(r[0],r[1].encode()) for r in rows],dtype=[('ID','<i4'),('Name','S6')])
    f['Variables']=np.array([(r[1].encode(),r[2],(0.2 if r[0] else -9999.),-9999.) for r in rows],dtype=[('Name','S6'),('Curve Number','<f4'),('Abstraction Ratio','<f4'),('Minimum Infiltration Rate','<f4')])
    f['Curve Number']=np.array([3.4028235e+38]+[r[2] for r in J['inf']],dtype='<f4')
    f['Properties']=np.array([(b'SCS Initial Loss Reset Time',np.nan)],dtype=[('Name','S27'),('Value','<f4')])
print('hdf written')
