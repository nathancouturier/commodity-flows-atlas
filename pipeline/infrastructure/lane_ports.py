"""
The port pages of the ports that the lanes name: a port of the trade engine that has no asset, whose pair-end tonnage is large and that the IMF
PortWatch ports table places, becomes a port asset of the atlas.

    .venv/bin/python -I pipeline/infrastructure/lane_ports.py --report   # prints the plan and writes nothing
    .venv/bin/python -I pipeline/infrastructure/lane_ports.py --apply    # settles the ports added before and inserts the planned ones in data/infrastructure/ports.geojson

Input   data/freight/pairs/*.json                  the tonnage: each row of a pairs file counts at both its ends (its `load` and `dis` ports)
        data/freight/ports.json                    the ports of the lanes: `id` (the trade engine's code), `name`, `c` (ISO3), `g` (customs groups, largest
                                                   first), `asset` (the port asset that is this place, when there is one)
        data/freight/lanes/*.json                  the countries that have a lane (the report counts the countries that have a port asset)
        data/infrastructure/ports.geojson          the port assets: their `locode`, `engine` and `portwatch` ids, the month the PortWatch table was read
        data/commodities/index.json                the commodity ids a feature's `k` may hold
        data/countries/index.json                  the countries a port asset may be in (a port of another country is left undecided)
        pipeline/cache/portwatch_ports.csv         the PortWatch ports table: portid, name, iso3, locode, lat, lon, pageid
        pipeline/freight/ports.py                  the routing table: the engine's position of a port, only to find the PortWatch rows near it (read-only;
                                                   a position of the routing table is never written into a feature)
        pipeline/infrastructure/lane_ports_review.json   the decisions of a person: aliases, pairs, holds, the ports that may leave and the table of groups, each with a sentence
Output  with --apply only: one feature of type `port` for each planned port, appended to the text of ports.geojson, and one `engine` array
        in each aliased asset; and, among the ports that this module added earlier (is_rule_added), the `k` of a port whose lanes changed, and the
        features of the ports that no lane names any more taken out (settle), once the review file says under `leave` why each may go: the owner's rule is
        that a main port of its country stays on the map, so --apply writes nothing while one has no decision. The file keeps its order and its format (indent 1, no trailing newline);
        every other byte is unchanged. Nothing is downloaded, no `portwatch` property is ever written (the weekly PortWatch job reads every port that
        has one, and these ports have none on purpose), and the command refuses an id that exists and writes nothing when anything is wrong.

The rule. A port is considered when it has no asset and its pair-end tonnage is at least THRESHOLD_KT. In the order of tonnage:
  alias      the review file maps the port's code to an existing asset: the asset gets the code in an `engine` array (a part of that place: Newark is
             a part of New York-New Jersey) and no feature is added; the threshold is for new pages, so an alias holds at any tonnage;
  rule       a PortWatch row of the port's country (its id starts with `port`: `fso` rows are offshore terminals and are never offered), at most
             MAX_KM from the engine's position, that answers R1 (the row's UN/LOCODE is the port's code; the nearest of several) or R2 (no row answers
             R1 and the names are equal once normalised: portwatch_pairs.rule's rule, including its exclusion of a row whose own name has a
             parenthesis), that no asset holds (the row of a `portwatch` id of ports.geojson, or the row named by the PortWatch page `url` of a port that this module added) and that no larger port of the plan has taken;
  pair       the review file gives the PortWatch row for the code (also within MAX_KM, also not taken);
  hold       the review file says why the port has no page (no PortWatch position within MAX_KM, a floating terminal, an offshore row);
  undecided  none of the above: listed by --report, not an error.
A port below the threshold gets no page of its own. A port with no position of a source with a stated status gets no page: it is not placed from the
routing table and no position is typed. A port that has its page keeps it below the threshold, as long as a lane or a pair names the port: the page
says "the lane pages of the atlas that name this port", so it cannot stay as it is when none does (its port was chosen by a rule that a page read since replaced, or
is published as "Port not known"), and its commodities are those of the lanes of the day. A person then decides, port by port (the owner's rule of 30 December 2026): a main
port of its country stays, written by hand with a page that names its cargo (Helsinki, Pointe Noire, Samsun, Southampton); another one leaves, with the reason under `leave`.

The feature has the properties of the ports that PortWatch alone places, in their order, and none that holds a figure or a status: no `portwatch`,
`output`, `capacity`, `limits`, `maxClass`. Its `locode` is the engine's code (the field means "the code of the place in the trade engine"), its
position the PortWatch row's, its `k` the commodity pages that the port's customs groups belong to (the `groups` table of the review file).
"""
import argparse
import csv
import glob
import importlib.util
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import portwatch_pairs as PP  # noqa: E402  (km_between, norm, MAX_KM: the pairing rule of the port assets that PortWatch places)

ROOT = PP.ROOT
GEOJSON = PP.PORTS
TABLE = PP.TABLE
PAIRS = os.path.join(ROOT, "data", "freight", "pairs")
LANES = os.path.join(ROOT, "data", "freight", "lanes")
INDEX = os.path.join(ROOT, "data", "freight", "ports.json")
COMMODITIES = os.path.join(ROOT, "data", "commodities", "index.json")
COUNTRIES = os.path.join(ROOT, "data", "countries", "index.json")
ROUTING_TABLE = os.path.join(ROOT, "pipeline", "freight", "ports.py")
REVIEW = os.path.join(HERE, "lane_ports_review.json")

# An Atlas assumption: below 10 Mt (10,000 kt) of pair-end tonnage, a port of the lanes does not get a page of its own from this rule. The figure is the
# tonnage of the pairs tables of one year (a row counts at both ends), so it is a size of the port in the atlas's lanes, not the port's own traffic.
THRESHOLD_KT = 10000
GROUPS_PER_PORT = 3  # the rule of data/freight/ports.json: a port keeps its largest groups; `k` of a feature keeps at most as many commodity ids
MAX_KM = PP.MAX_KM
NOTE_TAIL = "Commodities: the lane pages of the atlas that name this port."
PROPERTY_ORDER = ["id", "name", "type", "k", "c", "locode", "status", "note", "coord", "s", "url", "read"]
PORTWATCH_PAGE = "https://portwatch.imf.org/pages/"
LOCODE = re.compile(r"^[A-Z]{2}[A-Z0-9]{3}$")
PORTWATCH_ID = re.compile(r"^port\d+$")


# ------------------------------------------------------------------------------------------------------------------------------ reading
def pair_end_kt(pairs_dir=PAIRS):
    """{port code: kt}: the sum of the `kt` of every row of every pairs file whose `load` or `dis` column names the port (a row counts at both its ends)."""
    kt = defaultdict(float)
    for f in sorted(glob.glob(os.path.join(pairs_dir, "*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        c = {k: i for i, k in enumerate(d["cols"])}
        for r in d["rows"]:
            for col in ("load", "dis"):
                i = r[c[col]]
                if i is None or i < 0 or d["ports"][i][0].startswith("?"):  # not routed, or a port that is not known (ports.UNKNOWN_MARK)
                    continue
                kt[d["ports"][i][0]] += r[c["kt"]]
    return dict(kt)


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_index(path=INDEX):
    return load_json(path)["ports"]


def load_commodity_ids(path=COMMODITIES):
    return {c["id"] for c in load_json(path)}


def load_country_ids(path=COUNTRIES):
    return {c["c"] for c in load_json(path)}


def load_review(path=REVIEW):
    d = load_json(path)
    return {k: d.get(k, {}) for k in ("alias", "pair", "hold", "leave", "groups")}


def undecided_to_leave(gone, review):
    """The ports that no lane names any more and that the review file does not say may go: a main port of its country stays on the map, so a person looks at each first."""
    return [i for i in gone if i not in review.get("leave", {})]


def lane_countries(lanes_dir=LANES):
    """The countries (ISO3) that are the origin or the destination of a main lane."""
    out = set()
    for f in sorted(glob.glob(os.path.join(lanes_dir, "*.json"))):
        for ln in load_json(f).get("lanes", []):
            if ln.get("set") == "main":
                out.update((ln["o"], ln["d"]))
    return out


def routing_position(code):
    """(lon, lat) of a port in the routing table of the trade engine (pipeline/freight/ports.py), or None. Used only to find the PortWatch rows near it."""
    global _ROUTING
    if _ROUTING is None:
        spec = importlib.util.spec_from_file_location("atlas_routing_ports", ROUTING_TABLE)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _ROUTING = mod
    try:
        return tuple(_ROUTING.port(code)["at"])
    except KeyError:
        return None


_ROUTING = None


def is_rule_added(props):
    """A feature that this module added: PortWatch alone places it and it carries no PortWatch id."""
    return props.get("s") == "portwatch-ports" and "portwatch" not in props and str(props.get("note", "")).endswith(NOTE_TAIL)


def read_month(features):
    """The month the PortWatch table was read, as the existing features that cite it carry it (never the clock)."""
    months = {f["properties"]["read"] for f in features if f["properties"].get("s") == "portwatch-ports" and "read" in f["properties"]}
    if len(months) != 1:
        raise ValueError("the features that cite the PortWatch table carry %s as `read`: one month is needed" % (sorted(months) or "none"))
    return months.pop()


# ------------------------------------------------------------------------------------------------------------------------------ the groups
def map_groups(groups, commodity_ids, table):
    """(k, dropped, capped): the commodity ids of a port's customs groups, in the order of the groups, each once, at most GROUPS_PER_PORT.
    A group that is a commodity id maps to itself; any other group is read from `table` (the `groups` table of the review file); a group the table does
    not know is dropped (it has no commodity page of its own)."""
    k, dropped = [], []
    for g in groups:
        if g in table:
            ids = [i for i in table[g]["k"] if i in commodity_ids]
        elif g in commodity_ids:
            ids = [g]
        else:
            ids = []
        if not ids:
            dropped.append(g)
        for i in ids:
            if i not in k:
                k.append(i)
    return k[:GROUPS_PER_PORT], dropped, len(k) > GROUPS_PER_PORT


def slug(name):
    """The ASCII lower-case slug of a name, words joined by hyphens."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def new_id(name, c, taken):
    """The slug of the name; on a collision with any id taken, the slug with `-` and the lower-case ISO3."""
    s = slug(name)
    if s and s not in taken:
        return s
    return "%s-%s" % (s, c.lower())


# ------------------------------------------------------------------------------------------------------------------------------ the plan
def rule_row(name, code, c, lon, lat, table, taken):
    """The PortWatch row the rule gives for a port of the engine: {"rule": "R1" | "R2", "row", "km", "blocked": None | portid}, or None.
    `taken` are the row ids that an asset or a larger port of the plan holds; a row that answers the rule and is taken is returned with `blocked`."""
    near = sorted(((PP.km_between(lat, lon, float(r["lat"]), float(r["lon"])), r) for r in table if r["iso3"] == c and r["portid"].startswith("port")),
                  key=lambda t: t[0])
    near = [t for t in near if t[0] <= MAX_KM]
    for km, row in near:
        if code and row["locode"] == code:
            return {"rule": "R1", "row": row, "km": km, "blocked": row["portid"] if row["portid"] in taken else None}
    want = PP.norm(name)
    if want:
        for km, row in near:
            if "(" not in row["name"] and PP.norm(row["name"]) == want:
                return {"rule": "R2", "row": row, "km": km, "blocked": row["portid"] if row["portid"] in taken else None}
    return None


def held_rows(props, table):
    """The ids of the PortWatch rows that the port assets hold: the row of each `portwatch` id, and the row that the `url` of each feature that PortWatch
    placed names (a port that this module added has no `portwatch` id, so its row is read from its page: a later run must not place a second port on it)."""
    by_page = {r["pageid"]: r["portid"] for r in table if r["pageid"]}
    out = {p["portwatch"] for p in props if p.get("portwatch")}
    for p in props:
        url = str(p.get("url", ""))
        if p.get("s") == "portwatch-ports" and url.startswith(PORTWATCH_PAGE) and url[len(PORTWATCH_PAGE):] in by_page:
            out.add(by_page[url[len(PORTWATCH_PAGE):]])
    return out


def plan(index, tonnage, table, features, review, commodity_ids, position=routing_position, threshold=None, countries=None):
    """What the rule does with the ports of the lanes that have no asset.

    Returns {"entries", "problems", "stale", "dropped", "capped", "n_ports", "n_without_asset", "threshold"}.
    Each entry is {"code", "name", "c", "kt", "g", "class": "alias" | "rule" | "pair" | "hold" | "undecided", "why", and for a rule or a pair
    "rule" ("R1", "R2" or "review"), "row" (the PortWatch row), "km", "feature"; for an alias "asset"}, largest port first."""
    threshold = THRESHOLD_KT if threshold is None else threshold
    props = [f["properties"] for f in features]
    have_code = {p["locode"] for p in props if p.get("locode")} | {c for p in props for c in p.get("engine", [])}
    taken = held_rows(props, table)
    assets = {p["id"]: p for p in props}
    ids = {p["id"] for p in props}
    by_row = {r["portid"]: r for r in table}
    problems = []
    entries = []
    dropped, capped = defaultdict(int), []
    month = read_month(features) if features else None
    candidates = [p for p in index if not p.get("asset") and p["id"] not in have_code and (tonnage.get(p["id"], 0) >= threshold or p["id"] in review["alias"])]
    candidates.sort(key=lambda p: (-tonnage.get(p["id"], 0), p["id"]))
    for p in candidates:
        code = p["id"]
        e = {"code": code, "name": p["name"], "c": p["c"], "kt": tonnage.get(code, 0), "g": list(p.get("g", [])), "class": None, "why": ""}
        entries.append(e)
        al = review["alias"].get(code)
        if al:
            if al.get("asset") in assets and assets[al["asset"]].get("type") == "port":
                e.update({"class": "alias", "asset": al["asset"], "why": al.get("why", "")})
            else:
                problems.append("the review file maps %s to the asset %r, which is not a port asset of ports.geojson" % (code, al.get("asset")))
                e.update({"class": "undecided", "why": "the review file names an asset that does not exist"})
            continue
        pos = position(code)
        found = None
        if pos is not None:
            found = rule_row(p["name"], code, p["c"], pos[0], pos[1], table, taken)
        if found and not found["blocked"]:
            e.update({"class": "rule", "rule": found["rule"], "row": found["row"], "km": found["km"]})
        else:
            pr = review["pair"].get(code)
            if pr:
                row = by_row.get(pr["portwatch"])
                km = None if row is None or pos is None else PP.km_between(pos[1], pos[0], float(row["lat"]), float(row["lon"]))
                if row is None or not row["portid"].startswith("port") or row["iso3"] != p["c"]:
                    problems.append("the review file pairs %s with %r, which is not a `port` row of %s in the PortWatch table" % (code, pr["portwatch"], p["c"]))
                elif km is None or km > MAX_KM:
                    problems.append("the review file pairs %s with %s, which is not within %d km of the engine's position" % (code, pr["portwatch"], MAX_KM))
                elif row["portid"] in taken:
                    e.update({"class": "undecided", "why": "the row %s that the review file gives is already held" % row["portid"]})
                else:
                    e.update({"class": "pair", "rule": "review", "row": row, "km": km, "why": pr.get("why", "")})
            elif code in review["hold"]:
                e.update({"class": "hold", "why": review["hold"][code]})
            elif found:
                e.update({"class": "undecided", "why": "the PortWatch row %s (%s) answers %s but is already held by an asset or by a larger port of the plan"
                          % (found["row"]["portid"], found["row"]["name"], found["rule"])})
            elif pos is None:
                e.update({"class": "undecided", "why": "no position in the routing table, so no PortWatch row can be looked for"})
            else:
                e.update({"class": "undecided", "why": "no PortWatch port row of its country within %d km answers its code or its name" % MAX_KM})
        if e["class"] in ("rule", "pair"):
            row = e["row"]
            if not row["pageid"]:
                e.update({"class": "undecided", "why": "the PortWatch row %s has no page" % row["portid"]})
                continue
            if countries is not None and e["c"] not in countries:
                e.update({"class": "undecided", "why": "its country %s is not in data/countries/index.json, which a port asset's country must be" % e["c"]})
                continue
            k, drop, cap = map_groups(e["g"], commodity_ids, review["groups"])
            for g in drop:
                dropped[g] += 1
            if not k:
                e.update({"class": "undecided", "why": "none of its customs groups belongs to a commodity page"})
                continue
            if cap:
                capped.append(code)
            taken.add(row["portid"])
            fid = new_id(e["name"], e["c"], ids)
            if fid in ids:
                problems.append("the id %s of %s is taken even with the ISO3" % (fid, code))
            ids.add(fid)
            e["feature"] = make_feature(fid, e, k, month)
    stale = sorted(code for section in ("alias", "pair", "hold") for code in review[section] if code not in {p["id"] for p in index})
    return {"entries": entries, "problems": problems, "stale": stale, "dropped": dict(dropped), "capped": capped, "n_ports": len(index),
            "n_without_asset": sum(1 for p in index if not p.get("asset") and p["id"] not in have_code), "threshold": threshold}


def settle(features, index, commodity_ids, review):
    """The features with the ports that this module added brought in line with the lanes of today: (features, gone, moved).
    gone: the ids of the ports that data/freight/ports.json no longer has, taken out (main() asks for a decision on each first); moved: [(id, old `k`, new `k`)]. A port added by hand or by the
    weekly job is never touched, nor is an added port whose customs groups belong to no commodity page (it keeps its `k`)."""
    ports = {p["id"]: p for p in index}
    out, gone, moved = [], [], []
    for f in features:
        p = f["properties"]
        if is_rule_added(p):
            q = ports.get(p["locode"])
            if q is None:
                gone.append(p["id"])
                continue
            k = map_groups(q.get("g", []), commodity_ids, review["groups"])[0]
            if k and k != p["k"]:
                moved.append((p["id"], p["k"], k))
                f = {**f, "properties": {**p, "k": k}}
        out.append(f)
    return out, gone, moved


def settle_text(text, index, commodity_ids, review):
    """The text of ports.geojson after settle(), and what changed. Raises ValueError, writing nothing, when the file is not in its own format."""
    doc = json.loads(text)
    feats, gone, moved = settle(doc["features"], index, commodity_ids, review)
    if not gone and not moved:
        return text, gone, moved
    if json.dumps(doc, indent=1, ensure_ascii=False) != text:
        raise ValueError("the file is not in its format (indent 1, no trailing newline)")
    return json.dumps({**doc, "features": feats}, indent=1, ensure_ascii=False), gone, moved


def make_feature(fid, e, k, month):
    row = e["row"]
    first = ("Position and UN/LOCODE from the IMF PortWatch ports database." if row["locode"] == e["code"] else
             "Position from the IMF PortWatch ports database (its port: %s); code of the trade engine." % row["name"])
    props = {"id": fid, "name": e["name"], "type": "port", "k": k, "c": e["c"], "locode": e["code"], "status": "not-stated", "note": first + " " + NOTE_TAIL,
             "coord": "approx", "s": "portwatch-ports", "url": PORTWATCH_PAGE + row["pageid"], "read": month}
    assert list(props) == PROPERTY_ORDER
    return {"type": "Feature", "properties": props, "geometry": {"type": "Point", "coordinates": [round(float(row["lon"]), 4), round(float(row["lat"]), 4)]}}


def check_review(review, commodity_ids):
    """The problems of the review file's own shape: a sentence missing, a code or a PortWatch id of the wrong form, a group that maps to nothing."""
    out = []
    for code, e in review["alias"].items():
        if not LOCODE.match(code) or not (e.get("asset") and e.get("why", "").strip()):
            out.append("alias %s needs an engine code, an `asset` and a `why`" % code)
    for code, e in review["pair"].items():
        if not LOCODE.match(code) or not PORTWATCH_ID.match(e.get("portwatch", "")) or not e.get("why", "").strip():
            out.append("pair %s needs an engine code, a `portwatch` id (portNNN) and a `why`" % code)
    for code, why in review["hold"].items():
        if not LOCODE.match(code) or not (isinstance(why, str) and why.strip()):
            out.append("hold %s needs an engine code and a reason" % code)
    for fid, why in review.get("leave", {}).items():
        if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", fid) or not (isinstance(why, str) and why.strip()):
            out.append("leave %s needs the id of a port asset and a reason" % fid)
    for g, e in review["groups"].items():
        if not e.get("k") or not e.get("why", "").strip() or any(i not in commodity_ids for i in e["k"]):
            out.append("groups %s needs commodity ids of data/commodities/index.json and a `why`" % g)
    both = sorted(set(review["alias"]) & set(review["pair"]) | set(review["alias"]) & set(review["hold"]) | set(review["pair"]) & set(review["hold"]))
    out.extend("%s is in more than one of alias, pair and hold" % c for c in both)
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the numbers of the report
def coverage(index_codes, tonnage, features, entries):
    """Pair-end tonnage with a page before the rule and after it. Before: the ports whose asset is not one this module added (and no alias);
    after: every code an asset holds (`locode` or `engine`) and every code the plan would add. Stable whether or not --apply has run."""
    total = sum(tonnage.values())
    base = {f["properties"]["locode"] for f in features if f["properties"].get("locode") and not is_rule_added(f["properties"])}
    after = base | {f["properties"]["locode"] for f in features if f["properties"].get("locode")} | {c for f in features for c in f["properties"].get("engine", [])}
    after |= {e["code"] for e in entries if e["class"] in ("alias", "rule", "pair")}
    kt = lambda codes: sum(v for c, v in tonnage.items() if c in codes)  # noqa: E731
    return {"total": total, "before": kt(base), "after": kt(after)}


def country_counts(lane_c, features, entries):
    """Countries that have a lane, and of them those with a port asset before the rule (not counting what this module added) and after it."""
    before = {f["properties"]["c"] for f in features if not is_rule_added(f["properties"])} & lane_c
    after = ({f["properties"]["c"] for f in features} | {e["c"] for e in entries if e["class"] in ("rule", "pair")}) & lane_c
    return {"lane": len(lane_c), "before": len(before), "after": len(after)}


def report(result, cov, ctry, review, index_codes, out=None, gone=(), moved=()):
    out = out or sys.stdout
    w = lambda s="": out.write(s + "\n")  # noqa: E731
    es = result["entries"]
    n = lambda cl: sum(1 for e in es if e["class"] == cl)  # noqa: E731
    w("Threshold: %d kt (%.0f Mt) of pair-end tonnage, an Atlas assumption (THRESHOLD_KT)." % (result["threshold"], result["threshold"] / 1000))
    w("Ports of the lanes: %d; with no asset and no code held by an asset: %d; of them at or above the threshold: %d." % (result["n_ports"], result["n_without_asset"], len(es)))
    r1 = sum(1 for e in es if e["class"] == "rule" and e["rule"] == "R1")
    r2 = sum(1 for e in es if e["class"] == "rule" and e["rule"] == "R2")
    w("Planned by rule %d (R1 %d, R2 %d), by pair %d, by alias %d; held %d; undecided %d." % (r1 + r2, r1, r2, n("pair"), n("alias"), n("hold"), n("undecided")))
    w("Ports added earlier that no lane names any more: %s." % (", ".join(gone) or "none"))
    waiting = undecided_to_leave(gone, review)
    if waiting:
        w("  With no decision yet (a main port of its country stays; for another one, the reason goes under `leave` of the review file; --apply waits): %s." % ", ".join(waiting))
    w("Ports added earlier whose commodities follow the lanes (`k` rewritten by --apply): %d." % len(moved))
    for fid, old, new in moved:
        w("  %s: %s -> %s" % (fid, ", ".join(old), ", ".join(new)))
    w()
    w("Planned features (code, name, class, PortWatch row and name, km, kt):")
    for e in es:
        if e["class"] in ("rule", "pair"):
            tag = e["rule"] if e["rule"] != "review" else "pair"
            w("  %-6s %-5s %-34s %-9s %-30s %5.1f km %9.1f kt  -> id %s" % (tag, e["code"], e["name"][:34], e["row"]["portid"], e["row"]["name"][:30], e["km"], e["kt"],
                                                                         e["feature"]["properties"]["id"]))
    w()
    w("Each R2 and each pair, with both names and the distance:")
    for e in es:
        if e["class"] in ("rule", "pair") and e["rule"] != "R1":
            w("  %s %s: engine \"%s\" and PortWatch \"%s\" (%s, code %s), %.1f km" % ("R2  " if e["rule"] == "R2" else "pair", e["code"], e["name"], e["row"]["name"],
                                                                                  e["row"]["portid"], e["row"]["locode"] or "none", e["km"]))
    w()
    w("Aliases (an `engine` code on an existing asset):")
    for e in es:
        if e["class"] == "alias":
            w("  %s %s -> %s: %s" % (e["code"], e["name"], e["asset"], e["why"]))
    w("Holds:")
    for e in es:
        if e["class"] == "hold":
            w("  %s %s (%s, %.0f kt): %s" % (e["code"], e["name"], e["c"], e["kt"], e["why"]))
    w("Undecided (a release step: read each):")
    for e in es:
        if e["class"] == "undecided":
            w("  %s %s (%s, %.0f kt): %s" % (e["code"], e["name"], e["c"], e["kt"], e["why"]))
    w()
    w("Pair-end tonnage with a page: before %.2f%% of %.0f kt, after %.2f%%." % (100 * cov["before"] / cov["total"], cov["total"], 100 * cov["after"] / cov["total"]))
    w("Countries that have a lane: %d; with a port asset before %d (without %d), after %d (without %d)." % (
        ctry["lane"], ctry["before"], ctry["lane"] - ctry["before"], ctry["after"], ctry["lane"] - ctry["after"]))
    w("Review entries whose code is not a port of data/freight/ports.json (stale, not an error): %s." % (", ".join(result["stale"]) or "none"))
    w("Groups dropped from `k` (no commodity page of their own; ports concerned): %s." % (", ".join("%s (%d)" % kv for kv in sorted(result["dropped"].items())) or "none"))
    w("Ports whose commodity ids were cut to %d: %s." % (GROUPS_PER_PORT, ", ".join(result["capped"]) or "none"))
    for p in result["problems"]:
        w("PROBLEM: " + p)


# ------------------------------------------------------------------------------------------------------------------------------ the text of the file
def _engine_lines(codes):
    return json.dumps({"engine": codes}, indent=1, ensure_ascii=False).split("\n")[1:-1]


def _with_engine(props, codes):
    """The properties with `engine` after `locode` (after `c` where the asset has no locode), as the text insertion places it."""
    out = {}
    for k, v in props.items():
        out[k] = v
        if k == ("locode" if "locode" in props else "c"):
            out["engine"] = codes
    return out


def apply_text(text, result):
    """The text of ports.geojson with the planned features appended and the `engine` arrays inserted; every other byte is the old file's.
    Raises ValueError, writing nothing, when a feature's id exists, a feature has a `portwatch`, or the result is not the old document plus the changes."""
    doc = json.loads(text)
    canonical = json.dumps(doc, indent=1, ensure_ascii=False) == text
    feats = [e["feature"] for e in result["entries"] if e["class"] in ("rule", "pair")]
    aliases = defaultdict(list)
    for e in result["entries"]:
        if e["class"] == "alias":
            aliases[e["asset"]].append(e["code"])
    existing = {f["properties"]["id"] for f in doc["features"]}
    for f in feats:
        if f["properties"]["id"] in existing:
            raise ValueError("the id %s exists in ports.geojson" % f["properties"]["id"])
        if "portwatch" in f["properties"]:
            raise ValueError("%s carries a `portwatch` property: this module never writes one" % f["properties"]["id"])
    by_id = {f["properties"]["id"]: f for f in doc["features"]}
    for aid, codes in aliases.items():
        if "engine" in by_id[aid]["properties"]:
            raise ValueError("%s has an `engine` array already: edit it by hand" % aid)
    # the `engine` arrays, after the `locode` line (after the `c` line of an asset with no locode)
    lines, out, current = text.split("\n"), [], None
    pending = dict(aliases)
    for line in lines:
        out.append(line)
        m = re.match(r'^    "id": "([^"]+)",$', line)
        if m:
            current = m.group(1)
        elif current in pending and re.match(r'^    "%s": ".*",$' % ("locode" if "locode" in by_id[current]["properties"] else "c"), line):
            out.extend("   " + ln for ln in _engine_lines(pending.pop(current)))
            out[-1] += ","
            current = None
    if pending:
        raise ValueError("no place to insert `engine` in: " + ", ".join(sorted(pending)))
    new = "\n".join(out)
    if feats:
        tail = "\n  }\n ]\n}"
        if not new.endswith(tail):
            raise ValueError("the file does not end as expected")
        block = ",\n".join("\n".join("  " + ln for ln in json.dumps(f, indent=1, ensure_ascii=False).split("\n")) for f in feats)
        new = new[:-len(tail)] + "\n  },\n" + block + "\n ]\n}"
    expected = json.loads(text)
    for aid, codes in aliases.items():
        by = {f["properties"]["id"]: f for f in expected["features"]}[aid]
        by["properties"] = _with_engine(by["properties"], codes)
    expected["features"].extend(feats)
    if json.loads(new) != expected:
        raise ValueError("the new text is not the old document plus the planned changes")
    if canonical and json.dumps(expected, indent=1, ensure_ascii=False) != new:
        raise ValueError("the new text is not in the format of the file (indent 1)")
    return new


# ------------------------------------------------------------------------------------------------------------------------------ the command
def build(paths=None):
    p = {"pairs": PAIRS, "index": INDEX, "lanes": LANES, "geojson": GEOJSON, "table": TABLE, "commodities": COMMODITIES, "countries": COUNTRIES, "review": REVIEW}
    p.update(paths or {})
    index = load_index(p["index"])
    tonnage = pair_end_kt(p["pairs"])
    table = PP.load_table(p["table"])
    review = load_review(p["review"])
    ids = load_commodity_ids(p["commodities"])
    features, gone, moved = settle(load_json(p["geojson"])["features"], index, ids, review)
    result = plan(index, tonnage, table, features, review, ids, countries=load_country_ids(p["countries"]))
    result.update(gone=gone, moved=moved)
    result["problems"] = check_review(review, ids) + result["problems"]
    cov = coverage({x["id"] for x in index}, tonnage, features, result["entries"])
    ctry = country_counts(lane_countries(p["lanes"]), features, result["entries"])
    return result, cov, ctry, review, index, features, p


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1].strip())
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--report", action="store_true", help="print the plan; write nothing")
    mode.add_argument("--apply", action="store_true", help="insert the planned ports into ports.geojson")
    args = ap.parse_args(argv)
    result, cov, ctry, review, index, features, p = build()
    if args.report:
        report(result, cov, ctry, review, {x["id"] for x in index}, gone=result.get("gone", []), moved=result.get("moved", []))
        return 0
    if result["problems"]:
        print("lane_ports: nothing written; %d problem(s):" % len(result["problems"]), file=sys.stderr)
        for line in result["problems"]:
            print("  " + line, file=sys.stderr)
        return 1
    todo = [e for e in result["entries"] if e["class"] in ("alias", "rule", "pair")]
    with open(p["geojson"], encoding="utf-8", newline="") as fh:
        text = fh.read()
    try:
        new, gone, moved = settle_text(text, index, load_commodity_ids(p.get("commodities", COMMODITIES)), review)
        waiting = undecided_to_leave(gone, review)
        if waiting:
            print("lane_ports: nothing written: no lane names %s any more. A main port of its country stays on the map: write it by hand, with a page that names its cargo. For another one, "
                  "give the reason under `leave` of %s." % (", ".join(waiting), os.path.relpath(REVIEW, ROOT)), file=sys.stderr)
            return 1
        if not todo and not gone and not moved:
            print("lane_ports: nothing to do (every planned port is in %s already)" % os.path.relpath(p["geojson"], ROOT))
            return 0
        new = apply_text(new, result)
    except ValueError as e:
        print("lane_ports: nothing written: %s" % e, file=sys.stderr)
        return 1
    with open(p["geojson"], "w", encoding="utf-8", newline="") as fh:
        fh.write(new)
    n = lambda cl: sum(1 for e in todo if e["class"] == cl)  # noqa: E731
    print("lane_ports: %d ports added (%d by rule, %d by review), %d aliases (`engine`), %d ports taken out, %d with other commodities in %s" % (
        n("rule") + n("pair"), n("rule"), n("pair"), n("alias"), len(gone), len(moved), os.path.relpath(p["geojson"], ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
