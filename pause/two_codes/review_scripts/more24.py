import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_rows",600); pd.set_option("display.max_columns",60); pd.set_option("display.max_colwidth",95)
x=pd.read_pickle(S+"ct/test_2024.pkl")
x["sumr"]=x.t_file/(x.St+x.Bt)
q=x[x.sumr>1.02].sort_values("t_file",ascending=False)
print("file above the sum of both declarations:",len(q)); print(q[["group","o","d","t_file","t_out","corr","St","Bt","sumr","Sk","Bk"]].round(2).to_string())
# larger t_out than the smaller declaration: impossible as "one of the two declarations"
z=x[x.t_out>1.02*x.lo].sort_values("t_out",ascending=False)
print("taken out more than the smaller declaration:",len(z)); print(z[["group","o","d","t_file","t_out","corr","St","Bt"]].round(0).to_string())
print("estimated weights by UN Comtrade: rows where over half of a side is estimated")
e=x[(x.Sest.fillna(0)>0.5*x.St)|(x.Best.fillna(0)>0.5*x.Bt)].sort_values("t_file",ascending=False)
print(len(e), e.t_out.sum()/1e6); print(e[["group","o","d","t_file","t_out","corr","St","Bt","Sest","Best"]].round(0).head(60).to_string())
for k in (("ferrous-scrap","GBR","USA"),("sulphur","JPN","TWN"),("sulphur","KOR","TWN"),("coal","AUS","MYS"),("phosphate-rock","MAR","IND"),("phosphate-rock","TGO","IND"),("coal","USA","MAR"),("coal","KAZ","MAR")):
    r=x[(x.group==k[0])&(x.o==k[1])&(x.d==k[2])].iloc[0]
    print(k, {c:r[c] for c in ("t_file","usd_file","t_out","usd_out","St","Bt","Su","Bu","Sest","Best","Sk","Bk","Sku","Bku")})
