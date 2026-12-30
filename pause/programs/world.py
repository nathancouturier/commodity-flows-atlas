import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np, json
from lib import K
pd.set_option("display.width", 250, "display.max_rows", 300, "display.max_columns", 60)
q = pd.read_pickle(lib.W+"/final.pkl").reset_index(); h = lib.held()
a = h[h["group"]=="coal"].groupby("year")["t"].sum()/1e6; b = a-(q[q["group"]=="coal"].groupby("y")["out"].sum()/1e3).reindex(a.index).fillna(0)
eia = K.eia_series([("7-4","MT"),("7-3","MT")])
print("EIA countries with a series:", len(eia[("7-4","MT")]), [c for c in eia[("7-4","MT")] if len(c)!=3 or c in ("WLD","WORL")][:10])
import csv, os
# world exports of the EIA file: read the row of the world where the checks keep countries alone
root = "/home/user/commodity-flows-atlas"
print([f for f in os.listdir(root+"/raw/eia")][:20])
names = {c: s_ for c, s_ in eia[("7-4","MT")].items() if s_.get(2023,0) > 1.2e6}; print({c: v.get(2023) for c,v in names.items()})
W = next(c for c in names if c.startswith("W"))
x = {y: v/1e3 for y,v in eia[("7-4","MT")][W].items()}; m = {y: v/1e3 for y,v in eia[("7-3","MT")][W].items()}
t = pd.DataFrame({"atlas":a,"after":b,"EIA exports":pd.Series(x),"EIA imports":pd.Series(m)}).loc[2002:2024]
t["before %"] = 100*(t["atlas"]/t["EIA exports"]-1); t["after %"] = 100*(t["after"]/t["EIA exports"]-1); print(t.round(1).to_string())
print("mean gap to EIA exports, %:", t[["before %","after %"]].abs().mean().round(1).to_dict())
