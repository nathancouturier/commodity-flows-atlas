"""Can the list be made again by a rule from the declarations by code and the file? R1: only the declarations by code and the group's row of the file."""
import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250); pd.set_option("display.max_rows",100); pd.set_option("display.max_colwidth",60)
L=pd.read_pickle(S+"ct/all_tests.pkl")
def r1(r):
    s=r.Sk if isinstance(r.Sk,dict) else {}; b=r.Bk if isinstance(r.Bk,dict) else {}
    ks=set(s)|set(b)
    es=sum(max(s.get(k,0)-b.get(k,0),0) for k in ks); eb=sum(max(b.get(k,0)-s.get(k,0),0) for k in ks)
    out=min(es,eb); return max(0,min(out,r.t_file-r.lo))
def r2(r):  # the file above the larger declaration: simply keep the larger
    return max(0,r.t_file-r.hi)
L["r1"]=[r1(r) for r in L.itertuples()]; L["r2"]=[r2(r) for r in L.itertuples()]
for n in ("r1","r2"):
    q=(L[n]-L.t_out).abs()/(L.t_file-L.t_out)
    print(n,"corrected tonnage within 1%:",(q<=.01).mean().round(3)," within 5%:",(q<=.05).mean().round(3)," Mt out",round(L[n].sum()/1e6,1),"against",round(L.t_out.sum()/1e6,1), "sum of abs differences Mt",round((L[n]-L.t_out).abs().sum()/1e6,1))
w=L.assign(d=(L.r1-L.t_out)).sort_values("d",key=abs,ascending=False).head(12)
print(w[["year","group","o","d","t_file","t_out","r1","St","Bt","Sk","Bk"]].round(0).to_string())
# how many codes does the pair have on each side, and do the sides share a code?
def shares(r):
    s=r.Sk if isinstance(r.Sk,dict) else {}; b=r.Bk if isinstance(r.Bk,dict) else {}
    return sum(min(s.get(k,0),b.get(k,0)) for k in set(s)|set(b))/max(1,min(sum(s.values()),sum(b.values())))
L["common"]=[shares(r) for r in L.itertuples()]
print("share of the smaller declaration that both sides put under the same code: rows with none (<1%):",(L.common<.01).mean().round(3),"under a half:",(L.common<.5).mean().round(3),"tonnes out where under 1%:",round(L.t_out[L.common<.01].sum()/1e6,1), "under a half",round(L.t_out[L.common<.5].sum()/1e6,1))
print("top code pairs by tonnes out:"); L["mainS"]=L.seller_codes.astype(str).str.split("+").str[0]; L["mainB"]=L.buyer_codes.astype(str).str.split("+").str[0]
print((L.groupby(["group","mainS","mainB"]).t_out.agg(["size","sum"]).sort_values("sum",ascending=False).head(22).assign(Mt=lambda q:(q["sum"]/1e6).round(1))[["size","Mt"]]).to_string())
L.to_pickle(S+"ct/all_tests2.pkl")
