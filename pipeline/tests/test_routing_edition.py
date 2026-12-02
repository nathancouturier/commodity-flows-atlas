"""Tests of the edition of the routing network (pipeline/freight/routing_edition.py): the version of the installed
searoute package and the date its changelog gives, read from the package, never typed; the registry entry the builder
writes from them; and the texts that quote them.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_routing_edition.py"
"""
import copy
import json
import os
import re
import sys
import unittest
from importlib import metadata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))

import routing_edition as RE  # noqa: E402

REGISTRY = os.path.join(ROOT, "data", "sources.json")


def registry_entry():
    with open(REGISTRY, encoding="utf-8") as f:
        return next(s for s in json.load(f) if s["id"] == RE.SOURCE_ID)


def package_text():
    return metadata.distribution(RE.PACKAGE).read_text("METADATA")


def changelog_line(version):
    """The date of the changelog line of `version` read in the simplest way: the line that starts with it."""
    for line in package_text().splitlines():
        if line.startswith(version + " ("):
            return line[len(version) + 2:].rstrip(") \t")
    return None


def made(*lines):
    """A package description with a changelog made of (version, DD/MM/YYYY) lines."""
    out = ["Not for routing purposes!", "", "Changelog", "---------", ""]
    for version, date in lines:
        out += [f"{version} ({date})", "-" * (len(version) + len(date) + 3), "- something changed", ""]
    return "\n".join(out)


class EditionFromThePackage(unittest.TestCase):
    def test_the_version_is_the_installed_one(self):
        self.assertEqual(RE.network_edition()["version"], metadata.version("searoute"))

    def test_the_date_is_the_changelog_line_of_the_installed_version_read_a_second_way(self):
        ed = RE.network_edition()
        line = changelog_line(ed["version"])
        self.assertIsNotNone(line, "the installed package carries no changelog line for its own version")
        day, month, year = line.split("/")
        self.assertEqual(ed["released"], f"{year}-{month}-{day}")

    def test_released_is_an_iso_date_whose_changelog_line_exists_in_the_package_text(self):
        ed = RE.network_edition()
        self.assertRegex(ed["released"], r"^\d{4}-\d{2}-\d{2}$")
        year, month, day = ed["released"].split("-")
        self.assertIn(f"\n{ed['version']} ({day}/{month}/{year})\n", package_text())

    def test_the_edition_has_exactly_the_two_fields(self):
        self.assertEqual(sorted(RE.network_edition()), ["released", "version"])


class TheLineOfTheVersion(unittest.TestCase):
    def test_two_releases_with_one_date_and_two_with_different_dates(self):
        text = made(("1.5.0", "15/03/2026"), ("1.6.0", "16/03/2026"))
        self.assertEqual(RE.changelog_date(text, "1.6.0"), "2026-03-16")
        self.assertEqual(RE.changelog_date(text, "1.5.0"), "2026-03-15")
        same = made(("1.5.0", "15/03/2026"), ("1.6.0", "15/03/2026"))
        self.assertEqual(RE.changelog_date(same, "1.6.0"), "2026-03-15")

    def test_a_longer_version_does_not_answer_for_a_shorter_one(self):
        text = made(("11.6.0", "01/01/2030"), ("1.6.0", "15/03/2026"))
        self.assertEqual(RE.changelog_date(text, "1.6.0"), "2026-03-15")
        self.assertIsNone(RE.changelog_date(made(("11.6.0", "01/01/2030")), "1.6.0"))

    def test_a_line_that_only_mentions_the_version_is_not_the_changelog_line(self):
        text = made(("1.5.0", "15/03/2026")) + "\nSee 1.6.0 (16/03/2026) for the new graph interface.\n"
        self.assertIsNone(RE.changelog_date(text, "1.6.0"))

    def test_the_dots_of_the_version_are_not_wildcards(self):
        self.assertIsNone(RE.changelog_date(made(("1x6y0", "15/03/2026")), "1.6.0"))

    def test_a_text_without_the_line_gives_none_and_does_not_raise(self):
        for text in (made(("1.5.0", "15/03/2026")), "", None, "1.6.0\n-----\n"):
            self.assertIsNone(RE.changelog_date(text, "1.6.0"))

    def test_a_date_that_does_not_exist_gives_none(self):
        self.assertIsNone(RE.changelog_date(made(("1.6.0", "31/02/2026")), "1.6.0"))
        self.assertIsNone(RE.changelog_date(made(("1.6.0", "15/3/2026")), "1.6.0"))

    def test_an_unreadable_description_gives_none_and_does_not_raise(self):
        class Broken:
            def get_payload(self):
                raise RuntimeError("no description")

        real = metadata.metadata
        metadata.metadata = lambda name: Broken()
        try:
            ed = RE.network_edition()
        finally:
            metadata.metadata = real
        self.assertEqual(ed["version"], metadata.version("searoute"))
        self.assertIsNone(ed["released"])


class TheRegistry(unittest.TestCase):
    def test_the_entry_carries_the_installed_version_and_the_changelog_date(self):
        entry, ed = registry_entry(), RE.network_edition()
        self.assertEqual(entry["version"], ed["version"],
                         "data/sources.json and the installed searoute disagree: run pipeline/freight/build_freight.py")
        self.assertEqual(entry["released"], ed["released"])
        self.assertRegex(entry["released"], r"^\d{4}-\d{2}-\d{2}$")

    def test_the_pin_is_the_installed_version(self):
        with open(os.path.join(ROOT, "pipeline", "requirements-lock.txt"), encoding="utf-8") as f:
            pinned = re.search(r"^searoute==(\S+)$", f.read(), re.M).group(1)
        self.assertEqual(pinned, metadata.version("searoute"))

    def test_the_access_text_does_not_type_the_version(self):
        self.assertNotIn(registry_entry()["version"], registry_entry()["access"])

    def test_the_step_of_the_builder_writes_the_same_bytes_twice(self):
        with open(REGISTRY, encoding="utf-8") as f:
            reg = json.load(f)
        once = copy.deepcopy(reg)
        self.assertEqual(RE.stamp_registry(once, RE.network_edition()), [])
        twice = copy.deepcopy(once)
        RE.stamp_registry(twice, RE.network_edition())
        dump = lambda r: json.dumps(r, indent=1, ensure_ascii=False)  # noqa: E731 the builder's own call
        self.assertEqual(dump(once), dump(twice))
        # and the published file is what the step writes: nothing in the registry is left for a hand
        self.assertEqual(dump(once), dump(reg))

    def test_a_missing_date_keeps_both_previous_fields_and_warns(self):
        # a new version is never written beside the date of the previous one: the pages would print "SeaRoute 1.0 · 2020"
        reg = [{"id": RE.SOURCE_ID, "version": "0.9", "released": "2020-01-02"}]
        notes = RE.stamp_registry(reg, {"version": "1.0", "released": None})
        self.assertEqual(reg[0]["version"], "0.9")
        self.assertEqual(reg[0]["released"], "2020-01-02")
        self.assertEqual(len(notes), 1)
        self.assertIn("WARNING", notes[0])
        self.assertIn("1.0", notes[0], "the warning names the version whose date is missing")
        self.assertIn("0.9", notes[0], "and the version the registry keeps")
        self.assertNotIn(None, reg[0].values())

    def test_a_missing_date_leaves_the_registry_to_the_test_that_ties_it_to_the_package(self):
        # the build goes on; the entry no longer names the installed version, which test_the_entry_carries_the_installed_version... refuses
        installed = RE.network_edition()
        with open(REGISTRY, encoding="utf-8") as f:
            reg = json.load(f)
        entry = next(s for s in reg if s["id"] == RE.SOURCE_ID)
        entry["version"], entry["released"] = "0.0.1", "2000-01-02"
        RE.stamp_registry(reg, {"version": installed["version"], "released": None})
        self.assertEqual((entry["version"], entry["released"]), ("0.0.1", "2000-01-02"))
        self.assertNotEqual(entry["version"], installed["version"])
        # and with the date the same call writes the pair, version and date together
        self.assertEqual(RE.stamp_registry(reg, installed), [])
        self.assertEqual((entry["version"], entry["released"]), (installed["version"], installed["released"]))

    def test_a_missing_date_on_a_new_entry_writes_no_null_and_no_version(self):
        reg = [{"id": RE.SOURCE_ID}]
        notes = RE.stamp_registry(reg, {"version": "1.0", "released": None})
        self.assertEqual(reg, [{"id": RE.SOURCE_ID}])
        self.assertEqual(len(notes), 1)

    def test_a_registry_without_the_entry_does_not_raise(self):
        reg = [{"id": "atlas"}]
        self.assertEqual(len(RE.stamp_registry(reg, RE.network_edition())), 1)
        self.assertEqual(reg, [{"id": "atlas"}])


class TheRouteCachesAreUntouched(unittest.TestCase):
    """routing.version() hashes routing.py: a line added there (even a comment) discards pipeline/cache/route_cache.json."""

    def read(self, rel):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()

    def test_routing_does_not_name_the_edition_module(self):
        self.assertNotIn("routing_edition", self.read("pipeline/freight/routing.py"))

    def test_the_edition_module_does_not_import_routing(self):
        src = self.read("pipeline/freight/routing_edition.py")
        self.assertIsNone(re.search(r"^\s*(import|from)\s+routing\b", src, re.M))
        self.assertNotIn("urllib", src)
        self.assertNotIn("requests", src)

    def test_the_key_of_the_committed_route_cache_is_the_key_of_the_code(self):
        import routing as RT

        with open(os.path.join(ROOT, "pipeline", "cache", "route_cache.json"), "rb") as f:
            head = f.read(200).decode("utf-8", "replace")
        key = re.search(r'"_v"\s*:\s*"([0-9a-f]+)"', head)
        self.assertIsNotNone(key, "the route cache has no key at its start")
        self.assertEqual(key.group(1), RT.VERSION,
                         "routing.py (or a table it hashes) changed: the route caches would be discarded at the next build")


class TheTexts(unittest.TestCase):
    def read(self, rel):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()

    def test_methodology_quotes_the_date_of_the_registry(self):
        entry = registry_entry()
        year, month, day = entry["released"].split("-")
        self.assertIn(f'dates version {entry["version"]} "{day}/{month}/{year}"', self.read("METHODOLOGY.md"))

    def test_notice_quotes_the_version_and_the_date_of_the_registry(self):
        entry = registry_entry()
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                  "November", "December"]
        year, month, day = entry["released"].split("-")
        notice = self.read("NOTICE.md")
        flat = " ".join(notice.split())
        self.assertIn(f"({entry['version']}, pinned in `pipeline/requirements-lock.txt`)", flat)
        self.assertIn(f"the date of its changelog ({int(day)} {months[int(month) - 1]} {year})", flat)

    def test_both_documents_quote_the_sentence_of_the_package_readme(self):
        sentence = ("Not for routing purposes! This library was developed to generate realistic-looking sea routes for "
                    "visualizations of maritime routes, not for mariners to route their ships.")
        readme = " ".join(package_text().replace("**", "").split())  # the README sets the first words in bold
        self.assertTrue(sentence in readme, "the package README no longer carries the sentence the documents quote")
        for rel in ("METHODOLOGY.md", "NOTICE.md"):
            self.assertIn(sentence, " ".join(self.read(rel).split()), rel)

    def test_the_about_window_reads_the_two_fields_of_the_registry(self):
        src = self.read("web/src/components/AboutDialog.tsx")
        self.assertIn("net.version", src)
        self.assertIn("net.released", src)
        self.assertNotIn(registry_entry()["released"], src)


if __name__ == "__main__":
    unittest.main()
