import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250); pd.set_option("display.max_rows",400)
a=pd.read_pickle(S+"full.pkl"); y=a[a.year==2024]
g=y.groupby("group").agg(usd=("usd","sum"),out=("usd_out","sum"),t=("t","sum"),t_out=("t_out","sum"))
print((g.assign(share=100*g.out/g.usd,tshare=100*g.t_out/g.t,usd=g.usd/1e6,out=g.out/1e6,t=g.t/1e6,t_out=g.t_out/1e6)).round(2).to_string())
l=y[y.t_out>0]
z=l.assign(uv0=1000*l.usd/l.t,uv1=1000*(l.usd-l.usd_out)/l.c)
print("rows of 2024 with no value left out:",(l.usd_out==0).sum(),"tonnes out",l.t_out[l.usd_out==0].sum()/1e6)
c=pd.concat([y[y.t_out>0].groupby("o").agg(x_out=("t_out","sum"),x_usd=("usd_out","sum")),y[y.t_out>0].groupby("d").agg(m_out=("t_out","sum"),m_usd=("usd_out","sum"))],axis=1).fillna(0)
c["usd"]=(c.x_usd+c.m_usd)/1e3; print(c.sort_values("usd",ascending=False).head(15).round(0).to_string())
h=pd.read_csv("/home/user/commodity-flows-atlas/pipeline/cache/hs4_exports.csv.gz",dtype={"hs4":str}); print(h.columns.tolist(), h.year.unique() if "year" in h else "")
hi=pd.read_csv("/home/user/commodity-flows-atlas/pipeline/cache/hs4_imports.csv.gz",dtype={"hs4":str}); print(hi.columns.tolist())
k=[x for x in h.columns if x in("o","c","iso","exporter")]; print(h[h.hs4.isin(["2701","2702"])&(h[k[0]]=="PHL")].to_string() if k else h.head())
k=[x for x in hi.columns if x in("d","c","iso","importer")]; print(hi[hi.hs4.isin(["2701","2702"])&(hi[k[0]].isin(["CHN","IND","MAR"]))].to_string() if k else hi.head())
for o in ("PHL",): print("PHL coal exports 2024 in the group: M USD",y[(y.group=="coal")&(y.o==o)].usd.sum()/1e3,"corrected",(y.usd-y.usd_out)[(y.group=="coal")&(y.o==o)].sum()/1e3)
