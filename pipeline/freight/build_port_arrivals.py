"""
Where the United States' imports land: the customs districts of arrival of each main lane into the United States and of the smaller trades by sea that the Census Bureau
recorded, and in each district that a trade needs the customs port that received the most. The other side of build_port_split.py, which does the exports. The lane builder chooses the port
of arrival from the file this program writes (ports.measured_arrivals(); METHODOLOGY section 3, "The port of arrival of a United States import"), and the lane pages show its districts, as
the page of the country shows those of all the sellers together.

    .venv/bin/python -I pipeline/freight/build_port_arrivals.py

Writes data/freight/port-split/usa-discharge.json and prints a report. It is a release step, not a job: nothing scheduled runs it, and it reads tracked files only.

The order: build_lanes.py, then this file, then build_lanes.py again when this file has changed (the last line of the report says so): a lane or a smaller trade into the
United States that was added or taken out, or a new year of the cache.

It reads
  pipeline/cache/us_port_imports.csv.gz, us_port_names.csv, us_port_imports_meta.json   the Census Bureau's vessel shipping weight by group, country of origin
                       and customs port of unlading (pipeline/trade/us_port_imports.py), and us_district_names.csv;
  pipeline/trade/census_countries.py (its tracked table)    the Census country codes of those rows to the atlas's ISO3;
  pipeline/freight/gateways/us_arrivals.py                   the customs ports that the atlas can place on the map;
  data/freight/lanes/*.json and data/freight/pairs/*.json     the main lanes into the United States, and the tonnage that every seller brings by sea.

The file (keys sorted, the separators of data/freight/ports.json):
  {"d": "USA", "side": "discharge", "note": ..., "places": {district: name}, "ports": {customs port: name},
   "groups": {lane group id: {"kind": "customs district", "basis": "vessel shipping weight", "y": year, "s": "atlas", "inputs": ["census-port-imports"],
                              "read": "YYYY-MM", "all": [[district, kt], ...], "from": {ISO3: [[district, kt], ...]}, "pacific": {ISO3: kt},
                              "port": {ISO3: {district: [customs port, share of the district]}}}}}
`all` is the weight of every seller, those of no lane too. `from` has the seller of every main lane, and every other seller that passes the floor below: at most six districts, largest
first, then ["*", rest], so that every share can be recomputed (none is stored), or, for a main lane, an empty list when the Bureau recorded no arrival by ship from that seller.
`pacific` is, for each of the others, what landed in all the districts of the Pacific side, those of the "*" row too: the tonnage by passage counts each coast by its share
(ports.coast_shares()). `port` names, for the districts that the trade needs (ports.main_districts), the customs port that received the most.

The floor of a smaller trade (an Atlas assumption, METHODOLOGY section 3): the Bureau recorded at least FLOOR_T tonnes of it by ship, the smallest figure that the pairs file prints, and at
least FLOOR_PART of its tonnage by sea in that file. Under it the districts are those of a few parcels, not of the trade (of the 39 kt of refined products of Estonia the Bureau has 0.1 kt),
and the trade keeps the usual port of its cargo.
A lane of the history only (`set` "history") keeps the usual port too, on its page and on the map: the file is of one year, in which such a trade had stopped or nearly so, and says nothing of
the years when it was large. What the seller still shipped in that year is a pair like any other.

Two measures of one trade. A lane's tonnage is CEPII BACI's, which reconciles what the seller and the buyer declared; the weight here is what the United States
recorded at its ports. The shares are always the Bureau's. Where it recorded less than half of a lane's tonnage, the page of the lane says so; where it recorded no
arrival by ship from a seller, the lane keeps the ordinary port (the report lists both).

The check of a group (an Atlas assumption, METHODOLOGY section 3): the weight of the sellers that the atlas brings by sea must be between RATIO_MIN and RATIO_MAX times
the tonnage they bring in the pairs file, which shows that the headings of the file match those of the lanes. A group outside stops the program unless
RATIO_KNOWN says why its two measures differ.
"""
import glob
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for _p in (os.path.join(ROOT, "pipeline"), os.path.join(ROOT, "pipeline", "trade"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import census_countries  # noqa: E402
import ports as P  # noqa: E402
import us_port_imports  # noqa: E402
from build_port_split import RATIO_MAX, RATIO_MIN, cut_rows, on_the_pacific, pacific_side, read_json, read_names, write  # noqa: E402

OUT = os.path.join(ROOT, "data", "freight", "port-split", "usa-discharge.json")
CACHE = os.path.join(ROOT, "pipeline", "cache")
LANES = os.path.join(ROOT, "data", "freight", "lanes")
PAIRS = os.path.join(ROOT, "data", "freight", "pairs")
KT = {"Mt": 1000, "kt": 1}

# Two groups whose headings are the same in both nomenclatures and whose weights still differ by more than half. CEPII BACI reconciles the two declarations of a trade code by code:
# a cargo that the seller and the buyer declare under two codes of the group is counted under both.
RATIO_KNOWN = {
    "coal": "Colombia declared 1,250.0 kt under 270112, the United States 39.9 kt under 270112 and 854.4 kt under 270119; the lane adds 1,112.7 and 854.4 kt (UN Comtrade 2024)",
    "sulphur": "Saudi Arabia declared 100.0 kt under 280200, the United States 53.7 kt under 250300; the lane adds both (UN Comtrade 2024)",
}
LOW = 0.5  # under this part of a lane's tonnage recorded by the Bureau, the page of the lane says so (web/src/lib/portSplit.ts has the same number)
FLOOR_T = 100  # what the Bureau has to have recorded of a trade that is no main lane, in tonnes (the country pages and the Route finder give the same number)
FLOOR_PART = 0.1  # and the part of that trade's tonnage by sea that it is, at least
NAMED = 20  # the most sellers that the last line of the report names: a new year of the cache moves hundreds of the smaller trades

NOTE = ("A place is a customs district of the US Census Bureau: it groups several customs ports. The values are the Bureau's vessel shipping weight of general imports, in "
        "thousand tonnes, by the district where the cargo was unloaded; the sums and the shares are the atlas's. The sellers are those of the main lanes, and every other one of "
        f"which the Bureau recorded at least {FLOOR_T} tonnes by ship and {FLOOR_PART:.0%} of the tonnage. For each district that a trade needs, the customs port that received the "
        "most: a customs port is an area with several harbours, not a berth.")
ENTRY = {"kind": "customs district", "basis": "vessel shipping weight", "s": "atlas", "inputs": ["census-port-imports"]}


def main_lanes(lanes_dir=LANES):
    """{group: {"y": the file's year, "from": {ISO3 of the seller: tonnage of the lane in kt}}} of the main lanes into the United States."""
    out = {}
    for path in sorted(glob.glob(os.path.join(lanes_dir, "*.json"))):
        doc = read_json(path)
        sellers = {x["o"]: x["flow"]["v"] * KT[x["flow"]["u"]] for x in doc["lanes"] if x["d"] == "USA" and x["set"] == "main"}
        if sellers:
            out[doc["group"]] = {"y": doc["y"], "from": sellers}
    return out


def by_sea(group, pairs_dir=PAIRS):
    """{ISO3 of the seller: kt} of what the pairs file of the group brings into the United States with a ship (every mode but land). A pair cut by sea and overland has its part by sea."""
    doc = read_json(os.path.join(pairs_dir, f"{group}.json"))
    col = {k: i for i, k in enumerate(doc["cols"])}
    return {r[col["o"]]: r[col["kt"]] for r in doc["rows"] if r[col["d"]] == "USA" and r[col["m"]] != 3}


def totals(rows, group, codes):
    """{customs port: tenths of a tonne} of a group of the cache's rows for the Census country codes `codes`."""
    out = defaultdict(int)
    for g, c, p, t10 in rows:
        if g == group and c in codes:
            out[p] += t10
    return dict(out)


def district_of(port):
    """The customs district of a customs port: the first two figures of its code."""
    return port[:2]


def seller_entry(by_port, names):
    """(rows of the districts, kt landed on the Pacific side, {district: [customs port, share of the district]}) of one seller, from {customs port: tenths of a tonne} and the names of
    the districts."""
    by = defaultdict(int)
    for p, t10 in by_port.items():
        by[district_of(p)] += t10
    whole = {k: (t10 + 5) // 10 for k, t10 in by.items()}
    rows, west, need = cut_rows(whole, 1000), on_the_pacific(whole, lambda k: pacific_side(names[k]), 1000), {}
    for k, _ in P.main_districts(rows):
        top = max((p for p in by_port if district_of(p) == k), key=lambda p: (by_port[p], [-ord(c) for c in p]))
        need[k] = [top, round(by_port[top] / by[k], 4)]
    return rows, west, need


def build(lanes_dir=LANES, pairs_dir=PAIRS, cache=CACHE, table=None):
    """(document, report). Stops with the reason when a group fails its check, a country has no Census code or a customs port has no point in the atlas."""
    table = table if table is not None else census_countries.read()
    lanes = main_lanes(lanes_dir)
    meta = read_json(os.path.join(cache, "us_port_imports_meta.json"))
    rows = us_port_imports.read_cache_rows(os.path.join(cache, "us_port_imports.csv.gz"))
    if rows is None or meta is None:
        raise SystemExit("build_port_arrivals: the cache of pipeline/trade/us_port_imports.py is not here")
    districts, ports = read_names(os.path.join(cache, "us_district_names.csv")), read_names(os.path.join(cache, "us_port_names.csv"))
    whole = defaultdict(lambda: defaultdict(int))  # {group: {district: tenths of a tonne}}, every seller together
    for g, _, p, t10 in rows:
        whole[g][district_of(p)] += t10
    doc = {"d": "USA", "side": "discharge", "note": NOTE, "places": {}, "ports": {}, "groups": {}}
    report = {"ratio": {}, "none": [], "low": [], "lanes": 0, "unplaced": defaultdict(list), "one": 0, "two": 0, "year": meta["year"],
              "more": {"one": 0, "two": 0, "kt": 0.0}, "part": [], "under": 0}
    for group in sorted(set(lanes) - set(meta["groups"])):
        raise SystemExit(f"build_port_arrivals: the cache has no {group}: run pipeline/trade/us_port_imports.py again")
    for group in sorted(meta["groups"]):
        lane = lanes.get(group)
        year, sellers = (lane["y"], lane["from"]) if lane else ((read_json(os.path.join(pairs_dir, f"{group}.json")) or {}).get("y"), {})
        if year is None:  # a group that the atlas has no trade of
            continue
        if meta["year"] > year:
            raise SystemExit(f"build_port_arrivals: the cache is of {meta['year']}, after the {year} of the lanes of {group}")
        sea = by_sea(group, pairs_dir)
        got = {iso: totals(rows, group, set(census_countries.codes_of(iso, table))) for iso in {*sea, *sellers}}
        if not sum(sea.values()):
            continue
        ratio = sum(sum(v.values()) for v in got.values()) / 10000 / sum(sea.values())
        report["ratio"][group] = ratio
        if not RATIO_MIN <= ratio <= RATIO_MAX and group not in RATIO_KNOWN:
            raise SystemExit(f"build_port_arrivals: {group}: the Bureau's weight is {ratio:.2f} times the tonnage of the pairs by sea (allowed {RATIO_MIN} to {RATIO_MAX}); "
                             "read why, then correct the codes or add the reason to RATIO_KNOWN")
        entry = {**ENTRY, "y": meta["year"], "read": meta["read"][:7], "all": cut_rows({k: (t10 + 5) // 10 for k, t10 in whole[group].items()}, 1000), "from": {}, "pacific": {}, "port": {}}
        for iso in sorted(got):
            tonnes = sum(got[iso].values()) / 10
            if iso in sellers:
                count, kt = report, sellers[iso]
                report["lanes"] += 1
                if tonnes < 0.5:  # under half a tonne: no arrival by ship
                    report["none"].append(f"{group}:{iso}-USA ({kt:,.0f} kt)")
                    entry["from"][iso] = []
                    continue
                if tonnes / 1000 / kt < LOW:
                    report["low"].append(f"{group}:{iso}-USA ({tonnes / 1000 / kt:.0%} of {kt:,.0f} kt)")
            else:
                count, kt = report["more"], sea[iso]
                if tonnes < FLOOR_T:
                    report["under"] += 1
                    continue
                if tonnes / 1000 < FLOOR_PART * kt:
                    report["part"].append(f"{group}:{iso}-USA ({tonnes / 1000 / kt:.1%} of {kt:,.1f} kt)")
                    continue
                count["kt"] += kt
            entry["from"][iso], entry["pacific"][iso], entry["port"][iso] = seller_entry(got[iso], districts)
            count["one" if len(entry["port"][iso]) == 1 else "two"] += 1
            for p, _ in entry["port"][iso].values():
                if P.ARRIVAL_PORTS.get(p) is None or not P._known(P.ARRIVAL_PORTS[p][0]):
                    report["unplaced"][p].append(f"{group}:{iso}-USA")
            doc["places"].update({k: districts[k] for k, _ in entry["from"][iso] if k != "*"})
            doc["ports"].update({p: ports[p] for p, _ in entry["port"][iso].values()})
        if entry["from"]:
            doc["places"].update({k: districts[k] for k, _ in entry["all"] if k != "*"})
            doc["groups"][group] = entry
    if report["unplaced"]:
        raise SystemExit("build_port_arrivals: customs ports that ARRIVAL_PORTS of pipeline/freight/gateways/us_arrivals.py does not place:\n"
                         + "\n".join(f"  {p} {ports[p]}: {', '.join(ls)}" for p, ls in sorted(report["unplaced"].items())))
    return doc, report


def report_lines(doc, report):
    say = "build_port_arrivals: "
    far = sorted(report["ratio"].items(), key=lambda x: x[1])
    return [f"{say}{report['lanes']} main lanes into the United States, {report['one'] + report['two']} with their districts of {report['year']} "
            f"({report['one']} with one district, {report['two']} with two), {len(doc['groups'])} groups, {len(doc['places'])} districts, {len(doc['ports'])} customs ports",
            f"{say}{report['more']['one'] + report['more']['two']} smaller trades by sea with their districts ({report['more']['one']} with one district, {report['more']['two']} with two), "
            f"{report['more']['kt']:,.0f} kt; {report['under']} others under {FLOOR_T} t recorded",
            f"{say}less than {FLOOR_PART:.0%} of the tonnage recorded, the smaller trade keeps the usual port: {', '.join(report['part']) or 'none'}",
            f"{say}no arrival by ship recorded, the lane keeps the ordinary port: {', '.join(report['none']) or 'none'}",
            f"{say}less than half of the lane's tonnage recorded: {', '.join(report['low']) or 'none'}",
            f"{say}weight over the tonnage of the pairs by sea: from {far[0][1]:.2f} ({far[0][0]}) to {far[-1][1]:.2f} ({far[-1][0]}); outside {RATIO_MIN} to {RATIO_MAX}: "
            + (", ".join(f"{g} {r:.2f}" for g, r in far if not RATIO_MIN <= r <= RATIO_MAX) or "none")]


def change_line(old, doc):
    """What has moved since the last file (`old`, None when there was none), and whether the lanes have to be built again."""
    if old == doc:
        return "build_port_arrivals: the file is the same as before, the lanes stand"
    before, now = ({f"{g}:{iso}-USA" for g, e in x.get("groups", {}).items() for iso in e.get("from", {})} for x in (old or {}, doc))

    def names(moved):
        moved = sorted(moved)
        return ", ".join(moved[:NAMED]) + (f" and {len(moved) - NAMED} more" if len(moved) > NAMED else "") or "none"
    return (f"build_port_arrivals: sellers added: {names(now - before)}; taken out: {names(before - now)}; "
            "the file has changed, build the lanes again (pipeline/freight/build_lanes.py)")


def main():
    old = read_json(OUT)
    doc, report = build()
    write(doc, OUT)
    print("\n".join(report_lines(doc, report)))
    print(f"build_port_arrivals: wrote {os.path.relpath(OUT, ROOT)}, {os.path.getsize(OUT):,} bytes")
    print(change_line(old, doc))  # last: docs/UPDATING.md sends the reader to this line
    return 0


if __name__ == "__main__":
    sys.exit(main())
