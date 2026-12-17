# Independent audit of every kept result HDF of a site, read straight from what HEC-RAS wrote (not from our tables).
# For each plan in results/plans.csv whose result exists it checks:
#  A. identity: the HDF's own plan file, short ID, geometry file and flow file match the catalogue row
#  B. run: simulation window, last output time = window end, "Complete Process" in the compute log, no error lines,
#     volume error %, and mass balance (in = out + end storage + error) with the area implied by mm vs m3 = model area
#  C. storm: total rain of the precipitation boundary condition, identical for all plans of a storm
#  D. scenario: cells whose Manning's n / curve number / minimum elevation differ from the reference geometry,
#     their area, and the direction of change, against what the scenario should change
#  E. uniqueness: no two plans have an identical outlet hydrograph (a copy/filing error would show up here)
# usage (anaconda): audit_results.py <site dir>     writes results/audit_results.csv and prints flagged rows
import csv, os, sys, json, hashlib, h5py, numpy as np
M = sys.argv[1]; R = os.path.join(M, 'results'); SJ = json.load(open(os.path.join(M, 'site.json'))); N = SJ['name']
cat = list(csv.DictReader(open(os.path.join(R, 'plans.csv'))))
G2 = f'Geometry/2D Flow Areas/{N}/'
DS = 'Results/Unsteady/Output/Output Blocks/DSS Hydrograph Output/Unsteady Time Series/'
def load(fn):
    f = h5py.File(fn, 'r'); pi = {k: (v.decode() if isinstance(v, bytes) else v) for k, v in f['Plan Data/Plan Information'].attrs.items()}
    nc = int(f['Geometry/2D Flow Areas/Attributes'][0]['Cell Count'])
    d = dict(pi=pi, n=f[G2 + "Cells Center Manning's n"][()][:nc], cn=f[G2 + 'Infiltration/Curve Number'][()][:nc],
             z=f[G2 + 'Cells Minimum Elevation'][()][:nc], A=f[G2 + 'Cells Surface Area'][()][:nc],
             lc=f['Geometry'].attrs['Land Cover Layername'].decode(), inf=f['Geometry'].attrs['Infiltration Layername'].decode(),
             ter=f['Geometry'].attrs['Terrain Layername'].decode())
    pk = [k for k in f['Event Conditions/Unsteady/Boundary Conditions/Precipitation Hydrographs'].keys()][0]
    d['rain'] = float(f['Event Conditions/Unsteady/Boundary Conditions/Precipitation Hydrographs/' + pk][()][:, 1].sum())
    va = f['Results/Unsteady/Summary/Volume Accounting'].attrs
    d['vin'], d['vout'], d['vend'], d['verr'], d['verrp'], d['pex_mm'] = (float(va[k]) for k in ('Total Boundary Flux of Water In', 'Total Boundary Flux of Water Out', 'Volume Ending', 'Error', 'Error Percent', 'Precipitation Excess (mm)'))
    d['vstart'] = float(va['Volume Starting'])
    t = f[DS + 'Time'][()]; d['t_end_h'] = float((t[-1] - t[0]) * 24)
    q = f[DS + f'2D Flow Areas/{N}/Boundary Conditions/Outlet'][()][:, 1]; d['qhash'] = hashlib.md5(q.round(4).tobytes()).hexdigest()
    msg = f['Results/Summary/Compute Messages (text)'][0].decode(errors='replace')
    d['complete'] = 'Complete Process' in msg
    d['errlines'] = [l.strip() for l in msg.splitlines() if ('error' in l.lower() and 'volume accounting' not in l.lower() and 'error percent' not in l.lower()) or 'unstable' in l.lower() or 'diverg' in l.lower()][:3]
    return d
# what each scenario should change relative to its reference: (n, cn, z) -> True must change, False must not
EXP = {'base': (0, 0, 0), 'unburned': (0, 0, 1), 'LC': (1, 1, 0), 'storage': (0, 0, 1), 'combined': (1, 1, 1),
       'n_only': (1, 0, 0), 'CN_only': (0, 1, 0), 'riparian': (1, 1, 0), 'non_riparian': (1, 1, 0), 'upper_half': (1, 1, 0),
       'lower_half': (1, 1, 0), 'base_n010': (1, 0, 0), 'base_n015': (1, 0, 0), 'LC_n010': (1, 1, 0), 'LC_n015': (1, 1, 0),
       # robustness runs (2026-12-14/16; storms 'T100rob'/'T25rob' use the same rain as T100/T25). mesh15_* has another mesh: not compared cell by cell
       'slope0.001_base': (0, 0, 0), 'slope0.02_base': (0, 0, 0), 'SWE_base': (0, 0, 0), 'slope0.001_LC': (1, 1, 0), 'slope0.02_LC': (1, 1, 0),
       'SWE_LC': (1, 1, 0), 'LC_seed2': (1, 1, 0), 'LC_urban': (1, 1, 0), 'wetn008_base': (1, 0, 0), 'wetn016_base': (1, 0, 0),
       'AMC3_base': (0, 1, 0), 'AMC3_LC': (1, 1, 0)}
DIRN = {'wetn008_base': ('n', -1), 'wetn016_base': ('n', +1), 'AMC3_base': ('cn', +1)}  # expected sign of the change, cell by cell
# LC_urban is checked on the mean only: the urban mix has n 0.015-0.08 per pixel, so marsh cells (n 0.07) can become rougher
rows = {r['plan']: r for r in cat}; have = {p: os.path.join(M, r['result_file']) for p, r in rows.items() if os.path.exists(os.path.join(M, r['result_file']))}
D = {p: load(fn) for p, fn in sorted(have.items())}
ref = D['p02']; area_model = ref['A'].sum() / 1e6
storm_rain = {}; out = []; flags = []
for p, d in D.items():
    r = rows[p]; sc = r['scenario']; pi = d['pi']; fl = []
    # A identity
    if pi['Plan Filename'] != f'{N}.{p}': fl.append(f"plan file {pi['Plan Filename']}")
    if pi['Plan ShortID'] != r['short_id']: fl.append(f"shortID {pi['Plan ShortID']} != {r['short_id']}")
    if pi['Geometry Filename'] != f"{N}.{r['geometry']}": fl.append(f"geometry {pi['Geometry Filename']} != {r['geometry']}")
    if pi['Flow Filename'] != f"{N}.{r['flow']}": fl.append(f"flow {pi['Flow Filename']} != {r['flow']}")
    # B run
    if not d['complete']: fl.append('no Complete Process')
    if d['errlines']: fl.append('log: ' + ' | '.join(d['errlines']))
    bal = abs(d['vin'] + d['vstart'] - d['vout'] - d['vend']) - abs(d['verr'])  # HEC-RAS reports the imbalance as Error (unsigned)
    if abs(bal) > 1e-3 * d['vin']: fl.append(f'mass balance off by {bal:.1f}')
    area_implied = d['vin'] * 1000 / (d['pex_mm'] / 1000) / 1e6 if d['pex_mm'] > 0 else float('nan')
    if d['pex_mm'] > 0 and abs(area_implied / area_model - 1) > 0.01: fl.append(f'implied area {area_implied:.1f} km2 != model {area_model:.1f}')
    if abs(d['verrp']) > 0.25: fl.append(f"volume error {d['verrp']:.3f} %")
    # C storm
    storm_rain.setdefault(r['storm'].replace('rob', ''), []).append((p, round(d['rain'], 2)))
    # D scenario changes vs reference geometry
    rp = 'p02'
    if sc in ('LC_n010', 'LC_n015'):
        rp = [q for q, x in rows.items() if x['storm'] == r['storm'] and x['scenario'] == 'base_' + sc[3:]][0]
    R0 = D.get(rp, ref)
    if len(d['n']) != len(R0['n']):  # another mesh (mesh15_*): report the cell count instead of a cell-by-cell comparison
        d = dict(d); fl_mesh = f"mesh of {len(d['n'])} cells (reference {len(R0['n'])}); not compared cell by cell"
        R0 = dict(n=d['n'], cn=d['cn'], z=d['z'], A=d['A'])
    else: fl_mesh = ''
    dn = ~np.isclose(d['n'], R0['n']); dc = ~np.isclose(d['cn'], R0['cn']); dz = ~np.isclose(d['z'], R0['z'], atol=1e-3)
    ha = lambda m: float(d['A'][m].sum() / 1e4)
    exp = EXP.get(sc)
    if exp:
        for name, m, e in (('n', dn, exp[0]), ('CN', dc, exp[1]), ('z', dz, exp[2])):
            if e and not m.any(): fl.append(f'{name} should change but does not')
            if not e and m.mean() > 0.001: fl.append(f'{name} changed in {m.mean()*100:.1f} % of cells but should not')
    # direction checks
    if dn.any() and sc in ('LC', 'combined', 'n_only', 'riparian', 'non_riparian', 'upper_half', 'lower_half') and (d['n'][dn] > R0['n'][dn]).mean() > 0.02:
        fl.append('n rose in some changed cells (expected wetland n -> cropland 0.06)')
    # No direction check on CN: wetland CN is 77 (swamps, any HSG) / 85 (marsh) and cropland 67/78/85/89 (HSG A-D), so the CN
    # of a converted cell rises on C/D soils and falls on A soils (and for marsh on A/B). That is the design; the CSV reports
    # the mean CN before/after and the share of changed cells whose CN fell (cn_fell_pct).
    if sc in DIRN:
        k, sg = DIRN[sc]; m = dn if k == 'n' else dc; v1, v0 = (d['n'], R0['n']) if k == 'n' else (d['cn'], R0['cn'])
        if m.any() and (np.sign(v1[m] - v0[m]) != sg).mean() > 0.02: fl.append(f'{k} changed in the wrong direction for {sc}')
    if sc == 'LC_urban' and dn.any() and d['n'][dn].mean() >= R0['n'][dn].mean(): fl.append('mean n did not fall for LC_urban')
    if dz.any() and sc in ('storage', 'combined') and (d['z'][dz] < R0['z'][dz] - 1e-3).mean() > 0.02: fl.append('terrain lowered in a fill scenario')
    o = dict(site=N, plan=p, short_id=r['short_id'], storm=r['storm'], scenario=sc, loss_in_model_pct=r['wetland_loss_in_model_pct'],
             geometry=pi['Geometry Filename'], flow=pi['Flow Filename'], landcover=d['lc'], infiltration=d['inf'], terrain=d['ter'],
             window=pi['Time Window'], t_end_h=round(d['t_end_h'], 2), rain_mm=round(d['rain'], 2), excess_mm=round(d['pex_mm'], 2),
             vol_err_pct=round(d['verrp'], 4), ref=rp, n_changed_ha=round(ha(dn)), cn_changed_ha=round(ha(dc)), z_changed_ha=round(ha(dz)),
             n_mean_before=round(float(R0['n'][dn].mean()), 4) if dn.any() else '', n_mean_after=round(float(d['n'][dn].mean()), 4) if dn.any() else '',
             cn_mean_before=round(float(R0['cn'][dc].mean()), 1) if dc.any() else '', cn_mean_after=round(float(d['cn'][dc].mean()), 1) if dc.any() else '',
             cn_fell_pct=round(float((d['cn'][dc] < R0['cn'][dc]).mean() * 100), 1) if dc.any() else '', note=fl_mesh, z_mean_raise_m=round(float((d['z'][dz] - R0['z'][dz]).mean()), 3) if dz.any() else '', flags='; '.join(fl))
    out.append(o)
# C: one rain total per storm; E: uniqueness
for st, v in storm_rain.items():
    vals = sorted(set(x[1] for x in v))
    if len(vals) > 1:
        for o in out:
            if o['storm'] == st: o['flags'] += ('; ' if o['flags'] else '') + f'storm {st} has {len(vals)} different rain totals {vals}'
seen = {}
for p, d in D.items():
    if d['qhash'] in seen:
        for o in out:
            if o['plan'] == p: o['flags'] += ('; ' if o['flags'] else '') + f'outlet hydrograph identical to {seen[d["qhash"]]}'
    seen.setdefault(d['qhash'], p)
w = csv.DictWriter(open(os.path.join(R, 'audit_results.csv'), 'w', newline=''), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(f'{N}: {len(out)} result files audited, model area {area_model:.1f} km2, wetland in model {SJ.get("wetland_ha")} ha')
print('rain totals (mm) by storm:', {st: sorted(set(x[1] for x in v)) for st, v in storm_rain.items()})
print('windows:', sorted(set(o['window'] for o in out)), 'output end (h):', sorted(set(o['t_end_h'] for o in out)))
print('volume error % range:', min(o['vol_err_pct'] for o in out), max(o['vol_err_pct'] for o in out))
bad = [o for o in out if o['flags']]
print(f'flagged: {len(bad)}')
for o in bad: print(' ', o['plan'], o['scenario'], '->', o['flags'])
