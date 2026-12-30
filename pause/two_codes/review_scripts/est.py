import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",250); pd.set_option("display.max_rows",300); pd.set_option("display.max_columns",40)
L=pd.read_pickle(S+"ct/all_tests.pkl"); L["c"]=L["corr"]
fs=(L.Sest.fillna(0)/L.St.replace(0,np.nan)).fillna(0); fb=(L.Best.fillna(0)/L.Bt.replace(0,np.nan)).fillna(0)
big_s=L.St>=L.Bt
bigest=np.where(big_s,fs,fb); smallest=np.where(big_s,fb,fs)
L["bigest"]=bigest>.5; L["smallest"]=smallest>.5
keep=(L.c/L.hi-1).abs()<.02
print("rows",len(L)," weight of the larger declaration mostly estimated by UN Comtrade, the other one not:",(L.bigest&~L.smallest).sum(),"rows; of them the corrected tonnage keeps the estimated one (within 2%):",(L.bigest&~L.smallest&keep).sum(),"rows",round(L[L.bigest&~L.smallest&keep].c.sum()/1e6,1),"Mt")
w=L[L.bigest&~L.smallest&keep&(L.hi>1.5*L.lo)]; print("  and it is over 1.5 times the other side's own weight:",len(w),"rows",round(w.c.sum()/1e6,1),"Mt kept,",round((w.c-w.lo).sum()/1e6,1),"Mt above the other side")
print(w.sort_values("c",ascending=False)[["year","group","o","d","t_file","c","St","Bt","Su","Bu"]].head(15).round(0).to_string(index=False))
print("same for 2024:",len(w[w.year==2024])); print(w[w.year==2024].sort_values("c",ascending=False)[["group","o","d","t_file","c","St","Bt"]].round(0).to_string(index=False))
# rows more than two times apart, by year 2024
q=L[(L.agree<.5)]; print("over two times apart:",len(q),"rows",round(q.t_out.sum()/1e6,1),"Mt out; 2024:",(q.year==2024).sum(),round(q[q.year==2024].t_out.sum()/1e6,2))
print(q[q.year==2024].sort_values("t_out",ascending=False)[["group","o","d","t_file","c","St","Bt"]].head(14).round(0).to_string(index=False))
# further from the exporter's or the larger declaration
m=(L.St+L.Bt)/2; z=L[(L.c-m).abs()>(L.t_file-m).abs()+1]; print("further from the mean of the two:",len(z)); print(z[["year","group","o","d","t_file","c","St","Bt"]].round(0).to_string(index=False))
# pattern: the corrected tonnage is the smaller declaration although the two are over 20% apart
s=L[((L.c/L.lo-1).abs()<.02)&(L.agree<.8)]; print("corrected keeps the SMALLER of two declarations over 20% apart:",len(s),"rows",round(s.t_out.sum()/1e6,1),"Mt out; 2024:",(s.year==2024).sum())
print(s.sort_values("t_out",ascending=False)[["year","group","o","d","t_file","c","St","Bt"]].head(14).round(0).to_string(index=False))
