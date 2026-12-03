"""
Eurostat's Comext (dataset DS-045409): the monthly imports of the European Union and of its member states by country of origin,
read into a tracked cache.

    .venv/bin/python -I pipeline/trade/fetch_comext.py --dry-run                 # the plan: the addresses, the count, the pause (asks for nothing)
    .venv/bin/python -I pipeline/trade/fetch_comext.py --live [--keep-raw]       # the robots file, then one request for each code
    .venv/bin/python -I pipeline/trade/fetch_comext.py --from-file DIR           # answers on disk: DIR/<code>.json (the fixtures of the tests)

Every request goes through pipeline/common/fetch.py, passes `min_interval=3.0` (the helper's own pace is 1.5 s) and `attempts=2`, with the
helper's own client name (no project name, no address, no account, no key). The robots file of the host is asked first and parsed with
urllib.robotparser over the text; a path it disallows is not requested, and any answer to it other than 200 or 404 stops the host.
RobotFileParser reads the `*` of a rule differently from one Python version to the next (the file holds such rules for the portlets of
the site: `/eurostat/*?*p_p_id=...`); none of them concerns `/eurostat/api/`, and the test asks the address of this module with the saved
copy of the file, so that nothing depends on it.

One request for each HS code, with every reporter and every partner, and the whole window each time (the dataset revises what it
published: "previously published data and estimations are revised accordingly"). A code read again replaces all the rows of that code and
no other. The reporters of a request are the bloc (`EU27_2020`) and every member state that is the destination of a main or history
lane, with an origin outside the EU, of the group the code belongs to: read from data/freight/lanes/<group>.json when the run starts,
never a list typed here.

What is kept (parse): the rows of the partners that monthly_codes.py names, whose total over the window is at least MIN_KT_KEPT or that
are the origin of a lane at that reporter. A partner that the table cannot name is listed with its tonnage and nothing of it is kept; an
aggregate (EXT_*, INT_*, WORLD, Q*) is dropped. The value is kept as the answer gives it, with two decimals (`hkg`: units of 100 kg): the
conversion to thousand tonnes is made when the files of the site are built. A month with no value is absent and stays absent.

What is refused (the checks, each a pure function): an answer of another shape; an empty answer for a code that had rows; an answer
whose latest month is earlier than the cache's; an answer that has lost series that the cache holds; a total that changed by more than a
factor 2 over the months both reads share (a unit read wrong is a factor 10, 100 or 1,000); and, for a group of lanes, an answer that holds
no value in the base year of the lane file (a code of 1992 that the nomenclature in force no longer has answers with no value). A refused
code keeps its rows. Each threshold is an assumption of the atlas, named below.

A code that answers with no value in the base year, or that the dataset does not know (HTTP 400 or 404), is asked for once more as its
four-digit heading, when the heading holds no code outside the group (monthly_codes.heading_retry); the retry is a request of its own, listed
in the report with the code it replaces, and at most MAX_RETRIES retries are made in a reading (more is a stop). What the report says is then
written by hand into monthly_codes.OVERRIDES, so that a later reading asks for the heading at once. --only-missing leaves out the codes that
the cache already holds.

The host is stopped for the run after three codes in a row that were not accepted (HostStopped): what was accepted before is written. It is stopped
at once by an answer of HTTP 403 or 429 to a code (the site refuses this client: nothing is asked again in the run, and nothing is worked around),
and a reading given a time (`stop_at`, a reading of the scheduled job) stops asking when it is up (TimeLimit, a kind of HostStopped): the codes
not asked keep their rows.

The cache, pipeline/cache/monthly_comext.csv.gz, has the columns m, r, f, code, p, hkg: m the month (YYYY-MM), r and p Comext's two-letter
codes as given (the bloc is EU27_2020), f the flow (M: import), code the HS code, hkg the quantity in units of 100 kg. Rows are sorted by
code, r, p, m and written with no time stamp in the archive and a fixed level, so that an unchanged cache is byte for byte the same file.
pipeline/cache/monthly_comext_meta.json holds the window's first month, the dataset, the source (a sentence naming Eurostat and the dataset, written at
every writing of the cache), and for each code the dataset's own `updated`, the
date it was read, its latest month, its reporters and what was dropped.
"""
import argparse
import csv
import datetime
import gzip
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.robotparser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from common import fetch  # noqa: E402
import monthly_codes as MC  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE_CSV = os.path.join(ROOT, "pipeline", "cache", "monthly_comext.csv.gz")
CACHE_META = os.path.join(ROOT, "pipeline", "cache", "monthly_comext_meta.json")
RAW_DIR = os.path.join(ROOT, "raw", "eurostat", "monthly")
LANES_DIR = os.path.join(ROOT, "data", "freight", "lanes")

SOURCE = "eurostat"
DATASET = MC.DATASET
# The source written beside the cache, in the citation form Eurostat's copyright notice gives for a customised dataset ("Source: [Eurostat dataset
# datacode link], [access date]"): the publisher, the dataset, the address of the registry entry `eurostat-comext`, and where the dates of access are.
META_SOURCE = (f"Source: Eurostat, European Commission, Comext dataset {DATASET} (EU trade since 1988 by HS2-4-6 and CN8), customised by reporter, product and partner, "
               "https://ec.europa.eu/eurostat/cache/metadata/en/ext_go_detail_sims.htm. The values are Eurostat's as received, in hundreds of kilograms "
               "(units of 100 kg); the dates of access are in the field \"read\" of this file.")
ENDPOINT = f"https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/{DATASET}"
ROBOTS = "https://ec.europa.eu/robots.txt"
WINDOW_FROM = "2024-01"        # the first month asked for: a constant of this module, never derived from the base year of the lane files
MIN_INTERVAL = 3.0             # seconds between two requests to the host (the helper's default is 1.5)
ATTEMPTS = 2                   # attempts of one request (the helper's default is 4)
STOP_AFTER = 3                 # codes in a row that were not accepted: the host is stopped for the run
FLOW = "M"                     # the cache's flow column: M is an import (the request's flow=1)
FIELDS = ["m", "r", "f", "code", "p", "hkg"]
EXPECTED_ID = ["freq", "reporter", "partner", "product", "flow", "indicators", "time"]

# Atlas assumptions (not Eurostat's): the checks below refuse what they refuse by these thresholds.
SERIES_FLOOR_KT = 5.0          # a series of the cache that totals this much over the window counts for the "fewer series" check
KEEP_SHARE = 0.9              # the share of those series that the new answer must still hold (the rule of the port-traffic script)
UNIT_FACTOR = 2.0             # the total of the months both reads share may not change by more than this factor, either way

MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class HostStopped(Exception):
    """The host is not asked again in this run (robots, an answer to the robots file, an answer of 403 or 429, or three codes in a row not
    accepted). ``outcomes`` are the outcomes of the codes handled so far."""

    def __init__(self, message, outcomes=()):
        super().__init__(message)
        self.outcomes = list(outcomes)


class TimeLimit(HostStopped):
    """The time given to the reading is up: nothing more is asked in this run (the host did nothing wrong)."""


# ------------------------------------------------------------------------------------------------------------------ the plan
def destinations(doc):
    """The Comext codes of the member states that are the destination of a main or history lane with an origin outside the EU."""
    return sorted({MC.COMEXT_REPORTER[l["d"]] for l in doc["lanes"] if l.get("set") in ("main", "history") and l["d"] in MC.COMEXT_REPORTER and l["o"] not in MC.COMEXT_REPORTER})


def lane_pairs(doc):
    """{(Comext reporter, atlas code of the origin)} of the lanes of a group that end in a member state and start outside the EU."""
    return {(MC.COMEXT_REPORTER[l["d"]], l["o"]) for l in doc["lanes"]
            if l.get("set") in ("main", "history") and l["d"] in MC.COMEXT_REPORTER and l["o"] not in MC.COMEXT_REPORTER}


def request_url(code, reporters):
    """The address of one request: every reporter, every partner (no partner parameter), imports, the quantity, the whole window."""
    q = [("format", "JSON"), ("freq", "M")] + [("reporter", r) for r in reporters] + [
        ("product", code), ("flow", "1"), ("indicators", MC.UNIT[SOURCE]["indicator"]), ("sinceTimePeriod", WINDOW_FROM)]
    return ENDPOINT + "?" + urllib.parse.urlencode(q)


def load_lane_files(groups, lanes_dir=LANES_DIR):
    out = {}
    for g in groups:
        with open(os.path.join(lanes_dir, f"{g}.json"), encoding="utf-8") as f:
            out[g] = json.load(f)
    return out


def plan(groups, lane_files, held=()):
    """One request for each code of each group: [{"code", "group", "reporters", "url"}]. The reporters are read from the lane files. A code in
    ``held`` (the codes the cache already holds) is left out."""
    out = []
    for g in groups:
        reporters = [MC.BLOC_REPORTER] + destinations(lane_files[g])
        for code in MC.codes_for(SOURCE, g):
            if code not in held:
                out.append({"code": code, "group": g, "reporters": reporters, "url": request_url(code, reporters)})
    return out


def base_years(lane_files):
    """{group: the base year of its lane file}"""
    return {g: d["y"] for g, d in lane_files.items()}


# ------------------------------------------------------------------------------------------------------------------ the answer
def _order(category):
    """The codes of a dimension in the order of their positions (the answer's `index` is a dict code -> position, or a list)."""
    index = category["index"]
    if isinstance(index, dict):
        order = sorted(index, key=lambda k: index[k])
        if [index[k] for k in order] != list(range(len(order))):
            raise ValueError("the positions of a dimension are not 0..n-1")
        return order
    return list(index)


def axes(answer):
    """(ids, sizes, {dimension: [codes in position order]}) read from the answer's own `id` and `size`."""
    ids, sizes = list(answer["id"]), list(answer["size"])
    return ids, sizes, {k: _order(answer["dimension"][k]["category"]) for k in ids}


def shape_ok(answer, code=None):
    """(True, "") when the answer is the JSON-stat answer that was asked for, else (False, why): the dimensions are the expected ones in the
    expected order, with the sizes of their categories, monthly imports in the quantity indicator (and the code asked, when given), the
    positions of the values are inside the table, and `updated` is a date."""
    try:
        if not isinstance(answer, dict) or not str(answer.get("version", "")).startswith("2.") or answer.get("class") != "dataset":
            return False, "not a JSON-stat 2 dataset"
        if answer.get("id") != EXPECTED_ID:
            return False, f"the dimensions are {answer.get('id')}, not {EXPECTED_ID}"
        ids, sizes, cats = axes(answer)
        if len(sizes) != len(ids) or any(not isinstance(n, int) or n < 1 for n in sizes):
            return False, "the sizes are not whole numbers"
        for k, n in zip(ids, sizes):
            if len(cats[k]) != n:
                return False, f"dimension {k} has {len(cats[k])} categories, its size is {n}"
        if cats["freq"] != ["M"] or cats["flow"] != ["1"] or cats["indicators"] != [MC.UNIT[SOURCE]["indicator"]]:
            return False, "the answer is not monthly imports in the quantity indicator"
        if code is not None and cats["product"] != [code]:
            return False, f"the product is {cats['product']}, not {code}"
        if not all(MONTH.match(t) for t in cats["time"]):
            return False, "a time category is not a month"
        value = answer.get("value")
        total = 1
        for n in sizes:
            total *= n
        if isinstance(value, dict):
            positions = [int(k) for k in value]
        elif isinstance(value, list):
            positions = list(range(len(value)))
        else:
            return False, "no value table"
        if positions and (min(positions) < 0 or max(positions) >= total):
            return False, "a value sits outside the table"
        if any(v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))) for v in (value.values() if isinstance(value, dict) else value)):
            return False, "a value is not a number"
        updated = answer.get("updated")
        if not isinstance(updated, str) or not re.match(r"^\d{4}-\d{2}-\d{2}", updated):
            return False, "`updated` is not a date"
        datetime.date.fromisoformat(updated[:10])
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        return False, f"unreadable answer ({e.__class__.__name__}: {e})"
    return True, ""


def not_empty(answer, had_values):
    """(True, "") unless the answer holds no value for a code that had rows in the cache."""
    value = answer.get("value") if isinstance(answer, dict) else None
    if had_values and not value:
        return False, "the answer holds no value for a code that had values"
    return True, ""


def not_behind(new_to, cached_to):
    """(True, "") unless the answer's latest month with a value is earlier than the cache's (the source is behind, or lost months)."""
    if cached_to is None:
        return True, ""
    if new_to is None or new_to < cached_to:
        return False, f"the latest month is {new_to}, the cache's is {cached_to}"
    return True, ""


def base_year_valued(years, base):
    """(True, "") when the answer holds a value in the base year of the lane file (``years``: the years that hold one), or no base year is given."""
    if base is None or str(base) in years:
        return True, ""
    return False, f"the answer holds no value in {base}, the base year of the lane file (latest year with a value: {max(years) if years else 'none'})"


def not_fewer(new_series, cached_series):
    """(True, "") when at least KEEP_SHARE of the cached series that total SERIES_FLOOR_KT or more are still in the answer. Both are
    {(reporter, partner): total in kt over the window}."""
    big = [k for k, v in cached_series.items() if v >= SERIES_FLOOR_KT]
    if not big:
        return True, ""
    kept = sum(1 for k in big if k in new_series)
    if kept < KEEP_SHARE * len(big):
        return False, f"{kept} of {len(big)} series of {SERIES_FLOOR_KT:g} kt or more of the cache are in the answer"
    return True, ""


def unit_trap(new_total, cached_total):
    """(True, "") unless the total over partners of the months present in both reads changed by more than UNIT_FACTOR either way."""
    a, b = float(new_total), float(cached_total)
    if a == 0 and b == 0:
        return True, ""
    if min(a, b) <= 0 or max(a, b) > UNIT_FACTOR * min(a, b):
        return False, f"the total of the months in both reads went from {b:.0f} to {a:.0f}"
    return True, ""


class Parsed:
    """What parse() read: ``rows`` [(month, reporter, partner, code, hkg)], ``to`` the latest month with a value in any partner of any
    reporter (never the last position of the answer), ``years`` (the years that hold a value), ``updated``, ``reporters`` (the answer's),
    ``dropped`` and ``unnamed``
    ({partner code: hkg}), ``below_floor`` ({"series", "hkg"}), ``aggregates`` (hkg of the aggregate partners, not kept)."""

    def __init__(self):
        self.rows, self.to, self.updated, self.reporters, self.years = [], None, None, [], set()
        self.dropped, self.unnamed, self.below_floor, self.aggregates = {}, {}, {"series": 0, "hkg": 0.0}, 0.0


def parse(answer, pairs=frozenset(), a2=None):
    """The JSON-stat answer to rows. ``pairs`` is the set of (reporter code, atlas code of the origin) of the lanes of the group."""
    ids, sizes, cats = axes(answer)
    strides, s = [], 1
    for n in reversed(sizes):
        strides.append(s)
        s *= n
    strides.reverse()
    at = {k: i for i, k in enumerate(ids)}
    value = answer["value"]
    items = value.items() if isinstance(value, dict) else enumerate(value)
    out = Parsed()
    out.updated = answer["updated"]
    out.reporters = sorted(cats["reporter"])
    cell = {}
    for pos, v in items:
        if v is None:
            continue
        pos = int(pos)
        digits = [(pos // strides[i]) % sizes[i] for i in range(len(ids))]
        month = cats["time"][digits[at["time"]]]
        if out.to is None or month > out.to:
            out.to = month
        out.years.add(month[:4])
        r, p, code = cats["reporter"][digits[at["reporter"]]], cats["partner"][digits[at["partner"]]], cats["product"][digits[at["product"]]]
        kind, _ = MC.classify_partner(p, a2)
        hkg = round(float(v), 2)
        if kind == "aggregate":
            out.aggregates += hkg
        elif kind == "dropped":
            out.dropped[p] = round(out.dropped.get(p, 0.0) + hkg, 2)
        elif kind == "unknown":
            out.unnamed[p] = round(out.unnamed.get(p, 0.0) + hkg, 2)
        else:
            cell.setdefault((r, p, code), {})[month] = hkg
    for (r, p, code), months in cell.items():
        total = sum(months.values())
        if total * MC.KT_PER_UNIT >= MC.MIN_KT_KEPT or (r, MC.partner_iso3(p, a2)) in pairs:
            out.rows.extend((m, r, p, code, h) for m, h in months.items())
        else:
            out.below_floor["series"] += 1
            out.below_floor["hkg"] = round(out.below_floor["hkg"] + total, 2)
    out.rows.sort(key=lambda t: (t[3], t[1], t[2], t[0]))
    return out


def series_totals(rows):
    """{(reporter, partner): total in kt} of rows (month, reporter, partner, code, hkg) or cache rows."""
    out = {}
    for row in rows:
        m, r, p, code, h = row[0], row[1], row[2], row[3], row[4]
        out[(r, p)] = out.get((r, p), 0.0) + h * MC.KT_PER_UNIT
    return out


def common_totals(new_rows, old_rows):
    """(new total, old total) in hkg, over the months that both sets of rows hold."""
    months = {r[0] for r in new_rows} & {r[0] for r in old_rows}
    return sum(r[4] for r in new_rows if r[0] in months), sum(r[4] for r in old_rows if r[0] in months)


# ------------------------------------------------------------------------------------------------------------------ the cache
class Cache:
    """The rows of the cache by code ((month, reporter, partner, code, hkg), sorted) and its meta."""

    def __init__(self, rows=None, meta=None):
        self.rows = rows or {}
        self.meta = meta or {"window_from": WINDOW_FROM, "dataset": DATASET, "source": META_SOURCE, "updated": {}, "read": {}, "to": {}, "years": {}, "reporters": {}, "dropped": {}, "unnamed": {}}

    def years_of(self, code):
        """The years in which the answer for a code held a value (from the meta; for a code read before the meta had them, the years of its rows)."""
        got = self.meta.get("years", {}).get(code)
        return set(got) if got is not None else {r[0][:4] for r in self.rows.get(code, [])}

    def prune(self, wanted):
        """Drop the rows and the meta of every code that is not in ``wanted`` (a code that no group asks for any more). Returns the codes dropped."""
        gone = sorted(c for c in set(self.meta["to"]) | set(self.rows) if c not in wanted)
        for c in gone:
            self.rows.pop(c, None)
            for k, v in self.meta.items():
                if isinstance(v, dict) and k not in ("window_from", "dataset"):
                    v.pop(c, None)
        return gone

    def replace(self, code, parsed, read):
        """Replace all the rows of a code (and its meta) by what ``parsed`` read; no other code is touched. A code whose answer holds values
        but none that is kept (every series is under the floor) is held with no row: it was read."""
        self.rows[code] = list(parsed.rows)
        self.meta.setdefault("years", {})[code] = sorted(parsed.years)
        self.meta["updated"][code] = parsed.updated
        self.meta["read"][code] = read
        self.meta["to"][code] = parsed.to
        self.meta["reporters"][code] = list(parsed.reporters)
        self.meta["dropped"][code] = dict(sorted(parsed.dropped.items()))
        self.meta["unnamed"][code] = dict(sorted(parsed.unnamed.items()))


def read_cache(csv_path=CACHE_CSV, meta_path=CACHE_META):
    rows = {}
    if os.path.exists(csv_path):
        with gzip.open(csv_path, "rt", encoding="utf-8", newline="") as f:
            for rec in csv.DictReader(f):
                rows.setdefault(rec["code"], []).append((rec["m"], rec["r"], rec["p"], rec["code"], float(rec["hkg"])))
    meta = None
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    return Cache(rows, meta)


def cache_bytes(cache):
    """The bytes of the cache's csv.gz: sorted, no time stamp and no file name in the archive, a fixed level."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for code in sorted(cache.rows):
        for m, r, p, c, h in sorted(cache.rows[code], key=lambda t: (t[3], t[1], t[2], t[0])):
            w.writerow([m, r, FLOW, c, p, f"{h:.2f}"])
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=9) as gz:
        gz.write(buf.getvalue().encode("utf-8"))
    return raw.getvalue()


def write_cache(cache, csv_path=CACHE_CSV, meta_path=CACHE_META):
    """Write both files, each through a temporary file and os.replace (the meta last). The meta always names the source of the rows."""
    cache.meta["source"] = META_SOURCE
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    for path, data in ((csv_path, cache_bytes(cache)), (meta_path, (json.dumps(cache.meta, indent=1, sort_keys=True) + "\n").encode("utf-8"))):
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------------------------ one answer
def refusal(code, answer, parsed, cache, base=None):
    """The first of the checks that refuses the answer for ``code``: (name, why), or None when it passes. The shape is checked by the caller
    before parse(). ``base``: the base year of the group's lane file (None: not checked)."""
    old = cache.rows.get(code, [])
    for name, (ok, why) in (
        ("empty", not_empty(answer, bool(old))),
        ("base year", base_year_valued(parsed.years, base)),
        ("behind", not_behind(parsed.to, cache.meta["to"].get(code))),
        ("fewer series", not_fewer(series_totals(parsed.rows), series_totals(old))),
        ("unit trap", unit_trap(*common_totals(parsed.rows, old))),
    ):
        if not ok:
            return name, why
    return None


def take(code, group, answer, cache, pairs, read, base=None):
    """Check one answer and, when it passes, replace the rows of its code. Returns the outcome: {"code", "group", "status" ("read",
    "refused", "empty"), "check", "why", ...}. ``base``: the base year of the group's lane file, or None."""
    out = {"code": code, "group": group, "status": "refused", "check": None, "why": "", "rows": 0, "to": None, "updated": None, "dropped": {}, "unnamed": {}}
    ok, why = shape_ok(answer, code)
    if not ok:
        out.update(check="shape", why=why)
        return out
    parsed = parse(answer, pairs)
    out.update(to=parsed.to, updated=parsed.updated, dropped=parsed.dropped, unnamed=parsed.unnamed)
    refused = refusal(code, answer, parsed, cache, base)
    if refused:
        out.update(check=refused[0], why=refused[1])
        return out
    if not parsed.rows:
        out.update(status="empty", why="the answer holds no row to keep")
        if parsed.years:
            cache.replace(code, parsed, read)
        return out
    cache.replace(code, parsed, read)
    out.update(status="read", rows=len(parsed.rows))
    return out


# ------------------------------------------------------------------------------------------------------------------ the host
def robots_rules(get_text):
    """The parsed robots file of the host, or None when the host has none (a 404). Any other failure stops the host."""
    try:
        text = get_text(ROBOTS, min_interval=MIN_INTERVAL, attempts=ATTEMPTS)
    except fetch.FetchError as e:
        if str(e).startswith("HTTP 404"):
            return None
        raise HostStopped(f"the robots file could not be read ({e}): nothing is requested")
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(text.splitlines())
    return rp


def allowed(rules, url):
    return rules is None or rules.can_fetch(fetch.USER_AGENT, url)


def today_utc():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


RETRY_STATUS = ("HTTP 400", "HTTP 404")   # the dataset does not know the product: asked for once more as its heading
REFUSED_STATUS = ("HTTP 403", "HTTP 429")  # the site refuses the client: the host is stopped for the run at once


def retry_request(req, outcome, retried):
    """The request for the heading of a code that answered with no value in the base year (or that the dataset does not know), or None when it
    must not be made: the code is not a six-digit code, its heading holds a code outside the group, or MAX_RETRIES retries were made already."""
    why = outcome.get("why", "")
    if not (outcome["check"] == "base year" or (outcome["check"] == "request" and any(why.startswith(x) for x in RETRY_STATUS))):
        return None
    heading = MC.heading_retry(req["group"], req["code"])
    if heading is None or retried >= MC.MAX_RETRIES:
        return None
    return {"code": heading, "group": req["group"], "reporters": req["reporters"], "url": request_url(heading, req["reporters"]), "retry_of": req["code"]}


def failure(req, why):
    return {"code": req["code"], "group": req["group"], "status": "failed", "check": "request", "why": why, "rows": 0, "to": None, "updated": None,
            "dropped": {}, "unnamed": {}}


def run_live(requests, pairs_by_group, cache, *, get_text=None, get_json=None, read=None, raw_dir=None, bases=None, stop_at=None, clock=time.monotonic):
    """The robots file, then one request for each planned code (and, for a code that answered with no value in the base year, one for its
    heading). Accepted codes replace their rows in ``cache``; the caller writes it. Raises HostStopped (with the outcomes so far) when the host
    is stopped, or TimeLimit when ``clock()`` reaches ``stop_at`` before a request; the accepted codes are in ``cache`` by then."""
    get_text = get_text or fetch.get_text
    get_json = get_json or fetch.get_json
    read = read or today_utc()
    bases = bases or {}
    rules = robots_rules(get_text)
    outcomes, streak, retried, headings = [], 0, 0, {}

    def ask(req):
        if not allowed(rules, req["url"]):
            raise HostStopped(f"robots.txt disallows {req['url'].split('?')[0]} for this client: nothing is requested", outcomes)
        if stop_at is not None and clock() >= stop_at:
            raise TimeLimit("the time given to the reading is up: nothing more is asked in this run", outcomes)
        try:
            answer = get_json(req["url"], min_interval=MIN_INTERVAL, attempts=ATTEMPTS)
        except fetch.FetchError as e:
            out = failure(req, str(e))
            if str(e).startswith(REFUSED_STATUS):
                if req.get("retry_of"):
                    out["retry_of"] = req["retry_of"]
                outcomes.append(out)
                raise HostStopped(f"the site answered {' '.join(str(e).split()[:2])} to {req['code']}: the host is not asked again in this run", outcomes)
        else:
            if raw_dir:
                os.makedirs(raw_dir, exist_ok=True)
                with open(os.path.join(raw_dir, f"{req['code']}.json"), "w", encoding="utf-8") as f:
                    json.dump(answer, f)
            out = take(req["code"], req["group"], answer, cache, pairs_by_group[req["group"]], read, bases.get(req["group"]))
        if req.get("retry_of"):
            out["retry_of"] = req["retry_of"]
        outcomes.append(out)
        return out

    for req in requests:
        out = ask(req)
        again = retry_request(req, out, retried) if out["status"] not in ("read", "empty") else None
        if again and again["code"] in headings:
            out = dict(headings[again["code"]], retry_of=req["code"])   # the heading was asked for already (it holds other codes of the group): not asked twice
            outcomes.append(out)
        elif again:
            retried += 1
            out = ask(again)
            headings[again["code"]] = out
        streak = 0 if out["status"] in ("read", "empty") else streak + 1
        if streak >= STOP_AFTER:
            raise HostStopped(f"{STOP_AFTER} codes in a row were not accepted: the host is not asked again in this run", outcomes)
    return outcomes


def run_files(requests, pairs_by_group, cache, directory, read=None, bases=None):
    """The same checks and replacements on answers saved as DIR/<code>.json: no request."""
    read = read or today_utc()
    bases = bases or {}
    outcomes = []
    for req in requests:
        with open(os.path.join(directory, f"{req['code']}.json"), encoding="utf-8") as f:
            answer = json.load(f)
        outcomes.append(take(req["code"], req["group"], answer, cache, pairs_by_group[req["group"]], read, bases.get(req["group"])))
    return outcomes


def report(outcomes, out=sys.stdout):
    for o in outcomes:
        extra = f"; {o['check']}: {o['why']}" if o["status"] not in ("read",) and o.get("why") else ""
        dropped = sum(o["dropped"].values()) * MC.KT_PER_UNIT
        retry = f" (the heading asked for after {o['retry_of']})" if o.get("retry_of") else ""
        print(f"{o['code']} ({o['group']}){retry}: {o['status']}{extra}; {o['rows']} rows; latest month {o['to']}; updated {o['updated']}; "
              f"dropped partners {len(o['dropped'])} ({dropped:.1f} kt), unnamed {len(o['unnamed'])}", file=out)
        for p, h in sorted(o["unnamed"].items()):
            print(f"  UNNAMED partner {p}: {h * MC.KT_PER_UNIT:.3f} kt, kept nothing of it", file=out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1] if __doc__ else "")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="print the plan and ask for nothing")
    mode.add_argument("--live", action="store_true", help="the robots file, then one request for each code")
    mode.add_argument("--from-file", metavar="DIR", help="answers on disk, DIR/<code>.json")
    mode.add_argument("--prune", action="store_true", help="drop from the cache the codes that no group asks for (no request), then stop")
    ap.add_argument("--groups", nargs="*", default=list(MC.GROUPS[SOURCE]))
    ap.add_argument("--only-missing", action="store_true", help="leave out the codes that the cache already holds")
    ap.add_argument("--keep-raw", action="store_true", help="save each answer under --raw-dir")
    ap.add_argument("--raw-dir", default=RAW_DIR)
    ap.add_argument("--read", default=None, help="the date the cache records as the read date (default: today, UTC)")
    ap.add_argument("--cache", default=CACHE_CSV)
    ap.add_argument("--meta", default=CACHE_META)
    ap.add_argument("--lanes-dir", default=LANES_DIR)
    args = ap.parse_args(argv)
    lane_files = load_lane_files(args.groups, args.lanes_dir)
    cache = read_cache(args.cache, args.meta)
    if args.prune:
        gone = cache.prune({c for g in args.groups for c in MC.codes_for(SOURCE, g)})
        write_cache(cache, args.cache, args.meta)
        print(f"dropped from the cache: {', '.join(gone) if gone else 'nothing'}")
        return 0
    requests = plan(args.groups, lane_files, held=set(cache.meta["to"]) if args.only_missing else ())
    if args.dry_run:
        print(f"{len(requests)} requests after the robots file, at least {MIN_INTERVAL:g} s apart, {ATTEMPTS} attempts each, one at a time; "
              f"at most {MC.MAX_RETRIES} more for the retries as a heading; nothing is asked")
        for r in requests:
            print(f"{r['code']} ({r['group']}, {len(r['reporters'])} reporters): {r['url']}")
        return 0
    pairs = {g: lane_pairs(d) for g, d in lane_files.items()}
    bases = base_years(lane_files)
    stopped, outcomes = None, []
    try:
        if args.live:
            outcomes = run_live(requests, pairs, cache, read=args.read, raw_dir=args.raw_dir if args.keep_raw else None, bases=bases)
        else:
            outcomes = run_files(requests, pairs, cache, args.from_file, read=args.read, bases=bases)
    except HostStopped as e:
        stopped, outcomes = str(e), e.outcomes
    report(outcomes)
    retries = [o for o in outcomes if o.get("retry_of")]
    if retries:
        print(f"{len(retries)} retries as a heading: " + ", ".join(f"{o['retry_of']} -> {o['code']} ({o['group']}, {o['status']})" for o in retries))
    if any(o["status"] == "read" for o in outcomes):
        write_cache(cache, args.cache, args.meta)
        print(f"cache written: {sum(len(v) for v in cache.rows.values())} rows in {len(cache.rows)} codes")
    if stopped:
        print(f"STOPPED: {stopped}", file=sys.stderr)
        return 2
    return 0 if all(o["status"] in ("read", "empty") or any(p.get("retry_of") == o["code"] and p["status"] in ("read", "empty") for p in outcomes)
                    for o in outcomes) else 1


if __name__ == "__main__":
    sys.exit(main())
