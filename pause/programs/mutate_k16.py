"""Small wrong changes to the check, one at a time, in a copy of the repository: each must make a test fail."""
import os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT, WORK = sys.argv[1], sys.argv[2]
CM, CK, FE = "pipeline/trade/comtrade_mirror.py", "pipeline/trade/checks.py", "pipeline/trade/fetch_comtrade_mirror.py"
M = [
 ("sum: tolerance ten times wider", CM, "SUM = 0.02 ", "SUM = 0.2 "),
 ("sum: no lower limit on the smaller part", CM, "min(a, b) >= SUM_PART * max(a, b) and abs", "abs"),
 ("above: any figure over the larger declaration", CM, "held >= ABOVE * max(a, b) and", "held >= max(a, b) and"),
 ("above: no floor", CM, "and held - max(a, b) >= FLOOR_KT\n\n\ndef is_sum", "\n\n\ndef is_sum"),
 ("too_high: signs joined by and", CM, "(above(held, a, b) or is_sum(held, a, b))", "(above(held, a, b) and is_sum(held, a, b))"),
 ("too_high: no smallest pair", CM, "held - max(a, b) >= PAIR_KT and (", "("),
 ("codes of durum wheat not joined to the 1992 one", CM, '"100111": "100110", "100119": "100110"', '"100111": "100110"'),
 ("shared: over the larger declaration", CM, "least = min(sum(of.values())", "least = max(sum(of.values())"),
 ("check: every pair is a flag", CK, '"level": "flag" if apart or whole else "watch"', '"level": "flag"'),
 ("check: too much over the smaller declaration", CK, '"excess": round((now - max(a, b)) / 1e3, 4)', '"excess": round((now - min(a, b)) / 1e3, 4)'),
 ("check: keeps a pair that the customs file has corrected", CK, "if not CM.too_high(now, a, b):\n                continue", "if False:\n                continue"),
 ("check: an estimate of the atlas is given to CEPII BACI", CK, "(g, o, d) in estimated", "False"),
 ("check: silent when the customs file is another one", CK, "if found and abs(", "if False and abs("),
 ("check: not run", CK, 'do("K16", k16, df, year, mirror)', "pass"),
 ("reading: the pairs keep every code", FE, "MINOR_CODE = 0.01", "MINOR_CODE = 0.0"),
 ("codes of the other wheats not joined to the 1992 one", CM, '"100191": "100190", "100199": "100190"', '"100191": "100190"'),
 ("check: the pair is read under the other direction", CK, 'held.get((g, o, d), 0.0)', 'held.get((g, d, o), 0.0)'),
 ("reading: the seller and the buyer are swapped", FE, '"seller_codes"', '"buyer_codes"'),
]
def one(job):
    n, (name, path, old, new) = job
    d = os.path.join(WORK, f"m{n % 3}")
    p = os.path.join(d, path); s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        return f"?? {name}: the text stands {s.count(old)} times"
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    try:
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "pipeline/tests", "-p", "test_two_codes.py"], cwd=d, capture_output=True, text=True)
    finally:
        open(p, "w", encoding="utf-8").write(s)
    return f"{'caught ' if r.returncode else 'MISSED '} {name}: {r.stderr.strip().splitlines()[-1]}"
def lane(k):
    return [one((n, m)) for n, m in enumerate(M) if n % 3 == k]
with ThreadPoolExecutor(3) as ex:
    for out in ex.map(lane, range(3)):
        print("\n".join(out))
