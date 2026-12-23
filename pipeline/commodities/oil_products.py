"""
Products by country of the Refined products page: data/commodities/products/refined-products.json.

    demand   the 25 largest consumers of oil and the world, by product (EIA International Energy Data, annual, thousand barrels per day)

The file is read by the page when it opens (web/src/components/ProductBalance.tsx); no other page asks for it. It is built here and
written by build_commodities.py (build_and_write) or by this script's command line, which needs neither raw/ nor the network:

    .venv/bin/python -I pipeline/commodities/oil_products.py

A block whose input is absent (no `Eia` instance: a tree without raw/) keeps the block of the file already written, so that a run
without raw/ never drops one. Every block is a function of the context `Ctx` (the EIA reading, the page's `exports` table, the root
of the repository, the warnings of the build) registered in BLOCKS; a new block is one more line of that list, never a reorder.

The module has no network code and does not import build_commodities.py: the warnings go back to the caller, which prints them.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FILE = os.path.join("data", "commodities", "products", "refined-products.json")
ID = "refined-products"
SOURCE = "eia-intl"

# The atlas's grouping of the products, which the file says ("Atlas grouping"): it is the atlas's own, not a figure of any source.
# clean = motor gasoline, jet fuel and kerosene, gas oil and diesel; dirty = fuel oil; naphtha, LPG and other products are in neither group.
GROUPING = "Atlas grouping"
PRODUCTS = [
    {"k": "gasoline", "name": "Motor gasoline", "g": "clean"},
    {"k": "naphtha", "name": "Naphtha", "g": "other"},
    {"k": "jet", "name": "Jet fuel and kerosene", "g": "clean"},
    {"k": "gasoil", "name": "Gas oil and diesel", "g": "clean"},
    {"k": "fueloil", "name": "Fuel oil", "g": "dirty"},
    {"k": "lpg", "name": "LPG", "g": "gas"},
    {"k": "other", "name": "Other products", "g": "other"},
]

# Demand by product: the series of EIA's international file, (family, unit) as the `Eia` class of build_commodities.py keys them.
# Jet fuel and kerosene are two EIA series (63-2 and 64-2) that the table adds; EIA has no series for naphtha (where it is counted, EIA
# does not say: the atlas says no more); the total is EIA's "petroleum and other liquids consumption" (all liquids).
DEMAND_KEYS = {
    "gasoline": [("62-2", "TBPD")],
    "jet": [("63-2", "TBPD"), ("64-2", "TBPD")],
    "gasoil": [("65-2", "TBPD")],
    "fueloil": [("66-2", "TBPD")],
    "lpg": [("67-2", "TBPD")],
    "other": [("68-2", "TBPD")],
    "total": [("5-2", "TBPD")],
}
DEMAND_COLS = ["gasoline", "jet", "gasoil", "fueloil", "lpg", "other", "total"]
# what each series of a column that adds several is, for the note of a row whose figure leaves one out (PRODUCTS names only the pair)
SERIES_WORDS = {"63-2": "jet fuel", "64-2": "kerosene"}
# Atlas assumptions: the table lists the 25 largest consumers, and keeps a row whose products add up to its total within 0.5%
# (the series are rounded by EIA and a country may leave a product out; a row that disagrees by more is left out and warned about).
DEMAND_ROWS = 25
TOLERANCE = 0.005

DEMAND_NOTE = (
    "annual consumption in thousand barrels per day, as EIA gives it (no conversion); jet fuel and kerosene are two EIA series added, and a country that "
    "reports one of them only shows that one; a product with no series for a country is no figure; the products of each row add up to its total (all liquids) "
    f"to within {TOLERANCE:.1%}, and a row that does not is left out; EIA does not say what 'other' holds"
)


class Ctx:
    """What every block function receives: `eia` the `Eia` instance of build_commodities.py or None, `exports` the page's `exports` table or
    None, `root` the repository root, `warnings` the list the build appends its lines to."""

    def __init__(self, eia=None, exports=None, root=ROOT):
        self.eia, self.exports, self.root, self.warnings = eia, exports, root, []


def _r1(v):
    return None if v is None else round(v, 1)


def left_out_note(year, negative, added):
    """The note of a row for a column that adds several series when one is below zero: `negative` the (series id, value) pairs that are not used,
    `added` the ids of the series that the figure does add."""
    said = "; ".join(f"EIA's {SERIES_WORDS[s]} series ({s}) is {'below zero' if round(v, 2) == 0 else f'{v:.2f} kb/d'} for this country in {year}" for s, v in negative)
    names = " and ".join(SERIES_WORDS[s] for s in added)
    end = f"this figure is {names}{' alone' if len(added) == 1 else ''}" if added else "there is no figure"
    return f"{said}; a figure of zero or less is not used, so {end}."


def demand_block(ctx):
    """The demand table of the latest year every series has, or None without an `Eia` instance."""
    eia = ctx.eia
    if eia is None:
        return None
    keys = [k for ks in DEMAND_KEYS.values() for k in ks]
    y = eia.latest_year(*keys)
    # the countries of the helper: it drops the regions of the file and maps the codes of the atlas
    value = {col: [dict(eia.country_values(k, y)) for k in ks] for col, ks in DEMAND_KEYS.items()}
    total = value["total"][0]
    # a column that adds several series says on the row which one the helper did not use: a value below zero (a zero changes no sum)
    below = {col: [dict(eia.country_below_zero(k, y)) for k in ks] for col, ks in DEMAND_KEYS.items() if len(ks) > 1}

    def of(col, code):
        """The product of a country: the sum of the series that exist, None when none does (Mexico has 63-2 and no 64-2: its jet is 63-2 alone)."""
        got = [d[code] for d in value[col] if code in d]
        return sum(got) if got else None

    rows = []
    for code in sorted(total, key=lambda c: (-total[c], c)):
        v = {col: of(col, code) for col in DEMAND_COLS[:-1]}
        have = sum(x for x in v.values() if x is not None)
        gap = have - total[code]
        if abs(gap) > TOLERANCE * total[code]:
            ctx.warnings.append(f"products by country: {code} left out of the demand table, its products add up to {have:,.1f} kb/d against a total of {total[code]:,.1f} ({gap / total[code]:+.2%})")
            continue
        v["total"] = total[code]
        notes = {}
        for col, got in below.items():
            negative = [(k[0], d[code]) for k, d in zip(DEMAND_KEYS[col], got) if code in d]
            if negative:
                notes[col] = left_out_note(y, negative, [k[0] for k, d in zip(DEMAND_KEYS[col], value[col]) if code in d])
        rows.append({"c": code, "v": {col: _r1(v[col]) for col in DEMAND_COLS}, **({"n": notes} if notes else {})})
        if len(rows) == DEMAND_ROWS:
            break
    # the world is EIA's own figure of each series, never the sum of the rows
    world = {}
    for col, ks in DEMAND_KEYS.items():
        got = [eia.s[k]["WORL"][y] for k in ks if y in eia.s[k].get("WORL", {})]
        world[col] = _r1(sum(got)) if got else None
    return {"s": SOURCE, "y": y, "u": "kb/d", "cols": DEMAND_COLS, "series": {col: [k[0] for k in ks] for col, ks in DEMAND_KEYS.items()},
            "n": DEMAND_NOTE, "world": world, "rows": rows}


# the blocks of the file, in order: (key of the file, function(ctx)); a function returns None when its input is absent
BLOCKS = [("demand", demand_block)]


def _previous(root):
    try:
        with open(os.path.join(root, FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def assemble(ctx):
    """(the document, {key: 'built' | 'kept' | 'absent'}): a block whose function returns None keeps the block of the file already written."""
    before = _previous(ctx.root)
    doc = {"id": ID, "grouping": GROUPING, "products": PRODUCTS}
    how = {}
    for key, fn in BLOCKS:
        block = fn(ctx)
        if block is not None:
            doc[key], how[key] = block, "built"
        elif key in before:
            doc[key], how[key] = before[key], "kept"
        else:
            how[key] = "absent"
    return doc, how


def build(eia=None, exports=None, root=ROOT):
    """The whole document of the products file."""
    return assemble(Ctx(eia, exports, root))[0]


def render(doc):
    """The text of the file: the call that build_commodities.py writes its page files with."""
    return json.dumps(doc, indent=1, ensure_ascii=False)


def write(doc, root=ROOT):
    """Write the file; nothing is written when the bytes would be the same. True when the file changed."""
    path = os.path.join(root, FILE)
    text = render(doc)
    try:
        with open(path, "rb") as f:
            if f.read() == text.encode("utf-8"):
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
    return True


def build_and_write(eia, exports, root=ROOT):
    """(the lines to print, the warnings of the build)."""
    ctx = Ctx(eia, exports, root)
    doc, how = assemble(ctx)
    lines = []
    for key, _ in BLOCKS:
        block = doc.get(key)
        if how[key] == "absent":
            lines.append(f"{key}: none (no raw, no earlier file)")
            continue
        n = len(block.get("rows", []))
        lines.append(f"{key}: {n} rows, {block.get('y')} ({'built' if how[key] == 'built' else 'kept: no raw'})")
    lines.append(f"{FILE}: {'written' if write(doc, root) else 'unchanged'}")
    return lines, ctx.warnings


def main():
    lines, warnings = build_and_write(None, None, ROOT)
    for line in lines:
        print(line)
    for w in warnings:
        print("WARN:", w)


if __name__ == "__main__":
    main()
