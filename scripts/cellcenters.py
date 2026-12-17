# Writes analysis/cell_centers.npy (2D mesh cell centres of <Name>.g02.hdf) for cellidx.py. usage: cellcenters.py <site dir> (anaconda python)
import sys, os, json, h5py, numpy as np
M = sys.argv[1]; NM = json.load(open(os.path.join(M, 'site.json')))['name']; os.makedirs(os.path.join(M, 'analysis'), exist_ok=True)
with h5py.File(os.path.join(M, 'ras', f'{NM}.g02.hdf'), 'r') as h:
    g = h['Geometry/2D Flow Areas']; nc = int(g['Attributes'][0]['Cell Count']); c = g[NM + '/Cells Center Coordinate'][:nc]
np.save(os.path.join(M, 'analysis', 'cell_centers.npy'), c); print('cells', nc)
