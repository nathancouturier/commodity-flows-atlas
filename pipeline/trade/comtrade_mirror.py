"""
What importers and exporters each declare to UN Comtrade for one year, cargo by cargo: the cache behind checks K15 and K16 (checks.py, METHODOLOGY.md §1) and behind the warnings
of caveats.py that rest on it. This module reads the cache and holds the two patterns; it asks for nothing. The reading is made by hand, by fetch_comtrade_mirror.py.

    import comtrade_mirror; comtrade_mirror.load()       # pipeline/cache/comtrade_mirror.json

Why: CEPII BACI reconciles the two declarations of a flow into one figure, so a tonnage that one side declares twice enters the atlas and nothing in the file shows it. At
UN Comtrade the two declarations stand side by side, and a declaration can be broken down by customs procedure. The case this was written for (read on 30 December 2026)
is Morocco's dataset of 2024, the first of the country with a breakdown by procedure: its total (customsCode C00) is the sum of two procedures that hold nearly the same
tonnes with the same partners, for imports the clearances for home use (C01) and inward processing (C06: sulphur, ammonia), for exports outright exportation (C03) and
inward processing again (C06: what is made from goods imported under it, phosphate fertilisers, phosphoric acid, sugar).

The pattern of K15 (`rises`, `ratio_of`, `same_tonnes`; the check applies them, with the thresholds below):
  1. the tonnage of one cargo of one country in the customs file is at least RISE times that of the year before, and FLOOR_KT kt above it;
  2. on the pairs that both sides declare, the country declares RATIO_MIN to RATIO_MAX times what its partners declare, and those pairs hold at least COVER of its
     declared total;
  3. two customs procedures of its declaration hold the same tonnes, within SAME: with the ratio of rule 2, the sign that the total adds one cargo twice. NO_PROCEDURE is
     left out of the comparison: UN Comtrade's breakdowns of members of the European Union have the trade with other members there, which is another trade and not the same one
     again (Hungary's exports of refined products of 2024: 1,034 kt under C03, its sales outside the Union, and 995 kt under C20, its sales to other members).

The pattern of K16 (`too_high`, `shared`): the seller and the buyer declare one cargo under two customs codes of one group of the atlas. CEPII BACI works code by code (six
digits, the edition of 1992): it finds one declaration under each code, keeps both, and the group holds their sum. A pair that both sides declare is kept when the customs file
  1. has at least ABOVE times the larger declaration and FLOOR_KT kt more than it (`above`), or
  2. has the sum of the two, within SUM, the smaller being at least SUM_PART of the larger (`is_sum`).
In 2024 the second sign appears on 203 of the 13,429 pairs of the cargoes that hold several codes of 1992, and on none of the 10,341 pairs of the cargoes that hold one
(`control` in the cache): the two codes are the cause.

The cache holds sums only, in thousand tonnes (net weight) and in million US dollars: for each year read, a row for each cargo that rises in the customs file, or that
stands twice under two procedures (`cases`); for the cargoes whose warning is on the pages, their partners (`partners_of`), their value by procedure (`values_of`) and the
other pairs of these partners that the customs file holds well above both declarations (`others_of`); the total of all goods of the country by procedure (`goods_of`); and
the pairs that the customs file holds above both declarations or as their sum, with the codes that each side declares (`pairs_of`), and the counts of the control.
Each side is read under the same codes, those of the edition of the Harmonized System in which the country declares: a heading a little wider than the atlas's group (1005
holds seed corn, 0901 roasted coffee) is as wide for the seller as for the buyer, and only their ratio is used. UN Comtrade's page on re-dissemination asks no permission
for the publication of limited amounts of its data, with the credit "Source: UN Comtrade.".
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CACHE_FILE = os.path.join(ROOT, "pipeline", "cache", "comtrade_mirror.json")
SOURCE_ID = "comtrade-mirror"   # the registry id (data/sources.json)
CREDIT = "Source: UN Comtrade."

# ---- the pattern
RISE = 1.5                    # the cargo's tonnage in the customs file over that of the year before
FLOOR_KT = 100.0              # and the thousand tonnes it gains: a small cargo doubles for many reasons
RATIO_MIN, RATIO_MAX = 1.6, 2.6   # the country's declaration over its partners' on the pairs that both declare: twice, with the usual gap of two declarations on each side
COVER = 1 / 3                 # the share of its declared total that those pairs hold: under it the partners' declarations say too little
SAME = 0.05                   # two customs procedures hold the same tonnes when they differ by no more than this share of the larger
NO_PROCEDURE = "C20"          # "CPC N.E.S.": no procedure is named
ABOVE = 1.3                   # a pair is above both of its declarations when the customs file holds this many times the larger, and FLOOR_KT kt more
# ---- the pattern of K16
SUM = 0.02                    # the customs file holds the sum of two declarations when it is within this share of it
SUM_PART = 0.2                # and the smaller one is at least this share of the larger: a smaller one is not told from the usual gap between two declarations
PAIR_KT = 1.0                 # the thousand tonnes that a pair must hold above its larger declaration to be kept: the customs file itself starts at 1,000 tonnes a pair
SHARED = 0.5                  # the two sides use different codes when what both declare under the same ones is at most this share of the smaller declaration

PROCEDURE = {"C01": "clearance for home use", "C02": "re-importation", "C03": "outright exportation", "C04": "customs warehouses", "C05": "free zone",
             "C06": "inward processing", "C07": "outward processing"}   # the words of UN Comtrade's list of customs procedures

# lane group -> the codes read: a heading where the group is the heading, so that a declaration in any edition of the nomenclature is read
CODES = {
    "crude-oil": ["2709"], "refined-products": ["2710"], "lng": ["271111"], "lpg": ["271112", "271113"], "coal": ["2701", "2702"], "coke": ["2704"],
    "iron-ore": ["2601"], "manganese": ["2602"], "copper-ore": ["2603"], "nickel-ore": ["2604"], "bauxite": ["2606"], "lead-ore": ["2607"], "zinc-ore": ["2608"],
    "tin-ore": ["2609"], "chromium-ore": ["2610"], "alumina": ["281820"], "lithium": ["283691", "282520"], "cobalt": ["2605", "810520", "810530"],
    "copper-refined": ["7403", "7402"], "aluminium": ["7601"], "nickel-int": ["7501", "7502"], "zinc-metal": ["7901"], "lead-metal": ["7801"], "tin-metal": ["8001"],
    "pig-iron": ["7201"], "dri": ["7203"], "ferrous-scrap": ["7204"], "nickel-fe": ["720260"], "ferro-chromium": ["720241", "720249"],
    "ferro-manganese": ["720211", "720219"], "silico-manganese": ["720230"], "ferro-silicon": ["720221", "720229"], "steel": [str(h) for h in range(7206, 7230)],
    "wheat": ["1001"], "barley": ["1003"], "corn": ["1005"], "sorghum": ["1007"], "rice": ["1006"], "soybeans": ["1201"], "soymeal": ["2304"], "soyoil": ["1507"],
    "palm-oil": ["1511"], "sunflower-seed": ["1206"], "sunflower-oil": ["151211", "151219"], "sunflower-meal": ["230630"], "rapeseed": ["1205"], "rapeseed-oil": ["1514"],
    "rapeseed-meal": ["230641", "230649"], "pulses": ["0713"], "sugar": ["1701"], "coffee": ["0901"], "cocoa": ["1801"], "cotton": ["5201"],
    "sulphur": ["2503", "2802"], "ammonia": ["281410"], "urea": ["310210"], "ammonium-sulphate": ["310221"], "ammonium-nitrate": ["310230"],
    "ammonium-nitrate-limestone": ["310240"], "uan": ["310280"], "phosphate-rock": ["2510"], "phosphoric-acid": ["2809"], "superphosphates": ["3103"],
    "potash": ["310420"], "potassium-sulphate": ["310430"], "npk": ["310520"], "dap": ["310530"], "monoammonium-phosphate": ["310540"],
    "npk-two-nutrient": ["310551", "310559", "310560"],
}
# lane groups that are not read, and why
NOT_READ = {
    "spodumene": "no customs code of its own: the atlas reads it from a part of HS 253090",
    "rare-earths": "a small trade: no country's tonnage rises by the floor of the check in the years read",
}

# the cargoes whose warning is on the pages (caveats.py), {country: {side: groups}}: read by partner and by procedure too
REVIEWED = {"MAR": {"imports": ("sulphur", "ammonia"),
                    "exports": ("dap", "monoammonium-phosphate", "superphosphates", "phosphoric-acid", "npk-two-nutrient", "sugar")}}


def reviewed():
    """The cargoes of REVIEWED one by one, in its order: [(side, country, group)], the keys of `cases`."""
    return [(side, c, g) for c, sides in REVIEWED.items() for side, groups in sides.items() for g in groups]


# ------------------------------------------------------------------------------------------------------------------ the pattern
def rises(frame, year):
    """The cargoes that rise in the customs file: {(side, country, group): (kt of the year before, kt of the year)}. ``frame`` has the columns year, group, o, d and t
    (tonnes); a country with no tonnage the year before has risen when it passes the floor."""
    out = {}
    f = frame[frame["year"].isin([year - 1, year])]
    for side, col in (("imports", "d"), ("exports", "o")):
        kt = (f.groupby([col, "group", "year"])["t"].sum() / 1e3).to_dict()
        for c, g in sorted({(c, g) for c, g, _ in kt}):
            before, now = float(kt.get((c, g, year - 1), 0.0)), float(kt.get((c, g, year), 0.0))
            if now - before >= FLOOR_KT and now >= RISE * before:
                out[(side, c, g)] = (before, now)
    return out


def ratio_of(own, partners):
    """The country's declaration over its partners' on the pairs that both declare; None without such a pair."""
    return own / partners if own and partners else None


def above(held, a, b):
    """Whether the customs file holds a pair (``held``) well above both of its declarations, all three in kt."""
    return held >= ABOVE * max(a, b) and held - max(a, b) >= FLOOR_KT


def is_sum(held, a, b):
    """Whether the customs file holds the sum of the two declarations of a pair, all three in kt."""
    return min(a, b) >= SUM_PART * max(a, b) and abs(held - a - b) <= SUM * (a + b)


def too_high(held, a, b):
    """Whether check K16 keeps a pair: the customs file holds it well above both declarations, or holds their sum, with PAIR_KT kt or more above the larger one."""
    return held - max(a, b) >= PAIR_KT and (above(held, a, b) or is_sum(held, a, b))


# codes of later editions that are one code of the 1992 edition, the one of CEPII BACI: two sides that use them do not stand apart there
ONE_IN_1992 = {"100111": "100110", "100119": "100110", "100191": "100190", "100199": "100190"}


def shared(seller, buyer):
    """What both sides of a pair declare under the same codes, as a share of the smaller declaration: 0 when each has its own codes, 1 when they use the same ones. ``seller``
    and ``buyer`` are {code: kt}; None when one of them has no code."""
    sides = []
    for codes in (seller, buyer):
        of = {}
        for c, v in (codes or {}).items():
            of[ONE_IN_1992.get(c, c)] = of.get(ONE_IN_1992.get(c, c), 0.0) + v
        sides.append(of)
    least = min(sum(of.values()) for of in sides)
    return sum(min(v, sides[1].get(c, 0.0)) for c, v in sides[0].items()) / least if least else None


def same_tonnes(procedures):
    """The two procedures of a declaration that hold the same tonnes, the larger first ("C01", "C06"), or None."""
    top = sorted(((c, v) for c, v in (procedures or {}).items() if c != NO_PROCEDURE), key=lambda x: (-x[1], x[0]))[:2]
    if len(top) < 2 or top[0][1] < FLOOR_KT / 2 or top[0][1] - top[1][1] > SAME * top[0][1]:
        return None
    return top[0][0], top[1][0]


# ------------------------------------------------------------------------------------------------------------------ the cache
_DOC = {}


def load(path=CACHE_FILE):
    """The tracked cache: {"source", "credit", "url", "unit", "years": {"2024": {...}}}, read once."""
    if path not in _DOC:
        with open(path, encoding="utf-8") as f:
            _DOC[path] = json.load(f)
    return _DOC[path]


def cases(block):
    """The rows of a year of the cache as {(side, country, group): {column: value}}."""
    return {tuple(r[:3]): dict(zip(block["columns"], r)) for r in block["cases"]}


def _reviewed(block, part, side, c, g):
    return ((block[part].get(c) or {}).get(side) or {}).get(g) or {}


def partners_of(block, side, c, g):
    """The partners of a reviewed cargo of a year of the cache, in its order: {partner: {column: value}}; {} for a cargo that was not reviewed. `theirs` (kt) is None where
    the partner declares no tonnage; `theirs_usd` (million USD) is then what it declares in value alone, 0 where its data of the year have nothing, None where UN Comtrade has
    no data of it for the year. A value that the partner declares under the heading of the cargo and none of its six-digit codes has that heading in `theirs_heading`."""
    return {r[0]: dict(zip(block["detailColumns"], r)) for r in _reviewed(block, "detail", side, c, g)}


def values_of(block, side, c, g):
    """The declared value of a reviewed cargo by customs procedure, million USD: {"C03": 2073.5, "C06": 2048.3}; {} for a cargo that was not reviewed."""
    return _reviewed(block, "values", side, c, g)


def others_of(block, side, c, g):
    """The partners of a reviewed cargo whose other pairs the customs file held well above both declarations when the reading was made: {partner: {"declared": the kt that it
    declares with all countries, "pairs": [[the other country, kt that the partner declares, kt that the other country declares]]}}."""
    return _reviewed(block, "others", side, c, g)


def pairs_of(block):
    """The pairs of a year of the cache that check K16 looks at, in its order: {(group, origin, destination): {column: value}}. `customs` is the tonnage of the customs file when
    the reading was made, `seller` and `buyer` what the two countries declare (kt), each with its codes ({code: kt}, the headings where the cargo was read by heading) and with
    whether UN Comtrade estimated its weight. {} for a year read without them."""
    return {tuple(r[:3]): dict(zip(block["pairColumns"], r)) for r in block.get("pairs") or []}


def goods_of(block, c):
    """The declared value of all goods of a country whose cargoes are reviewed, million USD: {"imports": {"C00": the total, "C01": ...}, "exports": {...}}."""
    return block["goods"].get(c) or {}
