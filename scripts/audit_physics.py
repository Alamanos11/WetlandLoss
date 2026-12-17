# Second, independent audit of a site's kept results (anaconda). usage: audit_physics.py <site dir>
# 1. Infiltration: recompute the SCS curve-number excess by hand for every cell, Q = (P - Ia)^2 / (P - Ia + S),
#    S = 25400/CN - 254, Ia = ratio * S, with P the storm total and CN and the ratio as stored in the result HDF,
#    area-weight it and compare with the "Precipitation Excess (mm)" HEC-RAS reports.
# 2. Tables: recompute peak, time of peak and peak change straight from the outlet hydrograph in each HDF and compare
#    with what scen_results_<storm>.csv (the numbers in the commentary) says.
# 3. Partitions: riparian + non-riparian and upper + lower half should each add up to the full wetland change.
# writes results/audit_physics.csv
import csv, os, sys, json, h5py, numpy as np
M = sys.argv[1]; R = os.path.join(M, 'results'); N = json.load(open(os.path.join(M, 'site.json')))['name']
G2 = f'Geometry/2D Flow Areas/{N}/'
DS = 'Results/Unsteady/Output/Output Blocks/DSS Hydrograph Output/Unsteady Time Series/'
cat = {r['plan']: r for r in csv.DictReader(open(os.path.join(R, 'plans.csv')))}
tab = {}
for st in ('T2', 'T25', 'T100'):
    fn = os.path.join(R, st, f'scen_results_{st}.csv')
    if os.path.exists(fn):
        for r in csv.DictReader(open(fn)): tab[r['plan']] = r
out = []; base_peak = {}
for p, r in sorted(cat.items()):
    fn = os.path.join(M, r['result_file'])
    if not os.path.exists(fn): continue
    f = h5py.File(fn, 'r'); nc = int(f['Geometry/2D Flow Areas/Attributes'][0]['Cell Count'])
    A = f[G2 + 'Cells Surface Area'][()][:nc]; CN = f[G2 + 'Infiltration/Curve Number'][()][:nc].astype(float)
    lam = f[G2 + 'Infiltration/Abstraction Ratio'][()][:nc].astype(float)
    pk = list(f['Event Conditions/Unsteady/Boundary Conditions/Precipitation Hydrographs'].keys())[0]
    P = float(f['Event Conditions/Unsteady/Boundary Conditions/Precipitation Hydrographs/' + pk][()][:, 1].sum())
    ok = (CN > 0) & (CN <= 100)
    S = np.where(ok, 25400.0 / np.where(ok, CN, 1) - 254.0, 0); Ia = lam * S
    Q = np.where(ok, np.where(P > Ia, (P - Ia) ** 2 / (P - Ia + S + 1e-12), 0.0), P)  # no CN -> all rain is excess
    q_hand = float((Q * A).sum() / A.sum())
    q_ras = float(f['Results/Unsteady/Summary/Volume Accounting'].attrs['Precipitation Excess (mm)'])
    t = f[DS + 'Time'][()]; t = (t - t[0]) * 24; q = f[DS + f'2D Flow Areas/{N}/Boundary Conditions/Outlet'][()][:, 1]
    i = int(np.argmax(q)); qp, tp = float(q[i]), float(t[i])
    if r['scenario'] == 'base' and r['plan'] in tab: base_peak[r['storm']] = qp
    o = dict(plan=p, storm=r['storm'], scenario=r['scenario'], loss=r['wetland_loss_pct'], rain_mm=round(P, 2), excess_by_hand_mm=round(q_hand, 2),
             excess_hecras_mm=round(q_ras, 2), excess_diff_pct=round((q_hand / q_ras - 1) * 100, 2) if q_ras else '',
             peak_hdf=round(qp, 3), t_peak_hdf=tp)
    if p in tab:
        o['peak_table'] = float(tab[p]['peak_m3s']); o['t_peak_table'] = float(tab[p]['t_peak_h']); o['dpeak_table_pct'] = float(tab[p]['d_peak_m3s_pct'])
    out.append(o)
for o in out:  # peak change recomputed against the baseline peak read from the HDF
    if 'peak_table' in o:
        b = [x for x in out if x['storm'] == o['storm'] and x['scenario'] == 'base' and 'peak_table' in x and cat[x['plan']]['short_id'].startswith('Burn')]
        ref = o['plan'] if o['scenario'].startswith('base') else None
        bp = b[0]['peak_hdf'] if b else None
        # scen_results compares every plan, the cropland-n runs included, with the standard baseline; the commentary's
        # cropland-n numbers come from sensitivity_cropland_n.csv, checked below against their own baselines
        o['dpeak_hdf_pct'] = round((o['peak_hdf'] / bp - 1) * 100, 2) if bp else ''
        o['peak_match'] = abs(o['peak_hdf'] - o['peak_table']) < 0.01 + 1e-3 * o['peak_table'] and abs(o['t_peak_hdf'] - o['t_peak_table']) < 0.01
w = csv.DictWriter(open(os.path.join(R, 'audit_physics.csv'), 'w', newline=''), fieldnames=sorted({k for o in out for k in o}, key=lambda k: list(max(out, key=len)).index(k) if k in max(out, key=len) else 99))
w.writeheader(); w.writerows(out)
d = [abs(o['excess_diff_pct']) for o in out if o['excess_diff_pct'] != '']
print(f'{N}: {len(out)} files. SCS excess by hand vs HEC-RAS: max |diff| {max(d):.2f} %, median {np.median(d):.2f} %')
for st in sorted({o['storm'] for o in out}):
    x = [o for o in out if o['storm'] == st]; print(f'   {st}: rain {x[0]["rain_mm"]} mm, excess by hand {min(o["excess_by_hand_mm"] for o in x)}-{max(o["excess_by_hand_mm"] for o in x)}, HEC-RAS {min(o["excess_hecras_mm"] for o in x)}-{max(o["excess_hecras_mm"] for o in x)}')
m = [o for o in out if 'peak_match' in o]; bad = [o['plan'] for o in m if not o['peak_match']]
print(f'   peaks in tables vs HDF: {len(m) - len(bad)}/{len(m)} match', ('mismatch: ' + ','.join(bad)) if bad else '')
dd = [abs(o['dpeak_hdf_pct'] - o['dpeak_table_pct']) for o in m if o.get('dpeak_hdf_pct') != '']
print(f'   peak change % recomputed vs table: max |diff| {max(dd):.2f} points')
# 3 partitions (from audit_results.csv)
a = {r['plan']: r for r in csv.DictReader(open(os.path.join(R, 'audit_results.csv')))}
for st in ('T25', 'T100'):
    pick = lambda sc: [r for r in a.values() if r['storm'] == st and r['scenario'] == sc and (sc != 'LC' or r['loss_in_model_pct'] in ('100', '100.0'))]
    full = pick('LC'); parts = {sc: pick(sc) for sc in ('riparian', 'non_riparian', 'upper_half', 'lower_half')}
    if full and all(parts.values()):
        F = float(full[0]['n_changed_ha']); g = lambda sc: float(parts[sc][0]['n_changed_ha'])
        print(f'   {st} partitions (ha of n change): full {F:.0f}; riparian {g("riparian"):.0f} + non-riparian {g("non_riparian"):.0f} = {g("riparian") + g("non_riparian"):.0f}; upper {g("upper_half"):.0f} + lower {g("lower_half"):.0f} = {g("upper_half") + g("lower_half"):.0f}')
sf = os.path.join(R, 'sensitivity_cropland_n.csv')
if os.path.exists(sf):
    pk = {o['plan']: o['peak_hdf'] for o in out}; mx = 0
    for r in csv.DictReader(open(sf)):
        if r['base_plan'] in pk and r['loss_plan'] in pk: mx = max(mx, abs((pk[r['loss_plan']] / pk[r['base_plan']] - 1) * 100 - float(r['d_peak_m3s_pct'])))
    print(f'   cropland-n sensitivity table vs HDF: max |diff| {mx:.2f} points')
