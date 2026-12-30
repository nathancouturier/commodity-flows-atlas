"""Tests of the fetcher of the FAOSTAT downloads and of the uranium page (pipeline/commodities/fetch_external.py) and of what it records for the citation the FAO's terms
ask for.

F1  the shared downloader gives the headers of the answer a file came from (`headers_out`), and only when the download completed
F2  the fetcher prints the day of the Last-Modified header of each FAO file it downloaded, as ISO days; a header that is missing or cannot be read records nothing and fails nothing
F3  the job that ran the fetcher records them as `state.fao_updated` of the "faostat" status entry, replacing the earlier download's, so that a citation is never built from a file no longer held
F4  what the fetcher records is what common/cite.py reads: with it, the registry entries get the FAO's citation
F5  the job reports a change when the files moved, or the date of the files alone
F6  the uranium page: a page with no table says so in place of an IndexError, the table is read while there is one, and the data of the chart when there is a chart
F7  each source by itself: the FAOSTAT files are read, and recorded, when the uranium page fails, and the other way round
F8  the table that the builder makes of a reading of the uranium page: the source, the year, the date of the page and the day it was read stand with the figures
F9  every file that the monthly job downloads is a source that the calendar of the About window gives to that job, never one read by hand
F10 a run of the job that finds a newer FAO file adds one line to the digest of what changed and to its feed, and a run that finds the same files adds none

No network: the download is a stub that writes a made zip and sets made headers, and the uranium page and its files are made texts. Every test is the same with and
without GITHUB_ACTIONS and CI set.
Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_fetch_external.py"
"""
import contextlib
import csv
import datetime
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("", "common", "annual", "commodities"):
    p = os.path.join(ROOT, "pipeline", sub) if sub else os.path.join(ROOT, "pipeline")
    if p not in sys.path:
        sys.path.insert(0, p)

from common import cite, fetch  # noqa: E402
import fetch_external as FE  # noqa: E402

CROPS_ZIP = "Production_Crops_Livestock_E_All_Data_(Normalized).zip"
FERT_ZIP = "Inputs_FertilizersProduct_E_All_Data_(Normalized).zip"


def made_zip(name, header, rows):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        text = io.StringIO()
        w = csv.writer(text)
        w.writerow(header)
        w.writerows(rows)
        z.writestr(name[:-4] + ".csv", text.getvalue())
        z.writestr("padding.txt", "x" * 2000)  # the downloader refuses files under 1000 bytes
    return buf.getvalue()


def crops_zip():
    head = ["Area Code (M49)", "Area", "Item Code", "Element", "Element Code", "Year", "Value", "Flag"]
    rows = [[f"'{m}", f"Area {m}", "15", "Production", "5510", "2020", "1000", "A"] for m in [*FE.EU_M49, *FE.EU_AGG]]
    rows += [["'288", "Ghana", "661", "Production", "5510", str(y), "800000", "A"] for y in range(2020, 2030)]
    return made_zip(CROPS_ZIP, head, rows)


def fert_zip():
    head = ["Area Code (M49)", "Area", "Item Code", "Element", "Year", "Value", "Flag"]
    rows = [["'288", "Ghana", item, "Production", str(y), "10", "A"] for item in FE.FERT_ITEMS for y in range(2015, 2025)]
    return made_zip(FERT_ZIP, head, rows)


def uranium_table(*rows, head=("Country", "2019", "2020")):
    """The uranium page as it was while its figures stood in a table."""
    line = lambda cells: "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"  # noqa: E731
    return f"<html><p>Updated Tuesday, 4 February 2020</p><table>{line(head)}{''.join(line(r) for r in rows)}</table><table>{line(['Another'])}</table></html>"


WNA = uranium_table(("Kazakhstan", "20,000", "19,000"), ("Canada", "7,000", ""), ("China (est.)", "1,885", "1,885"), ("World total tU", "28,900", "20,900"),
                    ("World total tU3O8", "34,000", "24,600"), ("% of world demand", "80%", "74%"))
# the page since its figures are drawn by a chart, and the page without the chart either
CHART_PAGE = '<html><p>Updated Tuesday, 8 December 2026</p><div data-wna-chart="uranium-production-by-country"></div><div data-wna-chart="uranium-production-by-mine"></div></html>'
NO_TABLE = "<html><p>Updated Tuesday, 8 December 2026</p><p>Kazakhstan produced the largest share of uranium from mines.</p></html>"
NO_TABLE_SAID = 'the uranium page has no table and no chart "uranium-production-by-country": the production by country cannot be read'


def chart_files(**changed):
    """The three files that the page loads to draw its chart, {path: content}, with made figures: 2014 is before the first year kept, Niger has no figure of the last
    year, China's of that year is an estimate. ``changed`` replaces a part of the file of the data."""
    entity = lambda key, name, kind="country": {"key": key, "name": name, "code": key.upper(), "kind": kind}  # noqa: E731
    data = {
        "shortUnit": "tU", "timeType": "year", "dataAsOf": "2026-12-07",
        "entities": [entity("kazakhstan", "Kazakhstan"), entity("china", "China"), entity("niger", "Niger"), entity("france", "France"), entity("germany", "Germany"),
                     entity("other-countries", "Other countries", "custom"), entity("ussr", "USSR (to 1991)", "custom"), entity("world", "World", "world")],
        "values": {"kazakhstan": [[2014, 1], [2015, 800], [2016, 900], [2017, 1000]], "china": [[2016, 90], [2017, 100]], "niger": [[2015, 40], [2016, 10]],
                   "france": [[2014, 3], [2015, 2], [2016, 0], [2017, 0]], "germany": [[2014, 5]], "other-countries": [[2015, 2], [2016, 0], [2017, 0]], "ussr": [[1990, 9]],
                   "world": [[2014, 9], [2015, 842], [2016, 1000], [2017, 1100]]},
        "estimates": {"china": [2017], "other-countries": [2017]}, **changed}
    chart = {"title": "Uranium production, by country", "source": "The Association and the Agency", "indicators": [77],
             "aboutNotes": "The Association's estimates. From 2016 the figures are those reported. 2017 is the published output. Until 1991 the USSR is one.\n\nBook of 2017 (2017)"}
    return {"charts/uranium-production-by-country.json": chart, "data/live.json": {"build": "abc123"}, "data/abc123/indicators/77.json": data}


class Sandbox(unittest.TestCase):
    """The fetcher writes its caches into a temporary folder and downloads nothing."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.addCleanup(setattr, FE, "CACHE", FE.CACHE)
        FE.CACHE = self.tmp
        self.asked = []

    def stub(self, headers):
        """A `fetch.download` that writes the zip of the file asked for and gives the headers (a dict per file name) a test sets."""
        def download(url, dest, *, headers_out=None, **kw):
            self.asked.append(url)
            name = url.rsplit("/", 1)[1]
            with open(dest, "wb") as f:
                f.write(crops_zip() if name == CROPS_ZIP else fert_zip())
            if headers_out is not None:
                headers_out.clear()
                headers_out.update(headers.get(name, {}))
            return 1

        return mock.patch.object(FE.fetch, "download", download)

    def run_fetcher(self, headers, *argv, page=WNA, files=None):
        """``page``: the text of the uranium page, or the error of its host; ``files``: those of its chart."""
        def text(url, **kw):
            self.asked.append(url)
            if isinstance(page, Exception):
                raise page
            return page

        def answer(url, **kw):
            self.asked.append(url)
            return files[url.removeprefix(FE.WNA_HUB + "/")]

        out = io.StringIO()
        with self.stub(headers), mock.patch.object(FE.fetch, "get_text", text), mock.patch.object(FE.fetch, "get_json", answer), \
                mock.patch.object(sys, "argv", ["fetch_external.py", *argv]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            FE.main()
        return out.getvalue()

    def held(self, name):
        with open(os.path.join(self.tmp, name), encoding="utf-8") as f:
            return f.read()


class Downloader(unittest.TestCase):
    """F1"""

    class Answer:
        status_code = 200

        def __init__(self, body, headers):
            self.body, self.headers = body, headers

        def iter_content(self, n):
            yield self.body

        def close(self):
            pass

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_f1_the_headers_of_the_answer_are_given_once_the_file_is_complete(self):
        answer = self.Answer(b"PK\x03\x04" + b"x" * 2000, {"Last-Modified": "Wed, 31 Dec 2025 11:33:28 GMT", "Content-Type": "application/zip"})
        got = {"stale": "x"}
        with mock.patch.object(fetch, "request", lambda *a, **k: answer):
            fetch.download("https://example.invalid/a.zip", os.path.join(self.tmp, "a.zip"), kind="zip", min_bytes=1000, headers_out=got)
        self.assertEqual(got, {"Last-Modified": "Wed, 31 Dec 2025 11:33:28 GMT", "Content-Type": "application/zip"}, "the earlier content is replaced")

    def test_f1_a_download_that_fails_leaves_the_dict_alone_and_the_default_is_unchanged(self):
        answer = self.Answer(b"PK\x03\x04", {"Last-Modified": "Wed, 31 Dec 2025 11:33:28 GMT"})
        got = {}
        with mock.patch.object(fetch, "request", lambda *a, **k: answer):
            with self.assertRaises(fetch.FetchError):
                fetch.download("https://example.invalid/a.zip", os.path.join(self.tmp, "a.zip"), kind="zip", min_bytes=1000, headers_out=got, attempts=1)
            self.assertEqual(got, {})
            # no dict asked: the same call as before
            self.assertEqual(fetch.download("https://example.invalid/b.zip", os.path.join(self.tmp, "b.zip"), kind="zip", min_bytes=1), 4)


class Fetcher(Sandbox):
    """F2"""

    def recorded(self, out):
        lines = [l for l in out.splitlines() if l.startswith(cite.RECORD_MARK)]
        self.assertEqual(len(lines), 1, out)
        return cite.parse_record(out), json.loads(lines[0][len(cite.RECORD_MARK):])

    def test_f2_the_day_of_each_files_header_is_printed_in_iso_form(self):
        out = self.run_fetcher({CROPS_ZIP: {"Last-Modified": "Wed, 31 Dec 2025 11:33:28 GMT"}, FERT_ZIP: {"last-modified": "Mon, 05 Oct 2026 12:47:14 GMT"}})
        got, raw = self.recorded(out)
        self.assertEqual(raw, {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"})
        self.assertEqual(got, raw)
        self.assertEqual(self.asked, [FE.WNA_URL, FE.FAO_URL, FE.FERT_URL], "one request per file")
        # the caches are written as before
        for name in ("faostat_cocoa_production.csv", "faostat_eu_crops.csv", "faostat_fertilizer_production.csv", "wna_uranium.json"):
            self.assertTrue(os.path.getsize(os.path.join(self.tmp, name)) > 0, name)

    def test_f2_a_missing_header_records_nothing_and_fails_nothing(self):
        out = self.run_fetcher({CROPS_ZIP: {"Content-Type": "application/zip"}, FERT_ZIP: {"Last-Modified": "Mon, 05 Oct 2026 12:47:14 GMT"}})
        self.assertEqual(self.recorded(out)[1], {"faostat-rfb": "2026-10-05"})
        out = self.run_fetcher({})
        self.assertEqual(self.recorded(out)[1], {})

    def test_f2_a_header_that_cannot_be_read_records_nothing_and_fails_nothing(self):
        for bad in ("", "not a date", "Wed, 99 Dec 2025 11:33:28 GMT", "2025-12-31", "Wed, 31 Foo 2025 11:33:28 GMT", None):
            out = self.run_fetcher({CROPS_ZIP: {"Last-Modified": bad}, FERT_ZIP: {"Last-Modified": bad}})
            self.assertEqual(self.recorded(out)[1], {}, repr(bad))
            self.assertTrue(os.path.getsize(os.path.join(self.tmp, "faostat_eu_crops.csv")) > 0)

    def test_f2_only_the_files_downloaded_are_recorded(self):
        # the crops only: no other download, and the fertiliser file is not asked for nor recorded
        out = self.run_fetcher({CROPS_ZIP: {"Last-Modified": "Wed, 31 Dec 2025 11:33:28 GMT"}, FERT_ZIP: {"Last-Modified": "Mon, 05 Oct 2026 12:47:14 GMT"}}, "--only", "crops")
        self.assertEqual(self.recorded(out)[1], {"faostat": "2025-12-31"})
        self.assertEqual(len(self.asked), 1)
        # a file given by hand has no header
        csv_path = os.path.join(self.tmp, "crops.csv")
        with zipfile.ZipFile(io.BytesIO(crops_zip())) as z, open(csv_path, "wb") as f:
            f.write(z.read(CROPS_ZIP[:-4] + ".csv"))
        self.asked.clear()
        out = self.run_fetcher({}, "--only", "crops", "--fao-csv", csv_path)
        self.assertEqual(self.recorded(out)[1], {})
        self.assertEqual(self.asked, [])

    def test_f2_the_day_is_the_utc_day_of_the_header(self):
        self.assertEqual(FE.last_modified({"Last-Modified": "Wed, 31 Dec 2025 23:59:59 GMT"}), "2025-12-31")
        self.assertEqual(FE.last_modified({"LAST-MODIFIED": "Thu, 01 Jan 2026 00:00:00 GMT"}), "2026-01-01")
        self.assertIsNone(FE.last_modified(None))
        self.assertIsNone(FE.last_modified({}))


class UraniumPage(Sandbox):
    """F6"""

    def uranium(self, page, files=None):
        self.run_fetcher({}, "--only", "wna", page=page, files=files)
        return json.loads(self.held("wna_uranium.json"))

    def test_f6_a_page_with_no_table_says_so_in_place_of_an_index_error(self):
        with self.assertRaises(ValueError) as said:
            FE.parse_wna(NO_TABLE)
        self.assertEqual(str(said.exception), NO_TABLE_SAID)
        # and the script ends with that sentence, in one line that names the source: what the job records
        with self.assertRaises(SystemExit) as end:
            self.uranium(NO_TABLE)
        self.assertEqual(end.exception.code, f"wna: ValueError: {NO_TABLE_SAID}")
        self.assertEqual(os.listdir(self.tmp), [], "nothing is written")

    def test_f6_a_table_that_is_not_the_production_by_country_is_refused(self):
        for head in (("Mining method", "tU"), ("Mine", "Country", "2020"), ("Country", "Company")):
            with self.assertRaisesRegex(ValueError, "the first table of the uranium page is not the production by country: it opens with"):
                FE.parse_wna(uranium_table(("Kazakhstan", "1"), head=head))
        with self.assertRaisesRegex(ValueError, "it opens with \\[\\]"):
            FE.parse_wna("<table></table>")

    def test_f6_the_table_is_read_with_the_date_of_the_page_and_the_day_of_the_reading(self):
        before = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        got = self.uranium(WNA)
        self.assertEqual(self.asked, [FE.WNA_URL], "one page, one request")
        self.assertTrue(before <= got.pop("read") <= datetime.datetime.now(datetime.timezone.utc).date().isoformat())
        self.assertEqual(got, {
            "years": [2019, 2020], "updated": "4 February 2020",
            "rows": {"Kazakhstan": [20000, 19000], "Canada": [7000, None], "China": [1885, 1885], "World total tU": [28900, 20900]},  # an empty cell is no figure, not a zero
            "estimates": {"China": [2019, 2020]}})
        self.assertIsNone(self.uranium(WNA.replace("Updated", "Seen"))["updated"], "a page that gives no date")

    def test_f6_the_chart_is_read_from_the_files_that_the_page_loads(self):
        got = self.uranium(CHART_PAGE, chart_files())
        self.assertEqual(self.asked, [FE.WNA_URL, *(f"{FE.WNA_HUB}/{path}" for path in chart_files())])
        self.assertTrue(cite.day(got.pop("read")))
        self.assertEqual(got, {
            "years": [2015, 2016, 2017], "updated": "8 December 2026",
            # a year without a figure is no zero; a country that had none since the first year, the Union that ended and the line of the small producers are left out
            "rows": {"Kazakhstan": [800, 900, 1000], "China": [None, 90, 100], "Niger": [40, 10, None], "France": [2, 0, 0], "World total tU": [842, 1000, 1100]},
            "estimates": {"China": [2017]},
            "said": "2017 is the published output.",  # the sentence that names the last year, not the one of a reference
            "chart": {"title": "Uranium production, by country", "url": FE.WNA_CHART_URL, "data": "The Association and the Agency", "date": "2026-12-07"}})
        # the page may set the view of the chart, and quote its name otherwise
        for mark in ("'uranium-production-by-country'", '"uranium-production-by-country?view=table"'):
            page = CHART_PAGE.replace('"uranium-production-by-country"', mark)
            self.assertNotEqual(page, CHART_PAGE)
            self.assertEqual(self.uranium(page, chart_files())["years"][-1], 2017, mark)
        # another chart of the page is not this one
        with self.assertRaisesRegex(SystemExit, "no table and no chart"):
            self.uranium(CHART_PAGE.replace("by-country", "by-country-and-year"), chart_files())

    def test_f6_files_of_the_chart_that_changed_are_refused_in_words_and_the_last_table_stays(self):
        self.uranium(CHART_PAGE, chart_files())
        held = self.held("wna_uranium.json")
        files = chart_files()
        two = {**files, "charts/uranium-production-by-country.json": {**files["charts/uranium-production-by-country.json"], "indicators": [77, 78]}}
        away = {**files, "data/live.json": {"build": "../../elsewhere"}}
        world = {**files["data/abc123/indicators/77.json"]["values"], "world": [[2016, 1000], [2017, 2000]]}
        for changed, said in (
                (chart_files(shortUnit="t U3O8"), "the data of the uranium chart are not tonnes of uranium by year: t U3O8 by year"),
                (chart_files(timeType="month"), "the data of the uranium chart are not tonnes of uranium by year: tU by month"),
                (chart_files(values={"kazakhstan": [[2017, 1000]]}), "the files of the uranium chart no longer have the layout that this reader knows: KeyError('world')"),
                ({**files, "data/live.json": ["abc123"]}, "the files of the uranium chart no longer have the layout that this reader knows: TypeError("),
                (two, "the uranium chart does not name one file of data: data/abc123/indicators/77/78"),
                (away, "the uranium chart does not name one file of data: data/../../elsewhere/indicators/77"),
                (chart_files(values={"world": [[2017, 1100]], "china": [[2017, 1100]]}), "Kazakhstan or the world total is missing from the uranium production of 2017"),
                (chart_files(values=world), "the countries' uranium production of 2017 does not add up to the world total")):
            with self.assertRaises(SystemExit) as end:
                self.uranium(CHART_PAGE, changed)
            self.assertIn(f"wna: ValueError: {said}", end.exception.code)
            self.assertNotIn("\n", end.exception.code)
            self.assertEqual(self.held("wna_uranium.json"), held, said)


class UraniumTable(Sandbox):
    """F8: the builder (build_commodities.py) on the cache of a made reading."""

    def setUp(self):
        super().setUp()
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "commodities"))
        import build_commodities as B

        self.B = B
        self.enterContext(mock.patch.object(B, "CACHE", self.tmp))

    def table(self, page, files=None):
        self.run_fetcher({}, "--only", "wna", page=page, files=files)
        cache = json.loads(self.held("wna_uranium.json"))
        cache["read"] = "2027-01-15"  # the day of the reading, set so that the text of the note is the same every day
        with open(os.path.join(self.tmp, "wna_uranium.json"), "w", encoding="utf-8") as f:
            json.dump(cache, f)
        return self.B.wna_uranium()

    def test_f8_the_table_of_the_latest_year_says_where_when_and_whose(self):
        t = self.table(CHART_PAGE, chart_files())
        self.assertEqual((t["y"], t["s"], t["u"], t["world"]), (2017, "wna", "tU", 1100))
        self.assertEqual([(r["c"], r["v"], r.get("n")) for r in t["rows"]], [("KAZ", 1000, None), ("CHN", 100, "marked as an estimate by WNA")], "a zero and a missing figure make no row")
        self.assertFalse(any(r.get("est") for r in t["rows"]), "an estimate of the publisher's is not one of the atlas's")
        self.assertEqual(t["n"], (
            "World Nuclear Association, 'World Uranium Mining Production' (page updated 8 December 2026, read 15 January 2027), chart 'Uranium production, by country' "
            "(data: The Association and the Agency); mine production, tonnes U; WNA says: \"2017 is the published output.\"; no 2017 figure for Niger (10 tU in 2016), which the "
            "world total leaves out; figures are liable to change; world total as published"))

    def test_f8_a_world_total_that_is_more_than_its_countries_is_not_said_to_leave_one_out(self):
        values = chart_files()["data/abc123/indicators/77.json"]["values"]
        n = self.table(CHART_PAGE, chart_files(values={**values, "world": [[2016, 1000], [2017, 1110]]}))["n"]
        self.assertIn("; no 2017 figure for Niger (10 tU in 2016); figures are liable to change", n)

    def test_f8_a_table_read_on_the_page_has_no_chart_to_name(self):
        t = self.table(WNA.replace("<tr><td>World total tU<", "<tr><td>Others</td><td>15</td><td>15</td></tr><tr><td>World total tU<"))
        self.assertEqual((t["y"], t["world"], [(r["c"], r["v"], r.get("n")) for r in t["rows"]]), (2020, 20900, [("KAZ", 19000, None), ("CHN", 1885, "marked as an estimate by WNA")]))
        self.assertEqual(t["n"], (
            "World Nuclear Association, 'World Uranium Mining Production' (page updated 4 February 2020, read 15 January 2027); mine production, tonnes U; no 2020 figure for Canada "
            "(7,000 tU in 2019); figures are liable to change; world total as published (includes 'Others')"))
        self.assertIn("(a page without a date, read 15 January 2027)", self.table(WNA.replace("Updated", "Seen"))["n"])

    def test_f8_the_exports_are_compared_with_the_mines_of_their_own_year(self):
        exports = {"y": 2024, "u": "kt", "rows": [{"c": "KAZ", "v": 30.0}, {"c": "NAM", "v": 17.0}, {"c": "NER", "v": 4.0}]}
        gross = "Gross weight of ores and compounds, not contained uranium"

        def said(namibia, niger, **over):
            with open(os.path.join(self.tmp, "wna_uranium.json"), "w", encoding="utf-8") as f:
                json.dump({"years": [2024, 2025], "rows": {"Kazakhstan": [23000, 25000], "Namibia": namibia, "Niger": niger}}, f)
            return self.B.uranium_caveat({**exports, **over})

        self.assertEqual(said([7000, 8000], [960, None]), gross + "; Namibia and Niger tonnage exceeds their mine output of 2024, so treat as indicative.")
        self.assertEqual(said([7000, 8000], [960, None], y=2025), gross + "; Namibia tonnage exceeds its mine output of 2025, so treat as indicative.", "no figure, no comparison")
        self.assertEqual(said([17500, 8000], [4500, None]), gross + ".", "nothing is said of a tonnage that is not above")
        self.assertEqual(said([7000, 8000], [960, None], y=2026), gross + ".", "a year that the table does not hold")


class EachByItself(Sandbox):
    """F7, in the script: without --only it reads both."""

    CROPS, FERT = ("faostat_cocoa_production.csv", "faostat_eu_crops.csv"), ("faostat_fertilizer_production.csv",)

    def test_f7_the_faostat_files_are_read_when_the_uranium_page_fails(self):
        with open(os.path.join(self.tmp, "wna_uranium.json"), "w", encoding="utf-8") as f:
            f.write("the last table")
        for page, said in ((NO_TABLE, f"wna: ValueError: {NO_TABLE_SAID}"), (fetch.FetchError("HTTP 503"), "wna: FetchError: HTTP 503")):
            for name in (*self.CROPS, *self.FERT):
                with contextlib.suppress(FileNotFoundError):
                    os.remove(os.path.join(self.tmp, name))
            self.asked.clear()
            with self.assertRaises(SystemExit) as end:
                self.run_fetcher({}, page=page)
            self.assertEqual(end.exception.code, said, "the failure is said, and it is the only one")
            self.assertEqual(self.asked, [FE.WNA_URL, FE.FAO_URL, FE.FERT_URL])
            self.assertIn("Ghana,2020,800000,A", self.held(self.CROPS[0]))
            for name in (self.CROPS[1], *self.FERT):
                self.assertGreater(len(self.held(name).splitlines()), 1, name)
            self.assertEqual(self.held("wna_uranium.json"), "the last table", "the last good table is kept")

    def test_f7_the_uranium_page_is_read_when_the_faostat_files_fail(self):
        def refused(url, dest, **kw):
            raise fetch.FetchError("HTTP 521")

        with mock.patch.object(Sandbox, "stub", lambda self, headers: mock.patch.object(FE.fetch, "download", refused)):
            with self.assertRaises(SystemExit) as end:
                self.run_fetcher({}, page=CHART_PAGE, files=chart_files())
            self.assertEqual(end.exception.code, "faostat: FetchError: HTTP 521")
            self.assertEqual(json.loads(self.held("wna_uranium.json"))["years"][-1], 2017)
            with self.assertRaises(SystemExit) as end:
                self.run_fetcher({}, page=NO_TABLE)
            self.assertEqual(end.exception.code, f"wna: ValueError: {NO_TABLE_SAID}; faostat: FetchError: HTTP 521", "both failures in one line")

    def test_f7_only_asks_for_one_source(self):
        for only, asked in (("wna", [FE.WNA_URL]), ("faostat", [FE.FAO_URL, FE.FERT_URL]), ("crops", [FE.FAO_URL])):
            self.asked.clear()
            self.run_fetcher({}, "--only", only)
            self.assertEqual(self.asked, asked, only)


class JobSandbox(Sandbox):
    """The job reads and writes its caches and its status file in the temporary folder."""

    def setUp(self):
        super().setUp()
        import update_annual as UA

        status = UA.status  # the module as the job imports it (common.status), not a second copy
        self.UA, self.status = UA, status
        sandbox = mock.patch.multiple(status, UPDATES=os.path.join(self.tmp, "updates.json"), LOG=os.path.join(self.tmp, "log.jsonl"), JOURNAL=os.path.join(self.tmp, "journal"))
        sandbox.start()
        self.addCleanup(sandbox.stop)
        self.addCleanup(setattr, UA, "CACHE", UA.CACHE)
        UA.CACHE = self.tmp
        for name in ("faostat_cocoa_production.csv", "faostat_eu_crops.csv", "faostat_fertilizer_production.csv"):
            with open(os.path.join(self.tmp, name), "w", encoding="utf-8") as f:
                f.write("x" * 300)
        with open(os.path.join(self.tmp, "wna_uranium.json"), "w", encoding="utf-8") as f:
            json.dump({"years": [2019, 2020], "rows": {"Kazakhstan": [20000, 19000]}, "padding": "x" * 300}, f)


class JobRecord(JobSandbox):
    """F3, F4, F5"""

    def job(self, stdout):
        """The job's run of the source with the fetcher's output a test sets (the fetcher itself is not run)."""
        get = self.status.get
        # a source read less than 80 days ago is left alone unless its record carries a failure: the earlier run is taken for an old one
        with mock.patch.object(self.UA, "run", lambda cmd, timeout, annotate=False: stdout), \
                mock.patch.object(self.status, "get", lambda s: {k: v for k, v in get(s).items() if k != "last_success"}):
            res = self.UA.src_faostat(None)
        self.status.record_success("faostat", records=res.get("records"), data_to=res.get("data_to"), note=res.get("note", "updated"), state=res.get("state"))
        return res

    def test_f3_the_job_records_the_headers_of_the_download_with_it(self):
        res = self.job("faostat rows: 3\n" + cite.RECORD_MARK + ' {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}\n')
        self.assertEqual(res["state"], {"fao_updated": {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}})
        self.assertEqual(self.status.get("faostat")["state"], {"fao_updated": {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}})

    def test_f3_a_later_download_replaces_the_earlier_headers_and_one_without_header_leaves_none(self):
        self.job(cite.RECORD_MARK + ' {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}\n')
        self.job(cite.RECORD_MARK + ' {"faostat": "2026-12-30"}\n')
        self.assertEqual(self.status.get("faostat")["state"]["fao_updated"], {"faostat": "2026-12-30"}, "the second file's header of the first download is not kept")
        self.job("no mark in the output\n")
        self.assertEqual(self.status.get("faostat")["state"]["fao_updated"], {})
        self.job(None)
        self.assertEqual(self.status.get("faostat")["state"]["fao_updated"], {})

    def test_f3_a_failed_run_keeps_what_was_recorded(self):
        self.job(cite.RECORD_MARK + ' {"faostat": "2025-12-31"}\n')

        def broken(cmd, timeout, annotate=False):
            raise RuntimeError("exit 1: boom")

        get = self.status.get
        with mock.patch.object(self.UA, "run", broken), mock.patch.object(self.status, "get", lambda s: {k: v for k, v in get(s).items() if k != "last_success"}):
            with self.assertRaises(RuntimeError):
                self.UA.src_faostat(None)
        self.status.record_failure("faostat", "boom")
        self.assertEqual(self.status.get("faostat")["state"]["fao_updated"], {"faostat": "2025-12-31"})

    def test_f5_the_job_reports_a_change_when_the_date_of_the_files_moved_so_that_the_registry_follows(self):
        both = cite.RECORD_MARK + ' {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}\n'
        # the first record (nothing was recorded before) is a change: build-commodities runs and writes the citation
        res = self.job(both)
        self.assertTrue(res["changed"])
        self.assertIn("date of the FAO's files moved", res["note"])
        # unchanged files, the same header: nothing changed
        res = self.job(both)
        self.assertEqual((res["changed"], res["note"]), (False, "unchanged"))
        # unchanged files, another header (or one file's header gone): changed
        for out in (cite.RECORD_MARK + ' {"faostat": "2026-12-30", "faostat-rfb": "2026-10-05"}\n', cite.RECORD_MARK + ' {"faostat": "2026-12-30"}\n'):
            res = self.job(out)
            self.assertTrue(res["changed"], out)
            self.assertIn("files unchanged", res["note"])
        # unchanged files, a header that can no longer be read (the answer had none): changed, and the record is empty
        res = self.job(cite.RECORD_MARK + ' {"faostat": "2026-12-30"}\n')
        self.assertFalse(res["changed"])
        res = self.job("no mark in the output\n")
        self.assertTrue(res["changed"])
        self.assertEqual(res["state"], {"fao_updated": {}})
        # and nothing was readable before and nothing is now: not a change
        self.assertFalse(self.job("again no mark\n")["changed"])
        # changed files: changed, whatever the header
        self.job(both)

        def download(cmd, timeout, annotate=False):
            with open(os.path.join(self.tmp, "faostat_cocoa_production.csv"), "w", encoding="utf-8") as f:
                f.write("y" * 300)
            return both

        get = self.status.get
        with mock.patch.object(self.UA, "run", download), mock.patch.object(self.status, "get", lambda s: {k: v for k, v in get(s).items() if k != "last_success"}):
            res = self.UA.src_faostat(None)
        self.assertEqual((res["changed"], res["note"]), (True, "updated"))

    def test_f4_what_the_job_recorded_gives_the_registry_entries_their_citation(self):
        self.job(cite.RECORD_MARK + ' {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}\n')
        facts = cite.recorded(self.status.load()["sources"], None, {})  # no edition read on a page: the headers the fetcher recorded are enough
        day = cite.day(self.status.get("faostat")["last_success"])
        text = f"Accessed on {day.day:02d} {cite.MONTHS[day.month - 1]} {day.year}"
        entries = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8"))}
        self.assertTrue(cite.build(entries["faostat"], facts).startswith("FAO. 2025. FAOSTAT: Crops and livestock products. " + text))
        self.assertTrue(cite.build(entries["faostat-rfb"], facts).startswith("FAO. 2026. FAOSTAT: Fertilizers by Product. " + text))
        # the day recorded is a day of UTC: the date of the machine may still be the day before
        self.assertTrue(datetime.datetime.now(datetime.timezone.utc).date() >= day)


class JobReadsEachByItself(JobSandbox):
    """F7, in the job (`update_annual.py`), which runs the script itself, once for each source, with made publishers in place of the network."""

    HEADERS = {CROPS_ZIP: {"Last-Modified": "Wed, 31 Dec 2025 11:33:28 GMT"}, FERT_ZIP: {"Last-Modified": "Mon, 05 Oct 2026 12:47:14 GMT"}}

    def run_job(self, page):
        """A run of the job for the two sources, nothing built. ``page``: the name of a text of this file, the uranium page of that day. Returns what the job printed."""
        publishers = os.path.join(self.tmp, "publishers.py")
        with open(publishers, "w", encoding="utf-8") as f:
            f.write(f"""import sys
sys.path.insert(0, {os.path.dirname(os.path.abspath(__file__))!r})
import test_fetch_external as T
box = T.Sandbox()
box.asked = []
T.FE.CACHE = {self.tmp!r}
T.FE.fetch.get_text = lambda url, **kw: T.{page}
T.FE.fetch.get_json = lambda url, **kw: T.chart_files()[url.removeprefix(T.FE.WNA_HUB + "/")]
with box.stub({self.HEADERS!r}):
    T.FE.main()
""")
        asked, run = [], self.UA.run

        def started(cmd, timeout, **kw):
            asked.append([os.path.relpath(cmd[1], ROOT), *cmd[2:]])
            return run([cmd[0], publishers, *cmd[2:]], timeout, **kw)

        out = io.StringIO()
        with mock.patch.object(self.UA, "run", started), mock.patch.object(sys, "argv", ["update_annual.py", "--only", "faostat,wna", "--no-process"]), \
                contextlib.redirect_stdout(out):
            self.UA.main()
        self.asked = asked
        return out.getvalue()

    def record_of_december(self):
        """The status file of 29 December 2026: the record that the two sources had together, two failed runs old."""
        with open(self.status.UPDATES, "w", encoding="utf-8") as f:
            json.dump({"sources": {"faostat-wna": {"alert_after": 2, "consecutive_failures": 2, "data_to": None, "last_attempt": "2026-12-29T06:20:34Z",
                                                   "last_error": "exit 1: IndexError: list index out of range", "last_success": "2026-11-22T12:04:55Z", "records": None, "state": {}}}}, f)

    def test_f7_the_faostat_files_are_read_and_recorded_when_the_uranium_page_has_no_table(self):
        self.record_of_december()
        table = self.held("wna_uranium.json")
        out = self.run_job("NO_TABLE")
        script = os.path.join("pipeline", "commodities", "fetch_external.py")
        self.assertEqual(self.asked, [[script, "--only", "faostat"], [script, "--only", "wna"]], "one run of the script for each")
        fao, wna = self.status.get("faostat"), self.status.get("wna")
        # the FAO's files: read, and recorded with the date of each
        self.assertIn("Ghana,2020,800000,A", self.held("faostat_cocoa_production.csv"))
        self.assertEqual((fao["consecutive_failures"], fao.get("last_error"), fao["state"]), (0, None, {"fao_updated": {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}}))
        self.assertGreater(fao["last_success"], "2026-11-22T12:04:55Z")
        # the uranium page: its own failure, in words, with the day of the last good reading; the last table stays
        self.assertEqual((wna["consecutive_failures"], wna["last_error"], wna["last_success"]), (2, f"exit 1: wna: ValueError: {NO_TABLE_SAID}", "2026-11-22T12:04:55Z"))
        self.assertEqual(self.held("wna_uranium.json"), table)
        self.assertEqual(list(self.status.failing()), ["wna"], "the issue names the source at fault alone")
        self.assertTrue(out.rstrip().endswith("changed: ['faostat']"), "the run went on to its end")
        # the next run: the FAO's files were read less than 80 days ago and nothing failed, the uranium page is asked again
        self.run_job("CHART_PAGE")
        self.assertEqual(self.asked, [[script, "--only", "wna"]])
        wna = self.status.get("wna")
        self.assertEqual((wna["consecutive_failures"], wna.get("last_error"), wna["data_to"]), (0, None, "2017"), "the last year of the table is in the record")
        self.assertEqual(json.loads(self.held("wna_uranium.json"))["rows"]["Kazakhstan"], [800, 900, 1000])
        self.assertEqual(self.status.failing(), {})

    def test_f10_a_newer_file_of_the_fao_is_one_line_of_the_digest_and_of_the_feed_and_the_same_files_are_none(self):
        """From the headers of the two files to what a reader is told, from the status file and the stored prints of 29 December 2026. The uranium page fails here: it says nothing."""
        from common import changes

        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
            registry = json.load(f)
        # the days read by hand on the files held, as they were on that day
        by_hand = {sid: {"edition": "a file", "updated": d, "read": "2026-12-02"} for sid, d in (("faostat", "2025-12-31"), ("faostat-rfb", "2026-10-05"))}
        self.enterContext(mock.patch.object(cite, "load_editions", lambda path: by_hand))
        december = {"seen": {"sources": {"faostat": "None||None|None|None", "wna": "None||None|None|None"}}, "entries": []}

        def digest(previous):
            return changes.build(prices_dir=self.tmp, series_dir=self.tmp, previous=previous, updates=self.status.load(), registry=registry)

        self.record_of_december()
        self.run_job("NO_TABLE")
        same, added = digest(december)
        self.assertEqual((added, same["entries"]), (False, []), "the files that the atlas held already")

        self.record_of_december()
        self.HEADERS = {**self.HEADERS, FERT_ZIP: {"Last-Modified": "Tue, 08 Dec 2026 09:12:00 GMT"}}
        self.run_job("NO_TABLE")
        line = f"{next(s['name'] for s in registry if s['id'] == 'faostat-rfb')}: new release, checked on {changes.day_label(self.status.get('faostat')['last_success'])}"
        for previous in (december, same):
            doc, added = digest(previous)
            self.assertEqual((added, [e["lines"] for e in doc["entries"]]), (True, [[line]]))
            self.assertEqual(changes.atom(doc).count(f'<content type="text">{line}</content>'), 1)

        # the next reading, more than eighty days later, finds the files of this one
        records = self.status.load()
        records["sources"]["faostat"]["last_success"] = "2026-09-01T00:00:00Z"
        with open(self.status.UPDATES, "w", encoding="utf-8") as f:
            json.dump(records, f)
        self.run_job("NO_TABLE")
        self.assertIn("faostat", [asked[-1] for asked in self.asked], "the job read the files again")
        again, added = digest(doc)
        self.assertEqual((added, again["entries"]), (False, doc["entries"]))


class ReadByTheJob(JobSandbox):
    """F9: the calendar of the tab "Data freshness" says "By hand" of each source of the registry that no job of the digest names (JOBS and SOURCES_OF of common/changes.py, written
    into data/_status/changes.json). The files are those that the job asks for when it runs, not those that a table says it reads."""

    def source_of(self, url):
        """The registry entry of a file: the one that has its address, or whose text names the file or its host."""
        host, name = url.split("/")[2], url.rsplit("/", 1)[1]
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
            found = [s["id"] for s in json.load(f) if s["url"] == url or name in s.get("access", "") or host in s.get("access", "")]
        self.assertEqual(len(found), 1, f"{url}: one entry of the registry, not {found}")
        return found[0]

    def read_by_the_job(self, key):
        """The sources of the files that the job downloads for its status entry ``key``: its own reading, with the script it starts run here on made publishers."""
        self.asked.clear()
        with mock.patch.object(self.UA, "run", lambda cmd, timeout, **kw: self.run_fetcher({}, *cmd[2:], page=CHART_PAGE, files=chart_files())):
            self.UA.SOURCES[key](None)
        return {self.source_of(url) for url in self.asked}

    def test_f9_every_file_that_the_job_downloads_is_said_to_be_read_by_the_job(self):
        from common import changes

        with open(os.path.join(ROOT, "data", "_status", "changes.json"), encoding="utf-8") as f:
            digest = next(j["sources"] for j in json.load(f)["jobs"] if j["id"] == "update-annual")
        for key in ("faostat", "wna"):
            read = self.read_by_the_job(key)
            with self.subTest(key, table="SOURCES_OF"):
                self.assertEqual(set(changes.SOURCES_OF.get(key, [key])), read)
            for table, listed in (("JOBS", changes.JOBS["update-annual"]), ("data/_status/changes.json, rebuilt with pipeline/common/changes.py", digest)):
                with self.subTest(key, table=table):
                    self.assertEqual(read - set(listed), set(), "downloaded by the monthly job and called read by hand")


if __name__ == "__main__":
    unittest.main()
