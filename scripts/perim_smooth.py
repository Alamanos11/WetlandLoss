# Smooths a model perimeter (removes narrow necks/spikes that make HEC-RAS GenerateMesh stop at "Generating Facepoints").
# Keeps the original as perimeter_raw.shp. usage: perim_smooth.py <station> [open m=150] [simplify m=20]
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import sys, os, shutil
from osgeo import ogr
S=sys.argv[1]; o=float(sys.argv[2]) if len(sys.argv)>2 else 150.0; sm=float(sys.argv[3]) if len(sys.argv)>3 else 20.0
B=rf"{_WR}\models\{S}\inputs"; p=os.path.join(B,'perimeter.shp'); raw=os.path.join(B,'perimeter_raw.shp')
drv=ogr.GetDriverByName('ESRI Shapefile')
if not os.path.exists(raw): drv.CopyDataSource(ogr.Open(p),raw)
d=ogr.Open(raw); l=d.GetLayer(0); f=l.GetNextFeature(); g=f.GetGeometryRef().Clone(); sr=l.GetSpatialRef().Clone()
h=g.Buffer(o).Buffer(-o).Buffer(-o/2).Buffer(o/2).Simplify(sm)
if h.GetGeometryName()=='MULTIPOLYGON': h=max([h.GetGeometryRef(i).Clone() for i in range(h.GetGeometryCount())],key=lambda x:x.GetArea())
h=ogr.ForceToPolygon(h); h2=ogr.Geometry(ogr.wkbPolygon); h2.AddGeometry(h.GetGeometryRef(0))  # drop holes
drv.DeleteDataSource(p); ds=drv.CreateDataSource(p); ol=ds.CreateLayer('perimeter',sr,ogr.wkbPolygon); ft=ogr.Feature(ol.GetLayerDefn()); ft.SetGeometry(h2); ol.CreateFeature(ft); ds=None
print('raw area %.2f km2 pts %d -> smoothed %.2f km2 pts %d; raw holes %d'%(g.GetArea()/1e6,g.GetGeometryRef(0).GetPointCount(),h2.GetArea()/1e6,h2.GetGeometryRef(0).GetPointCount(),g.GetGeometryCount()-1))
