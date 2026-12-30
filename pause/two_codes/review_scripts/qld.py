import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250); pd.set_option("display.max_rows",400)
m=pd.read_csv("/home/user/commodity-flows-atlas/pipeline/cache/metcoal_pairs.csv")
q=m[m.src=="qld-coal-sales"]
print(q.coal_type.unique(), q.o.unique())
a=pd.read_pickle(S+"full.pkl"); a=a[(a.group=="coal")&(a.o=="AUS")].set_index(["d","year"])
for d in ("IND","VNM","MYS","JPN","CHN","KOR","TWN","BRA","NLD","IDN"):
    r=q[q.d==d].groupby("year").tonnes.sum()/1e6
    rows=[(y,round(r[y],1),round(a.t.get((d,y),0)/1e6,1),round(a.c.get((d,y),0)/1e6,1)) for y in r.index if y<=2024]
    print(d,"(year, Queensland sales, file, corrected)"); print("   ",rows)
