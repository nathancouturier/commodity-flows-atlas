import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",300); pd.set_option("display.max_rows",400); pd.set_option("display.max_colwidth",70)
L=pd.read_pickle(S+"ct/all_tests.pkl")
L["db"]=L.t_file-L.hi; L["da"]=(L["corr"]-L.hi).abs()
w=L[L.da>L.db].copy()
print("rows",len(L),"| corrected further from the LARGER declaration than the file:",len(w),"rows",w.t_file.sum()/1e6,"Mt in the file,",w.t_out.sum()/1e6,"Mt taken out")
L["lb"]=(L.t_file-L.lo).abs(); L["la"]=(L["corr"]-L.lo).abs(); print("corrected further from the SMALLER declaration than the file:",(L.la>L.lb+1).sum())
m=(L.St+L.Bt)/2; print("further from the mean of the two:",((L["corr"]-m).abs()>(L.t_file-m).abs()+1).sum())
w["over"]=w.t_file/w.hi-1; w["under"]=w["corr"]/w.hi-1; w["uvhi"]=np.where(w.St>=w.Bt,1000*w.Su/w.St,1000*w.Bu/w.Bt); w["uvlo"]=np.where(w.St<w.Bt,1000*w.Su/w.St,1000*w.Bu/w.Bt)
print(w.sort_values("t_out",ascending=False)[["year","group","o","d","t_file","t_out","corr","St","Bt","over","under","uvhi","uvlo","Sest","Best"]].head(60).round(2).to_string())
w.to_pickle(S+"further.pkl")
print(w.groupby("group").agg(n=("t_out","size"),out=("t_out","sum")))
