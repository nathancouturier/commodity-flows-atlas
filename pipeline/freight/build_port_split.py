"""
The split of the United States' exports between customs districts and terminals, per lane group: what the lane pages and the country page show, and what
the lane builder chooses the loading port of a United States export from (ports.measured_loads(); METHODOLOGY section 3, "The loading port of a United States
export" and "Ports of loading and discharge from official statistics").

    .venv/bin/python -I pipeline/freight/build_port_split.py

Writes data/freight/port-split/usa-load.json and prints a report. It is a release step, not a job: nothing scheduled runs it, and it reads tracked files only
(no raw/), so it runs on GitHub's runners and in a copy of the tree without the link.

The order: build_lanes.py, then this file, then build_lanes.py again when a destination was added to the file. `to` lists the destinations of the lanes that
exist, and a lane whose destination is in it loads at a port of the district that it puts first.

It reads
  pipeline/cache/us_district_exports.csv.gz, us_district_names.csv, us_district_exports_meta.json   the Census Bureau's vessel shipping weight by group,
                       destination country and customs district (pipeline/trade/us_districts.py): the ten groups of its table;
  pipeline/trade/census_countries.py (its tracked table)    the Census country codes of those rows to the atlas's ISO3;
  pipeline/trade/metcoal.py                                  coal by customs district, for all destinations and for one (the EIA's file; both kinds, the
                       lane group coal is all coal);
  pipeline/cache/us_crude_districts.json                     crude oil by customs district in barrels, all destinations, if the file exists;
  pipeline/cache/us_lng_doe.json and data/infrastructure/lng.geojson   LNG by terminal and destination in MMcf, if the file exists;
  data/freight/lanes/*.json                                  the lanes of the United States (`o` USA) and the year of each file.
A source that is absent is skipped and printed, never an error. A group is built from one source only: the cache of `us_districts.py` (the Census file's ten
groups) is never read for crude oil, coal or LNG; crude oil has a cache of its own, made from the same Census file by `us_crude_districts.py`; and no source is
read for a lane group that none of the sources names.

The year of a group is the latest year its source holds that is not after the lane file's year; the block states its own year, which may be earlier.

The file (shape fixed; keys sorted, the separators of data/freight/ports.json):
  {"o": "USA", "side": "load", "note": ..., "places": {key: display name},
   "groups": {lane group id: {"kind": "customs district" | "terminal", "basis": ..., "y": year, "s": "atlas", "inputs": [registry ids], "read": "YYYY-MM",
                              "all": [[key, value], ...], "to": {ISO3: [[key, value], ...]}, "pacific": {ISO3: value}}}}
A row is [place key, value] with the value in thousand units: kt of vessel shipping weight, thousand barrels, kt of coal, MMcf as the source gives them. Rows are
sorted by value, largest first: at most six, then one ["*", rest] row for the others, so that every share can be recomputed from the file (none is stored).
`all` is every destination; `to` has an entry only for a destination of a lane of the group that exists when the file is built, and one that the source gives
a weight for (no placeholder). `pacific` is, for each of them, what left from all the places of the Pacific side (pacific_side()), those of the "*" row too: the tonnage by
passage counts each coast by its share (ports.coast_shares()). `s` is "atlas" on every object: the data are the Census Bureau's and the EIA's, the sums and the shares are the atlas's, and the
registry ids of the original data are in `inputs`. The Census container weight, the value in dollars and every row of the Bureau's file are not in the file.

The check of a Census group (an Atlas assumption, METHODOLOGY section 3): the cache's vessel weight over all destinations must be between RATIO_MIN and RATIO_MAX
times the tonnage of the group's main lanes of the United States in the lane files. A group outside it is left out and printed with its ratio.
"""
import csv
import glob
import gzip
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))

import census_countries  # noqa: E402
import metcoal  # noqa: E402
import us_districts  # noqa: E402

OUT = os.path.join(ROOT, "data", "freight", "port-split", "usa-load.json")
CACHE = os.path.join(ROOT, "pipeline", "cache")
LANES = os.path.join(ROOT, "data", "freight", "lanes")
LNG_ASSETS = os.path.join(ROOT, "data", "infrastructure", "lng.geojson")

# Atlas assumption: the cache's vessel shipping weight of a group over all destinations may be between half and twice the tonnage of the group's main lanes of
# the United States in the lane files (the lanes are CEPII BACI's customs tonnage and the file the Bureau's shipping weight, two measures of one trade:
# on 2 December 2026 the ten groups were between 0.80 and 1.28). A group outside is left out: its headings do not match its lanes, and a share of the wrong
# cargo is worse than no share.
RATIO_MIN = 0.5
RATIO_MAX = 2.0
MAX_ROWS = 6  # rows of a list before the ["*", rest] row
PACIFIC_STATES = frozenset({"AK", "CA", "HI", "OR", "WA"})  # the state ends the name of a customs district: "Los Angeles, CA"
PACIFIC_LON = -114.0  # a terminal of the United States west of it is on the Pacific coast (San Diego stands at 117 degrees west, the west of the Gulf coast at 97)

NOTE = ("A place is the unit of the source's file: a customs district of the US Census Bureau or the EIA, a crude oil district, or an LNG terminal; a district groups "
        "several ports and is not a port. The values are the source's own units, in thousands; the sums and the shares are the atlas's.")

# the groups whose source has no destination: their block says "all destinations" and `to` is empty
ALL_DESTINATIONS_ONLY = ("crude-oil",)
COAL_KINDS = ("metallurgical", "thermal")
COAL_SRC = "eia-coal"

CENSUS = {"kind": "customs district", "basis": "vessel shipping weight", "inputs": ["census-exports"]}
COAL = {"kind": "customs district", "basis": "tonnes", "inputs": ["eia-coal"]}
CRUDE = {"kind": "customs district", "basis": "barrels", "inputs": ["census-exports"]}
LNG = {"kind": "terminal", "basis": "volume", "inputs": ["doe-lng-exports"]}


def lane_groups(lanes_dir=LANES):
    """{group: {"y": the file's year, "dest": {ISO3: [lane ids]}, "main_kt": tonnage of the main lanes of the United States in kt, "lanes": [(id, d)]}} for
    the lane files that have a lane whose exporter is the United States."""
    out = {}
    for path in sorted(glob.glob(os.path.join(lanes_dir, "*.json"))):
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        us = [lane for lane in doc.get("lanes", []) if lane.get("o") == "USA"]
        if not us:
            continue
        kt = 0.0
        for lane in us:
            flow = lane.get("flow") or {}
            if lane.get("set") == "main" and flow.get("v"):
                kt += flow["v"] * {"Mt": 1000, "kt": 1}[flow["u"]]
        dest = defaultdict(list)
        for lane in us:
            dest[lane["d"]].append(lane["id"])
        out[doc["group"]] = {"y": doc["y"], "dest": dict(dest), "main_kt": kt, "lanes": [(lane["id"], lane["d"]) for lane in us]}
    return out


def cut_rows(totals, div=1):
    """[[key, value]] of a {key: amount}: largest first (ties by key), at most MAX_ROWS rows and one ["*", rest] row for the others; the value is the amount over
    `div`, three decimals. Places with no amount are left out."""
    items = sorted(((k, v) for k, v in totals.items() if v > 0), key=lambda kv: (-kv[1], kv[0]))
    top, rest = items[:MAX_ROWS], items[MAX_ROWS:]
    rows = [[k, round(v / div, 3)] for k, v in top]
    if rest:
        rows.append(["*", round(sum(v for _, v in rest) / div, 3)])
    return rows


def pacific_side(name):
    """Whether the customs district of this name is on the Pacific side of the United States. The other side is the Atlantic coast with the Gulf, the Great Lakes and the Caribbean."""
    return name.rsplit(", ", 1)[-1] in PACIFIC_STATES


def on_the_pacific(totals, west, div=1):
    """What the places of a {key: amount} that `west` says to be on the Pacific side have together, over `div`, three decimals."""
    return round(sum(v for k, v in totals.items() if v > 0 and west(k)) / div, 3)


def census_totals(rows, group, codes=None):
    """{district: whole tonnes} of a group of the cache's rows [(group, country, district, tenths of a tonne)], for the Census country codes `codes` (all when None)."""
    sums = defaultdict(int)
    for g, c, d, t10 in rows:
        if g == group and (codes is None or c in codes):
            sums[d] += t10
    return {d: (t10 + 5) // 10 for d, t10 in sums.items()}


def census_group(group, lanes, rows, names, meta, table, report):
    """The entry of a group of the Census table, or None (and a line of the report that says why)."""
    if meta["year"] > lanes["y"]:
        report["skipped"].append(f"{group}: the Census cache is of {meta['year']}, after the lane file's {lanes['y']}")
        return None
    all_t = census_totals(rows, group)
    if not all_t:
        report["skipped"].append(f"{group}: no row in the Census cache")
        return None
    total_kt = sum(all_t.values()) / 1000
    ratio = total_kt / lanes["main_kt"] if lanes["main_kt"] else None
    if ratio is None or not RATIO_MIN <= ratio <= RATIO_MAX:
        report["skipped"].append(f"{group}: the cache's vessel weight is {'n/a' if ratio is None else f'{ratio:.2f}'} times the tonnage of the group's main lanes of the United States "
                                 f"(allowed {RATIO_MIN} to {RATIO_MAX})")
        return None
    missing = sorted(d for d in all_t if d not in names)
    if missing:
        raise SystemExit(f"build_port_split: districts without a name in us_district_names.csv: {', '.join(missing)}")
    entry = {**CENSUS, "y": meta["year"], "s": "atlas", "read": meta["read"][:7], "all": cut_rows(all_t, 1000), "to": {}, "pacific": {}}
    for iso in sorted(lanes["dest"]):
        codes = set(census_countries.codes_of(iso, table))
        by = census_totals(rows, group, codes) if codes else {}
        if by:
            entry["to"][iso] = cut_rows(by, 1000)
            entry["pacific"][iso] = on_the_pacific(by, lambda d: pacific_side(names[d]), 1000)
    report["ratio"][group] = ratio
    report["n_places"][group] = len(all_t)
    return entry


def coal_group(lanes, mc, report):
    """The coal entry: the EIA's customs districts, both kinds, all destinations and the destinations of the group's lanes."""
    if mc is None:
        report["skipped"].append("coal: the EIA cache is not here")
        return None
    try:
        years = [y for y in mc.meta(COAL_SRC)["years"] if y <= lanes["y"]]
        if not years:
            raise ValueError(f"the cache holds no year up to {lanes['y']}")
        y = max(years)
        mc.require(COAL_SRC, y)
        all_t = defaultdict(int)
        for kind in COAL_KINDS:
            for d, t in mc.ports(COAL_SRC, y, kind).items():
                all_t[d] += t
        to, west = {}, {}
        for iso in sorted(lanes["dest"]):
            by = defaultdict(int)
            for kind in COAL_KINDS:
                for d, t in mc.districts(COAL_SRC, y, iso, kind).items():
                    by[d] += t
            if any(v > 0 for v in by.values()):
                to[iso] = cut_rows(by, 1000)
                west[iso] = on_the_pacific(by, pacific_side, 1000)  # (the EIA's key is the name of the district)
        read = str(mc.meta(COAL_SRC)["file_date"])[:7]
    except OSError:
        report["skipped"].append("coal: the EIA cache (pipeline/cache/metcoal_*.csv) is not here")
        return None
    except (ValueError, KeyError) as e:
        report["skipped"].append(f"coal: {e}")
        return None
    if not any(v > 0 for v in all_t.values()):
        report["skipped"].append(f"coal: no district with a quantity in {y}")
        return None
    report["n_places"]["coal"] = sum(1 for v in all_t.values() if v > 0)
    return {**COAL, "y": y, "s": "atlas", "read": read, "all": cut_rows(all_t, 1000), "to": to, "pacific": west}


def crude_group(lanes, doc, names, report):
    """Crude oil by district, all destinations, in thousand barrels: the cache of the Census Bureau's crude oil quantity (no destination in it)."""
    if doc is None:
        report["skipped"].append("crude-oil: pipeline/cache/us_crude_districts.json is not here")
        return None
    if doc["y"] > lanes["y"]:
        report["skipped"].append(f"crude-oil: the cache is of {doc['y']}, after the lane file's {lanes['y']}")
        return None
    totals = {r["d"]: r["v"] for r in doc["rows"] if r["v"] > 0}
    missing = sorted(d for d in totals if d not in names)
    if missing:
        report["skipped"].append(f"crude-oil: districts without a name in us_district_names.csv: {', '.join(missing)}")
        return None
    report["n_places"]["crude-oil"] = len(totals)
    return {**CRUDE, "y": doc["y"], "s": "atlas", "read": doc["read"][:7], "all": cut_rows(totals, 1000), "to": {}, "pacific": {}}


def lng_group(lanes, doc, assets, report, west=frozenset()):
    """LNG by terminal in MMcf: for every terminal the sum of its destinations, and the sum over terminals for each destination of a lane. west: the terminals of the Pacific coast."""
    if doc is None:
        report["skipped"].append("lng: pipeline/cache/us_lng_doe.json is not here")
        return None
    years = [int(y) for y in doc["years"] if int(y) <= lanes["y"]]
    if not years:
        report["skipped"].append(f"lng: the cache holds no year up to {lanes['y']}")
        return None
    y = max(years)
    block = doc["years"][str(y)]
    terminals = {a: v for a, v in block["terminals"].items() if v > 0}
    unnamed = sorted(a for a in terminals if a not in assets)
    if unnamed:
        report["skipped"].append(f"lng: terminals that are no asset of lng.geojson: {', '.join(unnamed)}")
        return None
    to, pacific = {}, {}
    for iso in sorted(lanes["dest"]):
        by = {a: d[iso] for a, d in block["dest"].items() if d.get(iso, 0) > 0}
        if by:
            to[iso] = cut_rows(by)
            pacific[iso] = on_the_pacific(by, west.__contains__)
    report["n_places"]["lng"] = len(terminals)
    return {**LNG, "y": y, "s": "atlas", "read": doc["read"][:7], "all": cut_rows(terminals), "to": to, "pacific": pacific}


def read_json(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_names(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {r["code"]: r["name"] for r in csv.DictReader(f)}


def build(lanes_dir=LANES, cache=CACHE, lng_assets=LNG_ASSETS, mc=metcoal, table=None):
    """(document, report). `report` = {"built": [...], "skipped": [...], "ratio": {group: ratio}, ...}."""
    report = {"skipped": [], "ratio": {}, "n_places": {}}
    table = table if table is not None else census_countries.read()
    groups = lane_groups(lanes_dir)
    doc = {"o": "USA", "side": "load", "note": NOTE, "places": {}, "groups": {}}
    places = {}

    names = read_names(os.path.join(cache, "us_district_names.csv"))
    meta = read_json(os.path.join(cache, "us_district_exports_meta.json"))
    rows = us_districts.read_cache_rows(os.path.join(cache, "us_district_exports.csv.gz"))
    if rows is None or meta is None:
        report["skipped"].append("the Census cache (us_district_exports.csv.gz and its meta file) is not here: no group of the Census table")
        rows = []
    for g in us_districts.SCHEDULE_B:
        if rows and g in groups:
            e = census_group(g, groups[g], rows, names, meta, table, report)
            if e:
                doc["groups"][g] = e
                places.update({d: names[d] for kk in [e["all"], *e["to"].values()] for d, _ in kk if d != "*"})
        elif rows:
            report["skipped"].append(f"{g}: no lane of the United States in the lane files")

    if "coal" in groups:
        e = coal_group(groups["coal"], mc, report)
        if e:
            doc["groups"]["coal"] = e
            places.update({k: k for kk in [e["all"], *e["to"].values()] for k, _ in kk if k != "*"})
    else:
        report["skipped"].append("coal: no lane of the United States in the lane files")

    if "crude-oil" in groups:
        e = crude_group(groups["crude-oil"], read_json(os.path.join(cache, "us_crude_districts.json")), names, report)
        if e:
            doc["groups"]["crude-oil"] = e
            places.update({d: names[d] for d, _ in e["all"] if d != "*"})
    else:
        report["skipped"].append("crude-oil: no lane of the United States in the lane files")

    if "lng" in groups:
        lng = read_json(os.path.join(cache, "us_lng_doe.json"))
        feats = read_json(lng_assets)
        assets = {f["properties"]["id"]: f["properties"]["name"] for f in (feats or {}).get("features", [])}
        e = lng_group(groups["lng"], lng, assets, report, {f["properties"]["id"] for f in (feats or {}).get("features", []) if f["geometry"]["coordinates"][0] < PACIFIC_LON})
        if e:
            doc["groups"]["lng"] = e
            places.update({a: assets[a] for kk in [e["all"], *e["to"].values()] for a, _ in kk if a != "*"})
    else:
        report["skipped"].append("lng: no lane of the United States in the lane files")

    doc["places"] = places
    report["groups"] = groups
    report["rows"] = rows
    report["table"] = table
    return doc, report


def stale_entries(doc, groups):
    """[(group, ISO3)] of the `to` entries of the document whose lane is not in `groups` (lane_groups of the lane files)."""
    out = []
    for g, e in doc["groups"].items():
        for iso in e["to"]:
            if iso not in groups.get(g, {}).get("dest", {}):
                out.append((g, iso))
    return sorted(out)


def lane_coverage(doc, groups):
    """([lane ids with an entry], [lane ids without]) over every lane of the United States. A lane of a group built has an entry when its destination has one in
    `to`, or when the group has no destinations at all (crude oil: all destinations)."""
    with_e, without = [], []
    for g, info in sorted(groups.items()):
        e = doc["groups"].get(g)
        for lane_id, d in info["lanes"]:
            if e and (d in e["to"] or g in ALL_DESTINATIONS_ONLY):
                with_e.append(lane_id)
            else:
                without.append(lane_id)
    return with_e, without


def unmatched_codes(rows, table):
    """[(code, name, kt)] of the Census country codes with weight in the cache that no ISO3 of the table matches, largest first."""
    by = {r["code"]: r for r in table}
    lost = defaultdict(int)
    for _, c, _, t10 in rows:
        if c not in by or not by[c]["iso3"]:
            lost[c] += t10
    return sorted(((c, by[c]["name"] if c in by else "not in the table", t / 10000) for c, t in lost.items()), key=lambda x: (-x[2], x[0]))


def report_lines(doc, report):
    groups = report["groups"]
    out = [f"build_port_split: {len(doc['groups'])} groups built, {len(doc['places'])} places"]
    for g, e in sorted(doc["groups"].items()):
        ratio = report["ratio"].get(g)
        out.append(f"build_port_split:   {g:17s} {e['kind']:15s} {e['basis']:22s} y {e['y']}  {report['n_places'][g]} places, "
                   f"{len(e['to'])} destinations" + (f", ratio to the lanes {ratio:.2f}" if ratio is not None else ""))
    if report["skipped"]:
        out.append("build_port_split: groups skipped:")
        out.extend(f"build_port_split:   {s}" for s in report["skipped"])
    with_e, without = lane_coverage(doc, groups)
    n = len(with_e) + len(without)
    out.append(f"build_port_split: lanes of the United States: {n}, {len(with_e)} with an entry, {len(without)} without")
    by_group = defaultdict(lambda: [0, 0])
    has = set(with_e)
    for g, info in sorted(groups.items()):
        for lane_id, _ in info["lanes"]:
            by_group[g][0 if lane_id in has else 1] += 1
    out.append("build_port_split:   by group (with, without): " + ", ".join(f"{g} {a}, {b}" for g, (a, b) in sorted(by_group.items())))
    gaps = sorted(l for l in without if l.split(":")[0] in doc["groups"])
    out.append("build_port_split: lanes of a group that is built with no entry (no weight to that destination): " + (", ".join(gaps) if gaps else "none"))
    nosplit = sorted(g for g in groups if g not in doc["groups"])
    out.append(f"build_port_split: lane groups with a lane of the United States and no split ({len(nosplit)}): {', '.join(nosplit) if nosplit else 'none'}")
    lost = unmatched_codes(report["rows"], report["table"])
    if lost:
        out.append("build_port_split: Census country codes with weight that no ISO3 matches (code, name, kt of vessel shipping weight):")
        out.extend(f"build_port_split:   {c} {name} {kt:,.1f}" for c, name, kt in lost)
    else:
        out.append("build_port_split: every Census country code with weight has an ISO3")
    stale = stale_entries(doc, groups)
    out.append("build_port_split: entries of `to` whose lane no longer exists: " + (", ".join(f"{g}:{iso}" for g, iso in stale) if stale else "none"))
    return out


def write(doc, path=OUT):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, separators=(",", ":"), ensure_ascii=False, sort_keys=True)


def main():
    doc, report = build()
    write(doc, OUT)
    print("\n".join(report_lines(doc, report)))
    print(f"build_port_split: wrote {os.path.relpath(OUT, ROOT)}, {os.path.getsize(OUT):,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
