"""The sources table of DATA_SOURCES.md (pipeline/common/sources_table.py): generated from the registry, and its introduction says only what the
registry supports: every figure shown comes from a source that is free to read, and the entries that are only linked show no value.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_sources_table.py"
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))

import sources_table as T  # noqa: E402


def registry():
    with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as fh:
        return json.load(fh)


def intro(sources):
    return T.render(sources).split("\n\n")[1]


def entry(i, use="Used for something"):
    return {"id": i, "name": f"Source {i}", "publisher": "Publisher", "url": f"https://example.org/{i}", "licence": "CC BY 4.0", "update": "yearly", "access": "download", "use": use}


class Introduction(unittest.TestCase):
    def test_the_published_table_is_the_registrys(self):
        with open(os.path.join(ROOT, "DATA_SOURCES.md"), encoding="utf-8") as fh:
            doc = fh.read()
        self.assertEqual(doc[doc.index(T.START):doc.index(T.END) + len(T.END)], T.render(registry()))

    def test_the_two_link_only_entries_are_named_by_their_ids_read_from_the_registry(self):
        sources = registry()
        self.assertEqual(T.link_only(sources), ["sse", "usda-ams"])
        text = intro(sources)
        self.assertIn("Every figure shown comes from a source that is free to read.", text)
        self.assertIn("The entries that are only linked (`sse`, `usda-ams`) show no value.", text)
        self.assertNotIn("Every one is free to read", T.render(sources))

    def test_an_entry_that_shows_a_value_is_not_called_link_only_and_a_registry_without_link_only_entries_names_none(self):
        shown = [entry("a"), entry("b", use="Prices of tin; the atlas shows no index value")]
        self.assertEqual(T.link_only(shown), [])
        self.assertEqual(intro(shown), "2 sources are registered. Every figure shown comes from a source that is free to read.")
        mixed = shown + [entry("c", use="Named as a source of rates; no value is stored or shown")]
        self.assertEqual(T.link_only(mixed), ["c"])
        self.assertIn("(`c`) show no value.", intro(mixed))

    def test_a_name_that_starts_with_its_publisher_does_not_name_it_twice_in_a_row(self):
        e = entry("a")
        e["name"], e["publisher"] = "Federal Reserve Bank of Dallas, index of something", "Federal Reserve Bank of Dallas"
        row = [ln for ln in T.render([e]).splitlines() if ln.startswith("| `a`")][0]
        self.assertIn("| [Federal Reserve Bank of Dallas, index of something](https://example.org/a) |", row)
        self.assertEqual(row.count("Federal Reserve Bank of Dallas"), 1)
        # any other entry keeps its publisher after the name
        self.assertIn("[Source b](https://example.org/b), Publisher |", T.render([entry("b")]))
        reg = {s["id"]: s for s in registry()}
        self.assertTrue(reg["dallasfed"]["name"].startswith(reg["dallasfed"]["publisher"]))

    def test_a_link_only_entry_stays_in_the_table(self):
        text = T.render([entry("a"), entry("c", use="no value is stored or shown")])
        self.assertIn("| `c` |", text)


class Writing(unittest.TestCase):
    """write(), which the monthly job calls after a step that rewrites the registry."""

    def setUp(self):
        top = tempfile.TemporaryDirectory()
        self.addCleanup(top.cleanup)
        self.registry, self.doc = os.path.join(top.name, "sources.json"), os.path.join(top.name, "DATA_SOURCES.md")
        for name, path in (("SOURCES", self.registry), ("DOC", self.doc)):
            patch = mock.patch.object(T, name, path)
            patch.start()
            self.addCleanup(patch.stop)

    def put(self, sources, doc=None):
        with open(self.registry, "w", encoding="utf-8") as fh:
            json.dump(sources, fh)
        if doc is not None:
            with open(self.doc, "w", encoding="utf-8") as fh:
                fh.write(doc)

    def text(self):
        with open(self.doc, encoding="utf-8") as fh:
            return fh.read()

    def main(self, *args):
        """What the script prints, or the message it ends with."""
        with mock.patch.object(sys, "argv", ["sources_table.py", *args]), contextlib.redirect_stdout(io.StringIO()) as out:
            try:
                T.main()
            except SystemExit as e:
                return e.code
        return out.getvalue().strip()

    def test_a_citation_of_another_day_reaches_the_table_and_the_text_around_it_stays(self):
        read = lambda day: [dict(entry("a"), cite=f"Publisher. Source a. Accessed on {day}.")]  # noqa: E731
        self.put(read("22 November 2026"), f"# Data sources\n\nBy hand, before.\n\n{T.START}\n{T.END}\n\nBy hand, after.\n")
        self.assertEqual(T.write(), 1)
        self.assertIn("Accessed on 22 November 2026.", self.text())
        self.assertEqual(self.main("--check"), "DATA_SOURCES.md is up to date")
        self.put(read("30 December 2026"))
        self.assertIn("is out of date", self.main("--check"), "the check alone writes nothing")
        self.assertIn("22 November 2026", self.text())
        self.assertEqual(T.write(), 1)
        self.assertIn("Accessed on 30 December 2026.", self.text())
        self.assertNotIn("22 November 2026", self.text())
        self.assertTrue(self.text().startswith("# Data sources\n\nBy hand, before.\n\n") and self.text().endswith("\n\nBy hand, after.\n"))
        self.assertEqual(self.main("--check"), "DATA_SOURCES.md is up to date")

    def test_a_table_that_is_the_registrys_is_not_written(self):
        self.put([entry("a")], f"{T.START}\n{T.END}\n")
        T.write()
        os.utime(self.doc, (1, 1))
        T.write()
        self.assertEqual(os.stat(self.doc).st_mtime, 1)

    def test_a_document_without_the_markers_is_an_error_that_a_step_of_the_job_records(self):
        self.put([entry("a")], "# Data sources\n")
        with self.assertRaisesRegex(ValueError, "not found in DATA_SOURCES.md"):  # not SystemExit, which would end the job
            T.write()
        self.assertIn("not found in DATA_SOURCES.md", self.main())
        self.assertEqual(self.text(), "# Data sources\n")


def fragment_differences(served, fragments):
    """(file, id, fields) for every entry of a fragment that differs from the served entry of the same id. build_freight.py adds a fragment's entry
    to data/sources.json only when its id is not there yet, so an entry that differs is a stale copy: regenerating the registry from the fragments
    would bring it back."""
    # `cite` is not a field of a fragment: the registry's writer builds it from the facts the repository records (pipeline/common/cite.py)
    by_id = {s["id"]: {k: v for k, v in s.items() if k != "cite"} for s in served}
    return [(name, e["id"], sorted(k for k in set(e) | set(by_id[e["id"]]) if e.get(k) != by_id[e["id"]].get(k)))
            for name, entries in fragments.items() for e in entries if e["id"] in by_id and e != by_id[e["id"]]]


class TheFragmentsAgreeWithTheRegistry(unittest.TestCase):
    """The lists of sources that the freight builder merges (pipeline/freight/sources_*.json, the glob of build_freight.py) carry the entries as the
    registry serves them: a hand edit of an entry of data/sources.json is made in its fragment too."""

    @staticmethod
    def fragments():
        import glob
        out = {}
        for path in sorted(glob.glob(os.path.join(ROOT, "pipeline", "freight", "sources_*.json"))):
            with open(path, encoding="utf-8") as fh:
                out[os.path.relpath(path, ROOT)] = json.load(fh)
        return out

    def test_every_entry_of_a_fragment_that_the_registry_serves_is_the_served_entry(self):
        frags = self.fragments()
        self.assertGreaterEqual(len(frags), 2)
        self.assertEqual(fragment_differences(registry(), frags), [])

    def test_the_glob_of_the_test_is_the_glob_of_the_builder(self):
        with open(os.path.join(ROOT, "pipeline", "freight", "build_freight.py"), encoding="utf-8") as fh:
            self.assertIn('glob.glob(os.path.join(HERE, "sources_*.json"))', fh.read())

    def test_a_stale_copy_is_found_and_named(self):
        served = [dict(entry("a"), access="Web pages, read by hand", use="Used for something")]
        stale = dict(served[0])
        del stale["access"]
        stale["name"] = "An older name"
        self.assertEqual(fragment_differences(served, {"f.json": [served[0], stale]}), [("f.json", "a", ["access", "name"])])
        self.assertEqual(fragment_differences(served, {"f.json": [served[0], entry("new")]}), [], "an id the registry does not serve yet is not stale")

    def test_a_fragment_holds_only_ids_the_registry_serves_once_the_freight_build_has_run(self):
        served = {s["id"] for s in registry()}
        for name, entries in self.fragments().items():
            for e in entries:
                self.assertIn(e["id"], served, f"{name}: {e['id']} is not in data/sources.json: the freight build has not run since it was added")


if __name__ == "__main__":
    unittest.main()
