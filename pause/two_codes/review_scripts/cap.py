"""Three figures on the rows of the list in the 14 years read: the file, the list (B), and a cap: the file, but never above the larger of the two declarations (C). Which one is nearest to sources that are not customs declarations of the pair?"""
import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250); pd.set_option("display.max_rows",300)
Y=[2002,2008,2011,2013,2014,2015,2017,2018,2019,2020,2021,2022,2023,2024]
a=pd.read_pickle(S+"full.pkl"); a=a[a.year.isin(Y)].copy()
L=pd.read_pickle(S+"ct/all_tests.pkl")[["year","group","o","d","St","Bt","Sest","Best"]]
a=a.merge(L,on=["year","group","o","d"],how="left"); hi=a[["St","Bt"]].max(axis=1)
a["cap"]=np.where(a.t_out>0,np.minimum(a.t,hi),a.t)
# C2: as C, but a declaration whose weight UN Comtrade estimated gives way to the other side's own when they are over 1.5 times apart
es=(a.Sest.fillna(0)>.5*a.St.fillna(0))&(a.St>0); eb=(a.Best.fillna(0)>.5*a.Bt.fillna(0))&(a.Bt>0); lo=a[["St","Bt"]].min(axis=1)
be=np.where(a.St>=a.Bt,es,eb).astype(bool); se=np.where(a.St>=a.Bt,eb,es).astype(bool)
own=np.where(be&~se&(hi>1.5*lo),lo,hi); a["cap2"]=np.where(a.t_out>0,np.minimum(a.t,own),a.t)
# C3: the mean of the two declarations
a["mean"]=np.where(a.t_out>0,np.minimum(a.t,(a.St+a.Bt)/2),a.t)
N=["t","c","cap","cap2","mean"]; nm={"t":"file","c":"list B","cap":"cap: larger declaration","cap2":"cap, own weight first","mean":"mean of the two"}
def report(title,q,ref):
    print("==",title,"cases",len(q)," reference Mt",round(q[ref].sum(),1))
    for n in N:
        e=(q[n]-q[ref]).abs(); r=q[n]/q[ref]; print(f"   {nm[n]:26s} sum {q[n].sum():8.1f}  abs error {e.sum():7.1f}  median ratio {r.median():.3f}  within 10% {(r.sub(1).abs()<=.1).mean():.2f}  nearer than the file {(e<(q.t-q[ref]).abs()-1e-9).mean():.2f}")
# 1 US coal by destination
m=pd.read_csv("/home/user/commodity-flows-atlas/pipeline/cache/metcoal_pairs.csv"); e=m[m.src=="eia-coal"].groupby(["d","year"]).tonnes.sum().rename("ref").reset_index()
q=a[(a.group=="coal")&(a.o=="USA")&(a.t_out>0)].merge(e,on=["d","year"]); 
for n in N+["ref"]: q[n]=q[n]/1e6
report("coal of the United States by destination, EIA",q,"ref")
# 2 EIA country totals of coal
z=pd.read_pickle(S+"eia_cmp2.pkl"); out=[]
for side,k in (("exports","o"),("imports","d")):
    g=a[a.group=="coal"].groupby([k,"year"])[N].sum()/1e6; g["out"]=g.t-g.c
    r=z[z.side==side].set_index(["c","y"]).eia; g["ref"]=[r.get(i,np.nan) for i in g.index]; g=g[(g.out>=.5)&(g.ref>0)]; g["side"]=side; out.append(g)
    report(f"coal {side} by country, EIA, 0.5 Mt or more out",g,"ref")
# 3 USDA wheat, EU as one
p=pd.read_pickle(S+"psd_wheat.pkl"); 
import sys; T=S+"tree/"; sys.path.insert(0,T+"pipeline"); sys.path.insert(0,T+"pipeline/trade")
import checks as K
x=a[a.group=="wheat"].copy(); x["oo"]=x.o.where(~x.o.isin(K.EU27),"EU27"); x["dd"]=x.d.where(~x.d.isin(K.EU27),"EU27"); x=x[~((x.oo=="EU27")&(x.dd=="EU27"))]
for side,k in (("imports","dd"),("exports","oo")):
    g=x.groupby([k,"year"])[N].sum()/1e6; g["out"]=g.t-g.c; r=p[p.side==side].set_index(["c","y"]).mid; g["ref"]=[r.get(i,np.nan) for i in g.index]; g=g[(g.out>=.1)&(g.ref>0)]
    report(f"wheat {side} by country, USDA, 0.1 Mt or more out",g,"ref")
print("Mt out over the 14 years:",{nm[n]:round((a.t-a[n]).sum()/1e6,1) for n in N[1:]})
# 4 the doubtful rows
for k in [(2020,"coal","RUS","NLD"),(2015,"coal","RUS","NLD"),(2011,"coal","AUS","IND"),(2015,"coal","USA","IND"),(2014,"coal","USA","JAM"),(2017,"coal","USA","BRA"),(2018,"coal","USA","BRA"),(2017,"coal","USA","ITA"),(2018,"coal","USA","POL"),(2024,"coal","AUS","IND"),(2024,"coal","COL","NLD"),(2024,"sulphur","SAU","MAR"),(2024,"phosphate-rock","MAR","IND")]:
    r=a[(a.year==k[0])&(a.group==k[1])&(a.o==k[2])&(a.d==k[3])].iloc[0]; print(k,"file %.2f list %.2f cap %.2f cap own %.2f | %.2f %.2f"%(r.t/1e6,r.c/1e6,r.cap/1e6,r.cap2/1e6,r.St/1e6,r.Bt/1e6))
a.to_pickle(S+"cap14.pkl")
