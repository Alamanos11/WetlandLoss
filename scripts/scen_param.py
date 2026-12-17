# Parameter-sensitivity layers (2026-12-14/15 robustness tests): copies a land-cover folder to ras\LC_<tag>\ with
# uniquely named rasters and changed tables. Modes:
#   wetn <n>  : Manning's n of treed swamp and thicket swamp (OLC 31-35) set to <n>
#   amc3      : every curve number converted to wet antecedent conditions, CN_III = 23 CN / (10 + 0.13 CN) (Chow et al. 1988)
# Then run lc2.py LC_<tag> _<tag>. Usage: scen_param.py <ras dir> <source folder> <tag> <mode> [value]
import glob, json, os, shutil, sys
R, SRC, TAG, MODE = sys.argv[1:5]
O = os.path.join(R, f'LC_{TAG}'); os.makedirs(O, exist_ok=True)
for nm in ('LandCover', 'InfiltrationSCS'):
    shutil.copy(glob.glob(os.path.join(R, SRC, f'{nm}*.tif'))[0], os.path.join(O, f'{nm}_{TAG}.tif'))
J = json.load(open(os.path.join(R, SRC, 'tables.json')))
if MODE == 'wetn':
    N = float(sys.argv[5]); J['lc'] = [[i, nm, N if int(nm.split()[0]) in range(31, 36) else n] for i, nm, n in J['lc']]
    print(TAG, [r for r in J['lc'] if int(r[1].split()[0]) in range(31, 39)])
elif MODE == 'amc3':
    J['inf'] = [[i, nm, round(min(98.0, 23 * c / (10 + 0.13 * c)), 1)] for i, nm, c in J['inf']]
    print(TAG, J['inf'][:6], '...')
json.dump(J, open(os.path.join(O, 'tables.json'), 'w'))
