import json, os, sys
A, B = sys.argv[1], sys.argv[2]
def J(r, p): return json.load(open(os.path.join(r, p), encoding="utf-8"))
for f in ("routes.json", "routes.geo.json", "ports.json", "chokepoint-lanes.json", "vessel-classes.json", "caveats.json"):
    a, b = J(A, "data/freight/" + f), J(B, "data/freight/" + f)
    if isinstance(a, list):
        ka, kb = {x.get("id"): x for x in a}, {x.get("id"): x for x in b}
        print(f, len(a), len(b), "gone", sorted(set(ka) - set(kb))[:10], "new", sorted(set(kb) - set(ka))[:10], "changed", sum(ka[i] != kb[i] for i in ka if i in kb))
    else:
        print(f, "dict", [k for k in a if a[k] != b.get(k)][:30], [k for k in b if k not in a][:10])
