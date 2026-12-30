import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
a=pd.read_pickle(S+"full.pkl"); y=a[a.year==2024]
for g in ("coal","wheat","phosphate-rock","sulphur","ferrous-scrap","dri","palm-oil"):
    q=y[y.group==g]
    print("==",g,"world",round(q.t.sum()/1e6,1),"to",round(q.c.sum()/1e6,1))
    for side,c in (("exports","o"),("imports","d")):
        z=q.groupby(c)[["t","c"]].sum()/1e6; z["rb"]=z.t.rank(ascending=False,method="min").astype(int); z["ra"]=z.c.rank(ascending=False,method="min").astype(int)
        top=z[(z.rb<=15)|(z.ra<=15)].sort_values("rb"); ch=top[top.rb!=top.ra]
        print("  ",side,"rank changes in the top 15:",", ".join(f"{k} {r.rb}->{r.ra} ({r.t:.2f}->{r.c:.2f})" for k,r in ch.iterrows()) or "none")
        big=z[(z.t-z.c)/z.t>.15]; big=big[big.t>=0.5]; print("     over 15% too high now:",", ".join(f"{k} {r.t:.2f}->{r.c:.2f}" for k,r in big.sort_values("t",ascending=False).iterrows()) or "none")
    p=q.assign(k=q.o+">"+q.d).set_index("k")[["t","c"]]/1e6; p["rb"]=p.t.rank(ascending=False).astype(int); p["ra"]=p.c.rank(ascending=False).astype(int)
    t=p[(p.rb<=20)&(p.t-p.c>0)].sort_values("rb"); print("   pairs of the top 20 corrected:",", ".join(f"{k} {r.t:.2f}->{r.c:.2f} (rank {int(r.rb)}->{int(r.ra)})" for k,r in t.iterrows()))
