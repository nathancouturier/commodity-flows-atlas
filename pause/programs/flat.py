"""The answers of a reading as one compact table: a row for each declaration (flow, reporter, partner, code): kg, the value of rows with a weight, that of rows without, estimated.
usage: flat.py <raw dir> <out csv.gz> <name pattern> [workers]"""
import csv, glob, gzip, json, os, sys
from concurrent.futures import ProcessPoolExecutor
ROOT = "/home/user/commodity-flows-atlas"
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade")); sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import fetch_comtrade_mirror as F

def one(path):
    iso = F.names()
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    rows = F.usable(doc)
    out, odd = [], 0
    for r in rows:
        if r["partner2Code"] != 0 or r["motCode"] != 0 or r["customsCode"] != "C00" or r["flowCode"] not in ("M", "X"):
            odd += 1
            continue
        rep, par = iso.get(r["reporterCode"]), "W00" if r["partnerCode"] == 0 else iso.get(r["partnerCode"])
        if not rep or not par:
            continue
        w = r["netWgt"]
        out.append((str(r["period"]), r["flowCode"], rep, par, str(r["cmdCode"]), w if isinstance(w, (int, float)) else "", r["primaryValue"] or 0, int(bool(r["isNetWgtEstimated"])), r.get("classificationCode") or ""))
    return os.path.basename(path), len(rows), odd, out

if __name__ == "__main__":
    raw, dest, pat = sys.argv[1:4]
    paths = sorted(glob.glob(os.path.join(raw, pat)))
    with ProcessPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 3) as ex, gzip.open(dest, "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["y", "flow", "rep", "par", "code", "kg", "usd", "est", "cls"])
        for name, n, odd, out in ex.map(one, paths):
            w.writerows(out); print(name, n, "rows, not asked:", odd, "kept:", len(out))
