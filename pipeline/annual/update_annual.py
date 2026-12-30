"""
Monthly update of the yearly/monthly sources and of the data built from them
(run by .github/workflows/update-annual.yml around the 15th, after the USDA WASDE).

    python pipeline/annual/update_annual.py [--only usda-psd,usgs-mcs,eia-intl,baci,faostat,wna]
                                            [--no-process] [--baci-check-only]
    python pipeline/annual/update_annual.py --put-back-downloads RESULT      (the job, after its finish action: see below)

The scheduled job runs it with --baci-check-only: the BACI refresh (a 2.4 GB download from a site that has refused a
cloud runner) is done by hand on a local machine once a year (docs/UPDATING.md); the job only reads the version CEPII
lists and records it as "available" in the status of "baci", which opens a "New release available: baci" issue.

Sources (each independent; one failure never stops the others; all recorded in data/_status/updates.json)
  usda-psd   USDA PSD bulk zip (monthly)                    -> raw/usda/
  usgs-mcs   USGS Mineral Commodity Summaries data release  -> raw/usgs/   (newest release found with the
             ScienceBase search API, title "Mineral Commodity Summaries <year> Data Release")
  eia-intl   EIA bulk INTL.zip: not read since 22 December 2026 (the EIA's site refuses the update jobs); the source is
             recorded as failed with that reason at each run, and raw/eia/ keeps the last file read
  baci       CEPII BACI HS92. The newest BACI_HS92_V<yyyymm>.zip is looked up on the CEPII item/listing page
             and downloaded (2.4 GB, resumable) ONLY when newer than the version recorded in the status file;
             it is then reduced with trade/extract_baci.py into pipeline/cache/baci_flows.csv.gz, and with
             trade/extract_hs4.py into the HS4 tables of the country profiles (pipeline/cache/hs4_*).
  faostat    the FAO's two bulk files (cocoa, EU member-state crops, fertilisers)      -> pipeline/cache/faostat_*.csv
  wna        the World Nuclear Association's page of uranium production by country     -> pipeline/cache/wna_uranium.json
             Both with pipeline/commodities/fetch_external.py, each by its own run of it, at most every 80 days, and at the next run while
             their record carries a failure (a run that did not finish, an update that was dropped).
Each download is validated (type, size, format, row count not collapsing, the columns, commodities and series the
builders read: common/inputs.py) before it replaces the previous file; otherwise the previous good file is kept and the
failure is recorded. Each source has its own time limit (SOURCE_MIN), so that one hung download cannot use the time of
the others and of the rebuild.

One source at a time, so that a refusal by the data checks costs the source at fault and no other. The turn of a source: its
files in raw/, every path the builders of the job write (OWNED) and the status files are copied aside; the source is read; when
its files changed, the builders that depend on it run, then the two data checks of the finish action
(web/scripts/validate-data.mjs, then web/scripts/guard-data.mjs against the last commit, with the DATA_GUARD of the run) read the
whole tree. They pass: the turn is kept and the next source starts from it. They refuse: everything the turn wrote is put back,
byte for byte, the previous download with it, and the refusal is recorded for that source alone, with the finding of the checks
("update discarded: ...", counted in ``discards``). The next run reads the source again: its recorded file is the old one.
  * A builder that fails on the new files of a source takes that source back in the same way; the failure is the source's own, names
    the builder, and opens its issue at once. Two failures stay on the name of their step and take nothing back: build-coverage
    (its previous file is kept) and build-monthly (the monthly energy series, exit status 3 of build_commodities.py).
  * Builds that an earlier run left to do (a step that failed, an update that was dropped) come first, in a turn of their own on
    the downloads already accepted: what they change is never laid to a source, and the lanes are rebuilt once in a run at most.
  * A source is read, then rebuilt and checked, only when the limits of that work fit in what is left of the workflow step
    (STEP_MINUTES). A source left out for that keeps its previous version and is recorded as not judged; the next run takes it.
  * SIGTERM or SIGINT puts the turn in progress back and ends the run; the finish action records the source it was working on as one
    that did not finish. A SIGKILL cannot be caught: the final check of the finish action reads the tree that it left, and
    --put-back-downloads brings back the source's folder of raw/. What faostat and wna wrote in pipeline/cache is committed with a tree
    that passes: git has the previous files.
The final check stays the last defence: it reads the whole tree again after the later steps of the job, and drops the whole update
when it refuses. A download that a turn kept can therefore still be dropped, there or when the push fails: --put-back-downloads,
run between the finish action (RESULT: its output ``result``) and the upload of raw/, then brings the previous one back too.
All together, as one update that the final check alone judges, the sources are taken in three cases: with --no-process; in a run
that may install a new BACI version (by hand: the person who starts it runs the checks); and in a run that starts without the
previous downloads in raw/, where there is nothing to go back to and no builder of the pages can run on one source alone.

Processing chain, run when the inputs it depends on changed (or when its last run failed), each step in its
own try block with a backup of its outputs that is restored on failure:
  geo/adjacency.py -> build_lanes.py -> build_freight.py ; freight/build_lanes_monthly.py (the monthly customs series of the lanes: after
  build_freight.py, when it ran or when its own last run failed; the scheduled job reads and builds them in a step of its own) ;
  commodities/build_commodities.py (if present) ;
  commodities/build_coverage.py (after any step above ran, or when its last run failed) ;
  build_profiles.py (if present) ; prices/build_prices.py (after a new USGS edition: its annual prices)
A step that has the registry, data/sources.json, among its files (those of build_freight.py and build_commodities.py, which write it, and of
build_profiles.py) ends with common/sources_table.py, which writes the table of DATA_SOURCES.md from it. The tests that a publication waits for
compare the two files, so a table left behind (a new access date in a citation is enough) would stop every publication: they change together,
in the same commit, and when the step fails, at its table too, or its turn is not kept, both are put back.
The coverage matrix (data/coverage.json) follows the pages and rests on two hand-typed tables: a typed reason never stops
the update, and the floor can refuse one, through the guard. A typed reason that the data now contradict is a warning of
the run (the data win), a failed step keeps the previous file, and the file is kept only when it has its shape
(web/scripts/validate-coverage.mjs). A page that lost a block it had is refused
by the guard (web/scripts/guard-data.mjs), which "accept large moves" overrides.
When the freight step fails after a new BACI cache was installed, the old cache is put back, the version it was
built from is the one recorded again, and the two steps that depend on the lanes do not run (each is recorded as
failed, so that the next run runs it): the commodity pages never rest on a customs cache that the lanes do not.
No check of a builder raises: its results are written to pipeline/cache/trade_checks.json and QA.md only.
Always exits 0, unless a signal stops it: the finish action then records what was begun. A turn that cannot be put back (a full
disk) is recorded as a failure of its source and ends the run, and the final check reads the tree that it left.
"""
import argparse
import contextlib
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

from common import cite, fetch, inputs, status  # noqa: E402

RAW = os.path.join(ROOT, "raw")
CACHE = os.path.join(ROOT, "pipeline", "cache")
PY = sys.executable

PSD_URL = "https://apps.fas.usda.gov/psdonline/downloads/psd_alldata_csv.zip"
# what is recorded for `eia-intl` at each run: the job asks the EIA nothing for it (src_eia)
EIA_NOT_READ = ("not read: the EIA's site refuses the update jobs since 22 December 2026; the international series wait for a reader "
                "through the EIA's programmatic interface")
SB_SEARCH = "https://www.sciencebase.gov/catalog/items"
SB_ITEM = "https://www.sciencebase.gov/catalog/item/"
BACI_BASE = "https://www.cepii.fr/DATA_DOWNLOAD/baci/data/"
BACI_PAGES = ["https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37", BACI_BASE]
BACI_BASELINE = "V202601"   # version the committed data was built from; assumed when the status file has none
USGS_TITLE = re.compile(r"^(?:U\.S\. Geological Survey )?Mineral Commodity Summaries (\d{4}) Data Release(?: \(ver\.[^)]*\))?$")


# ----------------------------------------------------------------------------- helpers
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def on_disk(path, digest):
    """True when ``path`` exists with this sha256. A source counts as unchanged only when the file the builders read is
    the one just downloaded, not merely when the status file says so: raw/ comes back from the artifact of an earlier
    run (restore_raw.py), which may be older than the last recorded download when an upload failed."""
    return os.path.exists(path) and sha256(path) == digest


def install(src, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.move(src, dest)


# Time limit of each command, in minutes. Their sum (183) stays under the workflow step's 205 minutes, so that a command that
# runs long is stopped here, its outputs restored by its Snapshot, before the workflow stops the whole step mid-write. A run that
# takes one source at a time can run a builder more than once: there the time left is looked at before each turn (process).
# Measured on the 2026 rebuild: build_lanes.py 943 s from cold caches, build_freight.py 18 s, build_commodities.py 7 s,
# build_profiles.py 1 s; sources_table.py, which follows each of the last three, takes less than a second.
STEP_MIN = {"extract": 30, "rice-forms": 10, "faostat": 7, "wna": 3, "adjacency": 5, "lanes": 70, "freight": 19, "commodities": 14,
            "profiles": 9, "sources-table": 1, "alerts": 5, "prices": 5, "coverage": 2, "monthly-trade": 3}
# the commands of each build step: the sum of their limits is what the step may take
COMMANDS = {"build-prices": ("prices",), "build-freight": ("adjacency", "lanes", "freight", "sources-table"), "build-alerts": ("alerts",),
            "build-customs-monthly": ("monthly-trade",), "build-commodities": ("commodities", "sources-table"),
            "build-coverage": ("coverage", "coverage"), "build-profiles": ("profiles", "sources-table")}
STEP_MINUTES = 205  # the limit of the workflow step that runs this program
RESERVE_MIN = 10    # what no turn may count on: files put back, records


# Time limit of each source (download and checks), in minutes. A BACI download (without --baci-check-only, by hand) has none.
SOURCE_MIN = {"usda-psd": 15, "usgs-mcs": 15, "eia-intl": 15, "baci": 10, "faostat": 8, "wna": 4}


# The two data checks of the finish action, in its order, and the time limit of each, in minutes (measured together: a few seconds).
CHECKS = ("validate-data.mjs", "guard-data.mjs")
CHECK_MIN = 3


class SourceTimeout(Exception):
    """A source used up its time limit."""


class NotKept(RuntimeError):
    """A turn that is not kept (see Turn). ``said``: the lines of the data checks when they refused it; ``record``: what
    status.record_failure is told besides the text."""

    def __init__(self, error, said=(), **record):
        super().__init__(error)
        self.said, self.record = said, record


class TimeShort(NotKept):
    """What a turn may take does not fit in what is left of the workflow step."""

    def __init__(self, need, left):
        super().__init__(f"not judged, for lack of time: up to {need} min needed, {max(0, int(left))} min left of the update step; the "
                         "previous version is kept, the next run does it")


class Stopped(BaseException):
    """A signal ends the run, with an exit status that is not 0. Not an Exception, so that no handler of a failure on the way takes it
    for one."""


class NotPutBack(BaseException):
    """A turn could not be put back: the run ends, because nothing can be judged on the tree that is left. Not an Exception, as above."""


class time_limit:
    """Raise SourceTimeout in the main thread after ``minutes`` (no limit when None, or where SIGALRM does not exist)."""

    def __init__(self, minutes):
        self.seconds = int(minutes * 60) if minutes and hasattr(signal, "SIGALRM") else 0

    def _fire(self, *_):
        raise SourceTimeout(f"stopped after its time limit of {self.seconds // 60} min")

    def __enter__(self):
        if self.seconds:
            self.old = signal.signal(signal.SIGALRM, self._fire)
            signal.alarm(self.seconds)
        return self

    def __exit__(self, *exc):
        if self.seconds:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, self.old)
        return False


def run(cmd, timeout, annotate=False):
    """Run a command from the repo root; raise RuntimeError (with the last output line) when it fails. With ``annotate``,
    the last lines the command wrote to stderr are shown as warnings of the run, whatever its exit status."""
    print("  $", " ".join(os.path.relpath(c, ROOT) if os.path.isabs(c) and c.startswith(ROOT) else c for c in cmd), flush=True)
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"timed out after {timeout // 60} min")
    print("\n".join(r.stdout.splitlines()[-8:]))
    if annotate:
        for line in r.stderr.splitlines()[-20:]:
            print(f"::warning::{line}")
    if r.returncode != 0:
        tail = (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["?"])[-1]
        raise RuntimeError(f"exit {r.returncode}: {tail}"[:200])
    return r.stdout


class Snapshot:
    """Copy files/folders aside; ``restore()`` puts them back (used when a build step fails)."""

    def __init__(self, paths):
        self.tmp = tempfile.mkdtemp(prefix="snap-")
        self.items = []
        for i, p in enumerate(paths):
            if os.path.exists(p):
                dst = os.path.join(self.tmp, str(i))
                shutil.copytree(p, dst) if os.path.isdir(p) else shutil.copy2(p, dst)
                self.items.append((p, dst))
            else:
                self.items.append((p, None))

    def restore(self):
        for p, dst in self.items:
            if os.path.isdir(p):
                shutil.rmtree(p)
            elif os.path.exists(p):
                os.remove(p)
            if dst is not None:
                shutil.copytree(dst, p) if os.path.isdir(dst) else shutil.copy2(dst, p)

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


# Every path that the builders of the job write: the `paths` of its finish action without the status folder and the feed, which other
# steps write too. A turn that is not kept puts them all back, in this order: data/ comes last, so that a put-back that breaks off
# half-way (a full disk) leaves data that the final check refuses.
OWNED = ("pipeline/cache", "pipeline/commodities/QA.md", "pipeline/freight/QA_routes.md", "DATA_SOURCES.md", "data/commodities",
         "data/coverage.json", "data/countries", "data/freight", "data/prices", "data/sources.json")
# The folder of raw/ that the download of a source replaces, and the file in it whose sha256 the status records. faostat and wna write in
# pipeline/cache. eia-intl is not here because nothing is downloaded for it (src_eia), and its last file could not be downloaded again:
# no turn may touch it. The reader that follows adds its folder.
RAW_FOLDER = {"usda-psd": "usda", "usgs-mcs": "usgs"}
RECORDED_FILE = {"usda-psd": "psd_alldata_csv.zip", "usgs-mcs": "MCS*_Commodities_Data.csv"}
# the files of raw/ without which build_commodities.py cannot run
BUILDERS_READ = ("usda/psd_csv/psd_alldata.csv", "usgs/MCS*_Commodities_Data.csv", "eia/INTL.txt")
STOPS = (signal.SIGTERM, signal.SIGINT)  # a runner stops a step that passes its limit with them


def for_later_steps(name):
    """Where this program leaves something for a later step of the job: in the folder that GitHub gives a job for its temporary files.
    None in a run by hand, which has no later step."""
    folder = os.environ.get("RUNNER_TEMP")
    return os.path.join(folder, name) if folder else None


class Turn:
    """Everything one turn may change, copied aside before it begins: the source's folder of raw/, the two status files and the paths of
    OWNED (``tree=False``: the folder of raw/ alone). Used in a ``with``: an exception that leaves the block makes them what they were,
    and ``keep()`` accepts the turn. ``names``: the source, or the builds, that a turn that cannot be put back is recorded for. The
    previous download is laid aside for the last step of the job too (put_back_downloads), until raw/ holds it again: that step finds it
    after a turn that was kept, and after one that the end of this program cut short."""

    def __init__(self, *names, tree=True):
        self.names, self.folder, self.kept = names, RAW_FOLDER.get(names[0]), False
        held = [os.path.join(RAW, self.folder)] if self.folder else []
        # they are put back in this order: the status files first, so that a put-back that is cut short is never on record as a success
        self.snap = Snapshot(([status.UPDATES, status.LOG] if tree else []) + held + ([os.path.join(ROOT, p) for p in OWNED] if tree else []))
        self.aside = for_later_steps(os.path.join("raw-previous", self.folder)) if self.folder else None
        if self.aside:
            part = self.aside + ".part"
            for d in (self.aside, part):
                shutil.rmtree(d, ignore_errors=True)
            shutil.copytree(held[0], part) if os.path.isdir(held[0]) else os.makedirs(part)  # an empty folder says that raw/ had none
            os.rename(part, self.aside)  # there whole, or not at all

    def __enter__(self):
        return self

    def __exit__(self, kind, *_):
        try:
            if kind:
                self.put_back()
            if self.aside and not self.kept:  # raw/ holds the previous download: the last step has nothing to do
                os.rename(self.aside, self.aside + ".part")
                shutil.rmtree(self.aside + ".part", ignore_errors=True)
        finally:
            self.snap.close()

    def put_back(self):
        handlers = {n: signal.signal(n, signal.SIG_IGN) for n in STOPS}  # a signal does not cut it short
        try:
            self.snap.restore()
        except OSError as e:
            for name in self.names:
                status.record_failure(name, f"the files of its turn could not be put back: {e}")
            raise NotPutBack(str(e)) from e
        finally:
            for n, handler in handlers.items():
                signal.signal(n, handler)
        # the records of the builds went back with the status files: the finish action must not take them for builds that did not finish
        for name in (*COMMANDS, "build-monthly"):
            status.end(name)

    def keep(self):
        if self.aside:
            open(self.aside + ".kept", "w").close()  # the last step asks what became of the update before it touches raw/
        self.snap.items, self.kept = [], True


def ver_tuple(v):
    return int(v.lstrip("V"))


# the customs caches that a new BACI version replaces, and what src_baci keeps of the old ones until the freight step
# has rebuilt the lanes from the new ones: {"snap": Snapshot of the caches, "entry": the stored status of "baci"}
BACI_CACHES = [os.path.join(CACHE, "baci_flows.csv.gz"), os.path.join(CACHE, "baci_rice_forms.csv")] + [
    os.path.join(CACHE, f) for f in ("hs4_exports.csv.gz", "hs4_imports.csv.gz", "hs4_totals.csv", "hs4_exports_desc.csv")]
BACI_FIRST_YEAR = "2002"   # first year of the committed cache (METHODOLOGY.md, section 1)
_baci_backup = {}


# ----------------------------------------------------------------------------- sources
def src_usda(opts):
    import pandas as pd

    prev = status.get("usda-psd")
    with tempfile.TemporaryDirectory() as tmp:
        z = os.path.join(tmp, "psd_alldata_csv.zip")
        fetch.download(PSD_URL, z, kind="zip", min_bytes=1_000_000)
        digest = sha256(z)
        if digest == prev.get("state", {}).get("sha256") and on_disk(os.path.join(RAW, "usda", "psd_alldata_csv.zip"), digest) \
                and os.path.exists(os.path.join(RAW, "usda", "psd_csv", "psd_alldata.csv")):
            return {"changed": False, "note": "unchanged"}
        with zipfile.ZipFile(z) as zf:
            if "psd_alldata.csv" not in zf.namelist():
                raise ValueError("psd_alldata.csv missing from the zip")
            zf.extract("psd_alldata.csv", tmp)
        csv_path = os.path.join(tmp, "psd_alldata.csv")
        inputs.csv_header(csv_path, inputs.PSD_COLUMNS, encoding="latin-1")
        df = pd.read_csv(csv_path, usecols=["Commodity_Code", "Commodity_Description", "Market_Year", "Attribute_Description",
                                            "Value"], dtype=str, encoding="latin-1")
        n = len(df)
        if n < 500_000 or (prev.get("records") and n < 0.9 * prev["records"]):
            raise ValueError(f"only {n} rows (previous {prev.get('records')})")
        inputs.psd_content(df)
        to = str(int(pd.to_numeric(df["Market_Year"], errors="coerce").max()))
        install(z, os.path.join(RAW, "usda", "psd_alldata_csv.zip"))
        install(csv_path, os.path.join(RAW, "usda", "psd_csv", "psd_alldata.csv"))
    return {"changed": True, "records": n, "data_to": to, "state": {"sha256": digest}}


def src_usgs(opts):
    import pandas as pd

    prev = status.get("usgs-mcs")
    this_year = datetime.now(timezone.utc).year
    found = None
    for y in range(this_year + 1, 2024, -1):
        doc = fetch.get_json(SB_SEARCH, params={"q": f'"Mineral Commodity Summaries {y} Data Release"', "format": "json",
                                                "max": 20, "fields": "title"})
        hits = [i for i in doc.get("items", []) if (m := USGS_TITLE.match(i.get("title", ""))) and int(m.group(1)) == y]
        if hits:
            found = (y, hits[0]["id"])
            break
    if not found:
        raise ValueError("no 'Mineral Commodity Summaries <year> Data Release' item found")
    year, item_id = found
    item = fetch.get_json(SB_ITEM + item_id, params={"format": "json"})
    files = [f for f in item.get("files", []) if f.get("name", "").lower().endswith(".csv") and f.get("url")]
    main = next((f for f in files if f["name"].endswith("Commodities_Data.csv")), None)
    if not main:
        raise ValueError(f"MCS{year} Commodities_Data.csv not listed in the ScienceBase item")
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, main["name"])
        fetch.download(main["url"], p, kind="csv", min_bytes=100_000)
        digest = sha256(p)
        inputs.csv_header(p, inputs.USGS_COLUMNS, encoding="latin-1")
        df = pd.read_csv(p, encoding="latin-1", usecols=["Commodity", "Country", "Statistics", "Year", "Value"])
        n = len(df)
        same_release = prev.get("state", {}).get("item") == item_id
        if n < 2000 or (same_release and prev.get("records") and n < 0.9 * prev["records"]):
            raise ValueError(f"only {n} rows (previous {prev.get('records')})")
        if same_release and digest == prev.get("state", {}).get("sha256") and on_disk(os.path.join(RAW, "usgs", main["name"]), digest):
            return {"changed": False, "note": "unchanged"}
        to = str(int(pd.to_numeric(df["Year"], errors="coerce").max()))
        install(p, os.path.join(RAW, "usgs", main["name"]))
        for f in files:  # the small companion tables; failures here are not fatal
            if f is main:
                continue
            try:
                q = os.path.join(tmp, f["name"])
                fetch.download(f["url"], q, kind="csv", min_bytes=10)
                install(q, os.path.join(RAW, "usgs", f["name"]))
            except fetch.FetchError as e:
                print("  companion file skipped:", f["name"], e)
    return {"changed": True, "records": n, "data_to": str(year), "state": {"sha256": digest, "item": item_id, "year": year, "values_to": to}}


def src_eia(opts):
    """The EIA's international series: no request is made. Until 22 December 2026 this function downloaded the EIA's bulk file INTL.zip
    through the shared downloader and handed it to the checks of intl_file(); since that day the EIA's site refuses the update jobs, and a
    refusal is not worked around. raw/eia/ keeps the last file read and the pages built from it stay as they are. The run records the
    source as failed with EIA_NOT_READ and goes on with the next source. A reader through the EIA's programmatic interface is to take the
    place of this function."""
    raise RuntimeError(EIA_NOT_READ)


def intl_file(z, prev):
    """The checks and the installation of a copy of the EIA's bulk file (`z`: the path of a copy of INTL.zip; `prev`: the status entry of
    `eia-intl`). No job calls this function: the EIA's site refuses the update jobs since 22 December 2026 (src_eia). The checks are kept
    for the reader that follows."""
    with tempfile.TemporaryDirectory() as tmp:
        digest = sha256(z)
        if digest == prev.get("state", {}).get("sha256") and on_disk(os.path.join(RAW, "eia", "INTL.zip"), digest) \
                and os.path.exists(os.path.join(RAW, "eia", "INTL.txt")):
            return {"changed": False, "note": "unchanged"}
        with zipfile.ZipFile(z) as zf:
            if "INTL.txt" not in zf.namelist():
                raise ValueError("INTL.txt missing from the zip")
            zf.extract("INTL.txt", tmp)
        txt = os.path.join(tmp, "INTL.txt")
        n, last, found = 0, "", set()
        with open(txt, encoding="utf-8") as fh:
            first = json.loads(fh.readline())
            if "series_id" not in first:
                raise ValueError("first line is not a series record")
            fh.seek(0)
            for line in fh:
                n += 1
                m = re.search(r'"last_updated":"(\d{4}-\d{2}-\d{2})', line)
                if m and m.group(1) > last:
                    last = m.group(1)
                found |= inputs.eia_found([line])
        # The content is tested first and the count second, and a file that fails both says both, what is missing first: the count alone does not
        # say what the pages lose, which is what decides between waiting for the EIA and changing the pages. The file is refused either way.
        problems = []
        try:
            inputs.eia_content(found)
        except ValueError as e:
            problems.append(str(e))
        if n < 10_000 or (prev.get("records") and n < 0.9 * prev["records"]):
            problems.append(f"only {n} series (previous {prev.get('records')})")
        if problems:
            raise ValueError("; ".join(problems))
        install(z, os.path.join(RAW, "eia", "INTL.zip"))
        install(txt, os.path.join(RAW, "eia", "INTL.txt"))
    return {"changed": True, "records": n, "data_to": last or None, "state": {"sha256": digest}}


def baci_latest(recorded):
    """Newest BACI HS92 version on the CEPII pages ('V202601'), probing likely names when the pages fail."""
    versions, errors = set(), []
    for page in BACI_PAGES:
        try:
            versions |= set(re.findall(r"BACI_HS92_(V\d{6})\.zip", fetch.get_text(page)))
        except fetch.FetchError as e:
            errors.append(str(e))
    if versions:
        return max(versions, key=ver_tuple)
    if errors:
        # a site that refuses the pages refuses the files too: no probing around it. An archive downloaded by hand
        # into raw/baci is used instead (docs/UPDATING.md, "Yearly refresh by hand").
        local = [m.group(1) for f in glob.glob(os.path.join(RAW, "baci", "BACI_HS92_V*.zip"))
                 if (m := re.search(r"BACI_HS92_(V\d{6})\.zip$", f))]
        if local and ver_tuple(max(local, key=ver_tuple)) > ver_tuple(recorded):
            return max(local, key=ver_tuple)
        raise fetch.FetchError("CEPII pages unreachable: " + errors[0])
    # pages readable but without links: probe the next plausible versions with HEAD requests
    year = datetime.now(timezone.utc).year
    found = []
    for y in (year, year + 1):
        for mth in range(1, 13):
            v = f"V{y}{mth:02d}"
            if ver_tuple(v) <= ver_tuple(recorded):
                continue
            try:
                fetch.head(BACI_BASE + f"BACI_HS92_{v}.zip", attempts=1)
                found.append(v)
            except fetch.FetchError:
                pass
    if found:
        return max(found, key=ver_tuple)
    return recorded


def src_baci(opts):
    import pandas as pd

    prev = status.get("baci")
    recorded = prev.get("state", {}).get("version") or BACI_BASELINE
    latest = baci_latest(recorded)
    print(f"  BACI recorded {recorded}, latest {latest}")
    if ver_tuple(latest) <= ver_tuple(recorded):
        if not prev.get("state", {}).get("version"):  # first run: record the baseline
            return {"changed": False, "note": "baseline", "state": {"version": recorded, "available": None}}
        return {"changed": False, "note": "no newer version", "state": {"version": recorded, "available": None}}
    if opts.baci_check_only:
        # "available" opens the "New release available: baci" issue (.github/actions/finish-data-update)
        return {"changed": False, "note": f"newer version {latest} available (check only)",
                "state": {"version": recorded, "available": latest}}
    name = f"BACI_HS92_{latest}.zip"
    zpath = os.path.join(RAW, "baci", name)
    url = BACI_BASE + name
    try:
        size = int(fetch.head(url).get("Content-Length") or 0)
    except fetch.FetchError:
        if not os.path.exists(zpath):
            raise
        size = os.path.getsize(zpath)  # downloaded by hand: the checks of the archive below decide
    if not (os.path.exists(zpath) and size and os.path.getsize(zpath) == size):
        fetch.download(url, zpath, kind="zip", min_bytes=500_000_000, resume=True, timeout=(20, 120))
    with zipfile.ZipFile(zpath) as zf:
        names = zf.namelist()
    years = sorted(int(m.group(1)) for n in names if (m := re.fullmatch(r"BACI_HS92_Y(\d{4})_V\d{6}\.csv", n)))
    if len(years) < 25 or not any(n.startswith("country_codes") for n in names):
        raise ValueError(f"unexpected BACI archive layout ({len(years)} yearly files)")
    out = os.path.join(CACHE, "baci_flows.csv.gz.tmp")
    run([PY, os.path.join(ROOT, "pipeline", "trade", "extract_baci.py"), zpath, out, BACI_FIRST_YEAR], STEP_MIN["extract"] * 60)
    new = pd.read_csv(out, usecols=["year", "t"])
    old_path = os.path.join(CACHE, "baci_flows.csv.gz")
    if os.path.exists(old_path):
        old = pd.read_csv(old_path, usecols=["year", "t"])
        if len(new) < 0.9 * len(old) or new["year"].max() < old["year"].max():
            os.remove(out)
            raise ValueError(f"extract looks wrong: {len(new)} rows to {new['year'].max()} vs {len(old)} to {old['year'].max()}")
    release_baci_backup()
    _baci_backup.update(snap=Snapshot(BACI_CACHES), entry=prev)
    os.replace(out, old_path)
    # paddy and husked rice, kept apart for the milled-equivalent rice flows; a failure here leaves the old file,
    # and build_commodities.py then says that the rice flows stay at customs weight
    try:
        run([PY, os.path.join(ROOT, "pipeline", "commodities", "extract_rice_forms.py"), zpath], STEP_MIN["rice-forms"] * 60)
    except RuntimeError as e:
        print("  rice forms extract failed, rice stays at customs weight:", e)
    # exports, imports and totals by HS4 of the latest year (country profiles); a failure leaves the old tables, and
    # build_profiles.py then leaves out the basket rather than mix two years
    try:
        run([PY, os.path.join(ROOT, "pipeline", "trade", "extract_hs4.py"), zpath, CACHE], STEP_MIN["extract"] * 60)
    except RuntimeError as e:
        print("  HS4 extract failed, the country profiles keep the previous HS4 tables:", e)
    return {"changed": True, "records": int(len(new)), "data_to": str(int(new["year"].max())),
            "state": {"version": latest, "available": None}}


def external(sid, *names):
    """Run the part ``sid`` of pipeline/commodities/fetch_external.py, which writes the files ``names`` of pipeline/cache, and give what the source
    records with what the script printed. When it fails, those files are put back; the files of the other source are not touched."""
    script = os.path.join(ROOT, "pipeline", "commodities", "fetch_external.py")
    if not os.path.exists(script):
        return {"changed": False, "note": "script absent", "skip": True}, ""
    last = status.get(sid).get("last_success")
    # read less than 80 days ago: left alone, unless its record carries a failure (a run that did not finish, a dropped update), which only a reading clears
    if last and not pending(sid) and (datetime.now(timezone.utc) - datetime.strptime(last, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)).days < 80:
        return {"changed": False, "note": "checked recently", "skip": True}, ""
    files = [os.path.join(CACHE, name) for name in names]
    before = [sha256(f) if os.path.exists(f) else None for f in files]
    snap = Snapshot(files)
    try:
        out = run([PY, script, "--only", sid], STEP_MIN[sid] * 60)
        for f in files:
            if not os.path.exists(f) or os.path.getsize(f) < 200:
                raise ValueError(f"{os.path.basename(f)} missing or empty")
    except Exception:
        snap.restore()
        raise
    finally:
        snap.close()
    changed = before != [sha256(f) for f in files]
    return {"changed": changed, "note": "updated" if changed else "unchanged"}, out


def src_faostat(opts):
    """The FAO's bulk files: the cocoa, EU member-state crop and fertiliser tables of build_commodities.py."""
    res, out = external("faostat", "faostat_cocoa_production.csv", "faostat_eu_crops.csv", "faostat_fertilizer_production.csv")
    if res.get("skip"):
        return res
    # the header of each FAO file the script downloaded, recorded with the download (common/cite.py reads it); it replaces the ones of the earlier download, so that no
    # citation is built from the date of a file that is no longer the one held
    got = cite.parse_record(out)
    was = (status.get("faostat").get("state") or {}).get("fao_updated")
    # files that did not change but whose recorded date did: the registry holds the citation of the date before, and only build-commodities rewrites it
    if not res["changed"] and got != (was if isinstance(was, dict) else {}):
        res = {"changed": True, "note": "files unchanged, the date of the FAO's files moved"}
    return {**res, "state": {"fao_updated": got}}


def src_wna(opts):
    """The World Nuclear Association's uranium production by country, for build_commodities.py. The file holds the day it was read, which the page
    of uranium gives, so that a reading of another day is a change."""
    res, _ = external("wna", "wna_uranium.json")
    if not res.get("skip"):
        with open(os.path.join(CACHE, "wna_uranium.json"), encoding="utf-8") as fh:
            res["data_to"] = str(max(json.load(fh)["years"]))
    return res


SOURCES = {"usda-psd": src_usda, "usgs-mcs": src_usgs, "eia-intl": src_eia, "baci": src_baci, "faostat": src_faostat, "wna": src_wna}


# ----------------------------------------------------------------------------- processing chain
def step(name, fn, snapshot_paths):
    """Run one build step with backup/restore and status recording; returns True on success."""
    snap = Snapshot(snapshot_paths)
    status.begin(name)
    try:
        fn()
        status.record_success(name, note="rebuilt")
        print(f"[{name}] ok")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"[{name}] FAILED, restoring previous outputs:", e)
        snap.restore()
        build_failed(name, str(e) if str(e) else e.__class__.__name__)
        return False
    finally:
        snap.close()


def pending(name):
    return int(status.get(name).get("consecutive_failures") or 0) > 0


# the run in progress when it takes one source at a time, empty otherwise: "since", the time it began; "errors", {build step: what
# its last failure said}
_run = {}


def build_failed(name, error):
    """Record the failure of a build step. A run that takes one source at a time can run a step more than once: a step that fails in
    each turn is one failed run, counted once."""
    if _run:
        _run["errors"][name] = error
        if pending(name) and str(status.get(name).get("last_attempt") or "") >= _run["since"]:
            return
    status.record_failure(name, error)


# exit status of build_commodities.py when everything was written except the monthly EIA series (build_commodities.MONTHLY_FAILED): the
# commodity pages are rebuilt, data/commodities/monthly keeps its previous files, and "build-monthly" is recorded as failing
MONTHLY_FAILED = 3


def build_commodities(script):
    """Run build_commodities.py; the failure of its monthly step (exit status MONTHLY_FAILED, after every commodity file was written) is
    recorded as "build-monthly" and does not fail "build-commodities". A success is recorded only to end a series of failures."""
    try:
        run([PY, script], STEP_MIN["commodities"] * 60)
    except RuntimeError as e:
        if not str(e).startswith(f"exit {MONTHLY_FAILED}:"):
            raise
        tail = str(e).split(": ", 1)[1]
        build_failed("build-monthly", tail)
        print("[build-monthly] FAILED, the previous monthly files are kept:", tail)
        return
    if pending("build-monthly"):
        status.record_success("build-monthly", note="rebuilt")


def with_table(build):
    """The builder ``build`` of a step that has data/sources.json among its files, followed by the program that writes the table of
    DATA_SOURCES.md from it. A table that cannot be written fails the step like the builder itself, so that neither file is left ahead of the
    other."""
    def both():
        build()
        run([PY, os.path.join(ROOT, "pipeline", "common", "sources_table.py")], STEP_MIN["sources-table"] * 60)
    return both


def build_coverage(script):
    """Rebuild data/coverage.json. Its warnings (a typed reason on a block that is present, a page below its floor) are
    shown as warnings of the run and do not fail the step. A file that has not the shape the site reads fails it, so that
    the step restores the previous file and the data validator, which has no override, never meets a malformed one."""
    run([PY, script], STEP_MIN["coverage"] * 60, annotate=True)
    node = shutil.which("node")
    if node:
        run([node, os.path.join(ROOT, "web", "scripts", "validate-coverage.mjs")], STEP_MIN["coverage"] * 60)
    else:
        print("  node not found: the shape of data/coverage.json is left to the data validators")


def release_baci_backup():
    snap = _baci_backup.pop("snap", None)
    _baci_backup.pop("entry", None)
    if snap is not None:
        snap.close()


def take_back_baci():
    """Put the previous BACI caches back and record "baci" as it was before this run, plus one failure: the next run
    downloads the new version again."""
    snap = _baci_backup.get("snap")
    if snap is None:
        return
    snap.restore()
    status.record_failure("baci", "the lanes could not be rebuilt from the new version: previous cache restored",
                          previous=_baci_backup.get("entry"))
    print("[baci] new cache taken back")


def process(changed, again=True, left=None):
    """Run the builders that depend on the sources of ``changed`` and, with ``again``, those whose last run failed. Without ``again``
    (the turn of one source) the chain ends at the first builder that fails, because the turn is then put back. ``left``: the minutes
    that remain; when the limits of these builders and of the data checks do not fit in them, nothing is run and TimeShort is raised.
    Returns {step run: True when it succeeded}, in the order of the chain."""
    data = os.path.join(ROOT, "data")
    sources_json = os.path.join(data, "sources.json")
    chain = []
    if "usgs-mcs" in changed or again and pending("build-prices"):
        # the annual USGS prices (data/prices/usgs-*-a.json) are rebuilt from the new edition; the monthly and daily
        # files are not downloaded here: the builder keeps the series of a source whose file is absent
        chain.append(("build-prices", lambda: run([PY, os.path.join(ROOT, "pipeline", "prices", "build_prices.py"),
                                                   os.path.join(RAW, "worldbank", "CMO-Historical-Data-Monthly.xlsx"),
                                                   os.path.join(RAW, "eia-spot")], STEP_MIN["prices"] * 60),
                      [os.path.join(data, "prices")]))
    if "baci" in changed or again and pending("build-freight"):
        def freight():
            # borders and coasts first: modes.py reads adjacency.json when build_lanes.py imports it
            run([PY, os.path.join(ROOT, "pipeline", "geo", "adjacency.py")], STEP_MIN["adjacency"] * 60)
            run([PY, os.path.join(ROOT, "pipeline", "freight", "build_lanes.py")], STEP_MIN["lanes"] * 60)
            run([PY, os.path.join(ROOT, "pipeline", "freight", "build_freight.py")], STEP_MIN["freight"] * 60)
        # data/freight holds the lanes, pairs, caveats and zones files; the caches are those the two builders write
        chain.append(("build-freight", freight, [os.path.join(data, "freight"), sources_json,
                                                os.path.join(data, "countries", "places.json"),
                                                os.path.join(CACHE, "adjacency.json"),
                                                os.path.join(CACHE, "seaborne_totals.json"), os.path.join(CACHE, "geom_cache.json"),
                                                os.path.join(CACHE, "route_cache.json"), os.path.join(CACHE, "trade_checks.json"),
                                                os.path.join(CACHE, "sea_flows.csv.gz"), os.path.join(CACHE, "mixed_flows.csv.gz"),
                                                os.path.join(ROOT, "pipeline", "freight", "QA_routes.md")]))
        # the alert banners read the chokepoint estimates and lanes that build_freight.py has just written
        chain.append(("build-alerts", lambda: run([PY, os.path.join(ROOT, "pipeline", "freight", "build_alerts.py"), "--strict"],
                                                  STEP_MIN["alerts"] * 60), [os.path.join(data, "freight", "alerts.json")]))
    if "baci" in changed or again and (pending("build-freight") or pending("build-customs-monthly")):
        # the monthly customs series follow the lane files they sit beside (their base year is the lane file's): rebuilt from the cache the
        # reading of the job wrote, in the same sitting as the lanes, so that a hand refresh of BACI leaves no file behind
        chain.append(("build-customs-monthly", lambda: run([PY, os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py")],
                                                           STEP_MIN["monthly-trade"] * 60),
                      [os.path.join(data, "freight", "lanes-monthly"), os.path.join(CACHE, "monthly_trade_checks.json")]))
    commodities = os.path.join(ROOT, "pipeline", "commodities", "build_commodities.py")
    if os.path.exists(commodities) and (changed or again and (pending("build-commodities") or pending("build-monthly"))):
        # build_commodities.py also rewrites pipeline/commodities/QA.md, which the workflow commits
        chain.append(("build-commodities", lambda: build_commodities(commodities),
                      [os.path.join(data, "commodities"), sources_json, os.path.join(ROOT, "pipeline", "commodities", "QA.md")]))
    coverage = os.path.join(ROOT, "pipeline", "commodities", "build_coverage.py")
    if os.path.exists(coverage) and (chain or again and pending("build-coverage")):
        # the matrix reads the pages, lanes, routes, prices, assets and companies: it is rebuilt when any of them was
        chain.append(("build-coverage", lambda: build_coverage(coverage), [os.path.join(data, "coverage.json")]))
    profiles = (sorted(glob.glob(os.path.join(ROOT, "pipeline", "**", "build_profiles.py"), recursive=True)) or [None])[0]
    if profiles and (changed or again and pending("build-profiles")):
        chain.append(("build-profiles", lambda: run([PY, profiles], STEP_MIN["profiles"] * 60),
                      [os.path.join(data, "countries"), sources_json]))
    # the registry and the table that is generated from it are written, and put back, by the same step
    table = os.path.join(ROOT, "DATA_SOURCES.md")
    chain = [(name, with_table(fn), [*paths, table]) if sources_json in paths else (name, fn, paths) for name, fn, paths in chain]
    need = sum(STEP_MIN[c] for name, _, _ in chain for c in COMMANDS[name]) + len(CHECKS) * CHECK_MIN
    if left is not None and chain and need > left:
        raise TimeShort(need, left)
    freight_failed, ran = False, {}
    try:
        for name, fn, paths in chain:
            if freight_failed:
                status.record_failure(name, "not run: build-freight failed after a new BACI cache was installed")
                print(f"[{name}] not run")
                continue
            ok = ran[name] = step(name, fn, paths)
            if not ok and not again and name != "build-coverage":
                break
            if name == "build-freight" and not ok and "baci" in changed:
                freight_failed = True
                take_back_baci()
    finally:
        release_baci_backup()
    return ran


# ----------------------------------------------------------------------------- one source at a time
# how the finish action records a refusal too (.github/actions/finish-data-update): its alert step knows a refused source by the first
# two words, and the line of the checks it names is chosen by the same words
REFUSED = "update discarded: data validation failed: "
SUMMARY_LINE = re.compile(r"data error\(s\)|change\(s\) refused")
FINDING_WORDS = re.compile(r"error|missing|invalid|unknown|lost|moved|shrank|revised|removed|frequency|outside", re.I)


def finding(said):
    """The line of a refusal that its record names: the first one with one of the words of a finding, else the last one, the
    summary lines of the checks left out."""
    lines = [ln for ln in said if not SUMMARY_LINE.search(ln)]
    return (next(filter(FINDING_WORDS.search, lines), lines[-1] if lines else "") or "see the run log")[:140]


def judge():
    """Run the two data checks on the tree as it stands. Returns [] when both pass, else the last lines of each one that failed,
    where it prints its findings. A check that hangs or cannot run has not passed."""
    node = shutil.which("node")
    if not node:
        print("  node not found: the judgement is left to the data checks that are run afterwards")
        return []
    said = []
    for script in CHECKS:
        print(f"  $ node web/scripts/{script}", flush=True)
        try:
            r = subprocess.run([node, os.path.join(ROOT, "web", "scripts", script)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               encoding="utf-8", errors="replace", timeout=CHECK_MIN * 60)
            passed, lines = r.returncode == 0, [ln for ln in r.stdout.splitlines() if ln.strip()]
        except subprocess.TimeoutExpired:
            passed, lines = False, [f"{script}: error: stopped after {CHECK_MIN} min"]
        print("\n".join(lines))  # whole, as the finish action does: the first line of the guard says that large moves were accepted by hand
        if not passed:
            said += lines[-8:] or [f"{script}: error: it failed and printed nothing"]
    return said


def refused(name, said):
    """Say a refusal in the run log, and leave the output of the checks to the alert step, which prints it in the issue."""
    print(f"::warning::{name}: refused by the data checks, everything it changed is put back: {finding(said)}")
    path = for_later_steps("data-refused-sources.log")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\n".join([f"{name}:", *said]) + "\n")


def take_pending(left):
    """The first turn of a run: the builds that an earlier run left to do, on the downloads already accepted. A refusal is recorded for
    the builds that ran, which the next run then starts again."""
    todo = [name for name in (*COMMANDS, "build-monthly") if pending(name)]
    if not todo:
        return
    print("== builds left by an earlier run", flush=True)
    ran = {}
    try:
        with Turn(*todo) as turn:
            ran = process(set(), left=left())
            said = judge() if ran else []
            if said:
                raise NotKept(REFUSED + finding(said), said)
            turn.keep()
    except TimeShort as e:
        print("  not run:", e)
    except NotKept as e:
        for name, ok in ran.items():
            status.record_failure(name, str(e), dropped=True) if ok else status.record_failure(name, _run["errors"][name])
        refused("the builds left by an earlier run", e.said)
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def take(sid, opts, left):
    """One source's turn (see the top of the file). ``left()``: the minutes that remain. Returns True when the source changed and its
    turn was kept."""
    print(f"== {sid}", flush=True)
    status.begin(sid)
    try:
        if SOURCE_MIN[sid] > left():
            raise TimeShort(SOURCE_MIN[sid], left())
        with Turn(sid) as turn:
            if not read(sid, opts):
                return False
            before = {name for name in COMMANDS if pending(name)}  # what fails on the accepted files too: its own issue says so
            ran = process({sid}, again=False, left=left())
            broken = next((name for name, ok in ran.items() if not ok and name != "build-coverage"), None)
            if broken:
                raise NotKept(f"{broken} failed on the new files: {_run['errors'][broken]}", alert_after=None if broken in before else 1)
            said = judge()
            if said:
                raise NotKept(REFUSED + finding(said), said, dropped=True, alert_after=1)
            turn.keep()
            return True
    except Exception as e:  # noqa: BLE001
        status.record_failure(sid, what_went_wrong(e), **getattr(e, "record", {}))
        refused(sid, e.said) if getattr(e, "said", None) else print("  FAILED, previous files kept:", e)
        return False


def stop(signum, frame):
    """The handler of STOPS: the exception puts the turn in progress back on its way out."""
    raise Stopped(f"signal {signum}")


def one_at_a_time(wanted, opts):
    """Take the sources one by one, each kept or put back on its own. Returns the set of those that changed and were kept."""
    t0 = time.monotonic()

    def left():
        return STEP_MINUTES - RESERVE_MIN - (time.monotonic() - t0) / 60

    _run.update(since=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), errors={})  # as the status file writes its times
    handlers = {n: signal.signal(n, stop) for n in STOPS}
    changed = set()
    try:
        if "baci" in wanted:
            read_or_record("baci", opts)  # the version CEPII lists: nothing is built from it here
        take_pending(left)
        for sid in wanted:
            if sid != "baci" and take(sid, opts, left):
                changed.add(sid)
    finally:
        for n, handler in handlers.items():
            signal.signal(n, handler)
        _run.clear()
    return changed


def put_back_downloads(result):
    """The last step of the job that writes in raw/, before the folders are uploaded for the next run. A download that its turn kept can
    still be dropped with the whole update: refused by the final check, or not pushed (``result``: the output of the finish action,
    "pushed" when a commit reached the default branch, a commit that only records a failure included). The status file then names the
    file of before, and the previous download comes back. It does too when the turn did not end (the program was killed, or could not put
    it back): nothing judged that file. The builds of the next run never rest on a file that the published data were not built from, and a
    source without a previous download starts from nothing."""
    aside = for_later_steps("raw-previous")
    for sid, folder in RAW_FOLDER.items():
        before = aside and os.path.join(aside, folder)
        if not before or not os.path.isdir(before):
            continue  # nothing new in this run, or put back by its turn
        kept, now = os.path.exists(before + ".kept"), os.path.join(RAW, folder)
        held = sorted(glob.glob(os.path.join(now, RECORDED_FILE[sid])))[-1:]
        if kept and result == "pushed" and held and on_disk(held[0], (status.get(sid).get("state") or {}).get("sha256")):
            shutil.rmtree(before)
            print(f"[{sid}] its new download stays: the data on the default branch were built from it")
            continue
        shutil.rmtree(now, ignore_errors=True)
        if sorted(os.listdir(before)):
            shutil.move(before, now)
        else:
            os.rmdir(before)
        print(f"[{sid}] its new download was dropped with the update: the previous one is back" if kept else
              f"[{sid}] its turn did not end: the previous download is back")


# ----------------------------------------------------------------------------- main
def read(sid, opts):
    """Read one source under its time limit and record its success, before anything is built from it (the citations of the registry
    are written from the record). Returns True when its files changed; what goes wrong is raised."""
    limit = None if (sid == "baci" and not opts.baci_check_only) else SOURCE_MIN.get(sid)
    with time_limit(limit):
        res = SOURCES[sid](opts)
    if res.get("skip"):
        status.end(sid)
        print("  skipped:", res.get("note"))
        return False
    status.record_success(sid, records=res.get("records"), data_to=res.get("data_to"),
                          note=res.get("note", "updated"), state=res.get("state"))
    print("  ok:", res.get("note", "updated"))
    return res["changed"]


def what_went_wrong(e):
    """The text of an exception for the status file; the trace is printed when it is not one that a source or a check raises on purpose."""
    if not isinstance(e, (fetch.FetchError, ValueError, RuntimeError, SourceTimeout)):
        traceback.print_exc()
    return str(e) or e.__class__.__name__


def read_or_record(sid, opts):
    """Read one source and build nothing: a failure is recorded. Returns True when its files changed."""
    print(f"== {sid}", flush=True)
    status.begin(sid)
    try:
        # by hand no later step wants the previous download: it is not copied aside
        with Turn(sid, tree=False) if for_later_steps("") else contextlib.nullcontext() as turn:
            changed = read(sid, opts)
            if changed and turn:
                turn.keep()
            return changed
    except Exception as e:  # noqa: BLE001
        status.record_failure(sid, what_went_wrong(e))
        print("  FAILED, previous files kept:", e)
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--only", default="", help="comma-separated source ids")
    ap.add_argument("--no-process", action="store_true", help="download only, do not rebuild")
    ap.add_argument("--baci-check-only", action="store_true", help="look for a newer BACI version but do not download")
    ap.add_argument("--put-back-downloads", metavar="RESULT", help="after the finish action: bring back the previous downloads of an update that was dropped")
    opts = ap.parse_args()
    if opts.put_back_downloads is not None:
        return put_back_downloads(opts.put_back_downloads)
    wanted = [s for s in SOURCES if not opts.only or s in opts.only.split(",")]
    absent = [p for p in BUILDERS_READ if not sorted(glob.glob(os.path.join(RAW, *p.split("/"))))]
    if opts.no_process or ("baci" in wanted and not opts.baci_check_only) or absent:
        if absent and not opts.no_process:
            print("raw/ lacks", ", ".join(absent) + ": the sources are taken together, and the final check judges them as one update")
        changed = set()
        for sid in wanted:
            if read_or_record(sid, opts):
                changed.add(sid)
        if not opts.no_process:
            try:
                process(changed)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
    else:
        changed = one_at_a_time(wanted, opts)
    print("changed:", sorted(changed) or "nothing")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass
    except (Exception, NotPutBack):  # noqa: BLE001
        traceback.print_exc()
    sys.exit(0)
