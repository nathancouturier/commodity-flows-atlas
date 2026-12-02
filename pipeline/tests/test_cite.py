"""Tests of the citation a publisher's terms ask for (pipeline/common/cite.py) and of its place in the registry (data/sources.json, field `cite`).

C1  the FAO's citation follows the format of its Statistical Database Terms of Use, section 3 "Attribution": the fixed words are the test's own table (quoted from the saved page), the variable parts are the recorded facts
C2  no date is typed: the day accessed and the year of last update are the ones the facts give, and another fact gives another citation
C3  a fact the format needs that is recorded for the edition held gives no citation (the FAO's date of last update after a newer download, CEPII's date for another version, an EIA date that no file holds)
C4  the EIA's acknowledgment: "Source: U.S. Energy Information Administration (Oct 2008)", with the month of a date the EIA itself gives (its page's, its file's) and never the day the atlas read a file
C5  the registry's writer: `update_sources()` reads the status file and the file of editions, writes `cite`, takes it back when the fact goes, says in the licence text that the citation is not yet printed when its terms ask for one and it has none, and a second call changes nothing
C6  the real registry: every `cite` is one the builder makes from what the repository records, its date is not later than the status file's, and an entry that carries one is one the builder knows
C7  CEPII's citation: the producer, the dataset, the version, the date of last update and the licence, only for the version the date describes
C8  the file of editions (pipeline/cache/source_editions.json): every fact has its edition, its date, the day it was read and how, and the dates agree with the header text kept beside them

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


EDITIONS = os.path.join(ROOT, "pipeline", "cache", "source_editions.json")

# made editions: the file's own shape, with dates a test sets
def editions(**over):
    base = {
        "baci": {"edition": "V202701", "updated": "2027-01-29", "read": "2027-03-01"},
        "faostat": {"edition": "Production_Crops_Livestock_E_All_Data_(Normalized).zip", "updated": "2026-12-30", "read": "2027-03-06"},
        "faostat-rfb": {"edition": "Inputs_FertilizersProduct_E_All_Data_(Normalized).zip", "updated": "2027-02-02", "read": "2027-03-06"},
    }
    for k, v in over.items():
        base[k.replace("_", "-")] = v
    return base


BACI_ENTRY = {"id": "baci", "name": "CEPII BACI bilateral trade database", "publisher": "CEPII", "licence": "Etalab Open Licence 2.0, as the CEPII states on its BACI page"}
FAO_ACCESS = {"faostat": {"access": "Bulk zip Production_Crops_Livestock_E_All_Data_(Normalized).zip, one download"},
              "faostat-rfb": {"access": "Bulk zip Inputs_FertilizersProduct_E_All_Data_(Normalized).zip, at most every 80 days"}}
FAO_ENTRY.update(FAO_ACCESS["faostat"])
FAO_RFB.update(FAO_ACCESS["faostat-rfb"])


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


def facts_of(fao_state=None, eds=None, **upd):
    """The facts of a made status file (with the FAO job's `state.fao_updated` when given) and of made editions (the file's, unless `eds` is given)."""
    if fao_state is not None:
        upd.setdefault("faostat_wna", {"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": fao_state}})
    return cite.recorded(updates(**upd), None, editions() if eds is None else eds)


class FaoFormat(unittest.TestCase):
    """C1, C2, C3"""

    FETCHED = {"faostat": "2026-12-30", "faostat-rfb": "2027-02-02"}  # what the fetcher recorded with the download of 5 March 2027

    def test_c1_the_citation_has_the_words_of_the_terms_and_the_recorded_facts(self):
        facts = facts_of(self.FETCHED)
        m = fao_pattern().match(cite.build(FAO_ENTRY, facts))
        self.assertIsNotNone(m, cite.build(FAO_ENTRY, facts))
        self.assertEqual(m["year"], "2026")  # the year of the header the fetcher recorded
        self.assertEqual(m["day"], "05 March 2027")  # the day the job downloaded the files: DD Month YYYY
        self.assertEqual(m["names"], "FAOSTAT: Crops and livestock products")  # the database and the dataset, from the registry entry's own name
        self.assertEqual(m["url"], FAO_ENTRY["url"])
        # the second FAO entry has its own dataset, address and header
        m = fao_pattern().match(cite.build(FAO_RFB, facts))
        self.assertEqual((m["names"], m["url"], m["year"]), ("FAOSTAT: Fertilizers by Product", FAO_RFB["url"], "2027"))
        # the whole is the format with its brackets filled and nothing else: the words around them are the terms'
        self.assertEqual(cite.build(FAO_ENTRY, facts), "FAO. 2026. FAOSTAT: Crops and livestock products. Accessed on 05 March 2027. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0.")

    def test_c1_the_word_licence_and_the_other_fixed_words_are_there(self):
        text = cite.build(FAO_ENTRY, facts_of(self.FETCHED))
        for fixed in ("FAO. ", "Accessed on ", " Licence: CC-BY-4.0."):
            self.assertIn(fixed, text)
        self.assertTrue(text.startswith("FAO. ") and text.endswith(" Licence: CC-BY-4.0."))
        # the table of this file is the format: dropping a word of the builder's output no longer matches it
        for broken in (text.replace("Licence", "License"), text.replace("Accessed on ", "Accessed "), text.replace(" Licence: CC-BY-4.0.", "")):
            self.assertIsNone(fao_pattern().match(broken), broken)

    def test_c2_the_day_and_the_year_are_the_recorded_ones_and_not_typed(self):
        seen = set()
        for accessed, updated in (("2027-03-05", "2026-12-30"), ("2028-11-30", "2027-06-01"), ("2029-01-02", "2028-12-31")):
            facts = cite.recorded(updates(faostat_wna={"last_success": f"{accessed}T01:02:03Z", "state": {"fao_updated": {"faostat": updated}}}))
            m = fao_pattern().match(cite.build(FAO_ENTRY, facts))
            d = datetime.date.fromisoformat(accessed)
            self.assertEqual((m["year"], m["day"]), (updated[:4], f"{d.day:02d} {cite.MONTHS[d.month - 1]} {d.year}"))
            seen.add((m["year"], m["day"]))
        self.assertEqual(len(seen), 3, "three facts, three different citations")
        # the year is the one of the header's date, whatever the day accessed
        facts = cite.recorded(updates(faostat_wna={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": {"faostat": "2025-12-31"}}}))
        self.assertTrue(cite.build(FAO_ENTRY, facts).startswith("FAO. 2025. "))
        # the builder holds no date of its own
        with open(os.path.join(ROOT, "pipeline", "common", "cite.py"), encoding="utf-8") as f:
            src = f.read()
        code = "\n".join(l for l in src.splitlines() if not l.strip().startswith("#"))
        code = re.sub(r'""".*?"""', "", code, flags=re.S)
        self.assertIsNone(re.search(r"\b(?:19|20)\d\d\b", code), "a year typed in the builder")

    def test_c3_no_date_of_last_update_no_citation(self):
        # the download is recorded, no header and no edition read: nothing to say about the year of last update
        facts = cite.recorded(updates(), None, {})
        self.assertIsNone(cite.build(FAO_ENTRY, facts))
        self.assertIsNone(cite.build(FAO_RFB, facts))
        # a header that is not a day is not taken for one; neither is one later than the download
        for bad in ("2026", 2026, 2026.5, True, None, "x", "2027-13-01", "2027-03-06", {"a": 1}, ["2026-01-01"]):
            for fetched in ({"faostat": bad}, bad):
                got = cite.build(FAO_ENTRY, cite.recorded(updates(faostat_wna={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": fetched}}), None, {}))
                self.assertIsNone(got, repr(fetched))
        # no day accessed either
        self.assertIsNone(cite.build(FAO_ENTRY, cite.recorded({"faostat-wna": {"last_success": None, "state": {"fao_updated": {"faostat": "2026-12-30"}}}}, None, editions())))
        self.assertIsNone(cite.build(FAO_ENTRY, cite.recorded({}, None, editions())))
        self.assertIsNone(cite.build({"id": "faostat", "name": "Something else", "url": "https://x", **FAO_ACCESS["faostat"]}, facts_of(self.FETCHED)))

    def test_c3_the_header_read_on_the_files_counts_for_the_edition_it_describes(self):
        # editions(): faostat updated 2026-12-30, read 2027-03-06; the download of 2027-03-05 is on or after the date and not after the reading
        facts = facts_of()
        self.assertTrue(cite.build(FAO_ENTRY, facts).startswith("FAO. 2026. "))
        self.assertTrue(cite.build(FAO_RFB, facts).startswith("FAO. 2027. "))
        # a download before the date the file was modified is not that file
        for downloaded in ("2026-12-29T23:59:59Z",):
            f = cite.recorded(updates(faostat_wna={"last_success": downloaded, "state": {}}), None, editions())
            self.assertIsNone(cite.build(FAO_ENTRY, f), downloaded)
        # a download on the day of the header is that file
        f = cite.recorded(updates(faostat_wna={"last_success": "2026-12-30T00:00:00Z", "state": {}}), None, editions())
        self.assertIn("Accessed on 30 December 2026", cite.build(FAO_ENTRY, f))
        # a download later than the day the header was read may be a newer edition: no citation from the header read, until the fetcher records its own
        for downloaded in ("2027-03-07T00:00:00Z", "2028-01-01T00:00:00Z"):
            f = cite.recorded(updates(faostat_wna={"last_success": downloaded, "state": {}}), None, editions())
            self.assertIsNone(cite.build(FAO_ENTRY, f), downloaded)
            self.assertIsNone(cite.build(FAO_RFB, f), downloaded)
        f = cite.recorded(updates(faostat_wna={"last_success": "2027-03-06T23:00:00Z", "state": {}}), None, editions())
        self.assertIsNotNone(cite.build(FAO_ENTRY, f), "the day the header was read is still that edition")
        # a newer download whose header the fetcher recorded has its own citation, with the newer year
        f = cite.recorded(updates(faostat_wna={"last_success": "2028-01-05T00:00:00Z", "state": {"fao_updated": {"faostat": "2028-01-03"}}}), None, editions())
        self.assertTrue(cite.build(FAO_ENTRY, f).startswith("FAO. 2028. "))
        self.assertIn("Accessed on 05 January 2028", cite.build(FAO_ENTRY, f))
        self.assertIsNone(cite.build(FAO_RFB, f), "the other file's header was not recorded and its edition read is older than the download")
        # a newer download whose answer had no header recorded none (the fetcher replaces the earlier ones): no citation
        f = cite.recorded(updates(faostat_wna={"last_success": "2028-01-05T00:00:00Z", "state": {"fao_updated": {}}}), None, editions())
        self.assertIsNone(cite.build(FAO_ENTRY, f))
        # the edition read is for the file the registry entry names
        other = {**FAO_ENTRY, "access": "Bulk zip Another_File_E_All_Data_(Normalized).zip"}
        self.assertIsNone(cite.build(other, facts))
        # a fact of the editions file that lacks a part is no fact
        for broken in ({"edition": "", "updated": "2026-12-30", "read": "2027-03-06"}, {"edition": FAO_ENTRY["access"], "updated": "2026-12-30"}, {"updated": "2026-12-30", "read": "2027-03-06"},
                       {"edition": "Production_Crops_Livestock_E_All_Data_(Normalized).zip", "updated": "30 December 2026", "read": "2027-03-06"}, "x", None):
            self.assertIsNone(cite.build(FAO_ENTRY, facts_of(eds=editions(faostat=broken))), repr(broken))


class OtherSources(unittest.TestCase):
    """C3, C4, C7"""

    def test_c4_the_eia_acknowledgment_has_the_form_of_its_example(self):
        m = re.match(r"^(Source: U\.S\. Energy Information Administration) \(([A-Z][a-z]{2}) (\d{4})\)\.$", EIA_EXAMPLE)
        self.assertIsNotNone(m)
        got = cite.eia(datetime.date(2008, 10, 17))
        self.assertEqual(got + ".", EIA_EXAMPLE, "the month is written as the EIA's own example writes it")
        self.assertEqual(cite.eia(datetime.date(2026, 5, 1)), "Source: U.S. Energy Information Administration (May 2026)")
        self.assertIsNone(cite.eia(None))

    def test_c4_the_month_is_that_of_a_date_the_eia_gives(self):
        # the page's own date (registry), and the date of the file (the meta file of the coal file: the Last-Modified date of the zip)
        entry = {"id": "eia-chokepoints", "pageUpdated": "2026-03-03"}
        self.assertEqual(cite.build(entry, cite.recorded(updates())), "Source: U.S. Energy Information Administration (Mar 2026)")
        self.assertEqual(cite.build({**entry, "pageUpdated": "2027-12-31"}, cite.recorded(updates())), "Source: U.S. Energy Information Administration (Dec 2027)")
        self.assertEqual(cite.build({"id": "eia-coal"}, cite.recorded(updates(), {"eia-coal": datetime.date(2026, 10, 1)})), "Source: U.S. Energy Information Administration (Oct 2026)")

    def test_c4_the_day_the_atlas_read_a_file_is_never_the_publication_date(self):
        # the status holds the day the international data file was read (and no date of the EIA's): there is no citation, whatever that day is
        for read in ("2027-03-09T12:19:58Z", "2026-11-22T12:19:58Z", "2028-09-09T00:00:00Z"):
            facts = cite.recorded(updates(eia_intl={"last_success": read, "state": {"sha256": "x"}}), None, editions())
            self.assertIsNone(cite.build({"id": "eia-intl", "name": "EIA International Energy Data"}, facts), read)
        # the same for the other EIA entries: only a date the EIA gives counts, and the day a job ran is none
        facts = cite.recorded(updates(), None, editions())
        for sid in ("eia-intl", "eia-coal", "eia-chokepoints", "eia-ng", "eia-spot"):
            self.assertIsNone(cite.build({"id": sid}, facts), sid)
        self.assertNotIn("eia-intl", cite.EIA_IDS)
        # `data_to` of the status entry is the end of the coverage (the newest `last_updated` of the file's series): not a publication date either
        facts = cite.recorded(updates(eia_intl={"last_success": "2027-03-09T12:19:58Z", "data_to": "2027-03-07", "state": {}}))
        self.assertIsNone(cite.build({"id": "eia-intl"}, facts))

    def test_c3_where_no_date_is_recorded_there_is_no_citation(self):
        facts = cite.recorded(updates())
        self.assertIsNone(cite.build({"id": "eia-chokepoints"}, facts), "no page date")
        self.assertIsNone(cite.build({"id": "eia-chokepoints", "pageUpdated": "03/03/2026"}, facts), "a date that is not an ISO day")
        self.assertIsNone(cite.build({"id": "eia-coal"}, facts), "no meta file day")
        for other in ("eia-ng", "eia-cab-russia", "eia-todayinenergy", "eia-spot", "eia-steo-security"):
            self.assertIsNone(cite.build({"id": other, "pageUpdated": "2026-03-03"}, facts), other)

    def test_c7_cepii_has_its_citation_for_the_version_its_date_describes(self):
        facts = facts_of()
        self.assertEqual(facts["baci"]["version"], "V202701")
        self.assertEqual(cite.build(BACI_ENTRY, facts), "CEPII, BACI, version 202701, last update 29 January 2027 (Etalab Open Licence 2.0)")
        # the date is written without a leading zero, as CEPII's page writes it
        self.assertIn("last update 5 January 2027 (", cite.build(BACI_ENTRY, facts_of(eds=editions(baci={"edition": "V202701", "updated": "2027-01-05", "read": "2027-03-01"}))))
        # another version recorded: the date describes the version before, so there is no citation
        for version in ("V202801", "V202601", "202701", None, ""):
            f = facts_of(baci={"last_success": "2027-03-05T12:04:40Z", "state": {"version": version}})
            self.assertIsNone(cite.build(BACI_ENTRY, f), repr(version))
        # no version recorded, no edition read, no job run: nothing
        self.assertIsNone(cite.build(BACI_ENTRY, cite.recorded(updates(), None, {})))
        self.assertIsNone(cite.build(BACI_ENTRY, cite.recorded({}, None, editions())))
        self.assertIsNone(cite.build(BACI_ENTRY, cite.recorded(updates(), None, editions(baci={"edition": "V202701", "updated": "x", "read": "2027-03-01"}))))
        # the licence's short name is the registry's: another licence text gives no citation made up for it
        self.assertIsNone(cite.build({**BACI_ENTRY, "licence": "Open data"}, facts))
        self.assertIn("(Etalab Open Licence 2.0)", cite.build({**BACI_ENTRY, "licence": "Etalab Open Licence 2.0, as the CEPII states"}, facts))

    def test_a_source_the_terms_do_not_name_has_none(self):
        facts = facts_of({"faostat": "2026-12-30"})
        for sid in ("usgs-mcs", "wikipedia", "atlas", "usda-psd", "portwatch"):
            self.assertIsNone(cite.build({"id": sid, "name": "FAOSTAT X (QCL)", "url": "https://x", "pageUpdated": "2026-03-03", "publisher": "CEPII"}, facts), sid)

    def test_day_reads_a_status_time_or_an_iso_day_and_nothing_else(self):
        self.assertEqual(cite.day("2026-11-22T12:04:55Z"), datetime.date(2026, 11, 22))
        self.assertEqual(cite.day("2026-03-03"), datetime.date(2026, 3, 3))
        for bad in (None, "", "22 November 2026", "2026-02-30", "2026-13-01", "2026-11", 2026):
            self.assertIsNone(cite.day(bad), repr(bad))

    def test_http_day_reads_an_http_date_and_nothing_else(self):
        self.assertEqual(cite.http_day("Wed, 31 Dec 2025 11:33:28 GMT"), datetime.date(2025, 12, 31))
        self.assertEqual(cite.http_day("Mon, 05 Oct 2026 12:47:14 GMT"), datetime.date(2026, 10, 5))
        self.assertEqual(cite.http_day("Wed, 31 Dec 2025 23:30:00 -0500"), datetime.date(2026, 1, 1), "the day in UTC")
        for bad in (None, "", "   ", "yesterday", "2025-12-31", "Wed, 99 Dec 2025 11:33:28 GMT", "Wed, 31 Foo 2025 11:33:28 GMT", 20251231, b"Wed, 31 Dec 2025 11:33:28 GMT"):
            self.assertIsNone(cite.http_day(bad), repr(bad))

    def test_the_line_the_fetcher_prints_is_read_back_and_nothing_else(self):
        line = cite.RECORD_MARK + ' {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}'
        self.assertEqual(cite.parse_record("rows\n" + line + "\n"), {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"})
        self.assertEqual(cite.parse_record(cite.RECORD_MARK + " {}"), {})
        for bad in (None, "", "no mark here", cite.RECORD_MARK + " not json", cite.RECORD_MARK + " [1]", cite.RECORD_MARK + ' {"faostat": 2025}',
                    cite.RECORD_MARK + ' {"faostat": "2025-12-31T01:00:00Z"}', cite.RECORD_MARK + ' {"other": "2025-12-31"}'):
            self.assertEqual(cite.parse_record(bad), {}, repr(bad))


class Writer(unittest.TestCase):
    """C5: update_sources() of the registry's writer, on a copy of the data folder and of the file of editions."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "commodities"))
        import build_commodities as B

        cls.B = B

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        os.makedirs(os.path.join(self.tmp, "_status"))
        self.cache = os.path.join(self.tmp, "cache")
        os.makedirs(self.cache)
        for name, value in (("DATA", self.tmp), ("CACHE", self.cache)):
            self.addCleanup(setattr, self.B, name, getattr(self.B, name))
            setattr(self.B, name, value)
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

    def write_editions(self, doc):
        with open(os.path.join(self.cache, "source_editions.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f)

    def read(self):
        return {s["id"]: s for s in load(os.path.join(self.tmp, "sources.json"))}

    def test_c5_the_citation_is_built_from_the_recorded_facts_and_a_second_call_changes_nothing(self):
        self.write_status(updates())
        self.write_editions(editions())
        self.B.update_sources()
        reg = self.read()
        # the EIA's page date is the registry's own; the international data file has none (the day it was read is not a date the EIA gives)
        self.assertEqual(reg["eia-chokepoints"]["cite"], "Source: U.S. Energy Information Administration (Mar 2026)")
        self.assertNotIn("cite", reg["eia-intl"])
        # the FAO's and CEPII's: from the editions read, for the files and the version the status records
        self.assertEqual(reg["faostat"]["cite"], "FAO. 2026. FAOSTAT: Crops and livestock products. Accessed on 05 March 2027. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0.")
        self.assertEqual(reg["faostat-rfb"]["cite"], "FAO. 2027. FAOSTAT: Fertilizers by Product. Accessed on 05 March 2027. https://www.fao.org/faostat/en/data/RFB Licence: CC-BY-4.0.")
        self.assertEqual(reg["baci"]["cite"], "CEPII, BACI, version 202701, last update 29 January 2027 (Etalab Open Licence 2.0)")
        # an entry that has its citation no longer says it is not yet printed
        for sid in ("faostat", "faostat-rfb", "baci"):
            self.assertNotIn("is not yet printed", reg[sid]["licence"], sid)
        self.assertIn("must follow a format", reg["faostat"]["licence"])
        before = raw(os.path.join(self.tmp, "sources.json"))
        self.B.update_sources()
        self.assertEqual(raw(os.path.join(self.tmp, "sources.json")), before, "a second call changes nothing")

    def test_c5_a_fact_that_goes_takes_its_citation_with_it_and_the_licence_text_says_why(self):
        self.write_status(updates())
        self.write_editions(editions())
        self.B.update_sources()
        # a new BACI version is recorded: the date read describes the version before
        self.write_status(updates(baci={"last_success": "2028-01-20T00:00:00Z", "state": {"version": "V202801"}}))
        self.B.update_sources()
        reg = self.read()
        self.assertNotIn("cite", reg["baci"])
        self.assertTrue(reg["baci"]["licence"].endswith(cite.NOT_PRINTED["baci"]))
        self.assertIn("cite", reg["faostat"], "the FAO's files are those of the same download")
        # a newer download of the FAO's files than the day the header was read, with no header recorded: no citation
        self.write_status(updates(faostat_wna={"last_success": "2027-09-01T00:00:00Z", "state": {"fao_updated": {}}}))
        self.B.update_sources()
        reg = self.read()
        for sid in ("faostat", "faostat-rfb"):
            self.assertNotIn("cite", reg[sid], sid)
            self.assertTrue(reg[sid]["licence"].endswith(cite.NOT_PRINTED[sid]), sid)
        # ... and with the header the fetcher recorded, the citation is back, with the newer year and day
        self.write_status(updates(faostat_wna={"last_success": "2027-09-01T00:00:00Z", "state": {"fao_updated": {"faostat": "2027-08-30", "faostat-rfb": "2027-02-02"}}}))
        self.B.update_sources()
        reg = self.read()
        self.assertEqual(reg["faostat"]["cite"], "FAO. 2027. FAOSTAT: Crops and livestock products. Accessed on 01 September 2027. https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0.")
        self.assertIn("Accessed on 01 September 2027", reg["faostat-rfb"]["cite"])
        # the file of editions or the status file is lost: the citations go
        self.write_editions({})
        self.write_status({})
        self.B.update_sources()
        reg = self.read()
        for sid in ("faostat", "faostat-rfb", "baci"):
            self.assertNotIn("cite", reg[sid], sid)
            self.assertIn("is not yet printed on the pages", reg[sid]["licence"], sid)
        self.assertIn("cite", reg["eia-chokepoints"], "the page's own date is the registry's")

    def test_c5_no_status_file_and_no_file_of_editions_is_no_failure(self):
        # the folder exists and holds no updates.json, the cache holds no source_editions.json
        self.B.update_sources()
        reg = self.read()
        self.assertNotIn("cite", reg["eia-intl"])
        self.assertIn("cite", reg["eia-chokepoints"])
        self.assertNotIn("cite", reg["baci"])
        # a file of editions that is not JSON, or not an object
        for text in ("{", "[1]", ""):
            with open(os.path.join(self.cache, "source_editions.json"), "w", encoding="utf-8") as f:
                f.write(text)
            self.B.update_sources()
            self.assertNotIn("cite", self.read()["faostat"])


class RealRegistry(unittest.TestCase):
    """C6, C8"""

    def setUp(self):
        self.reg = load(REGISTRY)
        self.updates = load(UPDATES)["sources"]
        self.editions = cite.load_editions(EDITIONS)
        self.metcoal_day = cite.day(load(os.path.join(ROOT, "pipeline", "cache", "metcoal_meta.json"))["eia-coal"]["file_date"])
        self.facts = cite.recorded(self.updates, {"eia-coal": self.metcoal_day}, self.editions)

    def test_c6_every_cite_is_one_the_builder_makes_from_what_the_repository_records(self):
        seen = 0
        for s in self.reg:
            if "cite" not in s:
                self.assertIsNone(cite.build(s, self.facts), f"{s['id']}: the facts give a citation the registry does not hold")
                continue
            seen += 1
            self.assertIsInstance(s["cite"], str)
            self.assertTrue(s["cite"].strip(), s["id"])
            self.assertTrue(s["id"] in cite.EIA_IDS or s["id"] in cite.FAO_IDS or s["id"] == cite.BACI_ID, f"{s['id']}: a citation the builder does not know")
            self.assertNotEqual(s["id"], "eia-intl", "no date of the EIA's is recorded for the international data file")
            if s["id"] in cite.FAO_IDS:
                f = fao_pattern().match(s["cite"])
                self.assertIsNotNone(f, s["cite"])
                self.assertEqual(f["url"], s["url"])
                # the day accessed moves with the status file (the registry is written when the job's files are rebuilt): never later than it
                self.assertLessEqual(datetime.datetime.strptime(f["day"], "%d %B %Y").date(), self.facts["faostat-wna"]["day"], "the day accessed is later than the status file")
                self.assertEqual(int(f["year"]), cite.fao_updated(s, self.facts).year)
            else:
                # the EIA's page date, the EIA's file date, CEPII's date and version: what the builder makes from them, word for word
                self.assertEqual(s["cite"], cite.build(s, self.facts), s["id"])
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

    def test_c8_the_file_of_editions_says_where_each_fact_comes_from_and_agrees_with_itself(self):
        self.assertEqual(sorted(self.editions), ["baci", "faostat", "faostat-rfb"])
        by_id = {s["id"]: s for s in self.reg}
        for sid, e in self.editions.items():
            self.assertIsNotNone(cite._edition(e), sid)
            self.assertTrue(e["how"].strip() and e["edition"].strip(), sid)
            self.assertLessEqual(cite.day(e["updated"]), cite.day(e["read"]), f"{sid}: the date of last update is after the day it was read")
            self.assertRegex(e["updated"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertRegex(e["read"], r"^\d{4}-\d{2}-\d{2}$")
        for sid in cite.FAO_IDS:
            e = self.editions[sid]
            # the header's own text is kept, and says the date: the same day
            self.assertTrue(e["header"].startswith("Last-Modified: "), sid)
            self.assertEqual(cite.http_day(e["header"][len("Last-Modified: "):]).isoformat(), e["updated"], sid)
            # the file it describes is the one the registry says the atlas downloads
            self.assertIn(e["edition"], by_id[sid]["access"], sid)
        b = self.editions["baci"]
        d = cite.day(b["updated"])
        # the words of CEPII's page, kept as they were read, give the same date and version
        self.assertIn(f"Last update: {cite.MONTHS[d.month - 1]} {d.day}, {d.year}", b["text"])
        self.assertIn(f"This is the {b['edition'][1:]} version.", b["text"])


if __name__ == "__main__":
    unittest.main()
