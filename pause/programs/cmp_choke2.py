import json, os, sys
A, B = sys.argv[1], sys.argv[2]
def J(r, p): return json.load(open(os.path.join(r, p), encoding="utf-8"))
a, b = J(A, "data/freight/chokepoints.json"), J(B, "data/freight/chokepoints.json")
print(type(a), list(a)[:5] if isinstance(a, dict) else (len(a), list(a[0])))
rows = a if isinstance(a, list) else a.get("chokepoints") or list(a.values())
rb = b if isinstance(b, list) else b.get("chokepoints") or list(b.values())
e = rows[0]["estimates"]; print(type(e), (e[0] if isinstance(e, list) else list(e.items())[0]))
n = tot = 0
for x, y in zip(rows, rb):
    assert x["id"] == y["id"]
    ka = {(i.get("group") or i.get("p") or i.get("k"), i.get("k")): i for i in x.get("estimates") or []}; kb = {(i.get("group") or i.get("p") or i.get("k"), i.get("k")): i for i in y.get("estimates") or []}
    for k in ka:
        if k not in kb: print("gone", x["id"], k); continue
        u, v = ka[k]["f"]["v"], kb[k]["f"]["v"]; tot += 1
        if abs(u - v) >= 0.1: n += 1
        if abs(u - v) >= 1: print(x["id"], k, u, "->", v)
    for k in kb:
        if k not in ka: print("new", x["id"], k, kb[k]["f"]["v"])
print("shares", tot, "changed by 0.1 point or more", n)
