# Site configuration helper. Each model folder has site.json: station, name (HEC-RAS project and 2D area name),
# title, lidar (VRTs, highest priority last). load() accepts a station id or a model folder path.
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import json, os
ROOT = _WR
def load(x):
    d = x if os.path.isdir(x) and os.path.exists(os.path.join(x, 'site.json')) else os.path.join(ROOT, 'models', x)
    c = json.load(open(os.path.join(d, 'site.json'))); c['dir'] = d; c['inputs'] = os.path.join(d, 'inputs'); c['ras'] = os.path.join(d, 'ras')
    c['lidar_paths'] = [os.path.join(ROOT, 'lidar', c['station'], v) for v in c['lidar']]
    return c
def inside(inputs_dir, ref):
    """Boolean mask of the model perimeter (inputs/perimeter.shp) on the grid of the open GDAL dataset ref.
    Wetland patches must be drawn only inside it: the land-cover raster extends beyond the model (fixed 2026-12-09)."""
    from osgeo import gdal, ogr
    d = gdal.GetDriverByName('MEM').Create('', ref.RasterXSize, ref.RasterYSize, 1, gdal.GDT_Byte)
    d.SetGeoTransform(ref.GetGeoTransform()); d.SetProjection(ref.GetProjection())
    v = ogr.Open(os.path.join(inputs_dir, 'perimeter.shp')); gdal.RasterizeLayer(d, [1], v.GetLayer(), burn_values=[1])
    return d.ReadAsArray() == 1
def in_model(sj, scenario, x):
    """Actual % of the in-model wetland area removed by a plan (site.json in_model_pct; identity for sites built after 2026-12-09)."""
    im = sj.get('in_model_pct', {}); x = int(x)
    if scenario in im: return im[scenario]
    if scenario in ('LC', 'storage', 'combined'): return im.get('rand', {}).get(str(x), x)
    return x
def ntake(cum, f):
    """Number of patches, in removal order, whose cumulative area share is closest to the target f (0-1).
    Laurel and Speed used 'first patch that reaches f' (searchsorted+1), which overshoots when a big patch comes next;
    sites built after 2026-12-09 use the closest share. The actual shares are stored in site.json in_model_pct."""
    import numpy as np
    return int(np.argmin(np.abs(np.r_[0.0, cum] - f)))
def update_json(site_dir, **kw):
    """Merge keys into site.json (nested dicts merged one level)."""
    p = os.path.join(site_dir, 'site.json'); d = json.load(open(p))
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(d.get(k), dict): d[k].update(v)
        else: d[k] = v
    json.dump(d, open(p, 'w'), indent=1)
