# Robustness test 1: loss-response at Dundalk for two random removal orders (seed 1 = standard, seed 2 = p68-p73). anaconda.
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import csv, h5py, numpy as np, os, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
M = rf'{_WR}\models\02GA041'; DS = 'Results/Unsteady/Output/Output Blocks/DSS Hydrograph Output/Unsteady Time Series/'
cat = {r['plan']: r for r in csv.DictReader(open(os.path.join(M, 'results', 'plans.csv')))}
def pk(p):
    f = h5py.File(os.path.join(M, cat[p]['result_file']), 'r'); q = f[DS + '2D Flow Areas/Dundalk/Boundary Conditions/Outlet'][()][:, 1]
    return float(q.max()), float(f['Results/Unsteady/Summary/Volume Accounting'].attrs['Error Percent'])
S = {'T100': dict(base='p02', s1=['p06', 'p07', 'p08', 'p09'], s2=['p68', 'p69', 'p70', 'p09']),
     'T25': dict(base='p03', s1=['p18', 'p19', 'p20', 'p21'], s2=['p71', 'p72', 'p73', 'p21'])}
rows = []; fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
for ax, (st, d) in zip(axs, S.items()):
    b = pk(d['base'])[0]
    for k, c, mk in (('s1', '#257de0', 'o'), ('s2', '#f47230', 's')):
        x = [0] + [float(cat[p]['wetland_loss_in_model_pct']) for p in d[k]]; y = [0] + [(pk(p)[0] / b - 1) * 100 for p in d[k]]
        for p, xx, yy in zip(d[k], x[1:], y[1:]): rows.append(dict(storm=st, order='seed ' + k[1], plan=p, loss_in_model_pct=xx, d_peak_pct=round(yy, 1), vol_err_pct=round(pk(p)[1], 3)))
        ax.plot(x, y, color=c, lw=2, marker=mk, ms=6, mec='white', label='order 1 (standard)' if k == 's1' else 'order 2 (test)')
    ax.set_title(f'Dundalk {st}', loc='left'); ax.set_xlabel('Wetland lost inside the model (%)'); ax.grid(color='#e6e6e6'); ax.set_axisbelow(True)
    for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
axs[0].set_ylabel('Change in outlet peak (%)'); axs[0].legend(frameon=False)
fig.suptitle('Two random removal orders: same end point, different path', x=0.01, ha='left'); fig.tight_layout()
fig.savefig(rf'{_WR}\synthesis\robustness\robustness_removal_order.png', dpi=200)
w = csv.DictWriter(open(rf'{_WR}\synthesis\robustness\robustness_removal_order.csv', 'w', newline=''), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
