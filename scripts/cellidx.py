# usage: cellidx.py <site dir> (QGIS python), after cellcenters.py <site dir> (anaconda). Builds a 2 m raster of mesh cell index (nearest cell center = Voronoi cell) inside the perimeter, plus a mask of pixels the storage fill changed.
import sys, numpy as np
from osgeo import gdal, ogr; from scipy.spatial import cKDTree
gdal.UseExceptions(); M=sys.argv[1]; import os, json
NM=json.load(open(M+'/site.json'))['name']; os.makedirs(M+'/analysis',exist_ok=True)
t=gdal.Open(M+'/inputs/terrain_2m_burn.tif'); gt=t.GetGeoTransform(); Z=t.GetRasterBand(1).ReadAsArray().astype('f4'); nd=t.GetRasterBand(1).GetNoDataValue()
fds=gdal.Open(M+'/inputs/terrain_2m_burn_wfill100.tif'); F=fds.GetRasterBand(1).ReadAsArray().astype('f4')
# perimeter mask
drv=gdal.GetDriverByName('MEM'); m=drv.Create('',t.RasterXSize,t.RasterYSize,1,gdal.GDT_Byte); m.SetGeoTransform(gt); m.SetProjection(t.GetProjection())
ds=ogr.Open(M+'/inputs/perimeter.shp'); gdal.RasterizeLayer(m,[1],ds.GetLayer(0),burn_values=[1]); inside=m.GetRasterBand(1).ReadAsArray()==1
inside&=(Z!=nd)
c=np.load(M+'/analysis/cell_centers.npy'); tree=cKDTree(c)
r,cc=np.nonzero(inside); x=gt[0]+(cc+0.5)*gt[1]; y=gt[3]+(r+0.5)*gt[5]
_,idx=tree.query(np.c_[x,y],workers=-1)
np.savez_compressed(M+'/analysis/pix_cells.npz',idx=idx.astype('i4'),z=Z[r,cc],filled=(np.abs(F[r,cc]-Z[r,cc])>1e-3),pixarea=abs(gt[1]*gt[5]))
print('pixels',len(idx),'filled pixels',int((np.abs(F[r,cc]-Z[r,cc])>1e-3).sum()))
