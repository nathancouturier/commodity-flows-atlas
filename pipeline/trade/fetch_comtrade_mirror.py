"""
The reading of UN Comtrade behind checks K15 and K16 (comtrade_mirror.py, METHODOLOGY.md §1): what importers and exporters each declare for one year, for the cargoes of the lanes.

    .venv/bin/python -I pipeline/trade/fetch_comtrade_mirror.py --dry-run [--year 2024]                      # the plan: the requests, the answers already on disk (asks for nothing)
    .venv/bin/python -I pipeline/trade/fetch_comtrade_mirror.py --by-hand [--year 2024] [--max-requests N]   # a reading, by hand, on a machine whose network adds the key
    .venv/bin/python -I pipeline/trade/fetch_comtrade_mirror.py --from-file DIR [--read-date YYYY-MM-DD]     # the cache again from the answers on disk (no request)

A sitting is one request at a time, fetch_comtrade.MIN_INTERVAL seconds apart, at most fetch_comtrade.MAX_REQUESTS in all (the retries count), with the helper's own
client name and no contact. The rules are those of fetch_comtrade.py: this script never holds, reads, sets or prints a key, it refuses to run without --by-hand and
whenever GITHUB_ACTIONS is set, a refusal (HTTP 401, 403 or 429) ends the sitting at once and nothing is worked around. Every request goes through
pipeline/common/fetch.py. An answer already on disk under its name is not asked again, so that a sitting cut short is taken up by the next one.
    availability_<year>.json     the annual datasets of the year: which countries have declared, which with a breakdown by procedure, and since when
    mirror_<year>_<nn>.json      the imports and the exports that every country declares, by partner, for the codes of BATCHES (partner2Code 0, motCode 0, customsCode C00)
    codes_<year>.json            the same under the six-digit codes of SIX_DIGITS: the cargoes that the mirrors read by heading and that two countries often declare under two codes
    procedures_<year>_<M|X>.json the same codes by customs procedure, all partners together, for the countries with a breakdown
    detail_<year>_<ISO3>_<M|X>.json the reviewed cargoes of a country (comtrade_mirror.REVIEWED) by partner and by procedure, its imports (M) or its exports (X)
    headings_<year>_<ISO3>.json  what every country declares with that country under the headings of the reviewed six-digit codes (HEADINGS): some declare a heading alone
    total_<year>_<ISO3>.json     the imports and the exports of all goods that that country declares, by procedure

The answers as received stay under raw/comtrade-mirror (git ignores raw/) and are never committed. The cache, pipeline/cache/comtrade_mirror.json, holds sums only.
"""
import argparse
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
from common import fetch  # noqa: E402
import comtrade_mirror as CM  # noqa: E402  (the codes, the pattern and the cache)
import fetch_comtrade as FC  # noqa: E402  (the limits of a sitting, the refusals and the stops are the ones of the monthly reading)
import monthly_codes as MC  # noqa: E402
from hs_map import HS  # noqa: E402  (the codes of 1992 of each cargo group)

ROOT = CM.ROOT
RAW_DIR = os.path.join(ROOT, "raw", "comtrade-mirror")
DATA_URL = FC.HOST + "/data/v1/get/C/A/HS"
AVAILABILITY_URL = FC.HOST + "/data/v1/getDa/C/A/HS"
YEAR = 2024                   # the latest year of the customs file when the reading was made
NO_WEIGHT = 0.05              # a declaration whose rows without a weight hold more than this share of its value is not compared
WORLD = "W00"
FLOWS = {"imports": ("M", "X"), "exports": ("X", "M")}   # side -> (the country's own flow, that of its partners)

# the codes of each request of the mirrors: an answer holds at most fetch_comtrade.MAX_RECORDS rows (the largest of 2024 held 33,216)
BATCHES = [b.split() for b in (
    "2709 271111 271112 271113 2701 2702 2601 2603 2606",
    "2710",
    "1001 1005 1201 2304 1003 1007",
    "1507 1511 151211 151219 1205 1206 1514",
    "1006 1701",
    "2503 2802 281410 2510 2809 310210 310420 310530 310540 310221",
    "310430 3103 310520 310551 310559 310560 310230 310240 310280",
    "7204 7201 7203 2704 7403 7402 7601",
    "2604 7501 7502 2608 7901 2607 7801 2609 8001 2605 2602 2610 281820 283691 282520",
    "230630 230641 230649 0713",
    "5201 1801 0901",
    "7207 7208 7213 7214",
    "7206 7209 7210 7211 7212 7215 7216",
    "7217 7218 7219 7220 7221 7222 7223",
    "7224 7225 7226 7227 7228 7229",
    "720211 720219 720221 720229 720230 720241 720249 720260 810520 810530",
)]
GROUP_OF = {c: g for g, cs in CM.CODES.items() for c in cs}
# the headings of the six-digit codes of the reviewed cargoes, with every six-digit code under them: what a partner declares under a heading and none of its codes
HEADINGS = {"2814": ["281410", "281420"], "3105": ["310510", "310520", "310530", "310540", "310551", "310559", "310560", "310590"]}

# the six-digit codes of the cargoes that BATCHES reads by heading and that make nearly all of what check K16 finds: with them a finding names the code that each side declares
# (270120, coal briquettes, is under the heading and not in the atlas's group). The other cargoes of the check keep the headings or the codes of BATCHES
SIX_DIGITS = {"coal": ["270111", "270112", "270119", "270120", "270210", "270220"], "wheat": ["100111", "100119", "100191", "100199", "100110", "100190"],
              "phosphate-rock": ["251010", "251020"], "ferrous-scrap": ["720410", "720421", "720429", "720430", "720441", "720449", "720450"],
              "dri": ["720310", "720390"], "palm-oil": ["151110", "151190"]}
GROUP_OF_SIX = {c: g for g, cs in SIX_DIGITS.items() for c in cs}
MINOR_CODE = 0.01             # a code that holds less than this share of what one side of a pair declares is not kept

COLUMNS = ["side", "country", "group", "declared", "own", "partners", "pairs", "procedures"]
PAIR_COLUMNS = ["group", "o", "d", "customs", "seller", "seller_codes", "seller_estimated", "buyer", "buyer_codes", "buyer_estimated"]
DETAIL_COLUMNS = ["partner", "declared", "procedures", "usd", "theirs", "theirs_estimated", "theirs_usd", "theirs_heading"]


# ------------------------------------------------------------------------------------------------------------------ the answers
def names():
    """{UN numeric code: the atlas's code}: the table of CEPII BACI, whose numeric codes are UN Comtrade's (the answers leave the ISO3 codes empty)."""
    from clean import CODE_FIX   # the one place that says what S19 is; imported here, not at the top: clean needs pandas, which the plan does not
    return {n: CODE_FIX.get(iso, iso) for n, (iso, _) in MC.partner_numeric().items()}


def usable(doc):
    """The rows of an answer, else Shape: not an object, an error of the service, a count that is not that of the rows, or as many rows as a call may give."""
    if not isinstance(doc, dict):
        raise FC.Shape("the answer is not a JSON object")
    if doc.get("error"):
        raise FC.Shape("the service answers with an error: " + " ".join(str(doc["error"]).split())[:120])
    data = doc.get("data")
    if not isinstance(data, list) or doc.get("count") != len(data):
        raise FC.Shape("the count of the answer is not the number of its rows")
    if len(data) >= FC.MAX_RECORDS:
        raise FC.Shape(f"the answer holds {len(data)} records, as many as a call may give: it is not whole")
    return data


def rows_of(doc, year, flows, codes, reporters=None):
    """The rows of an answer that is what the plan asked for, else Shape: an answer that is not usable, or a row for another year, flow or reporter. A row for a code that
    no group uses is left out (an older answer on disk may hold more codes than BATCHES asks)."""
    out = []
    for r in usable(doc):
        if str(r["period"]) != str(year) or r["flowCode"] not in flows or (reporters is not None and r["reporterCode"] not in reporters):
            raise FC.Shape(f"a row is for reporter {r['reporterCode']}, flow {r['flowCode']}, period {r['period']}, which was not asked")
        if r["partner2Code"] != 0 or r["motCode"] != 0:
            raise FC.Shape("a row is broken down by second partner or by mode of transport, which was not asked")
        if str(r["cmdCode"]) in codes:
            out.append(r)
    return out


def add(entry, r):
    """Add a row to an entry: [kilograms, value of the rows with a weight, value of the rows without one, whether UN Comtrade estimated a weight]."""
    w, usd = r["netWgt"], float(r["primaryValue"] or 0)
    if isinstance(w, (int, float)) and not isinstance(w, bool) and w > 0:
        entry[0] += w
        entry[1] += usd
        entry[3] = entry[3] or bool(r["isNetWgtEstimated"])
    else:
        entry[2] += usd


def weight(entry):
    """The kilograms of an entry; None when it has none, or when more than NO_WEIGHT of its value stands in rows without a weight."""
    return entry[0] if entry and entry[0] > 0 and entry[2] <= NO_WEIGHT * (entry[1] + entry[2]) else None


def declarations(rows, iso, table, codes=None, group_of=GROUP_OF):
    """Add the rows of a mirror answer to {(flow, reporter, group): {partner or WORLD: entry}} and, given ``codes``, to the same table by code: {(flow, reporter, group):
    {partner or WORLD: {code: entry}}}. A country is not its own partner (goods that come back)."""
    seen = set()
    for r in rows:
        if r["customsCode"] != "C00":
            raise FC.Shape("a row of a mirror answer is for one customs procedure, and the total was asked")
        key = (r["flowCode"], r["reporterCode"], r["partnerCode"], str(r["cmdCode"]))
        if key in seen:
            raise FC.Shape(f"two rows for {key}")
        seen.add(key)
        rep, par = iso.get(r["reporterCode"]), WORLD if r["partnerCode"] == 0 else iso.get(r["partnerCode"])
        if rep and par and rep != par:
            code = str(r["cmdCode"])
            of = (r["flowCode"], rep, group_of[code])
            add(table.setdefault(of, {}).setdefault(par, [0.0, 0.0, 0.0, False]), r)
            if codes is not None:
                add(codes.setdefault(of, {}).setdefault(par, {}).setdefault(code, [0.0, 0.0, 0.0, False]), r)


def by_procedure(rows, iso, table):
    """Add the rows of an answer by procedure to {(flow, reporter, group): {partner or WORLD: {procedure: entry}}}, the total under C00."""
    for r in rows:
        rep, par = iso.get(r["reporterCode"]), WORLD if r["partnerCode"] == 0 else iso.get(r["partnerCode"])
        if rep and par:
            of = table.setdefault((r["flowCode"], rep, GROUP_OF[str(r["cmdCode"])]), {}).setdefault(par, {})
            add(of.setdefault(r["customsCode"], [0.0, 0.0, 0.0, False]), r)


def kt(kg):
    return round(kg / 1e6, 1)


def total_of(partners):
    """The kilograms that a country declares in all: its total, or the sum of its partners where UN Comtrade leaves the total without a weight, which it does as soon as
    one partner has none (China's imports of phosphate rock of 2024: 3 partners of 27, USD 30,000 of USD 203 million)."""
    whole = weight(partners.get(WORLD))
    if whole:
        return whole
    parts = [e for p, e in partners.items() if p != WORLD]
    return weight([sum(e[i] for e in parts) for i in range(3)]) if parts else None


def parts_of(entries, declared=None):
    """{procedure: kt} of a declaration, largest first, or None when it has no breakdown, when a part lacks a weight, or when the parts do not add up to its total (and,
    given ``declared`` kg, when that total is not the declaration that the mirrors hold: another set of codes was read)."""
    if not entries or "C00" not in entries or len(entries) < 2 or not all(weight(e) for e in entries.values()):
        return None
    total, parts = entries["C00"][0], {c: e[0] for c, e in entries.items() if c != "C00"}
    if abs(sum(parts.values()) - total) > 1e-3 * total or (declared is not None and abs(declared - total) > 1e-3 * total):
        return None
    return {c: kt(v) for c, v in sorted(parts.items(), key=lambda x: (-x[1], x[0])) if kt(v) > 0}


def case(side, c, g, table, procedures):
    """One row of the cache (COLUMNS): what the country declares, and on the pairs that both sides declare its own sum and its partners', with their number."""
    mine, theirs = FLOWS[side]
    partners = table.get((mine, c, g)) or {}
    declared = total_of(partners)
    a = b = n = 0
    for p in sorted(partners):
        x, y = weight(partners[p]), weight((table.get((theirs, p, g)) or {}).get(c)) if p != WORLD else None
        if x and y:
            a, b, n = a + x, b + y, n + 1
    parts = parts_of((procedures.get((mine, c, g)) or {}).get(WORLD), declared) if declared else None
    return [side, c, g, kt(declared) if declared else None, kt(a) if n else None, kt(b) if n else None, n, parts]


def musd(entry):
    """The declared value of an entry, with a weight or without, in million USD."""
    return round((entry[1] + entry[2]) / 1e6, 1) if entry else 0.0


def headings(rows, iso):
    """{(flow, reporter): {code: value, million USD}} of the answer on the headings."""
    out = {}
    for r in rows:
        if iso.get(r["reporterCode"]):
            out.setdefault((r["flowCode"], iso[r["reporterCode"]]), {})[str(r["cmdCode"])] = float(r["primaryValue"] or 0) / 1e6
    return out


def under_heading(of, g):
    """(million USD, heading) that a partner declares under a heading of the group and none of its six-digit codes, or (0.0, None). ``of``: its rows of `headings`."""
    for h in sorted({x[:4] for x in CM.CODES[g] if len(x) == 6}):
        rest = of.get(h, 0.0) - sum(v for code, v in of.items() if len(code) == 6 and code[:4] == h)
        if rest > NO_WEIGHT * of.get(h, 0.0):
            return round(rest, 1), h
    return 0.0, None


def detail(side, c, g, table, by_partner, heads, there):
    """The partners of a reviewed cargo (DETAIL_COLUMNS), largest first: what the country declares with each, by procedure, in tonnes and in value, and what the partner
    declares, in tonnes and in value: under the codes of the cargo, else under their heading alone (``heads``, `headings`), else None when UN Comtrade has no data of the
    partner for the year (``there``: the countries that it has)."""
    out = []
    mine, theirs = FLOWS[side]
    for p, entries in (by_partner.get((mine, c, g)) or {}).items():
        parts = parts_of(entries) if p != WORLD else None
        if parts:
            entry = (table.get((theirs, p, g)) or {}).get(c)
            said, usd, under = weight(entry), musd(entry), None
            if not entry:
                usd, under = under_heading(heads.get((theirs, p)) or {}, g) if p in there else (None, None)
            out.append([p, kt(entries["C00"][0]), parts, {k: musd(entries[k]) for k in parts}, kt(said) if said else None, bool(said and entry[3]), usd, under])
    return sorted(out, key=lambda x: (-x[1], x[0]))


def values(side, c, g, procedures):
    """The declared value of a reviewed cargo by procedure, million USD, in the order of the tonnages (parts_of)."""
    of = (procedures.get((FLOWS[side][0], c, g)) or {}).get(WORLD)
    return {code: musd(of[code]) for code in parts_of(of) or {}}


def others(side, c, g, year, table, by_partner, frame):
    """The partners of a reviewed cargo whose other pairs the customs file holds well above both declarations (comtrade_mirror.ABOVE, FLOOR_KT): see `others_of` there. A
    pair that one side alone declares is not in it."""
    mine, theirs = FLOWS[side]
    me, other = ("d", "o") if side == "imports" else ("o", "d")
    partners = {p for p in by_partner.get((mine, c, g)) or {} if p != WORLD}
    f = frame[(frame["group"] == g) & (frame["year"] == year) & (frame[me] != c)]
    out = {}
    for (p, q), t in (f[f[other].isin(partners)].groupby([other, me])["t"].sum() / 1e3).items():
        a, b = weight((table.get((theirs, p, g)) or {}).get(q)), weight((table.get((mine, q, g)) or {}).get(p))
        if a and b and CM.above(t, a / 1e6, b / 1e6):
            out.setdefault(p, []).append([q, kt(a), kt(b)])
    whole = {p: total_of(table[(theirs, p, g)]) for p in out}  # None where too much of what the partner declares has no weight
    return {p: {"declared": kt(whole[p]) if whole[p] else None, "pairs": sorted(rows, key=lambda x: (-x[1], x[0]))} for p, rows in sorted(out.items())}


def side_of(entry, codes):
    """What one side of a pair declares, for the cache: [kt, {code: kt} the largest first, whether UN Comtrade estimated the weight]. ``codes``: {code: entry}. A heading is
    marked as estimated as soon as one of its codes has no weight: where the codes hold nearly all of its tonnes, it is their own marks that count."""
    kg = {c: e[0] for c, e in codes.items() if e[0] > 0}
    whole = sum(kg.values())
    est = sum(e[0] for e in codes.values() if e[3]) > NO_WEIGHT * whole if whole >= (1 - NO_WEIGHT) * entry[0] else entry[3]
    return [round(entry[0] / 1e6, 3), {c: round(v / 1e6, 3) for c, v in sorted(kg.items(), key=lambda x: (-x[1], x[0])) if v >= MINOR_CODE * whole}, bool(est)]


def several_codes(g):
    """Whether a cargo group of the atlas holds several codes of the edition of 1992, the one of CEPII BACI: only there can one cargo stand under two of them."""
    return len(HS[g]) > 1 or any(c.endswith("*") for c in HS[g])


def pairs(year, table, codes, six, frame):
    """(rows, control). The rows: the pairs that both sides declare and that the customs file holds well above both declarations, or as their sum (comtrade_mirror.too_high), by
    cargo, origin and destination: PAIR_COLUMNS, in kt to the tonne, for the smallest pairs are of a thousand tonnes, and compared so, for the check has no other figure.
    ``codes`` and ``six`` are the declarations by code, as BATCHES and as SIX_DIGITS read them. The control: of all the pairs that both sides declare in tonnes, how many the
    customs file holds as the sum of the two, for the cargoes with one code of 1992 and for those with several: [pairs, sums] each."""
    f = frame[frame["group"].isin(CM.CODES) & (frame["year"] == year)]
    out, control = [], {"oneCode": [0, 0], "severalCodes": [0, 0]}
    for (g, o, d), t in sorted((f.groupby(["group", "o", "d"])["t"].sum() / 1e3).items()):
        x, y, t = (table.get(("X", o, g)) or {}).get(d), (table.get(("M", d, g)) or {}).get(o), round(t, 3)
        if not weight(x) or not weight(y):
            continue
        declared = round(x[0] / 1e6, 3), round(y[0] / 1e6, 3)
        of = control["severalCodes" if several_codes(g) else "oneCode"]
        of[0] += 1
        of[1] += CM.is_sum(t, *declared)
        if not CM.too_high(t, *declared):
            continue
        row = [g, o, d, t]
        for entry, flow, me, other in ((x, "X", o, d), (y, "M", d, o)):
            finer = (six.get((flow, me, g)) or {}).get(other)
            row += side_of(entry, finer or codes[(flow, me, g)][other])
        out.append(row)
    return out, control


def goods(rows, year):
    """The declared value of all goods by procedure, million USD: {"imports": {"C00": ..., the largest first}, "exports": {...}}."""
    out = {}
    for side, (flow, _) in FLOWS.items():
        of = {r["customsCode"]: round(float(r["primaryValue"] or 0) / 1e6, 1) for r in rows if r["flowCode"] == flow}
        out[side] = dict(sorted(of.items(), key=lambda x: (-x[1], x[0])))
    return out


def reduce_year(year, answers, frame, read_date):
    """The block of one year of the cache, from its answers ({name: JSON object}, taken one at a time) and the customs file."""
    iso = names()
    table, by_code, six, procedures, by_partner = {}, {}, {}, {}, {}
    avail = answers(f"availability_{year}")["data"]
    for i, codes in enumerate(BATCHES, 1):
        declarations(rows_of(answers(f"mirror_{year}_{i:02d}"), year, ("M", "X"), set(codes)), iso, table, by_code)
    declarations(rows_of(answers(f"codes_{year}"), year, ("M", "X"), set(GROUP_OF_SIX)), iso, {}, six, GROUP_OF_SIX)
    split = reporters_with_procedures(avail)
    for flow in ("M", "X"):
        by_procedure(rows_of(answers(f"procedures_{year}_{flow}"), year, (flow,), set(GROUP_OF), set(split)), iso, procedures)
    code = {v: k for k, v in sorted(iso.items(), reverse=True)}
    for c, sides in CM.REVIEWED.items():
        for side, groups in sides.items():
            flow, asked = FLOWS[side][0], {x for g in groups for x in CM.CODES[g]}
            by_procedure(rows_of(answers(f"detail_{year}_{c}_{flow}"), year, (flow,), asked, {code[c]}), iso, by_partner)
    heads = {c: headings(rows_of(answers(f"headings_{year}_{c}"), year, ("M", "X"), {x for h in headings_of(c) for x in (h, *HEADINGS[h])}), iso)
             for c in CM.REVIEWED if headings_of(c)}
    there = {iso.get(r["reporterCode"]) for r in avail}
    up = CM.rises(frame[frame["group"].isin(CM.CODES)], year)
    keys = set(up)
    keys |= {("imports" if flow == "M" else "exports", c, g) for (flow, c, g), of in procedures.items() if CM.same_tonnes(parts_of(of.get(WORLD)))}
    order = {"imports": 0, "exports": 1}
    dates = {r["reporterCode"]: str(r.get("firstReleased") or "")[:10] for r in avail}
    high, control = pairs(year, table, by_code, six, frame)
    return {"read": read_date, "reporters": sum(1 for r in avail if r["reporterCode"] in MC.partner_numeric()), "withProcedures": len(split),
            "firstReleased": {c: dates.get(code[c]) for c in CM.REVIEWED},
            "rising": {s: sum(1 for k in up if k[0] == s) for s in FLOWS},
            "columns": COLUMNS, "cases": [case(*k, table, procedures) for k in sorted(keys, key=lambda k: (order[k[0]], k[2], k[1]))],
            # the tonnes (kt) of the customs file that the pairs were taken from: the check tells by it that the file has changed since
            "customs": round(float(frame[frame["group"].isin(CM.CODES) & (frame["year"] == year)]["t"].sum()) / 1e3, 1),
            "control": control, "pairColumns": PAIR_COLUMNS, "pairs": high,
            "detailColumns": DETAIL_COLUMNS,
            "values": {c: {side: {g: values(side, c, g, procedures) for g in groups} for side, groups in sides.items()} for c, sides in CM.REVIEWED.items()},
            "goods": {c: goods(rows_of(answers(f"total_{year}_{c}"), year, ("M", "X"), {"TOTAL"}, {code[c]}), year) for c in CM.REVIEWED},
            "others": {c: {side: {g: x for g in groups if (x := others(side, c, g, year, table, by_partner, frame))} for side, groups in sides.items()}
                       for c, sides in CM.REVIEWED.items()},
            "detail": {c: {side: {g: detail(side, c, g, table, by_partner, heads.get(c) or {}, there) for g in groups} for side, groups in sides.items()}
                       for c, sides in CM.REVIEWED.items()}}


# ------------------------------------------------------------------------------------------------------------------ the plan and the sitting
def reporters_with_procedures(avail):
    """The numeric codes of the countries whose annual dataset is broken down by customs procedure (the European Union as one reporter, 97, is not a country)."""
    return sorted({r["reporterCode"] for r in avail if r.get("isExtendedCustomsCode") and r["reporterCode"] in MC.partner_numeric()})


def plan(year, avail=None):
    """The requests of a sitting, in order: (name of the answer, address, parameters). The countries of the requests by procedure are read from the availability answer
    (None before it is there: the parameter then says so)."""
    whole = [(k, v) for k, v in FC.FILTERS]
    out = [(f"availability_{year}", AVAILABILITY_URL, [("period", year)])]
    for i, codes in enumerate(BATCHES, 1):
        out.append((f"mirror_{year}_{i:02d}", DATA_URL, [("period", year), ("cmdCode", ",".join(codes)), ("flowCode", "M,X")] + whole))
    out.append((f"codes_{year}", DATA_URL, [("period", year), ("cmdCode", ",".join(GROUP_OF_SIX)), ("flowCode", "M,X")] + whole))
    who = ",".join(map(str, reporters_with_procedures(avail))) if avail else "<the countries with a breakdown>"
    every = ",".join(c for codes in BATCHES for c in codes)
    for flow in ("M", "X"):
        out.append((f"procedures_{year}_{flow}", DATA_URL,
                    [("reporterCode", who), ("period", year), ("cmdCode", every), ("flowCode", flow), ("partnerCode", 0), ("partner2Code", 0), ("motCode", 0)]))
    number = {v: k for k, v in sorted(names().items(), reverse=True)}
    for c, sides in CM.REVIEWED.items():
        for side, groups in sides.items():
            flow = FLOWS[side][0]
            out.append((f"detail_{year}_{c}_{flow}", DATA_URL,
                        [("reporterCode", number[c]), ("period", year), ("cmdCode", ",".join(x for g in groups for x in CM.CODES[g])), ("flowCode", flow), ("partner2Code", 0), ("motCode", 0)]))
        heads = ",".join(x for h in headings_of(c) for x in (h, *HEADINGS[h]))
        if heads:
            out.append((f"headings_{year}_{c}", DATA_URL, [("period", year), ("partnerCode", number[c]), ("cmdCode", heads), ("flowCode", "M,X")] + whole))
        out.append((f"total_{year}_{c}", DATA_URL,
                    [("reporterCode", number[c]), ("period", year), ("cmdCode", "TOTAL"), ("flowCode", "M,X"), ("partnerCode", 0), ("partner2Code", 0), ("motCode", 0)]))
    return out


def headings_of(c):
    """The headings of the six-digit codes under which the reviewed cargoes of a country are read, in order."""
    return sorted({x[:4] for groups in CM.REVIEWED[c].values() for g in groups for x in CM.CODES[g] if len(x) == 6})


class Sitting:
    """The requests of one run: one at a time, MIN_INTERVAL apart, at most ``cap`` (the retries count), and the stops of fetch_comtrade.py. ``request`` is
    pipeline/common/fetch.py's; tests give another."""

    def __init__(self, cap=FC.MAX_REQUESTS, request=None, clock=time.monotonic):
        self.cap, self.made, self.table = cap, 0, []
        self.request, self.clock = request or fetch.request, clock

    def get(self, name, url, params):
        for attempt in range(1, FC.ATTEMPTS + 1):
            if self.made >= self.cap:
                raise FC.Stop(f"the {self.cap} requests of the sitting are made")
            self.made += 1
            t0 = self.clock()
            try:
                r = self.request(url, params=params, attempts=1, min_interval=FC.MIN_INTERVAL, timeout=(20, 180))
            except fetch.FetchError as e:
                status = FC.http_status(e)
                self.table.append((name, status or "error", None, self.clock() - t0))
                if status in FC.REFUSED:
                    raise FC.Refused(FC.Sitting.refusal(status))
                if attempt == FC.ATTEMPTS:
                    raise FC.Stop(f"{name}: {e} after {FC.ATTEMPTS} attempts")
                continue
            try:
                doc = r.json()
            except ValueError:
                self.table.append((name, getattr(r, "status_code", "?"), None, self.clock() - t0))
                raise FC.Stop(f"{name}: the answer is not JSON: nothing more is asked")
            finally:
                r.close()
            if isinstance(doc, dict) and doc.get("statusCode") in FC.REFUSED:
                self.table.append((name, doc["statusCode"], None, self.clock() - t0))
                raise FC.Refused(FC.Sitting.refusal(doc["statusCode"]))
            rows = len(doc["data"]) if isinstance(doc, dict) and isinstance(doc.get("data"), list) else None
            self.table.append((name, getattr(r, "status_code", 200), rows, self.clock() - t0))
            return doc


def path_of(directory, name):
    return os.path.join(directory, name + ".json")


def read_answer(directory, name):
    with open(path_of(directory, name), encoding="utf-8") as f:
        return json.load(f)


def sit(year, directory, sitting):
    """Ask for every answer of the plan that is not on disk, each written as received before the next is asked. The answers by procedure need the availability list."""
    os.makedirs(directory, exist_ok=True)
    avail = None
    for i in range(len(plan(year))):
        name, url, params = plan(year, avail)[i]
        if not os.path.exists(path_of(directory, name)):
            doc = sitting.get(name, url, params)
            try:
                usable(doc)  # before it is written: an answer on disk is never asked again
            except FC.Shape as e:
                raise FC.Stop(f"{name}: {e}; it is not written, and nothing more is asked")
            with open(path_of(directory, name), "w", encoding="utf-8") as f:
                json.dump(doc, f)
        if i == 0:
            avail = read_answer(directory, name)["data"]


# ------------------------------------------------------------------------------------------------------------------ the cache
def text_of(doc):
    """The cache as it is written: one cargo and one partner a line, so that a new reading shows as the lines it changes."""
    def dump(v, pad):
        if isinstance(v, dict) and any(isinstance(x, (dict, list)) for x in v.values()):
            return "{\n" + ",\n".join(f"{pad} {json.dumps(k)}: {dump(x, pad + ' ')}" for k, x in v.items()) + f"\n{pad}}}"
        if isinstance(v, list) and v and all(isinstance(x, list) for x in v):
            return "[\n" + ",\n".join(f"{pad} {json.dumps(x)}" for x in v) + f"\n{pad}]"
        return json.dumps(v, ensure_ascii=False)
    return dump(doc, "") + "\n"


def write(year, block, path=CM.CACHE_FILE):
    """Put a year's block in the cache; the other years stay."""
    doc = {"source": "UN Comtrade", "credit": CM.CREDIT, "url": DATA_URL, "unit": "thousand tonnes, net weight", "years": {}}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            doc["years"] = json.load(f)["years"]
    doc["years"][str(year)] = block
    doc["years"] = dict(sorted(doc["years"].items()))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text_of(doc))
    CM._DOC.pop(path, None)
    return doc


def customs_file():
    """The customs file as the checks read it (clean.py, without the rows that another source adds)."""
    import pandas as pd
    from clean import clean, customs_frame
    return customs_frame(clean(pd.read_csv(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"))))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1].strip())
    ap.add_argument("--by-hand", action="store_true", help="a reading by hand: the only way to make a request")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and ask for nothing")
    ap.add_argument("--from-file", metavar="DIR", help="write the cache from the answers saved in DIR, with no request")
    ap.add_argument("--year", type=int, default=YEAR, help=f"the year read (default {YEAR})")
    ap.add_argument("--max-requests", type=int, default=FC.MAX_REQUESTS, help=f"requests in the sitting, retries included (at most {FC.MAX_REQUESTS})")
    ap.add_argument("--read-date", default=None, help="the date the answers were read (default: that of the newest answer on disk, UTC)")
    ap.add_argument("--raw", default=RAW_DIR)
    ap.add_argument("--cache", default=CM.CACHE_FILE)
    args = ap.parse_args(argv)
    if os.environ.get("GITHUB_ACTIONS"):
        print("refused: this script reads by hand, on a machine whose network adds the key; a job on GitHub has no key and never runs it")
        return 2
    directory = args.from_file or args.raw
    if args.dry_run:
        steps = plan(args.year)
        there = [n for n, _, _ in steps if os.path.exists(path_of(directory, n))]
        print(f"UN Comtrade, annual declarations of {args.year}: {len(steps)} requests, one at a time, {FC.MIN_INTERVAL:g} s apart, at most {FC.MAX_REQUESTS} in a sitting (retries count)")
        for n, url, params in steps:
            print(f"  {'on disk' if n in there else 'to ask ':7s}  {n}  {url}?" + "&".join(f"{k}={v}" for k, v in params))
        print(f"  {len(steps) - len(there)} to ask; nothing is asked and nothing is written")
        return 0
    if not args.from_file and not args.by_hand:
        print("refused: a reading asks UN Comtrade for data and is done by hand: run it again with --by-hand")
        return 2
    if not 1 <= args.max_requests <= FC.MAX_REQUESTS:
        print(f"refused: a sitting makes at most {FC.MAX_REQUESTS} requests")
        return 2
    if not args.from_file:
        sitting = Sitting(cap=args.max_requests)
        try:
            sit(args.year, directory, sitting)
        except FC.Stop as e:
            print("stopped: " + str(e))
            return 1
        finally:
            for name, status, rows, wall in sitting.table:
                print(f"  {name:28s} {status!s:>6} {'-' if rows is None else rows:>7} rows {wall:6.1f} s")
            print(f"{sitting.made} requests made of at most {sitting.cap}")
    missing = [n for n, _, _ in plan(args.year) if not os.path.exists(path_of(directory, n))]
    if missing:
        print("not written: no answer on disk for " + ", ".join(missing))
        return 1
    newest = max(os.path.getmtime(path_of(directory, n)) for n, _, _ in plan(args.year))
    date = args.read_date or datetime.datetime.fromtimestamp(newest, datetime.timezone.utc).date().isoformat()
    block = reduce_year(args.year, lambda name: read_answer(directory, name), customs_file(), date)
    write(args.year, block, args.cache)
    print(f"wrote {os.path.relpath(args.cache, ROOT)}: {args.year}, {len(block['cases'])} cargoes ({block['rising']['imports']} imports and {block['rising']['exports']} exports rise), "
          f"{len(block['pairs'])} pairs above both declarations or their sum, {block['reporters']} datasets, {block['withProcedures']} with a breakdown by procedure")
    return 0


if __name__ == "__main__":
    sys.exit(main())
