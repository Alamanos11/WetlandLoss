# Creates the HEC-RAS plan files listed in results/plans.csv that do not exist yet, by cloning the T100 plan of the
# same geometry and switching the flow file, title and short identifier. Usage: make_plans.py <model dir>
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from siteconf import load
M = sys.argv[1]; R = os.path.join(M, 'ras'); N = load(M)['name']
cat = list(csv.DictReader(open(os.path.join(M, 'results', 'plans.csv'))))
t100 = {r['geometry']: r for r in cat if r['storm'] == 'T100' and r['scenario'] in ('LC', 'storage', 'combined')}
for r in cat:
    f = os.path.join(R, f"{N}.{r['plan']}")
    if os.path.exists(f): continue
    src = t100.get(r['geometry'], t100['g06'])['plan']
    if not os.path.exists(os.path.join(R, f"{N}.{src}")): src = 'p02'  # new site: clone the burned T100 baseline
    L = open(os.path.join(R, f"{N}.{src}"), 'rb').read().decode().split('\r\n')
    title = {'LC': 'LC', 'storage': 'S', 'combined': 'SLC'}.get(r['scenario'], r['scenario'])
    for i, l in enumerate(L):
        if l.startswith('Plan Title='): L[i] = (f"Plan Title={r['storm']} {title} rand{r['wetland_loss_pct']}" if r['scenario'] in ('LC','storage','combined') else f"Plan Title={r['storm']} {title}")
        elif l.startswith('Short Identifier='): L[i] = ('Short Identifier=' + r['short_id']).ljust(len(l))
        elif l.startswith('Flow File='): L[i] = 'Flow File=' + r['flow']
        elif l.startswith('Geom File='): L[i] = 'Geom File=' + r['geometry']
    open(f, 'wb').write('\r\n'.join(L).encode()); print('made', os.path.basename(f), r['short_id'], r['geometry'], r['flow'])
