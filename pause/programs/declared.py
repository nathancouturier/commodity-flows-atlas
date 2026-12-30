"""The totals that the countries themselves declare to UN Comtrade for 2024 (partner World), beside the atlas before and after the rule."""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np, years as Y, pairs_all as P
pd.set_option("display.width", 250, "display.max_rows", 300, "display.max_columns", 60)
c = pd.read_pickle(lib.W+"/codes_2024.pkl")
d = pd.concat([pd.read_pickle(lib.W+"/A_all.pkl"), Y.load(["codesB_all.csv.gz"]), c[c["group"].isin(["ferrous-scrap","dri","palm-oil"])]])
d["c"] = d["code"].replace(P.HS92); d["group"] = d["c"].map(P.GRP); d = d[d["group"].notna()].copy(); d["y"] = d["y"].astype(int)
print("rows with partner World:", int((d["par"]=="W00").sum()))
w = d[d["par"]=="W00"].groupby(["y","group","flow","rep"])[["kg","usd","usd_n"]].sum(); s = d[(d["par"]!="W00")&(d["par"]!=d["rep"])].groupby(["y","group","flow","rep"])[["kg","usd","usd_n"]].sum()
s["kt"] = s["kg"]/1e6; w["kt"] = w["kg"]/1e6
q = pd.read_pickle(lib.W+"/final.pkl"); h = lib.held().rename(columns={"year":"y"})
rows = []
for flow,col in (("X","o"),("M","d")):
    a = h[h["group"].isin(set(P.GRP.values()))].groupby(["y","group",col])["t"].sum()/1e3; cut = q.groupby(level=["y","group",col])["out"].sum()
    t = pd.DataFrame({"atlas":a}).join(cut.rename("out")).fillna(0.0); t.index.names = ["y","group","rep"]; t["after"] = t["atlas"]-t["out"]; t["flow"] = flow
    t = t.reset_index().merge(s.reset_index()[["y","group","flow","rep","kt","usd","usd_n"]], on=["y","group","flow","rep"], how="inner"); rows.append(t)
t = pd.concat(rows); t = t[(t["usd_n"]<=0.05*t["usd"]) & (t["kt"]>0)]
z = t[(t["y"]==2024)&(t["out"]>=0.02*t["atlas"])&(t["out"]>=30)].sort_values("out",ascending=False)
print(z[["group","flow","rep","atlas","after","kt"]].rename(columns={"kt":"declared by the country itself"}).head(45).round(0).to_string(index=False))
e = t[(t["out"]>=0.02*t["atlas"])&(t["out"]>=30)]
print("country-years with 30 kt and 2% or more taken out:", len(e), "; closer to the country's own total:", int(((e["after"]-e["kt"]).abs()<(e["atlas"]-e["kt"]).abs()).sum()), "; gaps in Mt before and after:", round((e["atlas"]-e["kt"]).abs().sum()/1e3), round((e["after"]-e["kt"]).abs().sum()/1e3))
print("median of atlas over the own total, before and after:", round((e["atlas"]/e["kt"]).median(),3), round((e["after"]/e["kt"]).median(),3))
g = e.groupby("group"); print(pd.DataFrame({"n":g.size(),"closer":g.apply(lambda v:int(((v["after"]-v["kt"]).abs()<(v["atlas"]-v["kt"]).abs()).sum()),include_groups=False),"before":g.apply(lambda v:(v["atlas"]/v["kt"]).median(),include_groups=False).round(3),"after":g.apply(lambda v:(v["after"]/v["kt"]).median(),include_groups=False).round(3)}).to_string())
x = h[(h["y"]==2024)&(h["group"]=="phosphate-rock")].groupby("o")["t"].sum().sort_values(ascending=False)/1e6; print("phosphate rock exporters 2024, the atlas:", x.head(4).round(2).to_dict())
