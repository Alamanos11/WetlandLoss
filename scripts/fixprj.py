# Rewrite Laurel.prj listing every g/u/p file present (RAS may drop entries when it exits).
import glob, os, re, sys
d=sys.argv[1]; n=sys.argv[2]; cur=sys.argv[3] if len(sys.argv)>3 else None
P=os.path.join(d,n+'.prj'); L=open(P,'rb').read().decode().split('\r\n')
def ext(pfx): return sorted(set(re.match(rf'.*\.{pfx}(\d\d)$',f).group(1) for f in glob.glob(os.path.join(d,f'{n}.{pfx}[0-9][0-9]'))))
head=[l for l in L if not re.match(r'(Geom|Unsteady|Plan|Flow) File=',l)]
i=head.index('SI Units')+1
new=head[:i]+[f'Geom File=g{x}' for x in ext('g')]+[f'Unsteady File=u{x}' for x in ext('u')]+[f'Plan File=p{x}' for x in ext('p')]+head[i:]
if cur: new=[f'Current Plan={cur}' if l.startswith('Current Plan=') else l for l in new]
open(P,'wb').write('\r\n'.join(new).encode()); print([l for l in new if 'File=' in l and 'DSS' not in l])
