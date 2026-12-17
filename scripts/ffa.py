import os as _os; _WR = _os.environ.get("WETLAND_ROOT") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root (models/, hydro/, IDF/, ...; see README)
import csv, numpy as np, math, sys
S=sys.argv[1] if len(sys.argv)>1 else '02GA024'
rows=[r for r in csv.DictReader(open(rf"{_WR}\hydat\{S}_annual_peaks.csv",encoding='utf-8')) if r['DATA_TYPE_EN']=='Discharge' and r['PEAK_CODE_EN']=='Maximum']
q=np.array(sorted(float(r['PEAK']) for r in rows)); yrs=sorted(r['DATE'][:4] for r in rows)
print(S,'n',len(q),yrs[0],'-',yrs[-1],'max',q.max(),'median',np.median(q))
n=len(q); x=np.sort(q)
b0=x.mean(); b1=sum((i)/(n-1)*x[i] for i in range(n))/n; b2=sum(i*(i-1)/((n-1)*(n-2))*x[i] for i in range(n))/n
l1=b0; l2=2*b1-b0; l3=6*b2-6*b1+b0; t3=l3/l2
c=2/(3+t3)-math.log(2)/math.log(3); k=7.8590*c+2.9554*c*c
a=l2*k/((1-2**(-k))*math.gamma(1+k)); u=l1-a*(1-math.gamma(1+k))/k
G=lambda T: u+a/k*(1-(-math.log(1-1/T))**k)
# LP3 (method of moments on logs)
y=np.log10(x); m,s=y.mean(),y.std(ddof=1); g=n*((y-m)**3).sum()/((n-1)*(n-2)*s**3)
from statistics import NormalDist
def KT(T,g):
    z=NormalDist().inv_cdf(1-1/T); kk=g/6
    return z+(z*z-1)*kk+(z**3-6*z)*kk*kk/3-(z*z-1)*kk**3+z*kk**4+kk**5/3
for T in [2,10,25,100]: print(f"T{T}: GEV {G(T):6.1f}  LP3 {10**(m+KT(T,g)*s):6.1f} m3/s")
