"""
Build the seaborne lanes and the pairs table (country-to-country commodity flows on sea routes) from CEPII BACI.

    python pipeline/freight/build_lanes.py

Inputs
  pipeline/cache/baci_flows.csv.gz   (pipeline/trade/extract_baci.py)
  pipeline/cache/adjacency.json      (pipeline/geo/adjacency.py, read by modes.py)
  data/countries/index.json
  raw/usda, raw/eia, raw/usgs        (checks only; skipped quietly when absent)
Outputs
  data/freight/lanes/<group>.json    lanes of each commodity group, lazy-loaded by the site
  data/freight/pairs/<group>.json    every recorded pair of the latest year, with mode, ports, route and passages
  data/freight/caveats.json          caveat texts of the active entries of pipeline/trade/caveats.py
  data/freight/zones.json            freight zones and their gateways (pipeline/freight/gateways/)
  pipeline/cache/sea_flows.csv.gz    seaborne pairs of every year (mode sea or transit)
  pipeline/cache/mixed_flows.csv.gz  pairs whose split between sea and land is not known (mode mixed or unknown)
  pipeline/cache/eu_sea_share.csv    two mainland countries of the EU: tonnes by sea (Eurostat) and customs tonnes, by type of cargo and year
  pipeline/cache/seaborne_totals.json  seaborne, mixed and all-modes tonnage per group and year
  pipeline/cache/trade_checks.json   findings of the checks (single writer; build_freight.py adds K9)
  pipeline/cache/route_cache.json    plans of every routed pair (no geometry), versioned (routing.VERSION)
  pipeline/cache/geom_cache.json     plans with geometry of the lanes and routes, versioned

Method (METHODOLOGY.md, sections 1 to 3; trade-engine plan, sections 2.1 to 2.8):
  * clean() repairs the customs table (pipeline/trade/clean.py); a tonnage estimated from value is an
    Atlas estimate (source id "atlas") wherever it is shown on its own.
  * modes.mode_of() classes every pair: sea, transit (sea through a foreign port), mixed, land or unknown (sea or land not known: no lane).
  * ports.assign() gives the gateways of a pair per cargo family and coast; a landlocked end (or a coast with no
    port of its own) uses its sourced transit port (gateways/energy.py TRANSIT), at either end or both, or the pair
    is "sea, not routed". Each port is published with its basis (ports.basis_of) and the source of that cargo's row.
  * routing.plan() routes every option: passages certain for every option and parallel passage go to
    `via`, the others to `viaAlt`; alternatives avoid Suez, Bab el-Mandeb or Panama.
  * Lanes of the latest year first: every seaborne pair at or above the group's floor, up to its cap
    ("main" set), the mixed pairs above the floor, and the largest pairs of sample past years ("history"
    set). The rest of each exporter's seaborne tonnage is published per exporter (`rest`).
"""
import json
import math
import os
import sys
import time
from collections import defaultdict, namedtuple

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import modes as MD  # noqa: E402
import ports as P  # noqa: E402
import river_legs as RL  # noqa: E402
import routing as RT  # noqa: E402
import vessel_rules as VR  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "trade"))
import caveats as CV  # noqa: E402
import checks as K  # noqa: E402
import comtrade_tin  # noqa: E402  (the rows that clean.py rule 11 adds, and their source id)
import eu_sea  # noqa: E402  (the split by sea and by land of the pairs of two mainland countries of the EU)
import us_lpg  # noqa: E402  (the volumes behind rule 10 of clean.py, and the words that say what is and is not known of them)
sys.path.insert(0, os.path.join(HERE, ".."))
from common import constants as CN  # noqa: E402  (the Earth radius and the nautical mile, with the page that gives each)
from clean import LAST_DROPPED, LITHIUM_MIN_UV, clean as clean_baci, customs_frame, despike, history_flags  # noqa: E402,F401  (despike: used by build_freight.py)

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.path.join(ROOT, "pipeline", "cache")
OUT = os.path.join(ROOT, "data", "freight", "lanes")
PAIRS_OUT = os.path.join(ROOT, "data", "freight", "pairs")
CAVEATS_OUT = os.path.join(ROOT, "data", "freight", "caveats.json")
ZONES_OUT = os.path.join(ROOT, "data", "freight", "zones.json")
LATEST_MIN_YEAR = 2005

# commodity groups that move as seaborne cargo, with display unit
GROUPS = {
    "iron-ore": "Mt", "coal": "Mt", "bauxite": "Mt", "alumina": "Mt", "manganese": "Mt",
    "copper-ore": "Mt", "nickel-ore": "Mt", "zinc-ore": "Mt", "nickel-int": "Mt",
    "crude-oil": "Mt", "refined-products": "Mt", "lng": "Mt", "lpg": "Mt",
    "wheat": "Mt", "corn": "Mt", "soybeans": "Mt", "soymeal": "Mt", "soyoil": "Mt", "rice": "Mt",
    "sugar": "Mt", "palm-oil": "Mt", "rapeseed": "Mt", "potash": "Mt", "phosphate-rock": "Mt",
    "dap": "Mt", "urea": "Mt", "steel": "Mt", "copper-refined": "Mt", "aluminium": "Mt",
    "coffee": "Mt", "cocoa": "Mt", "cotton": "Mt", "nickel-fe": "Mt", "spodumene": "Mt",
    # minor metals (M-015): concentrate in bulk like zinc concentrate, the others as general cargo like refined copper
    "lead-ore": "Mt", "lead-metal": "Mt", "zinc-metal": "Mt", "tin-metal": "Mt", "tin-ore": "Mt", "cobalt": "Mt",
    "lithium": "Mt", "rare-earths": "Mt",
    # the other fertilisers and sulphur (M-022); ammonia, UAN and phosphoric acid are liquids (vessel_rules.py)
    "potassium-sulphate": "Mt", "monoammonium-phosphate": "Mt", "superphosphates": "Mt", "phosphoric-acid": "Mt", "npk": "Mt",
    "ammonia": "Mt", "ammonium-nitrate": "Mt", "uan": "Mt", "ammonium-sulphate": "Mt", "sulphur": "Mt",
    # ammonium nitrate with limestone (HS 310240) and the two-nutrient compounds (HS 310551, 310559, 310560), added with review GNC1.4
    "ammonium-nitrate-limestone": "Mt", "npk-two-nutrient": "Mt",
    # the grains, oilseeds and products added with M-023: the oils sail in tankers, the rest as grain in dry bulk (vessel_rules.py).
    # Wheat flour and brewing and distilling dregs go in bags and boxes for a large part: tables only, no lanes
    "barley": "Mt", "sorghum": "Mt", "sunflower-seed": "Mt", "sunflower-oil": "Mt", "sunflower-meal": "Mt",
    "rapeseed-oil": "Mt", "rapeseed-meal": "Mt", "pulses": "Mt",
    # the metal bulks added with A-010: scrap, chromite, pig iron, direct-reduced iron and coke sail in bulk, the ferro-alloys as general cargo
    "ferrous-scrap": "Mt", "chromium-ore": "Mt", "pig-iron": "Mt", "dri": "Mt", "coke": "Mt",
    "ferro-chromium": "Mt", "ferro-manganese": "Mt", "silico-manganese": "Mt", "ferro-silicon": "Mt",
}
# atlas commodity id for each group (the site loads lanes by commodity)
COMMODITY = {
    "coal": "thermal-coal", "alumina": "bauxite", "copper-ore": "copper", "copper-refined": "copper",
    "nickel-ore": "nickel", "nickel-int": "nickel", "zinc-ore": "zinc", "phosphate-rock": "phosphate",
    "dap": "phosphate", "nickel-fe": "nickel", "spodumene": "lithium",
    "lead-ore": "lead", "lead-metal": "lead", "zinc-metal": "zinc", "tin-metal": "tin", "tin-ore": "tin",
    "potassium-sulphate": "potash", "monoammonium-phosphate": "phosphate", "superphosphates": "phosphate",
    "phosphoric-acid": "phosphate", "ammonia": "urea", "ammonium-nitrate": "urea", "uan": "urea", "ammonium-sulphate": "urea",
    "ammonium-nitrate-limestone": "urea", "npk-two-nutrient": "npk",
    "sunflower-seed": "sunflower", "sunflower-oil": "sunflower", "sunflower-meal": "sunflower",
    "rapeseed-oil": "rapeseed", "rapeseed-meal": "rapeseed",
    "chromium-ore": "chromium", "dri": "pig-iron", "coke": "met-coal",
    "ferro-chromium": "ferro-alloys", "ferro-manganese": "ferro-alloys", "silico-manganese": "ferro-alloys", "ferro-silicon": "ferro-alloys",
}
LABEL = {
    "coal": "Coal (all types)", "copper-ore": "Copper concentrate", "copper-refined": "Refined & blister copper",
    "nickel-ore": "Nickel ore", "nickel-int": "Nickel matte, intermediates & metal", "zinc-ore": "Zinc concentrate",
    "phosphate-rock": "Phosphate rock", "dap": "DAP", "alumina": "Alumina", "bauxite": "Bauxite",
    "nickel-fe": "Ferro-nickel and nickel pig iron", "spodumene": "Spodumene concentrate (Atlas estimate)",
    "lead-ore": "Lead concentrate", "lead-metal": "Unwrought lead", "zinc-metal": "Unwrought zinc",
    "tin-metal": "Unwrought tin", "tin-ore": "Tin concentrate", "cobalt": "Cobalt intermediates, metal and ores",
    "lithium": "Lithium carbonate and hydroxide", "rare-earths": "Rare-earth metals and compounds",
    "potassium-sulphate": "Potassium sulphate (SOP)", "monoammonium-phosphate": "MAP", "superphosphates": "Superphosphates",
    "phosphoric-acid": "Phosphoric acid", "ammonia": "Ammonia", "ammonium-nitrate": "Ammonium nitrate", "uan": "UAN solution",
    "ammonium-sulphate": "Ammonium sulphate",
    # HS 310240 is ammonium nitrate mixed with calcium carbonate or other inorganic substances (calcium ammonium nitrate); the three codes of
    # the second group are the compounds that carry two of the three nutrients (nitrates and phosphates, nitrogen and phosphorus, phosphorus and potassium)
    "ammonium-nitrate-limestone": "Ammonium nitrate with limestone", "npk-two-nutrient": "Two-nutrient compound fertilisers",
    # what each code holds in HS 1992 (the oils' codes hold two oils each; pulses are every dried leguminous vegetable, shelled)
    "sunflower-seed": "Sunflower seed", "sunflower-oil": "Sunflower and safflower oil", "sunflower-meal": "Sunflower meal",
    "rapeseed-oil": "Rapeseed, canola and mustard oil", "rapeseed-meal": "Rapeseed meal", "pulses": "Dried pulses",
    # what each code holds in HS 1992 (A-010): heading 7204 is every ferrous waste and scrap; 7203 also holds spongy ferrous products and
    # iron of 99.94% purity or more; 2704 is coke and semi-coke of coal, lignite or peat; the last ferro-alloy group is every alloy
    # of heading 7202 that has no group of its own, ferro-nickel excepted
    "ferrous-scrap": "Ferrous scrap", "chromium-ore": "Chromium ore (chromite)", "pig-iron": "Pig iron",
    "dri": "Direct-reduced iron and spongy iron", "coke": "Coke and semi-coke", "ferro-chromium": "Ferro-chromium",
    "ferro-manganese": "Ferro-manganese", "silico-manganese": "Silico-manganese", "ferro-silicon": "Ferro-silicon",
}
# Groups that are an Atlas estimate by construction (a read of a customs code that mixes products, hs_map.SPLIT): their
# flows, lane file and pairs file carry the source id "atlas" and this note of the method.
EST_GROUP = {
    "spodumene": ("Atlas estimate: spodumene concentrate has no customs code of its own; the atlas reads it from HS 253090 "
                  "('mineral substances not elsewhere specified', CEPII BACI customs data, gross weight), keeping only the rows from "
                  "Australia, Zimbabwe and Brazil to China, the exporters for which a page read by the atlas says that they ship "
                  "lithium concentrate to China (the pages are listed on the lithium page). These rows may still hold other minerals"),
}
# First year from which a page supports the reading of such a group; the earlier years are published as null points
# (flag "nodata") with the note.
FIRST_YEAR = {
    "spodumene": (2021, "Not read as spodumene before 2021: Australia's statistics office created the national subheading 25309011 "
                        "'Lithium concentrates' in January 2021 (Australian Bureau of Statistics, Insights into Australian Exports of "
                        "Lithium, 4 August 2022); no page read says what HS 253090 from these exporters held before"),
}

# Selection of the lanes (trade-engine plan 2.2). Caps bound the main set of each group; the floor is the smallest
# latest-year tonnage of a main lane (Mt).
CAP = {
    "crude-oil": 120, "refined-products": 150, "lng": 100, "lpg": 80, "coal": 100, "iron-ore": 60, "steel": 150,
    "wheat": 120, "corn": 100, "soybeans": 60, "soymeal": 80, "rice": 100, "sugar": 100, "urea": 100, "dap": 60,
    "potash": 60, "phosphate-rock": 60, "palm-oil": 80, "soyoil": 60, "rapeseed": 50, "bauxite": 40, "alumina": 60,
    "manganese": 40, "copper-ore": 60, "copper-refined": 80, "aluminium": 100, "nickel-ore": 20, "nickel-int": 40,
    "zinc-ore": 60, "coffee": 100, "cocoa": 60, "cotton": 60, "nickel-fe": 40, "spodumene": 20,
    "lead-ore": 60, "lead-metal": 60, "zinc-metal": 60, "tin-metal": 40, "tin-ore": 20, "cobalt": 20, "lithium": 30,
    "rare-earths": 30,
    "potassium-sulphate": 40, "monoammonium-phosphate": 60, "superphosphates": 40, "phosphoric-acid": 40, "npk": 80,
    "ammonia": 60, "ammonium-nitrate": 40, "uan": 40, "ammonium-sulphate": 60, "sulphur": 60,
    "ammonium-nitrate-limestone": 40, "npk-two-nutrient": 60,
    "barley": 80, "sorghum": 40, "sunflower-seed": 60, "sunflower-oil": 60, "sunflower-meal": 60, "rapeseed-oil": 60,
    "rapeseed-meal": 40, "pulses": 80,
    "ferrous-scrap": 80, "chromium-ore": 30, "pig-iron": 40, "dri": 30, "coke": 60,
    "ferro-chromium": 40, "ferro-manganese": 40, "silico-manganese": 40, "ferro-silicon": 60,
}
# The minor metals trade in parcels of a few thousand tonnes (tin, cobalt, lithium and rare-earth groups hold 0.1 to
# 0.7 Mt a year in all) and unwrought lead and zinc over hundreds of small pairs: their floor is lower, so that the main
# set carries about two thirds of their seaborne tonnes or more (unwrought tin: 60%).
FLOOR = {"coffee": 0.02, "cocoa": 0.02, "cotton": 0.02, "nickel-int": 0.02, "copper-refined": 0.02, "zinc-ore": 0.02,
         "aluminium": 0.03, "soyoil": 0.03, "lead-ore": 0.02, "lead-metal": 0.01, "zinc-metal": 0.015,
         "tin-metal": 0.001, "tin-ore": 0.002, "cobalt": 0.002, "lithium": 0.005, "rare-earths": 0.002,
         # potassium sulphate (1.5 Mt over 193 seaborne pairs, 54 kt at most) and ammonium nitrate (a few large pairs over 300 small
         # ones): the default floor kept 21% and 57% of their seaborne tonnes in the main set (M-022)
         "potassium-sulphate": 0.01, "ammonium-nitrate": 0.02,
         # ammonium nitrate with limestone (4.1 Mt by sea over 281 pairs): the default floor kept 62% of its seaborne tonnes (FNCB)
         "ammonium-nitrate-limestone": 0.02,
         # sunflower seed (2.2 Mt by sea over 358 pairs) and rapeseed oil (2.8 Mt over 323 pairs) trade in parcels of a few tens of
         # thousands of tonnes: the default floor kept 49% and 35% of their seaborne tonnes in the main set (M-023)
         "sunflower-seed": 0.01, "rapeseed-oil": 0.01,
         # the ferro-alloys (A-010) trade in parcels of a few thousand tonnes: ferro-manganese and silico-manganese (1.6 and 2.7 Mt by sea over
         # 146 and 217 pairs) and ferro-silicon (1.8 Mt over 266 pairs) kept 39%, 45% and 31% of their seaborne tonnes in the main set at the
         # default floor; ferro-silicon, more scattered, needs a lower floor than the other two. The other ferro-alloys (0.53 Mt over 338 sea and transit pairs, seven
         # codes of different alloys) reach no coverage at a floor that leaves a readable set: they have tables and no lanes
         "ferro-manganese": 0.02, "silico-manganese": 0.02, "ferro-silicon": 0.005}
FLOOR_DEFAULT = 0.05
# A main lane of the last release (released_ids.json, written by release_ids.py at each release) stays in the main set while its pair is still a routed
# seaborne pair at or above the floor, whatever the cap: the pairs that the cap had left out take the places that are left. Without it, a pair that
# moved from the mixed lanes (which the cap does not count) to the sea lanes (United States to Mexico, LPG) pushed the last lane of the list out
# (Qatar to the Philippines), although nothing on its side had moved.
RELEASED_FILE = os.path.join(HERE, "released_ids.json")


def select_main(pairs, released, cap):
    """The main set of a group among its seaborne pairs of the latest year at or above the floor, largest first: the pairs of the last release's main set
    first (the cap never puts one out), then the largest others up to the cap, which the released ones count in."""
    main = [k for k in pairs if f"{k[0]}-{k[1]}" in released]
    return main + [k for k in pairs if f"{k[0]}-{k[1]}" not in released][:max(0, cap - len(main))]


def released_main_lanes(group):
    """{"o-d"} of the main lanes of a group in the last release; empty when the file is not there (a first release) or holds no such group."""
    try:
        with open(RELEASED_FILE, encoding="utf-8") as f:
            return set(json.load(f)["main_lanes"].get(group, ()))
    except OSError:
        return set()
# history set: the largest seaborne pairs of these years that are not in the main set (fixed early years, then the
# three years before the latest, so that a new BACI year moves the window)
HIST_EARLY = (2005, 2010, 2015, 2019)
HIST_TOP, HIST_MIN_SHARE = 10, 0.01


def hist_years(latest):
    return tuple(sorted(set(HIST_EARLY) | {latest - 3, latest - 2, latest - 1}))


HIST_YEARS = hist_years(2024)  # the years of the 2024 build; main() uses hist_years(latest)
SMALL_MT = 1.0  # a group whose latest seaborne total is under this (Mt) is published in kt, with one decimal
EST_NOTE_MIN = 0.005  # a year whose seaborne total is at least this share Atlas estimates gets a yearNotes line
MIN_NM = 50  # a route shorter than this is not drawn (same port area)

# pairs table: m codes and f bits (plan 2.3)
M_CODE = {"sea": 0, "transit": 1, "mixed": 2, "land": 3, "unknown": 4}
F_EST, F_CAVEAT, F_LANE, F_CHECK, F_ADDED, F_VOLUME, F_CUSTOMS = 1, 2, 4, 8, 16, 32, 64
# F_ADDED: the row is added from the importer's own declaration (clean.py rule 11); F_VOLUME: with F_EST, the tonnage is made from a volume (rule 10), not from the declared value;
# F_CUSTOMS: the row's port of the United States is that of the customs districts of this very trade (ports.assign(), basis "measured"), not the usual port of the cargo
PAIR_CHECKS = ("K2", "K8")  # checks whose finding on a pair of the latest year sets bit 3 (and K15 for a pair counted twice: caveats.twice_marks)


def kt(t):
    """Tonnage of a pairs row in kt: whole kt from 1 Mt, one decimal below (small parcels must not round to zero)."""
    return round(t / 1e3) if t >= 1e6 else round(t / 1e3, 1)


def km(lon1, lat1, lon2, lat2):
    p = math.pi / 180
    x = (lon2 - lon1) * p * math.cos((lat1 + lat2) * p / 2)
    y = (lat2 - lat1) * p
    return CN.EARTH_RADIUS_KM * math.hypot(x, y)


def gc_nm(a, b):
    """Great-circle distance between two [lon, lat] points, nautical miles (check K12)."""
    p = math.pi / 180
    h = math.sin((b[1] - a[1]) * p / 2) ** 2 + math.cos(a[1] * p) * math.cos(b[1] * p) * math.sin((b[0] - a[0]) * p / 2) ** 2
    return 2 * CN.EARTH_RADIUS_KM * math.asin(math.sqrt(h)) / CN.KM_PER_NAUTICAL_MILE


# ------------------------------------------------------------------ routing caches
_GEOM_PATH = os.path.join(CACHE, "geom_cache.json")
_ROUTE_PATH = os.path.join(CACHE, "route_cache.json")
_geom = RT.load_cache(_GEOM_PATH)      # plans with geometry (lanes, routes of build_freight.py)
_plans = RT.load_cache(_ROUTE_PATH)    # plans without geometry (every routed pair); None = no route


def _strip(summary):
    s = {k: v for k, v in summary.items() if k != "g"}
    s["alts"] = [{k: v for k, v in a.items() if k != "g"} for a in summary["alts"]]
    return s


def plan_summary(a, b, classes, geometry=False):
    """routing.summary() of the plan between two [lon, lat] points for the classes, from the caches when they hold it.
    None when there is no route."""
    key = RT.cache_key(a, b, ",".join(classes))
    if geometry and key in _geom:
        return _geom[key]
    if not geometry:
        if key in _plans:
            return _plans[key]
        if key in _geom:
            return _strip(_geom[key])
    p = RT.plan(a, b, classes)
    s = RT.summary(p, geometry=geometry) if p else None
    _plans[key] = _strip(s) if s else None
    if s and geometry:
        _geom[key] = s
    return s


def routing(a, b, primary_class, speed_kn):
    """Wrapper of routing.plan() for build_freight.py (routes): (coords, nm, via, alt|None). `via` holds the certain
    passages plus the first member of each "one of" list, until build_freight.py uses plan() itself."""
    s = plan_summary(a, b, [primary_class], geometry=True)
    if not s:
        return None, 0, [], None
    via = list(s["via"]) + [lst[0] for lst in s["viaAlt"] if lst and lst[0] not in s["via"]]
    alt = None
    if s["alts"]:
        alt = {k: v for k, v in s["alts"][0].items() if k != "redSea"}
    return s["g"], s["nm"], via, alt


def save_geom_cache():
    RT.save_cache(_GEOM_PATH, _geom)
    RT.save_cache(_ROUTE_PATH, _plans)


# ------------------------------------------------------------------ helpers for countries/ports
with open(os.path.join(ROOT, "data", "countries", "index.json"), encoding="utf-8") as _f:
    COUNTRIES = {c["c"]: c for c in json.load(_f)}
A2 = {c: v.get("a2") for c, v in COUNTRIES.items()}
ISO3_OF_A2 = {a2: c for c, a2 in A2.items() if a2}
with open(os.path.join(ROOT, "pipeline", "geo", "places_extra.json"), encoding="utf-8") as _f:
    for _p in json.load(_f):
        if _p.get("a2"):
            ISO3_OF_A2.setdefault(_p["a2"], _p["c"])


def nearest_port(iso3):
    """Fallback gateway: the searoute port of that country closest to the country label point."""
    return P.nearest_port(iso3)


def gateway(iso3, group):
    g = P.gateway(iso3, group)
    if g:
        return g
    if MD.coastal(iso3):
        return nearest_port(iso3)
    return None


def port_iso3(code):
    code = code.removeprefix(P.UNKNOWN_MARK)
    if code in P.MANUAL:
        return P.MANUAL[code][1]
    return ISO3_OF_A2.get(code[:2], code[:2])


_meta = {}


def port_entry(code, use):
    """A port of the lane file's `ports` table: id, name, country, coordinates, freight zone, and the basis and source
    for that file's cargo. use: {role: {kind: (basis, source id, url, month read) of the ends that use the port}}, from add_use(); the
    weakest basis wins, with its source, and the month its page was read when it is not the file's `portsRead`. The ends of the port's own country ("own") go before
    those of a landlocked neighbour, whose page stands on the lane itself (`transit`), and both before the sellers for which a statistic of the United States names the
    port ("arrival"), whose lanes print that statistic themselves (`wSrc`). A port that loads some lanes of the file and
    discharges others has one record in `as` for each role where the two are not the same, and the pages print the one of the end they name (a coal port of
    the United States read "page names this cargo in the other direction" under Load, because other lanes land coal there). An end with no page
    (ports.public_code) is no port the atlas can name: `unknown`, with the point the line is drawn to and no source."""
    if code not in _meta:
        _meta[code] = P.port_meta(code)
    m = _meta[code]
    p = P.port(code)
    if P.is_unknown(code):
        return {"id": code, "name": p["name"], "c": port_iso3(code), "at": p["at"], "zone": None, "basis": P.BASIS_UNKNOWN, "s": None, "unknown": True}
    page = lambda u: {"basis": u[0], "s": u[1], **({"url": u[2]} if u[2] else {}), **({"read": u[3]} if u[3] else {})}  # noqa: E731
    by_role = {role: role_use(ends) for role, ends in use.items()}
    out = {"id": code, "name": p["name"], "c": port_iso3(code), "at": p["at"], "zone": m.get("zone"), **page(weakest(by_role.values()))}
    if len(set(by_role.values())) > 1:
        out["as"] = {role: page(by_role[role]) for role in ("load", "discharge")}
    river = RL.public(code, p["name"])
    if river:  # a port up a river: the distance of every lane through it includes the leg (river_legs.py)
        out["river"] = river
    return out


BASIS_RANK = {b: i for i, b in enumerate(P.PUBLIC_BASES)}  # strongest first


def weakest(uses):
    """The use of a port, (basis, source id, url, month read), whose basis is the weakest: the same pick on every run."""
    return max(uses, key=lambda u: (BASIS_RANK[u[0]], *(x or "" for x in u[1:])))


def role_use(ends):
    """The use that stands for a port at one end, from what add_use() collected there: the weakest of the port's own country, else of its landlocked neighbours, else of the sellers for which a
    statistic of the United States names it. In the lanes file and in the pairs file: a page that names a cargo at Rotterdam for the Netherlands is not undone by the Swiss metal that goes through it."""
    return weakest(next(ends[kind] for kind in ("own", "transit", "arrival") if kind in ends))


def transit_row_at(iso3, code, transit_rows):
    """The TRANSIT row behind a port at one end of a pair, or None when the port is one of that country's own."""
    return next((t for t in transit_rows if t and code in t.get("ports", [t["port"]]) and t["end"] == iso3), None)


def is_arrival(iso3, group, role, code, partner):
    """Whether the customs statistics of the United States name the port for what this seller ships there (ports.measured_arrivals())."""
    return role == "discharge" and code in dict(P.measured_arrivals(partner, iso3, group) or ())


def add_use(used, public, iso3, group, role, code, transit_rows, partner):
    """Adds one end of a pair to `used`, the ends that use each port of the file, as port_entry() reads them. public: the code the end is published under; partner: the
    country at the other end."""
    kind = "transit" if transit_row_at(iso3, code, transit_rows) else "arrival" if is_arrival(iso3, group, role, code, partner) else "own"
    used.setdefault(public, {}).setdefault(role, {}).setdefault(kind, set()).add(port_use(iso3, group, role, code, transit_rows, partner))


def port_use(iso3, group, role, code, transit_rows=(), partner=None):
    """(basis, source id, url, month read when it is not PORTS_READ) of a port at one end of a pair: its TRANSIT row when it is the end's transit port
    (a family row is a page that names the cargo, a "default" row a general port of that country's trade), else the
    gateway row behind ports.basis_of(). An end with no page has the basis "port not known"."""
    t = transit_row_at(iso3, code, transit_rows)
    if t:
        return t.get("basis") or (P.BASIS_PAGE if t["family"] else P.BASIS_GENERAL), t["s"], t["url"], t.get("read")
    basis = P.basis_of(iso3, group, role, code, partner)
    if basis in P.UNSOURCED:
        return P.BASIS_UNKNOWN, None, None, None
    return basis, *P.source_of(iso3, group, role, code, partner), P.read_of(iso3, group, role, code, partner)


def public_end(iso3, group, role, code, transit_rows=(), partner=None):
    """The code an end of a pair is published under: the port's, or the pseudo id of ports.public_code when no page names the port."""
    return P.UNKNOWN_MARK + code if port_use(iso3, group, role, code, transit_rows, partner)[0] == P.BASIS_UNKNOWN else code


def mode_of(o, d, group):
    """Compatibility wrapper: "sea" for a seaborne pair (sea or transit), "land" otherwise (mixed, land, no mode)."""
    m = MD.mode_of(o, d, group)
    return "sea" if m and m.kind in ("sea", "transit") else "land"


def split_known(df):
    """A pair-year of mode "mixed" whose split a source measures (modes.known_split) becomes two rows: its tonnage by sea (mode "sea",
    `split` = "sea", the lane and the seaborne totals read it) and the rest (mode "land", `split` = "rest"), each with its share of the
    declared value. The two rows add up to the pair's tonnage, so every total over all modes stays as it was. The rows of the other
    pair-years are untouched (`split` empty). The checks of K and the caveats read the frame before this cut."""
    df = df.assign(split="", t_all=float("nan"), sea_share=float("nan"))
    if df["mode"].eq("mixed").any():
        keys = [(o, d, g, int(y)) for o, d, g, y in zip(df["o"], df["d"], df["group"], df["year"])]
        known = [MD.known_split(*k) if m == "mixed" else None for k, m in zip(keys, df["mode"])]
        sh = pd.Series([k[0] if k else None for k in known], index=df.index, dtype=float)
        hit = sh.notna()
        if hit.any():
            sea, rest = df[hit].copy(), df[hit].copy()
            for part, f, mode, tag in ((sea, sh[hit], "sea", "sea"), (rest, 1 - sh[hit], "land", "rest")):
                part["t_all"], part["sea_share"] = part["t"], sh[hit]
                part["t"], part["usd"], part["mode"], part["split"] = part["t"] * f, part["usd"] * f, mode, tag
            df = pd.concat([df[~hit], sea, rest], ignore_index=True)
    return df


# lanes crossing a currently disrupted chokepoint carry a status note (event ids in events.json)
DISRUPTIONS = [
    ({"bab-el-mandeb", "suez"}, "red-sea-houthi-2023",
     "Drawn on the normal routing. Since December 2023 many ships have sailed around the Cape of Good Hope instead, because of attacks in the Red Sea."),
    ({"hormuz"}, "iran-war-hormuz-2026",
     "Traffic through the Strait of Hormuz has been severely reduced since the strikes of 28 February 2026: volumes shown are the 2024 pre-disruption baseline."),
]
# added to a status note when the passage is only one of the options of the lane (viaAlt)
PARTIAL = {
    "red-sea-houthi-2023": "It applies only to the part of this trade that would go through the Red Sea.",
    "iran-war-hormuz-2026": "It applies only to the part of this trade that goes through the strait.",
}
# and in place of the note when the voyage drawn avoids the passage and only the one by another port of the trade crosses it: nothing is "drawn on the normal routing" there. Two texts, by
# whether the voyage drawn goes round the Cape of Good Hope; the slot is the verb, by whether the other voyage has to cross the passage. The second names the two passages and not the
# Red Sea: a voyage from Jeddah to Port Sudan crosses neither and never leaves that sea
ELSEWHERE = {
    "red-sea-houthi-2023": (
        "The voyage drawn goes round the Cape of Good Hope. The one by another port of this trade {goes} through the Red Sea, which many ships have avoided since December 2023, because of "
        "attacks there.",
        "The voyage drawn crosses neither the Suez Canal nor Bab el-Mandeb. The one by another port of this trade {goes} through the Red Sea, which many ships have avoided since December "
        "2023, because of attacks there."),
}

# A cargo that crosses land between two ships, by a way that the sea network cannot draw: (group, origin, destination, ocean of the port of the United States) -> the port
# where the first ship discharges, the one where the second loads, and the passage that a ship which makes the whole voyage takes. The line, the distance and the days are those of
# the two voyages; the cargo may cross the passage, and has to cross none in between.
# Panama's pipeline runs 131 km from Chiriqui Grande, on the Caribbean, to Charco Azul near Puerto Armuelles, on the Pacific (the operator's page in PANAMA_WAY), for crude oil bound for
# "Asia and the west coast of the American continent" (its home page, https://www.petroterminal.com/en/home-en/). Of Guyana's crude for the United States and Asia "gran parte de ese flujo
# primero se detiene en Panama", where the pipeline spares it the waits and the draught limits of the canal (MundoMaritimo, 2021); in 2023 the west coast of the United States took about a
# quarter of Guyana's crude "via re-export on the Trans-Panama pipeline" (Kaieteur News). No page read shows it going round Cape Horn. Many cargoes loaded at the Pacific end are "una
# combinacion de cargas colombianas, ecuatorianas y guyanesas" (MundoMaritimo): the lane of Colombia ends in Texas, so only the passages of its part for the Pacific coast follow
# (coast_parts()).
PANAMA_PIPELINE = ("PACHG", "PACHA", "panama")
NO_ALTERNATIVE = "No practical sea alternative"  # how routing.py begins the note of a way that has no other
RELAYS = {
    ("crude-oil", "GUY", "USA", "pacific"): PANAMA_PIPELINE,
    ("crude-oil", "COL", "USA", "pacific"): PANAMA_PIPELINE,
}
# what the page of a lane drawn that way says, and its pages
PANAMA_WAY = {
    "n": "A large part of this crude crosses Panama by pipeline, between two ships: one discharges at Chiriqui Grande, on the Caribbean coast, the other loads at Charco Azul, on the "
         "Pacific coast. The route drawn, its distance and its days are those of the two voyages.",
    "src": [{"s": "trade-press", "url": "https://mundomaritimo.cl/noticias/tanqueros-se-benefician-de-la-produccion-petrolera-de-guyana-que-transportan-desde-panama-a-la-uswc",
             "label": "MundoMaritimo", "published": "2021-08-13"},
            {"s": "trade-press", "url": "https://kaieteurnewsonline.com/2024/06/01/guyanas-surge-in-oil-production-shifts-global-shipping-dynamics/",
             "label": "Kaieteur News", "published": "2024-06-01"},
            {"s": "operator-reports", "url": "https://www.petroterminal.com/en/transportation-of-hydrocarbons/", "label": "Petroterminal de Panama", "read": "2026-12"}],
}
# and what it says when only the part of the trade on the other coast goes that way (the crude oil of Colombia, drawn to Texas): the pages that name it
PANAMA_PART = {
    "n": "The part of this crude for the Pacific side can cross Panama by pipeline, between two ships: one discharges at Chiriqui Grande, on the Caribbean coast, the other loads at "
         "Charco Azul, on the Pacific coast. So it may cross the canal, and does not have to.",
    "src": [PANAMA_WAY["src"][0], PANAMA_WAY["src"][2]],
}


def relay_of(group, o, d, load, dis):
    """The way over land that a cargo takes between two ships (RELAYS), or None."""
    return RELAYS.get((group, o, d, P.ocean_of(dis if d == "USA" else load)))


def voyage(group, o, d, opt, classes, geometry=False):
    """plan_summary() between the two ports of an option of a pair; for a cargo that crosses land between two ships, its two voyages as one, each in `legs`."""
    a, b = (P.port(c)["at"] for c in opt)
    relay = relay_of(group, o, d, *opt)
    if not relay:
        return plan_summary(a, b, classes, geometry)
    first, second, canal = relay
    legs = [plan_summary(a, P.port(first)["at"], classes, geometry), plan_summary(P.port(second)["at"], b, classes, geometry)]
    if not all(legs):
        return None
    return {"nm": sum(s["nm"] for s in legs), "via": list(dict.fromkeys(g for s in legs for g in s["via"])), "viaAlt": [lst for s in legs for lst in s["viaAlt"]] + [[canal]],
            "alts": [], "altNote": None, "legs": legs, "canal": canal, **({"g": [x for s in legs for x in s["g"]]} if geometry else {})}


def reread(s, classes, pct, nm):
    """The passages of a plan under other thresholds of the parallel rule (routing.classify()): {via, viaAlt}. For build_freight.sensitivity()."""
    if "legs" in s:
        legs = [reread(x, classes, pct, nm) for x in s["legs"]]
        return {"via": [g for x in legs for g in x["via"]], "viaAlt": [lst for x in legs for lst in x["viaAlt"]] + [[s["canal"]]]}
    via, via_alt = RT.classify(s["route"], s["par"], classes, pct, nm)
    return {"via": via, "viaAlt": via_alt}


def status_of(via, alt_gates, drawn=None, others=()):
    """The notes on the passages in trouble: `via`, those that every voyage of the trade crosses, and `alt_gates`, those that some may cross (PARTIAL). `drawn`: the passages of the voyage
    drawn, certain or not, where the caller knows them; when it avoids one, the note is that of ELSEWHERE. `others`: the passages that the voyage by another port has to cross."""
    out = []
    for cps, ev, text in DISRUPTIONS:
        if cps & set(via):
            out.append({"text": text, "event": ev})
        elif cps & alt_gates and ev in ELSEWHERE and drawn is not None and not cps & set(drawn):
            out.append({"text": ELSEWHERE[ev]["cape-good-hope" not in drawn].format(goes="goes" if cps & set(others) else "can go"), "event": ev})
        elif cps & alt_gates:
            out.append({"text": f"{text} {PARTIAL[ev]}", "event": ev})
    return out


def gates_of(plan):
    """The passages of a voyage, those that it has to cross and those that it may."""
    return set(plan["via"]) | {g for lst in plan["viaAlt"] for g in lst}


# ------------------------------------------------------------------ routing of a pair
def _merge_lists(lists):
    """"One of" lists of several options as one set of lists: identical lists once, overlapping lists merged."""
    out = []
    for lst in lists:
        lst = list(dict.fromkeys(lst))
        hit = next((x for x in out if set(x) & set(lst)), None)
        if hit is None:
            out.append(lst)
        else:
            hit.extend(g for g in lst if g not in hit)
    return out


def combine(summaries):
    """`via` and `viaAlt` of a pair from the plans of its port options, main option first (plan 2.4): a passage is
    certain only when every option crosses it whatever the parallel choice; a passage crossed by some options only
    is one more "one of" list. A parallel group that the main option crosses stays one list (the drawn route uses one
    of its members); a group that only another option crosses is one list per member (the gates crossed together stay
    together), which the site prints "may also cross": the drawn route uses none of them."""
    sets = [set(s["via"]) for s in summaries]
    via = [g for g in summaries[0]["via"] if all(g in x for x in sets)]
    main_gates = set(summaries[0]["via"]) | {g for lst in summaries[0]["viaAlt"] for g in lst}
    lists = []
    for lst in _merge_lists([lst for s in summaries for lst in s["viaAlt"]]):
        if len(lst) > 1 and not main_gates & set(lst):
            members = [m for grp in RT.PARALLEL for m in grp if m & set(lst)]
            lists.extend([g for g in lst if g in m] for m in members)
            lists.extend([g] for g in lst if not any(g in m for m in members))
        else:
            lists.append(lst)
    listed = {g for lst in lists for g in lst}
    some = [g for s in summaries for g in s["via"] if g not in via and g not in listed]
    # each such passage is its own list ("on some options"): passages that one option crosses together are no
    # alternatives to each other
    lists.extend([g] for g in dict.fromkeys(some))
    return via, lists


def _classes_and_plan(group, o, d, t, opt, geometry=False):
    """The ship classes of a pair, primary first, and the plan between the ports of its main option."""
    c0 = VR.reach(VR.classes(group, o, d, t, 5000), opt)
    s = voyage(group, o, d, opt, c0, geometry)
    if not s:
        return c0, None
    c1 = VR.reach(VR.classes(group, o, d, t, s["nm"]), opt)
    if c1 != c0:
        s = voyage(group, o, d, opt, c1, geometry) or s
        return (c1 if s else c0), s
    return c0, s


# The tonnage by passage of a pair whose customs districts are known. A lane is drawn to a port of the district that has half of the trade, or of the two largest, and the rest of the
# trade can load or land on the other coast: each coast then counts by its own share and its own passages. Where the lane has no port on a coast, the passages are those of the ways to both
# of COAST_PORTS, a port in the north and one in the south of that coast. A coast with less than COAST_MIN of the trade is left out, and the other has the whole.
COAST_PORTS = {"atlantic": ("USNYC", "USHOU"), "pacific": ("USLAX", "USSEA")}
COAST_MIN = 0.005
Part = namedtuple("Part", "coast share plans classes sure")


def coast_parts(o, d, group, t, kind, opts, plans, classes, rule=None):
    """The parts of a measured pair by coast of the United States, the largest first: Part(coast, share of the tonnage, its plans, their ship classes, sure).
    A partner with a seaboard on each ocean (ports.two_seaboards()) has the port of the largest part; when the tables have none on the ocean of the smaller part, that port stands in, and
    `sure` is False: the smaller part may cross the passages of its plans, and no more. A port that the coast rule of the pair (`rule`, its id) names for the partner is no stand-in: the page
    gives it whatever the coast (the sugar of Colombia leaves by the Pacific for the east coast of the United States too). A coast that no route reaches has no plan (None), and may cross the
    passages of the other."""
    end = 1 if d == "USA" else 0
    two = P.two_seaboards(o if d == "USA" else d)
    parts = []
    for coast, share in sorted(P.coast_shares(o, d, group).items(), key=lambda x: (-x[1], x[0])):
        if share < COAST_MIN:
            continue
        own, ships, named = [(x, s) for x, s in zip(opts, plans) if P.ocean_of(x[end]) == coast], classes, rule
        if not own:
            rec, _ = route_pair(o, d, group, t, kind, us=COAST_PORTS[coast])
            own, ships, named = (list(zip(rec["opts"], rec["plans"])), rec["classes"], rec["rule"]) if rec else ([], classes, None)
        stands_in = bool(parts and own) and two and P.ocean_of(own[0][0][1 - end]) != coast and not P.names_ports(named)
        parts.append(Part(coast, share, [s for _, s in own] or None, ships, bool(own) and not stands_in))
    whole = sum(p.share for p in parts)
    return [p._replace(share=p.share / whole) for p in parts]


def passages(parts, read=lambda s, classes: s):
    """[(share, passages that this part of the tonnage has to cross, passages it may cross)] of coast_parts(). read: a plan with its `via` and `viaAlt` (reread() gives them under other
    thresholds)."""
    out = []
    for p in parts:
        via, lists = combine([read(s, p.classes) for s in p.plans]) if p.plans else ([], [])
        alt = {g for lst in lists for g in lst} - set(via)
        out.append((p.share, set(via), alt) if p.sure else (p.share, set(), alt | set(via)))
    every = {g for _, via, alt in out for g in via | alt}
    return [x if p.plans else (p.share, set(), every) for x, p in zip(out, parts)]


def lane_coasts(rec, kind="sea", recorded=True):
    """What the page of a lane says of its trade by coast of the United States, where the passages count it so: [{"c": coast, "w": share of the tonnage, "via": [passages that this
    part has to cross], "alt": [passages that it may cross]}], the parts of passages(). `partnerCoast` marks a part whose way has to cross a passage, and which only may because the partner
    has a seaboard on that ocean too and no port there in the tables (coast_parts()). None where each part crosses what every port of the lane crosses, and for a trade that the passages do
    not count: by sea and overland with no split (`kind` "mixed"), or with no row in the year of the file (`recorded` False: a lane kept for its history)."""
    if kind == "mixed" or not recorded:
        return None
    whole = (set(rec["via"]), {g for lst in rec["viaAlt"] for g in lst} - set(rec["via"]))
    cut = passages(rec["parts"])
    if all((must, may) == whole for _, must, may in cut):
        return None
    order = list(RT.GATES).index
    return [{"c": p.coast, "w": round(share, 4), "via": sorted(must, key=order), "alt": sorted(may, key=order), **({"partnerCoast": True} if p.plans and not p.sure and combine(p.plans)[0] else {})}
            for p, (share, must, may) in zip(rec["parts"], cut)]


def drawn_voyage(rec):
    """`drawn` of a lane: {"via", "viaAlt"} of the voyage between its main ports, the one that the page names and the map draws, where another port of the lane changes them (its own
    `via` and `viaAlt` are those of every option). Under the voyage, a table gives the shares of a trade by `coasts`, and for any other lane the page says what the voyages to the other
    ports cross (`via` and `viaAlt` of `opts`). None where every port crosses the same. A passage that only the voyage of another port crosses is so never printed as one of the
    voyage drawn: from Tuapse to Constanta a ship stays in the Black Sea, and the Danish Straits are on the way of the one from Ust-Luga."""
    via, via_alt = combine(rec["plans"][:1])
    return None if (via, via_alt) == (rec["via"], rec["viaAlt"]) else {"via": via, "viaAlt": via_alt}


def transit_row(iso3, group, other=None, role=None):
    """TRANSIT row of a country for the group's cargo (ports.transit_for: the group's own row, its family's, or the
    "default" one), the partner `other` and the direction ("load": the country sells): {port, c, s, url} plus `end`, `ports` (the principal port, then the ports
    that are an open choice for that partner), `family` (whether the row is a cargo row, not the "default" one) and
    `basis` (a cargo row that names other groups only is a general port for this one). None when no page was read, or
    when the row's page names other buyers only."""
    row = P.transit_for(iso3, MD.FAMILY.get(group), group, other, role)
    if not row:
        return None
    code, src, url, _, extra, key = row
    alts = [c for c, to in (extra.get("alt") or {}).items() if to is None or other is None or other in to]
    cargo = key != "default" and group in extra.get("names", {group})
    return {"port": code, "c": port_iso3(code), "s": src, "url": url, "end": iso3, "family": key != "default",
            "ports": [code] + alts, "basis": P.BASIS_PAGE if cargo else P.BASIS_GENERAL, "read": extra.get("read")}


def public_transit(t):
    """The `transit` of a lane: {port, c, s, url, basis, landlocked} and `read`, the month its page was read when it is not PORTS_READ. `landlocked` says whether the end has no coast at all
    (from the adjacency data, modes.coastal), or has one and still ships through this foreign port (DR Congo through Dar es Salaam)."""
    return {**{k: t[k] for k in ("port", "c", "s", "url", "basis")}, **({"read": t["read"]} if t.get("read") else {}), "landlocked": not MD.coastal(t["end"])} if t else None


def transit_of(o, d, group):
    """Transit row of the landlocked end of a pair: (end, {port, c, s, url}) or (end, None) when no page was read."""
    end = o if not MD.coastal(o) else d
    return end, public_transit(transit_row(end, group, *((d, "load") if end == o else (o, "discharge"))))


def transit_ends(o, d, kind):
    """Ends of a pair that reach the sea through a foreign port: the landlocked ends of a transit or mixed pair
    (Belarusian potash to China), and a coast with no port of its own that has a TRANSIT row (Bosnia and Herzegovina,
    through Ploce)."""
    out = [e for e in (o, d) if kind in ("transit", "mixed") and not MD.coastal(e)]
    return out + [e for e in (o, d) if e not in out and MD.coastal(e) and e in P.TRANSIT]


# Minor metals (package L1): many of their ports have no page for the cargo, and a lane from the wrong coast of a country
# draws passages and chokepoint tonnes that the trade does not cross (review GL1.3: Russian lead concentrate for China from
# Novorossiysk through Suez). A pair whose route is more than DETOUR times the great-circle distance of its two ports is not
# routed when an end's port has no page that names the cargo and either (1) another port of that country in the atlas's
# tables reaches the other end in under NEAR_SHARE of the distance, or (2) the port is only the country's nearest seaport.
COAST_CHECK = P.BOX_GENERAL | {"lead-ore"}
DETOUR, NEAR_SHARE = 1.8, 0.6


def own_ports(iso3):
    """Ports of a country in the atlas's tables (gateway rows of any cargo, the legacy table), in that country."""
    codes = [r.code for r in P.G.get(iso3, ())] + list((P.LEGACY_P.get(iso3) or {}).values())
    return [c for c in dict.fromkeys(codes) if P._known(c) and port_iso3(c) == iso3]


def wrong_coast(o, d, group, opt, at, nm, classes, trows, arrivals=True):
    """The reason a pair of a COAST_CHECK group is not routed (see above), or None."""
    if nm <= DETOUR * gc_nm(at[opt[0]], at[opt[1]]):
        return None
    for iso3, role, mine, other in ((o, "load", opt[0], opt[1]), (d, "discharge", opt[1], opt[0])):
        if iso3 in trows or port_iso3(mine) != iso3:
            continue
        basis = P.basis_of(iso3, group, role, mine, d if iso3 == o else (o if arrivals else None))
        if basis == P.BASIS_PAGE:
            continue
        if basis == P.BASIS_NEAREST:
            return "only the nearest seaport, on a long detour"
        for code in own_ports(iso3):
            s = plan_summary(P.port(code)["at"], at[other], classes) if code != mine else None
            if s and s["nm"] < NEAR_SHARE * nm:
                return "port on the other coast of the country"
    return None


def route_pair(o, d, group, t, kind, us=None, arrivals=True):
    """Ports and route of a seaborne or mixed pair. Returns a record, or (None, reason) when the pair is not routed.
    A landlocked end uses its TRANSIT port whatever the gateway rows hold; a pair of two landlocked countries is
    routed between their two transit ports (`transit` for the loading end, `transit2` for the discharging end). `us`: the ports of the United States to take in place of
    those of its customs districts (coast_parts()). `arrivals` False: the usual port of the United States for the cargo in place of its customs districts of arrival (ports.assign())."""
    a = P.assign(o, d, group, us, arrivals)
    opts = [(x.load, x.discharge) for x in a.options]
    share = {(x.load, x.discharge): x.w for x in a.options}  # the measured part of the trade of an option, or None
    basis, transit, transit2, trows = a.basis, None, None, {}
    for end in transit_ends(o, d, kind):
        row = transit_row(end, group, *((d, "load") if end == o else (o, "discharge")))
        if row:
            trows[end] = row
        elif not MD.coastal(end):
            return None, "no sourced transit port"
    if trows:
        # a transit row with an open choice of ports for this partner gives one option per port (principal first)
        opts = [(lo, di) for oo, dd in opts for lo in (trows[o]["ports"] if o in trows else [oo])
                for di in (trows[d]["ports"] if d in trows else [dd])]
        opts = list(dict.fromkeys(opts))
        share = {(lo, di): next((w for (a0, b0), w in share.items() if (o in trows or a0 == lo) and (d in trows or b0 == di)), None) for lo, di in opts}
        basis = "measured" if any(w is not None for w in share.values()) else "single" if len(opts) == 1 else "open"
        transit = public_transit(trows.get(o) or trows.get(d))
        if o in trows and d in trows:
            transit2 = public_transit(trows[d])
    if basis == "unrouted" or not all(c and P._known(c) for c in opts[0]):
        return None, "no gateway"
    if opts[0][0] == opts[0][1]:
        return None, "same port at both ends"
    opts = [x for x in opts if all(c and P._known(c) for c in x) and x[0] != x[1]]
    at = {c: P.port(c)["at"] for x in opts for c in x}
    classes, main = _classes_and_plan(group, o, d, t, opts[0])
    if not main:
        return None, "no sea route"
    if main["nm"] < MIN_NM:
        return None, "route under 50 nm"
    if group in COAST_CHECK and not us:
        why = wrong_coast(o, d, group, opts[0], at, main["nm"], classes, trows, arrivals)
        if why:
            return None, why
    summaries, kept = [main], [opts[0]]
    for x in opts[1:]:
        s = voyage(group, o, d, x, classes)
        if s and s["nm"] >= MIN_NM:
            summaries.append(s)
            kept.append(x)
    if len(kept) == 1 and basis == "open":
        basis = "single"
    via, via_alt = combine(summaries)
    parts = coast_parts(o, d, group, t, kind, kept, summaries, classes, a.rule) if basis == "measured" and not us else [Part(None, 1.0, summaries, classes, True)]
    return {"opts": kept, "plans": summaries, "classes": classes, "nm": main["nm"], "via": via, "viaAlt": via_alt,
            "basis": basis, "rule": a.rule, "w": [share.get(x) for x in kept], "transit": transit, "transit2": transit2, "trows": list(trows.values()),
            "at": at, "parts": parts}, None


# ------------------------------------------------------------------ notes
def _mt(v):
    return K._mt(v)


def hist_note(flags, years, volume=(), twice=None, see="see the notes"):
    """Compatibility text of the chart note (the site shows `histNote` until it reads `histFlags`). volume: the years whose tonnage is
    estimated from a volume (rule 10 of clean.py), not from the declared value; twice: {a year marked "check" by check K15: what its tonnage
    probably is, in the words of caveats.SAID}, the other years marked "check" being compared with USDA PSD (check K2); see: where the page has the whole."""
    by, twice = defaultdict(list), twice or {}
    for y, f in sorted(flags.items()):
        by[f].append(y)
    parts = []
    if [y for y in by.get("est", []) if y in volume]:
        parts.append("Atlas estimate (tonnage from the volume in the United States' own export statistics, not the customs tonnage) for "
                     + ", ".join(y for y in by["est"] if y in volume))
    if [y for y in by.get("est", []) if y not in volume]:
        parts.append("Atlas estimate (tonnage estimated from declared value) for " + ", ".join(y for y in by["est"] if y not in volume))
    if by.get("nodata"):
        parts.append("no customs record for " + ", ".join(by["nodata"]))
    if by.get("suspect"):
        parts.append("not shown for " + ", ".join(by["suspect"]) + " (unit value at odds with the neighbouring years)")
    if [y for y in by.get("check", []) if y not in twice]:
        parts.append("checked against USDA PSD for " + ", ".join(y for y in by["check"] if y not in twice) + f" ({see})")
    for what in CV.SAID.values():
        if [y for y in by.get("check", []) if twice.get(y) == what]:
            parts.append(f"probably {what} in " + ", ".join(y for y in by["check"] if twice.get(y) == what) + f" ({see})")
    if not parts:
        return None
    s = "; ".join(parts)
    return s[0].upper() + s[1:]


def pipelines_on(o, d, group):
    """Pipelines of the atlas's layer between the two countries for this cargo, quoted on a mixed lane (nothing is
    subtracted from the customs tonnage)."""
    out = []
    for f in _PIPELINES:
        p = f["properties"]
        if group in (p.get("k") or []) and {o, d} <= set(p.get("cs") or [p.get("c")]):
            cap = p.get("capacity")
            out.append(p["name"] + (f", {cap['v']:g} {cap['u']}" if cap else "") + f" ({p.get('s')}, {p.get('y')})")
    return out


with open(os.path.join(ROOT, "data", "infrastructure", "pipelines.geojson"), encoding="utf-8") as _f:
    _PIPELINES = json.load(_f)["features"]


# ------------------------------------------------------------------ main
def write_json(path, doc):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, separators=(",", ":"), ensure_ascii=False)


def previous_caveats(path):
    """The caveats.json of the previous build, or {} when it is missing or unreadable."""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        return {}


def keep_caveats(active, previous, ran):
    """Active caveats, plus the previous entries whose check reads raw/ and did not run this time (a download that
    failed must not remove a warning); the entry must still be in the registry (the entries of check K14, one per exporter, are built from the data and are
    in the registry while their group is in K.NO_PRODUCTION: FNCF, review GV6B.1, a build without the EIA file dropped them). Registry order."""
    order = [e[0] for e in CV.REGISTRY]
    out = dict(active)
    for cid, e in previous.items():
        if (cid not in out and isinstance(e, dict) and e.get("check") in K.RAW_CHECKS and e.get("check") not in ran
                and (cid in order or (e.get("kind") == "no-production" and e.get("group") in K.NO_PRODUCTION))):
            out[cid] = e
    return {cid: out[cid] for cid in sorted(out, key=lambda c: (order.index(c) if c in order else len(order), c))}


def known_findings(findings, ran):
    """The findings of this run and, when the reading of UN Comtrade behind check K15 (a tracked file) could not be read, those of K15 as they were saved: the warnings that
    rest on them stay."""
    return K.merge([r for r in K.load() if r.get("check") == "K15"], findings, ran)


def flow_notes(r, kind, pc, f2, pipelines=(), twice=None, before=None):
    """Notes of the latest-year flow of a pair (lane `flow.n`, and the pairs file's `notes` for a pair without a lane):
    the Atlas estimate, the all-modes note of a mixed pair, the sentence on a pair counted twice (``twice``, caveats.twice_marks), the K8 and
    K2 findings. r: the cleaned row or None; ``before``: what the figure of the year before probably is, for a pair that was too high in it."""
    out = []
    if r is not None and (r.imputed or r.flag == "added"):
        out.append(r.enote)
    if r is not None and getattr(r, "split", "") == "sea":
        out.append("The tonnage of this lane is the part by sea. " + MD.split_note(r.sea_share, MD.known_split(r.o, r.d, r.group, int(r.year))[1],
                                                                                   int(r.year), _mt(r.t_all / 1e6), (r.group, r.o, r.d)))
    if kind == "mixed":
        out.append("Customs total for all modes: this trade moves both by sea and overland and the split is not known"
                   + (". Pipelines on this border in the atlas: " + "; ".join(pipelines) if pipelines else ""))
    if twice:
        out.append(twice)
    if pc and pc["check"] == "K8":
        out.append(pc["text"])
        if before and not twice:  # the change is counted from a figure that is probably too high: a fall may be the end of a second count
            out.append(f"The figure of {int(pc['year']) - 1} is probably {before}")
    if f2:
        out.append(f2["text"])
    return ". ".join(n[:1].upper() + n[1:].rstrip(".") for n in out) if out else None


def main():
    t_start = time.time()
    df = pd.read_csv(os.path.join(CACHE, "baci_flows.csv.gz"))
    df = df[df["group"].isin(GROUPS)]
    df = clean_baci(df)  # shared rules: Taiwan code, tonnage repair, Qatari LPG, bulk unit values (pipeline/trade/clean.py)
    print("tonnage estimated from value:", int(df["imputed"].sum()), "flows")
    customs = customs_frame(df)  # the file as CEPII BACI has it, for the checks (rule 11 of clean.py adds rows from another source)
    df = df.reset_index(drop=True)
    # two mainland countries of the EU: Eurostat's tonnage by sea over the customs tonnage of the type, before any mode is asked
    print("pairs of two mainland EU countries, type and year, with the split written:", eu_sea.write_shares(df))

    # mode of every pair in every year (an LNG terminal counts from its opening year; two mainland EU countries have the split of the year)
    mcache = {}

    def kind_of(o, d, group, year):
        k = (o, d, group, int(year))
        if k not in mcache:
            m = MD.mode_of(o, d, group, int(year))
            mcache[k] = m.kind if m else "land"
        return mcache[k]

    df["mode"] = [kind_of(*k) for k in zip(df["o"], df["d"], df["group"], df["year"])]
    whole = df  # the checks and the caveats read a pair as one row; the lanes and the totals read it cut by mode (split_known)
    df = split_known(df)
    latest = int(df["year"].max())
    years = list(range(LATEST_MIN_YEAR, latest + 1))
    sea = df[df["mode"].isin(["sea", "transit"])]
    mixed = df[df["mode"].isin(["mixed", "unknown"])]  # the split between sea and land is not known: in no seaborne total
    cols = ["year", "group", "o", "d", "t", "imputed", "mode"]
    # mtime 0: the gzip header carries no clock time, so an unchanged frame gives an unchanged file
    gz = {"method": "gzip", "mtime": 0}
    sea[cols].round({"t": 0}).to_csv(os.path.join(CACHE, "sea_flows.csv.gz"), index=False, compression=gz)
    mixed[cols].round({"t": 0}).to_csv(os.path.join(CACHE, "mixed_flows.csv.gz"), index=False, compression=gz)
    totals = sea.groupby(["group", "year"])["t"].sum()
    est_tot = sea[sea["imputed"].astype(bool)].groupby(["group", "year"])["t"].sum()  # Atlas estimates in the seaborne totals
    # the part of them that is estimated from a volume in the United States' own export statistics (rule 10 of clean.py), not from the declared value
    estv_tot = sea[sea["imputed"].astype(bool) & sea["flag"].str.contains("est-volume", na=False)].groupby(["group", "year"])["t"].sum()
    mtot = mixed.groupby(["group", "year"])["t"].sum()
    world = df.groupby(["group", "year"])["t"].sum()
    write_json(os.path.join(CACHE, "seaborne_totals.json"),
               {g: {str(y): {"sea": round(totals.get((g, y), 0)), "all": round(world.get((g, y), 0)),
                             "mixed": round(mtot.get((g, y), 0))} for y in years} for g in GROUPS})

    # checks (single writer of trade_checks.json) and caveats
    ran = set()
    findings = K.run(customs, latest, ran=ran)
    known = known_findings(findings, ran)
    active = keep_caveats(CV.build(whole, known, latest), previous_caveats(CAVEATS_OUT), ran)
    write_json(CAVEATS_OUT, active)
    write_json(ZONES_OUT, P.zones())
    k2 = {(r["group"], r["o"], r["d"], r["year"]): r for r in findings if r["check"] == "K2"}
    pair_check = {(r["group"], r["o"], r["d"]): r for r in findings
                  if r["check"] in PAIR_CHECKS and r.get("year") == latest and r.get("o")}
    twice = CV.twice_marks(whole, known)  # the pairs that the customs file holds twice, in every year read (check K15)
    year_notes = defaultdict(lambda: defaultdict(list))
    for (g, y), texts in CV.twice_totals(whole, known).items():
        year_notes[g][y] += texts
    for r in findings:
        if r["check"] in ("K6", "K7") and r.get("level") == "flag" and r["group"] in GROUPS:
            year_notes[r["group"]][r["year"]].append(r["text"])
    for r in LAST_DROPPED:
        year_notes[r["group"]][r["year"]].append(None)  # summarised below
    for r in whole[whole["flag"].str.contains("est-volume", na=False)].itertuples():
        if r.group in GROUPS:
            m = us_lpg.measure(r.d, int(r.year), r.t0)
            year_notes[r.group][int(r.year)].append(
                f"{K._name(r.o)} to {K._name(r.d)}: the customs tonnage of {_mt(r.t0 / 1e6)} is {m['per_m3']:.2f} times the volume in cubic metres of the "
                f"United States' own export statistics and {m['per_t']:.2f} times the tonnage that this volume gives at the density of the cargo; "
                f"replaced by {_mt(r.t / 1e6)}, an Atlas estimate from that volume ({us_lpg.CAUSE}; see the lane's note)")
    detour_in = []

    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PAIRS_OUT, exist_ok=True)
    unrouted_all = defaultdict(float)
    gates = list(RT.GATES)
    bit = {g: 1 << i for i, g in enumerate(gates)}
    for group, unit in GROUPS.items():
        t_group = time.time()
        g = df[df["group"] == group]
        if g.empty:
            continue
        rows = {}
        for r in g.itertuples(index=False):
            if r.split != "rest":  # the rest of a pair cut by split_known is not the pair's row
                rows[(r.o, r.d, int(r.year))] = r
        gy = g[g["year"] == latest].sort_values(["t", "o", "d", "split"], ascending=[False, True, True, True], kind="stable")
        sea_tot = {y: totals.get((group, y), 0) for y in years}
        tot_latest = sea_tot[latest] or 1
        dest_tot = gy.groupby("d")["t"].sum()
        floor = FLOOR.get(group, FLOOR_DEFAULT) * 1e6
        # a group under SMALL_MT a year (tin, cobalt, lithium, rare earths) is published in kt with 0.1 kt, as its commodity
        # page prints it (review GL1.9: one unit per group on every page that reads the lane file's `unit`)
        small = tot_latest < SMALL_MT * 1e6
        unit, div = ("kt", 1e3) if small else (unit, 1e6)
        nd, nt = (1, 1) if small else (3, 2)

        # route every seaborne and mixed pair of the latest year
        routed, why = {}, {}
        for r in gy.itertuples(index=False):
            if r.mode in ("sea", "transit", "mixed"):
                rec, reason = route_pair(r.o, r.d, group, r.t, r.mode)
                if rec:
                    routed[(r.o, r.d)] = rec
                else:
                    why[(r.o, r.d)] = reason
                    if r.mode != "mixed":
                        unrouted_all[reason] += r.t

        # selection: main set (latest year, floor, cap), mixed lanes, history set
        mixed_l, sea_l = [], []
        for r in gy.itertuples(index=False):
            if r.t < floor or (r.o, r.d) not in routed or r.split == "rest":
                continue
            if r.mode == "mixed":
                mixed_l.append((r.o, r.d))
            else:
                sea_l.append((r.o, r.d))
        main = select_main(sea_l, released_main_lanes(group), CAP[group])
        mainset = set(main) | set(mixed_l)
        history, hist_t, hist_y = [], {}, {}
        gs = g[g["mode"].isin(["sea", "transit"])]
        first = FIRST_YEAR.get(group)
        for y in hist_years(latest):
            if first and y < first[0]:
                continue
            z = gs[gs["year"] == y].sort_values(["t", "o", "d", "split"], ascending=[False, True, True, True], kind="stable")
            zt = z["t"].sum()
            for r in z.head(HIST_TOP).itertuples(index=False):
                if (r.o, r.d) in mainset or zt <= 0 or r.t / zt < HIST_MIN_SHARE:
                    continue
                if r.t > hist_t.get((r.o, r.d), 0):
                    hist_t[(r.o, r.d)], hist_y[(r.o, r.d)] = r.t, y

        def lane_kind(o, d):
            """Mode of a lane: that of the latest year, or of its history year when the pair has no seaborne row then. A pair cut by
            split_known is a sea lane: its tonnage is the part by sea."""
            y = latest
            if (o, d) in hist_y and kind_of(o, d, group, latest) in ("land", "unknown"):
                y = hist_y[(o, d)]
            return "sea" if MD.known_split(o, d, group, y) else kind_of(o, d, group, y)

        usual = {}  # the lanes into the United States kept for their history: the usual port, where the pair of the latest year has the port of its customs records
        for (o, d), t in sorted(hist_t.items(), key=lambda x: (-x[1], x[0])):
            rec = routed.get((o, d))
            if rec is None:
                rec, _ = route_pair(o, d, group, t, lane_kind(o, d), arrivals=False)
            elif d == "USA" and rec["basis"] == "measured":
                rec, _ = route_pair(o, d, group, float(rows[(o, d, latest)].t), lane_kind(o, d), arrivals=False)
                usual[(o, d)] = rec
            if rec:
                routed.setdefault((o, d), rec)
                history.append((o, d))

        # lanes
        lanes, ports_used = [], {}
        for (o, d), lset in [(k, "main") for k in main + mixed_l] + [(k, "history") for k in history]:
            rec = usual.get((o, d)) or routed[(o, d)]
            seller = o if rec["basis"] == "measured" else None  # the statistic of the United States' ports is cited for the lanes that end where it says, and for no other
            r_latest = rows.get((o, d, latest))
            kind = lane_kind(o, d)
            # two mainland countries of the EU: the split is known year by year, so the lane's history is by sea like its flow
            eu = eu_sea.applies(o, d)
            vlat = float(r_latest.t) if r_latest is not None and not (eu and r_latest.mode in ("land", "unknown")) else 0.0
            s = voyage(group, o, d, rec["opts"][0], rec["classes"], geometry=True)
            speed = VR.speed(rec["classes"][0])
            series = [rows.get((o, d, y)) for y in years]
            # a pair cut by split_known keeps its history in all modes, as the years before the year of the split: the sea share is in the lane note
            tonnes = [(float(x.t_all) if x.split == "sea" else float(x.t)) / 1e6 if x is not None else 0.0 for x in series]
            values = [(float(x.usd) / x.sea_share if x.split == "sea" else float(x.usd)) if x is not None else 0.0 for x in series]
            hflags = [x.flag if x is not None else "" for x in series]
            if eu:
                tonnes = [0.0 if x is None or x.mode == "land" else None if x.mode == "unknown" else float(x.t) / 1e6 for x in series]
                values = [float(x.usd) if x is not None else 0.0 for x in series]
            if first:
                tonnes = [None if y < first[0] else t for y, t in zip(years, tonnes)]
            hist, marks = history_flags(tonnes, values, hflags)
            if first:
                marks.update({i: "nodata" for i, y in enumerate(years) if y < first[0]})
            if eu:
                marks.update({i: "nodata" for i, x in enumerate(series) if x is not None and x.mode == "unknown"})
            flags, notes = {}, {}
            for i, code in marks.items():
                flags[str(years[i])] = code
                x = series[i]
                if code == "est" and any(c in (x.flag or "") for c in ("uv-repair", "est-peer", "est-volume")):
                    notes[str(years[i])] = x.enote
                elif code == "nodata" and first and years[i] < first[0]:
                    notes[str(years[i])] = f"{years[i]}: no figure, the reading of the customs code starts in {first[0]} (see the lane note)"
                elif code == "nodata" and eu and x is not None:
                    notes[str(years[i])] = f"{years[i]}: sea or land not known, Eurostat's port statistics have no figure for this cargo"
                elif code == "nodata":
                    notes[str(years[i])] = f"No customs record for {years[i]}"
                elif code == "suspect" and x is not None:
                    notes[str(years[i])] = (f"{years[i]}: {_mt(x.t0 / 1e6)} reported for USD {x.usd / 1e3:,.0f} million, a unit value at odds "
                                            "with the neighbouring years; not shown")
            for y in years:
                f = k2.get((group, o, d, y))
                if f:
                    if str(y) not in flags or flags[str(y)] == "kept":
                        flags[str(y)] = "check"
                    notes[str(y)] = (notes[str(y)] + ". " if str(y) in notes else "") + f["text"]
            again = {str(y): twice[(group, o, d, y)][1:] for y in years if (group, o, d, y) in twice}
            for y, (words, _) in again.items():
                if y not in flags or flags[y] == "kept":
                    flags[y] = "check"
                notes[y] = (notes[y] + ". " if y in notes else "") + words
            flow = {"v": round(vlat / div, nd), "u": unit, "y": latest, "s": "baci"}
            est = bool(r_latest is not None and r_latest.imputed)
            if est:
                flow["s"], flow["est"] = "atlas", True
            elif eu and r_latest is not None and r_latest.split == "sea":
                flow["s"] = "atlas"  # the customs tonnage times the share by sea of Eurostat's port statistics: the note gives both
            fn = flow_notes(r_latest, kind, pair_check.get((group, o, d)), k2.get((group, o, d, latest)),
                            pipelines_on(o, d, group) if kind == "mixed" else (), twice.get((group, o, d, latest), (None,))[0], twice.get((group, o, d, latest - 1), (None,) * 3)[2])
            if group in EST_GROUP:
                flow["s"] = "atlas"
                fn = EST_GROUP[group] + (". " + fn if fn else "")
            if fn:
                flow["n"] = fn
            alt_gates = {x for lst in rec["viaAlt"] for x in lst}
            coasts = lane_coasts(rec, kind, r_latest is not None)
            drawn = drawn_voyage(rec)
            lane = {
                "id": f"{group}:{o}-{d}",
                "k": COMMODITY.get(group, group),
                "p": group,
                "o": o,
                "d": d,
                "set": lset,
            }
            if kind == "mixed":
                lane["mode"] = "mixed"
            if rec["transit"]:
                lane["transit"] = rec["transit"]
            if rec.get("transit2"):
                lane["transit2"] = rec["transit2"]
            ends = [(public_end(o, group, "load", lo, rec["trows"], d), public_end(d, group, "discharge", di, rec["trows"], seller)) for lo, di in rec["opts"]]
            lane.update({
                "load": [ends[0][0]],
                "discharge": [ends[0][1]],
                "portBasis": rec["basis"],
            })
            if rec["w"][0] is not None:
                lane["w"] = round(rec["w"][0], 4)  # the part of the trade that left or landed in the district of the lane's port of the United States
                lane["wSrc"] = P.measured_source(group, "discharge" if d == "USA" else "load")
            if rec["basis"] == "open" and rec["rule"]:
                lane["portRule"] = True  # the principal port of an open lane comes from a coast rule: the page says so
            if rec["basis"] in ("open", "measured") and len(rec["opts"]) > 1:
                lane["opts"] = [{"load": x[0], "discharge": x[1], "nm": ps["nm"], "days": round(ps["nm"] / (speed * 24), 1),
                                 "via": ps["via"], **({"viaAlt": combine([ps])[1]} if drawn and ps["viaAlt"] else {}), "w": None if w is None else round(w, 4)}
                                for x, ps, w in zip(ends[1:], rec["plans"][1:], rec["w"][1:])]
            lane.update({
                "vclass": rec["classes"],
                "distanceNm": rec["nm"],
                "days": round(rec["nm"] / (speed * 24), 1),
                "via": rec["via"],
                "viaAlt": rec["viaAlt"],
                **({"drawn": drawn} if drawn else {}),
                **({"coasts": coasts} if coasts else {}),
                "flow": flow,
                "share": None if kind == "mixed" else round(vlat / tot_latest, 4),
            })
            if not est:
                lane["shareDest"] = round(vlat / float(dest_tot[d]), 4) if d in dest_tot and dest_tot[d] > 0 else None
            lane["hist"] = [None if v is None else round(v * 1e6 / div, nd) for v in hist]
            if flags:
                lane["histFlags"] = flags
            if notes:
                lane["histNotes"] = notes
            vol_years = [str(y) for y, x in zip(years, series) if x is not None and x.flag == "est-volume" and flags.get(str(y)) == "est"]
            if vol_years:
                # the years estimated from a volume (not the declared value), and the source of each volume: the chart's source line names them
                lane["histVolume"] = vol_years
                lane["histSrc"] = {y: us_lpg.SOURCE_ID[us_lpg.estimate(d, int(y))["source"]] for y in vol_years}
            if eu:
                lane["seaSrc"] = eu_sea.SOURCE_ID  # the flow and the history are the part by sea of each year, from this source and the customs file
            elif r_latest is not None and r_latest.split == "sea":
                lane["histAll"] = True  # the history is the pair in all modes: the lane's own tonnage is its share by sea
            hn = hist_note({k: v for k, v in flags.items() if v != "kept" and not (first and int(k) < first[0])}, years,
                           {str(y) for y, x in zip(years, series) if x is not None and x.flag == "est-volume"}, {y: what for y, (_, what) in again.items()})
            if first:
                hn = first[1] + (". " + hn if hn else "")
            if hn:
                lane["histNote"] = hn
            cid = CV.lookup(active, group, o, d)
            if cid:
                lane["caveat"] = cid
            lane["g"] = s["g"]
            alts = []
            for x in s["alts"]:
                x = dict(x)
                if x.pop("redSea", False):
                    x["status"] = [{"text": DISRUPTIONS[0][2], "event": DISRUPTIONS[0][1]}]
                alts.append(x)
            if alts:
                lane["alts"] = alts
            if s.get("altNote"):
                # the note is that of the way between the main ports: where the lane has `drawn`, another port can avoid the passage
                lane["altNote"] = s["altNote"].replace(NO_ALTERNATIVE + ":", NO_ALTERNATIVE + " between the main ports:", 1) if drawn else s["altNote"]
            if relay_of(group, o, d, *rec["opts"][0]):
                lane["way"] = PANAMA_WAY
            elif coasts and any("legs" in x for p in rec["parts"] for x in p.plans or []):
                lane["way"] = PANAMA_PART
            st = status_of(rec["via"], alt_gates, gates_of(rec["plans"][0]), {g for x in rec["plans"][1:] for g in x["via"]})
            if st:
                lane["status"] = st
            lanes.append(lane)
            for (lo, di), (plo, pdi) in zip(rec["opts"], ends):
                add_use(ports_used, plo, o, group, "load", lo, rec["trows"], d)
                add_use(ports_used, pdi, d, group, "discharge", di, rec["trows"], seller)
        # a pair with no lane that ends at a port of arrival of the table, for a seller that the statistic does not have there: the page of the port is its own, not the statistic
        for r in gy.itertuples(index=False):
            rec = routed.get((r.o, r.d)) if r.d == "USA" and r.split != "rest" and r.mode not in ("land", "unknown") else None
            if rec and rec["basis"] != "measured":
                di = rec["opts"][0][1]
                pdi = public_end(r.d, group, "discharge", di, rec["trows"], r.o)
                if "discharge" in ports_used.get(pdi, {}):
                    add_use(ports_used, pdi, r.d, group, "discharge", di, rec["trows"], r.o)

        lanes.sort(key=lambda x: (x["set"] != "main", -x["flow"]["v"], -max(v or 0 for v in x["hist"])))
        main_t = sum(rows[(o, d, latest)].t for o, d in main)
        rest, on_main = defaultdict(lambda: [0.0, 0, 0.0]), set(main)
        for r in gy.itertuples(index=False):
            if r.mode in ("sea", "transit") and (r.o, r.d) not in on_main:
                rest[r.o][0] += r.t
                rest[r.o][1] += 1
                if r.imputed:
                    rest[r.o][2] += r.t
        est_t = gy[gy["mode"].isin(["sea", "transit"]) & gy["imputed"]]["t"].sum()
        estv_t = gy[gy["mode"].isin(["sea", "transit"]) & gy["imputed"] & gy["flag"].str.contains("est-volume", na=False)]["t"].sum()
        yn = {}
        for y, texts in sorted(year_notes[group].items()):
            parts = [x for x in texts if x]
            drops = [r for r in LAST_DROPPED if r["group"] == group and r["year"] == y and r["rule"] == "new-pair"]
            low = [r for r in LAST_DROPPED if r["group"] == group and r["year"] == y and r["rule"] == "low-uv"]
            if low:
                parts.append(f"{len(low)} flows of {K.label(group)} ({sum(r['t'] for r in low) / 1e3:,.1f} kt) declared under {LITHIUM_MIN_UV:,} USD per tonne, the price of "
                             "ore or concentrate rather than of a lithium chemical, are left out; the cause is not established")
            if drops:
                os_ = sorted({r["o"] for r in drops})
                parts.append(f"{len(drops)} rows of {K.label(group)} from {', '.join(K._name(c) for c in os_)} ({_mt(sum(r['t'] for r in drops) / 1e6)}) "
                             "dropped: pairs with no flow in both neighbouring years, which may be LNG cargoes recorded a second time "
                             "under this code; this is not established")
            if parts:
                yn[str(y)] = ". ".join(p[0].upper() + p[1:].rstrip(".") for p in parts)
        # share of each year's seaborne tonnes that is an Atlas estimate, and a line for the years where it shows
        est_y = [round(est_tot.get((group, y), 0) / sea_tot[y], 3) if sea_tot[y] else 0 for y in years]
        estv_y = [round(estv_tot.get((group, y), 0) / sea_tot[y], 3) if sea_tot[y] else 0 for y in years]
        if first:
            est_y = [None if y < first[0] else v for y, v in zip(years, est_y)]
        for y, share in zip(years, est_y):
            if share is None:
                continue
            e = est_tot.get((group, y), 0)
            ev = estv_tot.get((group, y), 0)
            if share >= EST_NOTE_MIN:  # on the published share, so that every year it marks has its line
                # where part of the estimate is made from a volume (rule 10), the two bases are told apart
                how = ("tonnage estimated from declared value" if ev <= 0 else
                       f"tonnage estimated from a volume in the United States' own export statistics ({_mt(ev / 1e6)})"
                       + (f" and from declared value ({_mt((e - ev) / 1e6)})" if e - ev >= 5e3 else ""))
                txt = f"Includes {_mt(e / 1e6)} of Atlas estimates ({e / sea_tot[y]:.1%} of the year's seaborne tonnes): {how}"
                yn[str(y)] = (yn[str(y)] + ". " if str(y) in yn else "") + txt
        # the rows added from the importer's own declaration (clean.py rule 11): said in each year they are in, and where the series starts
        add = g[g["flag"] == "added"].sort_values(["o", "d", "year"], kind="stable")
        for (o_, d_), z in add.groupby(["o", "d"], sort=True):
            for r in z.itertuples():
                # the seaborne figure holds the row only when the pair is by sea: an overland pair is in the all-modes total, and the note says so
                where = {"land": "overland", "mixed": "sea and overland, split not known", "unknown": "sea or land not known"}.get(r.mode)
                c_ = customs[(customs["group"] == group) & (customs["o"] == o_) & (customs["d"] == d_) & (customs["year"] == r.year)]["t"]
                txt =((f"All modes: includes {K._name(o_)} to {K._name(d_)}, {_mt(r.t / 1e6)} ({where}: not in the seaborne figure)" if where
                        else f"Includes {K._name(o_)} to {K._name(d_)}, {_mt(r.t / 1e6)}")
                       + f", from {K._name(d_)}'s import declaration (UN Comtrade; {comtrade_tin.extract_clause(int(r.year), float(c_.sum()) if len(c_) else None)})")
                if r.year == z["year"].min() and r.year - 1 in years:
                    before = g[(g["o"] == o_) & (g["d"] == d_) & (g["year"] == r.year - 1)]["t"].sum()
                    txt += (f". The all-modes series breaks between {r.year - 1} and {r.year}: the pair is the atlas's extract of CEPII BACI up to {r.year - 1} "
                            f"({_mt(before / 1e6) + f' in {r.year - 1}' if before else f'no row in the extract in {r.year - 1}'}) and {K._name(d_)}'s declaration from {r.year}")
                yn[str(int(r.year))] = (yn[str(int(r.year))] + ". " if str(int(r.year)) in yn else "") + txt
        # a pair whose split by mode is known for some years only (split_known) enters the seaborne series in those years: said once, for the table and the figure
        brk = []
        for (o_, d_), z in g[(g["split"] == "sea") & ~(g["o"].isin(eu_sea.MAINLAND) & g["d"].isin(eu_sea.MAINLAND))].groupby(["o", "d"], sort=True):
            ys_ = sorted(int(y) for y in z["year"])
            tl = float(z[z["year"] == ys_[-1]]["t"].sum())
            brk.append(f"{ys_[-1]} includes {_mt(tl / 1e6)} from {K._name(o_)} to {K._name(d_)}, read as sea (split by mode known "
                       + (f"for {ys_[0]} only" if len(ys_) == 1 else f"from {ys_[0]}") + ": the earlier years hold the pair in the mixed series)")
        rep = g[g["flag"].str.contains("uv-repair", na=False) | g["flag"].str.contains("uv-suspect-t", na=False)]
        for y, z in rep.groupby("year"):
            if y < LATEST_MIN_YEAR:
                continue
            big = z[(z["t"] >= 0.01 * (sea_tot.get(y) or 1)) | (z["t0"] >= 0.01 * (sea_tot.get(y) or 1))].sort_values(["t", "o", "d"], ascending=[False, True, True], kind="stable")
            if big.empty:
                continue
            if "uv-repair" in "".join(big["flag"]):
                txt = "Includes Atlas estimates for pairs whose declared tonnage is at odds with their value: " + "; ".join(
                    f"{K._name(r.o)} to {K._name(r.d)} {_mt(r.t / 1e6)} (customs data: {_mt(r.t0 / 1e6)})" for r in big.head(5).itertuples())
            else:
                txt = "The total includes declared tonnages at odds with their value: " + "; ".join(
                    f"{K._name(r.o)} to {K._name(r.d)} {_mt(r.t0 / 1e6)}" for r in big.head(5).itertuples())
            yn[str(int(y))] = (yn[str(int(y))] + ". " if str(int(y)) in yn else "") + txt
        doc = {
            "group": group,
            "k": COMMODITY.get(group, group),
            "label": LABEL.get(group),
            "unit": unit,
            "y": latest,
            "s": "atlas" if group in EST_GROUP else "baci",
            **({"n": EST_GROUP[group] + (f". {first[1]}" if first else "")} if group in EST_GROUP else {}),
            "portsRead": P.PORTS_READ,
            "years": years,
            "seaborne": [None if first and y < first[0] else round(sea_tot[y] / div, nt) for y in years],
            # three significant digits, not two decimals: 23,849 t of DAP read "Plus 0.020 Mt" (review GNC1.9)
            "mixed": [None if first and y < first[0] else float(f"{mtot.get((group, y), 0) / div:.3g}") for y in years],
            "world": [None if first and y < first[0] else round(world.get((group, y), 0) / div, nt) for y in years],
            "yearNotes": dict(sorted(yn.items())),
            "est": round(est_t / tot_latest, 6),  # six decimals: the page prints the difference of the two shares of the latest year as well
            "estY": est_y,
            # the part of the estimated tonnes that is made from a volume in the United States' own export statistics, not from the declared value
            **({"estVol": round(estv_t / tot_latest, 6), "estVolY": [None if v is None else e for v, e in zip(est_y, estv_y)]} if estv_t > 0 else {}),
            **({"breakNote": "; ".join(brk)} if brk else {}),
            "coverage": {"lanes": len(main), "share": round(main_t / tot_latest, 4)},
            "rest": [{"o": o, "v": round(v / div, nd), "n": n, **({"est": float(f"{e / div:.3g}")} if e > 0 else {})}
                     for o, (v, n, e) in sorted(rest.items(), key=lambda x: (-x[1][0], x[0]))],
            "ports": {c: port_entry(c, ports_used[c]) for c in sorted(ports_used)},
            "lanes": lanes,
        }
        write_json(os.path.join(OUT, f"{group}.json"), doc)

        # pairs table: every recorded pair of the latest year
        pport, pcls, prow, puse, pnotes, pcoasts = {}, {}, [], {}, {}, {}
        landlocked = set()  # ends of routed rows that reach the sea through a foreign port and have no coast
        lane_pairs = set(main) | set(mixed_l)
        rest_rows = []  # the overland part of the pairs that split_known cut: the row of the pair carries the part by sea
        added = {}  # the pairs added from another source than the customs file: "<o>-<d>" -> source id
        customs_sides = set()  # the directions of the United States' trade with a row whose port is that of its customs districts (F_CUSTOMS)
        for r in gy.itertuples(index=False):
            if r.split == "rest":
                rest_rows.append([r.o, r.d, kt(r.t), MD.known_split(r.o, r.d, group, latest)[1].source])
                continue
            rec = routed.get((r.o, r.d)) if r.mode not in ("land", "unknown") else None
            f = (F_EST if r.imputed else 0) | (F_VOLUME if r.imputed and r.flag == "est-volume" else 0) | (F_CAVEAT if CV.lookup(active, group, r.o, r.d) else 0)
            f |= (F_LANE if (r.o, r.d) in lane_pairs else 0)
            f |= (F_CHECK if (group, r.o, r.d) in pair_check or (group, r.o, r.d, latest) in twice else 0)
            if rec and rec["basis"] == "measured":
                f |= F_CUSTOMS
                customs_sides.add("discharge" if r.d == "USA" else "load")
            if r.flag == "added":
                f |= F_ADDED
                added[f"{r.o}-{r.d}"] = comtrade_tin.SOURCE_ID
            if f & (F_EST | F_CHECK | F_ADDED) and not f & F_LANE:
                # the note the lane would carry, for the pairs that have none (Route finder)
                fn = flow_notes(r, r.mode, pair_check.get((group, r.o, r.d)), k2.get((group, r.o, r.d, latest)),
                                pipelines_on(r.o, r.d, group) if r.mode == "mixed" else (), twice.get((group, r.o, r.d, latest), (None,))[0], twice.get((group, r.o, r.d, latest - 1), (None,) * 3)[2])
                if fn:
                    pnotes[f"{r.o}-{r.d}"] = fn
            m = M_CODE[r.mode]
            if rec:
                lo, di = rec["opts"][0]
                plo, pdi = public_end(r.o, group, "load", lo, rec["trows"], r.d), public_end(r.d, group, "discharge", di, rec["trows"], r.o)
                landlocked.update(t["end"] for t in rec["trows"] if not MD.coastal(t["end"]))
                for code in (plo, pdi):
                    if code not in pport:
                        pport[code] = len(pport)
                add_use(puse, plo, r.o, group, "load", lo, rec["trows"], r.d)
                add_use(puse, pdi, r.d, group, "discharge", di, rec["trows"], r.o)
                cls = rec["classes"][0]
                if cls not in pcls:
                    pcls[cls] = len(pcls)
                via = sum(bit[x] for x in rec["via"])
                alt = sum(bit[x] for x in {x for lst in rec["viaAlt"] for x in lst})
                prow.append([r.o, r.d, kt(r.t), m, pport[plo], pport[pdi], rec["nm"], pcls[cls], via, alt, f])
                cuts = {}  # the masks of each part of a pair whose tonnage is known by coast -> its share
                for share, must, may in passages(rec["parts"]):
                    k = (sum(bit[x] for x in must), sum(bit[x] for x in may))
                    cuts[k] = cuts.get(k, 0) + share
                if set(cuts) != {(via, alt & ~via)}:
                    pcoasts[f"{r.o}-{r.d}"] = [[round(share, 4), *k] for k, share in cuts.items()]
                if r.mode != "mixed":
                    a, b = rec["at"][lo], rec["at"][di]
                    detour_in.append({"group": group, "o": r.o, "d": r.d, "t": r.t, "nm": rec["nm"], "gc_nm": round(gc_nm(a, b)),
                                      "load": lo, "dis": di})
            else:
                prow.append([r.o, r.d, kt(r.t), m, -1, -1, 0, -1, 0, 0, f])
        assert len(gates) <= 31  # JavaScript bit operations are 32-bit
        pdoc = {
            "group": group, "k": COMMODITY.get(group, group), "y": latest, "s": "atlas" if group in EST_GROUP else "baci", "unit": "kt",
            **({"n": EST_GROUP[group]} if group in EST_GROUP else {}),
            # the unrounded seaborne sum, as the lanes file and the commodity page give it (a small group in kt, one decimal;
            # the sum of its rows, each rounded to 0.1 kt, differs from it by up to 0.4 kt: GR4D.3)
            "seaborne": round(sea_tot[latest] / 1e3, 1) if small else round(sea_tot[latest] / 1e3),
            # [code, name, country, zone, basis as a loading port, basis as a discharging port]: each basis indexes `bases`
            # and is null when no pair of the file uses the port in that role. A page can name a cargo at a port in one
            # direction only, so the two differ (role_use() says whose use is kept where several countries share the port in one role). A code that starts
            # with "?" is an end whose port is not known (ports.public_code).
            "ports": [[c, P.port(c)["name"], port_iso3(c), (_meta.get(c) or P.port_meta(c)).get("zone")]
                      + [BASIS_RANK[role_use(puse[c][role])[0]] if role in puse[c] else None for role in ("load", "discharge")]
                      for c in pport],
            "bases": list(P.PUBLIC_BASES),
            # the ports above that are up a river: the distance of every pair through them includes the leg (river_legs.py)
            **({"rivers": {c: RL.public(c, P.port(c)["name"]) for c, _ in sorted(pport.items(), key=lambda x: x[1]) if c in RL.RIVER_LEGS}}
               if any(c in RL.RIVER_LEGS for c in pport) else {}),
            "classes": list(pcls),
            "gates": gates,
            "cols": ["o", "d", "kt", "m", "load", "dis", "nm", "cls", "via", "alt", "f"],
            "rows": prow,
            # a pair whose split by mode is known has its row for the part by sea; the rest did not go by sea between the two countries (the country pages count it
            # as land), with the source of the split
            **({"rest": rest_rows} if rest_rows else {}),
            # the source of the split of two mainland EU countries (their rows above), when the file has one
            **({"seaSrc": eu_sea.SOURCE_ID} if group in eu_sea.TYPE_OF and any(eu_sea.applies(r[0], r[1]) for r in prow) else {}),
            "notes": pnotes,
            # the pairs of the United States whose tonnage is known by coast and does not cross the same passages on both: [share, `via`, `alt`] of each part. The sums by passage
            # take these in place of the masks of the row, which are those of the drawn route
            **({"coasts": pcoasts} if pcoasts else {}),
            # the statistic that gives the port of the United States of the rows with bit 6 of `f`, by role of that port: its source and its year
            **({"customs": {side: P.measured_source(group, side) for side in ("load", "discharge") if side in customs_sides}} if customs_sides else {}),
            # the rows that the atlas adds from the importer's own declaration (bit 4 of `f`): the source of each, which is not the file's
            **({"added": added} if added else {}),
            # the ends above with no coast at all; another end whose port lies in a third country has a coast (DR Congo)
            "landlocked": sorted(landlocked),
        }
        write_json(os.path.join(PAIRS_OUT, f"{group}.json"), pdoc)
        n_main = len(main)
        print(f"{group:18s} main={n_main:3d} mixed={len(mixed_l):2d} history={len(history):2d} seaborne {latest}={sea_tot[latest] / 1e6:8.1f} Mt  "
              f"covered={main_t / tot_latest:.1%}  pairs={len(prow)}  not routed={sum(1 for k in why if kind_of(k[0], k[1], group, latest) != 'mixed' or MD.known_split(k[0], k[1], group, latest))}  "
              f"{time.time() - t_group:.0f}s", flush=True)
        save_geom_cache()
        RT._routes.clear()  # in-process memo of raw routes: the plans are in the caches

    # check K12 (detour of the main route against the great-circle distance), then the single write of the checks
    findings += K.detour(detour_in, latest)
    ran.add("K12")
    K.save(findings, ran, latest)
    save_geom_cache()
    print("seaborne tonnage not routed, by reason (Mt):", {k: round(v / 1e6, 1) for k, v in sorted(unrouted_all.items())})
    print(f"build_lanes: {time.time() - t_start:.0f} s")


if __name__ == "__main__":
    main()
