"""How much the declarations of a year moved since the CEPII version of the atlas (V202601): pairs that one side alone declares, where the customs file should equal that declaration."""
import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
raw=pd.read_csv("/home/user/commodity-flows-atlas/pipeline/cache/baci_flows.csv.gz"); raw["o"]=raw.o.replace("S19","TWN"); raw["d"]=raw.d.replace("S19","TWN")
G=["coal","wheat","phosphate-rock","sulphur","ferrous-scrap","dri","palm-oil"]
raw=raw[raw.group.isin(G)]
print("year | pairs of one declaration, 1 kt+ | equal within 0.5% | over 5% apart | Mt in the file, Mt over 5% apart || list rows: corrected within 0.5% of a declaration")
for y in (2002,2008,2011,2013,2014,2015,2017,2018,2019,2020,2021,2022,2023,2024):
    t=pd.read_pickle(S+f"ct/table_{y}.pkl"); r=raw[raw.year==y].groupby(["group","o","d"]).t.sum().reset_index()
    x=r.merge(t,on=["group","o","d"],how="inner")
    one=x[((x.St>0)&~(x.Bt>0)&x.Bu.isna())|((x.Bt>0)&~(x.St>0)&x.Su.isna())].copy()
    one["decl"]=one.St.fillna(0).where(one.St>0,one.Bt); one=one[(one.t>=1000)&(one.decl>=1000)]
    q=(one.t/one.decl-1).abs()
    l=pd.read_pickle(S+f"ct/test_{y}.pkl"); near=np.minimum((l["corr"]/l.lo-1).abs(),(l["corr"]/l.hi-1).abs())<=.005
    print(y,len(one),round((q<=.005).mean(),3),round((q>.05).mean(),3),round(one.t.sum()/1e6,1),round(one.t[q>.05].sum()/1e6,1),"||",len(l),round(near.mean(),3))
