import os, sys, csv, numpy as np, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from siteconf import load
from osgeo import ogr, gdal
gdal.UseExceptions()
C=load(sys.argv[1] if len(sys.argv)>1 else '02GA024'); S=C['station']; B=C['dir']; R=C['ras']; NAME=C['name']; os.makedirs(R, exist_ok=True)
CELL=30.0
ds=ogr.Open(B+r"\inputs\perimeter.shp"); lyr=ds.GetLayer(0); ft=lyr.GetNextFeature(); print('feat',ft); g=ft.GetGeometryRef().Clone()
if g.GetGeometryName()=='MULTIPOLYGON': g=max([g.GetGeometryRef(i).Clone() for i in range(g.GetGeometryCount())],key=lambda x:x.GetArea())
ring=g.GetGeometryRef(0); P=np.array(ring.GetPoints())[:,:2]
if np.allclose(P[0],P[-1]): P=P[:-1]
# densify perimeter to ~CELL spacing for terrain sampling / BC search
# terrain_2m_ext: a smoothed perimeter can lie outside the clipped terrain_2m (02GA041, 2026-12-09)
t=gdal.Open(B+r"\inputs\terrain_2m_ext.tif"); gt=t.GetGeoTransform(); Z=t.GetRasterBand(1).ReadAsArray(); nd=t.GetRasterBand(1).GetNoDataValue()
def z(x,y):
    c=int((x-gt[0])/gt[1]); r=int((y-gt[3])/gt[5])
    if 0<=r<Z.shape[0] and 0<=c<Z.shape[1]:
        v=Z[r,c]; return np.nan if v==nd else v
    return np.nan
# min-elevation inside 3x3 window (channel is narrow) — sample a 20 m buffer inward too
segs=np.r_[P,P[:1]]; L=np.r_[0,np.cumsum(np.hypot(*np.diff(segs,axis=0).T))]
s=np.arange(0,L[-1],5.0); X=np.interp(s,L,segs[:,0]); Y=np.interp(s,L,segs[:,1])
ze=np.array([z(x,y) for x,y in zip(X,Y)])
# use lowest perimeter-sample elevation within 15 m of each point (robust to bank)
i0=int(np.nanargmin(ze)); print('lowest perimeter pt',X[i0],Y[i0],ze[i0],'at s',s[i0],'of',L[-1])
# BC line: perimeter stretch +-250 m around the lowest point
half=250; idx=np.where(np.abs(((s-s[i0]+L[-1]/2)%L[-1])-L[-1]/2)<=half)[0]
order=np.argsort(((s[idx]-s[i0]+L[-1]/2)%L[-1]))
bc=np.c_[X[idx][order],Y[idx][order]][::10]
print('BC pts',len(bc),'z range',np.nanmin(ze[idx]),np.nanmax(ze[idx]))
# friction slope: terrain drop along steepest inward 1 km - use simple estimate from gauge-area thalweg: min z within 1 km ring minus outlet / 1000
xs,ys=X[i0],Y[i0]; r=int(1000/gt[1]); c0=int((xs-gt[0])/gt[1]); r0=int((ys-gt[3])/gt[5])
win=Z[max(r0-r,0):r0+r,max(c0-r,0):c0+r].astype(float); win[win==nd]=np.nan
print('window z p5',np.nanpercentile(win,5))
# 2D computation points: regular grid inside perimeter, CELL spacing, offset by half cell
minx,maxx,miny,maxy=g.GetEnvelope(); gx=np.arange(minx+CELL/2,maxx,CELL); gy=np.arange(maxy-CELL/2,miny,-CELL)
from osgeo import ogr as o
inner=g.Buffer(-CELL*0.5)
pts=[]
prep=inner
for y in gy:
    line=o.Geometry(o.wkbLineString); line.AddPoint_2D(minx-1,y); line.AddPoint_2D(maxx+1,y)
    ix=line.Intersection(prep)
    if ix is None or ix.IsEmpty(): continue
    parts=[ix] if ix.GetGeometryName()=='LINESTRING' else [ix.GetGeometryRef(k) for k in range(ix.GetGeometryCount())]
    for p in parts:
        a=p.GetPoint_2D(0)[0]; b=p.GetPoint_2D(p.GetPointCount()-1)[0]; a,b=min(a,b),max(a,b)
        for x in gx[(gx>=a)&(gx<=b)]: pts.append((x,y))
pts=np.array(pts); print('2D points',len(pts),'area km2',g.GetArea()/1e6)
f16=lambda v: f"{v:16.6f}"[:16] if len(f"{v:16.6f}")>16 else f"{v:16.6f}"
def f16(v):
    s_=repr(float(v))
    s_=f"{v:.{max(0,15-len(str(int(v))))}f}"[:16]
    return s_.rjust(16)
now=datetime.datetime.now().strftime('%d%b%Y %H:%M:%S')
nm=NAME.ljust(16)
G=[f"Geom Title={NAME} 2D {int(CELL)}m","Program Version=7.00",
   f"Viewing Rectangle= {minx} , {maxx} , {maxy} , {miny} ","",
   f"Storage Area={nm},,",f"Storage Area Surface Line= {len(P)} "]
G+= [f16(x)+f16(y)+" "*16 for x,y in P]
G+=["Storage Area Type= 1 ","Storage Area Area=","Storage Area Min Elev=","Storage Area Is2D=-1",
    f"Storage Area Point Generation Data=,,{int(CELL)},{int(CELL)}",f"Storage Area 2D Points= {len(pts)} "]
flat=[f16(v) for p in pts for v in p]
G+=["".join(flat[i:i+4]) for i in range(0,len(flat),4)]
G+=[f"Storage Area 2D PointsPerimeterTime={now}","Storage Area Mannings=0.06",
"2D Cell Volume Filter Tolerance=0.003","2D Cell Minimum Area Fraction=0.01","2D Face Profile Filter Tolerance=0.003",
"2D Face Area Elevation Profile Filter Tolerance=0.003","2D Face Area Elevation Conveyance Ratio=0.02","2D Face Area Laminar Depth=0.06","",
"BC Line Name=Outlet                          ",f"BC Line Storage Area={nm}",
f"BC Line Start Position= {bc[0,0]} , {bc[0,1]} ",f"BC Line Middle Position= {bc[len(bc)//2,0]} , {bc[len(bc)//2,1]} ",
f"BC Line End Position= {bc[-1,0]} , {bc[-1,1]} ",f"BC Line Arc= {len(bc)} "]
flat=[f16(v) for p in bc for v in p]; G+=["".join(flat[i:i+4]) for i in range(0,len(flat),4)]
G+=["BC Line Text Position= 1.79769313486232E+308 , 1.79769313486232E+308 ",
"LCMann Time=Dec/30/1899 00:00:00","LCMann Region Time=Dec/30/1899 00:00:00","LCMann Table=0","Chan Stop Cuts=-1 ","","","",
"Use User Specified Reach Order=0","GIS Ratio Cuts To Invert=-1","GIS Limit At Bridges=0","Composite Channel Slope=5"]
open(R+rf"\{NAME}.g01","w",newline="\r\n").write("\n".join(G)+"\n")
# unsteady flow: one file per storm (u01 = historical T100); 15-min increments in mm, plus 24 h of drainage
def ufile(n,title,csvf):
    h=[float(r['depth_mm']) for r in csv.DictReader(open(csvf))]+[0.0]*96
    U=[f"Flow Title={title}","Program Version=7.00","Use Restart= 0 ",
    f"Boundary Location=                ,                ,        ,        ,                ,{nm},                ,                                ",
    "Interval=15MIN",f"Precipitation Hydrograph= {len(h)} "]
    vals=[f"{v:8.3f}"[:8].rjust(8) for v in h]; U+=["".join(vals[i:i+10]) for i in range(0,len(vals),10)]
    U+=["DSS Path=","Use DSS=False","Use Fixed Start Time=True","Fixed Start Date/Time=01JAN2000,00:00","Is Critical Boundary=False","Critical Boundary Flow=",
    f"Boundary Location=                ,                ,        ,        ,                ,{nm},                ,Outlet                          ",
    "Friction Slope=0.005,0","Met Point Raster Parameters=,,,,","Precipitation Mode=Disable","Wind Mode=No Wind Forces","Air Density Mode=Specified"]
    open(R+rf"\{NAME}.u{n:02d}","w",newline="\r\n").write("\n".join(U)+"\n")
hy=B+r"\hyetographs"
storms=[('historical','T100'),('historical','T25'),('historical','T2'),('SSP2-4.5','T100')]
for k,(sc,T) in enumerate(storms,1): ufile(k,f"{sc} {T} 24h AB",hy+rf"\{S}_{sc}_{T}_24h_AB15min.csv")
print('wrote')
