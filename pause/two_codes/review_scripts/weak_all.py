import pandas as pd, numpy as np, sys
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_rows",600); pd.set_option("display.max_columns",60); pd.set_option("display.max_colwidth",75)
for y in map(int,sys.argv[1:]):
    x=pd.read_pickle(S+f"ct/test_{y}.pkl")
    x["uvS"]=1000*x.Su/x.St; x["uvB"]=1000*x.Bu/x.Bt; x["vag"]=x[["Su","Bu"]].min(axis=1)/x[["Su","Bu"]].max(axis=1)
    w=x[x.agree<0.5].sort_values("t_out",ascending=False)
    print(y,"declarations over two times apart:",len(w),"rows, out",w.t_out.sum()/1e6,"Mt; value agrees within 2x in",(w.vag>=0.5).sum())
    print(w[["group","o","d","t_file","t_out","corr","St","Bt","agree","vag","uvS","uvB","Sk","Bk"]].head(14).round(2).to_string())
