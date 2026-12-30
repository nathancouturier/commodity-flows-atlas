import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",260); pd.set_option("display.max_rows",300); pd.set_option("display.max_columns",40)
x=pd.read_pickle(S+"ct/all_tests2.pkl"); x["c"]=x.t_file-x.t_out
x["lo"]=x[["St","Bt"]].min(axis=1); x["hi"]=x[["St","Bt"]].max(axis=1); x["mid"]=(x.St+x.Bt)/2
d=lambda a,b:(np.log(a/b)).abs()
def dist(v,lo,hi): return np.where(v<lo,np.log(lo/v),np.where(v>hi,np.log(v/hi),0.0))
x["f_mid"]=(x.t_file-x.mid).abs(); x["c_mid"]=(x.c-x.mid).abs()
w=x[x.c_mid>x.f_mid*1.0001]; print("further from the mean of the two than the file:",len(w)); print(w[["year","group","o","d","t_file","c","St","Bt"]].round(0).to_string(index=False))
x["f_out"]=dist(x.t_file,x.lo,x.hi); x["c_out"]=dist(x.c,x.lo,x.hi)
w2=x[x.c_out>x.f_out+1e-9]; print("further outside the range of the two declarations than the file:",len(w2)); print(w2.sort_values("c_out",ascending=False)[["year","group","o","d","t_file","c","St","Bt","f_out","c_out"]].round(3).head(15).to_string(index=False))
print("file inside the range of the two (within 0.1%) though corrected:",((x.f_out<.001)).sum())
print(x[x.f_out<.001][["year","group","o","d","t_file","c","St","Bt"]].round(0).to_string(index=False))
# corrected below BOTH declarations by more than 1%
b=x[x.c<.99*x.lo]; print("below both by more than 1%:",len(b),"Mt short",round((b.lo-b.c).sum()/1e6,3)); print(b[["year","group","o","d","t_file","c","St","Bt"]].round(0).to_string(index=False))
v=x[(x.year==2008)&(x.o=="VNM")&(x.d=="MYS")]; print(v[["seller_codes","buyer_codes","Sk","Bk"]].to_string())
