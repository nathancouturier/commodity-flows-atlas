import sys, os, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_columns",60); pd.set_option("display.max_colwidth",95)
full=pd.read_pickle(S+"full.pkl")
T={}
for y in range(2002,2025):
    p=S+f"ct/table_{y}.pkl"
    if os.path.exists(p): T[y]=pd.read_pickle(p).set_index(["group","o","d"])
for arg in sys.argv[1:]:
    g,o,d=arg.split(":")
    print("==",g,o,d)
    x=full[(full.group==g)&(full.o==o)&(full.d==d)].set_index("year")
    for y in range(2002,2025):
        f=x.loc[y] if y in x.index else None
        s=f"{y} "+(f"file {f.t/1e6:8.3f} corr {f.c/1e6:8.3f} usd/t {1000*f.usd/f.t if f.t else 0:6.0f} {str(f.flag or ''):9s}" if f is not None else "no row"+" "*40)
        if y in T and (g,o,d) in T[y].index:
            r=T[y].loc[(g,o,d)]
            fm=lambda k:" ".join(f"{c}={v/1e6:.3f}" for c,v in k.items() if v>=500) if isinstance(k,dict) else ""
            s+=f" | S {(r.St or 0)/1e6:7.3f} [{fm(r.Sk)}] {1000*r.Su/r.St if r.St and r.St>0 else 0:.0f}$ | B {(r.Bt or 0)/1e6:7.3f} [{fm(r.Bk)}] {1000*r.Bu/r.Bt if r.Bt and r.Bt>0 else 0:.0f}$"+(" Sest" if r.Sest==r.Sest and r.Sest>0 else "")+(" Best" if r.Best==r.Best and r.Best>0 else "")
        print(s)
