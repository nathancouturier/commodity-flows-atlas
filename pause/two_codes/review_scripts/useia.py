import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250); pd.set_option("display.max_rows",300)
m=pd.read_csv("/home/user/commodity-flows-atlas/pipeline/cache/metcoal_pairs.csv"); e=m[m.src=="eia-coal"].groupby(["d","year"]).tonnes.sum().rename("eia").reset_index()
l=pd.read_csv(S+"two_codes.csv"); l=l[(l.group=="coal")&(l.o=="USA")].merge(e,on=["d","year"]); l["c"]=l.t_file-l.t_out
l["ef"]=(l.t_file-l.eia).abs(); l["ec"]=(l.c-l.eia).abs(); l["rf"]=l.t_file/l.eia; l["rc"]=l.c/l.eia
print("US coal rows of the list with an EIA figure:",len(l),"closer",(l.ec<l.ef).sum(),"further",(l.ec>l.ef).sum(),"abs error",round(l.ef.sum()/1e6,1),"to",round(l.ec.sum()/1e6,1),"Mt; median ratio",round(l.rf.median(),3),"to",round(l.rc.median(),3),"; within 10%",(l.rf.sub(1).abs()<=.1).sum(),"to",(l.rc.sub(1).abs()<=.1).sum())
t=pd.read_pickle(S+"ct/all_tests.pkl"); t=t[(t.group=="coal")&(t.o=="USA")][["year","d","St","Bt","Sest","Best"]]
q=l.merge(t,on=["year","d"],how="left"); bad=q[(q.rc>1.25)|(q.rc<.8)].sort_values("c",ascending=False)
print("corrected still over 25% above or 20% below EIA:",len(bad)); print(bad[["year","d","t_file","c","eia","rf","rc","St","Bt","Sest"]].round(2).to_string(index=False))
z=q[q.Sest.fillna(0)>0]; print("rows where the US weight is estimated by UN Comtrade:",len(z),"median US declared over EIA",round((z.St/z.eia).median(),2),"; US weight its own:",q[(q.St>0)&~(q.Sest.fillna(0)>0)].shape[0],"median",round((q[(q.St>0)&~(q.Sest.fillna(0)>0)].St/q[(q.St>0)&~(q.Sest.fillna(0)>0)].eia).median(),2))
print("further than the file:"); print(l[l.ec>l.ef][["year","d","t_file","c","eia"]].round(0).to_string(index=False))
