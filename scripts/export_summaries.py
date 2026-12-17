# Summary tables for the supplementary-material repository (QGIS python: gdal + numpy).
# usage: export_summaries.py <repo dir> <run_inventory.csv>
# Writes model/<station>_<site>/model_settings.csv (choices read from the HEC-RAS plan, flow and geometry files),
# model/<station>_<site>/land_cover_layers.csv (one row per land-cover layer used: change, converted wetland, mean n and CN
# inside the model), and results/run_summary.csv (runs, completion, volume accounting and checks per site).
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import os, sys, csv, json, re
import numpy as np
from osgeo import gdal
gdal.UseExceptions()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from siteconf import inside
ROOT = _WR; REPO, INV = sys.argv[1], sys.argv[2]
SITES = ['02GA024', '02GA040', '02GA041', '02GB006', '02GB010']
SJ = {s: json.load(open(os.path.join(ROOT, 'models', s, 'site.json'))) for s in SITES}
NAME = {s: SJ[s]['name'] for s in SITES}
TITLE = {s: SJ[s]['title'] for s in SITES}
inv = list(csv.DictReader(open(INV, encoding='utf-8')))
LIDAR = {'02GA024': 'OMAFRA Lidar Lake Erie 2016-18', '02GA040': 'OMAFRA Lidar Lake Erie 2016-18, gaps filled from DEDSFM Upper Thames-Grand River 2025',
         '02GA041': 'DEDSFM Upper Thames-Grand River 2025', '02GB006': 'OMAFRA Lidar Lake Erie 2016-18', '02GB010': 'OMAFRA Lidar Lake Erie 2016-18'}
SMOOTHED = {'02GA041', '02GB006'}
STORM_NAME = {'T2': '2-year', 'T25': '25-year', 'T100': '100-year', 'T100_SSP245': '100-year, SSP2-4.5 2041-2070'}
ROB = {'wetn008_base': 'swamp n 0.08', 'wetn016_base': 'swamp n 0.16', 'slope0.001_base': 'outlet slope 0.001', 'slope0.02_base': 'outlet slope 0.02',
       'SWE_base': 'full-momentum equations (SWE-ELM)', 'mesh15_base': '15 m mesh', 'AMC3_base': 'wet antecedent conditions (CN III)',
       'LC_seed2': 'second random removal order', 'LC_urban': 'urban land cover instead of cropland'}

def keyvals(path):
    d = {}
    for line in open(path, encoding='latin-1'):
        if '=' in line:
            k, v = line.rstrip('\r\n').split('=', 1); d.setdefault(k.strip(), v.strip())
    return d

def w(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        cw = csv.writer(f, lineterminator='\n'); cw.writerow(header); cw.writerows(rows)

def fmt(x, n=1): return f'{x:,.{n}f}'

summary = {}
for s in SITES:
    n = NAME[s]; R = os.path.join(ROOT, 'models', s, 'ras'); tag = f'{s}_{n}'
    runs = [r for r in inv if r['station'] == s]
    p02 = next(r for r in runs if r['plan'] == 'p02' and r['run_group'] == 'main')
    P = keyvals(os.path.join(R, f'{n}.p02')); U = keyvals(os.path.join(R, f'{n}.u01')); G = keyvals(os.path.join(R, f'{n}.g02'))
    cell = G['Storage Area Point Generation Data'].split(',')[2]
    bc = [float(v) for v in G['BC Line Middle Position'].split(',')]
    rain = {}
    for r in runs:
        if r['run_group'] == 'main': rain.setdefault(r['storm'], float(r['rain_mm']))
    hy = list(csv.DictReader(open(os.path.join(ROOT, 'models', s, 'hyetographs', f'{s}_historical_T100_24h_AB15min.csv'))))
    pk = max(hy, key=lambda h: float(h['depth_mm']))
    rob = sorted({ROB[r['scenario']] for r in runs if r['scenario'] in ROB}, key=list(ROB.values()).index)
    win = sorted({float(r['sim_hours']) for r in runs if r['run_group'] == 'main'})
    rows = [
        ('General', 'Software', 'HEC-RAS 7.0.2'),
        ('General', 'Model type', 'Two-dimensional unsteady flow; rain-on-grid (precipitation applied to the 2D flow area)'),
        ('General', 'Coordinate system', 'NAD83 / UTM zone 17N (EPSG:26917)'),
        ('Domain and mesh', '2D flow area', f'Drainage basin of WSC gauge {s} buffered by 100 m' + (', perimeter smoothed' if s in SMOOTHED else '')),
        ('Domain and mesh', 'Area (km2)', fmt(float(p02['area_km2']), 1)),
        ('Domain and mesh', 'Nominal cell size (m)', cell),
        ('Domain and mesh', 'Number of cells', f"{int(p02['cells']):,}"),
        ('Domain and mesh', 'Mean cell size (m)', p02['mean_cell_size_m']),
        ('Terrain', 'Source', f'Ontario lidar-derived DTM: {LIDAR[s]}'),
        ('Terrain', 'Resolution', '2 m (DTM averaged to 2 m)'),
        ('Terrain', 'Stream conditioning', 'Elevations made non-increasing along Ontario Hydro Network watercourses in the flow direction (lowered only where the flow path is blocked)'),
        ('Roughness', "Manning's n", "By Ontario Land Cover 2020 class (10 m); values in landcover_parameters_OLC.csv"),
        ('Roughness', "Default Manning's n of the 2D area", G['Storage Area Mannings']),
        ('Infiltration', 'Method', 'SCS curve number'),
        ('Infiltration', 'Curve number', 'By land-cover class and hydrologic soil group (GRCA soils layer), average antecedent conditions (AMC II); values in landcover_parameters_OLC.csv'),
        ('Infiltration', 'Initial abstraction ratio', '0.2'),
        ('Precipitation', 'Design storm', f"IDF_CC 24 h alternating-block hyetograph, 15 min blocks, peak block ending at {int(pk['t_end_min']) / 60:g} h; spatially uniform"),
        ('Precipitation', 'Storm depths (mm)', '; '.join(f'{STORM_NAME[k]} {rain[k]:.1f}' for k in ('T2', 'T25', 'T100', 'T100_SSP245') if k in rain)),
        ('Boundary conditions', 'Outlet', f"Normal depth, friction slope {U['Friction Slope'].split(',')[0]}; boundary line centred at {bc[0]:.0f} E, {bc[1]:.0f} N"),
        ('Boundary conditions', 'Initial conditions', 'Dry'),
        ('Computation', 'Equation set', 'Diffusion wave'),
        ('Computation', 'Time step', f"Adaptive (Courant {P['Computation Time Step Min Courant']}-{P['Computation Time Step Max Courant']}), starting at {P['Computation Interval'].replace('SEC', ' s')}"),
        ('Computation', 'Implicit weighting factor (theta)', P['UNET D2 Theta']),
        ('Computation', 'Water surface tolerance (m)', P['UNET D2 Z Tol']),
        ('Computation', 'Volume tolerance (m)', P['UNET D2 Volume Tol']),
        ('Computation', 'Maximum iterations', P['UNET D2 Max Iterations']),
        ('Computation', 'Matrix solver', P['UNET D2 SolverType']),
        ('Computation', 'Simulation window (h)', ', '.join(f'{x:g}' for x in win)),
        ('Output', 'Hydrograph output interval', P['Output Interval'].replace('MIN', ' min')),
        ('Output', 'Mapping output interval', P['Mapping Interval'].replace('HOUR', ' h')),
        ('Runs', 'Main runs', str(sum(r['run_group'] == 'main' for r in runs))),
        ('Runs', 'Robustness runs', str(sum(r['run_group'] == 'robustness' for r in runs)) + (f" ({'; '.join(rob)})" if rob else '')),
    ]
    if any(r['run_group'] == 'window test' for r in runs):
        rows.append(('Runs', 'Simulation-length tests', 'T100 baseline simulated for 48 h and 144 h'))
    w(os.path.join(REPO, 'model', tag, 'model_settings.csv'), ['category', 'setting', 'value'], rows)

    # ---------- land-cover layers
    def layer(folder):
        d = os.path.join(R, folder); fs = os.listdir(d)
        tb = json.load(open(os.path.join(d, 'tables.json')))
        lc = gdal.Open(os.path.join(d, next(f for f in fs if f.startswith('LandCover') and f.endswith('.tif'))))
        cn = gdal.Open(os.path.join(d, next(f for f in fs if f.startswith('InfiltrationSCS') and f.endswith('.tif'))))
        L = lc.ReadAsArray().astype(int); C = cn.ReadAsArray().astype(int)
        code = np.zeros(max(i for i, _, _ in tb['lc']) + 1, int); nval = np.full(code.size, np.nan)
        for i, nm, v in tb['lc']: code[i] = int(nm.split()[0]); nval[i] = v
        cval = np.full(max(i for i, _, _ in tb['inf']) + 1, np.nan)
        for i, nm, v in tb['inf']: cval[i] = v
        m = inside(os.path.join(ROOT, 'models', s, 'inputs'), lc) & (L > 0) & (L < code.size) & (C > 0) & (C < cval.size)
        return dict(code=np.where(m, code[np.clip(L, 0, code.size - 1)], 0), n=np.where(m, nval[np.clip(L, 0, code.size - 1)], np.nan),
                    cn=np.where(m, cval[np.clip(C, 0, cval.size - 1)], np.nan), m=m, px=abs(lc.GetGeoTransform()[1] * lc.GetGeoTransform()[5]) / 1e4)
    base = layer('Land Classification'); wet = (base['code'] >= 31) & (base['code'] <= 38) & base['m']
    used = {}
    for r in runs:
        v = r['land_cover_layer']; sc = r['scenario']
        if v == 'base': used.setdefault('Land Classification', set()).add(sc)
        elif v.endswith(' n only'): used.setdefault('LC_rand100', set()).add('n_only (n layer)'); used.setdefault('Land Classification', set()).add('n_only (CN layer)')
        elif v.endswith(' CN only'): used.setdefault('LC_rand100', set()).add('CN_only (CN layer)'); used.setdefault('Land Classification', set()).add('CN_only (n layer)')
        elif v.startswith('base, cropland n '): used.setdefault('LC_base_crop' + v[-4:].replace('.', ''), set()).add(sc)
        elif v.startswith('LC_rand100, cropland n '): used.setdefault('LC_rand100_crop' + v[-4:].replace('.', ''), set()).add(sc)
        else: used.setdefault(v, set()).add(sc)
    def change(f):
        g = re.fullmatch(r'LC_rand(\d+)(s2)?', f)
        if f == 'Land Classification': return 'Current land cover (Ontario Land Cover 2020)'
        if g: return f"{g.group(1)} % step of the random wetland removal order ({'second order, seed 2' if g.group(2) else 'seed 1'}): patches converted to cropland (OLC 53)"
        return {'LC_rip': 'Wetland patches within 30 m of a watercourse converted to cropland',
                'LC_norip': 'Wetland patches farther than 30 m from a watercourse converted to cropland',
                'LC_upper': 'Wetland patches in the half of the wetland area farther from the outlet converted to cropland',
                'LC_lower': 'Wetland patches in the half of the wetland area nearer the outlet converted to cropland',
                'LC_base_crop010': 'Current land cover; cropland n 0.10 (standard 0.06)', 'LC_base_crop015': 'Current land cover; cropland n 0.15 (standard 0.06)',
                'LC_rand100_crop010': 'All wetland converted to cropland; cropland n 0.10', 'LC_rand100_crop015': 'All wetland converted to cropland; cropland n 0.15',
                'LC_base_wetn008': 'Current land cover; treed and thicket swamp (OLC 31-35) n 0.08', 'LC_base_wetn016': 'Current land cover; treed and thicket swamp (OLC 31-35) n 0.16',
                'LC_rand100urb': 'All wetland converted to the urban land-cover mix of the Laurel Creek model (OLC 51/52/55 = 17.2/57.6/25.2 %, random per 10 m pixel)',
                'LC_base_amc3': 'Current land cover; curve numbers for wet antecedent conditions (CN III)',
                'LC_rand100_amc3': 'All wetland converted to cropland; curve numbers for wet antecedent conditions (CN III)'}[f]
    order = ['Land Classification', 'LC_rand25', 'LC_rand50', 'LC_rand75', 'LC_rand100', 'LC_rip', 'LC_norip', 'LC_upper', 'LC_lower',
             'LC_base_crop010', 'LC_rand100_crop010', 'LC_base_crop015', 'LC_rand100_crop015', 'LC_base_wetn008', 'LC_base_wetn016',
             'LC_rand25s2', 'LC_rand50s2', 'LC_rand75s2', 'LC_rand100urb', 'LC_base_amc3', 'LC_rand100_amc3']
    rows = []
    for f in [f for f in order if f in used]:
        Ly = layer(f); conv = wet & (Ly['code'] != base['code'])
        rows.append(['base' if f == 'Land Classification' else f[3:], change(f), ', '.join(sorted(used[f])),
                     round(conv.sum() * base['px'], 1), round(100 * conv.sum() / wet.sum(), 1),
                     round(float(np.nanmean(Ly['n'][Ly['m']])), 4), round(float(np.nanmean(Ly['cn'][Ly['m']])), 2)])
    w(os.path.join(REPO, 'model', tag, 'land_cover_layers.csv'),
      ['layer', 'change', 'scenarios', 'wetland_converted_ha', 'wetland_converted_pct_of_model_wetland', 'mean_mannings_n_model', 'mean_curve_number_model'], rows)
    print(tag, 'wetland in model (ha)', round(wet.sum() * base['px'], 1), [(r[0], r[4]) for r in rows])

    # ---------- run and check summary
    A = list(csv.DictReader(open(os.path.join(ROOT, 'models', s, 'results', 'audit_results.csv'), encoding='utf-8')))
    B = list(csv.DictReader(open(os.path.join(ROOT, 'models', s, 'results', 'audit_physics.csv'), encoding='utf-8')))
    ve = [float(r['vol_error_pct']) for r in runs]
    warn = [r for r in runs if r['audit_flags']]
    wmax = max((float(r['audit_flags'].split()[-1]) for r in warn), default=None)
    other = [a for a in A if a['flags'] and not a['flags'].startswith('log:')]   # identity, storm, scenario or uniqueness problems
    full = sum(1 for a in A for r in runs if r['plan'] == a['plan'] and r['run_group'] != 'window test' and abs(float(a['t_end_h']) - float(r['sim_hours'])) < 0.01)
    cell_cmp = [a for a in A if 'not compared' not in (a.get('note') or '')]
    by_storm = {}
    for a in A: by_storm.setdefault(a['storm'].replace('rob', ''), set()).add(a['rain_mm'])
    pk = [b for b in B if b['peak_match'] in ('True', 'False')]
    exd = max(abs(float(b['excess_diff_pct'])) for b in B)
    summary[n] = [
        f"{len(runs)}", str(sum(r['run_group'] == 'main' for r in runs)), str(sum(r['run_group'] == 'robustness' for r in runs)),
        str(sum(r['run_group'] == 'window test' for r in runs)),
        ', '.join(k for k in ('T2', 'T25', 'T100', 'T100_SSP245') if any(r['storm'] == k for r in runs)),
        ', '.join(f'{x:g}' for x in sorted({float(r['sim_hours']) for r in runs})),
        f"{sum(r['solution'] == 'Unsteady Finished Successfully' for r in runs)} of {len(runs)}",
        f"{np.median(ve):.3f}", f"{max(ve):.3f}",
        f"{len(warn)}" + (f" (full-momentum test runs; max cell water-surface error {wmax:.2f} m)" if warn else ''),
        f"{len(A)}",
        f"{full} of {len(A)}",
        f"{len(A) - len(other)} of {len(A)}",
        'yes' if all(len(v) == 1 for v in by_storm.values()) else 'no',
        f"{len(cell_cmp) - len(other)} of {len(cell_cmp)}" + (f" ({len(A) - len(cell_cmp)} runs on the 15 m mesh compared on mean values)" if len(cell_cmp) < len(A) else ''),
        'yes' if not other else 'see flags',
        f"{len(B)} runs; max difference {exd:.2f} %",
        f"{sum(b['peak_match'] == 'True' for b in pk)} of {len(pk)}",
    ]
items = ['Runs', 'Main runs', 'Robustness runs', 'Simulation-length tests', 'Storms', 'Simulation window (h)',
         'Runs finished successfully (HEC-RAS)', 'Volume accounting error, median (%)', 'Volume accounting error, maximum (%)',
         'Runs with solver iteration-limit warnings',
         'Runs checked against the HEC-RAS output',
         'Output reaches the end of the simulation window',
         'Plan, geometry and flow file of each result as intended',
         'Same rainfall total in every run of a storm',
         "Manning's n, curve number and terrain change only where the scenario changes them",
         'No two runs with identical outlet hydrographs',
         'Rainfall excess recomputed with the SCS curve-number equation vs HEC-RAS',
         'Peak flow and timing in the result tables match the HEC-RAS output']
w(os.path.join(REPO, 'results', 'run_summary.csv'), ['item'] + [NAME[s] for s in SITES],
  [[it] + [summary[NAME[s]][i] for s in SITES] for i, it in enumerate(items)])
print('written')
