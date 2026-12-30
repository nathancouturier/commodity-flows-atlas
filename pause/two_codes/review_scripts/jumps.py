import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_rows",600); pd.set_option("display.max_columns",60); pd.set_option("display.max_colwidth",50)
a=pd.read_pickle(S+"full.pkl"); a=a[a.t>0]
k=["group","o","d"]
b=a[k+["year","t","c","t_out","usd","usd_out","seller_codes","buyer_codes","flag"]].copy()
n=b.copy(); n["year"]-=1
m=b.merge(n,on=k+["year"],suffixes=("","_n"))
m=m[(m.t_out>0)|(m.t_out_n>0)]
m["df"]=np.log(m.t_n/m.t); m["dc"]=np.log(m.c_n/m.c)
print("pair-year steps with a correction on either side:",len(m))
print("mean absolute yearly change (log): file",m.df.abs().mean().round(3),"corrected",m.dc.abs().mean().round(3))
sw=m[(m.t_out>0)!=(m.t_out_n>0)]
st=m[(m.t_out>0)&(m.t_out_n>0)]
print("steps where the correction starts or stops:",len(sw)," both corrected:",len(st))
print("  mean abs change when it starts or stops: file",sw.df.abs().mean().round(3),"corrected",sw.dc.abs().mean().round(3)," smoother:",(sw.dc.abs()<sw.df.abs()).sum(),"rougher:",(sw.dc.abs()>sw.df.abs()).sum())
print("  tonnage weighted: file",np.average(sw.df.abs(),weights=sw.t).round(3),"corrected",np.average(sw.dc.abs(),weights=sw.t).round(3))
print("  both: file",st.df.abs().mean().round(3),"corrected",st.dc.abs().mean().round(3),"weighted",np.average(st.df.abs(),weights=st.t).round(3),np.average(st.dc.abs(),weights=st.t).round(3))
print(sw.groupby("group").apply(lambda x: pd.Series({"n":len(x),"file":x.df.abs().mean(),"corr":x.dc.abs().mean(),"smoother":(x.dc.abs()<x.df.abs()).mean()})).round(3))
# jumps created: file moves by less than 15%, corrected by more than 35%
j=m[(m.df.abs()<np.log(1.15))&(m.dc.abs()>np.log(1.35))].copy()
j["big"]=j[["t","t_n"]].max(axis=1)
print("jumps created (file under 15%, corrected over 35%):",len(j)," with 1 Mt or more:",(j.big>=1e6).sum()," Mt:",j.big.sum()/1e6)
r=m[(m.dc.abs()<np.log(1.15))&(m.df.abs()>np.log(1.35))]
print("jumps removed (corrected under 15%, file over 35%):",len(r)," with 1 Mt or more:",(r[["t","t_n"]].max(axis=1)>=1e6).sum(),"Mt",r[["t","t_n"]].max(axis=1).sum()/1e6)
print(j.sort_values("big",ascending=False)[k+["year","t","t_n","t_out","t_out_n","c","c_n","seller_codes","buyer_codes","seller_codes_n","buyer_codes_n","flag","flag_n"]].head(70).round(0).to_string())
j.to_pickle(S+"jumps.pkl")
