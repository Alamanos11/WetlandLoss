# Cropland-roughness sensitivity layers: copies a land-cover folder to ras\LC_<tag>\ with uniquely named rasters and
# the Manning's n of OLC 53 Cropland set to <n>. Then run lc2.py LC_<tag> _<tag> to write the HDFs.
# Usage: scen_ncrop.py <ras dir> <source folder> <tag> <n>
import glob, json, os, shutil, sys
R, SRC, TAG, N = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
O = os.path.join(R, f'LC_{TAG}'); os.makedirs(O, exist_ok=True)
for nm in ('LandCover', 'InfiltrationSCS'):
    shutil.copy(glob.glob(os.path.join(R, SRC, f'{nm}*.tif'))[0], os.path.join(O, f'{nm}_{TAG}.tif'))
J = json.load(open(os.path.join(R, SRC, 'tables.json')))
J['lc'] = [[i, name, N if name.startswith('53 ') else n] for i, name, n in J['lc']]
json.dump(J, open(os.path.join(O, 'tables.json'), 'w')); print(TAG, [r for r in J['lc'] if r[1].startswith('53 ')])
