"""The declarations by six-digit code as the two tables that cuts.py, pairs_all.py and declared.py read: codes_2024.pkl (the seven cargoes less sulphur, 2024) and A_all.pkl (coal, wheat, phosphate rock and sulphur, 2002 to 2024)."""
import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, pandas as pd, years as Y
SIX = {"2701":"coal","2702":"coal","1001":"wheat","2510":"phosphate-rock","7204":"ferrous-scrap","7203":"dri","1511":"palm-oil"}
c = lib.flat("codes_2024.csv.gz"); c["group"] = c["code"].str[:4].map(SIX); c.to_pickle(lib.W+"/codes_2024.pkl")
f = lib.flat(); s = f[f["code"].isin(["2503","2802"])].copy(); s["group"] = "sulphur"      # sulphur has four digits in the yearly reading: both headings are asked for there
a = pd.concat([Y.load(["codesA_old.csv.gz", "codesA_2020_2023.csv.gz"]), c[c["group"].isin(["coal","wheat","phosphate-rock"])], s], ignore_index=True)
a.to_pickle(lib.W+"/A_all.pkl"); print(len(c), len(a))
