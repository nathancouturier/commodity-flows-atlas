import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
L=pd.read_pickle(S+"ct/all_tests.pkl"); L["hi"]=L[["St","Bt"]].max(axis=1); L["lo"]=L[["St","Bt"]].min(axis=1)
print("rows",len(L),"file above BOTH declarations by 1% or more:",(L.t_file>1.01*L.hi).sum()," Mt",round((L.t_file-L.hi).clip(lower=0).sum()/1e6,1)); print("file inside or below the range:",(L.t_file<=1.001*L.hi).sum())
c=L.t_file-L.t_out; print("corrected between the two declarations within 1% on each side:",((c>=.99*L.lo)&(c<=1.01*L.hi)).sum(),"of",len(L))
y=L[L.year==2024]; cy=y.t_file-y.t_out; print("2024: within 1% of the range",((cy>=.99*y.lo)&(cy<=1.01*y.hi)).sum(),"of",len(y)); far=y.agree<.5; print("2024 at most two times apart:",(~far).sum(),"rows",round(y.t_out[~far].sum()/1e6,2),"Mt; more:",far.sum(),round(y.t_out[far].sum()/1e6,2))
