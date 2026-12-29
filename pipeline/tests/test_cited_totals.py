"""The figures cited from a study group's press release: the file `pipeline/commodities/cited_totals.json`, its reader `cited.py`, the builder of
`data/reference/metals.json` (`build_reference.py`), the registry entries of the two groups and the `reference` token of `has`.

It reads tracked files only (never `raw/`) and runs no network, so it gives the same result with and without `GITHUB_ACTIONS=true CI=true`.
No figure is typed here: each is read from the file it comes from; the sentences of the two copyright pages are quoted, with the page and the day read.
Each test names the change of a file that it catches.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_cited_totals.py"
"""
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "commodities"))
import build_reference as BR  # noqa: E402
import cited  # noqa: E402

FILE = os.path.join(ROOT, "pipeline", "commodities", "cited_totals.json")
METALS = os.path.join(ROOT, "data", "reference", "metals.json")
INDEX = os.path.join(ROOT, "data", "commodities", "index.json")
REGISTRY = os.path.join(ROOT, "data", "sources.json")

# The copyright pages (https://icsg.org/copyright/, read 1 December 2026; https://www.ilzsg.org/copyright/, read 2 December 2026): their sentence, word for word.
COPYRIGHT = {
    "icsg": "Copyright International Copper Study Group. No part of this site may be reproduced by any means without the prior permission of the International Copper Study Group. "
            "Reasonable extracts are permitted for the purpose of comment or review provided the International Copper Study Group is acknowledged as the source.",
    "ilzsg": "Copyright International Lead and Zinc Study Group. No part of this site may be reproduced by any means without the prior permission of the International Lead and Zinc Study Group. "
             "Reasonable extracts are permitted for the purpose of comment or review provided the International Lead and Zinc Study Group is acknowledged as the source.",
}
DISCLAIMER = {
    "icsg": "(https://icsg.org/index.php/disclaimer/, a copy saved by hand on 8 December 2026) disclaims warranty and liability and has no sentence on reuse",
    "ilzsg": "(https://www.ilzsg.org/disclaimer/, a copy saved by hand on 8 December 2026) disclaims warranty and liability and has no sentence on reuse",
}


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def raw_entries():
    return read(FILE)["entries"]


def registry():
    return {s["id"]: s for s in read(REGISTRY)}


class TheFile(unittest.TestCase):
    def test_the_file_is_valid_against_the_registry(self):
        """Every entry follows the rules of cited.py (the source is a registry id, the days are real, released <= read, the kind is one of the three, https, a drawn entry has maxAgeDays)."""
        es = cited.load()
        self.assertTrue(es)
        self.assertEqual(len(es), len(raw_entries()))

    def test_find_is_in_the_quote_exactly_once_as_a_number(self):
        """Mutation: change one digit of a quote only (the figure of `find` is then in no quote, or inside another number)."""
        for e in raw_entries():
            with self.subTest(e["id"]):
                self.assertEqual(cited.occurrences(e["quote"], e["find"]), 1)
                self.assertEqual(e["quote"].count(e["find"]) >= 1, True)

    def test_a_changed_digit_of_a_quote_is_refused(self):
        for e in raw_entries():
            with self.subTest(e["id"]):
                bad = copy.deepcopy(e)
                i = bad["quote"].index(bad["find"])
                digit = next(k for k, c in enumerate(bad["find"]) if c.isdigit())
                old = bad["quote"][i + digit]
                bad["quote"] = bad["quote"][:i + digit] + ("1" if old != "1" else "2") + bad["quote"][i + digit + 1:]
                self.assertTrue([p for p in cited.problems(bad) if "times as a number" in p])

    def test_the_number_is_not_found_inside_a_longer_number(self):
        e = copy.deepcopy(raw_entries()[0])
        for quote in (f"a {e['find']}9 b", f"a 1{e['find']} b", f"a {e['find']},000 b", f"a 1,{e['find']} b", f"a {e['find']}.5 b"):
            e["quote"] = quote
            self.assertEqual(cited.occurrences(e["quote"], e["find"]), 0, quote)
        e["quote"] = f"a {e['find']} b {e['find']} c"
        self.assertEqual(cited.occurrences(e["quote"], e["find"]), 2)

    def test_the_value_is_parsed_from_find(self):
        for e in raw_entries():
            with self.subTest(e["id"]):
                self.assertEqual(cited.value(e), float(e["find"].replace(",", "")))
                self.assertEqual(cited.fmt(e), e["find"])
        self.assertEqual(cited.value({"id": "x", "find": "28,578"}), 28578)
        self.assertEqual(cited.value({"id": "x", "find": "12.40"}), 12.4)
        with self.assertRaises(cited.CitedError):
            cited.value({"id": "x", "find": "12 kt"})

    def test_days_are_real_and_the_page_is_read_after_its_release(self):
        """Mutation: a release day after the day read, or a day that does not exist."""
        for e in raw_entries():
            with self.subTest(e["id"]):
                self.assertTrue(cited._day(e["released"]) and cited._day(e["read"]))
                self.assertLessEqual(e["released"], e["read"])
        e = copy.deepcopy(raw_entries()[0])
        e["released"] = "2026-02-30"
        self.assertTrue(cited.problems(e))
        e = copy.deepcopy(raw_entries()[0])
        e["released"] = "9999-01-01"
        self.assertTrue([p for p in cited.problems(e) if "before it was released" in p])

    def test_every_kind_is_one_of_the_three_and_none_is_reported(self):
        """Mutation: kind "reported" (the ICSG table's footnote makes every column preliminary), or a kind that is no word."""
        for e in raw_entries():
            self.assertIn(e["kind"], ("preliminary", "forecast", "headline"))
        for name in ("pipeline/commodities/cited_totals.json", "data/reference/metals.json", "web/src/lib/reference.ts", "web/src/components/views/ReferenceBlocks.tsx",
                     "pipeline/commodities/cited.py", "pipeline/commodities/build_reference.py"):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                self.assertIsNone(re.search(r"\breported\b", f.read()), name)
        e = copy.deepcopy(raw_entries()[0])
        e["kind"] = "reported"
        self.assertTrue([p for p in cited.problems(e) if "kind" in p])

    def test_a_forecast_is_the_study_group_of_lead_and_zinc_and_every_row_of_a_group_is_of_its_kind(self):
        """Mutation: copper's kind set to forecast, or an ILZSG row set to preliminary."""
        for e in raw_entries():
            if e["kind"] == "forecast":
                self.assertEqual(e["s"], "ilzsg", e["id"])
            if e["s"] == "icsg":
                self.assertEqual(e["kind"], "preliminary", e["id"])
            if e["s"] == "ilzsg":
                self.assertEqual(e["kind"], "forecast", e["id"])

    def test_a_forecast_of_a_period_before_its_release_is_refused(self):
        e = copy.deepcopy(next(x for x in raw_entries() if x["kind"] == "forecast"))
        e["period"] = str(int(re.search(r"\d{4}", e["released"]).group(0)) - 1)
        self.assertTrue([p for p in cited.problems(e) if "forecast" in p])

    def test_a_drawn_entry_has_its_age_and_the_others_may_not(self):
        """Mutation: maxAgeDays dropped from an entry that is drawn."""
        for e in raw_entries():
            if e["kind"] in cited.DRAWN:
                self.assertIsInstance(e["maxAgeDays"], int, e["id"])
                self.assertGreater(e["maxAgeDays"], 0)
        e = copy.deepcopy(next(x for x in raw_entries() if x["kind"] in cited.DRAWN))
        del e["maxAgeDays"]
        self.assertTrue([p for p in cited.problems(e) if "maxAgeDays" in p])
        e["maxAgeDays"] = 75.5
        self.assertTrue([p for p in cited.problems(e) if "maxAgeDays" in p])

    def test_a_source_that_is_not_in_the_registry_and_a_plain_address_are_refused(self):
        e = copy.deepcopy(raw_entries()[0])
        self.assertTrue([p for p in cited.problems(e, set()) if "not in data/sources.json" in p])
        e["url"] = "http://example.invalid/x"
        self.assertTrue([p for p in cited.problems(e) if "https" in p])

    def test_the_release_day_is_the_one_the_quote_gives(self):
        """Mutation: released changed while the quote says "Date Issued: 23rd November 2026"."""
        n = 0
        for e in raw_entries():
            m = cited.DATE_IN_QUOTE.search(e["quote"])
            if m:
                n += 1
                self.assertEqual(f"{m.group(3)}-{cited.MONTHS.index(m.group(2)) + 1:02d}-{int(m.group(1)):02d}", e["released"], e["id"])
        self.assertGreater(n, 0)
        e = copy.deepcopy(next(x for x in raw_entries() if cited.DATE_IN_QUOTE.search(x["quote"])))
        e["released"] = e["read"]
        if e["released"] == next(x for x in raw_entries() if x["id"] == e["id"])["released"]:
            e["released"] = "2020-01-01"
        self.assertTrue([p for p in cited.problems(e) if "its quote says" in p])

    def test_an_invalid_entry_raises_with_its_id(self):
        """Mutation: drop `released` from an entry: the reader raises and names it."""
        doc = read(FILE)
        victim = doc["entries"][1]
        del victim["released"]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(doc, f)
            with self.assertRaises(cited.CitedError) as cm:
                cited.load(p)
            self.assertTrue(str(cm.exception).startswith(victim["id"]))

    def test_an_id_used_twice_is_refused(self):
        doc = read(FILE)
        doc["entries"].append(copy.deepcopy(doc["entries"][0]))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(doc, f)
            with self.assertRaises(cited.CitedError):
                cited.load(p)

    def test_entries_selects_by_page_and_kind(self):
        es = cited.entries()
        for page in {e["page"] for e in es}:
            self.assertEqual({e["page"] for e in cited.entries(page=page)}, {page})
        for kind in ("preliminary", "forecast"):
            self.assertEqual({e["kind"] for e in cited.entries(kind=kind)} - {kind}, set())
        self.assertEqual(cited.entries(page="no-such-page"), [])


class TheBuilder(unittest.TestCase):
    def test_the_published_file_is_what_the_reader_builds(self):
        """Mutation: a figure typed in the reader or edited in the published file: every row equals the parse of its entry."""
        built = BR.build(cited.load())
        with open(METALS, encoding="utf-8") as f:
            self.assertEqual(f.read(), BR.render(built))
        doc = read(METALS)
        drawn = [e for e in cited.load() if e["kind"] in cited.DRAWN]
        rows = {r["id"]: (page, r) for page, b in doc["cited"].items() for r in b["rows"]}
        self.assertEqual(sorted(rows), sorted(e["id"] for e in drawn))
        for e in drawn:
            page, r = rows[e["id"]]
            self.assertEqual(page, e["page"])
            self.assertEqual(r["v"], cited.value(e))
            self.assertEqual(r["t"], cited.fmt(e))
            self.assertEqual((r["u"], r["y"], r["s"], r["kind"]), (e["unit"], e["period"], e["s"], e["kind"]))

    def test_a_block_has_the_release_of_its_entries(self):
        doc = read(METALS)
        for page, b in doc["cited"].items():
            es = cited.entries(page=page)
            self.assertEqual({e["released"] for e in es}, {b["released"]})
            self.assertEqual({e["maxAgeDays"] for e in es}, {b["maxAgeDays"]})
            self.assertEqual({e["url"] for e in es}, {b["url"]})
            self.assertEqual({e["s"] for e in es}, {b["s"]})
            self.assertTrue(b["title"])

    def test_the_ratio_names_two_rows_of_its_block(self):
        doc = read(METALS)
        n = 0
        for page, b in doc["cited"].items():
            if "ratio" in b:
                n += 1
                ids = {r["id"] for r in b["rows"]}
                self.assertEqual(len(b["ratio"]["of"]), 2)
                self.assertTrue(set(b["ratio"]["of"]) <= ids)
                self.assertGreater(b["ratio"]["digits"], 0)
        self.assertGreater(n, 0)

    def test_the_balance_row_says_what_a_positive_figure_is(self):
        doc = read(METALS)
        rows = [r for b in doc["cited"].values() for r in b["rows"] if r["id"] == "copper-balance"]
        self.assertEqual(len(rows), 1)
        self.assertIn("a positive figure is a surplus", rows[0]["n"])

    def test_twice_leaves_the_file_unchanged_and_an_invalid_entry_leaves_it_untouched(self):
        """Mutation: drop `released` from an entry: the builder prints the reason, exits 1 and the published file keeps its bytes. A second run changes no byte."""
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "cited_totals.json")
            out = os.path.join(d, "reference", "metals.json")
            shutil.copy(FILE, src)
            old_path, old_out = cited.PATH, BR.OUT
            cited.PATH, BR.OUT = src, out
            try:
                self.assertEqual(BR.main(), 0)
                with open(out, "rb") as f:
                    first = f.read()
                self.assertEqual(BR.main(), 0)
                with open(out, "rb") as f:
                    self.assertEqual(f.read(), first)
                self.assertFalse(os.path.exists(out + ".tmp"))
                self.assertEqual(first.decode("utf-8"), BR.render(BR.build(cited.load())))
                doc = read(src)
                del doc["entries"][0]["released"]
                with open(src, "w", encoding="utf-8") as f:
                    json.dump(doc, f)
                self.assertEqual(BR.main(), 1)
                with open(out, "rb") as f:
                    self.assertEqual(f.read(), first)
            finally:
                cited.PATH, BR.OUT = old_path, old_out

    def test_entries_of_one_block_that_differ_in_release_are_refused(self):
        es = copy.deepcopy(cited.load())
        lead = [e for e in es if e["page"] == "lead"]
        lead[1]["released"] = lead[1]["read"] if lead[1]["read"] != lead[1]["released"] else "2020-01-01"
        with self.assertRaises(BR.ReferenceError):
            BR.build(es)

    def test_a_headline_entry_is_not_a_row(self):
        es = copy.deepcopy(cited.load())
        extra = copy.deepcopy(es[0])
        extra.update({"id": "a-headline", "page": "gold", "kind": "headline"})
        del extra["maxAgeDays"]
        doc = BR.build(es + [extra])
        self.assertNotIn("gold", doc["cited"])
        self.assertEqual(doc, BR.build(es))

    def test_the_two_modules_are_pure(self):
        """No network and no raw/: neither module imports a client or reads the raw folder."""
        for name in ("cited.py", "build_reference.py"):
            with open(os.path.join(ROOT, "pipeline", "commodities", name), encoding="utf-8") as f:
                text = f.read()
            for bad in ("import requests", "urllib", "socket", "common.fetch", "from common import fetch", '"raw"', "'raw'", "sec.gov"):
                self.assertNotIn(bad, text, f"{name}: {bad}")


class TheRegistry(unittest.TestCase):
    def test_the_two_entries_quote_their_copyright_page_and_are_no_permission(self):
        """Mutation: drop the copyright sentence from a text, or start it with another word than Copyright."""
        reg = registry()
        for sid in ("icsg", "ilzsg"):
            with self.subTest(sid):
                self.assertIn(sid, reg)
                lic = reg[sid]["licence"]
                self.assertTrue(lic.startswith("Copyright"), lic[:40])
                self.assertIn(COPYRIGHT[sid], lic)
                self.assertIn(DISCLAIMER[sid], lic)
                for bad in ("public domain", "open licence", "free to reuse", "open license"):
                    self.assertNotIn(bad, lic.lower())
                self.assertIn("none is offered as a file", lic)

    def test_each_entry_names_its_publisher_and_its_use_and_the_release_the_file_gives(self):
        reg = registry()
        by_source = {}
        for e in cited.load():
            by_source.setdefault(e["s"], []).append(e)
        for sid, es in by_source.items():
            if sid not in ("icsg", "ilzsg"):
                continue
            with self.subTest(sid):
                for k in ("name", "publisher", "url", "licence", "update", "access", "use"):
                    self.assertTrue(reg[sid].get(k), k)
                self.assertTrue(reg[sid]["url"].startswith("https://"))
                day = max(e["released"] for e in es)
                y, m, d = day.split("-")
                self.assertIn(f"{int(d)} {cited.MONTHS[int(m) - 1]} {y}", reg[sid]["use"])
                self.assertNotIn("20", re.sub(rf"{int(d)} {cited.MONTHS[int(m) - 1]} {y}", "", reg[sid]["use"]))  # no other year or day typed in the use text

    def test_the_rhythm_of_a_release_is_only_what_the_saved_pages_support(self):
        """Mutation: write "about three to four weeks", "twice a year" or "April and October" again in `update` or in a name.
        The ICSG release read was issued 54 days after its data month, and the ILZSG list page holds one release, of a session."""
        reg = registry()
        self.assertEqual(reg["icsg"]["update"], "monthly")
        self.assertEqual(reg["ilzsg"]["update"], "after each session of the Group")
        self.assertTrue(reg["ilzsg"]["name"].endswith("(after each session)"), reg["ilzsg"]["name"])
        for sid in ("icsg", "ilzsg"):
            for k in ("name", "update"):
                text = reg[sid][k].lower()
                for bad in ("twice a year", "weeks after", "april", "october", "about the 23rd"):
                    self.assertNotIn(bad, text, f"{sid} {k}")
        builder = document("pipeline/commodities/build_commodities.py")
        for old in ("about three to four weeks", "twice a year (after", "lead and zinc supply and usage (twice a year)"):
            self.assertNotIn(old, builder, old)
        self.assertIn('{k: s[k] for k in ("name", "update")}', builder)  # an entry already written is corrected from the same strings

    def test_every_source_of_an_entry_is_a_registry_id(self):
        reg = registry()
        for e in raw_entries():
            self.assertIn(e["s"], reg)


class TheHasToken(unittest.TestCase):
    def test_reference_is_in_has_for_exactly_the_pages_of_the_file(self):
        """Mutation: remove the token from a page of the file, or add it to a page that has no block."""
        index = read(INDEX)
        flagged = sorted(e["id"] for e in index if "reference" in e["has"])
        self.assertEqual(flagged, sorted(read(METALS)["cited"]))
        for e in index:
            self.assertEqual(e["has"].count("reference"), min(1, e["has"].count("reference")))

    def test_the_token_follows_history_and_is_written_once(self):
        for e in read(INDEX):
            if "reference" in e["has"] and "history" in e["has"]:
                self.assertEqual(e["has"].index("reference"), e["has"].index("history") + 1, e["id"])


def flat(text):
    return re.sub(r"\s+", " ", text)


def document(name):
    with open(os.path.join(ROOT, *name.split("/")), encoding="utf-8") as f:
        return f.read()


def procedure():
    """The subsection of docs/UPDATING.md for the cited totals, white space folded."""
    text = document("docs/UPDATING.md")
    start = text.index("### Cited totals of the study groups")
    return flat(text[start:text.index("\n### ", start + 4)])


def methodology_bullet():
    text = document("METHODOLOGY.md")
    start = text.index("- **World totals cited from the study groups**")
    return flat(text[start:text.index("\n- **", start + 4)])


def notice_row():
    text = document("NOTICE.md")
    start = text.index("| International Copper Study Group, International Lead and Zinc Study Group |")
    return flat(text[start:text.index("\n", start)])


WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}


class TheDocuments(unittest.TestCase):
    """The texts a maintainer reads: the procedure names every file in which a value of the next update is typed by hand, and those texts follow the file."""

    def test_the_procedure_names_every_file_typed_by_hand_and_every_file_a_builder_writes(self):
        """Mutation: drop one of the names from the subsection."""
        text = procedure()
        for name in ("pipeline/commodities/cited_totals.json", "NOTICE.md", "METHODOLOGY.md", "pipeline/commodities/build_reference.py",
                     "TITLES", "NOTES", "ROW_NOTES", "RATIOS", "pipeline/commodities/build_commodities.py", "STUDY_GROUPS",
                     "web/src/lib/reference.ts", "SOLD", "pipeline/tests/test_cited_totals.py",
                     "data/reference/metals.json", "data/sources.json", "data/commodities/index.json", "DATA_SOURCES.md"):
            self.assertIn(name, text, name)
        self.assertIn("read whole", text)
        for name in ("TITLES", "NOTES", "ROW_NOTES", "RATIOS"):
            self.assertIn(f"{name} = {{", document("pipeline/commodities/build_reference.py"))
        self.assertIn("STUDY_GROUPS = {", document("pipeline/commodities/build_commodities.py"))
        self.assertIn("const SOLD", document("web/src/lib/reference.ts"))

    def test_the_procedure_gives_its_commands_from_the_root_with_their_interpreter(self):
        """Mutation: drop a command, or name a script that does not exist."""
        text = procedure()
        for command in ('.venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_cited_totals.py"',
                        "node --test web/scripts/reference.test.mjs", "node --test web/scripts/validate-data.test.mjs",
                        "node web/scripts/validate-data.mjs", "node web/scripts/guard-data.mjs",
                        ".venv/bin/python -I pipeline/common/notice_lists.py --check", ".venv/bin/python -I pipeline/common/sources_table.py --check",
                        ".venv/bin/python -I pipeline/commodities/build_reference.py", ".venv/bin/python -I pipeline/commodities/build_commodities.py",
                        "BASE=<address of the built site, with the slash> node web/scripts/check-provenance.mjs"):
            self.assertIn(command, text, command)
        for path in re.findall(r"(?:pipeline|web)/(?:[\w.]+/)+[\w.]+\.(?:py|mjs)", text):
            self.assertTrue(os.path.exists(os.path.join(ROOT, path)), path)
        self.assertNotIn("check-provenance.mjs`,", text)  # the browser check is not listed with the validators

    def test_the_age_rule_is_worded_as_the_code_applies_it(self):
        """Mutation: write "no younger than" for the age of a release."""
        text = procedure()
        self.assertIn("no older than its `maxAgeDays`", text)
        self.assertNotIn("no younger", text)
        self.assertIn("older than its `maxAgeDays`", methodology_bullet())

    def test_the_procedure_states_the_rhythm_and_the_scope_as_the_project_stands(self):
        """Mutation: put back "about the 23rd of each month", "after its April and October sessions" or "waits for the owner's decision".
        The days of the releases read come from the file; the scope is the entries of the file."""
        text = procedure()
        for bad in ("23rd of each month", "April and October", "waits for the owner", "owner's decision", "nothing more is added before"):
            self.assertNotIn(bad, text, bad)
        # no rhythm of the ILZSG is saved on a page that the repository holds: the forecasts follow the sessions of the Group, whatever their number a year
        for bad in ("twice-yearly", "twice yearly", "twice a year", "twice per year"):
            self.assertNotIn(bad, text.lower(), bad)
        es = [e for e in cited.load() if e["kind"] in cited.DRAWN]
        for sid, word in (("icsg", "ICSG"), ("ilzsg", "ILZSG")):
            day = max(e["released"] for e in es if e["s"] == sid)
            y, m, d = day.split("-")
            self.assertIn(f"{int(d)} {cited.MONTHS[int(m) - 1]} {y}", text, word)
        self.assertIn("Open the list page to see whether a newer one exists", text)
        self.assertIn(f"only the {WORDS[len(es)]} figures listed in `cited_totals.json` are shown", text)

    def test_the_block_is_said_to_stand_where_the_page_draws_it(self):
        """Mutation: write "above the country tables": the block is mounted by MetalFigures, after the tables and the lanes."""
        text = methodology_bullet()
        self.assertIn("below the country tables", text)
        self.assertNotIn("above the country tables", text)
        view = document("web/src/components/views/CommodityView.tsx")
        for above in ("{kindEl('exports', true)}", "{kindEl('imports', true)}", "<LaneSummary ", "<CommodityMonthly ", "{kindEl('production')}", "{kindEl('reserves')}"):
            self.assertEqual(view.count(above), 1, above)
            self.assertLess(view.index(above), view.index("<MetalFigures"), above)

    def test_the_counts_and_the_ages_of_the_texts_follow_the_file(self):
        """Mutation: add or remove an entry, or change a maxAgeDays, without reading the texts."""
        es = [e for e in cited.load() if e["kind"] in cited.DRAWN]
        self.assertIn(f"{WORDS[len(es)].capitalize()} figures", notice_row())
        bullet = methodology_bullet()
        copper = [e for e in es if e["page"] == "copper"]
        self.assertIn(f"{WORDS[len(copper)]} figures of the International Copper Study", bullet)
        for page, ages in (("copper", {e["maxAgeDays"] for e in copper}),
                           ("lead and zinc", {e["maxAgeDays"] for e in es if e["page"] in ("lead", "zinc")})):
            self.assertEqual(len(ages), 1, page)
            self.assertIn(f"{page} {ages.pop()} days", bullet)

    def test_the_copyright_pages_are_dated_where_the_documents_quote_them(self):
        """The day each copyright page was read is typed in STUDY_GROUPS, the registry texts, NOTICE.md, METHODOLOGY.md and this file's quotations: one day each."""
        groups = {"icsg": "https://icsg.org/copyright/", "ilzsg": "https://www.ilzsg.org/copyright/"}
        reg = registry()
        for sid, address in groups.items():
            day = re.search(re.escape(address) + r", read (\d{1,2} \w+ \d{4})", reg[sid]["licence"])
            self.assertIsNotNone(day, sid)
            for where, text in (("NOTICE.md", notice_row()), ("METHODOLOGY.md", methodology_bullet())):
                self.assertRegex(text, re.escape(address) + r"\)?,? read " + re.escape(day.group(1)), f"{where} {sid}")


if __name__ == "__main__":
    unittest.main()
