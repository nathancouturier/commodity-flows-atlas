import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",260); pd.set_option("display.max_rows",300)
t=pd.read_pickle(S+"ct/table_2024.pkl"); a=pd.read_pickle(S+"full.pkl"); y=a[a.year==2024]
def side(g,c,s):
    k,own,part=("o","St","Bt") if s=="exports" else ("d","Bt","St")
    q=t[(t.group==g)&(t[k]==c)]; f=y[(y.group==g)&(y[k]==c)]
    return round(q[own].sum()/1e6,2), round(q[part].sum()/1e6,2), round(f.t.sum()/1e6,2), round(f.c.sum()/1e6,2)
print("group country side: own declaration, partners' declarations, file, corrected (Mt, 2024)")
for g,c,s in [("phosphate-rock","MAR","exports"),("phosphate-rock","JOR","exports"),("phosphate-rock","EGY","exports"),("phosphate-rock","PER","exports"),("phosphate-rock","IND","imports"),("phosphate-rock","TUR","imports"),("phosphate-rock","BGR","imports"),
 ("coal","MAR","imports"),("coal","IND","imports"),("coal","PHL","exports"),("coal","AUS","exports"),("coal","MOZ","exports"),("coal","TZA","exports"),("coal","HKG","imports"),("coal","NLD","imports"),("coal","COL","exports"),("coal","MYS","imports"),
 ("sulphur","SAU","exports"),("sulphur","IDN","imports"),("sulphur","CHN","imports"),("sulphur","MAR","imports"),("wheat","SAU","imports"),("wheat","ROU","exports"),("wheat","UKR","exports"),("ferrous-scrap","GBR","exports"),("ferrous-scrap","DEU","exports"),("ferrous-scrap","MAR","imports"),("dri","USA","exports"),("dri","AUT","imports"),("palm-oil","SAU","imports")]:
    r=side(g,c,s); print(f"{g:15s} {c} {s:8s} own {r[0]:7.2f}  partners {r[1]:7.2f}  file {r[2]:7.2f}  corrected {r[3]:7.2f}   file/own {r[2]/r[0] if r[0] else float('nan'):.2f}  corrected/own {r[3]/r[0] if r[0] else float('nan'):.2f}")
# all reporters with own total >= 0.5 Mt : how far is the file and the corrected total from the own declaration?
res=[]
for s,k,own in (("exports","o","St"),("imports","d","Bt")):
    q=t.groupby(["group",k])[own].sum(); f=y.groupby(["group",k])[["t","c"]].sum()
    j=f.join(q.rename("own"),how="inner"); j=j[(j.own>=5e5)&(j.t-j.c>=.05*j.t)].copy(); j["side"]=s; res.append(j.reset_index().rename(columns={k:"country"}))
r=pd.concat(res); r["ef"]=(np.log(r.t/r.own)).abs(); r["ec"]=(np.log(r.c/r.own)).abs()
print("country totals of 2024 that B lowers by 5% or more, own declaration 0.5 Mt or more:",len(r)," closer after:",(r.ec<r.ef).sum()," median ratio to the own declaration, file",round((r.t/r.own).median(),3),"corrected",round((r.c/r.own).median(),3)); print(r[r.ec>=r.ef].assign(t=lambda q:q.t/1e6,c=lambda q:q.c/1e6,own=lambda q:q.own/1e6).round(2).to_string(index=False))
