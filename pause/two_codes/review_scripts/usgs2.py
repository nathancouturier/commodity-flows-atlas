import sys, pandas as pd
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"; T=S+"tree/"
sys.path.insert(0,T+"pipeline"); sys.path.insert(0,T+"pipeline/trade")
import checks as K
u=K.usgs_table()[0]
a=pd.read_pickle(S+"full.pkl")
for g in ("phosphate-rock","sulphur"):
    e=a[a.group==g].groupby(["o","year"])[["t","c"]].sum()/1e6
    m=a[a.group==g].groupby(["d","year"])[["t","c"]].sum()/1e6
    for y in (2024,):
        p=u.get((g,y),{}); print(g,y,"USGS countries",len(p))
        for c,v in sorted(p.items(),key=lambda k:-k[1]):
            if (c,y) in e.index:
                r=e.loc[(c,y)]
                if r.t>0.05: print(f"   {c} production {v/1000:.2f} exports file {r.t:.2f} ({100*r.t/(v/1000):.0f}%) corrected {r.c:.2f} ({100*r.c/(v/1000):.0f}%)")
us=a[(a.group=="phosphate-rock")&(a.d=="USA")].groupby("year")[["t","c"]].sum()/1e6
print("US imports of phosphate rock, file and corrected 2021 to 2024, against USGS 2.46, 2.50, 2.59, 3.39 Mt:"); print(us.loc[2012:2024].round(2).T.to_string())
