# Plan catalogue for a site (same plan numbering at every site): one row per HEC-RAS plan. Writes results/plans.csv. usage: catalogue.py <site dir>
import csv, sys, os
M = sys.argv[1]
import json; SJ = json.load(open(os.path.join(M, 'site.json'))); LP = SJ['loc_pct']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from siteconf import in_model
G = {'g01': ('LiDAR2016-18_2m', 'base'), 'g02': ('LiDAR2016-18_2m_burn', 'base')}
for i, x in enumerate([25, 50, 75, 100]):
    G[f'g{3+i:02d}'] = ('LiDAR2016-18_2m_burn', f'LC_rand{x}')
    G[f'g{7+i:02d}'] = (f'Burn_wfill{x}', 'base')
    G[f'g{11+i:02d}'] = (f'Burn_wfill{x}', f'LC_rand{x}')
G.update({'g15': ('LiDAR2016-18_2m_burn', 'LC_rand100 n only'), 'g16': ('LiDAR2016-18_2m_burn', 'LC_rand100 CN only'),
          'g17': ('LiDAR2016-18_2m_burn', 'LC_rip'), 'g18': ('LiDAR2016-18_2m_burn', 'LC_norip'),
          'g19': ('LiDAR2016-18_2m_burn', 'LC_upper'), 'g20': ('LiDAR2016-18_2m_burn', 'LC_lower')})
G.update({'g21': ('LiDAR2016-18_2m_burn', 'base, cropland n 0.10'), 'g22': ('LiDAR2016-18_2m_burn', 'base, cropland n 0.15'),
          'g23': ('LiDAR2016-18_2m_burn', 'LC_rand100, cropland n 0.10'), 'g24': ('LiDAR2016-18_2m_burn', 'LC_rand100, cropland n 0.15')})
U = {'u01': 'T100', 'u02': 'T25', 'u03': 'T2', 'u04': 'T100_SSP245'}
rows = [('p01', 'BaseT100h', 'g01', 'u01', 'unburned', 0), ('p02', 'BurnT100h', 'g02', 'u01', 'base', 0),
        ('p03', 'BurnT25', 'g02', 'u02', 'base', 0), ('p04', 'BurnT2', 'g02', 'u03', 'base', 0),
        ('p05', 'BurnT100s245', 'g02', 'u04', 'base', 0)]
n = 6
for u, tag in (('u01', 'T100'), ('u02', 'T25'), ('u03', 'T2')):
    for sc, code, g0 in (('LC', 'LC', 3), ('storage', 'S', 7), ('combined', 'SLC', 11)):
        for i, x in enumerate([25, 50, 75, 100]):
            rows.append((f'p{n:02d}', f'{code}r{x}{tag}', f'g{g0+i:02d}', u, sc, x)); n += 1
# attribution / location experiments (land cover only, burned terrain); loss = % of wetland area converted
for u, tag in (('u02', 'T25'), ('u01', 'T100')):
    for sc, code, g, x in (('n_only', 'nOnly', 'g15', 100), ('CN_only', 'CNonly', 'g16', 100), ('riparian', 'Rip', 'g17', LP['riparian']),
                           ('non_riparian', 'NoRip', 'g18', LP['non_riparian']), ('upper_half', 'Up', 'g19', LP['upper_half']), ('lower_half', 'Low', 'g20', LP['lower_half'])):
        rows.append((f'p{n:02d}', f'{code}{tag}', g, u, sc, x)); n += 1
# cropland Manning's n sensitivity (baseline and 100% wetland->cropland, cropland n 0.10 / 0.15 everywhere)
for u, tag in (('u02', 'T25'), ('u01', 'T100')):
    for sc, code, g, x in (('base_n010', 'Bn10', 'g21', 0), ('LC_n010', 'LCn10', 'g23', 100), ('base_n015', 'Bn15', 'g22', 0), ('LC_n015', 'LCn15', 'g24', 100)):
        rows.append((f'p{n:02d}', f'{code}{tag}', g, u, sc, x)); n += 1
out = []
for p, sid, g, u, sc, x in rows:
    st = U[u]; sub = 'baseline' if sc in ('base', 'unburned') else st
    out.append(dict(plan=p, short_id=sid, storm=st, scenario=sc, wetland_loss_pct=x, wetland_loss_in_model_pct=in_model(SJ, sc, x), geometry=g, terrain=G[g][0],
                    land_cover=G[g][1], flow=u, result_file=f'results/{sub}/{p}_{sid}.hdf'))
with open(os.path.join(M, 'results', 'plans.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), 'plans'); [print(r['plan'], r['short_id'], r['geometry'], r['flow'], r['result_file']) for r in out[:20:4]]
