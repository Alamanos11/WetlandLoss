# SECOND-ORDER variant of scen_lc.py (2026-12-14 robustness test 1): same method, another seed, 25/50/75 % only
# (100 % is the same for any order); tags rand<f>s<seed>; does not touch site.json. usage: scen_lc_seed.py <station> <seed>
# Wetland-loss land-cover scenarios: convert a fraction of OLC wetland patches (31-38) to cropland (53).
# Random removal by patch (seeded), cumulative so 25% subset of 50% etc. Writes ras\LC_<tag>\ (tif + tables.json).
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import numpy as np, csv, json, os, sys
from osgeo import gdal, osr; gdal.UseExceptions(); from scipy import ndimage
S=sys.argv[1] if len(sys.argv)>1 else '02GA024'; B=rf"{_WR}\models\{S}"; TO=53; SEED=int(sys.argv[2])
T={int(r['OLC_code']):r for r in csv.DictReader(open(rf"{_WR}\models\landcover_parameters_OLC.csv"))}
lc=gdal.Open(B+r"\inputs\landcover_OLC2020.tif"); L0=lc.GetRasterBand(1).ReadAsArray(); H=gdal.Open(B+r"\inputs\soil_HSG.tif").ReadAsArray(); Hf=np.where((H>=1)&(H<=4),H,2)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from siteconf import inside, ntake, update_json
W=(L0>=31)&(L0<=38)&inside(B+r"\inputs",lc)  # only patches inside the model perimeter (Laurel and Speed were built before this fix: see their site.json in_model_pct)
lab,n=ndimage.label(W,structure=np.ones((3,3))); sz=ndimage.sum(W,lab,range(1,n+1))
order=np.random.default_rng(SEED).permutation(n)+1; cum=np.cumsum(sz[order-1])/sz.sum()
def write(tag,L):
    O=B+rf"\ras\LC_{tag}"; os.makedirs(O,exist_ok=True)
    codes=[c for c in sorted(T) if (L==c).any()]; lcid=np.zeros(L.shape,np.int32); lcrows=[]
    for i,c in enumerate(codes,1): lcid[L==c]=i; lcrows.append((i,f"{c} {T[c]['name']}".replace('/','-')[:46],float(T[c]['mannings_n'])))
    inid=np.zeros(L.shape,np.int32); inrows=[]; k=0
    for c in codes:
        for h in range(1,5):
            m=(L==c)&(Hf==h)
            if m.any(): k+=1; inid[m]=k; inrows.append((k,f"{c}_{'ABCD'[h-1]}",float(T[c]['CN_'+'ABCD'[h-1]])))
    drv=gdal.GetDriverByName('GTiff')
    for nm,a in [('LandCover',lcid),('InfiltrationSCS',inid)]:
        d=drv.Create(O+rf"\{nm}_{tag}.tif",a.shape[1],a.shape[0],1,gdal.GDT_Int32,['COMPRESS=DEFLATE','TILED=YES','BLOCKXSIZE=256','BLOCKYSIZE=256'])
        d.SetGeoTransform(lc.GetGeoTransform()); d.SetProjection(lc.GetProjection()); d.GetRasterBand(1).WriteArray(a); d=None
    s=osr.SpatialReference(wkt=lc.GetProjection()); s.MorphToESRI()
    json.dump({'lc':lcrows,'inf':inrows,'prj':s.ExportToWkt()},open(O+r"\tables.json","w"))
    print(tag,'wetland ha left in the raster %.0f'%(((L>=31)&(L<=38)).sum()*0.01))
act={}
for f in [25,50,75]:
    k=ntake(cum,f/100) if f<100 else n; rm=order[:k]; act[str(f)]=int(round(100*sz[rm-1].sum()/sz.sum()))
    L=L0.copy(); L[np.isin(lab,rm)]=TO; write(f"rand{f}s{SEED}",L); print(f'  rand{f}: {k} of {n} patches, {act[str(f)]}% of the in-model wetland ({sz[rm-1].sum()*0.01:.0f} of {sz.sum()*0.01:.0f} ha)')
print('in-model %:',act); json.dump(act,open(B+rf'\logs\in_model_pct_seed{SEED}.json','w'))
