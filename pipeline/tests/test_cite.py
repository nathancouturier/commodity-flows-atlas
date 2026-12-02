"""Tests of the citation a publisher's terms ask for (pipeline/common/cite.py) and of its place in the registry (data/sources.json, field `cite`).

C1  the FAO's citation follows the format of its Statistical Database Terms of Use, section 3 "Attribution": the fixed words are the test's own table (quoted from the saved page), the variable parts are the recorded facts
C2  no date is typed: the day accessed and the year of last update are the ones the facts give, and another fact gives another citation
C3  a fact the format needs that is recorded nowhere gives no citation (the FAO's year of last update, CEPII's date of last update, an EIA date that no file holds)
C4  the EIA's acknowledgment: "Source: U.S. Energy Information Administration (Oct 2008)", with the month of the page's own date or of the file read
C5  the registry's writer: `update_sources()` reads the status file, writes `cite`, takes it back when the fact goes, says in the licence text that the citation is not yet printed when its terms ask for one and it has none, and a second call changes nothing
C6  the real registry: every `cite` is one the builder makes from what the repository records, its date is not later than the status file's, and an entry that carries one is one the builder knows

Every file read is tracked, so the tests run on GitHub without the raw downloads.
Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_cite.py"
"""
import copy
import datetime
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
from common import cite  # noqa: E402

REGISTRY = os.path.join(ROOT, "data", "sources.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def raw(path):
    with open(path, "rb") as f:
        return f.read()

UPDATES = os.path.join(ROOT, "data", "_status", "updates.json")

# The format of the FAO's citation, as its Statistical Database Terms of Use give it, section 3 "Attribution" (the page saved on 1 December 2026,
# /tmp/claude-0/audit/work/W3L/U5A/fetched/faostat/terms.html, which is not in the repository): "The citation must follow the following format:"
FAO_FORMAT = "FAO. [YYYY (year of last update)]. [Name of database: Name of dataset OR Name of database]. [Accessed on [DD Month YYYY]]. [URL] Licence: CC-BY-4.0."
# The EIA's example, from its "Copyrights and Reuse" page (read on 25 November 2026): "you should use an acknowledgment, which includes the publication date, such as:"
EIA_EXAMPLE = "Source: U.S. Energy Information Administration (Oct 2008)."

FAO_ENTRY = {"id": "faostat", "name": "FAOSTAT Crops and livestock products (QCL)", "url": "https://www.fao.org/faostat/en/data/QCL"}
FAO_RFB = {"id": "faostat-rfb", "name": "FAOSTAT Fertilizers by Product (RFB)", "url": "https://www.fao.org/faostat/en/data/RFB"}


def fao_pattern():
    """The format as a pattern: its fixed words are escaped as they are, each bracket is a group that holds the kind of fact it names."""
    p = re.escape(FAO_FORMAT)
    p = p.replace(re.escape("[YYYY (year of last update)]"), r"(?P<year>\d{4})")
    p = p.replace(re.escape("[Name of database: Name of dataset OR Name of database]"), r"(?P<names>[^.]+)")
    p = p.replace(re.escape("[Accessed on [DD Month YYYY]]"), r"Accessed on (?P<day>\d{2} (?:%s) \d{4})" % "|".join(cite.MONTHS))
    p = p.replace(re.escape("[URL]"), r"(?P<url>https://\S+)")
    return re.compile("^" + p + "$")


def updates(**over):
    """A made status file: the jobs the citations read, with the facts a test sets."""
    base = {
        "faostat-wna": {"last_success": "2027-03-05T12:04:55Z", "state": {}},
        "baci": {"last_success": "2027-03-05T12:04:40Z", "state": {"version": "V202701"}},
        "eia-intl": {"last_success": "2027-03-09T12:19:58Z", "state": {"sha256": "x"}},
    }
    for k, v in over.items():
        base[k.replace("_", "-")] = v
    return base


class FaoFormat(unittest.TestCase):
    """C1, C2"""

    def test_c1_the_citation_has_the_words_of_the_terms_and_the_recorded_facts(self):
        facts = cite.recorded(updates(faostat_wna={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": 2026}}))
        m = fao_pattern().match(cite.build(FAO_ENTRY, facts))
        self.assertIsNotNone(m, cite.build(FAO_ENTRY, facts))
        self.assertEqual(m["year"], "2026")  # the year of last update the job recorded
        self.assertEqual(m["day"], "05 March 2027")  # the day the job downloaded the files: DD Month YYYY
        self.assertEqual(m["names"], "FAOSTAT: Crops and livestock products")  # the database and the dataset, from the registry entry's own name
        self.assertEqual(m["url"], FAO_ENTRY["url"])
        # the second FAO entry has its own dataset and address
        m = fao_pattern().match(cite.build(FAO_RFB, facts))
        self.assertEqual((m["names"], m["url"]), ("FAOSTAT: Fertilizers by Product", FAO_RFB["url"]))
        # the whole is the format with its brackets filled and nothing else: the words around them are the terms'
        self.assertEqual(cite.build(FAO_ENTRY, facts), "FAO. 2026. FAOSTAT: Crops and livestock products. Accessed on 05 March 2027. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0.")

    def test_c1_the_word_licence_and_the_other_fixed_words_are_there(self):
        facts = cite.recorded(updates(faostat_wna={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": 2026}}))
        text = cite.build(FAO_ENTRY, facts)
        for fixed in ("FAO. ", "Accessed on ", " Licence: CC-BY-4.0."):
            self.assertIn(fixed, text)
        self.assertTrue(text.startswith("FAO. ") and text.endswith(" Licence: CC-BY-4.0."))
        # the table of this file is the format: dropping a word of the builder's output no longer matches it
        for broken in (text.replace("Licence", "License"), text.replace("Accessed on ", "Accessed "), text.replace(" Licence: CC-BY-4.0.", "")):
            self.assertIsNone(fao_pattern().match(broken), broken)

    def test_c2_the_day_and_the_year_are_the_recorded_ones_and_not_typed(self):
        seen = set()
        for day, year in (("2027-03-05", 2026), ("2028-11-30", 2027), ("2029-01-02", 2028)):
            facts = cite.recorded(updates(faostat_wna={"last_success": f"{day}T01:02:03Z", "state": {"fao_updated": year}}))
            m = fao_pattern().match(cite.build(FAO_ENTRY, facts))
            d = datetime.date.fromisoformat(day)
            self.assertEqual((m["year"], m["day"]), (str(year), f"{d.day:02d} {cite.MONTHS[d.month - 1]} {d.year}"))
            seen.add(m["day"])
        self.assertEqual(len(seen), 3, "three facts, three different days")
        # the builder holds no date of its own
        with open(os.path.join(ROOT, "pipeline", "common", "cite.py"), encoding="utf-8") as f:
            src = f.read()
        code = "\n".join(l for l in src.splitlines() if not l.strip().startswith("#"))
        code = re.sub(r'""".*?"""', "", code, flags=re.S)
        self.assertIsNone(re.search(r"\b(?:19|20)\d\d\b", code), "a year typed in the builder")

    def test_c3_no_year_of_last_update_no_citation(self):
        # what the repository records today: the day the files were downloaded, and no year of the FAO's last update
        facts = cite.recorded(updates())
        self.assertIsNone(cite.build(FAO_ENTRY, facts))
        self.assertIsNone(cite.build(FAO_RFB, facts))
        # a year that is not a year is not taken for one
        for bad in ("2026", 2026.5, True, None, 0, 12, 20260, "x"):
            self.assertIsNone(cite.build(FAO_ENTRY, cite.recorded(updates(faostat_wna={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": bad}}))), repr(bad))
        # no day accessed either
        self.assertIsNone(cite.build(FAO_ENTRY, cite.recorded({"faostat-wna": {"last_success": None, "state": {"fao_updated": 2026}}})))
        self.assertIsNone(cite.build(FAO_ENTRY, cite.recorded({})))
        self.assertIsNone(cite.build({"id": "faostat", "name": "Something else", "url": "https://x"}, cite.recorded(updates(faostat_wna={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": 2026}}))))


class OtherSources(unittest.TestCase):
    """C3, C4"""

    def test_c4_the_eia_acknowledgment_has_the_form_of_its_example(self):
        m = re.match(r"^(Source: U\.S\. Energy Information Administration) \(([A-Z][a-z]{2}) (\d{4})\)\.$", EIA_EXAMPLE)
        self.assertIsNotNone(m)
        got = cite.eia(datetime.date(2008, 10, 17))
        self.assertEqual(got + ".", EIA_EXAMPLE, "the month is written as the EIA's own example writes it")
        self.assertEqual(cite.eia(datetime.date(2026, 5, 1)), "Source: U.S. Energy Information Administration (May 2026)")
        self.assertIsNone(cite.eia(None))

    def test_c4_the_month_is_that_of_the_recorded_date(self):
        # the page's own date (registry), and the day the file was read (status file)
        entry = {"id": "eia-chokepoints", "pageUpdated": "2026-03-03"}
        self.assertEqual(cite.build(entry, cite.recorded(updates())), "Source: U.S. Energy Information Administration (Mar 2026)")
        self.assertEqual(cite.build({**entry, "pageUpdated": "2027-12-31"}, cite.recorded(updates())), "Source: U.S. Energy Information Administration (Dec 2027)")
        self.assertEqual(cite.build({"id": "eia-intl"}, cite.recorded(updates())), "Source: U.S. Energy Information Administration (Mar 2027)")
        self.assertEqual(cite.build({"id": "eia-intl"}, cite.recorded(updates(eia_intl={"last_success": "2028-09-09T00:00:00Z", "state": {}}))), "Source: U.S. Energy Information Administration (Sep 2028)")
        self.assertEqual(cite.build({"id": "eia-coal"}, cite.recorded(updates(), {"eia-coal": datetime.date(2026, 10, 1)})), "Source: U.S. Energy Information Administration (Oct 2026)")

    def test_c3_where_no_date_is_recorded_there_is_no_citation(self):
        facts = cite.recorded(updates())
        self.assertIsNone(cite.build({"id": "eia-chokepoints"}, facts), "no page date")
        self.assertIsNone(cite.build({"id": "eia-chokepoints", "pageUpdated": "03/03/2026"}, facts), "a date that is not an ISO day")
        self.assertIsNone(cite.build({"id": "eia-intl"}, cite.recorded({})), "no job ran")
        self.assertIsNone(cite.build({"id": "eia-coal"}, facts), "no meta file day")
        for other in ("eia-ng", "eia-cab-russia", "eia-todayinenergy", "eia-spot", "eia-steo-security"):
            self.assertIsNone(cite.build({"id": other, "pageUpdated": "2026-03-03"}, facts), other)

    def test_c3_baci_has_none_whatever_the_status_holds(self):
        # CEPII's version is recorded, the date of its last update is not: the citation the licence asks for cannot be made
        facts = cite.recorded(updates())
        self.assertEqual(facts["baci"]["version"], "V202701")
        self.assertIsNone(cite.build({"id": "baci", "name": "CEPII BACI bilateral trade database", "url": "https://x"}, facts))

    def test_a_source_the_terms_do_not_name_has_none(self):
        facts = cite.recorded(updates(faostat_wna={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": 2026}}))
        for sid in ("usgs-mcs", "wikipedia", "atlas", "usda-psd", "portwatch"):
            self.assertIsNone(cite.build({"id": sid, "name": "FAOSTAT X (QCL)", "url": "https://x", "pageUpdated": "2026-03-03"}, facts), sid)

    def test_day_reads_a_status_time_or_an_iso_day_and_nothing_else(self):
        self.assertEqual(cite.day("2026-11-22T12:04:55Z"), datetime.date(2026, 11, 22))
        self.assertEqual(cite.day("2026-03-03"), datetime.date(2026, 3, 3))
        for bad in (None, "", "22 November 2026", "2026-02-30", "2026-13-01", "2026-11", 2026):
            self.assertIsNone(cite.day(bad), repr(bad))


class Writer(unittest.TestCase):
    """C5: update_sources() of the registry's writer, on a copy of the data folder."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "commodities"))
        import build_commodities as B

        cls.B = B

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        os.makedirs(os.path.join(self.tmp, "_status"))
        self.saved = self.B.DATA
        self.B.DATA = self.tmp
        self.addCleanup(setattr, self.B, "DATA", self.saved)
        reg = load(REGISTRY)
        for s in reg:
            s.pop("cite", None)
        self.write_registry(reg)

    def write_registry(self, reg):
        with open(os.path.join(self.tmp, "sources.json"), "w", encoding="utf-8") as f:
            json.dump(reg, f, indent=1, ensure_ascii=False)

    def write_status(self, sources):
        with open(os.path.join(self.tmp, "_status", "updates.json"), "w", encoding="utf-8") as f:
            json.dump({"sources": sources}, f)

    def read(self):
        return {s["id"]: s for s in load(os.path.join(self.tmp, "sources.json"))}

    def test_c5_the_citation_is_built_from_the_status_file_and_a_second_call_changes_nothing(self):
        self.write_status(updates())
        self.B.update_sources()
        reg = self.read()
        # the EIA's: the month of the day its bulk file was read (the status file's) and of its page's own date (the registry's)
        self.assertEqual(reg["eia-intl"]["cite"], "Source: U.S. Energy Information Administration (Mar 2027)")
        self.assertEqual(reg["eia-chokepoints"]["cite"], "Source: U.S. Energy Information Administration (Mar 2026)")
        # the FAO's and CEPII's: no year of last update, no date of last update recorded, no citation, and the licence text says so
        for sid in ("faostat", "faostat-rfb", "baci"):
            self.assertNotIn("cite", reg[sid], sid)
            self.assertIn("is not yet printed on the pages", reg[sid]["licence"], sid)
            self.assertIn("recorded nowhere in the repository", reg[sid]["licence"], sid)
        self.assertIn("must follow a format", reg["faostat"]["licence"])
        self.assertNotIn("ask for a citation", reg["faostat"]["licence"])
        before = raw(os.path.join(self.tmp, "sources.json"))
        self.B.update_sources()
        self.assertEqual(raw(os.path.join(self.tmp, "sources.json")), before, "a second call changes nothing")

    def test_c5_a_newer_status_moves_the_citation_and_a_recorded_year_gives_the_fao_its_own(self):
        self.write_status(updates())
        self.B.update_sources()
        self.write_status(updates(eia_intl={"last_success": "2027-07-01T00:00:00Z", "state": {}}, faostat_wna={"last_success": "2027-07-02T08:00:00Z", "state": {"fao_updated": 2027}}))
        self.B.update_sources()
        reg = self.read()
        self.assertEqual(reg["eia-intl"]["cite"], "Source: U.S. Energy Information Administration (Jul 2027)")
        self.assertEqual(reg["faostat"]["cite"], "FAO. 2027. FAOSTAT: Crops and livestock products. Accessed on 02 July 2027. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0.")
        self.assertEqual(reg["faostat-rfb"]["cite"], "FAO. 2027. FAOSTAT: Fertilizers by Product. Accessed on 02 July 2027. https://www.fao.org/faostat/en/data/RFB Licence: CC-BY-4.0.")
        # an entry that has its citation no longer says it is not yet printed
        self.assertNotIn("is not yet printed", reg["faostat"]["licence"])
        self.assertIn("is not yet printed on the pages", reg["baci"]["licence"], "CEPII's still has none")
        # the fact goes (the status file is lost): the citation goes with it
        self.write_status({})
        self.B.update_sources()
        reg = self.read()
        self.assertNotIn("cite", reg["eia-intl"])
        self.assertNotIn("cite", reg["faostat"])
        self.assertIn("is not yet printed on the pages", reg["faostat"]["licence"])
        self.assertIn("cite", reg["eia-chokepoints"], "the page's own date is the registry's")

    def test_c5_no_status_file_is_no_failure(self):
        # the folder exists and holds no updates.json
        self.B.update_sources()
        reg = self.read()
        self.assertNotIn("cite", reg["eia-intl"])
        self.assertIn("cite", reg["eia-chokepoints"])


class RealRegistry(unittest.TestCase):
    """C6"""

    def setUp(self):
        self.reg = load(REGISTRY)
        self.updates = load(UPDATES)["sources"]

    def test_c6_every_cite_is_one_the_builder_makes_and_is_not_later_than_the_status(self):
        facts = cite.recorded(self.updates)
        seen = 0
        for s in self.reg:
            if "cite" not in s:
                continue
            seen += 1
            self.assertIsInstance(s["cite"], str)
            self.assertTrue(s["cite"].strip(), s["id"])
            self.assertTrue(s["id"] in cite.EIA_IDS or s["id"] in cite.FAO_IDS, f"{s['id']}: a citation the builder does not know")
            if s["id"] in cite.EIA_IDS:
                m = re.match(r"^Source: U\.S\. Energy Information Administration \(([A-Z][a-z]{2}) (\d{4})\)$", s["cite"])
                self.assertIsNotNone(m, s["cite"])
                month = [x[:3] for x in cite.MONTHS].index(m[1]) + 1
                if s["id"] == "eia-chokepoints":
                    # the page's own date, which the registry holds: the same month
                    self.assertEqual((int(m[2]), month), (int(s["pageUpdated"][:4]), int(s["pageUpdated"][5:7])))
                if s["id"] == "eia-intl":
                    # the file read: never later than the last time the job ran (the registry is written when the job's files are rebuilt, the status file at every run)
                    last = facts["eia-intl"]["day"]
                    self.assertLessEqual((int(m[2]), month), (last.year, last.month), "the citation is later than the status file")
            else:
                f = fao_pattern().match(s["cite"])
                self.assertIsNotNone(f, s["cite"])
                last = facts["faostat-wna"]["day"]
                self.assertEqual(f["url"], s["url"])
                self.assertLessEqual(datetime.datetime.strptime(f["day"], "%d %B %Y").date(), last, "the day accessed is later than the status file")
        # what the builder makes from the facts is what the registry holds, wherever the fact does not move with the jobs
        self.assertEqual(cite.build(next(s for s in self.reg if s["id"] == "eia-chokepoints"), facts), next(s for s in self.reg if s["id"] == "eia-chokepoints").get("cite"))
        self.assertGreater(seen, 0, "the registry holds a citation")

    def test_c6_an_entry_that_asks_for_a_citation_and_has_none_says_so_in_its_licence_text(self):
        for s in self.reg:
            if s["id"] in cite.NOT_PRINTED:
                if "cite" in s:
                    self.assertNotIn("is not yet printed", s["licence"], s["id"])
                else:
                    self.assertTrue(s["licence"].endswith(cite.NOT_PRINTED[s["id"]]), s["id"])
        faostat = next(s for s in self.reg if s["id"] == "faostat")
        self.assertIn("must follow a format", faostat["licence"], "the FAO's terms say must, and the registry says it")
        self.assertIn("FAO. [YYYY (year of last update)]. [Name of database: Name of dataset]. [Accessed on [DD Month YYYY]]. [URL] Licence: CC-BY-4.0.", faostat["licence"])


if __name__ == "__main__":
    unittest.main()
