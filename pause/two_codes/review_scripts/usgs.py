import sys, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"; T=S+"tree/"
sys.path.insert(0,T+"pipeline"); sys.path.insert(0,T+"pipeline/trade")
pd.set_option("display.width",250); pd.set_option("display.max_rows",300)
import checks as K
u=K.usgs_table()
print(type(u), list(u)[:5] if isinstance(u,dict) else u.head())
a=pd.read_pickle(S+"full.pkl")
for g in ("phosphate-rock","sulphur"):
    e=a[a.group==g].groupby(["o","year"])[["t","c"]].sum()/1e6
    rows=[]
    if isinstance(u,dict):
        for k,v in u.items():
            if g in str(k): rows.append((k,v))
    print(g,rows[:4])
    for c in ("TGO","PER","JOR","EGY","MAR","DZA","SEN","TUN","ISR","ZAF","RUS","SYR","CHN","VNM","USA"):
        try: s=e.loc[c].loc[2020:2024].round(2)
        except KeyError: continue
        print(c, "file",s.t.to_dict(),"corr",s.c.to_dict())
