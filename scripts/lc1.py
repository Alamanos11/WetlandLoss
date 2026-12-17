import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import numpy as np, csv, json, sys
from osgeo import gdal; gdal.UseExceptions()
S=sys.argv[1]; NAME=sys.argv[2]; B=rf"{_WR}\models\{S}"; O=B+r"\ras\Land Classification"
import os; os.makedirs(O,exist_ok=True)
T={int(r['OLC_code']):r for r in csv.DictReader(open(rf"{_WR}\models\landcover_parameters_OLC.csv"))}
lc=gdal.Open(B+r"\inputs\landcover_OLC2020.tif"); L=lc.GetRasterBand(1).ReadAsArray()
so=gdal.Open(B+r"\inputs\soil_HSG.tif"); H=so.GetRasterBand(1).ReadAsArray()
assert so.RasterXSize==lc.RasterXSize and so.GetGeoTransform()==lc.GetGeoTransform()
codes=[c for c in sorted(T) if (L==c).any()]
unk=set(np.unique(L))-set(codes); print('unmapped OLC values',unk)
lcid=np.zeros(L.shape,np.int32); lcrows=[]
for i,c in enumerate(codes,1): lcid[L==c]=i; lcrows.append((i,f"{c} {T[c]['name']}".replace('/','-')[:46],float(T[c]['mannings_n'])))
Hf=np.where((H>=1)&(H<=4),H,2)  # missing soil -> HSG B (documented assumption)
print('cells with missing HSG inside LC',int(((H<1)|(H>4))[lcid>0].sum()))
inid=np.zeros(L.shape,np.int32); inrows=[]; k=0
for c in codes:
    for h in range(1,5):
        m=(L==c)&(Hf==h)
        if m.any(): k+=1; inid[m]=k; inrows.append((k,f"{c}_{'ABCD'[h-1]}",float(T[c]['CN_'+'ABCD'[h-1]])))
drv=gdal.GetDriverByName('GTiff')
for nm,a in [('LandCover',lcid),('InfiltrationSCS',inid)]:
    d=drv.Create(O+rf"\{nm}.tif",a.shape[1],a.shape[0],1,gdal.GDT_Int32,['COMPRESS=DEFLATE','TILED=YES','BLOCKXSIZE=256','BLOCKYSIZE=256'])
    d.SetGeoTransform(lc.GetGeoTransform()); d.SetProjection(lc.GetProjection()); d.GetRasterBand(1).WriteArray(a); d=None
from osgeo import osr; s=osr.SpatialReference(wkt=lc.GetProjection()); s.MorphToESRI()
json.dump({'lc':lcrows,'inf':inrows,'prj':s.ExportToWkt()},open(O+r"\tables.json","w"))
print(len(lcrows),'LC classes',len(inrows),'infiltration classes')
