import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_columns",60); pd.set_option("display.max_colwidth",120)
x=pd.read_pickle(S+"ct/all_2024.pkl")
for k in (("ferrous-scrap","TUR","ESP"),("coal","GBR","USA"),("ferrous-scrap","GBR","NLD"),("ferrous-scrap","HUN","FRA"),("palm-oil","BEL","DEU"),("coal","USA","THA"),("coal","FRA","BEL"),("wheat","LTU","AGO"),("wheat","USA","GUY"),("coal","TUR","KWT")):
    r=x[(x.group==k[0])&(x.o==k[1])&(x.d==k[2])].iloc[0]
    print(k,"file t",r.t0,"usd",r.usd,"| S",r.St,r.Su,"| B",r.Bt,r.Bu); print("   S codes t",r.Sk,"usd",r.Sku); print("   B codes t",r.Bk,"usd",r.Bku)
