import sys, pickle, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"; T=S+"tree/"
sys.path.insert(0,T+"pipeline"); sys.path.insert(0,T+"pipeline/trade")
pd.set_option("display.width",330); pd.set_option("display.max_rows",600); pd.set_option("display.max_columns",60)
import checks as K
psd=K.psd_table(); pickle.dump(psd,open(S+"psd.pkl","wb"))
a=pd.read_pickle(S+"full.pkl")
EU=K.EU27
for g in ("wheat","palm-oil"):
    x=a[a.group==g].copy()
    x["oo"]=x.o.where(~x.o.isin(EU),"EU27"); x["dd"]=x.d.where(~x.d.isin(EU),"EU27")
    x=x[~((x.oo=="EU27")&(x.dd=="EU27"))]
    rows=[]
    for side,attr,col in (("exports","Exports","oo"),("imports","Imports","dd")):
        A=x.groupby([col,"year"])[["t","c"]].sum()/1e6
        for (c,y),v in A.iterrows():
            p0=psd.get((g,attr,y-1),{}).get(c); p1=psd.get((g,attr,y),{}).get(c)
            if p0 is None or p1 is None or max(p0,p1)<=0: continue
            rows.append((side,c,y,v.t,v.c,p0/1e3,p1/1e3))
    d=pd.DataFrame(rows,columns=["side","c","y","before","after","p0","p1"]); d["out"]=d.before-d.after; d["mid"]=(d.p0+d.p1)/2
    d["lo"]=d[["p0","p1"]].min(axis=1); d["hi"]=d[["p0","p1"]].max(axis=1)
    def dist(v,lo,hi): return np.where(v<lo,lo-v,np.where(v>hi,v-hi,0))
    d["eb"]=dist(d.before,d.lo,d.hi); d["ea"]=dist(d.after,d.lo,d.hi); d["mb"]=(d.before-d.mid).abs(); d["ma"]=(d.after-d.mid).abs()
    q=d[d.out>=0.1]
    print(g,"country-years with 0.1 Mt or more out:",len(q)); 
    print(q.groupby("side").apply(lambda z: pd.Series({"n":len(z),"closer to the mean":(z.ma<z.mb).sum(),"further":(z.ma>z.mb).sum(),"before":z.before.sum(),"after":z.after.sum(),"psd":z.mid.sum(),"err_before":z.mb.sum(),"err_after":z.ma.sum()})).round(1).to_string())
    h=q.groupby(["side","c"]).apply(lambda z: pd.Series({"n":len(z),"closer":(z.ma<z.mb).sum(),"before":z.before.sum(),"after":z.after.sum(),"psd":z.mid.sum(),"out":z.out.sum(),"b/psd":z.before.sum()/z.mid.sum(),"a/psd":z.after.sum()/z.mid.sum()})).round(2)
    print(h.sort_values("out",ascending=False).head(45).to_string())
    w=d.groupby(["side","y"])[["before","after","mid"]].sum(); w["b%"]=100*(w.before/w.mid-1); w["a%"]=100*(w.after/w.mid-1); print(w.round(1).to_string())
    d.to_pickle(S+f"psd_{g}.pkl")
