import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from siteconf import load
from osgeo import gdal, ogr, osr
gdal.UseExceptions()
C=load(sys.argv[1] if len(sys.argv)>1 else "02GA024"); S=C["station"]; O=rf"{_WR}\models\{S}\inputs"; os.makedirs(O,exist_ok=True)
bd=ogr.Open(rf"{_WR}\boundaries\sites.gpkg"); bl=bd.GetLayer('basins_on'); bl.SetAttributeFilter(f"StationNum='{S}'")
f=bl.GetNextFeature(); g=f.GetGeometryRef().Clone(); utm=bl.GetSpatialRef()
# perimeter = basin buffered 100 m, simplified
per=g.Buffer(100).Simplify(10)
if per.GetGeometryName()=='MULTIPOLYGON': per=max([per.GetGeometryRef(i).Clone() for i in range(per.GetGeometryCount())],key=lambda q:q.GetArea())
if per.GetGeometryCount()>1:  # drop interior rings (gaps in the WSC polygon), which HEC-RAS cannot mesh (02GA041, 2026-12-09)
    print('perimeter: dropped',per.GetGeometryCount()-1,'interior ring(s)'); ring=per.GetGeometryRef(0).Clone(); per=ogr.Geometry(ogr.wkbPolygon); per.AddGeometry(ring)
drv=ogr.GetDriverByName('ESRI Shapefile'); p=os.path.join(O,'perimeter.shp')
if os.path.exists(p): drv.DeleteDataSource(p)
ds=drv.CreateDataSource(p); l=ds.CreateLayer('perimeter',utm,ogr.wkbPolygon); ft=ogr.Feature(l.GetLayerDefn()); ft.SetGeometry(per); l.CreateFeature(ft); ds=None
e=per.GetEnvelope(); te=[int(e[0]//2*2)-4,int(e[2]//2*2)-4,int(e[1]//2*2)+4,int(e[3]//2*2)+4]
# terrain 2 m from 2016-18 lidar, clipped to perimeter
vrt=C["lidar_paths"]  # later entries take priority
gdal.Warp(os.path.join(O,'terrain_2m.tif'),vrt,outputBounds=te,xRes=2,yRes=2,resampleAlg='average',dstSRS='EPSG:26917',cutlineDSName=p,cropToCutline=False,srcNodata=3.4028234663852886e+38,dstNodata=-9999,creationOptions=['COMPRESS=DEFLATE','TILED=YES'],multithread=True)
t=gdal.Open(os.path.join(O,'terrain_2m.tif')); a=t.GetRasterBand(1).ReadAsArray(); ok=a>-9000
print('terrain',t.RasterXSize,t.RasterYSize,'valid %.1f%%'%(100*ok.sum()/a.size),'z',a[ok].min(),a[ok].max(), 'holes inside perimeter?')
# land cover OLC 2020 -> 10 m grid
OLC=rf"{_WR}\landcover\raw\ONTARIO_LAND_COVER_Version_1_0_Geodatabase\ONTARIO_LAND_COVER_VERSION_1_0.gdb"
gdal.Warp(os.path.join(O,'landcover_OLC2020.tif'),f'OpenFileGDB:"{OLC}":ONTARIO_LAND_COVER_2020_BASELINE_Version_1_0',outputBounds=te,xRes=10,yRes=10,resampleAlg='near',dstSRS='EPSG:26917',creationOptions=['COMPRESS=DEFLATE'])
lc=gdal.Open(os.path.join(O,'landcover_OLC2020.tif')).ReadAsArray(); u,c=np.unique(lc,return_counts=True); print('OLC classes',dict(zip(u.tolist(),(c*100/1e6).round(2).tolist())))
# soils HSG from soil_lu.shp (GRCA) rasterised 10 m
src=ogr.Open(rf"{_WR}\soils\soil_lu.shp"); sl=src.GetLayer()
mem=gdal.GetDriverByName('GTiff').Create(os.path.join(O,'soil_HSG.tif'),lc.shape[1],lc.shape[0],1,gdal.GDT_Byte,['COMPRESS=DEFLATE'])
mem.SetGeoTransform((te[0],10,0,te[3],0,-10)); mem.SetProjection(utm.ExportToWkt())
vd=ogr.GetDriverByName('Memory').CreateDataSource(''); vl=vd.CreateLayer('s',sl.GetSpatialRef(),ogr.wkbPolygon); vl.CreateField(ogr.FieldDefn('hsg',ogr.OFTInteger))
sl.SetSpatialFilterRect(te[0],te[1],te[2],te[3]); m={'A':1,'B':2,'C':3,'D':4}
for q in sl:
    code=(q.GetField('soil_code') or '').strip()[:1]
    if code in m: nf=ogr.Feature(vl.GetLayerDefn()); nf.SetGeometry(q.GetGeometryRef()); nf.SetField('hsg',m[code]); vl.CreateFeature(nf)
gdal.RasterizeLayer(mem,[1],vl,options=['ATTRIBUTE=hsg']); mem.FlushCache(); h=mem.ReadAsArray(); mem=None
u,c=np.unique(h,return_counts=True); print('HSG (0=none,1A..4D) km2',dict(zip(u.tolist(),(c*100/1e6).round(2).tolist())))
