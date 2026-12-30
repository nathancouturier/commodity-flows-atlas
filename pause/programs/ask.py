"""Further requests of the same sitting, with the classes and the limits of the repository's own reader. The ledger counts every request, retries included, from the 23 already made.
usage: ask.py <name>|<periods, comma>|<codes, comma> [...]"""
import json, os, sys
ROOT = "/home/user/commodity-flows-atlas"
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade")); sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import fetch_comtrade_mirror as F, fetch_comtrade as FC
LEDGER = "/tmp/claude-0/s/650470632771/scratchpad/requests_made.txt"
made = int(open(LEDGER).read()) if os.path.exists(LEDGER) else 23
left = FC.MAX_REQUESTS - made
print("made so far", made, "left", left, flush=True)
if left < 1: sys.exit("no request left in this sitting")
s = F.Sitting(cap=left)
try:
    for spec in sys.argv[1:]:
        name, periods, codes = spec.split("|")
        p = F.path_of(F.RAW_DIR, name)
        if os.path.exists(p):
            print(name, "on disk, not asked"); continue
        doc = s.get(name, F.DATA_URL, [("period", periods), ("cmdCode", codes), ("flowCode", "M,X")] + [(k, v) for k, v in FC.FILTERS])
        rows = F.usable(doc)
        with open(p, "w", encoding="utf-8") as f: json.dump(doc, f)
        print(name, len(rows), "rows, %.1f s" % s.table[-1][3], flush=True)
except (FC.Stop, FC.Shape) as e:
    print("stopped:", type(e).__name__, e)
finally:
    open(LEDGER, "w").write(str(made + s.made))
    print("requests of the sitting in all:", made + s.made)
