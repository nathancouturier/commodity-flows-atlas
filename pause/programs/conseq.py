"""Consequences of the rule in its last form (5% above both declarations, never under the smaller one) on totals, ranks and years."""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np
pd.set_option("display.width", 250, "display.max_rows", 300, "display.max_columns", 60)
k = ["y","group","o","d"]
w = pd.read_pickle(lib.W+"/cuts_all.pkl")
m = (w["lo"]>0) & ~w["imputed"] & w["same"] & (w["ex"]>=1) & (w["out"]>=0.8*w["ex"]) & (w["held"]>=1.05*w["hi"])
q = w[m].copy(); q["raw"] = q["out"]; q["out"] = np.minimum(q["out"], q["held"]-q["lo"])
lv = q[["s_kusd","b_kusd"]].min(axis=1).clip(upper=q["usd"]); q["vout"] = np.minimum(q["vout"], q["usd"]-lv).clip(lower=0)
q["kept"] = q["held"]-q["out"]; q["vkept"] = q["usd"]-q["vout"]
q.to_pickle(lib.W+"/final.pkl"); q.reset_index()[k+["out","vout"]].rename(columns={"y":"year"}).to_csv(lib.W+"/cuts_final.csv", index=False)
print("pair-years", len(q), "different pairs", q.reset_index()[["group","o","d"]].drop_duplicates().shape[0], "Mt", round(q["out"].sum()/1e3,1), "; 2024:", len(q.xs(2024)), round(q.xs(2024)["out"].sum()/1e3,2), "Mt")
h = lib.held(); h = h.rename(columns={"year":"y"}); base = h.groupby(["y","group","o","d"])[["t","usd"]].sum()/1e3
base.columns = ["kt","musd"]; n = base.copy(); n.loc[q.index,"kt"] -= q["out"]; n.loc[q.index,"musd"] -= q["vout"]/1e3
G = sorted(set(q.index.get_level_values("group")))
A, B = base.groupby(["group","y"])["kt"].sum().unstack(0)[G]/1e3, n.groupby(["group","y"])["kt"].sum().unstack(0)[G]/1e3
print("world total, change in %, by year"); print((100*(B/A-1)).round(1).assign(**{"all, Mt": (B-A).sum(axis=1).round(1)}).to_string())
print("2024 Mt before and after"); print(pd.DataFrame({"before":A.loc[2024],"after":B.loc[2024],"Mt":B.loc[2024]-A.loc[2024],"%":100*(B.loc[2024]/A.loc[2024]-1)}).round(2).to_string())
VA, VB = base.groupby(["group","y"])["musd"].sum().unstack(0)[G]/1e3, n.groupby(["group","y"])["musd"].sum().unstack(0)[G]/1e3
print("2024 value, billion dollars"); print(pd.DataFrame({"before":VA.loc[2024],"after":VB.loc[2024],"%":100*(VB.loc[2024]/VA.loc[2024]-1)}).round(2).to_string())
for g in G:
    for side,c in (("exports","o"),("imports","d")):
        a, b = base.xs((2024,g),level=("y","group")).groupby(c)["kt"].sum()/1e3, n.xs((2024,g),level=("y","group")).groupby(c)["kt"].sum()/1e3
        t = pd.DataFrame({"before":a,"after":b}); t["rank before"]=t["before"].rank(ascending=False).astype(int); t["rank after"]=t["after"].rank(ascending=False).astype(int); t["%"]=100*(t["after"]/t["before"]-1)
        s = t[((t["before"]-t["after"])>=0.02*t["before"].clip(lower=0.5)) & (t["rank before"]<=25)].sort_values("before",ascending=False)
        print(f"-- {g} {side}, countries of the first 25 that lose 2% or more"); print(s.round(2).head(14).to_string())
