import sys, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_rows",600); pd.set_option("display.max_columns",60); pd.set_option("display.max_colwidth",80)
y=int(sys.argv[1])
d=pd.read_pickle(S+f"ct/table_{y}.pkl"); a=pd.read_pickle(S+"full.pkl"); a=a[a.year==y]
x=a.merge(d,on=["group","o","d"],how="left")
x["hi"]=x[["St","Bt"]].max(axis=1); x["both"]=(x.St>0)&(x.Bt>0); x["inlist"]=x.t_out>0
print("pairs",len(x),"both",x.both.sum(),"only seller",((x.St>0)&~(x.Bt>0)).sum(),"only buyer",((x.Bt>0)&~(x.St>0)).sum(),"neither",(~(x.St>0)&~(x.Bt>0)).sum())
b=x[x.both].copy(); b["ex"]=b.t-b.hi
m=b[(b.ex>=1000)&(b.ex>=0.05*b.hi)]
print("above the larger by 5% and 1 kt:",len(m)," in the list:",m.inlist.sum()," not:",(~m.inlist).sum())
n=m[~m.inlist].sort_values("ex",ascending=False)
print("excess not corrected Mt:", n.ex.sum()/1e6, " by group:", (n.groupby("group").ex.agg(["size","sum"])).assign(sum=lambda q:q["sum"]/1e6).round(2).to_string())
print(n[["group","o","d","t","flag","ex","St","Bt","Sest","Best","Sk","Bk"]].head(45).round(0).to_string())
x.to_pickle(S+f"ct/all_{y}.pkl")
