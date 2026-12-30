import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_rows",600); pd.set_option("display.max_columns",60); pd.set_option("display.max_colwidth",80)
x=pd.read_pickle(S+"ct/test_2024.pkl")
x["uvS"]=1000*x.Su/x.St; x["uvB"]=1000*x.Bu/x.Bt
w=x[x.agree<0.55].sort_values("t_out",ascending=False)
print(len(w)); print(w[["group","o","d","t_file","t_out","corr","St","Bt","agree","uvS","uvB","Sk","Bk"]].round(2).to_string())
# sums of the two sides by value for all rows: ratio of values
x["va"]=x[["Su","Bu"]].min(axis=1)/x[["Su","Bu"]].max(axis=1)
print(x.va.describe(percentiles=[.1,.25,.5,.75,.9]))
