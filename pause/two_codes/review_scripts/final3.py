import pandas as pd, numpy as np, json
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",260); pd.set_option("display.max_rows",300); pd.set_option("display.max_columns",40)
x=pd.read_pickle(S+"ct/all_tests2.pkl"); x["c"]=x.t_file-x.t_out
near=lambda a,b,p:((a-b).abs()<=p*b)
one=near(x.c,x.St,.001)|near(x.c,x.Bt,.001); out=near(x.t_out,x.St,.001)|near(x.t_out,x.Bt,.001)
print("rows",len(x),"corrected equals one declaration within 0.1%:",one.sum(),"tonnage left out equals one declaration within 0.1%:",out.sum())
# unit value: corrected unit value outside both sides' own unit values by over 25%
x["ub"]=1000*x.Bu/x.Bt; x["us"]=1000*x.Su/x.St; x["uc"]=1000*(x.usd_file-x.usd_out)/x.c; x["uf"]=1000*x.usd_file/x.t_file
lo=x[["us","ub"]].min(axis=1); hi=x[["us","ub"]].max(axis=1); m=(x.Su>0)&(x.Bu>0)
a=m&((x.uc<.8*lo)|(x.uc>1.25*hi)); f=m&((x.uf<.8*lo)|(x.uf>1.25*hi))
print("rows with both values:",m.sum()," unit value outside both sides' own by more than 25%: file",f.sum(),"corrected",a.sum(),"Mt corrected",round(x[a].c.sum()/1e6,2))
print(x[a].sort_values("c",ascending=False)[["year","group","o","d","t_file","c","us","ub","uf","uc"]].head(12).round(0).to_string(index=False))
# switch: pairs with a second code in every read year though the list has only some of them -> value of the threshold
y=pd.read_pickle(S+"jumps.pkl"); print(type(y), (list(y.columns) if hasattr(y,"columns") else ""), len(y))
