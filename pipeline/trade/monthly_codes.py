"""
The crosswalk and the units of the monthly customs statistics: the one place that says which codes are asked for each group, in what unit
the answer comes, and what each reporter's and each partner's code means. No network, no figure about trade is typed here.

Reporter read: Eurostat's Comext (dataset DS-045409, imports of the European Union and of its member states, by country of origin).

  * GROUPS["eurostat"] and scope(): the groups read, which are the output of a rule on the lane files (a minimum number of main lanes into a
    member state of the Union from outside it, and codes that can be written down), not a list.
  * CODES["eurostat"][group]: the codes asked for, taken from hs_map.HS (the codes of the yearly CEPII BACI groups), unless OVERRIDES names
    others. A code of 1992 that the nomenclature split later, or that the dataset answers with no value in the base year of the lane file, is
    asked for as the four-digit heading, where the heading holds no code outside the group: the group's entry in OVERRIDES says so, and why.
    The dataset answers for the nomenclature in force.
  * EXCEPTIONS: the groups and the pairs that lie outside the band of the comparison with the yearly flows and carry a named reason.
  * UNIT["eurostat"]: the indicator asked for (net mass in units of 100 kg) and the factor to thousand tonnes.
  * EU27 and COMEXT_REPORTER: the member states, and the code each has as a reporter in Comext (the two letters of ISO 3166, GR for
    Greece: Eurostat's own EL does not occur in the dataset).
  * classify_partner(code): what a Comext partner code is: a country or place the atlas names (its ISO3 code), an aggregate, a code
    that is dropped on purpose with its reason (DROPPED), or one that nothing names ("unknown": the reader lists it with its tonnage and
    keeps nothing of it, so that no partner is lost without a trace).

The atlas's country list (data/countries/index.json, field a2) names most codes by itself: it gives NA to NAM (Namibia: the two letters
read as a missing value are a classical trap), TW to TWN, XK to KOS and FO to FRO. PARTNER_EXTRA adds what Comext has and the list does
not. The pattern of aggregates is EXT_*, INT_*, WORLD and Q followed by P to Z: a plain Q* would drop Qatar (QA).
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from hs_map import HS  # noqa: E402

SOURCE_ID = "eurostat-comext"
DATASET = "DS-045409"

EU27 = (
    "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA", "DEU", "GRC", "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT",
    "NLD", "POL", "PRT", "ROU", "SVK", "SVN", "ESP", "SWE",
)

# ------------------------------------------------------------------------------------------------------------------ the scope
# The rule, not a list: a group is read when at least MIN_LANES of the main lanes of its lane file end in a member state of the European Union
# with an origin outside it, and each of its codes can be written down for Comext (hs_map holds a prefix, such as steel's chapter 72, for a
# group whose codes cannot). The list that comes out is the output of the rule: scope() says it, group by group, with the reason for each
# group that is left out. Atlas assumption: the number of lanes below which a group is not read.
MIN_LANES = 5


def scope(root=ROOT):
    """{"in": {group: number of main lanes into a member state from outside the EU}, "out": {group: reason}} for the lane files under ``root``.
    Every group that has a lane file is in one or the other."""
    lanes_dir = os.path.join(root, "data", "freight", "lanes")
    members = set(EU27)
    n = {}
    for name in sorted(os.listdir(lanes_dir)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(lanes_dir, name), encoding="utf-8") as f:
            doc = json.load(f)
        n[doc["group"]] = sum(1 for l in doc["lanes"] if l.get("set") == "main" and l["d"] in members and l["o"] not in members)
    inside, outside = {}, {}
    for g, k in sorted(n.items()):
        if g not in HS:
            outside[g] = "the group has no codes in hs_map"
        elif any(c.endswith("*") for c in HS[g]):
            outside[g] = "its codes are a prefix of the nomenclature, not codes that can be written down for Comext"
        elif k < MIN_LANES:
            outside[g] = f"fewer than {MIN_LANES} main lanes end in a member state with an origin outside the EU ({k})"
        else:
            inside[g] = k
    return {"in": inside, "out": outside}


# the groups read from each reporter (a group is a key of hs_map.HS and has a lane file): the output of the rule above
GROUPS = {"eurostat": tuple(sorted(scope()["in"]))}

# Where a code of hs_map.HS cannot be asked for as it stands (a six-digit code of 1992 that was split later, or one that Comext answers with
# no value in the base year of the lane file): the group's entry {"codes": [heading or children], "reason": "..."}. A heading is used only
# where it holds no code outside the group (heading_holds_only_the_group). The four splits below were read in the file of the US Census Bureau,
# which is in the nomenclature in force; the others are the retries of a reading, written here by hand from its report.
OVERRIDES = {
    "eurostat": {
        "soybeans": {"codes": ["1201"], "reason": "120100 of 1992 became 120110 and 120190; the heading 1201 holds exactly these two, so the group is asked for as the heading"},
        "wheat": {"codes": ["1001"], "reason": "100110 and 100190 of 1992 became 100111, 100119, 100191 and 100199; the heading 1001 holds exactly these four, so the group is asked for as the heading"},
        "rapeseed": {"codes": ["1205"], "reason": "120500 of 1992 became 120510 and 120590; the heading 1205 holds exactly these two, so the group is asked for as the heading"},
        "barley": {"codes": ["1003"], "reason": "the dataset answers for 100300 of 1992 with no value in the base year of the lane file; the heading 1003 holds no other code than the group's in the nomenclature of CEPII BACI, and the dataset answers for it"},
        "pig-iron": {"codes": ["7201"], "reason": "the dataset answers for 720130 and 720140 of 1992 with no value in the base year of the lane file; the heading 7201 holds the four codes of the group and no other in the nomenclature of CEPII BACI, so the group is asked for as the heading"},
        "rapeseed-oil": {"codes": ["1514"], "reason": "the dataset answers for 151410 and 151490 of 1992 with no value in the base year of the lane file; the heading 1514 holds these two codes and no other in the nomenclature of CEPII BACI, so the group is asked for as the heading"},
        "refined-products": {"codes": ["2710"], "reason": "271000 of 1992 became 271012, 271019, 271020, 271091 and 271099; the heading 2710 holds exactly these five, so the group is asked for as the heading"},
    },
}

HEADINGS_FILE = os.path.join(ROOT, "pipeline", "cache", "hs4_exports_desc.csv")
MAX_RETRIES = 15   # Atlas assumption: codes that may be asked a second time as their heading in one reading; more is a stop and a report


def hs92_codes(heading, path=HEADINGS_FILE):
    """The six-digit codes of a four-digit heading in the nomenclature of the yearly CEPII BACI (pipeline/cache/hs4_exports_desc.csv)."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["hs6"] for r in csv.DictReader(f) if r["hs4"] == heading})


def heading_holds_only_the_group(group, heading, path=HEADINGS_FILE):
    """Whether the four-digit heading holds no code outside the group's own six-digit codes of hs_map (2701 holds 270120, the briquettes of
    coal, that the group coal does not hold: the group is not asked for as the heading 2701)."""
    holds = hs92_codes(heading, path)
    return bool(holds) and set(holds) <= set(HS[group])


def heading_retry(group, code, path=HEADINGS_FILE):
    """The heading to ask for a six-digit code of a group that answered with no value, or None when it must not be asked as its heading: the
    code is a heading already, or the heading holds a code outside the group."""
    if len(code) != 6:
        return None
    return code[:4] if heading_holds_only_the_group(group, code[:4], path) else None


def codes_for(source, group):
    """The codes asked for a group: the override when there is one, else the codes of hs_map.HS."""
    o = OVERRIDES.get(source, {}).get(group)
    return list(o["codes"]) if o else list(HS[group])


CODES = {
    source: {g: {"codes": codes_for(source, g), "note": OVERRIDES.get(source, {}).get(g, {}).get("reason", "")} for g in groups}
    for source, groups in GROUPS.items()
}


def group_of_code(source, code):
    """The group a code belongs to for a reporter (None when no group asks for it)."""
    for g, e in CODES[source].items():
        if code in e["codes"]:
            return g
    return None


# Comext's quantity in 100 kg: one unit is 0.1 t, that is 0.0001 kt. Net mass, all modes of transport (Eurostat's own definition).
UNIT = {
    "eurostat": {
        "indicator": "QUANTITY_IN_100KG",
        "kt_per_unit": 0.0001,
        "meaning": "net mass, all modes of transport, in units of 100 kg: one unit is 0.1 t, that is 0.0001 kt",
    },
}
KT_PER_UNIT = UNIT["eurostat"]["kt_per_unit"]

# Atlas assumption (named, so that nobody reads it as Eurostat's): a series of a partner that totals less than this over the whole window
# is not kept, unless the partner is the origin of a lane of the group at that reporter.
MIN_KT_KEPT = 1.0

# The groups and the pairs that lie outside the band of the comparison with the yearly CEPII BACI figures (build_lanes_monthly.py derives the
# band from the pairs themselves) and for which the atlas states a fact more than the general one: {(source, kind, key): reason}, kind "group"
# (key: the group) or "pair" (key: "group:reporter:partner"). The band moves with each reading, so a group can leave it or enter it between two
# builds: a group outside the band that has no row here gets the general statement of general_reason() in the comparison file, with ``named``
# false, and is listed at the end of the builder's run and in the note of the step that rebuilt the files. A row here adds a fact that was read
# (it wins over the general statement) and claims no cause that no page states.
DECLARANT = {"eurostat": "the importers' declarations of the group", "census": "the exporter's declarations of the group",
             "census-imports": "the United States' declarations as importer of the group", "comtrade": "India's declarations as importer of the group"}
SIDE = {"below": "less than the lower limit", "above": "more than the upper limit"}


def general_reason(source, side=None):
    """The statement for a group outside the band (``side`` "below" or "above") or without a ratio (``side`` None) that has no row in EXCEPTIONS: what
    the comparison read, in words, with no figure and no cause."""
    who = DECLARANT[source]
    if side is None:
        return (f"{who} have no ratio to the yearly CEPII BACI figure of the same pairs: a month of the base year has no declared figure, or the yearly "
                "figure is nil; the atlas does not establish why")
    return f"{who} sum to {SIDE[side]} of the band times the yearly CEPII BACI figure of the same pairs; the atlas does not establish why"


def unnamed_groups(checks):
    """[(source, group, side)] of the groups that carry the general statement (``named`` false) in a parsed comparison file
    (pipeline/cache/monthly_trade_checks.json): outside the band (side "below" or "above") or without a ratio (side None)."""
    parts = (("eurostat", checks), ("census", checks.get("census")), ("census-imports", checks.get("census_imports")), ("comtrade", checks.get("comtrade")))
    out = []
    for source, part in parts:
        band = (part or {}).get("band") or {}
        for key in ("groups_outside", "groups_without_ratio"):
            out += [(source, d["group"], d.get("side")) for d in band.get(key, []) if d.get("named") is False]
    return out


def unnamed_text(unnamed):
    """The groups of unnamed_groups in one line: "lng (eurostat, below), corn (census, no ratio)"."""
    return ", ".join(f"{g} ({source}, {side or 'no ratio'})" for source, g, side in unnamed)


_BELOW = general_reason("eurostat", "below")
_ABOVE = general_reason("census", "above")
_BELOW_IND = general_reason("comtrade", "below")
_ABOVE_IND = general_reason("comtrade", "above")
EXCEPTIONS = {
    ("eurostat", "group", "lng"): _BELOW + ". Some of the importers asked for declare no net mass for any month of the base year (their records in monthly_trade_checks.json have no sum)",
    ("eurostat", "group", "coke"): _BELOW,
    ("eurostat", "group", "manganese"): _BELOW,
    ("eurostat", "group", "phosphate-rock"): _BELOW,
    ("eurostat", "group", "tin-metal"): _BELOW,
    ("census", "group", "corn"): _ABOVE,
    ("census", "group", "potash"): DECLARANT["census"] + " lie outside the band times the yearly CEPII BACI figure of the same pairs. The atlas adds the domestic exports "
                                                          "only; the Bureau's file of the base year also holds foreign exports of the group (goods of foreign origin that "
                                                          "leave the United States again), which the atlas does not add and which the meta of the cache gives; the atlas does "
                                                          "not establish why the yearly CEPII BACI figure of the pairs differs",
    ("comtrade", "group", "coal"): _BELOW_IND,
    ("comtrade", "group", "lng"): _ABOVE_IND,
}

# ------------------------------------------------------------------------------------------------------------------ reporters
BLOC = "EU27"                 # the code the atlas gives the European Union as a reporter
BLOC_REPORTER = "EU27_2020"   # Comext's code of the bloc (the 27 member states since 2020)
COMEXT_REPORTER = {
    "AUT": "AT", "BEL": "BE", "BGR": "BG", "HRV": "HR", "CYP": "CY", "CZE": "CZ", "DNK": "DK", "EST": "EE", "FIN": "FI", "FRA": "FR",
    "DEU": "DE", "GRC": "GR", "HUN": "HU", "IRL": "IE", "ITA": "IT", "LVA": "LV", "LTU": "LT", "LUX": "LU", "MLT": "MT", "NLD": "NL",
    "POL": "PL", "PRT": "PT", "ROU": "RO", "SVK": "SK", "SVN": "SI", "ESP": "ES", "SWE": "SE",
}
REPORTER_ISO3 = {v: k for k, v in COMEXT_REPORTER.items()}
REPORTER_NAME = {BLOC: "European Union (27)"}


def reporter_atlas(code2):
    """The atlas's code of a Comext reporter: EU27 for the bloc, the ISO3 of a member state, None for any other."""
    return BLOC if code2 == BLOC_REPORTER else REPORTER_ISO3.get(code2)


def reporter_comext(atlas):
    """Comext's code of an atlas reporter (EU27 or an ISO3 of EU27)."""
    return BLOC_REPORTER if atlas == BLOC else COMEXT_REPORTER[atlas]


# ------------------------------------------------------------------------------------------------------------------ partners
# Codes Comext has that the atlas's country list (field a2) does not carry, with the code the atlas uses (a country of countries/index.json
# or a place of countries/places.json). Both ME and XM name Montenegro and both PS and XP the West Bank and Gaza: a series sums the codes
# that give one atlas code.
PARTNER_EXTRA = {
    "XS": "SRB",   # Serbia: Comext's XS, the list has RS (RS does not occur in the dataset)
    "XM": "MNE",   # Montenegro
    "XP": "PSE",   # West Bank (incl. East Jerusalem) and Gaza Strip
    "GI": "GIB",   # Gibraltar
    "BQ": "BES",   # Bonaire, Sint Eustatius and Saba
    "YT": "MYT",   # Mayotte
    "TK": "TKL",   # Tokelau
    "CX": "CXR",   # Christmas Island
    "CC": "CCK",   # Cocos (Keeling) Islands
}

# Codes dropped on purpose: no country or place of the atlas carries them. Each is listed by the reader with its tonnage when it holds any.
DROPPED = {
    "AN": "Netherlands Antilles: a code that ended in 2010; the atlas has no such country",
    "CS": "Serbia and Montenegro and Czechoslovakia: a code of countries that no longer exist",
    "DD": "German Democratic Republic: a code of a country that no longer exists",
    "SU": "Soviet Union: a code of a country that no longer exists",
    "TP": "East Timor under its old code: the atlas's list has Timor-Leste under TL",
    "YD": "South Yemen: a code of a country that no longer exists",
    "YU": "Yugoslavia: a code of a country that no longer exists",
    "GF": "French Guiana: an overseas department of France, with no entry of its own in the atlas's country list",
    "GP": "Guadeloupe: an overseas department of France, with no entry of its own in the atlas's country list",
    "MQ": "Martinique: an overseas department of France, with no entry of its own in the atlas's country list",
    "RE": "Reunion: an overseas department of France, with no entry of its own in the atlas's country list",
    "XB": "Canary Islands: a territory of Spain outside the customs union, with no entry of its own in the atlas's country list",
    "XC": "Ceuta: a territory of Spain outside the customs union, with no entry of its own in the atlas's country list",
    "XL": "Melilla: a territory of Spain outside the customs union, with no entry of its own in the atlas's country list",
    "AQ": "Antarctica: no country",
    "BV": "Bouvet Island: a territory of Norway with no entry of its own in the atlas's country list",
    "SJ": "Svalbard and Jan Mayen: a territory of Norway with no entry of its own in the atlas's country list",
    "UM": "United States Minor Outlying Islands: territories of the United States with no entry of their own in the atlas's country list",
    "XA": "American Oceania: a region, not a country",
    "XO": "Australian Oceania: a region, not a country",
    "XZ": "New Zealand Oceania: a region, not a country",
    "XR": "Polar regions: a region, not a country",
}

# aggregates of Comext's partner dimension: EXT_* and INT_* (extra and intra), WORLD and the special codes QP to QZ (high seas, stores and
# provisions, countries not specified). QA is Qatar.
AGGREGATE = re.compile(r"^(?:EXT_|INT_)|^WORLD$|^Q[P-Z]$")

_A2 = {}


def atlas_a2(root=ROOT):
    """{two-letter code: ISO3} of the atlas's country list (data/countries/index.json) under ``root``, read once for each root."""
    if root not in _A2:
        with open(os.path.join(root, "data", "countries", "index.json"), encoding="utf-8") as f:
            _A2[root] = {c["a2"]: c["c"] for c in json.load(f) if c.get("a2")}
    return _A2[root]


def classify_partner(code, a2=None):
    """What a Comext partner code is: ("country", ISO3 of the atlas), ("aggregate", None), ("dropped", reason) or ("unknown", None)."""
    if AGGREGATE.search(code):
        return ("aggregate", None)
    if code in PARTNER_EXTRA:
        return ("country", PARTNER_EXTRA[code])
    iso = (a2 if a2 is not None else atlas_a2()).get(code)
    if iso:
        return ("country", iso)
    if code in DROPPED:
        return ("dropped", DROPPED[code])
    return ("unknown", None)


def partner_iso3(code, a2=None):
    """The atlas's code of a Comext partner code, or None when it is no country or place of the atlas."""
    kind, value = classify_partner(code, a2)
    return value if kind == "country" else None


def partner_codes(iso3, a2=None):
    """The Comext partner codes that the atlas names with this ISO3 (more than one for Montenegro and for the West Bank and Gaza)."""
    table = a2 if a2 is not None else atlas_a2()
    return sorted({c for c, v in table.items() if v == iso3 and not AGGREGATE.search(c)} | {c for c, v in PARTNER_EXTRA.items() if v == iso3})


# ------------------------------------------------------------------------------------------------------------------ the US Census Bureau
# Reporter read: the US Census Bureau's monthly files of merchandise exports (EXDB<yy><mm>.ZIP), by Schedule B code (ten digits) and by the
# Bureau's own four-digit country code. fetch_census_monthly.py reads them; census_countries.py holds the table of the country codes.
#
#   * PUBLISHED_REPORTERS: the reporters whose series the builder writes into data/. Taking "census" out of it keeps the cache and every test
#     and writes no United States series (a later "yes" is one word).
#   * CODES["census"][group]: the ten-digit Schedule B codes (the codes of the group's six-digit codes, or of its heading where OVERRIDES says
#     so) whose unit is KG or T, with the codes left out for another unit counted by unit ("left_out"), the prefixes of the group that no
#     code of the file starts with ("missing": a group with one is not complete) and the reason of an override. The table of codes and units
#     is pipeline/cache/census_schedule_b.csv, written by `fetch_census_monthly.py --write-reference` from the file CONCORD.txt of a monthly
#     ZIP, with the file it came from in pipeline/cache/census_reference_meta.json: nothing of it is typed here.
#   * UNIT["census"]: kilograms in one unit of each unit read (KG, T); every other unit is left out.
PUBLISHED_REPORTERS = ("eurostat", "census", "comtrade")

CENSUS_TABLE = os.path.join(ROOT, "pipeline", "cache", "census_schedule_b.csv")
CENSUS_META = os.path.join(ROOT, "pipeline", "cache", "census_reference_meta.json")
# the imports are classified in the Harmonized Tariff Schedule of the United States, not in Schedule B: the table of its codes and units is the
# one of the import file's own CONCORD.txt (the two tables differ in codes and in units)
CENSUS_HTS_TABLE = os.path.join(ROOT, "pipeline", "cache", "census_hts.csv")
CENSUS_KG = {"KG": 1, "T": 1000}   # kilograms in one unit of the file's units KG (kilogram) and T (tonne): the only two that are net mass

# Where the codes of a group cannot be the codes of OVERRIDES["eurostat"] or of hs_map: {group: {"codes": [prefix], "reason": ...}}. A prefix is
# the beginning of ten-digit codes; it is used only where its heading holds no code outside the group (heading_holds_only_the_group).
CENSUS_OVERRIDES = {
    "sorghum": {"codes": ["1007"], "reason": "100700 of 1992 became 100710 and 100790, so no ten-digit code of the file starts with it; the heading 1007 holds exactly this code of the group and no other, so the group is read as the heading"},
    "sulphur": {"codes": ["2503", "280200"], "reason": "250310 and 250390 of 1992 are one heading in the file, 2503, so no ten-digit code starts with either; the heading 2503 holds exactly these two codes of the group and no other, so the group is read as the heading and the code 280200"},
}


def census_prefixes(group):
    """The beginnings of the ten-digit codes of a group: its override for the Census, else the codes of the group for Eurostat (the splits that
    OVERRIDES knows), else those of hs_map."""
    o = CENSUS_OVERRIDES.get(group)
    return list(o["codes"]) if o else codes_for("eurostat", group)


def census_groups():
    """The groups of hs_map whose codes can be written down as prefixes of a code (the groups of a chapter, such as steel, cannot)."""
    return sorted(g for g in HS if not any(c.endswith("*") for c in HS[g]))


def read_census_table(path=CENSUS_TABLE):
    """{ten-digit code: unit} of the tracked table ({} while the table is not written yet: fetch_census_monthly.py --write-reference writes it)."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        return {r["code"]: r["unit"] for r in csv.DictReader(f)}


def census_table_from_concord(lines):
    """{ten-digit code: unit} of the codes of CONCORD.txt (the unit of quantity 1 is at positions 211 to 213) that a group of the crosswalk
    asks for: the codes that start with a prefix of any group, whatever their unit."""
    prefixes = tuple(sorted({p for g in census_groups() for p in census_prefixes(g)}))
    out = {}
    for line in lines:
        code = line[0:10]
        if len(line.rstrip("\r\n")) >= 213 and code.isdigit() and code.startswith(prefixes):
            out[code] = line[210:213].strip()
    return dict(sorted(out.items()))


def census_group_codes(table, group):
    """{"codes": [KG and T codes], "left_out": {unit: number of codes}, "missing": [prefixes with no code], "all": [every code]} of a group in a
    table of codes and units."""
    prefixes = census_prefixes(group)
    codes = sorted(c for c in table if any(c.startswith(p) for p in prefixes))
    left = {}
    for c in codes:
        if table[c] not in CENSUS_KG:
            left[table[c]] = left.get(table[c], 0) + 1
    return {
        "codes": [c for c in codes if table[c] in CENSUS_KG],
        "left_out": dict(sorted(left.items())),
        "missing": [p for p in prefixes if not any(c.startswith(p) for c in table)],
        "all": codes,
    }


def _census_codes(path=CENSUS_TABLE):
    table = read_census_table(path)
    out = {}
    for g in census_groups():
        e = census_group_codes(table, g)
        out[g] = {"codes": e["codes"], "left_out": e["left_out"], "missing": e["missing"], "note": CENSUS_OVERRIDES.get(g, {}).get("reason", "")}
    return out


CODES["census"] = _census_codes()
UNIT["census"] = {"kg_per_unit": dict(CENSUS_KG), "meaning": "net mass: KG is kilograms and T is tonnes; every other unit of Schedule B is left out and counted"}
# the same for the imports: the codes of the Harmonized Tariff Schedule of the groups, with the unit of the import file's own table
CODES["census_imports"] = _census_codes(CENSUS_HTS_TABLE)
UNIT["census_imports"] = {"kg_per_unit": dict(CENSUS_KG), "meaning": "net mass: KG is kilograms and T is tonnes; every other unit of the Harmonized Tariff Schedule is left out and counted"}


def census_codes(flow="X"):
    """CODES of the Census for a flow: X the exports (Schedule B), M the imports (the Harmonized Tariff Schedule)."""
    return CODES["census"] if flow == "X" else CODES["census_imports"]


def census_group_of_code(code, flow="X"):
    """The group a ten-digit code belongs to (None when no group asks for it, or when its unit is left out)."""
    for g, e in census_codes(flow).items():
        if code in e["codes"]:
            return g
    return None


# ------------------------------------------------------------------------------------------------------------------ the exports of the United States
# The lanes that start in the United States: the groups the cache of the Census files holds, and those among them that are built. Both are the
# output of a rule on the lane files, not a list.
#
#   * census_scope(root, flow): the groups read into the cache (and built), those with at least MIN_LANES_US main lanes whose origin is the United
#     States (flow X, the exports) or whose destination is (flow M, the imports), with at least one code in KG or T, no prefix of the group that no
#     code of the file starts with and no code in another unit. Every group of the lane files is in "in" or in "out" (with its reason).
#   * census_unbuilt(group): why a group is not read, or "": a code of the group is in another unit (barrels, cubic metres, content kilograms,
#     grams), so the kilograms and tonnes that were read would be a part of the group that the atlas cannot measure.
#   * census_base_years(root): the base years of the groups read: the file of December of each one gives the year as declared.
MIN_LANES_US = 3   # Atlas assumption: the number of main lanes from the United States below which a group is not read
US = "USA"


def census_scope(root=ROOT, flow="X"):
    """{"in": {group: main lanes from (flow X) or into (flow M) the United States}, "out": {group: reason}} for the lane files under ``root``."""
    lanes_dir = os.path.join(root, "data", "freight", "lanes")
    codes = census_codes(flow)
    ends = (lambda l: l["o"] == US) if flow == "X" else (lambda l: l["d"] == US and l["o"] != US)
    n = {}
    for name in sorted(os.listdir(lanes_dir)):
        if name.endswith(".json"):
            with open(os.path.join(lanes_dir, name), encoding="utf-8") as f:
                doc = json.load(f)
            n[doc["group"]] = sum(1 for l in doc["lanes"] if l.get("set") == "main" and ends(l))
    inside, outside = {}, {}
    where = "start" if flow == "X" else "end"
    for g, k in sorted(n.items()):
        if g not in HS:
            outside[g] = "the group has no codes in hs_map"
        elif g not in codes:
            outside[g] = "its codes are a prefix of the nomenclature, not codes that can be written down"
        elif k < MIN_LANES_US:
            outside[g] = f"fewer than {MIN_LANES_US} main lanes {where} in the United States ({k})"
        elif not codes[g]["codes"]:
            outside[g] = "no code of the group is in kilograms or tonnes in the file of the Bureau: its unit is a volume or a number"
        elif codes[g]["missing"]:
            outside[g] = "a prefix of the group has no code in the file of the Bureau: " + ", ".join(codes[g]["missing"])
        elif census_unbuilt(g, flow):
            outside[g] = census_unbuilt(g, flow)
        else:
            inside[g] = k
    return {"in": inside, "out": outside}


def census_unbuilt(group, flow="X"):
    """Why a group is not read ("" when it is): a code of the group is in a unit that is not net mass."""
    left = census_codes(flow)[group]["left_out"]
    if left:
        return ("a code of the group is in another unit than kilograms and tonnes (" + ", ".join(f"{u}: {n} code{'' if n == 1 else 's'}" for u, n in left.items())
                + "), so the kilograms and tonnes read are a part of the group that the atlas cannot measure")
    return ""


def census_base_years(root=ROOT, groups=None, flow="X"):
    """The sorted base years (the lane files' ``y``) of the groups of the cache (or of ``groups``)."""
    names = sorted(groups if groups is not None else census_scope(root, flow)["in"])
    years = set()
    for g in names:
        with open(os.path.join(root, "data", "freight", "lanes", f"{g}.json"), encoding="utf-8") as f:
            years.add(int(json.load(f)["y"]))
    return sorted(years)


# ------------------------------------------------------------------------------------------------------------------ volume units
# The Bureau's quantity of crude oil is in barrels (BBL) and that of LNG and LPG in cubic metres (M3). A volume is not a net mass: it becomes tonnes only
# through a density, and a density applied to a whole code is an estimate of the atlas, not a conversion (the figure is labelled "Atlas estimate").
#
#   * VOLUME_GROUPS: the groups that are read in their own unit and converted by the builder, with the unit of every code of the group, the mark the
#     series carries (`conv`) and where the factor comes from:
#       - "eia": the barrels per tonne of pipeline/cache/eia_barrels_per_tonne.json, the file the commodity pages read (the atlas has one crude oil density);
#       - "vessel": the density of the Bureau's own vessel rows of the period the figure is for (shipping weight of the cargo that went by vessel over
#         its quantity, over the rows whose whole value went by vessel: the file gives a weight for vessel and air cargo only), kept in the meta of the
#         cache with its row count; for the base year of LPG the density of pipeline/cache/us_lpg_volumes.json, the same file the page's yearly estimate reads.
#   * a group with a code in a volume unit that is not in VOLUME_GROUPS (the refined products) is not read: the atlas has no factor for it.
#   * the density of one period is never applied to another period.
EIA_FACTOR_FILE = os.path.join(ROOT, "pipeline", "cache", "eia_barrels_per_tonne.json")
EIA_FACTOR_KEY = "barrels_per_tonne"
LPG_DENSITY_FILE = os.path.join(ROOT, "pipeline", "cache", "us_lpg_volumes.json")
VOLUME_UNITS = ("BBL", "M3")
VOLUME_GROUPS = {
    "crude-oil": {"unit": "BBL", "conv": "bbl", "factor": "eia"},
    "lng": {"unit": "M3", "conv": "m3", "factor": "vessel"},
    "lpg": {"unit": "M3", "conv": "m3", "factor": "vessel"},
}
# PUBLISHED_VOLUME_GROUPS: the groups of VOLUME_GROUPS whose series the builder writes into data/ (the way PUBLISHED_REPORTERS does for a reporter). A group
# that is not named is left out of the builder's scope with a stated reason (VOLUME_NOT_PUBLISHED, else a general one) and the reader is not affected: the
# cache keeps reading the three volume groups (census_volume_plan asks for the scope without the switch), so adding a group needs no new reading of any file.
# LPG is not named. The atlas converts a month of LPG only when every code of the group has enough rows wholly by vessel in that month's file to give a
# density (MIN_VESSEL_ROWS), and one code of the group has them in a few months of the window only: a series with a figure in those months would print
# "no quantity recorded" for months in which the Bureau did record a volume, which is false. The group is left out until the atlas has a density it can
# state for every month.
PUBLISHED_VOLUME_GROUPS = ("crude-oil", "lng")
VOLUME_NOT_PUBLISHED = {
    "lpg": "the atlas converts a month of LPG only when every code of the group has enough rows wholly by vessel in that month's file to give a density, "
           "and one code of the group has them in a few months of the window only; a series with a figure in a few months would print no quantity recorded for "
           "months in which the Bureau did record a volume, so the group is left out until the atlas has a density it can state for every month",
}
MIN_VESSEL_ROWS = 10   # Atlas assumption: the rows wholly by vessel (and with a quantity) under which a density is not taken for one


def census_volume_codes(group, table=None):
    """{ten-digit code: unit} of the codes of a volume group in a table of codes and units (default: the tracked one): every code of the group."""
    table = read_census_table() if table is None else table
    return {c: table[c] for c in census_group_codes(table, group)["all"]}


def census_volume_unbuilt(group, table=None):
    """Why a group with a volume code is not read ("" when it is): not a group of VOLUME_GROUPS, a code of another unit than the group's, or a prefix with
    no code in the file."""
    spec = VOLUME_GROUPS.get(group)
    table = read_census_table() if table is None else table
    if spec is None:
        units = sorted({u for u in census_volume_codes(group, table).values() if u in VOLUME_UNITS})
        return (f"the atlas has no factor to convert the volume of this group ({', '.join(units)}) to tonnes: "
                f"{os.path.basename(EIA_FACTOR_FILE)} holds the one of crude oil only")
    e = census_group_codes(table, group)
    if e["missing"]:
        return "a prefix of the group has no code in the file of the Bureau: " + ", ".join(e["missing"])
    other = sorted({u for u in census_volume_codes(group, table).values() if u != spec["unit"]})
    if other:
        return f"a code of the group is in {', '.join(other)}, not in {spec['unit']}: the volume read would be a part of the group"
    return ""


def census_volume_scope(root=ROOT, flow="X", table=None, published=True):
    """{"in": {group: main lanes that start in the United States}, "out": {group: reason}} for the groups that have a code in barrels or cubic metres:
    the groups of VOLUME_GROUPS with at least MIN_LANES_US main lanes from the United States and a complete set of codes. Only the exports are read in
    a volume unit (the imports are another file with its own layout). With ``published`` (the builder's question) a group that PUBLISHED_VOLUME_GROUPS does not
    name is out, with the reason of VOLUME_NOT_PUBLISHED; the reader asks with ``published=False`` and reads every group anyway."""
    table = read_census_table() if table is None else table
    inside, outside = {}, {}
    if flow != "X":
        return {"in": inside, "out": outside}
    lanes_dir = os.path.join(root, "data", "freight", "lanes")
    n = {}
    for name in sorted(os.listdir(lanes_dir)):
        if name.endswith(".json"):
            with open(os.path.join(lanes_dir, name), encoding="utf-8") as f:
                doc = json.load(f)
            n[doc["group"]] = sum(1 for l in doc["lanes"] if l.get("set") == "main" and l["o"] == US)
    for g in sorted(n):
        if g not in HS or any(c.endswith("*") for c in HS[g]):
            continue
        codes = census_volume_codes(g, table)
        if not any(u in VOLUME_UNITS for u in codes.values()):
            continue
        why = census_volume_unbuilt(g, table)
        if why:
            outside[g] = why
        elif n[g] < MIN_LANES_US:
            outside[g] = f"fewer than {MIN_LANES_US} main lanes start in the United States ({n[g]})"
        else:
            inside[g] = n[g]
    if published:
        for g in [g for g in inside if g not in PUBLISHED_VOLUME_GROUPS]:
            outside[g] = VOLUME_NOT_PUBLISHED.get(g, "the series of this volume group are not published (monthly_codes.PUBLISHED_VOLUME_GROUPS does not name it)")
            del inside[g]
    return {"in": inside, "out": outside}


def census_volume_plan(root=ROOT, table=None):
    """{group: {"unit", "conv", "factor", "codes": {code: unit}}} of the volume groups read for the exports."""
    table = read_census_table() if table is None else table
    return {g: dict(VOLUME_GROUPS[g], codes=census_volume_codes(g, table)) for g in census_volume_scope(root, "X", table, published=False)["in"]}


def eia_barrels_per_tonne(path=EIA_FACTOR_FILE):
    """The barrels per tonne of crude oil that the commodity pages use (None when the file is not there)."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get(EIA_FACTOR_KEY)
    except (OSError, ValueError):
        return None


def eia_factor_years(path=EIA_FACTOR_FILE):
    """(first year, last year) of the median that gives the barrels per tonne of crude oil, as its file states them (None when the file is not there or does not
    give two years)."""
    try:
        with open(path, encoding="utf-8") as f:
            years = json.load(f).get("years")
    except (OSError, ValueError):
        return None
    ok = isinstance(years, list) and len(years) == 2 and all(isinstance(y, int) and not isinstance(y, bool) for y in years)
    return (years[0], years[1]) if ok else None


def lpg_density(path=LPG_DENSITY_FILE):
    """({ten-digit code: kg per m3}, year) of the LPG density that the page's yearly estimate reads, from the Census file of December of that year."""
    try:
        with open(path, encoding="utf-8") as f:
            c = json.load(f)["census"]
        return dict(c["density_kg_m3"]), int(c["year"])
    except (OSError, ValueError, KeyError):
        return {}, None


# ------------------------------------------------------------------------------------------------------------------ UN Comtrade, India
# Reporter read: India's imports as UN Comtrade has them (reporter code 699, HS, monthly, by partner), read by hand; a free UN Comtrade account
# is needed, and its key is kept outside the repository and written in no file (fetch_comtrade.py). Nothing is scheduled; the cache is pipeline/cache/monthly_comtrade.csv.gz.
#
#   * comtrade_scope(root): {"in": {group: main lanes that end in India}, "out": {group: reason}, "first": [the groups of "in" whose commodity is in the
#     energy family, the groups of the fewest codes first]}: the output of a rule on the lane files, not a list. The groups of "first" are read in the first
#     sitting; the others only when a later sitting asks for them.
#   * comtrade_codes_of(group): the codes asked for, those of the Eurostat reading (the splits that OVERRIDES knows, else hs_map).
#   * CODES["comtrade"][group]: the same, with the note of the override.
#   * atlas_iso3(root) and comtrade_partner(iso3, known): the atlas's own code of a partner named by its ISO3 code (Comtrade gives `partnerISO`), or None.
COMTRADE_SOURCE_ID = "comtrade-monthly"
COMTRADE_REPORTER = 699   # UN Comtrade's code of India as a reporter
IND = "IND"
MIN_LANES_IND = 3         # Atlas assumption: the number of main lanes that end in India below which a group is not read
COMTRADE_FIRST_FAMILY = "energy"


def commodity_families(root=ROOT):
    """{commodity id: family} of data/commodities/index.json under ``root``."""
    with open(os.path.join(root, "data", "commodities", "index.json"), encoding="utf-8") as f:
        return {c["id"]: c["family"] for c in json.load(f)}


def comtrade_codes_of(group):
    """The codes asked for a group of the Comtrade reading: those of the Eurostat reading."""
    return codes_for("eurostat", group)


def comtrade_scope(root=ROOT, energy_first=True):
    """{"in": {group: main lanes that end in India (from outside it)}, "out": {group: reason}, "first": [groups of "in" of the energy family]} for the lane files
    under ``root``. Every group that has a lane file is in "in" or in "out". The builder of the lane files asks for ``energy_first=False``: it needs the
    groups and not the order of a sitting, so "first" is empty and the commodity index is not read."""
    lanes_dir = os.path.join(root, "data", "freight", "lanes")
    family = commodity_families(root) if energy_first else {}
    n, fam = {}, {}
    for name in sorted(os.listdir(lanes_dir)):
        if name.endswith(".json"):
            with open(os.path.join(lanes_dir, name), encoding="utf-8") as f:
                doc = json.load(f)
            n[doc["group"]] = sum(1 for l in doc["lanes"] if l.get("set") == "main" and l["d"] == IND and l["o"] != IND)
            fam[doc["group"]] = family.get(doc.get("k"))
    inside, outside = {}, {}
    for g, k in sorted(n.items()):
        if g not in HS:
            outside[g] = "the group has no codes in hs_map"
        elif any(c.endswith("*") for c in HS[g]):
            outside[g] = "its codes are a prefix of the nomenclature, not codes that can be written down"
        elif k < MIN_LANES_IND:
            outside[g] = f"fewer than {MIN_LANES_IND} main lanes end in India ({k})"
        else:
            inside[g] = k
    # the groups of one code first (the cheapest to read, so that a window or a filter that the service does not honour shows after three requests, not after
    # fifteen), then the others, each by name
    first = sorted((g for g in inside if fam.get(g) == COMTRADE_FIRST_FAMILY), key=lambda g: (len(comtrade_codes_of(g)), g))
    return {"in": inside, "out": outside, "first": first}


CODES["comtrade"] = {g: {"codes": comtrade_codes_of(g), "note": OVERRIDES["eurostat"].get(g, {}).get("reason", "")} for g in sorted(HS) if not any(c.endswith("*") for c in HS[g])}

_ISO3 = {}


def atlas_iso3(root=ROOT):
    """The set of the ISO3 codes of the atlas's countries and places (data/countries/index.json and places.json) under ``root``, read once for each root."""
    if root not in _ISO3:
        names = set()
        for name in ("index.json", "places.json"):
            with open(os.path.join(root, "data", "countries", name), encoding="utf-8") as f:
                names |= {c["c"] for c in json.load(f)}
        _ISO3[root] = names
    return _ISO3[root]


BACI_CODES_FILE = os.path.join(ROOT, "pipeline", "cache", "baci_country_codes.csv")
_NUMERIC = {}


def partner_numeric(root=ROOT):
    """{UN numeric code of an area: (ISO3 or the area's own code, name)} of the tracked table of CEPII BACI (pipeline/cache/baci_country_codes.csv, whose
    numeric codes are UN Comtrade's), read once for each root. UN Comtrade's answer for a request with no partner filter gives `partnerCode` (the number)
    and leaves `partnerISO` and `partnerDesc` empty, so the code is read through this table."""
    if root not in _NUMERIC:
        with open(os.path.join(root, "pipeline", "cache", "baci_country_codes.csv"), encoding="utf-8", newline="") as f:
            _NUMERIC[root] = {int(r["country_code"]): (r["country_iso3"], r["country_name"]) for r in csv.DictReader(f) if r["country_code"].isdigit()}
    return _NUMERIC[root]


def comtrade_partner(code, iso3, known, numeric=None):
    """The atlas's code of a partner of UN Comtrade's answer, or None. ``code`` is the answer's `partnerCode`, ``iso3`` its `partnerISO` (empty when the
    request names no partner). The number is read through the table of CEPII BACI and kept only where the atlas carries the ISO3 code it gives; where the number
    is not in the table, a `partnerISO` that the atlas carries is used. India is not its own partner, and an area that no country or place of the atlas
    carries ("Europe EFTA, nes") is None: the reader drops it and lists it with its weight. UN Comtrade's code 490 ("Other Asia, nes") is CEPII BACI's
    S19, which the atlas reads as Taiwan everywhere (clean.CODE_FIX), so it is TWN."""
    from clean import CODE_FIX   # the one place that says what S19 is; imported here, not at the top: clean needs pandas, which the rest of this module does not
    numeric = partner_numeric() if numeric is None else numeric
    if code == COMTRADE_REPORTER or iso3 == IND:
        return None
    named = numeric.get(code, (None, None))[0]
    named = CODE_FIX.get(named, named)
    if named in known:
        return None if named == IND else named
    return iso3 if iso3 in known and iso3 != IND else None
