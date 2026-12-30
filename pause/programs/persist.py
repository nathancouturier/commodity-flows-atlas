"""If a new year has no reading yet: how much of its second counts are on the pairs that were corrected the year before, and what would a correction by last year's codes make wrong?"""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np
pd.set_option("display.width", 230, "display.max_rows", 200)
q = pd.read_pickle(lib.W+"/final.pkl")["out"].reset_index(); w = pd.read_pickle(lib.W+"/cuts_all.pkl")
S = {y: set(map(tuple, v[["group","o","d"]].to_numpy())) for y,v in q.groupby("y")}
T = {(r.y,r.group,r.o,r.d): r.out for r in q.itertuples()}
rows = []
for y in range(2003,2025):
    now, last = S[y], S[y-1]; tot = sum(T[(y,*p)] for p in now); on = sum(T[(y,*p)] for p in now & last)
    rows.append((y, len(last), len(now), len(now&last), round(tot/1e3,1), round(on/1e3,1), round(100*on/tot)))
print(pd.DataFrame(rows, columns=["year","pairs of the year before","pairs","both","Mt","on the pairs of the year before, Mt","%"]).to_string(index=False))
