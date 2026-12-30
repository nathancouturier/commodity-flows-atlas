"""
Registry of caveats for origins that customs data understate, relabel or route through a hub
(trade-engine plan, section 2.8; METHODOLOGY.md §1). Replaces KNOWN_GAPS of build_lanes.py.

    import caveats
    active = caveats.build(clean(df), checks.run(...), 2024)   # {id: {kind, text, group, o, d, check}} (and more for a cargo counted twice: _counted_twice)
    caveats.lookup(active, "crude-oil", "MYS", "CHN")          # -> "crude-mys"

Rules of writing (binding for every entry):
  * a text states what the atlas's own data show, with numbers filled by the builder from the frame or
    from a check; no number is typed here;
  * a cause is worded as a hypothesis ("is a plausible cause; it is not established here") unless a cited
    source states it;
  * an entry tied to a check is active only while that check fires;
  * an external figure is shown beside the atlas's own, with its source and year, never mixed into a table;
  * a figure of a source that states no permission to reuse its data stands in a clause that names the source: the static pages leave that clause out
    (web/src/lib/pageFacts.ts, `reprint`), and the first sentence of the text must be whole without it.

build_lanes.py writes the active entries to data/freight/caveats.json and tags lanes and pairs;
build_commodities.py feeds them to its caveats() / annotate() mechanism.
"""
import calendar
import json
import os
import sys
from decimal import ROUND_HALF_UP, Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import constants as CN  # noqa: E402
import checks as K  # noqa: E402
import comtrade_mirror as CM  # noqa: E402  (the cargoes read partner by partner, for the entries of check K15)
from clean import S19_UNSPECIFIED, XAS  # noqa: E402

HYPOTHESIS = "is a plausible cause; it is not established here."
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
# the sentences and figures of two EIA pages that the crude oil texts quote, with their provenance (pipeline/cache/eia_crude_statements.json)
STATEMENTS_FILE = os.path.join(ROOT, "pipeline", "cache", "eia_crude_statements.json")
# the figures of two Moroccan publications that the texts on a cargo counted twice quote, each with its page, table and cell (pipeline/cache/morocco_statements.json)
MOROCCO_FILE = os.path.join(ROOT, "pipeline", "cache", "morocco_statements.json")
_STATEMENTS = {}
TROY_OZ_G = CN.GRAMS_PER_TROY_OZ  # grams in a troy ounce, exact by definition (pipeline/common/constants.py)


def annual_price(series, year, want="USD/troy oz"):
    """Average of the twelve monthly prices of `year` in data/prices/<series>.json (World Bank Pink Sheet, USD per troy
    ounce for the precious metals, `want` for another unit), or None when the file, the unit or a month is missing."""
    try:
        with open(os.path.join(ROOT, "data", "prices", series + ".json"), encoding="utf-8") as f:
            pr = json.load(f)
        with open(os.path.join(ROOT, "data", "prices", "index.json"), encoding="utf-8") as f:
            unit = next(e["unit"] for e in json.load(f) if e["id"] == series)
    except (OSError, ValueError, KeyError, StopIteration):
        return None
    y0, m0 = int(pr["start"][:4]), int(pr["start"][5:7])
    i = (year - y0) * 12 - (m0 - 1)
    vals = pr["v"][i:i + 12] if i >= 0 else []
    if unit != want or len(vals) != 12 or any(v is None for v in vals):
        return None
    return sum(vals) / 12


class Ctx:
    def __init__(self, df, findings, year, psd):
        self.df, self.findings, self.y, self.psd = df, findings, year, psd
        self.ex = df.groupby(["group", "o", "year"])["t"].sum() / 1e6
        self.pair = df.groupby(["group", "o", "d", "year"])["t"].sum() / 1e6

    def exports(self, g, o, y):
        return float(self.ex.get((g, o, y), 0.0))

    def flow(self, g, o, d, y):
        return float(self.pair.get((g, o, d, y), 0.0))

    def imports(self, g, d, y):
        if not hasattr(self, "_imp"):
            self._imp = self.df.groupby(["group", "d", "year"])["t"].sum() / 1e6
        return float(self._imp.get((g, d, y), 0.0))

    def finding(self, check, **kw):
        for r in self.findings:
            if r["check"] == check and all(r.get(k) == v for k, v in kw.items()):
                return r
        return None


def mt(v):
    return K._mt(v)


def name(c):
    return K._name(c)


# ---------------------------------------------------------------- entry texts (None = not active)
def _unrecorded(g, o, ref_year):
    def text(c):
        v, ref = c.exports(g, o, c.y), c.exports(g, o, ref_year)
        if ref <= 0 or v >= 0.5 * ref:
            return None
        s = (f"Customs data record {mt(v) + ' of' if v > 0 else 'no'} {K.label(g)} exports from {name(o)} in {c.y}, "
             f"against {mt(ref)} in {ref_year} (CEPII BACI).")
        xas = [(y, c.flow(g, o, XAS, y)) for y in range(ref_year, c.y + 1) if c.flow(g, o, XAS, y) > 0]
        if xas:
            s += (f" From {xas[0][0]} to {xas[-1][0]}, {mt(sum(v for _, v in xas))} of them were recorded under "
                  f"\"Other Asia, not elsewhere specified\" and are shown as \"Asia, not specified\".")
        return s + " Unrecorded shipments, or cargoes declared under other origins, are a plausible cause; it is not established here."
    return text


def _above_production(o, level, hypothesis, stated=None):
    """Customs exports above production (check K3). The cause is worded as a hypothesis, unless `stated` is given: a function that returns the
    sentence of a cited source that states the cause, with its source (None while the file that holds it cannot be read: the hypothesis is
    written then, as before)."""
    def text(c):
        r = c.finding("K3", country=o)
        if not r or (level == "flag" and r["level"] != "flag"):
            return None
        s = (f"Crude oil exports of {name(o)} in customs data ({mt(r['value'])} in {c.y}, CEPII BACI) are {r['ratio']:.0%} of its "
             f"production ({mt(r['reference'])}, EIA International Energy Data).")
        if r.get("est"):
            s += f" {mt(r['est'])} of these exports are Atlas estimates from declared value."
        cause = stated() if stated else None
        return f"{s} {cause}" if cause else f"{s} {hypothesis} {HYPOTHESIS}"
    return text


def _mex_s19(c):
    yrs = [y for y in range(min(S19_UNSPECIFIED.values()) - 1, c.y + 1)]
    vals = [(y, c.flow("crude-oil", "MEX", "TWN", y)) for y in yrs]
    if not vals or vals[-1][1] < 1:  # no year in range when the build year is before the rule's first year
        return None
    series = ", ".join(f"{mt(v)} in {y}" for y, v in vals if v > 0)
    return ("Crude oil from Mexico to \"Other Asia, not elsewhere specified\" (BACI code S19), shown here as Taiwan: "
            f"{series} (CEPII BACI). No source read for the atlas confirms the destination.")


def _absent(g, o, d):
    def text(c):
        if c.flow(g, o, d, c.y) > 0:
            return None
        last = max((y for y in range(2002, c.y) if c.flow(g, o, d, y) > 0), default=None)
        if last is None or c.flow(g, o, d, last) < 1:
            return None
        span = f"{last + 1} to {c.y}" if last + 1 < c.y else str(c.y)
        return (f"No {K.label(g)} from {name(o)} to {name(d)} is recorded in customs data for {span} "
                f"({mt(c.flow(g, o, d, last))} in {last}, CEPII BACI). Incomplete declarations by both sides may be the cause; "
                "it is not established here.")
    return text


_EIA_CRUDE = {}


def _eia_crude_kbd(o, y):
    """EIA International Energy Data crude oil production of country `o` in year `y`, thousand barrels per day (None without the file or the figure)."""
    if "s" not in _EIA_CRUDE:
        try:
            _EIA_CRUDE["s"] = (K.eia_series([("57-1", "TBPD")]) or {}).get(("57-1", "TBPD"), {})
        except (OSError, ValueError):
            _EIA_CRUDE["s"] = {}
    return _EIA_CRUDE["s"].get(o, {}).get(y)


def _fall(g, o, below=0.6, span=3):
    """Customs exports of an origin that fall below `below` of their average over the `span` years before (the exports of Kuwait in 2024),
    with the buyers of the year before that are not recorded this year, and, where the EIA file has the production of the country, its
    production in both years: a hypothesis about the cause, never a measure of it."""
    def text(c):
        v = c.exports(g, o, c.y)
        ys = list(range(c.y - span, c.y))
        ref = sum(c.exports(g, o, y) for y in ys) / span
        if ref < 1 or v >= below * ref:
            return None
        x = c.df[(c.df["group"] == g) & (c.df["o"] == o)]
        a = x[x["year"] == c.y - 1].groupby("d")["t"].sum() / 1e6
        b = x[x["year"] == c.y].groupby("d")["t"].sum() / 1e6
        gone = sorted(((float(t), d) for d, t in a.items() if t >= 1 and float(b.get(d, 0.0)) <= 0), reverse=True)
        s = (f"Customs data record {mt(v)} of {K.label(g)} exports from {name(o)} in {c.y}, against an average of {mt(ref)} a year from {ys[0]} to "
             f"{ys[-1]} (CEPII BACI).")
        if gone:
            s += (f" Of the buyers recorded in {c.y - 1}, {_and_names(gone[:3])} {'is' if len(gone) == 1 else 'are'} not recorded in {c.y}"
                  + (f" ({len(gone)} buyers, {mt(sum(t for t, _ in gone))} in {c.y - 1})" if len(gone) > 1 else "") + ".")
        p1, p0 = _eia_crude_kbd(o, c.y), _eia_crude_kbd(o, c.y - 1)
        if g == "crude-oil" and p1 and p0:
            s += f" Its crude oil production in the EIA International Energy Data file is {p1:,.0f} thousand barrels a day in {c.y} against {p0:,.0f} in {c.y - 1}."
        return s + f" A gap in the importers' declarations for {c.y}, or a change in the recorded origin of the cargoes, {HYPOTHESIS}"
    return text


def _and_names(rows):
    """[(Mt, code), ...] -> "Vietnam (9.01 Mt), the Philippines (2.2 Mt) and Oman (1.5 Mt)"."""
    parts = [f"{name(d)} ({mt(t)})" for t, d in rows]
    return ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1]


def _mirror(g, o, detail=None):
    """`detail(c, v)`: what to add after the customs figure, before the USDA figures (a split of the figure, for instance)."""
    def text(c):
        v = c.exports(g, o, c.y)
        if v <= 0:
            return None
        s = f"Customs data record {mt(v)} of {K.label(g)} exports from {name(o)} in {c.y} (CEPII BACI)"
        if detail:
            s += detail(c, v)
        psd = c.psd or {}
        a, b = psd.get((g, "Exports", c.y - 1), {}).get(o), psd.get((g, "Exports", c.y), {}).get(o)
        if a is not None and b is not None:
            s += (f"; USDA PSD gives {mt(a / 1e3)} for {c.y - 1}/{c.y % 100:02d} and {mt(b / 1e3)} for "
                  f"{c.y}/{(c.y + 1) % 100:02d}")
        return (s + f". These flows may rest on importers' declarations alone, so that destinations which do not report "
                "are missing; this is not established here.")
    return text


def _mirror_k1(g, o):
    inner = _mirror(g, o)

    def text(c):
        return inner(c) if c.finding("K1", group=g, side="exports", country=o) else None
    return text


def _vs(v, ref):
    """How far `v` is from `ref`: "20% below", "3% above"."""
    d = v / ref - 1
    return f"{abs(d):.0%} {'below' if d < 0 else 'above'}"


def _grain_gap(g, o, avg_min=0.5, back=5, gone=3):
    """Russian grain (audit C-045): the sentence of _mirror (the customs figure against the two USDA marketing years), the size of the gap, and
    the importers that took the grain in the three years `back` to `gone` years before the build year (on average `avg_min` million tonnes
    a year or more) and have none recorded in the build year, whose lanes therefore show zero. The
    atlas does not scale the flows or the lanes to the USDA total (whether it should publish such an estimate is the owner's decision).
    Part of the customs tonnage may be the atlas's own estimate from the declared value (cleaning rules, METHODOLOGY.md section 1): the note
    says how much, and gives the gap against USDA on the published total and on the tonnage as reported (review GA1.4)."""
    def est_of(c):
        x = c.df[(c.df["group"] == g) & (c.df["o"] == o) & (c.df["year"] == c.y) & c.df["imputed"].astype(bool)]
        return x, float(x["t"].sum()) / 1e6

    def detail(c, v):
        x, est = est_of(c)
        if est <= 0:
            return ""
        top = (x.groupby("d")["t"].sum() / 1e6).sort_index(kind="stable").sort_values(ascending=False, kind="stable")[:3]
        return (f", of which {mt(est)} is an Atlas estimate (the tonnage computed by the atlas from the declared value where the declared tonnage was "
                f"implausible: {', '.join(f'{name(d)} {mt(t)}' for d, t in top.items())}) and {mt(v - est)} is as reported")

    inner = _mirror(g, o, detail)

    def text(c):
        s = inner(c)
        if not s:
            return None
        v = c.exports(g, o, c.y)
        est = est_of(c)[1]
        psd = c.psd or {}
        a, b = psd.get((g, "Exports", c.y - 1), {}).get(o), psd.get((g, "Exports", c.y), {}).get(o)
        if a and b:
            s += f" The published customs figure is {_vs(v, a / 1e3)} the first and {_vs(v, b / 1e3)} the second."
            if est > 0:
                s += f" On the tonnage as reported alone ({mt(v - est)}) the gap is {_vs(v - est, a / 1e3)} the first and {_vs(v - est, b / 1e3)} the second."
        x = c.df[(c.df["group"] == g) & (c.df["o"] == o)]
        by = (x.groupby(["d", "year"])["t"].sum() / 1e6).unstack(fill_value=0.0)
        yrs = [y for y in range(c.y - back, c.y - gone + 1)]
        lost = []
        for d in by.index:
            if by.loc[d].get(c.y, 0.0) >= 0.05:
                continue
            avg = sum(by.loc[d].get(y, 0.0) for y in yrs) / len(yrs)
            if avg >= avg_min:
                lost.append((avg, d))
        if lost:
            lost.sort(reverse=True)
            s += (f" Importers that took {K.label(g)} from {name(o)} in {yrs[0]} to {yrs[-1]} and have none recorded in {c.y}: "
                  + ", ".join(f"{name(d)} ({mt(t)} a year on average)" for t, d in lost[:5])
                  + f"; the flows and lanes to them are zero in {c.y}.")
        return s + " The flows and lanes carry the customs figures (an Atlas estimate is marked as such); no further tonnage is added to bring them to the USDA figure."
    return text


def _break(g, o):
    def text(c):
        v, v2 = c.exports(g, o, c.y), c.exports(g, o, c.y - 2)
        past = [(y, c.exports(g, o, y)) for y in range(c.y - 5, c.y)]
        top_y, top = max(past, key=lambda p: p[1])
        if v2 > 0 and v > 2.5 * v2 and v - v2 >= 0.5:
            s = f"{K.cap_label(g)} exports of {name(o)} in customs data rose from {mt(v2)} in {c.y - 2} to {mt(v)} in {c.y} (CEPII BACI)"
        elif top >= 1 and v < 0.4 * top:
            s = f"{K.cap_label(g)} exports of {name(o)} in customs data fell from {mt(top)} in {top_y} to {mt(v)} in {c.y} (CEPII BACI)"
        else:
            return None
        k10 = c.finding("K10", group=g, country=o)
        if k10 and k10["kind"] == "unlisted":
            s += "; the country is not a listed producer in the USGS Mineral Commodity Summaries"
        elif k10:
            s += f"; they are {k10['ratio']:.0%} of its production in the USGS Mineral Commodity Summaries"
        return s + f". A change in the recorded origin of shipments {HYPOTHESIS}"
    return text


_BLR_RAIL = ("https://reform.news/en/belarus-exported-11-6-million-tonnes-of-potash-fertilizers-via-russian-ports")
# Figures of that page (Reform.news, 27 March 2026, citing Kommersant; read on 23 November 2026): potash Belarus exported
# through Russia in 2025 (tonnes: "11.6 million tonnes"), and the share of it that went by rail to China and the CIS countries
BLR_VIA_RUSSIA_2025_T, BLR_RAIL_SHARE_2025 = 11_600_000, 0.09


def _with_rail(base):
    """The Belarusian potash entry, with what the pages say of the rail share (review GL1.11): an external figure beside the
    atlas's own, with its source and year; the atlas counts the pairs as seaborne and subtracts nothing."""
    def text(c):
        s = base(c)
        rail = (f"Of the {BLR_VIA_RUSSIA_2025_T / 1e6:g} Mt of potash that Belarus exported through Russia in 2025, {BLR_RAIL_SHARE_2025:.0%} went "
                "by rail to China and the CIS countries "
                "together and the rest through Russian seaports, half of it from Bronka (Kommersant, as reported by Reform.news on 27 March "
                f"2026, {_BLR_RAIL}). The atlas counts Belarus's recorded potash exports to China as seaborne, through St Petersburg: "
                "the page gives no rail share for China alone, so nothing is subtracted")
        return (s + " " if s else "") + rail + "."
    return text


def _k10(g, o):
    def text(c):
        r = c.finding("K10", group=g, country=o, kind="above-production")
        return f"{r['text'][0].upper()}{r['text'][1:]}. Declaration of cargoes of other origins under {name(o)} {HYPOTHESIS}" if r else None
    return text


def _lab(g):
    return "LPG" if g == "lpg" else K.label(g)


def _unrecorded_peak(g, o, span=6):
    """An origin whose recorded exports fall far below the largest of the `span` years before the build year (for a
    series that has no single reference year, as Iranian LPG: recorded in some years, none in others)."""
    def text(c):
        past = [(y, c.exports(g, o, y)) for y in range(c.y - span, c.y)]
        top_y, top = max(past, key=lambda p: p[1])
        v = c.exports(g, o, c.y)
        if top <= 0 or v >= 0.5 * top:
            return None
        return (f"Customs data record {mt(v) + ' of' if v > 0 else 'no'} {_lab(g)} exports from {name(o)} in {c.y}, "
                f"against {mt(top)} in {top_y} (CEPII BACI). Unrecorded shipments, or cargoes declared under other origins, "
                "are a plausible cause; it is not established here. The atlas has no free source that measures this gap, "
                "so it is not quantified.")
    return text


def _unchecked_pair(g, o, d, missing):
    """A pair whose origin is not checked against an independent source, while the exports of `missing` (an origin that
    customs data no longer record) are absent: the volume may include cargoes of other origins declared under `o`."""
    gap = _unrecorded_peak(g, missing)

    def text(c):
        v, tot = c.flow(g, o, d, c.y), c.exports(g, o, c.y)
        if v <= 0 or tot <= 0 or not gap(c):
            return None
        return (f"Customs data record {mt(v)} of {_lab(g)} from {name(o)} to {name(d)} in {c.y} ({v / tot:.0%} of its "
                "recorded exports, CEPII BACI). The origin of these cargoes is not checked against an independent "
                f"source: while {name(missing)}'s exports are unrecorded, cargoes of other origins declared under {name(o)} "
                "may account for part of this volume; it is not established here, and the atlas has no free source to measure it.")
    return text


def _centre(g, o, d, side):
    """A pair whose declared destination (side "d") or origin (side "o") is a landlocked trading centre (Switzerland): the customs figure is
    kept, and the cargo probably ends (or started) elsewhere. Every figure is computed from the frame, and no cause is stated beyond the
    reading (FNCF, review GV6D.3). The pair is left out of the generated corridors (generated_routes.py), its tonnes stay in the tables and in
    the estimates of the passages, counted on the route to the declared destination."""
    def text(c):
        v, eo, di = c.flow(g, o, d, c.y), c.exports(g, o, c.y), c.imports(g, d, c.y)
        if v <= 0 or eo <= 0 or di <= 0:
            return None
        centre = name(d if side == "d" else o)
        what = {"copper-refined": "refined copper"}.get(g) or K.label(g)  # the label of the checks would read "copper refined"
        reading = ("the cargo probably ends elsewhere" if side == "d" else "the cargo probably started elsewhere")
        route = "to its declared destination" if side == "d" else "from its declared origin"
        return (f"Customs data record {mt(v)} of {what} from {name(o)} to {name(d)} in {c.y} ({v / eo:.1%} of {name(o)}'s recorded "
                f"exports and {v / di:.1%} of {name(d)}'s recorded imports, CEPII BACI). {centre} has no coast and is a trading centre for "
                f"commodities, so {reading} and the customs record only the declared country: a possible reading, not established here. "
                f"The tonnes stay in the tables and are counted at the passages of the route {route}; no generated route is built from this pair.")
    return text


def _hub(g, o, check=None):
    def text(c):
        v = c.exports(g, o, c.y)
        if v < 1 or (check and not c.finding(check, country=o, level="flag")):
            return None
        s = f"Customs data record {mt(v)} of {K.label(g)} exports from {name(o)} in {c.y} (CEPII BACI)"
        if check:
            r = c.finding(check, country=o)
            s += f", {r['ratio']:.0%} of its production (EIA International Energy Data)"
        return (s + ". Where cargoes are blended, stored or re-exported from this country, the recorded origin may be where the cargo "
                "was last shipped from, not where it was produced; the atlas does not measure that share.")
    return text


def _price_gap(g, what, o, d, series, metal, max_ratio=0.5, min_t=10):
    """A precious-metal pair declared far below the price of the metal its code names (tonnes, not Mt): a cargo of
    another, cheaper metal declared under the code is the hypothesis."""
    def text(c):
        x = c.df[(c.df["group"] == g) & (c.df["o"] == o) & (c.df["d"] == d)]
        if x.empty or "usd" not in x:  # a frame without this group, or without values
            return None
        now = x[x["year"] == c.y]
        t, usd = float(now["t"].sum()), float(now["usd"].sum()) * 1000
        price = annual_price(series, c.y)
        if t < min_t or not usd or not price:
            return None
        per_kg, ref = usd / t / 1000, price * 1000 / TROY_OZ_G
        if per_kg > max_ratio * ref:
            return None
        before = x[x["year"] == c.y - 1]["t"].sum()
        return (f"Customs data record {t:,.0f} t of {what} from {name(o)} to {name(d)} in {c.y} (CEPII BACI), "
                f"{t / max(c.df[(c.df['group'] == g) & (c.df['d'] == d) & (c.df['year'] == c.y)]['t'].sum(), 1):.0%} of {name(d)}'s "
                f"recorded imports, against {before:,.1f} t in {c.y - 1}. They are declared at {per_kg:,.0f} USD per kg, "
                f"{per_kg / ref:.0%} of the {c.y} average {metal} price ({ref:,.0f} USD per kg, World Bank Pink Sheet). Gold or "
                f"another cheaper metal declared as a {metal} alloy {HYPOTHESIS}")
    return text


# the monthly price series (World Bank Pink Sheet, USD per tonne) of the metals of K13's groups, quoted beside the pair's unit value
METAL_PRICE = {"aluminium": ("aluminium-m", "aluminium"), "copper-refined": ("copper-m", "copper"), "zinc-metal": ("zinc-m", "zinc"),
               "lead-metal": ("lead-m", "lead"), "tin-metal": ("tin-m", "tin")}


# what a pair declared far below its product's usual unit value may be priced like (the words of the caveat): the metals' own scrap or alloy
# by default; coke is priced like coal, and pig iron and direct-reduced iron like iron ore or scrap (FNCD, D4)
LOW_UV_LIKE = {"coke": "coal", "pig-iron": "iron ore or scrap", "dri": "iron ore or scrap"}


def _low_unit_value(r):
    """A pair of one metal product declared far below the usual unit value of that product (check K13): scrap, alloy or another
    cheaper product declared under the code is the hypothesis; the metal's price is quoted where the repository holds it."""
    s = r["text"]
    series, metal = METAL_PRICE.get(r["group"], (None, None))
    price = annual_price(series, r["year"], "USD/t") if series else None
    if price:
        s += f"; the {r['year']} average {metal} price is {price:,.0f} USD per tonne (World Bank Pink Sheet), and the pair is declared at {r['unitValue'] / price:.0%} of it"
    return (f"{s}. Material priced like {LOW_UV_LIKE.get(r['group'], 'scrap or alloy')}, or another cheaper product, declared under this code {HYPOTHESIS}")


def _no_production(r):
    """An exporter of a group whose product the EIA table of production gives no producer (check K14): what the customs data record, what the EIA
    series reads, and what the tonnes may be. A series that has production in an earlier year gives two readings with the same weight: the series no
    longer covers the country's plants, or part of the tonnes is another product declared under the code (metallurgical coal, where the atlas's tables
    give the country some). A series that reads 0 in every year gives the second reading only. Every figure is read from the finding; no cause is stated."""
    g, o = r["group"], r["o"]
    n = name(o)
    if r["coalExportKt"] > 0:
        coal = (f", metallurgical coal for instance, which the EIA tables of the Metallurgical coal page show {n} exporting "
                f"({r['coalExportKt'] / 1e3:.3g} Mt in {r['eiaYear']})")
    elif r["coalKt"] > 0:
        coal = (f", metallurgical coal for instance, of which the EIA tables of the Metallurgical coal page give {n} a production of "
                f"{r['coalKt'] / 1e3:.3g} Mt in {r['eiaYear']} and no exports")
    else:
        coal = ""
    head = (f"Customs data record {mt(r['value'])} of {K.label(g)} exported from {n} in {r['year']} (CEPII BACI, HS 2704), {r['share']:.1%} of "
            f"the world total. The EIA table of metallurgical coke production on the Metallurgical coal page gives {n} no coke production in "
            f"{r['eiaYear']} (")
    if r["lastYear"] is None:
        return (f"{head}its series reads 0 in every year from {r['firstYear']} to {r['eiaYear']}; EIA International Energy Data). These tonnes may be "
                f"another product declared under the coke code{coal}: a possible reading, not established here.")
    last = f"{r['lastKt']:,.0f} kt in {r['lastYear']}"
    if r.get("priorYear"):
        series = (f"its series reads 0 in {r['eiaYear']}, and its last two years with production are {r['priorKt']:,.0f} kt in {r['priorYear']} and {last}")
        fall = f"a series that falls from {r['priorKt']:,.0f} kt to {r['lastKt']:,.0f} kt and then to nothing"
    else:
        series = f"its series reads 0 in {r['eiaYear']}, and its last year with production is {last}"
        fall = f"a series that ends at {r['lastKt']:,.0f} kt and then reads nothing"
    return (f"{head}{series}; EIA International Energy Data). Two readings fit, with the same weight: the EIA series no longer covers the country's coke "
            f"plants ({fall} may be a series that stopped), or part of these tonnes is another product declared under the coke code{coal}. "
            "Neither is established here.")


def _statements(path=None):
    """The statements file of the crude oil texts, or the one at ``path``, read once ({} while it is missing or cannot be parsed: the texts say what they said before)."""
    key = path or "s"
    if key not in _STATEMENTS:
        try:
            with open(path or STATEMENTS_FILE, encoding="utf-8") as f:
                s = json.load(f)
        except (OSError, ValueError):
            s = {}
        _STATEMENTS[key] = s if isinstance(s, dict) else {}
    return _STATEMENTS[key]


def morocco():
    """What two Moroccan publications give for the country's cargoes counted twice: the file, read once ({} while it cannot be read)."""
    return _statements(MOROCCO_FILE)


def _day(iso):
    """"2024-10-10" -> "10 October 2024"."""
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {calendar.month_name[m]} {y}"


def _figure(f):
    """A figure of the statements file as the page words it: "nearly 1.4", "around 0.6", "1.5" (the page's own qualifier, then the number)."""
    return (f"{f['approx']} " if f.get("approx") else "") + f"{f['v']:g}"


def _iran_statement():
    """The one sentence that cites EIA's estimates of Iran's crude oil exports (a single cited estimate: never a table, never a flow), restated in
    the atlas's words from the statements file; None while the file cannot give every figure."""
    try:
        i = _statements()["iran"]
        ex, tr, cn = i["exports"], i["tracked"], i["china"]
        return (f"EIA estimates that Iran's {ex['what']} recovered to {_figure(ex)} {ex['u']} by {ex['y']}, with {_figure(cn)}{cn['u']} of them going to China "
                f"on tanker tracking data, and, from {tr['basis']} data, that its {tr['what']} averaged {_figure(tr)} {tr['u']} in {tr['y']} "
                f"(EIA Country Analysis Brief: Iran, last updated {_day(i['lastUpdated'])}); customs data record none of this under Iran, "
                "and the atlas does not put these figures in the flows.")
    except (KeyError, TypeError, ValueError, IndexError):
        return None


def _malaysia_statement():
    """EIA's stated cause of the gap between China's imports from Malaysia and Malaysia's production, worded as EIA's and about China's side (its own
    customs data, not the atlas's figures); None while the statements file cannot give every part."""
    try:
        m = _statements()["malaysia"]
        im, pr = m["imports"], m["production"]
        if "Bloomberg" not in m["dataSource"]:
            return None
        return (f"EIA states, of China's imports from Malaysia in {im['y']} ({_figure(im)} {im['u']}, from China's customs data and Bloomberg) against "
                f"Malaysian production of {_figure(pr)} {pr['u']}, that \"{m['cause']}\" (EIA, Today in Energy, {_day(m['date'])}).")
    except (KeyError, TypeError, ValueError, IndexError):
        return None


def _with_statement(base, statement):
    """`base` and, after its last sentence, the sentence `statement()` returns (the base alone where it returns None)."""
    def text(c):
        s = base(c)
        extra = statement() if s else None
        return f"{s} {extra}" if extra else s
    return text


# ---- a cargo that a country declares twice (check K15)
TWICE = 1.5    # a pair of the customs file is counted twice when it holds at least this many times the larger of its two single counts (the country's, the partner's)
RAISED = 1.1   # and too high in part from this many times on: the file lies between a declaration that holds the cargo twice and one that does not
MORE = 1.1     # and it is counted more than once above this many times the country's own doubled declaration: the file has the cargo under another customs code too
OWN = 0.05     # it is the partner's own declaration when it is within this share of it, and a value is not too high within this share of the one counted once
HELD = 0.2     # a cargo is on the pages while the customs file holds at least this share of its second count: a file with a corrected declaration holds none, or little
NAMED = 4      # partners that a text names, the largest first
NAMED_MT = 0.1  # the tonnage that an importer declares from a seller named with its two declarations
EST_SAID = 0.1  # the share of what the partners declare from which a text says that UN Comtrade estimated the weights
NAMED_EXCESS = 0.01  # the excess, in Mt, of a partner that the text on the other side names; and that, in bn USD, from which a value is said to be too high

# side -> (the column of the country and that of its partners in the customs file, what the partners are, the side of their own table,
#          the word before the country in "the tonnage to Morocco", the word before a partner in "Morocco declares so much from Kuwait", what a partner does)
SIDE = {"imports": ("d", "o", "sellers", "exports", "to", "from", "sales"), "exports": ("o", "d", "buyers", "imports", "from", "to", "purchases")}
# the words of a text for the customs procedures of UN Comtrade (comtrade_mirror.PROCEDURE has the list's own), and what inward processing means for each side
PROCEDURE_WORDS = {"imports": {"C01": "cleared for home use", "C06": "in inward processing"}, "exports": {"C03": "exported outright", "C06": "after inward processing"}}
INWARD = {"imports": "goods to be processed and exported again", "exports": "made from imported goods"}
# what the figure of a pair probably is, by its kind (_kind): the one set of words that the lanes, the charts, the tables and the lists of the site print
SAID = {"twice": "counted twice", "more": "counted more than once", "raised": "too high"}
# the name of a cargo before "imports" or "exports", where it is not that of a sentence (K.label)
BEFORE_NOUN = {"superphosphates": "superphosphate", "npk-two-nutrient": "two-nutrient compound fertiliser"}


def fig(v):
    """A figure as the site prints it beside these texts (`fmt` in web/src/lib/figureText.ts): two digits under 1, two decimals from 1, one from 10, none from 1,000."""
    a = abs(float(v))
    if a >= 10:
        x = f"{Decimal(repr(a)).quantize(Decimal('1' if a >= 1000 else '0.1'), ROUND_HALF_UP):,}"
        return x.removesuffix(".0")
    d = Decimal(a)
    if a >= 1:
        return str(d.quantize(Decimal("0.01"), ROUND_HALF_UP)).rstrip("0").rstrip(".")
    if not a:
        return "0"
    x = d.quantize(Decimal(1).scaleb(d.adjusted() - 1), ROUND_HALF_UP)
    return f"{x.quantize(Decimal(1).scaleb(x.adjusted() - 1)):f}"  # a figure rounded up to the next power of ten keeps two digits: "0.10"


def smt(v):
    """A tonnage as the site prints it, with its unit; in tonnes under 100 t, as in the other texts of the registry (mt)."""
    return f"{fig(v)} Mt" if v >= 1e-4 or v <= 0 else mt(v)


def _kept(v):
    """A tonnage rounded as the data files keep it."""
    return round(v, 3 if v >= 1 else 4)


def _cap(s):
    return s[:1].upper() + s[1:]


def _printed(v):
    """A tonnage of the customs file as the page above the text prints it: rounded as the data files keep it, then as the site writes it, so that both say the same figure."""
    return smt(_kept(v))


def about(v):
    """A tonnage that the atlas works out from two others, to two digits: "2.5 Mt"."""
    return smt(float(f"{v:.2g}"))


def possessive(n):
    """"Morocco" -> "Morocco's", "the United States" -> "the United States'"."""
    return n + ("'" if n.endswith("s") else "'s")


def _and(parts):
    return ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1]


def _kind(held, declared, once, theirs):
    """What a figure of the customs file for a pair is, beside the declarations of the pair: "own", the partner's (``theirs``); "twice", at least TWICE times the larger of the
    two single counts, the country's (``once``) and the partner's, or "more" when it is above even the country's doubled one (``declared``); "raised", too high in part; None."""
    if theirs and abs(held - theirs) <= OWN * theirs:
        return "own"
    times = held / max(once, theirs or 0.0)
    return ("more" if held > MORE * declared else "twice") if times >= TWICE else "raised" if times >= RAISED else None


def counted_twice(df, findings):
    """The cargoes that check K15 finds declared under two customs procedures, whose partners were read one by one (comtrade_mirror.REVIEWED), in each year read:
    {(side, country, group, year): {"r": the finding, "v": Mt of the customs file, "once": Mt that the country declares, one of the two procedures left out, "usd" and
    "usdOnce": the same in bn USD (None where the file or the reading has no value), "n": the partners of the customs file, "pairs": {partner: {"v": Mt of the customs file,
    "once", "kind": of _kind, and where the value of the pair is too high by NAMED_EXCESS or more "usd", "usdOnce" and "dear": its own kind}}, "others": of _others}}. A
    partner is in `pairs` when the country declares its cargo under both procedures and the figure of the customs file is too high or is the partner's own declaration. A
    cargo of which the customs file holds less than HELD of the second count is not in it: a later version of that file may hold a corrected declaration, and the reading of
    the first one says nothing of it."""
    out = {}
    for r in findings:
        if r["check"] != "K15" or r["level"] != "flag" or not r.get("partners"):
            continue
        side, c, g, y = r["side"], r["country"], r["group"], r["year"]
        mine, other = SIDE[side][:2]
        again = list(r["procedures"])[1]  # the smaller of the two: the one that the total adds to a figure that already holds it
        rows = df[(df["group"] == g) & (df[mine] == c) & (df["year"] == y)]
        x = rows.groupby(other)["t"].sum() / 1e6
        value = rows.groupby(other)["usd"].sum() / 1e6 if "usd" in rows else {}
        pairs, held = {}, 0.0
        for p, s in r["partners"].items():
            v, once = float(x.get(p, 0.0)), s["declared"] - s["procedures"].get(again, 0.0)
            if v <= 0 or again not in s["procedures"] or once <= 0:
                continue
            kind = _kind(v, s["declared"], once, None if s.get("est") else s["theirs"])  # a weight that UN Comtrade estimated is no second count
            if not kind:
                continue
            pairs[p] = {"v": v, "once": once, "kind": kind}
            held += min(v - once, s["procedures"][again]) if kind != "own" else 0.0
            usd, both = float(value.get(p, 0.0)), sum(s["usd"].values())
            usd_once = both - s["usd"][again]
            dear = _kind(usd, both, usd_once, s["theirsUsd"]) if usd > 0 and usd_once > 0 else None
            if dear not in (None, "own") and usd - max(usd_once, s["theirsUsd"] or 0.0) >= NAMED_EXCESS:
                pairs[p].update(usd=usd, usdOnce=usd_once, dear=dear)
        if held < HELD * r["procedures"][again]:
            continue
        values = r.get("values") or {}
        out[(side, c, g, y)] = {"r": r, "v": float(x.sum()), "once": r["declared"] - r["procedures"][again], "n": int((x > 0).sum()), "pairs": pairs, "others": _others(df, r),
                                "usd": float(rows["usd"].sum()) / 1e6 if "usd" in rows else None, "usdOnce": sum(values.values()) - values[again] if again in values else None}
    return out


def _others(df, r):
    """The partners of a finding whose other pairs the customs file holds well above both declarations (comtrade_mirror.above): {partner: {"v": Mt of all its trade of the
    cargo in that file, "declared": Mt that it declares with all countries, "pairs": [the other countries, the largest pair first]}}."""
    mine, other = SIDE[r["side"]][:2]
    out = {}
    for p, x in (r.get("others") or {}).items():
        kt = df[(df["group"] == r["group"]) & (df[other] == p) & (df["year"] == r["year"])].groupby(mine)["t"].sum() / 1e3
        high = [q for q, (a, b) in x["pairs"].items() if CM.above(float(kt.get(q, 0.0)), 1e3 * a, 1e3 * b)]
        if high:
            out[p] = {"v": float(kt.sum()) / 1e3, "declared": x["declared"], "pairs": sorted(high, key=lambda q: (-kt[q], q))}
    return out


def too_high(c2):
    """The partners whose tonnage in the customs file is too high (counted twice, more than once, or in part), with it."""
    return {p: x for p, x in c2["pairs"].items() if x["kind"] != "own"}


def ends(side, c, p):
    """(origin, destination) of a country's cargo with a partner."""
    return (p, c) if side == "imports" else (c, p)


def _cargoes(c2s):
    """The cargoes of a text, by country and side: "Morocco's DAP and MAP exports"."""
    by = {}
    for r in (c2["r"] for c2 in c2s):
        by.setdefault((r["country"], r["side"]), []).append(BEFORE_NOUN.get(r["group"], K.label(r["group"])))
    return " and ".join(f"{possessive(name(c))} {_and(gs)} {side}" for (c, side), gs in by.items())


def counted(c2s):
    """The subject and the verb of a text on one cargo or on several of one year: "Morocco's DAP exports of 2024 are probably counted twice", "... counted twice in part" when
    the customs file holds less than TWICE times the single count, "Morocco's DAP and MAP exports of 2024 are probably counted twice, in whole or in part"."""
    return f"{_cap(_cargoes(c2s))} of {c2s[0]['r']['year']} are probably counted twice{_how([_in_part(c2) for c2 in c2s])}"


def _in_part(c2):
    """Whether the customs file holds only a part of the second count of a cargo: less than TWICE times the single count."""
    return c2["v"] < TWICE * c2["once"]


def _how(part):
    """The words after "counted twice" for one cargo or several (whether each is in part): "", " in part" or ", in whole or in part"."""
    return " in part" if all(part) else ", in whole or in part" if any(part) else ""


def _for_whom(c2):
    """The words after "counted twice" that say for how many partners the figures of the customs file are too high: " for 9 of its 12 sellers here", "" when they are for all.
    "Here": a pair under 1,000 tonnes and 1 million US dollars is not in that file, and is among those that both sides declare at UN Comtrade."""
    high = len(too_high(c2))
    return "" if high == c2["n"] else f"{',' if _in_part(c2) else ''} for {high} of its {c2['n']} {SIDE[c2['r']['side']][2]} here"


def _short(c2):
    """What the note of a total says of a cargo counted twice that it holds (a year of the lanes, the world's exports). The figure of UN Comtrade is a clause of its own."""
    return (f"The total holds {_cargoes([c2])}, probably counted twice{_how([_in_part(c2)])}: {_printed(c2['v'])} (CEPII BACI); "
            f"counted once, {smt(c2['once'])} (UN Comtrade)")


def _partners_table(c2):
    """The warning of the table on the other side (the exporters, for an import), where the same tonnes raise the figures of the partners: of how many, and by how much, the
    largest parts first; which match the partner's declaration; and the partner whose other pairs are too high too. The two declarations of each stand on its own row
    (`row_text`)."""
    side, c = c2["r"]["side"], name(c2["r"]["country"])
    who, other, toward, _, does = SIDE[side][2:]
    high = too_high(c2)
    again = sorted(((x["v"] - x["once"], p) for p, x in high.items()), key=lambda t: (-t[0], t[1]))
    named = [f"{about(v)} for {name(p)}" for v, p in again[:NAMED] if v >= NAMED_EXCESS]
    rest = len(again) - len(named)
    own = [name(p) for p, _ in sorted(((p, x["v"]) for p, x in c2["pairs"].items() if x["kind"] == "own"), key=lambda t: (-t[1], t[0]))]
    whose = f"its {who} are too high here" if len(again) == c2["n"] else f"{len(again)} of its {c2['n']} {who} here are too high"
    s = f"{counted([c2])}, so the {other} of {whose} (CEPII BACI)."
    if named:
        s += (f" Against {possessive(c)} declaration to UN Comtrade counted once, the excess is about {_and(named)}"
              + (f", and less for {'one other' if rest == 1 else f'{rest} others'}" if rest else "") + ".")
    if len(own) > NAMED + 1:
        own = own[:NAMED] + [f"{len(own) - NAMED} others"]
    if own:
        s += f" In tonnes, the {does} of {_and(own)} {toward} {c} match {'their own declarations' if len(own) > 1 else 'its own declaration'}."
    for p, x in c2["others"].items():
        s += f" {_cap(possessive(name(p)))} {does} {toward} {_and([name(q) for q in x['pairs']])} are probably too high here too"
        left = x["v"] - (high[p]["v"] - high[p]["once"] if p in high else 0.0)
        if x["declared"] and left >= CM.ABOVE * x["declared"]:
            s += f"; without the excess {toward} {c} its {other} would still be about {about(left)}, against {smt(x['declared'])} in its own declaration to UN Comtrade"
        s += "."
    return s


def twice_totals(df, findings):
    """{(group, year): [the sentence on each cargo that the total of the group holds twice]}, for every year read."""
    out = {}
    for (_, _, g, y), c2 in sorted(counted_twice(df, findings).items()):
        out.setdefault((g, y), []).append(_short(c2))
    return out


def _head(c2, p):
    """The figure of the customs file for a pair and what is wrong with it, in a sentence of its own (it stands alone on a static page, which prints nothing of UN Comtrade)."""
    r, x = c2["r"], c2["pairs"][p]
    s = f"The {_printed(x['v'])} {SIDE[r['side']][4]} {name(r['country'])} in {r['year']}"
    return f"{s} match {possessive(name(p))} own declaration (CEPII BACI)." if x["kind"] == "own" else f"{s} are probably {SAID[x['kind']]} (CEPII BACI)."


def _theirs(c2, p):
    """What a partner declares of a pair: its tonnage, else its value alone, else that its data of the year have none of the cargo, or that UN Comtrade has no data of it for the
    year: the end of a sentence that has named UN Comtrade ("there")."""
    r, s = c2["r"], c2["r"]["partners"][p]
    if s["theirs"] is not None:
        # the cache keeps a tenth of a thousand tonnes: a trace is 0 there (14 kg of DAP that Thailand declares)
        return f"{name(p)} declares {smt(s['theirs']) if s['theirs'] else 'under 50 tonnes'}" + (" (a weight estimated by UN Comtrade)" if s.get("est") else "")
    if s["theirsUsd"] is None:
        return f"{name(p)} has no data there for {r['year']}"
    if s["theirsUsd"] > 0:
        under = f" under HS {s['heading']} with no finer code" if s.get("heading") else ""
        return f"{name(p)} declares a value alone, {fig(1e3 * s['theirsUsd'])} million US dollars{under}, and no tonnage"
    return f"{possessive(name(p))} own data have none {SIDE[r['side']][4]} {name(r['country'])}"


def _pair_text(c2, p):
    """What a page says of one pair of a cargo counted twice (a lane, a flow, the route finder): the figure of the customs file, then the two declarations at UN Comtrade. Where
    that figure is the partner's own declaration, the country's two parts are probably one cargo twice, unless the partner declares about as much as the two together."""
    r, x = c2["r"], c2["pairs"][p]
    s, side, c = r["partners"][p], r["side"], name(r["country"])
    parts = " and ".join(f"{smt(s['procedures'][k])} {PROCEDURE_WORDS[side][k]}" for k in r["procedures"])
    both = x["kind"] == "own" and s["theirs"] >= TWICE * x["once"]
    return (f"{_head(c2, p)} In UN Comtrade (read on {_day(r['read'])}) {c} declares {smt(s['declared'])} {SIDE[side][5]} {name(p)}, {parts}"
            f"{', probably the same cargo twice' if x['kind'] == 'own' and not both else ''}, and {_theirs(c2, p)}{', nearer to the two together than to one' if both else ''}")


def clause(s):
    """A sentence as a clause of a note, after "; "."""
    return s[:1].lower() + s[1:]


def row_text(e, p):
    """The same for the row of a partner in a table, which its country page prints, in fewer words (the lane of the pair has the rest), with the value where it is too high: that
    page prints the value of the line too. None where neither is. ``e``: the entry of the cargo."""
    x, c = e["pairs"][p], name(e["o"] or e["d"])
    if "v" not in x and "usd" not in x:
        return None
    head = x["n"].split(" (CEPII BACI). ", 1)[0]
    if "usd" in x:
        value = f"their value, {fig(x['usd'])} bn USD,"
        head += f", and so is {value[:-1]}" if x.get("said") == x["usdSaid"] else f", {'and' if 'v' in x else 'but'} {value} is probably {x['usdSaid']}"
    bn = lambda k: [f"{fig(x[k])} bn USD"] if x.get(k) else []  # noqa: E731
    once = ([smt(x["once"])] if "v" in x else []) + bn("usdOnce")
    theirs = ([smt(x["theirs"])] if x.get("theirs") else []) + (bn("usdTheirs") if "usd" in x else [])
    return (f"{head} (CEPII BACI). Counted once, {'they are' if 'v' in x else 'it is'} {_and(once)} in {possessive(c)} declaration to UN Comtrade"
            + (f"{',' if len(once) > 1 else ''} and {_and(theirs)} in {possessive(name(p))}" if theirs else ""))


def value_text(e, p):
    """The sentence on the value of a pair alone, for a line of a partner's page whose tonnage comes from another source and whose value is the customs file's (sugar: USDA).
    None where that value is not said to be too high."""
    x, c, side = e["pairs"][p], name(e["o"] or e["d"]), "exports" if e["o"] else "imports"
    if "usd" not in x:
        return None
    return (f"Its value holds {fig(x['usd'])} bn USD {SIDE[side][4]} {c} in {e['y']}, probably {x['usdSaid']} (CEPII BACI); counted once, {fig(x['usdOnce'])} bn USD in "
            f"{possessive(c)} declaration to UN Comtrade" + (f" and {fig(x['usdTheirs'])} in {possessive(name(p))}" if x.get("usdTheirs") else ""))


def pair_of(e, o, d):
    """What an entry on a cargo counted twice has of one pair, or None: its pairs are named by the partner."""
    return e.get("pairs", {}).get(d if e["o"] else o)


def twice_marks(df, findings):
    """{(group, origin, destination, year): (the sentence on the pair, the words of its year under a history chart, those of SAID)} of the pairs that are too high in the
    customs file."""
    return {(g, *ends(side, c, p), y): (_pair_text(c2, p), f"Probably {SAID[x['kind']]}; counted once, {smt(x['once'])} ({possessive(name(c))} declaration, UN Comtrade)", SAID[x["kind"]])
            for (side, c, g, y), c2 in counted_twice(df, findings).items() for p, x in too_high(c2).items()}


def _national(side, c, g, y):
    """What two Moroccan publications give for a cargo of Morocco in year ``y``: the clauses of one sentence, each with its source. Every figure is read from the statements
    file; [] for another country or year, or while the file cannot give them."""
    try:
        oc, ocp = _publications(c, y)
        office, company = f"the {oc['publisher']}, {oc['who']},", f"{ocp['publisher']}, {ocp['who']},"
        if side == "exports":
            a, b = oc["exports"].get(g), ocp["sales"].get(g)
            return ([f"{office} gives {smt(a['v'] / 1e3)} in {y} (annual report {oc['report']})"] if a else []) + (
                [f"{company} sold {smt(b['v'] / 1e3)}{' of ' + b['product'] if b.get('product') else ''} in {y}, its sales in Morocco included (reference document for {ocp['report']})"]
                if b else [])
        a, b = oc[g], ocp[g]
        tonnes = f", or {smt(a['v'] / a['price'])} at its average price" if a.get("price") else ""
        return [f"{office} counts them once, {a['v']:,} {a['u']} in {y}, of which {a['inward']:,} in inward processing{tonnes} (annual report {oc['report']}"
                f"{', Atlas calculation' if tonnes else ''})", f"{company} gives {_figure(b)} {b['u']} {b['what']} in {y} (reference document for {ocp['report']})"]
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return []


def _publications(c, y):
    """The parts of the statements file on the Office des Changes and on OCP S.A.; KeyError for another country, or when they are not both about year ``y``."""
    doc = morocco() if c == "MAR" else {}
    if doc["oc"]["y"] != y or doc["ocp"]["y"] != y:
        raise KeyError(y)
    return doc["oc"], doc["ocp"]


def _pair(c2, p):
    """What an entry has of one partner: its own sentence (`n`); where the tonnage of the customs file is too high, Mt: that tonnage (`v`), what the country declares once
    (`once`) and what the partner declares (`theirs`, when it does), and what it probably is (`said`, of SAID); the same for its value where that is too high, bn USD (`usd`,
    `usdOnce`, `usdTheirs`, `usdSaid`). The value that a partner declares under a wider code, or with a weight that UN Comtrade estimated, stays out: the sentence of the
    pair says what it is, the figure alone would pass for the same cargo counted once."""
    x, s = c2["pairs"][p], c2["r"]["partners"][p]
    out = {"n": _pair_text(c2, p)}
    if x["kind"] != "own":
        out |= {"v": _kept(x["v"]), "once": _kept(x["once"]), **({"theirs": _kept(s["theirs"])} if s["theirs"] and not s.get("est") else {}), "said": SAID[x["kind"]]}
    if "dear" in x:
        out |= {"usd": _kept(x["usd"]), "usdOnce": _kept(x["usdOnce"]), **({"usdTheirs": _kept(s["theirsUsd"])} if s["theirsUsd"] and not s.get("heading") and not s.get("est") else {}), "usdSaid": SAID[x["dear"]]}
    return out


def _counted_twice(side, c, g, national=None):
    """One cargo of a country that UN Comtrade's total for that country holds twice (check K15, level "flag"): for how many partners, the customs figure, with that of the year
    before when the cargo rose, and the tonnage counted once, all in the first sentence (a page folds the rest); what the partners declare; the two customs procedures that
    hold the same tonnes; what ``national`` gives. Active only while the check fires for the latest year. The entry has, beside the text: `short` (one sentence for a total
    that holds the cargo), `partners` (the warning of the table on the other side), the year `y`, `sum` (Mt and bn USD of the customs file and counted once; the `rank` of the
    country in that file, and with the single count in its place, the figures of the others unchanged; at UN Comtrade the total `declared` and, on the `n` pairs that both
    sides declare, what the country and its partners declare, `est` the share of the latter that UN Comtrade estimated, from EST_SAID on) and `pairs`, by partner (_pair).
    The figures of the flows are not changed."""
    def entry(ctx):
        c2 = counted_twice(ctx.df, ctx.findings).get((side, c, g, ctx.y))
        if not c2:
            return None
        r, y = c2["r"], ctx.y
        mine, _, who, _, _, to, _ = SIDE[side]
        whose = possessive(name(c))
        a, b = list(r["procedures"])
        before = float(ctx.df[(ctx.df["group"] == g) & (ctx.df[mine] == c) & (ctx.df["year"] == y - 1)]["t"].sum()) / 1e6
        others_mt = ctx.df[(ctx.df["group"] == g) & (ctx.df[mine] != c) & (ctx.df["year"] == y)].groupby(mine)["t"].sum() / 1e6
        rank = [1 + int((others_mt > v).sum()) for v in (c2["v"], c2["once"])]
        rose = before > 0 and c2["v"] >= CM.RISE * before
        others = national(side, c, g, y) if national else []
        # partner by partner: the tonnes of the second procedure that the first one has too, with the same partner
        same = sum(min(x["procedures"].get(a, 0.0), x["procedures"].get(b, 0.0)) for x in r["partners"].values())
        whole = sum(x["procedures"].get(b, 0.0) for x in r["partners"].values())
        alike = "nearly the same tonnes" + (f" {to} the same {who}" if whole and same >= (1 - CM.SAME) * whole else "")
        whom = _for_whom(c2)
        # the part of the partners' sum whose weight UN Comtrade worked out: said from a tenth on (EST_SAID)
        est = sum(x["theirs"] for x in r["partners"].values() if x["theirs"] and x.get("est")) / r["reference"]
        said = [f"{counted([c2])}{whom}: {_printed(c2['v'])}{'' if whom else ' here'}{f', against {_printed(before)} in {y - 1}' if rose else ''} (CEPII BACI); counted once, "
                f"{smt(c2['once'])} in its declaration to UN Comtrade" + (f", which holds {smt(r['declared'])}" if side == "exports" else "")]
        guessed = f" ({est:.0%} of it weights estimated by UN Comtrade)" if est >= EST_SAID else ""
        pairs = f"On the {r['pairs']} pairs that both sides declare, the {who} declare {smt(r['reference'])}{guessed} and {name(c)} {smt(r['own'])}"
        read = f"(source: UN Comtrade, read on {_day(r['read'])})"
        if side == "exports":
            # word for word the same for every cargo of the country: a page that has several says it once (web/src/lib/commodityNotes.ts)
            said += [f"{pairs} {read}", f"{_cap(whose)} totals in UN Comtrade add two customs procedures, exports outright and exports after inward processing ({INWARD[side]}), that hold {alike}"]
        else:
            named = sorted(((p, x) for p, x in r["partners"].items() if x["theirs"] is not None and not x.get("est") and x["declared"] >= NAMED_MT), key=lambda t: (-t[1]["declared"], t[0]))[:NAMED]
            said += [pairs + (": " + ", ".join(f"{name(p)} {fig(x['theirs'])} against {smt(x['declared'])}" for p, x in named) if named else "") + f" {read}",
                     f"{_cap(whose)} total in UN Comtrade, {smt(r['declared'])}, is the sum of {smt(r['procedures'][a])} {PROCEDURE_WORDS[side][a]} and {smt(r['procedures'][b])} "
                     f"{PROCEDURE_WORDS[side][b]} ({INWARD[side]}): {alike}"]
        said += [_cap("; ".join(others))] if others else []
        if side == "imports":
            own = sorted(name(p) for p, x in c2["pairs"].items() if x["kind"] == "own")
            said += ["The atlas keeps the customs figures"
                     + (f"; in tonnes, those of {_and(own)} match {'their own declarations' if len(own) > 1 else 'its own declaration'}" if own else "")]
        s = ". ".join(said) + "."
        money = {"usd": round(c2["usd"], 3), "usdOnce": round(c2["usdOnce"], 3)} if c2["usd"] and c2["usdOnce"] else {}
        return {"text": s, "y": y, "short": _short(c2), "partners": _partners_table(c2),
                "sum": {"v": round(c2["v"], 3), "once": round(c2["once"], 3), **({"part": True} if _in_part(c2) else {}), **({"est": round(est, 3)} if est >= EST_SAID else {}), **money, "rank": rank, "declared": round(r["declared"], 3),
                        "own": round(r["own"], 3), "theirs": round(r["reference"], 3), "n": r["pairs"], "read": r["read"]},
                "pairs": {p: _pair(c2, p) for p in c2["pairs"]}}
    return entry


def country_note(active, c, elsewhere=()):
    """The one warning of a country's page on its cargoes counted twice, or None: {"y", "read", "text": which cargoes, and that they are too high; "rows": what UN Comtrade
    holds, in Mt, [{"side", "g", "label", "declared", "once", "theirs", "own"}], exports first; "notes": why the total holds the tonnes twice, and what the national
    publications give; "goods": the line above the two lists of all goods, whose totals hold the second count too}. No figure of the customs file stands in the rows: a
    table holds one source. The texts of the entries stand under the tables of the commodity pages: here eight cargoes would be eight notes. ``elsewhere``: the groups whose
    tonnage on the page comes from another source (sugar: USDA), where the value alone is concerned."""
    mine = [(side, e) for side in ("exports", "imports") for e in active.values() if e["kind"] == "counted-twice" and e[SIDE[side][0]] == c]
    if not mine:
        return None
    y, read = mine[0][1]["y"], max(e["sum"]["read"] for _, e in mine)
    listed = {side: [e for s, e in mine if s == side] for side in ("exports", "imports")}
    which = "; ".join(f"{side} of {_and([K.label(e['group']) for e in es])}" for side, es in listed.items() if es)
    dear = [e for _, e in mine if "usd" in e["sum"] and e["sum"]["usd"] > (1 + OWN) * e["sum"]["usdOnce"]]
    fair = [e for _, e in mine if e not in dear]
    how = _how([bool(e["sum"].get("part")) for _, e in mine])
    text = f"{'These cargoes' if len(mine) > 1 else 'This cargo'} of {name(c)} in {y} {'are' if len(mine) > 1 else 'is'} probably counted twice{how}, so too high here (CEPII BACI): {which}."
    # a share of a total that holds the second count too is too high with it, and a rank when another country lies between the two figures
    its, s = ("their", "s") if len(mine) > 1 else ("its", "")
    lower = [e for _, e in mine if e["sum"]["rank"][1] > e["sum"]["rank"][0]]
    too = [f"{its} share{s} of the world"] + ([f"{'some of ' if len(lower) < len(mine) else ''}{its} rank{s}"] if lower else [])
    if dear and fair:
        too = f"{', '.join(too)} and, {_and([K.label(e['group']) for e in fair])} apart, {its} value"
    else:
        too = _and(too + ([f"{its} value"] if dear else []))
    text += f" So {'are' if len(mine) > 1 or lower or dear else 'is'} {too}. Counted once, the shares of {its} customers and suppliers would differ too."
    apart = [K.label(e["group"]) for _, e in mine if e["group"] in elsewhere and "usd" in e["sum"]]
    if apart:
        text += f" For {_and(apart)} the value alone is concerned: {'their' if len(apart) > 1 else 'its'} tonnage, share and rank here come from another source."
    words = [f"{side}, {_and([PROCEDURE_WORDS[side][k] for k in sorted(PROCEDURE_WORDS[side])])} ({INWARD[side]})" for side, es in listed.items() if es]
    notes = [f"{_cap(possessive(name(c)))} total in UN Comtrade adds two customs procedures that hold nearly the same tonnes with the same partners: for {'; for '.join(words)}. "
             "The last two columns hold only the pairs that both sides declare."
             + "".join(f" {e['sum']['est']:.0%} of what the {SIDE[s][2]} declare of {K.label(e['group'])} are weights estimated by UN Comtrade." for s, e in mine if "est" in e["sum"])]
    notes += _national_notes(c, y, [(s, e["group"]) for s, e in mine])
    rows = [{"side": s, "g": e["group"], "label": K.cap_label(e["group"]), **{k: e["sum"][k] for k in ("declared", "once", "theirs", "own")}} for s, e in mine]
    goods = _goods(c, y, [side for side, es in listed.items() if es])
    return {"y": y, "read": read, "text": text, "rows": rows, "notes": notes, **({"goods": goods} if goods else {})}


def _goods(c, y, sides):
    """The line above the lists of all goods, the exports and the imports of a country, whose totals hold inward processing twice as its cargoes do: the declared value less that
    procedure (comtrade_mirror.goods_of). "" while the cache cannot give it."""
    try:
        of = CM.goods_of(CM.load()["years"][str(y)], c)
        once = {side: fig((of[side]["C00"] - of[side]["C06"]) / 1e3) for side in sides}
    except (OSError, KeyError, TypeError, ValueError):
        return ""
    if not once:
        return ""
    total = "The two totals below, and some of their lines, are" if len(once) > 1 else f"The total of the {sides[0]} below, and some of its lines, are"
    return (f"{total} probably too high: goods in inward processing are probably counted twice there, in whole or in part. Counted once, "
            + _and([f"the {side} {'are ' if i == 0 else ''}{v} bn USD" for i, (side, v) in enumerate(once.items())])
            + f" in {possessive(name(c))} declaration to UN Comtrade.")


def _national_notes(c, y, shown):
    """What the two Moroccan publications count once, a sentence for each, for the cargoes shown ([(side, group)]); [] for another country or year, or while the file cannot
    give every figure."""
    try:
        oc, ocp = _publications(c, y)
        # its fertilisers are one figure for all of them (chapter 31 of the nomenclature): it stands beside any fertiliser of the warning
        dressed = any(s == "exports" and any(code.startswith("31") for code in CM.CODES[g]) for s, g in shown)
        made = {g: x for g, x in oc["exports"].items() if ("exports", g) in shown or (g == "fertilisers" and dressed)}
        goods = [f"{smt(x['v'] / 1e3)} of {x['product']}{' of every kind' if g == 'fertilisers' else ''}" for g, x in made.items()]
        inward = ", nearly all of it after inward processing" if made and all(x["inward"] >= (1 - CM.SAME) * x["value"] for x in made.values()) else ""
        bought = [f"{K.label(g)} for {oc[g]['v']:,} {oc[g]['u']}" for s, g in shown if s == "imports"]
        parts = ([f"exports of {_and(goods)}{inward}"] if goods else []) + ([f"imports of {_and(bought)}"] if bought else [])
        out = [f"The {oc['publisher']}, {oc['who']}, counts them once in {y}: {'; '.join(parts)} (annual report {oc['report']})."] if parts else []
        sold = [f"{smt(x['v'] / 1e3)} of {x.get('product') or K.label(g)}" for g, x in ocp["sales"].items() if ("exports", g) in shown]
        used = [f"{ocp[g]['what']} {_figure(ocp[g])} {ocp[g]['u']} of {K.label(g)}" for s, g in shown if s == "imports"]
        parts = ([f"sold {_and(sold)}, its sales in Morocco included"] if sold else []) + used
        return out + ([f"{ocp['publisher']}, {ocp['who']}, in {y}: {'; '.join(parts)} (reference document for {ocp['report']})."] if parts else [])
    except (KeyError, TypeError, ValueError):
        return []


REF_YEAR = min(S19_UNSPECIFIED.values()) - 1  # the last year before Iran's crude was recorded under "Other Asia"

# id, kind, group, origin, destination (None = any), check it depends on, text
REGISTRY = [
    ("crude-irn", "unrecorded", "crude-oil", "IRN", None, None, _with_statement(_unrecorded("crude-oil", "IRN", REF_YEAR), _iran_statement)),
    ("crude-ven", "unrecorded", "crude-oil", "VEN", None, None, _unrecorded("crude-oil", "VEN", REF_YEAR)),
    ("crude-mys", "above-production", "crude-oil", "MYS", None, "K3", _above_production(
        "MYS", "flag", "Blending, or crude of other origins declared as Malaysian after ship-to-ship transfers,", stated=_malaysia_statement)),
    ("crude-are", "above-production", "crude-oil", "ARE", None, "K3", _above_production(
        "ARE", "watch", "Crude of other origins loaded or blended in the country and declared as Emirati")),
    ("crude-mex-s19", "destination", "crude-oil", "MEX", "TWN", None, _mex_s19),
    ("crude-rus-tur", "unrecorded", "crude-oil", "RUS", "TUR", None, _absent("crude-oil", "RUS", "TUR")),
    ("crude-kwt-vnm", "unrecorded", "crude-oil", "KWT", "VNM", None, _absent("crude-oil", "KWT", "VNM")),
    # a fall of the recorded exports of a producer whose production did not fall (GE1.11): kind "fall" is text only, it does not widen the
    # estimates of the passages (build_freight.unrecorded_through reads the kinds "unrecorded" and "break")
    ("crude-kwt", "fall", "crude-oil", "KWT", None, None, _fall("crude-oil", "KWT")),
    *[(f"grain-rus-{g}", "mirror", g, "RUS", None, None, _grain_gap(g, "RUS"))
      for g in ("wheat", "corn", "soybeans", "rapeseed", "soymeal", "soyoil")],
    ("rice-vnm", "mirror", "rice", "VNM", None, "K1", _mirror_k1("rice", "VNM")),
    ("urea-irn", "break", "urea", "IRN", None, None, _break("urea", "IRN")),
    ("urea-omn", "above-production", "urea", "OMN", None, "K10", _k10("urea", "OMN")),
    ("potash-blr", "break", "potash", "BLR", None, None, _with_rail(_break("potash", "BLR"))),
    ("potash-uzb", "break", "potash", "UZB", None, None, _break("potash", "UZB")),
    ("potash-tkm", "break", "potash", "TKM", None, None, _break("potash", "TKM")),
    ("hub-refined-products-nld", "hub", "refined-products", "NLD", None, None, _hub("refined-products", "NLD")),
    ("hub-refined-products-bel", "hub", "refined-products", "BEL", None, None, _hub("refined-products", "BEL")),
    ("hub-refined-products-sgp", "hub", "refined-products", "SGP", None, None, _hub("refined-products", "SGP")),
    ("hub-crude-oil-nld", "hub", "crude-oil", "NLD", None, "K3", _hub("crude-oil", "NLD", "K3")),
    ("refined-products-rus", "mirror", "refined-products", "RUS", None, None, _mirror("refined-products", "RUS")),
    ("lpg-irn", "unrecorded", "lpg", "IRN", None, None, _unrecorded_peak("lpg", "IRN")),
    ("lpg-omn-chn", "origin-unchecked", "lpg", "OMN", "CHN", None, _unchecked_pair("lpg", "OMN", "CHN", "IRN")),
    ("lpg-are-chn", "origin-unchecked", "lpg", "ARE", "CHN", None, _unchecked_pair("lpg", "ARE", "CHN", "IRN")),
    # a declared destination or origin that is a landlocked trading centre (FNCF, review GV6D.3): text only, no widening of the passages
    ("sulphur-qat-che", "landlocked-centre", "sulphur", "QAT", "CHE", None, _centre("sulphur", "QAT", "CHE", "d")),
    ("copper-refined-zmb-che", "landlocked-centre", "copper-refined", "ZMB", "CHE", None, _centre("copper-refined", "ZMB", "CHE", "d")),
    ("iron-ore-mys-che", "landlocked-centre", "iron-ore", "MYS", "CHE", None, _centre("iron-ore", "MYS", "CHE", "d")),
    ("iron-ore-che-mys", "landlocked-centre", "iron-ore", "CHE", "MYS", None, _centre("iron-ore", "CHE", "MYS", "o")),
    # a country whose declared total holds a cargo twice (check K15): the entry has the country alone, as the origin of an export or the destination of an import, and
    # applies to the pairs it names (`pairs`); it does not widen the passages
    *[(f"double-{g}-{c.lower()}", "counted-twice", g, c if side == "exports" else None, c if side == "imports" else None, "K15", _counted_twice(side, c, g, _national))
      for side, c, g in CM.reviewed()],
    # metals (audit C-035): groups without lanes, built by build_commodities.py from the same registry
    ("pgm-are-ind", "declaration", "pgm", "ARE", "IND", None, _price_gap("pgm", "platinum-group metals", "ARE", "IND", "platinum-m", "platinum")),
]


def build(df, findings, year, psd="load"):
    """Active entries for the latest year: {id: {kind, text, group, o, d, check, ...}}. df is the frame of clean();
    findings the output of checks.run(); psd the table of checks.psd_table() (loaded when not given; None to skip)."""
    if psd == "load":
        try:
            psd = K.psd_table()
        except Exception as e:  # a PSD file with another layout: the entries are built without it
            print(f"caveats: USDA PSD not read ({type(e).__name__}: {e})")
            psd = None
    c = Ctx(df, findings, year, psd)
    out = {}
    for cid, kind, g, o, d, check, fn in REGISTRY:
        made = fn(c)  # a text, or a dict of the text and of what the entry has beside it
        if made:
            more = dict(made) if isinstance(made, dict) else {"text": made}
            out[cid] = {"kind": kind, "text": more.pop("text"), "group": g, "o": o, "d": d, **({"check": check} if check else {}), **more}
    out.update(unit_value_entries(c.df, year))
    out.update(no_production_entries(c.df, year))
    return out


def unit_value_entries(df, year):
    """Entries for the pairs K13 finds: one per pair, active only while the pair is that far below the others."""
    return {f"uv-{r['group']}-{r['o']}-{r['d']}": {"kind": "declaration", "text": _low_unit_value(r), "group": r["group"], "o": r["o"], "d": r["d"],
                                                  "check": "K13"} for r in K.k13(df, year)}


def no_production_entries(df, year):
    """Entries for the exporters K14 finds: one per origin and group, active only while the EIA table gives the origin no production."""
    return {f"nop-{r['group']}-{r['o']}": {"kind": "no-production", "text": _no_production(r), "group": r["group"], "o": r["o"], "d": None,
                                           "check": "K14"} for r in K.k14(df, year)}


def lookup(active, group, o, d):
    """Id of the caveat that applies to a pair, or None. An entry for the pair wins over one for a cargo counted twice (the pair among its `pairs`), which wins over one for
    the origin. The site has the same rule (web/src/lib/caveats.ts, `caveatFor`)."""
    best = cargo = None
    for cid, e in active.items():
        if e["group"] != group or e["o"] not in (None, o) or e.get("d") not in (None, d):
            continue
        if "pairs" in e:
            cargo = cargo or (cid if pair_of(e, o, d) else None)
        elif e["o"] and e.get("d"):
            return cid
        elif e["o"]:
            best = best or cid
    return cargo or best
