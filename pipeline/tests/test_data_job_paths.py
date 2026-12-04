"""The scheduled data jobs never commit the infrastructure layer or the country geometry.

A data job installs none of the site's packages, so ``web/scripts/validate-infra.mjs`` cannot import ``topojson-client`` there and skips
the check that a point of the infrastructure layer lies inside its country (it says so in a warning; the checks before a publication run
the whole of it). That is safe only while the files the check reads, ``data/infrastructure`` and ``data/geo``, are files that no data job
writes. A job that began to write them, or the whole of ``data``, would put unchecked files into a commit and would need the packages.
The list of a job is read as plain paths: the finish action hands it unquoted to the shell and to git, which both expand a pattern, so
anything that is not a plain path is refused here, where what it would match cannot be known.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_data_job_paths.py"
"""
import glob
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORKFLOWS = os.path.join(ROOT, ".github", "workflows")
# what the skipped check reads
CHECKED = ("data/infrastructure", "data/geo")


def finish_paths(text):
    """The ``paths:`` values of the finish action in a workflow, each one split into the paths it lists (read as text: PyYAML is not in the lock)."""
    out = []
    for m in re.finditer(r"^\s+paths:(.*)$", text, re.M):
        q = re.fullmatch(r'\s*"([^"]*)"\s*', m.group(1))
        if not q:
            raise AssertionError(f"a `paths:` line that is not one quoted list: {m.group(0).strip()!r}")
        out.append(q.group(1).split())
    return out


# a plain path: letters, digits and these four signs. Anything else could be expanded by the shell (``*``, ``?``, ``[``, ``{``, ``$``, ``~``) or
# read by git as a pattern or as a pathspec with a meaning of its own (one that begins with ``:``)
PLAIN = re.compile(r"[A-Za-z0-9_./-]+")


def reaches_checked(path):
    """True when ``path`` is one of the folders of CHECKED, lies inside one, or is a folder that holds them (``data``, ``.``); True as
    well for anything that is not a plain path (``data/*``, ``data/i*``, ``data/**/mines.geojson``, ``:(glob)data/**``): what the shell
    and git would make of it is not known here, so it is refused whole."""
    if not PLAIN.fullmatch(path) or path.startswith("-"):
        return True
    p = os.path.normpath(path).replace(os.sep, "/")
    if p in (".", "data"):
        return True
    return any(p == c or p.startswith(c + "/") for c in CHECKED)


class DataJobPaths(unittest.TestCase):
    def workflows(self):
        found = sorted(glob.glob(os.path.join(WORKFLOWS, "update-*.yml")))
        self.assertGreaterEqual(len(found), 3, "the scheduled data workflows are not where the test looks")
        return found

    def test_every_data_job_commits_some_paths_and_none_reaches_the_checked_folders(self):
        for f in self.workflows():
            name = os.path.basename(f)
            lists = finish_paths(open(f, encoding="utf-8").read())
            self.assertEqual(len(lists), 1, f"{name}: one finish action with one list of paths")
            self.assertIn("data/_status", lists[0], name)
            for p in lists[0]:
                self.assertFalse(reaches_checked(p), f"{name}: the job may commit {p}, which the validator of a data job does not check "
                                                     "(or which is not a plain path: what it would match is not known)")

    def test_the_rule_names_the_folders_and_their_parents(self):
        for bad in ("data", "data/", "./data", ".", "data/infrastructure", "data/infrastructure/", "data/geo", "data/geo/countries.topo.json",
                    "data/infrastructure/mines.geojson"):
            self.assertTrue(reaches_checked(bad), bad)
        for fine in ("data/freight", "data/geography", "data/infrastructure-notes.json", "data/_status", "data/coverage.json", "web/public/changes.atom",
                     "pipeline/cache"):
            self.assertFalse(reaches_checked(fine), fine)

    def test_a_pattern_or_a_pathspec_is_refused_whole(self):
        """``data/*`` names neither folder and reaches both: the shell and git expand it after this test has read the list."""
        for bad in ("data/*", "data/i*", "data/**/mines.geojson", "data/ge?", "data/[gi]*", "*", "**", ":(glob)data/**", ":/", ":!data/freight",
                    "data/{geo,freight}", "$DATA", "~/data", "data\\geo", "-A", "--all", ""):
            self.assertTrue(reaches_checked(bad), repr(bad))
        # the paths that the three jobs list today are plain
        for f in self.workflows():
            for p in finish_paths(open(f, encoding="utf-8").read())[0]:
                self.assertTrue(PLAIN.fullmatch(p), p)

    def test_a_list_of_paths_that_is_not_read_is_an_error_not_a_pass(self):
        self.assertEqual(finish_paths('  with:\n    paths: "data/a data/b"\n'), [["data/a", "data/b"]])
        with self.assertRaises(AssertionError):
            finish_paths("    paths: >\n      data/a\n")


if __name__ == "__main__":
    unittest.main()
