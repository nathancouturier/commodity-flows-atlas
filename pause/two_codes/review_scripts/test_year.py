import sys, json, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_rows",600); pd.set_option("display.max_columns",60); pd.set_option("display.max_colwidth",90)
y=int(sys.argv[1])
d=pd.read_pickle(S+f"ct/table_{y}.pkl"); l=pd.read_csv(S+"two_codes.csv"); l=l[l.year==y]
x=l.merge(d,on=["group","o","d"],how="left")
x["corr"]=x.t_file-x.t_out
print(y,"rows of the list",len(x),"both sides declare in tonnes",((x.St>0)&(x.Bt>0)).sum(),"one or both missing",(~((x.St>0)&(x.Bt>0))).sum())
x["lo"]=x[["St","Bt"]].min(axis=1); x["hi"]=x[["St","Bt"]].max(axis=1)
x["r_lo"]=x["corr"]/x.lo-1; x["r_hi"]=x["corr"]/x.hi-1
odd=x[(x.r_lo<-0.05)|(x.r_hi>0.05)]
print("corrected more than 5% below the smaller or above the larger:",len(odd), "t", odd["corr"].sum())
c=["group","o","d","t_file","t_out","corr","St","Bt","Sest","Best","r_lo","r_hi","Sk","Bk"]
print(odd.sort_values("corr",ascending=False)[c].round(3).to_string())
x["agree"]=x.lo/x.hi
print("agreement of the two declarations (smaller over larger), all rows:"); print(x.agree.describe(percentiles=[.1,.25,.5,.75,.9]).round(3).to_string())
for a,b in ((0,.25),(.25,.5),(.5,.8),(.8,1.01)):
    q=x[(x.agree>=a)&(x.agree<b)]; print(f"  {a}-{b}: rows {len(q)}, taken out {q.t_out.sum()/1e6:.2f} Mt")
print("tonnes: file",x.t_file.sum()/1e6,"out",x.t_out.sum()/1e6,"corr",x["corr"].sum()/1e6,"seller",x.St.sum()/1e6,"buyer",x.Bt.sum()/1e6, "mean of the two",(x.St+x.Bt).sum()/2e6)
print("corrected equals the larger within 1%:", (x.r_hi.abs()<0.01).sum(), " the smaller within 1%:", (x.r_lo.abs()<0.01).sum())
x.to_pickle(S+f"ct/test_{y}.pkl")
