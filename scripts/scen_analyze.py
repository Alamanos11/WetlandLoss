# Loss-response table for one storm, driven by results/plans.csv.
# Usage: scen_analyze.py <model dir, e.g. <root>/models/02GA024> <storm: T100|T25|T2>
# Writes results/<storm>/scen_results_<storm>.csv. Metrics vs the burned baseline of the same storm:
# outlet peak and timing, delayed upper-catchment wave (max flow in the site.json wave2_h window; Laurel 17.5-26 h), runoff volume (mm over the 2D area), area with max depth > 0.1 / 0.3 m on the 2 m terrain
# (pixels whose terrain the storage scenarios fill are excluded so every run is compared on the same footprint).
import h5py, numpy as np, sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from siteconf import load
M, ST = sys.argv[1], sys.argv[2]; NM = load(M)['name']
import json; SJ = json.load(open(os.path.join(M, 'site.json'))); W2 = SJ.get('wave2_h') or [17.5, 26]  # second-wave window (h), set per site; null = no distinct delayed wave (column kept, plots skip it)
from siteconf import in_model  # actual % of in-model wetland removed (site.json in_model_pct)
cat = [r for r in csv.DictReader(open(os.path.join(M, 'results', 'plans.csv'))) if r['storm'] == ST and r['scenario'] != 'unburned']
G = 'Geometry/2D Flow Areas/'; B = 'Results/Unsteady/Output/Output Blocks/'; DS = B + 'DSS Hydrograph Output/Unsteady Time Series/'
P = np.load(os.path.join(M, 'analysis', 'pix_cells.npz')); keep = ~P['filled']; idx = P['idx'][keep]; zp = P['z'][keep]; pa = float(P['pixarea'])
rows = []
for r in cat:
    fn = os.path.join(M, r['result_file'])
    if not os.path.exists(fn): print('missing', r['plan'], r['result_file']); continue
    f = h5py.File(fn, 'r'); nc = int(f[G + 'Attributes'][0]['Cell Count'])
    A = f[G + NM + '/Cells Surface Area'][:nc].sum()
    wse = f[B + 'Base Output/Summary Output/2D Flow Areas/' + NM + '/Maximum Water Surface'][0][:nc]
    Q = f[DS + '2D Flow Areas/' + NM + '/Boundary Conditions/Outlet'][()][:, 1]; t = f[DS + 'Time'][()]; t = (t - t[0]) * 24
    msg = f['Results/Summary/Compute Messages (text)'][0].decode()
    ve = [l.split()[-1] for l in msg.splitlines() if 'Volume Accounting Error as' in l]
    i = int(np.argmax(Q)); d = wse[idx] - zp
    rows.append(dict(plan=r['plan'], short_id=r['short_id'], storm=ST, scenario=r['scenario'], wetland_loss_pct=int(r['wetland_loss_pct']), wetland_loss_in_model_pct=in_model(SJ, r['scenario'], r['wetland_loss_pct']),
        peak_m3s=round(float(Q[i]), 3), t_peak_h=round(float(t[i]), 2), wave2_m3s=round(float(Q[(t >= W2[0]) & (t <= W2[1])].max()), 3), runoff_mm=round(float(np.trapz(Q, t * 3600) / A * 1000), 3),
        flooded_km2_d01=round(float((d > 0.1).sum()) * pa / 1e6, 4), flooded_km2_d03=round(float((d > 0.3).sum()) * pa / 1e6, 4),
        vol_err_pct=ve[0] if ve else ''))
b = [r for r in rows if r['scenario'] == 'base'][0]
for r in rows:
    for k in ('peak_m3s', 'wave2_m3s', 'runoff_mm', 'flooded_km2_d01', 'flooded_km2_d03'): r['d_' + k + '_pct'] = round(100 * (r[k] / b[k] - 1), 2)
os.makedirs(os.path.join(M, 'results', ST), exist_ok=True); out = os.path.join(M, 'results', ST, f'scen_results_{ST}.csv')
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r['plan'], r['scenario'], r['wetland_loss_pct'], r['peak_m3s'], r['d_peak_m3s_pct'], r['d_runoff_mm_pct'], r['d_flooded_km2_d03_pct'], r['vol_err_pct'])
print('wrote', out)
