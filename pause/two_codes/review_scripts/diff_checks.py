import pickle, sys, difflib, collections, json
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
T=S+"tree/"; sys.path.insert(0,T+"pipeline"); sys.path.insert(0,T+"pipeline/trade")
r=pickle.load(open(S+"checks_two.pkl","rb"))
(fb,cb),(fa,ca)=r["before"],r["after"]
def cnt(f): return collections.Counter((x["check"],x["level"]) for x in f)
b,a=cnt(fb),cnt(fa)
print("findings by check and level: before / after")
for k in sorted(set(a)|set(b)): print("  ",k,b.get(k,0),a.get(k,0), "" if b.get(k,0)==a.get(k,0) else "<")
tb={(x["check"],x["text"]) for x in fb}; ta={(x["check"],x["text"]) for x in fa}
for ck in ("K1","K2","K3","K4","K5","K6","K7","K8","K9","K10","K11","K12","K13","K14","K15"):
    g=[t for c,t in tb-ta if c==ck]; n=[t for c,t in ta-tb if c==ck]
    if g or n:
        print("==",ck,"gone or changed",len(g),"new",len(n))
        for t in sorted(g)[:14]: print("   -",t[:260])
        for t in sorted(n)[:14]: print("   +",t[:260])
print("caveats that change:")
for k in sorted(set(cb)|set(ca)):
    x,y=json.dumps(cb.get(k),sort_keys=True),json.dumps(ca.get(k),sort_keys=True)
    if x!=y:
        print("##",k)
        if k not in ca or k not in cb: print("   only in","after" if k in ca else "before", (ca.get(k) or cb.get(k))["text"][:300]); continue
        for f in ("text","short","partners"):
            if cb[k].get(f)!=ca[k].get(f): print("  ",f,"\n     before:",cb[k].get(f),"\n     after :",ca[k].get(f))
        if "sum" in cb[k]: print("   sum before",cb[k]["sum"],"\n   sum after ",ca[k]["sum"])
        for p in cb[k].get("pairs",{}):
            if cb[k]["pairs"][p]!=ca[k].get("pairs",{}).get(p): print("   pair",p,"\n     before:",cb[k]["pairs"][p],"\n     after :",ca[k].get("pairs",{}).get(p))
