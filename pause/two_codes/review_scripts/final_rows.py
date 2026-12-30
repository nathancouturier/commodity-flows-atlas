import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",260); pd.set_option("display.max_rows",300); pd.set_option("display.max_columns",40)
l=pd.read_csv(S+"two_codes.csv").set_index(["year","group","o","d"]).sort_index()
al=pd.read_pickle(S+"ct/all_tests2.pkl").set_index(["year","group","o","d"]).sort_index()
R="/home/user/commodity-flows-atlas/pipeline/cache/"
m=pd.read_csv(R+"metcoal_pairs.csv"); e=m[m.src=="eia-coal"]
print(e.coal_type.unique(), e.kind.unique())
e=e.groupby(["o","d","year","coal_type"]).tonnes.sum().unstack("coal_type")
q=m[m.src=="qld-coal-sales"].groupby(["o","d","year","coal_type"]).tonnes.sum().unstack("coal_type")
rows=[(2020,"coal","RUS","NLD"),(2024,"sulphur","SAU","MAR"),(2017,"coal","USA","BRA"),(2018,"coal","USA","BRA"),(2024,"coal","KAZ","IND"),(2015,"coal","USA","IND"),(2014,"coal","USA","JAM"),
(2011,"coal","AUS","IND"),(2017,"sulphur","BHR","IND"),(2024,"coal","USA","MAR"),(2023,"coal","USA","MAR"),(2023,"wheat","FRA","AGO"),(2021,"wheat","FRA","AGO"),(2023,"wheat","LVA","AGO"),
(2021,"ferrous-scrap","GBR","IDN"),(2023,"phosphate-rock","EGY","IDN"),(2021,"wheat","SWE","IRL"),(2024,"coal","ZAF","KWT"),(2024,"coal","KAZ","BEL"),(2024,"coal","COL","NLD"),(2024,"wheat","UKR","LBN"),(2024,"coal","AUS","IND"),(2024,"coal","PHL","CHN")]
for k in rows:
    if k not in l.index: print(k,"NOT IN LIST"); continue
    r=l.loc[k]; c=r.t_file-r.t_out
    s=f"{k} file {r.t_file:,.0f} corrected {c:,.0f} out {r.t_out:,.0f} usd/t {1000*r.usd_file/r.t_file:.0f} -> {1000*(r.usd_file-r.usd_out)/c:.0f}"
    if k in al.index:
        a=al.loc[k]; a=a if isinstance(a,pd.Series) else a.iloc[0]
        s+=f" | seller {a.St:,.0f} buyer {a.Bt:,.0f}  value seller {a.Su:,.0f} buyer {a.Bu:,.0f}  est {a.Sest}/{a.Best}"
    if k[1]=="coal" and (k[2],k[3],k[0]) in e.index: s+=" | EIA "+", ".join(f"{n}={v:,.0f}" for n,v in e.loc[(k[2],k[3],k[0])].dropna().items())
    if k[1]=="coal" and (k[2],k[3],k[0]) in q.index: s+=" | QLD "+", ".join(f"{n}={v:,.0f}" for n,v in q.loc[(k[2],k[3],k[0])].dropna().items())
    print(s)
x=al.copy(); x["lo"]=x[["St","Bt"]].min(axis=1); x["hi"]=x[["St","Bt"]].max(axis=1); x["c"]=x.t_file-x.t_out
o=x[(x.c<.95*x.lo)|(x.c>1.05*x.hi)]
print("outside by more than 5%:",len(o),"of",len(x)); print(o[["t_file","c","St","Bt"]].round(0).to_string())
y=x.loc[2024]; print("2024 rows",len(y),"outside",((y.c<.95*y.lo)|(y.c>1.05*y.hi)).sum(),"both sides declare",((y.St>0)&(y.Bt>0)).sum())
z=x[(x.t_out>1.0005*x.lo)]; print("rows where more goes out than the smaller declaration:",len(z),"Mt",round(z.t_out.sum()/1e6,2)); zz=z.loc[2024] if 2024 in z.index.get_level_values(0) else None
print(zz[["t_file","t_out","c","St","Bt"]].sort_values("t_out",ascending=False).head(12).round(0).to_string() if zz is not None else "none in 2024")
