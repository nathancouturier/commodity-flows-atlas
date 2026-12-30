"""The rows of the BACI archive for the atlas's groups that hold more than one HS 1992 code, by code: year, group, hs6, o, d, t, musd.
usage: baci6.py <zip> <out dir> <year> [...]"""
import os, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
ROOT = "/home/user/commodity-flows-atlas"
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade")); sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import pandas as pd
from hs_map import HS
import comtrade_mirror as CM

def codes():
    out = {}
    for g in CM.CODES:
        for c in HS.get(g, []):
            if not c.endswith("*"): out[c] = g
    return out

def one(a):
    zpath, out, year = a
    z = zipfile.ZipFile(zpath)
    n = next(x for x in z.namelist() if f"_Y{year}_" in x)
    cc = pd.read_csv(z.open(next(x for x in z.namelist() if x.startswith("country_codes"))), dtype=str)
    iso = {int(k): v for k, v in zip(cc["country_code"], cc["country_iso3"])}
    m = codes(); keep = {int(c): (c, g) for c, g in m.items()}
    parts = []
    for ch in pd.read_csv(z.open(n), dtype={"i": "int32", "j": "int32", "k": "int32", "v": "float64"}, usecols=["i", "j", "k", "v", "q"], na_values=["NA", "           NA"], chunksize=3_000_000, skipinitialspace=True):
        steel = ch["k"].between(720600, 722999)
        parts.append(ch[ch["k"].isin(keep) | steel])
    d = pd.concat(parts)
    d["q"] = pd.to_numeric(d["q"], errors="coerce")
    d["group"] = d["k"].map(lambda k: keep[k][1] if k in keep else "steel")
    d["hs6"] = d["k"].map(lambda k: "%06d" % k)
    d["o"], d["d"] = d["i"].map(iso).replace("S19", "TWN"), d["j"].map(iso).replace("S19", "TWN")
    d["year"] = year
    d = d.rename(columns={"q": "t", "v": "kusd"})[["year", "group", "hs6", "o", "d", "t", "kusd"]]
    d.to_pickle(os.path.join(out, f"baci6_{year}.pkl"))
    return year, len(d)

if __name__ == "__main__":
    zpath, out = sys.argv[1:3]
    with ProcessPoolExecutor(3) as ex:
        for y, n in ex.map(one, [(zpath, out, int(y)) for y in sys.argv[3:]]):
            print(y, n, flush=True)
