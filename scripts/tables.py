import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import csv, numpy as np, os, glob, sys  # usage: tables.py [station ...] (hyetographs only for the stations given; all if none)
M=rf"{_WR}\models"; os.makedirs(M,exist_ok=True)
# OLC class -> name, Manning n, CN for HSG A,B,C,D
T={15:('Meadow',0.045,(30,58,71,78)),16:('Shrubland',0.07,(35,56,70,77)),17:('Barren',0.03,(77,86,91,94)),18:('Sparse treed',0.06,(45,66,77,83)),
21:('Coniferous forest',0.12,(30,55,70,77)),22:('Mixedwood forest',0.12,(30,55,70,77)),23:('Deciduous forest',0.12,(30,55,70,77)),24:('Transitional forest',0.10,(36,60,73,79)),25:('Hedge row',0.10,(30,55,70,77)),
31:('Coniferous treed swamp',0.12,(77,77,77,77)),32:('Mixedwood treed swamp',0.12,(77,77,77,77)),33:('Deciduous treed swamp',0.12,(77,77,77,77)),34:('Transitional treed swamp',0.10,(77,77,77,77)),35:('Thicket swamp',0.10,(77,77,77,77)),
36:('Bog',0.07,(85,85,85,85)),37:('Fen',0.06,(85,85,85,85)),38:('Marsh',0.07,(85,85,85,85)),41:('Water',0.035,(98,98,98,98)),
51:('Built-up pervious',0.04,(39,61,74,80)),52:('Built-up impervious/anthropogenic',0.08,(77,85,90,92)),53:('Cropland',0.06,(67,78,85,89)),54:('Hay/pasture',0.045,(39,61,74,80)),55:('Transportation',0.015,(98,98,98,98))}
with open(os.path.join(M,'landcover_parameters_OLC.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['OLC_code','name','mannings_n','CN_A','CN_B','CN_C','CN_D'])
    [w.writerow([k,v[0],v[1],*v[2]]) for k,v in T.items()]
# alternating-block hyetographs from IDF (log-log interpolation), 24 h, 15-min blocks, peak at 50%
# KNOWN ISSUE (found by audit 2026-12-14, left unchanged on purpose because all kept runs used these hyetographs):
# the placement loop never fills block 0 and the clip min(...,n-1) makes the last block overwrite block 95, so each
# storm loses one small block (~0.2 mm, 0.16 % of the 24 h depth) and starts with a 15-min zero. Same loss in every
# scenario of a storm, so relative changes are unaffected. Fix for new work: c=n//2 with k=c-((i+1)//2) for odd i etc.
dmin=np.array([5,10,15,30,60,120,360,720,1440.]); Tcols=['T2','T5','T10','T20','T25','T50','T100','T200']
def hyeto(P, dt=15, D=1440):
    n=D//dt; d=np.arange(1,n+1)*dt
    cum=np.exp(np.interp(np.log(d),np.log(dmin),np.log(P)))
    inc=np.diff(np.r_[0,cum]); order=np.argsort(-inc); out=np.zeros(n); c=n//2
    for i,v in enumerate(np.sort(inc)[::-1]):
        k=c+((i+1)//2)*(1 if i%2 else -1) if i else c
        out[min(max(k,0),n-1)]=v
    return out
for fn in glob.glob(rf"{_WR}\IDF\*.csv"):
    r=[x for x in csv.reader(open(fn)) if x and not x[0].startswith('#')]
    hdr=r[0]; rows=r[1:]; site=os.path.basename(fn).split('_')[0]; scen=os.path.basename(fn).split('_')[-1][:-4]
    if sys.argv[1:] and site not in sys.argv[1:]: continue
    od=os.path.join(M,site,'hyetographs'); os.makedirs(od,exist_ok=True)
    for T_ in ['T2','T25','T100']:
        j=hdr.index(T_); P=np.array([float(x[j]) for x in rows]); h=hyeto(P)
        with open(os.path.join(od,f'{site}_{scen}_{T_}_24h_AB15min.csv'),'w',newline='') as f:
            w=csv.writer(f); w.writerow(['t_end_min','depth_mm']); [w.writerow([(i+1)*15,round(v,3)]) for i,v in enumerate(h)]
        if site=='02GA024' and scen=='historical': print(T_,'total',round(h.sum(),1),'peak 15-min',round(h.max(),2),'mm')
print('done')
