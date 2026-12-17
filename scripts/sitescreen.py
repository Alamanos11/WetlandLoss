# Screens candidate WSC catchments for a new site: area, OLC 2020 land-cover shares (wetland 31-38, cropland 53, built-up 51-52),
# GRCA soil coverage and HSG shares (soil_lu.shp, drainage-class HSG), and the LiDAR DTM projects that intersect the basin.
# usage (QGIS python): sitescreen.py 02GA005 02GA030 ...
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import sys, json, urllib.request, urllib.parse, numpy as np; from osgeo import gdal, ogr, osr; gdal.UseExceptions()
B = _WR; utm = osr.SpatialReference(); utm.ImportFromEPSG(26917); utm.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
OLC = f'OpenFileGDB:"{B}/landcover/raw/ONTARIO_LAND_COVER_Version_1_0_Geodatabase/ONTARIO_LAND_COVER_VERSION_1_0.gdb":ONTARIO_LAND_COVER_2020_BASELINE_Version_1_0'
IMG = 'https://ws.geoservices.lrc.gov.on.ca/arcgis5/rest/services/Elevation/Ontario_DTM_LidarDerived/ImageServer/query'
ds = ogr.Open(f'{B}/boundaries/wsc_raw/MDA_ADP_02.gpkg'); L = ds.GetLayer(0)
sds = ogr.Open(f'{_WR}/soils/soil_lu.shp'); SL = sds.GetLayer()
R = 20.0
for S in sys.argv[1:]:
    L.SetAttributeFilter(f"StationNum='{S}'"); F0 = L.GetNextFeature(); g = F0.GetGeometryRef().Clone()
    t = osr.CoordinateTransformation(L.GetSpatialRef(), utm); g.Transform(t); x0, x1, y0, y1 = g.GetEnvelope()
    w, h = int((x1 - x0) / R) + 1, int((y1 - y0) / R) + 1
    def grid():
        d = gdal.GetDriverByName('MEM').Create('', w, h, 1, gdal.GDT_Byte); d.SetGeoTransform((x0, R, 0, y1, 0, -R)); d.SetProjection(utm.ExportToWkt()); return d
    mem = ogr.GetDriverByName('Memory').CreateDataSource(''); bl = mem.CreateLayer('b', utm); f = ogr.Feature(bl.GetLayerDefn()); f.SetGeometry(g); bl.CreateFeature(f)
    dm = grid(); gdal.RasterizeLayer(dm, [1], bl, burn_values=[1]); m = dm.ReadAsArray() == 1; n = m.sum()
    lc = gdal.Warp('', OLC, format='MEM', outputBounds=(x0, y1 - h * R, x0 + w * R, y1), xRes=R, yRes=R, dstSRS='EPSG:26917', resampleAlg='near').ReadAsArray()[:h, :w]
    pct = lambda a: round(100 * (a & m).sum() / n, 1)
    wet = pct((lc >= 31) & (lc <= 38)); crop = pct(lc == 53); built = pct((lc == 51) | (lc == 52)); forest = pct((lc >= 21) & (lc <= 25))
    # GRCA soils
    SL.SetSpatialFilterRect(x0, y0, x1, y1); sl = mem.CreateLayer('s', utm); sl.CreateField(ogr.FieldDefn('h', ogr.OFTInteger)); mp = {'A': 1, 'B': 2, 'C': 3, 'D': 4}
    for q in SL:
        c = (q.GetField('soil_code') or '').strip()[:1]
        if c in mp: nf = ogr.Feature(sl.GetLayerDefn()); nf.SetGeometry(q.GetGeometryRef()); nf.SetField('h', mp[c]); sl.CreateFeature(nf)
    SL.SetSpatialFilter(None); ds2 = grid(); gdal.RasterizeLayer(ds2, [1], sl, options=['ATTRIBUTE=h']); hs = ds2.ReadAsArray()
    soil = pct(hs > 0); hsg = [pct(hs == k) for k in (1, 2, 3, 4)]
    # LiDAR projects (tile footprints, category 1)
    geom = json.dumps({"xmin": x0, "ymin": y0, "xmax": x1, "ymax": y1, "spatialReference": {"wkid": 26917}})
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(IMG, data=urllib.parse.urlencode({"where": "Category=1", "geometry": geom, "geometryType": "esriGeometryEnvelope",
            "spatialRel": "esriSpatialRelIntersects", "outFields": "Project", "returnGeometry": "false", "f": "json"}).encode()), timeout=300))
        from collections import Counter; pj = dict(Counter(ft['attributes']['Project'] for ft in r.get('features', [])))
    except Exception as e: pj = 'query failed ' + str(e)[:80]
    print(f"{S} {F0.GetField('NameNom')} | {n * R * R / 1e6:.0f} km2 | wetland {wet}% crop {crop}% built {built}% forest {forest}% | GRCA soil cover {soil}% HSG A-D {hsg} | LiDAR tiles {pj}", flush=True)
