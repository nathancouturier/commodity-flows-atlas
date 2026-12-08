"""
Reads the two Wikipedia lists of proved reserves, from the pages' own address, into the tracked cache
pipeline/cache/reserves_oil_gas.json that build_commodities.py reads (the `reserves` table of the Crude oil and Natural gas pages).
The pages of the cache were fetched once, on 2 December 2026, after the site's robots file; a refresh starts from two pages saved by a person.

    python pipeline/commodities/read_reserves.py --from-file OIL.html GAS.html --read YYYY-MM-DD

OIL.html is the page "List of countries by proven oil reserves", GAS.html the page "List of countries by natural gas proven reserves".
`--read` is the day the pages were fetched or saved: it is given on the command line and never taken from the clock. The program makes no request
and imports no code that does: a refresh starts from pages saved by hand, in a browser, with their revision id (docs/UPDATING.md).

What is read: the table whose caption starts "Proven reserves"; of its columns, one per publisher, the column of OPEC's Annual Statistical
Bulletin for oil (header "OPEC") and the column of the U.S. Energy Information Administration for gas (header "U.S. EIA"), with the year the
gas heading gives, the reference and the note that the heading cites, the revision id and the day the page was last edited. A page that is
not what the program expects (another unit in the caption, no such column, no year, no revision id, a cell that is no number, a name that
maps to no country of the atlas) is refused and nothing is written.
"""
import argparse
import datetime
import json
import math
import os
import re
import sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE_PATH = os.path.join(ROOT, "pipeline", "cache", "reserves_oil_gas.json")
COUNTRIES_PATH = os.path.join(ROOT, "data", "countries", "index.json")


class ReservesError(Exception):
    """The page is not what the program expects, or a check failed: nothing is written."""


# what each page and column must be, typed once; the registry entries (data/sources.json) name the same columns
KINDS = {
    "oil": {
        "s": "wikipedia-reserves-oil",
        "article": "List of countries by proven oil reserves",
        "uPage": "millions of barrels",   # the unit the caption must state
        "u": "Gbbl",                      # millions to billions of barrels: a change of prefix, not an Atlas conversion
        "divisor": 1000.0,
        "col": "OPEC",                    # the column's header starts with this
    },
    "gas": {
        "s": "wikipedia-reserves-gas",
        "article": "List of countries by natural gas proven reserves",
        "uPage": "billions of cubic metres",
        "u": "bcm",
        "divisor": 1.0,
        "col": "U.S. EIA",
    },
}

# Names the page spells otherwise than data/countries/index.json (compared in lower case), with the reason beside each. Typed once: a test
# refuses an alias that resolves to nothing. "congo" also checks the page's own link (LINK_MUST_HAVE): the Republic of the Congo, not the
# Democratic Republic, which the page lists as "DR Congo".
ALIASES = {
    "congo": ("COG", "the pages link the row to the Republic of the Congo (OPEC's member); the atlas names it Congo (Rep.)"),
    "ivory coast": ("CIV", "the atlas spells the country Côte d'Ivoire"),
    "czech republic": ("CZE", "the atlas spells the country Czechia"),
}
LINK_MUST_HAVE = {"congo": ("Republic_of_the_Congo", "Democratic")}

NO_VALUE = re.compile(r"^[\s—–−-]*(?:n/?a)?$", re.I)  # empty, a dash, "N/a": the page has no figure for that row
NUMBER = re.compile(r"^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")


# ---------------------------------------------------------------------------------------------------------------- the page
VOID = {"br", "img", "link", "meta", "wbr", "hr", "input", "col", "source", "area", "base", "embed", "param", "track"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.ch = tag, dict(attrs), parent, []


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", [], None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.ch.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.ch.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.ch.append(data)


def tree(html):
    t = _Tree()
    t.feed(html)
    t.close()
    return t.root


def descend(n):
    yield n
    for c in n.ch:
        if not isinstance(c, str):
            yield from descend(c)


def kids(n, *tags):
    return [c for c in n.ch if not isinstance(c, str) and (not tags or c.tag in tags)]


def text(n, citations=False):
    """The text of a node; the citation marks (<sup>), styles and scripts are dropped, a line break reads as a space."""
    if isinstance(n, str):
        return n
    if n.tag in ("style", "script") or (n.tag == "sup" and not citations):
        return ""
    if n.tag in ("br", "wbr"):
        return " "
    return "".join(text(c, citations) for c in n.ch)


def flat(s):
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


def cells(tr):
    """The cells of a row, a cell that spans columns counted once per column it covers, so that a column index holds across the rows."""
    out = []
    for c in kids(tr, "th", "td"):
        try:
            span = max(1, int(c.attrs.get("colspan") or 1))
        except ValueError:
            span = 1
        out.extend([c] * span)
    return out


def find_table(root, which):
    """The data table: the one whose caption starts "Proven reserves"; its caption text and the table node."""
    for t in descend(root):
        if t.tag != "table":
            continue
        for c in kids(t, "caption"):
            cap = flat(text(c))
            if cap.startswith("Proven reserves"):
                return t, cap
    raise ReservesError(f"{which}: no table whose caption starts \"Proven reserves\"")


def caption_unit(cap):
    m = re.search(r"\(([^()]*)\)\s*$", cap)
    if not m:
        raise ReservesError(f"caption \"{cap}\" states no unit")
    return re.sub(r"^in\s+", "", m.group(1).strip(), flags=re.I)


def parse_number(s):
    """A figure of the page: thousands commas allowed. None for a cell with no figure (empty, a dash, "N/a"); a cell that says anything else refuses."""
    s = flat(s)
    if NO_VALUE.match(s):
        return None
    if not NUMBER.match(s):
        raise ReservesError(f"a cell that is no number: \"{s}\"")
    v = float(s.replace(",", ""))
    if not math.isfinite(v):
        raise ReservesError(f"a cell that is no finite number: \"{s}\"")
    return v


def _num(x):
    """A whole figure is written without ".0"."""
    return int(x) if float(x).is_integer() else x


def clean_name(cell_text):
    """"Venezuela * ( OPEC )" is "Venezuela": the page's marker, its parenthesised tag (the page's own, not kept) and its citation marks go."""
    s = flat(cell_text)
    s = re.sub(r"\[[^\]]{1,14}\]", "", s)
    s = re.sub(r"\s*\([^()]*\)\s*$", "", s)
    s = re.sub(r"\s*\*+\s*$", "", s)
    return flat(s)


def revision(html):
    m = re.search(r'"wgRevisionId"\s*:\s*(\d+)', html)
    if not m:
        raise ReservesError("the page holds no revision id (wgRevisionId)")
    return int(m.group(1))


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def revision_date(html):
    """The day the page was last edited, as ISO: from "This page was last edited on 5 September 2026" (the page's footer)."""
    m = re.search(r"This page was last edited on (\d{1,2}) ([A-Z][a-z]+) (\d{4})", html)
    if m and m.group(2) in MONTHS:
        return datetime.date(int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(m.group(1))).isoformat()
    m = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})', html)
    if m:
        return m.group(1)
    raise ReservesError("the page does not say when it was last edited")


def article_title(html):
    m = re.search(r'"wgTitle"\s*:\s*"([^"]+)"', html)
    return m.group(1) if m else None


def footnotes(root):
    """cite_note id -> the text of the reference or note it holds."""
    out = {}
    for n in descend(root):
        if n.tag == "li" and str(n.attrs.get("id", "")).startswith("cite_note-"):
            for s in descend(n):
                if s.tag == "span" and "reference-text" in str(s.attrs.get("class", "")).split():
                    out[n.attrs["id"]] = flat(text(s))
                    break
    return out


def header_cites(header_cell, notes):
    """The reference (a citation) and the note (a footnote of the group "note") that the column's heading carries: (reference text, note text)."""
    ref = note = None
    for sup in descend(header_cell):
        if sup.tag != "sup":
            continue
        for a in kids(sup, "a"):
            target = str(a.attrs.get("href", "")).lstrip("#")
            body = notes.get(target)
            if body is None:
                continue
            if a.attrs.get("data-mw-group") == "note":
                note = note or body
            else:
                ref = ref or body
    return ref, note


def parse_reference(ref):
    """(title, website or None, retrieved or None) of a reference of the form: "Title". Website. Retrieved 17 January 2019."""
    m = re.match(r"^[\"“]([^\"”]+)[\"”]", ref)
    if not m:
        raise ReservesError(f"the reference of the column has no quoted title: \"{ref[:80]}\"")
    title = m.group(1).strip()
    site = retrieved = None
    m2 = re.match(r"^[\"“][^\"”]+[\"”]\.?\s*(.*?)\.?\s*Retrieved\s+(\d{1,2} [A-Z][a-z]+ \d{4})", ref)
    if m2:
        site, retrieved = (m2.group(1).strip() or None), m2.group(2)
    return title, site, retrieved


def parse(html, which):
    """The table of one page: a dict with
        rows      [(name, value as the page gives it, the row's link target)] of every row with a figure, in the page's order
        skipped   the names of the rows without one
        world     the page's "World" line of the column (text), or None
        rev, revDate, article, caption, uPage, col (the header's text), colRef (the title of the reference), colRefFull (its text),
        colNote   the column's footnote, or None
        year      the year the heading gives (gas only)
    Raises ReservesError for a page that is not what is expected (see the module's text)."""
    if which not in KINDS:
        raise ReservesError(f"unknown table {which!r}")
    k = KINDS[which]
    rev = revision(html)
    root = tree(html)
    table, cap = find_table(root, which)
    unit = caption_unit(cap)
    if unit != k["uPage"]:
        raise ReservesError(f"{which}: the caption states \"{unit}\", not \"{k['uPage']}\"")
    rows = [r for r in descend(table) if r.tag == "tr"]
    if not rows:
        raise ReservesError(f"{which}: the table has no row")
    head = cells(rows[0])
    heads = [flat(text(c)) for c in head]
    idx = [i for i, h in enumerate(heads) if h.startswith(k["col"])]
    if not idx:
        raise ReservesError(f"{which}: no column whose header starts \"{k['col']}\" (headers: {heads})")
    i = idx[0]
    notes = footnotes(root)
    ref, note = header_cites(head[i], notes)
    if not ref:
        raise ReservesError(f"{which}: the header of the column \"{heads[i]}\" cites no reference")
    title, site, retrieved = parse_reference(ref)
    year = None
    if which == "gas":
        m = re.search(r"\((\d{4})\)", heads[i])
        if not m:
            raise ReservesError(f"gas: the heading \"{heads[i]}\" gives no year")
        year = int(m.group(1))
    out_rows, skipped, world = [], [], None
    for tr in rows[1:]:
        cs = cells(tr)
        if not cs:
            continue
        name = clean_name(text(cs[0]))
        raw = flat(text(cs[i])) if i < len(cs) else ""
        if name.lower() == "world":
            world = raw or None
            continue
        v = parse_number(raw)
        if v is None:
            skipped.append(name)
            continue
        link = next((str(a.attrs.get("href", "")) for a in descend(cs[0]) if a.tag == "a" and a.attrs.get("href")), "")
        out_rows.append((name, v, link))
    return {"which": which, "rows": out_rows, "skipped": skipped, "world": world, "rev": rev, "revDate": revision_date(html),
            "article": article_title(html), "caption": cap, "uPage": unit, "col": heads[i], "colRef": title, "colRefSite": site,
            "colRefRetrieved": retrieved, "colRefFull": ref, "colNote": note, "year": year}


# ---------------------------------------------------------------------------------------------------------------- the names
def atlas_names(path=COUNTRIES_PATH):
    with open(path, encoding="utf-8") as f:
        return {c["name"].strip().casefold(): c["c"] for c in json.load(f)}


def iso_of(name, link, names):
    """The ISO3 of a name of the page: the alias table, else the atlas's own name (case-insensitive); None when it maps to nothing."""
    key = flat(name).casefold()
    if key in ALIASES:
        must, never = LINK_MUST_HAVE.get(key, (None, None))
        if must and not (must in link and never not in link):
            return None  # the page's link no longer says what the alias states: refused by the caller, with the name
        return ALIASES[key][0]
    return names.get(key)


def to_rows(parsed, names):
    """[{"c": ISO3, "v": value}] for the rows of a parsed page, largest first; raises, naming each of them, if a name maps to nothing."""
    k = KINDS[parsed["which"]]
    out, lost, seen = [], [], {}
    for name, v, link in parsed["rows"]:
        iso = iso_of(name, link, names)
        if iso is None:
            lost.append(name)
            continue
        if iso in seen:
            raise ReservesError(f"{parsed['which']}: \"{name}\" and \"{seen[iso]}\" are both {iso}")
        seen[iso] = name
        out.append({"c": iso, "v": _num(round(v / k["divisor"], 6))})
    if lost:
        raise ReservesError(f"{parsed['which']}: no country of the atlas for " + ", ".join(f"\"{n}\"" for n in lost)
                            + " (add an alias with its reason, or the page changed)")
    out.sort(key=lambda r: (-r["v"], r["c"]))
    return out


# ---------------------------------------------------------------------------------------------------------------- the cache
def build_all(oil_html, gas_html, read, names=None):
    """(cache, info): the document that is written to pipeline/cache/reserves_oil_gas.json and, per table, the lines of the report."""
    try:
        datetime.date.fromisoformat(read)
    except (TypeError, ValueError):
        raise ReservesError(f"--read must be a date, YYYY-MM-DD, not {read!r}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", read):
        raise ReservesError(f"--read must be a date, YYYY-MM-DD, not {read!r}")
    names = names or atlas_names()
    doc, info = {"read": read}, {}
    for which, html in (("oil", oil_html), ("gas", gas_html)):
        p = parse(html, which)
        k = KINDS[which]
        rows = to_rows(p, names)
        if not rows:
            raise ReservesError(f"{which}: the column has no row with a figure")
        t = {"s": k["s"], "article": k["article"], "rev": p["rev"], "revDate": p["revDate"], "u": k["u"], "uPage": p["uPage"],
             "col": k["col"], "colRef": p["colRef"]}
        if which == "oil":
            if not p["colNote"] or "oil sands" not in p["colNote"].lower():
                raise ReservesError("oil: the column's footnote no longer says that it excludes oil sands: Canada's figure would no longer be "
                                    "left out for a reason the page gives (read the page, then LEFT_OUT of build_commodities.py)")
            m = re.match(r"^(\d{4}) OPEC Annual Statistical Bulletin", p["colRef"])
            if not m:
                raise ReservesError(f"oil: the reference \"{p['colRef']}\" does not name the edition of OPEC's bulletin, so the year cannot be inferred")
            t["colNote"] = p["colNote"]
            t["y"], t["yBasis"] = int(m.group(1)) - 1, "inferred from the edition"  # the 2025 edition holds the data of the end of 2024
            w = parse_number(p["world"] or "")
            if w is None:
                raise ReservesError("oil: no World line in the column")
            t["world"] = _num(round(w / k["divisor"], 6))
        else:
            if p["colRefSite"] and p["colRefRetrieved"]:
                t["colRef"] = f"{p['colRef']}, {p['colRefSite']}, retrieved {p['colRefRetrieved']} (the article's reference)"
            t["y"], t["yBasis"] = p["year"], "the column's heading"
            m = re.match(r"^((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*\((\d{4})\)$", p["world"] or "")
            if m:  # the page's own line, in another year than the table: read, never used as the world total
                t["worldPublished"], t["worldPublishedY"] = _num(float(m.group(1).replace(",", ""))), int(m.group(2))
        t["rows"] = rows
        doc[which] = t
        info[which] = {"rows": len(rows), "skipped": p["skipped"], "caption": p["caption"], "header": p["col"], "rev": p["rev"]}
    return doc, info


def build(oil_html, gas_html, read, names=None):
    return build_all(oil_html, gas_html, read, names)[0]


def dumps(doc):
    return json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def load_cache(path=CACHE_PATH):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


MOVE = 3.0  # a row that grows to more than three times, or falls under a third, of its previous value is listed in the report line


def check(new, old):
    """(refusals, moves): the reasons to write nothing, and the rows that moved by more than MOVE times (listed, not refused: a hand update prints them)."""
    errors, moves = [], []
    for which in ("oil", "gas"):
        t = new.get(which)
        if not t or not t.get("rows"):
            errors.append(f"{which}: no table")
            continue
        for r in t["rows"]:
            v = r["v"]
            if not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
                errors.append(f"{which}: {r['c']} has no positive finite value ({v!r})")
        o = (old or {}).get(which)
        if o and o.get("rows"):
            if len(t["rows"]) * 2 < len(o["rows"]):
                errors.append(f"{which}: {len(t['rows'])} rows against {len(o['rows'])} in the cache: fewer than half")
            before = {r["c"]: r["v"] for r in o["rows"]}
            for r in t["rows"]:
                b = before.get(r["c"])
                if b and (r["v"] > b * MOVE or r["v"] < b / MOVE):
                    moves.append(f"{which} {r['c']} {b} to {r['v']}")
    return errors, moves


def save(doc, path=CACHE_PATH):
    """Writes the cache when every check passes and something changed. Returns (status, moves): "written", "unchanged"; raises ReservesError
    (the old cache stays) when a check fails."""
    old = load_cache(path)
    errors, moves = check(doc, old)
    if errors:
        raise ReservesError("; ".join(errors))
    new_text = dumps(doc)
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == new_text:
                return "unchanged", moves
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(new_text)
    os.replace(tmp, path)
    return "written", moves


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read the saved Wikipedia lists of proved reserves into pipeline/cache/reserves_oil_gas.json")
    ap.add_argument("--from-file", nargs=2, metavar=("OIL.html", "GAS.html"), required=True, help="the two saved pages, oil first")
    ap.add_argument("--read", required=True, metavar="YYYY-MM-DD", help="the day a person saved the pages (never the clock)")
    ap.add_argument("--cache", default=CACHE_PATH, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        pages = []
        for p in a.from_file:
            with open(p, encoding="utf-8") as f:
                pages.append(f.read())
        doc, info = build_all(pages[0], pages[1], a.read)
        status, moves = save(doc, a.cache)
    except (ReservesError, OSError) as e:
        print(f"reserves: REFUSED, nothing written: {e}")
        return 1
    for which in ("oil", "gas"):
        i = info[which]
        print(f"reserves {which}: revision {i['rev']}, caption \"{i['caption']}\", header \"{i['header']}\", {i['rows']} rows read, "
              f"{len(i['skipped'])} without a value left out, year {doc[which]['y']}")
    print(f"reserves: cache {status}" + (f"; moves of more than {MOVE:g} times: " + "; ".join(moves) if moves else "; no row moved by more than "
          f"{MOVE:g} times"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
