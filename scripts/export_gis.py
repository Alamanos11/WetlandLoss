# Exports the model domains and the wetland-loss scenario definitions to one GeoPackage (QGIS python, arg = output .gpkg).
# Layers (EPSG:26917, NAD83 / UTM 17N):
#   model_domains   2D flow-area perimeter of each model (inputs/perimeter.shp), with mesh cell count and spacing
#   gauged_basins   WSC drainage basin of each gauge (boundaries/sites.gpkg, basins_on)
#   outlet_bc_lines outlet boundary-condition line of each model (text geometry g02)
#   wetland_patches every in-model wetland patch (OLC 2020 classes 31-38, 8-connected, as scen_lc.py labels them), with the
#                   scenarios that remove it. Membership is read from the land-cover layers HEC-RAS actually used (ras/LC_*),
#                   so it is exact even where the patch order was drawn differently (Laurel and Speed, see site.json).
# usage: export_gis.py <out.gpkg>     (written 2026-12-16 for the paper repository)
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import sys, os, json, csv
import numpy as np
from osgeo import gdal, ogr, osr
from scipy import ndimage
gdal.UseExceptions(); ogr.UseExceptions()
ROOT = _WR; SITES = ['02GA024', '02GA040', '02GA041', '02GB006', '02GB010']
OUT = sys.argv[1]
OLC = {int(r['OLC_code']): r['name'] for r in csv.DictReader(open(os.path.join(ROOT, 'models', 'landcover_parameters_OLC.csv')))}
srs = osr.SpatialReference(); srs.ImportFromEPSG(26917)
if os.path.exists(OUT): os.remove(OUT)
ds = ogr.GetDriverByName('GPKG').CreateDataSource(OUT)

def layer(name, gtype, fields):
    l = ds.CreateLayer(name, srs, gtype, ['GEOMETRY_NAME=geom'])
    for n, t in fields: l.CreateField(ogr.FieldDefn(n, t))
    return l

def add(l, geom, **kw):
    f = ogr.Feature(l.GetLayerDefn())
    for k, v in kw.items():
        if v is not None: f.SetField(k, v)
    f.SetGeometry(geom); l.CreateFeature(f)

def codes_of(folder, tag=''):
    """OLC code per pixel of a HEC-RAS land-cover layer (ids mapped back through tables.json)."""
    tif = [x for x in os.listdir(folder) if x.startswith('LandCover') and x.endswith('.tif')][0]
    ids = gdal.Open(os.path.join(folder, tif)).ReadAsArray()
    lut = np.zeros(ids.max() + 1, np.int32)
    for i, name, n in json.load(open(os.path.join(folder, 'tables.json')))['lc']: lut[i] = int(name.split()[0])
    return lut[ids]

I, S_, R = ogr.OFTInteger, ogr.OFTString, ogr.OFTReal
Ldom = layer('model_domains', ogr.wkbMultiPolygon, [('station', S_), ('site', S_), ('title', S_), ('area_km2', R), ('mesh_cells', I), ('mesh_spacing_m', R), ('wetland_ha', R), ('wetland_pct', R)])
Lbas = layer('gauged_basins', ogr.wkbMultiPolygon, [('station', S_), ('name', S_), ('area_km2', R)])
Lbc = layer('outlet_bc_lines', ogr.wkbLineString, [('station', S_), ('site', S_), ('normal_depth_slope', R)])
Lw = layer('wetland_patches', ogr.wkbMultiPolygon, [('station', S_), ('site', S_), ('patch_id', I), ('area_ha', R), ('olc_class', I), ('class_name', S_),
           ('random_step', I), ('random_step_seed2', I), ('riparian', I), ('basin_half', S_), ('in_urban_test', I)])
bds = ogr.Open(os.path.join(ROOT, 'boundaries', 'sites.gpkg')); bas = bds.GetLayer('basins_on')
for S in SITES:
    M = os.path.join(ROOT, 'models', S); SJ = json.load(open(os.path.join(M, 'site.json'))); NM = SJ['name']; RAS = os.path.join(M, 'ras')
    # --- domain
    pds = ogr.Open(os.path.join(M, 'inputs', 'perimeter.shp')); per = pds.GetLayer(0); ft = per.GetNextFeature(); g = ogr.ForceToMultiPolygon(ft.GetGeometryRef().Clone()); per.ResetReading()
    # --- mesh size from the text geometry
    txt = open(os.path.join(RAS, f'{NM}.g02'), encoding='latin-1').read().splitlines()
    npts = [int(l.split('=')[1].split(',')[0]) for l in txt if l.startswith('Storage Area 2D Points=')]
    # --- outlet BC line (fixed-width 16-character coordinates after 'BC Line Arc=')
    k = [i for i, l in enumerate(txt) if l.startswith('BC Line Arc=')][0]; n = int(txt[k].split('=')[1]); vals = []
    j = k + 1
    while len(vals) < 2 * n:
        s = txt[j]; vals += [float(s[q:q + 16]) for q in range(0, len(s.rstrip()), 16)]; j += 1
    line = ogr.Geometry(ogr.wkbLineString)
    for q in range(n): line.AddPoint_2D(vals[2 * q], vals[2 * q + 1])
    add(Lbc, line, station=S, site=NM, normal_depth_slope=0.005)
    # --- gauged basin
    bas.SetAttributeFilter(f"StationNum = '{S}'")
    for f in bas: add(Lbas, ogr.ForceToMultiPolygon(f.GetGeometryRef().Clone()), station=S, name=f.GetField('NameNom'), area_km2=f.GetField('Area_km2'))
    # --- wetland patches (same labelling as scen_lc.py, inside the perimeter)
    lc = gdal.Open(os.path.join(M, 'inputs', 'landcover_OLC2020.tif')); L0 = lc.ReadAsArray(); gt = lc.GetGeoTransform()
    mem = gdal.GetDriverByName('MEM').Create('', lc.RasterXSize, lc.RasterYSize, 1, gdal.GDT_Byte); mem.SetGeoTransform(gt); mem.SetProjection(lc.GetProjection())
    gdal.RasterizeLayer(mem, [1], per, burn_values=[1]); inside = mem.ReadAsArray() == 1
    W = (L0 >= 31) & (L0 <= 38) & inside
    lab, npatch = ndimage.label(W, structure=np.ones((3, 3))); ids = np.arange(1, npatch + 1)
    area_ha = ndimage.sum(W, lab, ids) * abs(gt[1] * gt[5]) / 1e4
    base = codes_of(os.path.join(RAS, 'Land Classification'))
    def frac(folder):
        p = os.path.join(RAS, folder)
        if not os.path.isdir(p): return None
        ch = (codes_of(p) != base) & W
        return ndimage.sum(ch, lab, ids) / ndimage.sum(W, lab, ids)
    step = np.zeros(npatch, int)
    for f_ in (100, 75, 50, 25):
        fr = frac(f'LC_rand{f_}'); step[fr > 0.5] = f_
    step2 = np.zeros(npatch, int); has2 = os.path.isdir(os.path.join(RAS, 'LC_rand25s2'))
    if has2:
        step2[:] = 100
        for f_ in (75, 50, 25):
            fr = frac(f'LC_rand{f_}s2'); step2[fr > 0.5] = f_
    rip = frac('LC_rip') > 0.5; up = frac('LC_upper') > 0.5; lo = frac('LC_lower') > 0.5
    urb = frac('LC_rand100urb')
    dom = np.array([np.bincount(L0[lab == i]).argmax() for i in ids]) if npatch < 3000 else None
    if dom is None:  # faster mode for many patches
        order = np.argsort(lab.ravel()); lv = lab.ravel()[order]; cv = L0.ravel()[order]; dom = np.zeros(npatch, int)
        starts = np.searchsorted(lv, ids); ends = np.searchsorted(lv, ids, side='right')
        for i in range(npatch): dom[i] = np.bincount(cv[starts[i]:ends[i]]).argmax()
    # polygonize the patch labels (8-connected, as labelled)
    pm = gdal.GetDriverByName('MEM').Create('', lc.RasterXSize, lc.RasterYSize, 1, gdal.GDT_Int32); pm.SetGeoTransform(gt); pm.SetProjection(lc.GetProjection())
    pm.GetRasterBand(1).WriteArray(lab.astype(np.int32)); pm.GetRasterBand(1).SetNoDataValue(0)
    vm = ogr.GetDriverByName('Memory').CreateDataSource(''); vl = vm.CreateLayer('p', srs, ogr.wkbPolygon); vl.CreateField(ogr.FieldDefn('patch', I))
    gdal.Polygonize(pm.GetRasterBand(1), pm.GetRasterBand(1), vl, 0, ['8CONNECTED=8'])
    parts = {}
    for f in vl: parts.setdefault(f.GetField('patch'), []).append(f.GetGeometryRef().Clone())
    for i in ids:
        mp = ogr.Geometry(ogr.wkbMultiPolygon)
        for p in parts[int(i)]: mp.AddGeometry(p)
        half = 'upper' if up[i - 1] else ('lower' if lo[i - 1] else '')
        add(Lw, mp, station=S, site=NM, patch_id=int(i), area_ha=round(float(area_ha[i - 1]), 2), olc_class=int(dom[i - 1]), class_name=OLC.get(int(dom[i - 1]), ''),
            random_step=int(step[i - 1]), random_step_seed2=int(step2[i - 1]) if has2 else None, riparian=int(rip[i - 1]), basin_half=half,
            in_urban_test=int(urb[i - 1] > 0.5) if urb is not None else None)
    wha = float(area_ha.sum()); A = g.GetArea()
    add(Ldom, g, station=S, site=NM, title=SJ.get('title', ''), area_km2=round(A / 1e6, 2), mesh_cells=npts[0] if npts else None, mesh_spacing_m=30.0,
        wetland_ha=round(wha, 1), wetland_pct=round(100 * wha * 1e4 / A, 2))
    print(S, NM, 'patches', npatch, 'wetland ha', round(wha), 'removed by step', {f_: round(float(area_ha[(step > 0) & (step <= f_)].sum() / wha * 100)) for f_ in (25, 50, 75, 100)},
          'riparian %', round(float(area_ha[rip].sum() / wha * 100)), 'upper %', round(float(area_ha[up].sum() / wha * 100)),
          ('seed2 ' + str({f_: round(float(area_ha[step2 <= f_].sum() / wha * 100)) for f_ in (25, 50, 75)})) if has2 else '')
ds = None; print('wrote', OUT)
