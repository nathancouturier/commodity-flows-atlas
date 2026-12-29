"""
Metals pages built from tables that are already on disk (audit M-017, M-018, A-013, A-014, C-043).

    called once by build_commodities.main() after every commodity table is built:  metal_pages(B, docs, us, baci, index)

  * apparent consumption of refined copper, primary aluminium and crude steel, as an Atlas estimate: production plus imports
    minus exports of the same product and year (apparent_consumption), and the apparent consumption the USGS file states for
    the United States, and its net import reliance (published figures, `us` of the commodity file);
  * concentration of every table with a world total: share of the first country, of the first three, Herfindahl index;
  * the customs value and unit value of the rows of the trade tables (`usd`, `uv`);
  * the six-digit split of refined copper (HS 7403 against 7402) and of unwrought aluminium (HS 760110 against 760120),
    from pipeline/cache/baci_hs6_detail.csv.gz (pipeline/trade/extract_hs6_detail.py);
  * short notes on the rows of exporters that the USGS tables do not name as producers;
  * the iron content tables that USGS publishes for iron ore.

The helpers that need no file (herfindahl, concentration, unit_value, apparent_consumption) are pure and tested
(pipeline/tests/test_metals.py). `B` is the module of build_commodities, passed in because it cannot be imported from here.
"""
import json
import math
import os
import re
from collections import defaultdict

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
HS6_DETAIL = os.path.join(ROOT, "pipeline", "cache", "baci_hs6_detail.csv.gz")

UNIT_VALUE_MAX_EST = 0.10  # a row with this share of its tonnage or more estimated from the declared value shows no unit value


def sig(v, digits=3):
    if not v:
        return v
    r = round(v, digits - 1 - int(math.floor(math.log10(abs(v)))))
    return int(r) if abs(r) >= 10 ** (digits - 1) else r


def _n(v, digits=3):
    """A figure with thousands separators and `digits` significant digits at most: 1,234 -> 1,230; 0.4567 -> 0.457."""
    r = sig(v, digits)
    return f"{r:,}" if isinstance(r, int) or abs(r) >= 1000 else f"{r:g}"


# ---------------------------------------------------------------- pure helpers
def herfindahl(shares):
    """Herfindahl-Hirschman index of shares given as fractions of one total: the sum of the squares of the percentages.
    It runs from near 0 (very many equal-sized countries) to 10,000 (one country holds everything)."""
    return sum((100.0 * s) ** 2 for s in shares)


def concentration(table):
    """Share of the first country, of the first three and Herfindahl index of a table of countries, on the table's own world total
    (the sum its shares use). Computed on every country of the table; the source's "Other countries" line is several countries and
    is not counted, so the index is a lower bound where the line is large (`cov`: the share of the total the countries cover).
    `est` when the table or a row is an Atlas estimate. None for a table without a world total."""
    rows, world = table.get("rows") or [], table.get("world")
    if not rows or not world or world != world:
        return None
    sh = sorted(((r["c"], r["v"] / world) for r in rows), key=lambda x: -x[1])
    hhi = herfindahl(s for _, s in sh)
    out = {"top1": {"c": sh[0][0], "p": round(sh[0][1], 4)}, "top3": round(sum(s for _, s in sh[:3]), 4), "hhi": round(hhi),
           "eq": round(10000 / hhi, 1) if hhi else None, "k": len(sh), "cov": round(sum(s for _, s in sh), 4)}
    if table.get("est") or any(r.get("est") for r in rows) or (table.get("s") == "atlas" and str(table.get("n", "")).startswith("Atlas estimate")):
        out["est"] = True
    return out


def _digits(x):
    """Digits of a whole figure: 22 -> 2, 535,511 -> 6 (a figure under 1 counts for one)."""
    return len(str(int(round(x)))) if x >= 1 else 1


def unit_value(usd_thousand, tonnes, est_share=0.0):
    """USD per tonne of a customs value in thousand USD and a tonnage (both unrounded), to three significant digits at most: customs
    give whole tonnes and whole thousands of USD, so a row of 22 t or of 5 thousand USD carries fewer digits than that and shows
    fewer. None where 10% or more of the tonnage is an Atlas estimate: the declared value was used to compute it, so the quotient
    would only return the reference unit value of the estimate."""
    if est_share >= UNIT_VALUE_MAX_EST or not tonnes or tonnes <= 0 or not usd_thousand or usd_thousand <= 0:
        return None
    return sig(float(usd_thousand) * 1000 / float(tonnes), min(3, _digits(tonnes), _digits(usd_thousand)))


def apparent_consumption(production, imports, exports):
    """Production plus imports minus exports, by country. Each argument is {iso: value} in one unit. A country enters when it has
    the three terms and the result is positive. -> (rows [(iso, value, (production, imports, exports))] largest first,
    missing [iso: a term is missing], negative [iso])."""
    rows, missing, negative = [], [], []
    for c in sorted(production):
        if c not in imports or c not in exports:
            missing.append(c)
            continue
        v = production[c] + imports[c] - exports[c]
        if v > 0:
            rows.append((c, v, (production[c], imports[c], exports[c])))
        else:
            negative.append(c)
    rows.sort(key=lambda r: -r[1])
    return rows, missing, negative


# ---------------------------------------------------------------- USGS figures of the United States
US_NAMES = {  # atlas id -> (salient statistics names of the USGS file, names of Fig2 "net import reliance")
    "iron-ore": (["Iron Ore"], []), "steel": (["Iron And Steel"], []), "copper": (["Copper"], ["COPPER, refined"]),
    "aluminium": (["Aluminum"], ["ALUMINUM"]), "bauxite": (["Bauxite", "Alumina"], ["BAUXITE", "ALUMINA"]), "nickel": (["Nickel"], ["NICKEL"]),
    "zinc": (["Zinc"], ["ZINC, refined"]), "lead": (["Lead"], ["LEAD, refined"]), "tin": (["Tin"], ["TIN, refined"]),
    "lithium": (["Lithium"], ["LITHIUM"]), "cobalt": (["Cobalt"], ["COBALT"]), "rare-earths": (["Rare Earths"], ["RARE EARTHS, compounds and metals"]),
    "manganese": (["Manganese"], ["MANGANESE"]), "gold": (["Gold"], []), "silver": (["Silver"], ["SILVER"]),
    "pgm": (["Platinum", "Palladium"], ["PLATINUM", "PALLADIUM"]),
    # the metal bulks (A-010): the United States figures of the USGS file, where it has them (scrap: the only figures it gives of scrap)
    "chromium": (["Chromium"], ["CHROMIUM, all forms"]), "ferrous-scrap": (["Iron And Steel Scrap"], []),
    # molybdenum (no net import reliance line in the file) and natural graphite
    "molybdenum": (["Molybdenum"], []), "graphite": (["Graphite (Natural)"], ["GRAPHITE (NATURAL)"]),
}
US_UNIT = {"thousand metric tons": "kt", "metric tons": "t", "million metric tons": "Mt", "kilograms": "kg"}
_USGS_CACHE = {}


def _usgs_all(path):
    if path not in _USGS_CACHE:
        d = pd.read_csv(path, encoding="latin-1", dtype=str)
        _USGS_CACHE[path] = d[d["Section"].str.contains("Salient", na=False)].copy()
    return _USGS_CACHE[path]


def _num(v):
    v = (v or "").replace(",", "").strip()
    return float(v) if re.fullmatch(r"\d+(\.\d+)?", v) else None


def us_consumption(path, names, years):
    """The apparent consumption of the United States that the USGS file states (lines 'Consumption ... apparent'), for each year
    of `years`. A value USGS withholds (W) is not a figure and is left out. -> [{label, u, vals: [{y, v, est}], n}]"""
    d = _usgs_all(path)
    d = d[d["Commodity"].isin(names) & (d["Statistics"] == "Consumption") & d["Statistics_detail"].str.contains("pparent", na=False)]
    out = []
    for (com, det, unit), g in d.groupby(["Commodity", "Statistics_detail", "Unit"], sort=False):
        vals, note = [], ""
        for _, r in g.sort_values("Year", kind="stable").iterrows():
            v = _num(r["Value"])
            if v is None or int(r["Year"]) not in years:
                continue
            n = r["Notes"] if isinstance(r["Notes"], str) else ""
            vals.append({"y": int(r["Year"]), "v": v, "est": n.startswith("Estimated")})
            note = n.replace("Estimated. -- ", "").replace("Estimated.", "").replace("\x96", "-").replace("\x80\x93", "-").strip() or note
        if vals:
            out.append({"label": det if len(names) == 1 else f"{com}: {det}", "u": US_UNIT.get(unit, unit), "vals": vals, **({"n": note} if note else {})})
    return out


def us_reliance(fig2_path, names):
    """Net import reliance of the United States as USGS publishes it (Fig2 of the Mineral Commodity Summaries), with its main
    import sources. The percentage is kept as published (">75", "57"). The year of the percentage and the period of the sources are
    read from the names of the file's columns (Net_Import_Reliance_pct_2025, Major_Import_Sources_2021_24)."""
    import csv
    out = []
    with open(fig2_path, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        pct_col = next((c for c in rd.fieldnames if re.fullmatch(r"Net_Import_Reliance_pct_\d{4}", c)), None)
        src_col = next((c for c in rd.fieldnames if re.fullmatch(r"Major_Import_Sources_\d{4}_\d{2}", c)), None)
        if not pct_col:
            raise SystemExit(f"{fig2_path}: no column Net_Import_Reliance_pct_<year>: the file's layout changed")
        by = {r["Commodity"].strip(): r for r in rd}
    year = int(pct_col[-4:])
    period = None
    if src_col:
        a, b = src_col.split("_")[-2:]
        period = f"{a} to {a[:2]}{b}"
    for n in names:
        r = by.get(n)
        if not r:
            continue
        pct = r[pct_col].strip()
        srcs = r[src_col].strip() if src_col else ""
        out.append({"what": n[:1] + n[1:].lower() if n.isupper() or n.split(",")[0].isupper() else n, "pct": pct, "y": year,
                    **({"src": srcs, "srcYears": period} if srcs not in ("", "NA") else {}),
                    **({"n": r["Notes"].strip()} if r.get("Notes") else {})})
    return out


# ---------------------------------------------------------------- six-digit split of a group
SPLITS = {  # group -> {derived group: (hs6 codes, label)}
    "copper-refined": {"copper-7403": (("740311", "740312", "740313", "740319"), "refined copper (HS 7403)"),
                       "copper-7402": (("740200",), "unrefined copper, anodes and blister (HS 7402)")},
    "aluminium": {"aluminium-760110": (("760110",), "unwrought aluminium, not alloyed (HS 760110)"),
                  "aluminium-760120": (("760120",), "unwrought aluminium alloys (HS 760120)")},
    # the dried pulses by kind (audit M-023): the six-digit rows of HS 0713 are the kinds the customs code names
    "pulses": {"pulses-peas": (("071310",), "dried peas (HS 071310)"),
               "pulses-chickpeas": (("071320",), "dried chickpeas (HS 071320)"),
               "pulses-beans": (("071331", "071332", "071333", "071339", "071350"),
                                "dried beans, with broad and horse beans (HS 071331 to 071339, 071350)"),
               "pulses-lentils": (("071340",), "dried lentils (HS 071340)"),
               "pulses-other": (("071390",), "other dried pulses (HS 071390)")},
}
# page-table key stem and name in the titles of each kind of pulse
PULSE_KINDS = {"pulses-peas": ("peas", "Dried peas"), "pulses-chickpeas": ("chickpeas", "Dried chickpeas"),
               "pulses-beans": ("beans", "Dried beans"), "pulses-lentils": ("lentils", "Dried lentils"),
               "pulses-other": ("other-pulses", "Other dried pulses")}


def derive_groups(baci, B, path=HS6_DETAIL):
    """Adds to baci.df the groups of SPLITS: each pair of the cleaned frame is split between the codes by the shares of the raw
    six-digit rows of the same pair and year (tonnes; value for the value), so that the atlas's cleaning rules are kept.
    -> the years the split covers (empty when the extract is absent)."""
    if not os.path.exists(path):
        return []
    h = pd.read_csv(path, dtype={"hs6": str})
    h = h[h["o"].notna() & h["d"].notna()].copy()
    for c in ("o", "d"):
        h[c] = h[c].replace(B.BACI_OVERRIDE)  # BACI's "Other Asia, nes" is read as Taiwan, as the cleaned frame has it
    frames, years = [], set()
    for g, subs in SPLITS.items():
        x = h[h["group"] == g]
        if x.empty:
            continue
        key = ["year", "o", "d"]
        tot = x.groupby(key)[["t", "usd"]].sum().rename(columns={"t": "tt", "usd": "tv"})
        parent = baci.df[(baci.df["group"] == g) & baci.df["year"].isin(x["year"].unique())]
        for sg, (codes, _) in subs.items():
            part = x[x["hs6"].isin(codes)].groupby(key)[["t", "usd"]].sum()
            m = parent.join(part.rename(columns={"t": "pt", "usd": "pv"}), on=key).join(tot, on=key)
            fv = (m["pv"] / m["tv"]).where(m["tv"] > 0)
            ft = (m["pt"] / m["tt"]).where(m["tt"] > 0).fillna(fv).fillna(0.0)
            fv = fv.fillna(ft).fillna(0.0)
            keep = (ft > 0) | (fv > 0)
            n = m[keep].copy()
            n["group"] = sg
            for c in ("t", "t0", "t_est", "t0_est", "t_susp"):
                if c in n:
                    n[c] = n[c] * ft[keep]
            n["usd"] = n["usd"] * fv[keep]
            frames.append(n[baci.df.columns])
        years |= set(int(y) for y in x["year"].unique())
    if frames:
        baci.df = pd.concat([baci.df] + frames, ignore_index=True)
    return sorted(years)


# ---------------------------------------------------------------- the pages
CONSUMPTION = {  # id -> (USGS production table, trade source, words)
    "copper": dict(prod=("Copper", "Refinery production", 1.0, "kt Cu"), prod_label="refined copper production, primary and secondary (USGS)",
                   trade=("copper-7403", "refined copper (HS 7403)"), unit="kt", basis="refined copper, apparent consumption",
                   title="Apparent consumption — refined copper, {y} (Atlas estimate)", what="refined copper",
                   caveat="Trade is refined copper only (HS 7403, cathodes and refined forms); HS 7402, unrefined copper and anodes that refineries import, is left out. "
                          "Refinery output counts primary and secondary refined copper, trade in scrap is not known."),
    "aluminium": dict(prod=("Aluminum", "Smelter production", 1.0, "kt"), prod_label="primary aluminium smelter production (USGS)",
                      trade=("aluminium", "unwrought aluminium (HS 7601)"), unit="kt", basis="primary aluminium and unwrought trade, apparent consumption",
                      title="Apparent consumption — primary aluminium and unwrought trade, {y} (Atlas estimate)", what="primary aluminium",
                      caveat="Trade is unwrought aluminium, alloyed or not (HS 7601), which includes alloys made from scrap; production is primary smelter output only. "
                             "The result is smelter output plus net trade in unwrought metal, not the use of primary metal alone."),
    # the product of the bauxite page whose production and trade are in one unit: alumina (the ore is tried and not built, METHODOLOGY section 10)
    "bauxite": dict(prod=("Alumina", "Alumina, refinery production", 1e-3, "Mt"), prod_label="alumina refinery production, calcined-equivalent weight (USGS)",
                    trade=("alumina", "alumina (HS 281820)"), unit="Mt", ulabel="Mt alumina", basis="alumina, apparent consumption",
                    title="Apparent consumption — alumina, {y} (Atlas estimate)", what="alumina", us_label="Alumina",
                    caveat="Trade is alumina (HS 281820, gross weight), which includes alumina sold for chemicals and other non-metallurgical uses; production is USGS "
                           "alumina refinery output in calcined-equivalent weight. The result is alumina taken up by smelters and chemical plants, not metal."),
    "steel": dict(prod=("Iron And Steel", "Raw steel", 1.0, "Mt"), prod_label="raw steel production (USGS)",
                  trade=("steel", "steel products, HS 72 without 7201 to 7205"), unit="Mt", basis="crude steel and steel products, apparent consumption",
                  title="Apparent consumption — crude steel and steel products, {y} (Atlas estimate)", what="steel",
                  caveat="Production is crude steel; trade is steel products in product weight, which the atlas does not convert to crude-steel equivalent "
                         "(it has no conversion read on a page). Trade between EU member states is counted."),
}


def _tab(d, key):
    t = d.get(key)
    return t if isinstance(t, dict) else next((x["table"] for x in d.get("extra") or [] if x["key"] == key), None)


def customs_by_country(B, baci, g, side):
    """{iso: (tonnes, tonnes that are an Atlas estimate)} of one side of a group, unrounded, for the countries of the atlas, as the
    ranked tables count them. A country with no flow in the extract (flows below 1,000 t and 1 million USD are not in it) has no entry."""
    d = baci.group(g)
    col = "o" if side == "exports" else "d"
    out = {}
    for code, r in d.groupby(col).agg(t=("t", "sum"), te=("t_est", "sum")).iterrows():
        iso = None if code in B.EXTRA_CODES else baci.iso(code)
        if iso and r["t"] > 0:
            t0, e0 = out.get(iso, (0.0, 0.0))
            out[iso] = (t0 + float(r["t"]), e0 + float(r["te"]))
    return out


def no_row_words(missing, imports, exports, name):
    """What is missing for the countries USGS names that have no consumption row for want of a customs row: -> text or ''."""
    no_i = [c for c in missing if c not in imports and c in exports]
    no_e = [c for c in missing if c in imports and c not in exports]
    both = [c for c in missing if c not in imports and c not in exports]
    names = lambda l: ", ".join(name(c) for c in sorted(l, key=name))
    parts = ([f"no import row: {names(no_i)}"] if no_i else []) + ([f"no export row: {names(no_e)}"] if no_e else []) + \
            ([f"no import and no export row: {names(both)}"] if both else [])
    return "; ".join(parts)


def left_out_words(listed, missing, gap, negative):
    """The sentence that says how many countries USGS names are left out of an apparent-consumption table and why: `listed` countries have a
    production figure, `missing` of them have no customs row (`gap` says which, or ''), `negative` is the list of the names of those whose
    result is negative. One is "1 of them is left out", any other count "N of them are left out"; with none the clause is as it always was."""
    verb = lambda n: "is" if n == 1 else "are"
    return (f"Only the countries for which USGS gives production are listed ({listed}); this is not a ranking of the world's consumers. "
            f"{missing} of them {verb(missing)} left out for want of a customs row" + (f" ({gap}): the extract omits flows below 1,000 t and 1 million USD, "
            "so this is a small flow or none, not a gap in USGS production, and it is not counted as zero" if missing else "")
            + f"; {len(negative)} {verb(len(negative))} left out because the result is negative" + (f" ({', '.join(negative)})" if negative else "") + ".")


def not_listed(production, imports, exports, k=6):
    """The largest countries that have customs rows and no USGS production line, by net imports (imports minus exports, tonnes of the
    same product and year): [(iso, net)] largest first, net positive only. Their production is not known, and is not counted as zero
    in any table: this is the customs part of their apparent consumption, which is at least this much."""
    out = [(c, imports.get(c, 0.0) - exports.get(c, 0.0)) for c in sorted(set(imports) | set(exports)) if c not in production]
    return sorted((x for x in out if x[1] > 0), key=lambda x: (-x[1], x[0]))[:k]  # equal net: the code, never the order of a set


def world_words(B, world, published, world_sum, other, y, u, wnote=None):
    """What the world total of an apparent-consumption table is, for its note: USGS's own total of the product, or, where `world_sum` is set, the
    sum of USGS's lines (`other`: an 'Other countries' line is one of them). USGS's total stands beside the sum, with the size of the gap, where
    the two print different figures, and is not printed a second time where they print the same one. No reason is offered for a gap: what the
    file notes on its world line (`wnote`) is said, and where it notes nothing, that."""
    if not world_sum:
        return f"USGS's world total of the same product in {y} ({B._nf(published)} {u})"
    lines = "country lines" + (" and its 'Other countries' line" if other else "")
    total = ""
    if published is not None and B._nf(published) == _n(world):
        total = ", which is also USGS's world total"
    elif published is not None:
        reason = f"; the note on that line: {wnote.rstrip('. ')}" if wnote else ", and its table gives no reason"
        total = (f"; USGS prints a world total of {B._nf(published)} {u}, which is {abs(published / world - 1):.1%} "
                 f"{'more' if published > world else 'less'} than its lines add to{reason}")
    return f"the sum of USGS's {lines} for the same product in {y} ({_n(world)} {u}{total})"


def consumption_tables(B, docs, us, baci):
    """Apparent consumption of the three products. Returns a report {id: (n listed, n missing, n negative)}.
    Imports and exports are summed from the cleaned customs frame in full precision (not from the rounded tables), so that no country
    is lost to a rounding and the figures reproduce by hand."""
    report = {}
    USGS = f"USGS MCS {B.USGS_EDITION}"
    y = str(B.BACI_YEAR)
    if str(int(B.USGS_YEAR) - 1) != y:  # USGS and customs year must be the same year
        return report
    for cid, spec in CONSUMPTION.items():
        d = docs.get(cid)
        if not d:
            continue
        com, det, fac, pu = spec["prod"]
        t = us.table(com, det, year=y, factor=fac)
        prod = dict(t["rows"])
        g, trade_label = spec["trade"]
        if g == "copper-7403" and baci.group(g).empty:  # the six-digit extract is absent: refined copper cannot be told from HS 7402
            continue
        ex_t, im_t = customs_by_country(B, baci, g, "exports"), customs_by_country(B, baci, g, "imports")
        if not ex_t or not im_t:
            continue
        u = spec["unit"]
        per = {"kt": 1e3, "Mt": 1e6}[u]  # tonnes in one unit of the table
        world = us.ranked(com, det, pu, fac, spec["prod_label"], year=y)[0]["world"]
        # the world of the shares is USGS's published total of the table read above, or else the sum of its lines (us.ranked): said from the two figures
        published = t["world"]
        world_sum = published is None or world != B.rnd(published)
        e = {c: v[0] / per for c, v in ex_t.items()}
        i = {c: v[0] / per for c, v in im_t.items()}
        rows, missing, negative = apparent_consumption(prod, i, e)
        est = lambda m, c: m[c][1] >= 0.5 * m[c][0]  # as the ranked tables mark a row that is mostly an Atlas estimate
        out_rows = []
        for c, v, (p, imp, exp) in rows:
            note = (f"production {_n(p)} {u} ({USGS} {y}) + imports {_n(imp)} {u} - exports {_n(exp)} {u} (CEPII BACI {y})"
                    + ("; the tonnage of its exports or imports is itself an Atlas estimate from the declared value" if est(ex_t, c) or est(im_t, c) else ""))
            out_rows.append((c, v, "Atlas estimate: " + note, True))
        n = [f"Atlas estimate: apparent consumption of {spec['what']} in {y}, by country: production plus imports minus exports of the same product and year, in {u}. "
             f"Production: {spec['prod_label']}, {USGS} {y} column. Imports and exports: CEPII BACI {y}, {trade_label}, gross weight, "
             f"with the atlas's cleaning rules, summed before any rounding. {spec['caveat']} Stock changes are not known, so this is apparent consumption, not measured use."]
        gap = no_row_words(missing, i, e, B.cname)
        n.append(left_out_words(len(prod), len(missing), gap, [B.cname(c) for c in sorted(negative, key=B.cname)]))
        nl = not_listed(prod, i, e)
        if nl:
            n.append("Not listed because USGS names no production for them: the largest of them by customs net imports (imports minus exports) are "
                     + ", ".join(f"{B.cname(c)} {_n(v)} {u}" for c, v in nl)
                     + f". Their apparent consumption is that plus their own production, which USGS does not name (it may sit in its 'Other countries' line): "
                       "they are absent because the table needs a production figure, not because they consume less than the countries listed.")
        n.append(f"World: {world_words(B, world, published, world_sum, t['other'], y, u, t['wnote'])}: "
                 "trade nets out in the world, so apparent consumption of the world is its production apart from changes in stocks, which are not known. "
                 "The shares are computed on it, and 'Countries not listed' is the world total minus the countries listed.")
        tab = B.ranked(out_rows, int(y), "atlas", spec.get("ulabel", u), world=world, n=" ".join(n), digits=3)
        tab["est"] = True
        tab["norank"] = True
        tab["worldSrc"] = "usgs-mcs"
        if world_sum:
            tab["worldSum"] = True
        if published is not None and B.rnd(published) != tab["world"]:
            tab["worldPublished"] = B.rnd(published)  # USGS's own world total, where the three-digit world of the table is another figure
        B.set_basis(tab, spec["basis"])
        d["consumption"] = tab
        d.setdefault("labels", {})["consumption"] = spec["title"].format(y=y)
        report[cid] = (len(rows), len(missing), len(negative))
    return report


def us_blocks(B, docs, us):
    d_all = B.USGS_FILE
    fig2 = os.path.join(os.path.dirname(d_all), "MCS2026_Fig2_Net_Import_Reliance.csv")
    for cid, (names, rel) in US_NAMES.items():
        d = docs.get(cid)
        if not d:
            continue
        years = {int(B.USGS_YEAR) - 1, int(B.USGS_YEAR)}
        cons = us_consumption(d_all, names, years)
        reliance = us_reliance(fig2, rel) if os.path.exists(fig2) else []
        if cons or reliance:
            d["us"] = {"s": "usgs-mcs", **({"consumption": cons} if cons else {}), **({"reliance": reliance} if reliance else {})}
        # the Atlas estimate of the United States, beside the figure USGS states
        t = d.get("consumption")
        if t and cons and t.get("s") == "atlas":
            lab = CONSUMPTION.get(cid, {}).get("us_label")
            main = next((c for c in cons if c["label"].startswith(lab)), cons[0]) if lab else cons[0]
            y = str(B.BACI_YEAR)
            v = next((x for x in main["vals"] if str(x["y"]) == y), None)
            r = next((r for r in t["rows"] if r["c"] == "USA"), None)
            if v and r:
                r["n"] += f"; USGS states the apparent consumption of the United States for {y} as {_n(v['v'])} {main['u']} ({main['label']}; a different definition: see the United States block)"


def iron_content(B, docs, us):
    d = docs.get("iron-ore")
    if not d:
        return
    pairs = (("fe-production", "Iron ore producers — Mt of iron content, as published by USGS", "Mine production: Iron content", "production", "iron content of the mine production"),
             ("fe-reserves", "Iron ore reserves — Mt of iron content, as published by USGS", "Reserves (million metric tons): Iron content", "reserves", "iron ore reserves, iron content"))
    for key, title, det, kind, label in pairs:
        fac = 1e-3 if kind == "production" else 1.0
        t, _ = us.ranked("Iron Ore", det, "Mt Fe", fac, label, kind=kind)
        B.set_basis(t, "iron content")
        d.setdefault("extra", []).append({"key": key, "title": title, "table": t})


USGS_EXTRA = [  # USGS tables of the file that the page's own tables do not hold: one table of the extra list of the page each
    {"page": "aluminium", "key": "capacity", "title": "Primary aluminium smelter capacity at year-end — kt, as published by USGS",
     "commodity": "Aluminum", "detail": "Yearend capacity", "u": "kt", "factor": 1.0, "label": "primary aluminium smelter capacity, year-end",
     "rkind": "production", "basis": "year-end capacity"},
    {"page": "ferro-alloys", "key": "ferro-silicon-production", "title": "Ferrosilicon producers — kt, as published by USGS",
     "commodity": "Silicon", "detail": "Ferrosilicon", "u": "kt", "factor": 1.0, "label": "ferrosilicon production",
     "rkind": "production", "basis": "silicon content"},  # the file's own words: "Data in thousand metric tons, silicon content, unless otherwise specified"
    # the two tables that the production table of the platinum-group page adds up (the file is in kilograms, the tables in tonnes); the page reads these keys
    {"page": "pgm", "key": "platinum-production", "title": "Platinum mine production — t of platinum, as published by USGS",
     "commodity": "Platinum", "detail": "Mine production: Platinum", "u": "t", "factor": 1e-3, "label": "platinum mine production (kg converted to t)",
     "rkind": "production", "basis": "platinum content"},
    {"page": "pgm", "key": "palladium-production", "title": "Palladium mine production — t of palladium, as published by USGS",
     "commodity": "Palladium", "detail": "Mine production: Palladium", "u": "t", "factor": 1e-3, "label": "palladium mine production (kg converted to t)",
     "rkind": "production", "basis": "palladium content"},
]


def usgs_extra_tables(B, docs, us):
    """The tables of USGS_EXTRA, for the year of the edition (`B.USGS_YEAR`, read when the function runs: no year is typed here). A statistic that the file
    no longer holds under that name (Usgs.table stops the build with SystemExit) is a warning and the entry is skipped: a renamed
    statistic never stops the monthly rebuild."""
    for e in USGS_EXTRA:
        d = docs.get(e["page"])
        if not d:
            continue
        try:
            t, _ = us.ranked(e["commodity"], e["detail"], e["u"], e["factor"], e["label"], kind=e["rkind"], year=B.USGS_YEAR)
        except SystemExit as err:
            B.warn(f"{e['page']}/{e['key']}: the USGS table is not in the file, left out ({err})")
            continue
        B.set_basis(t, e["basis"])
        d.setdefault("extra", []).append({"key": e["key"], "title": e["title"], "table": t})


def hs_split_tables(B, docs, baci, years):
    """Unwrought aluminium by code (HS 760110 not alloyed, HS 760120 alloys): exporters and importers, and a note on the largest
    pairs; refined copper (HS 7403) against HS 7402 in a note of the copper page."""
    d = docs.get("aluminium")
    if not d or B.BACI_YEAR not in years:
        return
    extra = d.setdefault("extra", [])
    for sg, (codes, label) in SPLITS["aluminium"].items():
        for side, word in (("exports", "exporters"), ("imports", "importers")):
            t, _ = baci.ranked(sg, side, "Mt", 1e6, label)
            t.pop("_hist", None)
            t.pop("_hn", None)
            B.set_basis(t, "gross weight")
            extra.append({"key": f"{sg.split('-')[1]}-{side}", "title": f"Unwrought aluminium {word}: " + ("not alloyed (HS 760110)" if codes[0] == "760110" else "alloys (HS 760120)"), "table": t})
    a, b = (baci.group(sg)["t"].sum() / 1e6 for sg in SPLITS["aluminium"])
    d.setdefault("notes", []).append(
        f"Unwrought aluminium is two customs codes of nearly equal weight in {B.BACI_YEAR}: HS 760110, not alloyed, {a:.1f} Mt, and HS 760120, alloys, {b:.1f} Mt. "
        "Each pair of the main tables is split between them in proportion to the six-digit rows of the same pair (CEPII BACI); "
        "alloys include ingot made from scrap, so the second code is where recycled metal is traded.")
    c = docs.get("copper")
    if c:
        x7, x2 = (baci.group(sg)["t"].sum() / 1e6 for sg in ("copper-7403", "copper-7402"))
        c.setdefault("notes", []).append(
            f"The 'refined and blister copper' tables add HS 7403 (refined copper, {x7:.1f} Mt in {B.BACI_YEAR}) and HS 7402 (unrefined copper and anodes, {x2:.1f} Mt, "
            "the feed of refineries). The apparent consumption table uses HS 7403 only.")


def pulse_tables(B, docs, baci, years):
    """The dried pulses by kind (HS 0713): exporters and importers of peas, chickpeas, beans, lentils and the other pulses, each pair of
    the main tables split between the kinds by the six-digit rows of the same pair (derive_groups), and a note with the tonnes of each."""
    d = docs.get("pulses")
    if not d or B.BACI_YEAR not in years:
        return
    extra = d.setdefault("extra", [])
    for sg, (codes, label) in SPLITS["pulses"].items():
        stem, name = PULSE_KINDS[sg]
        for side, word in (("exports", "exporters"), ("imports", "importers")):
            t, _ = baci.ranked(sg, side, "Mt", 1e6, label)
            t.pop("_hist", None)
            t.pop("_hn", None)
            B.set_basis(t, "gross weight")
            extra.append({"key": f"{stem}-{side}", "title": f"{name} {word}", "table": t})
    tons = {sg: baci.group(sg)["t"].sum() / 1e6 for sg in SPLITS["pulses"]}
    parts = ", ".join(f"{PULSE_KINDS[sg][1].lower()} {v:.1f} Mt" for sg, v in tons.items())
    d.setdefault("notes", []).append(
        f"By kind, {B.BACI_YEAR} (CEPII BACI, the main tables' {sum(tons.values()):.1f} Mt split by the six-digit rows): {parts}. The kinds are the codes' own words: "
        "HS 071350 (broad and horse beans) is counted with the beans, and HS 071390 holds every pulse that has no code of its own.")


def add_values(B, docs, index):
    """`usd` (customs value, USD) and `uv` (USD per tonne) on the rows of the trade tables of the metals pages, from the declared values
    of the cleaned customs frame. A table that is not customs data, or a row whose tonnage is 10% or more estimated, has no unit value."""
    ids = [e["id"] for e in index if e.get("family") == "metals"]
    for cid in ids:
        d = docs.get(cid) or {}
        tabs = [d.get("exports"), d.get("imports")] + [x["table"] for x in d.get("extra") or []]
        for t in tabs:
            if not isinstance(t, dict) or "_usd" not in t:
                continue
            div = {"Mt": 1e6, "kt": 1e3, "t": 1.0}.get(t["u"])
            if not div:
                continue
            customs = t["s"] == "baci"  # a table of the atlas's own estimate (fine metal) shows the declared value and no unit value
            es = t.get("_es", {})
            # the unit value is the quotient of the unrounded value and tonnage (the table's tonnage is rounded to 4 decimals of its unit:
            # a row of 100 t is 0.0001 Mt), as the flows compute it
            tons = t.get("_t", {})
            for r in t["rows"]:
                usd = t["_usd"].get(r["c"])
                if usd is None:
                    continue
                r["usd"] = round(usd * 1000)
                uv = unit_value(usd, tons.get(r["c"], r["v"] * div), 1.0 if r.get("est") else es.get(r["c"], 0.0)) if customs else None
                if uv:
                    r["uv"] = uv
            if t.get("_usdw"):
                t["usd"] = round(t["_usdw"] * 1000)
                uv = None if t.get("_west") or not customs else unit_value(t["_usdw"], t.get("_tw", t["world"] * div))
                if uv:
                    t["uv"] = uv


# pairs of tables (exports, imports) of one product whose countries that both import and export it, in similar tonnages, get a note
HUB_PAIRS = {"iron-ore": ("exports", "imports"), "copper": ("exports", "imports", "refined-exports", "refined-imports"),
             "bauxite": ("exports", "imports"), "nickel": ("exports", "imports"),
             "zinc": ("exports", "imports"), "lead": ("exports", "imports"), "tin": ("exports", "imports"), "manganese": ("exports", "imports"),
             "cobalt": ("exports", "imports"), "aluminium": ("exports", "imports"), "chromium": ("exports", "imports")}
HUB_MIN_SHARE = 0.015  # of the table, on both sides
HUB_MIN_RATIO = 0.5    # the smaller of the two tonnages over the larger
ORE_WORDS = re.compile(r"\bores?\b|concentrates?|bauxite")


def hub_reading(cid, basis):
    """The possible reading of a trade that is as large in imports as in exports, in the words of what the table counts: ore or
    concentrate is bought, blended or shipped on; metal is bought, stored or shipped on."""
    if cid in ("iron-ore", "bauxite") or ORE_WORDS.search(basis or ""):
        return "ore or concentrate bought, blended or shipped on there rather than mined or used there"
    return "metal bought, stored or shipped on there rather than made or used there"


def hub_notes(B, docs):
    """A note on the rows of countries that both import and export the same product in similar tonnages (audit C-043: Switzerland, the
    Netherlands, Singapore, Malaysia): what the atlas's own tables show; a country named as a producer by the page's USGS tables is
    left out (a producer USGS does not name, such as Thailand for tin, is not: it carries the note). The cause (metal or ore bought,
    stored, blended or transhipped there) is a hypothesis. Rows that already carry such a note are left alone."""
    hint = "a possible reading, not established here"
    done = []
    for cid, (ek, ik, *more) in ((c, (k[0], k[1], *([k[2], k[3]] if len(k) > 2 else []))) for c, k in HUB_PAIRS.items()):
        d = docs.get(cid)
        if not d:
            continue
        # a country the page's USGS tables name as a producer makes the metal it trades: no note
        named = {r["c"] for k in ("production", "refinery") for r in (d.get(k) or {}).get("rows", [])}
        for e_key, i_key in [(ek, ik)] + ([(more[0], more[1])] if more else []):
            e, i = _tab(d, e_key), _tab(d, i_key)
            if not e or not i or not e.get("world") or not i.get("world"):
                continue
            im = {r["c"]: (rank, r) for rank, r in enumerate(i["rows"], 1)}
            for rank, r in enumerate(e["rows"][:15], 1):
                if r["c"] not in im or r["c"] in named:
                    continue
                irank, ir = im[r["c"]]
                lo, hi = sorted((r["v"], ir["v"]))
                if r["v"] / e["world"] < HUB_MIN_SHARE or ir["v"] / i["world"] < HUB_MIN_SHARE or lo / hi < HUB_MIN_RATIO:
                    continue
                if "possible reading" in (r.get("n") or "") or "possible reading" in (ir.get("n") or ""):
                    continue
                txt = (f"{B.cname(r['c'])} is both an exporter (rank {rank}, {_n(r['v'])} {e['u']}) and an importer (rank {irank}, {_n(ir['v'])} {i['u']}) of this product, "
                       f"in similar tonnages: part of its trade may be {hub_reading(cid, e.get('basis'))} ({hint})")
                r["n"] = B.joinn(r.get("n"), txt)
                ir["n"] = B.joinn(ir.get("n"), txt)
                done.append(f"{cid}/{e_key}/{r['c']}")
    return done


# A large importer that neither produces nor exports the product and receives it overland (review GNC3.3): Mozambique, which
# customs data record as the second importer of South African chromite and ferro-chromium. The hub rule above needs the country in
# the export table as well, so it never fires for it. The rule reads three things in the atlas's own files, and it states a
# reading, no figure and no cause:
#   - the country has at least TRANSIT_MIN_SHARE of the table's world imports, and no row in the page's production tables;
#   - it has no export line of note: under HUB_MIN_SHARE of the table's world exports, and under TRANSIT_MAX_EXPORT of its own imports;
#   - most of its imports in the pairs file of the group are overland (mode "land": the sea routes of the engine do not start or end there).
# The overland test is what keeps the rule off the importers that consume the product (Japan's coking coal, Morocco's ammonia and
# sulphur, which come by sea): "cargo in transit to a port" is a reading for goods that cross the country by land, not for those that land in it.
# It reads the tables of the groups the three commodity packages added: the main table of a page they added and the further tables of
# the pages they extended (EXTRA_GROUPS); the tables of the older groups are not touched.
TRANSIT_MIN_SHARE = 0.10
TRANSIT_MAX_EXPORT = 0.10
TRANSIT_LAND_SHARE = 0.5
# The rule is a detector: it finds the rows that fit the three tests, and prints a note only for the rows of this table, each reviewed
# against the files of the atlas (FNCD, D3). Two of the four rows it finds in the tables of this release are wrong readings: Saudi
# Arabia's imports of direct-reduced iron from Oman and Canada's imports of MAP from the United States are an overland delivery to a
# neighbour that uses the product, the plain reading, and nothing in the tables on disk tells them apart from Mozambique's. Those get no
# note and are listed in QA.md ("detected, no note"). (page, table key, country) -> the reason, written after reading each clause in the
# files: the product comes overland from South Africa, the first producer in the USGS table of the Chromium page; Mozambique has no line
# in that table. The country's own exports of the product are not in the reason: the note computes them from its row of the exporters table
# (FNCF, review GV6C.1: the note said "not an exporter" of a country that is in the table). test_fncd.py checks each clause against the pages.
TRANSIT_REVIEWED = {
    ("chromium", "imports", "MOZ"): (
        "the ore comes overland from South Africa, the first producer in the USGS table of this page, and Mozambique has no line in that table"),
    ("ferro-alloys", "imports", "MOZ"): (
        "the alloy comes overland from South Africa, the first producer of chromium ore in the USGS table of the Chromium page, and Mozambique has no "
        "line in that table"),
}
TRANSIT_REPORT = []  # the rows the rule found in the last transit_notes() call: (key, text, noted), for QA.md
TRANSIT_NEW_PAGES = ("sulphur", "npk", "barley", "sorghum", "sunflower", "pulses", "rapeseed", "ferrous-scrap", "pig-iron", "chromium",
                     "ferro-alloys", "molybdenum", "graphite")
PAIR_LAND = 3  # the mode code of a land pair in data/freight/pairs/<group>.json (sea, transit, mixed, land)


def _export_clause(e, v, imports):
    """What the exporters table of the page says of the country: no line, or its tonnes with its share of the world exports and of its own imports."""
    if not v > 0:
        return "no export line"
    kt = v * {"Mt": 1e3, "kt": 1.0}.get(e.get("u"), 1e3)
    pct = lambda x: f"{100 * x:.2f}%" if x < 0.01 else f"{100 * x:.1f}%"  # noqa: E731
    return (f"exports of {kt:,.0f} kt" if kt >= 10 else f"exports of {kt:.1f} kt") + f" ({pct(v / e['world'])} of the world exports, {pct(v / imports)} of its own imports)"


def _land_share(B, group, iso):
    """Share of the tonnes recorded into `iso` in the group's pairs file that move overland, or None without a pairs file."""
    path = os.path.join(B.DATA, "freight", "pairs", f"{group}.json")
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return None
    ix = {c: j for j, c in enumerate(doc["cols"])}
    rows = [r for r in doc["rows"] if r[ix["d"]] == iso]
    tot = sum(r[ix["kt"]] for r in rows)
    return sum(r[ix["kt"]] for r in rows if r[ix["m"]] == PAIR_LAND) / tot if tot else None


def _main_origin(B, group, iso):
    """(origin, its share of the tonnes recorded into `iso`, whether they move overland) of the largest origin in the pairs file, or None."""
    try:
        with open(os.path.join(B.DATA, "freight", "pairs", f"{group}.json"), encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return None
    ix = {c: j for j, c in enumerate(doc["cols"])}
    rows = [r for r in doc["rows"] if r[ix["d"]] == iso]
    tot = sum(r[ix["kt"]] for r in rows)
    if not tot:
        return None
    top = max(rows, key=lambda r: r[ix["kt"]])
    return top[ix["o"]], top[ix["kt"]] / tot, top[ix["m"]] == PAIR_LAND


def transit_notes(B, docs):
    """The rows of a large importer that has no production and no export line of the product and receives it overland, found by the
    detector; the rows of TRANSIT_REVIEWED get a note: what the customs data record, that these tonnes may be cargo in transit to a port and
    not the country's own use, and the reason of the review. Returns the rows that got a note; every detected row is in TRANSIT_REPORT."""
    done = []
    TRANSIT_REPORT.clear()
    for cid, d in docs.items():
        if not d:
            continue
        tabs = ([("imports", "exports", B.TRADE[cid][0])] if cid in TRANSIT_NEW_PAGES and cid in B.TRADE else []) + \
               [(f"{stem}-imports", f"{stem}-exports", g) for g, stem, *_ in B.EXTRA_GROUPS.get(cid, [])]
        named = {r["c"] for k in ("production", "refinery") for r in (d.get(k) or {}).get("rows", [])}
        for ik, ek, g in tabs:
            i, e = _tab(d, ik), _tab(d, ek)
            if not i or not e or i.get("s") != "baci" or i.get("scope") not in (None, "world") or not i.get("world") or not e.get("world"):
                continue
            ex = {r["c"]: r["v"] for r in e["rows"]}
            for rank, r in enumerate(i["rows"][:15], 1):
                iso = r["c"]
                if iso in named or r["v"] / i["world"] < TRANSIT_MIN_SHARE:
                    continue
                if ex.get(iso, 0) / e["world"] >= HUB_MIN_SHARE or ex.get(iso, 0) >= TRANSIT_MAX_EXPORT * r["v"]:
                    continue
                land = _land_share(B, g, iso)
                if land is None or land < TRANSIT_LAND_SHARE or "possible reading" in (r.get("n") or ""):
                    continue
                what = (B.TRADE[cid][2] if ik == "imports" and cid in B.TRADE else next((w for gg, st, _, w in B.EXTRA_GROUPS.get(cid, []) if st + "-imports" == ik), g))
                key = f"{cid}/{ik}/{iso}"
                why = TRANSIT_REVIEWED.get((cid, ik, iso))
                top = _main_origin(B, g, iso)
                TRANSIT_REPORT.append((key, f"{B.cname(iso)}, imports of {what}" + (f"; largest origin {B.cname(top[0])}, {top[1]:.0%} of the tonnes recorded into it"
                                                                                        f"{', overland' if top[2] else ''}" if top else ""), bool(why)))
                if not why:
                    continue
                has = f"has no production line in the tables of this page and {_export_clause(e, ex.get(iso, 0.0), r['v'])}"
                r["n"] = B.joinn(r.get("n"), f"{B.cname(iso)} {has}, and the customs data record most of its imports as "
                                 f"arriving overland: these tonnes may be cargo in transit to a port, and not the country's own use (a possible reading, not established here): {why}")
                # the row note is a tooltip: the page says it in its notes too, with the product the table counts
                d.setdefault("notes", []).append(
                    f"{B.cname(iso)} is among the importers of {what} although it {has}, and the customs data record most of its "
                    f"imports as arriving overland: these tonnes may be cargo in transit to a port, and not the country's own use (a possible reading, not established here): {why}.")
                done.append(key)
    return done


def add_concentration(docs):
    for d in docs.values():
        out = {}
        for k in ("production", "refinery", "reserves", "exports", "imports"):
            c = concentration(d[k]) if isinstance(d.get(k), dict) and d[k].get("scope") in (None, "world") else None
            if c:
                out[k] = c
        for x in d.get("extra") or []:
            if x["table"].get("scope") not in (None, "world"):  # a table of the member states of the EU: its shares are of the EU total, not of the world
                continue
            c = concentration(x["table"])
            if c:
                out[x["key"]] = c
        # a ranking stands before the main table whose order is none, as on the page (LNG: GIIGNL's exporters, then the customs ones)
        for k in ("exports", "imports"):
            if (d.get(k) or {}).get("norank"):
                first = [x["key"] for x in d.get("extra") or [] if x["key"].endswith(f"-{k}") and x["key"] in out and not x["table"].get("norank")]
                out = {**{key: out[key] for key in first}, **out}
        if out:
            d["concentration"] = out


def metal_pages(B, docs, us, baci, index):
    """Entry point. Returns a short report (for the log)."""
    years = derive_groups(baci, B)
    hs_split_tables(B, docs, baci, years)
    pulse_tables(B, docs, baci, years)
    rep = consumption_tables(B, docs, us, baci)
    iron_content(B, docs, us)
    usgs_extra_tables(B, docs, us)
    us_blocks(B, docs, us)
    hubs = hub_notes(B, docs)
    transit = transit_notes(B, docs)
    add_values(B, docs, index)
    add_concentration(docs)
    return {"hs6_years": years, "consumption": rep, "hub_notes": hubs, "transit_notes": transit}
