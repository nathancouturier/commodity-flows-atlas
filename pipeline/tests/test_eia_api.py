"""The client of the EIA's programmatic interface (pipeline/common/eia_api.py): what it sends, where the key goes and never goes, what each
answer becomes, how it pages, and that nothing is asked unless a job switched it on.

No test makes a request: the runner is a replay of the saved answers of pipeline/tests/fixtures or a stub, and where the function that starts
curl is itself under test, `subprocess.run` is replaced by a recorder. The clock and `time.sleep` are replaced, so no test waits.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_eia_api.py"
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

from common import eia_api, fetch  # noqa: E402

FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
MARKER = "not-a-key-marker"  # a word that cannot be taken for a key
SPOT = "v2/petroleum/pri/spt/data"
HENRY_HUB = "v2/natural-gas/pri/fut/data"
PETROLEUM = ["RBRTE", "RWTC", "EER_EPMRU_PF4_Y35NY_DPG", "EER_EPD2DXL0_PF4_Y35NY_DPG", "EER_EPD2F_PF4_Y35NY_DPG", "EER_EPJK_PF4_RGC_DPG",
             "EER_EPLLPA_PF4_Y44MB_DPG", "EER_EPMRU_PF4_RGC_DPG", "EER_EPMRR_PF4_Y05LA_DPG", "EER_EPD2DXL0_PF4_RGC_DPG", "EER_EPD2DC_PF4_Y05LA_DPG"]
# the address of the Henry Hub window as it was asked on 22 December 2026
HENRY_HUB_ADDRESS = ("https://api.eia.gov/v2/natural-gas/pri/fut/data?frequency=daily&data[0]=value&facets[series][]=RNGWHHD&start=2026-11-10"
                     "&sort[0][column]=series&sort[0][direction]=asc&sort[1][column]=period&sort[1][direction]=asc&offset=0&length=5000")


def window(ids, start):
    return {"frequency": "daily", "data": "value", "facets": {"series": list(ids)}, "start": start, "sort": [("series", "asc"), ("period", "asc")]}


def fixture(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as fh:
        return json.load(fh)


OTHER = fixture("eia_api_other_answers.json")


class Stub:
    """A runner that answers each call with the next (status, body) of its list, whatever the address, and keeps the addresses."""

    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def __call__(self, url):
        self.asked.append(url)
        return self.answers[min(len(self.asked), len(self.answers)) - 1]


class Curl:
    """Stands in for subprocess.run: keeps every call, writes `body` where the config tells curl to, and answers like curl."""

    def __init__(self, status=200, body="{}", returncode=0, stderr="", raises=None):
        self.status, self.body, self.returncode, self.stderr, self.raises, self.calls = status, body, returncode, stderr, raises, []

    def __call__(self, args, **kw):
        self.calls.append({"args": list(args), **kw})
        if self.raises is not None:
            raise self.raises
        out = re.search(r'^output = "(.*)"$', kw["input"], re.M).group(1)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(self.body)
        return subprocess.CompletedProcess(args, self.returncode, stdout=str(self.status) if self.returncode == 0 else "000", stderr=self.stderr)


class Client(unittest.TestCase):
    def setUp(self):
        self.slept = []
        for obj, name, value in ((eia_api, "RUNNER", None), (eia_api, "_last_end", None), (eia_api, "_now", lambda: 1000.0),
                                 (eia_api.time, "sleep", self.slept.append)):
            p = mock.patch.object(obj, name, value)
            p.start()
            self.addCleanup(p.stop)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("EIA_API_KEY", None)
        self.out = io.StringIO()
        self.err = io.StringIO()
        for redirect in (contextlib.redirect_stdout(self.out), contextlib.redirect_stderr(self.err)):
            redirect.__enter__()
            self.addCleanup(redirect.__exit__, None, None, None)

    def lines(self):
        return self.out.getvalue().splitlines()

    def again(self):
        """Before another reading of the same test: nothing was asked before it, nothing was printed and nothing was slept."""
        eia_api._last_end = None
        del self.slept[:]
        self.out.truncate(0)
        self.out.seek(0)

    def no_process(self):
        def fail(*a, **k):
            raise AssertionError("a process was started")
        p = mock.patch.object(subprocess, "run", fail)
        p.start()
        self.addCleanup(p.stop)

    def curl(self, **kw):
        fake = Curl(**kw)
        p = mock.patch.object(subprocess, "run", fake)
        p.start()
        self.addCleanup(p.stop)
        return fake


class NothingAskedUnlessSwitchedOn(Client):
    def test_as_imported_the_client_raises_and_starts_nothing(self):
        self.no_process()
        spec = importlib.util.spec_from_file_location("eia_api_as_imported", os.path.join(ROOT, "pipeline", "common", "eia_api.py"))
        fresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fresh)
        self.assertIsNone(fresh.RUNNER)
        for module in (fresh, eia_api):
            with self.assertRaises(module.EiaError) as e:
                module.get(HENRY_HUB, window(["RNGWHHD"], "2026-11-10"))
            self.assertEqual(str(e.exception), "live requests are off")
            with self.assertRaises(module.EiaError):
                module.rows(HENRY_HUB, window(["RNGWHHD"], "2026-11-10"))
        self.assertTrue(issubclass(eia_api.EiaError, fetch.FetchError), "the readers catch it as a failed download")
        for kind in (eia_api.EiaKeyError, eia_api.EiaRefused, eia_api.EiaUnavailable, eia_api.EiaAnswerError):
            self.assertTrue(issubclass(kind, eia_api.EiaError))

    def test_live_is_called_by_the_script_of_the_weekly_job_under_its_main_guard_and_nowhere_else(self):
        callers = {}
        for base, dirs, files in os.walk(os.path.join(ROOT, "pipeline")):
            dirs[:] = [d for d in dirs if d not in ("tests", "__pycache__")]
            for name in files:
                if name.endswith(".py"):
                    with open(os.path.join(base, name), encoding="utf-8") as fh:
                        text = fh.read()
                    if "eia_api.live()" in text or (name == "eia_api.py" and re.search(r"^\s*live\(\)", text, re.M)):
                        callers[os.path.relpath(os.path.join(base, name), ROOT).replace(os.sep, "/")] = text
        self.assertEqual(sorted(callers), ["pipeline/prices/fetch_prices.py"])
        text = callers["pipeline/prices/fetch_prices.py"]
        self.assertEqual(text.count("eia_api.live()"), 1)
        self.assertLess(text.index('if __name__ == "__main__":'), text.index("eia_api.live()"))
        with open(os.path.join(ROOT, "pipeline", "common", "eia_api.py"), encoding="utf-8") as fh:
            module = fh.read()
        self.assertRegex(module, r"(?m)^RUNNER = None\b")
        self.assertNotRegex(module, r"(?m)^import requests|^from requests")


class TheKey(Client):
    ADDRESS = HENRY_HUB_ADDRESS

    def everything_printed(self):
        return self.out.getvalue() + self.err.getvalue()

    def test_the_key_goes_to_curl_in_one_line_of_its_config_and_nowhere_else(self):
        os.environ["EIA_API_KEY"] = MARKER
        fake = self.curl(body='{"response": {"total": "0", "data": []}}')
        self.assertEqual(eia_api.curl_run(self.ADDRESS), (200, '{"response": {"total": "0", "data": []}}'))
        (call,) = fake.calls
        self.assertEqual(call["args"], ["curl", "-q", "--config", "-"])
        self.assertEqual(call["args"], eia_api.CURL_ARGS)
        config = call["input"]
        self.assertEqual(config.count(MARKER), 1)
        self.assertEqual([ln for ln in config.splitlines() if MARKER in ln], [f'header = "X-Api-Key: {MARKER}"'])
        self.assertIn(f'url = "{self.ADDRESS}"', config.splitlines())
        for line in ("silent", "show-error", "globoff", 'write-out = "%{http_code}"', f"max-time = {eia_api.MAX_TIME}", f"connect-timeout = {eia_api.CONNECT}"):
            self.assertIn(line, config.splitlines())
        for word in ("user-agent", "location", "retry", "referer", "cookie"):
            self.assertNotIn(word, config.lower())
        self.assertNotIn("EIA_API_KEY", call["env"])
        self.assertFalse(any(MARKER in str(k) + str(v) for k, v in call["env"].items()))
        self.assertFalse(any(MARKER in a for a in call["args"]))
        self.assertEqual(call["timeout"], eia_api.PROCESS_LIMIT)
        self.assertNotIn(MARKER, self.ADDRESS)
        self.assertNotIn(MARKER, self.everything_printed())

    def test_an_address_of_another_host_is_refused_before_any_process(self):
        os.environ["EIA_API_KEY"] = MARKER
        self.no_process()
        for address in ("https://example.invalid/v2/petroleum/pri/spt/data", "http://api.eia.gov/v2/petroleum", "https://api.eia.gov/v1/series",
                        "https://api.eia.gov.example.invalid/v2/x", "https://api.eia.gov/"):
            with self.assertRaises(ValueError) as e:
                eia_api.curl_run(address)
            self.assertNotIn(MARKER, str(e.exception))
        self.assertNotIn(MARKER, self.everything_printed())

    def test_what_curl_itself_says_is_never_returned_or_printed(self):
        os.environ["EIA_API_KEY"] = MARKER
        fake = self.curl(returncode=6, stderr=f"curl: (6) could not resolve; header X-Api-Key: {MARKER}")
        self.assertEqual(eia_api.curl_run(self.ADDRESS), (0, "curl exit 6"))
        self.assertEqual(len(fake.calls), 1)
        self.assertNotIn(MARKER, self.everything_printed())

    def test_no_failure_answer_brings_the_key_into_a_message_or_a_line(self):
        os.environ["EIA_API_KEY"] = MARKER
        eia_api.RUNNER = eia_api.curl_run
        # every body here repeats the key, as a server that echoed the header would: the client must not pass it on
        cases = [(200, json.dumps({"error": {"code": "API_KEY_MISSING", "message": f"no key but {MARKER}"}}), eia_api.EiaKeyError),
                 (403, json.dumps({"error": {"code": "API_KEY_INVALID", "message": f"bad key {MARKER}"}}), eia_api.EiaKeyError),
                 (403, OTHER["access_denied"]["body"] + f"\n{MARKER}", eia_api.EiaRefused),
                 (400, json.dumps({"error": f"Invalid thing near {MARKER}", "code": 400}), eia_api.EiaRefused),
                 (500, json.dumps(f"Something unexpected happened to {MARKER}."), eia_api.EiaUnavailable),
                 (200, f"not json {MARKER}", eia_api.EiaAnswerError)]
        for status, body, kind in cases:
            with self.subTest(status=status, kind=kind.__name__):
                fake = self.curl(status=status, body=body)
                with self.assertRaises(kind) as e:
                    eia_api.get(SPOT, window(["RBRTE"], "2026-11-10"))
                self.assertNotIn(MARKER, str(e.exception))
                self.assertTrue(all(c["input"].count(MARKER) == 1 and MARKER not in " ".join(c["args"]) for c in fake.calls))
        fake = self.curl(returncode=28, stderr=MARKER)
        with self.assertRaises(eia_api.EiaUnavailable) as e:
            eia_api.get(SPOT, window(["RBRTE"], "2026-11-10"))
        self.assertNotIn(MARKER, str(e.exception))
        self.assertNotIn(MARKER, self.everything_printed())
        self.assertGreater(len(self.lines()), len(cases))
        # a text that repeats the key ACROSS the cut of the error text: the key is taken out before the cut, so not one letter of it stays
        for lead in (eia_api.ERROR_TEXT_CHARS - 1, eia_api.ERROR_TEXT_CHARS - 8, eia_api.ERROR_TEXT_CHARS - len(MARKER) + 1):
            self.again()
            self.curl(status=400, body=json.dumps({"error": "x" * lead + MARKER + " and more", "code": 400}))
            with self.assertRaises(eia_api.EiaRefused) as e:
                eia_api.get(SPOT, window(["RBRTE"], "2026-11-10"))
            kept = ("x" * lead + "<key> and more")[:eia_api.ERROR_TEXT_CHARS]
            self.assertEqual(str(e.exception), "HTTP 400 for api.eia.gov/v2/petroleum/pri/spt/data: " + kept)
            self.assertNotIn("x" + MARKER[0], str(e.exception) + self.everything_printed(), lead)
        # the one function every message passes through: the value is replaced, and a text is cut
        self.assertEqual(eia_api.clean(f"refused: {MARKER}!"), "refused: <key>!")
        self.assertEqual(len(eia_api.clean("x" * 1000)), 200)
        self.assertEqual(str(eia_api.EiaError(f"a {MARKER} b")), "a <key> b")

    def test_without_the_variable_or_with_an_empty_one_no_key_header_is_sent(self):
        for value in (None, ""):
            with self.subTest(value=value):
                os.environ.pop("EIA_API_KEY", None)
                if value is not None:
                    os.environ["EIA_API_KEY"] = value
                fake = self.curl()
                eia_api.curl_run(self.ADDRESS)
                config = fake.calls[0]["input"]
                self.assertFalse([ln for ln in config.splitlines() if ln.startswith("header")], config)
                self.assertNotIn("X-Api-Key", config)
        self.assertNotIn("header", eia_api.curl_config(self.ADDRESS, "out", ""))
        self.assertIn('header = "X-Api-Key: abc"', eia_api.curl_config(self.ADDRESS, "out", "abc").splitlines())

    def test_without_the_variable_or_with_an_empty_one_no_text_is_changed(self):
        """The filter that every message passes through replaces the key only where there is one: an empty value, which a job
        gets where the secret is not set, stands between any two characters of a text."""
        for value in (None, ""):
            with self.subTest(value=value):
                os.environ.pop("EIA_API_KEY", None)
                if value is not None:
                    os.environ["EIA_API_KEY"] = value
                self.assertEqual(eia_api.clean("HTTP 500 for api.eia.gov/v2/petroleum/pri/spt/data", None), "HTTP 500 for api.eia.gov/v2/petroleum/pri/spt/data")
                self.assertEqual(eia_api.clean("no key in this text"), "no key in this text")

    def test_a_value_that_would_change_the_config_is_refused_before_any_process_and_is_not_repeated(self):
        self.no_process()
        for bad in ('abc"def', "abc\\def", "abc def", "abc\ndef", "abc\tdef", "abc\u00e9def"):
            with self.subTest(bad=bad):
                os.environ["EIA_API_KEY"] = bad
                with self.assertRaises(eia_api.EiaKeyError) as e:
                    eia_api.curl_run(self.ADDRESS)
                self.assertEqual(str(e.exception), "EIA_API_KEY is not usable: unexpected characters")
                self.assertNotIn(bad, str(e.exception))
                with self.assertRaises(eia_api.EiaKeyError):
                    eia_api.curl_config(self.ADDRESS, "out", bad)

    def test_the_child_environment_is_the_parents_without_the_key(self):
        os.environ["EIA_API_KEY"] = MARKER
        os.environ["SOMETHING_ELSE"] = "kept"
        env = eia_api.child_env()
        self.assertNotIn("EIA_API_KEY", env)
        self.assertEqual(env["SOMETHING_ELSE"], "kept")
        self.assertEqual(set(os.environ) - set(env), {"EIA_API_KEY"})

    def test_the_dry_run_shows_the_header_line_without_the_key_and_starts_nothing(self):
        self.no_process()
        args = ["--dry-run", HENRY_HUB, "frequency=daily", "data=value", "facets.series=RNGWHHD", "start=2026-11-10", "sort=series:asc,period:asc",
                "offset=0", "length=5000"]
        os.environ["EIA_API_KEY"] = MARKER
        self.assertEqual(eia_api.main(args), 0)
        shown = self.lines()
        self.assertEqual(shown[0], HENRY_HUB_ADDRESS, "the address whole, never cut")
        self.assertIn('  header = "X-Api-Key: <EIA_API_KEY>"', shown)
        self.assertIn(f'  url = "{HENRY_HUB_ADDRESS}"', shown)
        self.assertEqual(shown[-1], "nothing was sent")
        self.assertNotIn(MARKER, self.everything_printed())
        self.again()
        del os.environ["EIA_API_KEY"]
        self.assertEqual(eia_api.main(args), 0)
        self.assertIn("  (no key header: EIA_API_KEY is not set)", self.lines())
        self.assertFalse([ln for ln in self.lines() if ln.strip().startswith("header")])
        # no other command line: anything else is refused, and so is a route of another shape
        self.assertEqual(eia_api.main(["v2/petroleum/pri/spt/data"]), 1)
        self.assertEqual(eia_api.main(["--dry-run", "v1/series"]), 1)


class EachAnswer(Client):
    WINDOW = window(["RBRTE"], "2026-11-10")
    HEAD = "  EIA api.eia.gov/v2/petroleum/pri/spt/data offset 0: "

    def fails(self, kind, stub, route=SPOT):
        eia_api.RUNNER = stub
        with self.assertRaises(kind) as e:
            eia_api.get(route, self.WINDOW)
        self.assertIs(type(e.exception), kind)
        return str(e.exception)

    def test_a_missing_key_and_a_refused_key_are_told_by_the_body_whatever_the_status_and_are_not_retried(self):
        for name, message in (("missing_key", eia_api.MSG_KEY_MISSING), ("invalid_key", eia_api.MSG_KEY_INVALID)):
            self.assertIsNone(OTHER[name]["status"], "the status of these answers was not saved")
            for status in (200, 401, 403, 500):
                with self.subTest(name=name, status=status):
                    self.again()
                    stub = Stub((status, OTHER[name]["body"]))
                    self.assertEqual(self.fails(eia_api.EiaKeyError, stub), message)
                    self.assertEqual(len(stub.asked), 1)
                    self.assertEqual(self.lines(), [self.HEAD + message])
                    self.assertEqual(self.slept, [])
                    # the server's own message is not copied
                    self.assertNotIn(json.loads(OTHER[name]["body"])["error"]["message"][:20], message)
        self.assertEqual(eia_api.MSG_KEY_MISSING, "API_KEY_MISSING: the EIA interface received no key (repository secret EIA_API_KEY not set, empty or not passed to the step)")
        self.assertEqual(eia_api.MSG_KEY_INVALID, "API_KEY_INVALID: the EIA interface refused the key of the repository secret EIA_API_KEY")

    def test_the_access_denied_page_is_a_refusal_that_is_not_retried(self):
        answer = OTHER["access_denied"]
        self.assertEqual(answer["status"], 403)
        stub = Stub((answer["status"], answer["body"]))
        message = self.fails(eia_api.EiaRefused, stub)
        self.assertEqual(message, "HTTP 403 for api.eia.gov/v2/petroleum/pri/spt/data (Access Denied page)")
        self.assertEqual(eia_api.ACCESS_DENIED_NOTE, " (Access Denied page)")
        self.assertEqual((len(stub.asked), self.slept, self.lines()), (1, [], [self.HEAD + message]))
        for status in (301, 302, 404, 429):
            self.again()
            stub = Stub((status, ""))
            self.assertEqual(self.fails(eia_api.EiaRefused, stub), f"HTTP {status} for api.eia.gov/v2/petroleum/pri/spt/data")
            self.assertEqual(len(stub.asked), 1)

    def test_a_request_the_interface_refuses_says_why_in_at_most_120_characters_of_its_text(self):
        answer = OTHER["wrong_frequency"]
        self.assertEqual(answer["status"], 400)
        text = json.loads(answer["body"])["error"]
        stub = Stub((400, answer["body"]))
        message = self.fails(eia_api.EiaRefused, stub)
        self.assertEqual(message, "HTTP 400 for api.eia.gov/v2/petroleum/pri/spt/data: " + text[:120])
        self.assertIn("Invalid frequency 'hourly' provided.", message)
        self.assertEqual((len(stub.asked), self.lines()), (1, [self.HEAD + message]))
        self.again()
        long = Stub((400, json.dumps({"error": "y" * 500, "code": 400})))
        self.assertEqual(self.fails(eia_api.EiaRefused, long), "HTTP 400 for api.eia.gov/v2/petroleum/pri/spt/data: " + "y" * 120)

    def test_a_server_fault_is_asked_once_more_after_the_wait_and_then_given_up(self):
        answer = OTHER["server_fault"]
        self.assertEqual(answer["status"], 500)
        stub = Stub((500, answer["body"]))
        message = self.fails(eia_api.EiaUnavailable, stub)
        self.assertEqual(message, "HTTP 500 for api.eia.gov/v2/petroleum/pri/spt/data after 2 attempts")
        self.assertEqual(len(stub.asked), 2)
        self.assertEqual(self.slept, [eia_api.RETRY_WAIT])
        self.assertEqual(eia_api.RETRY_WAIT, 30)
        self.assertEqual(self.lines(), [self.HEAD + "HTTP 500, one more attempt in 30 s", self.HEAD + message])

    def test_a_server_fault_followed_by_an_answer_gives_the_answer(self):
        good = OTHER["total_zero"]["body"]
        stub = Stub((500, OTHER["server_fault"]["body"]), (200, good))
        eia_api.RUNNER = stub
        self.assertEqual(eia_api.get(SPOT, self.WINDOW), json.loads(good))
        self.assertEqual((len(stub.asked), self.slept), (2, [30]))
        self.assertEqual(self.lines(), [self.HEAD + "HTTP 500, one more attempt in 30 s", self.HEAD + "HTTP 200, 0 rows of 0"])

    def test_an_answer_that_is_not_json_or_has_no_rows_object_is_an_answer_error(self):
        for body in ("<html>", "", "[]", '{"data": []}', '{"response": {"total": "3"}}'):
            with self.subTest(body=body):
                self.again()
                stub = Stub((200, body))
                self.fails(eia_api.EiaAnswerError, stub)
                self.assertEqual(len(stub.asked), 1)

    def test_no_answer_from_curl_is_asked_once_more_and_no_curl_at_all_is_not(self):
        eia_api.RUNNER = eia_api.curl_run
        fake = self.curl(returncode=28)
        with self.assertRaises(eia_api.EiaUnavailable) as e:
            eia_api.get(SPOT, self.WINDOW)
        self.assertEqual(str(e.exception), "no answer from api.eia.gov/v2/petroleum/pri/spt/data (curl exit 28) after 2 attempts")
        self.assertEqual((len(fake.calls), self.slept), (2, [30]))
        self.assertEqual(self.lines(), [self.HEAD + "no answer (curl exit 28), one more attempt in 30 s", self.HEAD + str(e.exception)])
        self.again()
        fake = self.curl(raises=subprocess.TimeoutExpired(eia_api.CURL_ARGS, eia_api.PROCESS_LIMIT))
        with self.assertRaises(eia_api.EiaUnavailable) as e:
            eia_api.get(SPOT, self.WINDOW)
        self.assertEqual(str(e.exception), "no answer from api.eia.gov/v2/petroleum/pri/spt/data (process limit) after 2 attempts")
        self.assertEqual((len(fake.calls), self.slept), (2, [30]))
        self.again()
        fake = self.curl(raises=FileNotFoundError(2, "No such file or directory", "curl"))
        with self.assertRaises(eia_api.EiaUnavailable) as e:
            eia_api.get(SPOT, self.WINDOW)
        self.assertEqual(str(e.exception), eia_api.MSG_NO_CURL)
        self.assertEqual(eia_api.MSG_NO_CURL, "curl is not installed")
        self.assertEqual((len(fake.calls), self.slept), (1, []))
        self.assertEqual(self.lines(), [self.HEAD + "curl is not installed"])

    def test_no_message_carries_the_query(self):
        for stub, kind in ((Stub((403, "<HTML>")), eia_api.EiaRefused), (Stub((500, "")), eia_api.EiaUnavailable), (Stub((0, "curl exit 7")), eia_api.EiaUnavailable),
                           (Stub((200, "x")), eia_api.EiaAnswerError)):
            eia_api._last_end = None
            message = self.fails(kind, stub)
            for part in ("?", "frequency", "facets", "RBRTE", "2026-11-10"):
                self.assertNotIn(part, message)
        for line in self.lines():
            for part in ("?", "frequency", "facets", "RBRTE", "2026-11-10"):
                self.assertNotIn(part, line)


class Paging(Client):
    def test_two_pages_are_joined_into_the_rows_of_the_window_with_the_pause_between_them(self):
        asked = []
        replay = eia_api.replay(FIXTURES)

        def runner(url):
            asked.append(url)
            return replay(url)

        eia_api.RUNNER = runner
        with mock.patch.object(eia_api, "PAGE", 100):
            rows = eia_api.rows(SPOT, window(PETROLEUM, "2026-11-23"))
        self.assertEqual(len(rows), 177)
        keys = [(r["series"], r["period"]) for r in rows]
        self.assertEqual(keys, sorted(keys), "sorted by series, then by day")
        self.assertEqual(len(set(keys)), len(keys), "no series and day twice")
        whole = {(r["series"], r["period"]): r for r in fixture("eia_api_spot_window.json")["response"]["data"]}
        for r in rows:
            self.assertEqual(r, whole[(r["series"], r["period"])])
        self.assertEqual(sorted(k for k in whole if k[1] >= "2026-11-23"), keys, "every row of the window from that day on")
        self.assertEqual([re.search(r"&offset=(\d+)&length=(\d+)$", a).groups() for a in asked], [("0", "100"), ("100", "100")])
        self.assertEqual(self.slept, [eia_api.PAUSE])
        self.assertEqual(eia_api.PAUSE, 6.0)
        self.assertEqual(self.lines(), ["  EIA api.eia.gov/v2/petroleum/pri/spt/data offset 0: HTTP 200, 100 rows of 177",
                                        "  EIA api.eia.gov/v2/petroleum/pri/spt/data offset 100: HTTP 200, 77 rows of 177"])

    def test_the_pause_counts_from_the_end_of_the_request_before(self):
        clock = [1000.0]
        eia_api.RUNNER = Stub((200, OTHER["total_zero"]["body"]))
        with mock.patch.object(eia_api, "_now", lambda: clock[0]):
            eia_api.get(SPOT, window(["ZZZZ"], "2026-11-10"))
            self.assertEqual(self.slept, [], "nothing was asked before: no wait")
            clock[0] += 2.5
            eia_api.get(SPOT, window(["ZZZZ"], "2026-11-10"))
            self.assertEqual(self.slept, [3.5])
            clock[0] += 60
            eia_api.get(SPOT, window(["ZZZZ"], "2026-11-10"))
            self.assertEqual(self.slept, [3.5])

    def test_a_page_that_holds_fewer_rows_than_are_due_ends_the_reading(self):
        self.assertEqual(eia_api.PAGE, 5000)
        for name in ("ten_rows", "start_beyond_total"):
            with self.subTest(name=name):
                body = OTHER[name]["body"]
                self.assertEqual(json.loads(body)["response"]["total"], "10043")
                self.assertEqual(len(json.loads(body)["response"]["data"]), 10 if name == "ten_rows" else 0)
                self.assertTrue(json.loads(body)["warnings"], "the warning that comes with such an answer is not what fails the reading")
                stub = Stub((200, body))
                eia_api.RUNNER = stub
                with self.assertRaises(eia_api.EiaAnswerError):
                    eia_api.rows(SPOT, window(["RBRTE"], "2026-11-10"))
                self.assertEqual(len(stub.asked), 1, "no endless loop")

    def test_a_total_of_zero_is_no_row_and_a_warning_alone_fails_nothing(self):
        stub = Stub((200, OTHER["total_zero"]["body"]))
        eia_api.RUNNER = stub
        self.assertEqual(eia_api.rows(SPOT, window(["ZZZZ"], "2026-11-10")), [])
        self.assertEqual(len(stub.asked), 1)
        first = fixture("eia_api_spot_rows_0_99.json")
        self.assertTrue(first["warnings"])
        second = fixture("eia_api_spot_rows_100_176.json")
        self.assertTrue(second["warnings"], "the last page carries the warning too")
        eia_api.RUNNER = Stub((200, json.dumps(first)), (200, json.dumps(second)))
        with mock.patch.object(eia_api, "PAGE", 100):
            self.assertEqual(len(eia_api.rows(SPOT, window(PETROLEUM, "2026-11-23"))), 177)

    def test_a_total_that_changes_between_two_pages_or_is_not_a_number_ends_the_reading(self):
        first = fixture("eia_api_spot_rows_0_99.json")
        second = fixture("eia_api_spot_rows_100_176.json")
        second["response"]["total"] = "178"
        eia_api.RUNNER = Stub((200, json.dumps(first)), (200, json.dumps(second)))
        with mock.patch.object(eia_api, "PAGE", 100), self.assertRaises(eia_api.EiaAnswerError) as e:
            eia_api.rows(SPOT, window(PETROLEUM, "2026-11-23"))
        self.assertIn("changed between two pages", str(e.exception))
        first["response"]["total"] = "many"
        eia_api.RUNNER = Stub((200, json.dumps(first)))
        with mock.patch.object(eia_api, "PAGE", 100), self.assertRaises(eia_api.EiaAnswerError):
            eia_api.rows(SPOT, window(PETROLEUM, "2026-11-23"))

    def test_a_reading_of_more_pages_than_the_limit_is_refused_at_its_first_page(self):
        first = fixture("eia_api_spot_rows_0_99.json")
        first["response"]["total"] = str(100 * eia_api.MAX_PAGES + 1)
        stub = Stub((200, json.dumps(first)))
        eia_api.RUNNER = stub
        with mock.patch.object(eia_api, "PAGE", 100), self.assertRaises(eia_api.EiaAnswerError):
            eia_api.rows(SPOT, window(PETROLEUM, "2026-11-23"))
        self.assertEqual(len(stub.asked), 1)
        self.assertEqual(eia_api.MAX_PAGES, 40)


class Replay(Client):
    def test_a_replay_answers_only_what_was_saved(self):
        replay = eia_api.replay(FIXTURES)
        self.assertEqual(replay(HENRY_HUB_ADDRESS)[0], 200)
        self.assertEqual(json.loads(replay(HENRY_HUB_ADDRESS)[1]), fixture("eia_api_henry_hub_window.json"))
        for address in (HENRY_HUB_ADDRESS.replace("2026-11-10", "2026-11-11"), HENRY_HUB_ADDRESS.replace("offset=0", "offset=5000"),
                        HENRY_HUB_ADDRESS.replace("RNGWHHD", "RBRTE"), "https://example.invalid/v2/natural-gas/pri/fut/data"):
            with self.assertRaises(LookupError):
                replay(address)

    def test_a_replay_of_the_whole_folder_indexes_the_four_answers_that_carry_a_request(self):
        self.assertEqual(eia_api.replay(FIXTURES).answers, 4)
        carrying = []
        for name in sorted(os.listdir(FIXTURES)):
            if name.endswith(".json"):
                doc = fixture(name)
                if isinstance(doc, dict) and isinstance(doc.get("request"), dict) and "command" in doc["request"] and "params" in doc["request"]:
                    carrying.append(name)
        self.assertEqual(carrying, ["eia_api_henry_hub_window.json", "eia_api_spot_rows_0_99.json", "eia_api_spot_rows_100_176.json", "eia_api_spot_window.json"])
        self.assertGreater(len([n for n in os.listdir(FIXTURES) if n.endswith(".json")]), 20, "the folder holds many other JSON files")

    def test_the_request_an_answer_repeats_is_the_one_the_client_builds(self):
        for name, route, params in (("eia_api_spot_window.json", SPOT, {**window(PETROLEUM, "2026-11-10"), "offset": 0, "length": 5000}),
                                    ("eia_api_henry_hub_window.json", HENRY_HUB, {**window(["RNGWHHD"], "2026-11-10"), "offset": 0, "length": 5000}),
                                    ("eia_api_spot_rows_100_176.json", SPOT, {**window(PETROLEUM, "2026-11-23"), "offset": 100, "length": 100})):
            self.assertEqual(eia_api.echo(route, params), fixture(name)["request"], name)
            self.assertEqual(eia_api.asked(eia_api.address(route, params))[0], route)
            self.assertEqual(eia_api.echo(*eia_api.asked(eia_api.address(route, params))), fixture(name)["request"], name)


class Address(Client):
    def test_the_address_of_the_henry_hub_window_is_the_one_that_was_asked(self):
        params = {**window(["RNGWHHD"], "2026-11-10"), "offset": 0, "length": 5000}
        self.assertEqual(eia_api.address(HENRY_HUB, params), HENRY_HUB_ADDRESS)
        self.assertEqual(eia_api.HOST, "api.eia.gov")
        # the order is fixed, whatever the order of the structure
        self.assertEqual(eia_api.address(HENRY_HUB, dict(reversed(list(params.items())))), HENRY_HUB_ADDRESS)
        self.assertEqual(eia_api.address("v2/petroleum/pri/spt", {}), "https://api.eia.gov/v2/petroleum/pri/spt")

    def test_a_route_or_a_value_outside_the_allowed_characters_is_refused(self):
        self.no_process()
        good = {**window(["RNGWHHD"], "2026-11-10"), "offset": 0, "length": 5000}
        for route in ("v1/series", "v2/", "v2/Petroleum", "v2/petroleum?x=1", "v2/petroleum/../x", "https://api.eia.gov/v2/x", "v2/a b", ""):
            with self.subTest(route=route), self.assertRaises(ValueError):
                eia_api.address(route, good)
        for change in ({"start": "2026-11-10&api_key=x"}, {"facets": {"series": ["A B"]}}, {"facets": {"series": ["A&B"]}}, {"facets": {"se ries": ["A"]}},
                       {"sort": [("series", "asc;")]}, {"frequency": "daily#"}, {"data": "value]"}, {"length": "5000 "}, {"api_key": "x"}, {"X-Api-Key": "x"}):
            with self.subTest(change=change), self.assertRaises(ValueError) as e:
                eia_api.address(HENRY_HUB, {**good, **change})
            self.assertNotIn("api_key=x", str(e.exception))
        self.assertNotIn("key", eia_api.address(HENRY_HUB, good).lower())


class SavedAnswers(unittest.TestCase):
    """The files of answers that the tests read hold nothing that could be a key and nothing of a refusal page beyond its heading."""

    def test_no_saved_answer_holds_a_long_run_a_key_header_or_the_rest_of_the_refusal_page(self):
        names = sorted(n for n in os.listdir(FIXTURES) if n.startswith("eia_api_"))
        self.assertEqual(names, ["eia_api_henry_hub_window.json", "eia_api_other_answers.json", "eia_api_spot_rows_0_99.json", "eia_api_spot_rows_100_176.json",
                                 "eia_api_spot_window.json", "eia_api_terms_quotations.json"])
        for name in names:
            with open(os.path.join(FIXTURES, name), encoding="utf-8") as fh:
                text = fh.read()
            self.assertIsNone(re.search(r"[A-Za-z0-9]{32,}", text), name)
            self.assertNotIn("x-api-key", text.lower(), name)
            for after_the_heading in ("Reference", "edgesuite", "permission to access", "&#"):
                self.assertNotIn(after_the_heading, text, name)
        self.assertTrue(OTHER["access_denied"]["body"].endswith("<H1>Access Denied</H1>"))
        self.assertEqual(sorted(OTHER), ["access_denied", "invalid_key", "missing_key", "server_fault", "start_beyond_total", "ten_rows", "total_zero",
                                         "wrong_frequency"])
        for name, answer in OTHER.items():
            self.assertEqual(sorted(answer), ["body", "route", "status"], name)
            self.assertIsInstance(answer["body"], str, name)

    def test_the_two_windows_and_the_two_pages_are_what_the_tests_say_they_are(self):
        spot, henry_hub = fixture("eia_api_spot_window.json"), fixture("eia_api_henry_hub_window.json")
        self.assertEqual((spot["response"]["total"], len(spot["response"]["data"])), ("276", 276))
        self.assertEqual((henry_hub["response"]["total"], len(henry_hub["response"]["data"])), ("25", 25))
        self.assertEqual(sorted({r["series"] for r in spot["response"]["data"]}), sorted(PETROLEUM))
        self.assertEqual({r["series"] for r in henry_hub["response"]["data"]}, {"RNGWHHD"})
        days = sorted({r["period"] for r in spot["response"]["data"] + henry_hub["response"]["data"]})
        self.assertEqual((days[0], days[-1]), ("2026-11-10", "2026-12-15"))
        pages = [fixture("eia_api_spot_rows_0_99.json"), fixture("eia_api_spot_rows_100_176.json")]
        self.assertEqual([(p["response"]["total"], len(p["response"]["data"])) for p in pages], [("177", 100), ("177", 77)])


if __name__ == "__main__":
    unittest.main()
