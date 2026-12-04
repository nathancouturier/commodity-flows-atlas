"""No ranking of the builders may depend on the machine.

A pandas sort on one key uses numpy's default sort, which is not stable and which numpy implements differently according to the
processor (AVX-512, AVX2 or neither): rows with equal values come out in another order on another machine, and a cut of "the twenty
largest" that falls among equal values then publishes other rows. The same holds for a `set` of strings (its order changes from one
run to the next) and for a directory listing. The rule of the builders: every pandas sort names kind="stable", and a ranking that
reaches a published file has keys that make its order total.

Run: .venv/bin/python -I -B -m unittest discover -s pipeline/tests -p "test_sort_order.py"
"""
import ast
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PIPELINE = os.path.join(ROOT, "pipeline")

SORTS = {"sort_values", "sort_index", "argsort"}
BANNED = {"nlargest", "nsmallest"}
# numpy's sorts: refused as attributes of the module, and refused as bare names, whose calls the scan would not see
NUMPY_SORTS = {"sort", "argsort", "lexsort", "partition", "argpartition"}


def _sources():
    for base, dirs, files in os.walk(PIPELINE):
        dirs[:] = sorted(d for d in dirs if d not in ("tests", "cache", "__pycache__") and not d.startswith("."))
        if os.path.abspath(base) == os.path.join(PIPELINE, "tests"):
            continue
        for f in sorted(files):
            if f.endswith(".py"):
                yield os.path.join(base, f)


def faults_in(source, name="<source>"):
    """The calls of `source` (text) that break the rule: [(name, line, why)]."""
    out = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "numpy":
            for a in node.names:
                if a.name in NUMPY_SORTS:
                    out.append((name, node.lineno, f"{a.name} imported from numpy by its bare name: its calls escape this scan, and it orders equal values by the processor"))
            continue
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        attr = node.func.attr
        owner = node.func.value
        if attr in SORTS:
            kinds = [k for k in node.keywords if k.arg == "kind"]
            if not (kinds and isinstance(kinds[0].value, ast.Constant) and kinds[0].value.value == "stable"):
                out.append((name, node.lineno, f'{attr} does not name kind="stable": the default sort orders equal values by the processor'))
        elif attr in BANNED or (attr in NUMPY_SORTS and isinstance(owner, ast.Name) and owner.id in ("np", "numpy")):
            out.append((name, node.lineno, f"{attr} is not stable: it orders equal values by the processor"))
    return sorted(out)


class TheRuleInTheSource(unittest.TestCase):
    def test_every_sort_is_stable(self):
        found = []
        n = 0
        for path in _sources():
            n += 1
            with open(path, encoding="utf-8") as f:
                found += faults_in(f.read(), os.path.relpath(path, ROOT))
        self.assertGreater(n, 50, "the scan found almost no source file")
        self.assertEqual(found, [], "\n" + "\n".join(f"{p}:{line}: {why}" for p, line, why in found))

    def test_the_scan_names_file_and_line(self):
        src = "import pandas as pd\n\nx = d.sort_values('t', ascending=False)\ny = d.sort_values('t', kind='stable')\nz = s.argsort()\nw = np.sort(a)\nv = s.nlargest(3)\n"
        got = faults_in(src, "a.py")
        self.assertEqual([(p, line) for p, line, _ in got], [("a.py", 3), ("a.py", 5), ("a.py", 6), ("a.py", 7)])
        self.assertTrue(all("processor" in why for _, _, why in got))

    def test_a_stable_sort_passes(self):
        self.assertEqual(faults_in("a = d.sort_values(['t', 'o'], kind='stable')\nb = d.sort_index(kind='stable')\nc = s.argsort(kind='stable')\n"), [])
        self.assertEqual(len(faults_in("a = d.sort_values('t', kind='quicksort')\n")), 1)

    def test_a_sort_of_numpy_under_a_bare_name_is_refused(self):
        got = faults_in("from numpy import argsort, array\nimport numpy as np\norder = argsort(x)\nk = np.lexsort((a, b))\n", "b.py")
        self.assertEqual([(p, line) for p, line, _ in got], [("b.py", 1), ("b.py", 4)])
        self.assertEqual(faults_in("from numpy import array, isnan\n"), [])

    def test_the_two_cuts_of_the_main_flows_share_one_total_order(self):
        """The Main flows of a page and the thermal-coal pairs that the Metallurgical coal page counts among them are cut by one order,
        tonnes, then the larger declared value, then the two codes: with another order the second could name a pair that the first
        does not show. The mechanism test below runs the first cut; this one holds the second to the same keys."""
        with open(os.path.join(PIPELINE, "commodities", "build_commodities.py"), encoding="utf-8") as f:
            src = f.read()
        cut = 'sort_values(["t", "usd", "o", "d"], ascending=[False, False, True, True], kind="stable").head(NFLOWS)'
        self.assertEqual(src.count(".head(NFLOWS)"), 2, "the cuts of the twenty main flows: Baci.flows and met_coal_flows")
        self.assertEqual(src.count(cut), 2, "both cuts of the twenty main flows sort by tonnes, the larger value, then the two codes")


# What a child process runs: the builders' own functions on a frame with ties, in an order given by its seed. It prints the rankings.
CHILD = r'''
import json, sys
import numpy as np
import pandas as pd
print("STARTED", flush=True)  # numpy and pandas run on this machine under this setting: what fails after this line is a fault of the code
root, shuffle = sys.argv[1], int(sys.argv[2])
for sub in ("commodities", "trade", "freight", "common"):
    sys.path.insert(0, root + "/pipeline/" + sub)
import build_commodities as B
import metals as M

rng = np.random.default_rng(11)
codes = sorted(B.ISO_SET - set(B.EXTRA_CODES))
pairs = [(a, b) for a in codes for b in codes if a != b]


def frame(o, d, t, usd):
    f = pd.DataFrame({"group": "pgm", "year": B.BACI_YEAR, "o": o, "d": d, "t": t, "usd": usd})
    f["t0"], f["imputed"], f["est"], f["susp"] = f["t"], False, False, False
    f["t_est"], f["t_vol"], f["t0_est"], f["t_susp"] = 0.0, 0.0, 0.0, 0.0
    f["uvr"], f["uv"], f["flag"], f["adj"] = np.nan, np.nan, "", None
    return f.sample(frac=1, random_state=shuffle).reset_index(drop=True)


def baci_of(f):
    x = B.Baci.__new__(B.Baci)
    x.df, x.last_susp, x._modes, x.lanes, x.caveats, x.file_caveats = f, [], {}, {}, {}, set()
    return x


B.MD.mode_of = lambda *a: None
B.MET.unit_value = lambda *a: None

# the main flows: 3,000 pairs, nineteen of them clearly the largest, then four with exactly one tonnage (the cut of twenty falls among them;
# two of the four have the same declared value too) and the rest below, with a few more ties
pick = rng.choice(len(pairs), 3000, replace=False)
o = [pairs[i][0] for i in pick]
d = [pairs[i][1] for i in pick]
t = np.round(rng.uniform(1, 800, 3000))  # whole numbers: sums of them do not depend on the order of the rows
usd = np.round(rng.uniform(1, 900, 3000))
t[:19] = 5000.0 + np.arange(19) * 10
t[19:23] = 900.0
for rank, i in enumerate(sorted(range(19, 23), key=lambda i: (o[i], d[i]))):  # the first by code has the smallest value
    usd[i] = [10.0, 30.0, 20.0, 30.0][rank]
t[23:30] = 13.0
flows = [(f["o"], f["d"], f["v"]) for f in baci_of(frame(o, d, t, usd)).flows("pgm", "t", 1.0)]
expected20 = min(range(19, 23), key=lambda i: (-usd[i], o[i], d[i]))
expected20 = [o[expected20], d[expected20]]

# the fine-metal estimate of the platinum-group page: every flow is capped at its gross weight, so tied tonnages are common
B.CV.annual_price = lambda series, year: 1.0e-6  # a price so low that every flow's fine-metal estimate is above its gross weight: all are capped
tie_t = rng.integers(1, 30, len(codes)).astype(float)
tie_usd = rng.integers(1, 4, len(codes)).astype(float)
fine = {}
for name, f in (("main", frame(o, d, t, usd)), ("totals", frame(codes, ["USA"] * len(codes), tie_t, tie_usd))):
    f["group"] = B.TRADE["pgm"][0]
    page = {"summary": {}}
    B._fine_metal(page, baci_of(f), "pgm", [])
    fine[name] = {"flows": [(x["o"], x["d"], x["v"]) for x in page["flows"]], "exports": [(r["c"], r["v"], float(f["usd"][f["o"] == r["c"]].sum())) for r in page["exports"]["rows"]]}

# the country totals of one page: one row for each exporter, tonnes from a short list of values, so that many totals tie
side = baci_of(frame(codes, ["USA"] * len(codes), rng.integers(1, 30, len(codes)).astype(float), rng.integers(1, 4, len(codes)).astype(float)))
table = side.ranked("pgm", "exports", "t", 1.0, "platinum-group metals")[0]
countries = [(r["c"], r["v"], table["_usd"][r["c"]]) for r in table["rows"]]

# the countries of a table that have no production line, by net imports
imports = {c: float(i % 4) for i, c in enumerate(codes)}
listed = M.not_listed({codes[0]: 1.0}, imports, {c: 0.0 for c in codes}, k=40)
print(json.dumps({"flows": flows, "expected20": expected20, "countries": countries, "not_listed": listed, "fine": fine}))
'''


def _child(shuffle, features="", hash_seed="0"):
    env = {"PYTHONHASHSEED": hash_seed, "PYTHONDONTWRITEBYTECODE": "1"}
    if features:
        env["NPY_DISABLE_CPU_FEATURES"] = features
    for keep in ("PATH", "SYSTEMROOT", "LD_LIBRARY_PATH"):
        if keep in os.environ:
            env[keep] = os.environ[keep]
    # -I would make Python ignore PYTHONHASHSEED, and no option sets it: -s -P keeps the user's files and the current folder off the path
    return subprocess.Popen([sys.executable, "-s", "-P", "-B", "-c", CHILD, ROOT, str(shuffle)], env=env, cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


class TheMachineDoesNotChangeTheRankings(unittest.TestCase):
    """The builders' own sorts, run in child processes with the AVX-512 paths of numpy on, then off, then with neither them nor AVX2,
    with another order of the same rows and another hash seed each time: the rankings are the same, byte for byte. A child that
    cannot import numpy under a setting makes the class skip, with the reason; a child that imported it and then failed is a failure."""
    RUNS = (
        ("the processor as it is", "", "1", 0),
        ("without AVX-512", "X86_V4 AVX512_ICL AVX512_SPR", "2", 1),
        ("without AVX-512 and AVX2", "X86_V3 X86_V4 AVX512_ICL AVX512_SPR", "3", 2),
        ("the processor as it is, other order", "", "4", 3),
    )

    @classmethod
    def setUpClass(cls):
        procs = [(label, _child(shuffle, feat, seed)) for label, feat, seed, shuffle in cls.RUNS]
        cls.out, cls.failed = {}, []
        for label, p in procs:
            so, se = p.communicate(timeout=300)
            _, started, rest = so.partition("STARTED\n")
            if not started:  # numpy or pandas did not import under this setting on this machine: nothing of the builders was run
                raise unittest.SkipTest(f"a child process could not start ({label}): {se.strip().splitlines()[-1:]}")
            if p.returncode != 0:
                cls.failed.append(f"{label}: the child started and then failed: {' | '.join(se.strip().splitlines()[-3:])}")
            cls.out[label] = rest

    def test_same_rankings_everywhere(self):
        self.assertEqual(self.failed, [], "\n" + "\n".join(self.failed))
        first_label, first = next(iter(self.out.items()))
        data = json.loads(first)
        self.assertEqual(len(data["flows"]), 20)
        self.assertGreater(len(data["countries"]), 30)
        for label, text in self.out.items():
            self.assertEqual(text, first, f"{label} ranks otherwise than {first_label}")

    def test_the_tied_rows_fall_in_their_total_order(self):
        self.assertEqual(self.failed, [], "\n" + "\n".join(self.failed))
        data = json.loads(next(iter(self.out.values())))
        self.assertEqual(list(data["flows"][19][:2]), data["expected20"], "the cut of twenty falls among four equal tonnages: the larger value, then the codes")
        by_t = {}
        for o, d, v in data["flows"]:
            by_t.setdefault(v, []).append((o, d))
        for pairs in by_t.values():
            self.assertEqual(pairs, sorted(pairs), "equal tonnes are listed by exporter, then importer")
        for rows in (data["countries"], data["fine"]["totals"]["exports"]):
            for x, y in zip(rows, rows[1:]):
                if x[1] == y[1]:
                    self.assertLess((-x[2], x[0]), (-y[2], y[0]), "equal tonnes: the larger declared value first, then the code")
            self.assertTrue(any(x[1] == y[1] and x[2] != y[2] for x, y in zip(rows, rows[1:])), "the frame has tied totals told apart by value")
        self.assertEqual([c for c, _ in data["not_listed"]][:3], sorted(c for c, v in data["not_listed"] if v == data["not_listed"][0][1])[:3])


if __name__ == "__main__":
    unittest.main()
