"""
Staleness check of the scheduled sources: a source can stop being updated without ever failing (a workflow that
GitHub disabled, a schedule that stopped, a publisher that keeps serving the same old file). This check reads
data/_status/updates.json and compares, for each source, the date of its last successful check and the date its data
reach with the cadence the atlas expects. It uses the same rules as the "Data freshness" table of the site
(web/src/lib/status.ts), so that an issue and the table never disagree on a source that has a row there (a source read by
hand has none, see below):

  last successful check   none yet, once the runs of its own that failed (those whose data were dropped left out) are as many as
                          its alert threshold (before that it is retrying), or older than 16 days for a weekly source, 64 days for a monthly one (two runs missed plus a
                          margin), 80 + 64 days for FAOSTAT and for WNA (checked every 80 days, and at the next run while their record carries a failure)
  daily data (EIA spot, PortWatch, the grain inspections)   the last day is more than 21 days old
  monthly data (Pink Sheet, the BLS, Dallas Fed and New York Fed freight indicators, the ECB's monthly rates)
                                     month M is late once month M+1 should have been published and read: the 15th of M+2 is the day by which
                                     it should have been published, and these sources are read once a week (the prices job, on Wednesday evening
                                     and Thursday morning UTC), so that a month posted just after a read reaches the site only with the next one:
                                     WEEKLY_READ_DAYS (7 days, the longest wait for the next weekly run) plus READ_MARGIN_DAYS (3 days, what a
                                     scheduled run may start late) are added. The source is late from 00:00 UTC of the 25th of M+2 (the first
                                     instant of the 25th), and on time before it
  monthly data read once a month a month late (kinds month-lag3 and month-lag4)
                                     late from 00:00 UTC of the 18th of M+3 (month-lag3), or of M+4 (month-lag4: Eurostat's Comext,
                                     which publishes a month about 46 days after it ends, so that the run of the 15th reads it from the
                                     15th of M+2 or of M+3). The job that reads them is scheduled for 22:17 UTC on the 15th, and the new
                                     month is on the site only after the job's commit and the publication that follows it, so the source is
                                     on time through the 15th, the 16th and the 17th (READ_MARGIN_DAYS, an Atlas assumption: three days from
                                     00:00 UTC of the 15th). The 18th at 00:00 UTC is 49 hours 43 minutes after the scheduled start of the job.
                                     The weekly check (check-staleness.yml, Mondays at 13:37 UTC) on a Monday that is the 15th, the 16th or the
                                     17th does not call the source late; on a Monday that is the 18th, 63 hours 20 minutes after the scheduled
                                     start, it does if the job has not committed by then, opens "Data stale: <source>", and closes it at the next
                                     weekly check that finds the source read. The kind `month`, read every week, is late from 00:00 UTC of
                                     the 25th of M+2, as above. One table of cases, in
                                     pipeline/tests/fixtures/month_lag_cases.json, is read by this module's test and by the test of
                                     web/src/lib/status.ts, so that the two never disagree.
  USGS MCS edition Y                 late after 31 March of Y+1 (the edition comes out at the end of January)
  CEPII BACI version VYYYYMM         late after 31 March of YYYY+1 with no newer version installed (one version a year,
                                     in January; the refresh is done by hand: docs/UPDATING.md)

A source read by hand has no scheduled job, no entry in the status file and no row in the table of the site: HAND_READ names the
tracked cache that holds the day it was read, and ``check_hand_read`` calls it stale when that day is more than the days it names
in the past, without any request (the two reserves lists of Wikipedia: once a year, docs/UPDATING.md).

    python pipeline/common/staleness.py            prints {"stale": {source: reason}, "fresh": [source, ...],
                                                   "by_hand": {source read by hand: the day it was read, or null}} as JSON

Run weekly by .github/workflows/check-staleness.yml, which opens one "Data stale: <source>" issue per stale source and
closes it when the source is fresh again. Exits 0.
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import status  # noqa: E402

ROOT = status.ROOT
WEEKLY = 16
MONTHLY = 64
DAY_LAG = 21
# the months after the latest one, up to the 15th, that a monthly series may wait before it is late (mirrored by MONTH_LAG in web/src/lib/status.ts)
MONTH_LAG = {"month": 2, "month-lag3": 3, "month-lag4": 4}
# the kinds of the sources that the job reads on the evening of the 15th (update-annual.yml, 22:17 UTC): on time through the 15th, the 16th and the 17th,
# late from the 18th, 00:00 UTC (mirrored by READ_ON_THE_15TH in web/src/lib/status.ts)
READ_ON_THE_15TH = ("month-lag3", "month-lag4")
# Atlas assumption: the days, from 00:00 UTC of the 15th, that the job has to read a source of those kinds and republish the site (the job may start hours
# late, and the new month is on the site after its commit and the publication that follows). In the week of 30 November 2026 GitHub started the five
# scheduled runs of this repository 14 hours 35 minutes to 24 hours 53 minutes late: a job that late ends close to 00:00 UTC of the 17th, where two days
# would have called a source late that was read in time. Three days make 00:00 UTC of the 18th the first moment of the lateness; mirrored by
# READ_MARGIN_DAYS in web/src/lib/status.ts
READ_MARGIN_DAYS = 3
# the kind `month` is read by the weekly prices job (Wednesday evening and Thursday morning UTC): a month that the publisher posts between the last weekly
# read and the 15th reaches the site only with the next one, up to this many days later (the longest wait for the next weekly run). Added, with
# READ_MARGIN_DAYS, to the 15th of M+2: late from 00:00 UTC of the 25th. Mirrored by WEEKLY_READ_DAYS in web/src/lib/status.ts
WEEKLY_READ_DAYS = 7
# source -> (kind of its data_to, days without a successful check before it is stale)
TRACKED = {
    "eia-spot": ("day", WEEKLY),
    "portwatch": ("day", WEEKLY),
    # the weekly port series (one file per port): nothing is said until the first load has recorded the source
    "portwatch-port-traffic": ("day", WEEKLY),
    "wb-pink": ("month", WEEKLY),
    # the three freight indicators of the weekly prices job (pipeline/prices/freight_indicators.py), monthly series
    "bls": ("month", WEEKLY),
    "dallasfed": ("month", WEEKLY),
    "nyfed": ("month", WEEKLY),
    # the ECB's monthly exchange rates, read by the same job: one request a month when the month comes on time (a run that finds the cache
    # complete records "up to date" without a request; a run that finds no complete new month, or fails, is followed by a request at the next run)
    "ecb-fx": ("month", WEEKLY),
    # the weekly export inspections of the grains (pipeline/season/fetch_season.py, a step of the weekly prices job): data_to is the latest Thursday of the
    # latest file, which the files give a few days after it; a reading that finds nothing new is a success whose data_to stays
    "usda-fgis": ("day", WEEKLY),
    "usda-psd": ("none", MONTHLY),
    "usgs-mcs": ("edition", MONTHLY),
    "eia-intl": ("none", MONTHLY),
    # a failed monthly check of the CEPII page already alerts ("Data update failing: baci"); what matters here is the
    # version in use
    "baci": ("version", None),
    "faostat": ("none", 80 + MONTHLY),
    "wna": ("none", 80 + MONTHLY),
    # the monthly customs statistics of Eurostat's Comext: read on the 15th, a month is published about 46 days after it ends
    "customs-comext": ("month-lag4", MONTHLY),
    # the monthly files of the US Census Bureau: a month is posted about 35 days after it ends
    "customs-census": ("month-lag3", MONTHLY),
}


# the sources read by hand: source -> (its tracked cache, the key of the day it was read, the days after which a reading is due again). They are
# not in TRACKED: the "Data freshness" table of the site has no row for them
HAND_READ = {"wikipedia-reserves": ("pipeline/cache/reserves_oil_gas.json", "read", 396)}


def _date(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _iso(s):
    try:
        return datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def reason(source, entry, now):
    """Why ``source`` is stale (a short sentence), or None when it is fresh."""
    kind, max_age = TRACKED[source]
    checked = _iso(entry.get("last_success")) if entry.get("last_success") else None
    if checked is None and max_age is not None:
        # a source whose first runs failed fewer times than its alert threshold is retrying, not stale (the issue "Data update failing" and
        # the table's "failing" take over at the threshold, which the runs whose data were dropped, ``discards``, do not count towards)
        limit = int(entry.get("alert_after") or status.ALERT_AFTER_SOURCE.get(source, status.ALERT_AFTER))
        fails = int(entry.get("consecutive_failures") or 0)
        if fails > 0 and fails - int(entry.get("discards") or 0) < limit:
            return None
        return "no successful check recorded"
    age = (now - checked).days if checked else 0
    if max_age is not None and age > max_age:
        return f"no successful check for {age} days (expected at most {max_age}); last success {entry['last_success']}"
    to = entry.get("data_to")
    if kind == "day" and to and (d := _date(to)) and (now - d).days > DAY_LAG:
        return f"the latest data are of {to}, more than {DAY_LAG} days old"
    if kind in MONTH_LAG and to and (m := re.fullmatch(r"(\d{4})-(\d{2})", str(to))):
        y, mo = int(m.group(1)), int(m.group(2)) + MONTH_LAG[kind]
        y, mo = y + (mo - 1) // 12, (mo - 1) % 12 + 1
        due = datetime(y, mo, 15, tzinfo=timezone.utc)
        # a source read on the 15th is late from the 18th; a source read every week from the 25th (the 15th, one more weekly read, the margin)
        limit = due + timedelta(days=READ_MARGIN_DAYS if kind in READ_ON_THE_15TH else WEEKLY_READ_DAYS + READ_MARGIN_DAYS)
        if now >= limit:
            if kind == "month":
                return (f"the latest month is {to}; the month after it should have been published by the 15th of {y}-{mo:02d} "
                        f"and read by the {limit.day}th")
            return f"the latest month is {to}; the month after it should have been read by the 15th of {y}-{mo:02d}"
    if kind == "edition" and to and re.fullmatch(r"\d{4}", str(to)) and now > datetime(int(to) + 1, 3, 31, tzinfo=timezone.utc):
        return f"the {to} edition is in use; the {int(to) + 1} edition was due at the end of January {int(to) + 1}"
    if kind == "version":
        v = str((entry.get("state") or {}).get("version") or "")
        if re.fullmatch(r"V\d{6}", v) and now > datetime(int(v[1:5]) + 1, 3, 31, tzinfo=timezone.utc):
            return (f"version {v} is in use; the version of January {int(v[1:5]) + 1} is not installed "
                    "(refresh by hand: docs/UPDATING.md)")
    return None


def check(doc=None, now=None):
    """{"stale": {source: reason}, "fresh": [sources]} for the tracked sources present in the status document."""
    doc = doc if doc is not None else status.load()
    now = now or datetime.now(timezone.utc)
    out = {"stale": {}, "fresh": []}
    for src in TRACKED:
        entry = (doc.get("sources") or {}).get(src)
        if not isinstance(entry, dict):
            continue
        why = reason(src, entry, now)
        if why:
            out["stale"][src] = why
        else:
            out["fresh"].append(src)
    return out


def read_day(root, path, key):
    """The day the cache ``path`` says it was read (``key``, YYYY-MM-DD), or None when the file, the key or the date cannot be read."""
    try:
        with open(os.path.join(root, *path.split("/")), encoding="utf-8") as fh:
            day = json.load(fh)[key]
        return _date(day) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def check_hand_read(root=ROOT, now=None):
    """The shape of ``check`` for the sources read by hand (HAND_READ): stale when the reading is older than its days, or has no date."""
    now = now or datetime.now(timezone.utc)
    out = {"stale": {}, "fresh": []}
    for src, (path, key, max_age) in HAND_READ.items():
        day = read_day(root, path, key)
        if day is None:
            out["stale"][src] = "no read date found"
        elif (now - day).days > max_age:
            out["stale"][src] = f"the pages were read on {day:%Y-%m-%d}, more than {max_age} days ago; read them again"
        else:
            out["fresh"].append(src)
    return out


if __name__ == "__main__":
    result = check()
    by_hand = check_hand_read()
    result["stale"].update(by_hand["stale"])
    result["fresh"].extend(by_hand["fresh"])
    days = {src: read_day(ROOT, path, key) for src, (path, key, _) in HAND_READ.items()}
    result["by_hand"] = {src: f"{day:%Y-%m-%d}" if day else None for src, day in days.items()}
    print(json.dumps(result, indent=1))
