import csv, sys, os, json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=list(csv.DictReader(open(sys.argv[1]))); base=[r for r in R if r['scenario']=='base'][0]
C={'LC':('#2a78b5','Land cover only (wetland to cropland)'),'storage':('#d9822b','Storage only (depressions filled)'),'combined':('#3a9a5b','Combined')}
SJ = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[1])))), 'site.json')))
IM = SJ.get('in_model_pct', {}).get('rand', {}); X = lambda p: int(IM.get(str(p), p))  # nominal -> actual % removed inside the model
M=[('d_peak_m3s_pct','Peak flow at outlet'),('d_runoff_mm_pct','Runoff volume'),('d_flooded_km2_d03_pct','Area flooded > 0.3 m')]
fig,ax=plt.subplots(1,3,figsize=(13,4.2),sharey=True)
for a,(k,t) in zip(ax,M):
    for s,(c,lab) in C.items():
        rr=[base]+[r for r in R if r['scenario']==s]; a.plot([X(r['wetland_loss_pct']) for r in rr],[float(r[k]) for r in rr],'o-',color=c,lw=2,label=lab)
    a.axhline(0,color='#999',lw=0.8); a.set_title(t); a.set_xlabel('Wetland area removed inside the model (%)'); a.set_xticks([0,25,50,75,100]); a.grid(alpha=0.3)
    for sp in ('top','right'): a.spines[sp].set_visible(False)
ax[0].set_ylabel('Change from baseline (%)'); ax[0].legend(frameon=False,fontsize=9)
SJ = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[1])))), 'site.json')))
fig.suptitle(f"{SJ['title']} ({SJ['station']})"+f', historical {base["storm"]} 24 h storm: response to wetland loss',fontsize=12)
fig.tight_layout(); fig.savefig(sys.argv[2],dpi=150)
