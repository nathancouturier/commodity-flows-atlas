"""The monthly customs step (pipeline/trade/update_monthly_trade.py) when it is stopped, when its build is refused, and what the failure says.

  * A step that is stopped while it builds (a signal that main turns into KeyboardInterrupt) leaves the tree it found: the four caches, every monthly file
    and the comparison file are, byte for byte, those of before, no temporary file is left, and nothing was recorded for the sources. Tested as an
    exception (a command that raises KeyboardInterrupt, a call that is stopped) and as a real process stopped with SIGINT, SIGTERM, and SIGINT then SIGTERM.
  * The builder writes each file whole (pipeline/freight/build_lanes_monthly.py, write): stopped at any point it leaves every .json file whole.
  * The step runs the before-and-after guard of the finish action on its own files, with the same DATA_GUARD as the finish step.
  * The failure it records names the first error of the check that refused, not a warning printed before it; a monthly file over the ceiling is refused.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_monthly_step_stops.py"
"""
import copy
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
import types
import unittest
from unittest import mock

try:
    import yaml  # not a dependency of the pipeline: the checks of GitHub have no YAML reader
except ImportError:
    yaml = None

import test_monthly_trade as TMT  # noqa: E402

ROOT, U, STATUS, F, B, MC = TMT.ROOT, TMT.U, TMT.STATUS, TMT.F, TMT.B, TMT.MC
STEP_GROUPS, bytes_of, ENV, load = TMT.STEP_GROUPS, TMT.bytes_of, TMT.ENV, TMT.load
NODE = unittest.skipUnless(TMT.HAS_NODE, "node is not installed: the monthly files are validated with validate-freight.mjs")
SOURCES = (U.SOURCE, U.CENSUS, U.BUILD)


def text(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def steps_as_text(source, job="update"):
    """The steps of ``job`` of a workflow, read as text: no YAML reader is a dependency of the pipeline, and a test that needs one does not run where the
    checks of GitHub run. Each step is {"lines": its own lines, "env": {name: value} of its ``env``, and every plain key of the step with its value as
    written ("true", "40")}; the shape is the one of these workflow files (a step starts with ``      - ``, its keys stand eight spaces in)."""
    lines = source.splitlines()
    start = lines.index(f"  {job}:")
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^  \S", lines[i])), len(lines))
    block = lines[start:end]
    steps, cur, key = [], None, None
    for ln in block[block.index("    steps:") + 1:]:
        if ln.startswith("      - "):
            cur, key = {"lines": [], "env": {}}, None
            steps.append(cur)
            ln = "        " + ln[8:]
        if cur is None:
            continue
        cur["lines"].append(ln)
        if (m := re.match(r"^        ([\w-]+): ?(.*)$", ln)):
            key = m.group(1)
            if key != "env":   # the names of an ``env`` stand on the lines under it
                cur[key] = m.group(2)
        elif key == "env" and (m := re.match(r"^          ([A-Za-z_][A-Za-z0-9_]*): (.*)$", ln)):
            cur["env"][m.group(1)] = m.group(2)
    return steps


class Stopped(TMT.StepSandbox):
    """The step on a temporary tree, and what it may leave: the caches and the monthly files by their digests, the temporary files, the statuses."""

    def setUp(self):
        super().setUp()
        self.signalled = mock.patch.object(U, "signalled", False)
        self.signalled.start()

    def tearDown(self):
        self.signalled.stop()
        super().tearDown()

    def state(self):
        """{relative path: digest} of every file of the cache folder that is not a link (the four caches and the comparison file among them) and of the monthly
        folder, and the names of every entry of both folders: what a stopped step must give back."""
        out = {}
        for folder in (os.path.join(self.tmp, "pipeline", "cache"), self.paths.out):
            for name in sorted(os.listdir(folder)):
                path = os.path.join(folder, name)
                rel = os.path.relpath(path, self.tmp)
                out[rel] = None if os.path.islink(path) else hashlib.sha256(bytes_of(path)).hexdigest()
        return out

    def stray(self):
        """The temporary files anywhere under the tree (its links are not followed), and the files of the monthly folder that are not .json."""
        found = []
        for base, dirs, files in os.walk(self.tmp):
            dirs[:] = [d for d in dirs if d not in ("status", "answers", "work")]
            found += [os.path.relpath(os.path.join(base, f), self.tmp) for f in files if f.endswith(".tmp")]
        found += [f for f in os.listdir(self.paths.out) if not f.endswith(".json")]
        return sorted(found)

    def recorded(self):
        return [s for s in SOURCES if s in STATUS.load()["sources"]]

    def assert_as_before(self, before, what=""):
        now = self.state()
        self.assertEqual(sorted(k for k in set(now) | set(before) if now.get(k) != before.get(k)), [], what)
        self.assertEqual(self.stray(), [], what + ": no temporary file is left")

    def damage(self):
        """What a builder that was stopped leaves: some monthly files half written, one gone, one more, the comparison file broken."""
        names = sorted(n for n in os.listdir(self.paths.out) if n != "index.json")
        for n in names[:4]:
            with open(os.path.join(self.paths.out, n), "w", encoding="utf-8") as f:
                f.write('{"half": ')
        os.remove(os.path.join(self.paths.out, names[5]))
        with open(os.path.join(self.paths.out, "extra.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        with open(self.paths.checks, "w", encoding="utf-8") as f:
            f.write("x")


    def repo(self):
        """Make the temporary tree a repository whose last commit holds the monthly files and a table that is not the step's, and the scripts of the data
        checks: what the finish action compares with."""
        scripts = os.path.join(self.tmp, "web", "scripts")
        for f in os.listdir(os.path.join(ROOT, "web", "scripts")):
            if f.endswith(".mjs") and not f.endswith(".test.mjs"):
                shutil.copy(os.path.join(ROOT, "web", "scripts", f), os.path.join(scripts, f))
        os.symlink(os.path.join(ROOT, "data", "_status"), os.path.join(self.tmp, "data", "_status"))
        other = os.path.join(self.tmp, "data", "other")
        os.makedirs(other)
        with open(os.path.join(other, "table.json"), "w", encoding="utf-8") as f:
            json.dump({"rows": list(range(40))}, f)
        git(self.tmp, "init", "-q", "-b", "main")
        git(self.tmp, "add", "data/freight/lanes-monthly", "data/other")
        git(self.tmp, "commit", "-q", "-m", "base")

    def finish_checks(self):
        v = subprocess.run(["node", "web/scripts/validate-data.mjs"], cwd=self.tmp, capture_output=True, text=True)
        g = subprocess.run(["node", "web/scripts/guard-data.mjs", "data/freight/lanes-monthly"], cwd=self.tmp, capture_output=True, text=True)
        return v, g


@NODE
class TheStepStoppedAsAnException(Stopped):
    """A KeyboardInterrupt, as main turns a signal into one, in each phase of the build: the tree is the one the step found."""

    def stop_after_command(self, n):
        """A step with a month more of answers whose command number ``n`` (1 the builder, 2 the validator, 3 the guard) raises KeyboardInterrupt once it has
        run for real. Returns the commands that ran."""
        real, ran = subprocess.run, []

        def run(argv, **kw):
            result = real(argv, **kw)
            ran.append(argv[1] if len(argv) > 1 else argv[0])
            if len(ran) == n:
                raise KeyboardInterrupt("signal 15")
            return result

        with mock.patch.object(U.subprocess, "run", side_effect=run):
            with self.assertRaises(KeyboardInterrupt):
                self.step(self.answers(extra=1))
        return ran

    def test_a_stop_while_the_builder_runs_leaves_the_tree_as_it_was(self):
        before = self.state()
        self.assertEqual(len(self.stop_after_command(1)), 1)
        self.assert_as_before(before)
        self.assertEqual(self.recorded(), [])

    def test_a_stop_while_the_validator_runs_leaves_the_tree_as_it_was(self):
        before = self.state()
        self.assertEqual(len(self.stop_after_command(2)), 2)
        self.assert_as_before(before)
        self.assertEqual(self.recorded(), [])

    def test_a_stop_while_the_guard_runs_leaves_the_tree_as_it_was(self):
        before = self.state()
        self.assertEqual(len(self.stop_after_command(3)), 3)
        self.assert_as_before(before)
        self.assertEqual(self.recorded(), [])

    def test_the_builder_really_changed_the_files_before_the_stop(self):
        """The proof that the tests above stop a step that had written something: without the put-back the monthly files of a builder that ran are not the
        files of before."""
        before = self.state()
        with mock.patch.object(U, "put_back_monthly"):
            with mock.patch.object(U, "put_back"):
                self.stop_after_command(1)
        self.assertNotEqual(self.state(), before)

    def count_reads(self):
        """How many times the step opens a monthly file for reading in a whole run (it takes the copy twice: run() and build())."""
        real, n = open, [0]

        def counting(path, mode="r", *a, **kw):
            if mode == "rb" and os.path.dirname(os.fspath(path)) == self.paths.out:
                n[0] += 1
            return real(path, mode, *a, **kw)

        with mock.patch.object(U, "open", counting, create=True):
            res, _ = self.step(self.answers(extra=1))
        self.assertTrue(res["built"], res)
        return n[0]

    def test_a_stop_while_the_files_are_copied_aside_leaves_the_tree_alone_nothing_was_changed_yet(self):
        """The copy is taken before the builder runs, once in run() and once in build(): a stop at any of the reads, the first, a middle one or the last of
        either, leaves the tree untouched (the builder never ran), and a stop is not answered by putting back half a copy."""
        total = self.count_reads()
        self.assertEqual(total % 2, 0)
        per = total // 2
        self.assertGreater(per, 10)
        shutil.rmtree(self.tmp)
        for at in (1, per // 2, per, per + 1, per + per // 2, total):
            self.setUp()
            ran = os.path.join(self.tmp, "ran")
            builder = [("builder", [sys.executable, "-c", f"open({ran!r}, 'w').write('x')"])]
            before = self.state()
            real, n = open, [0]

            def stopping(path, mode="r", *a, **kw):
                if mode == "rb" and os.path.dirname(os.fspath(path)) == self.paths.out:
                    n[0] += 1
                    if n[0] == at:
                        raise KeyboardInterrupt("signal 15")
                return real(path, mode, *a, **kw)

            with mock.patch.object(U, "open", stopping, create=True):
                with self.assertRaises(KeyboardInterrupt):
                    self.step(self.answers(extra=1), cmds=builder)
            self.assert_as_before(before, f"stopped at read {at} of {total}")
            if at > per:
                self.assertFalse(os.path.exists(ran), "the builder did not start")
            self.assertEqual(self.recorded(), [])
            self.tearDown()
        self.setUp()

    def test_a_stop_while_the_comparison_file_is_read_aside_leaves_the_tree_alone(self):
        """The last thing the copy takes is the comparison file: a stop there, in build(), changes nothing and is not answered by a put-back from a copy
        that lacks it."""
        before = self.state()
        calls = []
        real = U.snapshot_monthly

        def snapshot(paths):
            calls.append(1)
            if len(calls) == 2:
                with mock.patch.object(U, "slurp", side_effect=KeyboardInterrupt("signal 2")):
                    return real(paths)
            return real(paths)

        with mock.patch.object(U, "snapshot_monthly", snapshot):
            with self.assertRaises(KeyboardInterrupt):
                self.step(self.answers(extra=1))
        self.assertEqual(len(calls), 2)
        self.assert_as_before(before)

    def test_a_stop_while_the_files_are_put_back_after_a_failed_build_leaves_every_file_back_and_whole(self):
        """The builder fails after it damaged the folder; a stop at the n-th replacement of the put-back (every n, the caches' too) is finished by run():
        the tree is the one before, no temporary file is left, no file is ever half written."""
        broken = [("builder", [sys.executable, "-c", "import sys; sys.exit(3)"])]
        counted = {"n": 0, "inside": False}
        real_replace = os.replace
        wrapped = {name: getattr(U, name) for name in ("put_back_monthly", "put_back")}

        def inside(name):
            def call(*a, **kw):
                counted["inside"] = True
                try:
                    return wrapped[name](*a, **kw)
                finally:
                    counted["inside"] = False
            return call

        def run_once(stop_at):
            counted["n"] = 0
            before = self.state()

            def replace(src, dst):
                if counted["inside"]:
                    counted["n"] += 1
                    if counted["n"] == stop_at:
                        raise KeyboardInterrupt("signal 15")
                return real_replace(src, dst)

            def corrupting(argv, **kw):
                self.damage()
                return subprocess.CompletedProcess(argv, 3, "", "builder: broken")

            with mock.patch.object(U, "put_back_monthly", inside("put_back_monthly")), mock.patch.object(U, "put_back", inside("put_back")), \
                    mock.patch.object(os, "replace", replace), mock.patch.object(U.subprocess, "run", corrupting):
                if stop_at:
                    with self.assertRaises(KeyboardInterrupt):
                        self.step(self.answers(extra=1), cmds=broken)
                else:
                    res, _ = self.step(self.answers(extra=1), cmds=broken)
                    self.assertFalse(res["built"])
            return before

        before = run_once(0)
        self.assert_as_before(before, "no stop")
        total = counted["n"]
        self.assertGreaterEqual(total, 6, "the put-back replaces the damaged monthly files, the comparison file and the caches")
        shutil.rmtree(self.tmp)
        for at in range(1, total + 1):
            self.setUp()
            before = run_once(at)
            self.assert_as_before(before, f"stopped at replacement {at} of {total}")
            self.assertEqual(self.recorded(), [])
            self.tearDown()
        self.setUp()

    def test_a_signal_that_comes_while_the_files_are_put_back_does_not_cut_the_put_back_short(self):
        """The first signal ends the builder; every replacement of the put-back then receives another signal (the handler is called as the runner's SIGTERM
        would call it): none raises, and the tree is the one before."""
        before = self.state()
        real_replace = os.replace
        late = []

        def replace(src, dst):
            if U.signalled:
                late.append(dst)
                U.stop_on_signal(signal.SIGTERM, None)
            return real_replace(src, dst)

        def first_signal(argv, **kw):
            self.damage()
            U.stop_on_signal(signal.SIGINT, None)

        with mock.patch.object(os, "replace", replace), mock.patch.object(U.subprocess, "run", first_signal):
            with self.assertRaises(KeyboardInterrupt):
                self.step(self.answers(extra=1))
        self.assertGreaterEqual(len(late), 6, "the put-back replaced files while later signals came")
        self.assert_as_before(before)

    def test_the_handler_raises_for_the_first_signal_and_ignores_the_later_ones(self):
        with self.assertRaises(KeyboardInterrupt):
            U.stop_on_signal(signal.SIGINT, None)
        for later in (signal.SIGTERM, signal.SIGINT):
            try:
                self.assertIsNone(U.stop_on_signal(later, None))
            except KeyboardInterrupt:
                self.fail("a later signal raised")

    def test_a_stop_after_the_build_succeeded_gives_the_files_back_too(self):
        """A signal that comes after a good build, while the step records its results, must not leave monthly files that the caches (put back by run())
        were not read into."""
        before = self.state()
        with mock.patch.object(U, "settle", side_effect=KeyboardInterrupt("signal 15")):
            with self.assertRaises(KeyboardInterrupt):
                self.step(self.answers(extra=1))
        self.assert_as_before(before)

    def damaging(self, raises=None):
        """A replacement for subprocess.run that damages what a builder writes (monthly files, the index among them, one gone, one added, the comparison
        file) and then raises ``raises``, or fails with exit 3."""
        def run(argv, **kw):
            self.damage()
            last = sorted(n for n in os.listdir(self.paths.out) if n.endswith(".json"))[-1]
            for name in ("index.json", last):   # the index, and the file that comes last by name
                with open(os.path.join(self.paths.out, name), "w", encoding="utf-8") as f:
                    f.write('{"half": ')
            if raises:
                raise raises
            return subprocess.CompletedProcess(argv, 3, "", "boom")
        return run

    def test_build_on_its_own_puts_the_files_back_when_it_is_stopped_and_lets_the_stop_through(self):
        """build() is called without run(), whose own put-back would hide a missing one: a KeyboardInterrupt reaches the caller and the monthly files and
        the comparison file are back."""
        before = self.state()
        with mock.patch.object(U.subprocess, "run", self.damaging(KeyboardInterrupt("signal 15"))):
            with self.assertRaises(KeyboardInterrupt):
                U.build(self.paths)
        self.assert_as_before(before)

    def test_the_put_back_writes_the_index_after_the_files_it_names(self):
        """The monthly files go back one at a time, the index last: a stop part way leaves an index that names only files that are whole."""
        before = self.state()
        names, real = [], U.replace_whole

        def recording(path, data):
            names.append(os.path.relpath(path, self.paths.out) if os.path.dirname(path) == self.paths.out else None)
            return real(path, data)

        with mock.patch.object(U, "replace_whole", recording), mock.patch.object(U.subprocess, "run", self.damaging()):
            built, why = U.build(self.paths)
        self.assertFalse(built, why)
        self.assert_as_before(before)
        monthly = [n for n in names if n]
        self.assertGreater(len(monthly), 3, "the files the builder damaged were replaced")
        self.assertIn("index.json", monthly)
        self.assertTrue(any(n > "index.json" for n in monthly), "a file that sorts after the index was replaced too, so a put-back by name would put the index before it")
        self.assertEqual(monthly[-1], "index.json", monthly)

    def test_an_ordinary_failure_still_puts_everything_back_and_comes_back_with_a_message(self):
        before = self.state()
        bad = [("builder", [sys.executable, "-c", "import sys; sys.exit(3)"])]
        with mock.patch.object(U.subprocess, "run", lambda argv, **kw: (self.damage(), subprocess.CompletedProcess(argv, 3, "", "boom"))[1]):
            res, _ = self.step(self.answers(extra=1), cmds=bad)
        self.assertFalse(res["built"])
        self.assertIn("exit 3: boom", res["build_message"])
        self.assert_as_before(before)

    def test_a_temporary_file_of_a_killed_run_is_not_one_of_the_monthly_files_and_is_gone_after_a_failed_build(self):
        """snapshot_monthly leaves out a name that ends in .tmp, so that the put-back after a failed build removes such a file instead of keeping it: a file
        `<group>.json.tmp` planted in the folder of the monthly files is not in the folder afterwards, and every .json file has the bytes it had."""
        leftover = os.path.join(self.paths.out, "crude-oil.json.tmp")
        with open(leftover, "w", encoding="utf-8") as f:
            f.write('{"half": ')
        files, _ = U.snapshot_monthly(self.paths)
        self.assertNotIn("crude-oil.json.tmp", files)
        self.assertIn("crude-oil.json", files)
        names = sorted(n for n in os.listdir(self.paths.out) if n.endswith(".json"))
        before = {n: bytes_of(os.path.join(self.paths.out, n)) for n in names}
        bad = [("builder", [sys.executable, "-c", "import sys; sys.exit(3)"])]
        res, _ = self.step(self.answers(extra=1), cmds=bad)
        self.assertFalse(res["built"])
        self.assertIn("exit 3", res["build_message"])
        self.assertFalse(os.path.exists(leftover), "the temporary file of the killed run is removed with the build that was put back")
        self.assertEqual(sorted(os.listdir(self.paths.out)), names)
        self.assertEqual([n for n in names if bytes_of(os.path.join(self.paths.out, n)) != before[n]], [], "every .json file has the bytes it had")


@NODE
class TheStepStoppedAsAProcess(Stopped):
    """The step as a child process on a temporary tree, with the answers of Eurostat held in memory and commands that wait: stopped with SIGINT, with SIGTERM,
    and with SIGINT and then SIGTERM a moment later (the put-back is slowed down so that the second signal comes while it runs)."""

    def child(self, commands):
        answers = {c: a for c, a in self.answers(extra=1).items()}
        adir = os.path.join(self.tmp, "answers")
        os.makedirs(adir)
        os.makedirs(self.status_dir, exist_ok=True)   # the journal of begun sources is written in it
        for code, doc in answers.items():
            with open(os.path.join(adir, f"{code}.json"), "w", encoding="utf-8") as f:
                json.dump(doc, f)
        with open(os.path.join(adir, "robots.txt"), "w", encoding="utf-8") as f:
            f.write(TMT.ROBOTS_TEXT)
        self.mark = os.path.join(self.tmp, "waiting")
        script = os.path.join(self.tmp, "child.py")
        out, checks = self.paths.out, self.paths.checks
        modify = (f"import os\nout = {out!r}\nnames = sorted(n for n in os.listdir(out) if n != 'index.json')\n"
                  "for n in names[:4]:\n    open(os.path.join(out, n), 'w').write('{\"half\": ')\n"
                  "os.remove(os.path.join(out, names[5]))\nopen(os.path.join(out, 'extra.json'), 'w').write('{}')\n"
                  f"open({checks!r}, 'w').write('x')\n")
        wait = f"import time\nopen({self.mark!r}, 'w').write('x')\nfor _ in range(600):\n    time.sleep(0.1)\n"
        code = {"modify": modify, "wait": wait, "ok": "pass", "modify_wait": modify + wait}
        labels = ("build_lanes_monthly.py", "validate-freight.mjs", "guard-data.mjs")
        cmds = [(labels[i], [sys.executable, "-c", code[kind]]) for i, kind in enumerate(commands)]
        with open(script, "w", encoding="utf-8") as f:
            f.write("import json, os, re, sys\n"
                    f"sys.path[:0] = {[os.path.join(ROOT, 'pipeline'), os.path.join(ROOT, 'pipeline', 'trade')]!r}\n"
                    "import update_monthly_trade as U\nfrom common import status as STATUS\n"
                    f"STATUS.UPDATES, STATUS.LOG, STATUS.JOURNAL = {STATUS.UPDATES!r}, {STATUS.LOG!r}, {STATUS.JOURNAL!r}\n"
                    "if os.environ.get('SLOW_REPLACE'):\n    import time\n    real = os.replace\n"
                    "    def slow(a, b):\n        time.sleep(float(os.environ['SLOW_REPLACE']))\n        return real(a, b)\n    os.replace = slow\n"
                    f"adir = {adir!r}\n"
                    "answers = {f[:-5]: json.load(open(os.path.join(adir, f))) for f in os.listdir(adir) if f.endswith('.json')}\n"
                    "robots = open(os.path.join(adir, 'robots.txt')).read()\n"
                    "def get_text(url, **kw):\n    return robots\n"
                    "def get_json(url, **kw):\n    return answers[re.search(r'product=(\\d+)', url).group(1)]\n"
                    f"U.main([], paths=U.Paths({self.tmp!r}), groups={STEP_GROUPS!r}, get_text=get_text, get_json=get_json, read='2027-01-15', "
                    f"with_census=False, cmds={cmds!r})\n")
        return script

    def stopped_with(self, commands, signals, slow=False):
        script = self.child(commands)
        before = self.state()
        env = dict(os.environ, **({"SLOW_REPLACE": "0.25"} if slow else {}))
        proc = subprocess.Popen([sys.executable, "-I", script], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=env)
        try:
            for _ in range(1200):
                if os.path.exists(self.mark) or proc.poll() is not None:
                    break
                time.sleep(0.1)
            self.assertTrue(os.path.exists(self.mark), "the step reached the command that waits: " + (proc.stderr.read().decode()[-800:] if proc.poll() is not None else ""))
            self.assertNotEqual(self.state(), before, "the step had changed the tree (the caches, the monthly files) before the signal")
            for i, signum in enumerate(signals):
                if i:
                    time.sleep(0.3)
                if proc.poll() is None:
                    proc.send_signal(signum)
            proc.wait(timeout=90)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            error = proc.stderr.read().decode()
            proc.stderr.close()
        self.assertNotEqual(proc.returncode, 0, "the process ends with an error, so that the workflow sees a step that was stopped")
        self.assert_as_before(before, error[-500:])
        self.assertEqual(self.recorded(), [], "nothing is recorded for the sources: the finish action records them")
        return error

    PHASES = {"the builder": ("modify_wait",), "the validator": ("modify", "modify_wait"), "the guard": ("modify", "ok", "modify_wait")}

    def test_every_phase_against_every_signal(self):
        for phase, commands in self.PHASES.items():
            for label, signals, slow in (("SIGINT", (signal.SIGINT,), False), ("SIGTERM", (signal.SIGTERM,), False),
                                         ("SIGINT then SIGTERM", (signal.SIGINT, signal.SIGTERM), True)):
                with self.subTest(phase=phase, signal=label):
                    shutil.rmtree(os.path.join(self.tmp, "answers"), ignore_errors=True)
                    if os.path.exists(os.path.join(self.tmp, "waiting")):
                        os.remove(os.path.join(self.tmp, "waiting"))
                    self.stopped_with(commands, signals, slow)

    def test_the_finish_action_records_the_three_sources_of_a_stopped_step(self):
        """The workflow's line names the three sources the step records; the finish action's call records as failed those the step began and did not end."""
        wf = text(".github", "workflows", "update-annual.yml")
        line = next(ln.strip() for ln in re.search(r"steps: \|\n((?:\s+\$\{\{.*\n)+)", wf).group(1).split("\n") if "steps.monthly.outcome" in ln)
        names = re.sub(r"^\$\{\{[^}]*\}\}\s*", "", line).split()
        self.assertEqual([n.lstrip("?") for n in names], list(SOURCES), "the names of the line are the ones the script records")
        self.stopped_with(("modify_wait",), (signal.SIGTERM,))
        got = STATUS.interrupted("1970-01-01T00:00:00Z", names, "update step did not finish (outcome: cancelled)")
        self.assertEqual(sorted(got), sorted([U.SOURCE, U.BUILD]), "the sources begun and not ended: the reading and the build (the census step was not asked for)")
        for name in got:
            self.assertEqual(STATUS.get(name)["consecutive_failures"], 1)


class TheBuilderWritesEachFileWhole(unittest.TestCase):
    """build_lanes_monthly.write: every file through a temporary file and os.replace, the index after the files it names, a temporary file of an earlier run
    removed, and the same bytes as before."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        TMT.step_tree(cls.tmp)
        cls.result = B.build(cls.tmp)
        cls.tracked = {n: bytes_of(os.path.join(TMT.OUT, n)) for n in os.listdir(TMT.OUT)}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.work = tempfile.mkdtemp()
        self.out, self.checks = os.path.join(self.work, "lanes-monthly"), os.path.join(self.work, "monthly_trade_checks.json")

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def earlier(self):
        """A folder of earlier files: the tracked ones with a space more at the end (whole documents of other bytes), one file of a group that is no more,
        and a comparison file."""
        os.makedirs(self.out)
        for name, data in self.tracked.items():
            with open(os.path.join(self.out, name), "wb") as f:
                f.write(data + b" ")
        with open(os.path.join(self.out, "gone.json"), "w", encoding="utf-8") as f:
            f.write('{"group": "gone"}')
        with open(self.checks, "w", encoding="utf-8") as f:
            f.write('{"earlier": true}')

    def test_the_bytes_written_are_the_bytes_of_the_tracked_files(self):
        B.write(self.result, self.out, self.checks)
        self.assertEqual(sorted(os.listdir(self.out)), sorted(self.tracked))
        for name, data in self.tracked.items():
            self.assertEqual(bytes_of(os.path.join(self.out, name)), data, name)
        self.assertEqual(bytes_of(self.checks), bytes_of(TMT.CHECKS))

    def test_the_rebuild_check_writes_nothing_in_the_tree_and_passes(self):
        before = {n: bytes_of(os.path.join(self.tmp, "data", "freight", "lanes-monthly", n)) for n in os.listdir(os.path.join(self.tmp, "data", "freight", "lanes-monthly"))}
        listing = sorted(os.listdir(os.path.join(self.tmp, "pipeline", "cache")))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"), "--check", "--root", self.tmp],
                           capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual({n: bytes_of(os.path.join(self.tmp, "data", "freight", "lanes-monthly", n)) for n in os.listdir(os.path.join(self.tmp, "data", "freight", "lanes-monthly"))}, before)
        self.assertEqual(sorted(os.listdir(os.path.join(self.tmp, "pipeline", "cache"))), listing)

    def replaced(self):
        """The (source, destination) of every os.replace of a write, and what the write left."""
        calls, real = [], os.replace

        def spy(src, dst):
            calls.append((os.path.basename(src), os.path.basename(dst)))
            return real(src, dst)

        with mock.patch.object(os, "replace", spy):
            B.write(self.result, self.out, self.checks)
        return calls

    def test_every_file_goes_through_a_temporary_file_that_is_not_json_and_the_index_comes_after_its_files(self):
        self.earlier()
        calls = self.replaced()
        self.assertEqual(len(calls), len(self.result["files"]) + 1, "every group file, the index and the comparison file")
        for src, dst in calls:
            self.assertTrue(src.endswith(".tmp"), src)
            self.assertFalse(src.endswith(".json"), "a temporary file is never named like a file the validators read")
            self.assertEqual(src, dst + ".tmp")
        names = [dst for _, dst in calls]
        self.assertEqual(names.index("index.json"), len(self.result["files"]) - 1, "the index is written after the group files it names")
        self.assertEqual(names[-1], "monthly_trade_checks.json")
        self.assertNotIn("gone.json", os.listdir(self.out), "the file of a group that is no more is removed")

    def test_a_write_stopped_at_any_replacement_leaves_every_json_file_whole_the_earlier_or_the_new(self):
        total = len(self.result["files"]) + 1
        new = {n: t.encode("utf-8") for n, t in self.result["files"].items()}
        for at in range(1, total + 1):
            shutil.rmtree(self.work)
            self.setUp()
            self.earlier()
            old = {n: bytes_of(os.path.join(self.out, n)) for n in os.listdir(self.out)}
            n, real = [0], os.replace

            def stopping(src, dst):
                n[0] += 1
                if n[0] == at:
                    raise OSError("stopped")
                return real(src, dst)

            with mock.patch.object(os, "replace", stopping):
                with self.assertRaises(OSError):
                    B.write(self.result, self.out, self.checks)
            for name in os.listdir(self.out):
                if not name.endswith(".json"):
                    continue
                data = bytes_of(os.path.join(self.out, name))
                json.loads(data)
                self.assertTrue(data == old.get(name) or data == new.get(name), f"stopped at {at}: {name} is neither the earlier nor the new file")
            self.assertEqual({k for k in old if k.endswith(".json")} - set(os.listdir(self.out)), set(), f"stopped at {at}: no earlier file is gone")
            json.loads(bytes_of(self.checks)) if bytes_of(self.checks).startswith(b"{") else None

    def test_a_temporary_file_left_by_a_run_that_was_killed_is_removed_by_the_next_write(self):
        self.earlier()
        for path in (os.path.join(self.out, "crude-oil.json.tmp"), os.path.join(self.out, "index.json.tmp"), os.path.join(self.out, "a-group-that-is-no-more.json.tmp"),
                     self.checks + ".tmp"):
            with open(path, "w", encoding="utf-8") as f:
                f.write("{half")
        B.write(self.result, self.out, self.checks)
        self.assertEqual([n for n in os.listdir(self.out) if not n.endswith(".json")], [])
        self.assertFalse(os.path.exists(self.checks + ".tmp"))
        self.assertEqual(sorted(os.listdir(self.out)), sorted(self.tracked))


def git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=step", "-c", "user.email=", "-c", "commit.gpgsign=false", *args], cwd=repo, capture_output=True, text=True, check=True)


@NODE
class TheStepRunsTheGuard(Stopped):
    """The step judges its own monthly files with the before-and-after guard of the finish action, against the last commit of the tree it runs in."""

    def lost_reporter(self):
        """(code, Eurostat reporter, atlas reporter) of one reporter of the crude-oil code that the reader of Eurostat accepts as missing (the series it
        loses stay under the share the reader allows) and that has lane series in the last commit's file: the answer for the code without it."""
        (code,) = [r["code"] for r in U.make_plan(self.paths, ["crude-oil"])[0]]
        rows = self.cache.rows[code]
        old = F.series_totals(rows)
        doc = load(os.path.join(TMT.OUT, "crude-oil.json"))
        have = {s["r"] for s in doc["series"] if s["f"] == "M" and s["r"] != MC.BLOC}
        best = None
        for rep in self.cache.meta["reporters"][code]:
            atlas = MC.reporter_atlas(rep)
            if atlas not in have:
                continue
            ok, _ = F.not_fewer(F.series_totals([r for r in rows if r[1] != rep]), old)
            lost = sum(1 for k in old if k[0] == rep)
            if ok and (best is None or lost < best[0]):
                best = (lost, code, rep, atlas)
        self.assertIsNotNone(best, "a reporter of the code can be lost without the reader refusing the answer")
        return best[1:]

    def answers_without(self, code, rep):
        meta = copy.deepcopy(self.cache.meta)
        meta["reporters"][code] = [r for r in meta["reporters"][code] if r != rep]
        shim = types.SimpleNamespace(rows={code: [r for r in self.cache.rows[code] if r[1] != rep]}, meta=meta)
        answers = self.answers(extra=1)
        answers[code] = TMT.reencode(shim, code, extra=1)
        return answers

    def test_a_reading_that_loses_one_reporter_of_one_code_is_refused_by_the_step_itself(self):
        self.repo()
        code, rep, atlas = self.lost_reporter()
        before = self.state()
        res, _ = self.step(self.answers_without(code, rep))
        self.assertEqual(res["refused"], [], "the reader of Eurostat accepts the answer: the code lost fewer series than it allows")
        self.assertEqual([o["status"] for o in res["outcomes"] if o["code"] == code], ["read"])
        self.assertIs(res["built"], False, res["build_message"])
        self.assertTrue(res["build_message"].startswith("guard-data.mjs exit 1: freight/lanes-monthly/crude-oil.json:"), res["build_message"])
        self.assertIn("lane series of the last commit are gone", res["build_message"])
        self.assert_as_before(before)
        b = self.entry(U.BUILD)
        self.assertEqual((b["consecutive_failures"], b["alert_after"]), (1, 1))
        self.assertTrue(b["last_error"].startswith("guard-data.mjs exit 1: freight/lanes-monthly/crude-oil.json:"))
        self.assertTrue(b["last_error"].endswith("; the new reading is set aside"))
        self.assertEqual((self.entry(U.SOURCE)["consecutive_failures"], self.entry(U.SOURCE)["last_error"]), (0, None), "no failure for the reading")
        self.assertEqual(sorted(STATUS.failing()), [U.BUILD], "one failure, the build's: no other source of the job is touched")
        # the checks of the finish action meet the tree the step left, and pass
        v, g = self.finish_checks()
        self.assertEqual((v.returncode, g.returncode), (0, 0), v.stdout + v.stderr + g.stdout + g.stderr)

    def test_the_same_reading_is_kept_when_the_move_is_accepted_by_hand(self):
        self.repo()
        code, rep, atlas = self.lost_reporter()
        with mock.patch.dict(os.environ, {"DATA_GUARD": "off"}):
            res, _ = self.step(self.answers_without(code, rep))
        self.assertTrue(res["built"], res["build_message"])
        self.assertEqual(self.entry(U.BUILD)["consecutive_failures"], 0)
        note = self.entry(U.BUILD)["last_error"]
        self.assertIsNone(note)
        kept ={s["r"] for s in load(os.path.join(self.paths.out, "crude-oil.json"))["series"] if s["f"] == "M"}
        self.assertNotIn(atlas, kept, "the build was kept: the reporter's series are gone")
        g = subprocess.run(["node", "web/scripts/guard-data.mjs", "data/freight/lanes-monthly"], cwd=self.tmp, capture_output=True, text=True, env=dict(os.environ, DATA_GUARD="off"))
        self.assertEqual(g.returncode, 0)
        self.assertIn("accepted by hand (DATA_GUARD=off)", g.stderr)

    def test_a_month_more_a_revised_month_and_a_new_base_year_pass_through_the_step(self):
        self.repo()
        res, _ = self.step(self.answers(extra=1))
        self.assertTrue(res["built"], res["build_message"])
        v, g = self.finish_checks()
        self.assertEqual((v.returncode, g.returncode), (0, 0), v.stdout + v.stderr + g.stdout + g.stderr)
        # a revised month: every figure of the code moves by a few per cent, the months stay
        self.tearDown()
        self.setUp()
        self.repo()
        res, _ = self.step(self.answers(factor=1.05))
        self.assertTrue(res["built"], res["build_message"])
        v, g = self.finish_checks()
        self.assertEqual((v.returncode, g.returncode), (0, 0), v.stdout + v.stderr + g.stdout + g.stderr)

    def test_a_new_base_year_of_the_lane_files_passes_through_the_step(self):
        tracked = os.path.join(ROOT, "data", "freight", "lanes-monthly")
        group = next(n[:-5] for n in sorted(os.listdir(tracked)) if n != "index.json" and not any(r["r"] in ("USA", "IND") for r in load(os.path.join(tracked, n))["reporters"]))
        lanes = os.path.join(self.tmp, "data", "freight", "lanes")
        os.remove(lanes)
        os.makedirs(lanes)
        for name in os.listdir(os.path.join(ROOT, "data", "freight", "lanes")):
            src, dst = os.path.join(ROOT, "data", "freight", "lanes", name), os.path.join(lanes, name)
            if name == f"{group}.json":
                doc = load(src)
                doc["y"] += 1
                TMT.dump_json(dst, doc)
            else:
                os.symlink(src, dst)
        self.repo()
        res, _ = self.step(self.answers(extra=1))
        self.assertTrue(res["built"], res["build_message"])
        self.assertEqual(load(os.path.join(self.paths.out, f"{group}.json"))["base"], load(os.path.join(lanes, f"{group}.json"))["y"])
        v, g = self.finish_checks()
        self.assertEqual((v.returncode, g.returncode), (0, 0), v.stdout + v.stderr + g.stdout + g.stderr)

    def test_the_guard_judges_the_folder_of_the_step_and_no_other_file(self):
        """A table of another step that lost more than a tenth of its rows would be refused by the guard run on every path; the step does not hold it
        against its own build."""
        self.repo()
        with open(os.path.join(self.tmp, "data", "other", "table.json"), "w", encoding="utf-8") as f:
            json.dump({"rows": list(range(5))}, f)
        whole = subprocess.run(["node", "web/scripts/guard-data.mjs", "data"], cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(whole.returncode, 1, "the setup is a table that the guard refuses when it judges every path")
        res, _ = self.step(self.answers(extra=1))
        self.assertTrue(res["built"], res["build_message"])
        argv = U.commands(self.paths)[2][1]
        self.assertEqual(argv[-1], os.path.join("data", "freight", "lanes-monthly"))

    def test_a_tree_with_no_git_builds_as_before(self):
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".git")))
        res, _ = self.step(self.answers(extra=1))
        self.assertTrue(res["built"], res["build_message"])
        self.assertEqual(self.entry(U.BUILD)["consecutive_failures"], 0)

    def test_the_guard_is_the_third_command_with_the_time_limit_of_the_others(self):
        cmds = U.commands(self.paths)
        self.assertEqual([label for label, _ in cmds], ["build_lanes_monthly.py", "validate-freight.mjs", "guard-data.mjs"])
        self.assertEqual(cmds[2][1][1:], [self.paths.guard, os.path.join("data", "freight", "lanes-monthly")])
        slow = [("builder", [sys.executable, "-c", "pass"]), ("validate-freight.mjs", [sys.executable, "-c", "pass"]),
                ("guard-data.mjs", [sys.executable, "-c", "import time; time.sleep(30)"])]
        before = self.state()
        res, _ = self.step(self.answers(extra=1), cmds=slow, timeout=1)
        self.assertIs(res["built"], False)
        self.assertIn("guard-data.mjs timed out after 1 s", res["build_message"])
        self.assert_as_before(before)

    def test_the_verdict_of_the_step_is_the_verdict_of_the_finish_action_on_the_same_files(self):
        """The first finding the step records for its refused build is the first finding the guard of the finish action prints on the same files: the
        reading is built once with the guard off (kept, as an accepted move is) and the guard is then run as the finish action runs it."""
        self.repo()
        code, rep, atlas = self.lost_reporter()
        answers = self.answers_without(code, rep)
        res, _ = self.step(answers)
        self.assertIs(res["built"], False)
        refused = res["build_message"]
        self.tearDown()
        self.setUp()
        self.repo()
        with mock.patch.dict(os.environ, {"DATA_GUARD": "off"}):
            res, _ = self.step(answers)
        self.assertTrue(res["built"], res["build_message"])
        env = {k: v for k, v in os.environ.items() if k != "DATA_GUARD"}
        g = subprocess.run(["node", "web/scripts/guard-data.mjs", "data/freight/lanes-monthly"], cwd=self.tmp, capture_output=True, text=True, env=env)
        self.assertEqual(g.returncode, 1)
        self.assertEqual(refused.split(": ", 1)[0], "guard-data.mjs exit 1")
        self.assertEqual(refused.split(": ", 1)[1], g.stderr.strip().splitlines()[0][:len(refused.split(": ", 1)[1])])


@NODE
class TheMessageOfAFailedCheck(Stopped):
    """The reason the step records for a check that refused is the first error that check lists, never a warning that it prints before."""

    def run_validator(self, script=None):
        return subprocess.run(["node", script or self.paths.validator, self.paths.data], cwd=self.tmp, capture_output=True, text=True)

    def corrupt(self, name="crude-oil.json"):
        path = os.path.join(self.paths.out, name)
        doc = load(path)
        doc["u"] = "t"
        TMT.dump_json(path, doc)

    def test_a_run_that_passes_prints_no_warning_and_a_refused_one_opens_on_its_error(self):
        """The one standing warning, on the lane ports with no source page, is an error since the ports of the lanes were read one by one: a run that passes says OK
        and nothing else, and the validator still ends in its errors."""
        ok = self.run_validator()
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(ok.stderr.strip(), "")
        self.assertEqual(ok.stdout.strip(), "freight OK")
        self.corrupt()
        bad = self.run_validator()
        self.assertEqual(bad.returncode, 1)
        lines = bad.stderr.strip().splitlines()
        self.assertTrue(lines[0].startswith("freight/lanes-monthly/crude-oil.json: u is"), lines[0])
        self.assertFalse(any("lane ports" in ln for ln in lines), bad.stderr[-500:])

    def test_a_warning_that_a_later_check_prints_does_not_come_first_either(self):
        source = text("web", "scripts", "validate-freight.mjs")
        marker = "export function validateFreight("
        i = source.index(marker)
        j = source.index("{\n", i) + 2
        later = source[:j] + "  console.warn('freight: a warning of a check that does not exist yet');\n" + source[j:]
        script = os.path.join(self.tmp, "web", "scripts", "validate-freight-with-a-warning.mjs")
        with open(script, "w", encoding="utf-8") as f:
            f.write(later)
        self.corrupt()
        bad = self.run_validator(script)
        self.assertEqual(bad.returncode, 1)
        lines = bad.stderr.strip().splitlines()
        self.assertTrue(lines[0].startswith("freight/lanes-monthly/crude-oil.json:"), lines[0])
        self.assertTrue(any("a warning of a check that does not exist yet" in ln for ln in lines))

    def test_validate_data_passes_and_prints_no_warning_on_the_lane_ports(self):
        data = os.path.join(ROOT, "data")
        v = subprocess.run(["node", os.path.join(ROOT, "web", "scripts", "validate-data.mjs")], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(v.returncode, 0, v.stderr[-500:])
        self.assertNotIn("lane ports", v.stderr)
        self.assertTrue(os.path.isdir(data))

    def test_the_step_records_the_first_error_of_the_validator_and_not_its_warning(self):
        before = self.state()
        corrupt = ("corrupt", [sys.executable, "-c", "import json, os; p = os.path.join(%r, 'crude-oil.json'); d = json.load(open(p)); d['u'] = 't'; json.dump(d, open(p, 'w'))" % self.paths.out])
        base = U.commands(self.paths)
        res, _ = self.step(self.answers(extra=1), cmds=[base[0], corrupt, base[1], base[2]])
        self.assertIs(res["built"], False)
        self.assertTrue(res["build_message"].startswith("validate-freight.mjs exit 1: freight/lanes-monthly/crude-oil.json: u is"), res["build_message"])
        self.assertNotIn("lane ports", res["build_message"])
        self.assertTrue(self.entry(U.BUILD)["last_error"].startswith("validate-freight.mjs exit 1: freight/lanes-monthly/crude-oil.json: u is"))
        self.assert_as_before(before)

    def test_the_step_records_the_first_finding_of_the_guard(self):
        self.repo()
        # a table of the step's folder that lost its rows: the guard's first line is the finding, then the count
        path = os.path.join(self.paths.out, "crude-oil.json")
        doc = load(path)
        doc["series"] = doc["series"][:5]
        TMT.dump_json(path, doc)
        g = subprocess.run(["node", self.paths.guard, "data/freight/lanes-monthly"], cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(g.returncode, 1)
        first = g.stderr.strip().splitlines()[0]
        self.assertTrue(first.startswith("freight/lanes-monthly/crude-oil.json:"), first)
        self.assertIn("data guard:", g.stderr.strip().splitlines()[-1])


@NODE
class TheCeilingOnAMonthlyFile(Stopped):
    """validateLanesMonthly refuses a file of the folder over MAX_FILE_BYTES, with its name, its size and the ceiling; the step puts its build back for it."""

    def ceiling(self):
        return int(re.search(r"export const MAX_FILE_BYTES = (\d+);", text("web", "scripts", "validate-freight.mjs")).group(1))

    def test_every_committed_file_is_under_the_ceiling_and_the_folder_passes(self):
        limit = self.ceiling()
        sizes = {n: os.path.getsize(os.path.join(TMT.OUT, n)) for n in os.listdir(TMT.OUT)}
        self.assertTrue(all(s <= limit for s in sizes.values()), {n: s for n, s in sizes.items() if s > limit})
        r = subprocess.run(["node", os.path.join(ROOT, "web", "scripts", "validate-freight.mjs"), os.path.join(ROOT, "data")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:500])

    def test_a_file_padded_over_the_ceiling_is_refused_by_name_with_its_size_and_the_ceiling(self):
        limit = self.ceiling()
        path = os.path.join(self.paths.out, "crude-oil.json")
        with open(path, "a", encoding="utf-8") as f:
            f.write(" " * (limit + 1 - os.path.getsize(path)))
        size = os.path.getsize(path)
        self.assertEqual(size, limit + 1)
        r = subprocess.run(["node", self.paths.validator, self.paths.data], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr.strip().splitlines()[0], f"freight/lanes-monthly/crude-oil.json: {size} bytes is over the ceiling of {limit} bytes for a monthly file")

    def test_the_ceiling_is_in_bytes_a_file_with_fewer_characters_than_the_ceiling_and_more_bytes_is_refused(self):
        """The `label` of a monthly file is a free text (no check reads it), so it carries the padding and the ceiling is the only error: a character of
        three bytes makes the file longer in bytes than in characters. The same count of one-byte characters is accepted."""
        limit = self.ceiling()
        path = os.path.join(self.paths.out, "crude-oil.json")

        def padded(char, n):
            doc = load(path)
            doc["label"] = "x" + char * n
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False)
            with open(path, "rb") as f:
                raw = f.read()
            return len(raw), len(raw.decode("utf-8"))

        size0, _ = padded("x", 0)
        self.assertLess(size0, limit - 10)
        n = (limit - size0) // 2 + 1
        size, chars = padded("€", n)  # the euro sign: one character, three bytes
        self.assertLess(chars, limit, "the number of characters is under the ceiling")
        self.assertGreater(size, limit, "the number of bytes is over it")
        r = subprocess.run(["node", self.paths.validator, self.paths.data], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        errors = [ln for ln in r.stderr.splitlines() if ln.startswith("freight/lanes-monthly/")]
        self.assertEqual(errors, [f"freight/lanes-monthly/crude-oil.json: {size} bytes is over the ceiling of {limit} bytes for a monthly file"])
        # the same number of characters, one byte each: under the ceiling in bytes too, and the file passes
        size, chars = padded("x", n)
        self.assertLess(size, limit)
        r = subprocess.run(["node", self.paths.validator, self.paths.data], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:500])

    def test_a_file_of_exactly_the_ceiling_passes(self):
        limit = self.ceiling()
        path = os.path.join(self.paths.out, "crude-oil.json")
        with open(path, "a", encoding="utf-8") as f:
            f.write(" " * (limit - os.path.getsize(path)))
        r = subprocess.run(["node", self.paths.validator, self.paths.data], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:500])

    def test_the_step_puts_its_build_back_for_a_file_over_the_ceiling(self):
        limit = self.ceiling()
        before = self.state()
        pad = ("pad", [sys.executable, "-c", f"p = {os.path.join(self.paths.out, 'crude-oil.json')!r}; open(p, 'a').write(' ' * {limit + 1})"])
        base = U.commands(self.paths)
        res, _ = self.step(self.answers(extra=1), cmds=[base[0], pad, base[1], base[2]])
        self.assertIs(res["built"], False)
        self.assertRegex(res["build_message"], rf"^validate-freight\.mjs exit 1: freight/lanes-monthly/crude-oil\.json: \d+ bytes is over the ceiling of {limit} bytes")
        self.assert_as_before(before)

    def test_the_ceiling_is_an_atlas_assumption_named_where_it_is_defined_and_in_the_documents(self):
        source = text("web", "scripts", "validate-freight.mjs")
        i = source.index("export const MAX_FILE_BYTES")
        comment = source[source.rindex("// Atlas assumption", 0, i): i]
        self.assertIn("Atlas assumption", comment)
        # the comment gives its measure with the day it was taken: the size of a file that the monthly job rewrites is true of one day only
        said = re.sub(r"\s+", " ", comment.replace("//", " "))
        self.assertRegex(said, r"On \d{1,2} [A-Z][a-z]+ \d{4} the largest file of the folder \([a-z0-9-]+\.json\) was [\d,]+ bytes for \d+ months")
        doc_text = re.sub(r"\s+", " ", text("docs", "UPDATING.md"))
        self.assertIn(f"over {self.ceiling():,} bytes", doc_text)


class TheWorkflowGivesTheStepTheSameGuardSetting(unittest.TestCase):
    """"Accept large moves" reaches the step: the three steps that run the guard (the update, which judges its sources one at a time, this one and the
    finish step) carry the same DATA_GUARD expression, and no other step reads the input."""

    @classmethod
    def setUpClass(cls):
        cls.source = text(".github", "workflows", "update-annual.yml")
        cls.all_steps = steps_as_text(cls.source)
        cls.steps = {s["id"]: s for s in cls.all_steps if s.get("id")}

    def test_the_three_steps_carry_the_same_expression(self):
        update, monthly, finish = self.steps["update"], self.steps["monthly"], self.steps["finish"]
        self.assertEqual(finish["env"], {"DATA_GUARD": "${{ inputs.accept-large-moves && 'off' || 'on' }}"})
        self.assertEqual(update["env"], finish["env"])
        self.assertEqual(monthly["env"], finish["env"])
        self.assertEqual(monthly["run"], "exec python pipeline/trade/update_monthly_trade.py")
        self.assertEqual(monthly["continue-on-error"], "true")
        self.assertEqual(int(monthly["timeout-minutes"]), U.STEP_MINUTES)

    def test_no_other_step_of_the_job_reads_the_input(self):
        # every step of the job, with an id or without one, by its own lines
        self.assertGreater(len(self.all_steps), len(self.steps))
        for step in self.all_steps:
            if step.get("id") not in ("update", "monthly", "finish"):
                self.assertNotIn("DATA_GUARD", "\n".join(step["lines"]), step.get("id") or step.get("name"))

    def test_a_yaml_reader_reads_the_same_steps_as_the_text_reading(self):
        if yaml is None:
            self.skipTest("no YAML reader on this machine (none is a dependency of the pipeline); the tests of this class read the workflow as text")
        read = yaml.safe_load(self.source)["jobs"]["update"]["steps"]
        self.assertEqual([s.get("id") for s in read], [s.get("id") for s in self.all_steps])
        self.assertEqual([s.get("name") for s in read], [s.get("name") for s in self.all_steps])
        for theirs, ours in zip(read, self.all_steps):
            where = theirs.get("id") or theirs.get("name")
            self.assertEqual({k: str(v) for k, v in (theirs.get("env") or {}).items()}, ours["env"], where)
            self.assertEqual(theirs.get("continue-on-error"), {"true": True, "false": False, None: None}[ours.get("continue-on-error")], where)
            self.assertEqual(theirs.get("timeout-minutes"), int(ours["timeout-minutes"]) if "timeout-minutes" in ours else None, where)
            if isinstance(theirs.get("run"), str) and "\n" not in theirs["run"].strip():
                self.assertEqual(theirs["run"].strip(), ours.get("run"), where)

    def test_the_header_says_the_step_runs_the_guard_with_the_same_setting(self):
        head = text(".github", "workflows", "update-annual.yml").split("name: Update annual sources")[0]
        self.assertIn("runs the before-and-after guard on them", head)
        self.assertIn("DATA_GUARD", head)


class TheDocumentsSayWhatTheStepDoes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = text("pipeline", "trade", "update_monthly_trade.py").split('"""')[1]
        raw = text("docs", "UPDATING.md")
        i = raw.index("### Latest months of trade: the monthly customs step")
        cls.section = re.sub(r"\s+", " ", raw[i: raw.index("\n### ", i + 1)])
        j = raw.index("### The before-and-after guard")
        cls.guard = re.sub(r"\s+", " ", raw[j: raw.index("\n### ", j + 1)])
        cls.doc_text = re.sub(r"\s+", " ", cls.doc)

    def test_the_docstring_says_the_order_of_the_commands_and_the_stops(self):
        d = self.doc_text
        for words in ("build_lanes_monthly.py runs, then web/scripts/validate-freight.mjs, then web/scripts/guard-data.mjs on data/freight/lanes-monthly",
                      "DATA_GUARD", "one file at a time", "a stop while the files are being copied aside leaves the tree as it is",
                      "SIGINT", "SIGTERM", "a later signal does nothing", "SIGKILL"):
            self.assertIn(words, d)

    def test_the_section_says_what_a_stop_and_a_kill_leave_and_what_the_finish_action_does(self):
        s = self.section
        for words in ("one file at a time", "a SIGKILL", "the finish action", "recorded as failed", "runs the before-and-after guard on its own files"):
            self.assertIn(words, s)

    def test_the_documents_name_the_three_sources_a_stopped_step_leaves_begun_and_what_a_kill_in_the_builder_leaves(self):
        for where, d in (("UPDATING.md", self.section), ("docstring", self.doc_text.replace("``", "`"))):
            self.assertIn("(`customs-comext`, `customs-census` and `build-customs-monthly`)", d, where)
            self.assertIn("groups of the new reading and groups of the old one", d, where)
            self.assertIn("until the next monthly run builds again", d, where)
            self.assertIn("temporary file", d, where)

    def test_the_table_of_failures_names_the_guard_among_the_causes_of_the_build_failure(self):
        row = [l for l in text("docs", "UPDATING.md").splitlines() if "a failure of `build-customs-monthly`" in l and l.startswith("|")]
        self.assertEqual(len(row), 1)
        self.assertIn("fail their own validation or the guard, or the builder fails", row[0])

    def test_the_refusal_paragraph_names_the_guard_the_box_and_what_the_box_accepts(self):
        s = self.section
        i = s.index("**What a refusal by the checks of the finish action costs.**")
        paragraph = s[i: s.index("**Reading a code again by hand.**", i)]
        for words in ("discards every path the job owns", "records a failure for every source of the job", "runs the same guard on its own files",
                      "accept large moves", "every finding of the guard at once", "read the list of findings in the log first"):
            self.assertIn(words, paragraph)

    def test_the_guard_section_says_who_runs_it(self):
        self.assertIn("the monthly customs step runs it on its own folder", self.guard)

    def test_the_checks_of_the_monthly_files_name_the_ceiling(self):
        """The number is read where it is defined: the day a person raises the ceiling, the sentence of the document must follow."""
        found = re.findall(r"^export const MAX_FILE_BYTES = (\d+);$", text("web", "scripts", "validate-freight.mjs"), re.M)
        self.assertEqual(len(found), 1, "the ceiling of a monthly file is defined once, as a plain number, in the validator")
        self.assertIn(f"refuses a file of the folder over {int(found[0]):,} bytes (`MAX_FILE_BYTES`", self.section)

    def test_the_build_paragraph_says_the_day_a_file_reaches_the_ceiling_and_what_a_person_does(self):
        s = self.section
        i = s.index("**The build.**")
        paragraph = s[i: s.index("**When `build-customs-monthly` fails.**", i)]
        for words in ("The day a file reaches that size the validator refuses it", "the step puts its build back and records the failure of `build-customs-monthly`",
                      "with the readings of the two sources set aside", "at every run until the file is under the ceiling again",
                      "a fault of the build is likelier than growth", "raises `MAX_FILE_BYTES`", "commits the new ceiling and starts the job by hand"):
            self.assertIn(words, paragraph)
        self.assertNotIn("ninth", paragraph)
        # no figure is typed in the paragraph: the size and its day are written where the ceiling is defined
        self.assertIn("with the size of the largest file on the day it was measured", paragraph)
        source = text("web", "scripts", "validate-freight.mjs")
        i = source.index("export const MAX_FILE_BYTES")
        ceiling = int(re.match(r"export const MAX_FILE_BYTES = (\d+);", source[i:]).group(1))
        self.assertEqual(set(re.findall(r"[\d,]+(?= bytes)", paragraph)), {f"{ceiling:,}"})
        said = re.sub(r"\s+", " ", source[source.rindex("// Atlas assumption", 0, i): i].replace("//", " "))
        self.assertRegex(said, r"On \d{1,2} [A-Z][a-z]+ \d{4} the largest file of the folder \([a-z0-9-]+\.json\) was [\d,]+ bytes")

    def test_the_base_year_paragraph_says_nothing_is_committed_before_the_last_step_and_that_the_job_never_makes_that_state(self):
        s = self.section
        i = s.index("**When the base year moves.**")
        block = s[i:]
        j = block.index("Nothing is committed before step 5.")
        paragraph = block[j: block.index("A group that the new base year puts outside the band", j)]
        for words in ("Between steps 1 and 3 the monthly files lack the groups that only the Census Bureau's files speak for",
                      "the tests that hold the United States' series fail on that tree", "the checks would refuse the site",
                      "The scheduled job never makes that state", "it only checks CEPII BACI", "`update_annual.py --baci-check-only`", "a base year moves by hand"):
            self.assertIn(words, paragraph)
        self.assertIsNone(re.search(r"\d+ (tests|test files|files)", paragraph), "the sentence names no count")
        self.assertIn("5. `.venv/bin/python -I pipeline/freight/build_lanes_monthly.py`", block[:j], "step 5 is the one that rebuilds and commits")

    def test_the_guard_section_says_what_the_guard_does_with_the_field_foreign_and_how_a_person_accepts_the_move(self):
        g = self.guard
        i = g.index("The guard stops a monthly build in which the `foreign` of a reporter")
        paragraph = g[i: g.index("The guard also reads one hand-typed file", i)]
        for words in ("is gone while the base year and the base-year sums are unchanged", "It can be right to lose it", "`FOREIGN_SHARE`",
                      "under the share that the builder asks for", "A person who has checked the file accepts the move by starting the job by hand with \"accept large moves\""):
            self.assertIn(words, paragraph)
        self.assertRegex(text("pipeline", "freight", "build_lanes_monthly.py"), r"(?m)^FOREIGN_SHARE = ")


if __name__ == "__main__":
    unittest.main()
