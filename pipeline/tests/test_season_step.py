"""The weekly season step: the driver pipeline/season/fetch_season.py and the reader of the grain inspections in it (fgis.run), run against a client
that is a stand-in for the host and a temporary copy of the caches and of the pace files, built from the fixtures of test_season_fgis.py.

What is proved, each on a copy that is compared byte for byte with itself afterwards:
  * a listing whose texts are those of the last reading asks for the listing page and for nothing else (the stand-in client raises if a file is asked for);
  * a changed text asks for that year only: the current year, or a past year on its own changed text; the years of the listing that the caches do not hold
    are never asked for; the next year is asked for when the listing names it, and a 404 for it is "nothing new", not a failure;
  * a week that lives in two files is summed in the pace file; the step gives the bytes that the first load gives;
  * every refusal (a missing column, an HTML page, fewer than half of the rows of the cache, an older latest Thursday, tonnes that disagree with pounds,
    a certificate of another year, a refused host, a reset after the retry, a listing without a year) leaves the three caches and the four pace files
    byte-identical, records the failure of the source and exits 0; a write that fails midway puts the files back;
  * the failure counts are the weekly rule's (three runs in a row), one run that passes counts them from zero;
  * a reader that fails does not stop the next one (a made second reader), and the script never fails.

No date, no count of weeks, years or rows and no size is typed: the day of the run is the fixture's latest Thursday and four days, every other value is
computed from the fixture files by a naive loop. The mutations at the end each break one rule and name the check that must then fail.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_season_step.py"
"""
import contextlib
import datetime
import functools
import io
import json
import os
import re
import runpy
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("tests", "season", ""):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub) if sub else os.path.join(ROOT, "pipeline"))

import fetch_season  # noqa: E402
import fgis  # noqa: E402
import pace  # noqa: E402
from common import fetch, status  # noqa: E402
from test_season_fgis import Case, iso, naive_rows, tree_hashes, write_csv  # noqa: E402

SOURCE = "usda-fgis"
SCRIPT = os.path.join(ROOT, "pipeline", "season", "fetch_season.py")


def other_seconds(text):
    """The listing's text with its seconds changed: the host rewrote the file."""
    return re.sub(r":(\d{2}) ", lambda m: ":%02d " % ((int(m.group(1)) + 1) % 60), text, count=1)


class Host:
    """The stand-in for the module `common.fetch`, as the reader takes it: serves the listing page and the files, and records each request with its keywords."""
    FetchError = fetch.FetchError

    def __init__(self, texts, files):
        self.texts = dict(texts)     # {"2026": the text of the listing}
        self.files = dict(files)     # {2026: path of the file the host serves}
        self.errors = {}             # "listing" or a year -> the message of the FetchError raised for it
        self.page = None             # a page given in place of the listing
        self.calls = []              # (kind, url, keywords)

    def listing_page(self):
        if self.page is not None:
            return self.page
        items = "".join(f"<li><a href='CY{y}.csv'>Export Grain Inspection {y} (last updated {t})</a></li>" for y, t in sorted(self.texts.items(), reverse=True))
        return f"<html><body><ul>{items}</ul></body></html>"

    def get_text(self, url, **kw):
        self.calls.append(("get", url, kw))
        if "listing" in self.errors:
            raise fetch.FetchError(self.errors["listing"])
        return self.listing_page()

    def download(self, url, dest, **kw):
        self.calls.append(("download", url, kw))
        year = int(re.search(r"CY(\d{4})\.csv$", url).group(1))
        if year in self.errors:
            raise fetch.FetchError(self.errors[year])
        if year not in self.files:
            raise fetch.FetchError(f"HTTP 404 for {url}")
        with open(self.files[year], "rb") as src, open(dest, "wb") as out:
            out.write(src.read())
        return os.path.getsize(dest)

    def asked(self):
        return [url for _kind, url, _kw in self.calls]

    def files_asked(self):
        return [url for kind, url, _kw in self.calls if kind == "download"]


def read_bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


def url_of(year):
    return fgis.FILE_URL.format(year=year)


class Step(Case):
    """The caches and the pace files seeded from both files of the fixture, in a temporary folder; a stand-in host that serves the fixture; the status
    files in the temporary folder too (nothing of the tree is written)."""

    def setUp(self):
        super().setUp()
        folder = self.folder("status")
        for name, leaf in (("UPDATES", "updates.json"), ("LOG", "log.jsonl"), ("JOURNAL", "journal.jsonl"), ("DIR", "")):
            patcher = mock.patch.object(status, name, os.path.join(folder, leaf) if leaf else folder)
            patcher.start()
            self.addCleanup(patcher.stop)
        thursdays = sorted(r["Thursday"] for r in self.rows)
        self.day = (datetime.date.fromisoformat(iso(thursdays[-1])) + datetime.timedelta(days=4)).isoformat()
        self.cache_dir, self.out_dir = self.seeded()
        self.host = Host(self.listing, self.files)
        self.latest = max(self.files)
        self.output = ""

    # ------------------------------------------------------------------------------------------------------------------ the means
    def seed(self, years):
        """Caches and pace files built from the files of ``years`` only (two other folders): (cache folder, pace folder)."""
        cache_dir, out_dir = self.folder("cache_part"), self.folder("pace_part")
        cache = self.cache_of(years)
        fgis.write_cache(cache, cache_dir)
        pace.write(pace.build(cache), out_dir)
        return cache_dir, out_dir

    def state(self):
        return {"cache": tree_hashes(self.cache_dir), "pace": tree_hashes(self.out_dir)}

    def leftovers(self):
        return [n for d in (self.cache_dir, self.out_dir) for n in sorted(os.listdir(d)) if n.endswith(".tmp") or ".part" in n]

    def reader(self, host=None, cache_dir=None, out_dir=None):
        return functools.partial(fgis.run, cache_dir=cache_dir or self.cache_dir, out_dir=out_dir or self.out_dir, fetch=host or self.host)

    def go(self, readers=None, host=None):
        """One run of the driver (its main, the day given by the test); returns its exit code, which is always 0."""
        readers = readers or [(SOURCE, self.reader(host))]
        out = io.StringIO()
        with mock.patch.object(fetch_season, "READERS", readers), mock.patch.object(fetch_season, "today", lambda: self.day), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = fetch_season.main([])
        self.output = out.getvalue()
        self.assertEqual(code, 0)
        return code

    def row(self, source=SOURCE):
        return status.get(source)

    def change(self, year):
        self.host.texts[str(year)] = other_seconds(self.host.texts[str(year)])

    def newer_file(self, year, name="newer"):
        """A file for ``year``: its file with one more Thursday, the rows of its latest Thursday seven days later."""
        rows = naive_rows(self.files[year])
        last = max(r["Thursday"] for r in rows)
        week = datetime.timedelta(days=7)

        def later(day):
            return (datetime.datetime.strptime(day, "%Y%m%d").date() + week).strftime("%Y%m%d")

        extra = []
        for r in rows:
            if r["Thursday"] == last:
                n = dict(r)
                n["Thursday"], n["Cert Date"] = later(last), later(r["Cert Date"])
                self.assertEqual(n["Cert Date"][:4], str(year), "the made week stays in the file's year")
                extra.append(n)
        path = os.path.join(self.folder("host"), f"{name}{year}.csv")
        write_csv(path, rows + extra, self.header)
        return path, iso(later(last))

    def changed_rows(self, year, keep=None, edit=None, add=None, header=None, name="made"):
        """A file for ``year`` made from the rows of its file: ``keep(row)`` filters, ``edit(row)`` returns a changed copy, ``add`` is a list of rows."""
        rows = [dict(r) for r in naive_rows(self.files[year]) if keep is None or keep(r)]
        rows = [edit(r) if edit else r for r in rows] + list(add or [])
        path = os.path.join(self.folder("host"), f"{name}{year}.csv")
        write_csv(path, rows, header or self.header)
        return path

    def assert_kept(self, before, message=""):
        self.assertEqual(self.state(), before, message or "the three caches and the four pace files are byte-identical")
        self.assertEqual(self.leftovers(), [], "no temporary file is left")

    def assert_failed(self, text, count=1):
        row = self.row()
        self.assertEqual(row["consecutive_failures"], count)
        self.assertIn(text, row["last_error"])
        self.assertIn("failed", self.output)

    # ------------------------------------------------------------------------------------------------------------------ an unchanged week
    def check_an_unchanged_listing_downloads_nothing(self):
        def never(url, dest, **kw):
            raise AssertionError("a file was asked for: " + url)
        self.host.download = never
        before = self.state()
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING])
        self.assert_kept(before)
        row = self.row()
        self.assertEqual((row["consecutive_failures"], row["last_error"]), (0, None), row)
        cache = fgis.load_cache(self.cache_dir)
        self.assertEqual(row["records"], len(cache.weekly))
        self.assertEqual(row["data_to"], cache.meta["through"])
        self.assertTrue(row["last_success"])

    def test_an_unchanged_listing_asks_for_the_listing_page_and_nothing_else(self):
        self.check_an_unchanged_listing_downloads_nothing()
        self.assertIn("unchanged", self.output)

    def test_the_years_of_the_listing_that_the_caches_do_not_hold_are_never_asked_for(self):
        held = {str(y) for y in self.files}
        others = [y for y in self.host.texts if y not in held and int(y) < self.latest]
        self.assertTrue(others, "the listing of the fixture goes back before the files of the cache")
        for y in others:
            self.change(y)
        before = self.state()
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING])
        self.assert_kept(before)

    def test_a_second_run_after_a_changed_text_moves_no_byte(self):
        path, _day = self.newer_file(self.latest)
        self.host.files[self.latest] = path
        self.change(self.latest)
        self.go()
        after_first = self.state()
        self.host.calls.clear()
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING], "the texts are now those of the last reading")
        self.assert_kept(after_first)

    # ------------------------------------------------------------------------------------------------------------------ what is asked for
    def test_a_changed_text_for_the_current_year_downloads_that_year_only(self):
        path, thursday = self.newer_file(self.latest)
        self.host.files[self.latest] = path
        self.change(self.latest)
        before = self.state()
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING, url_of(self.latest)])
        row = self.row()
        self.assertEqual(row["data_to"], thursday)
        self.assertEqual(row["consecutive_failures"], 0)
        cache = fgis.load_cache(self.cache_dir)
        self.assertEqual(cache.meta["through"], thursday)
        self.assertEqual(cache.meta["read"], self.day, "the day of the reading is the one the driver gave")
        self.assertEqual(cache.meta["listed"][str(self.latest)], self.host.texts[str(self.latest)])
        past = min(self.files)
        self.assertEqual([r for r in cache.weekly if r[0] == past], [r for r in self.cache_of().weekly if r[0] == past], "no other year moves")
        self.assertNotEqual(self.state(), before)
        self.assertEqual(self.leftovers(), [])
        self.assertIn("CY%d.csv" % self.latest, row_note(self))

    def test_a_stub_file_smaller_than_the_floor_is_refused_by_the_shared_downloader(self):
        """The real `fetch.download` runs, with its connection replaced by an answer that is the first two lines of a year's file: a stub, far below the floor."""
        with open(self.files[self.latest], "rb") as fh:
            stub = b"".join(fh.readlines()[:2])
        self.assertLess(len(stub), fgis.MIN_FILE_BYTES, "the stub is smaller than the floor of the step")

        class Answer:
            status_code = 200
            headers = {"Content-Type": "text/csv"}

            def iter_content(self, _size):
                yield stub

            def close(self):
                pass

        calls = self.host.calls

        def download(url, dest, **kw):
            calls.append(("download", url, kw))
            return fetch.download(url, dest, **kw)

        self.host.download = download
        self.change(self.latest)
        before = self.state()
        with mock.patch.object(fetch, "request", lambda *a, **k: Answer()):
            self.go()
        self.assert_kept(before)
        self.assert_failed("file too small")
        self.assertEqual(self.host.files_asked(), [url_of(self.latest)])

    def test_the_bytes_written_are_those_of_the_first_load(self):
        path, _thursday = self.newer_file(self.latest)
        self.host.files[self.latest] = path
        self.change(self.latest)
        self.go()
        self.files[self.latest] = path
        self.listing[str(self.latest)] = self.host.texts[str(self.latest)]
        expected_cache, expected_pace = self.folder("first_cache"), self.folder("first_pace")
        cache = fgis.empty_cache()
        for cy in sorted(self.files):
            problems, cache = fgis.accept_year(cache, cy, self.files[cy], self.listing, self.day)
            self.assertEqual(problems, [])
        fgis.write_cache(cache, expected_cache)
        pace.write(pace.build(cache), expected_pace)
        self.assertEqual(self.state(), {"cache": tree_hashes(expected_cache), "pace": tree_hashes(expected_pace)},
                         "the three caches and the four pace files are those that a first load on that day gives")

    def test_a_past_year_is_read_again_only_on_its_own_changed_text(self):
        past = min(self.files)
        self.assertLess(past, self.latest)
        self.change(past)
        before = self.state()
        docs_before = {}
        for page, _g, _m in pace.PAGES:
            with open(os.path.join(self.out_dir, page + ".json"), encoding="utf-8") as fh:
                docs_before[page] = json.load(fh)
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING, url_of(past)])
        after = self.state()
        for page, _g, _m in pace.PAGES:
            with open(os.path.join(self.out_dir, page + ".json"), encoding="utf-8") as fh:
                now = json.load(fh)
            self.assertEqual(now["read"], self.day)
            self.assertEqual({k: v for k, v in now.items() if k != "read"}, {k: v for k, v in docs_before[page].items() if k != "read"},
                             "the same rows give the same pace files, the day of the reading apart")
        self.assertEqual({k: v for k, v in after["cache"].items() if k != fgis.META_NAME}, {k: v for k, v in before["cache"].items() if k != fgis.META_NAME})
        self.assertNotEqual(after["cache"][fgis.META_NAME], before["cache"][fgis.META_NAME], "the meta file holds the new text")
        self.assertEqual(self.row()["consecutive_failures"], 0)

    def test_two_changed_texts_ask_for_each_file_once_in_ascending_order(self):
        for y in self.files:
            self.change(y)
        self.go()
        self.assertEqual(self.host.files_asked(), [url_of(y) for y in sorted(self.files)])
        self.assertEqual(self.host.asked()[0], fgis.LISTING)
        self.assertEqual(self.row()["consecutive_failures"], 0)

    def test_the_next_year_is_read_when_the_listing_names_it_and_a_week_in_two_files_is_summed(self):
        first, second = sorted(self.files)[:2]
        cache_dir, out_dir = self.seed([first])
        self.assertEqual(fgis.latest_year(fgis.load_cache(cache_dir).meta), first)
        self.go([(SOURCE, self.reader(cache_dir=cache_dir, out_dir=out_dir))])
        self.assertEqual(self.host.asked(), [fgis.LISTING, url_of(second)], "the older year is not asked for: its text is unchanged")
        cache = fgis.load_cache(cache_dir)
        self.assertEqual(sorted({r[0] for r in cache.weekly}), [first, second])
        shared = sorted({iso(r["Thursday"]) for r in naive_rows(self.files[first])} & {iso(r["Thursday"]) for r in naive_rows(self.files[second])})
        self.assertTrue(shared, "the fixture holds a Thursday that lives in two files")
        checked = 0
        for thursday in shared:
            for page, grain, _m in pace.PAGES:
                with open(os.path.join(out_dir, page + ".json"), encoding="utf-8") as fh:
                    doc = json.load(fh)
                for year in doc["my"]:
                    first_day = datetime.date.fromisoformat(year["first"])
                    i = (datetime.date.fromisoformat(thursday) - first_day).days // 7
                    if not 0 <= i < len(year["w"]):
                        continue
                    both = [float(r["Metric Ton"]) for cy in (first, second) for r in naive_rows(self.files[cy])
                            if iso(r["Thursday"]) == thursday and r["Grain"].strip().upper() == grain and r["MKT YR"].strip() == year["k"]]
                    self.assertEqual(year["w"][i], round(sum(both) / 1000, 1), (page, thursday, year["k"]))
                    checked += len(both) > 1
        self.assertTrue(checked, "at least one week of the pace files is the sum of rows of both files")

    def check_a_missing_next_year_file_is_nothing_new(self):
        nxt = self.latest + 1
        self.host.texts[str(nxt)] = other_seconds(self.host.texts[str(self.latest)])
        before = self.state()
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING, url_of(nxt)])
        self.assert_kept(before)
        row = self.row()
        self.assertEqual((row["consecutive_failures"], row["last_error"]), (0, None), row)
        self.assertIn("404", self.output)
        self.assertIn("nothing new", self.output)
        self.assertEqual(row["data_to"], fgis.load_cache(self.cache_dir).meta["through"])

    def test_a_missing_next_year_file_is_nothing_new_and_no_failure(self):
        self.check_a_missing_next_year_file_is_nothing_new()

    def test_a_404_does_not_hold_back_the_other_year_of_the_same_run(self):
        nxt = self.latest + 1
        self.host.texts[str(nxt)] = other_seconds(self.host.texts[str(self.latest)])
        path, thursday = self.newer_file(self.latest)
        self.host.files[self.latest] = path
        self.change(self.latest)
        self.go()
        self.assertEqual(self.host.files_asked(), [url_of(self.latest), url_of(nxt)])
        row = self.row()
        self.assertEqual((row["consecutive_failures"], row["data_to"]), (0, thursday))
        self.assertIn("nothing new", row_note(self) + self.output)

    def test_a_year_missing_between_the_cache_and_the_listing_is_refused_before_a_file_is_asked_for(self):
        far = self.latest + 2
        self.host.texts[str(far)] = other_seconds(self.host.texts[str(self.latest)])
        before = self.state()
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING])
        self.assert_kept(before)
        self.assert_failed("a year missing")

    def test_the_requests_keep_the_pause_the_size_floor_and_one_retry(self):
        self.change(self.latest)
        self.host.files[self.latest] = self.newer_file(self.latest)[0]
        self.go()
        self.assertEqual(len(self.host.calls), 2)
        for kind, url, kw in self.host.calls:
            self.assertGreaterEqual(kw["min_interval"], 3.0, url)
            self.assertEqual(kw["attempts"], fgis.ATTEMPTS)
        self.assertLessEqual(fgis.ATTEMPTS, 2, "one retry after a refusal, then stop")
        kw = self.host.calls[1][2]
        self.assertEqual((kw["kind"], kw["min_bytes"], kw["resume"]), ("csv", fgis.MIN_FILE_BYTES, True))
        self.assertLess(fgis.MIN_FILE_BYTES, 1_000_000, "the file of a new year that has a few days is not a failure")

    # ------------------------------------------------------------------------------------------------------------------ refusals
    def refusal(self, label, path, text):
        """A year whose text changed and whose file the host gives as ``path``: nothing moves, the failure is recorded, the exit code is 0."""
        self.host.files[self.latest] = path
        self.change(self.latest)
        before = self.state()
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING, url_of(self.latest)], label)
        self.assert_kept(before, label)
        self.assert_failed(text)

    def refusals(self):
        """(label, file, the text the recorded error holds)."""
        year = self.latest
        rows = naive_rows(self.files[year])
        first = min(r["Thursday"] for r in rows)
        last = max(r["Thursday"] for r in rows)
        out = []
        without = [h for h in self.header if h != "Metric Ton"]
        out.append(("a missing column", self.changed_rows(year, header=without, name="nocol"), "lacks the column 'Metric Ton'"))
        html = os.path.join(self.folder("host"), "page.csv")
        with open(html, "w", encoding="utf-8") as fh:
            fh.write("<html><head></head><body>Service unavailable</body></html>")
        out.append(("an HTML page", html, "HTML page"))
        out.append(("less than half of the rows", self.changed_rows(year, keep=lambda r: r["Thursday"] == first, name="few"), "fewer than half"))
        out.append(("an older latest Thursday", self.changed_rows(year, keep=lambda r: r["Thursday"] != last, name="older"), "is earlier than the cache's"))

        def tripled(r):
            n = dict(r)
            n["Metric Ton"] = str(int(float(r["Metric Ton"])) * 3)
            return n
        out.append(("tonnes against pounds", self.changed_rows(year, edit=tripled, name="tonnes"), "tonnes of the file"))
        other = dict(rows[0])
        other["Cert Date"] = "%d%s" % (year - 1, other["Cert Date"][4:])
        out.append(("a certificate of another year", self.changed_rows(year, add=[other], name="cert"), "holds certificates dated in"))
        return out

    def check_each_refusal_leaves_the_files_as_they_were(self):
        before = self.state()
        for label, path, text in self.refusals():
            self.host.calls.clear()
            self.host.texts[str(self.latest)] = self.listing[str(self.latest)]
            self.setUp_status_clean()
            self.refusal(label, path, text)
            self.assertEqual(self.state(), before)

    def setUp_status_clean(self):
        for path in (status.UPDATES, status.LOG):
            if os.path.exists(path):
                os.remove(path)

    def test_each_refusal_leaves_the_files_as_they_were_records_the_failure_and_exits_0(self):
        self.check_each_refusal_leaves_the_files_as_they_were()

    def test_a_refused_file_does_not_set_the_data_to_back(self):
        before = self.row()
        label, path, text = self.refusals()[1]
        self.refusal(label, path, text)
        self.assertEqual(self.row()["data_to"], before.get("data_to"))

    def check_a_refused_second_file_leaves_the_first_unwritten(self):
        """Two years change: the first (ascending) is a good file, the second is refused: the caches and the pace files are as before."""
        past = min(self.files)
        self.assertLess(past, self.latest)
        self.change(past)
        self.host.files[past] = self.files[past]
        html = os.path.join(self.folder("host"), "page.csv")
        with open(html, "w", encoding="utf-8") as fh:
            fh.write("<html><body>x</body></html>")
        self.host.files[self.latest] = html
        self.change(self.latest)
        before = self.state()
        self.go()
        self.assertEqual(self.host.files_asked(), [url_of(past), url_of(self.latest)])
        self.assert_kept(before, "nothing is written before every file of the run is judged")
        self.assert_failed("HTML page")

    def test_a_refused_second_file_leaves_the_first_unwritten(self):
        self.check_a_refused_second_file_leaves_the_first_unwritten()

    def test_the_failures_of_the_host_leave_the_files_as_they_were_and_are_recorded(self):
        cases = [("a refused host", "listing", "HTTP 403 for " + fgis.LISTING, "the listing page could not be read"),
                 ("a reset on the listing", "listing", "connection reset after the retry", "the listing page could not be read"),
                 ("a refused file", self.latest, "HTTP 403 for " + url_of(self.latest), "could not be downloaded"),
                 ("a server error", self.latest, "HTTP 503 for " + url_of(self.latest), "could not be downloaded"),
                 ("a reset on the file", self.latest, "connection reset after the retry", "could not be downloaded")]
        before = self.state()
        for label, key, message, expect in cases:
            self.host.errors = {key: message}
            self.host.calls.clear()
            self.setUp_status_clean()
            self.change(self.latest)
            self.go()
            self.assert_kept(before, label)
            self.assert_failed(expect)
            self.assertEqual(self.host.asked(), [fgis.LISTING] + ([] if key == "listing" else [url_of(self.latest)]), label)
            self.host.texts[str(self.latest)] = self.listing[str(self.latest)]

    def test_a_listing_page_without_a_year_is_a_failure_and_nothing_else_is_asked_for(self):
        before = self.state()
        for page in ("", "<html><body>Service unavailable</body></html>", "<ul><li><a href='notes.csv'>notes</a></li></ul>"):
            self.host.page = page
            self.host.calls.clear()
            self.setUp_status_clean()
            self.go()
            self.assertEqual(self.host.asked(), [fgis.LISTING])
            self.assert_kept(before)
            self.assert_failed("names no year file")

    def test_a_listing_that_lacks_a_year_of_the_cache_asks_for_nothing_of_it(self):
        del self.host.texts[str(min(self.files))]
        before = self.state()
        self.go()
        self.assertEqual(self.host.asked(), [fgis.LISTING])
        self.assert_kept(before)
        self.assertEqual(self.row()["consecutive_failures"], 0)

    def check_a_write_that_fails_midway_puts_the_files_back(self):
        """The last pace file cannot be replaced (a folder stands in its place): the files moved before it are put back."""
        path, _thursday = self.newer_file(self.latest)
        self.host.files[self.latest] = path
        self.change(self.latest)
        last = os.path.join(self.out_dir, pace.PAGES[-1][0] + ".json")
        os.remove(last)
        os.mkdir(last)
        names = [(d, n) for d in (self.cache_dir, self.out_dir) for n in sorted(os.listdir(d)) if os.path.isfile(os.path.join(d, n))]
        before = {k: read_bytes(os.path.join(*k)) for k in names}
        self.go()
        self.assertEqual({k: read_bytes(os.path.join(*k)) for k in names}, before, "every file moved before the failure is put back")
        self.assertTrue(os.path.isdir(last))
        self.assertEqual(self.leftovers(), [])
        self.assertEqual(self.row()["consecutive_failures"], 1)

    def test_a_write_that_fails_midway_puts_the_files_back_and_records_the_failure(self):
        self.check_a_write_that_fails_midway_puts_the_files_back()

    def test_a_write_into_empty_folders_that_fails_leaves_them_empty(self):
        cache = self.cache_of()
        docs = pace.build(cache)
        cache_dir, out_dir = self.folder("new_cache"), self.folder("new_pace")
        os.mkdir(os.path.join(out_dir, pace.PAGES[-1][0] + ".json"))
        with self.assertRaises(OSError):
            fgis.commit(cache, docs, cache_dir, out_dir)
        self.assertEqual(sorted(os.listdir(cache_dir)), [], "a file that did not exist before is removed again")
        self.assertEqual(sorted(os.listdir(out_dir)), [pace.PAGES[-1][0] + ".json"])

    def test_a_temporary_file_left_by_a_stopped_step_is_removed_at_the_next_run(self):
        stale = [os.path.join(self.cache_dir, fgis.WEEKLY_NAME + ".tmp"), os.path.join(self.out_dir, pace.PAGES[0][0] + ".json.tmp")]
        for p in stale:
            with open(p, "w") as fh:
                fh.write("half")
        before = {"cache": tree_hashes(self.cache_dir), "pace": tree_hashes(self.out_dir)}
        self.go()
        self.assertEqual(self.leftovers(), [])
        self.assertEqual(self.state(), {"cache": {k: v for k, v in before["cache"].items() if not k.endswith(".tmp")},
                                        "pace": {k: v for k, v in before["pace"].items() if not k.endswith(".tmp")}})

    def test_the_caches_are_required_for_the_weekly_step(self):
        empty_cache, empty_pace = self.folder("empty_cache"), self.folder("empty_pace")
        self.go([(SOURCE, self.reader(cache_dir=empty_cache, out_dir=empty_pace))])
        self.assertEqual(self.host.asked(), [], "nothing is asked for when there is nothing to compare with")
        self.assert_failed("first load")
        self.assertEqual(os.listdir(empty_cache), [])

    # ------------------------------------------------------------------------------------------------------------------ the counts
    def test_the_failure_counts_are_the_weekly_rule_and_a_good_run_counts_from_zero(self):
        self.assertEqual(status.ALERT_AFTER, 3)
        self.host.errors = {"listing": "HTTP 503 for " + fgis.LISTING}
        for n in range(1, status.ALERT_AFTER + 1):
            self.go()
            self.assertEqual(self.row()["consecutive_failures"], n)
            self.assertEqual(self.row()["alert_after"], status.ALERT_AFTER)
            self.assertEqual(SOURCE in status.failing(), n >= status.ALERT_AFTER, n)
        kept = self.row()["data_to"]
        self.host.errors = {}
        self.go()
        row = self.row()
        self.assertEqual((row["consecutive_failures"], row["last_error"]), (0, None))
        self.assertNotIn(SOURCE, status.failing())
        self.assertEqual(row["data_to"], fgis.load_cache(self.cache_dir).meta["through"])
        self.assertTrue(kept is None or kept == row["data_to"], "a failed run kept the figures of the last good one")

    def test_a_failed_run_keeps_the_last_good_figures(self):
        self.go()
        good = self.row()
        self.host.errors = {"listing": "HTTP 503 for " + fgis.LISTING}
        self.go()
        row = self.row()
        for key in ("records", "data_to", "last_success"):
            self.assertEqual(row[key], good[key], key)
        self.assertEqual(row["consecutive_failures"], 1)

    # ------------------------------------------------------------------------------------------------------------------ the driver
    def test_a_reader_that_fails_does_not_stop_the_next_one(self):
        ran = []

        def broken(stage, day):
            ran.append(("broken", stage, day))
            raise fgis.SeasonError("a refusal of the first reader")

        def second(stage, day):
            ran.append(("second", stage, day))
            return {"records": 7, "data_to": "2000-01-06", "note": "made", "changed": True}

        def odd(stage, day):
            ran.append(("odd", stage, day))
            raise ValueError("not a refusal")

        self.go([("made-first", broken), ("made-odd", odd), ("made-second", second)])
        self.assertEqual([r[0] for r in ran], ["broken", "odd", "second"])
        self.assertEqual({r[2] for r in ran}, {self.day}, "the driver gives the day to each reader")
        self.assertEqual(len({r[1] for r in ran}), 3, "each reader has its own folder")
        self.assertEqual(self.row("made-first")["last_error"], "a refusal of the first reader")
        self.assertEqual(self.row("made-odd")["last_error"], "unexpected ValueError: not a refusal")
        self.assertEqual(self.row("made-second")["consecutive_failures"], 0)
        self.assertEqual(self.row("made-second")["records"], 7)

    def check_the_step_does_not_raise_when_a_reader_does(self):
        def broken(stage, day):
            raise RuntimeError("the reader stops")
        self.go([("made-first", broken), (SOURCE, self.reader())])
        self.assertEqual(self.row("made-first")["consecutive_failures"], 1)
        self.assertEqual(self.row()["consecutive_failures"], 0, "the next reader ran")

    def test_the_step_does_not_raise_when_a_reader_does(self):
        self.check_the_step_does_not_raise_when_a_reader_does()

    def test_a_reader_that_does_not_even_return_what_it_should_is_a_failure_of_its_source_only(self):
        self.go([("made-first", lambda stage, day: {"records": 1}), (SOURCE, self.reader())])
        self.assertEqual(self.row("made-first")["consecutive_failures"], 1)
        self.assertEqual(self.row()["consecutive_failures"], 0)

    def test_the_stage_of_a_reader_is_a_folder_of_its_own_and_is_gone_after_the_run(self):
        seen = []

        def reader(stage, day):
            os.makedirs(stage, exist_ok=True)
            with open(os.path.join(stage, "x"), "w") as fh:
                fh.write("x")
            seen.append(stage)
            return {"records": 1, "data_to": day, "note": "made", "changed": False}

        self.go([("made", reader)])
        self.assertTrue(seen and not os.path.exists(seen[0]))

    def test_the_pause_between_requests_is_raised_for_the_run_and_put_back_after_it(self):
        before = fetch.MIN_INTERVAL
        seen = []

        def reader(stage, day):
            seen.append(fetch.MIN_INTERVAL)
            raise RuntimeError("stop")

        self.go([("made", reader)])
        self.assertEqual(seen, [max(before, fetch_season.MIN_INTERVAL)])
        self.assertGreaterEqual(seen[0], 3.0)
        self.assertEqual(fetch.MIN_INTERVAL, before)

    def test_the_day_of_the_run_is_the_utc_day_of_the_clock(self):
        a = datetime.datetime.now(datetime.timezone.utc).date()
        got = fetch_season.today()
        b = datetime.datetime.now(datetime.timezone.utc).date()
        self.assertRegex(got, r"^\d{4}-\d{2}-\d{2}$")
        self.assertIn(got, (a.isoformat(), b.isoformat()))

    def test_the_dry_run_names_the_most_it_can_ask_for_and_asks_for_nothing(self):
        def never(*a, **k):
            raise AssertionError("a request or a record in a dry run")
        before = self.state()
        out = io.StringIO()
        with mock.patch.object(fgis, "CACHE_DIR", self.cache_dir), mock.patch.object(fetch, "get_text", never), \
                mock.patch.object(fetch, "download", never), mock.patch.object(fetch, "request", never, create=True), \
                mock.patch.object(status, "record_success", never), mock.patch.object(status, "record_failure", never), \
                contextlib.redirect_stdout(out):
            code = fetch_season.main(["--dry-run"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        listed = fgis.load_cache(self.cache_dir).meta["listed"]
        self.assertIn(SOURCE, text)
        self.assertEqual(int(re.search(r"at most (\d+) requests", text).group(1)), len(listed) + 2, "the listing, a file for each year of the cache, one for the next year")
        self.assertRegex(text, r"at least 3 s apart")
        self.assertIn("robots file is not asked for", text)
        self.assert_kept(before)
        self.assertFalse(os.path.exists(status.UPDATES))

    def test_run_as_a_script_with_the_network_cut_the_step_records_the_failure_and_exits_0(self):
        cut = mock.Mock(side_effect=fetch.FetchError("connection reset"))
        out = io.StringIO()
        before = self.state()
        interval = fetch.MIN_INTERVAL
        with mock.patch.object(fgis, "CACHE_DIR", self.cache_dir), mock.patch.object(pace, "OUT_DIR", self.out_dir), \
                mock.patch.object(fetch, "get_text", cut), mock.patch.object(fetch, "download", cut), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            with mock.patch.object(sys, "argv", [SCRIPT]), self.assertRaises(SystemExit) as raised:
                runpy.run_path(SCRIPT, run_name="__main__")
        self.assertEqual(raised.exception.code, 0)
        self.assert_kept(before)
        self.assertEqual(self.row()["consecutive_failures"], 1)
        self.assertIn("the listing page could not be read", self.row()["last_error"])
        self.assertIn("done", out.getvalue())
        self.assertEqual(fetch.MIN_INTERVAL, interval)

    def test_run_as_a_script_the_step_exits_0_whatever_the_driver_itself_does(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(tempfile, "TemporaryDirectory", side_effect=RuntimeError("the folder")), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with mock.patch.object(sys, "argv", [SCRIPT]), self.assertRaises(SystemExit) as raised:
                runpy.run_path(SCRIPT, run_name="__main__")
        self.assertEqual(raised.exception.code, 0)
        self.assertIn("RuntimeError", err.getvalue())

    def test_the_reader_of_the_step_is_a_registered_and_tracked_source(self):
        ids = [source for source, _reader in fetch_season.READERS]
        self.assertEqual(len(ids), len(set(ids)), "one line for each reader")
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as fh:
            registry = {s["id"] for s in json.load(fh)}
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))
        try:
            import staleness
        finally:
            sys.path.pop(0)
        for source in ids:
            self.assertIn(source, registry)
            self.assertIn(source, staleness.TRACKED)
            self.assertTrue(callable(getattr(dict(fetch_season.READERS)[source], "plan", None)), "a reader names what it would ask for")

    def test_the_grain_inspections_are_a_daily_series_read_every_week(self):
        """The Python table and web/src/lib/status.ts say the same: kept apart from the loop above, since a later reader may have another kind."""
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))
        try:
            import staleness
        finally:
            sys.path.pop(0)
        self.assertEqual(staleness.TRACKED[SOURCE], ("day", staleness.WEEKLY))

    def test_the_lists_of_what_the_weekly_job_reads_name_the_grain_inspections(self):
        """Mutation: take the inspections out of the first paragraph of the Data freshness tab of the About window, or out of the bullet of the weekly prices
        job in the update schedule of DATA_SOURCES.md. Both lists are read where they stand and say what the job's step reads (the step is a reader of the table above)."""
        def flat(text):
            return " ".join(text.split())
        with open(os.path.join(ROOT, "web", "src", "components", "AboutDialog.tsx"), encoding="utf-8") as fh:
            about = flat(fh.read())
        start = about.index("Scheduled jobs check each source and rebuild the data:")
        paragraph = about[start:about.index("</p>", start)]
        self.assertIn("prices, the US grain export inspections, chokepoint traffic and port traffic every week", paragraph)
        with open(os.path.join(ROOT, "DATA_SOURCES.md"), encoding="utf-8") as fh:
            text = fh.read()
        start = text.index("- `update-prices.yml`, weekly:")
        bullet = flat(text[start:text.index("\n- `", start + 4)])
        for words in ("World Bank Pink Sheet", "the monthly euro reference rates of the European Central Bank",
                      "as a step of its own, the weekly export grain inspections of the USDA's Federal Grain Inspection Service",
                      "a year's file only when its \"last updated\" text changed"):
            self.assertIn(words, bullet)
        self.assertIn(SOURCE, [source for source, _reader in fetch_season.READERS])


def row_note(case):
    """The note the driver printed for the source."""
    m = re.search(re.escape(SOURCE) + r": (.*) \(data to", case.output)
    return m.group(1) if m else case.output


class Mutations(unittest.TestCase):
    """Each mutation breaks one rule and must make the named check fail: the check is run with the rule broken and must raise."""

    def must_fail(self, check, target, replacement):
        with mock.patch.object(target[0], target[1], replacement):
            with self.assertRaises(Exception, msg=f"{check.__name__} still passes with {target[1]} broken"):
                check()

    def instance(self, name):
        case = Step(name)
        case.setUp()
        self.addCleanup(case.tearDown)
        return case

    def test_writing_the_cache_before_the_checks_fails_the_refused_second_file_check(self):
        case = self.instance("check_a_refused_second_file_leaves_the_first_unwritten")
        real = fgis.accept_year

        def early(cache, cy, path, listing, read, size=None):
            problems, new = real(cache, cy, path, listing, read, size)
            if not problems:
                fgis.write_cache(new, case.cache_dir)
            return problems, new

        self.must_fail(case.check_a_refused_second_file_leaves_the_first_unwritten, (fgis, "accept_year"), early)

    def test_downloading_a_year_whose_text_is_unchanged_fails_the_unchanged_listing_check(self):
        def every_year(meta, listing):
            return sorted(int(y) for y in listing if y in meta.get("listed", {}))
        case = self.instance("check_an_unchanged_listing_downloads_nothing")
        self.must_fail(case.check_an_unchanged_listing_downloads_nothing, (fgis, "years_to_read"), every_year)

    def test_counting_a_404_of_the_next_year_as_a_failure_fails_the_missing_file_check(self):
        case = self.instance("check_a_missing_next_year_file_is_nothing_new")
        self.must_fail(case.check_a_missing_next_year_file_is_nothing_new, (fgis, "is_not_found"), lambda error: False)

    def test_the_step_raising_fails_the_check_that_a_reader_may_raise(self):
        def unguarded(source, reader, stage, day):
            out = reader(os.path.join(stage, source), day)
            status.record_success(source, records=out["records"], data_to=out["data_to"], note=out["note"])
            return True
        case = self.instance("check_the_step_does_not_raise_when_a_reader_does")
        self.must_fail(case.check_the_step_does_not_raise_when_a_reader_does, (fetch_season, "attempt"), unguarded)

    def test_writing_the_files_in_place_without_a_way_back_fails_the_midway_check(self):
        def in_place(cache, docs, cache_dir, out_dir):
            names = []
            for path, text in fgis._targets(cache, docs, cache_dir, out_dir):
                with open(path, "w", encoding="utf-8", newline="") as fh:
                    fh.write(text)
                names.append(os.path.basename(path))
            return names
        case = self.instance("check_a_write_that_fails_midway_puts_the_files_back")
        self.must_fail(case.check_a_write_that_fails_midway_puts_the_files_back, (fgis, "commit"), in_place)

    def test_accepting_every_file_fails_the_refusal_check(self):
        case = self.instance("check_each_refusal_leaves_the_files_as_they_were")
        self.must_fail(case.check_each_refusal_leaves_the_files_as_they_were, (fgis, "check_new"), lambda *a, **k: [])

    def test_the_unmutated_step_passes_the_checks_the_mutations_break(self):
        for name in ("check_a_refused_second_file_leaves_the_first_unwritten", "check_an_unchanged_listing_downloads_nothing",
                     "check_a_missing_next_year_file_is_nothing_new", "check_the_step_does_not_raise_when_a_reader_does",
                     "check_a_write_that_fails_midway_puts_the_files_back", "check_each_refusal_leaves_the_files_as_they_were"):
            getattr(self.instance(name), name)()


if __name__ == "__main__":
    unittest.main()
