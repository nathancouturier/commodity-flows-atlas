"""The counts of METHODOLOGY.md that depend on the ports of the lanes, computed from the files."""
import json, glob, subprocess, os, sys
R = sys.argv[1]; os.chdir(R)
def old(p): return json.loads(subprocess.run(["git", "show", "b4b8bc41:" + p], capture_output=True, text=True).stdout)
new = json.load(open("data/freight/chokepoints.json")); was = old("data/freight/chokepoints.json")
E = lambda l: {(c["id"], e["p"]) for c in l for e in (c.get("estimates") or [])}
print("entries", len(E(was)), len(E(new)), "in", sorted(E(new) - E(was)), "out", sorted(E(was) - E(new)), "passages", sum(bool(c.get("estimates")) for c in new))
pairs = 0
for f in glob.glob("data/freight/pairs/*.json"): pairs += len(json.load(open(f)).get("coasts", {}))
drawn = [x for f in glob.glob("data/freight/lanes/*.json") for x in json.load(open(f))["lanes"] if "drawn" in x]
print("pairs with coasts", pairs, "| lanes with drawn", len(drawn), "| of them without coasts", sum("coasts" not in x for x in drawn))
n = u = 0
for f in glob.glob("data/freight/lanes/*.json"):
    for x in json.load(open(f))["lanes"]:
        if x["set"] in ("main", "mixed"): n += 1; u += any(c.startswith("?") for c in x["load"] + x["discharge"])
print("main lanes", n, "with an unknown port", u)
