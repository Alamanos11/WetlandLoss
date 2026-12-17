# All robustness tests in one table and two figures (anaconda, no args). Reads the raw result HDFs listed in each site's
# results/plans.csv (pairs below), so it does not depend on any earlier table. Writes to multisite/synthesis/robustness/:
#   robustness_all.csv        one row per site x test x setting: wetland effect (loss run vs its baseline) on the outlet peak,
#                              timing, outflow volume, and at Laurel the delayed second wave; volume errors of both runs
#   fig6_roughness_range.png  wetland effect at each site for swamp n 0.08 / standard / 0.16 (the dominant uncertainty)
#   fig7_tests.png            wetland effect under every other test at Dundalk and Horner, against the standard value
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import csv, os, json, h5py, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
MS = _WR; OUT = os.path.join(MS, 'synthesis', 'robustness'); os.makedirs(OUT, exist_ok=True)
DS = 'Results/Unsteady/Output/Output Blocks/DSS Hydrograph Output/Unsteady Time Series/'
SITES = ['02GA024', '02GA040', '02GA041', '02GB006', '02GB010']
STD = [('standard', 'standard (swamp n 0.10-0.12, crop replacement, 30 m, diffusion wave, slope 0.005, average soils)', 'T100', 'p02', 'p09')]
ROUGH = [('swamp roughness', 'swamp n 0.08', 'T100', 'p76', 'p09'), ('swamp roughness', 'swamp n 0.16', 'T100', 'p81', 'p09')]
DUN_HOR = [('outlet boundary', 'outlet slope 0.001', 'T100', 'p62', 'p63'), ('outlet boundary', 'outlet slope 0.02', 'T100', 'p64', 'p65'),
           ('equations', 'full momentum (SWE-ELM)', 'T100', 'p66', 'p67')]
DUN = [('replacement land use', 'urban mix instead of cropland', 'T100', 'p02', 'p74'), ('replacement land use', 'urban mix instead of cropland', 'T25', 'p03', 'p75'),
       ('standard', 'standard', 'T25', 'p03', 'p21'),
       ('antecedent soils', 'wet (AMC III)', 'T100', 'p77', 'p78'), ('mesh', '15 m cells', 'T100', 'p79', 'p80')] + \
      [('removal order', 'order 1 (standard)', 'T100', 'p02', p) for p in ('p06', 'p07', 'p08')] + [('removal order', 'order 2', 'T100', 'p02', p) for p in ('p68', 'p69', 'p70')] + \
      [('removal order', 'order 1 (standard)', 'T25', 'p03', p) for p in ('p18', 'p19', 'p20')] + [('removal order', 'order 2', 'T25', 'p03', p) for p in ('p71', 'p72', 'p73')]
cache = {}
def read(M, N, fn, w2):
    if fn in cache: return cache[fn]
    f = h5py.File(fn, 'r'); t = f[DS + 'Time'][()]; t = (t - t[0]) * 24; q = f[DS + f'2D Flow Areas/{N}/Boundary Conditions/Outlet'][()][:, 1]
    i = int(np.argmax(q)); cache[fn] = dict(peak=float(q[i]), tpk=float(t[i]), vol=float(np.trapz(q, t)),
        w2=float(q[(t >= w2[0]) & (t <= w2[1])].max()) if w2 else np.nan, verr=float(f['Results/Unsteady/Summary/Volume Accounting'].attrs['Error Percent']))
    return cache[fn]
rows = []
for s in SITES:
    M = os.path.join(MS, 'models', s); SJ = json.load(open(os.path.join(M, 'site.json'))); N = SJ['name']; w2 = SJ.get('wave2_h')
    cat = {r['plan']: r for r in csv.DictReader(open(os.path.join(M, 'results', 'plans.csv')))}
    tests = STD + ROUGH + (DUN_HOR if s in ('02GA041', '02GB006') else []) + (DUN if s == '02GA041' else [])
    for test, setting, st, b, l in tests:
        fb, fl = (os.path.join(M, cat[p]['result_file']) for p in (b, l))
        if not (os.path.exists(fb) and os.path.exists(fl)): print('missing', N, test, setting); continue
        B, L = read(M, N, fb, w2), read(M, N, fl, w2)
        rows.append(dict(site=N, test=test, setting=setting, storm=st, loss_in_model_pct=cat[l]['wetland_loss_in_model_pct'], base_plan=b, loss_plan=l,
            base_peak_m3s=round(B['peak'], 2), loss_peak_m3s=round(L['peak'], 2), d_peak_pct=round(100 * (L['peak'] / B['peak'] - 1), 1),
            d_peak_m3s=round(L['peak'] - B['peak'], 2), d_tpeak_h=round(L['tpk'] - B['tpk'], 2), d_outflow_vol_pct=round(100 * (L['vol'] / B['vol'] - 1), 1),
            base_wave2_m3s=round(B['w2'], 2) if w2 else '', d_wave2_pct=round(100 * (L['w2'] / B['w2'] - 1), 1) if w2 else '',
            vol_err_pct=f"{B['verr']:.3f} / {L['verr']:.3f}"))
w = csv.DictWriter(open(os.path.join(OUT, 'robustness_all.csv'), 'w', newline=''), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows written')
# ---- figures (palette from the dataviz skill, validated; identity also carried by marker shape and direct labels)
C = dict(low='#257de0', std='#4a4a4a', high='#f47230'); plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
def eff(site, setting, key='d_peak_pct', st='T100'):
    r = [x for x in rows if x['site'] == site and x['setting'].startswith(setting) and x['storm'] == st]; return float(r[0][key]) if r else np.nan
order = [('Speed', 'Speed', 'd_peak_pct'), ('McKenzie', 'McKenzie', 'd_peak_pct'), ('Dundalk', 'Dundalk', 'd_peak_pct'), ('Horner', 'Horner', 'd_peak_pct'),
         ('Laurel', 'Laurel, delayed wave', 'd_wave2_pct'), ('Laurel', 'Laurel, outlet peak', 'd_peak_pct')]
fig, ax = plt.subplots(figsize=(7.5, 3.8)); y = np.arange(len(order))[::-1]
for yi, (s, lab, k) in zip(y, order):
    lo, sd, hi = eff(s, 'swamp n 0.08', k), eff(s, 'standard', k), eff(s, 'swamp n 0.16', k)
    ax.plot([lo, hi], [yi, yi], color='#bdbdbd', lw=3, solid_capstyle='round', zorder=1)
    for v, c, m in ((lo, C['low'], 'o'), (sd, C['std'], 'D'), (hi, C['high'], 's')): ax.plot(v, yi, m, color=c, ms=8, mec='white', mew=1.5, zorder=3)
    ax.text(hi + 2, yi, f'{lo:+.0f} / {sd:+.0f} / {hi:+.0f} %', va='center', fontsize=9, color='#333333')
ax.set_yticks(y, [o[1] for o in order]); ax.set_xlabel('Change caused by losing all wetland, T100 (%)'); ax.set_xlim(-5, 130); ax.axvline(0, color='#999999', lw=0.8)
ax.grid(axis='x', color='#e6e6e6'); ax.set_axisbelow(True)
for c, m, lab in ((C['low'], 'o', 'swamp n 0.08'), (C['std'], 'D', 'standard (0.10-0.12)'), (C['high'], 's', 'swamp n 0.16')): ax.plot([], [], m, color=c, ms=7, label=lab)
ax.legend(frameon=False, loc='upper center', bbox_to_anchor=(0.45, -0.2), ncol=3, fontsize=9); ax.set_title('Swamp roughness sets the size of the effect, not its sign', loc='left', fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig6_roughness_range.png'), dpi=200); plt.close(fig)
T = [('outlet slope 0.001', 'Outlet slope 0.001'), ('outlet slope 0.02', 'Outlet slope 0.02'), ('full momentum', 'Full momentum (SWE-ELM)'),
     ('15 m cells', '15 m mesh'), ('wet (AMC III)', 'Wet antecedent soils'), ('urban mix', 'Urban instead of cropland')]
fig, axs = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
for ax, site in zip(axs, ('Dundalk', 'Horner')):
    sd = eff(site, 'standard'); yy = np.arange(len(T))[::-1]
    ax.axvline(sd, color=C['std'], lw=1.5, ls='--'); ax.text(sd, -0.75, f' standard {sd:+.1f} %', fontsize=9, color='#333333', va='center')
    for yi, (k, lab) in zip(yy, T):
        v = eff(site, k)
        if np.isnan(v): ax.text(sd, yi, '  not run', va='center', fontsize=8.5, color='#777777'); continue
        ax.plot([sd, v], [yi, yi], color='#bdbdbd', lw=2, zorder=1); ax.plot(v, yi, 'o', color=C['low'], ms=8, mec='white', mew=1.5, zorder=3)
        ax.text(v + (1.2 if v >= sd else -1.2), yi + 0.25, f'{v:+.1f}', ha='left' if v >= sd else 'right', fontsize=9, color='#333333')
    ax.set_yticks(yy, [t[1] for t in T]); ax.set_xlim(15, 50); ax.set_ylim(-1.1, len(T) - 0.5); ax.set_title(f'{site}, T100', loc='left', fontsize=11)
    ax.grid(axis='x', color='#e6e6e6'); ax.set_axisbelow(True); ax.set_xlabel('Change in outlet peak, all wetland lost (%)')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig7_tests.png'), dpi=200); plt.close(fig)
