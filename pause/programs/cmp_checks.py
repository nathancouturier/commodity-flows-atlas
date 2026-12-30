import json, os, sys, collections
A, B = sys.argv[1], sys.argv[2]
def J(r, p): return json.load(open(os.path.join(r, p), encoding="utf-8"))
a, b = J(A, "pipeline/cache/trade_checks.json")["findings"], J(B, "pipeline/cache/trade_checks.json")["findings"]
def key(r): return (r["check"], r.get("group"), r.get("country"), r.get("side"), r.get("o"), r.get("d"), r.get("year"), r.get("kind"), r.get("id"))
ka, kb = {key(r): r for r in a}, {key(r): r for r in b}
for name, x, y in (("findings that go", ka, kb), ("findings that come", kb, ka)):
    ks = [k for k in x if k not in y and k[0] not in ("K9",)]
    print("==", name, len(ks), dict(collections.Counter(k[0] for k in ks)))
    for k in ks:
        if k[0] != "K16": print("  ", x[k].get("level"), x[k]["text"][:330])
ch = [k for k in ka if k in kb and ka[k] != kb[k] and k[0] not in ("K9","K16")]
print("== findings whose figures change", len(ch), dict(collections.Counter(k[0] for k in ch)))
for k in ch: print("  ", ka[k]["text"][:200], "\n     ->", kb[k]["text"][:200])
