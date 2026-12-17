# Creates the HEC-RAS project shell for a new site from the Laurel templates: <Name>.prj, <Name>.rasmap, projection file,
# baseline plans p01-p05 (p01 = original terrain g01, p02-p05 = burned terrain g02 with u01..u04) and text geometry g02.
# Run after buildras.py. usage: newsite.py <station>
import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from siteconf import load
C = load(sys.argv[1]); R = C['ras']; N = C['name']; T = rf"{_WR}\models\02GA024\ras"
rd = lambda f: open(f, 'rb').read().decode().split('\r\n'); wr = lambda f, L: open(f, 'wb').write('\r\n'.join(L).encode())
shutil.copy(os.path.join(T, 'NAD83_UTM17N.prj'), R)
P = rd(os.path.join(T, 'Laurel.prj')); i = P.index('BEGIN DESCRIPTION:'); j = P.index('END DESCRIPTION:')
P = [f"Proj Title={C['title']} {C['station']} wetland-loss" if l.startswith('Proj Title=') else l for l in P]
P = P[:i + 1] + [f"Rain-on-grid baseline, {C['title']} above WSC {C['station']}. Ontario LiDAR DTM resampled 2 m, OHN stream burn. 30 m cells. Storms: IDF_CC gridded, 24 h alternating block."] + P[j:]
wr(os.path.join(R, f'{N}.prj'), P)
open(os.path.join(R, f'{N}.rasmap'), 'w').write(open(os.path.join(T, 'Laurel.rasmap')).read().replace('Laurel', N))
for k in range(1, 6): shutil.copy(os.path.join(T, f'Laurel.p{k:02d}'), os.path.join(R, f'{N}.p{k:02d}'))
G = rd(os.path.join(R, f'{N}.g01')); G[0] = f'Geom Title={N} 2D 30m burned'; wr(os.path.join(R, f'{N}.g02'), G)
print('project shell written in', R)
