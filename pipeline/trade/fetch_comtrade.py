"""
UN Comtrade's monthly imports of India by partner (the Harmonized System, net weight), read by hand into a tracked cache of the atlas's own sums.

    .venv/bin/python -I pipeline/trade/fetch_comtrade.py --dry-run [--groups energy|all|GROUP,GROUP]     # the plan: the requests, the pause (asks for nothing)
    .venv/bin/python -I pipeline/trade/fetch_comtrade.py --by-hand [--groups ...] [--max-requests N]      # a reading, by hand, from the cloud environment
    .venv/bin/python -I pipeline/trade/fetch_comtrade.py --from-file DIR [--read-date YYYY-MM-DD]          # answers already on disk (a test, a rebuild)

Nothing is scheduled and no workflow runs this script. The service needs a key, which is a network secret of the owner's cloud environment: the proxy
of that environment adds it to every request to comtradeapi.un.org. This script never holds, reads, sets or prints a key (no header of any kind is set,
and no request header is ever printed), and a run on a machine whose network adds none is refused by the service at the first request (HTTP 401): the
run stops there, with that message, after that one request. It refuses to run without --by-hand and whenever GITHUB_ACTIONS is set (a job on GitHub
has no key). Every request goes through pipeline/common/fetch.py, which this script never bypasses.

What a sitting asks, one request at a time, MIN_INTERVAL seconds apart, at most MAX_REQUESTS requests in all (the retries count), with the helper's
own client name and no contact:
    https://comtradeapi.un.org/data/v1/get/C/M/HS?reporterCode=699&period=<up to twelve months>&cmdCode=<code>&flowCode=M&partner2Code=0&motCode=0&customsCode=C00
for each code of each group (the groups of the energy family first, monthly_codes.comtrade_scope), the months of the saved availability list from
WINDOW_FROM to its last, twelve to a request. Partners are not named: every partner comes back. The availability list (getDa) is read from a saved copy
(--availability, else raw/comtrade-monthly/availability_699.json, else the dates the cache's meta keeps): it is never requested again. The first answer
that holds rows is the check that the three filters (partner2Code, motCode, customsCode) are honoured and that twelve months in one request are:
the rows are filtered again whatever the service did (only partner2Code 0, motCode 0, customsCode "C00" are kept), and what the first answer showed is in the
cache's meta; a window that is not honoured stops the sitting (one request a month is 320 requests for the energy groups: more than a sitting makes).

A refusal (HTTP 401, 403 or 429) or an answer that is not JSON stops the sitting at once: nothing is asked again, nothing is worked around. A request that
fails otherwise is asked once more (two attempts), and three requests in a row that failed stop it. A group whose every code was read, with a value in the
base year of its lane file, replaces the group's rows in the cache; a group in which a code failed, answered nothing in the base year (after one retry as the
four-digit heading where monthly_codes.heading_retry allows it) or was refused keeps the rows it had, and is reported. A group is begun only when all its requests
fit in what is left of the sitting.

What is kept: the net weight (netWgt, in kilograms; never qty, whose unit varies, and nothing of the values in dollars), by month, group and partner (the
partner's ISO3 code, read from the answer's `partnerCode` (the number) through the tracked table of CEPII BACI, because an answer with no partner filter leaves `partnerISO` empty: the world and the areas that no country of the atlas names are dropped, listed in the meta with their weight; UN Comtrade's code 490 ("Other Asia, nes") is the BACI code S19, which the atlas reads as Taiwan everywhere, so it is read as TWN), summed over the
codes of the group: whole kilograms. A row whose net weight is zero or absent is no figure and is counted; a row whose net weight UN Comtrade estimated
(isNetWgtEstimated) is kept in the sum, counted in the meta, and its kilograms are kept beside the sum (the cache's column `est`): a sum is the net weight
of India's declarations as UN Comtrade gives it, and part of it may be UN Comtrade's own estimate. The answers as received stay under raw/comtrade-monthly/ (git ignores raw/) and are never committed.

The cache, pipeline/cache/monthly_comtrade.csv.gz, has the columns m (YYYY-MM), r (IND), f (M), group, p (the partner's ISO3 code), kg and est (the whole
kilograms of kg that UN Comtrade estimated: empty when none; a cache written before the column has none and is read as having no estimate); rows are sorted and written
with no time stamp in the archive and a fixed level, so that an unchanged cache is byte for byte the same file; it never holds more than MAX_CACHE_ROWS rows. Its meta,
pipeline/cache/monthly_comtrade_meta.json, holds `read` (the codes read on each date), `released` (the date UN Comtrade released each period, from the availability
list), `by` ("hand"), `window_from`, what the first answer showed of the filters, and for each group its codes, its date, its latest month and its counts.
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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
from common import fetch  # noqa: E402
import monthly_codes as MC  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE_CSV = os.path.join(ROOT, "pipeline", "cache", "monthly_comtrade.csv.gz")
CACHE_META = os.path.join(ROOT, "pipeline", "cache", "monthly_comtrade_meta.json")
RAW_DIR = os.path.join(ROOT, "raw", "comtrade-monthly")
AVAILABILITY = os.path.join(RAW_DIR, "availability_699.json")

HOST = "https://comtradeapi.un.org"
DATA_URL = HOST + "/data/v1/get/C/M/HS"
WINDOW_FROM = "2024-01"        # the first month read: a constant of this module (the base year of the lane files is 2024)
MIN_INTERVAL = 10.0            # seconds between two requests to the host (the helper's default is 1.5)
ATTEMPTS = 2                   # attempts of one request (the helper's default is 4)
MAX_REQUESTS = 40              # requests in a sitting, retries included: the owner's go
PERIODS_PER_REQUEST = 12       # months in one request (the service allows twelve)
MAX_RECORDS = 100_000          # the records of one answer at which it is not whole (the service's cap; the scout's reading of its wiki, not verified)
MAX_CACHE_ROWS = 20_000        # the rows the tracked cache may hold: the owner's go (the page's own threshold of a "limited amount" is 100,000 records)
STOP_AFTER = 3                 # requests in a row that failed (not refused): the sitting stops
REFUSED = (401, 403, 429)      # the service refuses the client (or has no key for it, or the quota is spent): the sitting stops at once
FLOW = "M"
REPORTER = MC.COMTRADE_REPORTER
FILTERS = (("partner2Code", 0), ("motCode", 0), ("customsCode", "C00"))   # the three filters of a request, and what each row must hold
FIELDS = ["m", "r", "f", "group", "p", "kg", "est"]
PERIOD = re.compile(r"^\d{4}(0[1-9]|1[0-2])$")
STATUS = re.compile(r"HTTP (\d{3})")
REQUIRED = ("period", "reporterCode", "flowCode", "cmdCode", "partnerCode", "partnerISO", "partner2Code", "motCode", "customsCode", "netWgt", "isNetWgtEstimated")


class Stop(Exception):
    """The sitting ends: nothing more is asked."""


class Refused(Stop):
    """The service refused the client, or the client has no key: HTTP 401, 403 or 429."""


class Shape(Stop):
    """An answer that is not what the plan asked for (another reporter, flow or code, a period not asked, an error, a count that is not the rows): the sitting stops."""


class Failed(Exception):
    """One request failed after its attempts (not a refusal): its code is not read, and the sitting goes on to the next."""


# ------------------------------------------------------------------------------------------------------------------ the plan
def month_of(period):
    """"202608" -> "2026-08"."""
    return f"{period[:4]}-{period[4:]}"


def period_of(month):
    """"2026-08" -> "202608"."""
    return month.replace("-", "")


def availability_periods(doc, first=WINDOW_FROM):
    """The periods ("YYYYMM") of an availability answer (getDa) from ``first`` to its last, sorted, and {period: date released}."""
    periods, released = [], {}
    for row in doc["data"]:
        p = str(row["period"])
        if PERIOD.match(p) and p >= period_of(first):
            periods.append(p)
            released[p] = str(row.get("lastReleased") or "")
    return sorted(set(periods)), dict(sorted(released.items()))


def windows(periods, size=PERIODS_PER_REQUEST):
    """The periods in consecutive windows of at most ``size`` months."""
    return [periods[i:i + size] for i in range(0, len(periods), size)]


def plan(groups, periods, codes_of=MC.comtrade_codes_of, size=PERIODS_PER_REQUEST):
    """The requests of a sitting, in the order they are made: for each group, each of its codes, each window of months. A retry as a heading is not in it."""
    out = []
    for g in groups:
        for c in codes_of(g):
            for w in windows(periods, size):
                out.append({"group": g, "code": c, "periods": w})
    return out


def params_of(code, periods):
    """The query of one request, in the order the address prints it. No key and no header: the proxy of the environment adds what the service needs."""
    return [("reporterCode", REPORTER), ("period", ",".join(periods)), ("cmdCode", code), ("flowCode", FLOW)] + [(k, v) for k, v in FILTERS]


def address(code, periods):
    """The address of a request as the tables print it: nothing but the address."""
    return DATA_URL + "?" + "&".join(f"{k}={v}" for k, v in params_of(code, periods))


def raw_name(code, periods):
    return f"{code}_{periods[0]}-{periods[-1]}.json"


# ------------------------------------------------------------------------------------------------------------------ one answer
class Parsed:
    """What one answer holds: {(YYYY-MM, partner ISO3): kg}, and the counts and the lists the meta keeps."""

    def __init__(self):
        self.kg = {}
        self.records = 0          # rows of the answer
        self.unfiltered = 0       # rows that a filter should have removed (partner2Code, motCode, customsCode) and that were dropped here
        self.world = 0            # rows of the world total
        self.no_weight = 0        # rows with no net weight (zero or absent)
        self.estimated = {}       # {YYYY-MM: rows whose net weight Comtrade estimated}
        self.est_kg = {}          # {(YYYY-MM, partner ISO3): kilograms of the sums that Comtrade estimated} (the partners the atlas names only)
        self.dropped = {}         # {partnerISO or the number: {"desc", "kg"}} of the partners that no country or place of the atlas names
        self.periods = set()      # the periods ("YYYYMM") of any row of the answer


def parse(doc, code, asked, known=None):
    """Check an answer against the request that made it and keep what the atlas keeps (see the module's text). Raises Shape for an answer that is not
    what was asked: the service's own error, a count that is not the rows or that reaches the cap of a call, another reporter, flow or code, a period that
    was not asked, a row with a field missing, two rows of one partner and month (a sum would count it twice)."""
    if not isinstance(doc, dict):
        raise Shape("the answer is not a JSON object")
    if doc.get("error"):
        raise Shape("the service answers with an error: " + " ".join(str(doc["error"]).split())[:120])
    data = doc.get("data")
    if not isinstance(data, list) or doc.get("count") != len(data):
        raise Shape("the count of the answer is not the number of its rows")
    if len(data) >= MAX_RECORDS:
        raise Shape(f"the answer holds {len(data)} records, as many as a call may give: it is not whole")
    out = Parsed()
    seen = set()
    table = known if known is not None else MC.atlas_iso3()
    for r in data:
        for k in REQUIRED:
            if k not in r:
                raise Shape(f"a row has no {k}")
        if r["reporterCode"] != REPORTER or r["flowCode"] != FLOW or str(r["cmdCode"]) != code:
            raise Shape(f"a row is for reporter {r['reporterCode']}, flow {r['flowCode']}, code {r['cmdCode']}, not for {REPORTER}, {FLOW}, {code}")
        p = str(r["period"])
        if p not in asked:
            raise Shape(f"a row is for the period {p}, which was not asked")
        out.records += 1
        out.periods.add(p)
        if any(r[k] != v for k, v in FILTERS):
            out.unfiltered += 1
            continue
        iso = r["partnerISO"]
        if r["partnerCode"] == 0 or iso == "W00":
            out.world += 1
            continue
        key = (p, r["partnerCode"])
        if key in seen:
            raise Shape(f"two rows of the partner {r['partnerCode']} in {p}")
        seen.add(key)
        w = r["netWgt"]
        if not isinstance(w, (int, float)) or isinstance(w, bool) or not w > 0 or int(round(w)) < 1:
            out.no_weight += 1      # zero, absent, or less than half a kilogram, which the cache's whole kilograms would write as 0
            continue
        kg = int(round(w))
        m = month_of(p)
        if r["isNetWgtEstimated"]:
            out.estimated[m] = out.estimated.get(m, 0) + 1
        partner = MC.comtrade_partner(r["partnerCode"], iso, table)
        if partner is None:
            name = MC.partner_numeric().get(r["partnerCode"], (None, ""))[1]
            e = out.dropped.setdefault(iso or str(r["partnerCode"]), {"desc": str(r.get("partnerDesc") or name or ""), "kg": 0})
            e["kg"] += kg
            continue
        out.kg[(m, partner)] = out.kg.get((m, partner), 0) + kg
        if r["isNetWgtEstimated"]:
            out.est_kg[(m, partner)] = out.est_kg.get((m, partner), 0) + kg
    return out


def filters_check(parsed, asked):
    """What the first answer that holds rows shows: whether the three filters are honoured (no row that one of them should have removed) and whether the
    twelve months of the request are (every period asked has a row)."""
    return {"partner2Code": 0, "motCode": 0, "customsCode": "C00", "honoured": parsed.unfiltered == 0, "periods_asked": len(asked),
            "periods_answered": len(parsed.periods), "window_honoured": len(parsed.periods) == len(asked)}


# ------------------------------------------------------------------------------------------------------------------ the sitting
def http_status(e):
    """The HTTP status a FetchError names, or None."""
    m = STATUS.search(str(e))
    return int(m.group(1)) if m else None


class Sitting:
    """The requests of one run: one at a time, MIN_INTERVAL apart, at most ``cap`` in all (retries count), the table of them, and the stops. ``request``
    is pipeline/common/fetch.py's; tests give another."""

    def __init__(self, cap=MAX_REQUESTS, request=None, clock=time.monotonic):
        self.cap = cap
        self.made = 0
        self.table = []          # (address, status, rows, service seconds, wall seconds)
        self.failed_in_a_row = 0
        self.request = request or fetch.request
        self.clock = clock

    def left(self):
        return self.cap - self.made

    def get(self, code, periods):
        """The answer (a parsed JSON object) for a code and its months: raises Refused or Stop to end the sitting, Failed when this request failed twice."""
        url = address(code, periods)
        attempt = 0
        while True:
            if self.made >= self.cap:
                raise Stop(f"the {self.cap} requests of a sitting are made")
            self.made += 1
            attempt += 1
            t0 = self.clock()
            try:
                r = self.request(DATA_URL, params=params_of(code, periods), attempts=1, min_interval=MIN_INTERVAL)
            except fetch.FetchError as e:
                status = http_status(e)
                self.table.append((url, status or "error", None, None, self.clock() - t0))
                if status in REFUSED:
                    raise Refused(self.refusal(status))
                self.failed_in_a_row += 1
                if self.failed_in_a_row >= STOP_AFTER:
                    raise Stop(f"{STOP_AFTER} requests in a row failed ({e}): nothing more is asked")
                if attempt < ATTEMPTS:
                    continue
                raise Failed(f"{e} after {ATTEMPTS} attempts")
            try:
                doc = r.json()
            except ValueError:
                self.table.append((url, getattr(r, "status_code", "?"), None, None, self.clock() - t0))
                raise Stop("the answer is not JSON: nothing more is asked")
            finally:
                r.close()
            if isinstance(doc, dict) and doc.get("statusCode") in REFUSED:
                self.table.append((url, doc["statusCode"], None, None, self.clock() - t0))
                raise Refused(self.refusal(doc["statusCode"]))
            self.failed_in_a_row = 0
            rows = len(doc["data"]) if isinstance(doc, dict) and isinstance(doc.get("data"), list) else None
            self.table.append((url, getattr(r, "status_code", 200), rows, self.service_seconds(doc), self.clock() - t0))
            return doc

    @staticmethod
    def service_seconds(doc):
        m = re.match(r"([\d.]+)", str(doc.get("elapsedTime", ""))) if isinstance(doc, dict) else None
        return float(m.group(1)) if m else None

    @staticmethod
    def refusal(status):
        if status == 401:
            return ("HTTP 401: the service has no key for this request. The key is a network secret of the owner's cloud environment and is added by its proxy; "
                    "a machine whose network adds none is refused here. Nothing more is asked")
        return f"HTTP {status}: the service refuses the client; nothing more is asked and nothing is worked around"


# ------------------------------------------------------------------------------------------------------------------ the cache
class Cache:
    """rows {(month, group, partner ISO3): kg}, ``est`` {(month, group, partner ISO3): kg of the row that UN Comtrade estimated} and the meta."""

    def __init__(self, rows=None, meta=None, est=None):
        self.rows = dict(rows or {})
        self.est = dict(est or {})
        self.meta = meta or {"by": "hand", "window_from": WINDOW_FROM, "reporter": {"code": REPORTER, "iso3": MC.IND}, "read": {}, "released": {}, "groups": {}, "dropped": {}}

    def months(self, group=None):
        return sorted({k[0] for k in self.rows if group is None or k[1] == group})

    def groups(self):
        return sorted({k[1] for k in self.rows})

    def replace_group(self, group, kg, info, dropped, est=None):
        """A group read whole replaces all the rows of the group and no other (and their estimated kilograms)."""
        for k in [k for k in self.rows if k[1] == group]:
            del self.rows[k]
        for k in [k for k in self.est if k[1] == group]:
            del self.est[k]
        for (m, p), v in kg.items():
            self.rows[(m, group, p)] = v
        for (m, p), v in (est or {}).items():
            self.est[(m, group, p)] = v
        self.meta["groups"][group] = info
        if dropped:
            self.meta["dropped"][group] = dict(sorted(dropped.items()))
        else:
            self.meta["dropped"].pop(group, None)

    def mark_read(self, date, codes):
        """The codes read on a date: a code is listed under its latest date only."""
        read = self.meta["read"]
        for d in list(read):
            read[d] = sorted(set(read[d]) - set(codes))
            if not read[d]:
                del read[d]
        read[date] = sorted(set(read.get(date, [])) | set(codes))
        self.meta["read"] = dict(sorted(read.items()))


def read_cache(csv_path=CACHE_CSV, meta_path=CACHE_META):
    rows, est, meta = {}, {}, None
    if os.path.exists(csv_path):
        with gzip.open(csv_path, "rt", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rows[(r["m"], r["group"], r["p"])] = int(r["kg"])
                if r.get("est"):    # a cache written before the column has none
                    est[(r["m"], r["group"], r["p"])] = int(r["est"])
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    return Cache(rows, meta, est)


def cache_bytes(cache):
    """The bytes of the two files: the rows sorted, no time stamp and no file name in the archive, a fixed level; the meta with sorted keys."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for (m, g, p), kg in sorted(cache.rows.items(), key=lambda t: (t[0][1], t[0][0], t[0][2])):
        w.writerow([m, MC.IND, FLOW, g, p, kg, cache.est.get((m, g, p)) or ""])
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=9) as z:
        z.write(buf.getvalue().encode("utf-8"))
    return raw.getvalue(), (json.dumps(cache.meta, indent=1, sort_keys=True) + "\n").encode("utf-8")


def write_cache(cache, csv_path=CACHE_CSV, meta_path=CACHE_META):
    """Write both files when their bytes change, each through a temporary file and os.replace. Refuses a cache of more than MAX_CACHE_ROWS rows."""
    if len(cache.rows) > MAX_CACHE_ROWS:
        raise Stop(f"the cache would hold {len(cache.rows)} rows, over the {MAX_CACHE_ROWS} that the go allows: nothing is written")
    data, meta = cache_bytes(cache)
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    for path, blob in ((csv_path, data), (meta_path, meta)):
        if os.path.exists(path):
            with open(path, "rb") as f:
                if f.read() == blob:
                    continue
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(blob)
        os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------------------------ one group
def save_raw(raw_dir, code, periods, doc):
    """The answer as received, under raw/ (git ignores it); the key is in no answer."""
    if raw_dir:
        os.makedirs(raw_dir, exist_ok=True)
        with open(os.path.join(raw_dir, raw_name(code, periods)), "w", encoding="utf-8") as f:
            json.dump(doc, f)


def read_group(group, base, wins, ask, known, state, raw_dir=None):
    """Read every code of a group: ``ask(code, periods)`` gives the answer. Returns {"ok": bool, "why": str, "kg", "info", "dropped", "codes"} (kg
    {(month, partner): kg} summed over the codes). A code with no row in the base year ``base`` in its first window is asked once as its heading when
    monthly_codes.heading_retry allows it. ``state`` is {"checked": filters_check or None}; the first answer with rows fills it."""
    codes = MC.comtrade_codes_of(group)
    kg, dropped, used = {}, {}, []
    counts = {"records": 0, "unfiltered": 0, "world": 0, "no_weight": 0, "estimated": 0}
    estimated, est_kg = {}, {}
    for code in codes:
        asked_as = code
        sums, est_sums = {}, {}
        for i, win in enumerate(wins):
            doc = ask(asked_as, win)
            save_raw(raw_dir, asked_as, win, doc)
            parsed = parse(doc, asked_as, set(win), known)
            if state["checked"] is None and parsed.records:
                state["checked"] = filters_check(parsed, win)
                if not state["checked"]["window_honoured"]:
                    raise Stop(f"the first answer holds {len(parsed.periods)} of the {len(win)} months asked: a window of {PERIODS_PER_REQUEST} months is not honoured, "
                               "and one request a month is more requests than a sitting makes")
            if i == 0 and not any(m.startswith(str(base)) for m, _ in parsed.kg):
                heading = MC.heading_retry(group, code) if asked_as == code else None
                if heading:
                    doc = ask(heading, win)
                    save_raw(raw_dir, heading, win, doc)
                    again = parse(doc, heading, set(win), known)
                    if any(m.startswith(str(base)) for m, _ in again.kg):
                        asked_as, parsed = heading, again
                if not any(m.startswith(str(base)) for m, _ in parsed.kg):
                    return {"ok": False, "why": f"the code {code} has no value in the base year {base}" + (f" (nor as the heading {heading})" if heading else ""),
                            "kg": {}, "info": None, "dropped": {}, "codes": used + [asked_as]}
            for k, v in parsed.kg.items():
                sums[k] = sums.get(k, 0) + v
            for k, v in parsed.est_kg.items():
                est_sums[k] = est_sums.get(k, 0) + v
            for iso, e in parsed.dropped.items():
                d = dropped.setdefault(iso, {"desc": e["desc"], "kg": 0})
                d["kg"] += e["kg"]
            for k in ("records", "unfiltered", "world", "no_weight"):
                counts[k] += getattr(parsed, k)
            for m, n in parsed.estimated.items():
                estimated[m] = estimated.get(m, 0) + n
        used.append(asked_as)
        for k, v in sums.items():
            kg[k] = kg.get(k, 0) + v
        for k, v in est_sums.items():
            est_kg[k] = est_kg.get(k, 0) + v
    counts["estimated"] = sum(estimated.values())
    months = sorted({m for m, _ in kg})
    info = {"codes": used, "asked": codes, "to": months[-1] if months else None, "months": len(months), "rows": len(kg), **counts,
            "estimated_months": dict(sorted(estimated.items()))}
    return {"ok": True, "why": "", "kg": kg, "est": est_kg, "info": info, "dropped": dropped, "codes": used}


# ------------------------------------------------------------------------------------------------------------------ the sitting's run
def groups_of(which, scope):
    """The groups a sitting reads: "energy" (the groups of the energy family), "all" (the whole scope, energy first) or a list of names of the scope."""
    first, inside = scope["first"], scope["in"]
    if which in (None, "energy"):
        return list(first)
    if which == "all":
        return list(first) + [g for g in sorted(inside) if g not in first]
    names = [g.strip() for g in which.split(",") if g.strip()]
    bad = [g for g in names if g not in inside]
    if bad:
        raise ValueError("not in the scope (fewer than the main lanes into India it asks for, or no codes that can be written down): " + ", ".join(bad))
    return names


def base_year(group, root=ROOT):
    with open(os.path.join(root, "data", "freight", "lanes", f"{group}.json"), encoding="utf-8") as f:
        return int(json.load(f)["y"])


def run(cache, groups, periods, released, ask, *, root=ROOT, raw_dir=None, read_date=None, left=lambda: 10 ** 9, known=None, write=None):
    """Read the groups one after the other into ``cache``: for each, a begin only if its requests fit in what is left (``left()``), then the codes. ``ask``
    gives an answer. Returns {"read": [groups], "refused": {group: why}, "not_begun": [groups], "stopped": str or None, "state": filters}. A Stop ends the
    run after the groups already read are in the cache; ``write(cache)`` is called after each group that was read."""
    wins = windows(periods)
    out = {"read": [], "refused": {}, "not_begun": [], "stopped": None, "state": {"checked": None}}
    state = out["state"]
    date = read_date or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    for n, g in enumerate(groups):
        need = len(MC.comtrade_codes_of(g)) * len(wins)
        if need > left():
            out["not_begun"] = list(groups[n:])
            out["stopped"] = f"{g} needs {need} requests and {left()} are left in the sitting"
            break
        try:
            res = read_group(g, base_year(g, root), wins, ask, known, state, raw_dir)
        except Failed as e:
            out["refused"][g] = str(e)
            continue
        except Stop as e:
            out["refused"][g] = str(e)
            out["not_begun"] = list(groups[n + 1:])
            out["stopped"] = str(e)
            break
        if not res["ok"]:
            out["refused"][g] = res["why"]
            continue
        info = dict(res["info"], read=date)
        cache.replace_group(g, res["kg"], info, res["dropped"], res["est"])
        cache.mark_read(date, res["codes"])
        out["read"].append(g)
        if state["checked"] is not None:
            cache.meta["filters"] = state["checked"]
        if released:
            cache.meta["released"] = dict(released)
        if write:
            write(cache)
    return out


def plan_text(groups, periods, scope):
    """The lines --dry-run prints: the groups and the codes, the windows, the number of requests, the pause, the earliest end. The numbers are the plan's."""
    reqs = plan(groups, periods)
    wins = windows(periods)
    lines = [f"UN Comtrade, India (reporter {REPORTER}), imports by partner, monthly, from {month_of(period_of(WINDOW_FROM))} to {month_of(periods[-1])}: "
             f"{len(periods)} months in {len(wins)} requests of at most {PERIODS_PER_REQUEST} for each code"]
    for g in groups:
        lines.append(f"  {g}: {', '.join(MC.comtrade_codes_of(g))}  ({scope['in'].get(g, '?')} main lanes end in India)")
    lines.append(f"{len(reqs)} requests in all, one at a time, {MIN_INTERVAL:g} s apart, {ATTEMPTS} attempts each, at most {MAX_REQUESTS} in a sitting (retries count)")
    lines.append(f"  earliest end: {len(reqs) * MIN_INTERVAL:g} s ({len(reqs) * MIN_INTERVAL / 60:.1f} min) without a retry; a code with no value in the base year may be asked once more as its heading")
    if len(reqs) > MAX_REQUESTS:
        lines.append("  more than a sitting makes: only the groups whose requests all fit are begun")
    for r in reqs[:1]:
        lines.append("  the first request: " + address(r["code"], r["periods"]))
    lines.append("  nothing is asked and nothing is written")
    return lines


def request_table(sitting, out=None):
    """The requests made: the address (no header), the status, the rows of the answer, the service's own seconds and the wall seconds (the pause included)."""
    out = out or sys.stdout
    print(f"{'#':>2}  {'status':>6}  {'rows':>6}  {'service s':>9}  {'wall s':>7}  address", file=out)
    for i, (url, status, rows, svc, wall) in enumerate(sitting.table, 1):
        print(f"{i:>2}  {status!s:>6}  {rows if rows is not None else '-':>6}  {svc if svc is not None else '-':>9}  {wall:7.1f}  {url}", file=out)
    print(f"{sitting.made} requests made of at most {sitting.cap}", file=out)


def load_availability(path, meta):
    """The availability answer (getDa) of a saved copy, or None: the dates the cache's meta keeps then give the periods."""
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    if meta.get("released"):
        return {"data": [{"period": p, "lastReleased": d} for p, d in meta["released"].items()]}
    return None


def ask_from_files(directory):
    """``ask`` for --from-file: the answer saved under the name a request would give it; no request is made."""
    def ask(code, periods):
        path = os.path.join(directory, raw_name(code, periods))
        if not os.path.exists(path):
            raise Failed(f"no answer on disk for {code}, {periods[0]} to {periods[-1]}")
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return ask


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1].strip())
    ap.add_argument("--by-hand", action="store_true", help="a reading by hand: the only way to make a request")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and ask for nothing")
    ap.add_argument("--from-file", metavar="DIR", help="read the answers saved in DIR instead of asking")
    ap.add_argument("--groups", default="energy", help="energy (the default), all, or the names of groups of the scope, separated by commas")
    ap.add_argument("--max-requests", type=int, default=MAX_REQUESTS, help=f"requests in the sitting, retries included (at most {MAX_REQUESTS})")
    ap.add_argument("--availability", default=None, help="a saved copy of the availability answer (default: raw/comtrade-monthly/availability_699.json, else the cache's meta)")
    ap.add_argument("--read-date", default=None, help="the date the answers were read (default today, UTC)")
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--cache", default=None)
    ap.add_argument("--meta", default=None)
    ap.add_argument("--raw", default=None)
    args = ap.parse_args(argv)
    if os.environ.get("GITHUB_ACTIONS"):
        print("refused: this script reads by hand, from the owner's cloud environment; a job on GitHub has no key and never runs it")
        return 2
    live = not (args.dry_run or args.from_file)
    if live and not args.by_hand:
        print("refused: a reading asks UN Comtrade for data and is done by hand: run it again with --by-hand")
        return 2
    if not 1 <= args.max_requests <= MAX_REQUESTS:
        print(f"refused: a sitting makes at most {MAX_REQUESTS} requests")
        return 2
    root = args.root
    csv_path = args.cache or os.path.join(root, "pipeline", "cache", "monthly_comtrade.csv.gz")
    meta_path = args.meta or os.path.join(root, "pipeline", "cache", "monthly_comtrade_meta.json")
    raw_dir = args.raw or os.path.join(root, "raw", "comtrade-monthly")
    cache = read_cache(csv_path, meta_path)
    scope = MC.comtrade_scope(root)
    try:
        groups = groups_of(args.groups, scope)
    except ValueError as e:
        print("refused: " + str(e))
        return 2
    avail = load_availability(args.availability or os.path.join(raw_dir, "availability_699.json"), cache.meta)
    if avail is None:
        print("refused: no availability list: save the answer of getDa for reporter 699 as raw/comtrade-monthly/availability_699.json (or give --availability)")
        return 2
    periods, released = availability_periods(avail)
    if not periods:
        print("refused: the availability list has no period from " + WINDOW_FROM)
        return 2
    if args.dry_run:
        print("\n".join(plan_text(groups, periods, scope)))
        return 0
    sitting = Sitting(cap=args.max_requests)
    ask = ask_from_files(args.from_file) if args.from_file else sitting.get
    write = lambda c: write_cache(c, csv_path, meta_path)  # noqa: E731
    try:
        out = run(cache, groups, periods, released, ask, root=root, raw_dir=None if args.from_file else raw_dir, read_date=args.read_date,
                  left=(lambda: 10 ** 9) if args.from_file else sitting.left, write=write)
    except Stop as e:
        out = {"read": [], "refused": {}, "not_begun": list(groups), "stopped": str(e), "state": {}}
    request_table(sitting)
    print("read: " + (", ".join(out["read"]) or "no group"))
    for g, why in out["refused"].items():
        print(f"not read: {g}: {why}")
    if out["not_begun"]:
        print("not begun: " + ", ".join(out["not_begun"]))
    if out["stopped"]:
        print("stopped: " + out["stopped"])
    return 0 if not out["refused"] and not out["stopped"] else 1


if __name__ == "__main__":
    sys.exit(main())
