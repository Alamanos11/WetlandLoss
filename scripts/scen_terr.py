# Terrain (storage) component: inside removed wetland patches, raise DEM to its depression-filled level (SAGA Wang&Liu XXL fill of the burned DEM).
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import numpy as np; from osgeo import gdal; gdal.UseExceptions(); from scipy import ndimage
import sys; S=sys.argv[1] if len(sys.argv)>1 else '02GA024'; B=rf"{_WR}\models\{S}\inputs"; SEED=1
D=gdal.Open(B+r"\terrain_2m_burn.tif"); Z=D.ReadAsArray(); gt=D.GetGeoTransform()
F=gdal.Open(B+r"\terrain_2m_burn_filled.sdat").ReadAsArray()
lc=gdal.Open(B+r"\landcover_OLC2020.tif"); L0=lc.ReadAsArray(); lgt=lc.GetGeoTransform()
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from siteconf import inside, ntake
W=(L0>=31)&(L0<=38)&inside(B,lc)  # same patch set and order as scen_lc.py (inside the model perimeter)
lab,n=ndimage.label(W,structure=np.ones((3,3))); sz=ndimage.sum(W,lab,range(1,n+1))
order=np.random.default_rng(SEED).permutation(n)+1; cum=np.cumsum(sz[order-1])/sz.sum()
# map 2 m cells to 10 m LC cells
r=((gt[3]+(np.arange(Z.shape[0])+0.5)*gt[5]-lgt[3])/lgt[5]).astype(int); c=((gt[0]+(np.arange(Z.shape[1])+0.5)*gt[1]-lgt[0])/lgt[1]).astype(int)
ok_r=(r>=0)&(r<L0.shape[0]); ok_c=(c>=0)&(c<L0.shape[1]); r=np.clip(r,0,L0.shape[0]-1); c=np.clip(c,0,L0.shape[1]-1)
lab2=lab[np.ix_(r,c)]; lab2[~ok_r,:]=0; lab2[:,~ok_c]=0
fd=np.where((Z>-9000)&(F>-9000),F-Z,0)
print('all-wetland depression storage: %.0f m3; whole-DEM depression storage %.0f m3'%((fd*(lab2>0)).sum()*4,fd.sum()*4))
drv=gdal.GetDriverByName('GTiff')
for f in [25,50,75,100]:
    rm=order[:ntake(cum,f/100)] if f<100 else order  # same rule as scen_lc.py
    m=np.isin(lab2,rm)&(fd>0); Zs=Z.copy(); Zs[m]=F[m]
    o=drv.CreateCopy(B+rf"\terrain_2m_burn_wfill{f}.tif",D,options=['COMPRESS=DEFLATE','TILED=YES']); o.GetRasterBand(1).WriteArray(Zs); o=None
    print(f'rand{f}: storage removed %.0f m3 (%.1f mm over the DEM area)'%(fd[m].sum()*4,fd[m].sum()*4/((Z>-9000).sum()*4)*1000))
