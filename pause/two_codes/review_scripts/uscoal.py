import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250); pd.set_option("display.max_rows",400)
m=pd.read_csv("/home/user/commodity-flows-atlas/pipeline/cache/metcoal_pairs.csv")
print(m.src.unique(), m.tonnes.describe())
a=pd.read_pickle(S+"full.pkl"); a=a[a.group=="coal"]
e=m[m.src=="eia-coal"].groupby(["o","d","year"]).tonnes.sum().rename("eia").reset_index()
x=a[a.o=="USA"].merge(e,on=["o","d","year"],how="inner")
l=x[x.t_out>0].copy()
l["eb"]=(l.t-l.eia).abs(); l["ea"]=(l.c-l.eia).abs()
print("USA coal rows of the list 2010 to 2024 with an EIA figure:",len(l),"closer after:",(l.ea<l.eb).sum(),"further:",(l.ea>l.eb).sum())
print("Mt file",l.t.sum()/1e6,"corr",l.c.sum()/1e6,"EIA",l.eia.sum()/1e6,"abs err before",l.eb.sum()/1e6,"after",l.ea.sum()/1e6)
print("ratio median file/eia",(l.t/l.eia).median().round(3),"corr/eia",(l.c/l.eia).median().round(3))
print("within 10%: before",((l.t/l.eia-1).abs()<=.1).sum(),"after",((l.c/l.eia-1).abs()<=.1).sum())
w=l[l.ea>l.eb].sort_values("t_out",ascending=False)
print("further rows:"); print((w[["year","d","t","t_out","c","eia","seller_codes","buyer_codes"]]).head(25).round(0).to_string())
print("largest rows:"); print((l.sort_values("t_out",ascending=False)[["year","d","t","t_out","c","eia"]]).head(45).round(0).to_string())
# control: USA pairs not in the list
n=x[(x.t_out==0)&(x.eia>=50000)]; print("control, USA pairs not in the list:",len(n),"median file/eia",(n.t/n.eia).median().round(3),"within 10%",((n.t/n.eia-1).abs()<=.1).mean().round(3), "above EIA by 25%+:",((n.t/n.eia)>1.25).mean().round(3))
