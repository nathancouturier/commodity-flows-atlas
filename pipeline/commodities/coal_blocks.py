"""
Coal by type, by pair, by port and by rank: data/commodities/coal/blocks.json, read by both coal pages when they open
(web/src/components/CoalBlocks.tsx); no other page asks for it.

    types   the 14 largest exporters of all coal, each split into thermal and metallurgical coal (EIA International: the exporter's own report)
    pairs   three separate groups, each with its own source, year and definition: Australia as a whole (the Department's table 41), the
            United States (EIA's file of exports as declared) and Queensland (the producers' sales to export); nothing is added from one
            group to another and no figure is subtracted from a customs figure
    ports   Queensland by port of loading, the United States by customs district
    rank    the ten largest producers of all coal by the ranks EIA publishes, a world row, and the grades of the two priced coals
    grades  the quoted grades of the two priced coals, the first sentence of the price series' own definition

The module is pure: no network, no raw/. Its inputs are the `Eia` instance of build_commodities.py (the reading of EIA's international file),
the page file `thermal-coal` (its Main flows, for the check of the Department's figures) and the tracked caches of pipeline/cache read through
pipeline/trade/metcoal.py and pipeline/trade/aus_req_coal.py. build_commodities.py calls `build` in its own run, so that the file is rebuilt
beside the files it reads; `inputs` of the file names the years it was built from.

    build(docs, eia, customs_year, out_dir)   writes out_dir/blocks.json and returns its path, or None when no block could be built

A block that cannot be built is left out of the file, not written empty. When a file exists already and any block cannot be built, `build`
raises and the file is kept byte for byte: the caller prints one warning and the run goes on.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "trade"))
import aus_req_coal  # noqa: E402  (the Department's table 41, coal blocks: the tracked cache)
import metcoal  # noqa: E402  (Queensland and the United States by pair and by port: the tracked cache)

FILE = os.path.join("data", "commodities", "coal", "blocks.json")
ID = "coal"
QLD, US, AUS = "qld-coal-sales", "eia-coal", "disr-req"
PRICE_SOURCE_CREDIT = "World Bank Pink Sheet"

PAIR_MIN = 0.5  # Mt. Atlas choice: the floor of a lane
PAIR_TOLERANCE = 0.02  # Atlas choice: two figures of the same pair "agree" when they are within this share of one another
RANK_TOLERANCE = 0.005  # Atlas choice: the five ranks of a row add to its all-coal figure within this share
TOP_EXPORTERS = 14
TOP_PRODUCERS = 10
TOP_DISTRICTS = 5

# the series of EIA's international file, (family, unit) as the `Eia` class of build_commodities.py keys them: thousand metric tons
ALL_EXPORTS, MET_EXPORTS, ALL_PRODUCTION = ("7-4", "MT"), ("130-4", "MT"), ("7-1", "MT")
RANKS = [("anthracite", ("11-1", "MT")), ("bituminous", ("12-1", "MT")), ("subbituminous", ("119-1", "MT")),
         ("lignite", ("14-1", "MT")), ("metallurgical", ("130-1", "MT"))]
GRADE_SERIES = ("coal-aus-m", "coal-zaf-m")
NEWCASTLE_REPORTS = "https://pon.com.au/trade-and-business/trade-overview-reports/"

NOTE_TYPES = ("EIA's split is the exporter's own report: a share of the exporter's coal, not of any pair. No source read splits Russia's, "
              "Canada's or Mongolia's coal by destination.")
NOTE_THERMAL = "Thermal coal is EIA's all coal minus its metallurgical coal, country by country (Atlas calc); EIA has no thermal series."
NOTE_PORTS_QLD = ("The file names Hay Point and Dalrymple Bay as two ports, and the table keeps them as two rows; the atlas draws one port on the map for the two. "
                  "The file gives the port of loading in total and the destination in total: it has no port by destination.")
NOTE_PORTS_US = "A customs district as the EIA names it; a district is not a port."
NOTE_NSW = ("New South Wales ports (Newcastle, Port Kembla) are not in this table: the Port of Newcastle's monthly reports give no split by type "
            "and no page read states terms of reuse.")
NOTE_RANK = ("The ranks are those EIA publishes for each country; the five ranks of a row add to its production of all coal within "
             f"{RANK_TOLERANCE:.1%} (Atlas calc), and a row that does not carries its own note.")

WORDS = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
_NAMES = {}


def name_of(iso):
    """The name of a country as the atlas prints it (data/countries/index.json)."""
    if not _NAMES:
        with open(os.path.join(ROOT, "data", "countries", "index.json"), encoding="utf-8") as f:
            _NAMES.update({c["c"]: c["name"] for c in json.load(f)})
    return _NAMES.get(iso, iso)


def word(n):
    return WORDS[n] if 0 <= n < len(WORDS) else str(n)


def mt(thousand_tonnes):
    """EIA's thousand metric tons as Mt, to the three decimals the unit of the file allows."""
    return round(thousand_tonnes * 1e-3, 3) + 0.0


def mt_t(tonnes):
    """Tonnes as Mt, to three decimals."""
    return round(tonnes / 1e6, 3) + 0.0


def one(v):
    return f"{v:.1f}"


# ---------------------------------------------------------------------------------------------------------------- types
def types_block(eia):
    """The exporters' own split, for the latest year in which EIA gives world exports of all coal and of metallurgical coal: the 14 largest exporters of
    all coal (countries only, positive values: `eia.country_values`), thermal = all - metallurgical clamped at 0 as `Eia.minus` does, share = met / all (at most 1: a metallurgical figure above the total leaves no thermal coal)."""
    if eia is None:
        return None
    y = eia.latest_year(ALL_EXPORTS, MET_EXPORTS)
    total = sorted(eia.country_values(ALL_EXPORTS, y), key=lambda r: (-r[1], r[0]))[:TOP_EXPORTERS]
    met = dict(eia.country_values(MET_EXPORTS, y))
    rows = []
    for c, v in total:
        m = met.get(c, 0.0)  # a country missing in the metallurgical table has no metallurgical coal in the file
        t = v - m
        if t < -1e-6:  # exactly as Eia.minus: a metallurgical figure above the total leaves no thermal coal
            t = 0.0
        rows.append({"c": c, "all": mt(v), "thermal": mt(t), "met": mt(m), "share": round(min(m / v, 1.0), 4)})
    world = {"all": mt(eia.s[ALL_EXPORTS]["WORL"][y]), "met": mt(eia.s[MET_EXPORTS]["WORL"][y])}
    return {"y": y, "s": "eia-intl", "u": "Mt", "world": world, "rows": rows, "n": NOTE_TYPES + " " + NOTE_THERMAL}


# ----------------------------------------------------------------------------------------------------------------- pairs
def _by_destination(src):
    """How a source's own file cuts its figures by destination, from the definition of its meta file."""
    m = re.search(r"by destination(?: country| as the file gives it)", metcoal.meta(src)["definition"])
    if not m:
        raise ValueError(f"the definition of {src} does not say how its figures are cut by destination")
    return m.group(0)


def _customs(flows, o, d, year):
    """The customs record of all coal of a pair on the page, in Mt, or None."""
    for f in flows or []:
        if f.get("o") == o and f.get("d") == d and f.get("y") == year and isinstance(f.get("v"), (int, float)):
            return float(f["v"])
    return None


def check_sentence(rows, flows, customs_year):
    """The sentence under the Australian group, written from the numbers: for each market the Department's two figures are added and compared with
    the customs record of all coal of the pair on the thermal coal page (BACI, the customs year). Returns (sentence, within, of)."""
    inside, outside = [], []
    for r in rows:
        both = r["met"] + r["thermal"]
        cust = _customs(flows, "AUS", r["d"], customs_year)
        if cust is None:
            outside.append((float("inf"), f"{name_of(r['d'])}: no customs row on the page"))
            continue
        gap = both / cust - 1
        if abs(gap) <= PAIR_TOLERANCE:
            inside.append((cust, f"{name_of(r['d'])} {one(both)} against {one(cust)} Mt"))
        else:
            outside.append((abs(gap), f"{name_of(r['d'])} {abs(gap):.0%} {'below' if gap < 0 else 'above'}"))
    n, m = len(inside), len(rows)
    count = f"all {word(m)} markets" if n == m else f"none of the {word(m)} markets" if n == 0 else f"{word(n)} of the {word(m)} markets"
    s = f"For {count} the Department's two figures add to within {PAIR_TOLERANCE:.0%} of the customs record of all coal"
    if inside:
        s += f" ({max(inside)[1]})"  # the largest market within the tolerance is the example
    if outside:
        s += "; the others: " + ", ".join(t for _, t in sorted(outside))
    return s + " (Atlas calc)", n, m


def _compare_note(aus, eia):
    """EIA's figure for Australia's metallurgical exports and the Department's, of the Department's year, and the totals they add to: both read, no explanation."""
    if eia is None:
        return None
    y = aus["y"]
    try:
        e_all, e_met = eia.s[ALL_EXPORTS]["AUS"][y], eia.s[MET_EXPORTS]["AUS"][y]
    except KeyError:
        return None
    d_met, d_thermal = aus["met"]["total"], aus["thermal"]["total"]
    e_all, e_met = e_all * 1e-3, e_met * 1e-3
    same = abs((d_met + d_thermal) / e_all - 1) <= 0.005
    tail = (f"the two add to the same {one(e_all)} Mt of all coal" if same
            else f"the Department's two figures add to {one(d_met + d_thermal)} Mt, EIA's all coal is {one(e_all)} Mt")
    return (f"Australia {y}: EIA's metallurgical coal exports are {one(e_met)} Mt and the Department's {one(d_met)} Mt; {tail} (Atlas calc). "
            "The atlas does not explain the difference.")


def _mt_or_none(by_key, key):
    """Mt of one kind, or None where the source's file holds no row of that kind for the key (a dash on the page, never a zero)."""
    return mt_t(by_key[key]) if key in by_key else None


def _kind_rows(src, y):
    """{destination: (metallurgical Mt, thermal Mt)} of a source and a year, every destination of at least PAIR_MIN of either kind, largest first."""
    m, t = metcoal.pairs(src, y, "metallurgical"), metcoal.pairs(src, y, "thermal")
    rows = [{"d": d, "met": _mt_or_none(m, d), "thermal": _mt_or_none(t, d)} for d in sorted(set(m) | set(t)) if max(m.get(d, 0), t.get(d, 0)) / 1e6 >= PAIR_MIN]
    return sorted(rows, key=lambda r: (-((r["met"] or 0) + (r["thermal"] or 0)), r["d"]))


def pairs_block(customs_year, flows, aus=None, eia=None):
    """Three separate groups, each with its own `s`, `y`, definition and rows. A row has the two kinds side by side; no row and no key adds a group to
    another or subtracts from a customs figure. The check sentence of the Australian group is the only comparison with customs data."""
    aus = aus or aus_req_coal.load()
    labels = {"thermal": "Thermal", "met": "Metallurgical"}
    arows = sorted(({"d": d, "met": aus["met"]["markets"][d], "thermal": aus["thermal"]["markets"][d]} for d in aus["met"]["markets"]),
                   key=lambda r: (-(r["met"] + r["thermal"]), r["d"]))
    sentence, within, of = check_sentence(arows, flows, customs_year)
    group_a = {"id": "aus", "s": AUS, "y": aus["y"], "u": "Mt", "title": "Australia, national, calendar year, gross", "labels": labels,
               "def": (f"The Department's table of principal markets for Australia's commodity exports, by volume, calendar year {aus['y']}: five principal "
                       "markets for each coal, as the table gives them"),
               "rows": arows, "n": aus["table_source"], "check": {"text": sentence, "within": within, "of": of, "tolerance": PAIR_TOLERANCE}}
    note = _compare_note(aus, eia)
    if note:
        group_a["compare"] = note
    group_b = {"id": "us", "s": US, "y": customs_year, "u": "Mt", "title": "United States, exports as declared", "labels": {"thermal": "Steam", "met": "Metallurgical"},
               "def": (f"Exports as declared at export (U.S. Census Bureau, through EIA), {_by_destination(US)}: steam coal and coal of rank metallurgical, in tonnes "
                       f"converted from short tons; the file does not define the rank. A destination is listed from {PAIR_MIN} Mt of either kind"),
               "rows": _kind_rows(US, customs_year)}
    group_c = {"id": "qld", "s": QLD, "y": customs_year, "u": "Mt", "title": "Queensland producers' sales to export", "labels": labels,
               "def": (f"Sales to export by the producers of Queensland, {_by_destination(QLD)}: thermal coal, and metallurgical coal as hard coking, semi-soft coking "
                       f"and PCI together; the calendar year is the sum of its four quarters. Queensland only: New South Wales has no destinations in the file. A destination "
                       f"is listed from {PAIR_MIN} Mt of either kind"),
               "rows": _kind_rows(QLD, customs_year)}
    return {"min": PAIR_MIN, "groups": [group_a, group_b, group_c]}


# ----------------------------------------------------------------------------------------------------------------- ports
def _port_rows(src, y):
    m, t = metcoal.ports(src, y, "metallurgical"), metcoal.ports(src, y, "thermal")
    rows = [{"p": p, "met": _mt_or_none(m, p), "thermal": _mt_or_none(t, p), "all": mt_t(m.get(p, 0) + t.get(p, 0))} for p in set(m) | set(t)]
    return sorted(rows, key=lambda r: (-r["all"], r["p"]))


def ports_block(customs_year):
    """Queensland by port of loading (as the file names the ports) and the United States by customs district: the five largest by total tonnes, then one
    row for all the others with their number. No port by destination, no Newcastle figure."""
    qld = _port_rows(QLD, customs_year)
    us = _port_rows(US, customs_year)
    top, rest = us[:TOP_DISTRICTS], us[TOP_DISTRICTS:]
    if rest:
        names = {r["p"] for r in rest}
        m, t = metcoal.ports(US, customs_year, "metallurgical"), metcoal.ports(US, customs_year, "thermal")
        met, thermal = sum(v for k, v in m.items() if k in names), sum(v for k, v in t.items() if k in names)
        top.append({"p": "All other districts", "count": len(rest), "met": mt_t(met), "thermal": mt_t(thermal), "all": mt_t(met + thermal), "other": True})
    return {"y": customs_year,
            "groups": [{"id": "qld", "s": QLD, "y": customs_year, "u": "Mt", "title": "Queensland, by port of loading",
                        "def": f"Sales to export by the producers of Queensland, by port of loading", "labels": {"thermal": "Thermal", "met": "Metallurgical"},
                        "rows": qld, "n": NOTE_PORTS_QLD},
                       {"id": "us", "s": US, "y": customs_year, "u": "Mt", "title": "United States, by customs district",
                        "def": "Exports as declared at export, by customs district", "labels": {"thermal": "Steam", "met": "Metallurgical"},
                        "rows": top, "n": NOTE_PORTS_US}],
            "nsw": {"text": NOTE_NSW, "url": NEWCASTLE_REPORTS, "label": "Port of Newcastle, trade overview reports"}}


# ------------------------------------------------------------------------------------------------------------------ rank
def rank_block(eia):
    """The ten largest producers of all coal with the five ranks EIA publishes as columns, and a world row, for the latest year in which EIA gives all of them."""
    if eia is None:
        return None
    keys = [ALL_PRODUCTION] + [k for _, k in RANKS]
    y = eia.latest_year(*keys)
    tot = sorted(eia.country_values(ALL_PRODUCTION, y), key=lambda r: (-r[1], r[0]))[:TOP_PRODUCERS]
    ranks = {name: dict(eia.country_values(k, y)) for name, k in RANKS}
    rows = []
    for c, v in tot:
        parts = {name: (mt(ranks[name][c]) if c in ranks[name] else None) for name, _ in RANKS}
        s = sum(ranks[name].get(c, 0.0) for name, _ in RANKS)
        row = {"c": c, "all": mt(v), **parts}
        if abs(s / v - 1) > RANK_TOLERANCE:  # kept, with the sum said, never altered
            row["n"] = f"The five ranks add to {one(s * 1e-3)} Mt, {abs(s / v - 1):.1%} {'below' if s < v else 'above'} the all-coal figure."
        rows.append(row)
    w = {"all": mt(eia.s[ALL_PRODUCTION]["WORL"][y]), **{name: mt(eia.s[k]["WORL"][y]) for name, k in RANKS}}
    return {"y": y, "s": "eia-intl", "u": "Mt", "ranks": [name for name, _ in RANKS], "world": w, "rows": rows, "n": NOTE_RANK}


def first_sentence(text):
    """The first sentence of a price series' definition: up to the first full stop that ends a word ("f.o.b." does not end a sentence)."""
    for m in re.finditer(r"\.(?:\s|$)", text):
        if text[:m.start()].lower().endswith("f.o.b"):
            continue
        return text[:m.end()].strip()
    return text.strip() or None


def grades_block(root=ROOT):
    """"Quoted grades: " and the first sentence of the `basis` of the two coal price series, read from data/prices/index.json; None when the file or a series is absent."""
    try:
        with open(os.path.join(root, "data", "prices", "index.json"), encoding="utf-8") as f:
            series = {s["id"]: s for s in json.load(f) if isinstance(s, dict) and "id" in s}
        parts, ends = [], []
        for sid in GRADE_SERIES:
            sentence = first_sentence(series[sid]["basis"])
            if not sentence:
                return None
            parts.append(sentence)
            ends.append(int(str(series[sid]["end"])[:4]))
        s = series[GRADE_SERIES[0]]["s"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return {"text": "Quoted grades: " + " ".join(parts), "credit": PRICE_SOURCE_CREDIT, "s": s, "y": min(ends)}


# ------------------------------------------------------------------------------------------------------------------ file
class Kept(Exception):
    """A block could not be built and a file exists: the file is kept as it is."""


def page_note(cid):
    """The sentence each coal page carries (appended to its notes by build_commodities.py when the file exists)."""
    thermal = cid == "thermal-coal"
    titles = ["Coal exports by type", "Thermal and metallurgical coal by pair", "Coal exported by port"] + (["Production by rank"] if thermal else [])
    named = ", ".join(f'"{t}"' for t in titles[:-1]) + f' and "{titles[-1]}"'
    tail = "the flows, lanes and routes of this page are customs data for all coal" if thermal else "they are not the flows above, which are metallurgical coal only"
    return f"The blocks {named} give, from the exporters' own statistics, thermal and metallurgical coal side by side; {tail}."


def build(docs, eia, customs_year, out_dir, problems=None):
    """Write out_dir/blocks.json. Returns its path, or None when no block could be built and there is no file. Raises Kept when a file exists and a block
    cannot be built (the file is not touched). `problems`: a list the reasons are appended to."""
    problems = [] if problems is None else problems
    path = os.path.join(out_dir, "blocks.json")
    blocks, why = {}, []

    def need(key, fn):
        try:
            b = fn()
        except Exception as e:  # noqa: BLE001  (a missing cache, a changed shape: the block is left out, the reason is said)
            why.append(f"{key}: {e.__class__.__name__}: {e}"[:300])
            return
        if b is None:
            why.append(f"{key}: its input is absent")
        else:
            blocks[key] = b

    flows = (docs.get("thermal-coal") or {}).get("flows")
    if not flows:
        why.append("pairs: the page file thermal-coal has no Main flows to check against")
    else:
        need("pairs", lambda: pairs_block(customs_year, flows, aus_req_coal.load(), eia))
    need("types", lambda: types_block(eia))
    need("ports", lambda: ports_block(customs_year))
    need("rank", lambda: rank_block(eia))
    problems.extend(why)
    if why and os.path.exists(path):
        raise Kept("; ".join(why))
    if not blocks:
        return None
    grades = grades_block()
    aus = blocks["pairs"]["groups"][0]["y"] if "pairs" in blocks else None
    held = (lambda src: list(metcoal.meta(src)["years"])) if "pairs" in blocks or "ports" in blocks else (lambda src: None)
    doc = {"id": ID,
           "inputs": {"eia": (blocks.get("types") or blocks.get("rank") or {}).get("y"), "customs": customs_year, "aus": aus,
                      "metcoal": {"qld": held(QLD), "us": held(US)}},
           **{k: blocks[k] for k in ("types", "pairs", "ports", "rank") if k in blocks}, **({"grades": grades} if grades else {})}
    text = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return path
    os.makedirs(out_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path
