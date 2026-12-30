"""Tests of the scheduled update machinery: the status module (a step that stopped before it recorded anything, two
jobs that wrote the status files at the same time, the alert thresholds), the staleness check, the checks of the
downloaded inputs (a renamed column, a decorated header, a missing commodity or series), the time limit of a source
in update_annual.py, the identification of the downloader, and the table of DATA_SOURCES.md beside the registry it prints.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_update_jobs.py"
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("", "common", "annual"):
    p = os.path.join(ROOT, "pipeline", sub) if sub else os.path.join(ROOT, "pipeline")
    if p not in sys.path:
        sys.path.insert(0, p)

import inputs as I  # noqa: E402
import sources_table  # noqa: E402
import staleness as S  # noqa: E402
import status  # noqa: E402


class StatusSandbox(unittest.TestCase):
    """The status module writes into a temporary folder, never into data/_status."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.patch = mock.patch.multiple(status, UPDATES=os.path.join(self.tmp, "updates.json"),
                                         LOG=os.path.join(self.tmp, "log.jsonl"), JOURNAL=os.path.join(self.tmp, "journal"))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def since(self):
        time.sleep(1.05)  # the status times have a resolution of one second: what came before is an earlier run
        return status._now()


class InterruptedStep(StatusSandbox):
    SOURCES = ["usda-psd", "eia-intl", "baci", "?faostat", "?wna", "?build-freight", "?build-commodities"]

    def test_a_step_that_crashed_before_any_source_records_every_source_it_always_runs(self):
        status.record_success("usda-psd")  # an earlier run
        since = self.since()
        failed = status.interrupted(since, self.SOURCES, "step did not finish")
        self.assertEqual(failed, ["usda-psd", "eia-intl", "baci"])
        e = status.get("usda-psd")
        self.assertEqual(e["consecutive_failures"], 1)
        self.assertEqual(e["last_error"], "step did not finish")
        self.assertIsNotNone(e["last_success"])  # the previous good counts are kept
        self.assertNotIn("build-freight", status.load()["sources"])

    def test_a_step_killed_in_the_middle_records_only_the_source_it_was_working_on(self):
        since = self.since()
        status.begin("usda-psd")
        status.record_success("usda-psd", note="updated")
        status.begin("faostat")
        status.end("faostat")  # checked recently: skipped on purpose
        status.begin("eia-intl")  # killed here (timeout)
        failed = status.interrupted(since, self.SOURCES, "step did not finish")
        self.assertEqual(failed, ["eia-intl"])
        self.assertEqual(status.get("usda-psd")["consecutive_failures"], 0)
        self.assertNotIn("faostat", status.load()["sources"])
        self.assertNotIn("baci", status.load()["sources"])  # not reached: the next run does it

    def test_a_build_step_killed_by_the_timeout_is_recorded_and_alerts_at_once(self):
        since = self.since()
        for s in ("usda-psd", "eia-intl", "baci"):
            status.begin(s)
            status.record_success(s)
        status.begin("build-freight")  # build_lanes.py ran past the step's time limit
        self.assertEqual(status.interrupted(since, self.SOURCES, "step did not finish"), ["build-freight"])
        self.assertIn("build-freight", status.failing())

    def test_marks_of_an_earlier_run_do_not_count(self):
        status.begin("eia-intl")
        since = self.since()
        self.assertEqual(status.interrupted(since, ["usda-psd", "?build-freight"], "x"), ["usda-psd"])

    def test_the_command_line_of_the_workflow(self):
        env = dict(os.environ, STATUS_JOURNAL=os.path.join(self.tmp, "journal"))
        # the CLI writes into the real data/_status: run it on a copy of the module rooted in the sandbox
        root = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(root, "pipeline", "common"))
        shutil.copy(os.path.join(ROOT, "pipeline", "common", "status.py"), os.path.join(root, "pipeline", "common"))
        since = "2026-01-01T00:00:00Z"
        r = subprocess.run([sys.executable, "-I", os.path.join(root, "pipeline", "common", "status.py"), "interrupted", since,
                            "update step did not finish (outcome: failure)", "wb-pink", "eia-spot"],
                           capture_output=True, text=True, env=env, cwd=root)
        self.assertEqual(r.returncode, 0, r.stderr)
        doc = json.load(open(os.path.join(root, "data", "_status", "updates.json")))
        self.assertEqual(sorted(doc["sources"]), ["eia-spot", "wb-pink"])
        self.assertEqual(doc["sources"]["eia-spot"]["consecutive_failures"], 1)


class Thresholds(StatusSandbox):
    def test_a_build_step_alerts_at_its_first_failure_a_monthly_source_at_its_second_a_weekly_one_at_its_third(self):
        status.record_failure("build-commodities", "KeyError")
        status.record_failure("usda-psd", "HTTP 503")
        status.record_failure("eia-spot", "HTTP 503")
        self.assertEqual(sorted(status.failing()), ["build-commodities"])
        status.record_failure("usda-psd", "HTTP 503")
        status.record_failure("eia-spot", "HTTP 503")
        self.assertEqual(sorted(status.failing()), ["build-commodities", "usda-psd"])
        status.record_failure("eia-spot", "HTTP 503")
        self.assertEqual(sorted(status.failing()), ["build-commodities", "eia-spot", "usda-psd"])
        self.assertEqual(status.get("baci").get("alert_after"), None)
        status.record_failure("baci", "CEPII pages unreachable: HTTP 403")
        self.assertEqual(status.get("baci")["alert_after"], 2)

    def test_the_monthly_customs_reading_alerts_after_two_failed_runs_and_its_build_after_one(self):
        status.record_failure("customs-comext", "270900 unit trap: the total went from 1 to 100")
        status.record_failure("build-customs-monthly", "validate-freight.mjs exit 1")
        self.assertEqual(sorted(status.failing()), ["build-customs-monthly"])
        status.record_failure("customs-comext", "270900 unit trap: the total went from 1 to 100")
        self.assertEqual(sorted(status.failing()), ["build-customs-monthly", "customs-comext"])
        self.assertEqual((status.get("customs-comext")["alert_after"], status.get("build-customs-monthly")["alert_after"]), (2, 1))
        status.record_success("customs-comext", records=1, data_to="2026-09")
        self.assertEqual(sorted(status.failing()), ["build-customs-monthly"], "a success closes it")

    def test_a_run_dropped_as_a_whole_is_a_failure_that_the_threshold_leaves_out(self):
        status.record_failure("customs-comext", "update discarded: data validation failed: x", dropped=True)
        status.record_failure("customs-comext", "HTTP 500")
        self.assertEqual(status.failing(), {}, "one failure of its own: the discard does not make it two")
        e = status.get("customs-comext")
        self.assertEqual((e["consecutive_failures"], e["discards"], e["alert_after"]), (2, 1, 2))
        status.record_failure("customs-comext", "HTTP 500")
        self.assertEqual(list(status.failing()), ["customs-comext"], "the second failure of its own")
        status.record_success("customs-comext")
        self.assertNotIn("discards", status.get("customs-comext"))
        with open(status.LOG, encoding="utf-8") as fh:
            self.assertEqual([json.loads(ln)["outcome"] for ln in fh], ["discarded", "fail", "fail", "ok"])


class AFailureOnRecordIsReadAgain(StatusSandbox):
    def test_faostat_and_wna_read_less_than_80_days_ago_are_read_again_while_their_record_carries_a_failure(self):
        import update_annual as UA
        cache = os.path.join(self.tmp, "cache")
        os.makedirs(cache)
        for name in ("wna_uranium.json", "faostat_cocoa_production.csv", "faostat_eu_crops.csv", "faostat_fertilizer_production.csv"):
            with open(os.path.join(cache, name), "w") as fh:
                json.dump({"years": [2020], "padding": "x" * 300}, fh)
        calls = []
        with mock.patch.object(UA, "status", status), mock.patch.object(UA, "CACHE", cache), \
                mock.patch.object(UA, "run", lambda cmd, timeout, **kw: calls.append(cmd) or ""):
            for sid, read, other in (("faostat", UA.src_faostat, UA.src_wna), ("wna", UA.src_wna, UA.src_faostat)):
                calls.clear()
                status.record_success("faostat")
                status.record_success("wna")
                self.assertTrue(read(None)["skip"])
                self.assertEqual(calls, [], "read today, with nothing on record: not asked again")
                status.record_failure(sid, "update discarded: data validation failed: x", dropped=True)
                self.assertNotIn("skip", read(None))
                self.assertTrue(other(None)["skip"], "the failure of one source is not the other's")
                self.assertEqual([[os.path.basename(c[1]), *c[2:]] for c in calls], [["fetch_external.py", "--only", sid]])


class ARecordThatWasDivided(StatusSandbox):
    """The FAO's files and the uranium page had one record between them, "faostat-wna": each has its own since, and starts from the one they shared."""

    BOTH = {"alert_after": 2, "consecutive_failures": 3, "discards": 1, "data_to": None, "last_attempt": "2026-12-29T06:20:34Z",
            "last_error": "exit 1: IndexError: list index out of range", "last_success": "2026-11-22T12:04:55Z", "records": None, "state": {}}

    def write(self, **sources):
        with open(status.UPDATES, "w", encoding="utf-8") as fh:
            json.dump({"sources": {k.replace("_", "-"): v for k, v in sources.items()}, "updated": "2026-12-29T06:20:34Z"}, fh)

    def test_each_source_starts_from_the_record_they_shared_with_one_failure_so_that_the_next_run_reads_it(self):
        self.write(faostat_wna=self.BOTH, usda_psd={"last_success": "2026-12-15T22:20:00Z"})
        got = status.load()["sources"]
        self.assertEqual(sorted(got), ["faostat", "usda-psd", "wna"])
        expected = {**{k: v for k, v in self.BOTH.items() if k != "discards"}, "consecutive_failures": 1}
        self.assertEqual((got["faostat"], got["wna"]), (expected, expected), "the day of the last good reading is kept")
        self.assertEqual(status.failing(), {}, "no issue opens for a source that has not failed by itself")
        # a shared record without a failure gives none
        self.write(faostat_wna={**self.BOTH, "consecutive_failures": 0})
        self.assertEqual({s: status.get(s)["consecutive_failures"] for s in ("faostat", "wna")}, {"faostat": 0, "wna": 0})

    def test_a_later_reading_of_one_source_leaves_the_record_of_the_other(self):
        self.write(faostat_wna=self.BOTH)
        status.record_success("faostat", state={"fao_updated": {"faostat": "2025-12-31"}})
        status.record_failure("wna", "HTTP 503")
        with open(status.UPDATES, encoding="utf-8") as fh:
            self.assertEqual(sorted(json.load(fh)["sources"]), ["faostat", "wna"], "the former name leaves the file at the first record")
        self.assertEqual(status.get("faostat")["consecutive_failures"], 0)
        self.assertEqual((status.get("wna")["consecutive_failures"], status.get("wna")["last_success"]), (2, self.BOTH["last_success"]))
        self.assertEqual(list(status.failing()), ["wna"], "the second failure in a row of a monthly source")
        # a former record that comes back beside theirs (an older version of the file) does not take their place
        self.write(faostat_wna=self.BOTH, wna={"last_success": "2027-01-15T22:20:00Z", "consecutive_failures": 0})
        self.assertEqual((status.get("wna")["last_success"], status.get("faostat")["last_success"]), ("2027-01-15T22:20:00Z", self.BOTH["last_success"]))

    def test_the_merge_of_two_versions_of_the_file_holds_the_names_of_today_only(self):
        own = {"last_attempt": "2027-01-15T22:20:00Z", "last_success": "2027-01-15T22:20:00Z", "consecutive_failures": 0}
        former, divided = {"sources": {"faostat-wna": self.BOTH}}, {"sources": {"faostat": own, "wna": own}}
        for a, b in ((former, divided), (divided, former)):
            self.assertEqual(status.merge_updates(a, b)["sources"], {"faostat": own, "wna": own})
        self.assertEqual(sorted(status.merge_updates(former, {"sources": {"baci": own}})["sources"]), ["baci", "faostat", "wna"])

    def test_no_text_on_the_sources_gives_80_days_as_the_least_time_between_two_readings_and_stops_there(self):
        """With a failure on record they are read again at the next monthly run: "at most every 80 days" holds only with that said."""
        for rel in ("data/sources.json", "DATA_SOURCES.md", "README.md", "pipeline/common/release_watch.json",
                    "pipeline/commodities/build_commodities.py"):
            self.assertIsNone(re.search("at most every 80 days(?!, and at the next run while their record carries a failure)",
                                        _text(*rel.split("/"))), rel)
        self.assertIn("(checked every 80 days, and at the next run while their record carries a failure)", _text("pipeline", "common", "staleness.py"))


class TwoJobsWriteTheStatus(StatusSandbox):
    """Two workflows that ran at the same time both rewrote updates.json and log.jsonl: the merge keeps everything."""

    def two_versions(self):
        status.record_success("usda-psd", records=1)
        base = (status.load(), open(status.LOG).read())
        time.sleep(1.05)
        status.record_success("wb-pink", records=802)  # the price job
        a = (status.load(), open(status.LOG).read())
        os.replace(os.path.join(self.tmp, "updates.json"), os.path.join(self.tmp, "a.json"))
        with open(status.UPDATES, "w") as fh:
            json.dump(base[0], fh)
        with open(status.LOG, "w") as fh:
            fh.write(base[1])
        status.record_success("portwatch", records=80528)  # the PortWatch job, from the same base
        status.record_failure("usda-psd", "HTTP 503")
        b = (status.load(), open(status.LOG).read())
        return a, b

    def test_no_entry_and_no_log_line_is_lost(self):
        a, b = self.two_versions()
        merged = status.merge_updates(a[0], b[0])
        self.assertEqual(sorted(merged["sources"]), ["portwatch", "usda-psd", "wb-pink"])
        self.assertEqual(merged["sources"]["usda-psd"]["consecutive_failures"], 1)  # the later attempt wins
        self.assertEqual(merged["updated"], max(a[0]["updated"], b[0]["updated"]))
        lines = status.merge_log(a[1], b[1]).splitlines()
        self.assertEqual(sorted(json.loads(x)["source"] for x in lines), ["portwatch", "usda-psd", "usda-psd", "wb-pink"])
        self.assertEqual([json.loads(x)["t"] for x in lines], sorted(json.loads(x)["t"] for x in lines))
        self.assertEqual(status.merge_updates(b[0], a[0])["sources"], merged["sources"])  # either order

    def test_the_git_merge_driver_writes_the_union_into_the_current_version(self):
        a, b = self.two_versions()
        for name, ours, theirs in (("data/_status/updates.json", json.dumps(a[0]), json.dumps(b[0])), ("data/_status/log.jsonl", a[1], b[1])):
            po, pt = os.path.join(self.tmp, "ours"), os.path.join(self.tmp, "theirs")
            open(po, "w").write(ours)
            open(pt, "w").write(theirs)
            self.assertEqual(status.merge_driver(os.devnull, po, pt, name), 0)
            text = open(po).read()
            for src in ("portwatch", "wb-pink"):
                self.assertIn(src, text)
        with open(pt, "w") as fh:
            fh.write("{broken")
        self.assertEqual(status.merge_driver(os.devnull, po, pt, "data/_status/updates.json"), 1)  # git then reports a conflict

    def test_the_log_keeps_its_last_lines_only(self):
        a = "".join(json.dumps({"t": f"2026-01-01T00:{i // 60:02d}:{i % 60:02d}Z", "source": "a"}) + "\n" for i in range(400))
        b = "".join(json.dumps({"t": f"2026-01-02T00:{i // 60:02d}:{i % 60:02d}Z", "source": "b"}) + "\n" for i in range(400))
        lines = status.merge_log(a, b).splitlines()
        self.assertEqual(len(lines), status.LOG_KEEP)
        self.assertEqual(json.loads(lines[-1])["source"], "b")

    def test_the_workflows_declare_the_driver_and_share_one_concurrency_group(self):
        attrs = open(os.path.join(ROOT, ".gitattributes")).read()
        for f in ("data/_status/updates.json", "data/_status/log.jsonl"):
            self.assertIn(f"{f} merge=status-union", attrs)
        push = open(os.path.join(ROOT, ".github", "actions", "finish-data-update", "push.sh")).read()
        self.assertIn("status.py merge-driver %O %A %B %P", push)
        self.assertNotIn("-X theirs", push + open(os.path.join(ROOT, ".github", "actions", "finish-data-update", "action.yml")).read())
        for name in ("update-prices", "update-portwatch", "update-annual"):
            wf = open(os.path.join(ROOT, ".github", "workflows", name + ".yml")).read()
            self.assertIn("concurrency:\n  group: data-update\n  cancel-in-progress: false", wf, name)
            self.assertIn("since: ${{ steps.start.outputs.t }}", wf, name)
            self.assertNotIn('paths: "data ', wf, name)  # only the folders the job writes
            self.assertNotIn("FRED_API_KEY", wf, name)


class Staleness(unittest.TestCase):
    NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)

    def doc(self, **entries):
        return {"sources": entries}

    def test_fresh_sources(self):
        r = S.check(self.doc(**{
            "eia-spot": {"last_success": "2026-12-17T21:50:00Z", "data_to": "2026-12-15"},
            "wb-pink": {"last_success": "2026-12-17T21:50:00Z", "data_to": "2026-11"},
            "usgs-mcs": {"last_success": "2026-12-15T22:30:00Z", "data_to": "2026"},
            "baci": {"last_success": "2026-12-15T22:30:00Z", "data_to": "2024", "state": {"version": "V202601"}},
        }), now=self.NOW)
        self.assertEqual(r["stale"], {})
        self.assertEqual(sorted(r["fresh"]), ["baci", "eia-spot", "usgs-mcs", "wb-pink"])

    def test_a_source_that_stopped_without_failing_is_stale(self):
        r = S.check(self.doc(**{
            # a workflow disabled by GitHub: no failure, no success either
            "eia-spot": {"last_success": "2026-11-18T21:50:00Z", "data_to": "2026-11-17", "consecutive_failures": 0},
            # the job runs but the publisher serves the same file
            "portwatch": {"last_success": "2026-12-16T19:30:00Z", "data_to": "2026-11-20"},
            "wb-pink": {"last_success": "2026-12-17T21:50:00Z", "data_to": "2026-09"},
            "usda-psd": {"last_success": "2026-10-15T22:30:00Z"},
        }), now=self.NOW)
        self.assertEqual(sorted(r["stale"]), ["eia-spot", "portwatch", "usda-psd", "wb-pink"])
        self.assertIn("no successful check for 31 days", r["stale"]["eia-spot"])
        self.assertIn("2026-11-20", r["stale"]["portwatch"])

    def test_a_source_that_never_succeeded_and_has_dropped_runs_on_record_is_retrying_not_stale(self):
        now = datetime(2026, 12, 22, tzinfo=timezone.utc)
        never = {"last_success": None, "alert_after": 3}
        for entry in ({**never, "consecutive_failures": 1, "discards": 1},          # one dropped run and no failure of its own
                      {**never, "consecutive_failures": 3, "discards": 3},          # as many dropped runs as the threshold
                      {**never, "consecutive_failures": 4, "discards": 2}):         # two failures of its own of four
            self.assertIsNone(S.reason("eia-spot", entry, now), entry)
        self.assertEqual(S.reason("eia-spot", {**never, "consecutive_failures": 4, "discards": 1}, now), "no successful check recorded")
        self.assertEqual(S.reason("eia-spot", {**never, "consecutive_failures": 0}, now), "no successful check recorded")

    def test_yearly_releases_are_stale_after_their_month_plus_a_margin(self):
        april = datetime(2027, 4, 10, tzinfo=timezone.utc)
        doc = self.doc(**{"usgs-mcs": {"last_success": "2027-03-15T22:30:00Z", "data_to": "2026"},
                          "baci": {"last_success": None, "consecutive_failures": 4, "data_to": "2024", "state": {"version": "V202601"}}})
        r = S.check(doc, now=april)
        self.assertEqual(sorted(r["stale"]), ["baci", "usgs-mcs"])
        self.assertIn("docs/UPDATING.md", r["stale"]["baci"])
        self.assertEqual(S.check(doc, now=datetime(2027, 3, 1, tzinfo=timezone.utc))["stale"], {})


class DownloadedInputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def csv(self, header, rows=("1,2,3,4,5,6,7,8,9",)):
        p = os.path.join(self.tmp, "x.csv")
        with open(p, "w", newline="") as fh:
            fh.write(header + "\n" + "\n".join(rows) + "\n")
        return p

    def test_a_renamed_column_fails_the_download(self):
        cols = list(I.PSD_COLUMNS)
        cols[cols.index("Attribute_Description")] = "Attribute_Name"
        with self.assertRaises(ValueError) as e:
            I.csv_header(self.csv(",".join(cols)), I.PSD_COLUMNS)
        self.assertIn("Attribute_Description", str(e.exception))

    def test_a_header_decorated_with_spaces_and_asterisks_is_matched_and_rewritten(self):
        cols = [c + " **" if i % 2 else " " + c for i, c in enumerate(I.PSD_COLUMNS)]
        p = self.csv(",".join(f'"{c}"' for c in cols))
        self.assertEqual(I.csv_header(p, I.PSD_COLUMNS), I.PSD_COLUMNS)
        with open(p) as fh:
            self.assertEqual(fh.readline().strip(), ",".join(I.PSD_COLUMNS))
            self.assertEqual(fh.readline().strip(), "1,2,3,4,5,6,7,8,9")
        self.assertEqual(I.norm_header("Potassium chloride ** "), "Potassium chloride")

    def test_a_missing_commodity_or_attribute_of_the_pages_fails(self):
        import pandas as pd
        rows = [(c, a) for c in I.PSD_COMMODITIES for a in I.PSD_ATTRIBUTES]
        df = pd.DataFrame(rows, columns=["Commodity_Description", "Attribute_Description"])
        I.psd_content(df)
        with self.assertRaises(ValueError) as e:
            I.psd_content(df[df["Commodity_Description"] != "Oil, Palm"])
        self.assertIn("Oil, Palm", str(e.exception))

    def test_the_expected_eia_series_are_those_of_the_builder_and_a_missing_one_fails(self):
        need = I.eia_expected()
        self.assertIn(("57-1", "TBPD"), need)
        self.assertGreater(len(need), 20)
        lines = ['{"series_id":"INTL.%s-USA-%s.A","name":"x"}' % (f, u) for f, u in need]
        I.eia_content(I.eia_found(lines), need)
        with self.assertRaises(ValueError) as e:
            I.eia_content(I.eia_found(lines[1:]), need)
        self.assertIn("expected EIA series missing", str(e.exception))
        self.assertEqual(I.eia_found(['{"series_id":"INTL.57-1-USA-TBPD.M","name":"monthly"}']), set())


class EiaFileRefusal(unittest.TestCase):
    """What `intl_file` says when it refuses a copy of the bulk file of the EIA: the missing families first, the count after, and the file is refused
    either way. (No job calls the function since 22 December 2026, when the EIA's site began to refuse the update jobs: `src_eia` asks nothing.)"""

    NEED = sorted(I.eia_expected())

    def lines(self, drop=(), padding=0):
        out = ['{"series_id":"INTL.%s-USA-%s.A","name":"x","last_updated":"2026-12-18T00:00:00-05:00"}' % (f, u) for f, u in self.NEED if (f, u) not in drop]
        return out + ['{"series_id":"INTL.1-%d-USA-QBTU.A","name":"pad"}' % k for k in range(padding)]

    def refuse(self, lines, previous):
        """Run `intl_file` on a zip holding `lines` as INTL.txt, with `previous` records recorded: -> the message of the refusal, and what it installed."""
        import update_annual as UA
        with tempfile.TemporaryDirectory() as tmp:
            def no_download(*a, **kw):
                raise AssertionError("a download was started: the checks of the file ask nothing")
            copy = os.path.join(tmp, "copy.zip")
            with zipfile.ZipFile(copy, "w") as zf:
                zf.writestr("INTL.txt", "\n".join(lines) + "\n")
            installed = []
            with mock.patch.object(UA, "RAW", tmp), mock.patch.object(UA.fetch, "download", no_download), \
                    mock.patch.object(UA, "install", lambda *a: installed.append(a)):
                with self.assertRaises(ValueError) as e:
                    UA.intl_file(copy, {"records": previous})
        self.assertEqual(installed, [], "the file is refused: nothing is installed over the previous files")
        return str(e.exception)

    def test_a_file_that_lacks_a_family_and_holds_too_few_series_says_both_with_the_family_first(self):
        gone = [self.NEED[0], self.NEED[1]]
        msg = self.refuse(self.lines(drop=gone), 105082)
        self.assertEqual(msg.count("; "), 1, msg)
        missing, count = msg.split("; ")
        self.assertTrue(missing.startswith("expected EIA series missing: "), msg)
        for f, u in gone:
            self.assertIn(f"INTL.{f}-*-{u}.A", missing)
        self.assertEqual(count, f"only {len(self.NEED) - 2} series (previous 105082)")

    def test_a_file_with_every_family_and_too_few_series_gives_the_count_message_alone(self):
        msg = self.refuse(self.lines(), 105082)
        self.assertEqual(msg, f"only {len(self.NEED)} series (previous 105082)")

    def test_a_file_that_lacks_a_family_and_holds_enough_series_gives_the_family_message_alone(self):
        gone = [self.NEED[2]]
        msg = self.refuse(self.lines(drop=gone, padding=10_000), 10_000)
        self.assertEqual(msg, f"expected EIA series missing: INTL.{gone[0][0]}-*-{gone[0][1]}.A")

    def test_the_count_alone_is_judged_against_the_previous_file_too(self):
        msg = self.refuse(self.lines(padding=10_000), 100_000)
        self.assertEqual(msg, f"only {len(self.NEED) + 10_000} series (previous 100000)")


class SourceTimeLimit(unittest.TestCase):
    def test_a_hung_source_is_stopped_and_recorded_as_failed_while_the_others_run(self):
        import update_annual as UA

        def hung(opts):
            time.sleep(5)

        calls = []
        with mock.patch.dict(UA.SOURCES, {"usda-psd": hung, "eia-intl": lambda o: {"changed": False, "note": "unchanged"}}, clear=True), \
                mock.patch.dict(UA.SOURCE_MIN, {"usda-psd": 1 / 60}), \
                mock.patch.object(UA.status, "record_failure", lambda s, e, previous=None: calls.append(("fail", s, str(e)))), \
                mock.patch.object(UA.status, "record_success", lambda s, **k: calls.append(("ok", s))), \
                mock.patch.object(UA.status, "begin", lambda s: None), mock.patch.object(UA, "process", lambda c: None), \
                mock.patch.object(sys, "argv", ["update_annual.py", "--no-process"]):
            t0 = time.monotonic()
            UA.main()
        self.assertLess(time.monotonic() - t0, 4)
        self.assertEqual(calls[0][:2], ("fail", "usda-psd"))
        self.assertIn("time limit", calls[0][2])
        self.assertEqual(calls[1], ("ok", "eia-intl"))


class EiaSiteIsNotAsked(unittest.TestCase):
    """Since 22 December 2026 the EIA's site refuses the update jobs: the monthly job asks it nothing for `eia-intl` and records why, and no job
    that a workflow starts holds an address of that site."""

    HOST = "www.eia.gov"

    @staticmethod
    def refuse_any_request(UA, stack):
        def refused(*a, **kw):
            raise AssertionError("a request was started")
        for name in ("download", "get_text", "get_json", "head"):
            stack.enter_context(mock.patch.object(UA.fetch, name, refused))
        stack.enter_context(mock.patch.object(UA, "install", refused))

    def test_the_reader_of_the_international_series_asks_nothing_and_says_why(self):
        import contextlib
        import update_annual as UA
        with contextlib.ExitStack() as stack:
            self.refuse_any_request(UA, stack)
            with self.assertRaises(RuntimeError) as e:
                UA.src_eia({})
        self.assertEqual(str(e.exception), UA.EIA_NOT_READ)

    def test_the_job_records_one_failure_with_that_text_and_no_success(self):
        import contextlib
        import io
        import update_annual as UA
        calls, out = [], io.StringIO()
        with contextlib.ExitStack() as stack:
            self.refuse_any_request(UA, stack)
            stack.enter_context(mock.patch.dict(UA.SOURCES, {"eia-intl": UA.src_eia}, clear=True))
            stack.enter_context(mock.patch.object(UA.status, "record_failure", lambda s, e, previous=None: calls.append(("fail", s, str(e)))))
            stack.enter_context(mock.patch.object(UA.status, "record_success", lambda s, **k: calls.append(("ok", s))))
            stack.enter_context(mock.patch.object(UA.status, "begin", lambda s: None))
            stack.enter_context(mock.patch.object(UA, "process", lambda c: calls.append(("process",))))
            stack.enter_context(mock.patch.object(sys, "argv", ["update_annual.py", "--no-process"]))
            stack.enter_context(contextlib.redirect_stdout(out))
            stack.enter_context(contextlib.redirect_stderr(out))
            UA.main()
        self.assertEqual(calls, [("fail", "eia-intl", UA.EIA_NOT_READ)])
        self.assertIn("  FAILED, previous files kept: " + UA.EIA_NOT_READ, out.getvalue().splitlines())
        self.assertNotIn("Traceback", out.getvalue())
        self.assertEqual(out.getvalue().splitlines()[-1], "changed: nothing", "the source starts no rebuild")
        self.assertIs(UA.SOURCES["eia-intl"], UA.src_eia)
        self.assertIn("eia-intl", UA.SOURCE_MIN)

    def test_the_text_recorded_fits_the_status_file_and_holds_no_address(self):
        import update_annual as UA
        text = UA.EIA_NOT_READ
        self.assertLessEqual(len(text), status.ERROR_CHARS)
        self.assertIn("22 December 2026", text)
        for part in ("http", "www.", "?", "=", "/"):
            self.assertNotIn(part, text)
        self.assertIsNone(re.search(r"[A-Za-z0-9]{24,}", text))
        source = _text("pipeline", "annual", "update_annual.py")
        for gone in (self.HOST, "INTL_URL", "opendata/bulk"):
            self.assertNotIn(gone, source)

    def test_the_guide_says_that_a_dropped_monthly_run_keeps_its_issue_open_while_the_series_are_not_read(self):
        import update_annual as UA
        self.assertIs(UA.SOURCES["eia-intl"], UA.src_eia)
        self.assertTrue(UA.EIA_NOT_READ.startswith("not read: "), "when a reader of the series exists, the sentence of the guide goes with this text")
        row = next(ln for ln in _text("docs", "UPDATING.md").splitlines() if ln.startswith("| the data checks refuse the result"))
        self.assertIn("While no reader of the EIA's international series exists, `eia-intl` cannot succeed (the monthly job records it as not read at "
                      "each run): after a monthly run that was dropped as a whole and recorded (refused by the data checks, or not pushed), `eia-intl` stays "
                      "counted in `discards`, so this issue, once open (the sources dropped by a refusal open it, those of a run that was not pushed do "
                      "not), stays open until a reader exists or it is closed by hand, and while it is open a later refusal opens no new one (its text is "
                      "rewritten). Closed by hand after a recorded refusal of the monthly job opened it, before that job has run again, it is "
                      "opened again by the next run of another job |", row)
        action = _text(".github", "actions", "finish-data-update", "action.yml")  # the rules of the alert step that the sentence rests on
        for rule in ("if (!dIssue) await github.rest.issues.create({ ...context.repo, title: dTitle, body, labels: [label] });",
                     "else if (validation && dIssue.body !== body) await github.rest.issues.update({ ...context.repo, issue_number: dIssue.number, body });",
                     "} else if (dIssue && !notCommitted && !Object.values(doc.sources || {}).some((s) => Number(s.discards || 0) > 0 || "
                     "String(s.last_error || '').startsWith('update discarded'))) {"):
            self.assertIn(rule, action)
        self.assertIn('status.py discard "$s" "update not pushed: $reason"', _text(".github", "actions", "finish-data-update", "push.sh"))
        self.assertIn("that is once each such source has succeeded again", row)

    def test_no_document_says_that_the_monthly_job_still_downloads_the_file(self):
        """The job asks nothing for the EIA's international file: no text says that it downloads the file, that a page follows a newer one, or that
        every source is downloaded again when the kept downloads are missing."""
        def folded(text):
            return " ".join(text.split())
        workflow = _text(".github", "workflows", "update-annual.yml")
        header = folded(" ".join(ln.lstrip("#") for ln in workflow[:workflow.index("\nname:")].splitlines()))
        self.assertIn("raw/eia", header)
        methodology, guide = folded(_text("METHODOLOGY.md")), folded(_text("docs", "UPDATING.md"))
        documents = {"METHODOLOGY.md": methodology, "docs/UPDATING.md": guide, "README.md": folded(_text("README.md")),
                     "DATA_SOURCES.md": folded(_text("DATA_SOURCES.md")), "update-annual.yml": header}
        for name, text in documents.items():
            for gone in ("downloads EIA's file and", "downloads the EIA's file and", "follows EIA's newest file", "follow the new EIA International file",
                         "every source is downloaded in full"):
                self.assertNotIn(gone, text, name)
        self.assertIn("The monthly job (`.github/workflows/update-annual.yml`) no longer downloads EIA's file (the EIA's site refuses the update jobs since "
                      "22 December 2026)", methodology)
        self.assertIn("which builds the block again from the last file read", methodology)
        self.assertIn("(the types and rank blocks stay at the last EIA International file read, for which the job no longer asks: the EIA's site refuses the "
                      "update jobs since 22 December 2026; the pairs and ports blocks follow the tracked caches as they stand)", guide)
        self.assertIn("every source that is still read is downloaded in full; the EIA's international file is not asked for and is then missing.", header)

    def test_the_restore_step_says_that_only_the_sources_still_read_are_downloaded_again(self):
        """With no kept downloads the monthly job downloads again the sources it still reads, and the EIA's international file is not one of them:
        the two lines that restore_raw.py prints then, and its docstring, say so."""
        import contextlib
        import io
        import restore_raw as RR
        import update_annual as UA
        with contextlib.ExitStack() as stack:  # what the sentences rest on: nothing is asked for this source
            self.refuse_any_request(UA, stack)
            with self.assertRaises(RuntimeError):
                UA.src_eia({})

        def no_process(*a, **kw):
            raise AssertionError("a process was started")

        def printed(gh):
            out = io.StringIO()
            with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "owner/name"}), mock.patch.object(RR.shutil, "which", lambda name: "/usr/bin/gh"), \
                    mock.patch.object(RR.RP, "gh", gh), mock.patch.object(RR.subprocess, "run", no_process), contextlib.redirect_stdout(out):
                RR.main()
            return out.getvalue().splitlines()

        def no_network(*a):
            raise RuntimeError("no network")

        again = "every annual source that is still read will be downloaded in full"
        self.assertEqual(printed(lambda *a: mock.Mock(stdout='{"artifacts": []}')), ["restore: no usable artifact (none yet, or expired): " + again])
        self.assertEqual(printed(no_network), ["restore: not restored (RuntimeError: no network); " + again])
        self.assertIn("update_annual.py then downloads in full every source it still reads, as on a fresh clone; the EIA's international file is not "
                      "asked for and is then missing.", " ".join(RR.__doc__.split()))
        source = " ".join(_text("pipeline", "annual", "restore_raw.py").split())
        for gone in ("every annual source will be downloaded in full", "downloads every source in full"):
            self.assertNotIn(gone, source)

    def test_the_documents_say_where_a_rebuild_from_a_fresh_clone_stops(self):
        """No program writes raw/eia/INTL.txt any more, and build_commodities.py opens it before it writes anything: bootstrap.sh, which stops at
        the first step that fails, does not pass its step of the commodity pages where the file is absent. README.md and docs/UPDATING.md say so
        where they say what the script does from a fresh clone."""
        import ast
        import inspect
        # nobody downloads the file: the job's reader asks nothing (the tests above) and the function that installed a copy of it is called nowhere
        named = []
        for name, text in self.pipeline_files():
            if "INTL.zip" in text:
                named.append(name)
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, ast.Call):
                    self.assertNotEqual(getattr(node.func, "id", None) or getattr(node.func, "attr", None), "intl_file",
                                        f"{name} calls the function that installs the EIA's international file")
        self.assertEqual(named, ["pipeline/annual/update_annual.py"])
        self.assertIn("def intl_file(", _text("pipeline", "annual", "update_annual.py"))
        # the builder of the commodity pages has no other way to its EIA series, and has written nothing when it opens the file
        commodities = os.path.join(ROOT, "pipeline", "commodities")
        if commodities not in sys.path:
            sys.path.append(commodities)
        import build_commodities as B
        with tempfile.TemporaryDirectory() as empty, mock.patch.object(B, "RAW", empty):
            with self.assertRaises(FileNotFoundError) as e:
                B.Eia()
        self.assertTrue(str(e.exception.filename).endswith(os.path.join("eia", "INTL.txt")))
        main = inspect.getsource(B.main)
        self.assertIn("Eia()", main)
        for writes in ("dump(", ".write(", '"w"', "write_"):
            self.assertNotIn(writes, main[:main.index("Eia()")])
        # the script stops at a step that fails; the builder is the command of one step, and other steps follow it
        script = _text("pipeline", "bootstrap.sh")
        self.assertRegex(script, r"(?m)^set -e")
        self.assertNotIn("INTL", script)
        steps = re.findall(r'(?m)^step "([^"]+)" "\$PY" (pipeline/\S+\.py)', script)
        at = [i for i, (label, path) in enumerate(steps) if path == "pipeline/commodities/build_commodities.py"]
        self.assertEqual(len(at), 1)
        self.assertGreater(len(steps), at[0] + 1)
        limit = ("But since 22 December 2026 no program downloads the EIA's international file (`raw/eia/INTL.txt`), which `build_commodities.py` "
                 f"reads: where the file is not there, as on a fresh clone, the script stops at the step \"{steps[at[0]][0]}\", and the committed "
                 "commodity pages stay as they are")
        self.assertIn("From a fresh clone, `bash pipeline/bootstrap.sh` does everything below in order (`--dry-run` prints the steps). " + limit + ". ",
                      " ".join(_text("README.md").split()))
        self.assertIn("rebuilds every builder in order and runs the checks (`--dry-run` prints the steps; `--with-baci` also downloads BACI). " + limit
                      + "; the steps that follow it in the script are then not run. ", " ".join(_text("docs", "UPDATING.md").split()))

    def test_the_guide_says_that_one_run_without_the_kept_downloads_loses_the_eias_file_for_the_runs_that_follow(self):
        """The job no longer downloads the EIA's international file, uploads what raw/ holds and restores the newest artifact: after one run that
        found no kept downloads, the artifacts that follow hold no raw/eia, until every one uploaded after the last that holds it is deleted
        and a run restores that one, which a run started by hand does in time and the next run of the schedule may not.
        docs/UPDATING.md says so, and how to recover, where it says what the kept downloads give."""
        import contextlib
        import inspect
        import io
        import restore_raw as RR
        import update_annual as UA
        # the upload step takes the three folders, passes over one that is not there, and keeps an artifact as long as the restore accepts one
        workflow = _text(".github", "workflows", "update-annual.yml")
        upload = workflow[workflow.index("- name: Keep the downloads for the next run"):workflow.index("\n  deploy:")]
        self.assertIn("uses: actions/upload-artifact@", upload)
        self.assertIn(f"name: {RR.NAME}\n", upload)
        self.assertEqual(re.findall(r"(?m)^\s+(raw/\S+)$", upload), ["raw/" + folder for folder in RR.FOLDERS])
        self.assertIn("if-no-files-found: ignore", upload)
        self.assertEqual(re.findall(r"retention-days: (\d+)", upload), [str(RR.MAX_AGE_DAYS)])
        # a builder that failed is started again at the next run, whatever the sources did
        self.assertIn('pending("build-commodities")', inspect.getsource(UA.process))
        # the job has a name, runs once a month by its schedule, and can be started by hand
        (title,) = re.findall(r"(?m)^name: (.+)$", workflow)
        ((minute, hour, monthday),) = re.findall(r'(?m)^on:\n  schedule:\n    - cron: "(\d+) (\d+) (\d+) \* \*"\n  workflow_dispatch:$', workflow)

        def scheduled(year, month):
            return datetime(year, month, int(monthday), int(hour), int(minute), tzinfo=timezone.utc)

        now, kept = datetime.now(timezone.utc), {}  # kept: the artifacts that GitHub lists, {id: (time of upload, {member: text})}

        def made(days):
            return (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def listed(*a):
            return mock.Mock(stdout=json.dumps({"artifacts": [{"id": i, "name": RR.NAME, "expired": False, "created_at": kept[i][0]} for i in kept]}))

        def no_network(*a):
            raise RuntimeError("no network")

        def sent(command, stdout=None, **kw):
            with zipfile.ZipFile(stdout, "w") as z:
                for member, text in kept[int(re.search(r"/artifacts/(\d+)/zip$", command[-1]).group(1))][1].items():
                    z.writestr(member, text)

        def run(name, gh=listed, at=None):
            """The start of one run of the job in a folder raw/ of its own: the restore step, then the reader of the EIA's file, which asks
            nothing and writes nothing. Returns that folder and the lines that the restore step printed. `at`: the time of the run, when
            it is not now."""
            raw, out = os.path.join(tmp, name, "raw"), io.StringIO()
            with contextlib.ExitStack() as stack:
                if at is not None:
                    stack.enter_context(mock.patch.object(RR, "datetime", mock.Mock(now=lambda tz: at.astimezone(tz))))
                stack.enter_context(mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "owner/name"}))
                stack.enter_context(mock.patch.object(RR.shutil, "which", lambda program: "/usr/bin/gh"))
                stack.enter_context(mock.patch.object(RR.RP, "gh", gh))
                stack.enter_context(mock.patch.object(RR.subprocess, "run", sent))
                stack.enter_context(mock.patch.object(RR, "RAW", raw))
                stack.enter_context(mock.patch.object(UA, "RAW", raw))
                self.refuse_any_request(UA, stack)
                with contextlib.redirect_stdout(out):
                    RR.main()
                before = sorted(os.listdir(raw)) if os.path.isdir(raw) else []
                with self.assertRaises(RuntimeError):
                    UA.src_eia({})
                self.assertEqual(sorted(os.listdir(raw)) if os.path.isdir(raw) else [], before)
            return raw, out.getvalue().splitlines()

        def upload_of(raw, i, days):
            """What the upload step keeps of raw/: the folders of its list that are there."""
            members = {}
            for folder in RR.FOLDERS:
                for dirpath, _, files in os.walk(os.path.join(raw, folder)):
                    for f in sorted(files):
                        path = os.path.join(dirpath, f)
                        members[os.path.relpath(path, raw).replace(os.sep, "/")] = open(path).read()
            kept[i] = (made(days), members)
            return sorted({member.split("/")[0] for member in members})

        def file(raw):
            return os.path.exists(os.path.join(raw, "eia", "INTL.txt"))

        shown = "restore: {'usda': <files>, 'eia': <files>, 'usgs': <files>} from artifact <id> made <time>"
        with tempfile.TemporaryDirectory() as tmp:
            kept[1] = (made(61), {"usda/psd_alldata_csv.zip": "u", "eia/INTL.zip": "z", "eia/INTL.txt": "t", "usgs/a.csv": "g"})
            # a run that restores the downloads keeps the file for the next one
            raw, lines = run("restored")
            self.assertEqual(lines, [f"restore: {{'usda': 1, 'eia': 2, 'usgs': 1}} from artifact 1 made {kept[1][0]}"])
            self.assertRegex(lines[0], "^" + re.escape(shown).replace("<files>", r"\d+").replace("<id>", r"\d+").replace("<time>", r"\S+") + "$")
            self.assertTrue(file(raw))
            self.assertEqual(upload_of(raw, 2, 31), ["eia", "usda", "usgs"])
            # one run whose restore failed: the sources still read are downloaded (two files stand for them here), the EIA's file is not
            raw, lines = run("not restored", gh=no_network)
            self.assertEqual(lines, ["restore: not restored (RuntimeError: no network); every annual source that is still read will be downloaded in full"])
            self.assertFalse(os.path.exists(raw))
            for folder in ("usda", "usgs"):
                os.makedirs(os.path.join(raw, folder))
                open(os.path.join(raw, folder, "downloaded"), "w").write(folder)
            self.assertEqual(upload_of(raw, 3, 3), ["usda", "usgs"])
            # every later run restores the newest artifact, which lacks the file too
            for i in (4, 5):
                raw, lines = run(f"after {i}")
                self.assertEqual(lines, [f"restore: {{'usda': 1, 'usgs': 1}} from artifact {i - 1} made {kept[i - 1][0]}"])
                self.assertNotIn("'eia'", lines[0])
                self.assertFalse(file(raw))
                self.assertEqual(upload_of(raw, i, 6 - i), ["usda", "usgs"])
            # the recovery: EVERY artifact uploaded after the last one that holds the file is deleted, and the next run restores that one
            del kept[5], kept[4]
            self.assertFalse(file(run("one artifact left")[0]))
            del kept[3]
            raw, lines = run("recovered")
            self.assertEqual(lines, [f"restore: {{'usda': 1, 'eia': 2, 'usgs': 1}} from artifact 2 made {kept[2][0]}"])
            self.assertTrue(file(raw))
            # but only while that artifact is still kept
            for i, days in ((1, RR.MAX_AGE_DAYS + 31), (2, RR.MAX_AGE_DAYS + 1)):
                kept[i] = (made(days), kept[i][1])
            raw, lines = run("too late")
            self.assertEqual(lines, ["restore: no usable artifact (none yet, or expired): every annual source that is still read will be downloaded in full"])
            self.assertFalse(file(raw))
            # so the run that restores it is started by hand: the next run of the schedule can come after that artifact has expired.
            # The run of March uploads the file, those of April and May run without it, and their two artifacts are deleted on 20 May
            holding, stamp = kept[1][1], "%Y-%m-%dT%H:%M:%SZ"
            self.assertEqual(sorted({member.split("/")[0] for member in holding}), ["eia", "usda", "usgs"])
            uploaded = scheduled(2027, 3) + timedelta(minutes=23)
            deleted = datetime(2027, 5, 20, 12, 0, tzinfo=timezone.utc)
            self.assertLess(scheduled(2027, 5), deleted)
            kept.clear()
            kept[1] = (uploaded.strftime(stamp), holding)
            expiry = uploaded + timedelta(days=RR.MAX_AGE_DAYS)
            self.assertTrue(deleted < expiry < scheduled(2027, 6), "the artifact expires between the deletion and the next run of the schedule")
            raw, lines = run("the next run of the schedule", at=scheduled(2027, 6))
            self.assertEqual(lines, ["restore: no usable artifact (none yet, or expired): every annual source that is still read will be downloaded in full"])
            self.assertFalse(file(raw))
            raw, lines = run("started by hand", at=deleted)
            self.assertEqual(lines, [f"restore: {{'usda': 1, 'eia': 2, 'usgs': 1}} from artifact 1 made {kept[1][0]}"])
            self.assertTrue(file(raw))
            # and the artifact that this run uploads holds the file for the run of the schedule
            self.assertEqual(upload_of(raw, 2, 0), ["eia", "usda", "usgs"])
            kept[2] = ((deleted + timedelta(minutes=23)).strftime(stamp), kept[2][1])
            raw, lines = run("the run of the schedule after it", at=scheduled(2027, 6))
            self.assertEqual(lines, [f"restore: {{'usda': 1, 'eia': 2, 'usgs': 1}} from artifact 2 made {kept[2][0]}"])
            self.assertTrue(file(raw))
            # "can come after", not "comes after": deleted after the one run of April, the artifact of March is still there in May
            del kept[2]
            self.assertTrue(file(run("the run of May", at=scheduled(2027, 5))[0]))
        self.assertIn("The next run tries again. It does not bring the EIA's international file back once such a run has uploaded its downloads: the "
                      "job no longer downloads that file (the EIA's site refuses the update jobs since 22 December 2026), so the artifact holds no "
                      "`raw/eia`, every later run restores the newest artifact, which lacks the file too, and `build-commodities` keeps failing. To "
                      f"recover while an older artifact still holds `raw/eia` (an artifact expires {RR.MAX_AGE_DAYS} days after its upload), delete "
                      f"every `{RR.NAME}` artifact uploaded after the last one that holds it, then start \"{title}\" by hand (Actions tab, \"Run "
                      "workflow\") before that older artifact expires: that run restores it. Do not wait for the run of the "
                      f"{monthday}th, which can come after the expiry. The restore step "
                      f"of a run prints the folders it took and the artifact they came from (`{shown}`): an artifact for which that line names no "
                      "`'eia'` lacks the file. ",
                      " ".join(_text("docs", "UPDATING.md").split()))

    def pipeline_files(self):
        for dirpath, dirs, files in os.walk(os.path.join(ROOT, "pipeline")):
            dirs[:] = [d for d in dirs if d not in ("tests", "__pycache__")]
            for name in files:
                if name.endswith(".py"):
                    path = os.path.join(dirpath, name)
                    yield os.path.relpath(path, ROOT).replace(os.sep, "/"), open(path, encoding="utf-8").read()

    def job_files(self):
        base = os.path.join(ROOT, ".github")
        for dirpath, _, files in os.walk(base):
            for name in files:
                if dirpath == os.path.join(base, "workflows") and name.endswith(".yml") or os.path.join(base, "actions") in dirpath:
                    path = os.path.join(dirpath, name)
                    yield os.path.relpath(path, ROOT).replace(os.sep, "/"), open(path, encoding="utf-8").read()

    def test_no_scheduled_job_asks_the_eias_site(self):
        import watch_releases as W
        jobs = dict(self.job_files())
        self.assertGreaterEqual(len(jobs), 9, "the seven workflows and the files of the finish action")
        # (a) the scripts that the jobs start
        started = sorted({m for text in jobs.values() for ln in text.splitlines() if not ln.lstrip().startswith("#")
                          for m in re.findall(r"python (pipeline/\S+\.py)", ln)})
        self.assertIn("pipeline/prices/fetch_prices.py", started)
        self.assertIn("pipeline/annual/update_annual.py", started)
        self.assertIn("pipeline/common/watch_releases.py", started)
        self.assertGreaterEqual(len(started), 14)
        holding = [p for p in started if self.HOST in _text(*p.split("/"))]
        self.assertEqual(holding, ["pipeline/common/watch_releases.py"], "a script that a job starts holds an address of the EIA's site")
        # (b) the programs that can make a request: they import the shared downloader, or start curl
        can_ask = re.compile(r"(?m)^\s*(?:from common import [^\n]*\bfetch\b|from common\.fetch import|import fetch\b|from fetch import)")
        files = dict(self.pipeline_files())
        askers = {p for p, text in files.items() if can_ask.search(text) or '"curl"' in text or "'curl'" in text}
        self.assertGreater(len(askers), 12)
        for known in ("pipeline/common/eia_api.py", "pipeline/prices/fetch_prices.py", "pipeline/annual/update_annual.py", "pipeline/common/watch_releases.py",
                      "pipeline/freight/read_eia_security.py"):
            self.assertIn(known, askers)
        self.assertEqual(sorted(p for p in askers if self.HOST in files[p]),
                         ["pipeline/common/watch_releases.py", "pipeline/freight/read_eia_security.py"],
                         "the table of the hosts that are not asked, and a script that is run by hand")
        for p in ("pipeline/common/eia_api.py", "pipeline/prices/fetch_prices.py", "pipeline/prices/build_prices.py", "pipeline/annual/update_annual.py"):
            self.assertNotIn(self.HOST, files[p], f"{p} names the EIA's site: it says \"the EIA's site\"")
        self.assertEqual(files["pipeline/common/watch_releases.py"].count(self.HOST), 1, "once: the key of NOT_ASKED")
        # (c) the live reading of the supplement is started by its own script only, and no job names that script
        self.assertEqual(sorted(p for p, text in files.items() if "read_live(" in text), ["pipeline/freight/read_eia_security.py"])
        self.assertFalse([p for p, text in jobs.items() if "read_eia_security" in text])
        # (d) the watcher's list
        on_the_site = [e for e in json.load(open(os.path.join(ROOT, "pipeline", "common", "release_watch.json"))) if self.HOST in e["url"]]
        self.assertEqual(sorted(e["id"] for e in on_the_site), ["eia-chokepoints", "eia-steo-security"])
        for e in on_the_site:
            self.assertIn(re.match(r"https://([^/]+)/", e["url"]).group(1), W.NOT_ASKED, e["id"])
        self.assertEqual(list(W.NOT_ASKED), [self.HOST])
        # (e) no line of a workflow that is not a comment holds an address of the EIA
        for p, text in jobs.items():
            self.assertFalse([ln for ln in text.splitlines() if "eia.gov" in ln and not ln.lstrip().startswith("#")], p)


class WeeklyJobReceivesTheKey(unittest.TestCase):
    """The key of the EIA's interface is a repository secret that one step receives: the step that reads the prices."""

    def workflows(self):
        folder = os.path.join(ROOT, ".github", "workflows")
        return {name: _text(".github", "workflows", name) for name in sorted(os.listdir(folder))}

    def test_the_secret_is_named_once_in_the_env_of_the_step_that_reads_the_prices(self):
        found = []
        for dirpath, _, files in os.walk(os.path.join(ROOT, ".github")):
            for name in files:
                text = open(os.path.join(dirpath, name), encoding="utf-8").read()
                found += [(os.path.relpath(os.path.join(dirpath, name), ROOT).replace(os.sep, "/"), ln.strip()) for ln in text.splitlines() if "secrets." in ln]
        self.assertEqual(found, [(".github/workflows/update-prices.yml", "EIA_API_KEY: ${{ secrets.EIA_API_KEY }}")])
        lines = _text(".github", "workflows", "update-prices.yml").splitlines()
        at = next(i for i, ln in enumerate(lines) if "secrets." in ln)
        self.assertEqual(lines[at], "          EIA_API_KEY: ${{ secrets.EIA_API_KEY }}")
        self.assertEqual(lines[at - 1], "        env:", "the env of a step, not of the job or of the workflow")
        self.assertEqual(lines[at + 1], "        run: python pipeline/prices/fetch_prices.py")
        start = max(i for i in range(at) if lines[i].startswith("      - "))
        self.assertEqual(lines[start:start + 2], ["      - name: Fetch prices and rebuild data/prices", "        id: update"])
        # the steps of the workflow, each as its lines: one holds the name of the variable, and it is the step whose id is `update`
        steps = re.split(r"(?m)^      - ", "\n".join(lines).split("\n    steps:\n", 1)[1])[1:]
        self.assertEqual([re.search(r"(?m)^        id: (\w+)", step).group(1) for step in steps if "EIA_API_KEY" in step], ["update"], "no other step receives it")

    def test_no_run_line_names_the_key_and_no_workflow_or_job_has_an_env_with_a_secret(self):
        for name, text in self.workflows().items():
            lines = text.splitlines()
            for i, ln in enumerate(lines):
                if ln.lstrip().startswith("#"):
                    continue
                if re.match(r"^\s*(?:- )?run:", ln):
                    block = [ln]
                    indent = len(ln) - len(ln.lstrip())
                    for nxt in lines[i + 1:]:
                        if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent:
                            break
                        block.append(nxt)
                    self.assertNotIn("EIA_API_KEY", "\n".join(block), f"{name}: a run line names the key")
                # an env at the level of the workflow (no indent) or of a job (four spaces): none holds a secret
                if re.match(r"^(?:|    )env:", ln):
                    indent = len(ln) - len(ln.lstrip())
                    for nxt in lines[i + 1:]:
                        if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent:
                            break
                        self.assertNotIn("secrets.", nxt, f"{name}: an env of the workflow or of a job holds a secret")
        action = _text(".github", "actions", "finish-data-update", "action.yml")
        self.assertNotIn("EIA_API_KEY", action)
        self.assertNotIn("secrets.", action)

    def test_no_workflow_job_or_schedule_was_added(self):
        workflows = self.workflows()
        self.assertEqual(list(workflows), ["check-staleness.yml", "ci.yml", "deploy.yml", "update-annual.yml", "update-portwatch.yml", "update-prices.yml",
                                           "watch-releases.yml"])
        jobs = {}
        for name, text in workflows.items():
            block = text.split("\njobs:\n", 1)[1]
            jobs[name] = re.findall(r"(?m)^  ([\w-]+):\s*$", block)
        self.assertEqual(jobs, {"check-staleness.yml": ["check"], "ci.yml": ["checks"], "deploy.yml": ["checks", "build", "deploy", "report"],
                                "update-annual.yml": ["update", "deploy"], "update-portwatch.yml": ["update", "deploy"],
                                "update-prices.yml": ["update", "deploy"], "watch-releases.yml": ["watch"]})
        crons = sorted(m for text in workflows.values() for m in re.findall(r'(?m)^\s+- cron: "([^"]+)"', text))
        self.assertEqual(len(crons), 6)
        self.assertEqual(sorted(re.findall(r'cron: "([^"]+)"', workflows["update-prices.yml"])), ["43 21 * * 3", "43 9 * * 4"])
        steps, _ = workflow_steps(workflows["update-prices.yml"])
        self.assertEqual([s.get("id") for s in steps if s.get("id")], ["start", "update", "season", "changes", "finish"])


class Vintage(unittest.TestCase):
    """The years and editions the published pages name are those of the inputs loaded (common/vintage.py): after a new
    USGS edition, BACI version or PSD market year, a label left on the old one fails here."""

    @classmethod
    def setUpClass(cls):
        import vintage as V
        cls.V = V
        cls.edition, cls.baci, cls.my = V.usgs_edition(), V.baci_year(), V.psd_market_year()
        cls.words, cls.years = {}, {}
        for folder in ("commodities", "countries/profiles"):
            for f in sorted(os.listdir(os.path.join(ROOT, "data", folder))):
                if not f.endswith(".json"):
                    continue
                text = open(os.path.join(ROOT, "data", folder, f), encoding="utf-8").read()
                for m in __import__("re").finditer(r"(MCS|BACI) (\d{4})\b|market year (\d{4})/\d{2}", text):
                    key = m.group(1) or "PSD"
                    cls.words.setdefault(key, set()).add(int(m.group(2) or m.group(3)))
                if folder == "commodities":
                    def visit(o):
                        if isinstance(o, list):
                            for x in o:
                                visit(x)
                        elif isinstance(o, dict):
                            if o.get("s") in ("usgs-mcs", "baci", "usda-psd") and o.get("y") is not None:
                                m = __import__("re").match(r"\d{4}", str(o["y"]))
                                if m:
                                    cls.years.setdefault(o["s"], set()).add(int(m.group(0)))
                            for v in o.values():
                                visit(v)
                    visit(json.loads(text))

    def test_the_usgs_edition_named_is_the_one_loaded(self):
        self.assertEqual(self.words.get("MCS", {self.edition}), {self.edition})
        self.assertEqual(max(self.years["usgs-mcs"]), self.edition - 1)  # an edition reports the year before it

    def test_the_baci_year_named_is_the_one_loaded(self):
        self.assertEqual(max(self.words.get("BACI", {self.baci})), self.baci)
        self.assertEqual(max(self.years["baci"]), self.baci)

    def test_the_psd_market_years_named_are_the_forecast_and_the_estimate_loaded(self):
        self.assertLessEqual(self.words.get("PSD", set()), {self.my, self.my - 1})
        self.assertEqual(max(self.years["usda-psd"]), self.my)

    def test_the_builder_takes_its_years_from_the_vintage_module(self):
        src = open(os.path.join(ROOT, "pipeline", "commodities", "build_commodities.py"), encoding="utf-8").read()
        self.assertIn("from common import vintage as V", src)
        self.assertNotRegex(src, r'"MCS20\d\d_Commodities_Data\.csv"')
        self.assertNotRegex(src, r"\n    my = 20\d\d\n")

    def test_a_clone_without_raw_reads_the_same_years(self):
        with mock.patch.object(self.V, "RAW", os.path.join(ROOT, "no-raw-here")), \
                mock.patch.object(self.V, "PSD_FILE", os.path.join(ROOT, "no-raw-here", "psd.csv")):
            self.assertEqual(self.V.usgs_edition(), self.edition)
            self.assertEqual(self.V.psd_market_year(), self.my)


class ReleaseWatcher(unittest.TestCase):
    def test_a_new_date_or_header_is_reported_and_an_unreadable_page_is_an_error_not_a_release(self):
        import watch_releases as W
        entries = [{"id": "page", "name": "A page", "url": "https://example.invalid/page", "rule": "text",
                    "pattern": r"Last Updated:</strong>\s*([A-Z][a-z]+ \d{1,2}, \d{4})", "known": "March 3, 2026", "todo": ["read it"]},
                   {"id": "pdf", "name": "A report", "url": "https://example.invalid/r.pdf", "rule": "header", "known": "Wed, 10 Jun 2026 09:19:49 GMT"}]
        same = W.check(entries, get_text=lambda u: "<p><strong>Last Updated:</strong> March 3, 2026</p>",
                       head=lambda u: {"Last-Modified": "Wed, 10 Jun 2026 09:19:49 GMT"})
        self.assertEqual((same["changed"], sorted(same["same"]), same["errors"]), ({}, ["page", "pdf"], {}))
        new = W.check(entries, get_text=lambda u: "<p><strong>Last Updated:</strong> February 27, 2027</p>",
                      head=lambda u: {"ETag": '"abc"'})
        self.assertEqual(new["changed"]["page"]["now"], "February 27, 2027")
        self.assertEqual(new["changed"]["pdf"]["now"], '"abc"')
        broken = W.check(entries[:1], get_text=lambda u: "<p>a new layout</p>")
        self.assertEqual(list(broken["errors"]), ["page"])

    def test_the_pages_of_a_site_that_refuses_the_jobs_are_not_asked(self):
        import fetch
        import watch_releases as W
        asked = []

        def get_text(url, **kw):
            self.assertNotIn("eia.gov", url, "a page of the EIA's site was asked")
            asked.append(url)
            return "<p>Updated Friday, 23 October 2026</p>"

        def head(url, **kw):
            self.assertNotIn("eia.gov", url, "a page of the EIA's site was asked")
            asked.append(url)
            return {"Last-Modified": "Wed, 10 Jun 2026 09:19:49 GMT"}

        with mock.patch.object(fetch, "get_text", get_text), mock.patch.object(fetch, "head", head), \
                mock.patch.object(W.fetch, "get_text", get_text), mock.patch.object(W.fetch, "head", head):
            out = W.check()
        self.assertEqual(sorted(out), ["changed", "errors", "not_asked", "same"])
        reason = "the site refuses the update jobs' client since 22 December 2026: look at the page by hand"
        self.assertEqual(out["not_asked"], {"eia-chokepoints": reason, "eia-steo-security": reason})
        self.assertEqual(W.NOT_ASKED, {"www.eia.gov": reason})
        for key in ("changed", "same", "errors"):
            self.assertFalse([i for i in out[key] if i.startswith("eia-")], key)
        # the other pages are asked, one request each, and each has its result (the list is read here: its ids and its recorded values move)
        others = [e for e in json.load(open(os.path.join(ROOT, "pipeline", "common", "release_watch.json"))) if "eia.gov" not in e["url"]]
        self.assertEqual(sorted(asked), sorted(e["url"] for e in others))
        self.assertEqual(sorted(list(out["changed"]) + list(out["same"]) + list(out["errors"])), sorted(e["id"] for e in others))
        self.assertEqual(len(others), 2, "the header of watch-releases.yml says that the watch is of the two others")
        # a caller that gives its own reader still has an EIA page compared (the tests of the readers do)
        entries = [e for e in json.load(open(os.path.join(ROOT, "pipeline", "common", "release_watch.json"))) if e["id"] == "eia-chokepoints"]
        given = W.check(entries, get_text=lambda u: "<strong>Last Updated:</strong> February 27, 2027")
        self.assertEqual((given["changed"]["eia-chokepoints"]["now"], given["not_asked"]), ("February 27, 2027", {}))
        same = W.check(entries, get_text=lambda u: "<strong>Last Updated:</strong> " + entries[0]["known"])
        self.assertEqual((same["same"], same["not_asked"]), (["eia-chokepoints"], {}))
        # the first step of the supplement's entry says how the page is read now
        todo = next(e for e in json.load(open(os.path.join(ROOT, "pipeline", "common", "release_watch.json"))) if e["id"] == "eia-steo-security")["todo"][0]
        self.assertIn("Save the new page from a browser", todo)
        self.assertIn(".venv/bin/python -I pipeline/freight/read_eia_security.py --from-file <path> --read <YYYY-MM>", todo)
        self.assertIn('"not_asked": {id: reason}', W.__doc__)
        # the two summary rows of the workflows (the README, the guide) say it too: without it they would say that an issue opens for these pages
        said = "the two EIA pages among them are not asked since 22 December 2026: they are looked at by hand"
        self.assertEqual(len(out["not_asked"]), 2, "the rows say two")
        for doc, start in (("README.md", "| `check-staleness.yml`, `watch-releases.yml` |"), ("docs/UPDATING.md", "| `watch-releases.yml` |")):
            rows = [ln for ln in _text(*doc.split("/")).splitlines() if ln.startswith(start)]
            self.assertEqual(len(rows), 1, doc)
            self.assertIn(said, rows[0], doc)

    def test_the_watch_list_is_complete(self):
        entries = json.load(open(os.path.join(ROOT, "pipeline", "common", "release_watch.json")))
        registry = {s["id"] for s in json.load(open(os.path.join(ROOT, "data", "sources.json")))}
        for e in entries:
            self.assertIn(e["id"], registry)
            self.assertIn(e["rule"], ("text", "header"))
            self.assertTrue(e["known"] and e["todo"] and e["url"].startswith("https://"), e["id"])


class Downloader(unittest.TestCase):
    def test_the_user_agent_is_plain_and_truthful(self):
        import fetch
        ua = fetch.USER_AGENT
        self.assertEqual(ua, "data-update-script/1.0 (python-requests)")
        for word in ("Mozilla", "Chrome", "Safari", "@", "github", "http"):
            self.assertNotIn(word.lower(), ua.lower())

    def test_every_update_script_downloads_through_the_shared_downloader(self):
        for dirpath, _, files in os.walk(os.path.join(ROOT, "pipeline")):
            if "tests" in dirpath or "__pycache__" in dirpath:
                continue
            for f in files:
                # sec_get.py is the one other program that downloads: sec.gov asks for a declared contact and a slower pace, and no job runs it
                # (test_sec_get.py checks that nothing calls it)
                if f.endswith(".py") and f not in ("fetch.py", "sec_get.py"):
                    text = open(os.path.join(dirpath, f), encoding="utf-8").read()
                    for bad in ("urllib.request", "urlopen(", "requests.get(", "requests.Session("):
                        self.assertNotIn(bad, text, f"{f} downloads without common/fetch.py")
                # common/eia_api.py is the one program that starts curl: the edge of api.eia.gov refused the client name of common/fetch.py and
                # accepted curl, which names itself (test_eia_api.py checks what it sends, and that nothing runs unless a job switched it on)
                if f.endswith(".py") and os.path.join(dirpath, f) != os.path.join(ROOT, "pipeline", "common", "eia_api.py"):
                    text = open(os.path.join(dirpath, f), encoding="utf-8").read()
                    self.assertFalse('"curl"' in text or "'curl'" in text, f"{f} starts curl: only common/eia_api.py does")


class RawArtifact(unittest.TestCase):
    """The downloads of the annual job kept between runs as a workflow artifact (restore_raw.py, update-annual.yml)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def zip(self, members):
        import zipfile
        p = os.path.join(self.tmp, "a.zip")
        with zipfile.ZipFile(p, "w") as z:
            for name, text in members.items():
                z.writestr(name, text)
        return p

    def test_the_three_folders_are_restored_and_nothing_else(self):
        import restore_raw as RR
        raw = os.path.join(self.tmp, "raw")
        os.makedirs(os.path.join(raw, "usgs"))
        open(os.path.join(raw, "usgs", "kept.csv"), "w").write("on disk")
        p = self.zip({"usda/psd_csv/psd_alldata.csv": "a", "usda/psd_alldata_csv.zip": "z", "raw/eia/INTL.txt": "b",
                      "usgs/other.csv": "c", "../evil.txt": "x", "worldbank/x.xlsx": "y", "usda/../../evil2.txt": "x"})
        work = os.path.join(self.tmp, "work")
        os.makedirs(work)
        moved = RR.install(p, raw, work)
        self.assertEqual(moved, {"usda": 2, "eia": 1})
        self.assertEqual(open(os.path.join(raw, "usda", "psd_csv", "psd_alldata.csv")).read(), "a")
        self.assertEqual(open(os.path.join(raw, "eia", "INTL.txt")).read(), "b")
        self.assertEqual(os.listdir(os.path.join(raw, "usgs")), ["kept.csv"])  # a folder already on disk is not replaced
        self.assertEqual(sorted(os.listdir(raw)), ["eia", "usda", "usgs"])
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "evil.txt")) or os.path.exists(os.path.join(self.tmp, "evil2.txt")))

    def test_an_empty_or_corrupt_artifact_changes_nothing(self):
        import zipfile
        import restore_raw as RR
        raw = os.path.join(self.tmp, "raw")
        with self.assertRaises(ValueError):
            RR.install(self.zip({"other/x": "y"}), raw, os.path.join(self.tmp, "w1"))
        bad = os.path.join(self.tmp, "bad.zip")
        open(bad, "wb").write(b"PK\x03\x04 not a zip")
        with self.assertRaises(zipfile.BadZipFile):
            RR.install(bad, raw, os.path.join(self.tmp, "w2"))
        self.assertFalse(os.path.exists(raw))

    def test_the_newest_unexpired_artifact_of_its_name_is_chosen(self):
        import restore_raw as RR
        now = datetime(2026, 12, 15, 22, 30, tzinfo=timezone.utc)
        art = lambda i, made, name="raw-annual", expired=False: {"id": i, "name": name, "expired": expired, "created_at": made}  # noqa: E731
        listing = {"artifacts": [art(1, "2026-10-15T23:00:00Z"), art(2, "2026-11-15T23:00:00Z"), art(3, "2026-12-01T00:00:00Z", "portwatch-daily"),
                                 art(4, "2026-12-10T00:00:00Z", expired=True)]}
        pick = RR.RP.newest_usable(listing, now, max_age_days=RR.MAX_AGE_DAYS, name=RR.NAME)
        self.assertEqual(pick["id"], 2)  # two months old is still usable: the job is monthly
        self.assertEqual(RR.RP.newest_usable(listing, now)["id"] if RR.RP.newest_usable(listing, now) else None, 3)

    def test_off_github_the_script_does_nothing(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "annual", "restore_raw.py")], capture_output=True,
                           text=True, env={k: v for k, v in os.environ.items() if k != "GITHUB_REPOSITORY"}, timeout=60)
        self.assertEqual(r.returncode, 0)
        self.assertIn("nothing to restore", r.stdout)

    def test_a_source_is_unchanged_only_when_the_file_on_disk_is_the_one_downloaded(self):
        import update_annual as UA
        raw = os.path.join(self.tmp, "raw")
        os.makedirs(os.path.join(raw, "usda", "psd_csv"))
        open(os.path.join(raw, "usda", "psd_csv", "psd_alldata.csv"), "w").write("older")
        new_zip = b"PK new release"

        def download(url, path, **k):
            open(path, "wb").write(new_zip)

        import hashlib
        digest = hashlib.sha256(new_zip).hexdigest()
        with mock.patch.object(UA, "RAW", raw), mock.patch.object(UA.fetch, "download", download), \
                mock.patch.object(UA.status, "get", lambda s: {"state": {"sha256": digest}}):
            # the status file records the new release, but raw/ holds an older one (an artifact of an earlier run)
            open(os.path.join(raw, "usda", "psd_alldata_csv.zip"), "wb").write(b"PK older release")
            with self.assertRaises(Exception):  # not "unchanged": the new zip is opened (and is no zip here)
                UA.src_usda(None)
            open(os.path.join(raw, "usda", "psd_alldata_csv.zip"), "wb").write(new_zip)
            self.assertEqual(UA.src_usda(None), {"changed": False, "note": "unchanged"})

    def test_the_workflow_keeps_raw_as_an_artifact_of_90_days(self):
        wf = open(os.path.join(ROOT, ".github", "workflows", "update-annual.yml")).read()
        self.assertNotIn("actions/cache@", wf)
        self.assertIn("run: python pipeline/annual/restore_raw.py", wf)
        self.assertIn("actions: read", wf)
        self.assertIn("name: raw-annual", wf)
        self.assertIn("retention-days: 90", wf)
        for p in ("raw/usda", "raw/eia", "raw/usgs"):
            self.assertIn(p, wf)


class WorkflowSignals(unittest.TestCase):
    """What the workflows say when something goes wrong: the shape of the YAML, read as text and as data."""

    def read(self, *p):
        with open(os.path.join(ROOT, ".github", *p), encoding="utf-8") as fh:
            return fh.read()

    def test_the_watchers_set_up_python_with_the_pinned_action_and_report_their_own_failure(self):
        pinned = "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0"
        self.assertIn(pinned, self.read("workflows", "update-prices.yml"))
        for name in ("watch-releases.yml", "check-staleness.yml"):
            wf = self.read("workflows", name)
            self.assertIn(pinned, wf, name)
            self.assertLess(wf.index(pinned), wf.index("run: python pipeline/common/"), name)
            self.assertNotIn("python3 pipeline", wf, name)
            self.assertIn("Watcher failing: ${context.workflow}", wf, name)
            self.assertIn("shell: bash\n", wf, name)  # pipefail through tee

    def test_the_deploy_reports_an_unpublished_site_and_data_jobs_grant_it(self):
        wf = self.read("workflows", "deploy.yml")
        self.assertIn("'Site not republished: a check failed'", wf)
        self.assertIn("needs: [checks, build, deploy]", wf)
        self.assertEqual(wf.count("continue-on-error: ${{ inputs.soft == true }}"), 5)  # install, validate, build, upload, deploy-pages
        self.assertIn("failed: ${{ steps.verdict.outputs.failed }}", self.read("workflows", "ci.yml"))
        for name in ("update-prices", "update-portwatch", "update-annual"):
            self.assertIn("issues: write   # the issue \"Site not republished", self.read("workflows", name + ".yml"), name)

    def test_a_deployment_in_progress_is_never_cancelled(self):
        wf = self.read("workflows", "deploy.yml")
        self.assertEqual(wf.count("\nconcurrency:\n  group: pages\n  cancel-in-progress: false\n"), 1)
        self.assertEqual(wf.count("cancel-in-progress"), 1, "one setting, at the level of the workflow")
        for name in ("update-prices", "update-portwatch", "update-annual"):
            caller = self.read("workflows", name + ".yml")
            self.assertEqual(caller.count("    uses: ./.github/workflows/deploy.yml\n"), 1, name)  # a data update publishes through it
            self.assertNotIn("group: pages", caller, name)  # ... and adds no group of its own to the publication
        guide = " ".join(_text("docs", "UPDATING.md").split())
        self.assertIn("The publication has its own group, `pages` (`deploy.yml`): one deployment at a time, and a deployment in progress is never "
                      "cancelled.", guide)
        self.assertIn("waits for the deployment in progress; its own checks then run, and it publishes the commit that they ran on, which holds the "
                      "other's.", guide)
        self.assertIn("GitHub keeps one waiting deployment too: a third one takes its place, and the replaced one shows as cancelled.", guide)

    def test_the_issue_of_an_unpublished_site_sends_to_a_start_by_hand_not_to_jobs_run_again(self):
        """A build or a deployment job that is run again alone publishes the commit that the checks of its run ran on, and a whole data
        update that is run again asks its sources again: the issue sends to a start of the deployment by hand, as the guide does, and the
        guide's line on cancelled runs names the group of the publication too. The notice of a repository where Pages is not enabled
        sends to the same start by hand. And the issue promises a new try only of a data update that pushes new data: the update
        workflows call the deployment when the output `deploy` of the finishing action is 'true'."""
        wf = self.read("workflows", "deploy.yml")
        self.assertEqual(wf.count("fix the cause (after a passing hiccup of npm, pip or Pages, start \"Deploy site\" by hand: Actions tab, "
                                  "\"Run workflow\"). Every data update that pushes new data tries to publish again, and this issue closes "
                                  "automatically when a run publishes."), 1)
        self.assertNotIn("re-run the failed jobs", wf)
        self.assertNotIn("re-run this workflow", wf)
        self.assertEqual(wf.count("Enable it in Settings > Pages > Source: GitHub Actions, then start \\\"Deploy site\\\" by hand (Actions tab, "
                                  "\\\"Run workflow\\\").\"\n"), 1)
        for name in ("update-prices", "update-portwatch", "update-annual"):
            caller = self.read("workflows", name + ".yml")
            self.assertEqual(caller.count("  deploy:\n    needs: update\n    if: needs.update.outputs.deploy == 'true'\n"), 1, name)
        action = self.read("actions", "finish-data-update", "action.yml")
        self.assertEqual(action.count("    description: \"'true' when site data (not just the status files) changed and was pushed.\"\n"), 1)
        self.assertEqual(wf.count("  workflow_dispatch:\n"), 1, "the deployment can be started by hand")
        guide = " ".join(_text("docs", "UPDATING.md").split())
        self.assertIn("start \"Deploy site\" by hand instead (Actions tab, \"Run workflow\"), which checks and publishes the tip.", guide)
        self.assertIn("- **Cancelled runs** (a waiting run replaced by a newer one, in the `data-update` group or in the publication's group "
                      "`pages`) are not failures.", guide)

    def test_a_deployment_builds_the_commit_that_its_checks_ran_on(self):
        """A data update passes a branch, and each checkout of a branch takes its tip of that moment. A push that arrives during the checks of a
        data update's deployment now waits (the deployment is not cancelled): were the build to check the branch out again, it would publish
        that push before any check had run on it. So the checks note the commit that they checked out and the build takes that one."""
        ci, wf = self.read("workflows", "ci.yml"), self.read("workflows", "deploy.yml")
        steps, _ = workflow_steps(ci, job="checks")
        self.assertTrue(steps[0]["uses"].startswith("actions/checkout@"), steps[0])
        self.assertEqual(ci.count("actions/checkout@"), 1, "no second checkout moves the tree after the commit is noted")
        self.assertEqual(ci.count("          ref: ${{ inputs.ref }}\n"), 1, "the checks take what the caller asks for")
        self.assertEqual({k: steps[1].get(k) for k in ("name", "id", "run", "continue-on-error", "if")},
                         {"name": "Note the commit that is checked", "id": "commit", "run": 'echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"',
                          "continue-on-error": None, "if": None}, "the first step after the checkout, before anything is installed")
        self.assertEqual(ci.count("      commit: ${{ steps.commit.outputs.sha }}\n    steps:\n"), 1, "an output of the job")
        self.assertEqual(ci.count("      commit:\n        description: \"The commit that the checks ran on (the deploy workflow builds that commit)\"\n"
                                  "        value: ${{ jobs.checks.outputs.commit }}\n"), 1, "an output of the called workflow")
        build = wf[wf.index("\n  build:\n"):wf.index("\n  deploy:\n")]
        self.assertIn("    needs: checks\n    if: needs.checks.outputs.ok == 'true'\n", build)
        self.assertEqual(build.count("actions/checkout@"), 1)
        self.assertEqual(build.count("ref: "), 1)
        # the ref asked for stands behind it only for a run whose checks noted nothing, which then builds as it did before
        self.assertIn("          ref: ${{ needs.checks.outputs.commit || inputs.ref }}\n", build)
        self.assertEqual(wf.count("needs.checks.outputs.commit"), 1)
        guide = " ".join(_text("docs", "UPDATING.md").split())
        self.assertIn("The build never takes a commit that the checks did not run on: `ci.yml` notes the commit that it checked out (its output "
                      "`commit`) and the build job of `deploy.yml` checks out that commit, not the tip that `main` has reached since.", guide)
        self.assertIn('So a build or a deployment job that is run again alone ("Re-run failed jobs") publishes the commit that the checks of that run '
                      'noted, also where `main` has moved on since: start "Deploy site" by hand instead (Actions tab, "Run workflow"), which checks '
                      'and publishes the tip.', guide)
        self.assertIn("\n  workflow_dispatch:\n", wf, "the workflow can be started by hand")

    def test_the_discard_reverts_path_by_path_and_a_push_that_failed_is_recorded(self):
        action = self.read("actions", "finish-data-update", "action.yml")
        self.assertIn('for p in $PATHS; do\n          git checkout -- "$p" 2> /dev/null || true', action)
        self.assertIn("if: steps.validate.outcome != 'failure' || steps.discard.outputs.clean == 'true'", action)
        self.assertIn("const pTitle = 'Data update not pushed';", action)
        push = self.read("actions", "finish-data-update", "push.sh")
        self.assertIn('status.py discard "$s" "update not pushed: $reason"', push)
        self.assertNotIn("push -f", push)
        self.assertNotIn("--force", push)


def _text(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as fh:
        return fh.read()


def workflow_steps(text, job="update"):
    """[{name, id, continue-on-error, timeout-minutes, run, uses}] of the steps of ``job``, and the job's own timeout (minutes), read as
    text (the shape of these workflow files; no YAML library is a dependency of the pipeline)."""
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln == f"  {job}:")
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^  \S", lines[i])), len(lines))
    block = lines[start:end]
    job_limit = next((int(m.group(1)) for ln in block if (m := re.match(r"^    timeout-minutes: (\d+)", ln))), None)
    steps, cur = [], None
    for ln in block[next(i for i, x in enumerate(block) if x == "    steps:") + 1:]:
        if ln.startswith("      - "):
            cur = {}
            steps.append(cur)
            ln = "        " + ln[8:]
        if cur is not None and (m := re.match(r"^        ([\w-]+): ?(.*)$", ln)):
            cur[m.group(1)] = m.group(2)
    return steps, job_limit


def run_block(text, step_name, key="run"):
    """The shell of the ``run: |`` of the step ``step_name`` of a workflow or an action file, dedented (``key="script"``: the
    program of its ``script: |``)."""
    lines = text.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.strip() == f"- name: {step_name}")
    indent = len(lines[i]) - len(lines[i].lstrip())
    for k in range(i + 1, len(lines)):
        ln = lines[k]
        if ln.strip().startswith("- name:") and len(ln) - len(ln.lstrip()) == indent:
            break
        if ln.strip() == f"{key}: |":
            base = len(ln) - len(ln.lstrip()) + 2
            out = []
            for m in lines[k + 1:]:
                if m.strip() and len(m) - len(m.lstrip()) < base:
                    break
                out.append(m[base:] if m.strip() else "")
            return "\n".join(out)
    raise KeyError(step_name)


class JobLimits(unittest.TestCase):
    """A job that reaches its own limit is cancelled before its last step can record anything: a red run, and an e-mail. Each update job
    therefore holds the limits of its steps and fifteen minutes more, for the steps that have none (checkout, the set-up of Python
    and Node, the finish action)."""

    def test_every_update_job_holds_the_limits_of_its_steps_and_fifteen_minutes_more(self):
        for name in ("update-prices.yml", "update-portwatch.yml", "update-annual.yml"):
            steps, job_limit = workflow_steps(_text(".github", "workflows", name))
            limits = [int(x["timeout-minutes"]) for x in steps if "timeout-minutes" in x]
            self.assertTrue(limits, name)
            self.assertIsNotNone(job_limit, name)
            self.assertGreaterEqual(job_limit, sum(limits) + 15, f"{name}: the job stops at {job_limit} minutes, its steps may take {sum(limits)}")


# The alert step as actions/github-script runs it: its program is the body of an async function that is given github, context, core and
# require. The GitHub of the test lists the issues it is told are open and keeps what the program asks to create, change or comment.
ALERT_HARNESS = r"""
const fs = require('fs');
const [program, issues] = [process.argv[1], process.argv[2]];
const open = JSON.parse(fs.readFileSync(issues, 'utf8'));
const calls = [];
const keep = (name) => async (args) => { calls.push({ ...args, call: name }); return { data: {} }; };
const github = { paginate: async () => open, rest: { issues: { createLabel: async () => ({}), listForRepo: () => {}, create: keep('create'),
  update: keep('update'), createComment: keep('comment') } } };
const context = { repo: { owner: 'o', repo: 'r' }, serverUrl: 'https://example.invalid', runId: 1 };
const warnings = [];
const core = { warning: (m) => warnings.push(m) };
const AsyncFunction = (async () => {}).constructor;
new AsyncFunction('github', 'context', 'core', 'require', fs.readFileSync(program, 'utf8'))(github, context, core, require)
  .then(() => process.stdout.write(JSON.stringify({ calls, warnings })));
"""
DISCARDED = "Data update discarded by the data checks"
NOT_PUSHED = "Data update not pushed"


class PortStepInTheJob(unittest.TestCase):
    """The PortWatch job has a second step for the port series. Its shape is read from the workflow; what the finish action does with
    each way that step can end is run on a copy of the data in a temporary repository (the shell of the action as it is in action.yml:
    record, validate, discard, commit and push to a local remote); the two update steps are replaced by their effects."""

    WF = ".github/workflows/update-portwatch.yml"
    PORTS = "portwatch-port-traffic"

    @classmethod
    def setUpClass(cls):
        cls.wf = _text(".github", "workflows", "update-portwatch.yml")
        cls.action = _text(".github", "actions", "finish-data-update", "action.yml")
        cls.steps, cls.job_limit = workflow_steps(cls.wf)

    # ------------------------------------------------------------------------------------------ the shape of the job
    def step(self, step_id):
        return next(x for x in self.steps if x.get("id") == step_id)

    def test_the_limit_of_the_job_holds_the_limits_of_its_steps_and_fifteen_minutes_more(self):
        limits = [int(x["timeout-minutes"]) for x in self.steps if "timeout-minutes" in x]
        self.assertGreaterEqual(len(limits), 7)
        self.assertEqual(sum(limits), 10 + 5 + 25 + 15 + 1 + 5 + 5 + 5)
        self.assertGreaterEqual(self.job_limit, sum(limits) + 15, "a job limit that is hit is a red run and an e-mail")
        # the other PortWatch step of the job keeps the limit it had
        self.assertEqual(self.step("fetch")["timeout-minutes"], "25")

    def test_the_port_step_follows_the_chokepoint_step_cannot_turn_the_job_red_and_is_stopped_by_its_limit(self):
        order = [x.get("id") or x.get("name") for x in self.steps]
        self.assertLess(order.index("fetch"), order.index("ports"))
        self.assertLess(order.index("ports"), order.index("alerts"))
        port = self.step("ports")
        self.assertEqual(port["continue-on-error"], "true")
        self.assertEqual(port["timeout-minutes"], "15")
        self.assertEqual(port["run"], "python pipeline/freight/fetch_portwatch_port_traffic.py")
        self.assertNotIn("--", port["run"], "the scheduled step takes no option: the weekly run")
        self.assertEqual(self.step("fetch")["continue-on-error"], "true")
        self.assertNotIn("if", port, "the step runs whatever the chokepoint step did")
        # no step of the job can turn it red: every step that runs a script is continue-on-error
        for x in self.steps:
            if x.get("run") and "timeout-minutes" in x:
                self.assertEqual(x.get("continue-on-error"), "true", x.get("name"))

    def test_the_finish_step_records_commits_and_validates_the_port_series_with_the_other_sources(self):
        self.assertIn('sources: "portwatch portwatch-port-traffic build-alerts build-market-now build-changes"', self.wf)
        paths = re.search(r'^\s+paths: "([^"]+)"', self.wf, re.M).group(1).split()
        self.assertIn("data/freight/port-traffic", paths)
        self.assertIn("data/freight/portwatch", paths)
        self.assertIn("data/_status", paths)
        steps_arg = re.search(r"steps: \|\n((?:\s+\$\{\{.*\n)+)", self.wf).group(1).split("\n")
        lines = [ln.strip() for ln in steps_arg if ln.strip()]
        self.assertIn("${{ steps.ports.outcome }} portwatch-port-traffic", lines)
        self.assertIn("${{ steps.fetch.outcome }} portwatch", lines)
        # every step that has an id has its outcome line: a step that does not finish is recorded as failed
        self.assertEqual(sorted(re.search(r"steps\.(\w+)\.outcome", ln).group(1) for ln in lines),
                         sorted(x["id"] for x in self.steps if x.get("id") in ("fetch", "ports", "alerts", "market", "changes")))
        # the calendar of the About window names the sources of the job as the finish step does
        import changes
        self.assertEqual(set(changes.JOBS["update-portwatch"]), {"portwatch", "portwatch-port-traffic"})

    def test_no_restore_step_and_no_artifact_for_the_ports(self):
        self.assertEqual(len(re.findall(r"restore_", self.wf)), 1)
        self.assertEqual(self.wf.count("upload-artifact"), 1)
        artifact = self.wf[self.wf.index("upload-artifact"):]
        self.assertIn("name: portwatch-daily", artifact)
        self.assertIn("path: pipeline/cache/portwatch\n", artifact)
        self.assertNotIn("port-traffic", artifact)
        self.assertNotIn("port-traffic", "\n".join(x.get("run", "") for x in self.steps if x.get("id") != "ports" and "rm -f" not in x.get("run", "")))

    def test_a_port_file_left_half_written_by_a_killed_step_is_removed_before_the_checks(self):
        names = [x.get("name") for x in self.steps]
        i = names.index("Remove a port file left half written")
        self.assertEqual(names[i - 1], "Fetch PortWatch port traffic and rebuild the port series")
        self.assertEqual(self.steps[i]["run"], "rm -f data/freight/port-traffic/*.tmp")
        self.assertEqual(self.steps[i]["continue-on-error"], "true")

    def test_the_schedule_is_the_one_it_was(self):
        self.assertIn('cron: "17 19 * * 3"', self.wf)
        self.assertEqual(self.wf.count("cron:"), 1)

    # ------------------------------------------------------------------------------------------ the job, simulated
    @classmethod
    def sandbox(cls):
        """A temporary repository with a copy of data/, the data checks, status.py and push.sh, and a bare remote it pushes to."""
        if getattr(cls, "_box", None):
            return cls._box
        box = tempfile.mkdtemp()
        cls._box = box
        repo, remote, bin_ = os.path.join(box, "repo"), os.path.join(box, "origin.git"), os.path.join(box, "bin")
        os.makedirs(os.path.join(repo, "web", "scripts"))
        os.makedirs(os.path.join(repo, "pipeline", "common"))
        os.makedirs(os.path.join(repo, ".github", "actions", "finish-data-update"))
        os.makedirs(bin_)
        os.symlink(sys.executable, os.path.join(bin_, "python"))
        shutil.copytree(os.path.join(ROOT, "data"), os.path.join(repo, "data"))
        for f in os.listdir(os.path.join(ROOT, "web", "scripts")):
            if f.endswith(".mjs") and not f.endswith(".test.mjs"):
                shutil.copy(os.path.join(ROOT, "web", "scripts", f), os.path.join(repo, "web", "scripts", f))
        shutil.copy(os.path.join(ROOT, "pipeline", "common", "status.py"), os.path.join(repo, "pipeline", "common", "status.py"))
        shutil.copy(os.path.join(ROOT, ".github", "actions", "finish-data-update", "push.sh"),
                    os.path.join(repo, ".github", "actions", "finish-data-update", "push.sh"))
        shutil.copy(os.path.join(ROOT, ".gitattributes"), os.path.join(repo, ".gitattributes"))
        for ln in (["git", "init", "-q", "-b", "main"], ["git", "config", "user.email", "t@example.invalid"], ["git", "config", "user.name", "t"],
                   ["git", "config", "commit.gpgsign", "false"], ["git", "add", "-A"], ["git", "commit", "-q", "-m", "base"]):
            subprocess.run(ln, cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True, capture_output=True)
        subprocess.run(["git", "remote", "add", "origin", remote], cwd=repo, check=True)
        subprocess.run(["git", "push", "-q", "origin", "main"], cwd=repo, check=True, capture_output=True)
        cls.base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()
        return box

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "_box", None):
            shutil.rmtree(cls._box, ignore_errors=True)

    def setUp(self):
        box = self.sandbox()
        self.repo, self.remote = os.path.join(box, "repo"), os.path.join(box, "origin.git")
        self.env = dict(os.environ, PATH=os.path.join(box, "bin") + os.pathsep + os.environ["PATH"], RUNNER_TEMP=box,
                        GITHUB_OUTPUT=os.path.join(box, "out.txt"), PYTHON=sys.executable)
        for k in ("GITHUB_ACTIONS", "DATA_GUARD", "STATUS_JOURNAL"):
            self.env.pop(k, None)
        self.env["STATUS_JOURNAL"] = os.path.join(box, "journal")
        for ln in (["git", "reset", "-q", "--hard", self.base], ["git", "clean", "-fdq"], ["git", "push", "-q", "-f", "origin", f"{self.base}:main"]):
            subprocess.run(ln, cwd=self.repo, check=True, capture_output=True)
        for f in ("out.txt", "journal", "data-validation.log", "data-validation.log.validate", "data-validation.log.guard",
                  "data-validation-refused.log"):
            if os.path.exists(os.path.join(box, f)):
                os.remove(os.path.join(box, f))
        # when the simulated job begins: after every record the committed status file holds (the weekly job writes them, and the checks run after it),
        # so that a source this job does not record is one that did not finish
        self.since = status._now()

    def sh(self, script, **env):
        r = subprocess.run(["bash", "-c", script], cwd=self.repo, env={**self.env, **env}, capture_output=True, text=True)
        return r

    def block(self, step_name, **env):
        """The shell of a step of the finish action, run as GitHub runs a composite step with ``shell: bash``: it stops at the first
        command that fails, in a pipe too."""
        return subprocess.run(["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", run_block(self.action, step_name)],
                              cwd=self.repo, env={**self.env, **env}, capture_output=True, text=True)

    def temp_file(self, name):
        with open(os.path.join(self.env["RUNNER_TEMP"], name), encoding="utf-8") as fh:
            return fh.read()

    def alert(self, open_issues=(), sources=None, **env):
        """Run the program of the alert step under node; ``sources`` replaces the status file. Returns what it asked of GitHub."""
        if sources is not None:
            with open(os.path.join(self.repo, "data", "_status", "updates.json"), "w", encoding="utf-8") as fh:
                json.dump({"sources": sources}, fh)
        program, issues = (os.path.join(self.env["RUNNER_TEMP"], n) for n in ("alert.js", "issues.json"))
        with open(program, "w", encoding="utf-8") as fh:
            fh.write(run_block(self.action, "Alert on repeated failures", key="script"))
        with open(issues, "w", encoding="utf-8") as fh:
            json.dump([{"number": n, "title": title, "body": body} for n, (title, body) in enumerate(open_issues, 1)], fh)
        r = subprocess.run(["node", "-e", ALERT_HARNESS, program, issues], cwd=self.repo,
                           env={**self.env, "NOT_COMMITTED": "false", "PUSH_RESULT": "pushed", **env}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        done = json.loads(r.stdout)
        self.assertEqual(done["warnings"], [], "the step ran to its end")
        return done["calls"]

    def py(self, code):
        r = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, 'pipeline/common'); import status\n" + code], cwd=self.repo,
                           env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def status(self):
        with open(os.path.join(self.repo, "data", "_status", "updates.json"), encoding="utf-8") as fh:
            return json.load(fh)["sources"]

    def chokepoint_update(self):
        """What the chokepoint step leaves: a changed series file and its success in the status file. Returns (path, new text)."""
        d = os.path.join(self.repo, "data", "freight", "portwatch")
        name = sorted(f for f in os.listdir(d) if f.endswith(".json"))[0]
        path = os.path.join(d, name)
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["updated_by_the_test"] = True
        text = json.dumps(doc, separators=(",", ":"))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.py("status.record_success('portwatch', records=80600, data_to='2026-11-20', note='updated')")
        return path, text

    def finish(self, outcomes, paths=None):
        """Run the finish action's shell: record, validate, discard, commit. ``outcomes`` {step id: outcome}. Returns what it decided."""
        steps_arg = re.search(r"steps: \|\n((?:\s+\$\{\{.*\n)+)", self.wf).group(1)
        steps_arg = re.sub(r"\$\{\{ steps\.(\w+)\.outcome \}\}", lambda m: outcomes.get(m.group(1), "success"), steps_arg)
        steps_arg = "\n".join(ln.strip() for ln in steps_arg.split("\n"))
        sources = re.search(r'^\s+sources: "([^"]+)"', self.wf, re.M).group(1)
        paths = paths or re.search(r'^\s+paths: "([^"]+)"', self.wf, re.M).group(1)
        res = {}
        self.block("Record a failure for an update step that did not finish", STEPS=steps_arg, SINCE=self.since)
        v = self.block("Validate data")
        res["validate"] = v.returncode
        res["validation"] = v.stdout + v.stderr
        out = os.path.join(self.env["RUNNER_TEMP"], "out.txt")
        if v.returncode != 0:
            d = self.block("Discard invalid data", PATHS=paths, SOURCES=sources)
            res["discard"] = d.stdout + d.stderr
            res["clean"] = "clean=true" in open(out).read() if os.path.exists(out) else None
        if v.returncode == 0 or res.get("clean"):
            c = self.block("Commit and push", MESSAGE="data: update PortWatch", DEFAULT_BRANCH="main", PATHS=paths,
                           SOURCES=sources, GITHUB_ACTION_PATH=os.path.join(self.repo, ".github", "actions", "finish-data-update"))
            res["push"] = c.stdout + c.stderr
        return res

    def remote_file(self, rel):
        r = subprocess.run(["git", "--git-dir", self.remote, "show", f"main:{rel}"], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else None

    def remote_changed(self):
        r = subprocess.run(["git", "--git-dir", self.remote, "diff", "--name-only", self.base, "main"], capture_output=True, text=True)
        return [x for x in r.stdout.split("\n") if x]

    def before(self, source):
        """The record of ``source`` in the status file the simulation starts from, which is the committed one: whatever the weekly job left there
        (a source that never ran, one that succeeded, one that failed once or twice) is the state a test must hold on, so the tests count from it."""
        e = self.status().get(source) or {}
        return {"failures": e.get("consecutive_failures") or 0, "discards": e.get("discards") or 0, "last_success": e.get("last_success")}

    def a_port_file(self):
        d = os.path.join(self.repo, "data", "freight", "port-traffic")
        name = sorted(f for f in os.listdir(d) if re.match(r"port\d+\.json$", f))[0]
        return os.path.join(d, name)

    def test_the_base_of_the_simulation_passes_the_checks_of_the_job(self):
        v = self.sh("node web/scripts/validate-data.mjs && node web/scripts/guard-data.mjs")
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)

    def test_a_port_step_that_fails_costs_the_chokepoint_update_nothing(self):
        """The script ends with exit 0 and a failure recorded (the service was down): the step succeeds, the files are as they were."""
        path, text = self.chokepoint_update()
        before = self.before(self.PORTS)
        self.py(f"status.record_failure({self.PORTS!r}, 'HTTP 503 after 4 attempts (services9.arcgis.com)')")
        res = self.finish({"fetch": "success", "ports": "success", "alerts": "success", "changes": "success"})
        self.assertEqual(res["validate"], 0, res["validation"])
        self.assertEqual(self.remote_file(os.path.relpath(path, self.repo)), text)
        self.assertIn("data/_status/updates.json", self.remote_changed())
        self.assertFalse([x for x in self.remote_changed() if "port-traffic" in x])
        st = json.loads(self.remote_file("data/_status/updates.json"))["sources"]
        self.assertEqual((st["portwatch"]["consecutive_failures"], st[self.PORTS]["consecutive_failures"]), (0, before["failures"] + 1))
        self.assertEqual(st[self.PORTS]["last_success"], before["last_success"], "a failure keeps the last success")

    def test_a_port_step_killed_by_its_limit_is_recorded_as_failed_and_the_chokepoint_update_is_committed(self):
        path, text = self.chokepoint_update()
        before = self.before(self.PORTS)
        # GitHub reports a step stopped by its timeout-minutes as a failure (continue-on-error keeps the job going); nothing was recorded
        res = self.finish({"fetch": "success", "ports": "failure", "alerts": "success", "changes": "success"})
        self.assertEqual(res["validate"], 0, res["validation"])
        self.assertEqual(self.remote_file(os.path.relpath(path, self.repo)), text)
        st = json.loads(self.remote_file("data/_status/updates.json"))["sources"]
        self.assertEqual(st["portwatch"]["consecutive_failures"], 0)
        self.assertEqual(st[self.PORTS]["consecutive_failures"], before["failures"] + 1)
        self.assertIn("timed out, crashed or cancelled", st[self.PORTS]["last_error"])
        # and the alert step opens its issue at the third run, not before
        report = json.loads(self.sh("python pipeline/common/status.py report").stdout)
        self.assertEqual(self.PORTS in report["failing"], before["failures"] + 1 >= 3)
        self.assertIn(self.PORTS, report["all"])

    def test_a_port_file_left_half_written_is_refused_by_the_checks_unless_the_step_that_removes_it_ran(self):
        path, text = self.chokepoint_update()
        tmp = os.path.join(os.path.dirname(self.a_port_file()), "port1.json.tmp")
        with open(tmp, "w") as fh:
            fh.write('{"id":"port1"')
        removed = self.sh(self.steps_run("Remove a port file left half written"))
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertFalse(os.path.exists(tmp))
        res = self.finish({"fetch": "success", "ports": "failure", "alerts": "success", "changes": "success"})
        self.assertEqual(res["validate"], 0, res["validation"])
        self.assertEqual(self.remote_file(os.path.relpath(path, self.repo)), text)
        # without that step the checks refuse the folder and discard the whole update
        subprocess.run(["git", "reset", "-q", "--hard", self.base], cwd=self.repo, check=True)
        subprocess.run(["git", "clean", "-fdq"], cwd=self.repo, check=True)
        subprocess.run(["git", "push", "-q", "-f", "origin", f"{self.base}:main"], cwd=self.repo, check=True, capture_output=True)
        path, text = self.chokepoint_update()
        with open(tmp, "w") as fh:
            fh.write('{"id":"port1"')
        res = self.finish({"fetch": "success", "ports": "failure", "alerts": "success", "changes": "success"})
        self.assertNotEqual(res["validate"], 0)
        self.assertIn("port1.json.tmp: not a port file", res["validation"])

    def steps_run(self, name):
        return next(x["run"] for x in self.steps if x.get("name") == name)

    def test_when_the_checks_refuse_a_port_file_the_whole_update_is_discarded_the_chokepoint_series_with_it(self):
        """The coupling that the script exists to avoid (it writes nothing that the checks refuse): when it does happen, every path of the job
        is put back to the last commit and a failure is recorded for each source of the job."""
        sources = ("portwatch", self.PORTS, "build-alerts", "build-market-now", "build-changes")
        before = {source: self.before(source)["failures"] for source in sources}      # the committed record: the discard puts it back, then adds the failure
        dropped = {source: self.before(source)["discards"] for source in sources}
        path, text = self.chokepoint_update()
        port = self.a_port_file()
        with open(port, encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["calls"]["tanker"] = doc["calls"]["tanker"][:-1]          # the twelve arrays no longer have one length
        with open(port, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, separators=(",", ":"))
        res = self.finish({"fetch": "success", "ports": "success", "alerts": "success", "changes": "success"})
        self.assertNotEqual(res["validate"], 0)
        self.assertIn("freight/port-traffic/", res["validation"])
        self.assertTrue(res["clean"], res["discard"])
        self.assertEqual(self.remote_changed(), ["data/_status/log.jsonl", "data/_status/updates.json"])      # only the record of the failure
        with open(path, encoding="utf-8") as fh:
            self.assertNotIn("updated_by_the_test", fh.read(), "the chokepoint update was discarded with the rest")
        st = json.loads(self.remote_file("data/_status/updates.json"))["sources"]
        for source in sources:
            self.assertEqual(st[source]["consecutive_failures"], before[source] + 1, source)
            self.assertEqual(st[source]["discards"], dropped[source] + 1, source)
            self.assertTrue(st[source]["last_error"].startswith("update discarded: data validation failed"), source)

    def test_a_port_file_that_lost_weeks_is_refused_by_the_guard_in_the_same_way(self):
        path, text = self.chokepoint_update()
        port = self.a_port_file()
        with open(port, encoding="utf-8") as fh:
            doc = json.load(fh)
        for k in ("calls", "exports", "imports"):
            for t in doc[k]:
                doc[k][t] = doc[k][t][:-5]
        doc["y"] = (datetime.strptime(doc["y"], "%Y-%m-%d") - timedelta(days=35)).strftime("%Y-%m-%d")
        with open(port, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, separators=(",", ":"))
        res = self.finish({"fetch": "success", "ports": "success", "alerts": "success", "changes": "success"})
        self.assertNotEqual(res["validate"], 0)
        self.assertIn("lost weeks", res["validation"])
        self.assertTrue(res["clean"], res["discard"])
        with open(path, encoding="utf-8") as fh:
            self.assertNotIn("updated_by_the_test", fh.read())
        self.assertFalse([x for x in self.remote_changed() if "port-traffic" in x])
        # the same files, a hand reading accepted on purpose: the override lets the guard through (the validators have nothing to say)
        guard = self.sh("node web/scripts/guard-data.mjs data/freight/port-traffic", DATA_GUARD="off")
        self.assertEqual(guard.returncode, 0, guard.stdout + guard.stderr)

    # ------------------------------------------------------------------------------------------ what a refusal leaves to read
    JOB_SOURCES = ("portwatch", PORTS, "build-alerts", "build-market-now", "build-changes")

    def rewrite_a_week(self):
        """One value of the first week of a port file changed: only the guard refuses it, in words that hold none of those the
        discard searches for. Returns the path of the file under data/."""
        port = self.a_port_file()
        with open(port, encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["calls"]["tanker"][0] += 1
        with open(port, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, separators=(",", ":"))
        return os.path.relpath(port, os.path.join(self.repo, "data")).replace(os.sep, "/")

    def the_rewritten_week(self, res, rel):
        lines = [ln for ln in res["validation"].splitlines() if "was rewritten" in ln]
        self.assertEqual(len(lines), 1, res["validation"])
        self.assertTrue(lines[0].startswith(f"{rel}: week 1 (calls tanker) is older than the "), lines[0])
        self.assertIsNone(re.search("error|missing|invalid|unknown|lost|moved|shrank|revised|removed|frequency|outside", lines[0], re.I))
        return lines[0]

    def test_a_refusal_that_holds_none_of_the_searched_words_is_discarded_and_recorded_with_its_finding(self):
        dropped = {source: self.before(source)["discards"] for source in self.JOB_SOURCES}
        self.chokepoint_update()
        rel = self.rewrite_a_week()
        res = self.finish({"fetch": "success", "ports": "success", "alerts": "success", "changes": "success"})
        self.assertNotEqual(res["validate"], 0)
        finding = self.the_rewritten_week(res, rel)
        self.assertTrue(res["clean"], res["discard"])
        st = json.loads(self.remote_file("data/_status/updates.json"))["sources"]
        for source in self.JOB_SOURCES:
            self.assertEqual(st[source]["last_error"], "update discarded: data validation failed: " + finding, source)
            self.assertEqual(st[source]["discards"], dropped[source] + 1, source)

    def test_the_finding_of_the_guard_reaches_the_refused_file_and_the_issue_past_twenty_warnings(self):
        with open(os.path.join(self.repo, "web", "scripts", "validate-data.mjs"), "w", encoding="utf-8") as fh:
            fh.write("for (let i = 1; i <= 20; i++) console.warn(`warning ${i}: a point outside its country`);\n")
        self.chokepoint_update()
        rel = self.rewrite_a_week()
        res = self.finish({"fetch": "success", "ports": "success", "alerts": "success", "changes": "success"})
        self.assertNotEqual(res["validate"], 0)
        finding = self.the_rewritten_week(res, rel)
        refused = self.temp_file("data-validation-refused.log")
        self.assertIn(finding, refused.splitlines())
        self.assertNotIn("warning ", refused, "nothing of the check that passed")
        self.assertIn("warning 20: ", res["validation"], "the run log prints the whole output of both checks")
        self.assertEqual(self.status()["portwatch"]["last_error"], "update discarded: data validation failed: " + finding)
        made = [c for c in self.alert() if c["call"] == "create" and c["title"] == DISCARDED]
        self.assertEqual(len(made), 1)
        self.assertIn(finding, made[0]["body"].splitlines())
        self.assertNotIn("warning ", made[0]["body"])

    def test_the_refused_file_holds_the_last_eight_lines_of_each_check_that_failed_and_the_issue_cuts_each_line(self):
        for name, prefix in (("validate-data.mjs", "v"), ("guard-data.mjs", "g")):
            with open(os.path.join(self.repo, "web", "scripts", name), "w", encoding="utf-8") as fh:
                fh.write("for (let i = 1; i <= 12; i++) console.error(`" + prefix + "${i} ` + 'x'.repeat(300));\nprocess.exit(1);\n")
        v = self.block("Validate data")
        self.assertNotEqual(v.returncode, 0)
        want = [f"{p}{i} " + "x" * 300 for p in "vg" for i in range(5, 13)]
        self.assertEqual(self.temp_file("data-validation-refused.log").splitlines(), want, "both checks ran, the last 8 lines of each")
        sources = {"build-freight": self.record(1, 1, 1, "update discarded: data validation failed: x")}
        (made,) = self.alert(sources=sources)
        self.assertEqual(made["body"].split("```")[1].strip().splitlines(), [ln[:200] for ln in want])

    def stub_check(self, name, program):
        with open(os.path.join(self.repo, "web", "scripts", name), "w", encoding="utf-8") as fh:
            fh.write(program)

    def discard(self):
        paths = re.search(r'^\s+paths: "([^"]+)"', self.wf, re.M).group(1)
        return self.block("Discard invalid data", PATHS=paths, SOURCES=" ".join(self.JOB_SOURCES))

    def test_checks_that_fail_and_print_nothing_end_neither_step_and_the_record_points_to_the_run_log(self):
        for name in ("validate-data.mjs", "guard-data.mjs"):
            self.stub_check(name, "process.exit(1);\n")
        v = self.block("Validate data")
        self.assertNotEqual(v.returncode, 0)
        self.assertEqual(self.temp_file("data-validation-refused.log"), "")
        d = self.discard()
        self.assertEqual(d.returncode, 0, d.stdout + d.stderr)
        for source in self.JOB_SOURCES:
            self.assertEqual(self.status()[source]["last_error"], "update discarded: data validation failed: see the run log", source)

    def test_a_validator_that_fails_and_prints_nothing_does_not_keep_the_finding_of_the_guard_out(self):
        finding, summary = "a.json: week 1 is not the week it was", "data guard: 1 change(s) refused against the last commit; the previous data is kept"
        self.stub_check("validate-data.mjs", "process.exit(1);\n")
        self.stub_check("guard-data.mjs", f"console.error({finding!r});\nconsole.error({chr(10) + summary!r});\nprocess.exit(1);\n")
        v = self.block("Validate data")
        self.assertNotEqual(v.returncode, 0)
        self.assertEqual(self.temp_file("data-validation-refused.log").splitlines(), [finding, summary])
        d = self.discard()
        self.assertEqual(d.returncode, 0, d.stdout + d.stderr)
        self.assertEqual(self.status()["portwatch"]["last_error"], "update discarded: data validation failed: " + finding)

    @staticmethod
    def record(failures, discards, alert_after, error):
        entry = {"consecutive_failures": failures, "alert_after": alert_after, "last_error": error, "last_success": "2026-12-08T18:00:00Z",
                 "last_attempt": "2026-12-22T09:00:00Z", "data_to": None}
        return {**entry, "discards": discards} if discards else entry

    def test_after_checks_that_passed_an_open_discard_issue_keeps_the_output_it_has(self):
        v = self.block("Validate data")
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)
        self.assertEqual(self.temp_file("data-validation-refused.log"), "")
        sources = {"build-freight": self.record(1, 1, 1, "update discarded: data validation failed: x")}
        self.assertEqual(self.alert([(DISCARDED, "the output of the run that refused")], sources), [])

    def test_a_refusal_with_a_discard_issue_already_open_updates_that_issue_with_the_finding_of_this_run(self):
        finding = "a.json: week 1 was rewritten"
        with open(os.path.join(self.env["RUNNER_TEMP"], "data-validation-refused.log"), "w", encoding="utf-8") as fh:
            fh.write(finding + "\n")
        sources = {"build-freight": self.record(1, 1, 1, "update discarded: data validation failed: x")}
        calls = self.alert([(DISCARDED, "the output of an earlier run")], sources)
        self.assertEqual([(c["call"], c.get("issue_number")) for c in calls], [("update", 1)], "the open issue is changed, no second one is made")
        (call,) = calls
        self.assertNotIn("state", call, "it stays open")
        self.assertIn(finding, call["body"].splitlines())
        self.assertNotIn("the output of an earlier run", call["body"])

    def test_a_run_that_refused_and_committed_nothing_does_not_close_the_discard_issue(self):
        sources = {"build-freight": self.record(0, 0, 1, None)}
        self.assertEqual(self.alert([(DISCARDED, "b")], sources, NOT_COMMITTED="true"), [])
        calls = self.alert([(DISCARDED, "b")], sources)
        self.assertEqual([(c["call"], c.get("state")) for c in calls], [("comment", None), ("update", "closed")])

    def test_another_jobs_good_run_does_not_close_the_discard_issue_while_a_refused_source_has_not_succeeded(self):
        """A refused prices run leaves its sources at one failure of three, and the issue is opened for build-changes, which alerts at its first. The next
        good run of another job records build-changes as passed: nothing is left to list, and the refused sources are still not updated."""
        refused = "update discarded: data validation failed: x"
        sources = {"eia-spot": self.record(1, 1, 3, refused), "fao-prices": self.record(1, 1, 3, refused), "build-changes": self.record(0, 0, 1, None)}
        self.assertEqual(self.alert([(DISCARDED, "b")], sources), [], "no comment and no closing")
        # once each of them has succeeded, the same run closes it
        sources = {source: self.record(0, 0, 3, None) for source in sources}
        calls = self.alert([(DISCARDED, "b")], sources)
        self.assertEqual([(c["call"], c.get("state")) for c in calls], [("comment", None), ("update", "closed")])

    def test_a_refused_source_that_then_failed_for_another_reason_keeps_the_discard_issue_open(self):
        """A later failure of its own replaces the text of the last error, and the data of the refused run are still missing: the count of dropped runs
        since the last success says so."""
        sources = {"eia-spot": self.record(2, 1, 3, "HTTP 503 for a file"), "build-changes": self.record(0, 0, 1, None)}
        self.assertEqual(self.alert([(DISCARDED, "b")], sources), [])

    def test_a_refusal_recorded_without_a_count_of_dropped_runs_keeps_the_discard_issue_open_too(self):
        """A record written before dropped runs were counted says it by the text of its last error alone."""
        sources = {"faostat": self.record(1, 0, 2, "update discarded: data validation failed: x"), "build-changes": self.record(0, 0, 1, None)}
        self.assertEqual(self.alert([(DISCARDED, "b")], sources), [])

    def test_a_source_dropped_with_its_job_is_listed_whatever_its_own_count(self):
        """A build step alerts at its first failure: its only failure is the dropped run, which the issue of the whole update names."""
        for error, title in (("update discarded: data validation failed: x", DISCARDED), ("update not pushed: a refused push", NOT_PUSHED)):
            calls = self.alert(sources={"build-freight": self.record(1, 1, 1, error)})
            self.assertEqual([(c["call"], c["title"]) for c in calls], [("create", title)], error)
            self.assertIn("`build-freight`: " + error, calls[0]["body"])

    def test_the_issue_of_a_source_counts_its_own_failures_and_not_the_runs_whose_data_were_dropped(self):
        title = "Data update failing: eia-intl"
        error = "HTTP 403 for a file"
        self.assertEqual(self.alert(sources={"eia-intl": self.record(2, 1, 2, error)}), [], "one failure of its own of two")
        (made,) = self.alert(sources={"eia-intl": self.record(3, 1, 2, error)})
        self.assertEqual((made["call"], made["title"]), ("create", title))
        self.assertIn("has failed **2 runs** since its last success.", made["body"])
        self.assertEqual([ln for ln in made["body"].splitlines() if "dropped" in ln],
                         ["- Updates dropped since its last success (refused by the data checks or not pushed), not counted above: 1"])
        (made,) = self.alert(sources={"eia-intl": self.record(2, 0, 2, error)})
        self.assertIn("has failed **2 runs** since its last success.", made["body"])
        self.assertNotIn("dropped", made["body"])

    def test_an_update_that_cannot_be_pushed_is_recorded_as_a_run_dropped_for_each_source(self):
        before = {source: self.before(source) for source in self.JOB_SOURCES}
        d = os.path.join(self.repo, "data", "freight", "portwatch")
        rel = "data/freight/portwatch/" + sorted(f for f in os.listdir(d) if f.endswith(".json"))[0]
        with open(os.path.join(self.repo, rel), "w", encoding="utf-8") as fh:        # a newer commit on the file the job rewrites
            fh.write('{"a newer commit": true}')
        for ln in (["git", "add", rel], ["git", "commit", "-q", "-m", "newer"], ["git", "push", "-q", "origin", "HEAD:main"],
                   ["git", "reset", "-q", "--hard", self.base]):
            subprocess.run(ln, cwd=self.repo, check=True, capture_output=True)
        self.chokepoint_update()
        self.env["PUSH_RETRY_PAUSE"] = "0"
        res = self.finish({"fetch": "success", "ports": "success", "alerts": "success", "changes": "success"})
        self.assertEqual(res["validate"], 0, res["validation"])
        self.assertIn("result=recorded", self.temp_file("out.txt").splitlines(), res["push"])
        self.assertEqual(self.remote_file(rel), '{"a newer commit": true}', "nothing was forced")
        st = json.loads(self.remote_file("data/_status/updates.json"))["sources"]
        for source in self.JOB_SOURCES:
            e = st[source]
            self.assertEqual((e["consecutive_failures"], e["discards"]), (before[source]["failures"] + 1, before[source]["discards"] + 1), source)
            self.assertEqual(e["last_error"], f"update not pushed: conflict with a newer commit in {rel}", source)


class TheRegistryAndItsTable(unittest.TestCase):
    """DATA_SOURCES.md prints data/sources.json (pipeline/common/sources_table.py), and the checks before a publication compare the two: a job that
    commits the registry builds the table and commits it too. What the finish action does with the two files, when a newer commit changed the
    same source or when the checks refuse the update, is run in a small repository with three made-up sources."""

    REGISTRY, DOC, DIGEST = "data/sources.json", "DATA_SOURCES.md", "data/_status/changes.json"
    BUILD = "python pipeline/common/sources_table.py"
    FINISH = "./.github/actions/finish-data-update"
    ANNUAL = _text(".github", "workflows", "update-annual.yml")
    ACTION = _text(".github", "actions", "finish-data-update", "action.yml")

    # ------------------------------------------------------------------------------------------ the workflows
    def lacks(self, workflow):
        """What the data job of ``workflow`` (the text of its file) lacks to keep the table in step with the registry, one sentence for each
        thing; None when the job does not commit the registry."""
        listed = re.search(r'^\s+paths: "([^"]*)"', workflow, re.M)
        paths = [os.path.normpath(p) for p in (listed.group(1).split() if listed else ["data"])]  # "data": the default of the finish action
        commits = lambda f: any(p in (".", f) or f.startswith(p + "/") for p in paths)  # noqa: E731
        if self.FINISH not in workflow or not commits(self.REGISTRY):
            return None
        steps, _limit = workflow_steps(workflow)
        last = steps[next(i for i, x in enumerate(steps) if x.get("uses") == self.FINISH) - 1]
        out = [] if commits(self.DOC) else [f"{self.DOC} is not in its `paths`"]
        if last.get("run") != self.BUILD or "if" in last:  # a step between the two could write the registry again
            out.append(f"the step before the finish step is not `{self.BUILD}`, run in every case")
        return out

    def test_a_workflow_that_commits_the_registry_builds_its_table_and_commits_it(self):
        lacks = {name: self.lacks(_text(".github", "workflows", name)) for name in os.listdir(os.path.join(ROOT, ".github", "workflows"))}
        self.assertIsNotNone(lacks["update-annual.yml"], "the monthly job commits the registry: its builders write there the day a source was last read")
        for name, missing in lacks.items():
            self.assertFalse(missing, f"{name} commits {self.REGISTRY} and can leave the table of {self.DOC} out of date")
        step = next(x for x in workflow_steps(self.ANNUAL)[0] if x.get("run") == self.BUILD)
        self.assertEqual(step.get("continue-on-error"), "true", "no step can turn the job red")

    def test_the_rule_finds_each_way_to_leave_the_table_behind(self):
        found = re.search(r"^      - name: .*\n(?:        .*\n)*?        run: " + re.escape(self.BUILD) + r"\n", self.ANNUAL, re.M)
        self.assertIsNotNone(found, "the monthly job has a step that builds the table")
        step, update = found.group(0), "      - name: Update annual sources and rebuild dependent data\n"
        no_step = self.ANNUAL.replace(step, "")
        no_path = lambda text: re.sub(r'(paths: "[^"]*) DATA_SOURCES\.md', r"\1", text)  # noqa: E731
        for what, text, n in (("the job of 30 December 2026", no_path(no_step), 2),
                              ("the table is built and not committed", no_path(self.ANNUAL), 1),
                              ("the file is committed and not built", no_step, 1),
                              ("the table is compared, not built", self.ANNUAL.replace(self.BUILD, self.BUILD + " --check"), 1),
                              ("the table is built before the registry is written", no_step.replace(update, step + update), 1),
                              ("the table is built only after an update that succeeded",
                               self.ANNUAL.replace(step, step + "        if: steps.update.outcome == 'success'\n"), 1),
                              ("the whole of data/ is committed", re.sub(r'paths: "[^"]*"', 'paths: "data"', no_step), 2),
                              ("the paths are those the action has by default", re.sub(r'\n +paths: "[^"]*"', "", no_step), 2)):
            self.assertNotEqual(text, self.ANNUAL, what)
            self.assertEqual(len(self.lacks(text) or []), n, what)
        self.assertRegex(self.ACTION, r"\n  paths:\n    description: .*\n    default: data\n")
        self.assertIsNone(self.lacks(no_step.replace(" data/sources.json ", " ")), "a job that does not commit the registry owes nothing")

    # ------------------------------------------------------------------------------------------ the finish action, in a small repository
    def setUp(self):
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top, ignore_errors=True)
        self.repo, self.remote, self.out = (os.path.join(top, n) for n in ("repo", "origin.git", "out.txt"))
        for p in (".gitattributes", ".github/actions/finish-data-update/push.sh", "pipeline/common/status.py", "pipeline/common/sources_table.py"):
            os.makedirs(os.path.dirname(os.path.join(self.repo, p)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, p), os.path.join(self.repo, p))
        self.base = [{"id": i, "name": f"Source {i}", "publisher": "Publisher", "url": f"https://example.invalid/{i}", "licence": "CC BY 4.0",
                      "update": "yearly", "access": "download", "use": "one page", "cite": f"Source {i}, read on 1 June 2026"} for i in ("one", "two", "three")]
        # beside them the feed, and two stand-ins: a data check that passes and a program that writes the digest
        self.write({**self.files(self.base), "web/public/changes.atom": "<feed/>\n", "web/scripts/guard-data.mjs": "",
                    "pipeline/common/changes.py": "import json\nsources = json.load(open('data/sources.json'))\n"
                                                  "json.dump([[s['name'], s['cite']] for s in sources], open('data/_status/changes.json', 'w'))\n"})
        os.makedirs(os.path.join(top, "bin"))
        os.symlink(sys.executable, os.path.join(top, "bin", "python"))
        self.env = {**{k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "DATA_GUARD")}, "LC_ALL": "C", "PYTHON": sys.executable,
                    "PATH": os.path.join(top, "bin") + os.pathsep + os.environ["PATH"], "GIT_CONFIG_GLOBAL": os.devnull, "PUSH_RETRY_PAUSE": "0",
                    "GITHUB_OUTPUT": self.out, "RUNNER_TEMP": top, "STATUS_JOURNAL": os.path.join(top, "journal"),
                    "SOURCES": "faostat wna", "PATHS": re.search(r'^\s+paths: "([^"]+)"', self.ANNUAL, re.M).group(1)}
        self.git("init", "-q", "-b", "main")
        for k, v in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false")):
            self.git("config", k, v)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.git("init", "-q", "--bare", "-b", "main", self.remote)
        self.git("remote", "add", "origin", self.remote)
        self.git("push", "-q", "origin", "main")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True, capture_output=True, text=True).stdout

    def files(self, sources, after="Written by hand, after the table.\n"):
        """The files that hold the registry ``sources``: itself as the builders write it, its table in DATA_SOURCES.md, and a digest that names them."""
        return {self.REGISTRY: json.dumps(sources, indent=1, ensure_ascii=False),
                self.DOC: "Written by hand, before the table.\n\n" + sources_table.render(sources) + "\n\n" + after,
                self.DIGEST: json.dumps([[s["name"], s["cite"]] for s in sources])}

    def write(self, files):
        for p, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(self.repo, p)), exist_ok=True)
            with open(os.path.join(self.repo, p), "w", encoding="utf-8") as fh:
                fh.write(text)

    def two(self, **fields):
        """The registry, the second source with other ``fields``."""
        return [{**s, **fields} if s["id"] == "two" else s for s in self.base]

    def outputs(self):
        with open(self.out, encoding="utf-8") as fh:
            return fh.read().split()

    def published(self, *paths):
        return {p: self.git("--git-dir", self.remote, "show", f"main:{p}") for p in paths}

    def push_after(self, newer):
        """The job reads source "two" again while a newer commit (its files: ``newer``) reaches main. Returns what push.sh printed."""
        self.write(newer)
        self.git("commit", "-q", "-a", "-m", "newer")
        self.git("push", "-q", "origin", "HEAD:main")
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.write(self.files(self.two(cite="Source two, read on 30 December 2026")))
        r = subprocess.run(["bash", ".github/actions/finish-data-update/push.sh", "data: monthly update", "main", *self.env["PATHS"].split()],
                           cwd=self.repo, env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout + r.stderr

    def test_a_conflict_on_the_table_is_settled_by_building_it_again_in_the_newer_file(self):
        """The newer commit gives another name to the source that the run read again, and changes the text around the table."""
        after = "Written by hand, after the table, during the run.\n"
        said = self.push_after(self.files(self.two(name="Another name"), after))
        self.assertIn(f"Merge conflict in {self.DOC}", said, "one row of the table was changed on both sides")
        self.assertEqual(self.outputs(), ["deploy=false", "deploy=true", "result=pushed"], said)
        both = self.files(self.two(name="Another name", cite="Source two, read on 30 December 2026"), after)
        self.assertEqual(self.published(*both), both, "each file is the one that the merged registry gives, in the text of the newer commit")

    def test_a_table_that_cannot_be_built_again_costs_the_run_nothing_else(self):
        """The newer commit took the table out of the file, and the marks of its place with it: that file stays, and the data are pushed."""
        no_table = {self.DOC: "No table any more.\n"}
        said = self.push_after({**self.files(self.two(name="Another name")), **no_table})
        self.assertEqual(self.outputs(), ["deploy=false", "deploy=true", "result=pushed"], said)
        both = {**self.files(self.two(name="Another name", cite="Source two, read on 30 December 2026")), **no_table}
        self.assertEqual(self.published(*both), both)

    def test_a_conflict_in_the_registry_itself_still_drops_the_data_of_the_run(self):
        newer = self.files(self.two(cite="Source two, read on 29 December 2026"))
        said = self.push_after(newer)
        self.assertEqual(self.outputs(), ["deploy=false", "result=recorded"], said)
        self.assertNotIn("Traceback", said, "no table is built from a registry that did not merge")
        self.assertEqual(self.published(*newer), newer, "the newer commit is kept as it is")
        records = json.loads(self.published("data/_status/updates.json")["data/_status/updates.json"])["sources"]
        self.assertEqual({s: e["last_error"] for s, e in records.items()},
                         dict.fromkeys(("faostat", "wna"), f"update not pushed: conflict with a newer commit in {self.REGISTRY}"))

    def test_an_update_that_the_checks_refuse_puts_the_registry_and_its_table_back_together(self):
        self.write(self.files(self.two(cite="Source two, read on 30 December 2026")))
        r = subprocess.run(["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", run_block(self.ACTION, "Discard invalid data")],
                           cwd=self.repo, env=self.env, capture_output=True, text=True)
        self.assertEqual((r.returncode, self.outputs()), (0, ["clean=true"]), r.stdout + r.stderr)
        self.assertEqual(self.git("status", "--porcelain", "--", self.REGISTRY, self.DOC), "")


class MonthlyCustomsStepInTheJob(unittest.TestCase):
    """The annual job has a step that reads the monthly customs statistics. Its shape is read from the workflow; what it does is tested in
    test_monthly_trade.py with a mocked downloader."""

    @classmethod
    def setUpClass(cls):
        cls.wf = _text(".github", "workflows", "update-annual.yml")
        cls.steps, cls.job_limit = workflow_steps(cls.wf)

    def step(self, step_id):
        return next(x for x in self.steps if x.get("id") == step_id)

    def test_the_step_comes_after_the_update_and_before_the_digest_and_cannot_turn_the_job_red(self):
        ids = [x.get("id") or x.get("name") for x in self.steps]
        self.assertLess(ids.index("update"), ids.index("monthly"))
        self.assertLess(ids.index("monthly"), ids.index("changes"))
        self.assertLess(ids.index("changes"), ids.index("finish"))
        monthly = self.step("monthly")
        self.assertEqual(monthly["name"], "Read the monthly customs statistics")
        self.assertEqual(monthly["continue-on-error"], "true")
        self.assertEqual(monthly["timeout-minutes"], "40")
        self.assertEqual(monthly["run"], "exec python pipeline/trade/update_monthly_trade.py")
        self.assertNotIn("--", monthly["run"], "the scheduled step takes no option")
        self.assertNotIn("if", monthly, "the step runs whatever the update step did")
        # no step of the job that runs a script can turn it red
        for x in self.steps:
            if x.get("run") and "timeout-minutes" in x:
                self.assertEqual(x.get("continue-on-error"), "true", x.get("name"))

    def test_the_limit_of_the_job_is_the_limits_of_its_steps_plus_fifteen_minutes(self):
        limits = [int(x["timeout-minutes"]) for x in self.steps if "timeout-minutes" in x]
        self.assertEqual(sorted(limits), sorted([10, 10, 205, 40, 5]))
        self.assertEqual(self.job_limit, sum(limits) + 15)
        self.assertEqual(self.job_limit, 285)
        self.assertIn("(10 + 10 + 205 + 40 + 5) plus 15 minutes", self.wf)
        # the step's own stop, inside its limit, and the limits of the update step unchanged
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        import update_monthly_trade as U
        self.assertEqual(int(self.step("monthly")["timeout-minutes"]), U.STEP_MINUTES)
        self.assertLess(U.READ_MINUTES, U.STEP_MINUTES)
        self.assertEqual(self.step("update")["timeout-minutes"], "205")

    def test_the_finish_step_records_and_validates_the_sources_and_the_steps_of_the_monthly_reading(self):
        sources = re.search(r'^\s+sources: "([^"]+)"', self.wf, re.M).group(1).split()
        for s in ("customs-comext", "customs-census", "build-customs-monthly"):
            self.assertIn(s, sources)
        for s in ("usda-psd", "usgs-mcs", "eia-intl", "baci", "faostat", "wna", "build-freight", "build-alerts", "build-commodities", "build-monthly",
                  "build-coverage", "build-profiles", "build-prices", "build-changes"):
            self.assertIn(s, sources, "the sources the job had are still there")
        self.assertEqual(len(sources), len(set(sources)))
        steps_arg = re.search(r"steps: \|\n((?:\s+\$\{\{.*\n)+)", self.wf).group(1).split("\n")
        lines = [ln.strip() for ln in steps_arg if ln.strip()]
        self.assertIn("${{ steps.monthly.outcome }} customs-comext customs-census ?build-customs-monthly", lines)
        # every step that has an id and writes data has its outcome line: a step that does not finish is recorded as failed
        self.assertEqual(sorted(re.search(r"steps\.(\w+)\.outcome", ln).group(1) for ln in lines),
                         sorted(x["id"] for x in self.steps if x.get("id") in ("update", "monthly", "changes")))
        # the sources named on the lines are among the sources of the finish step
        for ln in lines:
            for s in re.sub(r"^\$\{\{[^}]*\}\}\s*", "", ln).split():
                self.assertIn(s.lstrip("?"), sources, ln)

    def test_the_paths_of_the_job_need_no_widening(self):
        paths = re.search(r'^\s+paths: "([^"]+)"', self.wf, re.M).group(1).split()
        for p in ("data/freight", "pipeline/cache", "data/sources.json", "data/_status"):
            self.assertIn(p, paths)
        self.assertEqual(paths, ["data/commodities", "data/coverage.json", "data/countries", "data/freight", "data/prices", "data/sources.json",
                                 "DATA_SOURCES.md", "data/_status", "pipeline/cache", "pipeline/commodities/QA.md", "pipeline/freight/QA_routes.md", "web/public/changes.atom"])

    def test_the_schedule_is_the_one_it_was_and_no_workflow_and_no_input_was_added(self):
        self.assertIn('cron: "17 22 15 * *"', self.wf)
        self.assertEqual(self.wf.count("cron:"), 1)
        self.assertEqual(sorted(os.listdir(os.path.join(ROOT, ".github", "workflows"))),
                         ["check-staleness.yml", "ci.yml", "deploy.yml", "update-annual.yml", "update-portwatch.yml", "update-prices.yml", "watch-releases.yml"])
        inputs = re.search(r"workflow_dispatch:\n\s+inputs:\n((?:\s{6,}.*\n)+)", self.wf).group(1)
        self.assertEqual(re.findall(r"^\s{6}([\w-]+):", inputs, re.M), ["accept-large-moves"])

    def test_the_workflow_parses(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("no YAML reader on this machine (none is a dependency of the pipeline); the text reader of these tests read the steps above")
        doc = yaml.safe_load(self.wf)
        steps = doc["jobs"]["update"]["steps"]
        ids = [s.get("id") for s in steps]
        self.assertEqual([i for i in ids if i in ("update", "monthly", "changes", "finish")], ["update", "monthly", "changes", "finish"])
        m = steps[ids.index("monthly")]
        self.assertEqual((m["continue-on-error"], m["timeout-minutes"], m["run"]), (True, 40, "exec python pipeline/trade/update_monthly_trade.py"))
        self.assertEqual(doc["jobs"]["update"]["timeout-minutes"], 285)
        finish = steps[ids.index("finish")]["with"]
        self.assertIn("customs-comext", finish["sources"].split())
        self.assertIn("customs-census", finish["sources"].split())
        self.assertIn("?build-customs-monthly", finish["steps"])

    def test_the_header_of_the_workflow_says_what_the_step_does(self):
        head = self.wf.split("name: Update annual sources")[0]
        self.assertIn("update_monthly_trade.py", head)
        self.assertIn("exits 0 whatever happens", head)

    def test_the_step_asks_through_the_shared_downloader_at_the_pace_of_its_reader(self):
        src = _text("pipeline", "trade", "update_monthly_trade.py")
        for bad in ("urllib.request", "urlopen(", "requests.get(", "requests.Session(", "fetch.get_", "fetch.download", "fetch.request"):
            self.assertNotIn(bad, src)
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        import fetch_comext as F
        self.assertGreaterEqual(F.MIN_INTERVAL, 3)
        self.assertEqual(F.ATTEMPTS, 2)
        reader = _text("pipeline", "trade", "fetch_comext.py")
        self.assertEqual(reader.count("min_interval=MIN_INTERVAL, attempts=ATTEMPTS"), 2, "the robots file and the answers: the two requests of the reader")
        self.assertNotIn("min_interval=1.5", reader)


class SeasonStepInTheJob(unittest.TestCase):
    """The prices job has a step that reads the weekly export grain inspections. Its shape is read from the workflow (as PortStepInTheJob and
    MonthlyCustomsStepInTheJob do); what the step does is tested in test_season_step.py with a stand-in for the host."""

    WF = ".github/workflows/update-prices.yml"

    @classmethod
    def setUpClass(cls):
        cls.wf = _text(".github", "workflows", "update-prices.yml")
        cls.steps, cls.job_limit = workflow_steps(cls.wf)
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "season"))
        import fetch_season
        cls.driver = fetch_season

    def step(self, step_id):
        return next(x for x in self.steps if x.get("id") == step_id)

    def test_the_step_runs_after_the_prices_and_before_the_digest_and_cannot_turn_the_job_red(self):
        ids = [x.get("id") or x.get("name") for x in self.steps]
        self.assertLess(ids.index("update"), ids.index("season"))
        self.assertLess(ids.index("season"), ids.index("changes"))
        self.assertLess(ids.index("changes"), ids.index("finish"))
        season = self.step("season")
        self.assertEqual(season["continue-on-error"], "true")
        self.assertRegex(season["timeout-minutes"], r"^\d+$", "the step has a limit of its own")
        self.assertEqual(season["run"], "python pipeline/season/fetch_season.py")
        self.assertTrue(os.path.exists(os.path.join(ROOT, "pipeline", "season", "fetch_season.py")))
        self.assertNotIn("--", season["run"], "the scheduled step takes no option")
        self.assertNotIn("if", season, "the step runs whatever the price step did")
        for x in self.steps:
            if x.get("run") and "timeout-minutes" in x:
                self.assertEqual(x.get("continue-on-error"), "true", x.get("name"))

    def test_the_limit_of_the_job_holds_the_limits_of_its_steps_and_fifteen_minutes_more(self):
        limits = [int(x["timeout-minutes"]) for x in self.steps if "timeout-minutes" in x]
        self.assertIn(int(self.step("season")["timeout-minutes"]), limits)
        self.assertGreaterEqual(self.job_limit, sum(limits) + 15, "a job limit that is hit is a red run and an e-mail")
        self.assertIn("plus 15 minutes", self.wf, "the comment above the limit says how it is made")
        # the steps that were there keep the limits they had
        self.assertEqual(self.step("update")["timeout-minutes"], "25")
        self.assertEqual(self.step("changes")["timeout-minutes"], "5")
        self.assertLess(int(self.step("season")["timeout-minutes"]), self.job_limit)

    def test_the_finish_step_records_validates_and_commits_the_source_and_the_files_of_the_step(self):
        sources = re.search(r'^\s+sources: "([^"]+)"', self.wf, re.M).group(1).split()
        for source, _reader in self.driver.READERS:
            self.assertIn(source, sources)
        for s in ("wb-pink", "eia-spot", "bls", "dallasfed", "nyfed", "ecb-fx", "build-changes"):
            self.assertIn(s, sources, "the sources the job had are still there")
        self.assertEqual(len(sources), len(set(sources)))
        steps_arg = re.search(r"steps: \|\n((?:\s+\$\{\{.*\n)+)", self.wf).group(1).split("\n")
        lines = [ln.strip() for ln in steps_arg if ln.strip()]
        self.assertIn("${{ steps.season.outcome }} " + " ".join(source for source, _r in self.driver.READERS), lines)
        # every step that writes data has its outcome line: a step that does not finish is recorded as failed
        outcomes = [re.search(r"steps\.(\w+)\.outcome", ln).group(1) for ln in lines]
        self.assertTrue({"update", "season", "changes"} <= set(outcomes))
        self.assertTrue(set(outcomes) <= {x["id"] for x in self.steps if x.get("id")}, "a line names a step of the job")
        self.assertEqual(len(outcomes), len(set(outcomes)))
        for ln in lines:
            for s in re.sub(r"^\$\{\{[^}]*\}\}\s*", "", ln).split():
                self.assertIn(s.lstrip("?"), sources, ln)
        # every file the step writes is under a path that the finish step commits, and a refusal discards
        import fgis
        import pace
        paths = re.search(r'^\s+paths: "([^"]+)"', self.wf, re.M).group(1).split()
        written = [os.path.relpath(os.path.join(fgis.CACHE_DIR, n), ROOT) for n in (fgis.WEEKLY_NAME, fgis.MONTHLY_NAME, fgis.META_NAME)]
        written += [os.path.relpath(os.path.join(pace.OUT_DIR, page + ".json"), ROOT) for page, _g, _m in pace.PAGES]
        written.append("data/_status/updates.json")
        for f in written:
            self.assertTrue(any(f == p or f.startswith(p.rstrip("/") + "/") for p in paths), f"{f} is under no path of the finish step")
        for p in paths:
            self.assertTrue(os.path.exists(os.path.join(ROOT, p)) or p == "web/public/changes.atom", p)

    def test_the_calendar_of_the_about_window_names_the_source_of_the_step_with_the_job(self):
        import changes
        for source, _reader in self.driver.READERS:
            self.assertIn(source, changes.JOBS["update-prices"])

    def test_the_freshness_table_and_its_family_list_name_the_source_of_the_step(self):
        fresh = _text("web", "src", "components", "AboutFresh.tsx")
        family = re.search(r"\{ name: 'Season and climate', keys: \[([^\]]*)\] \}", fresh)
        self.assertIsNotNone(family, "the family of the season sources is in the list of the About window")
        keys = re.findall(r"'([^']+)'", family.group(1))
        status = _text("web", "src", "lib", "status.ts")
        for source, _reader in self.driver.READERS:
            self.assertIn(source, keys)
            self.assertRegex(status, r"\{ key: '%s', sources: \['%s'\]" % (re.escape(source), re.escape(source)))
        self.assertEqual(len(keys), len(set(keys)))

    def test_the_schedule_is_the_one_it_was_and_no_workflow_and_no_input_was_added(self):
        self.assertEqual(re.findall(r'cron: "([^"]+)"', self.wf), ["43 21 * * 3", "43 9 * * 4"])
        self.assertEqual(self.wf.count("cron:"), 2)
        self.assertEqual(sorted(os.listdir(os.path.join(ROOT, ".github", "workflows"))),
                         ["check-staleness.yml", "ci.yml", "deploy.yml", "update-annual.yml", "update-portwatch.yml", "update-prices.yml", "watch-releases.yml"])
        inputs = re.search(r"workflow_dispatch:\n\s+inputs:\n((?:\s{6,}.*\n)+)", self.wf).group(1)
        self.assertEqual(re.findall(r"^\s{6}([\w-]+):", inputs, re.M), ["accept-large-moves"])

    def test_the_workflow_parses(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("no YAML reader on this machine (none is a dependency of the pipeline); the text reader of these tests read the steps above")
        doc = yaml.safe_load(self.wf)
        steps = doc["jobs"]["update"]["steps"]
        ids = [s.get("id") for s in steps]
        self.assertEqual([i for i in ids if i in ("update", "season", "changes", "finish")], ["update", "season", "changes", "finish"])
        m = steps[ids.index("season")]
        self.assertEqual((m["continue-on-error"], m["run"]), (True, "python pipeline/season/fetch_season.py"))
        self.assertIsInstance(m["timeout-minutes"], int)
        self.assertGreaterEqual(doc["jobs"]["update"]["timeout-minutes"], sum(s["timeout-minutes"] for s in steps if "timeout-minutes" in s) + 15)

    def test_the_header_of_the_workflow_says_what_the_step_does(self):
        head = self.wf.split("name: Update prices")[0]
        self.assertIn("fetch_season.py", head)
        self.assertIn("the listing page", head)

    def test_the_step_asks_through_the_shared_downloader_at_a_slow_pace(self):
        for name in ("fetch_season.py", "fgis.py"):
            src = _text("pipeline", "season", name)
            for bad in ("urllib.request", "urlopen(", "requests.get(", "requests.Session(", "import requests", "curl", "wget"):
                self.assertNotIn(bad, src, name)
        import fgis
        self.assertGreaterEqual(fgis.STEP_PAUSE, 3)
        self.assertGreaterEqual(self.driver.MIN_INTERVAL, 3)
        self.assertLessEqual(fgis.ATTEMPTS, 2)
        reader = _text("pipeline", "season", "fgis.py")
        weekly = reader[reader.index("# ------------------------------------------------------------------------------------------------------------------ the weekly step"):]
        for call in re.findall(r"fetch\.(?:get_text|download)\b[^\n]*|_logged\(log, fetch\.[a-z_]+,[^\n]*", weekly):
            self.assertNotIn("min_interval=PAUSE", call)


class MonthlyBuildInTheChain(unittest.TestCase):
    """update_annual.py rebuilds the monthly files after the lanes, so that a hand refresh of BACI leaves none behind (the files follow the base year
    of the lane files)."""

    @classmethod
    def setUpClass(cls):
        import update_annual as UA
        cls.UA = UA

    def process(self, changed, freight_ok=True, pending=()):
        UA = self.UA
        ran, failed, paths, cmds = [], [], {}, []
        saved = (UA.step, UA.pending, UA.take_back_baci, UA.status.record_failure, UA.run)

        def step(name, fn, snapshot):
            ran.append(name)
            paths[name] = [os.path.relpath(p, ROOT) for p in snapshot]
            if name == "build-customs-monthly":
                fn()
            return freight_ok if name == "build-freight" else True
        UA.step = step
        UA.pending = lambda name: name in pending
        UA.take_back_baci = lambda: None
        UA.status.record_failure = lambda source, error, previous=None: failed.append(source)
        UA.run = lambda cmd, timeout: cmds.append((os.path.relpath(cmd[1], ROOT), timeout))
        try:
            UA.process(changed)
        finally:
            UA.step, UA.pending, UA.take_back_baci, UA.status.record_failure, UA.run = saved
        return ran, failed, paths, cmds

    def test_it_follows_the_lanes_and_the_alerts_when_the_lanes_are_rebuilt(self):
        ran, failed, paths, cmds = self.process({"baci"})
        self.assertEqual(ran[:3], ["build-freight", "build-alerts", "build-customs-monthly"])
        self.assertEqual(failed, [])
        ran, _, _, _ = self.process(set(), pending=("build-freight",))
        self.assertEqual(ran[:3], ["build-freight", "build-alerts", "build-customs-monthly"])

    def test_it_runs_the_monthly_builder_on_the_files_it_owns_with_its_own_short_limit(self):
        _, _, paths, cmds = self.process({"baci"})
        self.assertEqual(paths["build-customs-monthly"], ["data/freight/lanes-monthly", "pipeline/cache/monthly_trade_checks.json"])
        self.assertEqual(cmds, [("pipeline/freight/build_lanes_monthly.py", self.UA.STEP_MIN["monthly-trade"] * 60)])
        self.assertLessEqual(sum(self.UA.STEP_MIN.values()), 205 - 20, "the limits of the commands stay inside the update step, with room for the downloads")

    def test_it_does_not_run_when_nothing_it_depends_on_changed(self):
        self.assertNotIn("build-customs-monthly", self.process({"usgs-mcs"})[0])
        self.assertNotIn("build-customs-monthly", self.process(set())[0])
        self.assertNotIn("build-customs-monthly", self.process({"usda-psd", "eia-intl"})[0])

    def test_it_runs_again_alone_when_its_last_run_failed(self):
        ran = self.process(set(), pending=("build-customs-monthly",))[0]
        self.assertIn("build-customs-monthly", ran)
        self.assertNotIn("build-freight", ran)

    def test_a_failed_lanes_step_after_a_new_cache_records_it_as_failed_and_does_not_run_it(self):
        ran, failed, _, _ = self.process({"baci"}, freight_ok=False)
        self.assertEqual(ran, ["build-freight"])
        self.assertIn("build-customs-monthly", failed)
        self.assertEqual(failed.index("build-alerts"), failed.index("build-customs-monthly") - 1, "recorded in the order of the chain, after the alerts")

    def test_the_docstring_names_the_element(self):
        self.assertIn("build_lanes_monthly.py", self.UA.__doc__)


class MonthlyCustomsAreRegistered(unittest.TestCase):
    """Where a source of the job is named: the alert thresholds, the staleness rule and its mirror in the About window, the family of the table,
    the calendar of the jobs."""

    def test_the_alert_thresholds(self):
        self.assertIn("customs-comext", status.MONTHLY_SOURCES)
        self.assertIn("build-customs-monthly", status.BUILD_STEPS)
        self.assertNotIn("build-customs-monthly", status.WEEKLY_BUILD_STEPS)
        self.assertEqual(status.ALERT_AFTER_SOURCE["customs-comext"], 2)
        self.assertEqual(status.ALERT_AFTER_SOURCE["build-customs-monthly"], 1)
        self.assertIn('"Data update failing: customs-comext" opens after two failed runs in a row (a run whose update was dropped as a whole '
                      "is not counted).", " ".join(_text("docs", "UPDATING.md").split()))

    def test_python_and_typescript_name_the_same_source_with_the_same_kind_and_the_same_lags(self):
        ts = _text("web", "src", "lib", "status.ts")
        row = re.search(r"\{ key: 'customs-comext', sources: \['eurostat-comext'\], kind: '([\w-]+)', maxAge: (\w+) \}", ts)
        self.assertTrue(row, "web/src/lib/status.ts tracks customs-comext")
        self.assertEqual((S.TRACKED["customs-comext"][0], "MONTHLY"), (row.group(1), row.group(2)))
        self.assertEqual(S.TRACKED["customs-comext"], ("month-lag4", S.MONTHLY))
        lags = dict(re.findall(r"'?([\w-]+)'?: (\d)", re.search(r"MONTH_LAG: Partial<Record<Kind, number>> = \{([^}]*)\}", ts).group(1)))
        self.assertEqual({k: int(v) for k, v in lags.items()}, S.MONTH_LAG)
        kinds = re.search(r"type Kind = ([^;]*);", ts).group(1)
        for k in S.MONTH_LAG:
            self.assertIn(f"'{k}'", kinds)

    def test_the_table_of_the_about_window_names_the_family_and_the_calendar_lists_the_source(self):
        self.assertIn("{ name: 'Latest months of trade, as declared', keys: ['customs-comext', 'customs-census'] },", _text("web", "src", "components", "AboutFresh.tsx"))
        import changes
        self.assertIn("eurostat-comext", changes.JOBS["update-annual"])
        self.assertEqual(changes.SOURCES_OF["customs-comext"], ["eurostat-comext"])
        registry = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "data", "sources.json")))}
        self.assertIn("eurostat-comext", registry)
        self.assertIn("eurostat-comext", [j for j in changes.jobs() if j["id"] == "update-annual"][0]["sources"])


class MonthlyCensusIsRegistered(unittest.TestCase):
    """The US Census Bureau's files are a source of the same step: a monthly source that alerts after two failed runs, judged by the third month, in
    Python and in the About window alike."""

    def test_the_alert_threshold_and_the_staleness_rule(self):
        self.assertIn("customs-census", status.MONTHLY_SOURCES)
        self.assertEqual(status.ALERT_AFTER_SOURCE["customs-census"], 2)
        self.assertEqual(S.TRACKED["customs-census"], ("month-lag3", S.MONTHLY))
        self.assertIn("alerts after two failed runs (one whose update was dropped as a whole is not counted)",
                      " ".join(_text("docs", "UPDATING.md").split()))

    def test_the_mirror_in_the_about_window_and_the_calendar(self):
        ts = _text("web", "src", "lib", "status.ts")
        row = re.search(r"\{ key: 'customs-census', sources: \['census-trade-monthly'\], kind: '([\w-]+)', maxAge: (\w+) \}", ts)
        self.assertTrue(row, "web/src/lib/status.ts tracks customs-census")
        self.assertEqual((S.TRACKED["customs-census"][0], "MONTHLY"), (row.group(1), row.group(2)))
        import changes
        self.assertIn("census-trade-monthly", changes.JOBS["update-annual"])
        self.assertEqual(changes.SOURCES_OF["customs-census"], ["census-trade-monthly"])
        registry = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "data", "sources.json")))}
        self.assertIn("census-trade-monthly", registry)
        self.assertIn("census-trade-monthly", [j for j in changes.jobs() if j["id"] == "update-annual"][0]["sources"])

    def test_the_cases_of_the_third_month_judge_the_census(self):
        cases = json.load(open(os.path.join(ROOT, "pipeline", "tests", "fixtures", "month_lag_cases.json"), encoding="utf-8"))["cases"]
        lag3 = [c for c in cases if c["kind"] == "month-lag3"]
        self.assertTrue(any(c["stale"] for c in lag3) and any(not c["stale"] for c in lag3))
        for c in lag3:
            now = datetime.strptime(c["judged"], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
            entry = {"last_success": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_to": c["latest"]}
            self.assertEqual(S.reason("customs-census", entry, now) is not None, c["stale"], c)


class MonthLagCases(unittest.TestCase):
    """The rule that dates a monthly source, run over the table of cases that the test of web/src/lib/status.ts reads as well."""

    CASES = json.load(open(os.path.join(ROOT, "pipeline", "tests", "fixtures", "month_lag_cases.json"), encoding="utf-8"))["cases"]

    @staticmethod
    def instant(case):
        """The instant of a case: its `at`, or noon UTC of its `judged` day."""
        if case.get("at"):
            return datetime.strptime(case["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return datetime.strptime(case["judged"], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)

    def judge(self, kind, latest, judged, at=None):
        now = self.instant({"judged": judged, "at": at})
        entry = {"last_success": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_to": latest, "consecutive_failures": 0}
        with mock.patch.dict(S.TRACKED, {"zz-test": (kind, S.MONTHLY)}):
            return S.reason("zz-test", entry, now)

    def test_every_case_of_the_table(self):
        self.assertGreaterEqual(len(self.CASES), 5)
        for c in self.CASES:
            why = self.judge(c["kind"], c["latest"], c["judged"], c.get("at"))
            self.assertEqual(why is not None, c["stale"], f"{c['kind']}: latest {c['latest']}, judged {c['judged']}: {why}")
            if c["stale"]:
                self.assertIn(f"the latest month is {c['latest']}", why)

    def test_the_cases_that_decide_the_lag_of_eurostat_are_in_the_table(self):
        has = lambda kind, latest, judged, stale: any(c["kind"] == kind and c["latest"] == latest and c["judged"] == judged and c["stale"] == stale for c in self.CASES)  # noqa: E731
        self.assertTrue(has("month-lag4", "2026-09", "2026-12-16", False))
        self.assertTrue(has("month-lag4", "2026-09", "2027-01-16", False))
        self.assertTrue(has("month-lag4", "2026-09", "2027-01-17", False))
        self.assertTrue(has("month-lag4", "2026-09", "2027-01-18", True))
        self.assertTrue(has("month-lag4", "2026-10", "2027-01-18", False))
        self.assertTrue(has("month-lag3", "2026-10", "2026-12-16", False))
        self.assertTrue(has("month-lag3", "2026-10", "2027-01-16", False))
        self.assertTrue(has("month-lag3", "2026-10", "2027-01-17", False))
        self.assertTrue(has("month-lag3", "2026-10", "2027-01-18", True))
        # the lag of four months, not three, keeps this one fresh for Eurostat
        self.assertTrue(has("month-lag3", "2026-09", "2026-12-18", True))
        self.assertTrue(has("month-lag4", "2026-09", "2026-12-18", False))

    def test_the_cases_that_decide_the_weekly_read_are_in_the_table(self):
        """The kind read every week is on time at the instant of the false alarm of 15 December 2026 and through 24 December, and late from the first instant
        of the 25th, also across a year end."""
        has = lambda latest, at, stale: any(c["kind"] == "month" and c["latest"] == latest and c.get("at") == at and c["stale"] == stale for c in self.CASES)  # noqa: E731
        self.assertTrue(has("2026-10", "2026-12-15T10:58:34Z", False))
        self.assertTrue(has("2026-10", "2026-12-24T23:59:59Z", False))
        self.assertTrue(has("2026-10", "2026-12-25T00:00:00Z", True))
        self.assertTrue(has("2026-11", "2027-01-24T23:59:59Z", False))
        self.assertTrue(has("2026-11", "2027-01-25T00:00:00Z", True))
        for c in self.CASES:
            if c.get("at"):
                self.assertEqual(c["at"][:10], c["judged"], c)

    def test_eurostat_is_judged_by_the_fourth_month_and_the_other_monthly_sources_by_the_second(self):
        self.assertEqual(S.TRACKED["customs-comext"][0], "month-lag4")
        self.assertEqual(S.TRACKED["wb-pink"][0], "month")
        for c in self.CASES:
            if c["kind"] == "month-lag4":
                now = self.instant(c)
                entry = {"last_success": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_to": c["latest"]}
                self.assertEqual(S.reason("customs-comext", entry, now) is not None, c["stale"], c)
            if c["kind"] == "month":
                now = self.instant(c)
                entry = {"last_success": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_to": c["latest"]}
                self.assertEqual(S.reason("wb-pink", entry, now) is not None, c["stale"], c)

    def test_the_check_and_the_weekly_issue_follow(self):
        c = next(x for x in self.CASES if x["kind"] == "month-lag4" and not x["stale"])
        now = datetime.strptime(c["judged"], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        doc = {"sources": {"customs-comext": {"last_success": (now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_to": c["latest"]}}}
        self.assertEqual(S.check(doc, now=now), {"stale": {}, "fresh": ["customs-comext"]})
        late = next(x for x in self.CASES if x["kind"] == "month-lag4" and x["stale"])
        now = datetime.strptime(late["judged"], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        doc["sources"]["customs-comext"].update(last_success=(now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), data_to=late["latest"])
        self.assertEqual(list(S.check(doc, now=now)["stale"]), ["customs-comext"])


if __name__ == "__main__":
    unittest.main()
