"""The yearly reminder of the sources read by hand (pipeline/common/staleness.py, HAND_READ and check_hand_read): the two reserves lists of
Wikipedia, which no job reads and no row of the site's freshness table dates. The weekly check opens an issue once the day written in their
cache is more than 396 days old; it makes no request."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))

import staleness as S  # noqa: E402

KEY = "wikipedia-reserves"


def slurp(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def cache_day():
    """The day the tracked cache says it was read, from the file itself."""
    return datetime.strptime(json.loads(slurp("pipeline", "cache", "reserves_oil_gas.json"))["read"], "%Y-%m-%d").replace(tzinfo=timezone.utc)


class HandRead(unittest.TestCase):
    def test_fresh_for_396_days_after_the_reading_and_stale_from_the_397th(self):
        day = cache_day()
        for later in (timedelta(0), timedelta(days=396), timedelta(days=396, hours=23)):
            self.assertEqual(S.check_hand_read(ROOT, day + later), {"stale": {}, "fresh": [KEY]}, later)
        self.assertEqual(S.check_hand_read(ROOT, day + timedelta(days=397)),
                         {"stale": {KEY: f"the pages were read on {day:%Y-%m-%d}, more than 396 days ago; read them again"}, "fresh": []})

    def test_a_cache_with_no_readable_day_is_stale_and_raises_nothing(self):
        now = datetime(2027, 1, 4, tzinfo=timezone.utc)
        want = {"stale": {KEY: "no read date found"}, "fresh": []}
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(S.check_hand_read(root, now), want, "no file")
            os.makedirs(os.path.join(root, "pipeline", "cache"))
            path = os.path.join(root, "pipeline", "cache", "reserves_oil_gas.json")
            for text in ("{}", '{"read": null}', '{"read": 20261202}', '{"read": "2 December 2026"}', '{"read": "2026-13-02"}',
                         '{"read": "2026-12-02T00:00:00Z"}', "[]", '"2026-12-02"', "not json", ""):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
                self.assertEqual(S.check_hand_read(root, now), want, repr(text))
            with open(path, "wb") as fh:
                fh.write(b"\xff\xfe\x00")
            self.assertEqual(S.check_hand_read(root, now), want, "bytes that are no text")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('{"read": "2026-12-02"}')
            self.assertEqual(S.check_hand_read(root, now), {"stale": {}, "fresh": [KEY]}, "a day that reads")

    def test_the_hand_read_sources_stay_out_of_the_tracked_ones(self):
        self.assertEqual(S.HAND_READ, {KEY: ("pipeline/cache/reserves_oil_gas.json", "read", 396)})
        self.assertEqual(set(S.HAND_READ) & set(S.TRACKED), set())
        self.assertEqual(S.check({"sources": {}}), {"stale": {}, "fresh": []})
        # a row of the freshness table is a status entry that a job writes: nothing writes one for these
        self.assertNotIn(KEY, slurp("web", "src", "lib", "status.ts"))

    def test_the_script_prints_the_hand_read_sources_with_the_day_of_their_cache(self):
        run = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "common", "staleness.py")], capture_output=True, text=True, check=True)
        out = json.loads(run.stdout)
        day = cache_day()
        self.assertEqual(out["by_hand"], {KEY: f"{day:%Y-%m-%d}"})
        self.assertIn(KEY, list(out["stale"]) + out["fresh"])

    def test_the_weekly_workflow_checks_out_the_one_cache_and_words_the_issue_for_a_source_read_by_hand(self):
        wf = slurp(".github", "workflows", "check-staleness.yml")
        block = re.search(r"sparse-checkout-cone-mode: false\n\s+sparse-checkout: \|\n((?:\s{12}\S.*\n)+)", wf)
        self.assertIsNotNone(block, "non-cone checkout: cone mode takes directories, and pipeline/cache is large")
        self.assertEqual([line.strip() for line in block.group(1).splitlines()],
                         ["/data/_status/", "/pipeline/common/", "/pipeline/cache/reserves_oil_gas.json"])
        self.assertIn(S.HAND_READ[KEY][0], wf)
        self.assertEqual(wf.count("cron:"), 1)
        self.assertIn("res.by_hand", wf)
        advice = re.search(r"const byHandAdvice = \(read\) => \[\n(.*?)\n\s+\];", wf, re.S)
        self.assertIsNotNone(advice)
        self.assertIn("docs/UPDATING.md", advice.group(1))
        self.assertIn("The site keeps the tables read at that time.", advice.group(1))
        self.assertIn("no reading date is recorded", advice.group(1))
        self.assertNotIn("Data freshness", advice.group(1))
        self.assertNotIn("update workflow", advice.group(1))
        # the other sources keep their two sentences, once each
        self.assertEqual(wf.count("shows the source as late in its \"Data freshness\" table."), 1)
        self.assertEqual(wf.count("Check that the update workflow of this source is enabled and ran"), 1)
        self.assertIn("source in byHand ? byHandAdvice(byHand[source]) :", wf)

    def test_the_guide_says_to_read_the_pages_again_when_no_newer_edition_is_listed(self):
        text = " ".join(slurp("docs", "UPDATING.md").split())
        section = text[text.index("### Proved reserves of oil and gas"):text.index("### World Port Index")]
        self.assertIn('opens one issue, "Data stale: wikipedia-reserves", once the day in `read` is more than 396 days old, and makes no request.', section)
        self.assertIn("If no newer edition is listed then, save and read the pages again with the new `--read` date", section)


if __name__ == "__main__":
    unittest.main()
