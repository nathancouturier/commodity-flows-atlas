"""Every pair and year of the groups read by six digits: held, both declarations, and how far the two sides use the same codes (at the level of HS 1992, the one of CEPII BACI).
usage: pairs_all.py <name of the frame of declarations> <out name>"""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np
from lib import CM
HS92 = {"100111":"100110","100119":"100110","100191":"100190","100199":"100190"}
GRP = {"270111":"coal","270112":"coal","270119":"coal","270210":"coal","270220":"coal","2503":"sulphur","2802":"sulphur","100110":"wheat","100190":"wheat","251010":"phosphate-rock","251020":"phosphate-rock",
       "720310":"dri","720390":"dri","151110":"palm-oil","151190":"palm-oil", **{c:"ferrous-scrap" for c in ("720410","720421","720429","720430","720441","720449","720450")}}
def pairs(d):
    d = d[(d["par"]!="W00")&(d["rep"]!=d["par"])].copy()
    d["c"] = d["code"].replace(HS92); d["group"] = d["c"].map(GRP); d = d[d["group"].notna()]   # 270120 (briquettes) is not in the coal of the atlas
    d["o"] = d["rep"].where(d["flow"]=="X", d["par"]); d["d"] = d["par"].where(d["flow"]=="X", d["rep"])
    k = ["y","group","o","d"]
    g = d.groupby(["flow"]+k+["c"])[["kg","usd","usd_n","est_kg"]].sum().reset_index()
    p = g.pivot_table(index=k+["c"], columns="flow", values=["kg","usd","usd_n","est_kg"], aggfunc="sum").fillna(0.0)
    p.columns = [f"{'s' if f=='X' else 'b'}_{v}" for v,f in p.columns]
    p["same"] = p[["s_kg","b_kg"]].min(axis=1); p["sameusd"] = p[["s_usd","b_usd"]].min(axis=1)
    t = p.groupby(k).sum()
    for s in "sb":
        t[s+"_kt"] = (t[s+"_kg"]/1e6).where((t[s+"_kg"]>0) & (t[s+"_usd_n"] <= lib.NW*t[s+"_usd"])); t[s+"_musd"] = t[s+"_usd"]/1e6
    t["overlap"] = t["same"]/t[["s_kg","b_kg"]].min(axis=1).where(lambda v: v>0)
    t["overlap_usd"] = t["sameusd"]/t[["s_usd","b_usd"]].min(axis=1).where(lambda v: v>0)
    t = t.reset_index(); t["y"] = t["y"].astype(int)
    h = lib.held(); h = h[h["group"].isin(set(t["group"]))]
    q = h.groupby(["year","group","o","d"]).agg(held=("t","sum"), musd=("usd","sum"), imputed=("imputed","any")).reset_index().rename(columns={"year":"y"})
    q["held"] /= 1e3; q["musd"] /= 1e3
    x = q.merge(t[["y","group","o","d","s_kt","b_kt","s_musd","b_musd","s_usd_n","b_usd_n","overlap","overlap_usd"]], on=["y","group","o","d"], how="left")
    x["hi"] = x[["s_kt","b_kt"]].max(axis=1, skipna=False); x["lo"] = x[["s_kt","b_kt"]].min(axis=1, skipna=False); x["sum"] = x["s_kt"]+x["b_kt"]; x["ex"] = x["held"]-x["hi"]
    x["both"] = x["hi"].notna()
    x["above"] = x["both"] & (x["held"] >= CM.ABOVE*x["hi"]) & (x["ex"] >= CM.FLOOR_KT)
    x["near"] = x["both"] & ((x["held"]-x["sum"]).abs() <= 0.02*x["sum"]) & (x["lo"] >= 0.2*x["hi"])
    return x
if __name__ == "__main__":
    x = pairs(pd.read_pickle(lib.W+"/"+sys.argv[1])); x.to_pickle(lib.W+"/"+sys.argv[2])
    hit = x[x["above"]|x["near"]]
    print("pairs and years:", len(x), "both sides declare:", int(x["both"].sum()), "found:", len(hit))
    b = pd.cut(hit["overlap"], [-0.01,0.05,0.1,0.25,0.5,0.75,0.95,1.01])
    print(hit.groupby(["group",b], observed=True).agg(n=("ex","size"), ex_Mt=("ex",lambda v: v.sum()/1e3)).round(1).unstack(0).to_string())
