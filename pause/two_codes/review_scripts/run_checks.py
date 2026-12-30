"""Run the branch's checks and caveats on the frame as today and on the frame with the list applied after the rules; write both to pickles."""
import sys, pickle, time, json, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"; T=S+"tree/"
sys.path.insert(0,T+"pipeline"); sys.path.insert(0,T+"pipeline/trade")
import clean as C, checks as K, caveats as CV
t0=time.time()
raw=pd.read_csv(T+"pipeline/cache/baci_flows.csv.gz")
df=C.clean(raw)
print("cleaned",len(df),round(time.time()-t0),"s",flush=True)
l=pd.read_csv(S+"two_codes.csv")
a=df.merge(l[["year","group","o","d","t_out","usd_out"]],on=["year","group","o","d"],how="left")
a.index=df.index
aft=df.copy(); aft["t"]=df["t"]-a["t_out"].fillna(0).values; aft["usd"]=df["usd"]-a["usd_out"].fillna(0).values
print("rows changed",int((aft.t!=df.t).sum()), "Mt", (df.t-aft.t).sum()/1e6)
res={}
for nm,x in (("before",df),("after",aft)):
    cf=C.customs_frame(x)
    f=K.run(cf,2024)
    cv=CV.build(x,f,2024)
    res[nm]=(f,cv)
    print(nm,"findings",len(f),"caveats",len(cv),round(time.time()-t0),"s",flush=True)
pickle.dump(res,open(S+"checks_two.pkl","wb"))
