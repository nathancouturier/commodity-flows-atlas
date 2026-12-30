"""Which limit for the rule: what is left in the years that it does not correct, how often a pair changes sides, and the gaps to EIA and USDA."""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np
from lib import K
pd.set_option("display.width", 230, "display.max_rows", 200, "display.max_columns", 60)
w = pd.read_pickle(lib.W+"/cuts_all.pkl"); k = ["y","group","o","d"]
base = (w["lo"]>0) & ~w["imputed"] & w["same"] & (w["ex"]>=1)
expl = w["out"]>=0.8*w["ex"]
V = {f"{lim:.2f}": base & expl & (w["held"]>=lim*w["hi"]) for lim in (1.0,1.02,1.03,1.05,1.1,1.15,1.2,1.3)}
h = lib.held(); eia = K.eia_series([("7-4","MT"),("7-3","MT")]); psd = K.psd_table()
def ref_psd(attr):
    rows = {(c,my):v/1e3 for (g,a,my),s in psd.items() if g=="wheat" and a==attr for c,v in s.items()}
    return {(c,y):(rows[(c,y-1)],rows[(c,y)]) for (c,y) in rows if (c,y-1) in rows}
W = w.reset_index()
def frame(group, col, mask, eu=False):
    f = h[h["group"]==group][["o","d","year","t"]].copy()
    p = W[(W["group"]==group)&mask.to_numpy()] if mask is not None else W.iloc[:0]
    f = pd.concat([f, p.assign(year=p["y"], t=-p["out"]*1e3)[["o","d","year","t"]]])
    if eu: f["o"]=K._eu(f["o"]); f["d"]=K._eu(f["d"]); f = f[~((f["o"]=="EU27")&(f["d"]=="EU27"))]
    return f.groupby([col,"year"])["t"].sum()/1e6
rows = []
for name, m in {"atlas": None, **V}.items():
    r = {"limit": name}
    if m is not None:
        q = w[m]; r["pair-years"] = len(q); r["out Mt"] = q["out"].sum()/1e3; r["2024 pairs"] = int((q.index.get_level_values("y")==2024).sum()); r["2024 Mt"] = q.xs(2024)["out"].sum()/1e3
        r["left Mt (above both, codes explain it)"] = w[base&expl&~m]["ex"].sum()/1e3
        kept = q["held"]-q["out"]; r["inside %"] = 100*((kept>=.95*q["lo"])&(kept<=1.05*q["hi"])).mean()
        # years of a pair where it is corrected next to a year where it is not, though both sides declare it in both, and the jump that this alone makes
        t = pd.DataFrame({"m": m, "ex": w["ex"].clip(lower=0), "held": w["held"], "both": w["lo"]>0}).reset_index(); t = t[t["both"]]
        a = t.merge(t.assign(y=t["y"]+1), on=k, suffixes=("","_p")); s = a[a["m"]!=a["m_p"]]
        r["switches"] = len(s); r["jump Mt"] = (np.where(s["m"], s["ex_p"], s["ex"])).sum()/1e3
    for side,key,col in (("X",("7-4","MT"),"o"),("M",("7-3","MT"),"d")):
        ref = pd.Series({(c,y):v/1e3 for c,s_ in eia[key].items() for y,v in s_.items() if v>=1000 and y>=2002})
        b0, v = frame("coal",col,None), frame("coal",col,m); j = pd.concat([v.rename("v"), b0.rename("a"), ref.rename("e")],axis=1).dropna()
        r[f"coal {side} gap"] = (j["v"]-j["e"]).abs().sum()
    for side,attr,col in (("X","Exports","o"),("M","Imports","d")):
        ref = ref_psd(attr); v = frame("wheat",col,m,True); r[f"wheat {side} gap"] = sum(max(min(ref[i])-t, t-max(ref[i]), 0) for i,t in v.items() if i in ref and max(ref[i])>=0.3)
    rows.append(r)
print(pd.DataFrame(rows).round(1).to_string(index=False))
