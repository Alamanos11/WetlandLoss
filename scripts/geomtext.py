# Copies <Name>.g02 (text geometry) to <Name>.g<NN> with a new title. usage: geomtext.py <ras dir> <Name> <NN> <title>
import sys, os
R, N, g, t = sys.argv[1:5]
s = open(os.path.join(R, f'{N}.g02'), 'rb').read().decode().split('\r\n'); s[0] = 'Geom Title=' + t
open(os.path.join(R, f'{N}.g{g}'), 'wb').write('\r\n'.join(s).encode())
