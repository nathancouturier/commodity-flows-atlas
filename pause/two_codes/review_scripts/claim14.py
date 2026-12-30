"""Is it one cargo? Test of the claim: do the two declarations agree in the list's pairs as they do in pairs with the same code on both sides, and much more than two unrelated cargoes would?"""
import os, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250)
rng=np.random.default_rng(1)
Y=[2002,2008,2011,2013,2014,2015,2017,2018,2019,2020,2021,2022,2023,2024]
L=[];C=[]
for y in Y:
    x=pd.read_pickle(S+f"ct/test_{y}.pkl"); x["year"]=y; L.append(x)
    t=pd.read_pickle(S+f"ct/table_{y}.pkl"); t=t[(t.St>=1000)&(t.Bt>=1000)].copy(); t["year"]=y
    main=lambda k: max(k,key=k.get) if isinstance(k,dict) and k else None
    t["ms"]=t.Sk.map(main); t["mb"]=t.Bk.map(main)
    key=set(zip(x.group,x.o,x.d)); t["inl"]=[k in key for k in zip(t.group,t.o,t.d)]
    C.append(t[(t.ms==t.mb)&~t.inl])
L=pd.concat(L); C=pd.concat(C)
L["va"]=L[["Su","Bu"]].min(axis=1)/L[["Su","Bu"]].max(axis=1); C["agree"]=C[["St","Bt"]].min(axis=1)/C[["St","Bt"]].max(axis=1); C["va"]=C[["Su","Bu"]].min(axis=1)/C[["Su","Bu"]].max(axis=1)
def s(d,w): 
    a=d.agree; ww=d[w]
    return pd.Series({"rows":len(d),"median":a.median(),"within 5%":(a>=.95).mean(),"within 20%":(a>=.8).mean(),"over 2x apart":(a<.5).mean(),"weighted within 20%":ww[a>=.8].sum()/ww.sum(),"weighted over 2x":ww[a<.5].sum()/ww.sum(),"value median":d.va.median(),"value within 20%":(d.va>=.8).mean()})
C["w"]=C[["St","Bt"]].max(axis=1)
print("LIST rows with 1 kt+ on both sides"); l=L[(L.St>=1000)&(L.Bt>=1000)]
r=pd.DataFrame({"list, all":s(l,"t_out"),"same main code, all":s(C,"w")})
for g in sorted(l.group.unique()): r["list "+g]=s(l[l.group==g],"t_out"); r["same "+g]=s(C[C.group==g],"w")
print(r.T.round(3).to_string())
# control: shuffle the buyers' declarations inside a group and a year
z=[]
for i in range(20):
    q=l.copy(); q["Bs"]=q.groupby(["group","year"]).Bt.transform(lambda v: rng.permutation(v.values)); a=q[["St","Bs"]].min(axis=1)/q[["St","Bs"]].max(axis=1); z.append(((a>=.95).mean(),(a>=.8).mean(),(a<.5).mean(),q.t_out[a>=.8].sum()/q.t_out.sum()))
print("shuffled buyers: within 5%, within 20%, over 2x apart, weighted within 20%:",np.mean(z,axis=0).round(3))
print("rows tested",len(L),"tonnes out Mt",L.t_out.sum()/1e6,"weighted agree>=.8",L.t_out[L.agree>=.8].sum()/1e6,"<.5",L.t_out[L.agree<.5].sum()/1e6)
o=L[(L.r_lo<-0.05)|(L.r_hi>0.05)]; print("rows outside by over 5%:",len(o)); print(o[["year","group","o","d","t_file","t_out","corr","St","Bt","r_lo","r_hi"]].round(3).to_string())
print(L.groupby("year").agg(rows=("t_out","size"),file=("t_file","sum"),out=("t_out","sum"),corr=("corr","sum"),S=("St","sum"),B=("Bt","sum")).assign(mean=lambda q:(q.S+q.B)/2).div({"rows":1,"file":1e6,"out":1e6,"corr":1e6,"S":1e6,"B":1e6,"mean":1e6}).round(1).to_string())
L.to_pickle(S+"ct/all_tests.pkl")
