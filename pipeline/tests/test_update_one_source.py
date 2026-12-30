"""Tests of the monthly job that takes its sources one at a time (pipeline/annual/update_annual.py): a refusal by the data checks costs the
source at fault and no other.

The job runs in a small repository of its own: the program, the status module, the guard (web/scripts/guard-data.mjs), the finish action and
its push script are the real files, run by the commands of the workflow; the sources, the builders and the validator are stand-ins of a few
lines. A stand-in source copies the file its publisher serves (a list of lines "country,figure"); a stand-in builder writes the rows it
reads. The refusal of the tests is the guard's own: a table that loses more than a tenth of its rows. The registry of the sources is typed, its
citations follow the files that were read, and the program that writes the table of DATA_SOURCES.md from it is the real one: whatever a test
does, the two files agree after each update step and after each finish action (Job.in_step).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_update_one_source.py"
"""
import contextlib
import hashlib
import inspect
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("", "common", "annual", "tests"):
    p = os.path.join(ROOT, "pipeline", sub) if sub else os.path.join(ROOT, "pipeline")
    if p not in sys.path:
        sys.path.insert(0, p)

import sources_table  # noqa: E402
import status  # noqa: E402
import update_annual as UA  # noqa: E402
from test_update_jobs import ALERT_HARNESS, DISCARDED, run_block, workflow_steps  # noqa: E402

USDA, USGS, FAO, WNA, EIA = "usda-psd", "usgs-mcs", "faostat", "wna", "eia-intl"
NODE = shutil.which("node")
STEP = "Update annual sources and rebuild dependent data"
PUT_BACK = "Put back the downloads of an update that was dropped"

# what takes the place of the sources: run inside the program, right after its table of sources, so that all the rest is the program itself
STAND_INS = '''
PLAN = json.loads(os.environ.get("PLAN") or "{}")
STEP_MIN.update(PLAN.get("step_min", {}))
SOURCE_MIN.update(PLAN.get("source_min", {}))
if PLAN.get("together"):
    BUILDERS_READ = ("absent",)
if PLAN.get("full disk"):  # of a turn that is put back, the first folder finds no room
    def _no_room(self):
        for path, held in self.items:
            if os.path.isdir(held):
                raise OSError(28, "No space left on device")
            shutil.copy2(held, path)
    Snapshot.restore = _no_room
if "minutes" in PLAN:  # a clock that the readings alone move
    import types
    _clock = [0]
    time = types.SimpleNamespace(monotonic=lambda: _clock[0] * 60)


def _stand_in(sid, *held):
    def read(opts):
        if "minutes" in PLAN:
            _clock[0] += PLAN["minutes"].get(sid, 0)
        new = os.path.join(os.environ["PUBLISHER"], sid)
        if not os.path.exists(new):
            raise fetch.FetchError("HTTP 503")
        if not os.path.getsize(new):
            signal.pause()  # a publisher that never answers
        digest = sha256(new)
        if digest == (status.get(sid).get("state") or {}).get("sha256") and on_disk(held[0], digest):
            return {"changed": False, "note": "unchanged"}
        for path in held:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            shutil.copyfile(new, path)
        return {"changed": True, "records": len(open(new).readlines()), "data_to": "2026", "state": {"sha256": digest}}
    return read


SOURCES.update({
    "usda-psd": _stand_in("usda-psd", os.path.join(RAW, "usda", "psd_alldata_csv.zip"), os.path.join(RAW, "usda", "psd_csv", "psd_alldata.csv")),
    "usgs-mcs": _stand_in("usgs-mcs", os.path.join(RAW, "usgs", "MCS2026_Commodities_Data.csv"), os.path.join(RAW, "usgs", "MCS2026_Fig2.csv")),
    "faostat": _stand_in("faostat", os.path.join(CACHE, "faostat_cocoa_production.csv")),
    "wna": _stand_in("wna", os.path.join(CACHE, "wna_uranium.json")),
    "baci": lambda opts: {"changed": False, "note": "no newer version", "state": {"version": "V202601", "available": None}},
})
'''

# the shared part of the stand-in builders
BUILDER = '''
import json, os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
USDA, USGS, EIA = "raw/usda/psd_csv/psd_alldata.csv", "raw/usgs/MCS2026_Commodities_Data.csv", "raw/eia/INTL.txt"
FAO, WNA, BACI = "pipeline/cache/faostat_cocoa_production.csv", "pipeline/cache/wna_uranium.json", "pipeline/cache/baci_flows.csv"


def rows(path):
    out = []
    with open(os.path.join(ROOT, path)) as fh:
        for line in fh:
            country, figure = line.strip().split(",")
            if figure == "crash":
                raise ValueError(f"unreadable figure of {country}")
            if figure == "slow":
                open(os.environ["SLOW"], "w").close()
                time.sleep(60)
            out.append({"c": country, "v": None if figure == "none" else float(figure)})
    return out


def write(path, doc):
    path = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(doc, fh)


def registry(**fields):
    path = os.path.join(ROOT, "data/sources.json")
    with open(path) as fh:
        doc = json.load(fh)
    for s in doc:
        s.update({k: of[s["id"]] for k, of in fields.items() if s["id"] in of})
    with open(path, "w") as fh:
        json.dump(doc, fh, indent=1)


def ran(name):
    with open(os.environ["RUN_LOG"], "a") as fh:
        fh.write(name + "\\n")
'''
HEAD = "import os, sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))\nfrom builder import *  # noqa\nran('{}')\n"
BUILDERS = {
    "commodities/build_commodities.py": """
for page, path in (("wheat", USDA), ("copper", USGS), ("crude-oil", EIA), ("cocoa", FAO), ("uranium", WNA)):
    write(f"data/commodities/{page}.json", {"rows": rows(path)})
registry(cite={sid: f"{len(rows(path))} countries, {sum(r['v'] or 0 for r in rows(path)):.0f} in all"
               for sid, path in (("usda-psd", USDA), ("usgs-mcs", USGS), ("faostat", FAO), ("wna", WNA))})
write("pipeline/commodities/QA.md", {"figures": sum(len(rows(p)) for p in (USDA, USGS, FAO))})
""",
    "commodities/build_coverage.py": """
pages = sorted(os.listdir(os.path.join(ROOT, "data", "commodities")))
write("data/coverage.json", {"pages": [{"id": p, "cells": {"n": len(json.load(open(os.path.join(ROOT, "data", "commodities", p)))["rows"])}} for p in pages]})
""",
    "commodities/build_profiles.py": """
for r in rows(USDA) + rows(USGS):
    write(f"data/countries/profiles/{r['c']}.json", {"balance": [x for x in rows(USDA) + rows(USGS) + rows(FAO) if x["c"] == r["c"]]})
""",
    "prices/build_prices.py": """
write("data/prices/usgs-copper-a.json", {"freq": "A", "start": "2025", "v": [100, sum(r["v"] or 0 for r in rows(USGS))]})
""",
    "geo/adjacency.py": """
write("pipeline/cache/adjacency.json", {"borders": sorted({r["c"] for r in rows(BACI)})})
""",
    "freight/build_lanes.py": """
write("data/freight/lanes/iron-ore.json", {"lanes": rows(BACI)})
""",
    "freight/build_freight.py": """
write("data/freight/chokepoints.json", {"rows": rows(BACI)})
registry(update={"baci": f"once a year ({len(rows(BACI))} lanes)"})
write("pipeline/freight/QA_routes.md", {"lanes": len(rows(BACI))})
""",
    "freight/build_alerts.py": """
write("data/freight/alerts.json", {"alerts": [], "lanes": len(rows(BACI))})
""",
    "freight/build_lanes_monthly.py": """
write("data/freight/lanes-monthly/index.json", {"lanes": len(rows(BACI))})
""",
}
# the validator: a row without its figure is an error, said as web/scripts/validate-data.mjs says it (the findings, then the count, on stderr)
VALIDATOR = """
import fs from 'node:fs';
const errors = [];
const files = fs.readdirSync('data', { recursive: true }).map(String).filter((f) => f.endsWith('.json')).sort();
for (const f of files) {
  const visit = (o) => {
    if (o && typeof o === 'object') { if ('v' in o && o.v === null) errors.push(`${f}: the figure of ${o.c} is missing`); Object.values(o).forEach(visit); }
  };
  try { visit(JSON.parse(fs.readFileSync(`data/${f}`, 'utf8'))); } catch { errors.push(`${f}: invalid JSON`); }
}
if (errors.length) { console.error(errors.join('\\n')); console.error(`\\n${errors.length} data error(s) in ${files.length} files`); process.exit(1); }
console.log(`data OK: ${files.length} files`);
"""

# the registry as it is typed (the builders add the citations), and the document that holds the table generated from it between two texts
# written by hand
REGISTRY = [{"id": sid, "name": name, "publisher": publisher, "url": f"https://{sid}.example", "licence": "Free to use, with the name of the source",
             "update": "once a year", "access": "One file", "use": use}
            for sid, name, publisher, use in (("usda-psd", "Supply and distribution", "The department", "The pages of the grains"),
                                              ("usgs-mcs", "Commodity summaries", "The survey", "The pages of the metals"),
                                              ("baci", "Bilateral trade", "The centre", "The lanes"),
                                              ("faostat", "Crops", "The organization", "The page of cocoa"),
                                              ("wna", "Uranium production", "The association", "The page of uranium"))]
DOCUMENT = f"# Data sources\n\nThe table is generated.\n\n{sources_table.START}\n{sources_table.END}\n\n## Sources not used\n\nNone.\n"

# a digest of what changed, for the test whose newer commit holds the digest of another job: the name of the FAO's files on top of what it held
DIGEST = """
import json
with open("data/sources.json") as fh:
    name = next(s["name"] for s in json.load(fh) if s["id"] == "faostat")
with open("data/_status/changes.json") as fh:
    lines = [f"New: {name}", *json.load(fh)]
with open("data/_status/changes.json", "w") as fh:
    json.dump(lines, fh)
with open("web/public/changes.atom", "w") as fh:
    fh.write("\\n".join(lines))
"""

# the builds that a changed source of the pages takes, then the judgement; the USGS file feeds the yearly prices too
PAGES = ["build_commodities", "build_coverage", "validate-coverage.mjs", "build_profiles"]
CHECKS = ["validate-data.mjs", "guard-data.mjs"]
LANES = ["adjacency", "build_lanes", "build_freight", "build_alerts", "build_lanes_monthly"]


def served(n, start=0, **changed):
    """The file a publisher serves: ``n`` countries with a figure each; ``changed`` gives some of them another."""
    return "".join(f"C{i:02d},{changed.get(f'C{i:02d}', start + i)}\n" for i in range(1, n + 1))


def _read(path, mode="r"):
    with open(path, mode) as fh:
        return fh.read()


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


_box = {}


def box():
    """The repository of the tests with its first month published, the downloads of that month and a bare remote. Built once."""
    if _box:
        return _box
    top = tempfile.mkdtemp()
    b = _box
    b.update(top=top, repo=os.path.join(top, "repo"), remote=os.path.join(top, "origin.git"), raw=os.path.join(top, "raw-of-the-base"))
    repo = b["repo"]
    copy = lambda *path: (os.makedirs(os.path.join(repo, *path[:-1]), exist_ok=True), shutil.copy(os.path.join(ROOT, *path), os.path.join(repo, *path)))  # noqa: E731
    shutil.copytree(os.path.join(ROOT, "pipeline", "common"), os.path.join(repo, "pipeline", "common"), ignore=shutil.ignore_patterns("__pycache__"))
    copy(".gitattributes")
    copy("web", "scripts", "guard-data.mjs")
    copy(".github", "actions", "finish-data-update", "push.sh")
    program = _read(os.path.join(ROOT, "pipeline", "annual", "update_annual.py"))
    table = re.search(r"^SOURCES = \{.*\}\n", program, re.M).group(0)
    _write(os.path.join(repo, "pipeline", "annual", "update_annual.py"),
           program.replace(table, table + 'with open(os.environ["STAND_INS"]) as _fh:\n    exec(_fh.read())\n'))
    _write(os.path.join(repo, "pipeline", "builder.py"), BUILDER)
    for path, body in BUILDERS.items():
        _write(os.path.join(repo, "pipeline", path), HEAD.format(os.path.basename(path)[:-3]) + body)
    _write(os.path.join(repo, "web", "scripts", "validate-data.mjs"), VALIDATOR)
    _write(os.path.join(repo, "web", "scripts", "validate-coverage.mjs"), "")
    _write(os.path.join(repo, ".gitignore"), "raw/\n__pycache__/\n")
    _write(os.path.join(repo, "web", "public", "changes.atom"), "<feed/>\n")
    _write(os.path.join(repo, "data", "_status", "changes.json"), "{}\n")
    _write(os.path.join(repo, "data", "sources.json"), json.dumps(REGISTRY, indent=1))
    _write(os.path.join(repo, "DATA_SOURCES.md"), DOCUMENT)
    _write(os.path.join(repo, "pipeline", "cache", "baci_flows.csv"), served(20, 400))
    _write(os.path.join(repo, "raw", "eia", "INTL.txt"), served(20, 300))  # the last file read: nothing asks for it again
    _write(os.path.join(top, "stand-ins.py"), STAND_INS)
    for name, text in (("python", f'exec "{sys.executable}" "$@"'),
                       ("node", f'case "$1" in *.mjs) echo "${{1##*/}}" >> "$RUN_LOG";; esac\nexec "{NODE}" "$@"')):  # says which check runs
        _write(os.path.join(top, "bin", name), f"#!/bin/sh\n{text}\n")
        os.chmod(os.path.join(top, "bin", name), 0o755)
    for sid, text in BASE.items():
        _write(os.path.join(top, "publisher", sid), text)
    # the first month: nothing in raw/ but the EIA's file, so the sources are read together
    env = environment(b)
    for script in ("geo/adjacency", "freight/build_lanes", "freight/build_freight", "freight/build_alerts", "freight/build_lanes_monthly"):
        subprocess.run([sys.executable, f"pipeline/{script}.py"], cwd=repo, env=env, check=True)
    r = subprocess.run([sys.executable, "pipeline/annual/update_annual.py", "--baci-check-only"], cwd=repo, env=env, capture_output=True, text=True)
    if r.returncode or "changed: ['faostat', 'usda-psd', 'usgs-mcs', 'wna']" not in r.stdout or "raw/ lacks" not in r.stdout:
        raise RuntimeError(r.stdout + r.stderr)
    # the records of the first month are a month old: the times of the status file have a resolution of one second
    for name in ("updates.json", "log.jsonl"):
        p = os.path.join(repo, "data", "_status", name)
        _write(p, re.sub(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ", "2026-11-15T22:30:00Z", _read(p)))
    shutil.copytree(os.path.join(repo, "raw"), b["raw"])
    for cmd in ("git init -q -b main", "git config user.email t@example.invalid", "git config user.name t", "git config commit.gpgsign false",
                "git add -A", "git commit -q -m base", f"git init -q --bare -b main {b['remote']}", f"git remote add origin {b['remote']}", "git push -q origin main"):
        subprocess.run(cmd.split(), cwd=repo, check=True, capture_output=True)
    b["base"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()
    return b


BASE = {USDA: served(20), USGS: served(20, 100), FAO: served(20, 200), WNA: served(20, 500)}
NEW = {USDA: served(20, C03=33), USGS: served(20, 100, C03=133), FAO: served(20, 200, C03=233), WNA: served(20, 500, C03=533)}  # a figure revised
SHORT = {USDA: served(12), USGS: served(12, 100), FAO: served(12, 200), WNA: served(12, 500)}  # a table cut short: refused by the guard


def environment(b, **more):
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "DATA_GUARD", "PLAN")}
    env.update(PATH=os.path.join(b["top"], "bin") + os.pathsep + os.environ["PATH"], PYTHON=sys.executable, PUSH_RETRY_PAUSE="0",
               STAND_INS=os.path.join(b["top"], "stand-ins.py"), PUBLISHER=os.path.join(b["top"], "publisher"),
               RUN_LOG=os.path.join(b["top"], "run.log"), SLOW=os.path.join(b["top"], "slow"), STATUS_JOURNAL=os.path.join(b["top"], "journal"),
               RUNNER_TEMP=os.path.join(b["top"], "runner"), GITHUB_OUTPUT=os.path.join(b["top"], "out.txt"), PYTHONDONTWRITEBYTECODE="1")
    env.update(more)
    return env


def tearDownModule():
    if _box:
        shutil.rmtree(_box["top"], ignore_errors=True)
        _box.clear()


@unittest.skipUnless(NODE and shutil.which("git"), "node and git are needed")
class Job(unittest.TestCase):
    """The monthly job in the small repository."""

    WF = _read(os.path.join(ROOT, ".github", "workflows", "update-annual.yml"))
    ACTION = _read(os.path.join(ROOT, ".github", "actions", "finish-data-update", "action.yml"))

    def setUp(self):
        self.box = b = box()
        self.repo = b["repo"]
        self.month(back_to=b["base"])

    def month(self, back_to=None):
        """A new run of the job begins. ``back_to``: the repository, raw/ and the publishers are those of the first month again."""
        if back_to:
            for cmd in (f"git reset -q --hard {back_to}", "git clean -fdq", f"git push -q -f origin {back_to}:main"):
                subprocess.run(cmd.split(), cwd=self.repo, check=True, capture_output=True)
            shutil.rmtree(os.path.join(self.repo, "raw"), ignore_errors=True)
            shutil.copytree(self.box["raw"], os.path.join(self.repo, "raw"))
            for sid, text in BASE.items():
                _write(os.path.join(self.box["top"], "publisher", sid), text)
        for name in ("run.log", "slow", "journal", "out.txt"):
            with contextlib.suppress(FileNotFoundError):
                os.remove(os.path.join(self.box["top"], name))
        shutil.rmtree(os.path.join(self.box["top"], "runner"), ignore_errors=True)
        os.makedirs(os.path.join(self.box["top"], "runner"))
        # the times of the status file have a resolution of one second: a run begins in a later second than the last record of the run before
        last = max(e["last_attempt"] for e in json.loads(_read(os.path.join(self.repo, "data/_status/updates.json")))["sources"].values())
        while status._now() <= last:
            time.sleep(0.05)
        self.since = status._now()
        self.checked_out()

    def checked_out(self):
        """The files of the last commit are dated a day back: on a runner the checkout is minutes older than the first file the job writes. git tells a
        changed file by its size and its time. Here a run can begin in the second of the checkout, and a turn gives a file that it puts back its
        former time: git could then miss a new text that is as long as the old one."""
        then = time.time() - 86400
        for path in subprocess.run(["git", "ls-files", "-z"], cwd=self.repo, capture_output=True, text=True, check=True).stdout.split("\0")[:-1]:
            os.utime(os.path.join(self.repo, path), (then, then))
        subprocess.run(["git", "update-index", "-q", "--refresh"], cwd=self.repo, check=True)
        self.start = self.tree()

    def commit(self, **files):
        """Commit a change of the tree that is not the job's (``path``: text), and publish it."""
        for path, text in files.items():
            _write(os.path.join(self.repo, path), text)
        for cmd in ("git add -A", "git commit -q -m edit", "git push -q origin HEAD:main"):
            subprocess.run(cmd.split(), cwd=self.repo, check=True, capture_output=True)
        self.checked_out()

    def pend(self, name, **entry):
        """The committed status says that an earlier run left ``name`` to do."""
        doc = json.loads(_read(os.path.join(self.repo, "data/_status/updates.json")))
        doc["sources"][name] = {"alert_after": 1, "consecutive_failures": 1, "last_attempt": "2026-11-15T22:30:00Z", "last_error": "it failed",
                                "last_success": "2026-10-15T22:30:00Z", "records": None, "data_to": None, "state": {}, **entry}
        self.commit(**{"data/_status/updates.json": json.dumps(doc, indent=1, sort_keys=True) + "\n"})

    def step(self, name):
        """A step of the job as the workflow writes it."""
        return next(s for s in workflow_steps(self.WF)[0] if s.get("name") == name)

    def update(self, plan=None, exits=0, **env):
        """The update step: the publishers serve what the test set; ``plan`` goes to the stand-ins. Returns what the program printed."""
        r = subprocess.run(["bash", "-e", "-c", self.step(STEP)["run"]], cwd=self.repo, capture_output=True, text=True,
                           env=environment(self.box, PLAN=json.dumps(plan or {}), **env))
        self.assertEqual(r.returncode, exits, r.stdout + r.stderr)
        self.in_step()
        return r.stdout + r.stderr

    def in_step(self, published=False):
        """The table of DATA_SOURCES.md is the one of data/sources.json, in the tree and, with ``published``, on the default branch of the
        remote: the tests that a publication waits for compare the two files."""
        places = {"in the tree": lambda path: _read(os.path.join(self.repo, path))}
        if published:
            places["on the default branch"] = self.on_main
        for where, read in places.items():
            doc = read("DATA_SOURCES.md")
            table = doc[doc.index(sources_table.START): doc.index(sources_table.END) + len(sources_table.END)]
            self.assertEqual(table, sources_table.render(json.loads(read("data/sources.json"))), where)

    def on_main(self, path):
        """A file of the default branch of the remote."""
        return subprocess.run(["git", "show", f"main:{path}"], cwd=self.box["remote"], capture_output=True, text=True, check=True).stdout

    def started(self):
        """The update step, begun as a runner begins it (a shell on a file that holds the line of the workflow), once a builder is at work on a
        figure "slow"."""
        script = os.path.join(self.box["top"], "step.sh")
        _write(script, self.step(STEP)["run"] + "\n")
        run = subprocess.Popen(["bash", "-e", script], cwd=self.repo, env=environment(self.box), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                               start_new_session=True)
        end = time.monotonic() + 60
        while not os.path.exists(os.path.join(self.box["top"], "slow")) and run.poll() is None and time.monotonic() < end:
            time.sleep(0.05)
        return run

    def serve(self, *files, **more):
        """The publishers' files of this month: ``files`` are dicts {source: text}."""
        for sid, text in [x for f in files for x in f.items()] + list(more.items()):
            _write(os.path.join(self.box["top"], "publisher", sid), text)

    def ran(self):
        """The builders and the checks that ran, in order."""
        path = os.path.join(self.box["top"], "run.log")
        return _read(path).split() if os.path.exists(path) else []

    def tree(self, status_too=False):
        """{path: sha256} of the files of the repository, raw/ among them (the status files left out)."""
        out = {}
        for folder, dirs, files in os.walk(self.repo):
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
            for f in files:
                rel = os.path.relpath(os.path.join(folder, f), self.repo)
                if status_too or not rel.startswith(os.path.join("data", "_status")):
                    out[rel] = hashlib.sha256(_read(os.path.join(folder, f), "rb")).hexdigest()
        return out

    def changed(self):
        """The files that are not what they were when the run began."""
        now = self.tree()
        return sorted(p for p in {*now, *self.start} if now.get(p) != self.start.get(p))

    def records(self, *names):
        """The records of this run in the status file: {source: its entry}."""
        doc = json.loads(_read(os.path.join(self.repo, "data/_status/updates.json")))["sources"]
        return {k: v for k, v in doc.items() if (v["last_attempt"] >= self.since) and (not names or k in names)}

    def failures(self):
        """{source: last error} of the failures this run recorded, the EIA's yearly file left out (it is not read: every run records it)."""
        return {k: v["last_error"] for k, v in self.records().items() if v["consecutive_failures"] and k != EIA}

    def log(self):
        """The lines this run added to the log of the status file, as (source, outcome)."""
        lines = [json.loads(ln) for ln in _read(os.path.join(self.repo, "data/_status/log.jsonl")).splitlines()]
        return [(e["source"], e["outcome"]) for e in lines if e["t"] >= self.since]

    def shell(self, step_name, **env):
        """A step of the finish action, run as GitHub runs a composite step with ``shell: bash``."""
        return subprocess.run(["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", run_block(self.ACTION, step_name)], cwd=self.repo,
                              env=environment(self.box, **env), capture_output=True, text=True)

    def finish(self, outcome="success", guard="on"):
        """The finish action after an update step that ended with ``outcome``, then the step that puts the dropped downloads back.
        Returns its output ``result``."""
        given = {k: re.search(rf'^\s+{k}: "([^"]+)"', self.WF, re.M).group(1) for k in ("sources", "paths", "message")}
        lines = re.search(r"steps: \|\n((?:\s+\$\{\{.*\n)+)", self.WF).group(1)
        lines = re.sub(r"\$\{\{ steps\.(\w+)\.outcome \}\}", lambda m: outcome if m.group(1) == "update" else "success", lines)
        self.shell("Record a failure for an update step that did not finish", STEPS="\n".join(ln.strip() for ln in lines.splitlines()), SINCE=self.since)
        ok, clean, out = self.shell("Validate data", DATA_GUARD=guard).returncode == 0, False, os.path.join(self.box["top"], "out.txt")
        if not ok:
            self.shell("Discard invalid data", PATHS=given["paths"], SOURCES=given["sources"], DATA_GUARD=guard)
            clean = "clean=true" in _read(out)
        if ok or clean:
            self.shell("Commit and push", MESSAGE=given["message"], DEFAULT_BRANCH="main", PATHS=given["paths"], SOURCES=given["sources"],
                       GITHUB_ACTION_PATH=os.path.join(self.repo, ".github", "actions", "finish-data-update"))
        result = (re.findall(r"^result=(\w+)", _read(out), re.M) or [""])[-1] if os.path.exists(out) else ""
        self.put_back(result)
        self.in_step(published=True)
        return result

    def put_back(self, result):
        r = subprocess.run(["bash", "-e", "-c", self.step(PUT_BACK)["run"]], cwd=self.repo, env=environment(self.box, RESULT=result), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def published(self):
        """The files that the default branch of the remote has changed since the run began."""
        r = subprocess.run(["git", "diff", "--name-only", "HEAD~1", "HEAD"], cwd=self.box["remote"], capture_output=True, text=True, check=True)
        return r.stdout.split()

    def alert(self, *open_issues):
        """The alert step under node: what it asks of GitHub ({title: call}, the comments left out)."""
        program, issues = (os.path.join(self.box["top"], n) for n in ("alert.js", "issues.json"))
        _write(program, run_block(self.ACTION, "Alert on repeated failures", key="script"))
        _write(issues, json.dumps([{"number": n, "title": title, "body": body} for n, (title, body) in enumerate(open_issues, 1)]))
        r = subprocess.run([NODE, "-e", ALERT_HARNESS, program, issues], cwd=self.repo, capture_output=True, text=True,
                           env=environment(self.box, NOT_COMMITTED="false", PUSH_RESULT="pushed"))
        self.assertEqual(r.returncode, 0, r.stderr)
        done = json.loads(r.stdout)
        self.assertEqual(done["warnings"], [])
        return {c.get("title") or open_issues[c["issue_number"] - 1][0]: c for c in done["calls"] if c["call"] != "comment"}

    def alone(self, sid):
        """The tree that a run leaves when ``sid`` alone has a new file, for comparison."""
        self.serve({sid: NEW[sid]})
        self.update()
        self.assertEqual(self.failures(), {})
        tree = self.tree()
        self.month(back_to=self.box["base"])
        return tree


REFUSED = re.compile(r"^update discarded: data validation failed: \S+: \$\.\w+ lost 8 of its 20 rows, more than a tenth$")


class OneSourceRefused(Job):
    def check(self, good, bad, raw):
        """``good`` and ``bad`` both have a new file; the checks refuse the one of ``bad``."""
        wanted = self.alone(good)
        self.serve({good: NEW[good], bad: SHORT[bad]})
        out = self.update()
        self.assertEqual(self.tree(), wanted, "the data and the download of the good source are in the tree, and nothing of the other")
        self.assertTrue(self.changed())
        self.assertEqual([p for p in self.changed() if p.startswith(raw)], [], "its previous download is back, byte for byte")
        self.assertEqual(list(self.failures()), [bad], "the record names the refused source alone")
        self.assertRegex(self.failures()[bad], REFUSED)
        e, before = self.records()[bad], json.loads(_read(os.path.join(self.repo, "data/_status/updates.json")))["sources"][bad]
        self.assertEqual((e["consecutive_failures"], e["discards"], e["alert_after"]), (1, 1, 1), "a dropped run, not a failure of its own")
        self.assertEqual(before["state"]["sha256"], hashlib.sha256(BASE[bad].encode()).hexdigest(), "the file on record is the previous one: the next run reads it again")
        self.assertEqual(self.records()[good]["consecutive_failures"], 0)
        self.assertEqual([x for x in self.log() if x[1] != "ok"], [x for x in ((s, "discarded" if s == bad else "fail") for s in UA.SOURCES) if x[0] in (bad, EIA)])
        self.assertEqual([x for x in self.log() if x[0] == bad], [(bad, "discarded")], "nothing in the log says that it was updated")
        self.assertIn(f"::warning::{bad}: refused by the data checks, everything it changed is put back: ", out)
        self.assertTrue(out.rstrip().endswith(f"changed: ['{good}']"), out[-400:])

    def test_the_first_source_is_refused_and_the_second_is_kept(self):
        self.check(USGS, USDA, os.path.join("raw", "usda"))

    def test_the_second_source_is_refused_and_the_first_is_kept(self):
        self.check(USDA, USGS, os.path.join("raw", "usgs"))

    def test_a_source_that_writes_in_the_cache_is_put_back_too(self):
        self.check(USDA, FAO, os.path.join("pipeline", "cache"))

    def test_the_fao_files_and_the_uranium_page_are_judged_apart(self):
        self.check(FAO, WNA, os.path.join("pipeline", "cache", "wna"))
        self.month(back_to=self.box["base"])
        self.check(WNA, FAO, os.path.join("pipeline", "cache", "faostat"))

    def test_a_refusal_by_the_validator_is_taken_like_one_by_the_guard(self):
        self.serve({USDA: NEW[USDA], USGS: served(20, 100, C07="none")})
        self.update()
        self.assertEqual(self.failures(), {USGS: "update discarded: data validation failed: commodities/copper.json: the figure of C07 is missing"})
        self.assertIn(os.path.join("data", "commodities", "wheat.json"), self.changed())
        self.assertNotIn(os.path.join("data", "commodities", "copper.json"), self.changed())

    def test_the_job_publishes_the_good_source_and_keeps_the_previous_download_of_the_other_for_the_next_run(self):
        self.serve({USDA: NEW[USDA], USGS: SHORT[USGS]})
        self.update()
        kept = self.changed()
        self.assertEqual(self.finish(), "pushed", "the final check reads the tree again and passes")
        self.assertEqual(self.changed(), kept, "it discarded nothing, and the downloads are those of the sources as they are published")
        self.assertEqual(_read(os.path.join(self.repo, "raw/usda/psd_csv/psd_alldata.csv")), NEW[USDA])
        self.assertEqual(_read(os.path.join(self.repo, "raw/usgs/MCS2026_Commodities_Data.csv")), BASE[USGS])
        published = self.published()
        self.assertEqual(sorted(p for p in published if not p.startswith("data/_status/")), sorted(p for p in kept if not p.startswith("raw")))
        self.assertIn("data/_status/updates.json", published)
        self.assertEqual(list(self.failures()), [USGS])

    def test_one_issue_opens_at_once_with_the_refused_source_alone_and_the_output_of_the_checks(self):
        self.serve({USDA: NEW[USDA], USGS: SHORT[USGS]})
        self.update()
        self.finish()
        calls = self.alert()
        self.assertEqual(set(calls), {DISCARDED, f"Data update failing: {EIA}"}, "the EIA's file is not read: its own issue, as before")
        body = calls[DISCARDED]["body"]
        self.assertEqual(re.findall(r"^- `([\w-]+)`", body, re.M), [USGS])
        self.assertIn("what they refused is not published, and the previous data is kept in its place", body)
        self.assertIn("(1 run in a row, last success 2026-11-15T22:30:00Z)", body)
        block = body.split("```")[1].strip().splitlines()
        self.assertEqual(block[0], f"{USGS}:")
        self.assertRegex("\n".join(block), r"commodities/copper\.json: \$\.rows lost 8 of its 20 rows")
        self.assertRegex(block[-1], r"^data guard: \d+ change\(s\) refused against the last commit")

    def test_the_next_run_reads_it_again_and_its_success_closes_the_issue(self):
        self.serve({USDA: NEW[USDA], USGS: SHORT[USGS]})
        self.update()
        self.finish()
        self.month()
        self.assertEqual(list(self.failures()), [], "a new run")
        out = self.update()
        self.assertIn(USGS, self.failures(), "the publisher still serves the short table: refused again")
        self.assertEqual((self.records()[USGS]["consecutive_failures"], self.records()[USGS]["discards"]), (2, 2))
        self.assertEqual(self.ran(), ["build_prices", *PAGES, *CHECKS], "the other sources did not change: nothing is built for them")
        self.assertTrue(out.rstrip().endswith("changed: nothing"))
        self.finish()
        self.assertEqual(set(self.alert((DISCARDED, "x"))), {DISCARDED, f"Data update failing: {EIA}"})
        self.month()
        self.serve({USGS: NEW[USGS]})
        self.update()
        self.assertEqual(self.failures(), {})
        self.assertNotIn("discards", self.records()[USGS])
        self.assertIn(os.path.join("raw", "usgs", "MCS2026_Commodities_Data.csv"), self.changed())
        self.finish()
        self.assertEqual(self.alert((DISCARDED, "x"))[DISCARDED]["state"], "closed")


class NoneOrBothRefused(Job):
    def test_both_refused_leave_the_tree_of_before_and_two_records(self):
        self.serve({USDA: SHORT[USDA], USGS: SHORT[USGS]})
        out = self.update()
        self.assertEqual(self.changed(), [])
        self.assertEqual(sorted(self.failures()), [USDA, USGS])
        for text in self.failures().values():
            self.assertRegex(text, REFUSED)
        self.assertTrue(out.rstrip().endswith("changed: nothing"))
        self.assertEqual(self.finish(), "pushed")
        self.assertEqual(self.published(), ["data/_status/log.jsonl", "data/_status/updates.json"], "the records alone")
        self.assertEqual(self.changed(), [])
        self.assertEqual(re.findall(r"^- `([\w-]+)`", self.alert()[DISCARDED]["body"], re.M), [USDA, USGS])

    def test_none_refused_gives_the_data_of_a_run_that_takes_them_together(self):
        self.serve(NEW)
        out = self.update({"together": True})
        self.assertIn("the sources are taken together, and the final check judges them as one update", out)
        together = self.tree()
        self.month(back_to=self.box["base"])
        self.serve(NEW)
        out = self.update()
        self.assertEqual(self.tree(), together)
        self.assertEqual(self.failures(), {})
        self.assertEqual({k for k, v in self.records().items() if not v["consecutive_failures"]},
                         {USDA, USGS, FAO, WNA, "baci", "build-prices", "build-commodities", "build-coverage", "build-profiles"})
        self.assertTrue(out.rstrip().endswith("changed: ['faostat', 'usda-psd', 'usgs-mcs', 'wna']"))
        self.assertEqual(self.finish(), "pushed")
        self.assertEqual(self.tree(), together, "nothing is put back")

    def test_accept_large_moves_reaches_the_judgement_of_each_source_and_the_final_check(self):
        self.assertEqual(re.search(r"\n {6}- name: Update annual sources and rebuild dependent data\n(?: {8}.*\n)*? {8}env:\n {10}DATA_GUARD: (.*)\n", self.WF).group(1),
                         "${{ inputs.accept-large-moves && 'off' || 'on' }}")
        self.serve({USDA: SHORT[USDA], USGS: SHORT[USGS]})
        out = self.update(DATA_GUARD="off")
        self.assertIn("large change(s) accepted by hand (DATA_GUARD=off)", out)
        self.assertEqual(self.failures(), {})
        self.assertEqual(len(json.loads(_read(os.path.join(self.repo, "data/commodities/copper.json")))["rows"]), 12)
        self.assertEqual(self.finish(guard="off"), "pushed")
        self.assertIn("data/commodities/copper.json", self.published())
        self.assertEqual(_read(os.path.join(self.repo, "raw/usgs/MCS2026_Commodities_Data.csv")), SHORT[USGS])


class WorkOfARun(Job):
    def test_a_month_where_nothing_changed_builds_nothing_and_checks_nothing(self):
        out = self.update()
        self.assertEqual(self.ran(), [])
        self.assertEqual(self.changed(), [])
        self.assertEqual({k: v["consecutive_failures"] > 0 for k, v in self.records().items()}, {USDA: False, USGS: False, FAO: False, WNA: False, "baci": False, EIA: True})
        self.assertTrue(out.rstrip().endswith("changed: nothing"))

    def test_a_month_with_one_changed_source_costs_one_rebuild_and_one_check(self):
        for sid, builds in ((USDA, PAGES), (USGS, ["build_prices", *PAGES]), (FAO, PAGES), (WNA, PAGES)):
            with self.subTest(source=sid):
                self.month(back_to=self.box["base"])
                self.serve({sid: NEW[sid]})
                self.update()
                self.assertEqual(self.ran(), builds + CHECKS)

    def test_the_file_of_the_eia_is_touched_by_no_turn(self):
        self.serve(NEW)
        intl = os.path.join(self.repo, "raw", "eia", "INTL.txt")
        before = os.stat(intl)
        self.update()
        after = os.stat(intl)
        self.assertEqual((after.st_ino, after.st_mtime_ns), (before.st_ino, before.st_mtime_ns), "it could not be downloaded again: not even rewritten")
        self.assertEqual(self.records()[EIA]["last_error"], UA.EIA_NOT_READ)

    def test_a_publisher_that_is_down_and_one_that_never_answers_cost_the_others_nothing(self):
        self.serve({USDA: "", FAO: NEW[FAO]})
        os.remove(os.path.join(self.box["top"], "publisher", USGS))
        self.update({"source_min": {USDA: 1 / 60}})
        self.assertEqual(self.failures(), {USDA: "stopped after its time limit of 0 min", USGS: "HTTP 503"})
        self.assertEqual({v["alert_after"] for k, v in self.records().items() if k in self.failures()}, {2}, "the usual threshold of a monthly source")
        self.assertEqual(self.ran(), PAGES + CHECKS)
        self.assertEqual([p for p in self.changed() if p.startswith("raw")], [])

    def test_the_fao_files_are_read_and_published_when_the_uranium_page_fails_and_the_other_way_round(self):
        for good, bad in ((FAO, WNA), (WNA, FAO)):
            with self.subTest(fails=bad):
                self.month(back_to=self.box["base"])
                wanted = self.alone(good)
                self.serve({good: NEW[good]})
                os.remove(os.path.join(self.box["top"], "publisher", bad))
                out = self.update()
                self.assertEqual(self.tree(), wanted, "the last file of the source that failed is kept, and nothing else is held back")
                self.assertEqual(self.failures(), {bad: "HTTP 503"})
                self.assertEqual({k: v["consecutive_failures"] for k, v in self.records(good, bad).items()}, {good: 0, bad: 1}, "each has its own record")
                self.assertTrue(out.rstrip().endswith(f"changed: ['{good}']"), out[-400:])
                self.assertEqual(self.finish(), "pushed")
                self.assertEqual(self.tree(), wanted)
                self.assertIn(f"data/commodities/{'cocoa' if good == FAO else 'uranium'}.json", self.published())

    def test_a_run_without_the_previous_downloads_takes_the_sources_together_and_the_final_check_alone_judges(self):
        held = [os.path.join("raw", "usda", "psd_alldata_csv.zip"), os.path.join("raw", "usda", "psd_csv", "psd_alldata.csv")]
        for usda, left in ((NEW[USDA], []), (BASE[USDA], held)):
            with self.subTest(left=left):
                self.month(back_to=self.box["base"])
                shutil.rmtree(os.path.join(self.repo, "raw", "usda"))
                self.start = self.tree()
                self.serve({USDA: usda, USGS: SHORT[USGS]})
                out = self.update()
                self.assertIn("raw/ lacks usda/psd_csv/psd_alldata.csv: the sources are taken together, and the final check judges them as one update", out)
                self.assertEqual(self.ran(), ["build_prices", *PAGES], "one rebuild, no check here")
                self.assertEqual(self.failures(), {})
                self.assertEqual(self.finish(), "pushed")
                self.assertEqual(self.published(), ["data/_status/log.jsonl", "data/_status/updates.json"])
                self.assertIn(USDA, self.failures(), "there a refusal costs the whole update, as it did before")
                self.assertEqual(self.changed(), left, "of the downloads, only the file that the published data were built from is left for the next run")


class BuilderThatFails(Job):
    def test_a_builder_that_crashes_on_the_new_files_of_one_source_takes_that_source_back_alone(self):
        wanted = self.alone(FAO)
        self.serve({USGS: served(20, 100, C07="crash"), FAO: NEW[FAO]})
        out = self.update()
        self.assertEqual(self.tree(), wanted)
        self.assertEqual(self.failures(), {USGS: "build-prices failed on the new files: exit 1: ValueError: unreadable figure of C07"})
        e = self.records()[USGS]
        self.assertEqual((e["consecutive_failures"], e.get("discards"), e["alert_after"]), (1, None, 1), "a failure of its own that the next run would meet again")
        self.assertEqual({k: v["consecutive_failures"] for k, v in self.records().items() if k.startswith("build-")},
                         {"build-commodities": 0, "build-coverage": 0, "build-profiles": 0}, "no build is left to do: the published pages are those of the accepted files")
        self.assertNotIn("refused by the data checks", out)
        self.finish()
        calls = self.alert()
        self.assertEqual(set(calls), {f"Data update failing: {USGS}", f"Data update failing: {EIA}"})
        self.assertIn("build-prices failed on the new files", calls[f"Data update failing: {USGS}"]["body"])

    def test_a_builder_that_passes_its_time_limit_is_stopped_and_the_source_is_put_back(self):
        self.serve({USDA: served(20, C07="slow"), USGS: NEW[USGS]})
        self.update({"step_min": {"commodities": 0.1}})
        self.assertEqual(self.ran(), ["build_commodities", "build_prices", *PAGES, *CHECKS], "the rest of the chain is not built for a turn that is lost")
        self.assertRegex(self.failures()[USDA], r"^build-commodities failed on the new files: timed out after ")
        self.assertEqual(list(self.failures()), [USDA])
        self.assertIn(os.path.join("data", "commodities", "copper.json"), self.changed())
        self.assertNotIn(os.path.join("data", "commodities", "wheat.json"), self.changed())
        self.assertEqual([p for p in self.changed() if p.startswith(os.path.join("raw", "usda"))], [])

    def test_the_coverage_matrix_keeps_its_own_record_and_stops_no_source(self):
        self.commit(**{"pipeline/commodities/build_coverage.py": "raise ValueError('a reason that does not read')\n"})
        self.serve({USDA: NEW[USDA], USGS: NEW[USGS]})
        self.update()
        self.assertEqual(self.failures(), {"build-coverage": "exit 1: ValueError: a reason that does not read"})
        self.assertEqual(self.records()["build-coverage"]["consecutive_failures"], 1, "two turns of one run are one failed run")
        self.assertIn(os.path.join("data", "commodities", "wheat.json"), self.changed())
        self.assertIn(os.path.join("data", "commodities", "copper.json"), self.changed())

    def test_the_monthly_energy_series_keep_their_own_record_and_stop_no_source(self):
        path = os.path.join("pipeline", "commodities", "build_commodities.py")
        self.commit(**{path: _read(os.path.join(self.repo, path)) + "\nprint('no month', file=sys.stderr)\nsys.exit(3)\n"})
        self.serve({USDA: NEW[USDA], USGS: NEW[USGS]})
        self.update()
        self.assertEqual(self.failures(), {"build-monthly": "no month"})
        self.assertEqual(self.records()["build-monthly"]["consecutive_failures"], 1, "two turns of one run are one failed run")
        self.assertIn(os.path.join("data", "commodities", "copper.json"), self.changed())

    def test_a_builder_that_fails_on_the_accepted_files_too_is_said_once_and_the_sources_wait(self):
        path = os.path.join("pipeline", "commodities", "build_commodities.py")
        self.pend("build-commodities")
        self.commit(**{path: "raise KeyError('a table that a change of the code removed')\n"})
        self.serve({USDA: NEW[USDA]})
        self.update()
        self.assertEqual(self.changed(), [])
        self.assertEqual(sorted(self.failures()), ["build-commodities", USDA])
        self.assertEqual({k: (v["consecutive_failures"], v["alert_after"]) for k, v in self.records("build-commodities", USDA).items()},
                         {"build-commodities": (2, 1), USDA: (1, 2)}, "the issue of the step says it: the source keeps its usual threshold")


class BuildsLeftByAnEarlierRun(Job):
    def test_they_come_first_on_the_accepted_files_and_the_lanes_are_rebuilt_once(self):
        self.pend("build-freight")
        self.serve({USDA: NEW[USDA], USGS: SHORT[USGS]})
        self.update()
        self.assertEqual(self.ran(), LANES + ["build_coverage", "validate-coverage.mjs"] + CHECKS + PAGES + CHECKS + ["build_prices", *PAGES] + CHECKS)
        self.assertEqual(list(self.failures()), [USGS])
        self.assertEqual(self.records()["build-freight"]["consecutive_failures"], 0)

    def test_a_refusal_of_their_result_is_not_laid_to_a_source(self):
        self.commit(**{"pipeline/cache/baci_flows.csv": served(12, 400)})  # the rule of a builder changed: its lanes are fewer
        self.pend("build-freight")
        self.serve({USDA: NEW[USDA]})
        out = self.update()
        self.assertEqual(sorted(self.failures()), ["build-alerts", "build-customs-monthly", "build-freight"])
        self.assertEqual([o for s, o in self.log() if s == "build-coverage"], ["discarded", "ok"], "built again in the turn of the source, and kept")
        self.assertEqual({(v["consecutive_failures"], v["discards"]) for k, v in self.records().items() if k in self.failures()}, {(1, 1), (2, 1)})
        self.assertIn("lost 8 of its 20 rows", self.failures()["build-freight"])
        self.assertIn("::warning::the builds left by an earlier run: refused by the data checks", out)
        self.assertEqual([p for p in self.changed() if "freight" in p or p.endswith("adjacency.json")], [])
        self.assertIn(os.path.join("data", "commodities", "wheat.json"), self.changed(), "the sources still have their turns")

    def test_after_a_whole_update_was_dropped_the_next_run_does_everything_again_and_clears_the_records(self):
        self.serve({USDA: NEW[USDA]})
        self.update()
        _write(os.path.join(self.repo, "data/freight/lanes-monthly/index.json"), "{")  # what a later step of the job left
        self.assertEqual(self.finish(), "pushed")
        self.assertEqual(self.published(), ["data/_status/log.jsonl", "data/_status/updates.json"], "the final check is the last defence: the whole update is dropped")
        self.assertIn("build-freight", self.failures())
        self.assertEqual(self.changed(), [], "the download that its turn had kept went with it")
        self.month()
        self.update()
        self.assertEqual(self.failures(), {}, "every record of the dropped run is cleared")
        self.assertEqual(self.ran(), ["build_prices", *LANES, *PAGES, *CHECKS, *PAGES, *CHECKS])
        self.assertIn(os.path.join("raw", "usda", "psd_alldata_csv.zip"), self.changed())


class TableOfTheSources(Job):
    """The table of DATA_SOURCES.md is generated from data/sources.json, and the tests that a publication waits for compare the two. On 30 December
    2026 a run committed three new access dates in the registry alone, and no push to the default branch was published until the table followed."""

    TABLE, TYPED = "DATA_SOURCES.md", "\n## Sources not used\n\nNone.\n"

    def cite(self, sid, registry=None):
        """The citation of a source in the registry of the tree, or in the text ``registry``."""
        return self.entry(sid, registry)["cite"]

    def entry(self, sid, registry=None):
        return next(s for s in json.loads(registry or _read(os.path.join(self.repo, "data/sources.json"))) if s["id"] == sid)

    def meanwhile(self, edit, document=lambda text: text, **files):
        """Another commit reaches the default branch while the job is at work: ``edit`` changes the entries of the registry ({id: entry}), the
        table is written again, as whoever edits the registry does, ``document`` changes the text of DATA_SOURCES.md after that, and ``files``
        are written too (``path``: text). Returns what the commit holds of the registry and of DATA_SOURCES.md."""
        other = os.path.join(self.box["top"], "other")
        shutil.rmtree(other, ignore_errors=True)
        subprocess.run(["git", "clone", "-q", self.box["remote"], other], check=True, capture_output=True)
        registry, path = os.path.join(other, "data", "sources.json"), os.path.join(other, self.TABLE)
        entries = json.loads(_read(registry))
        edit({s["id"]: s for s in entries})
        _write(registry, json.dumps(entries, indent=1))
        subprocess.run([sys.executable, "pipeline/common/sources_table.py"], cwd=other, check=True, capture_output=True)
        for rel, text in {self.TABLE: document(_read(path)), **files}.items():
            _write(os.path.join(other, rel), text)
        for cmd in (["add", "-A"], ["-c", "user.name=o", "-c", "user.email=o@example.invalid", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "by hand"],
                    ["push", "-q", "origin", "HEAD:main"]):
            subprocess.run(["git", *cmd], cwd=other, check=True, capture_output=True)
        return {p: _read(os.path.join(other, p)) for p in ("data/sources.json", self.TABLE)}

    def test_a_run_that_changes_a_citation_publishes_the_registry_and_its_table_together(self):
        for sid in (FAO, WNA):
            with self.subTest(source=sid):
                self.month(back_to=self.box["base"])
                before = self.cite(sid)
                self.serve({sid: NEW[sid]})
                self.update()
                now, doc = self.cite(sid), _read(os.path.join(self.repo, self.TABLE))
                self.assertNotEqual(now, before, "the citation follows the reading")
                self.assertIn(f"Citation printed by the atlas: {now} |", doc)
                self.assertNotIn(before, doc)
                self.assertTrue(doc.startswith(DOCUMENT.split(sources_table.START)[0]) and doc.endswith(self.TYPED), "what is written by hand around it stays")
                self.assertEqual(self.finish(), "pushed")
                self.assertLessEqual({"data/sources.json", self.TABLE}, set(self.published()), "in the same commit")
                self.assertEqual(self.cite(sid, self.on_main("data/sources.json")), now)
                r = subprocess.run([sys.executable, "-I", "pipeline/common/sources_table.py", "--check"], cwd=self.repo, capture_output=True, text=True)
                self.assertEqual((r.returncode, r.stdout.strip()), (0, "DATA_SOURCES.md is up to date"), "as the tests of the publication ask it")

    def test_the_lanes_write_the_registry_too_and_its_table_follows(self):
        self.commit(**{"pipeline/cache/baci_flows.csv": served(19, 400)})  # one lane fewer: the guard lets it pass
        self.pend("build-freight")
        self.update()
        self.assertEqual(self.failures(), {})
        self.assertIn("| once a year (19 lanes) |", _read(os.path.join(self.repo, self.TABLE)))

    def test_a_table_left_behind_is_written_again_by_the_next_build_whatever_source_it_is_for(self):
        doc = _read(os.path.join(self.repo, self.TABLE))
        self.commit(**{self.TABLE: doc.replace(self.cite(FAO), "the reading before")})
        self.serve({USDA: NEW[USDA]})
        self.update()
        self.assertEqual(self.finish(), "pushed")
        self.assertIn(self.cite(FAO), self.on_main(self.TABLE))

    def test_a_table_that_cannot_be_written_fails_the_step_that_wrote_the_registry_and_both_are_put_back(self):
        # cut short by a full disk. The sources taken together have no turn: there the step puts its own files back
        self.commit(**{"pipeline/common/sources_table.py": "open('DATA_SOURCES.md', 'w').close()\nraise OSError(28, 'No space left on device')\n"})
        broken = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, check=True, capture_output=True, text=True).stdout.strip()
        why = "exit 1: OSError: [Errno 28] No space left on device"
        for together, failures in ((False, {USDA: f"build-commodities failed on the new files: {why}"}), (True, {"build-commodities": why, "build-profiles": why})):
            with self.subTest(together=together):
                self.month(back_to=broken)
                self.serve({USDA: NEW[USDA]})
                self.update({"together": together})
                self.assertEqual(self.failures(), failures)
                self.assertEqual([p for p in self.changed() if not p.startswith("raw")], [])

    def test_a_newer_commit_that_changed_the_same_row_keeps_its_words_and_the_job_its_citation(self):
        digest, feed = "data/_status/changes.json", "web/public/changes.atom"
        self.commit(**{"pipeline/common/changes.py": DIGEST, digest: "[]", feed: ""})
        self.serve({FAO: NEW[FAO]})
        self.update()
        now = self.cite(FAO)
        subprocess.run([sys.executable, "pipeline/common/changes.py"], cwd=self.repo, check=True)
        self.assertEqual(json.loads(_read(os.path.join(self.repo, digest))), ["New: Crops"])

        def edit(entries):
            entries[FAO]["name"] = "Crops and livestock"
            entries["baci"]["use"] = "The lanes and the routes"
        self.meanwhile(edit, lambda text: text.replace("None.", "One, since today."), **{digest: '["New: prices"]', feed: "New: prices"})
        self.assertEqual(self.finish(), "pushed", "conflicts that the job can settle do not cost the update")
        self.assertEqual(self.failures(), {})
        registry, doc = self.on_main("data/sources.json"), self.on_main(self.TABLE)
        self.assertEqual((self.entry(FAO, registry)["name"], self.cite(FAO, registry), self.entry("baci", registry)["use"]),
                         ("Crops and livestock", now, "The lanes and the routes"))
        row = next(ln for ln in doc.splitlines() if ln.startswith(f"| `{FAO}` |"))
        self.assertTrue("[Crops and livestock]" in row and now in row, "a row that neither of the two commits held")
        self.assertTrue(doc.endswith("One, since today.\n"), "the text written by hand is the newer commit's")
        self.assertEqual((json.loads(self.on_main(digest)), self.on_main(feed)), (["New: Crops and livestock", "New: prices"], "New: Crops and livestock\nNew: prices"),
                         "the digest, which conflicts in the same rebase, is built again on top of the newer one")
        log = subprocess.run(["git", "log", "-2", "--format=%s", "main"], cwd=self.box["remote"], capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertEqual(log, ["data: monthly update of annual sources", "by hand"], "nothing was forced")

    def test_a_conflict_in_the_registry_itself_still_drops_the_update_and_says_so(self):
        self.serve({FAO: NEW[FAO]})
        self.update()
        theirs = self.meanwhile(lambda entries: entries[FAO].update(cite="Typed by hand"))
        self.assertEqual(self.finish(), "recorded")
        self.assertEqual(set(self.failures().values()), {"update not pushed: conflict with a newer commit in data/sources.json"})
        self.assertEqual({p: self.on_main(p) for p in theirs}, theirs, "the newer commit stands as it is")

    def test_a_table_that_cannot_be_rebuilt_on_the_newer_commit_drops_the_update(self):
        self.serve({FAO: NEW[FAO]})
        self.update()
        self.in_step = lambda **_: None  # the newer commit has no place for a table
        theirs = self.meanwhile(lambda entries: entries[FAO].update(name="Crops and livestock"), lambda text: text.replace(sources_table.END, ""))
        self.assertEqual(self.finish(), "recorded")
        self.assertEqual(set(self.failures().values()), {"update not pushed: conflict with a newer commit in DATA_SOURCES.md"})
        self.assertEqual({p: self.on_main(p) for p in theirs}, theirs, "the newer commit stands as it is")


class TimeOfARun(Job):
    def test_a_source_that_does_not_fit_in_what_is_left_keeps_its_previous_version_and_is_recorded(self):
        self.serve({USDA: NEW[USDA], USGS: NEW[USGS]})
        out = self.update({"minutes": {USDA: 150, USGS: 14}})  # 195 minutes at the start, 45 after the first file, 31 after the second
        self.assertEqual(self.ran(), PAGES + CHECKS, "the first source had its 35 minutes; the second needs 40")
        self.assertEqual(self.failures(), {USGS: "not judged, for lack of time: up to 40 min needed, 31 min left of the update step; the previous version is kept, "
                                                 "the next run does it"})
        self.assertNotIn("discards", self.records()[USGS], "it was not refused")
        self.assertEqual([p for p in self.changed() if "usgs" in p or "copper" in p], [])
        self.assertIn(os.path.join("raw", "usda", "psd_alldata_csv.zip"), self.changed())
        self.assertTrue(out.rstrip().endswith("changed: ['usda-psd']"))
        self.finish()
        self.month()
        self.update()
        self.assertEqual(self.failures(), {}, "the next run takes it")
        self.assertIn(os.path.join("raw", "usgs", "MCS2026_Commodities_Data.csv"), self.changed())

    def test_no_download_is_begun_when_its_own_limit_does_not_fit(self):
        self.serve(NEW)
        self.update({"minutes": {USDA: 192}})  # 3 minutes are left after the first file: less than the shortest limit of a reading
        self.assertEqual(self.ran(), [])
        self.assertEqual(self.changed(), [])
        self.assertEqual(sorted(self.failures()), sorted([USDA, USGS, FAO, WNA]))
        self.assertTrue(all(e.startswith("not judged, for lack of time: ") for e in self.failures().values()))

    def test_a_stopped_run_puts_the_turn_in_progress_back_and_the_finish_action_records_that_source(self):
        """The step is stopped as a runner does it: the signal goes to the process of its shell alone. A shell that starts a program and waits for
        it neither passes the signal on nor stops the program."""
        wanted = self.alone(USDA)
        for signum in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(signal=signum.name):
                self.month(back_to=self.box["base"])
                self.serve({USDA: NEW[USDA], USGS: served(20, 100, C07="slow")})
                run = self.started()
                run.send_signal(signum)
                said = run.communicate(timeout=30)[1].decode()
                self.assertNotEqual(run.returncode, 0, "the outcome of the step is a failure")
                self.assertIn(f"signal {int(signum)}", said)
                self.assertEqual(self.tree(), wanted, "the source judged before it is kept")
                self.assertEqual(self.finish(outcome="failure"), "pushed")
                self.assertEqual(list(self.failures()), [USGS])
                self.assertIn("did not finish", self.failures()[USGS])
                self.assertEqual(self.tree(), wanted)


class TimeLimits(unittest.TestCase):
    def test_a_run_never_starts_more_than_the_step_can_hold(self):
        """Every command, reading and check takes its whole limit, everything is pending and every source changed."""
        clock, started = [0], []

        class Turn(contextlib.nullcontext):
            keep = staticmethod(lambda: None)

        def spend(name, minutes):
            clock[0] += minutes
            started.append(name)
            return True
        left = {}
        with mock.patch.multiple(UA, step=lambda name, fn, paths: spend(name, sum(UA.STEP_MIN[c] for c in UA.COMMANDS[name])),
                                 judge=lambda: [] if spend("checks", len(UA.CHECKS) * UA.CHECK_MIN) else [],
                                 read=lambda sid, opts: spend(sid, UA.SOURCE_MIN[sid]), pending=lambda name: name in UA.COMMANDS,
                                 Turn=lambda *a, **k: Turn(Turn()), time=mock.Mock(monotonic=lambda: clock[0] * 60)), \
                mock.patch.multiple(UA.status, begin=mock.DEFAULT, record_failure=lambda sid, error, **k: left.update({sid: error})), \
                contextlib.redirect_stdout(io.StringIO()):
            UA.one_at_a_time(list(UA.SOURCES), None)
        self.assertEqual(started[:1] + started[1:9], ["baci", "build-prices", "build-freight", "build-alerts", "build-customs-monthly", "build-commodities",
                                                      "build-coverage", "build-profiles", "checks"])
        self.assertLessEqual(clock[0], UA.STEP_MINUTES - UA.RESERVE_MIN)
        self.assertEqual({s for s in left if left[s].startswith("not judged, for lack of time")}, set(UA.SOURCES) - {"baci"})

    def test_the_numbers_are_those_of_the_workflow_and_of_the_steps(self):
        step = next(s for s in workflow_steps(Job.WF)[0] if s.get("id") == "update")
        self.assertEqual(int(step["timeout-minutes"]), UA.STEP_MINUTES)
        self.assertEqual({c for cmds in UA.COMMANDS.values() for c in cmds} | {"extract", "rice-forms", "faostat", "wna"}, set(UA.STEP_MIN),
                         "each limit belongs to a build, or to the reading of a source")
        self.assertEqual(set(UA.COMMANDS), set(re.findall(r'chain\.append\(\("(build-[\w-]+)"', inspect.getsource(UA.process))))

    def test_each_step_runs_the_commands_its_time_is_counted_for_and_one_that_holds_the_registry_ends_with_its_table(self):
        ran = {}

        def step(name, fn, paths):
            ran[name] = commands, _ = [], [os.path.relpath(p, ROOT) for p in paths]
            with mock.patch.object(UA, "run", side_effect=lambda cmd, timeout, **k: commands.append((os.path.relpath(cmd[1], ROOT), timeout))):
                fn()
            return True
        with mock.patch.multiple(UA, step=step, pending=lambda name: name in UA.COMMANDS), mock.patch.object(UA.shutil, "which", return_value="node"):
            UA.process({"baci", USGS})
        self.assertEqual(set(ran), set(UA.COMMANDS), "the whole chain")
        for name, (commands, paths) in ran.items():
            with self.subTest(step=name):
                self.assertEqual([limit for _, limit in commands], [UA.STEP_MIN[c] * 60 for c in UA.COMMANDS[name]])
                holds = "data/sources.json" in paths
                self.assertEqual(paths.count("DATA_SOURCES.md"), int(holds), "both are put back when the step fails, or neither is its own")
                self.assertEqual([i for i, (c, _) in enumerate(commands, 1) if c == "pipeline/common/sources_table.py"], [len(commands)] if holds else [])
        self.assertEqual({name for name, (_, paths) in ran.items() if "data/sources.json" in paths}, {"build-freight", "build-commodities", "build-profiles"})


class PutBackDownloads(Job):
    def kept(self):
        """A run that kept a new USDA file, before the finish action."""
        self.serve({USDA: NEW[USDA], USGS: SHORT[USGS]})
        self.update()
        self.assertEqual(_read(os.path.join(self.repo, "raw/usda/psd_csv/psd_alldata.csv")), NEW[USDA])

    def raw(self):
        return {p for p in self.changed() if p.startswith("raw")}

    def test_a_push_that_failed_brings_the_previous_download_back(self):
        for result in ("failed", "recorded", ""):
            with self.subTest(result=result):
                self.month(back_to=self.box["base"])
                self.kept()
                self.assertIn(f"[{USDA}] its new download was dropped with the update: the previous one is back", self.put_back(result))
                self.assertEqual(self.raw(), set())
                self.assertEqual(self.put_back(result), "", "done once")

    def test_a_download_whose_data_were_published_stays(self):
        self.kept()
        held = self.raw()
        self.assertEqual(self.put_back("pushed"), f"[{USDA}] its new download stays: the data on the default branch were built from it\n",
                         "and nothing is said of the source that its turn put back")
        self.assertEqual(self.raw(), held)

    def test_a_push_that_fails_for_good_is_recorded_and_the_next_run_starts_from_the_previous_download(self):
        self.kept()
        hook = os.path.join(self.box["remote"], "hooks", "pre-receive")
        _write(hook, "#!/bin/sh\nread old new ref\ngit log -1 --format=%s $new | grep -q '^data: record an update' || { echo refused; exit 1; }\n")
        os.chmod(hook, 0o755)
        self.addCleanup(os.remove, hook)
        self.assertEqual(self.finish(), "recorded")
        self.assertTrue(all(e.startswith("update not pushed: ") for e in self.failures().values()))
        self.assertEqual(self.changed(), [])

    def test_a_run_that_is_killed_leaves_no_download_that_nothing_judged(self):
        self.serve({USDA: NEW[USDA], USGS: served(20, 100, C07="slow")})
        run = self.started()
        os.killpg(run.pid, signal.SIGKILL)  # the program and the builder it waits for, as a runner ends the processes of a step
        run.communicate(timeout=30)
        self.assertTrue([p for p in self.raw() if "usgs" in p], "the new file stands in raw/, and no exception put it back")
        self.assertEqual(self.finish(outcome="failure"), "pushed")
        self.assertEqual(sorted(self.raw()), sorted(p for p in self.start if p.startswith(os.path.join("raw", "usda"))), "the one that was judged stays")
        self.month()
        self.serve({USGS: NEW[USGS]})
        self.update()
        self.assertEqual(self.failures(), {}, "the next run starts from the previous file and reads the source again")
        self.assertEqual(self.raw(), {p for p in self.start if p.startswith(os.path.join("raw", "usgs"))})

    def test_a_turn_that_cannot_be_put_back_is_recorded_ends_the_run_and_leaves_no_refused_download(self):
        self.serve({USDA: SHORT[USDA], USGS: NEW[USGS]})
        self.update({"full disk": True})
        self.assertEqual(self.failures(), {USDA: "the files of its turn could not be put back: [Errno 28] No space left on device"})
        self.assertEqual(self.records()[USDA]["state"]["sha256"], hashlib.sha256(BASE[USDA].encode()).hexdigest(), "never on record as a success: the records go back first")
        self.assertNotIn(USGS, self.records(), "nothing more is judged on the tree that is left")
        self.assertTrue(self.raw())
        self.assertEqual(self.finish(), "pushed")
        self.assertEqual(self.published(), ["data/_status/log.jsonl", "data/_status/updates.json"], "the final check refuses that tree")
        self.assertEqual(self.changed(), [], "and the refused download goes with it")

    def test_the_step_stands_between_the_finish_action_and_the_upload_and_cannot_turn_the_job_red(self):
        names = [s.get("name") for s in workflow_steps(self.WF)[0]]
        i = names.index(PUT_BACK)
        self.assertEqual((names[i - 1], names[i + 1]), ("Validate, commit, alert", "Keep the downloads for the next run"))
        step = self.step(PUT_BACK)
        self.assertEqual((step["continue-on-error"], step["if"]), ("true", "${{ !cancelled() }}"))
        self.assertIn("        env:\n          RESULT: ${{ steps.finish.outputs.result }}\n        run: " + step["run"], self.WF)

    def test_nothing_happens_away_from_the_job(self):
        with mock.patch.dict(os.environ), mock.patch.object(UA, "RAW", os.path.join(self.repo, "absent")), contextlib.redirect_stdout(io.StringIO()) as out:
            os.environ.pop("RUNNER_TEMP", None)
            UA.put_back_downloads("")
        self.assertEqual(out.getvalue(), "")


class SameRulesInBothPlaces(unittest.TestCase):
    def test_a_turn_puts_back_every_path_that_the_job_commits_except_those_of_the_other_steps(self):
        paths = re.search(r'^\s+paths: "([^"]+)"', Job.WF, re.M).group(1).split()
        self.assertEqual(set(UA.OWNED) | {"data/_status", "web/public/changes.atom"}, set(paths))
        self.assertEqual(len(set(UA.OWNED)), len(UA.OWNED))

    def test_the_folder_of_raw_that_a_source_writes_is_the_one_its_turn_puts_back(self):
        for sid, fn in UA.SOURCES.items():
            if sid == "baci":
                continue  # a new version is installed by hand only, with the sources taken together
            # intl_file() installs a file of the EIA: no source calls it today, and the one that will owes its folder to the table
            text = inspect.getsource(fn) + (inspect.getsource(UA.intl_file) if "intl_file" in fn.__code__.co_names else "")
            self.assertEqual(set(re.findall(r'os\.path\.join\(RAW, "(\w+)"', text)), {UA.RAW_FOLDER[sid]} if sid in UA.RAW_FOLDER else set(), sid)
        self.assertEqual(set(UA.RAW_FOLDER), set(UA.RECORDED_FILE))

    def test_the_two_checks_are_those_of_the_finish_action_in_its_order(self):
        self.assertEqual(tuple(re.findall(r"node web/scripts/([\w-]+\.mjs) >", run_block(Job.ACTION, "Validate data"))), UA.CHECKS)

    def test_the_finding_that_a_record_names_is_chosen_as_the_finish_action_chooses_it(self):
        lines = run_block(Job.ACTION, "Discard invalid data").splitlines()
        rule = [ln for ln in lines if re.match(r'(findings=|first=|\[ -n "\$first" \])', ln)]
        self.assertEqual(len(rule), 3)
        said = re.search(r'discard "\$s" "([^"]*)"', "\n".join(lines)).group(1)
        for case in (["commodities/a.json: $.rows lost 8 of its 20 rows, more than a tenth", "data guard: 1 change(s) refused against the last commit"],
                     ["a line that names nothing", "b.json: Invalid JSON", "2 data error(s) in 9 files"],
                     ["a line that names nothing", "another"], ["x" * 200 + " error"], ["3 data error(s) in 9 files"], []):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                _write(os.path.join(tmp, "data-validation-refused.log"), "".join(ln + "\n" for ln in case))
                r = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", "\n".join([*rule, f'printf %s "{said}"'])], env={**os.environ, "RUNNER_TEMP": tmp},
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(UA.REFUSED + UA.finding(case), r.stdout)

    def test_a_check_that_hangs_or_prints_nothing_has_not_passed(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(UA, "ROOT", tmp), mock.patch.object(UA, "CHECK_MIN", 2 / 60), \
                contextlib.redirect_stdout(io.StringIO()):
            for script, body in zip(UA.CHECKS, ("process.exit(1)", "setTimeout(() => {}, 60000)")):
                _write(os.path.join(tmp, "web", "scripts", script), body)
            if NODE:
                said = UA.judge()
                self.assertEqual([ln.split(": error: ")[0] for ln in said], list(UA.CHECKS))
                self.assertIn("printed nothing", said[0])
                self.assertIn("stopped after", said[1])
            with mock.patch.object(UA.shutil, "which", return_value=None):
                self.assertEqual(UA.judge(), [], "without node the finish action alone judges")

    @unittest.skipUnless(NODE, "node is needed")
    def test_the_log_shows_the_whole_report_of_a_check_that_passes(self):
        """With large moves accepted, the guard says so in its first line and lists up to 30 changes under it."""
        report = ["data guard: 387 large change(s) accepted by hand (DATA_GUARD=off):", *(f"page {i} lost 22 of its 22 rows" for i in range(30))]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(UA, "ROOT", tmp), contextlib.redirect_stdout(io.StringIO()) as out:
            for script, lines in zip(UA.CHECKS, (["data OK"], report)):
                _write(os.path.join(tmp, "web", "scripts", script), f"console.warn({json.dumps(chr(10).join(lines))})")
            self.assertEqual(UA.judge(), [])
        self.assertEqual(out.getvalue().splitlines()[-31:], report)


class TheDocumentsSayWhatTheJobDoes(unittest.TestCase):
    """The numbers, the words and the names that docs/UPDATING.md quotes are read where the job defines them."""

    @classmethod
    def setUpClass(cls):
        cls.guide = _read(os.path.join(ROOT, "docs", "UPDATING.md"))
        i = cls.guide.index("### The monthly job takes its sources one at a time")
        cls.section = " ".join(cls.guide[i: cls.guide.index("\n### ", i + 1)].split())

    def test_the_section_quotes_the_program(self):
        for words in ("(`" + "`, then `".join(UA.CHECKS) + "` against the last commit)", f"({UA.STEP_MINUTES} minutes, {UA.RESERVE_MIN} of them kept for the records)",
                      '"not judged, for lack of time"', f'the step "{PUT_BACK}"', "the artifact `raw-annual` never holds it", "The final check stays",
                      "nothing is rebuilt and nothing is checked"):
            self.assertIn(words, self.section)
        self.assertIn("not judged, for lack of time", str(UA.TimeShort(1, 1)))

    def test_the_table_of_failures_has_a_row_for_each_way_a_source_is_put_back_alone(self):
        refused, broken = [ln for ln in self.guide.splitlines() if ln.startswith("| the monthly job: ")]
        for words in ("a failure of that source alone", "counted apart in `discards`", "the next run reads it again", f'"{DISCARDED}" at once'):
            self.assertIn(words, refused)
        for words in ("`build-coverage` and `build-monthly` apart", "failed on the new files", '"Data update failing: <source>" at once'):
            self.assertIn(words, broken)
        self.assertIn('f"{broken} failed on the new files: ', inspect.getsource(UA.take))

    def test_the_guide_and_the_script_name_every_file_whose_conflict_the_push_settles(self):
        push = _read(os.path.join(ROOT, ".github", "actions", "finish-data-update", "push.sh"))
        rules = re.findall(r"^      ([\w./ |]+)\)$", push[push.index("settle() {"): push.index("rebase_on_tip() {")], re.M)
        settled = [path for rule in rules for path in rule.split(" | ")]
        self.assertEqual(settled, ["data/_status/updates.json", "data/_status/log.jsonl", "data/_status/changes.json", "web/public/changes.atom", "DATA_SOURCES.md"])
        section = self.guide[self.guide.index("## One writer at a time"): self.guide.index("## When something fails")]
        for path in settled:
            self.assertIn(os.path.basename(path), section)
            self.assertIn(os.path.basename(path), push[: push.index("set -u")])

    def test_the_commands_of_a_refresh_by_hand_commit_every_path_that_its_run_writes(self):
        added = re.search(r"^git add (.+)$", self.guide[self.guide.index("### CEPII BACI (once a year, usually January)"):], re.M).group(1).split()
        self.assertEqual([p for p in UA.OWNED if not any(p == a or p.startswith(a + "/") for a in added)], [])

    def test_the_readme_says_what_a_stale_table_costs(self):
        readme = " ".join(_read(os.path.join(ROOT, "README.md")).split())
        self.assertNotIn("a stale table never blocks a release", readme)
        self.assertIn("The Python tests compare the two files, and every publication waits for them: a stale table keeps the site from being published", readme)

    def test_no_text_says_that_a_refusal_costs_the_whole_monthly_update(self):
        for name in ("docs/UPDATING.md", "README.md", "METHODOLOGY.md", "web/scripts/guard-data.mjs", "web/scripts/validate-coverage.mjs"):
            text = " ".join(_read(os.path.join(ROOT, name)).replace("\n *", "\n").split())
            for gone in ("guard refuses the whole update", "discards the whole update of that run", "discard the whole monthly update", "never refuses a whole update"):
                self.assertNotIn(gone, text, name)


if __name__ == "__main__":
    unittest.main()
