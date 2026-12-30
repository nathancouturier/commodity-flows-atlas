"""The trial of a cleaning rule: what to take out of the customs file for each pair and year of the seven cargoes read by six digits (coal, wheat, phosphate rock, sulphur, scrap, DRI, palm oil).
For each code: common = what both sides declare under it (a weight that is missing is estimated from the value at the unit value that BACI has for the row); what BACI holds above it belongs to the side
that declares more there. The smaller of the two sums is the cargo counted a second time. Taken out where BACI holds at least 10% and 1 kt more than the larger declaration."""
import sys, glob; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np, years as Y, pairs_all as P
pd.set_option("display.width", 230, "display.max_rows", 200, "display.max_columns", 60)
k = ["y","group","o","d"]
c = pd.read_pickle(lib.W+"/codes_2024.pkl")
d = pd.concat([pd.read_pickle(lib.W+"/A_all.pkl"), Y.load(["codesB_all.csv.gz"]), c[c["group"].isin(["ferrous-scrap","dri","palm-oil"])]])
d = d[(d["par"]!="W00")&(d["rep"]!=d["par"])].copy()
d["c"] = d["code"].replace(P.HS92); d["group"] = d["c"].map(P.GRP); d = d[d["group"].notna()]
d["o"] = d["rep"].where(d["flow"]=="X", d["par"]); d["d"] = d["par"].where(d["flow"]=="X", d["rep"]); d["y"] = d["y"].astype(int)
g = d.groupby(k+["c","flow"])[["kg","usd","usd_n"]].sum().reset_index()
g["kt"] = g["kg"]/1e6; g["kusd"] = g["usd"]/1e3; g["kusd_n"] = g["usd_n"]/1e3
p = g.pivot_table(index=k+["c"], columns="flow", values=["kt","kusd","kusd_n"], aggfunc="sum").fillna(0.0); p.columns = [f"{'s' if f=='X' else 'b'}_{v}" for v,f in p.columns]; p = p.reset_index()
b = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(lib.W+"/baci6/*.pkl"))], ignore_index=True)
b = b[b["group"].isin(set(P.GRP.values()))].rename(columns={"year":"y"}); b["c"] = b["hs6"].astype(str).str.zfill(6); b["c"] = b["c"].where(b["group"]!="sulphur", b["c"].str[:4])
fix = {"S19":"TWN"}; b["o"] = b["o"].replace(fix); b["d"] = b["d"].replace(fix)
b = b.groupby(k+["c"])[["t","kusd"]].sum().reset_index(); b["t"] /= 1e3; b = b.rename(columns={"kusd":"v"})
m = b.merge(p, on=k+["c"], how="outer").fillna(0.0)
uv = {s: (m[s+"_kusd"]-m[s+"_kusd_n"])/m[s+"_kt"].where(m[s+"_kt"]>0) for s in "sb"}; ub = m["v"]/m["t"].where(m["t"]>0)
for s, z in (("s","b"),("b","s")):                  # the weight of the rows without one, at the unit value that the other side declares under the code, else at that of BACI's row
    m[s] = m[s+"_kt"] + (m[s+"_kusd_n"]/uv[z].where(uv[z]>0).fillna(ub)).fillna(0.0)
m["common"] = np.minimum(m[["s","b"]].min(axis=1), m["t"]); m["own"] = m["t"]-m["common"]
m["eS"] = m["own"].where(m["s"]>m["b"], 0.0); m["eB"] = m["own"].where(m["b"]>=m["s"], 0.0)
# the value on its own, in the same way: what both sides declare under the code is common, the rest of BACI's value belongs to the side that declares more there
m["vcommon"] = np.minimum(m[["s_kusd","b_kusd"]].min(axis=1), m["v"]); m["vo"] = m["v"]-m["vcommon"]
m["vS"] = m["vo"].where(m["s_kusd"]>m["b_kusd"], 0.0); m["vB"] = m["vo"].where(m["b_kusd"]>=m["s_kusd"], 0.0)
w = m.groupby(k)[["t","v","s","b","s_kusd","b_kusd","common","eS","eB","vS","vB"]].sum()
w["hi"] = w[["s","b"]].max(axis=1); w["lo"] = w[["s","b"]].min(axis=1)
h = lib.held(); h = h[h["group"].isin(set(P.GRP.values()))]; h = h.groupby(["year","group","o","d"]).agg(held=("t","sum"), usd=("usd","sum"), imputed=("imputed","any")); h.index.names = k; h["held"] /= 1e3
w = w.join(h, how="inner"); w["out"] = w[["eS","eB"]].min(axis=1); w["ex"] = w["held"]-w["hi"]
w["vout"] = w[["vS","vB"]].min(axis=1)
w["same"] = (w["held"]-w["t"]).abs() <= 0.02*w["held"]+0.05
hit = (w["lo"]>0) & ~w["imputed"] & w["same"] & (w["held"]>=1.1*w["hi"]) & (w["ex"]>=1) & (w["out"]>=0.8*w["ex"])
q = w[hit].copy(); q["kept"] = q["held"]-q["out"]; q["vkept"] = q["usd"]-q["vout"]
print("pair-years:", len(q), "; 2024:", int((q.index.get_level_values("y")==2024).sum()), "; taken out, Mt:", round(q["out"].sum()/1e3,1), "; 2024:", round(q.xs(2024)["out"].sum()/1e3,2))
print("kept between the two declarations (5%):", round(100*((q["kept"]>=.95*q["lo"])&(q["kept"]<=1.05*q["hi"])).mean(),1), "% ; unit value kept / unit value before, median:", round(((q["vkept"]/q["kept"])/(q["usd"]/q["held"])).median(),3))
r = (q["vkept"]/q["kept"])/(q["usd"]/q["held"]); print("quantiles of that ratio:", r.quantile([.01,.05,.25,.5,.75,.95,.99]).round(2).to_dict(), "; value kept under 20% of the value:", int((q["vkept"]<.2*q["usd"]).sum()))
lv = q[["s_kusd","b_kusd"]].min(axis=1); mv = q[["s_kusd","b_kusd"]].max(axis=1); print("value kept between the two declared values (5%):", round(100*((q["vkept"]>=.95*lv)&(q["vkept"]<=1.05*mv)).mean(),1), "%; nothing taken out of the value:", int((q["vout"]<=0).sum())); print("value kept / larger declared value, quantiles:", (q["vkept"]/mv).quantile([.01,.05,.25,.5,.75,.95,.99]).round(2).to_dict())
print((q.groupby(["y","group"])["out"].sum().unstack()/1e3).fillna(0).round(1).assign(all=lambda v: v.sum(axis=1)).to_string())
t = q.xs(2024).sort_values("out", ascending=False); print(t[["held","s","b","kept","out","usd","vkept","s_kusd","b_kusd"]].head(45).round(0).to_string())
q.reset_index()[["y","group","o","d","out","vout"]].rename(columns={"y":"year"}).to_csv(lib.W+"/cuts.csv", index=False); q.to_pickle(lib.W+"/cuts.pkl"); w.to_pickle(lib.W+"/cuts_all.pkl")
