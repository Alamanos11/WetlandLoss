# Cross-site synthesis of the five wetland-loss models (anaconda). usage: synthesis.py   -> multisite/synthesis/
# Reads only the per-site result tables that the audit (audit_results.py, audit_physics.py) checked against the raw HDFs:
# results/<storm>/scen_results_<storm>.csv, attribution_location.csv, sensitivity_cropland_n.csv, audit_physics.csv,
# audit_results.csv, site.json. Site traits (land cover, soils, slope) were computed from inputs/ on 2026-12-14.
# Laurel's outlet peak is a local (urban) peak that wetland loss barely touches; the wetland signal there is the delayed
# second wave, so figures show Laurel's second wave as a dashed line or a separately labelled bar.
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import csv, os, json, math, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
MS = _WR; OUT = os.path.join(MS, 'synthesis'); os.makedirs(OUT, exist_ok=True)
SITES = ['02GA024', '02GA040', '02GA041', '02GB006', '02GB010']
NAME = {'02GA024': 'Laurel', '02GA040': 'Speed', '02GA041': 'Dundalk', '02GB006': 'Horner', '02GB010': 'McKenzie'}
COL = {'02GA024': '#257de0', '02GA040': '#f47230', '02GA041': '#00b894', '02GB006': '#f2a600', '02GB010': '#ee7fac'}  # validated, light
MK = {'02GA024': 'o', '02GA040': 's', '02GA041': '^', '02GB006': 'D', '02GB010': 'v'}
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
# gauge GEV flood frequency (ffa.py on HYDAT annual maxima), as quoted in each commentary
GAUGE = {'02GA024': (19, 48, 64), '02GA040': (38.7, 100.8, 141.0), '02GA041': (27.0, 39.3, 42.3), '02GB006': (32.6, 62.4, 76.8), '02GB010': (21.6, 40.1, 47.2)}
# traits from inputs/ (OLC 2020, GRCA soil HSG, burned 2 m terrain at 10 m), computed 2026-12-14
TRAIT = {'02GA024': dict(crop=19.7, hay=11.0, forest=9.6, built=46.6, hsg_cd=12.3, slope_med=4.7),
         '02GA040': dict(crop=37.3, hay=27.2, forest=6.3, built=3.0, hsg_cd=20.5, slope_med=3.1),
         '02GA041': dict(crop=31.8, hay=36.7, forest=3.4, built=2.6, hsg_cd=69.5, slope_med=1.0),
         '02GB006': dict(crop=63.8, hay=12.3, forest=5.7, built=3.2, hsg_cd=43.1, slope_med=2.1),
         '02GB010': dict(crop=39.3, hay=18.6, forest=17.3, built=4.7, hsg_cd=60.2, slope_med=2.4)}
TREED = {'02GA024': 74, '02GA040': 86, '02GA041': 57, '02GB006': 83, '02GB010': 94}      # % treed swamp (commentaries)
STORE = {'02GA024': 6.0, '02GA040': 4.0, '02GA041': 4.0, '02GB006': 8.4, '02GB010': 3.2}  # depression storage, mm over model
rd = lambda p: list(csv.DictReader(open(p)))
f = lambda x: float(x) if x not in ('', None) else float('nan')
D = {}
for s in SITES:
    M = os.path.join(MS, 'models', s); R = os.path.join(M, 'results'); J = json.load(open(os.path.join(M, 'site.json')))
    phys = {r['plan']: r for r in rd(os.path.join(R, 'audit_physics.csv'))}; aud = {r['plan']: r for r in rd(os.path.join(R, 'audit_results.csv'))}
    area = None
    d = dict(site=s, name=NAME[s], wet_ha=J['wetland_ha'], storms={})
    for st in ('T2', 'T25', 'T100'):
        fn = os.path.join(R, st, f'scen_results_{st}.csv')
        if not os.path.exists(fn): continue
        rows = rd(fn); base = [r for r in rows if r['scenario'] == 'base'][0]
        lc = sorted([r for r in rows if r['scenario'] == 'LC'], key=lambda r: f(r['wetland_loss_in_model_pct']))
        sto = [r for r in rows if r['scenario'] == 'storage' and r['wetland_loss_pct'] == '100']
        comb = [r for r in rows if r['scenario'] == 'combined' and r['wetland_loss_pct'] == '100']
        d['storms'][st] = dict(base_peak=f(base['peak_m3s']), base_t=f(base['t_peak_h']), base_wave2=f(base['wave2_m3s']), base_runoff=f(base['runoff_mm']),
            grad=[(0, 0.0, 0.0)] + [(f(r['wetland_loss_in_model_pct']), f(r['d_peak_m3s_pct']), f(r['d_wave2_m3s_pct'])) for r in lc],
            loss_peak=f(lc[-1]['peak_m3s']) if lc else float('nan'), d_peak=f(lc[-1]['d_peak_m3s_pct']) if lc else float('nan'),
            d_t=(f(lc[-1]['t_peak_h']) - f(base['t_peak_h'])) if lc else float('nan'), d_wave2=f(lc[-1]['d_wave2_m3s_pct']) if lc else float('nan'),
            d_vol=f(lc[-1]['d_runoff_mm_pct']) if lc else float('nan'), d_flood=f(lc[-1]['d_flooded_km2_d03_pct']) if lc else float('nan'),
            d_sto=f(sto[0]['d_peak_m3s_pct']) if sto else float('nan'), d_sto_w2=f(sto[0]['d_wave2_m3s_pct']) if sto else float('nan'),
            d_comb=f(comb[0]['d_peak_m3s_pct']) if comb else float('nan'))
    att = rd(os.path.join(R, 'attribution_location.csv'))
    for r in att:
        st = r['storm']
        if st in d['storms']: d['storms'][st]['att_' + r['scenario']] = (f(r['d_peak_pct']), f(r['d_wave2_pct']), f(r['wetland_pct_in_model']))
    for r in rd(os.path.join(R, 'sensitivity_cropland_n.csv')):
        if r['storm'] in d['storms']: d['storms'][r['storm']].setdefault('ncrop', []).append((f(r['cropland_n']), f(r['d_peak_m3s_pct']), f(r.get('d_wave2_m3s_pct'))))
    p02, p05 = phys['p02'], phys.get('p05')
    d['ssp'] = (f(p05['peak_hdf']) / f(p02['peak_hdf']) - 1) * 100 if p05 else float('nan')
    d['ssp_dt'] = f(p05['t_peak_hdf']) - f(p02['t_peak_hdf']) if p05 else float('nan')
    a9 = aud['p09']; d['cn_before'], d['cn_after'] = f(a9['cn_mean_before']), f(a9['cn_mean_after'])
    d['area_km2'] = f(a9['n_changed_ha'])  # placeholder, replaced below
    d['rain'] = {r['storm']: f(r['rain_mm']) for r in phys.values()}
    D[s] = d
# model area and wetland share
for s in SITES:
    import h5py
    M = os.path.join(MS, 'models', s); fn = os.path.join(M, [r for r in rd(os.path.join(M, 'results', 'plans.csv')) if r['plan'] == 'p02'][0]['result_file'])
    h = h5py.File(fn, 'r'); nc = int(h['Geometry/2D Flow Areas/Attributes'][0]['Cell Count'])
    D[s]['area_km2'] = float(h[f'Geometry/2D Flow Areas/{NAME[s]}/Cells Surface Area'][()][:nc].sum() / 1e6)
    D[s]['wet_pct'] = D[s]['wet_ha'] / 100 / D[s]['area_km2'] * 100
    D[s]['rip_pct'] = D[s]['storms']['T100']['att_riparian'][2]
    D[s]['rip_cover'] = D[s]['wet_pct'] * D[s]['rip_pct'] / 100   # riparian wetland as % of the model area
def gumbel_T(q, q25, q100):  # return period of q on the model's own baseline curve, linear in the Gumbel variate between T25 and T100
    y = lambda T: -math.log(-math.log(1 - 1 / T)); y_ = y(25) + (q - q25) / (q100 - q25) * (y(100) - y(25))
    return 1 / (1 - math.exp(-math.exp(-y_)))
# ---------- synthesis table ----------
rows = []
for s in SITES:
    d = D[s]; t25, t100 = d['storms']['T25'], d['storms']['T100']; g = GAUGE[s]
    lc_ = lambda st, k: d['storms'][st].get('att_' + k, (float('nan'),) * 3)
    peakkey = 1 if s == '02GA024' else 0  # Laurel: second wave
    n_share = [lc_(st, 'n_only')[peakkey] / lc_(st, 'LC')[peakkey] * 100 for st in ('T25', 'T100')]
    cn_share = [lc_(st, 'CN_only')[peakkey] / lc_(st, 'LC')[peakkey] * 100 for st in ('T25', 'T100')]
    rows.append(dict(site=NAME[s], station=s, model_km2=round(d['area_km2'], 1), wetland_ha=d['wet_ha'], wetland_pct=round(d['wet_pct'], 1),
        riparian_pct_of_wetland=d['rip_pct'], riparian_wetland_pct_of_model=round(d['rip_cover'], 1), treed_swamp_pct=TREED[s], storage_mm=STORE[s],
        cropland_pct=TRAIT[s]['crop'], built_pct=TRAIT[s]['built'], hsg_CD_pct=TRAIT[s]['hsg_cd'], median_slope_pct=TRAIT[s]['slope_med'],
        cn_wetland_cells_before=d['cn_before'], cn_wetland_cells_after=d['cn_after'],
        T100_base_peak=round(t100['base_peak'], 1), T100_base_tpeak_h=t100['base_t'], T100_model_over_gauge=round(t100['base_peak'] / g[2], 2),
        T25_model_over_gauge=round(t25['base_peak'] / g[1], 2),
        T2_dpeak_100loss=round(d['storms']['T2']['d_peak'], 1) if 'T2' in d['storms'] and not math.isnan(d['storms']['T2']['d_peak']) else '',
        T25_dpeak_100loss=round(t25['d_peak'], 1), T100_dpeak_100loss=round(t100['d_peak'], 1),
        T25_dwave2_100loss=round(t25['d_wave2'], 1) if s == '02GA024' else '', T100_dwave2_100loss=round(t100['d_wave2'], 1) if s == '02GA024' else '',
        T100_dpeak_m3s=round(t100['loss_peak'] - t100['base_peak'], 1),
        T25_dt_h=t25['d_t'], T100_dt_h=t100['d_t'], T100_dt_pct_of_tpeak=round(t100['d_t'] / t100['base_t'] * 100, 1),
        T25_dvol_pct=round(t25['d_vol'], 1), T100_dvol_pct=round(t100['d_vol'], 1), T25_dflood03_pct=round(t25['d_flood'], 1), T100_dflood03_pct=round(t100['d_flood'], 1),
        T100_storage_only_dpeak=round(t100['d_sto_w2' if s == '02GA024' else 'd_sto'], 1),
        n_only_share_pct='%.0f / %.0f' % tuple(n_share), CN_only_share_pct='%.0f / %.0f' % tuple(cn_share),
        T100_riparian=round(lc_('T100', 'riparian')[peakkey], 1), T100_non_riparian=round(lc_('T100', 'non_riparian')[peakkey], 1),
        T100_upper_half=round(lc_('T100', 'upper_half')[peakkey], 1), T100_lower_half=round(lc_('T100', 'lower_half')[peakkey], 1),
        T100_ncrop010=round([x[2 if s == '02GA024' else 1] for x in t100['ncrop'] if abs(x[0] - 0.10) < 1e-6][0], 1),
        T100_ncrop015=(round([x[2 if s == '02GA024' else 1] for x in t100['ncrop'] if abs(x[0] - 0.15) < 1e-6][0], 1) if any(abs(x[0] - 0.15) < 1e-6 for x in t100['ncrop']) else ''),
        T100_SSP245_dpeak=round(d['ssp'], 1), T25_after_loss_equiv_T_years=round(gumbel_T(t25['loss_peak'], t25['base_peak'], t100['base_peak'])),
        window_h=96 if s == '02GB010' else 48))
w = csv.DictWriter(open(os.path.join(OUT, 'synthesis_table.csv'), 'w', newline=''), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
# ---------- figures ----------
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'axes.axisbelow': True, 'grid.color': GRID, 'grid.linewidth': 0.6})
def endlabel(ax, x, y, txt, dy=0):
    ax.annotate(txt, (x, y), xytext=(6, dy), textcoords='offset points', va='center', fontsize=8.5, color=INK)
# Fig 1: loss-response
fig, axs = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
for ax, st in zip(axs, ('T25', 'T100')):
    ends = []
    for s in SITES:
        g = D[s]['storms'][st]['grad']; x = [a for a, _, _ in g]; y = [b for _, b, _ in g]
        ax.plot(x, y, color=COL[s], lw=2, marker=MK[s], ms=6, mec='white', mew=1, label=NAME[s] + (', outlet peak' if s == '02GA024' else '')); ends.append([y[-1], NAME[s] + (' (peak)' if s == '02GA024' else '')])
        if s == '02GA024':
            ax.plot(x, [c for _, _, c in g], color=COL[s], lw=2, ls='--', marker=MK[s], ms=6, mfc='white', label='Laurel, delayed 2nd wave'); ends.append([g[-1][2], 'Laurel (2nd wave)'])
    ends.sort();
    for i in range(1, len(ends)):  # spread end labels at least 4.5 points apart
        if ends[i][0] - ends[i - 1][0] < 4.5: ends[i][0] = ends[i - 1][0] + 4.5
    for y, t in ends: endlabel(ax, 100, y, t)
    ax.set_title(f'{st} design storm', loc='left', color=INK, fontsize=10); ax.set_xlabel('Wetland area lost inside the model (%)'); ax.set_xlim(-3, 135); ax.set_xticks([0, 25, 50, 75, 100])
    ax.axhline(0, color=INK2, lw=0.8)
axs[0].set_ylabel('Change in outlet peak flow (%)'); axs[0].legend(frameon=False, fontsize=8, loc='upper left')
fig.suptitle('Outlet peak response to random wetland loss (wetland converted to cropland)', x=0.01, ha='left', color=INK, fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig1_loss_response.png'), dpi=200); plt.close(fig)
# Fig 2: mechanism and location, T100, small multiples
EXP = [('LC', 'All wetland'), ('n_only', "Manning's n only"), ('CN_only', 'Curve number only'), ('storage', 'Depression storage only'),
       ('riparian', 'Riparian patches'), ('non_riparian', 'Isolated patches'), ('upper_half', 'Upper half'), ('lower_half', 'Lower half')]
fig, axs = plt.subplots(1, 5, figsize=(13, 4.0), sharey=True)
for ax, s in zip(axs, SITES):
    t = D[s]['storms']['T100']; k = 1 if s == '02GA024' else 0; vals = []
    for key, _ in EXP:
        if key == 'storage': vals.append(t['d_sto_w2'] if s == '02GA024' else t['d_sto'])
        else: vals.append(t.get('att_' + key, (float('nan'),) * 3)[k])
    yy = np.arange(len(EXP))[::-1]
    ax.barh(yy, [0 if math.isnan(v) else v for v in vals], height=0.62, color=COL[s], edgecolor='white', linewidth=2)
    for y_, v in zip(yy, vals): ax.text((0 if math.isnan(v) else max(v, 0)) + 1.5, y_, 'not run' if math.isnan(v) else ('0' if abs(v) < 0.5 else f'{v:+.0f}'), va='center', fontsize=8, color=INK)
    ax.set_title(NAME[s] + (' (2nd wave)' if s == '02GA024' else ''), loc='left', color=INK, fontsize=10); ax.axvline(0, color=INK2, lw=0.8)
    ax.set_xlim(min(-6, min(v for v in vals if not math.isnan(v)) - 3), 75); ax.grid(axis='y', visible=False); ax.set_xlabel('Change (%), T100')
    ax.axhline(3.5, color=GRID, lw=1)
axs[0].set_yticks(np.arange(len(EXP))[::-1]); axs[0].set_yticklabels([n for _, n in EXP])
fig.suptitle('What drives the effect: mechanism (top four) and location (bottom four), 100 % of each set converted, T100', x=0.01, ha='left', color=INK, fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig2_mechanism_location.png'), dpi=200); plt.close(fig)
# Fig 3: roughness contrast
fig, ax = plt.subplots(figsize=(6.4, 4.2)); ends = []
for s in SITES:
    nc = sorted(D[s]['storms']['T100']['ncrop']); k = 2 if s == '02GA024' else 1
    x = [a[0] for a in nc]; y = [a[k] for a in nc]
    ax.plot(x, y, color=COL[s], lw=2, ls='--' if s == '02GA024' else '-', marker=MK[s], ms=6, mec='white', label=NAME[s] + (' (2nd wave)' if s == '02GA024' else ''))
    ends.append([y[-1], x[-1], NAME[s] + (' (2nd wave)' if s == '02GA024' else '')])
ends.sort()
for i in range(1, len(ends)):
    if ends[i][0] - ends[i - 1][0] < 4 and ends[i][1] == ends[i - 1][1]: ends[i][0] = ends[i - 1][0] + 4
for y, x, t in ends: endlabel(ax, x, y, t)
ax.axvline(0.12, color=INK2, lw=1, ls=':'); ax.text(0.121, ax.get_ylim()[1] * 0.95, 'treed swamp n = 0.12', fontsize=8, color=INK2, va='top')
ax.axhline(0, color=INK2, lw=0.8); ax.set_xlim(0.05, 0.19); ax.set_xticks([0.06, 0.10, 0.15])
ax.set_xlabel("Manning's n given to all cropland (baseline and loss run)"); ax.set_ylabel('Change in outlet peak at 100 % loss (%), T100')
ax.set_title('The effect needs swamp to be rougher than what replaces it', loc='left', color=INK, fontsize=10.5)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig3_roughness_contrast.png'), dpi=200); plt.close(fig)
# Fig 4: wetland loss vs mid-century climate (T100)
fig, ax = plt.subplots(figsize=(7.5, 4.3)); yy = np.arange(len(SITES))[::-1]; h = 0.36
loss = [D[s]['storms']['T100']['d_peak'] for s in SITES]; clim = [D[s]['ssp'] for s in SITES]
ax.barh(yy + h / 2, loss, height=h, color='#257de0', edgecolor='white', linewidth=2, label='All wetland lost, current climate')
ax.barh(yy - h / 2, clim, height=h, color='#f47230', edgecolor='white', linewidth=2, label='Wetland kept, SSP2-4.5 2041–2070 storm')
for y_, a, b in zip(yy, loss, clim):
    ax.text(a + 1.2, y_ + h / 2, f'+{a:.0f}', va='center', fontsize=8, color=INK); ax.text(b + 1.2, y_ - h / 2, f'+{b:.0f}', va='center', fontsize=8, color=INK)
ax.text(D['02GA024']['storms']['T100']['d_peak'] + 9, yy[0] + h / 2, f"(2nd wave +{D['02GA024']['storms']['T100']['d_wave2']:.0f})", va='center', fontsize=8, color=INK2)
ax.set_yticks(yy); ax.set_yticklabels([NAME[s] for s in SITES]); ax.grid(axis='y', visible=False); ax.set_xlim(0, 85)
ax.set_xlabel('Change in T100 outlet peak (%)'); ax.legend(frameon=False, fontsize=8, loc='upper center', bbox_to_anchor=(0.5, -0.17), ncol=2)
ax.set_title('Losing all wetland compared with a mid-century climate storm', loc='left', color=INK, fontsize=10.5)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig4_wetland_vs_climate.png'), dpi=200); plt.close(fig)
# Fig 5: site traits that line up with the response (labelled points, no fitted lines: n = 5)
fig, axs = plt.subplots(1, 3, figsize=(12, 3.8))
def scat(ax, xs, ys, xl, yl, title):
    for s, x, y in zip(SITES, xs, ys):
        ax.plot(x, y, marker=MK[s], color=COL[s], ms=8, mec='white', mew=1, ls='none'); ax.annotate(NAME[s], (x, y), xytext=(6, 4), textcoords='offset points', fontsize=8.5, color=INK)
    ax.set_xlabel(xl); ax.set_ylabel(yl); ax.set_title(title, loc='left', color=INK, fontsize=10)
axs[0].set_ylim(-4, 66); scat(axs[0], [D[s]['rip_cover'] for s in SITES], [D[s]['storms']['T100']['d_peak'] for s in SITES], 'Riparian wetland (% of model area)', 'T100 peak change, 100 % loss (%)', 'a. Peak effect vs riparian wetland')
axs[0].annotate('Laurel: main peak is urban runoff\nnear the outlet; its delayed\n2nd wave rises +40 %', (D['02GA024']['rip_cover'], D['02GA024']['storms']['T100']['d_peak']), xytext=(10, 14), textcoords='offset points', fontsize=7.5, color=INK2)
cs = [D[s]['storms']['T100']['att_CN_only'][0] / D[s]['storms']['T100']['att_LC'][0] * 100 for s in SITES]
cs[0] = float('nan')  # Laurel: the peak hardly changes, so a share of it is meaningless
scat(axs[1], [D[s]['cn_after'] - D[s]['cn_before'] for s in SITES], cs, 'Mean CN rise on converted cells', 'Curve-number-only share of peak effect (%)', 'b. Infiltration share vs CN rise')
scat(axs[2], [D[s]['storms']['T100']['base_t'] for s in SITES], [-D[s]['storms']['T100']['d_t'] for s in SITES], 'Baseline time to peak (h), T100', 'Peak arrives earlier by (h)', 'c. Timing shift vs basin response time')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig5_site_controls.png'), dpi=200); plt.close(fig)
print('figures written to', OUT)
