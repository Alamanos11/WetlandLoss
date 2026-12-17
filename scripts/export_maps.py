# Maximum flood-depth maps for the T100 baseline (p02) and the all-wetland-lost run (p09) at every site, and their difference.
# Depth is computed exactly as in the result tables: cell maximum water surface minus the 2 m burned terrain
# (analysis/pix_cells.npz), then averaged to 10 m (dry 2 m pixels count as zero) to keep the files small.
# Two steps, because h5py and gdal live in different Python installs:
#   anaconda:  export_maps.py wse  <work dir>              -> <work dir>/<station>_<plan>_wse.npy
#   QGIS:      export_maps.py maps <work dir> <repo dir>   -> <repo>/results/flood_maps/*.tif, <repo>/figures/...
# (written 2026-12-16 for the paper repository)
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import sys, os, json
import numpy as np
ROOT = _WR; SITES = ['02GA024', '02GA040', '02GA041', '02GB006', '02GB010']; RUNS = {'p02': 'baseline', 'p09': 'all_wetland_lost'}
mode, WORK = sys.argv[1], sys.argv[2]; os.makedirs(WORK, exist_ok=True)
name = lambda s: json.load(open(os.path.join(ROOT, 'models', s, 'site.json')))['name']

if mode == 'wse':
    import h5py, csv
    for s in SITES:
        M = os.path.join(ROOT, 'models', s); NM = name(s)
        plans = {r['plan']: r for r in csv.DictReader(open(os.path.join(M, 'results', 'plans.csv')))}
        for p in RUNS:
            with h5py.File(os.path.join(M, plans[p]['result_file']), 'r') as f:
                nc = int(f['Geometry/2D Flow Areas/Attributes'][0]['Cell Count'])
                w = f['Results/Unsteady/Output/Output Blocks/Base Output/Summary Output/2D Flow Areas/' + NM + '/Maximum Water Surface'][0][:nc]
            np.save(os.path.join(WORK, f'{s}_{p}_wse.npy'), w.astype('f4')); print(s, p, nc)
    sys.exit()

# ---------------- maps (QGIS python)
from osgeo import gdal, ogr
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from scipy import ndimage
gdal.UseExceptions(); ogr.UseExceptions()
REPO = sys.argv[3]; OM = os.path.join(REPO, 'results', 'flood_maps'); os.makedirs(OM, exist_ok=True)
F = 5  # 2 m -> 10 m
div = LinearSegmentedColormap.from_list('d', ['#257de0', '#e6e6e6', '#f47230'])
seq = LinearSegmentedColormap.from_list('s', ['#e8f1fb', '#257de0', '#0b3f78'])
summary = []; panels = []
for s in SITES:
    M = os.path.join(ROOT, 'models', s); NM = name(s)
    t = gdal.Open(os.path.join(M, 'inputs', 'terrain_2m_burn.tif')); gt = t.GetGeoTransform(); nd = t.GetRasterBand(1).GetNoDataValue()
    Z = t.GetRasterBand(1).ReadAsArray().astype('f4')
    m = gdal.GetDriverByName('MEM').Create('', t.RasterXSize, t.RasterYSize, 1, gdal.GDT_Byte); m.SetGeoTransform(gt); m.SetProjection(t.GetProjection())
    pds = ogr.Open(os.path.join(M, 'inputs', 'perimeter.shp')); gdal.RasterizeLayer(m, [1], pds.GetLayer(0), burn_values=[1])
    inside = (m.ReadAsArray() == 1) & (Z != nd); r, c = np.nonzero(inside)   # same pixel order as cellidx.py
    P = np.load(os.path.join(M, 'analysis', 'pix_cells.npz')); idx = P['idx']; assert len(idx) == len(r), (s, len(idx), len(r))
    H, W = Z.shape; h, w = H // F, W // F
    def agg(a):  # mean over F x F blocks of in-model pixels; NaN where no pixel is inside
        a = a[:h * F, :w * F].reshape(h, F, w, F); k = inside[:h * F, :w * F].reshape(h, F, w, F)
        n = k.sum(axis=(1, 3)); sm = np.where(k, a, 0).sum(axis=(1, 3))
        return np.where(n > 0, sm / np.maximum(n, 1), np.nan)
    D = {}
    for p, lab in RUNS.items():
        wse = np.load(os.path.join(WORK, f'{s}_{p}_wse.npy')); d2 = np.zeros(Z.shape, 'f4'); d2[r, c] = np.maximum(wse[idx] - Z[r, c], 0)
        D[p] = agg(d2)
    D['diff'] = D['p09'] - D['p02']
    gt10 = (gt[0], gt[1] * F, 0, gt[3], 0, gt[5] * F)
    for k, lab in (('p02', 'T100_baseline_maxdepth_cm'), ('p09', 'T100_all_wetland_lost_maxdepth_cm'), ('diff', 'T100_change_maxdepth_cm')):
        a = np.where(np.isnan(D[k]), -9999, np.round(D[k] * 100)).astype(np.int16)
        o = gdal.GetDriverByName('GTiff').Create(os.path.join(OM, f'{s}_{NM}_{lab}.tif'), w, h, 1, gdal.GDT_Int16, ['COMPRESS=DEFLATE', 'PREDICTOR=2', 'TILED=YES'])
        o.SetGeoTransform(gt10); o.SetProjection(t.GetProjection()); b = o.GetRasterBand(1); b.SetNoDataValue(-9999); b.WriteArray(a)
        b.SetDescription(f'{NM} {lab}: mean of 2 m maximum depths in each 10 m cell, cm'); o = None
    # wetland outline at 10 m from the OLC raster (classes 31-38), for the figure
    lc = gdal.Open(os.path.join(M, 'inputs', 'landcover_OLC2020.tif'))
    wet = gdal.Warp('', lc, format='MEM', outputBounds=(gt10[0], gt10[3] + gt10[5] * h, gt10[0] + gt10[1] * w, gt10[3]), width=w, height=h, resampleAlg='near').ReadAsArray()
    wet = (wet >= 31) & (wet <= 38) & ~np.isnan(D['p02'])
    ext = (gt10[0] / 1000, (gt10[0] + gt10[1] * w) / 1000, (gt10[3] + gt10[5] * h) / 1000, gt10[3] / 1000)
    cell = (gt10[1]) ** 2 / 1e6
    sm = dict(site=NM, deep_base_km2=float(np.nansum(D['p02'] > 0.3) * cell), deep_loss_km2=float(np.nansum(D['p09'] > 0.3) * cell),
              up_km2=float(np.nansum(D['diff'] > 0.05) * cell), down_km2=float(np.nansum(D['diff'] < -0.05) * cell))
    summary.append(sm); panels.append((NM, D, wet, ext))
    # per-site figure: baseline depth, all wetland lost, change
    fig, ax = plt.subplots(1, 3, figsize=(15, 5.2), constrained_layout=True)
    for a_, k, ttl in ((ax[0], 'p02', 'Baseline'), (ax[1], 'p09', 'All wetland converted to cropland')):
        im = a_.imshow(np.ma.masked_less(D[k], 0.1), cmap=seq, vmin=0.1, vmax=2.0, extent=ext, interpolation='nearest')
        a_.set_title(f'{ttl}: max depth (m), T100', fontsize=11)
    fig.colorbar(im, ax=ax[:2], shrink=0.8, label='Maximum depth, m (shown above 0.1 m)')
    im2 = ax[2].imshow(np.ma.masked_inside(D['diff'], -0.02, 0.02), cmap=div, vmin=-0.5, vmax=0.5, extent=ext, interpolation='nearest')
    ax[2].contour(wet.astype(float), levels=[0.5], colors='#555555', linewidths=0.4, extent=(ext[0], ext[1], ext[3], ext[2]))
    ax[2].set_title('Change in max depth (m); grey lines: wetland lost', fontsize=11)
    fig.colorbar(im2, ax=ax[2], shrink=0.8, label='Change, m (|change| < 0.02 m blank)')
    for a_ in ax:
        a_.set_xlabel('Easting, km (UTM 17N)'); a_.set_ylabel('Northing, km'); a_.set_aspect('equal'); a_.tick_params(labelsize=8)
        a_.contour(np.isnan(D['p02']).astype(float), levels=[0.5], colors='#222222', linewidths=0.6, extent=(ext[0], ext[1], ext[3], ext[2]))
    fig.suptitle(f'{NM} ({s}): T100 maximum flood depth, baseline and all wetland lost', fontsize=12)
    od = os.path.join(REPO, 'figures', 'sites', f'{s}_{NM}'); os.makedirs(od, exist_ok=True)
    fig.savefig(os.path.join(od, 'depth_maps_T100.png'), dpi=150); plt.close(fig)
    print(sm)
import csv
with open(os.path.join(OM, 'flood_map_summary.csv'), 'w', newline='') as fh:
    wr = csv.DictWriter(fh, fieldnames=list(summary[0])); wr.writeheader(); wr.writerows([{k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items()} for x in summary])
# cross-site change maps
fig, ax = plt.subplots(1, 5, figsize=(20, 5.5), constrained_layout=True)
for a_, (NM, D, wet, ext) in zip(ax, panels):
    im2 = a_.imshow(np.ma.masked_inside(D['diff'], -0.02, 0.02), cmap=div, vmin=-0.5, vmax=0.5, extent=ext, interpolation='nearest')
    a_.contour(wet.astype(float), levels=[0.5], colors='#555555', linewidths=0.3, extent=(ext[0], ext[1], ext[3], ext[2]))
    a_.contour(np.isnan(D['p02']).astype(float), levels=[0.5], colors='#222222', linewidths=0.6, extent=(ext[0], ext[1], ext[3], ext[2]))
    a_.set_title(NM, fontsize=12); a_.set_aspect('equal'); a_.set_xticks([]); a_.set_yticks([])
fig.colorbar(im2, ax=ax, shrink=0.7, label='Change in T100 maximum depth when all wetland is lost, m')
fig.savefig(os.path.join(REPO, 'figures', 'synthesis', 'fig8_depth_change_maps.png'), dpi=150); plt.close(fig)
print('done')
