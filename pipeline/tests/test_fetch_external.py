"""Tests of the fetcher of the FAOSTAT downloads (pipeline/commodities/fetch_external.py) and of what it records for the citation the FAO's terms ask for.

F1  the shared downloader gives the headers of the answer a file came from (`headers_out`), and only when the download completed
F2  the fetcher prints the day of the Last-Modified header of each FAO file it downloaded, as ISO days; a header that is missing or cannot be read records nothing and fails nothing
F3  the job that ran the fetcher records them as `state.fao_updated` of the "faostat-wna" status entry, replacing the earlier download's, so that a citation is never built from a file no longer held
F4  what the fetcher records is what common/cite.py reads: with it, the registry entries get the FAO's citation

No network: the download is a stub that writes a made zip and sets made headers. Every test is the same with and without GITHUB_ACTIONS and CI set.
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
    rows.append(["'288", "Ghana", "661", "Production", "5510", "2020", "800000", "A"])
    return made_zip(CROPS_ZIP, head, rows)


def fert_zip():
    head = ["Area Code (M49)", "Area", "Item Code", "Element", "Year", "Value", "Flag"]
    rows = [["'288", "Ghana", "4001", "Production", "2020", "10", "A"], ["'288", "Ghana", "4016", "Production", "2020", "20", "A"]]
    return made_zip(FERT_ZIP, head, rows)


WNA = "<table><tr><th>Country</th><th>2020</th></tr><tr><td>Kazakhstan</td><td>1</td></tr><tr><td>World total tU</td><td>2</td></tr></table>"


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

    def run_fetcher(self, headers, *argv):
        out = io.StringIO()
        with self.stub(headers), mock.patch.object(FE.fetch, "get_text", lambda url, **kw: WNA), mock.patch.object(sys, "argv", ["fetch_external.py", *argv]), \
                contextlib.redirect_stdout(out):
            FE.main()
        return out.getvalue()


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
        self.assertEqual(len(self.asked), 2, "one request per file")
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


class JobRecord(Sandbox):
    """F3, F4"""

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
        for name in ("wna_uranium.json", "faostat_cocoa_production.csv", "faostat_eu_crops.csv", "faostat_fertilizer_production.csv"):
            with open(os.path.join(self.tmp, name), "w", encoding="utf-8") as f:
                f.write("x" * 300)

    def job(self, stdout):
        """The job's run of the source with the fetcher's output a test sets (the fetcher itself is not run)."""
        get = self.status.get
        # a source read less than 80 days ago is left alone unless its record carries a failure: the earlier run is taken for an old one
        with mock.patch.object(self.UA, "run", lambda cmd, timeout, annotate=False: stdout), \
                mock.patch.object(self.status, "get", lambda s: {k: v for k, v in get(s).items() if k != "last_success"}):
            res = self.UA.src_external(None)
        self.status.record_success("faostat-wna", records=res.get("records"), data_to=res.get("data_to"), note=res.get("note", "updated"), state=res.get("state"))
        return res

    def test_f3_the_job_records_the_headers_of_the_download_with_it(self):
        res = self.job("faostat rows: 3\n" + cite.RECORD_MARK + ' {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}\n')
        self.assertEqual(res["state"], {"fao_updated": {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}})
        self.assertEqual(self.status.get("faostat-wna")["state"], {"fao_updated": {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}})

    def test_f3_a_later_download_replaces_the_earlier_headers_and_one_without_header_leaves_none(self):
        self.job(cite.RECORD_MARK + ' {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}\n')
        self.job(cite.RECORD_MARK + ' {"faostat": "2026-12-30"}\n')
        self.assertEqual(self.status.get("faostat-wna")["state"]["fao_updated"], {"faostat": "2026-12-30"}, "the second file's header of the first download is not kept")
        self.job("no mark in the output\n")
        self.assertEqual(self.status.get("faostat-wna")["state"]["fao_updated"], {})
        self.job(None)
        self.assertEqual(self.status.get("faostat-wna")["state"]["fao_updated"], {})

    def test_f3_a_failed_run_keeps_what_was_recorded(self):
        self.job(cite.RECORD_MARK + ' {"faostat": "2025-12-31"}\n')

        def broken(cmd, timeout, annotate=False):
            raise RuntimeError("exit 1: boom")

        get = self.status.get
        with mock.patch.object(self.UA, "run", broken), mock.patch.object(self.status, "get", lambda s: {k: v for k, v in get(s).items() if k != "last_success"}):
            with self.assertRaises(RuntimeError):
                self.UA.src_external(None)
        self.status.record_failure("faostat-wna", "boom")
        self.assertEqual(self.status.get("faostat-wna")["state"]["fao_updated"], {"faostat": "2025-12-31"})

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
            with open(os.path.join(self.tmp, "wna_uranium.json"), "w", encoding="utf-8") as f:
                f.write("y" * 300)
            return both

        get = self.status.get
        with mock.patch.object(self.UA, "run", download), mock.patch.object(self.status, "get", lambda s: {k: v for k, v in get(s).items() if k != "last_success"}):
            res = self.UA.src_external(None)
        self.assertEqual((res["changed"], res["note"]), (True, "updated"))

    def test_f4_what_the_job_recorded_gives_the_registry_entries_their_citation(self):
        self.job(cite.RECORD_MARK + ' {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}\n')
        facts = cite.recorded(self.status.load()["sources"], None, {})  # no edition read on a page: the headers the fetcher recorded are enough
        day = cite.day(self.status.get("faostat-wna")["last_success"])
        text = f"Accessed on {day.day:02d} {cite.MONTHS[day.month - 1]} {day.year}"
        entries = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8"))}
        self.assertTrue(cite.build(entries["faostat"], facts).startswith("FAO. 2025. FAOSTAT: Crops and livestock products. " + text))
        self.assertTrue(cite.build(entries["faostat-rfb"], facts).startswith("FAO. 2026. FAOSTAT: Fertilizers by Product. " + text))
        # the day recorded is a day of UTC: the date of the machine may still be the day before
        self.assertTrue(datetime.datetime.now(datetime.timezone.utc).date() >= day)


if __name__ == "__main__":
    unittest.main()
