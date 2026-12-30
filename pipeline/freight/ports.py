"""
Port reference table for lane geometry.

Coordinates come from the port list bundled with the `searoute` package (UN/LOCODE codes),
except entries marked "manual", which are well-known terminals missing from that list
(coordinates to ~0.05 degree, sufficient for routing on a world map).
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import constants as CN  # noqa: E402  (the Earth radius, with the page that gives it)

_SR = os.path.join(os.path.dirname(__import__("searoute").__file__), "data", "ports.geojson")
_sr = {f["properties"]["port"]: (f["properties"]["name"].strip(), f["geometry"]["coordinates"]) for f in json.load(open(_SR, encoding="utf-8-sig"))["features"]}

# code -> (name, iso3, lon, lat) for terminals missing from the searoute list
MANUAL = {
    "RUKOZ": ("Kozmino", "RUS", 133.07, 42.72),
    "ZASDB": ("Saldanha Bay", "ZAF", 17.95, -33.03),
    "SAYNB": ("Yanbu", "SAU", 38.06, 24.08),
    "IQBOT": ("Basrah Oil Terminal", "IRQ", 48.82, 29.68),
    "IRKHK": ("Kharg Island", "IRN", 50.32, 29.24),
    "CNZHA": ("Zhanjiang", "CHN", 110.42, 21.18),
    "TRCEY": ("Ceyhan", "TUR", 35.88, 36.88),
    "AERUW": ("Ruwais", "ARE", 52.73, 24.12),
    "RUTAM": ("Taman", "RUS", 36.72, 45.12),
    "VEPJO": ("Puerto José", "VEN", -64.82, 10.1),
    "ARNEC": ("Necochea / Quequén", "ARG", -58.7, -38.58),
    "AUGET": ("Geraldton", "AUS", 114.6, -28.78),
    "IDMOR": ("Morowali (IMIP)", "IDN", 122.13, -2.83),
    "IDWED": ("Weda Bay", "IDN", 127.97, 0.45),
    "OMDQM": ("Duqm", "OMN", 57.7, 19.66),
    "GYLIZ": ("Liza FPSOs (Stabroek)", "GUY", -57.0, 8.0),
    "SAJIZ": ("Jizan", "SAU", 42.56, 16.89),
    "GNMOR": ("Morebaya (Simandou)", "GIN", -13.4, 9.2),
    "USLCH": ("Lake Charles / Cameron", "USA", -93.33, 29.78),
    "ARUPR": ("Up-River (Rosario hub)", "ARG", -60.63, -32.96),
    "MZMAP": ("Maputo", "MOZ", 32.56, -25.97),
    "UAPIV": ("Pivdennyi", "UKR", 31.02, 46.62),
    "CNYSN": ("Yangshan / Shanghai", "CHN", 122.07, 30.63),
    "BRPMA": ("Ponta da Madeira", "BRA", -44.37, -2.57),
    "GNKMS": ("Kamsar", "GIN", -14.62, 10.65),
    "CLCOQ": ("Coquimbo", "CHL", -71.34, -29.95),
    "INVTZ": ("Visakhapatnam", "IND", 83.29, 17.69),
    "INKRI": ("Krishnapatnam", "IND", 80.12, 14.25),
    "PHNIC": ("Surigao (nickel ore loading)", "PHL", 125.5, 9.8),
    "QAMES": ("Mesaieed", "QAT", 51.57, 24.99),
    "NOMON": ("Mongstad", "NOR", 5.03, 60.81),
    "GBSCU": ("Sullom Voe", "GBR", -1.28, 60.45),
    "KZCPC": ("CPC terminal, Novorossiysk", "RUS", 37.73, 44.66),
    "RUPRG": ("Prigorodnoye (Sakhalin-2 LNG)", "RUS", 142.93, 46.62),
    "RUSAB": ("Sabetta (Yamal LNG)", "RUS", 72.06, 71.27),
    "OMMFH": ("Mina al Fahal", "OMN", 58.52, 23.63),
}

# Extra searoute ports whose ISO3 is needed (searoute only stores the country name)
_SR_ISO = {}


# An end of a pair for which no page names a port (basis "port used before" or "nearest seaport"). The engine still needs a point to draw the line to and to
# count the distance from, but the atlas names no port there: the point is published under this mark and its code, with this name (METHODOLOGY section 3).
UNKNOWN_MARK = "?"
UNKNOWN_NAME = "Port not known"


def port(code):
    """Return {id, name, c, at} for a port code."""
    if code.startswith(UNKNOWN_MARK):
        return {**port(code[1:]), "id": code, "name": UNKNOWN_NAME}
    if code in MANUAL:
        n, c, x, y = MANUAL[code]
        return {"id": code, "name": RENAME.get(code, n), "c": c, "at": [x, y]}
    n, (x, y) = _sr[code]
    return {"id": code, "name": RENAME.get(code, n), "c": code[:2], "at": [round(x, 3), round(y, 3)]}


# ------------------------------------------------------------------ default ports per country
# Main seaborne gateway per country and cargo segment. Segments:
#   ore (iron ore, bauxite, manganese, concentrates), coal, grain (grains, oilseeds, meal, sugar),
#   crude, products, lng, lpg, vegoil, fert, box (container / breakbulk cargo)
# Missing segment -> "any" -> fallback.
P = {
    "AUS": {"ore": "AUPHE", "coal": "AUNTL", "metcoal": "AUHPT", "grain": "AUKWI", "lng": "AUDAM", "any": "AUPHE", "box": "AUPKL", "alumina": "AUGLT", "bauxite": "AUWEI"},
    "BRA": {"ore": "BRTUB", "grain": "BRSSZ", "crude": "BRSSZ", "any": "BRSSZ", "box": "BRSSZ", "products": "BRSSZ"},
    "CHN": {"ore": "CNTAO", "coal": "CNCFD", "grain": "CNTSN", "crude": "CNNGB", "products": "CNNGB", "lng": "CNTSN", "lpg": "CNNGB", "any": "CNTAO", "box": "CNYSN", "bauxite": "CNRZH", "vegoil": "CNTSN"},
    "JPN": {"any": "JPCHB", "ore": "JPKSM", "coal": "JPKSM", "box": "JPYOK"},
    "KOR": {"any": "KRUSN", "ore": "KRKPO", "coal": "KRKAN", "lng": "KRUSN", "box": "KRUSN"},
    "TWN": {"any": "TWKHH"},
    "IND": {"any": "INMUN", "coal": "INPRT", "metcoal": "INPRT", "crude": "INSIK", "products": "INSIK", "lng": "INDAH", "fert": "INMUN", "vegoil": "INMUN", "ore": "INPRT"},
    "IDN": {"coal": "IDSRI", "any": "IDBPN", "vegoil": "IDDUM", "lng": "IDBXT", "ore": "IDMOR", "nickel": "IDMOR", "box": "IDBLW"},
    "MYS": {"vegoil": "MYPGU", "any": "MYKUA", "lng": "MYBTU", "box": "MYKUA"},
    "SGP": {"any": "SGSIN"},
    "VNM": {"any": "VNSGN"},
    "THA": {"any": "THLCH"},
    "PHL": {"any": "PHMNL", "ore": "PHNIC"},
    "RUS": {"coal": "RUVYP", "crude": "RUPRI", "products": "RUPRI", "grain": "RUNVS", "fert": "RUULU", "lng": "RUULU", "any": "RUNVS"},
    "UKR": {"any": "UAODS", "grain": "UAPIV", "ore": "UAPIV"},
    "USA": {"coal": "USBAL", "grain": "USMSY", "crude": "USCRP", "products": "USHOU", "lng": "USSAB", "lpg": "USHOU", "any": "USHOU", "box": "USHOU"},
    "CAN": {"ore": "CASEI", "coal": "CAVAN", "metcoal": "CAVAN", "grain": "CAVAN", "fert": "CAVAN", "any": "CAVAN", "crude": "CAVAN"},
    "MEX": {"any": "MXCOA", "crude": "MXDBT"},
    "COL": {"coal": "COPBO", "any": "COCTG"},
    "ARG": {"grain": "ARUPR", "any": "ARUPR", "vegoil": "ARUPR"},
    "CHL": {"ore": "CLANF", "any": "CLANF"},
    "PER": {"ore": "PECLL", "any": "PECLL"},
    "ZAF": {"coal": "ZARCB", "ore": "ZASDB", "any": "ZADUR", "manganese": "ZAPLZ"},
    "GIN": {"bauxite": "GNKMS", "ore": "GNMOR", "any": "GNCKY"},
    "SAU": {"crude": "SARTA", "products": "SAJUB", "lpg": "SARTA", "fert": "SAJUB", "any": "SARTA"},
    "ARE": {"crude": "AEFJR", "products": "AERUW", "lng": "AERUW", "lpg": "AERUW", "any": "AEJEA"},
    "QAT": {"lng": "QARLF", "lpg": "QAMES", "fert": "QAMES", "any": "QARLF", "crude": "QAMES"},
    "KWT": {"any": "KWMEA"},
    "IRQ": {"any": "IQBOT"},
    "IRN": {"crude": "IRKHK", "any": "IRBND"},
    "OMN": {"any": "OMSOH", "lng": "OMSOH"},
    "NGA": {"any": "NGBON", "crude": "NGBON", "lng": "NGBON"},
    "AGO": {"any": "AOCAB"},
    "NOR": {"any": "NOMON", "lng": "NOHFT"},
    "GBR": {"any": "GBSOU", "crude": "GBSCU"},
    "NLD": {"any": "NLRTM"},
    "BEL": {"any": "BEANR"},
    "DEU": {"any": "DEWVN", "box": "DEHAM"},
    "FRA": {"any": "FRFOS", "products": "FRLEH"},
    "ITA": {"any": "ITAUG", "box": "ITTRS"},
    "ESP": {"any": "ESALG"},
    "TUR": {"any": "TRCEY", "coal": "TRIZM"},
    "EGY": {"any": "EGALY", "grain": "EGDAM", "lng": "EGDAM"},
    "MAR": {"any": "MAJFL"},
    "DZA": {"any": "DZAZW"},
    "LBY": {"any": "LYTIP"},
    "KAZ": {"crude": "KZCPC"},
    "AZE": {"crude": "TRCEY"},
    "ZMB": {"any": "TZDAR"},
    "COD": {"any": "TZDAR"},
    "BLR": {"fert": "RUULU"},
    "GUY": {"any": "GYLIZ"},
    "ECU": {"any": "ECESM"},
    "VEN": {"any": "VEPJO"},
    "TTO": {"any": "TTPTF"},
    "BGD": {"any": "BDCGP"},
    "PAK": {"any": "PKKHI"},
    "LKA": {"any": "LKCMB"},
    "POL": {"any": "PLGDN"},
    "LTU": {"any": "LTKLJ"},
    "ROU": {"any": "ROCND"},
    "BGR": {"any": "BGVAR"},
    "GRC": {"any": "GRPIR"},
    "ISR": {"any": "ILHFA"},
    "JOR": {"any": "JOAQB"},
    "MOZ": {"any": "MZMAP"},
    "TZA": {"any": "TZDAR"},
    "KEN": {"any": "KEMBA"},
    "GAB": {"any": "GAOWE"},
    "CMR": {"any": "CMDLA"},
    "CIV": {"any": "CIABJ"},
    "GHA": {"any": "GHTEM"},
    "SEN": {"any": "SNDKR"},
    "MRT": {"any": "MRNDB"},
    "NZL": {"any": "NZTRG"},
    "PNG": {"any": "PGPOM"},
    "BRN": {"any": "BNMUA"},
    "HKG": {"any": "HKHKG"},
    "CUB": {"any": "CUHAV"},
    "DOM": {"any": "DOHAI"},
    "PRT": {"any": "PTSIE"},
    "SWE": {"any": "SEGOT", "ore": "SELLA"},
    "FIN": {"any": "FIHEL"},
    "DNK": {"any": "DKAAR"},
    "IRL": {"any": "IEDUB"},
    "URY": {"any": "UYMVD"},
    "PRY": {"any": "ARUPR"},
}

SEGMENT = {
    "iron-ore": "ore", "bauxite": "bauxite", "alumina": "alumina", "manganese": "manganese", "copper-ore": "ore",
    "nickel-ore": "ore", "zinc-ore": "ore", "lead-ore": "ore", "coal": "coal", "crude-oil": "crude",
    "refined-products": "products", "lng": "lng", "lpg": "lpg", "wheat": "grain", "corn": "grain",
    "soybeans": "grain", "soymeal": "grain", "rice": "grain", "sugar": "grain", "rapeseed": "grain",
    # the grains, oilseeds and products added with M-023: the grain rows of the tables for the dry cargo, the vegetable-oil rows for the oils
    "barley": "grain", "sorghum": "grain", "sunflower-seed": "grain", "sunflower-meal": "grain", "rapeseed-meal": "grain",
    "pulses": "grain", "sunflower-oil": "vegoil", "rapeseed-oil": "vegoil",
    "soyoil": "vegoil", "palm-oil": "vegoil", "potash": "fert", "phosphate-rock": "fert", "dap": "fert",
    "urea": "fert", "steel": "box", "copper-refined": "box", "aluminium": "box", "coffee": "box",
    # the other fertilisers (M-022): the fertiliser rows of the tables, as the products above
    "potassium-sulphate": "fert", "monoammonium-phosphate": "fert", "superphosphates": "fert", "phosphoric-acid": "fert",
    "npk": "fert", "ammonia": "fert", "ammonium-nitrate": "fert", "uan": "fert", "ammonium-sulphate": "fert", "sulphur": "fert",
    "ammonium-nitrate-limestone": "fert", "npk-two-nutrient": "fert",
    "cocoa": "box", "cotton": "box", "nickel-int": "nickel", "nickel-fe": "nickel", "spodumene": "ore",
    # minor metals and chemicals that sail in bags, drums or containers (M-015): general cargo, as refined copper
    "lead-metal": "box", "zinc-metal": "box", "tin-metal": "box", "tin-ore": "box", "cobalt": "box", "lithium": "box",
    "rare-earths": "box",
    # the metal bulks added with A-010. Chromite takes the ore rows and fall-backs like the other ores and coke the coal ones (rows that name coke only).
    # Scrap, pig iron and direct-reduced iron are the cargoes that steel is the like of (the steel mill's raw materials and its products, which have no
    # ports of their own in the tables): the "box" rows, so the general port of the country, with the basis "general port of the country" (BOX_GENERAL).
    # The "ore" fall-backs gave Turkey, the first importer of scrap, no port of its own and sent its scrap to the Black Sea by the Bosphorus (the nearest
    # seaport to the label point of the country). They are dry bulk all the same: build_freight.py DRY_BOX. The ferro-alloys are general cargo like the minor metals
    "chromium-ore": "ore", "coke": "coal", "ferrous-scrap": "box", "pig-iron": "box", "dri": "box",
    "ferro-chromium": "box", "ferro-manganese": "box", "silico-manganese": "box", "ferro-silicon": "box",
}

_FALLBACK = {"ore": ["ore", "any"], "coal": ["coal", "any"], "metcoal": ["metcoal", "coal", "any"]}

# The table above is the legacy table: one port per country and segment. It still answers for the countries and
# families that have no row in the new tables (pipeline/freight/gateways/).
LEGACY_P = P


def _legacy(iso3, group):
    """The old rule: segment key, then the fall-backs, ending on "any"."""
    seg = SEGMENT.get(group, "any")
    table = LEGACY_P.get(iso3)
    if not table:
        return None
    for key in [seg] + _FALLBACK.get(seg, []) + ["ore" if seg in ("bauxite", "alumina", "manganese", "nickel") else "any", "any"]:
        code = table.get(key)
        if code and (code in MANUAL or code in _sr):
            return code
    return None


ENERGY_SEGMENTS = ("crude", "products", "lpg", "lng")


# ------------------------------------------------------------------ the new tables
# pipeline/freight/gateways/{food,coasts,energy}.py each expose G = {iso3: [row, ...]} with plain tuples
#   (code, zone, families, role, src, url, note)
# and, optionally, after the note, "plant": the page names the plant that the port serves, not the cargo (BASIS_PLANT); "one-way": the page gives the terminal to the direction
# of the row alone, so that the port does not stand for the other one (BASIS_OTHER); and the month its page was read ("2026-12") when it is not PORTS_READ. Plus, optionally,
# MANUAL_EXTRA (ports missing from searoute, same shape as MANUAL), RENAME (display names), ZONES / ZONE_OCEAN (coasts only), COAST_RULES (coasts only) and TRANSIT (energy only).
# A module that does not exist yet is skipped; a module that exists is loaded strictly.
import importlib  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
from collections import namedtuple  # noqa: E402

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

Gw = namedtuple("Gw", "code zone families role src url note basis read one_way", defaults=(None, None, False))
Option = namedtuple("Option", "load discharge w")
Assignment = namedtuple("Assignment", "main options basis rule", defaults=(None,))
ROLES = ("load", "discharge", "both")
MODULES = ("food", "coasts", "energy", "sourced", "port_pages", "us_districts", "us_arrivals")  # merge order: for one country, rows of food come first, then coasts, and so on
DISTRICTS = {}  # (cargo group, customs district of the United States) -> the Gw of the port its shipments load at (gateways/us_districts.py): see measured_loads()
ARRIVAL_PORTS = {}  # customs port of the United States (Schedule D), or (customs port, cargo group) -> (port code, zone): the point of the atlas that stands for it, see arrival_port()
RULE_ROWS = {}  # iso3 -> the rows ("rows") of the coast rules of the country: a port that a page names for some partners only, no candidate of the others
# The month the pages named in the gateway tables were read: the modules state it themselves (food.py and coasts.py "each
# page was read on 22 November 2026", the passes of 23 and 24 November in coasts.py and food.py, energy.py "read in November 2026").
# It is written into the header of every lane file (`portsRead`) and printed once. A row whose page was read in another month carries that
# month after its note, and the port entry of the lane file has it (`read`). Change the constant by hand when the pages are read again, with the
# modules' statements, then run build_lanes.py (docs/UPDATING.md).
PORTS_READ = "2026-11"

G = {}          # iso3 -> [Gw]
ZONES = {}      # zone id -> name
ZONE_OCEAN = {}  # zone id -> "atlantic" | "pacific" (pacific = Indo-Pacific side, see ocean_of)
COAST_RULES = []
TRANSIT = {}
RENAME = {}


def _gw(row):
    if isinstance(row, Gw):
        return row
    if isinstance(row, dict):
        row = (row["code"], row.get("zone"), row["families"], row["role"], row.get("src"), row.get("url"), row.get("note"), row.get("basis"), row.get("read"), "one-way" if row.get("one_way") else None)
    code, zone, fams, role, src, url, note, *more = row
    fams = frozenset([fams] if isinstance(fams, str) else fams)
    more = [x for x in more if x is not None]
    read = [x for x in more if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", x)]
    if len(read) > 1 or any(x not in ("plant", "one-way") and x not in read for x in more):
        raise ValueError(f"gateway row {code}: after the note come 'plant', 'one-way' and a month (YYYY-MM), or nothing, not {more!r}")
    return Gw(code, zone, fams, role, src, url, note, BASIS_PLANT if "plant" in more else None, read[0] if read else None, "one-way" in more)


def load_modules(names=MODULES):
    """Merge the data modules into the module-level tables. Returns the names that were loaded."""
    g, zones, zocean, rules, transit, rename, loaded = {}, {}, {}, [], {}, {}, []
    DISTRICTS.clear()
    ARRIVAL_PORTS.clear()
    RULE_ROWS.clear()
    for name in names:
        try:
            mod = importlib.import_module("gateways." + name)
        except ModuleNotFoundError as e:
            if e.name in ("gateways", "gateways." + name):
                continue
            raise
        loaded.append(name)
        for iso3, rows in getattr(mod, "G", {}).items():
            have = g.setdefault(iso3, [])
            seen = {(r.code, r.role, r.families) for r in have}
            for row in rows:
                r = _gw(row)
                if (r.code, r.role, r.families) not in seen:
                    have.append(r)
                    seen.add((r.code, r.role, r.families))
        for code, v in getattr(mod, "MANUAL_EXTRA", {}).items():
            MANUAL.setdefault(code, tuple(v))
        for code, v in getattr(mod, "MANUAL_SRC", {}).items():
            MANUAL_SRC.setdefault(code, dict(v))
        zones.update(getattr(mod, "ZONES", {}))
        zocean.update(getattr(mod, "ZONE_OCEAN", {}))
        rules.extend(getattr(mod, "COAST_RULES", []))
        transit.update(getattr(mod, "TRANSIT", {}))
        rename.update(getattr(mod, "RENAME", {}))
        DISTRICTS.update({k: _gw(row) for k, row in getattr(mod, "DISTRICTS", {}).items()})
        ARRIVAL_PORTS.update(getattr(mod, "ARRIVAL_PORTS", {}))
    for rule in rules:
        RULE_ROWS.setdefault(rule["country"], []).extend(_gw(row) for row in rule.get("rows", ()))
    G.clear()
    G.update(g)
    ZONES.clear()
    ZONES.update(zones)
    ZONE_OCEAN.clear()
    ZONE_OCEAN.update(zocean)
    COAST_RULES[:] = rules
    TRANSIT.clear()
    TRANSIT.update(transit)
    RENAME.clear()
    RENAME.update(rename)
    _caches.clear()
    return loaded


_caches = {}


def _known(code):
    return code in MANUAL or code in _sr or (code.startswith(UNKNOWN_MARK) and _known(code[1:]))


def transit_for(iso3, family, group=None, other=None, role=None):
    """The TRANSIT row of a country for a cargo, or None: the row of the group itself first ("soymeal"), then of its
    family ("fert"), then the "default" row. A row (code, source id, url, note[, extra]) may carry in `extra` the
    partners it holds for ("to": the page names those buyers only; another partner gets no row), the partners that load at the country's own port
    ("not": they get no row), the direction it holds for ("only": "load", what the country sells; what it buys gets no row when `role` says so), other ports that are an
    open choice for some partners ("alt": {code: partners}) and the month its page was read when it is not PORTS_READ ("read"). The key the row was found under is added at the end
    of the returned tuple: (code, source id, url, note, extra, key)."""
    rows = TRANSIT.get(iso3) or {}
    key = group if group in rows else family if family in rows else "default" if "default" in rows else None
    if key is None:
        return None
    row = rows[key]
    if row is None:  # the country loads this cargo off its own coast: its own gateway rows answer
        return None
    extra = row[4] if len(row) > 4 else {}
    if other is not None and (extra.get("to") is not None and other not in extra["to"] or other in extra.get("not", ())):
        return None
    if role is not None and extra.get("only", role) != role:
        return None
    return tuple(row[:4]) + (extra, key)


def segment(group):
    return SEGMENT.get(group, "any")


# Groups that a row of their segment does not cover: raw sugar is not shipped from a wheat terminal, so a "grain"
# row (a page that names grain) is no sugar gateway; only a row that names "sugar" is.
# The same holds for the fertilisers that are not dry fertiliser on a fertiliser berth: a page that names fertilisers (a
# fertiliser jetty, bagged and bulk product) says nothing of a refrigerated ammonia terminal, of a liquid terminal for UAN
# or phosphoric acid, or of a sulphur berth. Only a row that names the group counts as "page names the cargo"; otherwise the
# engine's own fall-backs give the general port of the country (no port is attached to these cargoes on the atlas's authority).
# Coke (A-010) is the same: a page that names a coal terminal says nothing of coke.
OWN_FAMILY = {"sugar", "ammonia", "uan", "phosphoric-acid", "sulphur", "coke"}
# The fertiliser groups of OWN_FAMILY keep the legacy entry of the "fert" segment ahead of the general-cargo rows: it is the port the same
# exporter's other fertilisers load at (Jubail for Saudi DAP, MAP and urea), published as "port used before, no page read", not a port
# attached to the cargo. Without it ammonia and sulphur of Saudi Arabia fell on Jeddah, on the Red Sea, the general port of the country.
# Sugar and coke do not: the legacy entry of their segment is a grain or a coal port.
# Only for the role "load": see candidates().
LEGACY_OWN_FAMILY = {"ammonia", "uan", "phosphoric-acid", "sulphur"}

# Basis of a gateway, published next to the port by the lane builder. The loader tries them in this order.
BASIS_PAGE = "page names the cargo"
BASIS_OTHER = "page names the cargo in the other direction"
# A row marked "plant" (eighth element): the page names the plant or works that the port serves (a steel works, its own port), not
# the cargo of the berth. The port is still the one the page gives, for the family and in both directions (the page gives no
# direction), but the lane page does not print "page names the cargo" for it.
BASIS_PLANT = "page names the plant, not the cargo"
BASIS_GENERAL = "general port of the country"
BASIS_LEGACY = "port used before, no page read"
BASIS_NEAREST = "nearest seaport"
BASES = (BASIS_PAGE, BASIS_OTHER, BASIS_PLANT, BASIS_GENERAL, BASIS_LEGACY, BASIS_NEAREST)  # strongest first
# The last two name no page: the end is published as "port not known" (public_code), and these are the bases the lane and pairs files carry.
BASIS_UNKNOWN = "port not known"
UNSOURCED = (BASIS_LEGACY, BASIS_NEAREST)
PUBLIC_BASES = (BASIS_PAGE, BASIS_OTHER, BASIS_PLANT, BASIS_GENERAL, BASIS_UNKNOWN)

# Segments that may fall back on the country's general-cargo ("box") row: food, fertiliser, metals, general cargo.
GENERAL_SEGMENTS = {"grain", "vegoil", "fert", "box"}
# Groups of the "box" segment (minor metals and chemicals, package L1) whose box rows name containers or general cargo, not
# the product: such a row is a general port of the country for them, not a page that names the cargo (review GL1.6). A
# row that names the group itself keeps "page names the cargo".
BOX_GENERAL = frozenset({"lead-metal", "zinc-metal", "tin-metal", "tin-ore", "cobalt", "lithium", "rare-earths",
                         "ferrous-scrap", "pig-iron", "dri", "ferro-chromium", "ferro-manganese", "silico-manganese", "ferro-silicon"})
# The sunflower and rapeseed oils take the "vegoil" rows written for palm and soybean oil (their family), and no page read names either oil
# at those ports: the port stays, its basis reads "general port of the country" (review GNC2.7). Unlike BOX_GENERAL these groups are not
# under the wrong-coast check of build_lanes.py, which is for general cargo that has no port of its own.
GENERAL_BASIS = BOX_GENERAL | {"sunflower-oil", "rapeseed-oil"}

# Oil, gas and ore terminals that the audit found carrying other cargo (plan 2.4, test G01; C-020 for Tubarao and
# Saldanha Bay): the legacy table and the nearest-port search may give them only for the cargo they serve. Corpus Christi also loads
# sorghum: a page names it (gateways/us_districts.py).
_OIL_GAS = {"crude", "products", "lpg", "lng"}
TERMINALS = {
    "SARTA": _OIL_GAS, "IQBOT": _OIL_GAS, "NGBON": _OIL_GAS, "DZAZW": _OIL_GAS, "TRCEY": _OIL_GAS,
    "IDBPN": _OIL_GAS, "USCRP": _OIL_GAS | {"sorghum"}, "AUPHE": {"iron-ore"}, "BRTUB": {"iron-ore"}, "ZASDB": {"iron-ore"},
}


def _serves(code, group):
    allowed = TERMINALS.get(code)
    return allowed is None or group in allowed or segment(group) in allowed


def _fams(group):
    return (group,) if group in OWN_FAMILY else (group, segment(group))


def _rows(iso3, group, role=None):
    """Rows of the country for the group, in the order of the tables. A row that names the group itself
    ("copper-ore") comes before a row that only names its segment ("ore"), so it is the principal one."""
    rows = [r for r in G.get(iso3, ()) if _known(r.code) and (role is None or r.role in (role, "both"))]
    out = []
    for fam in _fams(group):
        out += [r for r in rows if fam in r.families and r not in out]
    return out


def _box_rows(iso3, role=None):
    return [r for r in G.get(iso3, ()) if _known(r.code) and "box" in r.families and (role is None or r.role in (role, "both"))]


def _main_rows(iso3):
    """The rows of the family "general": a page calls the port the main or the only port of its country, and names no cargo (gateways/port_pages.py)."""
    return [r for r in G.get(iso3, ()) if _known(r.code) and "general" in r.families]


def candidates(iso3, group, role=None):
    """Candidate gateways of one end, principal first, as [(code, zone, basis)].

    A cargo family is on a row only when the cited page names the cargo, and when no row matches the loader never
    invents a port. In order: (1) the rows of the family in the role, then in the other role (a page that names
    the cargo names a port for it, whatever the direction, with its own basis; not for oil and gas terminals); (2) the legacy table's
    own entry for the family, then for food, fertiliser, metals and general cargo the country's general-cargo row, or the port that
    a page calls the main one of the country; (3) the rest of the legacy chain (its "any" entry); (4) the nearest real seaport of the country. The legacy
    table never answers with an oil, gas or ore terminal of another cargo (TERMINALS). Each candidate carries its
    basis (BASES)."""
    key = ("cand", iso3, group, role)
    if key in _caches:
        return _caches[key]
    out, seen = [], set()

    def add(rows, basis):
        for r in rows:
            if r.code not in seen:
                out.append((r.code, r.zone, r.basis or basis))  # a row that names a plant keeps that basis in either direction
                seen.add(r.code)

    add(_rows(iso3, group, role), BASIS_PAGE)
    if not out and role and segment(group) not in ENERGY_SEGMENTS:
        # Not for oil and gas: an import terminal (a refinery's crude jetty, an LNG regasification plant) is no
        # export terminal, and the reverse. Nor for a row whose page gives the terminal to one direction.
        add([r for r in _rows(iso3, group) if not r.one_way], BASIS_OTHER)
    if group in GENERAL_BASIS:
        # same ports, in the same order; only the basis of the rows that do not name the group itself changes
        out = [(c, z, b if any(r.code == c and group in r.families for r in _rows(iso3, group)) else BASIS_GENERAL)
               for c, z, b in out]
    if not out and (group not in OWN_FAMILY or (group in LEGACY_OWN_FAMILY and role != "discharge")):
        # The legacy entry of the family itself (Dumai for Indonesian palm oil, Jubail for Saudi fertiliser,
        # Rosario for Argentine soy oil) is the port used before for that cargo: it comes before a general port.
        # The four fertilisers of LEGACY_OWN_FAMILY keep it for the exporter's own port only (the reason of FNCA's A1): the legacy port of
        # a country is its export port (Vancouver for Canadian potash), not where it takes ammonia or phosphoric acid in (FNCF, review GV6A.5).
        code = (LEGACY_P.get(iso3) or {}).get(segment(group))
        if code and _known(code) and _serves(code, group):
            # a page may call that same port the general port of the country: then it is named, with that basis
            paged = segment(group) in GENERAL_SEGMENTS and any(r.code == code for r in _box_rows(iso3, role) or _box_rows(iso3) or _main_rows(iso3))
            out.append((code, zone_of(code), BASIS_GENERAL if paged else BASIS_LEGACY))
    if not out and segment(group) in GENERAL_SEGMENTS:
        add(_box_rows(iso3, role) or _box_rows(iso3) or _main_rows(iso3), BASIS_GENERAL)
    if not out:
        code = _legacy_port(iso3, group)
        if code:
            out.append((code, zone_of(code), BASIS_LEGACY))
    if not out:
        code = nearest_port(iso3)
        if code:
            out.append((code, zone_of(code), BASIS_NEAREST))
    _caches[key] = out
    return out


def _own_row(iso3, group, role, code, partner=None):
    """The row of a port that is no candidate of the country for every partner, or None: the port that the customs districts of the United States give
    (DISTRICTS for an export; arrival_rows() for an import, where the statistic names the port for the cargo of one seller, `partner`, and for no other), or the port
    that a coast rule names for some partners with its page (RULE_ROWS)."""
    if iso3 == "USA" and role == "load":
        hit = next((r for (g, _), r in DISTRICTS.items() if g == group and r.code == code), None)
    elif iso3 == "USA" and role == "discharge" and code in dict(measured_arrivals(partner, iso3, group) or ()):
        hit = arrival_rows().get((group, code))
    else:
        hit = None
    if hit:
        return hit
    return next((r for r in RULE_ROWS.get(iso3, ()) if r.code == code and r.role in (role, "both") and set(_fams(group)) & r.families), None)


def basis_of(iso3, group, role, code, partner=None):
    """Basis of a gateway code at one end of a pair (one of BASES), for the lane builder to publish next to the port.
    A port chosen by a coast rule that is not among the candidates is a legacy choice of the rule (RUS_PORTS). `partner`: the other end of the pair, which a port of
    arrival of the United States needs (_own_row())."""
    row = _own_row(iso3, group, role, code, partner)
    if row:
        return row.basis or BASIS_PAGE
    for c, _, basis in candidates(iso3, group, role):
        if c == code:
            return basis
    if group in GENERAL_BASIS and not any(r.code == code and group in r.families for r in _rows(iso3, group)):
        return BASIS_GENERAL if any(r.code == code for r in _rows(iso3, group) + _box_rows(iso3)) else BASIS_LEGACY
    for rows, basis in ((_rows(iso3, group, role), BASIS_PAGE), (_rows(iso3, group), BASIS_OTHER)):
        row = next((r for r in rows if r.code == code), None)
        if row:
            return row.basis or basis
    if any(r.code == code for r in _box_rows(iso3) + _main_rows(iso3)):
        return BASIS_GENERAL
    return BASIS_LEGACY


def public_code(code, basis):
    """The code an end is published under: the port's own when a page names it, the mark and the code of the point when none does (UNSOURCED)."""
    return UNKNOWN_MARK + code if basis in UNSOURCED else code


def is_unknown(code):
    return code.startswith(UNKNOWN_MARK)


def source_of(iso3, group, role, code, partner=None):
    """(source id, url) of the gateway row behind basis_of() for this end, or (None, None) when the basis is the
    port used before or the nearest seaport (no page read for that cargo)."""
    r = row_of(iso3, group, role, code, partner)
    return (r.src, r.url) if r else (None, None)


def read_of(iso3, group, role, code, partner=None):
    """The month the page behind basis_of() was read when it is not PORTS_READ, else None."""
    r = row_of(iso3, group, role, code, partner)
    return r.read if r and r.read != PORTS_READ else None


def row_of(iso3, group, role, code, partner=None):
    """The gateway row behind basis_of() for this end, or None when no page was read for it."""
    row = _own_row(iso3, group, role, code, partner)
    if row:
        return row
    basis = basis_of(iso3, group, role, code)
    if basis == BASIS_PAGE:
        rows = _rows(iso3, group, role)
    elif basis == BASIS_PLANT:
        rows = _rows(iso3, group, role) + _rows(iso3, group)
    elif basis == BASIS_OTHER:
        rows = _rows(iso3, group)
    elif basis == BASIS_GENERAL:
        rows = _box_rows(iso3, role) + _box_rows(iso3) + _main_rows(iso3)
        if group in GENERAL_BASIS:  # a row of the family (palm oil's port for the sunflower oil) is still the page behind the port
            rows = rows + _rows(iso3, group, role) + _rows(iso3, group)
    else:
        return None
    return next((r for r in rows if r.code == code), None)


def gateway(iso3, group, role=None):
    """Principal port code of a country for a commodity group, or None (landlocked, or no seaport).

    Same signature as before, plus an optional `role` ("load" or "discharge"). The order of candidates() applies:
    a sourced row of the family, the legacy entry of the family or the general-cargo row, the rest of the legacy
    table (never an oil, gas or ore terminal of another cargo), the nearest seaport. basis_of() says which."""
    cands = candidates(iso3, group, role)
    return cands[0][0] if cands else None


def _legacy_port(iso3, group):
    """The legacy chain of _legacy() (segment, fall-backs, "any"), skipping the terminals of another cargo."""
    seg = SEGMENT.get(group, "any")
    table = LEGACY_P.get(iso3)
    if not table:
        return None
    for key in [seg] + _FALLBACK.get(seg, []) + ["ore" if seg in ("bauxite", "alumina", "manganese", "nickel") else "any", "any"]:
        code = table.get(key)
        if code and _known(code) and _serves(code, group):
            return code
    return None


def _fallback(iso3, group, role=None):
    """The principal gateway of candidates() when it is not the nearest seaport (step 4), else None."""
    cands = [c for c in candidates(iso3, group, role) if c[2] != BASIS_NEAREST]
    return cands[0][0] if cands else None


def _all_rows():
    """Every gateway row: the countries' own (G), then those of the customs districts and of the coast rules."""
    return [r for rows in (*G.values(), DISTRICTS.values(), *RULE_ROWS.values(), arrival_rows().values()) for r in rows]


def zone_of(code):
    """Freight zone of a port code, from the first row that names it, or None."""
    z = _caches.get("zone")
    if z is None:
        z = {}
        for r in _all_rows():
            if r.zone and r.code not in z:
                z[r.code] = r.zone
        _caches["zone"] = z
    return z.get(code)


def port_meta(code):
    """{zone, s, url} of a port from the first row that names it (what the lane file's `ports` table publishes)."""
    for r in _all_rows():
        if r.code == code:
            return {"zone": r.zone, "s": r.src, "url": r.url}
    mn = MANUAL_SRC.get(code)
    return dict(mn) if mn else {"zone": None, "s": None, "url": None}


MANUAL_SRC = {}  # code -> {zone, s, url} of a manual port that is in no gateway row (set by the data modules)


def zones():
    """[{id, name, ports}] for data/freight/zones.json. A zone with no gateway row is left out."""
    out = []
    for zid, name in ZONES.items():
        codes = []
        for r in _all_rows():
            if r.zone == zid and r.code not in codes:
                codes.append(r.code)
        if codes:
            out.append({"id": zid, "name": name, "ports": codes})
    return out


# ------------------------------------------------------------------ geography used by the rules
_ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))


def _load_json(*parts):
    with open(os.path.join(_ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


def _load_countries():
    c = _caches.get("countries")
    if c is None:
        idx = {x["c"]: x for x in _load_json("data", "countries", "index.json")}
        coastal, extra = set(), {}
        if os.path.exists(os.path.join(_ROOT, "pipeline", "cache", "adjacency.json")):
            coastal = set(_load_json("pipeline", "cache", "adjacency.json").get("coastal", []))
        if os.path.exists(os.path.join(_ROOT, "pipeline", "geo", "places_extra.json")):
            extra = {x["c"]: x for x in _load_json("pipeline", "geo", "places_extra.json")}
        c = _caches["countries"] = (idx, coastal, extra)
    return c


def _km(lon1, lat1, lon2, lat2):
    import math
    p = math.pi / 180
    return CN.EARTH_RADIUS_KM * math.hypot((lon2 - lon1) * p * math.cos((lat1 + lat2) * p / 2), (lat2 - lat1) * p)


# A searoute "port" is a real seaport when it lies within this distance of the base map's coastline or of the sea
# network (estuary ports such as Hamburg or Kalama are far from the generalised coastline but on the network).
# The searoute list also holds inland towns (Shelton, Nebraska; Bhusawal; Kiev; Giessen; Riyadh), 300 to 1,200 km
# from both, and a few river ports (Sapele, Modena) about 60 to 100 km away.
SEAPORT_KM = 20


def _sea_points():
    pts = _caches.get("seapts")
    if pts is None:
        import numpy as np
        topo = _load_json("data", "geo", "countries.topo.json")
        tr = topo["transform"]
        users = {}
        for g in topo["objects"]["countries"]["geometries"]:
            a = g.get("arcs", [])
            flat = [x for ring in a for x in ring] if g["type"] == "Polygon" else [x for poly in a for ring in poly for x in ring]
            for x in flat:
                users.setdefault(x if x >= 0 else ~x, set()).add(g["properties"]["c"])
        xy = []
        for i, arc in enumerate(topo["arcs"]):
            if len(users.get(i, ())) != 1:  # an arc shared by two countries is a land border, not a coast
                continue
            x = y = 0
            line = []
            for dx, dy in arc:
                x, y = x + dx, y + dy
                line.append((x * tr["scale"][0] + tr["translate"][0], y * tr["scale"][1] + tr["translate"][1]))
            for (x1, y1), (x2, y2) in zip(line, line[1:]):
                n = max(1, int(max(abs(x2 - x1), abs(y2 - y1)) / 0.05))
                xy += [(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n) for k in range(n)]
        with open(os.path.join(os.path.dirname(_SR), "marnet_searoute.geojson"), encoding="utf-8") as f:
            for feat in json.load(f)["features"]:
                g = feat["geometry"]
                for line in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]):
                    xy += [tuple(p[:2]) for p in line]
        pts = _caches["seapts"] = np.array(xy)
    return pts


def sea_km(code):
    """Distance in km from a port to the nearest point of the coastline or of the sea network."""
    import math
    pts = _sea_points()
    x, y = port(code)["at"]
    dx = (pts[:, 0] - x) * math.cos(math.radians(y)) * 111.2
    dy = (pts[:, 1] - y) * 111.2
    return float((dx * dx + dy * dy).min() ** 0.5)


def is_seaport(code):
    key = ("sea", code)
    if key not in _caches:
        _caches[key] = _known(code) and sea_km(code) <= SEAPORT_KM
    return _caches[key]


def nearest_port(iso3):
    """Last-resort gateway: the real seaport of the country closest to its label point, never an inland place of
    the searoute list nor an oil, gas or ore terminal of TERMINALS (None for a landlocked country)."""
    idx, coastal, extra = _load_countries()
    if iso3 in extra and extra[iso3].get("port") and _known(extra[iso3]["port"]):
        return extra[iso3]["port"]
    meta = idx.get(iso3)
    if not meta or iso3 not in coastal or not meta.get("a2"):
        return None
    near = sorted((_km(meta["at"][0], meta["at"][1], x, y), code) for code, (_, (x, y)) in _sr.items()
                  if code[:2] == meta["a2"] and code not in TERMINALS)
    return next((code for _, code in near if is_seaport(code)), None)


# countries whose own coast decides nothing: a2 prefixes of the Pacific coast of the Americas
_PACIFIC_A2 = {"PE", "CL", "EC", "SV"}


def ocean_of(code):
    """"pacific" for the Indo-Pacific side (east of 20 E except the Mediterranean, Black Sea and Baltic, plus the
    Pacific coast of the Americas) or "atlantic" for the rest. Zone first, geometry second; same test as
    routing.indo_pacific for the east. A port that is not known (UNKNOWN_MARK) is on the ocean of the point that
    stands for it: build_freight.py plans a generated route from the ports of its pair as the files name them."""
    if is_unknown(code):
        return ocean_of(code[1:])
    z = zone_of(code)
    if z in ZONE_OCEAN:
        return ZONE_OCEAN[z]
    if not _known(code):
        return None
    c = MANUAL[code] if code in MANUAL else None
    lon, lat = (c[2], c[3]) if c else (_sr[code][1][0], _sr[code][1][1])
    if 20 < lon <= 180 and not (lat > 30 and lon < 45):
        return "pacific"
    if code[:2] in _PACIFIC_A2 or (lon < -100 and lat > 14):
        return "pacific"
    return "atlantic"


def two_seaboards(iso3):
    """Whether a coast rule puts the port of the country on the ocean of the other end (Canada, Mexico, Colombia, the isthmus of Central America)."""
    return any(r.get("two_ocean") and r["country"] == iso3 for r in COAST_RULES)


def names_ports(rule_id):
    """Whether a coast rule gives the ports of its country by partner, and not by the ocean of the other end: such a port is the country's own for every coast of the United States."""
    return any(r["id"] == rule_id and r["kind"] != "ocean" for r in COAST_RULES)


def _cands(iso3, group, role):
    """Candidate gateways of one end, principal first, as [(code, zone)]: candidates() without the basis."""
    return [(c, z) for c, z, _ in candidates(iso3, group, role)]


def _zone_fallback(iso3, group, role, zones):
    """A port in the zones a coast rule asks for when no candidate of the family is there: the country's
    general-cargo row in those zones (food, fertiliser, metals, general cargo), else its legacy port when that port
    lies on the same ocean. None when there is neither."""
    if segment(group) in GENERAL_SEGMENTS:
        for r in _box_rows(iso3, role) + _box_rows(iso3):
            if r.zone in zones:
                return (r.code, r.zone)
    code = _legacy_port(iso3, group)
    if code and (zone_of(code) in zones or (zone_of(code) is None and ocean_of(code) in {ZONE_OCEAN.get(z) for z in zones})):
        return (code, zone_of(code))
    return None


def _in_zone(iso3, group, role, cands, zones):
    hit = [c for c in cands if c[1] in zones]
    if hit:
        return hit[0]
    return _zone_fallback(iso3, group, role, zones)


def _side_sets(rule, other):
    for side, members in rule["sides"].items():
        if other in members:
            return side
    return rule.get("default_side")


def _apply_rule(rule, iso3, group, role, other, other_port, other_is_two_ocean):
    """The code(s) a coast rule prefers for this end, or None when the rule has nothing to say."""
    kind = rule["kind"]
    if kind == "sides":                       # one port per group and side of the other end
        open_sides = rule.get("open", {}).get((group, other))
        if open_sides:                        # the side cannot be told from the customs data: several options
            codes = [rule["ports"][group][s] for s in open_sides if rule["ports"].get(group, {}).get(s)]
            return ("ports", codes) if codes else None
        side = rule.get("special", {}).get((group, other)) or _side_sets(rule, other)
        code = rule["ports"].get(group, {}).get(side)
        return ("port", code) if code else None
    if kind == "origin":                      # a named port when the other end is in a set
        if other in rule["when_other_in"]:
            return ("port", rule["port"])
        return None
    if kind == "basin":                       # zone chosen from the basin of the other end (country sets), or the ports a basin names
        for basin, members in rule["basins"].items():
            if other in members:
                named = rule.get("ports", {}).get(basin)
                if named:                     # principal port first; the others are options of the pair
                    return ("ports", named)
                return ("zone", rule["zones"][basin])
        return None
    if kind == "ocean":                       # zone chosen from the ocean of the other end's principal port
        if other_is_two_ocean:
            return ("zone", rule["zones"]["atlantic"])
        if not other_port:
            return None
        side = ocean_of(other_port)
        return ("zone", rule["zones"][side]) if side in rule["zones"] else None
    raise ValueError("unknown coast rule kind " + kind)


def _also(rule, other, other_port, other_is_two_ocean):
    """The ports of a rule that are options of this end although they lie on the other ocean than its main port and the other end (_same_side() would leave them out): `also`, by basin
    (kind "basin") or by ocean of the other end's port (kind "ocean"). For a cargo that a page puts at the ports of both coasts without its origin or its destination, or a partner whose
    ships come by Suez and meet the Atlantic coast first."""
    also = rule.get("also")
    if not also:
        return []
    if rule["kind"] == "ocean":
        key = "atlantic" if other_is_two_ocean else ocean_of(other_port) if other_port else None
    else:
        key = next((basin for basin, members in rule["basins"].items() if other in members), None)
    return [(c, zone_of(c)) for c in also.get(key, ())]


def _rules_for(iso3, group, role):
    seg = segment(group)
    for rule in COAST_RULES:
        if rule["country"] != iso3 or rule.get("role", "both") not in (role, "both"):
            continue
        if rule.get("groups") and group not in rule["groups"]:
            continue
        if rule.get("segments") and seg not in rule["segments"]:
            continue
        yield rule


MAX_OPTIONS = 3  # per end

# The customs districts of the United States, by cargo and partner. "load": those that its exports left through (Census Bureau, for coal the EIA; built by
# build_port_split.py). "discharge": those that its imports landed in (Census Bureau; built by build_port_arrivals.py). The port of a pair is a port of the district
# with the largest share, and of the two largest when none has half: for an export the port that DISTRICTS gives the district, for an import the customs port of the
# district that received the most, which the file itself names.
US_SPLIT = {"load": (("data", "freight", "port-split", "usa-load.json"), "to"), "discharge": (("data", "freight", "port-split", "usa-discharge.json"), "from")}
US_MIN = 0.5


def _us_file(side):
    """The file of the customs districts of a side, or an empty one."""
    doc = _caches.get(("us_split", side))
    if doc is None:
        path = US_SPLIT[side][0]
        doc = _caches[("us_split", side)] = _load_json(*path) if os.path.exists(os.path.join(_ROOT, *path)) else {"groups": {}, "places": {}}
    return doc


def _us_split(side, group):
    """The group of the file of the customs districts of a side, or an empty record."""
    return _us_file(side)["groups"].get(group) or {}


def coast_shares(o, d, group):
    """{coast: share of the recorded tonnage} of a pair of the United States by the coast of its customs districts: "pacific" and "atlantic" (with the Gulf, the Great Lakes
    and the Caribbean). Empty for a pair that the file does not have."""
    side, partner = ("load", d) if o == "USA" else ("discharge", o)
    entry = _us_split(side, group)
    total = sum(v for _, v in entry.get(US_SPLIT[side][1], {}).get(partner) or ())
    west = entry["pacific"][partner] / total if total else 0
    return {c: share for c, share in (("atlantic", 1 - west), ("pacific", west)) if total and share > 0}


def main_districts(rows):
    """[(district key, share)] of the rows [[key, value], ...] of a partner (the largest first, "*" the rest): one entry when a district has half the
    tonnage or more, else the two largest."""
    total = sum(v for _, v in rows)
    named = [(k, v / total) for k, v in rows if k != "*"] if total else []
    return named[:1] if named and named[0][1] >= US_MIN else named[:2]


def measured_districts(partner, group, side="load"):
    """main_districts() of the United States' exports of a group to a country (side "load"), or of its imports from one ("discharge"). Empty when the file does
    not have the country."""
    return main_districts(_us_split(side, group).get(US_SPLIT[side][1], {}).get(partner) or [])


def measured_loads(o, d, group):
    """[(port code, share)] of the loading ports of a United States export whose customs districts are known (measured_districts), a port that two
    districts share having both shares. None for any other pair, for a destination the file does not have, and when DISTRICTS has no port for a district
    that is needed: the ordinary rules then choose."""
    if o != "USA":
        return None
    out = {}
    for k, share in measured_districts(d, group):
        row = DISTRICTS.get((group, k))
        if row is None or not _known(row.code):
            return None
        out[row.code] = out.get(row.code, 0) + share
    return list(out.items()) or None


def arrival_port(customs, group):
    """(port code, zone) of the point that stands for a customs port of the United States: the one that ARRIVAL_PORTS gives it for this cargo alone, else the one for every cargo.
    (None, None) when the table has neither."""
    return ARRIVAL_PORTS.get((customs, group)) or ARRIVAL_PORTS.get(customs) or (None, None)


def measured_arrivals(o, d, group):
    """[(port code, share)] of the ports where a United States import lands: in each district of measured_districts(), the customs port that received the most from
    that seller, at the point that stands for it (arrival_port()). None for any other pair, for a seller the file does not have, and when the table lacks a port."""
    if d != "USA":
        return None
    ports, out = _us_split("discharge", group).get("port", {}).get(o) or {}, {}
    for k, share in measured_districts(o, group, "discharge"):
        code = arrival_port((ports.get(k) or [None])[0], group)[0]
        if code is None or not _known(code):
            return None
        out[code] = out.get(code, 0) + share
    return list(out.items()) or None


def arrival_rows():
    """{(group, port code): Gw} of the ports where the United States' imports land in the file: the statistic names the port for the cargo, so its page is the
    source of the port."""
    rows = _caches.get("arrivals")
    if rows is None:
        rows = _caches["arrivals"] = {}
        if ARRIVAL_PORTS:
            from gateways import us_arrivals as UA  # noqa: E402  (the page of the file stands with the table of the ports)
            for group, g in sorted(_us_file("discharge")["groups"].items()):
                for ports in g["port"].values():
                    for customs, _ in ports.values():
                        code, zone = arrival_port(customs, group)
                        if code:
                            rows.setdefault((group, code), Gw(code, zone, frozenset([group]), "discharge", g["inputs"][0], UA.PAGE,
                                                              f"Census Bureau, imports of {g['y']} by customs port of unlading", None, g["read"]))
    return rows


def measured_source(group, side="load"):
    """The statistic behind measured_loads() or measured_arrivals(): its source id, its year and the month it was read."""
    g = _us_split(side, group)
    return {"s": g["inputs"][0], "y": g["y"], "read": g["read"]}


def assign(o, d, group, us=None, arrivals=True):
    """Load and discharge gateways of an exporter-importer pair for a group. `us`: the ports of the United States that a measured pair takes in place of those of its
    districts, with no share (build_lanes.coast_parts(), for the part of its tonnage on the coast where it has no port of its own). `arrivals` False: the usual port of the cargo,
    whatever the districts of arrival say (a lane kept for its history: the statistic is of one year, in which most of these trades had all but stopped).

    Returns Assignment(main, options, basis, rule):
      basis "measured" the United States' end of the pair comes from its customs districts (measured_loads for an export, measured_arrivals for an import):
                       `w` of an option is the share of the pair's tonnage that left or landed in the district of its port of the United States
      basis "single"   one gateway at each end
      basis "rule"     a coast rule (COAST_RULES) chose the gateway of one end or both; one option
      basis "open"     an end has several gateways and nothing decides between them: `options` lists them, the
                       main one is the principal gateway (first row of the family), never the shortest route
      basis "unrouted" an end has no gateway at all (landlocked, or no port in searoute): main has a None end
    Options vary one end at a time around the main option (at most MAX_OPTIONS gateways per end); `w` is None
    unless the basis is "measured"."""
    cands = {"load": _cands(o, group, "load"), "discharge": _cands(d, group, "discharge")}
    iso = {"load": o, "discharge": d}
    chosen, used, paired = {}, None, None
    either = {"load": (), "discharge": ()}  # the ports of an end that are options whatever their ocean (_also())
    share = {}  # port of the United States -> share of the tonnage, of a measured pair
    measured = None  # the side that the customs districts give, or None (a pair never has the United States at both ends)
    for side, found in (("load", measured_loads(o, d, group)), ("discharge", measured_arrivals(o, d, group) if arrivals else None)):
        if found:
            found = [(c, None) for c in us] if us else found
            measured, share, chosen[side] = side, dict(found), [(c, zone_of(c)) for c, _ in found]
    part = lambda ld, dd: share.get(dd if measured == "discharge" else ld)  # noqa: E731  # the measured share of an option, or None
    # Rules that read the other end's country run first; rules that read the ocean of the other end's port run
    # second, on the port the first pass chose for it.
    for ocean_pass in (False, True):
        for role, orole in (("load", "discharge"), ("discharge", "load")):
            if role in chosen or paired:
                continue
            ocands = chosen.get(orole, cands[orole])
            for rule in _rules_for(iso[role], group, role):
                if (rule["kind"] == "ocean") != ocean_pass:
                    continue
                two = bool(rule.get("two_ocean")) and two_seaboards(iso[orole]) and orole not in chosen  # a port that another rule has chosen has its ocean
                sides = {ocean_of(c[0]) for c in ocands[:MAX_OPTIONS]} - {None}
                if ocean_pass and not two and (orole not in chosen or measured == orole) and len(sides) > 1:
                    # The other end is open on two oceans (or has two customs districts, one on each): each of its options
                    # gets this end's gateway on its ocean, so that no option pairs a Pacific port with a gateway chosen for the Atlantic.
                    pairs = []
                    for oc in ocands[:MAX_OPTIONS]:
                        side = ocean_of(oc[0])
                        mine = _in_zone(iso[role], group, role, cands[role], rule["zones"][side]) if side in rule["zones"] else None
                        mine = mine or (cands[role][0] if cands[role] else None)
                        for c in ([mine] if mine else []) + _also(rule, iso[orole], oc[0], two):
                            pairs.append((c, oc) if role == "load" else (oc, c))
                    if pairs:
                        paired, used = pairs, rule.get("id")
                        break
                    continue
                pick = _apply_rule(rule, iso[role], group, role, iso[orole], ocands[0][0] if ocands else None, two)
                if not pick:
                    continue
                if pick[0] == "port":
                    chosen[role] = [(pick[1], zone_of(pick[1]))]
                elif pick[0] == "ports":
                    chosen[role] = [(c, zone_of(c)) for c in pick[1]]
                else:
                    hit = _in_zone(iso[role], group, role, cands[role], pick[1])
                    if not hit:
                        continue
                    chosen[role] = [hit]
                either[role] = [c for c in _also(rule, iso[orole], ocands[0][0] if ocands else None, two) if c not in chosen[role]]
                chosen[role] = chosen[role] + either[role]
                used = rule.get("id")
                break
    if paired:
        opts = []
        for ld, dd in paired:
            op = Option(ld[0], dd[0], part(ld[0], dd[0]))
            if op not in opts:
                opts.append(op)
        return Assignment(opts[0], opts, "measured" if measured else "open" if len(opts) > 1 else "rule", used)
    cl = chosen.get("load", cands["load"])
    cd = chosen.get("discharge", cands["discharge"])
    if not cl or not cd:  # a landlocked country gets its transit port in build_lanes.py; the measured ports are kept with their shares, and the options that a rule gives whatever the ocean
        ends = lambda side, found: [c for c, _ in found[:MAX_OPTIONS]] if measured == side else [found[0][0], *(c for c, _ in either[side])] if found else [None]  # noqa: E731
        opts = [Option(ld, dd, part(ld, dd)) for ld in ends("load", cl) for dd in ends("discharge", cd)]
        return Assignment(opts[0], opts, "unrouted", used)
    main = Option(cl[0][0], cd[0][0], part(cl[0][0], cd[0][0]))
    opts = [main]
    for c in cl[1:MAX_OPTIONS]:
        if measured == "load" or c in either["load"] or _same_side(c[0], main.load, main.discharge):  # a measured share is listed whatever the coast
            opts.append(Option(c[0], cd[0][0], share.get(c[0]) if measured == "load" else None))
    for c in cd[1:MAX_OPTIONS]:
        if measured == "discharge" or c in either["discharge"] or _same_side(c[0], main.discharge, main.load):
            opts.append(Option(cl[0][0], c[0], share.get(c[0]) if measured == "discharge" else None))
    basis = "measured" if measured else "rule" if used and len(opts) == 1 else ("open" if len(opts) > 1 else "single")
    return Assignment(main, opts, basis, used)


# Countries whose ports lie on two oceans and are next to each other by sea: the manganese ore of South Africa leaves from Port Elizabeth and from Saldanha Bay, on the two sides of the Cape
ONE_COAST = frozenset({"ZA", "ZAF"})


def _same_side(alt, own, other):
    """An option of one end on the other ocean than its main gateway is listed only when the other end of the pair
    lies on that ocean too (Kalama for Japan, not for Germany or Brazil), or when no canal and no continent lies between the two (ONE_COAST)."""
    side = ocean_of(alt)
    if side is None or side == ocean_of(own) or port(alt)["c"] in ONE_COAST:
        return True
    if _west_indian(other):
        # East and Southern Africa, the Red Sea and the Gulf are nearer the Atlantic side through Suez or round
        # the Cape (US Gulf to Durban 8,100 nm, Kalama to Durban 11,300 nm)
        return False
    return side == ocean_of(other)


def _west_indian(code):
    if not _known(code):
        return False
    lon, lat = port(code)["at"]
    return 20 < lon < 60 and -40 < lat < 31

load_modules()
