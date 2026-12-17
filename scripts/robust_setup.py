# Robustness test of two untested model choices (2026-12-14), at one site per call:
#   outlet normal-depth friction slope 0.001 and 0.02 instead of 0.005 (new flow files u05, u06 = u01 with that slope),
#   full-momentum equations (SWE-ELM, "UNET D2 Equation= 1") instead of diffusion wave (0).
# Each variant is run for the T100 burned baseline (p02, g02) and the 100 % land-cover loss (p09, g06), so the wetland
# effect can be compared with the standard pair. New plans p62-p67; rows added to results/plans.csv with storm
# "T100rob" (kept out of the standard scen_analyze tables). Text files are written in binary to keep CRLF.
# usage: robust_setup.py <site dir>
import csv, json, os, sys
M = sys.argv[1]; R = os.path.join(M, 'ras'); N = json.load(open(os.path.join(M, 'site.json')))['name']
rb = lambda p: open(p, 'rb').read().decode('utf-8')
def wb(p, s):
    assert '\r\n' in s and '\n' not in s.replace('\r\n', ''), 'line endings'
    open(p, 'wb').write(s.encode('utf-8')); print('wrote', os.path.basename(p))
u01 = rb(os.path.join(R, f'{N}.u01')); assert u01.count('Friction Slope=0.005,0') == 1 and u01.count('Flow Title=historical T100 24h AB') == 1
for u, sl in (('u05', '0.001'), ('u06', '0.02')):
    s = u01.replace('Friction Slope=0.005,0', f'Friction Slope={sl},0').replace('Flow Title=historical T100 24h AB', f'Flow Title=historical T100 24h AB outlet S{sl}')
    wb(os.path.join(R, f'{N}.{u}'), s)
P = [('p62', 'p02', 'u05', 0, 'RbS001Base', 'T100 base outlet S0.001', 'slope0.001_base'),
     ('p63', 'p09', 'u05', 0, 'RbS001LC', 'T100 LC rand100 outlet S0.001', 'slope0.001_LC'),
     ('p64', 'p02', 'u06', 0, 'RbS02Base', 'T100 base outlet S0.02', 'slope0.02_base'),
     ('p65', 'p09', 'u06', 0, 'RbS02LC', 'T100 LC rand100 outlet S0.02', 'slope0.02_LC'),
     ('p66', 'p02', 'u01', 1, 'RbSWEBase', 'T100 base SWE-ELM', 'SWE_base'),
     ('p67', 'p09', 'u01', 1, 'RbSWELC', 'T100 LC rand100 SWE-ELM', 'SWE_LC')]
cat = list(csv.DictReader(open(os.path.join(M, 'results', 'plans.csv')))); have = {r['plan'] for r in cat}; src = {r['plan']: r for r in cat}
for p, s0, u, eq, sid, title, scen in P:
    L = rb(os.path.join(R, f'{N}.{s0}')).split('\r\n'); seen = set()
    for i, l in enumerate(L):
        for k, v in (('Plan Title=', title), ('Short Identifier=', sid), ('Flow File=', u)):
            if l.startswith(k): L[i] = (k + v).ljust(len(l)) if k == 'Short Identifier=' else k + v; seen.add(k)
        if l.startswith('UNET D2 Equation='): L[i] = f'UNET D2 Equation= {eq} '; seen.add('eq')
    assert len(seen) == 4, (p, seen)
    wb(os.path.join(R, f'{N}.{p}'), '\r\n'.join(L))
    if p not in have:
        r = dict(src[s0]); r.update(plan=p, short_id=sid, storm='T100rob', scenario=scen, flow=u, result_file=f'results/robustness/{p}_{sid}.hdf'); cat.append(r)
w = csv.DictWriter(open(os.path.join(M, 'results', 'plans.csv'), 'w', newline=''), fieldnames=list(cat[0])); w.writeheader(); w.writerows(cat)
print('plans.csv rows:', len(cat))
