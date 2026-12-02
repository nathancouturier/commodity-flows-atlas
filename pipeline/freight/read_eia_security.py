"""Read two tables of the EIA's "Global Energy Security Data" page by hand, and fill the chokepoint flows that cite it.

    .venv/bin/python -I pipeline/freight/read_eia_security.py                      # the live page (robots file first)
    .venv/bin/python -I pipeline/freight/read_eia_security.py --from-file PAGE.html --read 2026-11

The page is the supplement of the U.S. Energy Information Administration's Short-Term Energy Outlook, released after each
STEO (https://www.eia.gov/outlooks/steo/report/energysecurity/article.php). Table 2 gives the volume of crude oil and
petroleum liquids through the chokepoints and around the Cape of Good Hope, by quarter, in million barrels a day; Table 4 gives
the Strait of Hormuz by product, and its LNG row is in billion cubic feet a day (the unit of a row is read from its own
label, not from the title of the table). Nothing else of the page is read.

The whole of both tables is read and validated (the checks below), but the cache keeps only the cells the build uses: the cells that
the share rows of pipeline/freight/chokepoints.json name (`from`: a table, a row and a quarter) and the cells that the sentences of
data/freight/events.json quote (EVENT_CELLS), each with its row's unit, the title of its table, the quarters of the table's header, the
release dates of the supplement and of the outlook, and the month the page was read. The other passages, the world total, the Hormuz
product rows and the quarters nobody names are not kept: the registry says that no page read settles whether these totals may be
redistributed, so the tracked cache holds no more of the tables than the site shows. No note of the tables is kept either: no row prints one
(the caution of the Hormuz rows is the page's own sentence about 2026 volumes, quoted in tests/fixtures/eia_steo_security_quotations.json).

The result is written to pipeline/cache/eia_steo_security.json (tracked) only when every check passes; otherwise the reason
is printed and the old file stays; so does a cell that chokepoints.json or EVENT_CELLS names and the page lacks. Nothing is scheduled: the
script is run by hand after a release (the monthly release watcher, pipeline/common/release_watch.json, says when), and build_freight.py
reads the cache through fill_shares(), so the numbers of the share rows that cite the table stand in the cache and nowhere else.

Live mode asks through the shared downloader (pipeline/common/fetch.py): the robots file of the host first, then the page only
if the rules allow its path. A robots file that cannot be read (anything but a 404 or a 410) stops the run. With --from-file
nothing is requested.
"""
import argparse
import datetime
import html.parser
import json
import os
import re
import sys
import urllib.robotparser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import fetch  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.path.join(ROOT, "pipeline", "cache", "eia_steo_security.json")
URL = "https://www.eia.gov/outlooks/steo/report/energysecurity/article.php"
ROBOTS = "https://www.eia.gov/robots.txt"
SOURCE_ID = "eia-steo-security"

# the tables read, found by their captions (the number alone is not trusted: the page renumbers when it adds a table)
CAPTIONS = {
    "2": re.compile(r"^Table 2\. Volume of crude oil and petroleum liquids transported through world chokepoints"),
    "4": re.compile(r"^Table 4\. Volume of crude oil, condensate, petroleum products, and liquefied natural gas transported "
                    r"through the Strait of Hormuz"),
}
# the unit sentences the page uses, and the short form the atlas writes
UNITS = {"million barrels per day": "mb/d", "billion cubic feet per day": "bcf/d"}
PASSAGES = ["Strait of Malacca", "Strait of Hormuz", "Suez Canal and SUMED Pipeline", "Bab el-Mandeb", "Danish Straits",
            "Turkish Straits (Dardanelles)", "Panama Canal", "Cape of Good Hope"]
WORLD = "World total oil supply"
HORMUZ_ROWS = ["Total oil flows through the Strait of Hormuz", "Crude oil and condensate", "Petroleum products",
               "LNG flows through the Strait of Hormuz"]
# the cells the sentences of data/freight/events.json quote (the Hormuz and Bab el-Mandeb events: test_chokepoints_sources.py compares each
# figure of the sentence with the cache): (table, row, quarter)
EVENT_CELLS = [("2", "Strait of Hormuz", q) for q in ("4Q25", "2Q26", "3Q26")] + \
              [("4", "LNG flows through the Strait of Hormuz", q) for q in ("4Q25", "2Q26", "3Q26")] + \
              [("2", "Bab el-Mandeb", q) for q in ("1Q26", "2Q26", "3Q26")]
SPEC = os.path.join(HERE, "chokepoints.json")
MAX_CELL = 200  # a cell above this is not a volume in these tables (the largest is the world's supply, near 110)
QUARTER = re.compile(r"^([1-4])Q(\d\d)$")


class Refused(Exception):
    """The page is not what was expected: nothing is written."""


class _Tables(html.parser.HTMLParser):
    """The tables of a page as {caption, rows: [[cell text]]}; the text of a <sup> (a footnote letter) is left out."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self._t, self._row, self._cell, self._in_caption, self._sup = [], None, None, None, False, 0

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._t = {"caption": "", "rows": []}
            self.tables.append(self._t)
        elif self._t is None:
            return
        elif tag == "caption":
            self._in_caption = True
        elif tag == "tr":
            self._row = []
            self._t["rows"].append(self._row)
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
            self._row.append(self._cell)
        elif tag == "sup":
            self._sup += 1

    def handle_endtag(self, tag):
        if tag == "table":
            self._t = self._row = self._cell = None
        elif tag == "caption":
            self._in_caption = False
        elif tag in ("td", "th"):
            self._cell = None
        elif tag == "sup" and self._sup:
            self._sup -= 1

    def handle_data(self, data):
        if self._t is None or self._sup:
            return
        if self._in_caption:
            self._t["caption"] += data
        elif self._cell is not None:
            self._cell.append(data)


def _text(parts):
    return " ".join("".join(parts).replace("\xa0", " ").split())


def tables_of(page):
    p = _Tables()
    p.feed(page)
    return [{"caption": _text([t["caption"]]), "rows": [[_text(c) for c in r] for r in t["rows"]]} for t in p.tables]


def _date(text, what):
    try:
        return datetime.datetime.strptime(text, "%B %d, %Y").date().isoformat()
    except ValueError:
        raise Refused(f"{what}: {text!r} is not a date written as 'November 16, 2026'")


def release_dates(page):
    """(date of the supplement, date of the Short-Term Energy Outlook it goes with), both ISO. The supplement's date is the one the
    EIA's acknowledgment asks for; the page head carries the STEO's own."""
    sup = re.findall(r'<span class="releasedate">\s*Release Date:\s*([A-Z][a-z]+ \d{1,2}, \d{4})\s*</span>', page)
    steo = re.findall(r"<strong>\s*Release Date:\s*</strong>\s*([A-Z][a-z]+ \d{1,2}, \d{4})", page)
    if len(sup) != 1:
        raise Refused(f"the release date of the supplement was found {len(sup)} times, not once (the page's layout changed?)")
    if len(steo) != 1:
        raise Refused(f"the release date of the Short-Term Energy Outlook was found {len(steo)} times, not once")
    released, outlook = _date(sup[0], "supplement release date"), _date(steo[0], "STEO release date")
    if released < outlook:
        raise Refused(f"the supplement ({released}) is dated before the Short-Term Energy Outlook ({outlook})")
    return released, outlook


def _label(raw, known):
    """(name, unit phrase or None): the row label without its footnote letter and without the unit it states."""
    unit = None
    m = re.search(r"\s*\(([^()]*\bper day)\)\s*$", raw)
    if m:
        unit = m.group(1).strip()
        raw = raw[:m.start()]
    name = raw.strip()
    if name not in known and len(name) > 1 and name[-1].islower() and name[:-1].rstrip() in known:
        name = name[:-1].rstrip()  # a footnote letter glued to the name when the markup is flattened ("Danish Straitsa")
    return name, unit


def _quarters(row, where):
    qs = row[1:]
    if len(qs) != 6 or row[0]:
        raise Refused(f"{where}: the header row does not hold six quarters ({row})")
    ordinal = []
    for q in qs:
        m = QUARTER.match(q)
        if not m:
            raise Refused(f"{where}: {q!r} is not a quarter such as 2Q26")
        ordinal.append(int(m.group(2)) * 4 + int(m.group(1)))
    if ordinal != list(range(ordinal[0], ordinal[0] + 6)):
        raise Refused(f"{where}: the quarters are not six in order ({qs})")
    return qs


def read_table(key, tab, expected):
    where = f"Table {key}"
    caption, rows = tab["caption"], tab["rows"]
    unit_phrase, quarters, data = None, None, []
    for r in rows:
        cells = [c for c in r]
        if len(cells) == 1:
            if quarters is None and cells[0]:
                unit_phrase = cells[0]  # the line under the caption: "million barrels per day" (the notes under the table are not read)
        elif quarters is None and cells and not cells[0] and any(cells[1:]):
            quarters = _quarters(cells, where)
        elif cells and cells[0]:
            data.append(cells)
    if unit_phrase not in UNITS:
        raise Refused(f"{where}: the unit {unit_phrase!r} is not one the atlas knows ({sorted(UNITS)})")
    if quarters is None:
        raise Refused(f"{where}: no row of quarters")
    out = {"title": caption, "u": UNITS[unit_phrase], "quarters": list(quarters), "rows": {}}
    row_units = {}
    for cells in data:
        name, unit = _label(cells[0], expected)
        if unit is not None:
            if unit not in UNITS:
                raise Refused(f"{where}, row {name!r}: the unit {unit!r} is not known")
            if UNITS[unit] != out["u"]:
                row_units[name] = UNITS[unit]
        if name in out["rows"]:
            raise Refused(f"{where}: the row {name!r} is there twice")
        vals = cells[1:]
        if len(vals) != 6:
            raise Refused(f"{where}, row {name!r}: {len(vals)} cells, not six")
        nums = []
        for q, c in zip(quarters, vals):
            if not re.fullmatch(r"\d+(?:\.\d+)?", c):
                raise Refused(f"{where}, row {name!r}, {q}: {c!r} is not a number")
            v = float(c)
            if not 0 <= v <= MAX_CELL:
                raise Refused(f"{where}, row {name!r}, {q}: {v} is outside 0 to {MAX_CELL}")
            nums.append(v)
        out["rows"][name] = nums
    missing = [n for n in expected if n not in out["rows"]]
    if missing:
        raise Refused(f"{where}: the rows {missing} are missing")
    if row_units:
        out["rowUnits"] = row_units
    return out


def parse(page, read):
    """The cache document of a saved or downloaded page, or Refused. `read` is the month ("YYYY-MM") the page was read."""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", read or ""):
        raise Refused(f"the month read, {read!r}, is not YYYY-MM")
    found = {}
    for t in tables_of(page):
        for key, rx in CAPTIONS.items():
            if rx.match(t["caption"]):
                if key in found:
                    raise Refused(f"Table {key} is on the page twice")
                found[key] = t
    for key in CAPTIONS:
        if key not in found:
            raise Refused(f"Table {key} was not found by its caption (the page's layout changed?)")
    released, steo = release_dates(page)
    tables = {"2": read_table("2", found["2"], PASSAGES + [WORLD]), "4": read_table("4", found["4"], HORMUZ_ROWS)}
    if tables["2"]["quarters"] != tables["4"]["quarters"]:
        raise Refused("Tables 2 and 4 do not cover the same quarters")
    r2 = tables["2"]["rows"]
    if not any(r2["Strait of Hormuz"]) and not any(r2["Strait of Malacca"]):
        raise Refused("Hormuz and Malacca are both zero in every quarter")
    # the two tables give the same figure for Hormuz: a column that slipped would make them differ
    if any(abs(a - b) > 0.05 for a, b in zip(r2["Strait of Hormuz"], tables["4"]["rows"][HORMUZ_ROWS[0]])):
        raise Refused("Table 4's total for Hormuz differs from Table 2's row for Hormuz")
    return {"s": SOURCE_ID, "url": URL, "released": released, "steo": steo, "read": read, "tables": tables}


def wanted_cells(spec_path=SPEC):
    """The cells the build uses, as a set of (table, row, quarter): those the share rows of the chokepoint specification name and those the
    events quote."""
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    cells = set(EVENT_CELLS)
    for c in spec:
        for s in c.get("shares", []):
            frm = s.get("from")
            if frm:
                cells.add((str(frm["table"]), frm["row"], frm["quarter"]))
    return cells


def keep(doc, cells):
    """The cache document: the tables of `doc` (as parse() returns them, validated whole) cut down to the cells named, each row as
    {quarter: value}. A cell named that the tables lack is a refusal, so that nothing is written."""
    lacking = []
    tables = {}
    for key, t in doc["tables"].items():
        rows = {}
        for name, vals in t["rows"].items():
            mine = {q: v for q, v in zip(t["quarters"], vals) if (key, name, q) in cells}
            if mine:
                rows[name] = mine
        tables[key] = {"title": t["title"], "u": t["u"], "quarters": t["quarters"], "rows": rows}
        units = {n: u for n, u in t.get("rowUnits", {}).items() if n in rows}
        if units:
            tables[key]["rowUnits"] = units
        lacking += [c for c in cells if c[0] == key and (c[1] not in t["rows"] or c[2] not in t["quarters"])]
    lacking += [c for c in cells if c[0] not in doc["tables"]]
    if lacking:
        raise Refused(f"cells that the build names are not on the page: {sorted(set(lacking))}")
    return {**{k: v for k, v in doc.items() if k != "tables"}, "tables": tables}


def write_cache(doc, path=CACHE):
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def allowed_by_robots(get_text=None):
    """True when the host's robots file allows the page for the downloader's client. A file that answers 404 or 410 means the host
    has none; any other failure to read it raises Refused (the rules are unknown, so nothing is asked)."""
    get = get_text or fetch.get_text
    try:
        text = get(ROBOTS)
    except fetch.FetchError as e:
        if str(e).startswith(("HTTP 404", "HTTP 410")):
            return True
        raise Refused(f"the robots file could not be read ({e}): the page is not requested")
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(text.splitlines())
    return rp.can_fetch(fetch.USER_AGENT, URL)


def read_live(get_text=None, today=None, cache=CACHE, cells=None):
    """The robots file, then the page if its path is allowed; writes the cache when the page passes every check."""
    get = get_text or fetch.get_text
    if not allowed_by_robots(get):
        raise Refused(f"robots.txt disallows {URL} for this client: nothing is requested")
    try:
        page = get(URL)
    except fetch.FetchError as e:
        raise Refused(f"the page could not be read ({e})")
    month = (today or datetime.datetime.now(datetime.timezone.utc).date()).strftime("%Y-%m")
    doc = keep(parse(page, month), wanted_cells() if cells is None else cells)
    write_cache(doc, cache)
    return doc


def read_file(path, read, cache=CACHE, cells=None):
    with open(path, encoding="utf-8", errors="replace") as f:
        page = f.read()
    doc = keep(parse(page, read), wanted_cells() if cells is None else cells)
    write_cache(doc, cache)
    return doc


# ---- the figures of data/freight/chokepoints.json that cite the table (used by build_freight.py)

def load_cache(path=CACHE):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cell(cache, table, row, quarter):
    """(value, unit) of one cell of the cache, or KeyError naming what is missing. The cache keeps only the cells the build names: a cell
    added to chokepoints.json is read from the page again (read_eia_security.py)."""
    t = cache["tables"].get(str(table))
    if t is None:
        raise KeyError(f"the cache has no Table {table}")
    if quarter not in t["quarters"]:
        raise KeyError(f"Table {table} of the cache has no quarter {quarter!r} (the page's table has {t['quarters']})")
    if row not in t["rows"] or quarter not in t["rows"][row]:
        raise KeyError(f"Table {table} of the cache does not hold the cell {row!r} {quarter}: read the page again with read_eia_security.py, "
                       "which keeps the cells that chokepoints.json names")
    return t["rows"][row][quarter], t.get("rowUnits", {}).get(row, t["u"])


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d:%B} {d.year}"


def fill_shares(chk, cache, events):
    """Replace every share row written as {"k", "from": {table, row, quarter}, "note"} by {"k", "f": {v, u, y, s, n}} with the value
    read from the cache. `{date:<event id>}` in a note is the date of that event of events.json, written out. A cell the cache
    lacks stops the build (KeyError)."""
    dates = {e["id"]: e["date"] for e in events}
    n = 0
    for c in chk:
        for i, s in enumerate(c.get("shares", [])):
            spec = s.get("from")
            if spec is None:
                continue
            try:
                v, u = cell(cache, spec["table"], spec["row"], spec["quarter"])
            except KeyError as e:
                raise KeyError(f"chokepoint {c['id']}, share {i}: {e.args[0]}") from None
            note = re.sub(r"\{date:([^}]+)\}", lambda m: long_date(dates[m.group(1)]), s.get("note", ""))
            head = f"EIA, Global Energy Security Data, {long_date(cache['released'])}, Table {spec['table']}"
            c["shares"][i] = {"k": s["k"], "f": {"v": v, "u": u, "y": spec["quarter"], "s": cache["s"],
                                                 "n": head + (". " + note if note else "")}}
            n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from-file", metavar="PATH", help="parse a saved copy of the page (no request)")
    ap.add_argument("--read", metavar="YYYY-MM", help="the month the saved page was read (required with --from-file)")
    args = ap.parse_args(argv)
    try:
        if args.from_file:
            if not args.read:
                ap.error("--read YYYY-MM is required with --from-file")
            doc = read_file(args.from_file, args.read, CACHE)
        else:
            if args.read:
                ap.error("--read goes with --from-file; a live reading is dated by the day it is run")
            doc = read_live(cache=CACHE)
    except (Refused, OSError) as e:
        print(f"read_eia_security: nothing written: {e}", file=sys.stderr)
        return 1
    t2 = doc["tables"]["2"]
    n = sum(len(r) for t in doc["tables"].values() for r in t["rows"].values())
    print(f"read_eia_security: {os.path.relpath(CACHE, ROOT)} written; supplement of {doc['released']} (STEO of {doc['steo']}), "
          f"read {doc['read']}, quarters {t2['quarters'][0]} to {t2['quarters'][-1]}; "
          f"{n} cells kept ({len(t2['rows'])} rows of Table 2, {len(doc['tables']['4']['rows'])} of Table 4)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
