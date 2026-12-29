"""
Trade by sea between two mainland countries of the European Union, from Eurostat's port statistics (METHODOLOGY.md, section 3).

    python pipeline/trade/eu_sea.py --fetch      # Eurostat's interface -> raw/eurostat-maritime/<cc>.json, then the cache
    python pipeline/trade/eu_sea.py              # raw/ -> pipeline/cache/eu_sea_t.csv
    eu_sea.write_shares(df)                      # build_lanes.py: with the customs tonnage -> pipeline/cache/eu_sea_share.csv
    eu_sea.split("ITA", "DEU", "steel", 2024)    # -> Split(kind, share, sea_t, trade_t), from the cache only

The customs file (CEPII BACI) has no mode of transport. Two countries of the mainland can trade by road, rail, river, pipeline or sea.
Eurostat publishes, for each maritime country, the goods loaded and unloaded in its main ports by partner country and by type of
cargo (tables mar_go_qm_<cc>, quarterly, thousand tonnes). Seven of those types match cargoes of the atlas (TYPES).

  sea tonnage of a pair  the larger of what the ports of the exporter say they loaded for the importer and what the ports of the
                         importer say they unloaded from the exporter, over the four quarters of the year
  share by sea           that tonnage over the customs tonnage of all the atlas's cargoes of the type in the pair, 1 at most; the
                         share of the type is given to each cargo of it
  land                   a type that at least one of the two countries reports in that year, and no tonnage for the pair
  unknown                a cargo with no type of its own (fertilisers, metals, vegetable oils, meals, sugar, softs), or a type that
                         neither country reports: "sea or land not known"

A blank cell of the tables is "no data": Eurostat does not tell a nil from a figure that is withheld, so the larger of the two
reports is read, and a blank counts as nothing only for a country that reports the type in that year.
The figure is the most that can have gone by sea: a port counts cargo by the port where that ship loaded it, so a cargo of a third
country that changes ship in Rotterdam is in the figure of the Netherlands.

Swedish iron ore leaves by Narvik, in Norway (LKAB's page): what Norway's ports load for a country of the EU beyond Norway's own exports of
the type is added to Sweden's figure (THROUGH).
"""
import csv
import json
import os
import sys
from collections import defaultdict, namedtuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CACHE_FILE = os.path.join(ROOT, "pipeline", "cache", "eu_sea_t.csv")
SHARE_FILE = os.path.join(ROOT, "pipeline", "cache", "eu_sea_share.csv")
RAW = os.path.join(ROOT, "raw", "eurostat-maritime")

SOURCE_ID = "eurostat-maritime"  # registry id (data/sources.json)
URL = "https://ec.europa.eu/eurostat/databrowser/view/mar_go_qm_it/default/table"  # one table per country; Italy's as the example
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/mar_go_qm_{cc}"
FIRST_YEAR = 2005  # the first year of the lanes

# The countries of the European Union on the mainland, with a coast (ISO3 -> Eurostat code). Ireland, Malta and Cyprus are islands: their
# trade is by sea. Austria, Czechia, Hungary, Luxembourg and Slovakia have no port: modes.py reads their trade in Europe as overland.
MAINLAND = {"BEL": "BE", "BGR": "BG", "DNK": "DK", "DEU": "DE", "EST": "EE", "GRC": "EL", "ESP": "ES", "FRA": "FR", "HRV": "HR", "ITA": "IT",
            "LVA": "LV", "LTU": "LT", "NLD": "NL", "POL": "PL", "PRT": "PT", "ROU": "RO", "SVN": "SI", "FIN": "FI", "SWE": "SE"}
NORWAY = {"NOR": "NO"}

# Eurostat's type of cargo -> (its name in a sentence, the groups of the atlas in it). Reference Manual on Maritime Transport Statistics
# (version 4.7, July 2026), pages 45 and 49: bulk scrap is counted with the ores, coke with the coal; "Agricultural products (e.g. grain, soya,
# tapioca)"; iron and steel are the goods in coils, bundles and pieces, not those in containers or on lorries.
MANUAL_URL = "https://ec.europa.eu/eurostat/documents/d/transport/reference-manual-maritime-july-2026"
TYPES = {
    "LBK_COIL": ("crude oil", ("crude-oil",)),
    "LBK_ROIL": ("oil products", ("refined-products",)),
    "LBK_LGAS": ("liquefied gas", ("lpg", "lng")),
    "DBK_ORES": ("ores and scrap", ("iron-ore", "manganese", "chromium-ore", "copper-ore", "zinc-ore", "lead-ore", "nickel-ore", "tin-ore", "bauxite",
                                    "ferrous-scrap")),
    "DBK_COAL": ("coal and coke", ("coal", "coke")),
    "DBK_PAGR": ("grain, oilseeds and pulses", ("wheat", "corn", "barley", "sorghum", "rice", "soybeans", "rapeseed", "sunflower-seed", "pulses")),
    "OTH_IS": ("iron and steel products", ("steel",)),
}
TYPE_OF = {g: t for t, (_, gs) in TYPES.items() for g in gs}

# (exporter, type) -> (country whose ports also load that cargo, page read, what the sentence calls it). The tonnage that these ports load for a
# country of the EU, less the port country's own exports of the type to it, is the exporter's.
THROUGH = {("SWE", "DBK_ORES"): ("NOR", "https://lkab.com/en/what-we-do/from-mine-to-port/", "Swedish ore loaded at Narvik, in Norway,")}

ALL = "*"  # every partner: says that a country reports the type
Split = namedtuple("Split", "kind share sea_t trade_t")  # kind: sea, land, mixed (part by sea: share) or unknown


# ------------------------------------------------------------------ Eurostat's tables -> cache
def fetch(out=RAW):
    """The tables of the 19 countries and of Norway, one request each (the interface asks for a filter: country, partners, types, directions)."""
    sys.path.insert(0, os.path.join(ROOT, "pipeline"))
    from common import fetch as F  # the shared downloader: time limits, repeats, one request at a time
    os.makedirs(out, exist_ok=True)
    geo = list(MAINLAND.values()) + list(NORWAY.values())
    for cc in geo:
        q = [("format", "JSON"), ("lang", "EN"), ("rep_mar", cc), ("sinceTimePeriod", f"{FIRST_YEAR}-Q1")]
        q += [("par_mar", p) for p in geo + ["TOTAL"]] + [("cargo", t) for t in ["TOTAL", *TYPES]] + [("direct", "IN"), ("direct", "OUT")]
        doc = F.get_json(API.format(cc=cc.lower()), params=q, min_interval=2)
        if not doc.get("value"):
            raise SystemExit(f"{cc}: the answer of Eurostat holds no table")
        path = os.path.join(out, f"{cc}.json")
        with open(path + ".part", "w", encoding="utf-8") as f:
            json.dump(doc, f)
        os.replace(path + ".part", path)


def _cells(doc):
    """{(direction, type, partner, year): [quarters]} of one JSON-stat table, and the day of the table's last update."""
    ids, sizes = doc["id"], doc["size"]
    codes = {k: sorted(doc["dimension"][k]["category"]["index"], key=doc["dimension"][k]["category"]["index"].get) for k in ids}
    assert codes["unit"] == ["THS_T"], codes["unit"]  # thousand tonnes
    out = defaultdict(dict)
    for key, v in doc["value"].items():
        i, at = int(key), {}
        for k, n in zip(reversed(ids), reversed(sizes)):
            i, r = divmod(i, n)
            at[k] = codes[k][r]
        y, q = at["time"].split("-Q")
        out[(at["direct"], at["cargo"], at["par_mar"], int(y))][int(q)] = v
    return out, doc["updated"][:10]


def build(raw=RAW, path=CACHE_FILE):
    """raw/ -> the cache: one row per reporting country, direction, type and partner ("*": all of them), a column per whole year, thousand tonnes.
    A year is whole when the country's total of all cargoes has its four quarters in that direction."""
    iso = {v: k for k, v in {**MAINLAND, **NORWAY}.items()}
    rows, years, updated = {}, set(), {}
    for rep, cc in {**MAINLAND, **NORWAY}.items():
        with open(os.path.join(raw, f"{cc}.json"), encoding="utf-8") as f:
            cells, updated[rep] = _cells(json.load(f))
        for (di, t, p, y), q in cells.items():
            if t not in TYPES or (p != "TOTAL" and (iso.get(p) not in MAINLAND or iso[p] == rep)) or len(cells.get((di, "TOTAL", "TOTAL", y), ())) < 4:
                continue
            if rep in NORWAY and (di != "OUT" or t not in {k[1] for k in THROUGH}):
                continue
            rows.setdefault((rep, di, t, ALL if p == "TOTAL" else iso[p]), {})[y] = round(sum(q.values()), 1)
            years.add(y)
    years = list(range(min(years), max(years) + 1))
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["reporter", "direction", "type", "partner", *years])
        for k in sorted(rows):
            w.writerow([*k, *(("" if rows[k].get(y) is None else f"{rows[k][y]:g}") for y in years)])
    return updated


_T = {}


def table(path=CACHE_FILE):
    """{(reporter, direction, type, partner, year): thousand tonnes} of the cache."""
    if path not in _T:
        out = {}
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                k = (r.pop("reporter"), r.pop("direction"), r.pop("type"), r.pop("partner"))
                out.update({(*k, int(y)): float(v) for y, v in r.items() if v != ""})
        _T[path] = out
    return _T[path]


def reported(o, d, typ, year, tab=None):
    """Tonnes by sea from o to d in Eurostat's tables: (exporter's report, importer's report), each None when that country does not report the
    type in the year, 0 when it does and has no figure for the pair."""
    tab = table() if tab is None else tab
    out = []
    for rep, di, par in ((o, "OUT", d), (d, "IN", o)):
        says = any((rep, x, typ, ALL, year) in tab for x in ("IN", "OUT"))
        out.append(tab.get((rep, di, typ, par, year), 0.0) * 1e3 if says else None)
    return tuple(out)


# ------------------------------------------------------------------ with the customs tonnage -> shares
def write_shares(df, path=SHARE_FILE):
    """The split of every pair of two mainland countries, type and year of the customs frame (the frame that clean.py cleaned: columns o, d,
    group, year, t), written to pipeline/cache/eu_sea_share.csv: o, d, type, year, sea (tonnes by sea) and trade (customs tonnes of the type).
    A row with an empty `sea` is a type that neither country reports."""
    ends = set(MAINLAND)
    x = df[df["group"].isin(TYPE_OF) & ((df["o"].isin(ends) & df["d"].isin(ends)) | ((df["o"].isin(NORWAY)) & df["d"].isin(ends)))]
    trade = x.assign(type=x["group"].map(TYPE_OF)).groupby(["o", "d", "type", "year"])["t"].sum()
    tab, rows = table(), []
    for (o, d, typ, y), t in trade.items():
        y = int(y)
        if o not in MAINLAND or o == d or not t > 0 or y < FIRST_YEAR:
            continue
        said = [v for v in reported(o, d, typ, y, tab) if v is not None]
        sea = max(said) if said else None
        port = THROUGH.get((o, typ))
        if port and sea is not None:
            sea += max(0.0, tab.get((port[0], "OUT", typ, d, y), 0.0) * 1e3 - float(trade.get((port[0], d, typ, y), 0.0)))
        rows.append((o, d, typ, y, "" if sea is None else f"{sea:.0f}", f"{t:.0f}"))
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["o", "d", "type", "year", "sea", "trade"])
        w.writerows(sorted(rows))
    _S.pop(path, None)
    return len(rows)


_S = {}


def shares(path=SHARE_FILE):
    """{(o, d, type, year): (tonnes by sea or None, customs tonnes)}."""
    if path not in _S:
        with open(path, encoding="utf-8") as f:
            _S[path] = {(r["o"], r["d"], r["type"], int(r["year"])): (float(r["sea"]) if r["sea"] else None, float(r["trade"])) for r in csv.DictReader(f)}
    return _S[path]


def last_year():
    return max(k[3] for k in shares())


def applies(o, d):
    """Whether the pair is two mainland countries of the EU with a coast."""
    return o in MAINLAND and d in MAINLAND and o != d


def split(o, d, group, year=None):
    """How the pair's cargo moved in the year (the last of the file when none is given): Split, or None when the pair is not two mainland
    countries of the EU with a coast."""
    if not applies(o, d):
        return None
    typ = TYPE_OF.get(group)
    sea, trade = shares().get((o, d, typ, int(year or last_year())), (None, None)) if typ else (None, None)
    if sea is None:
        return Split("unknown", None, None, trade)
    share = min(sea / trade, 1.0)
    # under half a per cent, and over 99.5%, the text would print 0% or 100%: the pair is read as wholly by land, or by sea
    kind = "land" if share < 0.005 else "sea" if share >= 0.995 else "mixed"
    return Split(kind, {"land": 0.0, "sea": 1.0}.get(kind, share), sea, trade)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    print("tables last updated:", build())
