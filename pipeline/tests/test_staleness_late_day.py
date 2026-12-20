"""The day a monthly source is called late (pipeline/common/staleness.py, reason): a source that the annual job reads on the evening of the 15th (the two
customs sources, kinds month-lag3 and month-lag4) is on time through the 15th, the 16th and the 17th and late from 00:00 UTC of the 18th (READ_MARGIN_DAYS, the
days from 00:00 UTC of the 15th that the job has to read the source and republish the site); a series that is read every week (kind month) is late from the
15th. The instants are tested on both sides of each limit, and the weekly check's own time on the Mondays that are the 15th, the 16th, the 17th and the 18th. The same
instants are tested in TypeScript in web/scripts/status-late-day.test.mjs.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_staleness_late_day.py"
"""
import json
import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

try:
    import yaml  # not a dependency of the pipeline: the checks of GitHub have no YAML reader
except ImportError:
    yaml = None

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))

import staleness as S  # noqa: E402

def slurp(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


TABLE = json.loads(slurp("pipeline", "tests", "fixtures", "month_lag_cases.json"))
CASES = TABLE["cases"]


LAG_KINDS = ("month-lag3", "month-lag4")


def utc(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def instant(case):
    """The instant a case of the table is judged at: its `at`, or noon UTC of its `judged` day."""
    return utc(case["at"]) if case.get("at") else datetime.strptime(case["judged"], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)


def mondays_on_day(day, first=(2027, 1), count=2):
    """The first ``count`` Mondays that are the ``day``th of a month, from the month ``first``: [(year, month)], from the calendar."""
    out, (y, m) = [], first
    while len(out) < count:
        if datetime(y, m, day).weekday() == 0:
            out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def minus_months(y, m, n):
    """The month n months before (y, m) as "YYYY-MM"."""
    k = y * 12 + (m - 1) - n
    return f"{k // 12}-{k % 12 + 1:02d}"


def cron_of(name):
    """The one schedule of a workflow, read as text: no YAML reader is a dependency of the pipeline, and a test that needs one does not run where the
    checks of GitHub run. The line is the one of these workflow files: ``    - cron: "minute hour day month weekday"``."""
    found = re.findall(r'^    - cron: "([^"]+)"[ \t]*(?:#.*)?$', slurp(".github", "workflows", name), re.M)
    if len(found) != 1:
        raise AssertionError(f"{name}: {len(found)} schedule lines read, one expected")
    return found[0]


def job_limit_of(name, job="update"):
    """The ``timeout-minutes`` of a job of a workflow, read as text: the one line at the job's own indentation, before its steps."""
    lines = slurp(".github", "workflows", name).splitlines()
    start = lines.index(f"  {job}:")
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^  \S", lines[i])), len(lines))
    found = [int(m.group(1)) for ln in lines[start:end] if (m := re.match(r"^    timeout-minutes: (\d+)[ \t]*(?:#.*)?$", ln))]
    if len(found) != 1:
        raise AssertionError(f"{name}, job {job}: {len(found)} limits read, one expected")
    return found[0]


def minutes_after_the_scheduled_start(day_offset, hour, minute):
    """Minutes from the scheduled start of the annual job (the 15th) to ``hour``:``minute`` UTC of the day ``day_offset`` days after the 15th."""
    annual = cron_of("update-annual.yml").split()
    return day_offset * 1440 + hour * 60 + minute - (int(annual[1]) * 60 + int(annual[0]))


def comment_above(source, marker):
    """The comment lines (# or // or a block) that stand directly above the line that holds ``marker``."""
    lines = source.splitlines()
    i = next(n for n, ln in enumerate(lines) if marker in ln)
    out = []
    while i > 0 and lines[i - 1].lstrip().startswith(("#", "//", "/*", "*")):
        i -= 1
        out.append(lines[i])
    return " ".join(reversed(out))


def hours_minutes(total):
    return f"{total // 60} hours {total % 60} minutes"


def stale(kind, latest, now):
    """The reason of a source of ``kind`` whose data end at ``latest``, checked a day after its last success, or None."""
    entry = {"last_success": (now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_to": latest, "consecutive_failures": 0}
    with mock.patch.dict(S.TRACKED, {"zz-test": (kind, S.MONTHLY)}):
        return S.reason("zz-test", entry, now)


class TheInstantOfTheLimit(unittest.TestCase):
    def test_a_kind_that_the_job_reads_on_the_15th_is_on_time_at_235959_of_the_17th_and_late_at_000000_of_the_18th(self):
        # month-lag3: latest 2026-10, the limit day is the 15th of January 2027; month-lag4: latest 2026-09, the same day
        for kind, latest in (("month-lag3", "2026-10"), ("month-lag4", "2026-09")):
            for when, late in (("2027-01-15T00:00:00Z", False), ("2027-01-15T22:17:00Z", False), ("2027-01-15T23:59:59Z", False),
                               ("2027-01-16T00:00:00Z", False), ("2027-01-16T13:37:00Z", False), ("2027-01-16T23:59:59Z", False),
                               ("2027-01-17T00:00:00Z", False), ("2027-01-17T12:00:00Z", False), ("2027-01-17T23:59:59Z", False),
                               ("2027-01-18T00:00:00Z", True), ("2027-01-18T12:00:00Z", True), ("2027-01-19T12:00:00Z", True)):
                self.assertEqual(stale(kind, latest, utc(when)) is not None, late, f"{kind} at {when}")

    def test_the_kind_read_every_week_is_late_from_the_25th_the_15th_plus_one_weekly_read_plus_the_margin(self):
        # the instant at which the weekly check wrongly opened "Data stale: bls" and "Data stale: dallasfed" on 15 December 2026 (latest month 2026-10)
        for when, late in (("2026-12-14T23:59:59Z", False), ("2026-12-15T00:00:00Z", False), ("2026-12-15T00:00:01Z", False), ("2026-12-15T10:58:34Z", False),
                           ("2026-12-17T00:00:00Z", False), ("2026-12-18T00:00:00Z", False), ("2026-12-24T23:59:59Z", False),
                           ("2026-12-25T00:00:00Z", True), ("2026-12-25T00:00:01Z", True), ("2026-12-26T12:00:00Z", True)):
            self.assertEqual(stale("month", "2026-10", utc(when)) is not None, late, when)
        # across a year end: the latest month 2026-11 is on time through 24 January 2027 and late from the first instant of the 25th
        self.assertIsNone(stale("month", "2026-11", utc("2027-01-24T23:59:59Z")))
        self.assertIsNotNone(stale("month", "2026-11", utc("2027-01-25T00:00:00Z")))
        # the two kinds read on the 15th are unchanged: late from the 18th
        self.assertIsNone(stale("month-lag3", "2026-10", utc("2027-01-17T23:59:59Z")))
        self.assertIsNotNone(stale("month-lag3", "2026-10", utc("2027-01-18T00:00:00Z")))
        self.assertIsNone(stale("month-lag4", "2026-09", utc("2027-01-17T23:59:59Z")))
        self.assertIsNotNone(stale("month-lag4", "2026-09", utc("2027-01-18T00:00:00Z")))

    def test_the_weekly_read_is_one_named_constant_in_each_language_and_the_two_are_equal(self):
        ts = slurp("web", "src", "lib", "status.ts")
        web = re.findall(r"^export const WEEKLY_READ_DAYS = (\d+);$", ts, re.M)
        self.assertEqual(len(web), 1)
        self.assertEqual(int(web[0]), S.WEEKLY_READ_DAYS)
        self.assertEqual(S.WEEKLY_READ_DAYS, 7, "the longest wait for the next weekly run")
        self.assertEqual(S.WEEKLY_READ_DAYS + S.READ_MARGIN_DAYS, 10, "from the 15th to the 25th")
        for text_, name in ((slurp("pipeline", "common", "staleness.py"), "WEEKLY_READ_DAYS = "), (ts, "export const WEEKLY_READ_DAYS = ")):
            self.assertIn("weekly", comment_above(text_, name).lower(), name)
        # the two rules read the constant, with the margin, and nowhere else hold a number of days for the kind month
        self.assertIn("WEEKLY_READ_DAYS + READ_MARGIN_DAYS", slurp("pipeline", "common", "staleness.py"))
        self.assertIn("WEEKLY_READ_DAYS + READ_MARGIN_DAYS", ts)

    def test_the_limit_day_in_the_next_year(self):
        for kind, latest in (("month-lag4", "2026-11"), ("month-lag3", "2026-12")):
            self.assertIsNone(stale(kind, latest, utc("2027-03-17T23:59:59Z")), kind)
            self.assertIsNotNone(stale(kind, latest, utc("2027-03-18T00:00:00Z")), kind)

    def test_the_kinds_read_on_the_15th_are_the_two_customs_sources_and_no_other(self):
        self.assertEqual(sorted(S.READ_ON_THE_15TH), ["month-lag3", "month-lag4"])
        self.assertEqual(sorted(k for k, _ in S.TRACKED.values() if k in S.READ_ON_THE_15TH), ["month-lag3", "month-lag4"])
        self.assertEqual(sorted(s for s, (k, _) in S.TRACKED.items() if k in S.READ_ON_THE_15TH), ["customs-census", "customs-comext"])
        # the web rule names the same kinds
        ts = slurp("web", "src", "lib", "status.ts")
        listed = re.search(r"const READ_ON_THE_15TH: Kind\[\] = \[([^\]]*)\]", ts)
        self.assertIsNotNone(listed)
        self.assertEqual(sorted(re.findall(r"'([^']+)'", listed.group(1))), sorted(S.READ_ON_THE_15TH))

    def test_the_margin_is_one_named_constant_in_each_language_and_the_two_are_equal(self):
        ts = slurp("web", "src", "lib", "status.ts")
        web = re.findall(r"^export const READ_MARGIN_DAYS = (\d+);$", ts, re.M)
        self.assertEqual(len(web), 1)
        self.assertEqual(int(web[0]), S.READ_MARGIN_DAYS)
        self.assertEqual(S.READ_MARGIN_DAYS, 3)
        # the constant is the only place that holds the number of days: the two rules read it
        self.assertIn("READ_MARGIN_DAYS : WEEKLY_READ_DAYS + READ_MARGIN_DAYS) * DAY_MS", ts)
        self.assertIn("timedelta(days=READ_MARGIN_DAYS if kind in READ_ON_THE_15TH else WEEKLY_READ_DAYS + READ_MARGIN_DAYS)", slurp("pipeline", "common", "staleness.py"))
        # each says that it is an assumption of the Atlas where it is defined: in the comment lines just above the definition
        for text_, name in ((slurp("pipeline", "common", "staleness.py"), "READ_MARGIN_DAYS = "), (ts, "export const READ_MARGIN_DAYS = ")):
            self.assertIn("Atlas assumption", comment_above(text_, name), name)

    def test_the_reason_still_names_the_15th_as_the_day_it_should_have_been_read_by(self):
        why = stale("month-lag4", "2026-09", utc("2027-01-18T00:00:00Z"))
        self.assertEqual(why, "the latest month is 2026-09; the month after it should have been read by the 15th of 2027-01")

    def test_the_reason_of_the_kind_read_every_week_names_the_15th_and_the_25th(self):
        self.assertEqual(stale("month", "2026-10", utc("2026-12-25T00:00:00Z")),
                         "the latest month is 2026-10; the month after it should have been published by the 15th of 2026-12 and read by the 25th")
        self.assertEqual(stale("month", "2026-11", utc("2027-01-25T00:00:00Z")),
                         "the latest month is 2026-11; the month after it should have been published by the 15th of 2027-01 and read by the 25th")


class TheWeeklyCheckOnTheMondaysAroundTheReading(unittest.TestCase):
    """check-staleness.yml runs on Mondays at 13:37 UTC and update-annual.yml on the 15th at 22:17 UTC: on a Monday that is the 15th the check comes
    nine hours before the reading, on a Monday that is the 16th 15 hours 20 minutes after the scheduled start, on a Monday that is the 17th 39 hours
    20 minutes after it, and on a Monday that is the 18th 63 hours 20 minutes after it, when the margin has passed."""

    def test_the_mondays_are_the_ones_the_calendar_gives(self):
        self.assertEqual(mondays_on_day(15)[:2], [(2027, 2), (2027, 3)])
        self.assertEqual(mondays_on_day(16, count=1), [(2027, 8)])
        self.assertEqual(mondays_on_day(17, count=1), [(2027, 5)])
        self.assertEqual(mondays_on_day(18, count=2), [(2027, 1), (2027, 10)])
        mondays = [(y, m) for y in (2027,) for m in range(1, 13) if datetime(y, m, 15).weekday() == 0]
        self.assertEqual([m for y, m in mondays if m < 4], [2, 3], "no other Monday that is the 15th in the first months of 2027")
        for day, (y, m) in ((15, (2027, 2)), (16, (2027, 8)), (17, (2027, 5)), (18, (2027, 1))):
            self.assertEqual(utc(f"{y}-{m:02d}-{day}T13:37:00Z").weekday(), 0)

    def test_the_times_of_the_two_workflows_are_the_ones_the_comparison_uses(self):
        self.assertEqual(cron_of("check-staleness.yml"), "37 13 * * 1")
        self.assertEqual(cron_of("update-annual.yml"), "17 22 15 * *")

    def test_a_yaml_reader_reads_the_same_times_and_the_same_limit_as_the_text_reading(self):
        if yaml is None:
            self.skipTest("no YAML reader on this machine (none is a dependency of the pipeline); the tests of the two times and of the limit read them as text")
        for name in ("check-staleness.yml", "update-annual.yml"):
            doc = yaml.safe_load(slurp(".github", "workflows", name))
            # a YAML reader of version 1.1 reads the key ``on`` as the boolean true
            schedule = (doc[True] if True in doc else doc["on"])["schedule"]
            self.assertEqual([entry["cron"] for entry in schedule], [cron_of(name)], name)
        self.assertEqual(yaml.safe_load(slurp(".github", "workflows", "update-annual.yml"))["jobs"]["update"]["timeout-minutes"], job_limit_of("update-annual.yml"))

    def test_the_two_durations_of_the_documents_are_derived_from_the_two_workflows(self):
        """The 18th at 00:00 UTC is 49 hours 43 minutes after the scheduled start of the job, and the weekly check on a Monday that is the 18th is 63 hours
        20 minutes after it; the margin is the three days of READ_MARGIN_DAYS from 00:00 UTC of the 15th."""
        limit = minutes_after_the_scheduled_start(S.READ_MARGIN_DAYS, 0, 0)
        monday_18 = minutes_after_the_scheduled_start(S.READ_MARGIN_DAYS, 13, 37)
        monday_17 = minutes_after_the_scheduled_start(S.READ_MARGIN_DAYS - 1, 13, 37)
        monday_16 = minutes_after_the_scheduled_start(1, 13, 37)
        self.assertEqual((hours_minutes(limit), hours_minutes(monday_18), hours_minutes(monday_17), hours_minutes(monday_16)),
                         ("49 hours 43 minutes", "63 hours 20 minutes", "39 hours 20 minutes", "15 hours 20 minutes"))
        # the check on a Monday that is the 18th is after the limit, the ones on the 17th and the 16th are before it, the one on the 15th is before the reading
        self.assertGreater(monday_18, limit)
        self.assertLess(monday_17, limit)
        self.assertLess(monday_16, limit)
        self.assertLess(minutes_after_the_scheduled_start(0, 13, 37), 0)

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

    def test_neither_row_is_late_at_the_check_of_a_Monday_that_is_the_16th_or_the_17th_and_both_are_at_the_check_of_a_Monday_that_is_the_18th(self):
        (y16, m16), (y17, m17), (y18, m18) = (mondays_on_day(d, count=1)[0] for d in (16, 17, 18))
        for source, kind in (("customs-census", "month-lag3"), ("customs-comext", "month-lag4")):
            lag = S.MONTH_LAG[kind]
            on16 = utc(f"{y16}-{m16:02d}-16T13:37:00Z")
            on17 = utc(f"{y17}-{m17:02d}-17T13:37:00Z")
            on18 = utc(f"{y18}-{m18:02d}-18T13:37:00Z")
            self.assertEqual((on16.weekday(), on17.weekday(), on18.weekday()), (0, 0, 0))

            def held(y, m):
                return {"last_success": f"{minus_months(y, m, 1)}-15T22:40:00Z", "data_to": minus_months(y, m, lag), "consecutive_failures": 0}
            self.assertIsNone(S.reason(source, held(y16, m16), on16), source)
            self.assertIsNone(S.reason(source, held(y17, m17), on17), source)
            held18 = held(y18, m18)
            why = S.reason(source, held18, on18)
            self.assertEqual(why, f"the latest month is {held18['data_to']}; the month after it should have been read by the 15th of {y18}-{m18:02d}", source)
            # the issue "Data stale: <source>" is opened by that check and the source is fresh at the next weekly check that finds it read
            self.assertEqual(list(S.check({"sources": {source: held18}}, now=on18)["stale"]), [source])
            read = {**held18, "last_success": f"{y18}-{m18:02d}-19T00:40:00Z", "data_to": minus_months(y18, m18, lag - 1)}
            self.assertEqual(S.check({"sources": {source: read}}, now=on18 + timedelta(days=7)), {"stale": {}, "fresh": [source]})

    def test_a_series_read_every_week_is_late_at_the_first_check_after_the_25th_as_the_documents_say(self):
        # Monday 15 and Monday 22 February 2027: the month after December may not have reached the site yet; Monday 1 March: it should have
        entry = {"last_success": "2027-02-12T12:00:00Z", "data_to": "2026-12", "consecutive_failures": 0}
        for day, late in (("2027-02-15", False), ("2027-02-22", False), ("2027-03-01", True)):
            monday = utc(f"{day}T13:37:00Z")
            self.assertEqual(monday.weekday(), 0)
            self.assertEqual(S.reason("wb-pink", entry, monday) is not None, late, day)
        self.assertIsNone(S.reason("wb-pink", entry, utc("2027-02-24T23:59:59Z")))
        self.assertIsNotNone(S.reason("wb-pink", entry, utc("2027-02-25T00:00:00Z")))


class TheTableOfCases(unittest.TestCase):
    def has(self, kind, latest, judged):
        found = [c for c in CASES if c["kind"] == kind and c["latest"] == latest and c["judged"] == judged]
        return found[0] if found else None

    def test_the_table_holds_the_15th_the_16th_the_17th_and_the_18th_for_each_of_the_three_kinds(self):
        for kind in ("month", "month-lag3", "month-lag4"):
            for day in ("15", "16", "17", "18"):
                on_day = [c for c in CASES if c["kind"] == kind and c["judged"].endswith("-" + day)]
                self.assertTrue(on_day, f"{kind} on the {day}th")
                if day == "18" and kind != "month":
                    self.assertIn(True, {c["stale"] for c in on_day}, f"{kind} on the 18th: a source whose limit day was the 15th is late")
                else:
                    self.assertEqual({c["stale"] for c in on_day}, {False}, f"{kind} on the {day}th: no kind is late before the 18th")
        # the 25th is the day of the lateness of the kind read every week
        for latest, first, last in (("2026-10", "2026-12-24", "2026-12-25"), ("2026-11", "2027-01-24", "2027-01-25")):
            before = [c for c in CASES if c["kind"] == "month" and c["latest"] == latest and c["judged"] == first]
            after = [c for c in CASES if c["kind"] == "month" and c["latest"] == latest and c["judged"] == last]
            self.assertEqual({c["stale"] for c in before}, {False}, f"month {latest} on {first}")
            self.assertEqual({c["stale"] for c in after}, {True}, f"month {latest} on {last}")
            self.assertTrue(any(c.get("at") for c in before + after), f"month {latest}: the instants on both sides of the limit are cases")

    def test_every_case_agrees_with_the_rule_written_out_from_its_date(self):
        """The limit day is the 15th of the month of the latest month plus the lag; a lag kind is late from READ_MARGIN_DAYS days after it, at 00:00 UTC,
        and the kind month from WEEKLY_READ_DAYS plus READ_MARGIN_DAYS days after it. The cases are judged at noon, or at their own instant."""
        for c in CASES:
            y, m = map(int, c["latest"].split("-"))
            k = y * 12 + (m - 1) + S.MONTH_LAG[c["kind"]]
            limit = datetime(k // 12, k % 12 + 1, 15, tzinfo=timezone.utc)
            first_late = limit + timedelta(days=S.READ_MARGIN_DAYS if c["kind"] in LAG_KINDS else S.WEEKLY_READ_DAYS + S.READ_MARGIN_DAYS)
            self.assertEqual(instant(c) >= first_late, c["stale"], c)

    def test_the_case_that_the_lag_of_four_months_keeps_fresh_for_eurostat_keeps_its_meaning(self):
        three, four = self.has("month-lag3", "2026-09", "2026-12-18"), self.has("month-lag4", "2026-09", "2026-12-18")
        self.assertIsNotNone(three)
        self.assertIsNotNone(four)
        self.assertEqual((three["stale"], four["stale"]), (True, False), "the same latest month and day: late for the lag of three, fresh for the lag of four")
        self.assertIn("lag of four months, not three", three["note"])

    def test_the_mondays_that_are_the_15th_the_16th_the_17th_and_the_18th_are_among_the_cases_with_the_latest_month_for_which_the_rule_bites(self):
        mondays = ([(15, y, m) for y, m in mondays_on_day(15)] + [(16, y, m) for y, m in mondays_on_day(16, count=1)]
                   + [(17, y, m) for y, m in mondays_on_day(17, count=1)] + [(18, y, m) for y, m in mondays_on_day(18)])
        for day, y, m in mondays:
            judged = f"{y}-{m:02d}-{day}"
            for kind in LAG_KINDS:
                case = self.has(kind, minus_months(y, m, S.MONTH_LAG[kind]), judged)
                self.assertIsNotNone(case, f"{kind} on Monday {judged}")
                self.assertEqual(case["stale"], day == 18, case)
            if day != 15 or (y, m) == (2027, 2):
                case = self.has("month", minus_months(y, m, S.MONTH_LAG["month"]), judged)
                self.assertIsNotNone(case, f"month on Monday {judged}")
                self.assertFalse(case["stale"], f"the kind read every week is not late before the 25th: {case}")

    def test_the_about_of_the_table_says_the_rule_as_it_is(self):
        about = TABLE["about"]
        for words in ("late from the 15th of month M plus the lag of its kind", "month-lag3, month-lag4", "on time through the 15th, the 16th and the 17th",
                      "late from 00:00 UTC of the 18th", "READ_MARGIN_DAYS", "late from 00:00 UTC of the 25th", "WEEKLY_READ_DAYS"):
            self.assertIn(words, about)
        self.assertNotIn("has passed", about)
        self.assertNotIn("late from the 16th", about)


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

    def test_the_paragraph_of_updating_says_the_18th_the_15th_to_the_17th_on_time_and_what_a_late_job_does(self):
        p = self.paragraph
        for words in ("late from 00:00 UTC of the 18th of the fourth month after the latest month", "late from 00:00 UTC of the 25th of the second month",
                      "`WEEKLY_READ_DAYS`", "the month after it should have been published by the 15th of <month> and read by the 25th", "A newer month should have been published by the 15th of <month> and read by the 25th",
                      "on time through the 15th, the 16th and the 17th", "on a Monday that is the 15th comes before the reading",
                      "`READ_MARGIN_DAYS`, an Atlas assumption", "`month-lag3`", "is late from the 18th as well", "would call the source late",
                      "would close at the next weekly check", "month_lag_cases.json", "the Mondays that are the 15th, the 16th, the 17th and the 18th",
                      "A newer month should have been published by now.", "the publication that follows the job's commit"):
            self.assertIn(words, p)
        self.assertNotIn("has passed", p)
        self.assertNotIn("late from the 16th", p)

    def test_the_hours_between_the_job_and_the_checks_are_those_of_the_two_workflows(self):
        limit = minutes_after_the_scheduled_start(S.READ_MARGIN_DAYS, 0, 0)
        monday_18 = minutes_after_the_scheduled_start(S.READ_MARGIN_DAYS, 13, 37)
        monday_17 = minutes_after_the_scheduled_start(S.READ_MARGIN_DAYS - 1, 13, 37)
        monday_16 = minutes_after_the_scheduled_start(1, 13, 37)
        staleness = re.sub(r"\s+", " ", slurp("pipeline", "common", "staleness.py"))
        for d in (limit, monday_18, monday_17):
            self.assertIn(f"{hours_minutes(d)} after the scheduled start of the job", self.paragraph)
        for d in (limit, monday_18):
            self.assertIn(f"{hours_minutes(d)} after the scheduled start", staleness)
        self.assertIn(f"{hours_minutes(monday_16)} after the scheduled start of the job", self.paragraph)
        # each duration with the day it belongs to: a sentence left at another day would keep its figure
        late_day = 15 + S.READ_MARGIN_DAYS
        self.assertIn(f"The {late_day}th at 00:00 UTC is {hours_minutes(limit)} after the scheduled start of the job", self.paragraph)
        self.assertIn(f"Monday that is the {late_day}th comes {hours_minutes(monday_18)} after the scheduled start of the job", self.paragraph)
        self.assertIn(f"on a Monday that is the {late_day - 1}th it comes {hours_minutes(monday_17)} after the scheduled start of the job", self.paragraph)
        self.assertIn(f"The {late_day}th at 00:00 UTC is {hours_minutes(limit)} after the scheduled start of the job", staleness)
        self.assertIn(f"on a Monday that is the {late_day}th, {hours_minutes(monday_18)} after the scheduled start", staleness)
        # the days on time and the day of the lateness, in the module's own statement of the rule
        self.assertIn(f"late from 00:00 UTC of the {late_day}th of M+3 (month-lag3), or of M+4 (month-lag4", staleness)
        self.assertIn(f"on time through the 15th, the {late_day - 2}th and the {late_day - 1}th (READ_MARGIN_DAYS, an Atlas assumption", staleness)
        self.assertIn(f"on a Monday that is the 15th, the {late_day - 2}th or the {late_day - 1}th does not call the source late", staleness)
        self.assertIn("scheduled for 22:17 UTC", self.paragraph)
        self.assertIn("three days from 00:00 UTC of the 15th", self.paragraph)
        self.assertEqual(S.READ_MARGIN_DAYS, 3)

    def test_the_largest_start_delay_that_still_republishes_before_the_18th_is_derived_from_the_limit_of_the_job(self):
        """The paragraph says that the site is republished after 00:00 UTC of the 18th only for a start more than 44 hours 58 minutes late even if the job
        ran to its limit: 49 hours 43 minutes less the job's timeout of 285 minutes."""
        job_limit = job_limit_of("update-annual.yml")
        limit = minutes_after_the_scheduled_start(S.READ_MARGIN_DAYS, 0, 0)
        late_start = limit - job_limit
        self.assertEqual(job_limit, 285)
        self.assertEqual(hours_minutes(late_start), "44 hours 58 minutes")
        self.assertIn(f"more than {hours_minutes(late_start)} late even if the job ran to its limit of {job_limit} minutes", self.paragraph)

    def test_the_census_sentence_and_the_methodology_sentence_say_the_18th(self):
        self.assertIn("is judged late from the 18th of the third month after its latest month", self.census)
        self.assertIn("late from the eighteenth of the fourth month after its latest month", self.method)
        self.assertNotIn("the fifteenth of the fourth month", self.method)
        self.assertNotIn("seventeenth", self.method)
        self.assertNotIn("sixteenth", self.method)

    def test_the_docstring_and_the_comments_of_the_two_implementations_say_the_18th(self):
        doc = re.sub(r"\s+", " ", slurp("pipeline", "common", "staleness.py"))
        self.assertIn("late from 00:00 UTC of the 18th of M+3 (month-lag3), or of M+4 (month-lag4", doc)
        self.assertIn("The source is late from 00:00 UTC of the 25th of M+2", doc)
        self.assertIn("on time through the 15th, the 16th and the 17th", doc)
        self.assertNotIn("16th of M+", doc)
        self.assertNotIn("17th of M+", doc)
        ts = re.sub(r"\s+", " ", slurp("web", "src", "lib", "status.ts"))
        self.assertIn("so the row is late only from the 18th of M+4", ts)
        self.assertIn("late only from the 18th of M+3", ts)
        self.assertIn("late from 00:00 UTC of the 18th", ts)
        self.assertNotIn("16th of M+", ts)
        self.assertNotIn("17th of M+", ts)

    def test_the_sentence_of_the_reason_and_the_sentence_of_the_page_are_still_the_ones_the_rule_gives(self):
        # the reason names the 15th, the day by which the job should have read the month; the page says the month should have been published by now
        self.assertEqual(stale("month-lag3", "2026-10", utc("2027-01-18T00:00:00Z")), "the latest month is 2026-10; the month after it should have been read by the 15th of 2027-01")
        self.assertIn("'A newer month should have been published by now.'", slurp("web", "src", "lib", "status.ts"))


if __name__ == "__main__":
    unittest.main()
