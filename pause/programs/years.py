"""usage: years.py <csv.gz> [...] : for each year, the pairs of the groups read that are above both declarations or the sum of them"""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd
from lib import CM
SIX = {"2701":"coal","2702":"coal","1001":"wheat","2510":"phosphate-rock","7204":"ferrous-scrap","7203":"dri","1511":"palm-oil","2503":"sulphur","2802":"sulphur"}
def load(names):
    d = pd.concat([lib.flat(n) for n in names]); d["group"] = d["code"].str[:4].map(SIX); return d
def join(d, by=("y","group","o","d")):
    s = lib.sides(d)
    h = lib.held(); h = h[h["group"].isin(set(d["group"]))]
    t = (h.groupby([h["year"].astype(str).rename("y"),"group","o","d"])["t"].sum()/1e3).rename("held")
    im = h.groupby([h["year"].astype(str).rename("y"),"group","o","d"])["imputed"].any().rename("imputed")
    x = pd.concat([t, im], axis=1).join(s, how="left")
    x = x[x["s_kt"].notna() & x["b_kt"].notna()].copy()
    x["hi"] = x[["s_kt","b_kt"]].max(axis=1); x["lo"] = x[["s_kt","b_kt"]].min(axis=1); x["sum"] = x["s_kt"]+x["b_kt"]; x["ex"] = x["held"]-x["hi"]
    x["above"] = (x["held"] >= CM.ABOVE*x["hi"]) & (x["ex"] >= CM.FLOOR_KT)
    x["near"] = ((x["held"]-x["sum"]).abs() <= 0.02*x["sum"]) & (x["lo"] >= 0.2*x["hi"])
    return x
if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_rows", 400, "display.max_columns", 40)
    d = load(sys.argv[1:]); x = join(d); x.to_pickle(lib.W+"/years_"+sys.argv[1].split(".")[0]+".pkl")
    g = x.reset_index().groupby(["y","group"])
    print(pd.DataFrame({"pairs": g.size(), "above": g["above"].sum(), "near": g["near"].sum(), "ex_above_Mt": g.apply(lambda v: v.loc[v["above"],"ex"].sum()/1e3), "ex_any_Mt": g.apply(lambda v: v.loc[v["above"]|v["near"],"ex"].sum()/1e3), "held_Mt": g["held"].sum()/1e3}).round(2).unstack("group").to_string())
    q = x[x["above"]].sort_values(["y","ex"], ascending=[True, False])
    print(q.groupby("y").head(12)[["held","s_kt","b_kt","sum","ex","imputed","near"]].round(0).to_string())
