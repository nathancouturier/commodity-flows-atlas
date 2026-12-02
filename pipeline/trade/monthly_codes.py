"""
The crosswalk and the units of the monthly customs statistics: the one place that says which codes are asked for each group, in what unit
the answer comes, and what each reporter's and each partner's code means. No network, no figure about trade is typed here.

Reporter read: Eurostat's Comext (dataset DS-045409, imports of the European Union and of its member states, by country of origin).

  * CODES["eurostat"][group]: the six-digit codes asked for, taken from hs_map.HS (the codes of the yearly CEPII BACI groups), unless
    OVERRIDES names others. A code of 1992 that the nomenclature split later is asked for as the heading or as its children: the
    group's entry in OVERRIDES says which, and why. The dataset answers for the nomenclature in force.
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

# the groups read from each reporter (a group is a key of hs_map.HS and has a lane file)
GROUPS = {"eurostat": ("crude-oil", "lng", "coal")}

# Where a code of hs_map.HS cannot be asked for as it stands (a six-digit code of 1992 that was split later): the group's entry
# {"codes": [heading or children], "reason": "..."}. Empty: the three groups above are asked for by their own codes.
OVERRIDES = {}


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

# Atlas assumptions (named, so that nobody reads them as Eurostat's): a series of a partner that totals less than this over the whole window
# is not kept, unless the partner is the origin of a lane of the group at that reporter; and an exception to the comparison with the yearly
# figures (see build_lanes_monthly.py) is a named entry of EXCEPTIONS with its reason (empty until a group needs one).
MIN_KT_KEPT = 1.0
EXCEPTIONS = {}

# ------------------------------------------------------------------------------------------------------------------ reporters
EU27 = (
    "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA", "DEU", "GRC", "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT",
    "NLD", "POL", "PRT", "ROU", "SVK", "SVN", "ESP", "SWE",
)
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
