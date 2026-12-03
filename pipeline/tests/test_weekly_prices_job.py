"""The weekly prices job (pipeline/prices/fetch_prices.py): what it records when the EIA refuses files.

The twelve EIA files are asked for one by one; a refusal of several used to be recorded as the first two hundred characters of their messages, which
named two or three of them. The error is now "<n> of <total> files refused: <codes, comma separated> (<the first reason>)", cut only after the codes,
and the status file keeps enough of it to hold the twelve codes. No request is made here: the downloader is replaced, and the status file is a
temporary one.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_weekly_prices_job.py"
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
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import build_prices as P  # noqa: E402
import fetch_prices as F  # noqa: E402
from common import fetch, status  # noqa: E402

CODES = list(P.EIA)
NEW_FOUR = ["EER_EPMRU_PF4_RGC_DPGd", "EER_EPMRR_PF4_Y05LA_DPGd", "EER_EPD2DXL0_PF4_RGC_DPGd", "EER_EPD2DC_PF4_Y05LA_DPGd"]


class EiaRefusals(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        tmp = self._dir.name
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        for name, value in (("UPDATES", os.path.join(tmp, "updates.json")), ("LOG", os.path.join(tmp, "log.jsonl")),
                            ("DIR", tmp)):
            p = mock.patch.object(status, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.stage = os.path.join(tmp, "stage")
        os.makedirs(self.stage)
        self.asked = []
        self.refuse = {}  # file code -> the message of the refusal (an exception is raised for it by the downloader)

        def download(url, dest, **kw):
            code = url.rsplit("/", 1)[1][:-4]
            self.asked.append(code)
            if code in self.refuse:
                raise fetch.FetchError(self.refuse[code])
            with open(dest, "wb") as fh:
                fh.write(b"\xd0\xcf\x11\xe0 stand-in")
            return 100_000

        for obj, name, value in ((fetch, "download", download), (F, "check_eia", lambda path: ("2026-11-24", 9000)),
                                 (F, "install", lambda tmp_path, dest: None)):
            p = mock.patch.object(obj, name, value)
            p.start()
            self.addCleanup(p.stop)

    def forbidden(self, codes):
        return {c: "HTTP 403 for www.eia.gov/dnav/%s/hist_xls/%s.xls" % ("ng" if c.startswith("RNG") else "pet", c) for c in codes}

    def stored(self):
        status.record_failure("eia-spot", self.err)
        return status.get("eia-spot")["last_error"]

    def test_the_twelve_files_of_the_table_are_the_ones_asked_for(self):
        self.assertEqual(len(CODES), 12)
        info, err, updated = F.fetch_eia(self.stage)
        self.assertEqual((err, updated), (None, 12))
        self.assertEqual(self.asked, CODES)

    def test_four_refused_files_are_all_named_in_the_error_and_in_the_status_row(self):
        self.refuse = self.forbidden(NEW_FOUR)
        info, err, updated = F.fetch_eia(self.stage)
        self.err = err
        self.assertEqual(updated, 8)
        self.assertTrue(err.startswith("4 of 12 files refused: " + ", ".join(NEW_FOUR) + " ("), err)
        self.assertTrue(err.endswith(")"), err)
        self.assertIn("HTTP 403 for www.eia.gov/dnav/pet/hist_xls/" + NEW_FOUR[0] + ".xls", err)  # the first reason, whole
        stored = self.stored()
        self.assertEqual(stored, err)
        for code in NEW_FOUR:
            self.assertIn(code, stored)
        # the files that were accepted are not named
        self.assertFalse(any(c in stored for c in CODES if c not in NEW_FOUR))

    def test_twelve_refused_files_are_all_named_and_only_the_reason_is_cut(self):
        self.refuse = self.forbidden(CODES)
        info, err, updated = F.fetch_eia(self.stage)
        self.err = err
        self.assertEqual(updated, 0)
        head = "12 of 12 files refused: " + ", ".join(CODES)
        self.assertTrue(err.startswith(head), err)
        self.assertLessEqual(len(err), status.ERROR_CHARS)
        stored = self.stored()
        self.assertTrue(stored.startswith(head), stored)
        for code in CODES:
            self.assertIn(code, stored)
        # what is cut is the reason (the first one, in part), never a code
        self.assertTrue(stored[len(head):].startswith(" (HTTP 403 for ww"), stored)  # the room left is the reason's: 18 characters
        self.assertEqual(len(stored), status.ERROR_CHARS)

    def test_the_codes_of_every_file_of_the_table_fit_in_what_the_status_file_keeps(self):
        head = "%d of %d files refused: " % (len(CODES), len(CODES)) + ", ".join(CODES)
        self.assertLess(len(head), status.ERROR_CHARS)
        self.assertEqual(F.ERROR_CHARS, status.ERROR_CHARS)

    def test_one_refusal_by_the_checks_names_its_file_and_its_reason(self):
        code = CODES[1]
        calls = []

        def check(path):
            calls.append(path)
            if len(calls) == 2:
                raise ValueError("latest day 2026-11-10 older than previous 2026-11-17")
            return "2026-11-24", 9000

        with mock.patch.object(F, "check_eia", check):
            info, err, updated = F.fetch_eia(self.stage)
        self.assertEqual(updated, 11)
        self.assertEqual(err, "1 of 12 files refused: %s (latest day 2026-11-10 older than previous 2026-11-17)" % code)

    def test_a_job_with_nothing_refused_records_no_error(self):
        info, err, updated = F.fetch_eia(self.stage)
        self.assertIsNone(err)
        self.assertEqual(info["state"]["last"], {c: "2026-11-24" for c in CODES})

    def test_the_text_is_built_by_one_function_and_cut_after_the_codes_whatever_the_reason(self):
        long_reason = "x" * 1000
        text = F.refusal_text([("A", long_reason), ("B", "second")], 12)
        self.assertTrue(text.startswith("2 of 12 files refused: A, B ("))
        self.assertEqual(len(text), status.ERROR_CHARS)
        self.assertNotIn("second", text)
        self.assertEqual(F.refusal_text([("A", "refused")], 12), "1 of 12 files refused: A (refused)")
        # codes that alone fill the room: the reason goes, the codes stay whole
        many = [("C" * 40 + str(i), "r") for i in range(10)]
        text = F.refusal_text(many, 12)
        self.assertTrue(text.startswith("10 of 12 files refused: " + ", ".join(c for c, _ in many)))


class StatusRow(unittest.TestCase):
    def test_a_failure_keeps_up_to_the_length_the_module_names_and_no_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(status, "UPDATES", os.path.join(tmp, "u.json")), mock.patch.object(status, "LOG", os.path.join(tmp, "l.jsonl")):
                status.record_failure("eia-spot", "a " * 400)
                row = status.get("eia-spot")
                self.assertEqual(len(row["last_error"]), status.ERROR_CHARS)
                with open(os.path.join(tmp, "l.jsonl"), encoding="utf-8") as fh:
                    self.assertEqual(json.loads(fh.read().splitlines()[-1])["note"], row["last_error"])


if __name__ == "__main__":
    unittest.main()
