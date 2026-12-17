# Wetland stock of a site inside the model perimeter: area, patches, OLC class areas. usage (QGIS python): wetstats.py <station>
# (Before 2026-12-09 this counted the whole land-cover raster, which extends beyond the model.)
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import numpy as np, os, sys; from osgeo import gdal; from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from siteconf import inside
B = rf"{_WR}\models" + "\\" + (sys.argv[1] if len(sys.argv) > 1 else "02GA024")
lc = gdal.Open(B + r"\inputs\landcover_OLC2020.tif"); L = lc.ReadAsArray(); m = inside(B + r"\inputs", lc)
W = (L >= 31) & (L <= 38) & m; lab, n = ndimage.label(W, structure=np.ones((3, 3)))
sz = ndimage.sum(W, lab, range(1, n + 1)) * 100 / 1e4
print('model area km2 %.1f' % (m.sum() * 1e-4), 'wetland ha %.0f (%.1f%%)' % (W.sum() * 0.01, 100 * W.sum() / m.sum()), 'patches', n,
      'patches>1ha', (sz > 1).sum(), 'largest ha %.0f' % sz.max())
for c in range(31, 39): print(c, '%.0f ha' % (((L == c) & m).sum() * 0.01))
