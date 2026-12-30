import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
a=pd.read_pickle(S+"cap14.pkl"); a["key"]=a.group+"|"+a.o+"|"+a.d
idx=a.set_index(["key","year"]); Yp=[(2013,2014),(2014,2015),(2017,2018),(2018,2019),(2019,2020),(2020,2021),(2021,2022),(2022,2023),(2023,2024)]
rows=[]
for y0,y1 in Yp:
    p=a[a.year==y0].set_index("key"); q=a[a.year==y1].set_index("key"); j=p.join(q,how="inner",lsuffix="0",rsuffix="1"); j=j[(j.t_out0>0)|(j.t_out1>0)]; j=j[(j.t0>0)&(j.t1>0)]
    j["y0"]=y0; j["y1"]=y1; rows.append(j.reset_index())
j=pd.concat(rows); 
# full.pkl has columns t0 of its own (the raw tonnage): join gives t0/t1 of the column t
ch=lambda n:(np.log(j[n+"1"]/j[n+"0"])).abs()
f=ch("t"); print("steps between two read years where at least one is corrected:",len(j))
for n,l in (("c","list B"),("cap","cap"),("cap2","cap, own weight first")):
    g=ch(n); w=np.maximum(j["t0"],j["t1"]); new=(f<np.log(1.15))&(g>np.log(1.35)); gone=(g<np.log(1.15))&(f>np.log(1.35)); big=new&(w>=1e6)
    print(f"{l:24s} jumps created {new.sum()} (1 Mt or more: {big.sum()}, {w[big].sum()/1e6:.0f} Mt)  jumps removed {gone.sum()} (1 Mt or more: {(gone&(w>=1e6)).sum()})  mean yearly change weighted by tonnes: file {np.average(f,weights=w):.3f} corrected {np.average(g,weights=w):.3f}")
    if n!="c" : print("    largest created:",[(r.key,r.y0,r.y1,round(getattr(r,'t0')/1e6,2),round(getattr(r,'t1')/1e6,2),round(getattr(r,n+'0')/1e6,2),round(getattr(r,n+'1')/1e6,2)) for r in j[new].assign(w=w[new]).sort_values("w",ascending=False).head(5).itertuples()])
    else: print("    largest created:",[(r.key,r.y0,r.y1,round(r.t0/1e6,2),round(r.t1/1e6,2),round(r.c0/1e6,2),round(r.c1/1e6,2)) for r in j[new].assign(w=w[new]).sort_values("w",ascending=False).head(6).itertuples()])
y=a[a.year==2024]; print("2024 out Mt: list",round((y.t-y.c).sum()/1e6,2),"cap",round((y.t-y.cap).sum()/1e6,2),"cap own",round((y.t-y.cap2).sum()/1e6,2))
for g in ("coal","wheat","phosphate-rock","sulphur","ferrous-scrap","dri","palm-oil"):
    q=y[y.group==g]; print("  ",g,"file %.1f list %.1f cap %.1f"%(q.t.sum()/1e6,q.c.sum()/1e6,q.cap2.sum()/1e6))
q=y[y.group=="phosphate-rock"].groupby("o")[["t","c","cap2"]].sum()/1e6; print(q.loc[["MAR","JOR"]].round(2).to_string())
