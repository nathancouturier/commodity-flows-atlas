import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250); pd.set_option("display.max_rows",200)
a=pd.read_pickle(S+"full.pkl"); a=a[(a.t>0)&(a.usd>0)].copy()
a["uv"]=1000*a.usd/a.t; a["uv1"]=1000*(a.usd-a.usd_out)/a.c
ref=a.groupby(["group","year"]).apply(lambda q: np.exp(np.average(np.log(q.uv),weights=q.t))).rename("ref"); med=a[a.t>=20000].groupby(["group","year"]).uv.median().rename("med")
a=a.join(med,on=["group","year"])
l=a[a.t_out>0].copy(); l["r0"]=l.uv/l.med; l["r1"]=l.uv1/l.med
bad=lambda r:(r>3)|(r<1/3)
print("rows",len(l),"beyond 3 before",bad(l.r0).sum(),"after",bad(l.r1).sum(),"new",(bad(l.r1)&~bad(l.r0)).sum(),"gone",(bad(l.r0)&~bad(l.r1)).sum())
n=l[bad(l.r1)&~bad(l.r0)].sort_values("c",ascending=False); print("Mt",n.c.sum()/1e6); print(n[["year","group","o","d","t","c","uv","uv1","med","seller_codes","buyer_codes"]].head(18).round(1).to_string())
print("beyond 5 after and not before:"); b5=lambda r:(r>5)|(r<.2); m=l[b5(l.r1)&~b5(l.r0)].sort_values("c",ascending=False); print(len(m)); print(m[["year","group","o","d","t","c","uv","uv1","med"]].head(12).round(1).to_string())
# the value: is it doubled as the tonnage?
q=l[l.t>=50000]; print("rows of 50 kt or more: share of the tonnage left out, median",(q.t_out/q.t).median().round(3)," of the value",(q.usd_out/q.usd).median().round(3))
z=l[l.usd_out==0]; print("value left out 0:",len(z),"Mt",z.t_out.sum()/1e6,"uv ratio after/before median",(z.uv1/z.uv).median().round(2)); print(z.sort_values("t_out",ascending=False)[["year","group","o","d","t","t_out","uv","uv1","med"]].head(14).round(1).to_string())
