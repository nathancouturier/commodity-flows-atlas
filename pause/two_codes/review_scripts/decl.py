"""The declarations of a year from the answer on disk: a frame with one row a (group, o, d), S and B in tonnes, by code."""
import sys, json, os, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"; T=S+"tree/"
sys.path.insert(0,T+"pipeline"); sys.path.insert(0,T+"pipeline/trade")
import monthly_codes as MC
GROUP={**{c:"coal" for c in ("270111","270112","270119","270210","270220")},**{c:"wheat" for c in ("100110","100190","100111","100119","100191","100199")},
       **{c:"phosphate-rock" for c in ("251010","251020")},**{c:"sulphur" for c in ("250310","250390","250300","280200")},
       **{c:"ferrous-scrap" for c in ("720410","720421","720429","720430","720441","720449","720450")},**{c:"dri" for c in ("720310","720390")},**{c:"palm-oil" for c in ("151110","151190")}}
H92={"100111":"100110","100119":"100110","100191":"100190","100199":"100190","250300":"250310"}
def names():
    n={k:("TWN" if iso=="S19" else iso) for k,(iso,_) in MC.partner_numeric().items()}
    return n
def load(year):
    d=json.load(open(S+f"ct/codes_{year}.json"))["data"]
    iso=names()
    f=pd.DataFrame(d)
    f["cmd"]=f.cmdCode.astype(str)
    f=f[(f.partnerCode!=0)&f.cmd.isin(GROUP)&(f.partner2Code==0)&(f.motCode==0)&(f.customsCode=="C00")].copy()
    f["r"]=f.reporterCode.map(iso); f["p"]=f.partnerCode.map(iso)
    f=f[f.r.notna()&f.p.notna()&(f.r!=f.p)]
    f["group"]=f.cmd.map(GROUP); f["k"]=f.cmd.map(lambda c:H92.get(c,c))
    w=pd.to_numeric(f.netWgt,errors="coerce").fillna(0); q=pd.to_numeric(f.qty,errors="coerce").fillna(0).where(f.qtyUnitCode==8,0); a=pd.to_numeric(f.altQty,errors="coerce").fillna(0).where(f.altQtyUnitCode==8,0)
    f["w0"]=w/1000; f["t"]=w.where(w>0,q.where(q>0,a))/1000; f["usd"]=f.primaryValue.fillna(0)/1000
    f["est"]=f.isNetWgtEstimated.fillna(False).astype(bool)
    f["o"]=np.where(f.flowCode=="X",f.r,f.p); f["dd"]=np.where(f.flowCode=="X",f.p,f.r)
    f["side"]=np.where(f.flowCode=="X","S","B")
    f=f.rename(columns={"dd":"d"})
    return f[["side","group","o","d","k","t","usd","est","classificationCode"]]
def table(year):
    f=load(year)
    g=f.groupby(["group","o","d","side"])
    a=g.agg(t=("t","sum"),usd=("usd","sum")).unstack("side")
    nt=f[f.t<=0].groupby(["group","o","d","side"]).usd.sum().unstack("side")   # value of the rows without a weight
    e=f[f.est].groupby(["group","o","d","side"]).t.sum().unstack("side")
    out=pd.DataFrame({"St":a["t"].get("S"),"Bt":a["t"].get("B"),"Su":a["usd"].get("S"),"Bu":a["usd"].get("B")})
    out["Snw"]=nt.get("S"); out["Bnw"]=nt.get("B"); out["Sest"]=e.get("S"); out["Best"]=e.get("B")
    codes=f[f.t>0].sort_values("t",ascending=False).groupby(["group","o","d","side"]).apply(lambda x: dict(x.groupby("k").t.sum().sort_values(ascending=False).round(0))).unstack("side")
    out["Sk"]=codes.get("S"); out["Bk"]=codes.get("B")
    cu=f.groupby(["group","o","d","side"]).apply(lambda x: dict(x.groupby("k").usd.sum().sort_values(ascending=False).round(0))).unstack("side")
    out["Sku"]=cu.get("S"); out["Bku"]=cu.get("B")
    rep={"S":set(f[f.side=="S"].o),"B":set(f[f.side=="B"].d)}
    out.attrs={"S":sorted(rep["S"]),"B":sorted(rep["B"])}
    return out.reset_index(), rep
if __name__=="__main__":
    for y in sys.argv[1:]:
        t,rep=table(int(y)); t.attrs={}; t.to_pickle(S+f"ct/table_{y}.pkl"); json.dump({k:sorted(v) for k,v in rep.items()},open(S+f"ct/rep_{y}.json","w"))
        print(y,len(t),"pairs-groups; sellers",len(rep["S"]),"buyers",len(rep["B"]))
