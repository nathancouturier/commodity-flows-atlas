import os, sys
import pandas as pd
ROOT = "/home/user/commodity-flows-atlas"
W = "/tmp/claude-0/s/650470632771/scratchpad/work"
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade")); sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import comtrade_mirror as CM, fetch_comtrade_mirror as F, checks as K
NW = F.NO_WEIGHT

def flat(name="flat_2024.csv.gz"):
    d = pd.read_csv(os.path.join(W, name), dtype={"code": str, "y": str}, keep_default_na=False, na_values=[""])
    d["kg"] = pd.to_numeric(d["kg"], errors="coerce").fillna(0.0)
    d["usd"] = pd.to_numeric(d["usd"], errors="coerce").fillna(0.0)
    d["group"] = d["code"].map(F.GROUP_OF)
    d["w"] = d["kg"] > 0
    d["usd_w"], d["usd_n"] = d["usd"].where(d["w"], 0.0), d["usd"].where(~d["w"], 0.0)
    d["est_kg"] = d["kg"].where(d["est"].astype(int) == 1, 0.0)
    return d

def sides(d, by=("y", "group", "o", "d")):
    """kt that the seller (s) and the buyer (b) declare for each pair, None where too much of the value has no weight (fetch_comtrade_mirror.weight)."""
    d = d[(d["par"] != "W00") & (d["rep"] != d["par"])].copy()
    d["o"] = d["rep"].where(d["flow"] == "X", d["par"]); d["d"] = d["par"].where(d["flow"] == "X", d["rep"])
    g = d.groupby(["flow", *by])[["kg", "usd_w", "usd_n", "est_kg"]].sum().reset_index()
    g["kt"] = (g["kg"] / 1e6).where((g["kg"] > 0) & (g["usd_n"] <= NW * (g["usd_w"] + g["usd_n"])))
    g["musd"] = (g["usd_w"] + g["usd_n"]) / 1e6
    g["est"] = g["est_kg"] / g["kg"].where(g["kg"] > 0)
    s = g[g["flow"] == "X"].set_index(list(by))[["kt", "musd", "est"]].add_prefix("s_")
    b = g[g["flow"] == "M"].set_index(list(by))[["kt", "musd", "est"]].add_prefix("b_")
    return s.join(b, how="outer")

def held(year=None):
    p = os.path.join(W, "customs.pkl")
    if not os.path.exists(p):
        F.customs_file().to_pickle(p)
    x = pd.read_pickle(p)
    return x if year is None else x[x["year"] == year]
