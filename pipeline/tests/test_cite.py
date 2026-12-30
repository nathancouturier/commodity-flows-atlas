"""Tests of the citation a publisher's terms ask for (pipeline/common/cite.py) and of its place in the registry (data/sources.json, field `cite`).

C1  the FAO's citation follows the format of its Statistical Database Terms of Use, section 3 "Attribution": the fixed words are the test's own table (quoted from the saved page), the variable parts are the recorded facts
C2  no date is typed: the day accessed and the year of last update are the ones the facts give, and another fact gives another citation
C3  a fact the format needs that is recorded for the edition held gives no citation (the FAO's date of last update after a newer download, CEPII's date for another version, an EIA date that no file holds)
C4  the EIA's acknowledgment: "Source: U.S. Energy Information Administration (Oct 2008)", with the month of a date the EIA itself gives (its page's, its file's) and never the day the atlas read a file
C5  the registry's writer: `update_sources()` reads the status file and the file of editions, writes `cite`, takes it back when the fact goes, says in the licence text that the citation is not yet printed when its terms ask for one and it has none, and a second call changes nothing
C6  the real registry, in every state the jobs can leave it (the status file may be ahead of it): every `cite` is a text of the form of its kind for an entry the builder knows, the FAO's day accessed is not later than the status file's, and the whole text is the builder's wherever its facts are those the citation was written from
C7  CEPII's citation: the producer, the dataset, the version, the date of last update and the licence, only for the version the date describes
C8  the file of editions (pipeline/cache/source_editions.json): every fact has its edition, its date, the day it was read and how, and the dates agree with the header text kept beside them
C9  the writer on today's state: from copies of the committed status file, file of editions, uranium cache, coal meta file and registry, `update_sources()` gives every `cite` the builder's text, and an entry that asks for one and has none says so
C10 the World Nuclear Association's citation: the form and the example of its Data Hub, from what a reading of the chart recorded; none for a reading of a table, and none when a part is missing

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
from common import cite, status  # noqa: E402

REGISTRY = os.path.join(ROOT, "data", "sources.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def raw(path):
    with open(path, "rb") as f:
        return f.read()

UPDATES = os.path.join(ROOT, "data", "_status", "updates.json")

# The format of the FAO's citation, as its Statistical Database Terms of Use give it, section 3 "Attribution" (the page saved on 1 December 2026 as
# terms.html, a copy that is not in the repository): "The citation must follow the following format:"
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
URANIUM = os.path.join(ROOT, "pipeline", "cache", "wna_uranium.json")

# The citation of a chart of the World Nuclear Association, from its page "About the Data Hub", section "How to cite" (read on 29 December 2026): "The form is:" ... "For example:" ...
WNA_FORMAT = "World Nuclear Association ([year]). [Chart title]. Nuclear Energy Data Hub. Data: [data sources]. [Chart address] (accessed [date])."
WNA_EXAMPLE = ("World Nuclear Association (2026). World nuclear electricity generation. Nuclear Energy Data Hub. Data: World Nuclear Association and IAEA PRIS. "
               "https://world-nuclear.org/information-library/charts/world-nuclear-generation (accessed 22 December 2026).")


def wna_pattern():
    """The form as a pattern: its fixed words are escaped as they are, each bracket is a group that holds the kind of fact it names."""
    p = re.escape(WNA_FORMAT)
    for words, group in (("[year]", r"(?P<year>\d{4})"), ("[Chart title]", r"(?P<title>.+)"), ("[data sources]", r"(?P<data>.+)"), ("[Chart address]", r"(?P<url>https://\S+)"),
                         ("[date]", r"(?P<day>\d{1,2} (?:%s) \d{4})" % "|".join(cite.MONTHS))):
        p = p.replace(re.escape(words), group)
    return re.compile("^" + p + "$")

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
        "faostat": {"last_success": "2027-03-05T12:04:55Z", "state": {}},
        "baci": {"last_success": "2027-03-05T12:04:40Z", "state": {"version": "V202701"}},
        "eia-intl": {"last_success": "2027-03-09T12:19:58Z", "state": {"sha256": "x"}},
    }
    for k, v in over.items():
        base[k.replace("_", "-")] = v
    return base


def facts_of(fao_state=None, eds=None, **upd):
    """The facts of a made status file (with the FAO job's `state.fao_updated` when given) and of made editions (the file's, unless `eds` is given)."""
    if fao_state is not None:
        upd.setdefault("faostat", {"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": fao_state}})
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
            facts = cite.recorded(updates(faostat={"last_success": f"{accessed}T01:02:03Z", "state": {"fao_updated": {"faostat": updated}}}))
            m = fao_pattern().match(cite.build(FAO_ENTRY, facts))
            d = datetime.date.fromisoformat(accessed)
            self.assertEqual((m["year"], m["day"]), (updated[:4], f"{d.day:02d} {cite.MONTHS[d.month - 1]} {d.year}"))
            seen.add((m["year"], m["day"]))
        self.assertEqual(len(seen), 3, "three facts, three different citations")
        # the year is the one of the header's date, whatever the day accessed
        facts = cite.recorded(updates(faostat={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": {"faostat": "2025-12-31"}}}))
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
                got = cite.build(FAO_ENTRY, cite.recorded(updates(faostat={"last_success": "2027-03-05T12:04:55Z", "state": {"fao_updated": fetched}}), None, {}))
                self.assertIsNone(got, repr(fetched))
        # no day accessed either
        self.assertIsNone(cite.build(FAO_ENTRY, cite.recorded({"faostat": {"last_success": None, "state": {"fao_updated": {"faostat": "2026-12-30"}}}}, None, editions())))
        self.assertIsNone(cite.build(FAO_ENTRY, cite.recorded({}, None, editions())))
        self.assertIsNone(cite.build({"id": "faostat", "name": "Something else", "url": "https://x", **FAO_ACCESS["faostat"]}, facts_of(self.FETCHED)))

    def test_c3_the_header_read_on_the_files_counts_for_the_edition_it_describes(self):
        # editions(): faostat updated 2026-12-30, read 2027-03-06; the download of 2027-03-05 is on or after the date and not after the reading
        facts = facts_of()
        self.assertTrue(cite.build(FAO_ENTRY, facts).startswith("FAO. 2026. "))
        self.assertTrue(cite.build(FAO_RFB, facts).startswith("FAO. 2027. "))
        # a download before the date the file was modified is not that file
        for downloaded in ("2026-12-29T23:59:59Z",):
            f = cite.recorded(updates(faostat={"last_success": downloaded, "state": {}}), None, editions())
            self.assertIsNone(cite.build(FAO_ENTRY, f), downloaded)
        # a download on the day of the header is that file
        f = cite.recorded(updates(faostat={"last_success": "2026-12-30T00:00:00Z", "state": {}}), None, editions())
        self.assertIn("Accessed on 30 December 2026", cite.build(FAO_ENTRY, f))
        # a download later than the day the header was read may be a newer edition: no citation from the header read, until the fetcher records its own
        for downloaded in ("2027-03-07T00:00:00Z", "2028-01-01T00:00:00Z"):
            f = cite.recorded(updates(faostat={"last_success": downloaded, "state": {}}), None, editions())
            self.assertIsNone(cite.build(FAO_ENTRY, f), downloaded)
            self.assertIsNone(cite.build(FAO_RFB, f), downloaded)
        f = cite.recorded(updates(faostat={"last_success": "2027-03-06T23:00:00Z", "state": {}}), None, editions())
        self.assertIsNotNone(cite.build(FAO_ENTRY, f), "the day the header was read is still that edition")
        # a newer download whose header the fetcher recorded has its own citation, with the newer year
        f = cite.recorded(updates(faostat={"last_success": "2028-01-05T00:00:00Z", "state": {"fao_updated": {"faostat": "2028-01-03"}}}), None, editions())
        self.assertTrue(cite.build(FAO_ENTRY, f).startswith("FAO. 2028. "))
        self.assertIn("Accessed on 05 January 2028", cite.build(FAO_ENTRY, f))
        self.assertIsNone(cite.build(FAO_RFB, f), "the other file's header was not recorded and its edition read is older than the download")
        # a newer download whose answer had no header recorded none (the fetcher replaces the earlier ones): no citation
        f = cite.recorded(updates(faostat={"last_success": "2028-01-05T00:00:00Z", "state": {"fao_updated": {}}}), None, editions())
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

    def test_c10_the_uranium_chart_is_cited_in_the_form_of_its_publisher(self):
        entry = {"id": "wna"}
        example = {"read": "2026-12-22", "chart": {"title": "World nuclear electricity generation", "data": "World Nuclear Association and IAEA PRIS", "date": "2026-12-01",
                                                   "url": "https://world-nuclear.org/information-library/charts/world-nuclear-generation"}}
        self.assertEqual(cite.build(entry, cite.recorded({}, wna=example)), WNA_EXAMPLE, "the publisher's own example, word for word")
        self.assertRegex(WNA_EXAMPLE, wna_pattern())
        # the year is that of the data, and the day is that of the reading, whatever the other is
        later = {"read": "2028-02-03", "chart": {**example["chart"], "date": "2027-11-30"}}
        m = wna_pattern().match(cite.build(entry, cite.recorded({}, wna=later)))
        self.assertEqual((m["year"], m["day"]), ("2027", "3 February 2028"))
        # "Where World Nuclear Association is the only source, the citation has no “Data” part."
        alone = cite.build(entry, cite.recorded({}, wna={**example, "chart": {**example["chart"], "data": "World Nuclear Association"}}))
        self.assertEqual(alone, WNA_EXAMPLE.replace("Data: World Nuclear Association and IAEA PRIS. ", ""))
        # a table that was read on the page has no chart to cite, and a part that is missing is not made up
        self.assertIsNone(cite.build(entry, cite.recorded({}, wna={"read": "2026-12-22", "updated": "8 December 2026", "years": [2024], "rows": {}})))
        for gone in example["chart"]:
            self.assertIsNone(cite.build(entry, cite.recorded({}, wna={**example, "chart": {k: v for k, v in example["chart"].items() if k != gone}})), gone)
        self.assertIsNone(cite.build(entry, cite.recorded({}, wna={"chart": example["chart"]})), "no day of the reading")
        self.assertIsNone(cite.build(entry, cite.recorded({})), "no cache")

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

    def write_uranium(self, doc):
        with open(os.path.join(self.cache, "wna_uranium.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f)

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
        self.write_status(updates(faostat={"last_success": "2027-09-01T00:00:00Z", "state": {"fao_updated": {}}}))
        self.B.update_sources()
        reg = self.read()
        for sid in ("faostat", "faostat-rfb"):
            self.assertNotIn("cite", reg[sid], sid)
            self.assertTrue(reg[sid]["licence"].endswith(cite.NOT_PRINTED[sid]), sid)
        # ... and with the header the fetcher recorded, the citation is back, with the newer year and day
        self.write_status(updates(faostat={"last_success": "2027-09-01T00:00:00Z", "state": {"fao_updated": {"faostat": "2027-08-30", "faostat-rfb": "2027-02-02"}}}))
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

    def test_c5_the_uranium_chart_has_its_citation_while_its_cache_comes_from_the_chart(self):
        self.write_status(updates())
        self.B.update_sources()
        self.assertNotIn("cite", self.read()["wna"], "no cache, no citation")
        chart = {"title": "A chart", "url": "https://example.org/chart", "data": "The Association and the Agency", "date": "2027-02-01"}
        self.write_uranium({"read": "2027-03-04", "chart": chart})
        self.B.update_sources()
        self.assertEqual(self.read()["wna"]["cite"], "World Nuclear Association (2027). A chart. Nuclear Energy Data Hub. Data: The Association and the Agency. "
                                                     "https://example.org/chart (accessed 4 March 2027).")
        self.write_uranium({"read": "2027-06-04"})
        self.B.update_sources()
        self.assertNotIn("cite", self.read()["wna"], "the figures come from a table again")

    def test_c5_the_record_that_the_two_sources_shared_still_gives_the_day_the_files_were_downloaded(self):
        """Until the first run of the job after the record was divided, the committed status file holds its former name."""
        both = updates()
        both["faostat-wna"] = both.pop("faostat")
        self.write_status(both)
        self.write_editions(editions())
        self.B.update_sources()
        reg = self.read()
        for sid in cite.FAO_IDS:
            self.assertIn("Accessed on 05 March 2027", reg[sid]["cite"], sid)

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


class WriterOnCommittedState(unittest.TestCase):
    """C9: the registry's writer on today's state: copies of the committed status file, file of editions, files of the coal meta and registry, in a temporary folder."""

    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "commodities"))
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        import build_commodities as B
        import metcoal

        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.cache = os.path.join(self.tmp, "cache")
        os.makedirs(os.path.join(self.tmp, "_status"))
        os.makedirs(self.cache)
        shutil.copy(UPDATES, os.path.join(self.tmp, "_status", "updates.json"))
        shutil.copy(REGISTRY, os.path.join(self.tmp, "sources.json"))
        for name in ("source_editions.json", "wna_uranium.json", "metcoal_meta.json", "metcoal_pairs.csv", "metcoal_ports.csv"):
            shutil.copy(os.path.join(ROOT, "pipeline", "cache", name), os.path.join(self.cache, name))
        for mod, name, value in ((B, "DATA", self.tmp), (B, "CACHE", self.cache), (metcoal, "CACHE", self.cache), (metcoal, "_DOC", {})):
            self.addCleanup(setattr, mod, name, getattr(mod, name))
            setattr(mod, name, value)
        self.B = B

    def written(self):
        return load(os.path.join(self.tmp, "sources.json"))

    def check(self, reg):
        facts = cite.recorded(status.carried_over(load(os.path.join(self.tmp, "_status", "updates.json"))["sources"]),
                              {"eia-coal": cite.day(load(os.path.join(self.cache, "metcoal_meta.json"))["eia-coal"]["file_date"])}, cite.load_editions(os.path.join(self.cache, "source_editions.json")),
                              load(os.path.join(self.cache, "wna_uranium.json")))
        for s in reg:
            self.assertEqual(s.get("cite"), cite.build(s, facts), s["id"])
            if s["id"] in cite.NOT_PRINTED and "cite" not in s:
                self.assertTrue(s["licence"].endswith(cite.NOT_PRINTED[s["id"]]), s["id"])
        return facts

    def test_c9_the_writer_gives_every_entry_the_citation_the_builder_makes_and_says_so_where_it_has_none(self):
        # from the registry as committed, and from a registry that holds no citation (the state before the writer ran)
        self.B.update_sources()
        facts = self.check(self.written())
        self.assertIn("cite", {s["id"]: s for s in self.written()}["eia-chokepoints"])
        reg = self.written()
        for s in reg:
            s.pop("cite", None)
        with open(os.path.join(self.tmp, "sources.json"), "w", encoding="utf-8") as f:
            json.dump(reg, f, indent=1, ensure_ascii=False)
        self.B.update_sources()
        self.check(self.written())
        self.assertTrue(facts, "the facts were read from the copies")


class RealRegistry(unittest.TestCase):
    """C6, C8"""

    def setUp(self):
        self.reg = load(REGISTRY)
        self.updates = status.carried_over(load(UPDATES)["sources"])
        self.editions = cite.load_editions(EDITIONS)
        self.metcoal_day = cite.day(load(os.path.join(ROOT, "pipeline", "cache", "metcoal_meta.json"))["eia-coal"]["file_date"])
        self.facts = cite.recorded(self.updates, {"eia-coal": self.metcoal_day}, self.editions, load(URANIUM))

    def test_c6_every_cite_is_one_the_builder_makes_from_what_the_repository_records(self):
        # The status file moves with the jobs and the registry only when the writer runs and its job succeeds, so the registry may be behind it (a new FAO download or a new BACI version whose
        # builders failed and were restored; a header that could not be read after a later download). This test asserts what holds in every such state: the form of each citation and the
        # entries the builder knows; the whole text, word for word, only where the builder's text rests on the facts the registry's citation was written from.
        known = set(cite.FAO_IDS) | set(cite.EIA_IDS) | {cite.BACI_ID, cite.WNA_ID}
        fao_job = self.facts.get(cite.FAO_JOB) or {}
        seen = 0
        for s in self.reg:
            built = cite.build(s, self.facts)
            if "cite" not in s:
                # the registry may be behind the facts for the FAO's, CEPII's and the WNA's entries (the facts give a citation the writer has not yet written); no other entry has a citation,
                # and no job rewrites the facts of the EIA's two entries (a date typed in the registry, the meta file of coal): an EIA entry that lost its citation is a damaged registry
                if s["id"] not in known:
                    self.assertIsNone(built, f"{s['id']}: the facts give a citation to an entry the builder does not know")
                elif s["id"] in cite.EIA_IDS:
                    self.assertIsNone(built, f"{s['id']}: the facts give a citation that the registry does not hold")
                continue
            seen += 1
            self.assertIsInstance(s["cite"], str)
            self.assertTrue(s["cite"].strip(), s["id"])
            self.assertIn(s["id"], known, f"{s['id']}: a citation of an entry the builder does not know")
            if s["id"] in cite.FAO_IDS:
                f = fao_pattern().match(s["cite"])
                self.assertIsNotNone(f, s["cite"])
                self.assertEqual(f["url"], s["url"])
                m = re.match(r"^(FAOSTAT) (.+?) \([A-Z]+\)$", s["name"])
                self.assertIsNotNone(m, s["name"])
                self.assertEqual(f["names"], f"{m[1]}: {m[2]}", "the entry's own name")
                day = datetime.datetime.strptime(f["day"], "%d %B %Y").date()
                # the day accessed moves with the status file (the registry is written when the job's files are rebuilt): never later than it
                if fao_job.get("day"):
                    self.assertLessEqual(day, fao_job["day"], "the day accessed is later than the status file")
                # the builder's text from the same day accessed and the same year of last update is the same text, word for word
                b = fao_pattern().match(built) if built else None
                if b and b["day"] == f["day"] and b["year"] == f["year"]:
                    self.assertEqual(s["cite"], built, s["id"])
            elif s["id"] == cite.BACI_ID:
                lic = re.match(r"Etalab Open Licen[cs]e \d(?:\.\d)?", s.get("licence", ""))
                self.assertIsNotNone(lic, "the licence's short name")
                form = r"^CEPII, BACI, version (\d{6}), last update \d{1,2} (?:%s) \d{4} \(%s\)$" % ("|".join(cite.MONTHS), re.escape(lic[0]))
                c = re.match(form, s["cite"])
                self.assertIsNotNone(c, s["cite"])
                # the builder gives a text only while the version the status records is the edition of the file of editions: for the version the registry's citation names, it is that text
                b = re.match(form, built) if built else None
                if b and b[1] == c[1]:
                    self.assertEqual(s["cite"], built, "the date of last update is not the one the file of editions gives for this version")
            elif s["id"] == cite.WNA_ID:
                w = wna_pattern().match(s["cite"])
                self.assertIsNotNone(w, s["cite"])
                # the text of the same reading is the same text, word for word (the registry may be a reading behind its cache)
                b = wna_pattern().match(built) if built else None
                if b and b["day"] == w["day"]:
                    self.assertEqual(s["cite"], built, "the citation is not that of the reading in the cache")
            else:
                # the EIA's page date and file date are records no job rewrites: what the builder makes from them, word for word
                self.assertRegex(s["cite"], r"^Source: U\.S\. Energy Information Administration \((?:%s) \d{4}\)$" % "|".join(m[:3] for m in cite.MONTHS))
                self.assertEqual(s["cite"], built, s["id"])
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

    def test_c6_an_entry_that_quotes_the_eias_request_and_has_no_citation_says_so_unless_its_own_text_gives_a_date_of_the_eia(self):
        # the entries whose own name or text (or the note printed with their figures) gives a date of the EIA's: the sentence "no date that the EIA gives for it is recorded" would be false
        dated = {"eia-cab-russia": "last updated 24 July 2025", "eia-dpr": "report released on 13 May 2024", "eia-exports-destination": "release of 30 October 2026", "sca-rules": "17 September 2014",
                 "eia-steo-security": "released 16 November 2026", "eia-todayinenergy": "the printed note of its asset: Today in Energy, 5 December 2024"}
        asked = [s for s in self.reg if "acknowledgment, which includes the publication date" in s["licence"] and "cite" not in s]
        self.assertGreater(len(asked), 5)
        for s in asked:
            if s["id"] in dated:
                self.assertNotIn(s["id"], cite.NOT_PRINTED, f"{s['id']} gives {dated[s['id']]}")
                self.assertNotIn(cite.EIA_REQUEST, s["licence"], s["id"])
            else:
                self.assertIn(s["id"], cite.NOT_PRINTED, f"{s['id']}: quotes the EIA's request, has no citation and no date of the EIA's: its licence text must say that the acknowledgment is not printed")
                self.assertTrue(s["licence"].endswith(cite.EIA_REQUEST), s["id"])
        self.assertIn("eia-intl", [s["id"] for s in asked], "the international data file, printed on the static pages as publisher and licence")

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
