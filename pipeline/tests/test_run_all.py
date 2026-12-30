"""Tests of pipeline/tests/run_all.py, which runs the test files side by side: every file runs, and one that fails is never lost.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_run_all.py"
"""
import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))

import run_all  # noqa: E402

PASSES = "import unittest\n\nclass T(unittest.TestCase):\n    def test_one(self):\n        self.assertEqual(1, 1)\n"
SKIPS = PASSES + "\n    @unittest.skip('no raw file')\n    def test_two(self):\n        pass\n"
FAILS = "import unittest\n\nclass T(unittest.TestCase):\n    def test_one(self):\n        self.assertEqual(1, 2, 'the figure moved')\n"
BREAKS = "import a_module_that_is_nowhere\n"
EMPTY = "import unittest\n"


class Runner(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = os.path.join(self.root, "pipeline", "tests")
        os.makedirs(self.folder)

    def run_with(self, files, argv=("-j", "2")):
        for name, text in files.items():
            with open(os.path.join(self.folder, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run_all.main(list(argv), root=self.root)
        return code, out.getvalue()

    def test_every_file_runs_and_the_counts_are_added(self):
        code, out = self.run_with({"test_a.py": PASSES, "test_b.py": SKIPS, "test_c.py": PASSES, "helper.py": FAILS})
        self.assertEqual(code, 0, out)
        for line in ("test_a.py: 1 tests, ", "test_b.py: 2 tests, 1 skipped, ", "test_c.py: 1 tests, "):
            self.assertRegex(out, rf"(?m)^ok +{re.escape(line)}")
        self.assertIn("3 files, 4 tests, 1 skipped, ", out)

    def test_a_file_that_fails_fails_the_run_and_its_output_is_printed(self):
        code, out = self.run_with({"test_a.py": PASSES, "test_b.py": FAILS, "test_c.py": BREAKS})
        self.assertEqual(code, 1)
        self.assertRegex(out, r"(?m)^ok +test_a\.py: 1 tests")
        self.assertRegex(out, r"(?m)^FAILED test_b\.py: ")
        self.assertRegex(out, r"(?m)^FAILED test_c\.py: ")
        self.assertIn("the figure moved", out)
        self.assertIn("a_module_that_is_nowhere", out)
        self.assertIn("2 files failed: test_b.py, test_c.py", out)

    def test_a_file_without_a_test_and_a_name_that_does_not_exist_fail_the_run(self):
        code, out = self.run_with({"test_a.py": PASSES, "test_b.py": EMPTY})
        self.assertEqual(code, 1)
        self.assertIn("1 files failed: test_b.py", out)
        code, out = self.run_with({}, ["test_a.py", "test_typed_wrong.py"])
        self.assertEqual(code, 1)
        self.assertIn("1 files failed: test_typed_wrong.py", out)

    def test_a_folder_without_a_test_file_fails_the_run(self):
        self.assertEqual(self.run_with({"helper.py": PASSES})[0], 1)


class Repository(unittest.TestCase):
    def test_every_test_file_of_the_repository_is_in_the_list_once(self):
        here = sorted(n for n in os.listdir(os.path.join(ROOT, "pipeline", "tests")) if re.fullmatch(r"test_.*\.py", n))
        self.assertGreater(len(here), 100)
        self.assertEqual(sorted(run_all.files()), here)
        self.assertEqual([n for n in run_all.LONGEST if n not in here], [], "a file that starts first is not in the folder any more")

    def test_the_checks_of_github_run_all_of_them(self):
        with open(os.path.join(ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as fh:
            ci = fh.read()
        step = ci[ci.index("name: Python unit suite"):ci.index("name: Production build")]
        self.assertRegex(step, r"(?m)^        run: python pipeline/tests/run_all\.py$", "the step names no file: every file runs")


if __name__ == "__main__":
    unittest.main()
