"""The rule on the published texts (test_final_fixes.py, published_text_problems): no string of the published data holds a repository path or a code name,
except the raw error of a failed run, `last_error` of an entry of `sources` in `_status/updates.json`, which is written for the person who maintains the
atlas and is never shown by the site.

  * The texts that the jobs really record (a refusal by the guard, a refusal by the validator, the finish action's sentence, an exception, a host and a path)
    pass as `last_error` of an entry of the status file.
  * The same texts fail anywhere else: under `state` of the same entry, under a `last_error` that is not directly in an entry of `sources`, under
    `last_error` in a file of another name, in an ordinary data file.
  * The texts as the recorder writes them (`status.record_failure`, and `status.py discard <source> "<message>"` as the finish action runs it) pass.
  * The monthly step's own failures (a build the guard refuses, a build the validator refuses), recorded in its sandbox, pass on the sandbox's data folder.
  * The status module and docs/UPDATING.md say what `last_error` is.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_published_texts_rule.py"
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import test_final_fixes as FF
import test_monthly_step_stops as TSS
import test_monthly_trade as TMT

ROOT, U, STATUS = TMT.ROOT, TMT.U, TMT.STATUS

GUARD = ("guard-data.mjs exit 1: freight/lanes-monthly/crude-oil.json: 1 lane series of the last commit are gone, though their lanes are still in the lane "
         "file (LTU from SAU); the new reading is set aside")
CEILING = ("validate-freight.mjs exit 1: freight/lanes-monthly/crude-oil.json: 251000 bytes is over the ceiling of 250000 bytes for a monthly file; "
           "the new reading is set aside")
FINISH = "update discarded: data validation failed: data/freight/lanes-monthly/crude-oil.json: u is \"t\", not the unit of the group"
EXCEPTION = "FileNotFoundError: [Errno 2] No such file or directory: '/" "home/runner/work/atlas/atlas/pipeline/cache/monthly_comext.csv.gz'"
HOST = "HTTP 404 for www.example.org/data/files/table.csv"
SHAPES = {"guard": GUARD, "validator ceiling": CEILING, "finish action": FINISH, "exception": EXCEPTION, "host and path": HOST}


def entry(**kw):
    return {"last_attempt": "2026-12-04T00:00:00Z", "last_success": None, "consecutive_failures": 1, "records": None, "data_to": None, "state": {}, **kw}


def write(folder, rel, doc):
    path = os.path.join(folder, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f)


def status_doc(source="build-customs-monthly", **kw):
    return {"sources": {source: entry(**kw)}, "updated": "2026-12-04T00:00:00Z"}


class Folder(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.data, ignore_errors=True)

    def problems(self):
        return FF.published_text_problems(self.data)


class TheRawErrorOfAFailedRunIsNotRead(Folder):
    def test_each_real_shape_passes_as_last_error_of_an_entry_of_sources(self):
        for name, msg in SHAPES.items():
            with self.subTest(name):
                self.assertTrue(FF.CODE_WORDS.search(msg), "the text is one the rule would refuse anywhere else")
                write(self.data, "_status/updates.json", status_doc(last_error=msg))
                self.assertEqual(self.problems(), [])

    def test_the_status_file_of_the_published_state_passes(self):
        shutil.copy(os.path.join(FF.DATA, "_status", "updates.json"), os.path.join(self.data, "updates.json"))
        os.makedirs(os.path.join(self.data, "_status"))
        os.replace(os.path.join(self.data, "updates.json"), os.path.join(self.data, "_status", "updates.json"))
        self.assertEqual(self.problems(), [])


class TheSameTextsFailAnywhereElse(Folder):
    def test_under_state_of_the_same_entry(self):
        for name, msg in SHAPES.items():
            with self.subTest(name):
                write(self.data, "_status/updates.json", status_doc(last_error=msg, state={"note": msg}))
                found = self.problems()
                self.assertEqual([(f, p.rsplit("/", 1)[-1]) for f, p, _ in found], [("_status/updates.json", "note")])

    def test_under_a_key_other_than_last_error_in_the_entry(self):
        write(self.data, "_status/updates.json", status_doc(last_error=GUARD, last_note=GUARD))
        self.assertEqual([p.rsplit("/", 1)[-1] for _, p, _ in self.problems()], ["last_note"])

    def test_under_a_last_error_that_is_not_directly_in_an_entry_of_sources(self):
        for name, doc in (
            ("nested in the state", status_doc(state={"last_error": GUARD})),
            ("one level too deep", {"sources": {"a": {"b": {"last_error": GUARD}}}}),
            ("one level too high", {"sources": {"last_error": GUARD}}),
            ("at the top of the file", {"last_error": GUARD}),
            ("in a list of sources", {"sources": [{"last_error": GUARD}]}),
            ("in another key than sources", {"other": {"a": {"last_error": GUARD}}}),
        ):
            with self.subTest(name):
                write(self.data, "_status/updates.json", doc)
                self.assertEqual(len(self.problems()), 1, name)

    def test_under_last_error_in_a_file_of_another_name_or_place(self):
        for rel in ("_status/changes.json", "other/updates.json", "updates.json", "_status/sub/updates.json"):
            with self.subTest(rel):
                shutil.rmtree(self.data)
                os.makedirs(self.data)
                write(self.data, rel, status_doc(last_error=GUARD))
                self.assertEqual([f for f, _, _ in self.problems()], [rel])

    def test_in_a_text_of_an_ordinary_data_file(self):
        for name, msg in SHAPES.items():
            with self.subTest(name):
                write(self.data, "commodities/x.json", {"notes": [msg]})
                self.assertEqual([f for f, _, _ in self.problems()], ["commodities/x.json"])

    def test_every_other_string_of_the_status_file_is_read_as_before(self):
        write(self.data, "_status/updates.json", {"sources": {"a": entry(last_error=GUARD, data_to="see data/x.json")}, "updated": "pipeline/x.py"})
        self.assertEqual(sorted(p.rsplit("/", 1)[-1] for _, p, _ in self.problems()), ["data_to", "updated"])

    def test_a_link_and_the_registry_fields_are_still_left_alone(self):
        write(self.data, "sources.json", [{"id": "x", "url": "https://x.org/a.json", "access": "pipeline/x.py", "use": "data/x.json", "name": "x"}])
        self.assertEqual(self.problems(), [])
        write(self.data, "sources.json", [{"id": "x", "name": "data/x.json"}])
        self.assertEqual(len(self.problems()), 1)


class TheTextsAsTheRecorderWritesThem(Folder):
    def setUp(self):
        super().setUp()
        self.patch = mock.patch.multiple(STATUS, UPDATES=os.path.join(self.data, "_status", "updates.json"), LOG=os.path.join(self.data, "_status", "log.jsonl"),
                                         JOURNAL=os.path.join(self.data, "journal"))
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_record_failure_with_each_shape(self):
        for name, msg in SHAPES.items():
            with self.subTest(name):
                e = STATUS.record_failure("build-customs-monthly", msg)
                self.assertTrue(e["last_error"].startswith(msg[:60]))
                self.assertEqual(STATUS.get("build-customs-monthly")["last_error"], e["last_error"])
                self.assertEqual(self.problems(), [])

    def test_record_failure_keeps_the_error_where_the_rule_does_not_read_it(self):
        STATUS.record_failure("baci", HOST)
        doc = json.load(open(STATUS.UPDATES, encoding="utf-8"))
        self.assertEqual(sorted(doc["sources"]["baci"]), ["alert_after", "consecutive_failures", "data_to", "last_attempt", "last_error", "last_success", "records", "state"])
        self.assertEqual(self.problems(), [])

    def test_the_command_line_as_the_finish_action_runs_it(self):
        env = dict(os.environ, STATUS_JOURNAL=os.path.join(self.data, "journal"))
        # the module reads its paths from the repository's place: run a copy of it, so that its data/_status is the folder of the test
        tree = os.path.join(self.data, "tree")
        os.makedirs(os.path.join(tree, "pipeline", "common"))
        shutil.copy(os.path.join(ROOT, "pipeline", "common", "status.py"), os.path.join(tree, "pipeline", "common", "status.py"))
        for source in ("build-customs-monthly", "customs-census"):
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(tree, "pipeline", "common", "status.py"), "discard", source, FINISH],
                               cwd=tree, env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
        written = os.path.join(tree, "data", "_status", "updates.json")
        doc = json.load(open(written, encoding="utf-8"))
        self.assertEqual(sorted(doc["sources"]), ["build-customs-monthly", "customs-census"])
        for e in doc["sources"].values():
            self.assertEqual(e["last_error"], FINISH)
        self.assertEqual(FF.published_text_problems(os.path.join(tree, "data")), [])
        # the same file anywhere but under last_error would be refused
        doc["sources"]["customs-census"]["state"] = {"note": FINISH}
        with open(written, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        self.assertEqual(len(FF.published_text_problems(os.path.join(tree, "data"))), 1)


@TSS.NODE
class TheMonthlyStepsOwnFailures(TSS.Stopped):
    """The step's sandbox: a build that the guard refuses and a build that the validator refuses each record the failure of `build-customs-monthly`, and the
    data folder of the sandbox, with the status file that holds it, passes the rule."""

    def published(self):
        """A copy of the sandbox's data folder with the status file that the step wrote."""
        out = os.path.join(self.tmp, "published")
        shutil.copytree(self.paths.data, out, symlinks=False, ignore=shutil.ignore_patterns("_status"))
        os.makedirs(os.path.join(out, "_status"))
        shutil.copy(os.path.join(self.status_dir, "updates.json"), os.path.join(out, "_status", "updates.json"))
        return out

    def test_a_build_that_the_validator_refuses(self):
        corrupt = ("corrupt", [sys.executable, "-c", "import json, os; p = os.path.join(%r, 'crude-oil.json'); d = json.load(open(p)); d['u'] = 't'; json.dump(d, open(p, 'w'))" % self.paths.out])
        base = U.commands(self.paths)
        res, _ = self.step(self.answers(extra=1), cmds=[base[0], corrupt, base[1], base[2]])
        self.assertIs(res["built"], False)
        message = self.entry(U.BUILD)["last_error"]
        self.assertTrue(message.startswith("validate-freight.mjs exit 1: freight/lanes-monthly/crude-oil.json:"), message)
        self.assertTrue(FF.CODE_WORDS.search(message), "the recorded text holds a path and a file name")
        self.assertEqual(FF.published_text_problems(self.published()), [])

    def test_a_build_that_the_validator_refuses_for_the_ceiling(self):
        limit = int(re.search(r"export const MAX_FILE_BYTES = (\d+);", TSS.text("web", "scripts", "validate-freight.mjs")).group(1))
        pad = ("pad", [sys.executable, "-c", f"p = {os.path.join(self.paths.out, 'crude-oil.json')!r}; open(p, 'a').write(' ' * {limit + 1})"])
        base = U.commands(self.paths)
        res, _ = self.step(self.answers(extra=1), cmds=[base[0], pad, base[1], base[2]])
        self.assertIs(res["built"], False)
        self.assertIn("bytes is over the ceiling of", self.entry(U.BUILD)["last_error"])
        self.assertEqual(FF.published_text_problems(self.published()), [])

    lost_reporter = TSS.TheStepRunsTheGuard.lost_reporter
    answers_without = TSS.TheStepRunsTheGuard.answers_without

    def test_a_build_that_the_guard_refuses(self):
        self.repo()
        code, rep, atlas = self.lost_reporter()  # a reading that loses a reporter of a code, which the reader of Eurostat accepts and the guard does not
        res, _ = self.step(self.answers_without(code, rep))
        self.assertIs(res["built"], False)
        message = self.entry(U.BUILD)["last_error"]
        self.assertTrue(message.startswith("guard-data.mjs exit 1: freight/lanes-monthly/crude-oil.json:"), message)
        self.assertTrue(FF.CODE_WORDS.search(message))
        self.assertEqual(FF.published_text_problems(self.published()), [])


class TheDocumentsSayWhatLastErrorIs(unittest.TestCase):
    def test_the_status_module_says_it_is_the_raw_text_for_the_maintainer_that_the_site_never_copies(self):
        source = TSS.text("pipeline", "common", "status.py")
        module_doc = " ".join(source.split('"""')[1].split())
        self.assertIn("last_error (the raw text of the last failed run", module_doc)
        self.assertIn("the site never copies it, and the test of the published texts does not read it", module_doc)
        i = source.index("def record_failure(")
        doc = " ".join(source[i: source.index('"""', source.index('"""', i) + 3)].split())
        self.assertIn("the raw text of the failure", doc)
        self.assertIn("It is never copied by the site", doc)
        self.assertIn("does not read this field", doc)

    def test_the_guide_says_the_message_names_scripts_and_files_on_purpose(self):
        raw = TSS.text("docs", "UPDATING.md")
        i = raw.index("## When something fails")
        lead = " ".join(raw[i: raw.index("| What |", i)].split())
        for words in ("The last error is the raw message of the run, for the person who reads the issue", "names scripts and files on purpose",
                      "the site never copies it", "does not read it"):
            self.assertIn(words, lead)

    def test_the_rule_names_the_field_and_the_tie_is_beside_it(self):
        source = " ".join(TSS.text("pipeline", "tests", "test_final_fixes.py").split())
        self.assertIn("`last_error` of an entry of `sources` in `_status/updates.json`: that key, in that file, at that place only", source)
        self.assertIn("def test_the_site_never_reads_last_error(self):", source)


if __name__ == "__main__":
    unittest.main()
