# Hydro-condition a DEM along OHN watercourses (digitised in flow direction). Along each line the channel bottom is the
# lowest cell within 2 cells (5x5 window), made non-increasing downstream (running minimum), and a ~6 m strip (3x3 cells
# of 2 m) is lowered to that profile, which removes road embankments and other blockages from the flow path.
# usage: burn.py <station>
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import json, sys, numpy as np
from osgeo import gdal, osr, ogr; gdal.UseExceptions()
S=sys.argv[1] if len(sys.argv)>1 else '02GA024'; B=rf"{_WR}\models\{S}\inputs"
src=gdal.Open(B+r"\terrain_2m_ext.tif"); gt=src.GetGeoTransform(); Z=src.GetRasterBand(1).ReadAsArray().astype('float64'); nd=-9999
wgs=osr.SpatialReference(); wgs.ImportFromEPSG(4326); wgs.SetAxisMappingStrategy(0)
utm=osr.SpatialReference(); utm.ImportFromEPSG(26917); utm.SetAxisMappingStrategy(0); ct=osr.CoordinateTransformation(wgs,utm)
F=json.load(open(rf"{_WR}\hydro\{S}\ohn_watercourse.geojson"))['features']
Zb=Z.copy(); SN=2; HW=1  # search radius (cells) for channel bottom, burn half-width (cells) -> ~6 m wide
stats=[]
for f in F:
    g=ogr.CreateGeometryFromJson(json.dumps(f['geometry'])); g.Transform(ct)
    parts=[g] if g.GetGeometryName()=='LINESTRING' else [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())]
    for p in parts:
        P=np.array(p.GetPoints())[:,:2]
        if len(P)<2: continue
        L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; s=np.arange(0,L[-1],1.0)
        x=np.interp(s,L,P[:,0]); y=np.interp(s,L,P[:,1])
        c=((x-gt[0])/gt[1]).astype(int); r=((y-gt[3])/gt[5]).astype(int)
        ok=(r>=SN)&(c>=SN)&(r<Z.shape[0]-SN)&(c<Z.shape[1]-SN); c,r=c[ok],r[ok]
        if len(c)<2: continue
        zb=np.array([np.min(np.where(Z[a-SN:a+SN+1,b-SN:b+SN+1]==nd,1e9,Z[a-SN:a+SN+1,b-SN:b+SN+1])) for a,b in zip(r,c)])
        prof=np.minimum.accumulate(zb)
        for a,b,zz in zip(r,c,prof):
            w=Zb[a-HW:a+HW+1,b-HW:b+HW+1]; np.minimum(w,zz,out=w,where=(w!=nd))
        stats.append(np.max(zb-prof))
d=Z-Zb; print('lines',len(stats),'cells lowered',int((d>0.05).sum()),'lowered>1m',int((d>1).sum()),'max lowering %.1f m'%d.max())
drv=gdal.GetDriverByName('GTiff'); o=drv.CreateCopy(B+r"\terrain_2m_burn.tif",src,options=['COMPRESS=DEFLATE','TILED=YES'])
o.GetRasterBand(1).WriteArray(Zb.astype('float32')); o=None
# lowering raster for QA
q=drv.Create(B+r"\burn_depth.tif",Z.shape[1],Z.shape[0],1,gdal.GDT_Float32,['COMPRESS=DEFLATE','TILED=YES']); q.SetGeoTransform(gt); q.SetProjection(src.GetProjection()); q.GetRasterBand(1).WriteArray(d.astype('float32')); q=None
