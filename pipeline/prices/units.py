"""
The units the price drawer can show a series in, written to data/price-tools/units.json.

    .venv/bin/python -I pipeline/prices/units.py            # write the file (the same bytes every time)
    .venv/bin/python -I pipeline/prices/units.py --check    # say whether the file on disk is what a build would write now

It is run by hand, when pipeline/common/constants.py or the unit of a series of data/prices/index.json changes. It is not called by
build_prices.py, by fetch_prices.py or by any workflow: a fault in a file that depends on nothing but the constants and the series
index (a renamed id, a unit the publisher changed) must not turn the weekly prices job red. The two guards are the test
(pipeline/tests/test_price_units.py: the file equals what this script writes) and the validator rule (web/scripts/validate-data.mjs:
the groups against the index). It reads only constants.py and the index: no raw/ file, no network.

What is typed here
  the series ids of each group (a group is a list of series that share a unit and a factor; each id is checked against the index), the
  words of the texts, and the three prefixes of the unit names themselves (CENTS_PER_USD: the cent is a hundredth of a dollar by its
  name). A factor is typed nowhere: every k is computed from the entries of constants.py (value, kind, page, date read) and written
  with ten significant digits; the text of each alternative, which the popover and the source line print, is written from the same
  factors, so that no digit of a factor is typed in web/src.

What is not here, on purpose: refined products and LNG per tonne, iron ore, manganese, fertilisers, coal, rice, the other vegetable oils,
the rare earths, molybdenum, bauxite, alumina, sulphur and graphite, indices and deviations: no page gives a factor that is sound for the
series (METHODOLOGY section 7, "Units").
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
from common import constants as CN  # noqa: E402

INDEX = os.path.join(ROOT, "data", "prices", "index.json")
OUT = os.path.join(ROOT, "data", "price-tools", "units.json")

FORMAT = 1
CENTS_PER_USD = 100  # a cent is a hundredth of a dollar: arithmetic of the unit's name, not a figure read on a page
ASSUMPTION = "Atlas conversion, assumption"  # the words the site already uses for the 7.33 and the 11.60 (METHODOLOGY section 10)

# factor name -> (entry of constants.py that gives its page and its date, the value, kind). The value is read, never typed.
FACTORS = {
    "kg_per_lb": ("KG_PER_LB", CN.KG_PER_LB, "definition"),
    "kg_per_tonne": ("KG_PER_TONNE", CN.KG_PER_TONNE, "definition"),
    "lb_per_short_ton": ("LB_PER_SHORT_TON", CN.LB_PER_SHORT_TON, "definition"),
    "g_per_troy_oz": ("GRAINS_PER_TROY_OZ", CN.GRAMS_PER_TROY_OZ, "definition"),
    "gal_per_bbl": ("US_GALLONS_PER_BARREL", CN.US_GALLONS_PER_BARREL, "definition"),
    "btu_it_j": ("BTU_IT_J", CN.BTU_IT_J, "definition"),
    "j_per_kwh": ("J_PER_KWH", CN.J_PER_KWH, "definition"),
    "bushel_lb_60": ("BUSHEL_LB_60", CN.CONSTANTS["BUSHEL_LB_60"]["value"], "convention"),
    "bushel_lb_56": ("BUSHEL_LB_56", CN.CONSTANTS["BUSHEL_LB_56"]["value"], "convention"),
    "bushel_lb_48": ("BUSHEL_LB_48", CN.CONSTANTS["BUSHEL_LB_48"]["value"], "convention"),
    "bbl_per_t_crude": ("BARRELS_PER_TONNE_CRUDE", CN.EIA_RATIOS["BARRELS_PER_TONNE_CRUDE"]["value"], "assumption"),
    "bbl_per_t_lpg": ("BARRELS_PER_TONNE_LPG", CN.EIA_RATIOS["BARRELS_PER_TONNE_LPG"]["value"], "assumption"),
}


# The words that name the source of a factor in the sentence under a chosen unit: factor name -> (the words, the host that the page of the factor, or one
# of the pages it also lists, must have). Typed once; build() refuses a label whose host is not one of the factor's own pages, so that a sentence never
# names a source that the file does not hold. The bushels carry the handbook's name in their own sentence (bushel() below).
# The pound is credited to the page that prints its eight digits (Wikipedia, on the agreement of 1959): NIST SP 811 prints seven
# (4.535 924 E-01), so a sentence that shows 0.45359237 cannot name NIST as the source of that figure.
# A sentence prints the factors that a page gives, each followed by its page, and no product of two of them: the tonnes of a short ton
# (2,000 lb times the pound) and the kilograms of a bushel (its pounds times the pound) have eight digits that no page prints, so the
# sentence gives the two factors and the atlas's arithmetic stays in the factor k. The same holds for the megawatt hour: the 3.412141 million Btu
# of a megawatt hour are the atlas's quotient of two rows of NIST's table (3.6 million joules to the kilowatt hour over 1,055.056 joules to the
# Btu of the international table), so the sentence prints the two rows.
SOURCE_WORDS = {
    "kg_per_lb": ("Wikipedia", "wikipedia.org"),
    "kg_per_tonne": ("NIST SP 811", "nist.gov"),
    "lb_per_short_ton": ("NIST SP 811", "nist.gov"),
    "g_per_troy_oz": ("Wikipedia", "wikipedia.org"),
    "gal_per_bbl": ("EIA", "eia.gov"),
    "btu_it_j": ("NIST SP 811", "nist.gov"),
    "j_per_kwh": ("NIST SP 811", "nist.gov"),
}
# what the window says of the megawatt hour besides its factor: the factor turns an energy into an energy, and the atlas does not turn a gross heating
# value into a net one (METHODOLOGY section 7, "Assumptions, named as such")
MWH_BASIS = "no conversion between gross and net heating value"


class UnitsError(Exception):
    pass


def entry(key):
    return CN.CONSTANTS[key] if key in CN.CONSTANTS else CN.EIA_RATIOS[key]


def ten(x):
    """A value with ten significant digits (the digits the factors have, and no float noise)."""
    return float(f"{x:.10g}")


def num(x, digits=10):
    """A number as a text: at most `digits` significant digits, no exponent, no trailing zero, thousands grouped."""
    v = float(f"{x:.{digits}g}")
    s = f"{v:,.12f}".rstrip("0").rstrip(".")
    return s


def f(name):
    return FACTORS[name][1]


def alt(i, u, k, kind, by, text):
    return {"id": i, "u": u, "k": ten(k), "kind": kind, "by": by, "text": text}


def assumption(ratio, what):
    """The sentence of an assumption: the ratio, its label, and what it is a ratio of."""
    return f"{ratio:.2f} barrels per tonne · {ASSUMPTION}: {what}"


def groups():
    lb_kg = f("kg_per_lb")
    t_kg = f("kg_per_tonne")
    lb_text = f"1 lb = {num(lb_kg)} kg ({SOURCE_WORDS['kg_per_lb'][0]})"
    cents_text = f"{lb_text}; 1 USD = {CENTS_PER_USD} US cents"

    def bushel(name):
        lb = f(name)
        return alt("bu", "USD/bu", lb * lb_kg / t_kg, "convention", ["kg_per_lb", "kg_per_tonne", name],
                   f"1 bu = {num(lb)} lb, a weight by convention (USDA ERS Handbook 697); {lb_text}")

    return [
        {"id": "metals-t", "from": "USD/t", "ids": ["aluminium-m", "copper-m", "imf-cobalt-m", "lead-m", "nickel-m", "tin-m", "zinc-m"],
         "alts": [alt("lb", "USD/lb", lb_kg / t_kg, "definition", ["kg_per_lb", "kg_per_tonne"], lb_text)]},
        {"id": "grain-60", "from": "USD/t", "ids": ["wheat-hrw-m", "wheat-srw-m", "soybeans-m"], "alts": [bushel("bushel_lb_60")]},
        {"id": "grain-56", "from": "USD/t", "ids": ["maize-m", "sorghum-m", "sorghum-a"], "alts": [bushel("bushel_lb_56")]},
        {"id": "grain-48", "from": "USD/t", "ids": ["barley-m", "barley-a"], "alts": [bushel("bushel_lb_48")]},
        {"id": "softs-kg", "from": "USD/kg", "ids": ["cocoa-m", "arabica-m", "robusta-m", "cotton-m", "sugar-m", "sugar-eu-m", "sugar-us-m"],
         "alts": [alt("t", "USD/t", t_kg, "definition", ["kg_per_tonne"], f"1 t = {num(t_kg)} kg ({SOURCE_WORDS['kg_per_tonne'][0]})"),
                  alt("clb", "US cents/lb", CENTS_PER_USD * lb_kg, "definition", ["kg_per_lb"], cents_text)]},
        {"id": "soyoil", "from": "USD/t", "ids": ["soyoil-m"],
         "alts": [alt("clb", "US cents/lb", CENTS_PER_USD * lb_kg / t_kg, "definition", ["kg_per_lb", "kg_per_tonne"], cents_text)]},
        {"id": "precious", "from": "USD/troy oz", "ids": ["gold-m", "silver-m", "platinum-m", "imf-palladium-m", "usgs-palladium-a", "usgs-rhodium-a"],
         "alts": [alt("g", "USD/g", 1 / f("g_per_troy_oz"), "definition", ["g_per_troy_oz"], f"1 troy oz = {num(f('g_per_troy_oz'))} g ({SOURCE_WORDS['g_per_troy_oz'][0]})")]},
        {"id": "crude", "from": "USD/bbl", "ids": ["brent-d", "wti-d", "brent-m", "wti-m", "dubai-m", "crude-avg-m"],
         "alts": [alt("t", "USD/t", f("bbl_per_t_crude"), "assumption", ["bbl_per_t_crude"],
                      assumption(f("bbl_per_t_crude"), "EIA data for United States crude, 1980 to 1999; other crudes differ"))]},
        {"id": "products", "from": "USD/gal", "ids": ["nyh-gasoline-d", "nyh-heatingoil-d", "nyh-ulsd-d", "usgc-jet-d", "usgc-gasoline-d", "la-rbob-d", "usgc-ulsd-d", "la-carb-d"],
         "alts": [alt("bbl", "USD/bbl", f("gal_per_bbl"), "definition", ["gal_per_bbl"], f"1 bbl = {num(f('gal_per_bbl'))} US gal ({SOURCE_WORDS['gal_per_bbl'][0]})")]},
        {"id": "propane", "from": "USD/gal", "ids": ["propane-mb-d"],
         "alts": [alt("bbl", "USD/bbl", f("gal_per_bbl"), "definition", ["gal_per_bbl"], f"1 bbl = {num(f('gal_per_bbl'))} US gal ({SOURCE_WORDS['gal_per_bbl'][0]})"),
                  alt("t", "USD/t", f("gal_per_bbl") * f("bbl_per_t_lpg"), "assumption", ["gal_per_bbl", "bbl_per_t_lpg"],
                      assumption(f("bbl_per_t_lpg"), "EIA data for United States LPG, 1980 to 2019; propane is one part of that mix"))]},
        {"id": "gas", "from": "USD/MMBtu", "ids": ["hh-d", "hh-m", "ttf-m", "lng-japan-m"],
         "alts": [alt("mwh", "USD/MWh", CN.MMBTU_PER_MWH, "definition", ["btu_it_j", "j_per_kwh"],
                      f"1 kWh = {num(f('j_per_kwh'))} J ({SOURCE_WORDS['j_per_kwh'][0]}); "
                     f"1 Btu (international table) = {num(f('btu_it_j'))} J ({SOURCE_WORDS['btu_it_j'][0]}); {MWH_BASIS}")]},
        {"id": "ammonia", "from": "USD/short ton", "ids": ["usgs-ammonia-a", "eia-metcoal-export-a"],
         "alts": [alt("t", "USD/t", t_kg / (f("lb_per_short_ton") * lb_kg), "definition", ["lb_per_short_ton", "kg_per_lb", "kg_per_tonne"],
                      f"1 short ton = {num(f('lb_per_short_ton'))} lb ({SOURCE_WORDS['lb_per_short_ton'][0]}); {lb_text}")]},
        {"id": "lb-metals", "from": "USD/lb", "ids": ["usgs-cobalt-spot-a", "usgs-cobalt-lme-a", "usgs-ferrochromium-a"],
         "alts": [alt("t", "USD/t", t_kg / lb_kg, "definition", ["kg_per_lb", "kg_per_tonne"], lb_text)]},
        {"id": "cents-lb", "from": "US cents/lb", "ids": ["usgs-ferrosilicon-75-a"],
         "alts": [alt("t", "USD/t", t_kg / (CENTS_PER_USD * lb_kg), "definition", ["kg_per_lb", "kg_per_tonne"], cents_text)]},
    ]


def factor_doc(name):
    key, value, kind = FACTORS[name]
    e = entry(key)
    if "kind" in e and e["kind"] != kind:
        raise UnitsError(f"{name}: constants.py says {e['kind']}, this script says {kind}")
    doc = {"v": int(value) if float(value).is_integer() else value, "kind": kind, "what": e["what"], "page": e["url"], "read": e["read"]}
    if e.get("also"):
        doc["also"] = list(e["also"])
    return doc


def build(index_path=INDEX):
    """The document, or UnitsError: a group that names a series the index does not hold, one whose unit is not the group's, or one that is hidden."""
    with open(index_path, encoding="utf-8") as fh:
        index = {m["id"]: m for m in json.load(fh)}
    gs = groups()
    seen = {}
    used = []
    for g in gs:
        for sid in g["ids"]:
            m = index.get(sid)
            if m is None:
                raise UnitsError(f"group {g['id']}: the series {sid} is not in the index")
            if m.get("hidden"):
                raise UnitsError(f"group {g['id']}: the series {sid} is hidden")
            if m["unit"] != g["from"]:
                raise UnitsError(f"group {g['id']}: the series {sid} is in {m['unit']}, the group converts from {g['from']}")
            if sid in seen:
                raise UnitsError(f"the series {sid} is in the groups {seen[sid]} and {g['id']}")
            seen[sid] = g["id"]
        ids = [a["id"] for a in g["alts"]]
        if len(set(ids)) != len(ids):
            raise UnitsError(f"group {g['id']}: an alternative id is repeated")
        for a in g["alts"]:
            if not a["k"] > 0:
                raise UnitsError(f"group {g['id']}: k of {a['id']} is not positive")
            for n in a["by"]:
                if n not in FACTORS:
                    raise UnitsError(f"group {g['id']}: {a['id']} names the factor {n}, which does not exist")
                if n not in used:
                    used.append(n)
    for n in used:
        if n in SOURCE_WORDS:
            words, host = SOURCE_WORDS[n]
            doc = factor_doc(n)
            if not any(host in u for u in [doc["page"]] + doc.get("also", [])):
                raise UnitsError(f"the factor {n} is cited as '{words}', and neither its page nor the pages it also lists are on {host}")
    return {"format": FORMAT, "factors": {n: factor_doc(n) for n in sorted(used)}, "groups": gs}


def dumps(doc):
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False)


def run(argv, index_path=INDEX, out_path=OUT):
    """0 when the file is written (or, with --check, is what a build gives now), 1 when a group does not fit the index (the file is left as it is)."""
    try:
        text = dumps(build(index_path))
    except (UnitsError, OSError, ValueError, KeyError) as e:
        print(f"units.json not written: {e}; the file on disk is left as it is")
        return 1
    old = None
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as fh:
            old = fh.read()
    if "--check" in argv:
        print("units.json is what a build gives now" if old == text else "units.json differs from what a build gives now")
        return 0 if old == text else 1
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, out_path)
    doc = json.loads(text)
    series = sum(len(g["ids"]) for g in doc["groups"])
    print(f"units.json {'unchanged' if old == text else 'written'}: {len(text.encode('utf-8'))} bytes, {len(doc['groups'])} groups, "
          f"{series} series with an alternative, {len(doc['factors'])} factors")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
