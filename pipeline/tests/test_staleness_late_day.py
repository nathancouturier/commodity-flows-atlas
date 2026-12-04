"""The day a monthly source is called late (pipeline/common/staleness.py, reason): a source that the annual job reads on the evening of the 15th (the two
customs sources, kinds month-lag3 and month-lag4) is on time through the whole of that day and late from 00:00 UTC of the 16th; a series that is read every
week (kind month) is late from the 15th. The instants are tested on both sides of each limit, and the weekly check's own time on the two Mondays that are
the 15th. The same instants are tested in TypeScript in web/scripts/status-late-day.test.mjs.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_staleness_late_day.py"
"""
import json
import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))

import staleness as S  # noqa: E402

def slurp(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


TABLE = json.loads(slurp("pipeline", "tests", "fixtures", "month_lag_cases.json"))
CASES = TABLE["cases"]


def utc(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def stale(kind, latest, now):
    """The reason of a source of ``kind`` whose data end at ``latest``, checked a day after its last success, or None."""
    entry = {"last_success": (now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_to": latest, "consecutive_failures": 0}
    with mock.patch.dict(S.TRACKED, {"zz-test": (kind, S.MONTHLY)}):
        return S.reason("zz-test", entry, now)


class TheInstantOfTheLimit(unittest.TestCase):
    def test_a_kind_that_the_job_reads_on_the_15th_is_on_time_at_235959_and_late_at_000000_of_the_16th(self):
        # month-lag3: latest 2026-10, the limit day is the 15th of January 2027; month-lag4: latest 2026-09, the same day
        for kind, latest in (("month-lag3", "2026-10"), ("month-lag4", "2026-09")):
            for when, late in (("2027-01-15T00:00:00Z", False), ("2027-01-15T22:17:00Z", False), ("2027-01-15T23:59:59Z", False),
                               ("2027-01-16T00:00:00Z", True), ("2027-01-17T12:00:00Z", True)):
                self.assertEqual(stale(kind, latest, utc(when)) is not None, late, f"{kind} at {when}")

    def test_the_kind_read_every_week_is_late_from_the_15th_as_it_was(self):
        for when, late in (("2026-12-14T23:59:59Z", False), ("2026-12-15T00:00:00Z", False), ("2026-12-15T00:00:01Z", True), ("2026-12-15T12:00:00Z", True)):
            self.assertEqual(stale("month", "2026-10", utc(when)) is not None, late, when)

    def test_the_limit_day_in_the_next_year(self):
        for kind, latest in (("month-lag4", "2026-11"), ("month-lag3", "2026-12")):
            self.assertIsNone(stale(kind, latest, utc("2027-03-15T23:59:59Z")), kind)
            self.assertIsNotNone(stale(kind, latest, utc("2027-03-16T00:00:00Z")), kind)

    def test_the_kinds_read_on_the_15th_are_the_two_customs_sources_and_no_other(self):
        self.assertEqual(sorted(S.READ_ON_THE_15TH), ["month-lag3", "month-lag4"])
        self.assertEqual(sorted(k for k, _ in S.TRACKED.values() if k in S.READ_ON_THE_15TH), ["month-lag3", "month-lag4"])
        self.assertEqual(sorted(s for s, (k, _) in S.TRACKED.items() if k in S.READ_ON_THE_15TH), ["customs-census", "customs-comext"])
        # the web rule names the same kinds
        ts = slurp("web", "src", "lib", "status.ts")
        listed = re.search(r"const READ_ON_THE_15TH: Kind\[\] = \[([^\]]*)\]", ts)
        self.assertIsNotNone(listed)
        self.assertEqual(sorted(re.findall(r"'([^']+)'", listed.group(1))), sorted(S.READ_ON_THE_15TH))

    def test_the_reason_still_names_the_15th_as_the_day_it_should_have_been_read_by(self):
        why = stale("month-lag4", "2026-09", utc("2027-01-16T00:00:00Z"))
        self.assertEqual(why, "the latest month is 2026-09; the month after it should have been read by the 15th of 2027-01")


class TheWeeklyCheckOnAMondayThatIsThe15th(unittest.TestCase):
    """check-staleness.yml runs on Mondays at 13:37 UTC and update-annual.yml on the 15th at 22:17 UTC: on a Monday that is the 15th the check comes
    nine hours before the reading."""

    def test_the_two_mondays_are_the_ones_the_calendar_gives(self):
        mondays = [(y, m) for y in (2027,) for m in range(1, 13) if datetime(y, m, 15).weekday() == 0]
        self.assertEqual(mondays[:2], [(2027, 2), (2027, 3)])
        self.assertEqual([m for y, m in mondays if m < 4], [2, 3], "no other Monday that is the 15th in the first months of 2027")

    def test_the_times_of_the_two_workflows_are_the_ones_the_comparison_uses(self):
        check = yaml.safe_load(slurp(".github", "workflows", "check-staleness.yml"))
        annual = yaml.safe_load(slurp(".github", "workflows", "update-annual.yml"))
        self.assertEqual(check[True]["schedule"][0]["cron"], "37 13 * * 1")
        self.assertEqual(annual[True]["schedule"][0]["cron"], "17 22 15 * *")

    def test_the_census_row_holding_november_is_on_time_at_the_check_of_15_february_2027_and_late_a_week_after(self):
        monday = utc("2027-02-15T13:37:00Z")
        self.assertEqual(monday.weekday(), 0)
        entry = {"last_success": "2027-01-15T22:40:00Z", "data_to": "2026-11", "consecutive_failures": 0}
        self.assertIsNone(S.reason("customs-census", entry, monday))
        week = monday + timedelta(days=7)
        self.assertEqual(S.reason("customs-census", entry, week), "the latest month is 2026-11; the month after it should have been read by the 15th of 2027-02")
        self.assertEqual(list(S.check({"sources": {"customs-census": entry}}, now=week)["stale"]), ["customs-census"])
        self.assertEqual(S.check({"sources": {"customs-census": entry}}, now=monday), {"stale": {}, "fresh": ["customs-census"]})

    def test_the_eurostat_row_holding_november_is_on_time_at_the_check_of_15_march_2027_and_late_a_week_after(self):
        monday = utc("2027-03-15T13:37:00Z")
        self.assertEqual(monday.weekday(), 0)
        entry = {"last_success": "2027-02-15T22:40:00Z", "data_to": "2026-11", "consecutive_failures": 0}
        self.assertIsNone(S.reason("customs-comext", entry, monday))
        self.assertIsNotNone(S.reason("customs-comext", entry, monday + timedelta(days=7)))

    def test_a_series_read_every_week_is_late_at_that_check_as_the_documents_say(self):
        monday = utc("2027-02-15T13:37:00Z")
        entry = {"last_success": "2027-02-12T12:00:00Z", "data_to": "2026-12", "consecutive_failures": 0}
        self.assertIsNotNone(S.reason("wb-pink", entry, monday))
        self.assertIsNone(S.reason("wb-pink", entry, monday - timedelta(days=1)))


class TheTableOfCases(unittest.TestCase):
    def test_the_table_holds_the_15th_itself_for_each_of_the_three_kinds(self):
        for kind in ("month", "month-lag3", "month-lag4"):
            on_15th = [c for c in CASES if c["kind"] == kind and c["judged"].endswith("-15")]
            self.assertTrue(on_15th, kind)
            self.assertEqual({c["stale"] for c in on_15th}, {kind == "month"}, f"{kind}: the lag kinds are not late on the 15th, the kind month is")

    def test_the_two_mondays_are_among_the_cases(self):
        have = {(c["kind"], c["latest"], c["judged"]) for c in CASES}
        self.assertIn(("month-lag3", "2026-11", "2027-02-15"), have)
        self.assertIn(("month-lag4", "2026-11", "2027-03-15"), have)

    def test_the_about_of_the_table_says_the_rule_as_it_is(self):
        about = TABLE["about"]
        for words in ("late from the 15th of month M plus the lag of its kind", "month-lag3, month-lag4", "late from the 16th, 00:00 UTC"):
            self.assertIn(words, about)
        self.assertNotIn("has passed", about)


class TheSentencesThatStateTheRule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = slurp("docs", "UPDATING.md")
        i = raw.index("**When the source is late.**")
        cls.paragraph = re.sub(r"\s+", " ", raw[i: raw.index("**What a refusal by the checks of the finish action costs.**", i)])
        j = raw.index("- **The step of the job.** `update_monthly_trade.py` reads the files of the Census")
        cls.census = re.sub(r"\s+", " ", raw[j: raw.index("\n- **", j + 1)])
        meth = slurp("METHODOLOGY.md")
        k = meth.index("- **Schedule and checks.**")
        cls.method = re.sub(r"\s+", " ", meth[k: meth.index("- **Terms.**", k)])

    def test_the_paragraph_of_updating_says_the_16th_the_whole_day_of_the_15th_and_what_a_late_job_does(self):
        p = self.paragraph
        for words in ("late from 00:00 UTC of the 16th of the fourth month after the latest month", "late from the 15th of the second month",
                      "on time through the whole of that day", "on a Monday that is the 15th comes before the reading",
                      "`month-lag3`", "is late from the 16th as well", "would call the source late before it was read",
                      "would close at the next weekly check", "month_lag_cases.json", "the Mondays that are the 15th"):
            self.assertIn(words, p)
        self.assertNotIn("has passed", p)

    def test_the_hours_between_the_job_and_the_check_of_the_16th_are_those_of_the_two_workflows(self):
        import yaml as y
        annual = y.safe_load(slurp(".github", "workflows", "update-annual.yml"))[True]["schedule"][0]["cron"].split()
        check = y.safe_load(slurp(".github", "workflows", "check-staleness.yml"))[True]["schedule"][0]["cron"].split()
        start, weekly = int(annual[1]) * 60 + int(annual[0]), int(check[1]) * 60 + int(check[0]) + 24 * 60
        gap = weekly - start
        self.assertIn(f"{gap // 60} hours {gap % 60} minutes after the scheduled start", self.paragraph)
        self.assertIn(f"{gap // 60} hours {gap % 60} minutes after the scheduled start", re.sub(r"\s+", " ", slurp("pipeline", "common", "staleness.py")))
        self.assertIn("scheduled for 22:17 UTC", self.paragraph)

    def test_the_census_sentence_and_the_methodology_sentence_say_the_16th(self):
        self.assertIn("is judged late from the 16th of the third month after its latest month", self.census)
        self.assertIn("late from the sixteenth of the fourth month after its latest month", self.method)
        self.assertNotIn("the fifteenth of the fourth month", self.method)

    def test_the_docstring_and_the_comments_of_the_two_implementations_say_the_16th(self):
        doc = re.sub(r"\s+", " ", slurp("pipeline", "common", "staleness.py"))
        self.assertIn("late from 00:00 UTC of the 16th of M+3 (month-lag3), or of M+4 (month-lag4", doc)
        self.assertIn("is late from 00:00 UTC of the 15th of M+2", doc)
        ts = re.sub(r"\s+", " ", slurp("web", "src", "lib", "status.ts"))
        self.assertIn("so the row is late only from the 16th of M+4", ts)
        self.assertIn("late only from the 16th of M+3", ts)
        self.assertIn("late from 00:00 UTC of the 16th", ts)


if __name__ == "__main__":
    unittest.main()
