"""pipeline/companies/sec_get.py, the only program that talks to sec.gov: its refusals, its pause, what it saves and where the
contact address goes. No test makes a request: the opener (sec_get.OPENER.open) is replaced, time.sleep and time.time are patched, the cache is a
temporary folder, and the address used here is made up (it is set inside the tests only, and the tests need no variable and no network).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_sec_get.py"
"""
import contextlib
import email.message
import gzip
import http.client
import importlib.util
import io
import os
import re
import sys
import tempfile
import unittest
import urllib.error
import zlib
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "companies"))
import sec_get  # noqa: E402

CONTACT = "someone@example.org"
PAGE = "https://www.sec.gov/Archives/edgar/data/1/000000000026000001/x-20251231.htm"
SUBMISSIONS = "https://data.sec.gov/submissions/CIK0000000001.json"
ROBOTS = "https://www.sec.gov/robots.txt"


def _headers(fields):
    message = email.message.Message()
    for key, value in fields.items():
        message[key] = value
    return message


def read(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


class Response:
    def __init__(self, body=b"<html>ok</html>", status=200, headers=None):
        self.body, self.status, self.headers = body, status, headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self.body

    # what the handlers of urllib read from a response that comes through the real opener
    @property
    def code(self):
        return self.status

    msg = "answer"

    def info(self):
        return email.message.Message()

    def close(self):
        pass


class CutShort(Response):
    """An answer whose body ends before its Content-Length: read() raises, as http.client does."""

    def read(self):
        raise http.client.IncompleteRead(b"abc", 997)


class SecGet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = os.path.join(self.tmp.name, "cache")
        patches = [
            mock.patch.object(sec_get, "CACHE", self.cache),
            mock.patch.object(sec_get, "STAMP", os.path.join(self.cache, ".last_request")),
            mock.patch.object(sec_get, "STOP", os.path.join(self.cache, "STOPPED")),
            mock.patch.object(sec_get, "INDEX", os.path.join(self.cache, "index.tsv")),
            mock.patch.object(sec_get, "LOCK", os.path.join(self.cache, ".lock")),
            mock.patch.dict(os.environ, {"SEC_CONTACT_EMAIL": CONTACT}),
            mock.patch.object(sec_get.time, "sleep"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.sleep = sec_get.time.sleep
        os.makedirs(self.cache)

    # a robots file already in the cache, so that no request is needed for it
    def robots(self, text="User-agent: *\nDisallow: /cgi-bin/\n"):
        with open(sec_get.cache_path(ROBOTS), "w", encoding="utf-8") as f:
            f.write(text)
        with open(sec_get.INDEX, "a", encoding="utf-8") as f:
            f.write(f"2026-11-26T00:00:00Z\t200\t{len(text)}\t{ROBOTS}\n")

    def run_main(self, urls, urlopen=None):
        out = io.StringIO()
        urlopen = urlopen or mock.Mock(side_effect=AssertionError("no request expected"))
        with mock.patch.object(sec_get.OPENER, "open", urlopen), contextlib.redirect_stdout(out):
            rc = sec_get.main(urls)
        return rc, out.getvalue(), urlopen

    def index_lines(self):
        try:
            return read(sec_get.INDEX).splitlines()
        except OSError:
            return []

    # ---------------------------------------------------------------- where it keeps things
    def test_the_cache_is_raw_sec_edgar_at_the_repository_root(self):
        spec = importlib.util.spec_from_file_location("sec_get_fresh", os.path.join(ROOT, "pipeline", "companies", "sec_get.py"))
        fresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fresh)  # only constants are defined at import: nothing runs
        self.assertEqual(fresh.CACHE, os.path.join(ROOT, "raw", "sec-edgar"))
        self.assertEqual(fresh.INDEX, os.path.join(ROOT, "raw", "sec-edgar", "index.tsv"))

    def test_the_source_holds_no_address(self):
        source = read(os.path.join(ROOT, "pipeline", "companies", "sec_get.py"))
        self.assertEqual(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", source), [])

    def test_only_the_two_sec_hosts(self):
        self.assertEqual(sec_get.HOSTS, {"www.sec.gov", "data.sec.gov"})
        self.assertEqual(sec_get.PAUSE, 3.0)
        self.assertLessEqual(sec_get.MAX_REQUESTS, 700)

    def test_no_job_and_no_script_calls_the_program(self):
        callers = []
        for base in (os.path.join(ROOT, ".github", "workflows"), os.path.join(ROOT, "pipeline")):
            for folder, dirs, files in os.walk(base):
                dirs[:] = [d for d in dirs if d not in ("__pycache__", "tests")]
                for name in files:
                    if name in ("sec_get.py", "README.md") or not name.endswith((".py", ".yml", ".yaml", ".sh")):
                        continue
                    if "sec_get" in read(os.path.join(folder, name)):
                        callers.append(os.path.join(folder, name))
        self.assertEqual(callers, [], "a job or a script calls sec_get.py: it is run by hand only")

    # ---------------------------------------------------------------- refusals
    def test_another_host_and_http_are_refused_without_a_request(self):
        for url in ("https://example.org/x", "https://efts.sec.gov/LATEST/search-index?q=oil", "http://www.sec.gov/robots.txt",
                    "https://www.sec.gov.example.org/x", "ftp://www.sec.gov/x", "https://evilwww.sec.gov/x",
                    "https://data.sec.gov.evil.org/x", "https://user@www.sec.gov/x", "https://www.sec.gov:8443/x",
                    "https://www.sec.gov./x"):
            rc, out, urlopen = self.run_main([url])
            self.assertEqual(rc, 1, url)
            self.assertIn("REFUSED (host not allowed)", out, url)
            urlopen.assert_not_called()
        self.assertEqual(self.index_lines(), [])

    def test_without_the_variable_nothing_is_fetched(self):
        for value in (None, "", "   "):
            env = {k: v for k, v in os.environ.items() if k != "SEC_CONTACT_EMAIL"}
            if value is not None:
                env["SEC_CONTACT_EMAIL"] = value
            with mock.patch.dict(os.environ, env, clear=True):
                rc, out, urlopen = self.run_main([PAGE])
            self.assertEqual(rc, 2)
            self.assertIn("SEC_CONTACT_EMAIL is not set", out)
            urlopen.assert_not_called()

    def test_a_value_that_is_not_one_address_is_refused(self):
        for value in ("no-at-sign", "two words@example.org", "a@example.org b@example.org"):
            with mock.patch.dict(os.environ, {"SEC_CONTACT_EMAIL": value}):
                rc, out, urlopen = self.run_main([PAGE])
            self.assertEqual(rc, 2, value)
            self.assertIn("does not look like one address", out)
            self.assertNotIn(value, out)
            urlopen.assert_not_called()

    def test_the_contact_may_not_be_in_a_url(self):
        for url in (f"https://www.sec.gov/Archives/?q={CONTACT}", f"https://www.sec.gov/{CONTACT.upper()}/x"):
            rc, out, urlopen = self.run_main([url])
            self.assertEqual(rc, 1)
            self.assertIn("REFUSED (the contact may not be in a URL)", out)
            self.assertNotIn(CONTACT, out)
            urlopen.assert_not_called()

    def test_a_stop_file_stops_everything(self):
        with open(sec_get.STOP, "w") as f:
            f.write("403 on https://www.sec.gov/x\n")
        rc, out, urlopen = self.run_main([PAGE, SUBMISSIONS])
        self.assertEqual(rc, 3)
        self.assertIn("STOPPED earlier", out)
        urlopen.assert_not_called()

    def test_a_spent_budget_stops_the_fetching(self):
        self.robots()
        with mock.patch.object(sec_get, "MAX_REQUESTS", 1):
            rc, out, urlopen = self.run_main([PAGE])
        self.assertEqual(rc, 4)
        self.assertIn("BUDGET SPENT", out)
        urlopen.assert_not_called()
        self.assertFalse(os.path.exists(sec_get.cache_path(PAGE)))

    def test_a_path_that_robots_disallows_is_refused(self):
        self.robots("User-agent: *\nDisallow: /cgi-bin/\nDisallow: /private/\n")
        for url in ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany", "https://www.sec.gov/private/file.htm"):
            rc, out, urlopen = self.run_main([url])
            self.assertEqual(rc, 1, url)
            self.assertIn("REFUSED (robots.txt disallows the path)", out)
            urlopen.assert_not_called()

    def test_robots_is_fetched_once_per_host_and_kept(self):
        robots = Response(b"User-agent: *\nDisallow: /cgi-bin/\n")
        page = Response(b"<html>a</html>")
        urlopen = mock.Mock(side_effect=[robots, page])
        rc, out, _ = self.run_main([PAGE], urlopen)
        self.assertEqual(rc, 0)
        self.assertEqual([c.args[0].full_url for c in urlopen.call_args_list], [ROBOTS, PAGE])
        # a second run asks neither for the robots file nor for the page again
        rc, out, again = self.run_main([PAGE])
        self.assertEqual(rc, 0)
        self.assertIn("200 (cache)", out)
        again.assert_not_called()

    # ---------------------------------------------------------------- the pause
    def test_two_requests_are_at_least_three_seconds_apart(self):
        self.robots()
        with open(sec_get.STAMP, "w") as f:
            f.write("100.0")
        urlopen = mock.Mock(side_effect=[Response(), Response(), Response()])
        # the clock stands still at 101.0: the first request waits for the 3 seconds after the stamp at 100.0,
        # the second for 3 seconds after the first (and the robots file of the other host is a request too)
        with mock.patch.object(sec_get.time, "time", return_value=101.0):
            self.run_main([PAGE, SUBMISSIONS], urlopen)
        waits = [c.args[0] for c in self.sleep.call_args_list]
        self.assertEqual(waits, [2.0, 3.0, 3.0])
        self.assertEqual(urlopen.call_count, 3)

    def test_the_pause_counts_from_the_end_of_a_request(self):
        self.robots()
        clock = [1000.0]

        def slow_answer(req, timeout=None):
            clock[0] += 40.0  # a long download
            return Response()

        urlopen = mock.Mock(side_effect=slow_answer)
        with mock.patch.object(sec_get.time, "time", side_effect=lambda: clock[0]):
            self.run_main([PAGE], urlopen)
            self.assertEqual(float(read(sec_get.STAMP)), 1040.0, "the stamp is the time at which the answer was read")
            self.sleep.reset_mock()
            clock[0] += 1.0  # the next run starts one second after the end of the download
            self.run_main([SUBMISSIONS], mock.Mock(side_effect=[Response(), Response()]))
        self.assertEqual([c.args[0] for c in self.sleep.call_args_list][0], 2.0)

    def test_the_stamp_is_written_after_an_answer_that_fails_too(self):
        self.robots()
        clock = [50.0]

        def refused(req, timeout=None):
            clock[0] += 7.0
            raise urllib.error.URLError("no network")

        with mock.patch.object(sec_get.time, "time", side_effect=lambda: clock[0]):
            self.run_main([PAGE], mock.Mock(side_effect=refused))
        self.assertEqual(float(read(sec_get.STAMP)), 57.0)

    def test_no_pause_when_the_last_request_is_old_enough(self):
        self.robots()
        with open(sec_get.STAMP, "w") as f:
            f.write("100.0")
        with mock.patch.object(sec_get.time, "time", return_value=500.0):
            self.run_main([PAGE], mock.Mock(side_effect=[Response()]))
        self.sleep.assert_not_called()

    # ---------------------------------------------------------------- what is saved
    def test_a_body_is_saved_only_on_a_200(self):
        self.robots()
        ok = Response(b"<html>filing</html>")
        rc, out, _ = self.run_main([PAGE], mock.Mock(side_effect=[ok]))
        self.assertEqual(rc, 0)
        self.assertEqual(read(sec_get.cache_path(PAGE), "rb"), b"<html>filing</html>")
        self.assertTrue(self.index_lines()[-1].endswith(f"\t200\t19\t{PAGE}"))
        missing = urllib.error.HTTPError(SUBMISSIONS, 404, "Not Found", {}, None)
        rc, out, _ = self.run_main([SUBMISSIONS], mock.Mock(side_effect=missing))
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(sec_get.cache_path(SUBMISSIONS)))
        self.assertIn("\t404\t", self.index_lines()[-1])
        self.assertTrue(out.startswith("404\t0\t-\t"))
        down = urllib.error.URLError("no network")
        self.run_main([PAGE.replace("x-2025", "y-2025")], mock.Mock(side_effect=down))
        self.assertIn("\t-1\t", self.index_lines()[-1])
        self.assertFalse(os.path.exists(sec_get.cache_path(PAGE.replace("x-2025", "y-2025"))))

    def test_a_403_or_a_429_writes_the_stop_file_and_no_other_request_follows(self):
        for code in (403, 429):
            if os.path.exists(sec_get.STOP):
                os.remove(sec_get.STOP)
            self.robots()
            refused = urllib.error.HTTPError(PAGE, code, "refused", {}, None)
            urlopen = mock.Mock(side_effect=[refused])
            rc, out, _ = self.run_main([PAGE, SUBMISSIONS], urlopen)
            self.assertEqual(rc, 3)
            self.assertIn("STOPPED: the SEC refused", out)
            self.assertEqual(urlopen.call_count, 1)
            self.assertTrue(os.path.exists(sec_get.STOP))
            self.assertIn(str(code), read(sec_get.STOP))
            self.assertFalse(os.path.exists(sec_get.cache_path(PAGE)))
            rc, out, again = self.run_main([PAGE])
            self.assertEqual(rc, 3)
            again.assert_not_called()

    # ---------------------------------------------------------------- redirects, the stop file inside the lock, gzip
    def test_a_redirect_is_never_followed_nor_saved(self):
        # the real opener, with the network layer below it replaced: a 301 and a 302 name another host and http
        for code in (301, 302):
            for target in ("https://example.org/elsewhere", "http://www.sec.gov/Archives/x", "https://www.sec.gov/other"):
                self.robots()
                path = sec_get.cache_path(PAGE)
                if os.path.exists(path):
                    os.remove(path)
                calls = []

                def answer(self_, req, **kw):
                    calls.append(req.full_url)
                    if req.full_url == PAGE:
                        answer_ = Response(b"<html>moved</html>", status=code)
                        answer_.info = lambda: _headers({"Location": target})
                        return answer_
                    raise AssertionError(f"a second request was sent: {req.full_url}")

                http = sec_get.urllib.request.HTTPSHandler
                with mock.patch.object(http, "https_open", answer), mock.patch.object(sec_get.urllib.request.HTTPHandler, "http_open", answer):
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        rc = sec_get.main([PAGE])
                self.assertEqual(calls, [PAGE], (code, target))
                self.assertIn(f"\t{code}\t", self.index_lines()[-1])
                self.assertTrue(out.getvalue().startswith(f"{code}\t0\t-\t"), out.getvalue())
                self.assertFalse(os.path.exists(path), "nothing is saved for a redirect")
                self.assertFalse(os.path.exists(sec_get.STOP))

    def test_the_opener_has_no_redirect_handling(self):
        handlers = [type(h).__name__ for h in sec_get.OPENER.handlers]
        self.assertIn("NoRedirect", handlers)
        self.assertNotIn("HTTPRedirectHandler", handlers)
        req = sec_get.urllib.request.Request(PAGE)
        self.assertIsNone(sec_get.NoRedirect().redirect_request(req, None, 302, "Found", {}, "https://example.org/x"))

    def test_a_stop_file_written_by_a_concurrent_run_is_honoured_inside_the_lock(self):
        self.robots()

        def lock_given_after_another_run_was_refused(handle, operation):
            # another run got its 429 while this one waited for the lock: the file exists when the lock is given
            with open(sec_get.STOP, "w") as f:
                f.write("429 on https://www.sec.gov/other\n")

        with mock.patch.object(sec_get.fcntl, "flock", lock_given_after_another_run_was_refused):
            rc, out, urlopen = self.run_main([PAGE])
        self.assertEqual(rc, 3)
        self.assertIn("STOPPED earlier", out)
        urlopen.assert_not_called()
        self.assertEqual(self.index_lines()[-1].split("\t")[3], ROBOTS, "nothing was recorded for the page")

    def test_the_request_asks_for_gzip_and_a_gzip_answer_is_saved_decompressed(self):
        self.robots()
        seen = []
        page = b"<html>" + b"filing " * 400 + b"</html>"

        def answer(req, timeout=None):
            seen.append(req)
            return Response(gzip.compress(page), headers={"Content-Encoding": "gzip"})

        rc, out, _ = self.run_main([PAGE], mock.Mock(side_effect=answer))
        self.assertEqual(rc, 0)
        self.assertEqual(seen[0].get_header("Accept-encoding"), "gzip")
        self.assertEqual(read(sec_get.cache_path(PAGE), "rb"), page)
        self.assertTrue(self.index_lines()[-1].endswith(f"\t200\t{len(page)}\t{PAGE}"))

    def test_an_answer_that_is_not_gzip_is_saved_as_it_is(self):
        self.robots()
        plain = b"<html>plain</html>"
        self.run_main([PAGE], mock.Mock(side_effect=[Response(plain)]))
        self.assertEqual(read(sec_get.cache_path(PAGE), "rb"), plain)
        other = PAGE.replace("x-2025", "z-2025")
        # a body that starts with the gzip magic but is not announced as gzip is not touched either
        raw = gzip.compress(b"abc")
        self.run_main([other], mock.Mock(side_effect=[Response(raw)]))
        self.assertEqual(read(sec_get.cache_path(other), "rb"), raw)

    # ---------------------------------------------------------------- a body cut short or corrupt
    def test_a_body_cut_short_is_a_failed_request_and_the_run_goes_on(self):
        self.robots()
        by_url = {PAGE: CutShort(), SUBMISSIONS: Response(b'{"ok": 1}'), "https://data.sec.gov/robots.txt": Response(b"User-agent: *\nDisallow: /cgi-bin/\n")}
        urlopen = mock.Mock(side_effect=lambda req, timeout=None: by_url[req.full_url])
        rc, out, _ = self.run_main([PAGE, SUBMISSIONS], urlopen)
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("-1\t0\t-\t"), out)
        self.assertFalse(os.path.exists(sec_get.cache_path(PAGE)), "nothing is saved for a body cut short")
        self.assertTrue(any(line.split("\t")[1:] == ["-1", "0", PAGE] for line in self.index_lines()))
        self.assertEqual(read(sec_get.cache_path(SUBMISSIONS), "rb"), b'{"ok": 1}', "the next address of the run is read")
        self.assertTrue(os.path.exists(sec_get.STAMP), "the pause is stamped after the failed request too")
        self.assertFalse(os.path.exists(sec_get.STOP))

    def test_a_gzip_body_with_a_corrupt_stream_is_a_failed_request_and_the_run_goes_on(self):
        self.robots()
        good = gzip.compress(b"x" * 5000)
        corrupt = good[:20] + bytes([good[20] ^ 0xFF]) + good[21:]
        with self.assertRaises(zlib.error):  # what the program must survive: neither BadGzipFile nor EOFError
            gzip.decompress(corrupt)
        by_url = {PAGE: Response(corrupt, headers={"Content-Encoding": "gzip"}), SUBMISSIONS: Response(b'{"ok": 1}'),
                  "https://data.sec.gov/robots.txt": Response(b"User-agent: *\nDisallow: /cgi-bin/\n")}
        urlopen = mock.Mock(side_effect=lambda req, timeout=None: by_url[req.full_url])
        rc, out, _ = self.run_main([PAGE, SUBMISSIONS], urlopen)
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("-1\t0\t-\t"), out)
        self.assertFalse(os.path.exists(sec_get.cache_path(PAGE)))
        self.assertTrue(any(line.split("\t")[1:] == ["-1", "0", PAGE] for line in self.index_lines()))
        self.assertTrue(os.path.exists(sec_get.cache_path(SUBMISSIONS)))

    # ---------------------------------------------------------------- the robots file
    def test_no_robots_file_means_a_404_or_a_410_and_nothing_else(self):
        for code in (404, 410):
            for name in os.listdir(self.cache):
                os.remove(os.path.join(self.cache, name))
            gone = urllib.error.HTTPError(ROBOTS, code, "none", {}, None)
            urlopen = mock.Mock(side_effect=[gone, Response(b"<html>a</html>")])
            rc, out, _ = self.run_main([PAGE], urlopen)
            self.assertEqual(rc, 0, code)
            self.assertEqual([c.args[0].full_url for c in urlopen.call_args_list], [ROBOTS, PAGE])
            self.assertTrue(os.path.exists(sec_get.cache_path(PAGE)))
            # the answer is kept: the next run does not ask for the robots file again
            rc, out, again = self.run_main([PAGE.replace("x-2025", "w-2025")], mock.Mock(side_effect=[Response()]))
            self.assertEqual(rc, 0)
            self.assertNotIn(ROBOTS, [c.args[0].full_url for c in again.call_args_list])

    def test_any_other_answer_about_the_robots_file_stops_the_run_and_is_asked_again(self):
        cases = [(301, urllib.error.HTTPError(ROBOTS, 301, "Moved Permanently", {}, None), "answered 301"),
                 (302, urllib.error.HTTPError(ROBOTS, 302, "Found", {}, None), "answered 302"),
                 (500, urllib.error.HTTPError(ROBOTS, 500, "Server Error", {}, None), "answered 500"),
                 (503, urllib.error.HTTPError(ROBOTS, 503, "Service Unavailable", {}, None), "answered 503"),
                 (-1, urllib.error.URLError("no network"), "did not answer")]
        for status, error, words in cases:
            for name in os.listdir(self.cache):
                os.remove(os.path.join(self.cache, name))
            urlopen = mock.Mock(side_effect=[error])
            rc, out, _ = self.run_main([PAGE, SUBMISSIONS], urlopen)
            self.assertEqual(rc, 3, status)
            self.assertIn("STOPPED on robots.txt", out)
            self.assertIn(words, out)
            self.assertIn("no document is fetched in this run", out)
            self.assertEqual([c.args[0].full_url for c in urlopen.call_args_list], [ROBOTS], "no document was asked for")
            self.assertFalse(os.path.exists(sec_get.cache_path(PAGE)))
            self.assertTrue(self.index_lines()[-1].split("\t")[1:] == [str(status), "0", ROBOTS], "the answer is recorded")
            self.assertIsNone(sec_get.cached(ROBOTS, sec_get.ROBOTS_ANSWERS), "and never counts as an answer")
            self.assertFalse(os.path.exists(sec_get.STOP), "a person is not needed: the next run asks again")
            # the next run asks for the robots file again, at the pace, and goes on when it is answered
            self.sleep.reset_mock()
            urlopen = mock.Mock(side_effect=[Response(b"User-agent: *\nDisallow: /cgi-bin/\n"), Response(b"<html>a</html>")])
            rc, out, _ = self.run_main([PAGE], urlopen)
            self.assertEqual(rc, 0, status)
            self.assertEqual([c.args[0].full_url for c in urlopen.call_args_list], [ROBOTS, PAGE])

    def test_a_robots_line_that_is_not_an_answer_is_never_a_hit(self):
        with open(sec_get.INDEX, "a", encoding="utf-8") as f:
            for status in (302, 500, 503, -1, 0):
                f.write(f"2026-11-26T00:00:00Z\t{status}\t0\t{ROBOTS}\n")
        self.assertIsNone(sec_get.cached(ROBOTS, sec_get.ROBOTS_ANSWERS))
        self.assertEqual(sec_get.cached(ROBOTS)[0], 0, "cached() without a filter still returns the last line, as for any document")
        self.robots()  # a later 200 settles it
        self.assertEqual(sec_get.cached(ROBOTS, sec_get.ROBOTS_ANSWERS)[0], 200)
        self.assertEqual(sec_get.NO_ROBOTS, (404, 410))

    def test_a_robots_file_that_is_fetched_and_disallows_the_path_refuses_it(self):
        robots = Response(b"User-agent: *\nDisallow: /Archives/\n")
        urlopen = mock.Mock(side_effect=[robots])
        rc, out, _ = self.run_main([PAGE], urlopen)
        self.assertEqual(rc, 1)
        self.assertIn("REFUSED (robots.txt disallows the path)", out)
        self.assertEqual([c.args[0].full_url for c in urlopen.call_args_list], [ROBOTS], "the document is not asked for")
        self.assertFalse(os.path.exists(sec_get.cache_path(PAGE)))

    def test_a_403_or_a_429_on_the_robots_file_writes_the_stop_file(self):
        for code in (403, 429):
            for name in os.listdir(self.cache):
                os.remove(os.path.join(self.cache, name))
            refused = urllib.error.HTTPError(ROBOTS, code, "refused", {}, None)
            urlopen = mock.Mock(side_effect=[refused])
            rc, out, _ = self.run_main([PAGE, SUBMISSIONS], urlopen)
            self.assertEqual(rc, 3)
            self.assertEqual(urlopen.call_count, 1)
            self.assertIn(str(code), read(sec_get.STOP))
            self.assertIn(str(code), out)

    # ---------------------------------------------------------------- the contact
    def test_the_contact_goes_in_the_user_agent_header_and_nowhere_else(self):
        self.robots()
        seen = []

        def urlopen(req, timeout=None):
            seen.append(req)
            return Response(b"<html>filing</html>")

        rc, out, _ = self.run_main([PAGE, SUBMISSIONS], mock.Mock(side_effect=urlopen))
        self.assertEqual(rc, 0)
        self.assertEqual(len(seen), 3)  # the page, the robots file of data.sec.gov, the submissions file
        for req in seen:
            self.assertEqual(req.get_header("User-agent"), f"research-script/1.0 {CONTACT}")
            self.assertNotIn(CONTACT, req.full_url)
            self.assertIsNone(req.data)
            others = {k: v for k, v in req.header_items() if k.lower() != "user-agent"}
            self.assertNotIn(CONTACT, " ".join(others.values()))
        self.assertNotIn(CONTACT, out)
        for folder, _, files in os.walk(self.tmp.name):
            for name in files:
                path = os.path.join(folder, name)
                self.assertNotIn(CONTACT.encode(), read(path, "rb"), path)
                self.assertNotIn(CONTACT, name)
        self.assertGreaterEqual(len(os.listdir(self.cache)), 4)

    def test_every_run_ends_with_nothing_printed_but_the_answers(self):
        self.robots()
        rc, out, _ = self.run_main([PAGE, "https://example.org/x"], mock.Mock(side_effect=[Response()]))
        self.assertEqual(rc, 1)
        self.assertEqual(len(out.splitlines()), 2)
        self.assertNotIn(CONTACT, out)


if __name__ == "__main__":
    unittest.main()
