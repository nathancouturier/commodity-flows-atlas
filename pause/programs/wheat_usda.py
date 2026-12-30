"""World trade of wheat grain in the atlas, before and after the correction, against USDA PSD less the flour (USDA counts flour and products as grain; intra-EU trade left out on both sides)."""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, numpy as np
pd.set_option("display.width", 250, "display.max_rows", 300, "display.max_columns", 60)
p = pd.read_csv("/home/user/commodity-flows-atlas/raw/usda/psd_csv/psd_alldata.csv")
w = p[p["Commodity_Description"].eq("Wheat")]
x = w[w["Attribute_Description"].isin(["TY Exports","TY Imports"])].groupby(["Attribute_Description","Market_Year"])["Value"].sum().unstack(0)/1e3
q = pd.read_pickle(lib.W+"/final.pkl").reset_index(); H = lib.held(); h = H[H.group=="wheat"]; fl = H[H.group=="wheat-flour"]; q = q[q.group=="wheat"]
EU = set("AUT BEL BGR CYP CZE DEU DNK ESP EST FIN FRA GRC HRV HUN IRL ITA LTU LUX LVA MLT NLD POL PRT ROU SVK SVN SWE".split())
def eu(y):
    e = set(EU)
    if y <= 2020: e.add("GBR")
    if y < 2013: e -= {"HRV"}
    if y < 2007: e -= {"BGR","ROU"}
    if y < 2004: e -= {"CYP","CZE","EST","HUN","LVA","LTU","MLT","POL","SVK","SVN"}
    return e
rows=[]
for y in range(2002,2025):
    a=h[h.year==y]; c=q[q.y==y]; f=fl[fl.year==y]; e=eu(y)
    out=lambda z: z[~(z.o.isin(e)&z.d.isin(e))]
    rows.append((y, out(a).t.sum()/1e6, out(a).t.sum()/1e6-out(c).out.sum()/1e3, out(f).t.sum()/1e6*1.368))
t=pd.DataFrame(rows,columns=["y","atlas","after","flour as grain"]).set_index("y")
u=x["TY Exports"]; t["USDA all"]=[(u.get(y-1)+u.get(y))/2 for y in t.index]; t["USDA grain"]=t["USDA all"]-t["flour as grain"]
t["before %"]=100*(t["atlas"]/t["USDA grain"]-1); t["after %"]=100*(t["after"]/t["USDA grain"]-1); t["closer"]=t["after %"].abs()<t["before %"].abs()
print(t.round(1).to_string()); print("closer:", int(t.closer.sum()), "of", len(t), "| mean absolute gap:", t[["before %","after %"]].abs().mean().round(1).to_dict(), "| mean gap:", t[["before %","after %"]].mean().round(1).to_dict())
