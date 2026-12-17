# Exports compact, GitHub-sized results from every kept result HDF (anaconda, arg = output folder).
# For each site: one outlet-hydrograph CSV (15-min values, one column per run), one text file with the HEC-RAS
# compute messages of every run, and rows of the run inventory (setup, solver, volume accounting, outlet peak,
# flooded area). Reads results/plans.csv, results/audit_results.csv, site.json and analysis/pix_cells.npz.
# usage: export_results.py <out dir>     (written 2026-12-16 for the paper repository)
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import h5py, numpy as np, csv, json, os, sys
ROOT = rf'{_WR}\models'
SITES = ['02GA024', '02GA040', '02GA041', '02GB006', '02GB010']
OUT = sys.argv[1]
G = 'Geometry/2D Flow Areas/'; B = 'Results/Unsteady/Output/Output Blocks/'; DS = B + 'DSS Hydrograph Output/Unsteady Time Series/'
for d in ('hydrographs', 'compute_logs'): os.makedirs(os.path.join(OUT, d), exist_ok=True)

def a(grp, k):
    v = grp.attrs.get(k)
    if v is None: return ''
    if isinstance(v, bytes): return v.decode()
    if isinstance(v, np.ndarray):
        v = v.ravel()[0]; return v.decode() if isinstance(v, bytes) else v
    return v

class Attrs:  # copy of an HDF group's attributes, usable after the file is closed
    def __init__(self, g): self.attrs = dict(g.attrs)

def ctime(v, msg):  # HEC-RAS writes '**:**:**' for a few runs; then use the 'Complete Process' line of the compute log
    if '*' not in v: return v
    t = [l.split('\t')[-1].strip() for l in msg.splitlines() if l.startswith('Complete Process') and ':' in l.split('\t')[-1]][0].split(':')
    t = [0] * (3 - len(t)) + [int(x) for x in t]; return '%02d:%02d:%02d' % tuple(t)

def group(scen, storm):
    if scen.startswith('window_test'): return 'window test'
    if storm.endswith('rob'): return 'robustness'
    return 'main'

inv = []
for S in SITES:
    M = os.path.join(ROOT, S); SJ = json.load(open(os.path.join(M, 'site.json'))); NM = SJ['name']
    plans = [r for r in csv.DictReader(open(os.path.join(M, 'results', 'plans.csv'))) if os.path.exists(os.path.join(M, r['result_file']))]
    if S == '02GB010':  # run-window tests of the T100 baseline (48 h and 6 days), kept and cited in the McKenzie commentary
        base = [r for r in plans if r['plan'] == 'p02'][0]
        for tag in ('48h', '144h'):
            r = dict(base); r['scenario'] = f'window_test_{tag}'; r['result_file'] = f'results/baseline/p02_BurnT100h_{tag}.hdf'; r['short_id'] = f'BurnT100h_{tag}'
            plans.append(r)
    aud = {r['plan'] + '|' + r['short_id']: r for r in csv.DictReader(open(os.path.join(M, 'results', 'audit_results.csv')))}
    P = np.load(os.path.join(M, 'analysis', 'pix_cells.npz')); keep = ~P['filled']; idx = P['idx'][keep]; zp = P['z'][keep]; pa = float(P['pixarea'])
    ncell_ref = int(idx.max()) + 1
    hyd = {}; logs = []
    for r in plans:
        fn = os.path.join(M, r['result_file'])
        with h5py.File(fn, 'r') as f:
            pi, pp, su, va = (Attrs(f[k]) for k in ('Plan Data/Plan Information', 'Plan Data/Plan Parameters', 'Results/Unsteady/Summary', 'Results/Unsteady/Summary/Volume Accounting'))
            at = f[G + 'Attributes'][0]; nc = int(at['Cell Count'])
            Q = f[DS + '2D Flow Areas/' + NM + '/Boundary Conditions/Outlet'][()][:, 1]; t = f[DS + 'Time'][()]; t = (t - t[0]) * 24
            A = float(f[G + NM + '/Cells Surface Area'][:nc].sum())
            wse = f[B + 'Base Output/Summary Output/2D Flow Areas/' + NM + '/Maximum Water Surface'][0][:nc]
            msg = f['Results/Summary/Compute Messages (text)'][0].decode(errors='replace')
        i = int(np.argmax(Q)); col = f"{r['plan']}_{r['short_id']}"
        hyd[col] = (np.round(t, 4), np.round(Q, 3))
        logs.append(f"{'=' * 100}\n{NM} {col}\n{'=' * 100}\n{msg.strip()}\n")
        fl1 = fl3 = ''
        if nc == ncell_ref:  # flooded area on the 2 m terrain, same footprint as the result tables (filled pixels excluded)
            d = wse[idx] - zp; fl1 = round(float((d > 0.1).sum()) * pa / 1e6, 4); fl3 = round(float((d > 0.3).sum()) * pa / 1e6, 4)
        w2 = SJ.get('wave2_h'); wave2 = round(float(Q[(t >= w2[0]) & (t <= w2[1])].max()), 3) if w2 else ''
        ad = aud.get(r['plan'] + '|' + r['short_id']) or aud.get(r['plan'] + '|BurnT100h', {})  # window tests: same storm as p02
        inv.append(dict(
            site=NM, station=S, run_group=group(r['scenario'], r['storm']), plan=r['plan'], short_id=r['short_id'], plan_title=a(pi, 'Plan Title'),
            storm=r['storm'].replace('rob', ''), scenario=r['scenario'], wetland_loss_nominal_pct=r['wetland_loss_pct'], wetland_loss_in_model_pct=r['wetland_loss_in_model_pct'],
            geometry=r['geometry'], geometry_title=a(pi, 'Geometry Title'), land_cover_layer=r['land_cover'], terrain=r['terrain'], flow=r['flow'], flow_title=a(pi, 'Flow Title'),
            sim_start=a(pi, 'Simulation Start Time'), sim_end=a(pi, 'Simulation End Time'), sim_hours=round(float(t[-1]), 2), hydrograph_interval_min=round(float((t[1] - t[0]) * 60), 2),
            equation_set=a(pp, '2D Equation Set'), base_time_step=a(pi, 'Computation Time Step Base'), courant_min=a(pi, 'Computation Time Step Min Courant'), courant_max=a(pi, 'Computation Time Step Max Courant'),
            cells=nc, mean_cell_size_m=round(float(np.sqrt(A / nc)), 1), area_km2=round(A / 1e6, 3), solution=a(su, 'Solution'), compute_time=ctime(a(su, 'Computation Time Total'), msg),
            rain_mm=ad.get('rain_mm', ''), precip_excess_mm=round(float(a(va, 'Precipitation Excess (mm)')), 3),
            vol_in_1000m3=round(float(a(va, 'Total Boundary Flux of Water In')), 3), vol_out_1000m3=round(float(a(va, 'Total Boundary Flux of Water Out')), 3),
            vol_end_1000m3=round(float(a(va, 'Volume Ending')), 3), vol_error_pct=round(float(a(va, 'Error Percent')), 5),
            outlet_peak_m3s=round(float(Q[i]), 3), outlet_t_peak_h=round(float(t[i]), 2), wave2_m3s=wave2,
            outlet_volume_mm=round(float(np.trapz(Q, t * 3600)) / A * 1000, 3), flooded_km2_gt0p1m=fl1, flooded_km2_gt0p3m=fl3,
            audit_flags=' '.join(ad.get('flags', '').split()).replace('log: Maximum iteration location Cell WSEL ERROR ITERATIONS | The maximum cell wsel error was', 'solver iteration limit reached; max cell WSE error (m)')))
        print(NM, col, inv[-1]['outlet_peak_m3s'], inv[-1]['vol_error_pct'])
    # one wide CSV per site; runs of different length share the time column
    T = max((v[0] for v in hyd.values()), key=len)
    with open(os.path.join(OUT, 'hydrographs', f'{S}_{NM}_outlet_hydrographs.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['time_h'] + list(hyd))
        for k, tt in enumerate(T):
            w.writerow([tt] + [(v[1][k] if k < len(v[1]) else '') for v in hyd.values()])
    open(os.path.join(OUT, 'compute_logs', f'{S}_{NM}_compute_messages.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(logs))
with open(os.path.join(OUT, 'run_inventory.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(inv[0])); w.writeheader(); w.writerows(inv)
print('runs', len(inv))
