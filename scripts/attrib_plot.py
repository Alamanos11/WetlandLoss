# Bar charts for the attribution (n vs CN) and wetland-location experiments, T25 and T100.
import csv, sys, os, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, numpy as np
R = os.path.join(sys.argv[1], 'results')
import json; SJ = json.load(open(os.path.join(sys.argv[1], 'site.json'))); TT = f"{SJ['title']} ({SJ['station']})"
HA = SJ['wetland_ha']; LP = SJ['loc_pct']  # wetland area inside the model (ha); loc_pct = design % per location group (keys of the results)
IM = {k: SJ.get('in_model_pct', {}).get(k, v) for k, v in LP.items()}  # actual % of the in-model wetland area removed
SC = [('LC', 100, 'All wetland\n(LC, 100%)'), ('n_only', 100, 'Roughness\nonly'), ('CN_only', 100, 'Curve number\nonly'),
      ('riparian', LP['riparian'], f'Riparian\n({IM["riparian"]}% of area)'), ('non_riparian', LP['non_riparian'], f'Non-riparian\n({IM["non_riparian"]}%)'), ('upper_half', LP['upper_half'], f'Upper half\n({IM["upper_half"]}%)'), ('lower_half', LP['lower_half'], f'Lower half\n({IM["lower_half"]}%)')]
AP = {'LC': 100, 'n_only': 100, 'CN_only': 100, **{k: IM[k] for k in ('riparian', 'non_riparian', 'upper_half', 'lower_half')}}  # actual % removed in the model
W2 = SJ.get('wave2_h') is not None  # sites without a distinct delayed wave (wave2_h null) show flooded area instead
M = ([('d_wave2_m3s_pct', 'Delayed second wave')] if W2 else []) + [('d_peak_m3s_pct', 'Outlet peak'), ('d_runoff_mm_pct', 'Runoff volume')] + ([] if W2 else [('d_flooded_km2_d03_pct', 'Area flooded > 0.3 m')])
KEY = M[0][0]  # metric reported per 100 ha
fig, ax = plt.subplots(2, 3, figsize=(17, 8), sharey='col'); rows = []
for i, st in enumerate(['T25', 'T100']):
    D = {(r['scenario'], int(r['wetland_loss_pct'])): r for r in csv.DictReader(open(os.path.join(R, st, f'scen_results_{st}.csv')))}
    for j, (k, t) in enumerate(M):
        v = [float(D[(s, x)][k]) if (s, x) in D else np.nan for s, x, _ in SC]
        a = ax[i, j]; a.bar(range(len(SC)), v, color=['#888', '#2a78b5', '#d9822b', '#3a9a5b', '#9bd1a9', '#7a4fa0', '#c8b3dd'])
        for x_, y in enumerate(v):
            if not np.isnan(y): a.text(x_, y, f'{y:+.1f}', ha='center', va='bottom' if y >= 0 else 'top', fontsize=8)
        a.axhline(0, color='#999', lw=0.8); a.set_xticks(range(len(SC))); a.set_xticklabels([l for *_, l in SC], fontsize=7.5)
        a.set_title(f'{st}: {t}'); a.grid(axis='y', alpha=0.3)
        for sp in ('top', 'right'): a.spines[sp].set_visible(False)
        if j == 0: a.set_ylabel('% change vs baseline')
    for s, x, l in SC:
        if (s, x) in D: r = D[(s, x)]; rows.append([st, s, AP[s], round(AP[s] / 100 * HA), r['d_wave2_m3s_pct'], r['d_peak_m3s_pct'], r['d_runoff_mm_pct'], r['d_flooded_km2_d03_pct'],
                                                     round(float(r[KEY]) / (AP[s] / 100 * HA) * 100, 2)])
fig.suptitle(f'{TT}: which wetland change and which wetlands matter (land-cover change only)', fontsize=12)
fig.tight_layout(); fig.savefig(os.path.join(R, 'attribution_location.png'), dpi=150)
with open(os.path.join(R, 'attribution_location.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['storm', 'scenario', 'wetland_pct_in_model', 'wetland_ha_in_model', 'd_wave2_pct', 'd_peak_pct', 'd_runoff_pct', 'd_flooded_d03_pct', KEY.replace('_m3s', '').replace('_km2', '') + '_per_100ha']); w.writerows(rows)
for r in rows: print(r)
