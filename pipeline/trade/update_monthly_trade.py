"""
The monthly customs step of the annual job (.github/workflows/update-annual.yml, "Read the monthly customs statistics"): it reads the
monthly imports of the European Union and of its member states from Eurostat's Comext again and the monthly exports of the United States from
the files of the US Census Bureau (its exports and its imports), checks them, writes the two caches and rebuilds the files of the lanes. It exits 0 whatever happens: a
failure is recorded in data/_status/updates.json and the last good files stay.

    python pipeline/trade/update_monthly_trade.py                  # the step of the job
    python pipeline/trade/update_monthly_trade.py --dry-run        # the plan (requests, pause, earliest end); asks for nothing, writes nothing
    python pipeline/trade/update_monthly_trade.py --from-file DIR  # answers on disk, DIR/<code>.json: no request, no status recorded

In this order
  1. ``customs-comext`` begins. The plan is one request for each code of the groups in scope (fetch_comext.plan: the reporters are read from
     the lane files), after the robots file. Each request goes through fetch_comext.run_live: at least 3 seconds apart, 2 attempts, the
     helper's client name; the host is stopped for the run by an answer of 403 or 429, by a robots file that disallows the path, or by three
     codes in a row that were not accepted. The step stops asking after READ_MINUTES; the codes not asked keep their rows.
  2. The five checks of fetch_comext (shape, empty, behind, fewer series, unit trap) and the check of the base year run on each answer. A
     code that fails one keeps its previous rows in the cache; the others are replaced. The cache is written (its two files, each through a
     temporary file) only when what it holds changed.
  3. ``customs-comext`` is recorded, after the build (step 4): a success (records, the latest month, the number of codes) when every code was
     accepted; otherwise a failure whose short message names the first code refused and its check, how many of the planned codes were read, how
     many more were refused and how many were not asked. The codes that were accepted stay in the cache either way, and the failure is recorded
     with the records and the latest month of the cache that is in the tree.
  3b. ``customs-census`` begins and ends in the same way (fetch_census_monthly.run_live): the robots file, the listing page once, then for the
     exports and for the imports a HEAD of each file of the window and of the file of December of each base year, at least 3 seconds apart; then
     at most MAX_DOWNLOADS files of each flow, one at a time, the files the cache lacks first and then those the Bureau posted again (newest month
     first), the ZIP deleted after it was read.
     The files not read again are `stale` in the meta and the next run reads them. It shares the time of the step: nothing more is asked
     once READ_MINUTES have passed since the step began. A file that fails a check keeps the rows it had; the host is stopped for the run
     by an answer of 403 or 429, by a robots file that disallows the path, or by three files in a row that were refused. A 404 for a file that the
     host has is not one of the three: the file is asked for once more at the end of the pass over the flow (at most MAX_SECOND_REQUESTS files a pass),
     and one that still fails keeps the rows it had and is recorded. The failure, or the state of the success, says how many files were asked for twice.
  4. ``build-customs-monthly`` begins. The builder runs only when a cache changed or when its last run failed: the files of
     data/freight/lanes-monthly and pipeline/cache/monthly_trade_checks.json are copied aside (in memory), then build_lanes_monthly.py runs, then
     web/scripts/validate-freight.mjs, then web/scripts/guard-data.mjs on data/freight/lanes-monthly, the before-and-after guard of the finish action
     on the files of this step alone, with the same DATA_GUARD (the workflow gives the step and the finish step the same setting, so that "accept
     large moves" reaches both). When any of them fails (or passes its time), the copies are put back one file at a time, each through a temporary
     file and os.replace, the index last, and so are the four cache files (the rows and the meta of each of the two caches), each to the bytes it
     had before the step wrote it: the tree after a failed build is, byte for byte, the tree before the step, the status files apart, and the
     rebuild check of the repository passes on it. The builder writes each of its files the same way (build_lanes_monthly.write: a temporary file
     whose name does not end in .json, then os.replace, the index after the files it names, a temporary file of an earlier run removed), so that a
     stop at any point leaves every .json file whole. The same happens when the step is stopped by a signal: main turns the first SIGTERM or SIGINT
     into KeyboardInterrupt, which build() answers by putting the monthly files back and run() by putting the four cache files back (and the monthly
     files again, which finishes a put-back that a stop interrupted); a later signal does nothing, so that it cannot cut a put-back short; a stop
     while the files are being copied aside leaves the tree as it is, since nothing was changed yet.
     After a failed build the statuses say what the tree holds: ``customs-comext`` and ``customs-census``, whose reading was
     set aside, are recorded as sources that answered (no failure of their own, so no issue "failing" opens on their account), with the end of the
     data of the cache that is in the tree and ``set_aside`` (the date of the reading) in their state; a reading that had already got only a part
     stays one failure, with the records and the latest month of that cache; the failure of ``build-customs-monthly``
     names the first error of the command that refused (the validator and the guard list their findings first, and print a warning only after
     them) and says that the new reading is set aside, and opens its issue at once. The next run reads again and builds again. The records of the two
     readings are made after the build, so that they never say more than the tree holds. A group that a later reading puts outside the band of
     the comparison with the yearly flows is not a failure: the builder gives it the general statement (monthly_codes.general_reason), and the
     note of the success of ``build-customs-monthly`` (and ``state.unnamed``) names the groups that carry it. A Census cache that holds an export file read
     before domestic exports were told apart (its meta has no ``domestic``) gives no series of the United States' exports (the builder says so in the
     comparison file); the note then names the files, and ``state.not_domestic`` lists them. The step therefore never leaves a file that the data
     checks of the finish action would refuse, and never a cache that the monthly files were not built from: a refusal there discards every path
     the job owns (the update of the other sources of the run with it), and this step validates its own output, and runs the guard on it, first to keep
     that from happening. A SIGKILL cannot be caught: what it can leave is a put-back or a write that was cut off. Every file is then whole, but the
     monthly folder can hold groups of the new reading and groups of the old one beside the new caches, and a temporary file of the builder; the data
     checks of the finish action accept that (and the finish action commits the folder), the rebuild check of the repository does not, until the next
     monthly run builds again (the failure recorded for ``build-customs-monthly`` makes it build) and removes the temporary file. The finish action
     records the sources the step began and did not end (``customs-comext``, ``customs-census`` and ``build-customs-monthly``) as failed ("interrupted").

The step is stopped by its own limit of the workflow (STEP_MINUTES) if it hangs; the sources it began and did not record are then recorded as
failed by the finish action ("interrupted"). Nothing is written to data/_status by --dry-run or --from-file. No file of raw/ is read or written.
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from common import status  # noqa: E402
import fetch_census_monthly as FM  # noqa: E402
import fetch_comext as FC  # noqa: E402
import monthly_codes as MC  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SOURCE = "customs-comext"
CENSUS = "customs-census"
BUILD = "build-customs-monthly"
READ_MINUTES = 30      # Atlas assumption: the step stops asking after this long (the workflow's limit for the step, STEP_MINUTES, leaves the rest to the build)
STEP_MINUTES = 40      # the limit of the step in update-annual.yml (a test reads the two together)
COMMAND_SECONDS = 300  # the builder, and the validator, are each stopped after this long
MESSAGE_CODES = 1      # codes named in the message of a failure (the others are counted)


class Paths:
    """The files of the step, under one root (the repository; a temporary tree in the tests)."""

    def __init__(self, root=ROOT):
        self.root = root
        self.csv = os.path.join(root, "pipeline", "cache", "monthly_comext.csv.gz")
        self.meta = os.path.join(root, "pipeline", "cache", "monthly_comext_meta.json")
        self.census_csv = os.path.join(root, "pipeline", "cache", "monthly_census.csv.gz")
        self.census_meta = os.path.join(root, "pipeline", "cache", "monthly_census_meta.json")
        self.checks = os.path.join(root, "pipeline", "cache", "monthly_trade_checks.json")
        self.lanes = os.path.join(root, "data", "freight", "lanes")
        self.out = os.path.join(root, "data", "freight", "lanes-monthly")
        self.data = os.path.join(root, "data")
        self.builder = os.path.join(root, "pipeline", "freight", "build_lanes_monthly.py")
        self.validator = os.path.join(root, "web", "scripts", "validate-freight.mjs")
        self.guard = os.path.join(root, "web", "scripts", "guard-data.mjs")


# ------------------------------------------------------------------------------------------------------------------ the plan
def make_plan(paths, groups=None):
    """([request], {group: lane file}) for the groups in scope (or for ``groups``, in a test): one request for each code, the reporters read
    from the lane files."""
    groups = list(groups or MC.GROUPS[FC.SOURCE])
    lane_files = FC.load_lane_files(groups, paths.lanes)
    return FC.plan(groups, lane_files), lane_files


def plan_text(requests, read_minutes=READ_MINUTES):
    """The lines --dry-run prints. The count is the plan's, never a typed number."""
    n = len(requests)
    least = n * FC.MIN_INTERVAL
    return [
        f"{SOURCE}: {n} requests after the robots file, one at a time, at least {FC.MIN_INTERVAL:g} s apart, {FC.ATTEMPTS} attempts each",
        f"  the earliest end is {least:.0f} s ({least / 60:.1f} min) after the start; the answers take longer, and the step stops asking after "
        f"{read_minutes} min (its limit in the workflow is {STEP_MINUTES} min)",
        f"  at most {MC.MAX_RETRIES} more requests when a code answers with no value in the base year and is asked again as its heading",
        "  " + ", ".join(f"{r['code']} ({r['group']})" for r in requests),
        "  nothing is asked and nothing is written",
    ]


def census_plan_text(paths):
    """The lines --dry-run prints for the files of the Census Bureau: the plan of a run in which the listing names no month after the cache's latest
    (a month posted since adds one HEAD). The counts are the plan's, never typed."""
    groups, bases = FM.groups_and_bases(paths.root)
    igroups, ibases = FM.groups_and_bases(paths.root, "M")
    cache = FM.read_cache(paths.census_csv, paths.census_meta)
    latest = max(cache.months(), default=None)
    ilatest = max(cache.months("M"), default=latest)
    lines = FM.plan_text(latest, None, FM.MAX_DOWNLOADS, bases, ibases, imports_latest=ilatest)
    head = [f"{CENSUS}: {len(groups)} groups of exports (base year {', '.join(map(str, bases))}) and {len(igroups)} of imports (base year {', '.join(map(str, ibases))})"]
    if latest:
        n = FM.plan_request_count(latest, bases, ibases, imports_latest=ilatest)
        head.append(f"  {n} requests in all at most, the robots file and the listing once; its downloads are at most {2 * FM.MAX_DOWNLOADS} files of the cache's size, "
                    f"under the shared limit of {READ_MINUTES} min of the step ({STEP_MINUTES} min in the workflow)")
    return head + ["  " + l for l in lines]


# ------------------------------------------------------------------------------------------------------------------ the reading
def accepted(outcome, outcomes):
    """Whether a code ended up in the cache: read, empty (held with no row), or refused and then read as its heading."""
    if outcome["status"] in ("read", "empty"):
        return True
    return any(o.get("retry_of") == outcome["code"] and o["status"] in ("read", "empty") for o in outcomes)


def not_accepted(outcomes):
    """The outcomes of the codes that were asked and not accepted (a heading asked after a code is counted with that code)."""
    return [o for o in outcomes if not o.get("retry_of") and not accepted(o, outcomes)]


def not_asked(requests, outcomes):
    """The planned requests whose code was never asked (the host or the time ended the run before it)."""
    done = {o["code"] for o in outcomes} | {o.get("retry_of") for o in outcomes}
    return [r for r in requests if r["code"] not in done]


def short(text, n):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n - 1] + "…"


def failure_message(refused, unasked, stopped, planned=None):
    """One short sentence for the status file: why the host or the clock stopped the run, the first code refused with its check, and how many
    codes were refused or not asked besides. ``planned`` (the number of codes of the plan) adds how many of them were read, after the first part,
    where the cut of the status file cannot reach it."""
    parts = []
    if stopped is not None:
        parts.append(short(stopped, 80))
    for o in refused[:MESSAGE_CODES]:
        parts.append(f"{o['code']} {o['check'] or o['status']}: {short(o['why'], 70)}")
    if len(refused) > MESSAGE_CODES:
        parts.append(f"{len(refused) - MESSAGE_CODES} more refused")
    if unasked:
        parts.append(f"{len(unasked)} codes not asked, from {unasked[0]['code']}")
    if planned is not None and parts:
        parts.insert(1, f"{planned - len(refused) - len(unasked)} of {planned} codes read")
    return "; ".join(parts) or "no code was read"


def meta_bytes(cache):
    return (json.dumps(cache.meta, indent=1, sort_keys=True) + "\n").encode("utf-8")


def slurp(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def write_if_changed(cache, paths):
    """Write the cache when the bytes of either file would change; True when it was written."""
    if FC.cache_bytes(cache) == slurp(paths.csv) and meta_bytes(cache) == slurp(paths.meta):
        return False
    FC.write_cache(cache, paths.csv, paths.meta)
    return True


def latest_month(cache):
    months = [m for m in cache.meta["to"].values() if m]
    return max(months) if months else None


def write_census_if_changed(cache, paths):
    """Write the cache of the Census files when the bytes of either file would change; True when it was written."""
    data, meta = FM.cache_bytes(cache)
    if data == slurp(paths.census_csv) and meta == slurp(paths.census_meta):
        return False
    FM.write_cache(cache, paths.census_csv, paths.census_meta)
    return True


def cache_files(paths):
    """The four files of the two caches, in the order they are written (the rows, then the meta, of Eurostat and then of the Census Bureau)."""
    return (paths.csv, paths.meta, paths.census_csv, paths.census_meta)


def snapshot(paths):
    """{path: bytes of the file, or None when there is none} of the four cache files, taken before the step writes any."""
    return {p: slurp(p) for p in cache_files(paths)}


def put_back(paths, kept):
    """Give the four cache files the bytes of ``kept``, each through a temporary file and os.replace, the meta before the rows (a step stopped half
    way then leaves the shape a stopped write leaves: rows newer than their meta). A file that already has them is not touched. Returns the paths
    that were written."""
    written = []
    for path in (paths.meta, paths.csv, paths.census_meta, paths.census_csv):
        data = kept.get(path)
        if slurp(path) == data:
            continue
        if data is None:
            os.remove(path)
        else:
            tmp = path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, path)
        written.append(path)
    return written


def snapshot_monthly(paths):
    """(files, checks) before the builder runs: {name: bytes} of every file of the folder of the monthly files (None when there is no folder; a
    temporary file of a run that was killed is not one of them) and the bytes of the comparison file (None when there is none). Held in memory and
    complete or not returned: a stop while it is taken has changed nothing yet, so there is nothing to put back."""
    files = None
    if os.path.isdir(paths.out):
        files = {}
        for name in sorted(os.listdir(paths.out)):
            if name.endswith(".tmp") or not os.path.isfile(os.path.join(paths.out, name)):
                continue
            with open(os.path.join(paths.out, name), "rb") as f:
                files[name] = f.read()
    return files, slurp(paths.checks)


def replace_whole(path, data):
    """Give ``path`` the bytes ``data`` through a temporary file of the same folder and os.replace: the file is the earlier one or the new one."""
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def put_back_monthly(paths, kept):
    """Give the folder of the monthly files and the comparison file the bytes of ``kept`` (snapshot_monthly), one file at a time, each through a
    temporary file and os.replace (the index last), and then remove what ``kept`` does not hold (a file the builder added, a temporary file). A stop
    at any point leaves every file whole and the folder never empty; a file that already has its bytes is not touched, so that a second call finishes
    what a stopped one began."""
    files, checks = kept
    if files is None:
        if os.path.isdir(paths.out):
            for name in os.listdir(paths.out):
                os.remove(os.path.join(paths.out, name))
            os.rmdir(paths.out)
    else:
        os.makedirs(paths.out, exist_ok=True)
        for name in sorted(files, key=lambda n: n == "index.json"):
            if slurp(os.path.join(paths.out, name)) != files[name]:
                replace_whole(os.path.join(paths.out, name), files[name])
        for name in os.listdir(paths.out):
            if name not in files:
                os.remove(os.path.join(paths.out, name))
    if slurp(paths.checks) != checks:
        if checks is None:
            os.remove(paths.checks)
        else:
            replace_whole(paths.checks, checks)
    if os.path.exists(paths.checks + ".tmp"):
        os.remove(paths.checks + ".tmp")


def census_to(cache):
    """The latest month of the Census source: the one both flows have reached (a flow that lags holds the source back)."""
    return min((max(cache.months(f)) for f in ("X", "M") if cache.months(f)), default=None)


def comext_facts(paths):
    """(records, latest month) of the Eurostat cache in the tree, or (None, None) when it holds none."""
    cache = FC.read_cache(paths.csv, paths.meta)
    return (sum(len(v) for v in cache.rows.values()), latest_month(cache)) if cache.meta else (None, None)


def census_facts(paths):
    """(records, latest month) of the Census cache in the tree."""
    cache = FM.read_cache(paths.census_csv, paths.census_meta)
    return len(cache.rows) + len(cache.imports) + len(cache.vol), census_to(cache)


def twice_text(twice):
    """"5 files asked for twice" (a 404 for a file that the host has: fetch_census_monthly.py)."""
    return f"{twice} file{'' if twice == 1 else 's'} asked for twice"


def census_failure_message(refused, stopped, twice=0):
    """One short sentence for the status file: why the host or the clock stopped the run, the first files refused with their reasons, and how many
    files were asked for ``twice``."""
    parts = []
    if stopped is not None:
        parts.append(short(stopped, 80))
    for o in refused[:MESSAGE_CODES]:
        parts.append(f"{o['month']} {o['status']}: {short(o.get('why', ''), 70)}")
    if len(refused) > MESSAGE_CODES:
        parts.append(f"{len(refused) - MESSAGE_CODES} more")
    if twice:
        parts.append(twice_text(twice))
    return "; ".join(parts) or "no file was read"


def run_census(paths, st, *, record=True, read=None, clock=time.monotonic, stop_at=None, census=None, defer=None, partial=None):
    """The reading of the US Census Bureau's files. ``census`` carries the downloader of a test (get_text, head, download, workdir, free). ``defer``
    (a list): the record of a success is appended to it as a function, to be called after the build, instead of being made here. ``partial`` (a
    list): the failure of a reading that got only a part is appended to it (record_partial), to be recorded after the build, instead of being made
    here. Returns {"outcomes", "refused", "stopped", "changed", "message", "requests", "twice", "stale"}; never raises."""
    res = {"outcomes": [], "refused": [], "stopped": None, "changed": False, "message": None, "requests": [], "twice": 0, "stale": [], "error": None}
    st.begin(CENSUS)
    try:
        groups, bases = FM.groups_and_bases(paths.root)
        igroups, ibases = FM.groups_and_bases(paths.root, "M")
        cache = FM.read_cache(paths.census_csv, paths.census_meta)
        vplan = MC.census_volume_plan(paths.root)
        cache.prune(set(groups), volume=set(vplan))
        cache.prune(set(igroups), "M")
        FM.stamp(cache, groups=groups)
        FM.stamp(cache, groups=igroups, flow="M")
        try:
            out = FM.run_live(cache, limit=FM.MAX_DOWNLOADS, read=read, bases=bases, groups=set(groups), clock=clock, stop_at=stop_at,
                              flows=("X", "M"), imports={"bases": ibases, "groups": set(igroups)}, volume=vplan or None, reread_volume=False, **(census or {}))
            res["outcomes"], res["requests"] = out["outcomes"], out["requests"]
        except FM.HostStopped as e:
            res["stopped"], res["outcomes"], res["requests"] = str(e), e.outcomes, getattr(e, "requests", [])
        res["refused"] = [o for o in res["outcomes"] if o["status"] in ("refused", "head failed")]
        res["twice"] = FM.asked_twice(res["requests"])
        res["stale"] = list(cache.meta.get("stale", []))
        res["changed"] = write_census_if_changed(cache, paths)
        FM.report({"outcomes": res["outcomes"]})
        if res["stopped"]:
            print(f"{CENSUS}: stopped: {res['stopped']}")
        if res["refused"] or res["stopped"]:
            res["message"] = census_failure_message(res["refused"], res["stopped"], res["twice"])
            print(f"{CENSUS}: {res['message']}")
            if partial is None:
                record_partial(st, paths, [(CENSUS, res["message"], census_facts)])
            else:
                partial.append((CENSUS, res["message"], census_facts))
        else:
            to = census_to(cache)
            n = sum(1 for o in res["outcomes"] if o["status"] == "read")
            flow_rows, volume_rows = len(cache.rows) + len(cache.imports), len(cache.vol)
            records = flow_rows + volume_rows  # the figure the status entry holds and the line prints: one count, in two places
            success = dict(records=records, data_to=to, note=("updated" if res["changed"] else "unchanged") + (f"; {twice_text(res['twice'])}" if res["twice"] else ""),
                           state={"files": len(cache.meta["files"]), "read": n, "stale": len(res["stale"]), "requests": len(res["requests"]),
                                  "asked_twice": res["twice"], "read_on": read or FM.today_utc(), **cleared(CENSUS)})
            if defer is None:
                st.record_success(CENSUS, **success)
            else:
                defer.append((CENSUS, res["changed"], lambda: st.record_success(CENSUS, **success)))
            print(f"{CENSUS}: {n} files read, {records} records ({flow_rows} export and import rows, {volume_rows} volume rows), latest month {to}, " + ("cache written" if res["changed"] else "cache unchanged")
                  + (f", {len(res['stale'])} files posted again and not read again yet" if res["stale"] else "") + (f", {twice_text(res['twice'])}" if res["twice"] else ""))
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        res["error"] = f"{e.__class__.__name__}: {e}"
        res["message"] = short(res["error"], 190)
        st.record_failure(CENSUS, res["message"])
    return res


# ------------------------------------------------------------------------------------------------------------------ the build
def commands(paths):
    """[(label, argv)]: the builder, the validator of the files it wrote, then the before-and-after guard of the finish action on the folder of those
    files alone (the files of the other steps of the job are not held against this one)."""
    node = shutil.which("node") or "node"
    return [("build_lanes_monthly.py", [sys.executable, paths.builder, "--root", paths.root]),
            ("validate-freight.mjs", [node, paths.validator, paths.data]),
            ("guard-data.mjs", [node, paths.guard, os.path.relpath(paths.out, paths.root)])]


def unnamed_groups(paths):
    """The groups of the comparison file just built that lie outside the band, or have no ratio, and carry the general statement (no row in
    monthly_codes.EXCEPTIONS), each as a text ("lng (eurostat, below)"); [] when there is none or the file cannot be read."""
    try:
        with open(paths.checks, encoding="utf-8") as f:
            return [MC.unnamed_text([x]) for x in MC.unnamed_groups(json.load(f))]
    except (OSError, ValueError):
        return []


def not_domestic_files(paths):
    """The export files of the Census cache that were read before the domestic exports were told apart, as the comparison file just built names them
    (``census.not_domestic``): the United States' exports are not built from a cache that holds one. [] when there is none or the file cannot be read."""
    try:
        with open(paths.checks, encoding="utf-8") as f:
            return list((json.load(f).get("census") or {}).get("not_domestic") or [])
    except (OSError, ValueError):
        return []


def build(paths, cmds=None, timeout=COMMAND_SECONDS):
    """Rebuild the monthly files from the cache and validate them, then judge them with the guard. (True, "") on success. On any other exit the files
    and the comparison file of before are put back (put_back_monthly): (False, why) comes back for a failure, and an exit that is not an error of the
    step (a signal, which main turns into KeyboardInterrupt) goes on to run() once the files are back. A stop while the files are being copied aside
    leaves the tree as it is: nothing was changed yet."""
    kept = snapshot_monthly(paths)
    try:
        for label, argv in cmds or commands(paths):
            try:
                r = subprocess.run(argv, cwd=paths.root, capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                raise RuntimeError(f"{label} timed out after {timeout} s")
            except OSError as e:
                raise RuntimeError(f"{label} could not run: {e.__class__.__name__}")
            if r.returncode != 0:
                lines = r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["?"]
                # a script in node lists its findings first and counts them last; a Python script ends with the line of its error
                raise RuntimeError(f"{label} exit {r.returncode}: {lines[0] if label.endswith('.mjs') else lines[-1]}")
            print(f"  {label}: " + ((r.stdout.strip().splitlines() or ["ok"])[-1]))
    except BaseException as e:  # noqa: BLE001
        if isinstance(e, Exception) and not isinstance(e, RuntimeError):
            traceback.print_exc()
        put_back_monthly(paths, kept)
        if not isinstance(e, Exception):
            raise
        return False, short(str(e) or e.__class__.__name__, 180)
    return True, ""


# ------------------------------------------------------------------------------------------------------------------ the step
class Status:
    """The calls of the status module, which do nothing when nothing is to be recorded and never raise."""

    def __init__(self, on):
        self.on = on

    def __getattr__(self, name):
        fn = getattr(status, name)

        def call(*a, **kw):
            if not self.on:
                return None
            try:
                return fn(*a, **kw)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
                return None
        return call


def pending(name):
    return int(status.get(name).get("consecutive_failures") or 0) > 0


def cleared(source):
    """The state that takes the mark of a set-aside reading off a source whose entry carries it (nothing for the others)."""
    return {"set_aside": None} if (status.get(source).get("state") or {}).get("set_aside") else {}


def run(paths=None, **kw):
    """The step; ``kw`` are the arguments of ``_run``. A signal that ends the step (the limit of the workflow) or any exit that is not an error
    of the step puts the monthly files, the comparison file and the four cache files back to what they were before the step touched them, so that the
    tree is never left with a cache that the monthly files were not built from, nor monthly files that were built from a cache that is gone. The
    monthly files go back first: build() has done it already for a stop in the build, and this call finishes what a stop in that put-back began and
    covers a stop after the build."""
    paths = paths or Paths()
    kept = snapshot(paths)
    kept_monthly = snapshot_monthly(paths)
    try:
        return _run(paths, kept, **kw)
    except BaseException:
        for put in (lambda: put_back_monthly(paths, kept_monthly), lambda: put_back(paths, kept)):
            try:
                put()
            except OSError:
                traceback.print_exc()
        raise


def settle(deferred):
    """Make the records of the readings that were not made yet (each once)."""
    while deferred:
        deferred.pop(0)[2]()


def record_partial(st, paths, partial):
    """Make the failure records of the readings that got only a part (each once): ``partial`` holds (source, message, facts). Called after the
    build, so that the records and the end of the data are those of the cache that is in the tree: the codes and files that were accepted, or,
    after a build that failed, what was there before. The source stays failed: these records are not among those that set_aside turns into
    successes."""
    while partial:
        source, message, facts = partial.pop(0)
        previous = dict(status.get(source))
        try:
            records, to = facts(paths)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            records, to = None, None
        previous.update({k: v for k, v in (("records", records), ("data_to", to)) if v is not None})
        st.record_failure(source, message, previous=previous)


SET_ASIDE = "reading set aside: the monthly files could not be built from it"


def set_aside(paths, st, deferred, kept, res):
    """The build failed: the four cache files go back to the bytes they had before the step wrote them, and each source whose cache the step had
    changed is recorded as one that answered, with the end of the data that the tree holds (the earlier month) and the mark ``set_aside`` in its state.
    No failure is recorded for the source, so that no issue "failing" opens on its account. The record of such a source is taken off ``deferred``.
    Returns the sources set aside."""
    changed = {source for source, was, _ in deferred if was}
    deferred[:] = [d for d in deferred if d[0] not in changed]
    res["put_back"] = put_back(paths, kept)
    res["changed"] = False
    if res["census"]:
        res["census"]["changed"] = False
    for source, facts in ((SOURCE, comext_facts), (CENSUS, census_facts)):
        if source not in changed:
            continue
        try:
            records, to = facts(paths)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            records, to = None, None
        st.record_success(source, records=records, data_to=to, note=SET_ASIDE, state={"set_aside": res["read"]})
    return changed


def _run(paths, kept, *, groups=None, answers_dir=None, get_text=None, get_json=None, read=None, record=True, clock=time.monotonic,
         read_seconds=READ_MINUTES * 60, cmds=None, timeout=COMMAND_SECONDS, census=None, with_census=False):
    """The step. Returns a dict (what the tests read): ``outcomes``, ``refused``, ``unasked``, ``stopped``, ``changed`` (the cache was
    written and is still in the tree: False after a build that failed put it back), ``set_aside`` (the sources whose reading a failed build put
    back), ``built`` (True, False, or None when the builder did not run), ``errors``, ``census`` (what run_census returned, or None). The
    Census files are read only when ``with_census`` is true (the command line says so): a caller that does not ask makes no request to the
    Bureau's host. ``kept`` is the snapshot of the four cache files taken before anything was written. Never raises."""
    st = Status(record)
    res = {"requests": 0, "outcomes": [], "refused": [], "unasked": [], "stopped": None, "changed": False, "built": None, "error": None,
           "message": None, "build_message": None, "census": None, "set_aside": [], "put_back": [], "read": read or FC.today_utc()}
    # the records of the two readings are made after the build, so that what they say is what the tree holds when the step ends: the successes,
    # and apart from them the failures of a reading that got only a part, which a failed build never turns into a success
    deferred, partial = [], []
    begun = clock()
    st.begin(SOURCE)
    try:
        requests, lane_files = make_plan(paths, groups)
        res["requests"] = len(requests)
        cache = FC.read_cache(paths.csv, paths.meta)
        bases = FC.base_years(lane_files)
        outcomes, stopped = [], None
        asked = requests
        if answers_dir:
            asked = [r for r in requests if os.path.exists(os.path.join(answers_dir, f"{r['code']}.json"))]
        try:
            if answers_dir:
                outcomes = FC.run_files(asked, cache, answers_dir, read=read, bases=bases)
            else:
                outcomes = FC.run_live(requests, cache, get_text=get_text, get_json=get_json, read=read, bases=bases,
                                       stop_at=clock() + read_seconds, clock=clock)
        except FC.HostStopped as e:
            stopped, outcomes = str(e), e.outcomes
        res["outcomes"], res["stopped"] = outcomes, stopped
        res["refused"] = not_accepted(outcomes)
        res["unasked"] = not_asked(requests, outcomes)
        res["changed"] = any(o["status"] in ("read", "empty") for o in outcomes) and write_if_changed(cache, paths)
        FC.report(outcomes)
        if stopped:
            print(f"{SOURCE}: stopped: {stopped}")
        if res["refused"] or res["unasked"]:
            res["message"] = failure_message(res["refused"], res["unasked"], stopped, planned=len(requests))
            print(f"{SOURCE}: {res['message']}")
            partial.append((SOURCE, res["message"], comext_facts))
        else:
            rows = sum(len(v) for v in cache.rows.values())
            to = latest_month(cache)
            success = dict(records=rows, data_to=to, note="updated" if res["changed"] else "unchanged",
                           state={"codes": len(cache.meta["to"]), "requests": len(requests), "read": read or FC.today_utc(), **cleared(SOURCE)})
            deferred.append((SOURCE, res["changed"], lambda: st.record_success(SOURCE, **success)))
            print(f"{SOURCE}: {len(outcomes)} codes read, {rows} rows, latest month {to}, " + ("cache written" if res["changed"] else "cache unchanged"))
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        res["error"] = f"{e.__class__.__name__}: {e}"
        res["message"] = short(res["error"], 190)
        st.record_failure(SOURCE, res["message"])

    if with_census and not answers_dir:
        res["census"] = run_census(paths, st, record=record, read=read, clock=clock, stop_at=begun + read_seconds, census=census, defer=deferred, partial=partial)
    changed = res["changed"] or bool(res["census"] and res["census"]["changed"])
    st.begin(BUILD)
    try:
        if changed or (record and pending(BUILD)):
            ok, why = build(paths, cmds, timeout)
            res["built"] = ok
            if not ok:
                res["build_message"] = why
                res["set_aside"] = sorted(set_aside(paths, st, deferred, kept, res))
            settle(deferred)
            if ok:
                names = unnamed_groups(paths)
                files = not_domestic_files(paths)
                note = ("rebuilt" + (f"; outside the band with the general statement: {', '.join(names)}" if names else "")
                        + (f"; the United States' exports are not built: {len(files)} export file{'' if len(files) == 1 else 's'} of the cache "
                           f"read before domestic exports were told apart ({', '.join(files[:3])}{', ...' if len(files) > 3 else ''})" if files else ""))
                st.record_success(BUILD, note=note, state={"unnamed": names, "not_domestic": files})
                print(f"{BUILD}: {note}")
            else:
                print(f"{BUILD}: FAILED, the previous files and caches are put back: {why}")
                st.record_failure(BUILD, why + ("; the new reading is set aside" if res["put_back"] else ""))
        else:
            settle(deferred)
            st.end(BUILD)
            print(f"{BUILD}: no cache changed and the last build did not fail: not run")
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        res["built"] = False
        res["build_message"] = short(f"{e.__class__.__name__}: {e}", 190)
        try:
            res["set_aside"] = sorted(set_aside(paths, st, deferred, kept, res))
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        settle(deferred)
        st.record_failure(BUILD, res["build_message"] + ("; the new reading is set aside" if res["put_back"] else ""))
    record_partial(st, paths, partial)
    return res


signalled = False   # a signal has already ended the step: the put-backs that follow must not be cut short by the next one


def stop_on_signal(signum, frame):
    """The handler of SIGTERM and SIGINT (the signals with which a runner stops a step that passes its limit): the first one ends the step with an
    exception, so that build() and run() put the monthly files and the four cache files back before the process goes. A later one does nothing: the
    step is ending, and a signal that arrived in the middle of a put-back would leave it half done. It cannot hide a stop that is needed: a builder, a
    validator or a guard that hangs is ended by COMMAND_SECONDS, a reading by READ_MINUTES, and a put-back waits on nothing (it is local files, one at
    a time, each whole). Atlas assumption: the runner stops a step with SIGINT, then SIGTERM a few seconds later, then kills it; a SIGKILL cannot be
    caught, and the files it can leave are those of a put-back or of a write that was cut off (docs/UPDATING.md)."""
    global signalled
    if signalled:
        return
    signalled = True
    raise KeyboardInterrupt(f"signal {signum}")


def main(argv=None, **run_kw):
    """The command line. ``run_kw`` (``paths``, ``groups``, ...) is for the tests. Returns 0 whatever happened: the failure is in the status file."""
    ap = argparse.ArgumentParser(description="The monthly customs step of the annual job")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, ask for nothing, write nothing")
    ap.add_argument("--from-file", metavar="DIR", help="answers on disk, DIR/<code>.json: no request, and no status recorded")
    args = ap.parse_args(argv)
    try:
        if args.dry_run:
            requests, _ = make_plan(run_kw.get("paths") or Paths(), run_kw.get("groups"))
            print("\n".join(plan_text(requests)))
            print("\n".join(census_plan_text(run_kw.get("paths") or Paths())))
            return 0
        run_kw.setdefault("with_census", True)
        global signalled
        signalled = False
        try:
            old = {n: signal.signal(n, stop_on_signal) for n in (signal.SIGTERM, signal.SIGINT)}
        except ValueError:  # not the main thread: the defaults stay
            old = {}
        try:
            run(answers_dir=args.from_file, record=not args.from_file, **run_kw)
        finally:
            for n, handler in old.items():
                signal.signal(n, handler)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit as e:
        sys.exit(e.code if isinstance(e.code, int) and e.code == 2 else 0)
