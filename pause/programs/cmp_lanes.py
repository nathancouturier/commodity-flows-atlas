import json, os, sys, collections
A, B = sys.argv[1], sys.argv[2]
def J(r, p): return json.load(open(os.path.join(r, p), encoding="utf-8"))
gs = sorted(f[:-5] for f in os.listdir(A + "/data/freight/lanes") if f.endswith(".json"))
x = J(A, "data/freight/lanes/coal.json"); print({k: (type(v).__name__, len(v) if hasattr(v, "__len__") else v) for k, v in x.items()})
print(json.dumps(x["lanes"][0])[:900])
tot = collections.Counter()
for g in gs:
    a, b = J(A, f"data/freight/lanes/{g}.json"), J(B, f"data/freight/lanes/{g}.json")
    if a == b: continue
    la, lb = {l["id"]: l for l in a["lanes"]}, {l["id"]: l for l in b["lanes"]}
    gone, new = sorted(set(la) - set(lb)), sorted(set(lb) - set(la))
    ch = [i for i in la if i in lb and la[i] != lb[i]]
    keys = collections.Counter(k for i in ch for k in set(la[i]) | set(lb[i]) if la[i].get(k) != lb[i].get(k))
    print(f"{g}: {len(la)} lanes; gone {len(gone)} {gone[:12]}; new {len(new)} {new[:12]}; changed {len(ch)}; fields {dict(keys.most_common(12))}")
    print("   other keys that differ:", [k for k in a if k != "lanes" and a[k] != b.get(k)])
    tot["gone"] += len(gone); tot["new"] += len(new); tot["changed"] += len(ch)
print(dict(tot))
