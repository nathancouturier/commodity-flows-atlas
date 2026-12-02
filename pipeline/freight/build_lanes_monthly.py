"""
The monthly series of the lanes: one small file for each group of the monthly cache, written to data/freight/lanes-monthly/.

    .venv/bin/python -I pipeline/freight/build_lanes_monthly.py            # write data/freight/lanes-monthly/*.json and pipeline/cache/monthly_trade_checks.json
    .venv/bin/python -I pipeline/freight/build_lanes_monthly.py --check    # rebuild into a temporary folder and compare with the tracked files (exit 1 on a difference)
    .venv/bin/python -I pipeline/freight/build_lanes_monthly.py --root DIR --out DIR --checks FILE   # for the tests

It reads only tracked files and never the network: the cache of the monthly reading (pipeline/cache/monthly_comext.csv.gz and
_meta.json, written by pipeline/trade/fetch_comext.py), the lane files (data/freight/lanes/<group>.json), the pairs files
(data/freight/pairs/<group>.json), the extract of CEPII BACI (pipeline/cache/baci_flows.csv.gz) and the country list. Nothing under raw/.

A group file (data/freight/lanes-monthly/<group>.json) holds the declarations of the importers, as the reporters made them, by country of
origin and month, in thousand tonnes (net mass, all modes of transport), beside the yearly CEPII BACI flow and never added to it:

    {"group", "label", "u": "kt", "unit", "dec", "from", "base", "to", "reporters": [...], "series": [...]}

  * `from` is the first month of the cache's window (a constant of the reader, never derived from the base year); `v[i]` of a series is
    the month `from` + i. `base` is the lane file's year: the only field that follows CEPII BACI when it moves.
  * `u` is kt; `unit` is the lane file's unit (Mt or kt: the unit the pages print); `dec` is the number of decimals kept (1 for Mt, 2 for kt).
  * `null` in `v` is "no figure" (the month is absent from the answer: no trade, or a flow Eurostat keeps confidential; or the answer holds a
    record with no net mass, a value of zero: some reporters give the record and no quantity), never zero. Trailing months with no figure are
    cut: `to` of the file is the latest month of any series, and a reporter's `to` is its own.
  * a lane series {r: the importer, f: M, p: the origin} exists for a lane (main or history) whose origin is outside the EU and whose
    destination is a member state; a bloc series {r: EU27, ...} for the twelve origins with the largest last-twelve-months total of the
    group (used by the commodity page only). A series with fewer than 3 months with a figure is not written.
  * a reporter's `codes` are the HS codes it was asked for, `upd` the dataset's own `updated` date and `read` the date the cache was read
    (the oldest of its codes: a page never says it was read later than every code was); both come from the cache's meta, never from today.
  * `cover` (on the bloc): the share of the group's tonnes of the base year in the pairs file whose importer is a member state and whose
    exporter is outside the EU, and the group's total in `unit`. An Atlas calculation on tracked files.

pipeline/cache/monthly_trade_checks.json is written beside them: for each (reporter asked for, flow, group), the base-year sum as the reporter
declared it (only when each of the twelve months has a figure), the raw CEPII BACI sum of the same side (extract before the cleaning
rules; exporter outside the EU, importer the reporter or, for the bloc, any member state), their ratio, and the ratio of each pair of at least
PAIR_KT. No band is derived from it yet.

The base year of the files is the lane file's: this builder runs in the same sitting as build_lanes.py when CEPII BACI moves
(docs/UPDATING.md), and web/scripts/validate-freight.mjs fails a commit that forgets it.
"""
import argparse
import csv
import gzip
import json
import os
import sys
import tempfile
from decimal import ROUND_HALF_UP, Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trade"))
sys.path.insert(0, os.path.join(HERE, ".."))
import fetch_comext as FC  # noqa: E402  (only read_cache: no request is made here)
import monthly_codes as MC  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SOURCE = FC.SOURCE
MIN_FIGURES = 3        # a series with fewer months with a figure is not written
BLOC_PARTNERS = 12     # origins kept for the bloc, by their last-twelve-months total
PAIR_KT = 500          # the pairs of the comparison with CEPII BACI: those of at least this many kt a year
MONTHS = 12


def rel(root, *parts):
    return os.path.join(root, *parts)


def month_index(month, first):
    """The offset of a month ("YYYY-MM") from the first month."""
    y, m = int(month[:4]), int(month[5:7])
    y0, m0 = int(first[:4]), int(first[5:7])
    return (y - y0) * 12 + (m - m0)


def month_name(first, i):
    n = int(first[:4]) * 12 + int(first[5:7]) - 1 + i
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def kt_value(hundredths, dec):
    """Thousand tonnes, ``dec`` decimals (half up), of a count of hundredths of units of 100 kg (the cache keeps two decimals)."""
    d = Decimal(hundredths) * Decimal(str(MC.KT_PER_UNIT)) / Decimal(100)
    q = d.quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    f = float(q)
    return int(f) if f == int(f) else f


def hundredths(hkg):
    return int(round(hkg * 100))


def dump(doc, indent=None):
    """JSON text with no trailing newline (as the other files of data/)."""
    if indent:
        return json.dumps(doc, indent=indent, ensure_ascii=False)
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def baci_sums(path, groups, base):
    """{(group, exporter, importer): tonnes} of the extract for the base year (all modes, before the cleaning rules)."""
    out = {}
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f):
            if rec["group"] in groups and rec["year"] == str(base[rec["group"]]):
                t = rec["t"]
                if t:
                    k = (rec["group"], rec["o"], rec["d"])
                    out[k] = out.get(k, 0.0) + float(t)
    return out


def group_cache_ready(cache, g):
    codes = MC.CODES[SOURCE][g]["codes"]
    return all(c in cache.rows and cache.meta["to"].get(c) for c in codes)


def build_group(g, lane_doc, pairs_doc, cache, a2):
    """The file of one group (a dict), and the declared matrix {reporter: {partner: {month index: hundredths}}} for the checks."""
    first = cache.meta["window_from"]
    codes = MC.CODES[SOURCE][g]["codes"]
    unit = lane_doc["unit"]
    dec = 1 if unit == "Mt" else 2
    vals = {}   # atlas reporter -> atlas partner -> {month index: hundredths of units of 100 kg}
    last = -1
    for c in codes:
        for m, r, p, _, hkg in cache.rows[c]:
            ra, pa = MC.reporter_atlas(r), MC.partner_iso3(p, a2)
            if ra is None or pa is None or pa in MC.EU27:
                continue
            i, h = month_index(m, first), hundredths(hkg)
            if i < 0 or h == 0:
                continue   # a record with no net mass is no figure: some reporters give the record and no quantity (every month 0)
            d = vals.setdefault(ra, {}).setdefault(pa, {})
            d[i] = d.get(i, 0) + h
            last = max(last, i)
    series, reporter_to = [], {}

    def written(r, p, by_month):
        got = sorted(by_month)
        if len(got) < MIN_FIGURES:
            return None
        v = [None] * (got[-1] + 1)
        for i, h in by_month.items():
            v[i] = kt_value(h, dec)
        reporter_to[r] = max(reporter_to.get(r, -1), got[-1])
        return {"r": r, "f": "M", "p": p, "v": v}

    lanes = sorted({(l["d"], l["o"]) for l in lane_doc["lanes"]
                    if l.get("set") in ("main", "history") and l["d"] in MC.EU27 and l["o"] not in MC.EU27})
    for d, o in lanes:
        by_month = vals.get(d, {}).get(o)
        if by_month:
            s = written(d, o, by_month)
            if s:
                series.append(s)
    bloc = vals.get(MC.BLOC, {})
    lo = max(0, last - MONTHS + 1)
    ranked = sorted(bloc, key=lambda p: (-sum(h for i, h in bloc[p].items() if lo <= i <= last), p))[:BLOC_PARTNERS]
    for p in ranked:
        s = written(MC.BLOC, p, bloc[p])
        if s:
            series.append(s)
    reporters = []
    for r in sorted(reporter_to, key=lambda x: (x != MC.BLOC, x)):
        mine = [c for c in codes if MC.reporter_comext(r) in cache.meta["reporters"].get(c, [])]
        e = {"r": r, "f": "M", "s": MC.SOURCE_ID}
        if r in MC.REPORTER_NAME:
            e["name"] = MC.REPORTER_NAME[r]
        e["to"] = month_name(first, reporter_to[r])
        e["codes"] = mine
        e["upd"] = min(cache.meta["updated"][c][:10] for c in mine)
        e["read"] = min(cache.meta["read"][c] for c in mine)
        if r == MC.BLOC:
            e["cover"] = cover(pairs_doc, lane_doc)
        reporters.append(e)
    doc = {"group": g, "label": lane_doc.get("label") or g, "u": "kt", "unit": unit, "dec": dec, "from": first, "base": lane_doc["y"],
           "to": month_name(first, max(reporter_to.values(), default=0)), "reporters": reporters, "series": series}
    return doc, vals


def cover(pairs_doc, lane_doc):
    """The share of the group's recorded tonnes of the base year whose importer is a member state and whose exporter is outside the EU, and
    the total, in the lane file's unit."""
    ix = {c: i for i, c in enumerate(pairs_doc["cols"])}
    total = eu = 0
    for row in pairs_doc["rows"]:
        kt = row[ix["kt"]]
        total += kt
        if row[ix["d"]] in MC.EU27 and row[ix["o"]] not in MC.EU27:
            eu += kt
    tot = round(total / 1000, 1) if lane_doc["unit"] == "Mt" else int(round(total))
    return {"v": round(eu / total, 3) if total else None, "y": lane_doc["y"], "tot": tot}


def base_sum(by_partner, partners, first, base):
    """Hundredths summed over the twelve months of the base year, or None unless each of the twelve has a figure."""
    idx = [(base - int(first[:4])) * 12 + k - (int(first[5:7]) - 1) for k in range(MONTHS)]
    if min(idx) < 0:
        return None
    total = 0
    for i in idx:
        got = [by_partner[p][i] for p in partners if p in by_partner and i in by_partner[p]]
        if not got:
            return None
        total += sum(got)
    return total


def checks_for(g, vals, baci, first, base, reporters):
    """The records of monthly_trade_checks.json for one group: one for each reporter asked for (the bloc first, then the member states), also
    for a reporter with no figure, so that a reporter that declares nothing is named with the yearly sum it does not match."""
    records = []
    for rep in reporters:
        by_partner = vals.get(rep, {})
        partners = sorted(by_partner)
        dest = set(MC.EU27) if rep == MC.BLOC else {rep}
        side = {}
        for (grp, o, d), t in baci.items():
            if grp == g and d in dest and o not in MC.EU27:
                side[o] = side.get(o, 0.0) + t / 1000.0
        declared = base_sum(by_partner, partners, first, base)
        declared_kt = None if declared is None else declared * MC.KT_PER_UNIT / 100.0
        baci_kt = sum(side.values())
        rec = {"group": g, "r": rep, "f": "M", "base": base,
               "declared_kt": None if declared_kt is None else round(declared_kt, 1), "baci_kt": round(baci_kt, 1),
               "ratio": None if declared_kt is None or not baci_kt else round(declared_kt / baci_kt, 3), "pairs": []}
        for o in sorted(side, key=lambda k: (-side[k], k)):
            if side[o] < PAIR_KT:
                break
            dp = base_sum(by_partner, [o], first, base)
            dk = None if dp is None else dp * MC.KT_PER_UNIT / 100.0
            rec["pairs"].append({"p": o, "declared_kt": None if dk is None else round(dk, 1), "baci_kt": round(side[o], 1),
                                 "ratio": None if dk is None else round(dk / side[o], 3)})
        records.append(rec)
    return records


def build(root=ROOT):
    """{"files": {name: text}, "checks": text} for the tree under ``root``."""
    cache = FC.read_cache(rel(root, "pipeline", "cache", "monthly_comext.csv.gz"), rel(root, "pipeline", "cache", "monthly_comext_meta.json"))
    a2 = MC.atlas_a2(root)
    groups = [g for g in sorted(MC.GROUPS[SOURCE]) if group_cache_ready(cache, g)]
    files, built, base = {}, {}, {}
    for g in groups:
        lane_doc = load_json(rel(root, "data", "freight", "lanes", f"{g}.json"))
        pairs_doc = load_json(rel(root, "data", "freight", "pairs", f"{g}.json"))
        doc, vals = build_group(g, lane_doc, pairs_doc, cache, a2)
        files[f"{g}.json"] = dump(doc)
        built[g] = (doc, vals, lane_doc)
        base[g] = lane_doc["y"]
    baci = baci_sums(rel(root, "pipeline", "cache", "baci_flows.csv.gz"), set(groups), base) if groups else {}
    records = []
    for g in groups:
        doc, vals, lane_doc = built[g]
        asked = {MC.reporter_atlas(r) for c in MC.CODES[SOURCE][g]["codes"] for r in cache.meta["reporters"].get(c, [])} - {None}
        records += checks_for(g, vals, baci, cache.meta["window_from"], base[g], sorted(asked, key=lambda x: (x != MC.BLOC, x)))
    files["index.json"] = dump({"groups": groups, "to": max((built[g][0]["to"] for g in groups), default=None)})
    return {"files": files, "checks": dump({"from": cache.meta["window_from"], "records": records}, indent=1)}


def write(result, out_dir, checks_path):
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):
        if name.endswith(".json") and name not in result["files"]:
            os.remove(os.path.join(out_dir, name))
    for name, text in result["files"].items():
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="") as f:
            f.write(text)
    with open(checks_path, "w", encoding="utf-8", newline="") as f:
        f.write(result["checks"])


def same(a, b):
    """Whether two files exist and hold the same bytes."""
    if not (os.path.exists(a) and os.path.exists(b)):
        return False
    with open(a, "rb") as f, open(b, "rb") as g:
        return f.read() == g.read()


def differences(out_dir, checks_path, tracked_dir, tracked_checks):
    """What differs between two sets of files (a folder of group files and the comparison file): a list of names."""
    diff = []
    have = lambda d: {n for n in os.listdir(d) if n.endswith(".json")} if os.path.isdir(d) else set()  # noqa: E731
    for name in sorted(have(out_dir) | have(tracked_dir)):
        a, b = os.path.join(out_dir, name), os.path.join(tracked_dir, name)
        if not same(a, b):
            diff.append(name)
    if not same(checks_path, tracked_checks):
        diff.append(os.path.basename(tracked_checks))
    return diff


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--root", default=ROOT, help="the tree to read (and write, unless --out is given)")
    ap.add_argument("--out", default=None, help="folder of the group files (default: data/freight/lanes-monthly under --root)")
    ap.add_argument("--checks", default=None, help="the comparison file (default: pipeline/cache/monthly_trade_checks.json under --root)")
    ap.add_argument("--check", action="store_true", help="rebuild into a temporary folder and compare with the tracked files")
    args = ap.parse_args(argv)
    out = args.out or rel(args.root, "data", "freight", "lanes-monthly")
    checks = args.checks or rel(args.root, "pipeline", "cache", "monthly_trade_checks.json")
    result = build(args.root)
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            write(result, os.path.join(tmp, "lanes-monthly"), os.path.join(tmp, "monthly_trade_checks.json"))
            diff = differences(os.path.join(tmp, "lanes-monthly"), os.path.join(tmp, "monthly_trade_checks.json"), out, checks)
        if diff:
            print("the tracked files differ from a rebuild: " + ", ".join(diff))
            return 1
        print(f"{len(result['files'])} files and the comparison file are what a rebuild gives")
        return 0
    write(result, out, checks)
    print(f"wrote {len(result['files'])} files to {out} ({sum(len(t) for t in result['files'].values())} bytes) and {checks}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
