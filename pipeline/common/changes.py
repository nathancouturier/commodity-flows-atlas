"""
"What changed": the digest of the update jobs, as a small JSON file for the About window and a static Atom feed.

    python pipeline/common/changes.py

Reads  data/prices/ (index and series), data/freight/portwatch/<passage>.json (``compare.perDay``),
       data/_status/updates.json (what each source last published), data/sources.json (names), data/freight/chokepoints.json,
       pipeline/cache/source_editions.json (the days of the FAO's files that were held before a job recorded them)
Writes data/_status/changes.json   the latest digest (``weekly``, ``monthly``, ``passages``, ``sources``), the feed entries
                                   (``entries``, newest first) and what the last run had seen (``seen``)
       web/public/changes.atom     the entries as an Atom 1.0 feed (copied into the site by the build)

The three weekly jobs run it after their own step. A run adds one feed entry per kind of news that is new since the previous
run (daily prices that run to a later day, monthly prices of a later month, PortWatch data to a later day, a source whose
data or release changed since it was last read), and writes nothing when nothing is new. Only dates, names and figures leave this script: error
messages of the status file are never copied. Always exits 0: a failure is recorded as source ``build-changes``.

    largest price moves of the week   the daily series (EIA spot): last quote against the last quote 7 days or more before it
    monthly prices                    the monthly series (World Bank): the latest month against the month before
                                      (a move beyond MAX_RATIO, and series that carry the same two figures under another name or
                                      unit, are refused: not published, listed in the status of the job)
    passages                          the last 7 days of IMF PortWatch against the 28 days before them and the 365 days before
                                      them, the five furthest from either average (passages under MIN_TRAFFIC a day before the last week left out)
    sources                           the sources whose last published data or release differs from the previous run
                                      (a source read for the first time is not listed: its first reading sets the print that later
                                      readings are compared with); of the FAO's two bulk files, those whose Last-Modified day is later
"""
import bisect
import json
import os
import re
import sys
import tempfile
import traceback
from datetime import date, datetime, timedelta, timezone
from xml.sax.saxutils import escape

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

from common import cite, staleness, status  # noqa: E402

DATA = os.path.join(ROOT, "data")
CHANGES = os.path.join(DATA, "_status", "changes.json")
FEED = os.path.join(ROOT, "web", "public", "changes.atom")
EDITIONS = os.path.join(ROOT, "pipeline", "cache", "source_editions.json")
SITE = "https://nathancouturier.github.io/commodity-flows-atlas/"
TAG = "tag:nathancouturier.github.io,2026:commodity-flows-atlas:"
SOURCE = "build-changes"

TOP = 5            # moves listed per kind
KEEP = 60          # feed entries kept
MIN_TRAFFIC = 3.0  # vessels a day, both for the 28 and for the 365 days before the last week: a passage under it is left out (small counts swing)
# A price that moves further than this in a week (daily series) or a month (monthly series) is taken for a data fault (a wrong
# column, a change of unit), not for news: the digest does not publish it and says so in the status of the job. A ratio, so
# that a rise and a fall weigh the same: more than five times or less than a fifth. (In the atlas's history only Henry Hub in
# February 2021, ten times in a week, would have been refused; a real move of that size is then checked by a person.)
MAX_RATIO = 5.0
EPOCH = date(1970, 1, 1)
# the registry sources that a status key feeds, where they are not the key itself; the FAO's two bulk files are read and recorded together, and
# a line names the one that moved, or both (see compared)
SOURCES_OF = {"faostat": ["faostat", "faostat-rfb"], "customs-comext": ["eurostat-comext"], "customs-census": ["census-trade-monthly"]}
# the workflow (.github/workflows/<id>.yml) that reads each registry source; every other source is entered by hand
JOBS = {
    "update-prices": ["eia-spot", "wb-pink", "bls", "dallasfed", "nyfed", "ecb-fx", "usda-fgis"],
    "update-portwatch": ["portwatch", "portwatch-port-traffic"],
    "update-annual": ["usda-psd", "usgs-mcs", "eia-intl", "baci", "faostat", "faostat-rfb", "wna", "eurostat-comext", "census-trade-monthly"],
}
DOW = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load(*parts, default=None):
    try:
        with open(os.path.join(*parts), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def day_label(iso):
    """"2026-11-17" -> "17 Nov 2026"; "2026-10" -> "Oct 2026"; a year alone, or anything that is not a day or a month, comes back as it is."""
    p = str(iso)[:10].split("-")
    try:
        if len(p) == 3:
            return f"{int(p[2])} {MON[int(p[1]) - 1]} {p[0]}"
        if len(p) == 2:
            return f"{MON[int(p[1]) - 1]} {p[0]}"
    except (ValueError, IndexError):
        pass
    return str(iso)


def data_to_words(source, data_to):
    """How a digest line says what a source's data reach: "data to 17 Nov 2026" for a day, "data to Oct 2026" for a month. A year alone is not a date
    that the data reach (the largest marketing year of the PSD file is a forecast year, the USGS year is the edition): a source that
    staleness.TRACKED keeps by edition says "the 2026 edition", any other value that is neither a day nor a month, or none, "new release"."""
    value = str(data_to or "")
    if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?", value[:10]):
        return f"data to {day_label(value)}"
    if re.fullmatch(r"\d{4}", value) and staleness.TRACKED.get(source, (None,))[0] == "edition":
        return f"the {value} edition"
    return "new release"


def num(v):
    """A price or a count for a sentence: 2 decimals under 100, none from 1000."""
    return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:,.2f}" if abs(v) < 100 else f"{v:,.1f}"


def signed(p, nd=1):
    return f"{p:+.{nd}f}%".replace("-", "−")


# ----------------------------------------------------------------------------- prices
def implausible(v0, v1, kind):
    """True when a move from v0 to v1 is beyond MAX_RATIO for ``kind`` ("week" or "month")."""
    if not v0 or not v1 or v0 < 0 or v1 < 0:
        return True
    r = v1 / v0
    return r > MAX_RATIO or r < 1 / MAX_RATIO


def refuse(rows, kind):
    """(kept, refused): the moves of ``rows`` without those that are out of range or that repeat the figures of a series with another
    name or unit (a duplicated column). A refused move is {"id", "pct", "why"}: ids and figures only."""
    groups = {}
    for r in rows:
        groups.setdefault((r["v0"], r["v1"], r["to"]), []).append(r)
    kept, refused = [], []
    for r in rows:
        twins = [x for x in groups[(r["v0"], r["v1"], r["to"])] if x is not r and (x["unit"], x["name"]) != (r["unit"], r["name"])]
        if implausible(r["v0"], r["v1"], kind):
            refused.append({"id": r["id"], "pct": r["pct"], "why": f"beyond a factor {MAX_RATIO:g} in a {kind}"})
        elif twins:
            refused.append({"id": r["id"], "pct": r["pct"], "why": "same two figures as " + ", ".join(sorted(x["id"] for x in twins))})
        else:
            kept.append(r)
    return kept, refused


def price_moves(prices_dir=os.path.join(DATA, "prices")):
    """({weekly}, {monthly}): the series that run to the latest day or month, largest move first, TOP of each, and the moves
    refused (``refused``: see ``refuse``)."""
    index = load(prices_dir, "index.json", default=[])
    weekly, monthly = [], []
    for m in index:
        if m["freq"] not in ("D", "M"):  # annual series (real prices, indices) move once a year: not news of the week
            continue
        if re.search(r"deviation", m["unit"], re.I):  # a deviation from a trend or an average crosses zero: no change in percent (as the price board)
            continue
        doc = load(prices_dir, m["id"] + ".json")
        if not doc or not doc.get("v"):
            continue
        pts = [(d, v) for d, v in zip(doc["d"], doc["v"]) if v is not None] if m["freq"] == "D" else None
        if m["freq"] == "D":
            if len(pts) < 2:
                continue
            days = [p[0] for p in pts]
            d1, v1 = pts[-1]
            i0 = bisect.bisect_right(days, d1 - 7) - 1
            if i0 < 0 or not pts[i0][1]:
                continue
            d0, v0 = pts[i0]
            weekly.append({"id": m["id"], "name": m["name"], "k": m["k"], "unit": m["unit"], "s": m["s"],
                           "from": (EPOCH + timedelta(days=d0)).isoformat(), "to": (EPOCH + timedelta(days=d1)).isoformat(),
                           "v0": v0, "v1": v1, "pct": round(100 * (v1 / v0 - 1), 1)})
        else:
            y, mo = (int(x) for x in doc.get("start", m["start"]).split("-")[:2])
            obs = [(y * 12 + mo - 1 + i, v) for i, v in enumerate(doc["v"]) if v is not None]
            if len(obs) < 2 or not obs[-2][1]:
                continue
            (t0, v0), (t1, v1) = obs[-2], obs[-1]
            lab = lambda t: f"{t // 12}-{t % 12 + 1:02d}"  # noqa: E731
            monthly.append({"id": m["id"], "name": m["name"], "k": m["k"], "unit": m["unit"], "s": m["s"],
                            "from": lab(t0), "to": lab(t1), "v0": v0, "v1": v1, "pct": round(100 * (v1 / v0 - 1), 1)})

    def top(rows, kind):
        if not rows:
            return {"to": None, "moves": [], "refused": []}
        last = max(r["to"] for r in rows)
        cur = [r for r in rows if r["to"] == last]  # a series that stopped earlier is not this week's news
        cur, refused = refuse(cur, kind)
        cur.sort(key=lambda r: (-abs(r["pct"]), r["id"]))
        return {"to": last, "moves": cur[:TOP], "refused": sorted(refused, key=lambda r: r["id"])}

    return top(weekly, "week"), top(monthly, "month")


# ----------------------------------------------------------------------------- passages
def passage_moves(series_dir=os.path.join(DATA, "freight", "portwatch")):
    """The passages furthest from their 4-week and 1-year averages, from the ``compare.perDay`` block of the series files."""
    chk = {c["id"]: c for c in load(DATA, "freight", "chokepoints.json", default=[])}
    rows, last = [], None
    for cid in sorted(chk):
        doc = load(series_dir, cid + ".json")
        c = (doc or {}).get("compare")
        pd_ = (c or {}).get("perDay") or {}
        wk, p28, p365 = pd_.get("week"), pd_.get("prior28"), pd_.get("prior365")
        if wk is None or not p28 or not p365 or min(p28, p365) < MIN_TRAFFIC:
            continue
        last = max(last or c["to"], c["to"])
        g28, g365 = 100 * (wk / p28 - 1), 100 * (wk / p365 - 1)
        row = {"id": cid, "name": chk[cid]["name"].split(" (")[0], "to": c["to"], "week": wk, "prior28": p28, "prior365": p365,
               "gap28": round(g28, 1), "gap365": round(g365, 1)}
        if chk[cid].get("ais"):
            row["ais"] = chk[cid]["ais"]["text"]   # what the count misses there: printed with it, here and in the feed
        rows.append(row)
    rows.sort(key=lambda r: (-max(abs(r["gap28"]), abs(r["gap365"])), r["id"]))
    return {"to": last, "moves": rows[:TOP]}


# ----------------------------------------------------------------------------- sources
def fingerprint(entry):
    """What a source last published, as a short string: its data end, release or file hash (never an error message). These five parts are stored
    from one run to the next: a part more or less in them would tell every source as new at the next run."""
    st = entry.get("state") or {}
    return "|".join(str(x) for x in (entry.get("data_to"), st.get("sha256", "")[:12], st.get("version"), st.get("item"), st.get("url")))


def compared(key, entry, was):
    """(print, sources): the print of a reading of the status key ``key``, and the registry sources that it shows to have published since the
    stored print ``was`` (none when nothing moved).

    The print is the fingerprint, and one that differs tells every source of the key. The FAO's entry records neither a data end nor a hash, only
    the day of each of its two files (``state.fao_updated``, the Last-Modified header of the download). Its print is the fingerprint followed by the
    latest day known of each: "None||None|None|None|faostat=2025-12-31|faostat-rfb=2026-10-05". A file is told when its day is later than the one in
    ``was``, and it is told alone when the other has not moved: each has its own releases. A reading that gives no day for a file (the answer had no
    readable header), an earlier one, or one later than the reading itself, tells nothing and leaves the day known as it was.

    A print that holds no day of a file (those stored before the days were part of it) is read with the day of the file that the atlas held then
    (EDITIONS): the first reading that records a day is told only if the FAO has published since that file."""
    now, sources = fingerprint(entry), SOURCES_OF.get(key, [key])
    if key != cite.FAO_JOB:
        return now, sources if now != was else []
    parts = str(was).split("|")
    # the day known of each file: that of the stored print or, where the print holds none, the one read by hand on the file held
    known = {sid: file["updated"].isoformat() for sid, file in cite.recorded({}, None, cite.load_editions(EDITIONS))["editions"].items()}
    known.update((sid, d) for sid, _, d in (p.partition("=") for p in parts[5:]) if cite.day(d))
    facts = cite.recorded({key: entry})
    read = {sid: str(cite.fao_updated({"id": sid}, facts) or "") for sid in sources}  # the day that this reading recorded, "" for none
    newer = [sid for sid in sources if sid in known and read[sid] > known[sid]]
    days = [f"{sid}={max(known.get(sid, ''), read[sid])}" for sid in sources if sid in known or read[sid]]
    return "|".join([now, *days]), newer if "|".join(parts[:5]) == now else sources


def sources_named(item):
    """The registry sources that an item of the ``sources`` block names: those it lists (one of the FAO's two files), else all those of its status key."""
    return item.get("sources") or SOURCES_OF.get(item["id"], [item["id"]])


def published(updates, registry, seen):
    """(items, fingerprints): the sources whose fingerprint differs from the one stored in ``seen``; what counts as a difference, and which
    sources of the key it names, is said by ``compared``.

    A source is reported only when ``seen`` already holds a fingerprint for it and that fingerprint has changed. A source met for the
    first time (its key is not in ``seen``, or ``seen`` is None because there is no previous file) is not reported: nothing can be told
    apart yet, and its publisher may have published nothing new. Its fingerprint is returned all the same, so that the next reading is
    compared with it. The fingerprints returned are the stored ones, with those of the sources that the status file holds with a
    success written over them, in the order of their keys. The fingerprint of a source that this reading does not find (the source
    left the status file, its entry holds no success, or the file could not be read and gives no source at all) is therefore kept:
    its change is told when the source comes back, and a reading that finds nothing forgets nothing.

    The day of an item (``t``, "checked on" in the feed, "checked" in the About window) is that of the last success; of a customs source whose
    entry carries a failure it is that of the last attempt: a reading that got only a part records a failure and moves ``data_to``, and
    that run is the one that read the data. A run that was dropped leaves ``data_to`` as it was. A customs reading that was refused or
    stopped with nothing accepted still records the end of the cache that is in the tree: that moves only an entry that was behind its
    cache, and the item is then dated by that run."""
    names = {s["id"]: s["name"] for s in registry}
    stored = seen if isinstance(seen, dict) else {}
    prints, items = dict(stored), []
    for key, e in sorted((updates.get("sources") or {}).items()):
        if key.startswith("build-") or not e.get("last_success"):
            continue
        prints[key], sources = compared(key, e, stored.get(key))
        if key in stored and sources:
            name = " and ".join(names.get(s, s) for s in sources)
            read = e["last_attempt"] if key.startswith("customs-") and e.get("consecutive_failures") else e["last_success"]
            item = {"id": key, "name": name, "data_to": e.get("data_to"), "t": read}
            if sources != sources_named(item):
                item["sources"] = sources  # one of the two files: without this the next run would give the item the name of both (renamed_names)
            items.append(item)
    return items, dict(sorted(prints.items()))


# ----------------------------------------------------------------------------- calendar
def parse_cron(expr):
    """{"min", "hour", "dow", "dom", "text"} of a five-field cron expression that names one weekday or one day of the month
    (the only forms the workflows use); None for any other."""
    f = expr.split()
    if len(f) != 5 or not (f[0].isdigit() and f[1].isdigit() and f[3] == "*"):
        return None
    mn, hr = int(f[0]), int(f[1])
    clock = f"{hr:02d}:{mn:02d} UTC"
    if f[2] == "*" and f[4].isdigit() and int(f[4]) % 7 in range(7):
        d = int(f[4]) % 7
        return {"min": mn, "hour": hr, "dow": d, "dom": None, "text": f"every {DOW[d]} at {clock}"}
    if f[4] == "*" and f[2].isdigit() and 1 <= int(f[2]) <= 28:
        d = int(f[2])
        suffix = "th" if 10 <= d % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(d % 10, "th")
        return {"min": mn, "hour": hr, "dow": None, "dom": d, "text": f"the {d}{suffix} of each month at {clock}"}
    return None


def jobs(workflows=os.path.join(ROOT, ".github", "workflows")):
    """The scheduled jobs of JOBS, read from their workflow files: name, the times they run and the sources they read."""
    out = []
    for jid, srcs in JOBS.items():
        try:
            with open(os.path.join(workflows, jid + ".yml"), encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        name = re.search(r"^name:\s*(.+?)\s*$", text, re.M)
        crons = [parse_cron(m) for m in re.findall(r"^\s*-\s*cron:\s*[\"']([^\"']+)[\"']", text, re.M)]
        crons = [c for c in crons if c]
        if name and crons:
            out.append({"id": jid, "name": name.group(1).strip("\"'"), "runs": crons, "sources": srcs})
    return out


# ----------------------------------------------------------------------------- entries and feed
# how the feed words the source of a price move: the EIA's spot prices carry the source the EIA gives for them, the others the short
# names of the price board (web/src/components/PriceBoard.tsx); the id is the default for a source with no word
SOURCE_WORDS = {"eia-spot": "EIA, source: Refinitiv", "wb-pink": "World Bank", "bls": "BLS", "dallasfed": "Dallas Fed", "nyfed": "New York Fed", "ecb-fx": "ECB", "imf-pcps": "IMF"}


def reword(line):
    """``line`` with the id that ends its last parenthesis ("...; eia-spot)") written in the words of SOURCE_WORDS; any other line,
    and a line already in words, comes back as it is. The one rule for a new line and for a line carried over from the previous file."""
    m = re.search(r"; ([a-z0-9-]+)\)$", line)
    return line[:m.start(1)] + SOURCE_WORDS[m.group(1)] + ")" if m and m.group(1) in SOURCE_WORDS else line


def lines_prices(block, label):
    out = []
    for r in block["moves"]:
        when = f"in the week to {day_label(r['to'])}" if label == "week" else f"in {day_label(r['to'])}"
        out.append(reword(f"{r['name']}: {signed(r['pct'])} {when} ({num(r['v0'])} to {num(r['v1'])} {r['unit']}; {r['s']})"))
    return out


def lines_passages(block):
    return [f"{r['name']}: {r['week']:.1f} vessels a day seen on AIS in the last week, {signed(r['gap28'], 0)} on the 4 weeks before and "
            f"{signed(r['gap365'], 0)} on the 365 days before (IMF PortWatch, to {day_label(r['to'])})" + (f". {r['ais']}" if r.get("ais") else "")
            for r in block["moves"]]


def ais_notes(chk=None):
    """{name: sentence} of the passages whose record says what PortWatch's count misses (``ais`` of chokepoints.json)."""
    chk = chk if chk is not None else load(DATA, "freight", "chokepoints.json", default=[])
    return {c["name"].split(" (")[0]: c["ais"]["text"] for c in chk if c.get("ais")}


def as_ais_count(line, notes):
    """A stored passage line in today's words: the count is that of the ships seen on AIS, and a passage of ``notes`` carries its sentence. A line
    already in these words, and any other line, comes back as it is."""
    line = line.replace(" vessels a day in the last week, ", " vessels a day seen on AIS in the last week, ")
    note = notes.get(line.split(": ", 1)[0])
    return f"{line}. {note}" if note and not line.endswith(note) else line


# Names that a source carried in the registry before it was renamed, with its id. A line of the feed stored under one of them is written again
# under the name the registry gives the source today, in whatever entry it is: the rule of the previous block (renamed_names) follows a name
# from one run to the next only, and a job that runs between the renaming and the rebuild moves the source out of that block (it happened on
# 26 November 2026). When a source is renamed in the registry its former name is added here; a test fails while a stored line starts with
# a name the registry no longer holds.
FORMER_NAMES = {
    "Index of global real economic activity (Kilian index)": "dallasfed",
    "EIA spot prices (petroleum and natural gas)": "eia-spot",
}


def renamed_names(prev_items, registry):
    """{old name: new name} for the sources of the previous file whose name in the registry has changed since it was stored. A source
    whose id the registry does not hold keeps the name it was stored with.

    What the rule covers, and what it does not: ``prev_items`` is the ``sources`` block of the previous file, the sources the last run that
    reported any published (not those of every entry of the feed), so a name is followed only for a source that is in that block. A source
    that is renamed while it is not in it keeps its old name in the older entries it appears in; those entries leave the feed, which keeps a
    fixed number of them, as newer ones arrive. The names listed in FORMER_NAMES are followed in every entry, whatever the block holds."""
    names = {s["id"]: s["name"] for s in registry}
    out = {}
    for i in prev_items or []:
        ids = sources_named(i)
        if all(s in names for s in ids):
            want = " and ".join(names[s] for s in ids)
            if want != i["name"]:
                out[i["name"]] = want
    return out


def lines_sources(items):
    return [f"{i['name']}: {data_to_words(i['id'], i.get('data_to'))}, checked on {day_label(i['t'])}" for i in items]


def build(prices_dir=os.path.join(DATA, "prices"), series_dir=os.path.join(DATA, "freight", "portwatch"), now=None, previous=None,
          updates=None, registry=None):
    """The new content of changes.json from the data and the previous file (``previous``)."""
    now = now or datetime.now(timezone.utc).replace(microsecond=0)
    prev = previous or {}
    seen = prev.get("seen")
    weekly, monthly = price_moves(prices_dir)
    passages = passage_moves(series_dir)
    reg = registry if registry is not None else load(DATA, "sources.json", default=[])
    items, prints = published(updates if updates is not None else status.load(), reg, (seen or {}).get("sources") if seen else None)
    # a source renamed in the registry since the previous run: the name stored with it, and the stored lines that the name starts, follow it. Only
    # the sources of the previous run's block are followed (see renamed_names): the older entries of any other source keep the name they were written with
    renames = renamed_names(prev.get("sources"), reg)
    names = {s["id"]: s["name"] for s in reg}
    renames = {**{was: names[sid] for was, sid in FORMER_NAMES.items() if sid in names and names[sid] != was}, **renames}
    kept = [{**i, "name": renames.get(i["name"], i["name"])} for i in prev.get("sources") or []]
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    day = now.strftime("%Y-%m-%d")
    if items and prev.get("sourcesOn") == day:
        # a second run on the same UTC day (the PortWatch and the prices jobs both run on Wednesday): the sources that the first
        # run reported stay, those of this run replace theirs
        mine = {i["id"] for i in items}
        items = items + [i for i in kept if i["id"] not in mine]
    new = {
        "weekly": weekly, "monthly": monthly, "passages": passages, "sources": items if items else kept,
        "sourcesOn": day if items else prev.get("sourcesOn"),
        "jobs": jobs(),
        "seen": {"weekly": weekly["to"], "monthly": monthly["to"], "passages": passages["to"], "sources": prints},
    }
    # a line stored before its source had words (or by an older script) is written again with them: the feed is made from these lines
    def under_its_name(e, line):
        if e.get("kind") == "sources":
            for was, now_named in renames.items():
                if line.startswith(was + ": "):
                    return now_named + line[len(was):]
        return line

    notes = ais_notes()
    entries = [{**e, "lines": [as_ais_count(l, notes) if e.get("kind") == "passages" else under_its_name(e, reword(l)) for l in e.get("lines") or []]}
               for e in prev.get("entries") or []]
    add = []
    s = seen or {}
    if weekly["moves"] and weekly["to"] != s.get("weekly"):
        add.append(("prices", f"Price moves, week to {day_label(weekly['to'])}", lines_prices(weekly, "week")))
    if monthly["moves"] and monthly["to"] != s.get("monthly"):
        add.append(("monthly", f"Monthly prices for {day_label(monthly['to'])}", lines_prices(monthly, "month")))
    if passages["moves"] and passages["to"] != s.get("passages"):
        add.append(("passages", f"Chokepoint traffic to {day_label(passages['to'])}", lines_passages(passages)))
    if items:
        add.append(("sources", "Sources that published new data", lines_sources(items)))
    for kind, title, lines in add:
        entries = [e for e in entries if e["id"] != f"{day}-{kind}"]
        entries.insert(0, {"id": f"{day}-{kind}", "kind": kind, "t": stamp, "title": title, "lines": lines})
    new["entries"] = sorted(entries, key=lambda e: (e["t"], e["id"]), reverse=True)[:KEEP]
    new["generated"] = stamp if add else prev.get("generated", stamp)
    return new, bool(add)


def atom(doc):
    """The entries as an Atom 1.0 feed (XML text)."""
    es = doc["entries"]
    upd = es[0]["t"] if es else doc["generated"]
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="en">',
           "  <title>Commodity Flows Atlas: what changed</title>",
           "  <subtitle>Largest price moves, chokepoint traffic and new data from the atlas's weekly updates</subtitle>",
           f'  <link rel="self" type="application/atom+xml" href="{SITE}changes.atom"/>', f'  <link rel="alternate" type="text/html" href="{SITE}"/>',
           f"  <id>{TAG}feed</id>", f"  <updated>{upd}</updated>", "  <author><name>Commodity Flows Atlas</name></author>",
           "  <rights>Figures: see the sources and licences in the About window of the atlas.</rights>"]
    for e in es:
        body = "\n".join(e["lines"])
        out += ["  <entry>", f"    <title>{escape(e['title'])}</title>", f"    <id>{TAG}{escape(e['id'])}</id>", f"    <updated>{e['t']}</updated>",
                f'    <link rel="alternate" type="text/html" href="{SITE}"/>', f'    <content type="text">{escape(body)}</content>', "  </entry>"]
    out.append("</feed>")
    return "\n".join(out) + "\n"


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def main():
    try:
        prev = load(CHANGES, default={})
        new, changed = build(previous=prev)
        same = {k: v for k, v in new.items() if k != "generated"} == {k: v for k, v in prev.items() if k != "generated"}
        if not same or not os.path.exists(FEED):
            _write(CHANGES, json.dumps(new, indent=1, ensure_ascii=False) + "\n")
            _write(FEED, atom(new))
        print(f"  changes: {len(new['entries'])} entries" + (", new ones added" if changed else ", nothing new"))
        refused = new["weekly"]["refused"] + new["monthly"]["refused"]
        for r in refused:
            print(f"  refused: {r['id']} {signed(r['pct'])} ({r['why']})")
        status.record_success(SOURCE, records=len(new["entries"]), data_to=(new["entries"][0]["t"][:10] if new["entries"] else None),
                              note="updated" if not refused else f"updated; {len(refused)} price move(s) refused as implausible",
                              state={"refused": refused[:10]})
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        status.record_failure(SOURCE, f"{e.__class__.__name__}: {e}")
        print("failed, previous files kept:", e)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    sys.exit(0)
