"""The sentences and figures that differ between two trees, for one JSON file each."""
import json, os, sys
A, B = sys.argv[1], sys.argv[2]
def J(r, p): return json.load(open(os.path.join(r, p), encoding="utf-8"))
def walk(x, y, path=()):
    if type(x) != type(y): yield path, x, y; return
    if isinstance(x, dict):
        for k in sorted(set(x) | set(y)): yield from walk(x.get(k), y.get(k), path + (k,))
    elif isinstance(x, list):
        if len(x) != len(y): yield path + ("len",), len(x), len(y)
        for i, (p, q) in enumerate(zip(x, y)): yield from walk(p, q, path + (i,))
    elif x != y: yield path, x, y
for f in sys.argv[3:]:
    d = list(walk(J(A, f), J(B, f)))
    print("=====", f, len(d), "differences; texts:")
    for p, x, y in d:
        if max(len(str(x)) if isinstance(x, str) else 0, len(str(y)) if isinstance(y, str) else 0) > 30:
            print("  ", "/".join(map(str, p)), "\n      -", str(x)[:420], "\n      +", str(y)[:420])
