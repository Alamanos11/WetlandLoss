# Compares the wetland effect (T100, 100 % land-cover loss vs baseline) under the standard setup and the robustness
# variants (outlet slope 0.001 / 0.02, full-momentum SWE-ELM) at the sites that ran them (anaconda, no args).
# Reads the raw result HDFs listed in results/plans.csv; skips variants whose results are not there yet.
# Writes multisite/synthesis/robustness/robustness_table.csv and robustness_hydrographs.png.
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import csv, os, json, h5py, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
MS = _WR; OUT = os.path.join(MS, 'synthesis', 'robustness')
SITES = ['02GA041', '02GB006']
VAR = [('standard (slope 0.005, diffusion wave)', 'p02', 'p09'), ('outlet slope 0.001', 'p62', 'p63'),
       ('outlet slope 0.02', 'p64', 'p65'), ('full momentum (SWE-ELM)', 'p66', 'p67')]
DS = 'Results/Unsteady/Output/Output Blocks/DSS Hydrograph Output/Unsteady Time Series/'
def read(M, N, fn):
    f = h5py.File(fn, 'r'); t = f[DS + 'Time'][()]; t = (t - t[0]) * 24; q = f[DS + f'2D Flow Areas/{N}/Boundary Conditions/Outlet'][()][:, 1]
    va = f['Results/Unsteady/Summary/Volume Accounting'].attrs; pp = f['Plan Data/Plan Parameters'].attrs
    eq = pp['2D Equation Set']; eq = eq.decode() if isinstance(eq, bytes) else str(eq[0].decode() if hasattr(eq, '__len__') else eq)
    sl = float(f['Event Conditions/Unsteady/Boundary Conditions/Normal Depths/' + list(f['Event Conditions/Unsteady/Boundary Conditions/Normal Depths'].keys())[0]][()][0])
    msg = f['Results/Summary/Compute Messages (text)'][0].decode(errors='replace')
    i = int(np.argmax(q)); vol = float(np.trapz(q, t * 3600))
    return dict(t=t, q=q, peak=float(q[i]), tpk=float(t[i]), vol=vol, verr=float(va['Error Percent']), eq=eq, slope=sl,
                ok='Complete Process' in msg)
rows = []; H = {}
for s in SITES:
    M = os.path.join(MS, 'models', s); N = json.load(open(os.path.join(M, 'site.json')))['name']
    cat = {r['plan']: r for r in csv.DictReader(open(os.path.join(M, 'results', 'plans.csv')))}
    for name, b, l in VAR:
        fb, fl = (os.path.join(M, cat[p]['result_file']) for p in (b, l))
        if not (os.path.exists(fb) and os.path.exists(fl)): print(N, name, 'not yet'); continue
        B, L = read(M, N, fb), read(M, N, fl); H[(s, name)] = (B, L)
        rows.append(dict(site=N, variant=name, base_plan=b, loss_plan=l, equation=B['eq'] + ' / ' + L['eq'], outlet_slope=f"{B['slope']:g} / {L['slope']:g}",
            base_peak_m3s=round(B['peak'], 2), loss_peak_m3s=round(L['peak'], 2), d_peak_pct=round((L['peak'] / B['peak'] - 1) * 100, 1),
            base_tpeak_h=B['tpk'], loss_tpeak_h=L['tpk'], d_tpeak_h=L['tpk'] - B['tpk'], d_outflow_vol_pct=round((L['vol'] / B['vol'] - 1) * 100, 1),
            vol_err_pct=f"{B['verr']:.3f} / {L['verr']:.3f}", completed=B['ok'] and L['ok']))
for r in rows:
    ref = [x for x in rows if x['site'] == r['site'] and x['variant'].startswith('standard')]
    if ref: r['base_peak_vs_standard_pct'] = round((r['base_peak_m3s'] / ref[0]['base_peak_m3s'] - 1) * 100, 1); r['d_peak_minus_standard_points'] = round(r['d_peak_pct'] - ref[0]['d_peak_pct'], 1)
if rows:
    keys = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(open(os.path.join(OUT, 'robustness_table.csv'), 'w', newline=''), fieldnames=keys); w.writeheader(); w.writerows(rows)
    for r in rows: print(r)
    INK, INK2 = '#191919', '#666666'; COL = ['#191919', '#257de0', '#f47230', '#00b894']
    fig, axs = plt.subplots(1, len(SITES), figsize=(12, 4.2))
    for ax, s in zip(np.atleast_1d(axs), SITES):
        for c, (name, _, _) in zip(COL, VAR):
            if (s, name) not in H: continue
            B, L = H[(s, name)]
            ax.plot(B['t'], B['q'], color=c, lw=1.6, ls='--'); ax.plot(L['t'], L['q'], color=c, lw=2, label=name)
        ax.set_title(json.load(open(os.path.join(MS, 'models', s, 'site.json')))['name'] + ' T100: baseline (dashed) and all wetland lost (solid)', loc='left', fontsize=9.5, color=INK)
        ax.set_xlabel('Hours from storm start'); ax.set_ylabel('Outlet flow (m³/s)'); ax.grid(color='#e6e6e6', lw=0.6); ax.set_axisbelow(True)
        for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
        ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'robustness_hydrographs.png'), dpi=200)
