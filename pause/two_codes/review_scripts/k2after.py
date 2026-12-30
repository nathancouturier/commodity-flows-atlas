import pickle, sys, pandas as pd
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"; T=S+"tree/"; sys.path.insert(0,T+"pipeline"); sys.path.insert(0,T+"pipeline/trade")
r=pickle.load(open(S+"checks_two.pkl","rb")); fa=r["after"][0]; fb=r["before"][0]
l=pd.read_csv(S+"two_codes.csv").set_index(["year","group","o","d"])
print([k for k in fa[0].keys()], [x for x in fa if x["check"]=="K2"][0])
for x in fa:
    if x["check"]=="K2":
        k=(x.get("year"),x.get("group"),x.get("o"),x.get("d"))
        print("LIST" if k in l.index else "    ",k,x["text"][:200])
print("--- K7/K8/K6 findings that are new after")
a={(x["check"],x.get("year"),x.get("group"),x.get("o"),x.get("d"),x.get("country"),x.get("side")) for x in fb}
for x in fa:
    if x["check"] in("K6","K7","K8","K4","K10","K15") and (x["check"],x.get("year"),x.get("group"),x.get("o"),x.get("d"),x.get("country"),x.get("side")) not in a: print(x["check"],x["text"][:300])
