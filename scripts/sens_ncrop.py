# Cropland Manning's n sensitivity of the wetland-loss effect (any site, T25 and T100).
# For cropland n = 0.06 (default), 0.10 and 0.15: % change of 100 % wetland->cropland (LC) against the baseline that uses the
# same cropland n. Writes results/sensitivity_cropland_n.csv and .png. Usage: sens_ncrop.py <site dir>
import csv, os, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = os.path.join(sys.argv[1], 'results')
import json; SJ = json.load(open(os.path.join(sys.argv[1], 'site.json'))); TT = f"{SJ['title']} ({SJ['station']})"
PAIRS = [(0.06, ('base', 0), ('LC', 100)), (0.10, ('base_n010', 0), ('LC_n010', 100)), (0.15, ('base_n015', 0), ('LC_n015', 100))]
K = [('peak_m3s', 'Outlet peak')] + ([('wave2_m3s', 'Delayed second wave')] if SJ.get('wave2_h') is not None else []) + [('runoff_mm', 'Runoff volume'), ('flooded_km2_d03', 'Area flooded > 0.3 m')]
out = []
for st in ('T25', 'T100'):
    D = {(r['scenario'], int(r['wetland_loss_pct'])): r for r in csv.DictReader(open(os.path.join(R, st, f'scen_results_{st}.csv')))}
    for n, b, s in PAIRS:
        if b in D and s in D:
            row = dict(storm=st, cropland_n=n, base_plan=D[b]['plan'], loss_plan=D[s]['plan'])
            for k, _ in K:
                row['base_' + k] = float(D[b][k]); row['loss_' + k] = float(D[s][k]); row['d_' + k + '_pct'] = round(100 * (float(D[s][k]) / float(D[b][k]) - 1), 2)
            out.append(row)
with open(os.path.join(R, 'sensitivity_cropland_n.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
fig, ax = plt.subplots(1, len(K), figsize=(3.75 * len(K), 3.8))
for a, (k, t) in zip(ax, K):
    for st, c in (('T25', '#d9822b'), ('T100', '#b5332a')):
        rr = [r for r in out if r['storm'] == st]; a.plot([r['cropland_n'] for r in rr], [r['d_' + k + '_pct'] for r in rr], 'o-', color=c, lw=2, label=st)
    a.axhline(0, color='#999', lw=0.8); a.set_title(t); a.set_xlabel("Cropland Manning's n"); a.set_xticks([0.06, 0.10, 0.15]); a.grid(alpha=0.3)
    for sp in ('top', 'right'): a.spines[sp].set_visible(False)
ax[0].set_ylabel('% change from 100% wetland loss'); ax[0].legend(frameon=False)
fig.suptitle(f"{TT}: wetland-loss effect vs assumed cropland roughness (each vs baseline with the same cropland n)", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(R, 'sensitivity_cropland_n.png'), dpi=150)
for r in out: print(r['storm'], r['cropland_n'], *(f"{k}:{r['d_'+k+'_pct']}" for k, _ in K))
