# Location-based wetland-loss land-cover scenarios (all wetland patches of one kind converted to cropland 53).
#   rip  : patches within 30 m of an OHN watercourse (riparian)      norip: all other patches
#   upper: patches farther from the outlet (half the wetland area)    lower: the nearer half
# Writes ras\LC_<tag>\ with uniquely named LandCover_<tag>.tif / InfiltrationSCS_<tag>.tif + tables.json (then run lc2.py).
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import numpy as np, csv, json, os, sys
from osgeo import gdal, osr; gdal.UseExceptions(); from scipy import ndimage
S = sys.argv[3] if len(sys.argv) > 3 else "02GA024"; B = rf"{_WR}\models\{S}"; TO = 53; OUT = (float(sys.argv[1]), float(sys.argv[2]))
T = {int(r['OLC_code']): r for r in csv.DictReader(open(rf"{_WR}\models\landcover_parameters_OLC.csv"))}
lc = gdal.Open(B + r"\inputs\landcover_OLC2020.tif"); gt = lc.GetGeoTransform(); L0 = lc.GetRasterBand(1).ReadAsArray()
H = gdal.Open(B + r"\inputs\soil_HSG.tif").ReadAsArray(); Hf = np.where((H >= 1) & (H <= 4), H, 2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from siteconf import inside, ntake, update_json
W = (L0 >= 31) & (L0 <= 38) & inside(B + r"\inputs", lc); lab, n = ndimage.label(W, structure=np.ones((3, 3)))  # inside the model perimeter only
ids = np.arange(1, n + 1); sz = ndimage.sum(W, lab, ids)
st = gdal.Warp('', B + r"\inputs\burn_depth.tif", format='MEM', outputBounds=(gt[0], gt[3] + gt[5] * lc.RasterYSize, gt[0] + gt[1] * lc.RasterXSize, gt[3]),
               xRes=gt[1], yRes=abs(gt[5]), resampleAlg='max').ReadAsArray()
near = ndimage.binary_dilation(st > 0, iterations=3)
rip = ndimage.maximum(near, lab, ids) > 0
cy, cx = np.array(ndimage.center_of_mass(W, lab, ids)).T; d = np.hypot(gt[0] + (cx + .5) * gt[1] - OUT[0], gt[3] + (cy + .5) * gt[5] - OUT[1])
o = np.argsort(d); cum = np.cumsum(sz[o]) / sz.sum(); lower = np.zeros(n, bool); lower[o[:ntake(cum, 0.5)]] = True
def write(tag, L):
    O = B + rf"\ras\LC_{tag}"; os.makedirs(O, exist_ok=True)
    codes = [c for c in sorted(T) if (L == c).any()]; lcid = np.zeros(L.shape, np.int32); lcrows = []
    for i, c in enumerate(codes, 1): lcid[L == c] = i; lcrows.append((i, f"{c} {T[c]['name']}".replace('/', '-')[:46], float(T[c]['mannings_n'])))
    inid = np.zeros(L.shape, np.int32); inrows = []; k = 0
    for c in codes:
        for h in range(1, 5):
            m = (L == c) & (Hf == h)
            if m.any(): k += 1; inid[m] = k; inrows.append((k, f"{c}_{'ABCD'[h-1]}", float(T[c]['CN_' + 'ABCD'[h-1]])))
    drv = gdal.GetDriverByName('GTiff')
    for nm, a in [('LandCover', lcid), ('InfiltrationSCS', inid)]:
        dd = drv.Create(O + rf"\{nm}_{tag}.tif", a.shape[1], a.shape[0], 1, gdal.GDT_Int32, ['COMPRESS=DEFLATE', 'TILED=YES', 'BLOCKXSIZE=256', 'BLOCKYSIZE=256'])
        dd.SetGeoTransform(gt); dd.SetProjection(lc.GetProjection()); dd.GetRasterBand(1).WriteArray(a); dd = None
    s = osr.SpatialReference(wkt=lc.GetProjection()); s.MorphToESRI()
    json.dump({'lc': lcrows, 'inf': inrows, 'prj': s.ExportToWkt()}, open(O + r"\tables.json", "w"))
LPx = {}
for tag, sel in (('rip', rip), ('norip', ~rip), ('upper', ~lower), ('lower', lower)):
    L = L0.copy(); L[np.isin(lab, ids[sel])] = TO; write(tag, L)
    print(tag, 'patches', int(sel.sum()), 'of', n, 'wetland area removed %.0f%%' % (100 * sz[sel].sum() / sz.sum()), '(%.0f ha)' % (sz[sel].sum() * gt[1] ** 2 / 1e4))
    LPx[{'rip': 'riparian', 'norip': 'non_riparian', 'upper': 'upper_half', 'lower': 'lower_half'}[tag]] = int(round(100 * sz[sel].sum() / sz.sum()))
update_json(B, loc_pct=LPx)
