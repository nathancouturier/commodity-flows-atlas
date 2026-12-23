"""The EIA daily series in the builder (pipeline/prices/build_prices.py): the window of recent days that the weekly job reads through the EIA's
programmatic interface is added to the served series, and nothing before the window moves.

The windows are made here from the saved answers of pipeline/tests/fixtures, the served series are a cut of their last days in a temporary
folder: no request is made and nothing of raw/ or of data/ is written. The last class reads the documents that say how the series are read now.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_eia_spot_window.py"
"""
import builtins
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import date, timedelta
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import build_prices as P  # noqa: E402

FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
EPOCH = date(1970, 1, 1)
START = "2026-11-10"  # the start of the two saved windows


def fixture(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as fh:
        return json.load(fh)


SERVED = fixture("eia_spot_served_days.json")["series"]
ROWS = fixture("eia_api_spot_window.json")["response"]["data"] + fixture("eia_api_henry_hub_window.json")["response"]["data"]


def n(day):
    return (date.fromisoformat(day) - EPOCH).days


def day(number):
    return str(EPOCH + timedelta(days=number))


def cut(doc, last):
    """A served series without its days after `last`."""
    keep = len([d for d in doc["d"] if d <= n(last)])
    return {"d": doc["d"][:keep], "v": doc["v"][:keep]}


class Windows(unittest.TestCase):
    """A folder of served series and a folder of windows, as the weekly job leaves them."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.out, self.raw = os.path.join(self._dir.name, "prices"), os.path.join(self._dir.name, "eia-spot")
        os.makedirs(self.out)
        os.makedirs(self.raw)
        p = mock.patch.object(P, "OUT", self.out)
        p.start()
        self.addCleanup(p.stop)
        self.printed = io.StringIO()
        quiet = contextlib.redirect_stdout(self.printed)
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        self.serve(SERVED)
        for code in P.EIA:
            self.window(code)

    def serve(self, series):
        for sid, doc in series.items():
            with open(os.path.join(self.out, sid + ".json"), "w", encoding="utf-8") as fh:
                json.dump({"id": sid, "freq": "D", "d": doc["d"], "v": doc["v"]}, fh, separators=(",", ":"))

    def window(self, code, rows=None, start=START):
        """Write the window of a file code: the rows of the saved answers, or `rows` ([period, value])."""
        mine = [r for r in ROWS if r["series"] + "d" == code]
        doc = {"series": code[:-1], "description": mine[0]["series-description"], "units": mine[0]["units"], "start": start,
               "rows": rows if rows is not None else [[r["period"], r["value"]] for r in mine if r["period"] >= start]}
        with open(os.path.join(self.raw, code + ".json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh, separators=(",", ":"))

    def rows_of(self, code):
        return [[r["period"], r["value"]] for r in ROWS if r["series"] + "d" == code]

    def built(self, **kw):
        return {doc["id"]: (doc, meta) for doc, meta in P.eia_series(self.raw, **kw)}

    def lines(self):
        return self.printed.getvalue().splitlines()


class WindowAddedToTheServedSeries(Windows):
    def test_the_twelve_series_are_the_served_days_and_values_with_the_basis_of_the_index(self):
        built = self.built()
        self.assertEqual(list(built), [v[0] for v in P.EIA.values()])
        self.assertEqual(len(built), 12)
        with open(os.path.join(ROOT, "data", "prices", "index.json"), encoding="utf-8") as fh:
            index = {m["id"]: m for m in json.load(fh)}
        for sid, (doc, meta) in built.items():
            with self.subTest(sid):
                self.assertEqual(doc, {"id": sid, "freq": "D", "d": SERVED[sid]["d"], "v": SERVED[sid]["v"]})
                self.assertEqual(meta["basis"], index[sid]["basis"])
                self.assertTrue(meta["basis"].startswith("EIA series "))
                self.assertEqual((meta["s"], meta["freq"], meta["end"]), ("eia-spot", "D", "2026-12-15"))
        self.assertEqual(self.lines(), [], "nothing was added, revised or kept: nothing is said")

    def test_series_that_end_on_1_december_gain_the_ten_days_and_are_the_same_series(self):
        self.serve({sid: cut(doc, "2026-12-01") for sid, doc in SERVED.items()})
        for code in P.EIA:
            self.window(code, start="2026-11-10")
        built = self.built()
        self.assertEqual(len(built), 12)
        for sid, (doc, meta) in built.items():
            with self.subTest(sid):
                self.assertEqual((doc["d"], doc["v"]), (SERVED[sid]["d"], SERVED[sid]["v"]))
                self.assertEqual(len(doc["d"]) - len(cut(SERVED[sid], "2026-12-01")["d"]), 10)
                self.assertEqual(meta["end"], "2026-12-15")
        self.assertEqual(len([ln for ln in self.lines() if ": 10 days added, 0 values revised, 0 served days kept that the window lacks" in ln]), 12)

    def test_the_same_windows_applied_to_their_own_result_change_no_byte(self):
        self.serve({sid: cut(doc, "2026-12-01") for sid, doc in SERVED.items()})

        def write():
            metas = []
            for doc, meta in P.eia_series(self.raw):
                self.assertTrue(P.write(doc, meta, metas), doc["id"])  # the builder's own writer, into the folder that stands in for data/prices
            self.assertEqual(len(metas), 12)
            out = {}
            for name in sorted(os.listdir(self.out)):
                with open(os.path.join(self.out, name), "rb") as fh:
                    out[name] = fh.read()
            return out

        first = write()
        second = write()
        self.assertEqual(len(first), 12)
        self.assertEqual(first, second)
        for sid in SERVED:
            self.assertEqual(json.loads(first[sid + ".json"])["d"], SERVED[sid]["d"])


class WhatAWindowMayChange(Windows):
    CODE, SID = "RBRTEd", "brent-d"

    def merged(self, rows, start=START):
        return P.merge_daily(SERVED[self.SID], rows, start)

    def test_a_day_before_the_start_keeps_the_served_value_whatever_the_rows_say(self):
        before = day(max(d for d in SERVED[self.SID]["d"] if d < n(START)))
        rows = [[before, "1.234"], ["2026-10-02", "5.678"]] + self.rows_of(self.CODE)
        days, values, added, revised, kept = self.merged(rows)
        self.assertEqual((days, values), (SERVED[self.SID]["d"], SERVED[self.SID]["v"]))
        self.assertEqual((added, revised, kept), ([], [], []))
        # a day before the start that the served series does not hold is not added either
        lacking = next(d for d in range(n("2026-10-03"), n(START)) if d not in SERVED[self.SID]["d"])
        days, values, added, revised, kept = self.merged([[day(lacking), "9.99"]] + self.rows_of(self.CODE))
        self.assertNotIn(lacking, days)
        self.assertEqual(added, [])
        self.window(self.CODE, rows)
        doc, _ = self.built()[self.SID]
        self.assertEqual((doc["d"], doc["v"]), (SERVED[self.SID]["d"], SERVED[self.SID]["v"]))

    def test_a_served_day_inside_the_window_that_the_rows_lack_is_kept(self):
        rows = [r for r in self.rows_of(self.CODE) if r[0] != "2026-11-20"]
        self.assertEqual(len(rows) + 1, len(self.rows_of(self.CODE)))
        days, values, added, revised, kept = self.merged(rows)
        self.assertEqual((days, values), (SERVED[self.SID]["d"], SERVED[self.SID]["v"]))
        self.assertEqual((added, revised, kept), ([], [], [n("2026-11-20")]))
        self.window(self.CODE, rows)
        doc, _ = self.built()[self.SID]
        self.assertIn(n("2026-11-20"), doc["d"])
        self.assertIn("  brent-d: 0 days added, 0 values revised, 1 served days kept that the window lacks", self.lines())

    def test_a_revised_value_inside_the_window_wins(self):
        served = dict(zip(SERVED[self.SID]["d"], SERVED[self.SID]["v"]))
        rows = [[p, "12.3456" if p == "2026-11-20" else v] for p, v in self.rows_of(self.CODE)]
        days, values, added, revised, kept = self.merged(rows)
        self.assertEqual(days, SERVED[self.SID]["d"])
        self.assertEqual(dict(zip(days, values))[n("2026-11-20")], 12.346, "rounded as the builder rounds")
        self.assertNotEqual(served[n("2026-11-20")], 12.346)
        self.assertEqual({d: v for d, v in zip(days, values) if d != n("2026-11-20")}, {d: v for d, v in served.items() if d != n("2026-11-20")})
        self.assertEqual((added, revised, kept), ([], [n("2026-11-20")], []))

    def test_a_day_inside_the_window_that_the_served_series_lacks_is_added_in_its_place(self):
        lacking = next(d for d in range(n(START), n("2026-12-15")) if d not in SERVED[self.SID]["d"])
        rows = sorted(self.rows_of(self.CODE) + [[day(lacking), "77.7"]])
        days, values, added, revised, kept = self.merged(rows)
        self.assertEqual(days, sorted(SERVED[self.SID]["d"] + [lacking]))
        self.assertEqual(values[days.index(lacking)], 77.7)
        self.assertEqual((added, revised, kept), ([lacking], [], []))
        # and after the last served day
        days, values, added, revised, kept = self.merged(self.rows_of(self.CODE) + [["2026-12-16", "61.5"], ["2026-12-17", "62"]])
        self.assertEqual((days[-2:], values[-2:], added), ([n("2026-12-16"), n("2026-12-17")], [61.5, 62.0], [n("2026-12-16"), n("2026-12-17")]))

    def test_a_row_without_a_value_is_skipped(self):
        rows = [[p, None if p == "2026-11-20" else v] for p, v in self.rows_of(self.CODE)] + [["2026-12-16", None], ["2026-12-17", ""]]
        days, values, added, revised, kept = self.merged(rows)
        self.assertEqual((days, values), (SERVED[self.SID]["d"], SERVED[self.SID]["v"]), "the served day stays, and no day is added for a row without a value")
        self.assertEqual((added, revised, kept), ([], [], [n("2026-11-20")]))

    def test_the_function_changes_neither_the_served_document_nor_the_rows(self):
        served = {"d": list(SERVED[self.SID]["d"]), "v": list(SERVED[self.SID]["v"])}
        rows = self.rows_of(self.CODE) + [["2026-12-16", "61.5"]]
        copy = json.loads(json.dumps(rows))
        P.merge_daily(served, rows, START)
        self.assertEqual((served, rows), ({"d": SERVED[self.SID]["d"], "v": SERVED[self.SID]["v"]}, copy))


class WhatIsNotProduced(Windows):
    def test_a_window_that_ends_before_the_served_series_is_not_applied(self):
        rows = [r for r in self.rows_of("RWTCd") if r[0] <= "2026-12-08"]
        self.window("RWTCd", rows)
        built = self.built()
        self.assertEqual(len(built), 11)
        self.assertNotIn("wti-d", built)
        (line,) = [ln for ln in self.lines() if "window not applied" in ln]
        self.assertTrue(line.endswith("ends 2026-12-08, before the served series (2026-12-15)"), line)
        self.assertEqual(self.built(only={"wti-d"}), {})
        # a window whose rows carry no value at all is not applied either
        self.window("RWTCd", [[p, None] for p, _ in self.rows_of("RWTCd")])
        self.assertNotIn("wti-d", self.built())

    def test_a_series_without_a_window_or_without_a_served_file_is_not_produced(self):
        os.remove(os.path.join(self.raw, "RWTCd.json"))
        os.remove(os.path.join(self.out, "hh-d.json"))
        built = self.built()
        self.assertEqual(sorted(set(v[0] for v in P.EIA.values()) - set(built)), ["hh-d", "wti-d"])
        self.assertIn("  missing file: " + os.path.join(self.raw, "RWTCd.json"), self.lines())
        self.assertIn("  no served series to extend: " + os.path.join(self.out, "hh-d.json"), self.lines())

    def test_a_folder_of_the_files_of_before_gives_no_series(self):
        for name in os.listdir(self.raw):
            os.rename(os.path.join(self.raw, name), os.path.join(self.raw, name[:-5] + ".xls"))
        self.assertEqual(self.built(), {})
        self.assertEqual(len([ln for ln in self.lines() if ln.startswith("  missing file: ")]), 12)


class OnlyTheNamedSeries(Windows):
    def test_with_only_the_named_window_and_the_named_served_file_are_the_files_opened(self):
        last_code, last = list(P.EIA.items())[-1][0], list(P.EIA.values())[-1][0]  # not the first of the table: an unlimited reader would open another first
        opened, real = [], builtins.open

        def spy(path, *a, **kw):
            if isinstance(path, str) and os.path.dirname(path) in (self.raw, self.out):
                opened.append(path)
            return real(path, *a, **kw)

        with mock.patch.object(builtins, "open", spy):
            built = P.eia_series(self.raw, only={last})
        self.assertEqual([doc["id"] for doc, _ in built], [last])
        self.assertEqual(sorted(opened), sorted([os.path.join(self.raw, last_code + ".json"), os.path.join(self.out, last + ".json")]))


class NoReaderOfTheOldFiles(unittest.TestCase):
    def test_the_reader_of_the_eia_series_opens_no_workbook(self):
        import inspect

        source = inspect.getsource(P.eia_series) + inspect.getsource(P.merge_daily)
        for word in ("xlrd", "open_workbook", ".xls", "Data 1"):
            self.assertNotIn(word, source)
        with open(os.path.join(ROOT, "pipeline", "requirements.txt"), encoding="utf-8") as fh:
            self.assertIn("xlrd", fh.read(), "the freight reader still needs it")


class TheDocumentsSayWhatIsDoneNow(unittest.TestCase):
    """The guide of the updates, the README and the methodology on the reading of the EIA daily series: the words that a maintainer acts on are those
    of the code (read from its constants), and the sentences on the files that are no longer downloaded are gone."""

    @staticmethod
    def text(*parts):
        with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
            return " ".join(fh.read().split())  # one line: the documents wrap their sentences

    @staticmethod
    def first_day_of_a_window():
        """The earliest day that a window read through the interface can hold: the last day read from the EIA's files, 15 December 2026, less the
        days that a reading goes back from the end of a series."""
        import fetch_prices as F

        return date(2026, 12, 15) - timedelta(days=F.EIA_OVERLAP_DAYS)

    def test_the_guide_has_the_section_on_the_interface_with_the_texts_of_the_code(self):
        import fetch_prices as F
        from common import eia_api

        with open(os.path.join(ROOT, "docs", "UPDATING.md"), encoding="utf-8") as fh:
            raw = fh.read()
        self.assertEqual(raw.count("\n## The EIA interface and its key\n"), 1)
        self.assertEqual(raw.count("\n## A site that refuses the downloader\n"), 1)
        self.assertLess(raw.index("\n## A site that refuses the downloader\n"), raw.index("\n## The EIA interface and its key\n"))
        self.assertLess(raw.index("\n## The EIA interface and its key\n"), raw.index("\n## Rebuilding everything from a fresh clone\n"))
        guide = self.text("docs", "UPDATING.md")
        start = guide.index("## The EIA interface and its key")
        section = guide[start:guide.index("## Rebuilding everything from a fresh clone")]
        self.assertIn("EIA_API_KEY", section)
        self.assertEqual(eia_api.KEY_VARIABLE, "EIA_API_KEY")
        for failure in (eia_api.MSG_KEY_MISSING.split(":")[0], eia_api.MSG_KEY_INVALID.split(":")[0], eia_api.ACCESS_DENIED_NOTE.strip(), eia_api.MSG_NO_CURL,
                        F.MSG_OTHER_SERIES):
            self.assertIn(failure, section)
        # the other texts that a run can record, in the words of the code, each with what the section says of it
        import inspect
        self.assertIn('"no served series to extend"', section)
        self.assertIn('errors.append((code, "no served series to extend"))', inspect.getsource(F.fetch_eia))
        self.assertIn("A new EIA daily series therefore cannot be added by a line of that table alone.", section)
        unusable = f"{eia_api.KEY_VARIABLE} is not usable: unexpected characters"
        self.assertIn(f'"{unusable}"', section)
        self.assertIn("(a space, a double quotation mark, a backslash, a control character such as a line break, or a character outside ASCII)", section)
        for value in ("a b", 'a"b', "a\\b", "ab\n", "a\u00e9b"):
            with self.assertRaises(eia_api.EiaKeyError) as e:
                eia_api.usable_key(value)
            self.assertEqual(str(e.exception), unusable, repr(value))
        self.assertEqual(eia_api.usable_key("a'b#c"), "a'b#c", "the other visible characters of ASCII may stand in the line")
        self.assertIn(f'"HTTP 5xx for {eia_api.HOST}/... after 2 attempts" (the status in full, 500 to 599)', section)
        self.assertIn(f'"no answer from {eia_api.HOST}/... (<reason>) after 2 attempts" (the reason is "curl exit <code>", "process limit" or "no status")', section)
        self.assertIn(f"twice, {eia_api.RETRY_WAIT} seconds apart", section)
        source = inspect.getsource(eia_api.get) + inspect.getsource(eia_api.curl_run)
        for text in ('f"no answer from {where} ({body}) after 2 attempts"', 'f"HTTP {status} for {where} after 2 attempts"', 'f"curl exit {done.returncode}"',
                     'return 0, "process limit"', '"no status"'):
            self.assertIn(text, source)
        # what the section tells a maintainer to rely on, in its words
        for said in ("names a series whose file in `data/prices` is missing or cannot be used (not JSON, no days, or not one value for each day)",
                     "The reader asks nothing for it and writes no window for it, and without a window the builder skips it",
                     "Nothing is asked; the owner stores the key again",
                     "the other request is still made, and the next run asks again"):
            self.assertIn(said, section)
        self.assertEqual((eia_api.MSG_KEY_MISSING.split(":")[0], eia_api.MSG_KEY_INVALID.split(":")[0]), ("API_KEY_MISSING", "API_KEY_INVALID"))
        limits = next(q["quotation"] for q in fixture("eia_api_terms_quotations.json")["quotations"] if q["key"] == "limits")
        self.assertIn(f'"{limits}"', section)
        for words in ("two requests a run", "not limits that the EIA publishes", "the owner left the choice to what is best for the project, and curl was kept",
                      "nothing works around it", "withdrawn at the first objection of the EIA", "--dry-run", "never in an address, a command line, a file or a log",
                      "no command with a key is ever written down", "pipeline/common/eia_api.py"):
            self.assertIn(words, section)
        # the figures of the section are those of the code
        self.assertIn(f"waits {eia_api.PAUSE:g} seconds", section)
        self.assertIn(f"{eia_api.RETRY_WAIT} seconds later", section)
        self.assertIn(f"a window of {F.EIA_OVERLAP_DAYS} days is far under the {eia_api.PAGE:,} rows of a page", section)
        self.assertIn(f"{eia_api.MAX_TIME} seconds for an answer, {eia_api.PROCESS_LIMIT} for the curl process", section)
        self.assertIn(f"the one retry and the {F.EIA_OVERLAP_DAYS} days are the atlas's own choices", section)
        # the choice of curl: the owner was asked and left it; no sentence says that it was made without the owner
        for sentence in re.split(r"(?<=[.;:])\s", guide):
            self.assertFalse("curl" in sentence and "without the owner" in sentence, sentence[:200])
        self.assertNotIn("the owner chose curl", guide)
        self.assertNotIn("hist_xls", guide)
        self.assertNotIn("twelve files", guide)
        self.assertNotIn("rebuilds every price series from `raw/`.", guide)
        self.assertIn("rebuilds every price series from `raw/`, the twelve EIA daily series apart", guide)
        self.assertIn("restored from git, never rebuilt", guide)
        self.assertIn("`raw/eia-spot/<file code>.json`", guide)
        self.assertNotIn("raw/eia-spot/<file>.xls", guide)
        self.assertNotIn("of 12 files refused", guide)
        self.assertIn('"<n> of 12 series refused (<the first reason>): <the file codes, comma separated>"', guide)
        self.assertEqual(len(P.EIA), 12)
        # the section that stays: a refusal of the downloader is not worked around, and the exception is named there
        refusal = guide[guide.index("## A site that refuses the downloader"):start]
        self.assertIn("not worked around", refusal)
        self.assertIn("pipeline/common/eia_api.py", refusal)

    def test_the_guide_says_what_the_dry_run_prints_with_the_variable_and_without_it(self):
        from common import eia_api

        args = ["v2/natural-gas/pri/fut/data", "frequency=daily", "data=value", "facets.series=RNGWHHD", "start=2026-11-10"]
        guide = self.text("docs", "UPDATING.md")
        self.assertIn("pipeline/common/eia_api.py --dry-run " + " ".join(args) + "`", guide, "the command of the guide is the one run here")
        marker = "not-a-key-marker"  # a word that cannot be taken for a key
        with mock.patch.dict(os.environ, {eia_api.KEY_VARIABLE: marker}):
            with_it = eia_api.dry_run(args)
        with mock.patch.dict(os.environ):
            os.environ.pop(eia_api.KEY_VARIABLE, None)
            without_it = eia_api.dry_run(args)
        header = f'header = "X-Api-Key: <{eia_api.KEY_VARIABLE}>"'
        self.assertEqual([ln.strip() for ln in with_it if "header" in ln], [header])
        self.assertFalse([ln for ln in with_it if marker in ln])
        self.assertEqual([ln.strip() for ln in without_it if "header" in ln], [f"(no key header: {eia_api.KEY_VARIABLE} is not set)"],
                         "without the variable no header line is printed: one line says so")
        self.assertEqual((with_it[-1], without_it[-1]), ("nothing was sent", "nothing was sent"))
        self.assertIn(f"prints the address and the text that curl would be given (with `{eia_api.KEY_VARIABLE}` set, the header as `{header}`; "
                      "without it, a line saying that no key header would be sent), and sends nothing.", guide)
        self.assertNotIn("would be given, the header as", guide)

    def test_the_readme_and_the_methodology_follow(self):
        import fetch_prices as F

        readme = self.text("README.md")
        self.assertNotIn("12 EIA daily spot-price files", readme)
        self.assertNotIn("twelve files", readme)
        self.assertIn(f"the {len(P.EIA)} EIA daily spot series, read through the EIA's programmatic interface", readme)
        self.assertIn("The EIA daily prices need the variable `EIA_API_KEY`", readme)
        self.assertIn("with curl under its own name and the owner's key", readme)
        methodology = self.text("METHODOLOGY.md")
        bullet = methodology[methodology.index("- Daily prices: EIA spot series"):]
        bullet = bullet[:bullet.index(" - Freight (the")]
        self.assertIn("is computed by the atlas and is not a figure of the EIA", bullet)
        self.assertIn(f"the last {F.EIA_OVERLAP_DAYS} days of the series", bullet)
        self.assertIn(f"a correction older than {F.EIA_OVERLAP_DAYS} days is not picked up", bullet)
        for words in ("3 July", "13 October 2025", "the days up to 15 December 2026 come from the EIA's files, last downloaded on 17 December 2026",
                      'the files whose "Contents" sheet gave a source'):
            self.assertIn(words, bullet)
        # the window moves with the series: only the first readings reach back before the last day read from the EIA's files
        last_of_the_files = date(2026, 12, 15)
        self.assertIn(f"the days up to {last_of_the_files.day} {last_of_the_files:%B %Y} come from the EIA's files", bullet)
        self.assertIn(f"the last {F.EIA_OVERLAP_DAYS} days of the series (at the first readings these reach back before "
                      f"{last_of_the_files.day} {last_of_the_files:%B %Y})", bullet)
        self.assertNotIn("which reach back before", bullet)

        def earliest_start(end):
            return min(start for _, _, starts in F.eia_requests({code: str(end) for code in P.EIA}) for start in starts.values())

        self.assertLess(earliest_start(last_of_the_files), str(last_of_the_files), "the first reading")
        self.assertLess(earliest_start(last_of_the_files + timedelta(days=F.EIA_OVERLAP_DAYS - 1)), str(last_of_the_files))
        self.assertEqual(earliest_start(last_of_the_files + timedelta(days=F.EIA_OVERLAP_DAYS)), str(last_of_the_files),
                         "once the series end that late, a reading no longer reaches back before that day")
        # the days that only the interface carries. The two counts are those of the interface's whole history as it was read on 22 December 2026,
        # which the repository does not hold: the words are held here; the two days of 2026 are absent from the two served series, between days they hold
        self.assertIn("is not added (between their first and last days the twelve series lack from 21 to 1,777 such days each, as the interface was read on "
                      "22 December 2026; those of 2026 are 3 July and 7 September, for Henry Hub and WTI)", bullet)
        self.assertNotIn("is not added (3 July", bullet)
        self.assertEqual(len(P.EIA), 12)
        for sid in ("hh-d", "wti-d"):
            with open(os.path.join(ROOT, "data", "prices", sid + ".json"), encoding="utf-8") as fh:
                days = set(json.load(fh)["d"])
            for absent, before, after in (("2026-07-03", "2026-07-02", "2026-07-06"), ("2026-09-07", "2026-09-04", "2026-09-08")):
                self.assertNotIn(n(absent), days, (sid, absent))
                self.assertTrue({n(before), n(after)} <= days, (sid, absent))
        # what the proof against the raw files compares for these series: nothing from the first day that a window can hold
        first = self.first_day_of_a_window()
        proof = methodology[methodology.index("- Price indices: the 16 indices"):]
        proof = proof[:proof.index(" - **What a price measures.**")]
        self.assertIn("`pipeline/tests/test_prices_raw.py` proves every series of `data/prices/index.json` against its raw file when the workbooks are on disk "
                      "(column found by its header text, unit, first and last value, number of observations and every value; of the twelve EIA daily series, "
                      f"whose workbooks are no longer downloaded, only the unit and the days and values before {first.day} {first:%B %Y}), "
                      "and the data validator checks", proof)
        self.assertNotIn("and every value)", methodology)
        for document in (readme, methodology, self.text("docs", "UPDATING.md"), self.text("NOTICE.md")):
            self.assertNotRegex(document, r"(?i)since 22 December 2026,? the (?:twelve )?(?:EIA daily )?(?:series|prices) (?:are|is) read")
            self.assertNotIn("the owner chose curl", document)

    def test_the_proof_against_the_eia_files_compares_what_the_methodology_and_its_own_head_say(self):
        """The methodology and the head of `test_prices_raw.py` say what that proof compares for the EIA daily series: the unit, and the days and
        values before the first day that a window can hold. Few machines hold the EIA's files, so the proof's own method is run here on sheets made
        from the served series: as they are it passes; what the sentence leaves out may differ; what it names may not."""
        import xlrd

        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import test_prices_raw as T

        first = self.first_day_of_a_window()
        said = f"only the unit and the days and values before {first.day} {first:%B %Y}"
        self.assertEqual(said, "only the unit and the days and values before 10 November 2026")
        self.assertIn(f"of the twelve EIA daily series, whose workbooks are no longer downloaded, {said})", self.text("METHODOLOGY.md"))
        self.assertIn(f"Of the twelve EIA daily series, whose files are no longer downloaded, it compares {said} ", " ".join(T.__doc__.split()))
        self.assertEqual(len(T.EIA_FILES), 12)
        self.assertEqual(sorted((code, sid) for sid, (code, _, _) in T.EIA_FILES.items()), sorted((code, entry[0]) for code, entry in P.EIA.items()))
        codes = {code: (sid, unit_text) for sid, (code, unit_text, _) in T.EIA_FILES.items()}
        day_zero = date(1899, 12, 30)  # the day that the dates of an .xls sheet are counted from

        def served(sid):
            with open(os.path.join(ROOT, "data", "prices", sid + ".json"), encoding="utf-8") as fh:
                doc = json.load(fh)
            return dict(zip(doc["d"], doc["v"]))

        def proof(only=None, change=lambda points: points, unit=None):
            """The proof's method on sheets that hold `change(the served days and values)`; returns what it printed."""
            def workbook(path):
                sid, unit_text = codes[os.path.basename(path)[:-len(".xls")]]
                rows = [["", ""], ["Sourcekey", ""], ["Date", f"{sid} ({unit or unit_text})"]]
                rows += [[float((EPOCH + timedelta(days=d) - day_zero).days), v] for d, v in sorted(change(served(sid)).items())]
                sheet = mock.Mock(nrows=len(rows), row_values=lambda i: rows[i])
                return mock.Mock(sheet_by_name=lambda name: {"Data 1": sheet}[name])

            files = {sid: T.EIA_FILES[sid] for sid in only} if only else T.EIA_FILES
            printed = io.StringIO()
            with mock.patch.object(xlrd, "open_workbook", workbook), mock.patch.object(T, "EIA_FILES", files), contextlib.redirect_stderr(printed):
                T.EiaDaily("test_every_daily_series_is_its_file").test_every_daily_series_is_its_file()
            return printed.getvalue()

        def another_value(d):
            return lambda points: {**points, d: round(points[d] + 1, 3)}

        def without(d):
            return lambda points: {k: v for k, v in points.items() if k != d}

        self.assertEqual(proof(), "", "sheets that hold the served series: the twelve pass and nothing is printed")
        days = sorted(served("brent-d"))
        inside, before = n(str(first)), max(d for d in days if d < n(str(first)))
        self.assertIn(inside, days, "the first day that a window can hold is a day of the series: the two days tried here are on either side of the limit")
        # what the sentence leaves out: from that day on a value or a day may differ, and so may the last value and the number of observations
        self.assertIn(f"1 days differ from {first} on", proof(["brent-d"], another_value(inside)))
        self.assertIn(f"1 days differ from {first} on", proof(["brent-d"], without(inside)))
        self.assertIn("brent-d: the data hold 1 later days than the raw file; 0 days differ", proof(["brent-d"], without(days[-1])))
        # what it names: the unit, and every day and every value before that day
        for what, given in (("a value of the day before", {"change": another_value(before)}), ("the day before", {"change": without(before)}),
                            ("the first value", {"change": another_value(days[0])}), ("the first day", {"change": without(days[0])}),
                            ("the unit", {"unit": "Dollars per Tonne"})):
            with self.assertRaises(AssertionError, msg=what):
                proof(["brent-d"], **given)

    def test_no_program_of_the_prices_and_no_workflow_names_the_files_that_were_downloaded(self):
        for folder, ending in ((os.path.join(ROOT, "pipeline", "prices"), ".py"), (os.path.join(ROOT, ".github", "workflows"), ".yml")):
            names = sorted(name for name in os.listdir(folder) if name.endswith(ending))
            self.assertTrue(names)
            for name in names:
                with open(os.path.join(folder, name), encoding="utf-8") as fh:
                    self.assertNotIn("hist_xls", fh.read(), name)
        with open(os.path.join(ROOT, "pipeline", "common", "fetch.py"), encoding="utf-8") as fh:
            downloader = " ".join(fh.read().split())
        self.assertIn("every update script downloads through this module", downloader)
        self.assertIn("A site that refuses this client is not worked around", downloader)
        self.assertIn("common/eia_api.py", downloader)
        self.assertIn("a refusal of curl is not worked around either", downloader)
        self.assertIn('USER_AGENT = "data-update-script/1.0 (python-requests)"', downloader)


if __name__ == "__main__":
    unittest.main()
