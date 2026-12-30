import sys, pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",330); pd.set_option("display.max_columns",60)
d=pd.read_pickle(S+"eia_cmp2.pkl")
for s,c in [a.split(":") for a in sys.argv[1:]]:
    x=d[(d.side==s)&(d.c==c)].set_index("y")[["before","after","eia"]]
    print(s,c); print(x.T.round(1).to_string())
