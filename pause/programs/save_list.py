"""The list behind the correction, for the branch: one line a pair and year of the seven cargoes that CEPII BACI holds at least 5% above both declarations because the two sides use two codes.
The codes of each side come from the same table (m of cuts.py) as the tonnes that are left out."""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np
src = open(lib.W+"/cuts.py").read().split("w = m.groupby(k)")[0]
ns = {}; exec(compile(src, "cuts_head", "exec"), ns); m, k = ns["m"], ns["k"]
q = pd.read_pickle(lib.W+"/final.pkl")
z = m.merge(q.reset_index()[k], on=k)
chk = z.groupby(k)[["s","b","eS","eB"]].sum(); j = q.join(chk, rsuffix="_m"); print("largest difference with the list, kt:", (j["s"]-j["s_m"]).abs().max(), (j["b"]-j["b_m"]).abs().max(), (j["eS"]-j["eS_m"]).abs().max(), (j["eB"]-j["eB_m"]).abs().max())
def codes(s):   # the codes that hold 1% or more of what one side declares, the largest first
    v = z[z[s]>0].copy(); v["w"] = v[s]/v.groupby(k)[s].transform("sum"); v = v[v["w"]>=0.01].sort_values(k+["w","c"], ascending=[True]*4+[False,True]); return v.groupby(k)["c"].agg("+".join)
out = pd.DataFrame({"t_file":(q["held"]*1e3).round(0).astype("int64"),"usd_file":q["usd"].round(0).astype("int64"),"t_out":(q["out"]*1e3).round(0).astype("int64"),"usd_out":q["vout"].round(0).astype("int64")}).join(codes("s").rename("seller_codes")).join(codes("b").rename("buyer_codes"))
out = out.reset_index().rename(columns={"y":"year"}).sort_values(["group","o","d","year"])
print(len(out), "lines; empty codes:", int(out.isna().any(axis=1).sum()))
out.to_csv(sys.argv[1], index=False, lineterminator="\n")
