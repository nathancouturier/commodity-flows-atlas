import pandas as pd, numpy as np
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
pd.set_option("display.width",260); pd.set_option("display.max_rows",300); pd.set_option("display.max_columns",40)
t=pd.read_pickle(S+"ct/table_2024.pkl"); print(type(t), list(getattr(t,"columns",[]))[:20], len(t)); print(t.head(3).to_string())
a24=pd.read_pickle(S+"ct/all_2024.pkl"); print(type(a24), list(getattr(a24,"columns",[]))[:30], len(a24)); print(a24.head(3).to_string())
