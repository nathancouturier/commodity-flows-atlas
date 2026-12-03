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
  3. ``customs-comext`` is recorded: a success (records, the latest month, the number of codes) when every code was accepted; otherwise a
     failure whose short message names the first code refused and its check, how many more were, and how many codes were not asked. The codes
     that were accepted stay in the cache either way.
  3b. ``customs-census`` begins and ends in the same way (fetch_census_monthly.run_live): the robots file, the listing page once, then for the
     exports and for the imports a HEAD of each file of the window and of the file of December of each base year, at least 3 seconds apart; then
     at most MAX_DOWNLOADS files of each flow, one at a time, the files the cache lacks first and then those the Bureau posted again (newest month
     first), the ZIP deleted after it was read.
     The files not read again are `stale` in the meta and the next run reads them. It shares the time of the step: nothing more is asked
     once READ_MINUTES have passed since the step began. A file that fails a check keeps the rows it had; the host is stopped for the run
     by an answer of 403 or 429, by a robots file that disallows the path, or by three files in a row that were refused.
  4. ``build-customs-monthly`` begins. The builder runs only when a cache changed or when its last run failed: the files of
     data/freight/lanes-monthly and pipeline/cache/monthly_trade_checks.json are copied aside, build_lanes_monthly.py runs, then
     web/scripts/validate-freight.mjs. When either fails the copies are put back and the failure is recorded. The step therefore never
     leaves a file that the data checks of the finish action would refuse: a refusal there discards every path the job owns (the update of
     the other sources of the run with it), and this step validates its own output first to keep that from happening.

The step is stopped by its own limit of the workflow (STEP_MINUTES) if it hangs; the sources it began and did not record are then recorded as
failed by the finish action ("interrupted"). Nothing is written to data/_status by --dry-run or --from-file. No file of raw/ is read or written.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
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


def failure_message(refused, unasked, stopped):
    """One short sentence for the status file: why the host or the clock stopped the run, the first code refused with its check, and how many
    codes were refused or not asked besides."""
    parts = []
    if stopped is not None:
        parts.append(short(stopped, 80))
    for o in refused[:MESSAGE_CODES]:
        parts.append(f"{o['code']} {o['check'] or o['status']}: {short(o['why'], 70)}")
    if len(refused) > MESSAGE_CODES:
        parts.append(f"{len(refused) - MESSAGE_CODES} more refused")
    if unasked:
        parts.append(f"{len(unasked)} codes not asked, from {unasked[0]['code']}")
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


def census_failure_message(refused, stopped):
    """One short sentence for the status file: why the host or the clock stopped the run, and the first files refused with their reasons."""
    parts = []
    if stopped is not None:
        parts.append(short(stopped, 80))
    for o in refused[:MESSAGE_CODES]:
        parts.append(f"{o['month']} {o['status']}: {short(o.get('why', ''), 70)}")
    if len(refused) > MESSAGE_CODES:
        parts.append(f"{len(refused) - MESSAGE_CODES} more")
    return "; ".join(parts) or "no file was read"


def run_census(paths, st, *, record=True, read=None, clock=time.monotonic, stop_at=None, census=None):
    """The reading of the US Census Bureau's files. ``census`` carries the downloader of a test (get_text, head, download, workdir, free).
    Returns {"outcomes", "refused", "stopped", "changed", "message", "requests", "stale"}; never raises."""
    res = {"outcomes": [], "refused": [], "stopped": None, "changed": False, "message": None, "requests": [], "stale": [], "error": None}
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
        res["stale"] = list(cache.meta.get("stale", []))
        res["changed"] = write_census_if_changed(cache, paths)
        FM.report({"outcomes": res["outcomes"]})
        if res["stopped"]:
            print(f"{CENSUS}: stopped: {res['stopped']}")
        if res["refused"] or res["stopped"]:
            res["message"] = census_failure_message(res["refused"], res["stopped"])
            print(f"{CENSUS}: {res['message']}")
            st.record_failure(CENSUS, res["message"])
        else:
            # the latest month of the source is the one both flows have reached: a flow that lags holds the source back
            to = min((max(cache.months(f)) for f in ("X", "M") if cache.months(f)), default=None)
            n = sum(1 for o in res["outcomes"] if o["status"] == "read")
            st.record_success(CENSUS, records=len(cache.rows) + len(cache.imports) + len(cache.vol), data_to=to, note="updated" if res["changed"] else "unchanged",
                              state={"files": len(cache.meta["files"]), "read": n, "stale": len(res["stale"]), "requests": len(res["requests"]),
                                     "read_on": read or FM.today_utc()})
            print(f"{CENSUS}: {n} files read, {len(cache.rows) + len(cache.imports)} rows, latest month {to}, " + ("cache written" if res["changed"] else "cache unchanged")
                  + (f", {len(res['stale'])} files posted again and not read again yet" if res["stale"] else ""))
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        res["error"] = f"{e.__class__.__name__}: {e}"
        res["message"] = short(res["error"], 190)
        st.record_failure(CENSUS, res["message"])
    return res


# ------------------------------------------------------------------------------------------------------------------ the build
def commands(paths):
    """[(label, argv)]: the builder, then the validator of the files it wrote."""
    node = shutil.which("node") or "node"
    return [("build_lanes_monthly.py", [sys.executable, paths.builder, "--root", paths.root]),
            ("validate-freight.mjs", [node, paths.validator, paths.data])]


def build(paths, cmds=None, timeout=COMMAND_SECONDS):
    """Rebuild the monthly files from the cache and validate them. (True, "") on success; on any failure the files and the comparison file of
    before are put back and (False, why) comes back."""
    backup = tempfile.mkdtemp(prefix="customs-monthly-")
    kept_out = os.path.join(backup, "lanes-monthly")
    kept_checks = os.path.join(backup, "monthly_trade_checks.json")
    had_out, had_checks = os.path.isdir(paths.out), os.path.exists(paths.checks)
    try:
        if had_out:
            shutil.copytree(paths.out, kept_out)
        if had_checks:
            shutil.copy2(paths.checks, kept_checks)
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
                    # the validator lists its findings first and counts them last; a Python script ends with the line of its error
                    raise RuntimeError(f"{label} exit {r.returncode}: {lines[0] if label.endswith('.mjs') else lines[-1]}")
                print(f"  {label}: " + ((r.stdout.strip().splitlines() or ["ok"])[-1]))
        except Exception as e:  # noqa: BLE001
            if not isinstance(e, RuntimeError):
                traceback.print_exc()
            if os.path.isdir(paths.out):
                shutil.rmtree(paths.out)
            if had_out:
                shutil.copytree(kept_out, paths.out)
            if had_checks:
                shutil.copy2(kept_checks, paths.checks)
            elif os.path.exists(paths.checks):
                os.remove(paths.checks)
            return False, short(str(e) or e.__class__.__name__, 180)
        return True, ""
    finally:
        shutil.rmtree(backup, ignore_errors=True)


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


def run(paths=None, *, groups=None, answers_dir=None, get_text=None, get_json=None, read=None, record=True, clock=time.monotonic,
        read_seconds=READ_MINUTES * 60, cmds=None, timeout=COMMAND_SECONDS, census=None, with_census=False):
    """The step. Returns a dict (what the tests read): ``outcomes``, ``refused``, ``unasked``, ``stopped``, ``changed`` (the cache was
    written), ``built`` (True, False, or None when the builder did not run), ``errors``, ``census`` (what run_census returned, or None). The
    Census files are read only when ``with_census`` is true (the command line says so): a caller that does not ask makes no request to the
    Bureau's host. Never raises."""
    paths = paths or Paths()
    st = Status(record)
    res = {"requests": 0, "outcomes": [], "refused": [], "unasked": [], "stopped": None, "changed": False, "built": None, "error": None,
           "message": None, "build_message": None, "census": None}
    begun = clock()
    st.begin(SOURCE)
    try:
        requests, lane_files = make_plan(paths, groups)
        res["requests"] = len(requests)
        cache = FC.read_cache(paths.csv, paths.meta)
        pairs = {g: FC.lane_pairs(d) for g, d in lane_files.items()}
        bases = FC.base_years(lane_files)
        outcomes, stopped = [], None
        asked = requests
        if answers_dir:
            asked = [r for r in requests if os.path.exists(os.path.join(answers_dir, f"{r['code']}.json"))]
        try:
            if answers_dir:
                outcomes = FC.run_files(asked, pairs, cache, answers_dir, read=read, bases=bases)
            else:
                outcomes = FC.run_live(requests, pairs, cache, get_text=get_text, get_json=get_json, read=read, bases=bases,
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
            res["message"] = failure_message(res["refused"], res["unasked"], stopped)
            print(f"{SOURCE}: {res['message']}")
            st.record_failure(SOURCE, res["message"])
        else:
            rows = sum(len(v) for v in cache.rows.values())
            to = latest_month(cache)
            st.record_success(SOURCE, records=rows, data_to=to, note="updated" if res["changed"] else "unchanged",
                              state={"codes": len(cache.meta["to"]), "requests": len(requests), "read": read or FC.today_utc()})
            print(f"{SOURCE}: {len(outcomes)} codes read, {rows} rows, latest month {to}, " + ("cache written" if res["changed"] else "cache unchanged"))
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        res["error"] = f"{e.__class__.__name__}: {e}"
        res["message"] = short(res["error"], 190)
        st.record_failure(SOURCE, res["message"])

    if with_census and not answers_dir:
        res["census"] = run_census(paths, st, record=record, read=read, clock=clock, stop_at=begun + read_seconds, census=census)
    changed = res["changed"] or bool(res["census"] and res["census"]["changed"])
    st.begin(BUILD)
    try:
        if changed or (record and pending(BUILD)):
            ok, why = build(paths, cmds, timeout)
            res["built"] = ok
            if ok:
                st.record_success(BUILD, note="rebuilt")
                print(f"{BUILD}: rebuilt")
            else:
                res["build_message"] = why
                print(f"{BUILD}: FAILED, the previous files are put back: {why}")
                st.record_failure(BUILD, why)
        else:
            st.end(BUILD)
            print(f"{BUILD}: no cache changed and the last build did not fail: not run")
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        res["built"] = False
        res["build_message"] = short(f"{e.__class__.__name__}: {e}", 190)
        st.record_failure(BUILD, res["build_message"])
    return res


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
        run(answers_dir=args.from_file, record=not args.from_file, **run_kw)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit as e:
        sys.exit(e.code if isinstance(e.code, int) and e.code == 2 else 0)
