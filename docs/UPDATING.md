# Updating the data

How the scheduled updates work, what they do when something goes wrong, what GitHub e-mails, and the steps done by
hand. The owner's rule: scheduled updates must be robust and must never send failure e-mails; a real problem opens
one GitHub issue.

## The workflows

| Workflow | When (UTC) | What |
|---|---|---|
| `update-prices.yml` | Wednesdays 21:43, Thursdays 09:43 | World Bank Pink Sheet, EIA daily spot prices (twelve series, read through the EIA's programmatic interface), freight indicators -> `data/prices`; euro reference rates (ECB, monthly) -> `data/price-tools` (see "Exchange rates"); then, a step of its own, the weekly export grain inspections (the listing page of the Federal Grain Inspection Service, a year's file only when its "last updated" text changed) -> `pipeline/cache/fgis_*` and `data/commodities/pace` (see "US export inspections" below); it reads no IMF series, no USGS series and no EIA coal series: those are read by hand (see "Adding a price series without rebuilding the others") |
| `update-portwatch.yml` | Wednesdays 19:17 | IMF PortWatch chokepoint transits -> `data/freight/portwatch`; then the weekly port traffic -> `data/freight/port-traffic` (a second step of the same job, see "Port traffic" below); then the alert banners and the freight market digest (`data/freight/market-now.json`, no network, see "Freight market digest" below) |
| `update-annual.yml` | the 15th, 22:17 | USDA PSD, USGS MCS, EIA INTL (not read since 22 December 2026, when the EIA's site began to refuse the update jobs; the pages keep the last file read), FAOSTAT and WNA (two sources, each with its own record: every 80 days, and at the next run while that record carries a failure), a check of the CEPII BACI version; each source in its turn, with the rebuilds that depend on it and the two data checks (see "The monthly job takes its sources one at a time" below); then, a step of its own, Eurostat's monthly customs statistics and the US Census Bureau's monthly files -> `data/freight/lanes-monthly` (see "Latest months of trade" below) |
| `check-staleness.yml` | Mondays 13:37 | compares each source with its cadence; opens "Data stale: <source>" |
| `watch-releases.yml` | the 3rd, 14:41 | compares the yearly pages read by hand with the release recorded; opens "New release available: <id>" (the two EIA pages among them are not asked since 22 December 2026: they are looked at by hand, see "Pages read by hand") |
| `ci.yml` | every pull request, by hand, and before each publication (called by `deploy.yml`); not on a push to a working branch | type check, node tests, data validators, Python unit suite, build and size budget |
| `deploy.yml` | every push to `main`, and after a data update | the checks of `ci.yml`, then the build and the publication on GitHub Pages; opens "Site not republished: a check failed" when a data update could not be published |

Every workflow can also be started by hand: Actions tab, select the workflow, "Run workflow".

## One writer at a time

The three update workflows share one concurrency group, `data-update`: a run waits for the one in progress. GitHub
keeps one waiting run per group; a newer one replaces it (the replaced run shows as cancelled, and the next scheduled
run does its work).

The publication has its own group, `pages` (`deploy.yml`): one deployment at a time, and a deployment in progress is never
cancelled. A push to `main` that arrives while a data update is being published, or a data update that ends while a push is
being published, waits for the deployment in progress; its own checks then run, and it publishes the commit that they ran
on, which holds the other's. The build never takes a commit that the checks did not run on: `ci.yml` notes the commit that
it checked out (its output `commit`) and the build job of `deploy.yml` checks out that commit, not the tip that `main` has
reached since. So a build or a deployment job that is run again alone ("Re-run failed jobs") publishes the commit that the
checks of that run noted, also where `main` has moved on since: start "Deploy site" by hand instead (Actions tab, "Run
workflow"), which checks and publishes the tip. GitHub keeps one waiting deployment too: a third one takes its place, and
the replaced one shows as cancelled.

Each job commits only the paths it writes (`paths` in the workflow; a hand edit elsewhere in `data/` is never part of
it). When its push is refused because another commit arrived first, `.github/actions/finish-data-update/push.sh`
rebases it on the new tip without taking either side blindly:

- the status files `data/_status/updates.json` and `log.jsonl` are merged entry by entry and line by line by
  `pipeline/common/status.py merge-driver` (declared in `.gitattributes`): per source, the entry with the later
  attempt; every log line once, in time order. No status entry is lost;
- the digest built from them (`data/_status/changes.json`, `web/public/changes.atom`) is taken from the new tip and
  rebuilt on top of it with `pipeline/common/changes.py`;
- the list of the sources (`DATA_SOURCES.md`, made from the registry `data/sources.json`, one line for each source) is taken from
  the new tip and written again from the merged registry with `pipeline/common/sources_table.py`;
- any other conflict (for example the owner edited the same data file during a long run) stops the rebase: nothing is
  forced. The run's data is dropped and, on top of the newer commit, a failure "update not pushed: conflict with a
  newer commit in <file>" is recorded for each source of the job and pushed alone (the status files merge as above).
  The next run does the update again, and the issue "Data update not pushed" opens (at once, because the job's
  `build-changes` step alerts at its first failure). The same happens when the push is refused five times.

**When a source is renamed in the registry** (`data/sources.json`, the field `name`): the digest and its feed store the names of
the sources that published, as text. Add the former name to `FORMER_NAMES` in `pipeline/common/changes.py` (former name, then the
id), run `.venv/bin/python -I pipeline/common/changes.py`, restore `data/_status/updates.json` and `log.jsonl`
(`git checkout -- data/_status/updates.json data/_status/log.jsonl`) and commit `data/_status/changes.json` and
`web/public/changes.atom` with the renaming. `pipeline/tests/test_changes.py` fails while a stored line starts with a name that
the registry no longer holds.

A source that the digest reads for the first time is not listed as having published: its first reading sets the print that later
readings are compared with, and it is listed from its next change on. The print of a source that a reading does not find in the
status file (the source left it, its entry holds no success, or the file could not be read) is kept, so that its next change is
still listed.

The prints are in `seen.sources` of `data/_status/changes.json`, and each has five parts (the data end, the file hash, the version, the item,
the address). Do not add a part to them: every source would be listed as new at the next run. The FAO's print alone is longer. Its entry
`faostat` records neither a data end nor a hash, only the day of each of its two files (`state.fao_updated`), so the print ends with the latest
day known of each: `None||None|None|None|faostat=2025-12-31|faostat-rfb=2026-10-05`. A file whose day is later is listed, by its own name when
the other has not moved. An answer with no readable day, or with an earlier one, lists nothing and leaves the day as it was. A print stored
before the days were part of it is read with those of the files the atlas held (`pipeline/cache/source_editions.json`). The job recorded the days
for the first time on 30 December 2026: they were those of the files held, so that reading is not listed.

## When something fails

Every risky step is `continue-on-error`, so a data job always ends green. A failure is recorded in
`data/_status/updates.json` (per source: last attempt, last success, consecutive failures, last error, and a `state` with what is specific to the source, such as the `version` of BACI in use and its `available` version) and turns into
an issue with the label `data-update` when it repeats. The last error is the raw message of the run, for the person who reads the issue: it names scripts
and files on purpose, the site never copies it, and the test that no published text names a repository path or a code name does not read it:

| What | Recorded as | Issue |
|---|---|---|
| a source fails (download refused, file malformed, a column, commodity or series missing; in the monthly job also: no time left to rebuild and judge it) | a failure of that source; the previous files are kept | "Data update failing: <source>" after 3 runs in a row for a weekly source, 2 for a monthly one |
| the monthly job: the data checks refuse the new files of one source (see "The monthly job takes its sources one at a time" below) | a failure of that source alone, with the first finding of the checks, counted apart in `discards`; its previous files and everything the builders wrote for it are put back, and the next run reads it again. The other sources of the run keep their update | "Data update discarded by the data checks" at once, with the source and the output of the checks |
| the monthly job: a builder fails on the new files of one source (`build-coverage` and `build-monthly` apart: they keep a failure of their own) | a failure of that source, with the name of the builder ("build-commodities failed on the new files: ..."); its previous files and everything the builders wrote for it are put back, and the builder keeps the record it had | "Data update failing: <source>" at once; after 2 runs in a row where that builder was failing already before the source was read |
| the monthly customs step: a code is refused by one of its checks, the host refuses or stops, or the time is up | a failure of `customs-comext` that names the first code and its check and says how many of the planned codes were read; the codes that passed are written, the others keep their rows, and `data_to` and `records` move with the codes that passed | "Data update failing: customs-comext" after 2 runs in a row |
| the monthly Census step: the host refuses the robots file, the listing page, a head or a file, a file fails a check of the reader (a layout, a unit, a mark, a month), a file still gets a 404 at the end of its pass (see "A file that gets a 404" below), three requests in a row fail in another way, or the time is up | a failure of `customs-census` whose message gives why the run stopped and the first files refused, each with its month, its status and its reason, and how many files were asked for twice; the files already read are written, the others keep their rows, and a file the Bureau posted again and that was not read yet is listed as `stale` in the meta of the cache and read at the next run; `data_to` and `records` are those of the cache that is in the tree | "Data update failing: customs-census" after 2 runs in a row |
| the weekly season step: the host refuses or stops (the listing page or a year's file), the listing names no year file, a file is not what was read (a column missing, a web page in place of the file, tonnes that disagree with pounds, fewer than half of the weekly rows the cache holds for the year, a latest Thursday older than the cache's, a certificate dated in another year), or the caches are empty | a failure of `usda-fgis` whose message says which; the three caches and the four pace files stay exactly as they were (a year's file that is not published yet, an answer 404, is not a failure: nothing new) | "Data update failing: usda-fgis" after 3 runs in a row |
| the monthly files fail their own validation or the guard, or the builder fails | the previous files are put back, and so is the reading they were built from (the two caches); `customs-comext` and `customs-census` are recorded as sources that answered, with the mark `set_aside` in their state (a reading that had got only a part stays one failure, with the records and the latest month of the cache in the tree); a failure of `build-customs-monthly` | "Data update failing: build-customs-monthly" at once |
| a build step fails (`build-freight`, `build-commodities`, `build-coverage`, ...) | a failure of the step; its previous outputs are restored (for `build-coverage`: the previous `data/coverage.json`; the other steps still run). `build-freight` also stops, with a message that names the passage and the year, when a passage that carries estimates and a PortWatch counter of its own has no full year for the year of the estimates (a revised PortWatch table with fewer than 365 days of that year): the previous files are kept, and a CEPII BACI refresh made in the same run is taken back (its previous caches put back, the steps after `build-freight` recorded as not run) and waits until PortWatch's table is whole. The step also stops, with a message that names the passage, the share and the quarter (`chokepoint <id>, share <i>: Table <n> of the cache has no quarter '<quarter>'`), when the cache of the EIA's table (`pipeline/cache/eia_steo_security.json`) no longer holds a quarter that a row of `pipeline/freight/chokepoints.json` names: the previous files are kept, and the row is changed or removed by hand (see "Pages read by hand") | at the first failure (`build-market-now`: after 3 runs in a row, see "Freight market digest") |
| a step times out, crashes (an import error after a failed `pip install`) or is cancelled | the finish action records a failure for each source the step had begun and not recorded (`status.py interrupted`); when it had begun none, for each source it always runs | as above |
| the data checks refuse the result of a job, in its finish action (`web/scripts/validate-data.mjs`, or `guard-data.mjs`: see "The before-and-after guard" below; the guard's coverage rule is one of them: a page that lost a block of `coverage_floor.json`, see "The coverage matrix") | the whole update is discarded, path by path; a failure of every source of the job, so that its builds run again, counted apart in `discards` (`status.py discard`): it does not count towards "Data update failing". The discard also puts the status file back, so a failure that a source had of its own in that run is not counted. If the checks still fail after the discard, nothing is committed, not even the failure | one "Data update discarded by the data checks" (at once when nothing could be committed). It keeps the output of the run that refused: the last lines of each check that failed, while the run log prints the whole output of both checks; a later run whose checks pass does not rewrite it, and a run whose checks still failed after the discard, which commits nothing, never closes it. It is closed once no source is still dropped (no count in `discards`, and no last error that starts "update discarded"), that is once each such source has succeeded again: the good run of another job does not close it, unless the drop was never recorded (a run that could commit or push nothing): such a drop does not hold it open, and the next good run of any job closes it when no other drop is recorded, so read the refused run's log. While no reader of the EIA's international series exists, `eia-intl` cannot succeed (the monthly job records it as not read at each run): after a monthly run that was dropped as a whole and recorded (refused by the data checks, or not pushed), `eia-intl` stays counted in `discards`, so this issue, once open (the sources dropped by a refusal open it, those of a run that was not pushed do not), stays open until a reader exists or it is closed by hand, and while it is open a later refusal opens no new one (its text is rewritten). Closed by hand after a recorded refusal of the monthly job opened it, before that job has run again, it is opened again by the next run of another job |
| the update cannot be pushed (a conflict with a newer commit, or a refused push) | the update is dropped; a failure of every source of the job, pushed alone, counted apart in `discards` as for a refusal | one "Data update not pushed" (at once when not even the failure could be pushed) |
| the site is not republished after a data update (a check of `ci.yml`, the build or the Pages deployment failed) | nothing: the data is on `main`, the site still shows the previous data | one "Site not republished: a check failed", with the run and the failed steps; closed by the next run that publishes |
| a watcher cannot run (`check-staleness.yml`, `watch-releases.yml`: Python, its dependency or its script failing) | nothing | one "Watcher failing: <workflow name>", closed when it runs again |
| a source stops being updated without failing (a disabled workflow, the same old file served again) | nothing | "Data stale: <source>" from the weekly staleness check, with the same rules as the site's "Data freshness" table |
| a newer release than the one in use (BACI, or a yearly page read by hand) | `state.available` of the source | "New release available: <id>", with the steps |

Each issue is updated at every run and closed automatically when the source recovers. Issues must be enabled for the
repository, and the owner must watch it to be notified.

### The monthly job takes its sources one at a time

A refusal by the data checks costs the source at fault and no other. `pipeline/annual/update_annual.py` gives each source
of `update-annual.yml` a turn:

1. the files of the source in `raw/`, every path that the builders write and the two status files are copied aside;
2. the source is read. When it has published nothing new, the turn ends there: nothing is rebuilt and nothing is checked;
3. when its files changed, the builders that depend on it run, then the two data checks on the whole tree
   (`validate-data.mjs`, then `guard-data.mjs` against the last commit);
4. when both checks pass, the turn is kept and the next source starts from it. When one of them refuses, or when a
   builder fails, everything is put back byte for byte, the previous download with it, and the failure is recorded for
   that source alone. The next run reads the source again.

What follows from it:

- **Builds left by an earlier run** (a step that failed, an update that was dropped) come first, in a turn of their own
  on the files already accepted, so that what they change is not laid to a source. A refusal there is recorded for those
  builds. It is the only turn of the scheduled job that rebuilds the lanes (about 16 minutes on GitHub's machine; the
  other builders take about 2 together).
- **What the checks cannot tell apart.** They compare the tree with the last commit. A loss that adds up over two sources
  is laid to the second one. A fault of the last commit, or of a change to a builder, is laid to each source that
  changed: when every source of a run is refused with the same finding, look there first.
- **Time.** A source is read, then rebuilt and checked, only when the time limits of that work fit in what is left of the
  step (205 minutes, 10 of them kept for the records). A source left out for that keeps its previous version, its failure
  says "not judged, for lack of time", and the next run takes it.
- **The refused download** is gone from `raw/` before the next source is read, so the artifact `raw-annual` never holds it.
  A download that was kept can still be dropped with the whole update, when the final check refuses or the push fails: the
  step "Put back the downloads of an update that was dropped" brings the previous one back before the upload. It does the
  same for a source whose turn did not end, because the program was killed or a full disk stopped the put-back.
- **The final check stays**, as for the other jobs: the finish action runs the two checks once more on what the whole job
  leaves, and drops all of it when one refuses.
- **All together, as one update** that the final check alone judges, the sources are taken when `raw/` lacks a file that the
  builders read (no artifact was restored: there is nothing to go back to), with `--no-process`, and in a refresh of BACI by
  hand.

### The before-and-after guard

`web/scripts/guard-data.mjs` compares each data file a job changed with its version in the last commit and refuses:

- a table (any list of 10 or more entries) that lost more than a tenth of its rows, a file of 1 kB or more that shrank
  to less than half, a folder of 10 or more files that lost more than a tenth of them. The country profiles
  (`data/countries/profiles/`) are judged in two steps: per file only the lists of rows themselves (`$.exports`,
  `$.imports`, `$.production`, `$.balance` ...), as above; what the rows hold (the yearly histories `$.exports[].hv`,
  `$.balance[].customers.rows` ...) is judged once over the folder, the sum of its entries over all the profiles of the
  last commit against the sum over all the profiles of the working tree (a file that did not change counts on both
  sides), with the same tenth: "countries/profiles/: $.exports[].hv lost N of its M rows over the folder's files, more
  than a tenth". Why: a source that revises one row to zero (a country's exports of one product in the latest year)
  takes that row out of its profile, and its whole history with it, which in a profile of a few rows is more than a
  tenth of the histories of the file; the row that leaves is judged by the list of rows, and histories cut short or
  dropped across the board are still refused. Every other family of files keeps the rule per file and per place;
- a price series whose shape broke: its frequency changed, its days are not one per value in increasing order, or a
  value of the last commit is gone (a hole, or a series that now ends earlier; a 0 of a price series is not a value: the World Bank's sheet writes 0 where it has no
  quotation and the builder reads it as a missing value, so a 0 that becomes a hole is not refused, unless the series is a deviation or the 0 stands after the last value of the series that is not 0: the end of a series is never given up by this rule. The rule rests on the fact that no price series of the atlas holds a true zero: a series that can be 0 without being a deviation, such as a share or a spread, has to be added to the exception when it is added to the atlas). This is the only test of the two
  series whose unit is a deviation (`igrea-m`, % deviation from trend; `gscpi-m`, standard deviations from average:
  the unit is read in `data/prices/index.json`): they cross zero, so a move is not proportional to their level, and
  their past months can be revised;
- a weekly port traffic file (`data/freight/port-traffic/<port id>.json`) that does not only grow: fewer weeks than in the
  last commit, a first week that moved, a last day of data that went back, a week older than the 52 weeks before the last
  stored week that is not the same (the weekly job reads again the last six weeks of every port and, in turn, 52 weeks of
  a quarter of the ports, and no older week), or a port file that is gone. The lists of `index.json` of that folder (the
  ports not read yet, the ports with no rows) shrink as the ports are read and are left out of the rows rule. A reading in
  full by hand (`--full`) that changes old weeks, or the first load, is a real move: accept it as below;
- a pace file of the grain pages (`data/commodities/pace/<page>.json`; the folders of this kind are the table `GROWING` of the guard, one line each) that does not only grow: a marketing year whose array of
  weeks (`w`) is shorter than in the last commit, a `through` that went back, a marketing year that is gone, or a file that is gone. A source's revision changes values and never the number of weeks, so a
  legitimate revision is not refused; no rule is made on the total of a year, because a revision could then discard the whole weekly update;
- a monthly customs file (`data/freight/lanes-monthly/<group>.json`), for its lane series only: a series that is a lane of the working
  tree's `data/freight/lanes/<group>.json` (in the right direction: the reporter is the destination of an import) and was in the last commit
  must still be there with at least as many leading months, the first month (`from`) must not move, and the file's last month (`to`) must
  not go back. A series of the bloc (the origins of the moment, which come and go), a series whose lane left the lane file, a revised
  value, a new month and a new `base` (the base year follows the lane files) are not refused. The totals of foreign and domestic exports of
  the base year (`foreign` on the reporter of the United States' exports) may change when the Bureau's file of December is read again, and may
  not vanish while the base year and the base-year sums (`b`) of the series that both versions hold are unchanged;
- for every other price series (a price or a positive index), a value of the previous last date revised by more than
  half, and, for a daily or monthly series, a new value that moves in one step further than the series itself has
  ever moved in one step: the range is ×0.5 to ×1.5 for a quiet series, widened to the largest one-step move of its
  history raised to the third power, and never wider than ×0.2 to ×5, so a value ten times too large or too small is
  always refused. Only steps between strictly positive values are tested (WTI's negative day of April 2020 is left out, not the whole series; a month without a value is skipped, and the step is measured between the values on each side of it). Annual series are tested on
  revisions only: a yearly price can halve.

Replayed over the whole published history of the 138 series (every month, every week of the 8 daily series, every
year of the annual ones: 69,629 updates), the guard refuses 5 updates, each the first move of its size in the
series' history: four in the 1973-74 oil and fertiliser shocks (energy index, phosphate rock, TTF, Thai rice) and
Viet rice in June 2008, after a seven-month gap. The guard of the previous release refused 479 of the same updates:
363 of the 1,050 months of the two deviation series, 97 months of price series and 19 weeks of daily prices (14 of
them Henry Hub, among them the week of 23 January 2026, when the spot price rose from 3.06 to 30.72 USD/MMBtu). The
same real updates with their new values multiplied by 10, or by 0.1, are refused in all but 7 to 13 of 65,681 cases;
each of those adds the error to a real move the other way (×10 on a real fall to less than half, ×0.1 on a real rise
to more than double).

In the annual job the update step runs it after each source whose files changed (see "The monthly job takes its sources one at a time"), and
the monthly customs step runs it on its own folder (`data/freight/lanes-monthly`), before the finish action does and with the same setting of
"accept large moves". When the guard refuses, the first puts the source back and the second sets its reading aside: the finish action then
finds nothing of what was refused.

**A real move that the guard refused.** A price can move further than it ever has (a first shock of its kind), and a
rebuild can drop rows on purpose. After checking the change by hand, run the workflow by hand with "accept large
moves" ticked: the guard then reports the changes without refusing them. In the annual job the box holds for the whole run: for each source as
it is judged, for the monthly customs step and for the finish action.

The guard stops a monthly build in which the `foreign` of a reporter (the totals of the Bureau's exports of goods of foreign origin and of domestic exports of the base
year, on the United States' exports) is gone while the base year and the base-year sums are unchanged. It can be right to lose it: the Bureau's file of December read
again can hold exports of foreign goods under the share that the builder asks for (`FOREIGN_SHARE`, in `pipeline/freight/build_lanes_monthly.py`), and the field is then
not written. A person who has checked the file accepts the move by starting the job by hand with "accept large moves".

The guard also reads one hand-typed file, for the coverage matrix: when `data/coverage.json` changed, a page that lost a
block that `pipeline/commodities/coverage_floor.json` lists is refused, by name ("page lithium lost the block price").
This rule is the guard's and not the validator's, so that the same "accept large moves" overrides it: a real loss (a
publisher dropped a table for good) is accepted by running the workflow by hand with that box ticked. A loss that the last
commit already holds is not refused again. See "The coverage matrix" below for what to do after accepting one.

## What GitHub e-mails

GitHub e-mails about a failed workflow run (with the default notification settings) to the person who triggered it;
for a scheduled run, to the person who last changed its schedule.

- **Data updates, staleness check, release watcher:** no e-mail in the normal course. Every step that can fail is
  allowed to; the run ends green, and the problem becomes an issue (GitHub e-mails new issues to the people who watch
  the repository). A data update that calls the deploy passes `soft: true`: a failed check, a failed build or a failed
  Pages deployment skips the publication without failing the run, and opens "Site not republished: a check failed".
  A watcher whose own script fails opens "Watcher failing: <workflow name>".
- **A test must not hold a value that a scheduled update moves.** The USDA revises its file every month, and the checks that follow a scheduled data
  update include the whole unit suite: a test that types a figure, a rank, a share or a count read from the pages that the update rebuilds (the tables
  and series of the USDA, the country profiles, the index and the coverage file) fails on the next revision, the data stay on `main` and the site is not
  republished. A test of such a page compares it with another file (the table with the series of the same page, the summary with the table) or states
  a rule that the data obey whatever the month; a sentence of a document that records a day is held to a record of that day kept beside the tests
  (`pipeline/tests/fixtures/`), not to the tables of today. The tests of a source that only a yearly edition moves (the USGS summaries, CEPII BACI,
  the lists read by hand) keep their figures, and the maintainer who brings the edition rewrites them.
- **Still possible:** a failure of GitHub itself before the steps (a runner that does not start, the checkout or the
  Python and Node set-up of a data job failing; the watchers' Python set-up is allowed to fail), or a job that runs past its own
  time limit (the steps have shorter limits so that this should not happen). These runs are red and GitHub e-mails as
  usual.
- **A push to `main`:** the deploy runs the checks; a failed check, build or Pages deployment makes the run red and
  GitHub e-mails the person who pushed. This is GitHub's default for a failed deploy; nothing more is sent (no issue:
  the red run is the signal). A later run that publishes closes an open "Site not republished" issue.
- **Pull requests:** a failed check e-mails the person who pushed, as for any failed workflow. A push to another
  branch runs nothing.
- **Cancelled runs** (a waiting run replaced by a newer one, in the `data-update` group or in the publication's group
  `pages`) are not failures.

## Reports from visitors

The "Report an error" button in the header of every page, and the link of the same name in the About window (twice),
open GitHub's new-issue form of this repository (`.github/ISSUE_TEMPLATE/report-an-error.yml`), filled in by the
browser with the address of the page, what is selected on it, the page's heading and the release. The site sends
nothing to GitHub before the click. A GitHub account is needed to submit: the form is GitHub's.

- **Where they arrive.** As ordinary issues, titled "Error: <page>", which GitHub e-mails to the people who watch
  the repository. A report is not a failed job and no job reads it: the jobs find their own issues by the label
  `data-update` and an exact title, and a report carries neither.
- **No label.** The form has no `labels:` key and the address never carries `labels=` (GitHub answers 404 to a visitor
  who may not label), because the repository has no label for reports and none is created for them. The label
  `data-update` is the jobs' and is never used for a report. `pipeline/tests/test_governance.py` fails if the form
  names a label.
- **No promise.** Nobody promises a delay of answer, and nothing answers, labels or closes a report by itself: the
  owner reads the reports and closes the issues.

## The coverage matrix

`data/coverage.json` says which of twelve blocks (production, reserves, consumption, trade, lanes, routes, price, assets,
companies, and for the families that have them monthly series, the crop balance and the weekly export inspections, the
block `pace`) each commodity page has. The annual
job rebuilds it with the step `build-coverage` (`pipeline/commodities/build_coverage.py`), after the pages and before the
country profiles, whenever a step before it ran or its own last run failed. It reads only tracked files, so it needs no
download. Two hand-typed tables sit beside it: `coverage_reasons.json` (why a block a page lacks is not applicable to
it, or not available for free) and `coverage_floor.json` (the blocks each page has had). **A typed reason never stops
an update and a failed step keeps the previous file; one rule refuses an update, the guard's: a page that loses a block it
had (third bullet)**:

- **A reason that the data now contradict** (a table appeared for a block typed as not applicable): the data win. The
  cell is written as present and the run shows a warning ("stale reason: wheat/reserves is present now, the reason ... is
  not used"). Nothing fails. Remove the reason from `coverage_reasons.json` by hand afterwards, then run the builder. The
  Python test of it (`test_no_reason_sits_on_a_block_that_is_present`) fails in the checks of a push or a pull request and
  only warns in the checks of a scheduled update (`COVERAGE_CHECKS=warn`, set by `ci.yml` when it is called with `soft`),
  as do the other tests that compare the committed file with the data.
- **A step that fails** (a page or block named in a table that does not exist, a file that is not in its shape): the previous
  `data/coverage.json` is restored, the failure is recorded as `build-coverage` and opens one issue at the first failure,
  because the same tables would fail the same way next month. The pages, prices and other steps are built and published
  as usual. The step checks the shape of its own file (`web/scripts/validate-coverage.mjs`) so that the data validator,
  which has no override, never refuses an update for a coverage file.
- **A page that lost a block it had**: the guard refuses the source whose new files took the block, with everything that was
  built from them and not only `data/coverage.json` (see "The before-and-after guard"): the previous data of that source is kept
  and the other sources of the run are published. One "Data update discarded by the data checks" opens, naming the source, the
  page and the block. The next run of the annual job refuses the source the same way until someone acts, because the committed
  file still shows the block. Two ways out: run the workflow by hand with
  "accept large moves" ticked, if the loss is real (the matrix then shows the block as missing), and afterwards lower the
  floor by hand, deleting the block from its page in `pipeline/commodities/coverage_floor.json` in a commit that says
  why; or restore the block in the data. Until the floor is lowered the Python test `test_no_page_has_lost_a_block` fails
  in the checks of a push or a pull request. The guard compares the rebuilt file with the floor and with the file of the
  last commit, and `data/coverage.json` is rebuilt only by the annual job: a block that another job took from a page
  (the weekly prices job dropping the only price series of a commodity, for example) is seen by the annual job only, at
  its next run, and every source that changed in that run is refused although none of them caused the loss.
- **Raising the floor.** After a page gains a block, run `.venv/bin/python -I pipeline/commodities/build_coverage.py
  --raise-floor`: it adds the blocks present now to the floor and never removes one. Commit the file with the page.
- **A release.** The file carries the release number of `release.json`: after a bump, rebuild it (`build_coverage.py`), or
  `test_it_carries_the_release_and_no_time_of_day` fails. The number is the last release, not the date of the data.

## Keeping the schedules alive

GitHub disables the scheduled workflows of a public repository after 60 days without activity in it. **This is an
assumption, not yet seen on GitHub:** the data commits that the weekly jobs push with the workflow token
(`github-actions[bot]`) are expected to count as that activity, so that the schedules stay on as long as the jobs
commit. GitHub documents the rule only as "no repository activity", and a weekly run can also end without a commit
(nothing new published). If the commits do not count, or the jobs stop committing for two months, GitHub disables all
the schedules together, the staleness check included, and nothing reports it: the check opens "Scheduled workflows
disabled by GitHub" only while it still runs itself.

**What the owner should look at once, about two months after the first scheduled runs (late January 2027):** the
Actions tab, list of workflows on the left. A workflow disabled by GitHub is marked as disabled, with a banner on its
page. If one is, enable it ("Enable workflow"), run it once by hand, and keep the schedules alive by some activity of
your own in the repository at least every 60 days (a commit, for example). If none is, the assumption holds.

## Yearly refresh by hand

### CEPII BACI (once a year, usually January)

The BACI archive is 2.4 GB and CEPII has refused a cloud runner. The monthly job therefore only reads the version
CEPII lists (`update_annual.py --baci-check-only`); when it is newer than the one in use, the status of `baci` records
it as `available` and the issue "New release available: baci" opens. Then, on a local machine with about 6 GB free
and the Python environment of the repository (`.venv`, see below), from the repository root:

```bash
.venv/bin/python pipeline/annual/update_annual.py --only baci
node web/scripts/validate-data.mjs
.venv/bin/python -m unittest discover -s pipeline/tests -p "test_*.py"
git add pipeline/cache data DATA_SOURCES.md pipeline/freight/QA_routes.md pipeline/commodities/QA.md
git commit -m "data: CEPII BACI <version>"
git push
```

The first command downloads the archive into `raw/baci/` (resumable), reduces it into `pipeline/cache/`, and rebuilds
what depends on it (borders, lanes, routes and chokepoints, alert banners, commodity pages, country profiles); the
version is recorded in `data/_status/updates.json` and the issue closes at the next monthly run. If CEPII refuses the
download from your machine too, download the archive by hand from the BACI page
(http://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37), put it in `raw/baci/`, and run the same command:
a complete archive already on disk is not downloaded again.

**Before a new BACI year**, read Eurostat's port statistics again: they split the trade between two mainland countries of the European Union into sea and land
(METHODOLOGY, section 3), and no job reads them.

```bash
.venv/bin/python pipeline/trade/eu_sea.py --fetch
```

It asks Eurostat for the tables of nineteen countries and for the row of the port of Narvik, one request each, two seconds apart, into `raw/eurostat-maritime/` (not in git) and writes `pipeline/cache/eu_sea_t.csv`; it needs no
key. The tables must hold the four quarters of the new BACI year: the file read on 29 December 2026 goes to 2025, so the BACI year 2025 can be built
without it. A pair of a year that the cache lacks reads "sea or land not known". `build_lanes.py` then writes the shares (`pipeline/cache/eu_sea_share.csv`)
from the customs tonnes. Commit the two caches with the lanes, and change the day of the reading in the registry entry `eurostat-maritime`
(`pipeline/freight/sources_sea_split.json` and `data/sources.json`) and in METHODOLOGY. `pipeline/tests/test_eu_sea.py` checks the caches and the published files.
Read at the same time which buyers of Swedish ore load at Lulea and which at Narvik in the new year, and correct the row of Sweden in `pipeline/freight/gateways/energy.py`
("not"): its comment gives the tables and the figures of 2024. In 2025 the ore for the United States went back to Narvik.

After a new BACI year, download the matching December export file of the US Census Bureau (`EXDB<yy>12.ZIP`) into `raw/census/exdb<yy>12` (the archive and its
unpacked folder `extracted`, with `EXP_DETL.txt` and `DOCUMENTATION__EXP_DETL.STR`) and run `.venv/bin/python -I pipeline/trade/us_crude_districts.py`, which
rewrites `pipeline/cache/us_crude_districts.json` (crude oil exports by customs district). The name of the file and its year are typed by hand in
`pipeline/trade/us_crude_districts.py` (`RAW_DIR`, `ARCHIVE`, `DETAIL`, `LAYOUT`, `READ`), in `pipeline/trade/us_lpg.py` (`RAW_CENSUS`, `CENSUS_YEAR`) and in the registry
entry `census-exports` (its `name`, `use` and `access`: edit `CENSUS_USE`, `CENSUS_ACCESS` and the entry of `update_sources()` in
`pipeline/commodities/build_commodities.py`, never `data/sources.json` alone, and run `.venv/bin/python -I pipeline/common/sources_table.py` for `DATA_SOURCES.md`).
Where else the file or its year is typed by hand: the registry entry's `name` ("December 2024", in the `update_sources()` entry of `build_commodities.py`), the `RAW_DIR`
and `ARCHIVE` constants and the docstring of each of the two readers, the bullet "US Census Bureau" of `NOTICE.md` ("EXDB, December 2024") and item 10 of section 1 of
`METHODOLOGY.md` ("EXDB, December 2024" and the year of the figures); these are read whole, so edit each by hand. The tests type no year: `pipeline/tests/test_crude_notes.py`
(`TheRegistry`) builds the year of `use` and the file name of `access` from the cache (`y` and `src` of `pipeline/cache/us_crude_districts.json`) and from `CENSUS_YEAR` of
`us_lpg.py`, and compares the registry entry with `CENSUS_USE` and `CENSUS_ACCESS`: it turns red when the cache has moved to a new year and `CENSUS_USE` or `CENSUS_ACCESS` has not.
The cache holds its own year, file name and reading day, and `build_commodities.py` reads the cache only. `pipeline/freight/build_port_split.py` reads the same cache for the crude oil
entry of `data/freight/port-split/usa-load.json` (the subsection "United States customs districts" below): run it again after this reader.

The imports of the United States have a file of their own, the December port file (`PORTHS6MM<yy>12.ZIP`): the subsections "United States customs districts" and "United States ports of
arrival" below give the order of the two readings and of the builders. Run `.venv/bin/python -I pipeline/freight/build_port_arrivals.py` after the first command in any case: a new customs year adds
and takes out sellers, and its last line says whether the lanes have to be built again. Until the Census files of the new year are read, the lanes keep the districts of the year before, and the
passages cut the new tonnes by those shares.

**What importers and exporters declare for the new year** is read again by hand at UN Comtrade: check K15 looks there for a cargo that a country probably declares twice, as Morocco probably does with
eight cargoes of 2024, two that it imports (sulphur and ammonia) and six that it exports, and check K16 for a cargo that the seller and the buyer declare under two customs codes, which the customs file
then holds twice. Until it is read, the build prints "K15 has no reading of UN Comtrade for <year>", and the same for K16, the warnings on the tables and the flows of
2024 and the one on Morocco's page stop, and the marks of 2024 stay under the charts of the lanes. The subsection "What importers and exporters declare for a year" below has the steps.

The first command rebuilds the monthly files of the lanes too: `update_annual.py` runs `pipeline/freight/build_lanes_monthly.py` as the step
`build-customs-monthly`, after `build-freight` (when the lanes were rebuilt, or when its own last run failed), and puts the previous files back
when it fails; the `git add` above takes them. The `base` of the monthly files is the year of the lane files, which the new
version moves, and `node web/scripts/validate-freight.mjs` fails a commit that forgets it: run `.venv/bin/python -I pipeline/freight/build_lanes_monthly.py`
by hand when the lane files changed by another route. A new year moves the band of the comparison with the
yearly flows with it (it is derived again from the pairs of the new year); a group that then falls outside it carries the general statement in the
comparison file and the build goes on, and a row of `EXCEPTIONS` of `pipeline/trade/monthly_codes.py` says more when there is a fact to state (see
"The band and the groups outside it" below).

The cache of the monthly reading (`pipeline/cache/monthly_comext.csv.gz`) holds the rows of every code that the scope names
(`pipeline/trade/monthly_codes.py`, `scope()`: a minimum number of main lanes into a member state of the Union from outside it, and codes that can
be written down); a code that answers with no record has no row. When a group enters the scope (a lane file gained lanes), run
`.venv/bin/python -I pipeline/trade/fetch_comext.py --dry-run --only-missing` to see the plan, then the same command with `--live` in place of
`--dry-run`: it asks for the robots file and the codes the cache lacks, one at a time. A code that answers with no value in the base year is asked for
once more as its heading where the heading holds no code outside the group; write what its report says into `OVERRIDES` of `monthly_codes.py`, run
`--prune` to drop the codes that no group asks for any more, and run `build_lanes_monthly.py`.

After a new version, also record the date of last update that CEPII's page gives for it: in `pipeline/cache/source_editions.json`, the entry `baci` takes
the new `edition` (the version as the status file writes it, "V202601"), the `updated` date, the day it was `read`, the page's own words in `text` and a
sentence in `how`. Until it does, the citation of CEPII's entry is not built (the pages print the publisher and the data year, and the licence text says why):
the date of the previous version is never used for the new one.

### USGS Mineral Commodity Summaries (the yearly job reads the newest file)

`build_commodities.py` takes the file and its year from the newest `raw/usgs/MCS<year>_Commodities_Data.csv` (`USGS_YEAR`, the year of the edition's own column), so the
tables built from it follow a new edition with no edit: the table of aluminium smelter capacity and the table of ferrosilicon production (`USGS_EXTRA` in `metals.py`) take the
statistic by its name in the file, never a year. A statistic of `USGS_EXTRA` that a new edition renames or drops is **a warning, not a stop of the build**: the build prints
"WARN: <page>/<key>: the USGS table is not in the file, left out", the table is missing from that run, and the other tables are built (the statistics that the pages' own
tables and the consumption tables read are not covered by this: `Usgs.table` stops the build with "USGS: no rows for ...", as it did before).

**The update itself can still be
refused.** `pipeline/commodities/coverage_floor.json` lists two blocks that one of these tables alone supplies: the production block of the ferro-alloys page (only the
ferrosilicon table; USGS gives no other world table of the ferro-alloys) and the consumption block of the bauxite page (only the alumina estimate). When the table is left
out, `data/coverage.json` loses the block and the before-and-after guard refuses the new edition by name ("page ferro-alloys lost the block production"; see "The
before-and-after guard" and "The coverage matrix"): the pages stay on the previous edition, and the other sources of the run are kept. The cure: read the new
name of the statistic in `MCS<year>_Commodities_Data.csv`, downloaded by hand from the USGS because the job put the previous file back in `raw/usgs`, correct
`commodity` and `detail` of the entry in `USGS_EXTRA` (`pipeline/commodities/metals.py`), run `.venv/bin/python -I pipeline/commodities/build_commodities.py`
with that file in `raw/usgs`; or lower the floor by hand, as described under "The coverage matrix". The same names are typed in
`pipeline/tests/test_usgs_extra_tables.py` (it reads the file with them, and is skipped where `raw/usgs` is absent), and `US_NAMES` of `metals.py` types the names of the
United States blocks. Some words are typed by hand and read whole, never compared with the file by a check: the `basis` of the two `USGS_EXTRA` entries (they copy
the file's own words for the chapter, "year-end capacity" and "silicon content"), and `prod_label` and `caveat` of `CONSUMPTION["bauxite"]`: check them against the
chapter notes of a new edition.

The file marks a value "NA" (not available)
as well as "W" (withheld); both are read as they are written, and a note names the countries of each (see "Metals pages" of `METHODOLOGY.md`, section 10).

The four tables of apparent consumption (refined copper, primary aluminium, crude steel, alumina) share one guard: they are built only when the year before `USGS_YEAR` is the
customs year (`BACI_YEAR`). When a new edition comes before the customs file of its year, **all four disappear together**, the coverage floor warns and the before-and-after guard of
the yearly job refuses the edition for the loss (the other sources of the run are kept); this is the known behaviour and the cure is the new customs version (see "CEPII
BACI" above), not an edit of the tables.

### Citations the FAO's and CEPII's terms ask for

`pipeline/common/cite.py` builds each citation from recorded facts, and `update_sources()` of `pipeline/commodities/build_commodities.py` writes it into `data/sources.json`
(field `cite`). The FAO's year of last update is the year of the `Last-Modified` header of the bulk file: `pipeline/commodities/fetch_external.py` prints the day of that header
for each file it downloads and the yearly job records it as `state.fao_updated` of the `faostat` entry of `data/_status/updates.json`, replacing the earlier record
(an answer with no readable header records none, and the download does not fail); when the files are unchanged but the date recorded is not the earlier one, the step still reports a change, so that `build-commodities` runs and rewrites the registry. The header read by hand on 2 December 2026, with how it was read, is in
`pipeline/cache/source_editions.json`; it counts only for a download made between the date of the header and the day it was read, so the first download after that day is
cited from its own header. The two dates read by hand also stand in for the days that an older print of the digest does not hold (end of "One writer at a time"). The EIA's acknowledgment carries a date the EIA gives (a page's, or the file's own date), never the day the atlas read a file.
`DATA_SOURCES.md` repeats the citations, and tests refuse a publication in which it is not the registry's table: the job writes it again in the same step
(`write()` of `pipeline/common/sources_table.py`) and commits it with the registry. After a rebuild by hand, run that script yourself.
The World Nuclear Association's citation of its uranium chart is made of what the reading recorded (next section).

### Uranium production by country (the monthly job reads the World Nuclear Association's page)

`pipeline/commodities/fetch_external.py --only wna` reads the page and the files that the page itself loads to draw its chart of production by country (the page updated on
8 December 2026 has no table any more), and writes `pipeline/cache/wna_uranium.json`: the years from 2015, the date of the page, the day it was read, the chart and the owners of its
data, and what the Association says of the figures of the last year. The note of the table and the citation are built from that file. If the page holds the table again in place of the chart, the table is read.
The reading fails, with its reason in the record `wna` and in the issue "Data update failing: wna", when the page has neither, when the files of the chart have another layout, or when the figures of
the last year lack Kazakhstan or the world total or do not add up to it within 10%. The last file then stays, and the uranium page goes on showing its year. The FAO's files
are another source, with a record of their own (`--only faostat`): they are read, built and published all the same, and the other way round.
The terms of the chart are quoted in `WNA_LICENCE` (`pipeline/commodities/build_commodities.py`): the atlas credits the Association and the owners that the chart names, and offers no download of these figures.

### Cited totals of the study groups (by hand, after each press release)

The copper, lead and zinc pages show a few figures of the International Copper Study Group's and the International Lead and Zinc
Study Group's press releases (METHODOLOGY.md, section 10, "World totals cited from the study groups"). Nothing is scheduled: no
workflow reads either site. The ICSG issues a monthly release (the one read was issued on 23 November 2026); the ILZSG issues one after each
session of the Group (the one read, of 19 October 2026, follows its seventy-first Session). Open the list page to see whether a newer one
exists. Every figure is typed in one file, `pipeline/commodities/cited_totals.json`; the texts that repeat a count, an age, an entry id or a day
read are typed by hand in the other files listed after the steps, and a release changes some of them.

1. Open the list page of the group (the `url` of the entries: https://icsg.org/press-releases/ or https://www.ilzsg.org/press-releases/)
   in a browser. Each site answers a verification page first: wait for it, and retry once if it does not pass. Save the PDF of the
   newest release by hand; between two requests to the same site leave at least 20 seconds, and read nothing by script.
2. Run `pdftotext -layout` on the PDF and copy the sentence or the table row of each figure into the `quote` of its entry. `find` is
   the number as the release prints it ("28,578", "13.88"); it must stand exactly once as a number in `quote`, and the value is
   parsed from it. Change `released` (the day of the release), `read` (the day the PDF was read) and `period`; never type a
   value apart from `find`.
3. Run `.venv/bin/python -I pipeline/commodities/build_reference.py`. It checks every entry, prints the reason and writes nothing
   when one is wrong, and rewrites `data/reference/metals.json` otherwise.
4. Read whole each text typed by hand (list below) that the update touches: an entry added or removed, a `maxAgeDays` changed, a new
   page, a new group.
5. Run `.venv/bin/python -I pipeline/commodities/build_commodities.py` (the registry texts of `icsg` and `ilzsg` take the release day
   and the count of figures from the file) and `.venv/bin/python -I pipeline/common/sources_table.py`.
6. Run, from the repository root, the checks:
   - `.venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_cited_totals.py"`
   - `node --test web/scripts/reference.test.mjs`
   - `node --test web/scripts/validate-data.test.mjs`
   - `node web/scripts/validate-data.mjs` and `node web/scripts/guard-data.mjs`
   - `.venv/bin/python -I pipeline/common/notice_lists.py --check` and `.venv/bin/python -I pipeline/common/sources_table.py --check`
   - before a release, against a built site that is served (see "Before a release" under "Releasing" below):
     `BASE=<address of the built site, with the slash> node web/scripts/check-provenance.mjs`.
7. Commit.

Texts typed by hand that hold a value of the next update, each read whole after a change:

- `pipeline/commodities/cited_totals.json`: for each figure its `find` and `quote`, `period`, `released`, `read`, `url` and `maxAgeDays`.
- `NOTICE.md`, the row "International Copper Study Group, International Lead and Zinc Study Group" of "Cited, not redistributed": the
  count of figures ("Seven figures"), the kinds of figure it lists (copper's refined production, usage and balance; lead's and zinc's
  refined and mine supply forecasts) and the days the copyright pages were read.
- `METHODOLOGY.md`, section 10, the bullet "World totals cited from the study groups": the count of figures of each page ("three figures"
  for copper), the ages of its rule (copper 75 days, lead and zinc 200 days), the kinds of figure and the days the copyright pages were read.
- `pipeline/commodities/build_reference.py`: `TITLES` (one per page), `NOTES` (by registry id), `ROW_NOTES` and `RATIOS` (by entry id, with
  the words "same forecast, ILZSG"). An entry id that is renamed or removed, or a page that is added, changes them.
- `STUDY_GROUPS` in `pipeline/commodities/build_commodities.py`: the copyright address and the day each copyright page was read, the
  disclaimer address and the Bulletin sentences. A new release does not change them; change them only when a copyright or a disclaimer
  page is read again.
- `SOLD` in `web/src/lib/reference.ts`: what each group sells ("the Bulletin is sold"), printed in the source line of the block.
- `docs/UPDATING.md`, this subsection: in its first paragraph the day of the release read of each group and the session of the Group that the
  ILZSG's release follows, in its last paragraph the count of figures shown ("the seven figures").
- `pipeline/tests/test_cited_totals.py`: the two copyright sentences and the disclaimer sentences with their dates; they change only with
  the pages they quote.

Files that a builder writes, never edited by hand: `data/reference/metals.json` (`build_reference.py`), `data/sources.json` and
`data/commodities/index.json` (the `reference` token in `has`) (`build_commodities.py`), `DATA_SOURCES.md` (`sources_table.py`).

A block that is not renewed disappears by itself: a row is drawn only while its release is no older than its `maxAgeDays`
(the number of days is in each entry of the file: shorter for the monthly copper release, longer for the lead and zinc forecasts), and
the file keeps the figures either way. The ILZSG's and ICSG's tables, Bulletins and databases are not used; only the seven figures listed in
`cited_totals.json` are shown; more rows of each release are not part of this block.

### Pages read by hand

`pipeline/common/release_watch.json` lists the yearly pages whose figures are entered by hand and the release each
was read at: the EIA World Oil Transit Chokepoints page, the EIA Global Energy Security Data page (new with each
Short-Term Energy Outlook), the GIIGNL annual report, and one page that the monthly job reads by itself, the WNA uranium page. When the
monthly watcher sees a new date or file of the GIIGNL report or of the WNA page, its issue lists the steps; set `known` to the
new value once the figures are updated, and the issue closes. The ranking of the LNG exporters is `GIIGNL_EXPORTERS` in
`pipeline/commodities/build_commodities.py`: the ten largest exporters and the world total of the report's table of the quantities received,
changed together with the year, the page of the PDF and the month they were read. No other row of the report is typed. The two EIA pages are no longer asked (the EIA's site refuses the
update jobs' client since 22 December 2026): nobody is told when they change, a maintainer opens them in a browser, and an issue
"New release available" still open for one of the two ids is closed by hand. The old `.xls` files of `raw/eia-spot` are no longer
read by the job either (the EIA's daily prices are read through its programmatic interface: "The EIA interface and its key", below);
a machine that holds them can keep them to check the history (`pipeline/tests/test_prices_raw.py`). Not watched, because there is no fixed page to watch: the Panama Canal Authority's
fiscal-year results (a new press release each year, after the fiscal year ends on 30 September) and the Baltic
Exchange route changes (circulars). Look for them each autumn.

The quarterly oil and LNG flows through the passages (the total oil of the Strait of Hormuz, Suez Canal and SUMED pipeline, Bab el-Mandeb, Cape of
Good Hope, Strait of Malacca, Danish Straits, Turkish Straits (Dardanelles) and Panama Canal, and the LNG of seven of them) are the EIA's own tables, Tables 2 to 10 of its
Global Energy Security Data, and nothing is scheduled for them: the monthly watcher no longer asks the EIA's two pages (the EIA's site refuses the
update jobs' client since 22 December 2026), so nobody is told when the next supplement is out: open the page in a browser after each Short-Term
Energy Outlook. After a release, save the page from a browser and run `.venv/bin/python -I pipeline/freight/read_eia_security.py --from-file PAGE.html --read YYYY-MM`
by hand (without `--from-file` the script asks for the robots file of `www.eia.gov` first and requests the page only if its path is allowed, through
the shared downloader, so with its pause and its plain identification: the EIA's site refuses that client since 22 December 2026, and the refusal is
not worked around): it parses Tables 2 to 10 (each found by its caption, not by its number; Table 1 is not read: it holds the strategic oil inventories), checks the whole of every table and keeps in `pipeline/cache/eia_steo_security.json` only the cells
the build uses (the rows of `pipeline/freight/chokepoints.json` written as a table, a row and a quarter, and the cells the sentences of the two
events below quote: `EVENT_CELLS` in the script), and writes it only if every check passes; otherwise it prints the reason and the old file
stays (`--from-file PAGE.html --read YYYY-MM` reads a saved copy and requests nothing). The checks include that every table has the six quarters of Table 2
and that the total of each passage's table equals Table 2's row for the same passage (within 0.05): a column that slipped stops the reading. A cell that is a dash
is read as no figure, and only in a row whose own label gives billion cubic feet a day (the LNG rows): it is never zero, and a dash in Table 2 or in an oil row is
a refusal. A row of `pipeline/freight/chokepoints.json` that names a dash cell stops the reading and names the cell (the Bab el-Mandeb has no LNG row for that
reason: its cells of the quarters shown are dashes). LNG is shown in billion cubic feet a day and never converted. The registry says that no page read settles whether these
totals may be redistributed, so the tracked cache holds no more of the tables than the site shows. Then
rebuild the chokepoint data with `.venv/bin/python -I pipeline/freight/build_freight.py`: each row of
`pipeline/freight/chokepoints.json` written as a table, a row and a quarter takes its value from the cache, and the build stops if
a cell is missing (a cell added to that file is kept by reading the page again). A newer quarter is one more line of that file for each
passage that shows a row of the table: a passage whose rows stop before the last quarter of the table would be tagged "latest" on a
quarter the table has passed, and a test fails (`web/scripts/chokepoint-flows.test.mjs`); when a quarter moves, the build stops naming the cell the cache lacks
(`chokepoint <id>, share <i>: Table <n> of the cache has no quarter '<quarter>'`), and a new quarter is two lines for each passage (the latest quarter and the same quarter a year earlier,
so that the "Before" line compares like with like) in `pipeline/freight/chokepoints.json`, with the notes of the Danish, Turkish, Panama and Suez rows kept. The alert banners take the latest quarter
by themselves; the period each compares it with (`flows` in `pipeline/freight/alerts.json`) keeps its row in that file, or the build of the banners stops. The texts typed by hand that name the
supplement are read whole by tests: the registry entry (`licence`, `use`, `released`: `data/sources.json` and `pipeline/freight/sources_chokepoints.json`, identical), the quotations of
`pipeline/tests/fixtures/eia_steo_security_quotations.json` (the sentences, with the address and the day read, compared with the saved page where it is on the machine),
the fixture `pipeline/tests/fixtures/eia_steo_security_tables.html` (Tables 2 to 10 cut from the saved page: cut it again from the new page, in the page's order), the bullet of `NOTICE.md`
(the supplement's date and the passages), section 3 and the paragraph "The EIA's quarterly rows" of section 24 of `METHODOLOGY.md`, and the sentences of the events. Set the `released` field of `eia-steo-security` in
`data/sources.json` and in `pipeline/freight/sources_chokepoints.json` to the cache's date, and `known` in
`pipeline/common/release_watch.json` to the page's date. A test fails if they differ. The impact sentences of the events
`iran-war-hormuz-2026` and `houthi-saudi-2026` (`pipeline/freight/events.json`) quote figures of this table; a test compares them
with the cache, so reread them and edit them by hand when the table is revised.

The standard-vessel figures (speed and fuel a day, laden and in ballast, in the `std` of each class of
`pipeline/freight/vessel_classes.json`, its fastest speed first, the others in `std.more` with their page in `std.moreSrc` when it is another one, copied into `data/freight/vessel-classes.json` by `build_freight.py`) are read by hand,
from the Baltic Exchange's dry services page for the dry classes and from its Guide to Market Benchmarks for tankers and gas
carriers. Nothing watches them. Re-read them each January, with the circulars, and whenever a circular changes a standard vessel
(the Capesize vessel moved to 182,000 dwt on 2 January 2026): the figure, its year (`std.y`, for the guide) or its month read (`read`, for a page that
carries no date of its own, the dry and gas service pages) and the sentence of `std.n`. A size band or a typical size read from such a page (Wikipedia, the Baltic's
service pages) keeps `read` or `typicalRead` in place of a year: when the page is read again the month moves with the sentence of its note that says "read in
<Month YYYY>", and `test_vessel_classes.py` fails when the two differ. The ship manager's page (Wilhelmsen) says when it was updated: when the date it shows
changes, `updated` of its pages in `constraintsSrc` and the year `y` of the size bands (the note says "version of <year> read in <Month YYYY>") move with it. The class
page states them, and the voyage calculator of the route pages (`web/src/lib/voyage.ts`) offers their speeds and takes the fuel
of the one chosen, so a changed figure moves the calculator at the next build. `node web/scripts/validate-freight.mjs` fails
a standard vessel that gives the speed or the fuel for one leg only, whose `more` is not in falling order of speed and fuel, or whose `bench` names a class that has none.

The physical limits and the alternatives of the chokepoint pages (`limits` and `alternatives` in `pipeline/freight/chokepoints.json`) are
read by hand each January with the Baltic figures, page by page: the pages named by `limitsSrc` and `src` (the month of a Wikipedia
article is its `read`), the passage of each page that holds the sentence (`pipeline/tests/fixtures/chokepoint_limits_quotations.json`),
and again whenever the EIA's chokepoints page changes. The release watcher no longer asks that page (`pipeline/common/release_watch.json`,
id `eia-chokepoints`; the EIA's site refuses the update jobs' client since 22 December 2026): a maintainer opens it in a browser, and when its
date has changed, `known` there and `pageUpdated` of the registry entry still move together, and so do the `updated`
dates of the pages in `chokepoints.json` (a test requires all three to agree). No encyclopaedia page is watched: a Last-Modified watch of
a Wikipedia article would open an issue every week.

The constraints and the canal limits of the vessel pages (`constraints` and `canals` in `pipeline/freight/vessel_classes.json`) are read again
in the same January reading, with the Baltic figures: the pages named by `constraintsSrc` and `canalsSrc` (the month of a Wikipedia article or of
the Baltic's service pages are their `read`; the ship manager's page its `updated` date, the Baltic guide the year of the guide, the EIA article of
17 September 2014 and the Panama Canal Authority's release of 14 June 2021 their own dates), and the passage of each page that holds a statement with a figure
(`pipeline/tests/fixtures/vessel_statements_quotations.json`). A statement that says how the Atlas rules treat a class stands for `NO_PANAMA`
and `NO_SUEZ` in `pipeline/freight/routing.py`: when a list changes, the texts of the classes change with it (`test_vessel_classes.py` compares
them). A statement that a page no longer holds is removed, never kept for the look of it. A statement is written in the atlas's own words:
`test_vessel_classes.py` fails when it shares a run of more than five words with its passage (the rule, for this and the other restated texts, and the
pages that may be repeated are in `pipeline/tests/shared_text_runs.py`). The comparison of each quotation with its saved page is made by
the test only on a machine where SAVED_PAGES names the folders that hold the saved pages (GitHub's machines have none: the test skips it there), so the January reading is also the check that the
quotations are on the pages.

### Official notices of the passage pages (by hand)

The block "Official notices" of the Panama Canal and Suez Canal pages is `pipeline/freight/passage_notices.json`, read by hand with the other pages of the
authorities, each autumn after the Panama Canal Authority's fiscal-year results (the fiscal year ends on 30 September) and whenever one of the pages below changes.
For each record: open the page, check that the sentence of the atlas is what the page says on the date the page carries (keep a copy of the page in a folder named by SAVED_PAGES, and put its few relied-on sentences in `pipeline/tests/fixtures/passage_notices_quotations.json`: `url`, `saved`, `read`, `published` and the
`quotes`; the test compares them only on a machine where SAVED_PAGES names the folder that holds the copies: `SAVED_PAGES=<folder> .venv/bin/python -I -m unittest discover -s pipeline/tests -p test_passage_notices.py`), move the date (`published` or `updated`, or `read` as `YYYY-MM` for a page that carries none), keep the list newest first, and run

    .venv/bin/python -I pipeline/freight/build_passage_notices.py

(`build_freight.py` runs it too). Rules: at most six records per passage; the text says what the page said, never that it is so today (the words current, currently, now,
latest and until further notice are refused); a record of kind `link` holds no digit; a text shares no run of more than five words with the page; the address has a
host that the registry entry (`pca-stats`, `pca-notices`, `sca-notices`) names in its address or its licence text. When a new fiscal year is out, the new statistics
record goes first, the figure of `trafficRef` of Panama in `pipeline/freight/chokepoints.json` moves with it (same year, same page), and the tonnage stays in the
Authority's own unit. Before adding a page, read its terms and its robots file (a refusal of a host stops that host: no other route); the Gatun Lake indicators page asks
for written consent, so only a link to it is printed. The Authority's robots file asks for ten seconds between requests: read its pages one at a time, ten seconds apart, and stop at the first 403 or 429 of a host (the Suez Canal
Authority's server answered 403 to the circulars page and to its robots file on 8 December 2026, so its block holds links only; when a later sitting can read the page,
a dated sentence of the atlas may be added). Nothing is scheduled for these pages: the notices are few, a notice is the atlas's own sentence about a page and a person checks
it against the page, and the Authority's pages change without a fixed date.

A new fiscal year (or a new advisory) changes values that are typed by hand in several files. These texts are typed by hand and read whole at each update: read each
one again against the page, never search and replace a figure alone. The places, and what each holds:

- `pipeline/freight/passage_notices.json`: the records (the sentences with their figures, kinds, dates and addresses).
- `pipeline/tests/fixtures/passage_notices_quotations.json`: the relied-on sentences of each page, with the address, the day read and the date the page carries.
- `pipeline/freight/chokepoints.json`: the `trafficRef` of Panama (the transits of the fiscal year, `y` "FY2026", the note with the year before and the tonnage).
- `data/sources.json` and `pipeline/freight/sources_chokepoints.json` (the same objects, byte for byte): the entries `pca-stats` (name, address of the release, the
  licence text with the release addresses and the days read), `pca-notices` and `sca-notices` (licence texts with the addresses of the pages and the days read).
- `NOTICE.md`: the row "Panama Canal Authority, Suez Canal Authority, port authorities" (it names the fiscal year of the results) and the paragraph under "Canal
  authorities (toll tariffs)" (the release addresses, the days read, the refusal of the Suez Canal Authority's server).
- `METHODOLOGY.md` section 24, "Official notices" and the list "Looked at and not used": the transits, the tonnage and the draft figures with their dates, the
  fiscal year, and the pages read with their days.
- The tests that type the year, an address or a figure: `web/scripts/licence.test.mjs` (the address of the release in `pca-stats`, the Terms of Use day, the
  wording of the three entries), `pipeline/tests/test_passage_notices.py` (the release address used as the key into the fixture, the draft test with its
  date and its figure, the registry sample), `web/scripts/passage-notices.test.mjs` (the order of the kinds of the Panama records and `trafficRef.y` "FY2026") and
  `pipeline/tests/test_vessel_classes.py` (the assertion that the `NOTICE.md` row says "fiscal year 2026 and its tonnage").

Three files are written by a builder and never edited by hand: `data/freight/passage-notices.json` (by `build_passage_notices.py`, which `build_freight.py` also runs),
`data/freight/chokepoints.json` (by `build_freight.py`, which copies the `trafficRef` of `pipeline/freight/chokepoints.json`) and `DATA_SOURCES.md` (by `sources_table.py`).
After the hand-typed files are changed, run from the repository root:

    .venv/bin/python -I pipeline/freight/build_passage_notices.py
    .venv/bin/python -I pipeline/freight/build_freight.py
    .venv/bin/python -I pipeline/common/sources_table.py
    .venv/bin/python -I pipeline/common/sources_table.py --check
    .venv/bin/python -I pipeline/common/notice_lists.py --check
    node web/scripts/validate-freight.mjs data
    .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_passage_notices.py"
    node --test web/scripts/passage-notices.test.mjs web/scripts/licence.test.mjs

(`build_freight.py` also takes about a minute; the second run must change nothing.)

### Company filings on sec.gov (by hand, after the annual reports)

The company lists (`pipeline/companies/`) are written by hand; no job reads them. An annual report filed with the SEC
(Form 10-K, 20-F or 40-F) is read with `.venv/bin/python -I pipeline/companies/sec_get.py <url> ...` and with nothing
else: it fetches only from `www.sec.gov` and `data.sec.gov`, one request at a time and at least 3 seconds after the end of the previous one, never follows a
redirect (a 3xx answer is recorded and nothing is saved), asks for a gzip answer and saves it decompressed, refuses a
path that the host's robots file disallows (only a 404 or a 410 on the robots file means that the host has none: any other answer
stops the run and is asked again at the next one, except a 403 or a 429, which stop every later run as on any address), records a body that is cut short or corrupt as a failed request and saves nothing, saves what it gets in `raw/sec-edgar/` (not tracked) and stops for good at the
first 403 or 429 (the file `raw/sec-edgar/STOPPED`: a person decides what next) or after 700 requests. The contact address
that sec.gov asks automated readers to declare is read from the environment variable `SEC_CONTACT_EMAIL`, which only the
owner sets; it goes in the `User-Agent` header and nowhere else, and it is written in no file of the repository. Without
the variable nothing is fetched. The SEC's page says "The SEC does not allow botnets or automated tools to crawl the site":
the program fetches named documents only, never a listing or a search. Ask only for the files a figure needs: the tickers file once, a company's submissions file
(`data.sec.gov/submissions/CIK<ten digits>.json`) once, and the primary document of its latest annual report. Then follow
`pipeline/companies/README.md` ("Adding or changing an entry"): the builder, then the country profiles. No update workflow calls the program.

### At each release: the routes and lanes that stay

A generated route and a main lane of the last release are never put out by a cap: they stay while their corridor or their pair still exists in the
data (`pipeline/freight/generated_routes.py`, `pipeline/freight/build_lanes.py`; METHODOLOGY, section 3). The builders read the ids of what the last release
published from `pipeline/freight/released_ids.json`, which a release writes from the files it publishes. At each release, once the site is published (or on the
commit that is published), from the repository root:

```bash
.venv/bin/python -I pipeline/freight/release_ids.py                  # from data/freight/routes.json and data/freight/lanes/*.json as they are
.venv/bin/python -I pipeline/freight/release_ids.py --ref <commit>   # or from the files of a commit
git add pipeline/freight/released_ids.json
```

Run it on the files that are published, not on a rebuild that is not: the file is what the next rebuild keeps. A route or a lane whose corridor or pair has left the data
since the last release leaves the atlas: `pipeline/freight/QA_routes.md` lists the routes that ended, and the two tests that hold the lists
(`test_fncf.py`, `test_lanes.py` S07b) fail until each one is written in their `ENDED_SINCE_RELEASE` table with its reason.

### The routing package (`searoute`)

`build-freight` records the version of the installed `searoute` package and the date of its changelog in the registry entry `eurostat-searoute` (`version`, `released`; `pipeline/freight/routing_edition.py`): they are read from the package, never typed, and the About window and the distances' year read them there. No scheduled update moves the package: the version is pinned in `pipeline/requirements-lock.txt`, every workflow that runs a builder installs from that file, and the version updates of Dependabot are off (`.github/dependabot.yml`, `open-pull-requests-limit: 0`). The upgrade is made by hand, and in this order: change the pin and install it; run `pipeline/freight/build_freight.py`, which rewrites `version` and `released` of the registry entry from the installed package; then edit the two sentences that quote them, in METHODOLOGY.md (section 3, "Geometry": the changelog line of the version) and in NOTICE.md (the SeaRoute row: the version and the date). Until all three are done `pipeline/tests/test_routing_edition.py` fails: `TheRegistry` (the entry and the installed package agree; the builder's step writes the same bytes twice; the pin is the installed version) and `TheTexts` (`test_methodology_quotes_the_date_of_the_registry`, `test_notice_quotes_the_version_and_the_date_of_the_registry`). A newer release also discards the route caches, because `routing.VERSION` hashes the release of the package with `routing.py` and its tables: the next cold build of the lanes takes about 15 minutes (the annual step's limit is 205 minutes), and `test_the_key_of_the_committed_route_cache_is_the_key_of_the_code` fails until the rebuilt caches are committed. The registry step and `routing_edition.py` are not part of that key: recording an edition discards nothing.

### The month the port pages were read (by hand, when the gateway pages are read again)

The lane pages and the Route finder say once "Port pages read in <month>". The month is `PORTS_READ` of `pipeline/freight/ports.py` (`YYYY-MM`), written by
`build_lanes.py` into the header of every lane file (`portsRead`). No scheduled job changes it. It is the month that three of the gateway modules
(`pipeline/freight/gateways/food.py`, `coasts.py`, `energy.py`) state for the pages named in their rows ("read on 22 November 2026", "read in November 2026").
A page read in another month carries its own: the constant `READ` of `sourced.py`, `port_pages.py` and `us_districts.py`, or the last element of a row (`"2026-12"`) in the first three;
the port of the lane file then has `read`, and the page names both months. A port that no page names is written with no source: the pages say "Port not known", and
the validator refuses a port that has a name and no source.
When all the pages of the three modules are read again, write the month in the modules' own statements first, then change the constant, then run `.venv/bin/python -I pipeline/freight/build_lanes.py`
(a warm run, about two to three minutes; the header does not touch the route cache key, which `routing.py` alone decides). `pipeline/tests/test_ports_read.py` compares the
constant with the modules' statements and with every lane file, and fails on a change that is not made in all three places; it also fails as soon as a module says that pages
were read in a month later than the constant, so that the constant cannot be forgotten.

### Adding a price series without rebuilding the others (the add-only mode)

`pipeline/prices/build_prices.py` run in full rebuilds every price series from `raw/`, the twelve EIA daily series apart: their history is the served file in
`data/prices`, to which the window of recent days in `raw/eia-spot` is added, and a lost or damaged file of theirs is restored from git, never rebuilt. The copy of `raw/` on a machine can be older than what the weekly job has
published (the Pink Sheet kept there is the one that was downloaded last on that machine, and the job downloads a newer one every week), so a full local run would write
older values over published ones. A series that is added by hand, or read again from a file kept by hand, is therefore built with the add-only mode, which builds the
series that are named from their own inputs and touches nothing else:

    .venv/bin/python -I pipeline/prices/build_prices.py --only <series id> [<series id> ...]

- **What it reads**, per source of the ids named (`ONLY_READERS` in the builder, one line a source): `eia-spot`, the files `raw/eia-spot/<file code>.json` of those ids (the window of recent days that the weekly job wrote, added to the served series);
  `usgs-mcs`, the rows of those ids in the newest `raw/usgs/MCS<year>_Commodities_Data.csv`; `bls`, the cache `pipeline/cache/bls/`; `imf-pcps`, the cache
  `pipeline/cache/imf/pcps.json`; `eia-coal`, the cache `pipeline/cache/metcoal_price.json`; `wb-pink`, the monthly workbook `raw/worldbank/CMO-Historical-Data-Monthly.xlsx`, for
  the series of its sheets "Monthly Prices" and "Monthly Indices" (not the real prices, which come from the annual workbook). Nothing else is opened: not the input of any series
  that was not named.
- **What it writes**: the series files of the ids named, then `data/prices/index.json` (an entry with the id of a series built is replaced, a new one is added; the list is
  sorted again, the `closed` flags and the pairing of each series with its real-price twin are worked out again over the whole list, and `kind` is set) and
  `data/prices/figures.json`. It prints one line a series and one line with the files that changed. No other file of `data/prices/` is written, and
  `data/_status/` is not touched.
- **What it refuses**, with nothing written and the reason named: an id that no reader builds; an input that is missing or has no row for the id; a series that fails
  the validation of the builder; a series whose input ends before the entry that the index holds (the workbook kept on a machine is older than what the weekly job has
  published: run the weekly job instead, or take a workbook that reaches the same month); a merge that would change, in any way but its `kind` or its `at`, an entry that was not
  named (a `closed` flag that moves, a changed pairing: the message names the entry and the field).
- **With no id** (`--only` alone) it rewrites `index.json` and `figures.json` from the entries they hold, with `kind` and `at` worked out again, and nothing else. A second run
  changes no byte.
- The weekly job keeps the full mode: it starts from an empty `raw/` and downloads every input first. `--dp-only` is the other mode that reads no download: it refreshes
  `dp` in the two index files from the series files.
- `kind` is `unit-value` for a USGS series whose own text begins "Price, average unit value" and for the ids of `KIND_OF_ID` in the builder, `index` for the ids of that table
  that say so; it is never set on a real-price twin or on an index of the atlas.
- `at` (the places where a series is quoted, shown in the price drawer as "Quoted at") is derived at every build, in the full mode as in this one, from the `prices` lists of the
  assets in `data/infrastructure/*.geojson` (`assets_prices` in the builder): the type, id and name of each asset that lists the series, in the order of the files and of the
  features in them. It is never typed in the index and is not copied into `figures.json`. After a list of an asset changes, run `--only` with no id; `validate-infra.mjs`
  checks the lists and the index against each other both ways.

`index.json` and `figures.json` are rewritten by the weekly job every Wednesday (their statistics), so they are never merged by hand: whoever adds a series records the exact
command and where its inputs are kept, and the merge runs the commands again, in order, on the files of the branch it merges into, then `--only` with no id. When several
series are added in one change the order is that of the changes: the four IMF series (`--only imf-uranium-m imf-cobalt-m imf-palladium-m imf-molybdenum-m`, from the tracked cache),
the USGS steel index (`--only usgs-steel-mill-ppi-a`, from the newest `raw/usgs/MCS<year>_Commodities_Data.csv`), the metallurgical coal export unit value (`--only eia-metcoal-export-a`,
from the tracked cache), the World Bank's Thai 25% rice (`--only rice-thai25-m`, from
`raw/worldbank/CMO-Historical-Data-Monthly.xlsx`, which must reach the month the index holds, else the call refuses and writes nothing: the weekly job rebuilds the series itself with
the same reader), then `--only` with no id, which writes `kind` and `at` again and changes nothing else. The four EIA daily series that were added between them
(`usgc-gasoline-d`, `la-rbob-d`, `usgc-ulsd-d`, `la-carb-d`) are not run again at a merge: their files are in the tree and the weekly job extends them. `--only <id>` of an
EIA daily series applies a window that a machine holds in `raw/eia-spot`, and refuses when there is none or when it is older than the served series.
After it, `.venv/bin/python -I pipeline/prices/units.py` (a series that has another unit is listed by id in a group table of that script, which refuses an id that is not in the
index, is hidden or has another unit than its group; it is run by hand, is never part of a workflow, and `--check` says whether `data/price-tools/units.json` is current), then
`build_coverage.py` with `--raise-floor`, `sources_table.py` and `notice_lists.py --check`, and `build_commodities.py` where a page note or the text of a registry entry that it
writes has changed (it reads `raw/`).

### IMF Primary Commodity Prices (by hand, when a newer answer is wanted)

Four monthly series of the IMF (uranium `PURAN`, cobalt `PCOBA`, palladium `PPALLA`, molybdenum `PLMMODY`; source `imf-pcps`) are read from answers of the IMF's SDMX data
service fetched on 1 December 2026. No script of the repository makes a request to the IMF's data service or to any host of imf.org, and no workflow reads these series (IMF PortWatch, a different service of the IMF, has its own weekly job: see "Port traffic" below): the IMF's terms of use "prohibit bulk
download of information by automated technology without explicit permission" and list "Copying or downloading IMF Content in any systematic way" among the uses that need
written permission, no page read says what the two words mean, and the owner has not said whether a scheduled monthly request is acceptable. A scheduled job is not built
until the owner does (the choice is listed in `PROGRESS.md`).

1. **Ask once.** One request for the four codes, made by a person, from three months before the last month of the cache (`pipeline/cache/imf/pcps.json`: its `obs` hold each
   code's months), so that the months the IMF revises come with it:
   `https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/PCPS/+/G001.PURAN+PCOBA+PPALLA+PLMMODY.USD.M?c%5BTIME_PERIOD%5D=ge:YYYY-MM` with the header
   `Accept: application/json` (the brackets of the time filter are percent-encoded: with plain brackets the service answers HTTP 400). The answer is a few kilobytes. Without
   the time filter it is the whole history of the four codes, about 85 kilobytes, which is what seeded the cache. Save the answer as it comes, in a file of your own.
2. **Read it.** From the repository root:

   ```bash
   .venv/bin/python -I pipeline/prices/imf_pcps.py --from-file <answer.json> [<answer.json> ...] --read YYYY-MM-DD
   ```

   `--read` is the day the answer was saved (never the clock). The command makes no request. It reads the code of each series and the month of each value from the answer's own
   dimensions, merges the months into the cache and writes the cache only when a value or a month changed. It **refuses and writes nothing** (naming the cause) for: a dimension
   that is missing, a country other than `G001`, a transformation other than `USD`, a frequency other than `M`, a code that is not one of the four, a time that is not
   `YYYY-Mnn`, a value that is not a finite positive number, an answer of another dataflow, a code of the four that the answer lacks, months missing inside the answer, an answer
   that starts later than the third month before the cache's last (the months in between would be missing) or ends before the cache's last month, fewer than 12 months of a
   series, and a month already in the cache that moves by more than half. A smaller revision is accepted and printed ("revised: ..."), and a new version of the dataflow is
   printed and kept in the cache.
3. **Build the series.** `.venv/bin/python -I pipeline/prices/build_prices.py --only imf-uranium-m imf-cobalt-m imf-palladium-m imf-molybdenum-m` (the add-only mode above:
   it reads the cache and nothing else), then `node web/scripts/validate-data.mjs`.
   The values are the IMF's, kept as it gives them: nothing is rounded.
4. **What a refresh still makes a person write.** Nothing in the texts names a month; the unit tests compare the unit of cobalt and of palladium with the USGS annual prices
   of the same years and hold the reading of the cobalt unit (the IMF's code says dollars per pound, its description dollars per ton: the values can only be dollars per
   tonne). If the IMF changes a description or a unit, the fixtures of `pipeline/tests/fixtures/imf_*` and the table `IMF_SERIES` in `pipeline/prices/imf_pcps.py` are read again
   against the IMF's code list before anything is rebuilt. The day the answers were fetched is typed, though, and a refresh changes it by hand: in `licence` and `access`
   of the entry in `data/sources.json` (then `.venv/bin/python -I pipeline/common/sources_table.py` writes `DATA_SOURCES.md`), in the IMF bullet of `NOTICE.md`, in the two
   sentences of the IMF paragraph of `METHODOLOGY.md` that give it and in the first paragraph of this section; `test_imf_pcps.py` holds them to the `read` of the cache.
   `access` also says how the answers were asked for ("one request for each code"): after a refresh asked as step 1 says, write "one request for the four codes" there, then run
   `sources_table.py` again. The
   site's pages read the day from `data/prices/index.json`, which step 3 writes.
   Then run `.venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_imf_pcps.py"` and commit the cache, the four series files, `index.json`, `figures.json` and the texts edited above together.

Until a person reads a newer answer the four series stop at the month of the last one, and the site marks each of them late from the 15th of the second month after its last
month (as it does any monthly series); nothing is recorded in the status file, no issue opens and no e-mail is sent. The line of each of these series under its chart says
“fetched on” and the day of the cache's `read`, with “no scheduled job reads it”; once late it says “late: not fetched again since” that day in place of “late: no new value
yet”. No download (CSV) of these series is offered: the terms
of the sources the IMF names for them are not confirmed.

### United States customs districts (by hand, when a newer December file is downloaded)

The block "customs districts of export" of the lane pages and of the United States country page reads `data/freight/port-split/usa-load.json`, which
`pipeline/freight/build_port_split.py` writes from tracked files only: the Census Bureau's cache (`pipeline/cache/us_district_exports.csv.gz`,
`us_district_names.csv`, `us_district_exports_meta.json`, written by `pipeline/trade/us_districts.py` from the December export file), the EIA's coal cache
(`metcoal_ports.csv`), the cache of crude oil by district and the cache of LNG by terminal when they exist, and the lane files. **Nothing scheduled writes any of this**:
no job, no staleness entry, no request. The yearly job reads the file when it builds the lanes again, and keeps it as it is. The files are a release step; the checks on GitHub
run without `raw/` and read the tracked files. From the repository root:

1. **Download the file** in a browser from the Census Bureau's page on its data products (<https://www.census.gov/foreign-trade/data/dataproducts.html>), the
   December export file (EXDB) of the new year, into `raw/census/exdb<yy>12/EXDB<yy>12.ZIP` (`raw/` is not tracked; the program downloads nothing). Read the page's terms first
   and the Public-Use Statement quoted in `NOTICE.md`; write down the day you took the file.
2. **A new year needs its layout first.** The program stops, writing nothing, when the file's year has no entry in `LAYOUTS` of `pipeline/trade/us_districts.py`. Look at the head of
   the file (`unzip -p raw/census/exdb<yy>12/EXDB<yy>12.ZIP EXP_DETL.txt | head -3`) and at the Bureau's layout page (the address is in the program's docstring), and check each
   position of the 2024 entry against the new file: the order of the vessel value and the vessel weight is the file's own, not the one its `DOCUMENTATION/EXP_DETL.STR` lists. Add
   the entry for the new year beside the old ones (keep them) and change `DEFAULT_ZIP`, or give `--zip`. The program also stops when a record is not the December record of that year, when a container
   weight is above the vessel weight or a vessel value above the total value (the layout is then wrong), when a group of `SCHEDULE_B` has no row, when a country code or a district of the rows
   is not in the file's own `COUNTRY.txt` and `DISTRICT.txt`, and, unless `--accept` is given, when the cache would lose a fifth of its rows.
3. **Extract.** `.venv/bin/python -I pipeline/trade/us_districts.py --zip raw/census/exdb<yy>12/EXDB<yy>12.ZIP --read YYYY-MM-DD`, the day you took the file (the program never reads the
   clock: two runs write the same bytes). Read its report: the totals by group, and the Census country codes with weight that no ISO3 of the atlas matches. A code that
   `pipeline/cache/census_country_iso.csv` does not list is added there by `pipeline/trade/census_countries.py`, not here. Run it a second time: nothing changes.
   Without the zip it prints a line and exits 0.
4. **Build the file.** `.venv/bin/python -I pipeline/freight/build_port_split.py`, a second time (nothing changes), and read its report: the groups left out by the check of a factor of two
   against the lanes, the lanes of the United States with an entry and without, the lane groups with a lane of the United States and no split, the entries of `to` whose lane no longer
   exists. A group of the Census table whose cache year is after its lane file's year is left out and printed: run the lane builder first, or wait. The two builders read each other: the split
   lists the destinations of the lanes, and a lane loads at a port of the district that the split puts first. Run the lane builder, then this one, then the lane builder again when the
   report shows a destination that was added; then `build_freight.py` and the steps of "Ports of the lanes" below. A district that the split puts first for a cargo and that
   `DISTRICTS` of `pipeline/freight/gateways/us_districts.py` does not have leaves the lane on the ordinary rules, and `test_ports.py` names it: read a page that names the port, and add the row. Commit the three cache files and `usa-load.json` together.
5. **What a refresh still makes a person write.** A text typed by hand is read whole; the files that hold one are:
   - the entry `census-exports` of the registry: its `name` is typed in `update_sources()` of `pipeline/commodities/build_commodities.py`; its `use` and `access` are the constants `CENSUS_USE` and
     `CENSUS_ACCESS` of the same file (they name the file "December 2024", `EXDB2412.ZIP` and the year 2024); edit those, then write the registry with
     `.venv/bin/python -I pipeline/commodities/build_commodities.py`, never `data/sources.json` by hand; and `DATA_SOURCES.md`, which `.venv/bin/python -I pipeline/common/sources_table.py` writes from it. The test of the registry strings
     in `test_port_split.py` compares the two places;
   - `NOTICE.md`: the bullet "US Census Bureau" (the file named "December 2024" and its use for the lane and country pages) and the bullet "EIA coal exports"; then
     `.venv/bin/python -I pipeline/common/notice_lists.py --check`;
   - `METHODOLOGY.md`, section 3, "Ports of loading and discharge from official statistics": the table `SCHEDULE_B` as A1 lists it, the factor of two, and the date the two pages of the
     Census Bureau were read;
   - `pipeline/trade/us_districts.py`: `LAYOUTS`, `DEFAULT_ZIP`, `SCHEDULE_B` and the constants of the guards; `pipeline/trade/us_lpg.py` (`RAW_CENSUS`, `CENSUS_YEAR`) reads the same file
     for the LPG page and has its own, which this procedure does not change;
   - `pipeline/tests/test_us_districts.py`: the list of district names that the sentence-case rule cannot place (names with no state: a new district of the Bureau is a new line of that list, after
     a person has read it).
   The cache files, `usa-load.json` and the year of each group are written by the programs; no text types them.
6. **Check.** `node web/scripts/validate-data.mjs`, `node web/scripts/validate-freight.mjs`, `node web/scripts/licence.test.mjs`, `node web/scripts/validate-freight.test.mjs`, and
   `.venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_us_districts.py"` and the same with `test_port_split.py`.

### United States ports of arrival (by hand, with the customs districts above)

The block "Customs districts of arrival", the line "Districts" under the imports of the United States on its country page and the port where each main lane into the United States ends, and each
smaller trade by sea of which the Bureau recorded enough, come from `data/freight/port-split/usa-discharge.json`, which
`pipeline/freight/build_port_arrivals.py` writes from tracked files only: the cache of the Census Bureau's port file of the imports (`pipeline/cache/us_port_imports.csv.gz`,
`us_port_names.csv`, `us_port_imports_meta.json`, written by `pipeline/trade/us_port_imports.py`) and the lane and pairs files. Nothing scheduled writes any of this; the yearly job
reads the file when it builds the lanes again. From the repository root:

1. **Download** in a browser, from <https://www.census.gov/foreign-trade/data/PORTHS6MM.html>, the December port file of the imports (`PORTHS6MM<yy>12.ZIP`) into
   `raw/census/porths6mm<yy>12/`, and the list of customs districts and ports (Schedule D, `dist3.txt`) into `raw/census/schedule_d/`. Write down the day.
2. **A new year needs its layout first**: the program stops, writing nothing, on a year that has no entry in `LAYOUTS` of `us_port_imports.py`. Check each position of the last entry against
   the Bureau's layout page (its address is in the docstring) and add one.
3. **Extract.** `.venv/bin/python -I pipeline/trade/us_port_imports.py --zip raw/census/porths6mm<yy>12/PORTHS6MM<yy>12.ZIP --read YYYY-MM-DD`, the day you took the files. A second run changes nothing.
4. **Build.** `.venv/bin/python -I pipeline/freight/build_port_arrivals.py`, then `build_lanes.py`, which ends each lane and each smaller trade of the file at the port that the file gives.
   The file takes the seller of every main lane whatever its weight, and a smaller seller from 100 t by ship and a tenth of the tonnage of its pair (`FLOOR_T` and `FLOOR_PART`, assumptions of
   the Atlas); its report prints the groups, the smaller trades with one district and with two, and those left out under each floor. When the customs archive changed too, the
   lanes come first, and again after this file: the last line of its report names the sellers that were added or taken out (twenty at most, then their number), and says whether the lanes have to be built again
   (`validate-freight.mjs` refuses a lane whose ports or shares are not those of the file, and a smaller trade that is marked in the pairs file and not in this one, or the reverse). It stops on a
   customs port that a trade needs and `ARRIVAL_PORTS` of `pipeline/freight/gateways/us_arrivals.py` lacks, with the group and the seller: add the port with the place that a pilot
   book, a dock record or a chart gives, and the words of that page at the head of the file. A terminal that takes one cargo alone is written with that cargo (`("1102", "crude-oil")`), so
   that the others stop the program until they have a place of their own, and in `ONE_CARGO_POINTS` of `web/scripts/validate-freight.mjs`, which allows a second point at a customs port to no
   other cargo (`test_port_arrivals.py` compares the two lists). It stops too on a group whose weight is not between 0.5 and 2.0 times
   the atlas's: find out why, and say it in `RATIO_KNOWN`. Then `build_freight.py` and the steps of "Ports of the lanes" below.
5. **What a person still writes**: `CENSUS_PORTS_USE`, `CENSUS_PORTS_ACCESS` and the name of the entry `census-port-imports` in `pipeline/commodities/build_commodities.py` (then the registry and
   `DATA_SOURCES.md` as above), the bullet "US Census Bureau" of `NOTICE.md`, the counts and the sellers named in METHODOLOGY.md ("The port of arrival of a United States import", A10, A11), and
   the record of the pairs, `.venv/bin/python pipeline/tests/test_fncf.py --record-pairs`, after reading what moved.
6. **Check.** The commands of step 6 above, `test_us_port_imports.py`, `test_port_arrivals.py`, `test_ports.py`, `test_lanes.py` and `test_fnce.py`.

### Ports of the lanes (by hand, when the lanes change)

The ports that the lanes name and the atlas has no page for are added by `pipeline/infrastructure/lane_ports.py`; the rule, the threshold of `THRESHOLD_KT` and the
reviewed table `pipeline/infrastructure/lane_ports_review.json` are in METHODOLOGY.md, section 11 ("Ports of the lanes"). The scheduled annual job reads the result: its `build-freight` step (run when the customs archive changed or when its last run failed) runs
`build_freight.py`, which reads `data/infrastructure/ports.geojson`, rewrites `data/freight/ports.json` and sets the `assets` of the route ends in `data/freight/routes.json`, and its
`build-coverage` step rewrites `data/coverage.json`. None of the commands below downloads or asks anything; steps 5 and 6 are what the annual job runs in its `build-freight` and `build-coverage` steps, and step 4 runs inside `build_freight.py`, so the job redoes them whenever it runs those two steps (the first when the customs archive changed or its last run failed, the second when another step ran or its last run failed), not at every run; the other steps are not part of any scheduled job. Run them after a lane run (`build_lanes.py`) and at a release, from the repository root, in this order:

1. `.venv/bin/python -I pipeline/infrastructure/lane_ports.py --report`. It prints the threshold, the number of ports by class (rule, pair, alias, held,
   undecided), each R2 and each pair with both names and the distance, the coverage of the pair-end tonnage and of the countries before and after, the review
   entries whose code is no longer a port of the lanes, and the customs groups dropped from `k`. **The list of undecided ports is the release step**: read each one,
   then add a line to the review file (a pair, an alias or a hold, each with a sentence and no figure in it) or leave it.
2. `.venv/bin/python -I pipeline/infrastructure/lane_ports.py --apply`. It inserts the planned features at the end of `data/infrastructure/ports.geojson` and the
   `engine` arrays (an alias of the review file holds at any tonnage: the threshold is for new pages), rewrites the commodities (`k`) of the ports that an earlier run added and whose lanes changed, takes out those that no lane names any more and that the review file lets go, changes no other byte, refuses an id that exists and writes nothing when anything is wrong.
   **A main port of its country stays on the map** (the owner's rule of 30 December 2026): while a port that no lane names any more has no decision, the command writes nothing and names it. Look at the port's size on a page (the port authority, the
   statistics of the country). A main port is written by hand, with a page that names its cargo and with a note that does not end on the sentence about the lane pages, as for Helsinki; for another one, give the reason under `leave` of the review file, as for Thevenard.
   `data/freight/ports.json` has to be that of the lanes: run step 4 first after a lane run. Run it twice: the second run does nothing. Never run
   `portwatch_pairs.py --apply` after it for these ports: a new port has no `portwatch` id on purpose, and `portwatch_pairs.py` leaves such a port out (`is_lane_port`).
3. `.venv/bin/python -I pipeline/infrastructure/extract_wpi.py`, then `.venv/bin/python -I pipeline/infrastructure/wpi_limits.py`, so that the new ports are matched to the
   World Port Index (the first needs `raw/nga/UpdatedPub150.csv`; without it, it matches nothing, drops the ports that left the atlas and lists the new ones under `pending` of the meta file, which the next run with the file empties; see the section below for the three files that
   are committed together and for the counts that METHODOLOGY.md quotes and that `test_wpi.py` compares with the meta file).
4. `.venv/bin/python -I pipeline/freight/build_port_index.py`, so that `data/freight/ports.json` gives each lane port its asset (an `engine` code names the asset it is on).
5. `.venv/bin/python -I pipeline/freight/build_freight.py` (about a minute), so that `data/freight/routes.json` gives each route port that is now an asset its `assets` (the route page
   opens the same links without it, because the port index is its fallback, but the file then differs from what the annual job writes). Run it only if the lane files are
   current; otherwise leave it to the annual job, which writes that difference in its commit at the next customs release, and the file stays as it is until then (`data/freight` is one of the paths the job commits).
   When the lanes changed, `.venv/bin/python -I pipeline/freight/build_alerts.py --strict` follows: the banners take their commodities and countries from the lanes that cross their passages, and
   `test_alerts_events.py` compares the two (the annual job does it in its step `build-alerts`). Without `--strict` the program also records a run of the weekly job in `data/_status`.
6. `.venv/bin/python -I pipeline/commodities/build_coverage.py`, so that `data/coverage.json` matches the files: a new port page can turn a cell of the assets block of a
   commodity page from missing to present, and `test_governance.py` compares the file with the builder's bytes. Then, when a cell turned to present,
   `.venv/bin/python -I pipeline/commodities/build_coverage.py --raise-floor`: it adds the blocks present now to the hand-kept `pipeline/commodities/coverage_floor.json` and never
   removes one (a second run changes nothing); the annual job does not run it. Commit the floor file with the coverage file: without it `test_coverage_pace.py` fails ("the floor holds what the matrix shows")
   and the page is not protected against losing the block (see "Raising the floor" in the section "The coverage matrix").
7. Check: `node web/scripts/validate-infra.mjs`, `node web/scripts/validate-data.mjs`, `node --test web/scripts/validate-infra.test.mjs`, and
   `.venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_lane_ports.py"` and the same with `test_port_assets.py`, `test_port_index.py`, `test_wpi.py`,
   `test_portwatch_pairs.py`, `test_port_traffic_texts.py`, `test_governance.py` and `test_coverage_pace.py`.
8. **What a run still makes a person write.** `data/infrastructure/ports.geojson` (by `lane_ports.py --apply`), `data/freight/ports.json` (by `build_port_index.py`, which `build_freight.py` also runs),
   `data/freight/routes.json` (by `build_freight.py`), `data/coverage.json` (by `build_coverage.py`), `pipeline/commodities/coverage_floor.json` (raised by `build_coverage.py --raise-floor`; the section "The coverage matrix" says when it is lowered) and the three World Port Index files are written by builders and never by hand. Four texts type a value by hand and are read whole by a person:
   - `METHODOLOGY.md`, section 5, the port-traffic bullet: its sentence "Of the N ports, M have an id ... Of the K without an id, J have a row near them ..." is compared with the files
     by `test_port_traffic_texts.py`, but its clause "Of the J, H are the ports added for the lanes" is read by no test: H is the number of ports that `lane_ports.py --apply` added.
   - `METHODOLOGY.md`, section 11, the World Port Index counts (the ports with an entry and how they were matched, the doubtful, the ports without a match, the ports whose maximum
     vessel is held back): compared with the meta file by `test_wpi.py` (see the World Port Index section below, step 6).
   - `METHODOLOGY.md`, section 11, the paragraph "Ports of the lanes": its counts (the ports added by the rule, by the review table, the aliases, the ports held back, the coverage of
     the pair-end tonnage and of the countries, the ports that gained a World Port Index entry) are a record of the day that its text names, and no test reads them. Re-date them
     from the new `--report` or leave them with their date; they are not recomputed by a later run.
   - `NOTICE.md`, the World Port Index bullet: "for N ports" is typed; set it to `published` of `pipeline/cache/wpi_meta.json`, which `test_wpi.py` compares it with.

### Metallurgical coal by pair of countries (by hand, when the Queensland file or EIA's coal file is newer)

The Main flows block of the Metallurgical coal page reads `pipeline/cache/metcoal_pairs.csv`, `metcoal_ports.csv` and
`metcoal_meta.json`, which no scheduled job refreshes and no staleness entry watches. The page refuses to be built for a
customs year that the cache does not hold (`pipeline/trade/metcoal.py` raises), so a new BACI year stops the commodity
build until the cache is renewed. The page prints the dates of the two files; they come from the meta file, so that the page never prints a date the
files do not have. From the repository root, with `raw/` on disk:

1. **Queensland.** Download the workbook "Quarterly Coal Sales" of the dataset "Quarterly coal reports"
   (<https://www.data.qld.gov.au/dataset/quarterly-coal-reports>) in a browser (the site refuses scripts) and put it in
   `raw/australia/queensland-sales/coal-sales-data-2010-2026.xlsx` (the extractor reads that name: change `RAW_QLD` in
   `pipeline/trade/extract_metcoal.py` when the file is renamed). The extractor reads the dates, the credit line and the disclaimer
   from the workbook's About sheet; nothing is typed.
2. **United States.** Download <https://www.eia.gov/opendata/bulk/COAL.zip> into `raw/eia/coal/COAL.zip`. Read the site's robots file
   first; one request, no more. The zip holds no date: write the `Last-Modified` date of the file in `EIA_FILE_DATE` of
   `pipeline/trade/extract_metcoal.py` (the one constant a person must change at each download).
3. **Extract.** `.venv/bin/python -I pipeline/trade/extract_metcoal.py`. It stops when a destination is not a country of the atlas, when Queensland's
   country and port sheets differ by a tonne in 2022 or later, when EIA's destinations or districts do not add to its world row within 0.5%,
   or when a 2024 total is more than 2% from the one the page notes were written for (`GUARD_2024` in the same file). Queensland says that its data may be
   revised and EIA that the latest year is preliminary, so a smaller difference is not a stop: it is printed and written to the meta file
   (`guard_2024`). A stop beyond 2% is more likely a changed definition (a coal type or a rank that moved in the file) than a revision: the message says what to look at; if the new
   figure is right, change `GUARD_2024` and say why in the commit. With a file missing, the extractor leaves that source's rows as they are.
4. **What a refresh still makes a person write.** The tests of `test_metcoal.py` compare the dates, the years and the file name with the meta file, and keep a
   typed value only where it guards a definition (the credit line of the About sheet, `GUARD_2024`, the first year read, PCI counted with the coking coals); a new
   file therefore breaks a test only through something that must be written by hand:
   - the dates of the two files, typed in the paragraphs of `NOTICE.md` on the Queensland Government and on the EIA coal exports ("Data through to ..." and
     "Current as at ...", "file dated ...") and in the last sentence of the metallurgical coal paragraph of METHODOLOGY.md, section 10:
     `test_no_page_prints_a_date_the_files_do_not_have` fails while any of them differs from the meta file;
   - the figures that METHODOLOGY.md, section 10, types for the layer (the two totals and their numbers of countries, the 63 rows, Singapore, India, the break
     of 2022, the coverage against EIA International): `MethodologyFigures` of `test_metcoal.py` fails while one differs from the cache or from the notes of
     the page. Australia's own figure for thermal coal to India (3.78 Mt, table 41 of the Resources and Energy Quarterly) is read from the workbook in `raw/`
     when it is there; the test skips itself without it;
   - `EIA_FILE_DATE` and, when the workbook is renamed, `RAW_QLD` in `pipeline/trade/extract_metcoal.py` (steps 1 and 2), and `GUARD_2024` when the extractor stops beyond 2%.
   The cache of the export unit value carries its own dates (`file`, `last_updated`, the year range) and no text types them. The registry's `update`, `access` and `use` text of the two sources (`DATA_SOURCES.md`, the file name, the dates) is built from the meta file by
   `build_commodities.py` and replaces the text already in `data/sources.json`.
5. **Rebuild and check.** `.venv/bin/python -I pipeline/commodities/build_commodities.py`, then `.venv/bin/python -I pipeline/common/sources_table.py` and
   `.venv/bin/python -I pipeline/common/notice_lists.py` (they rewrite `DATA_SOURCES.md` and the lists of `NOTICE.md`), `node web/scripts/validate-data.mjs`, and the unit suite.
   The words that describe each source under the block ("by destination as the file gives it", "by destination country") come from the definition in
   the meta file, and the test of the definitions reads it there.
6. **Export unit value.** After step 2, `.venv/bin/python -I pipeline/trade/extract_metcoal.py --price` (with `--zip <path>` for a zip kept elsewhere), then
   `.venv/bin/python -I pipeline/prices/build_prices.py --only eia-metcoal-export-a`. The first writes only `pipeline/cache/metcoal_price.json`, the annual export unit value of metallurgical coal (series `COAL.EXPORT_PRICE.MET-TOT-TOT.A`, which the EIA titles an export price), and never the three files of step 3; the second writes the series file and the two
   index files. The EIA's definition of the average price, a note under Table 12 of the Quarterly Coal Report (the page that report links, and the address that
   `PRICE_DEFINITION` holds), is read again at each download (the report's page first, robots file read before, one request each) and `PRICE_DEFINITION` is rewritten if the
   EIA changed it. The last year is shown as estimated, because the EIA says that the most current periods are preliminary. The extractor stops when the series is
   missing, its units are not "$/short ton", its years are not consecutive or a value is not a positive number.

### Coal by type, by port and by rank (by hand, when the Department's workbook or the coal caches are newer)

The four blocks of the two coal pages ("Coal exports by type", "Thermal and metallurgical coal by pair", "Coal exported by port", "Production by rank") are one file,
`data/commodities/coal/blocks.json`, written by `build_commodities.py` from the EIA International file in `raw/` and from three tracked caches: `pipeline/cache/metcoal_*`
(the subsection above), `pipeline/cache/aus_req_coal.json` and the customs year of the thermal coal flows. The file names the years it was built from (`inputs`). The
annual job rewrites it, in its commodity build, whenever it has downloaded a newer source (the types and rank blocks stay at the last EIA International file read, for
which the job no longer asks: the EIA's site refuses the update jobs since 22 December 2026; the pairs and ports blocks follow the tracked caches as they stand);
no scheduled job reads the Department's workbook or renews the `metcoal_*` caches, and no staleness entry watches them.
From the repository root:

1. **The Department's workbook.** Download the historical data workbook of the newer edition of the Resources and Energy Quarterly in a browser (the site refuses
   scripts) into `raw/australia/disr-req/`, and write its name, address, edition and attribution line in `pipeline/trade/aus_req_lng.py` (`RAW`, `URL`, `EDITION`,
   `ATTRIBUTION`: the one place they are typed; `aus_req_coal.py` reads them there). Then `.venv/bin/python -I pipeline/trade/aus_req_lng.py` (the LNG table) and
   `.venv/bin/python -I pipeline/trade/aus_req_coal.py` (the coal blocks of the same sheet). The second stops, with one message each, when the About sheet has lost the
   attribution line, the header has a financial year, a block is missing, a coal total carries a footnote letter (a letter marks an estimate: the page would have to say
   so), a row is not in Mt, a block has not five markets or a total is below the sum of its markets; without the workbook it exits 0 and leaves the cache.
2. **The coal caches.** Renew `pipeline/cache/metcoal_*` as the subsection above says (`.venv/bin/python -I pipeline/trade/extract_metcoal.py`). A customs year that the
   caches do not hold stops the commodity build; a block that cannot be built keeps the previous `blocks.json` byte for byte, with one warning in the build's output.
3. **What a person still types.** The values below are not read from a file; each is changed by hand, in this order, when an edition or a cache changes:
   - `pipeline/trade/aus_req_lng.py`: `RAW`, `URL`, `EDITION`, `ATTRIBUTION` (step 1);
   - `pipeline/commodities/build_commodities.py`: the entry `disr-req` of the registry (its name, address, `update` text), `DISR_LICENCE`, `DISR_USE`, `DISR_ACCESS`, and the `use`
     text of `eia-coal`; the run rewrites `data/sources.json` from them, so `data/sources.json` is not edited by hand;
   - `NOTICE.md`: the bullets "Queensland Government", "EIA coal exports" and the Department's workbook (the edition and the credit line, the dates of the files);
   - `METHODOLOGY.md`: the figures of section 10 that the notes quote (the paragraph on metallurgical coal by pair types Australia's figure for thermal coal to India and the
     edition), and the sentence on the edition in the LNG paragraph;
   - the tests that pin the edition and the credit line: `test_w3a.py` and `test_fw3a.py` (the attribution line, the licence text of `disr-req`) and the date pins of
     `test_metcoal.py` (step 4 of the subsection above). `test_coal_blocks.py` and `test_aus_req_coal.py` type no figure: the first compares the file with the caches only when
     `inputs` names the years the caches give, and always checks its structure; the second builds its own workbook.
4. **Rebuild and check.** `.venv/bin/python -I pipeline/commodities/build_commodities.py` twice (the second run must change nothing), `.venv/bin/python -I pipeline/common/sources_table.py`
   and `.venv/bin/python -I pipeline/common/notice_lists.py` (they rewrite `DATA_SOURCES.md` and the lists of `NOTICE.md`), `node web/scripts/validate-data.mjs`, and the unit suite.
   `validate-data.mjs` holds the file to its rules (sources in the registry, the years of `inputs`, thermal and metallurgical coal adding up, the ranks adding up within 0.5%, no
   key `total` in the pair block).

### Proved reserves of oil and gas (by hand, once a year)

The "Reserves" table of the Crude oil and Natural gas pages reads `pipeline/cache/reserves_oil_gas.json`, which
`pipeline/commodities/read_reserves.py` writes from two saved pages of Wikipedia. No scheduled job refreshes them and
no script asks Wikipedia for anything (the reader holds no network code, and `test_reserves.py` would fail on it);
look for a newer edition once a year, when the column of the oil list names a new edition of OPEC's bulletin. When
nothing is done, the cache is in git and the pages keep their tables.
The weekly freshness check (`check-staleness.yml`) opens one issue, "Data stale: wikipedia-reserves", once the day in
`read` is more than 396 days old, and makes no request. If no newer edition is listed then, save and read the pages
again with the new `--read` date: the cache then changes, and the texts and test days that step 5 lists move with it. The cache and the two registry entries
(`wikipedia-reserves-oil`, `wikipedia-reserves-gas`) are one unit: the revision ids of the entries must equal those of the
cache (`test_crude_sources.py` and `test_reserves.py` fail when they differ). From the repository root:

1. **Save the two pages.** In a browser open "List of countries by proven oil reserves" and "List of countries by natural gas
   proven reserves" on the English Wikipedia and save each page as HTML only (not a screenshot, not a PDF). Each saved page holds its own
   revision id and the date of its last edit; note the day you saved them. Keep the files outside the repository.
2. **Read them.** `.venv/bin/python -I pipeline/commodities/read_reserves.py --from-file <oil.html> <gas.html> --read YYYY-MM-DD`
   where the date is the day the pages were saved (the reader never reads the clock). Run it twice: the second run says the cache
   is unchanged and writes nothing.
3. **What the reader refuses**, writing nothing and leaving the old cache: a table whose caption is not the one expected or states another unit
   (millions of barrels for oil, billions of cubic metres for gas); a column whose header does not start with "OPEC" (oil) or
   "U.S. EIA" (gas), or whose reference no longer names a year's edition of OPEC's bulletin (the oil year is that year less one);
   an oil column whose note no longer says that oil sands are left out (Canada's row is then a question for a person); a gas heading without a year; a page without
   its revision id; a name that is no country of the atlas and no alias of `ALIASES` (the message lists them all; an alias is typed once with its reason, and only
   where the link of the page says which country it is); a figure that says anything but a number, a dash or "N/a"; fewer than half of the previous rows; a value that
   is not positive. It lists, without refusing, each row that moved by more than three times.
4. **Look at what moved.** A change of shape (a new column, a table split in two, a caption reworded) is a refusal, not a silent change: read the page, edit the
   constants at the head of the reader (`KINDS`) only for what the page now says, and run the reader again. Read the lines of rows moved and check them against the page.
5. **Rebuild.** `.venv/bin/python -I pipeline/commodities/build_commodities.py`, then `build_profiles.py`, `build_coverage.py` and
   `build_coverage.py --raise-floor` of the same folder (each twice: the second run changes no byte). Edit by hand the two entries of
   `data/sources.json` and of `pipeline/freight/sources_crude_oil.json` (the two files hold the same objects). The `url` holds the revision id. `access` names the day the pages were read and how they were obtained ("as fetched on <day> (one request, after the site's robots file)"): write the new day; for pages saved by hand in a browser (step 1), say that instead, and change with it the words that `test_reserves.py` expects (`test_the_access_of_the_two_entries_says_how_the_pages_were_read_and_not_that_a_person_saved_them`), in both entries of both files. The
   `licence` is typed by hand from its first word to its last: read all of it against the saved page, and edit the revision id, the dates, the quoted
   words, the number of the article's reference ("reference 10" for oil, "reference 6" for gas: the reference that the column's heading cites) and
   the sentences on the publisher's own terms (what was requested and what no page read gives). The `name` holds the edition or the column's year.
   Edit the same revision ids, dates and quoted words in
   `web/scripts/licence.test.mjs`, and the day the pages were read in `pipeline/tests/test_crude_sources.py` (the test
   `test_each_entry_names_the_revision_it_was_read_at_in_its_address_and_its_text`). Edit by hand two bullets of NOTICE.md, which no builder writes:
   "Proved reserves of crude oil and natural gas" (the two revision ids and their addresses, the two dates of last edit, the day the pages were
   saved, the edition and the column's year) and "The terms of the publishers behind the two reserves tables" (the retrieval date, the column's year, and the
   answer of OPEC's site with the day it was asked, which the `licence` of the oil entry also says). Read again the section "Proved reserves of oil and gas" of
   METHODOLOGY.md, which names the edition, the years of the two tables, the retrieval date and Canada's figure. Then run
   `.venv/bin/python -I pipeline/common/sources_table.py` (it writes DATA_SOURCES.md again), `node --test web/scripts/licence.test.mjs`,
   `node --test web/scripts/status-vintages.test.mjs` (it compares the year the About window gives the gas reserves list with the year of the gas column in the cache), and
   `RESERVES_SAVED_PAGES=<the folder that holds oil.html and gas.html> .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_reserves.py"`
   (without the variable two tests are skipped: the one that compares the cache with the saved pages and the one that compares the atlas's own words with the
   articles), then the same command for `test_crude_sources.py`. The entries
   keep their closing words "(terms to be confirmed)": they are what makes them no permission for a CSV download.

### World Port Index (by hand, when a newer file is downloaded)

The "World Port Index" block of the port pages reads `data/infrastructure/wpi.json`, which is built from
`pipeline/cache/wpi_ports.csv` and `pipeline/cache/wpi_meta.json`. No scheduled job refreshes them, no staleness entry
watches them, and no script downloads the file: the publisher's site (msi.nga.mil) answered HTTP 503 to every request of 22 to 25 November 2026, its
robots file answered with its maintenance page, and the pipeline never asks it for anything. Look for a newer edition each autumn, as for
the Panama and Baltic pages. When the site is down, nothing is needed: the three files are in git and the site keeps the last block.
The cache, the meta and `wpi.json` are one unit and are committed together; the terms of the file are not settled
(`NOTICE.md`), so a change of the terms holds back all three, not `wpi.json` alone. What was done the first time: on 24 November 2026
the publisher's site was in maintenance, and the owner took the file by hand from the Internet Archive's copy, captured on 29 September
2026, of the publisher's download address (written down in the hand-over note kept under `raw/`, which is not tracked, with the file's hash, which the meta file also holds). The
file holds no date inside it, so `CAPTURED` and `CAPTURED_FROM` say which copy it is. On 30 December 2026 the publisher's page offered the file again (the button "World Port Index CSV"): the owner took it there, and it was
the same file, byte for byte. From the repository root:

1. **Read the page, then download.** In a browser open <https://msi.nga.mil/Publications/WPI> and read what it says of the
   edition, the date and the terms of use. Download the CSV into `raw/nga/UpdatedPub150.csv`, keeping the old file aside until the checks pass
   (`raw/` is not tracked). Only when the publisher's site does not answer, take the Internet Archive's copy of its download address, and
   record which you took. The file holds neither an edition nor a date inside it.
2. **Type what the page says**, in the constants at the head of `pipeline/infrastructure/extract_wpi.py`: `DOWNLOADED` (the day taken),
   `CAPTURED` and `CAPTURED_FROM` (the day the Internet Archive captured the address and the archived address, both `None` when the file
   comes from the publisher itself; with a capture date the source line of the page reads "Internet Archive copy of <day>" in place of
   "read <month>"), `EDITION` and `EDITION_PAGE` (the edition as the page states it, and its address; when `EDITION` is typed the source line of the
   page prints it in place of "read <month>"), and `TERMS_QUOTE`, `TERMS_PAGE`, `TERMS_READ_ON` and `TERMS_SCOPE` when the page states the
   terms of the file (quote the sentence, with its address and the day read). The extractor does not write the registry: change the `licence` text of the
   entry `nga-wpi` of `data/sources.json` by hand, run `.venv/bin/python -I pipeline/common/sources_table.py`, and edit the NOTICE.md bullet on the World Port Index. `Registry` and
   `Documents` of `test_wpi.py` fail while the quoted sentence, its address or the day read differ between the constants, the registry and NOTICE.md; they
   also pin the words that say the sentence is on the 2017 edition and not on the file, which are edited by the person who has read the page. Write nothing
   that the page does not say, and take nothing about what may be done with the figures from the statement on another edition.
3. **Extract.** `.venv/bin/python -I pipeline/infrastructure/extract_wpi.py`. It stops, writes nothing and leaves both cache files as they were when a
   column of the 23 it reads is missing from the header, a value is not a number or is negative, a position is off the globe, a class is unknown, a row of
   its review table is gone from the file, or a published row is of another country. It stops unless `--accept` is given when the file has fewer than
   95% of the rows of the last one, more than 5 ports fewer are published, or more than 20% of the ports kept show a figure that moved by more than 25% (a re-coded
   scale). Read its message, and its report (ports gained and lost, rows changed, the counts, the ports whose maximum vessel is held back); run it again with
   `--accept` only when the change is real. Two stops come before all the others, on their own, and `--accept` does not pass them: the file is not
   the one of the meta file and `DOWNLOADED` (or `CAPTURED`, when it is not `None`) is still the meta file's (the date of the new file was not typed;
   the message names the constant to edit); and the eight digits of `CAPTURED` are not in `CAPTURED_FROM`, or one of the two is `None` and not the
   other (the archived address says the day it was captured). Without the raw file it prints one line and does nothing.
4. **Look at what moved.** A port that fell out of the matches, a port in `doubtful` in the meta whose reason is "another row is nearer", and a promotion of the
   review table (`REVIEW`, each with a sentence written after opening the two rows, and a position check that stops the run) are to be read by a person: open the
   two rows again before keeping a promotion, and leave a match doubtful when it cannot be checked.
5. **Build and check.** `.venv/bin/python -I pipeline/infrastructure/wpi_limits.py`, then `node web/scripts/validate-data.mjs`, `node web/scripts/validate-infra.mjs`,
   `cd web && npx tsc --noEmit && npm test`, and `.venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_wpi.py"`.
6. **What a refresh still makes a person write.** The counts that METHODOLOGY.md, section 11, quotes (the ports with an entry and how they were matched, the doubtful,
   the ports without a match, the ports whose maximum vessel is held back, the doubtful ports with a nearer row, and the columns and rows of the file) and
   the figures of the paragraph on Port Hedland: `Documents` of `test_wpi.py` fails while one differs from the meta file or the data. The same test fails
   when the sentence that NOTICE.md quotes differs from `TERMS_QUOTE` and `TERMS_PAGE`, or when this section names a constant that the extractor no longer has. The registry's
   `access` text names the 23 columns by test.
7. **Commit the three files together** (`pipeline/cache/wpi_ports.csv`, `pipeline/cache/wpi_meta.json`, `data/infrastructure/wpi.json`), never one alone.

Where `raw/` does not exist (a fresh clone, the runners of GitHub), the match rule, the review table and the equality of the cache with the raw file
are not tested: those tests skip themselves, and a change to the rule is therefore proved only on a machine that has the file. The tests that run without it
check the cache, the meta file, the builder and the data file against each other.

### Place names on the map (by hand, when Natural Earth publishes a new version)

The names of the oceans, seas, bays and gulfs on the map are `data/geo/seas.json`, built by `pipeline/geo/build_seas.mjs` from Natural Earth's
marine areas 1:50m (registry entry `naturalearth-marine`); the names of the countries are read from `data/countries/index.json`, which
`pipeline/geo/build_countries.mjs` builds from the same publisher's countries file. Nothing is scheduled: no workflow, no status entry and no
staleness entry reads the files, the zip is read once by hand, and Natural Earth moves by years (the marine areas file is version 5.1.0). The
builder writes only on a machine that has the shapefile (`raw/` is not tracked); on GitHub's runners and in a fresh clone it prints one line and
leaves the tracked file as it is. When Natural Earth publishes a new version, from the repository root:

1. **Read the terms again, then copy.** Open <https://www.naturalearthdata.com/about/terms-of-use/> and the download page
   <https://www.naturalearthdata.com/downloads/50m-physical-vectors/>. Copy the sentences that `NOTICE.md` quotes (the bullet on Natural Earth) from the
   page, word for word, into `NOTICE.md` and into `pipeline/tests/fixtures/naturalearth_terms_quotations.json`, with the day you read them; change a sentence
   that the page no longer says and say nothing the page does not say. `test_naturalearth_marine.py` fails while `NOTICE.md` and the fixture differ. Save the terms
   page as HTML and run `NATURALEARTH_TERMS_PAGE=<saved page> .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_naturalearth_marine.py"`: without the
   variable the test does not compare the sentences with the page, and a sentence mistyped in both `NOTICE.md` and the fixture passes.
2. **Download the zip** of the marine areas 1:50m into `raw/naturalearth/ne_50m_marine/` and unzip it there (`raw/` is not tracked), keeping the old
   folder aside until the checks pass. Read the README in the zip.
3. **Run the builder.** `node pipeline/geo/build_seas.mjs`. It takes the version for the note of the file from `ne_50m_geography_marine_polys.VERSION.txt` and the day
   from the constant `READ_ON` at the head of the script, which you edit to the day you read the zip and the terms page. A second run changes no byte.
   It stops, writes nothing and exits 1 when a field it reads (`name`, `name_en`, `featurecla`, `scalerank`) is missing, when it would write
   fewer than 60 names, when a name holds a bracket or comes twice, when a label point is not inside its polygon at any rounding to 0.001 degree, or when the new file would hold fewer
   names than the tracked one (`--accept-fewer` overrides the last one, once you have read which names went). Read its report and compare the names with the old file; a name that changed is a
   change on the map.
4. **Rebuild the lettering if a character appeared** in a name: `node pipeline/geo/build_glyphs.mjs` (the builder of the map's glyph file, which takes its characters
   from the names; see "The glyph file of the lettering" below).
5. **Check.** `node web/scripts/validate-data.mjs` (its rules for `data/geo/seas.json` and for the country index are in `web/scripts/validate-labels.mjs`: a sea
   named like a passage of `data/freight/chokepoints.json` is refused, since the atlas draws its passages as markers), `cd web && npx tsc --noEmit && npm test`,
   `NATURALEARTH_TERMS_PAGE=<saved terms page> .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_naturalearth_marine.py"` (the same command as in step 1:
   without the variable the test does not compare the sentences with the page) and `.venv/bin/python -I pipeline/common/sources_table.py --check`.
   If the version changed, edit the `name` of the entry `naturalearth-marine` in `data/sources.json` and run `.venv/bin/python -I pipeline/common/sources_table.py`.
6. **Commit** `data/geo/seas.json` together with the glyph file if it was rebuilt, and the notice, the fixture and the registry if they changed.

When a source is down or changes shape there is no run to fail: the files are in git and the site keeps its last names. The builder never replaces
the tracked file with a smaller one without `--accept-fewer`.

**The glyph file of the lettering** (`web/public/glyphs/inter-medium/0-255.pbf`, with `LICENSE.txt` next to it). MapLibre draws the names from
signed-distance bitmaps of the characters, served by the site itself (no outside font server). `pipeline/geo/build_glyphs.mjs` builds the file from
the font Inter Medium, which is not tracked: it is the file `Inter-Medium.otf` of the Debian package `fonts-inter` (installed at
`/usr/share/fonts/opentype/inter/Inter-Medium.otf`; read the version with `dpkg -s fonts-inter`, 4.0+ds-1 when the file was built, and the file's sha256 with
`sha256sum`, `1e65171f...97ba`). Copy it to `raw/fonts/Inter-Medium.otf` (`raw/` is not tracked) and run, from the repository root,
`node pipeline/geo/build_glyphs.mjs`. The builder prints the font's own strings (copyright, licence, trademark, version): `LICENSE.txt` and the
Inter entries of `NOTICE.md` and `THIRD-PARTY-NOTICES.md` are written from them, by hand, so compare them after a new font version, and the builder
stops, writing nothing, when the font no longer states the SIL Open Font License 1.1 or when the `LICENSE.txt` in the output folder does not hold the font's copyright
line. Without the font file it prints one line and leaves the tracked file as it is, which is what GitHub's runners and a fresh clone do.

The characters are not typed: printable ASCII, and every other character found in the `name` of the rows of `data/countries/index.json`, in the names of the
point features of `data/infrastructure/*.geojson` once the places in brackets at their end are dropped (`assetLabel` of `web/src/map/labelRules.ts`), and in the
sea names of `data/geo/seas.json` in upper case. The file is therefore rebuilt only when a character appears or a name changes, and the check comes first:
`web/scripts/glyphs.test.mjs` fails ("no glyph for ...") on a name with a character the file does not hold, and says so in the run of `cd web && npm test`; the
builder itself stops on a character above U+00FF (one range file, `0-255`; a second one is not built). The same test also fails when a character leaves the
data (a name rewritten without the last use of an accented letter): its message names the character, and the way out is the same run of the builder, which
needs the font. A run changes no byte if nothing changed, and
`glyphs.test.mjs` compares the tracked file with a run to a temporary folder wherever `raw/fonts/Inter-Medium.otf` exists. The size budget of the glyph files
(`glyphs` in `web/scripts/check-size.mjs`) is checked on the built site. The font files of `dist/assets` have a budget of their own (`fonts`). Nothing is scheduled and no workflow runs the builder.

`pipeline/geo/build_glyphs.mjs` imports `fontkit` and `pbf` from `web/node_modules`; they are not dependencies of the atlas but of `mapshaper` and of
`maplibre-gl`. If an upgrade drops one the builder fails when run by hand and nothing else does; writing the protocol buffer without `pbf` is about fifteen lines.
It was written for this atlas and compared with no other glyph tool; its output was looked at, character by character, in MapLibre (a test page with every
character at 9 to 40 px on the land and the ocean colours, and a name anchored at its centre: the `top` of a glyph is written from the ascender line, because
the library's layout reads it so; written from the baseline the names sat about one em above their point).

### Port traffic: the weekly step, the first load in sittings, and `index.json`

`data/freight/port-traffic/` holds one weekly file per PortWatch port (`<port id>.json`) and `index.json`. The ports are the `portwatch`
ids of `data/infrastructure/ports.geojson`; the files come from `pipeline/freight/fetch_portwatch_port_traffic.py`, which asks the data service
for the daily rows of the ports, keeps none of them and writes only the weekly sums (NOTICE.md). The owner's rule for PortWatch
(25 November 2026) is small pieces, one request at a time, slowly; the pauses in seconds (8 to 14 between two requests) are the script's reading of
"slowly" (the chokepoint script's, imported: one place), never the owner's figure.

**The weekly step.** `update-portwatch.yml` runs the script as its second step, after the chokepoint step and before the alert banners
(`continue-on-error`, 15 minutes; the job's own limit is the sum of the limits of its steps plus 15, a test keeps it so). The step is
independent of the chokepoint step: the finish step records each source on its own, and a step that fails, or is stopped by its limit,
records a failure for `portwatch-port-traffic` alone while the chokepoint files are committed. What one run asks for, counted by the plan
itself (`--dry-run` prints it, a test ties the figures below to `portwatch_ports.py` and the script):

- the last six weeks of every port that has a file (the window, PortWatch revises its recent days) and, instead of the window, the last 52
  weeks of one quarter of the ports (the ports in their fixed order, the quarter chosen by the week: every port is read over a year once
  every four weeks, never all together);
- at most five ports without a file, each read in full (3 requests: the table holds fewer than 3,000 days of a port, a fourth request comes
  when it passes that), a port that returned no rows only in the week of its quarter;
- the requests, 18 ports at a time, in pages of 1,000 rows (a page that is full is followed by one more request, so the count is an upper
  bound of the rows; 18 is the most ports whose window of a normal week, at most 55 days, is fewer than 1,000 rows, one page, and no size
  from 1 to 20 asks for fewer requests in the worst normal week, nor on average): **25 or 26 requests** in a normal week (every port has a file, as the run of the week
  before left it, the table ends 0 to 9 days before the run and has gained one complete week since the run before; which of the two follows from
  the quarter: 173 ports do not divide by four), and
  **never more than 42**, not counting a request repeated after an error: the plan keeps to that, whatever state the files are in (a service
  that was down for weeks leaves the files late and the run asks for more days). A table that gains two or more complete weeks between two
  runs (it ended on a Saturday or earlier at the run before and ends on a Sunday or later now, PortWatch skips a week, or it is the first run
  after the files of the first load) makes the window of a full request more than one page of 1,000 rows, and the run asks for 32 or 33 requests;
  after one missed week 32 to 35, after two 34 to 35, after three 34 to 35. The run set for Wednesday 2 December 2026, for the 163 ports of
  that week (the files then ending with the week of 9 to 15 November 2026), was to ask for 23 requests if the table then ended on or before
  Saturday 28 November, 29 if it ended on Sunday 29 November or later. A run by hand came first, on 3 December at 08:23 UTC, and GitHub started the scheduled one
  that day at 20:10 UTC: the table that each read ended on Friday 27 November, and each asked for 23 (`state.requests` of the status
  entry). When the late files would need more, the ports whose files end earliest are
  read first and the others wait for the next run (the run says which); the ports without a file take what is left, each at its pages and one
  request more (the check that a port whose file ends weeks before the others is late in the service), so a run near its bound reads fewer
  than five. 42 is the figure for the pace: at 14 seconds a pause and three seconds an answer, 42 requests fill the 12 minutes after which
  the script stops asking (`RUN_LIMIT_S`), which is inside the step's 15 minutes with room for the last answer;
- the first request waits a pause as well: the chokepoint step before it asks the same host from another process, and each process keeps
  the least interval of the downloader alone. A run of the job (no option) waits one pause of 8 to 14 seconds before its first request, a
  sitting by hand does not (the person keeps the twenty minutes), and the 12 minutes count that wait.

**Time.** At the script's pace (a pause of 8 to 14 seconds before each request, the first included in a run of the job, an answer of about a
second): a normal run of 26 requests is 26 pauses, 3.5 to 6.1 minutes, 4 to 7 minutes in all; the worst run, 42 requests, is 42 pauses, 5.6 to
9.8 minutes, 6 to 12 minutes in all (the 12 minutes are the limit of the script: a run that is not done by then asks for nothing more and fails as below). The job
as a whole is a few minutes longer, and about ten minutes longer in the week of the chokepoint script's whole re-read (every fourth week). A
first-load sitting of 15 ports is 45 requests (6 to 10 minutes of pauses), one more for a port that is checked against the newest.

**What a run does with what it read.** Everything is read, then checked, then written; a port that fails a check keeps its file. A run that
gets under 90% of the rows it expects, whose table ends earlier than at the last run, that has to skip more than 10% of the ports, whose deep
pass finds the older weeks of more than a tenth of the ports changed by more than a quarter ("history revised: run `--full`"), or whose
folder would pass the size stop, is refused as a whole: nothing is written and a failure is recorded. The script never writes a file that
the site's data checks refuse (it applies the same rules before it writes; a test runs both on the same documents), and it exits 0 whatever
happens, so that the step cannot turn the job red. A step killed between the writing of a file and its move into place would leave a
`<id>.json.tmp` that the data checks refuse and a refusal discards the whole update, the chokepoint files with it: the job removes such a file
in a step of its own.

**The folder's size.** The folder may not exceed 3,500 kB (`SIZE_STOP_KB`, the owner's figure to raise: `web/scripts/check-size.mjs` budgets
the whole data folder separately). From 90% of it (3,150 kB) the summary of every run says so, as a GitHub warning in the run and in the note of
the status entry: how many kB the folder holds, how many it grows by in a week (each file gains one week a week) and in how many weeks the
stop would be reached. Raising the stop is a decision for the owner; at the stop a weekly run refuses everything and records a failure.

**When it fails.** After three weekly runs in a row (a run whose update was dropped as a whole is not counted), "Data update failing: portwatch-port-traffic" opens, with the last error of the run.
The usual ones and what to do: the service refused for its quota (the script waits 65 seconds once per page, or the delay the service names plus 5 seconds when that is
longer, and stops at a second refusal, at a delay of more than five minutes and at a wait that would end after its 12 minutes; the
downloader, for the other scripts, does the same for an HTTP 429 with the delay in its body and no header; look again next week); the service returned fewer rows than expected or the table ends earlier than before (the service is behind or
changed: read the run's log, nothing was written); some ports were skipped or "history revised" (PortWatch re-estimated its history: run
`--full` by hand for the ports it names, below); the folder would pass the size stop; the run used its twelve minutes. The files keep their
last good version, except when the failure comes while a port without a file is read in full: the weeks of the other ports are already written by then and stay, and the
entry of the source gives their number and the day that they reach. "Data update discarded by the data checks" after this step means the checks refused a file of the folder
and, with it, the chokepoint update of the same job: open the output of the checks in the issue. The entry of the source in `data/_status/updates.json` was
written by the scheduled run that GitHub started on 26 November 2026 at 02:11 UTC (it asked for 23 requests and wrote no file). While the
status file holds no entry of a source, neither the staleness check nor the About window says anything about it, and a first run that fails
shows the source in the "Data freshness" table with the badge "Retrying" (never "On time", and not stale), with the note that the last check did not complete; it turns "Check failing" at the third failed run of its own in a row (a run whose update was dropped as a whole is not counted). What a failed run
records: a failure whenever the status file already holds an entry of the source; while it holds none, the failure is printed and recorded
nowhere when some port has neither a file nor an entry of `none` (the first load is not finished), and recorded when every port is accounted
for (the first scheduled runs of a source, retrying until the third). Leave
out of your commits the entry that a sitting by hand writes. "Data stale: portwatch-port-traffic" (Mondays) means no success for more than 16
days or a latest day of data more than 21 days old.

**By hand.**

1. `.venv/bin/python -I pipeline/freight/fetch_portwatch_port_traffic.py --dry-run` prints the plan of a weekly run (the groups, the chunks, the
   requests, the minutes), and `--dry-run --backfill --max-ports 15` that of a sitting; they ask for nothing and take no lock.
2. `... --backfill --max-ports N` (N from 1 to 15, 15 when it is left out) reads the next ports that have no file, in the fixed order of the ids,
   each written as soon as its pages are in: a sitting of the first load, or the reading of a port added to `ports.geojson` (add the asset, run
   it, commit both; the weekly step would also read it, five a run). Run it in the background (several minutes). A sitting that stops short
   (the service refuses, the folder reaches the size stop) leaves the files already written: run it again. What the code enforces: a sitting is at
   most 15 ports (`--max-ports` takes 1 to 15, `--full` takes at most 15 ports), and one runs at a time (a run that asks holds a lock on a file
   of the system's temporary folder; a second copy prints one line and exits without a request). What it does not enforce: the twenty minutes
   between two sittings, which are yours to keep.
3. `... --full port955 port276` reads these ports in full again (at most 15) and replaces their files, after PortWatch has re-estimated its history
   or when a run reports a port as skipped for good. Commit the files by hand: a job never changes a week older than the 52 it reads, and the guard
   (above) would refuse such a change in a job's output.
4. After a sitting, `node web/scripts/validate-data.mjs`, `.venv/bin/python -I pipeline/common/staleness.py`, and read what the sitting printed: the ports
   that returned no rows, and how far the rounding moves the 52-week sums of each port (the rule keeps it within 0.5%; `ROUNDING OVER 0.5%` would
   be a defect).
5. A page of 1,000 rows counts as followed by more rows even when the service does not say so. A first-load port whose last week starts more than 21
   days before the newest last week (of the folder and of the sitting) is not accepted on the first read: the script asks the service for the
   rows of that port after its last day. If there are some, the first read stopped short, the file is not written and the port stays in `pending`;
   if there are none, the port really ends there in PortWatch and its file is written as it is (the sitting says so). Once the load is complete, check
   that no file ends more than 21 days before the newest (the list must be empty or hold only ports that PortWatch itself has not updated):
   `.venv/bin/python -I -c "import glob,json,datetime as d; f={p:d.date.fromisoformat(json.load(open(p))['y']) for p in glob.glob('data/freight/port-traffic/port*.json')}; n=max(f.values()); print(n, sorted(p for p,v in f.items() if (n-v).days>21))"`.

`index.json` is `{checked, none, pending}`, written by the script and checked by the validator, which asks of every `portwatch` id of the port assets a
file, an entry of `none` or an entry of `pending`, and of no id more than one of them:

- `none`: the ports that returned no rows at the last check. They have no file and `--backfill` skips them; no page shows them. The weekly run asks again
  for them, in the week of their quarter of the ports.
- `pending`: the ports not read yet. While the first load is under way it lists the ports without a file; the script takes an id out of it as it writes
  the file (after each port, so that a run that stops leaves the folder as the validator accepts it), and it is an empty list once every port has a file or is in
  `none`. It is what lets a release go out between two sittings.
- `checked`: the day of the last run that read a port in full.

A run that reads no port in full leaves `index.json` byte-identical when nothing in the folder changed.

The port page (the "Weekly port traffic" block, `PortTrafficSection.tsx`) reads `index.json` first and asks for a port's file only when the port is in
neither list: for a port in `none` or in `pending` it shows nothing. What the block shows, and the rules of the weekly sums, the pairing of the ports and
the revisions, are in METHODOLOGY.md (section 5, "Port traffic").

### Freight market digest: a build step of the PortWatch job

`pipeline/freight/build_market_now.py` writes `data/freight/market-now.json` (about 1 kB): for tankers and for dry bulk carriers, the five
passages with the most estimated cargo of that ship type over the 52 weeks that end a year back, with the vessel transits seen on AIS and PortWatch's
estimated cargo (Mt) over the last four complete weeks (28 days) and over the same four weeks 364 days earlier, the window of the alert banners,
and the change between the two in per cent, which the builder computes on the sums before rounding (the page prints it and computes none).
The method is in METHODOLOGY.md. **It uses no network and reads nothing but `data/freight/portwatch/*.json`**: no download, no request to
PortWatch, no `raw/` folder, no daily table, no `chokepoints.json`. It therefore runs on a fresh clone and on the runners of GitHub as it is
(`pipeline/bootstrap.sh` runs it after the alert banners).

**Where it is.** `update-portwatch.yml` runs it after the alert banners and before the digest of changes (`id: market`, `continue-on-error`, 5
minutes). Its place relative to the port step does not matter: it reads the chokepoint files, which the chokepoint step has written, and the port
step does not touch them. The finish step records it as source `build-market-now`, validates the file (`web/scripts/validate-freight.mjs`: the
shape only) and commits `data/freight/market-now.json` with the other paths of the job. The annual job has no step for it: it rebuilds neither
the weekly series nor anything this file holds.

**When it fails.** The step never fails the job. It refuses, keeps the previous file, records a failure of `build-market-now` and exits 0 when: a
weekly file is not the one its name says, has no `vol` block or lists of different lengths, does not start on a Monday, holds a value that is not a
finite number, is negative or has more decimals than the weekly files carry (one for a count, four for the cargo), or has a week missing or extra (the weeks are taken by date, rebuilt from `start`: a week dropped by the weekly
series would otherwise shift every later value by one week), whether or not the file would rank; fewer than five weekly files exist, or fewer than
five can be ranked; the new digest would end on a date earlier than the file published. A file that starts after the first of the 52 ranking weeks
(a passage mapped lately, which has fewer than 104 weeks) is not a refusal: it is left out of the ranking, the output names it
("left out of the ranking: <passage>.json starts on ..."), and the digest is built from the others. The file is not rewritten when its content is the same, so a week without new data
makes no commit. After three failed runs in a row (not at the first, which is the rule of the other build steps: its inputs change every week and
a short week heals with the next) "Data update failing: build-market-now" opens, with the last error (a run whose update was dropped as a whole is not counted). The usual cause is a week that PortWatch
did not deliver: look at `data/freight/portwatch` (the last `y` of each file, and the number of weeks since `start`); the next weekly run
rebuilds the digest from the files it finds.

**A failed step does not hold back the site.** The checks that run before the site is republished compare the digest with the weekly
files at the digest's own date. They skip that comparison, with the reason, when the builder would refuse a weekly file, when a file no
longer holds the digest's window, and when the record of `build-market-now` in `data/_status/updates.json` says that the step failed at its
last run (the previous digest is then kept under weekly files that the same job has rewritten, perhaps with revised values). A digest dated
after the weekly files, or a row that differs from a recount while the step's last run succeeded, still fails.

**A series that lags.** `to` is the earliest last complete week of all the files, so one series that lags holds the digest's date back for
every passage and the figures of every row are those of the earlier week, without any failure. Whenever some series end later than that date,
whether the file is rewritten or unchanged, the output of the step names the series the digest waits for ("N series end later than the digest, on ...; the
digest ends on ..., the last complete week of <passage>") and the note of its status record (`data/_status/log.jsonl`, the last line of
`build-market-now`) gives the count and the date ("unchanged; N series end later than <to> (on <date>)"), without naming any.
If a lag appears when the digest has already reached the later week, the new date would be earlier than the file published and the run is
refused (the failure above, with the same sentence in its error). What to look at: the file named as the last complete week of the digest,
in `data/freight/portwatch`: its last `y`, and whether the weekly PortWatch download of that passage was short. The digest has no source of its own in the staleness check: it follows `portwatch`, whose last day
it carries as `to`.

### Exchange rates: the weekly prices job reads the ECB once a month

`pipeline/prices/fx.py` keeps the monthly means of the European Central Bank's euro reference rates for six currencies (USD, JPY, CNY, INR, AUD, BRL) in
`pipeline/cache/fx/ecb-monthly.json` (full precision, with the number of rates behind each month) and writes `data/price-tools/fx-monthly.json` from it (five
significant digits; the price drawer reads that file when a currency is chosen). The module downloads nothing. The weekly job (`fetch_fx` in
`pipeline/prices/fetch_prices.py`) downloads `https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip` through `common/fetch.py` (the same plain
identification as every other source, a pause of 5 seconds between requests to the ECB, which is the Crawl-delay of its robots file, and a limit of two minutes for
each of two attempts) and hands the file to `fx.update_from_zip`, which writes the cache; the data file is built from it in the same block, and the job records the Last-Modified
header of the file in the cache, as the by-hand route does. The limit is read when a block of 16 KiB has arrived (`ECB_CHUNK`): a server that sends a few kB a second is stopped
a few seconds after the two minutes; one that sends a byte every few seconds is stopped only by the time limit of the step, 25 minutes, and costs `ecb-fx` alone because the rates are
read last (see "The rates come last" below). The source is `ecb-fx` in `data/sources.json` and in the freshness table of the About window ("Prices").

**When it asks.** The job computes the month the cache should hold: the month before the current UTC month. When the cache already ends at that month it records a
success, "up to date", with no request. Otherwise it downloads the file once. The ECB publishes the rates of a working day in the afternoon, and a month is complete in
the file only once a rate dated in the next month is there: the first Wednesday run of a month usually has one (and completes the month before). A run that comes before
the first rate of the new month (the 1st is a Thursday, or the ECB was closed on the 1st, as on 1 January) finds none: that is a success too, "not yet", with the cache as it
was, and the next run asks again (the Thursday run, then each Wednesday). So a month that comes on time costs one request and a slow one costs a request at each run until
it comes. A run that records "up to date" or "not yet" writes no rate file: the weekly commit does not change them.

**What it refuses** (`fx.check`), keeping the cache and the data file and recording one failure of `ecb-fx` only: a file that is not a zip with `eurofxref-hist.csv`, a
header that lacks `Date`, `USD` or one of the five other currencies, fewer than 6,500 rows, a last row (the file is newest first) that is not dated 4 January 1999, a date
twice, a value that is not a positive number, a newest rate older than the one the cache was made from, a currency with no rate in a month after its first, a month already
in the cache that has gone or has moved by more than 0.5% (an assumption: no page read says that the ECB never revises a rate). A download that is refused or times out is a
failure of `ecb-fx` as well, with the downloader's words. Whatever the rates do, the other sources of the job are recorded as they would have been: the rates are read apart from the prices, after them and in the same step of the workflow (not in `rebuild()`, which restores `data/prices`), the data file is built from the cache in the same `try` that wrote the cache (when that fails, the cache and
the data file are put back as they were), and the record of `ecb-fx` is written last. The converted series of the drawer end at the last month that has a rate. After three failed
runs in a row (the Wednesday run, the Thursday run and the next Wednesday's: each run counts, one whose update was dropped as a whole apart, so about seven days after the first) "Data update failing: ecb-fx" opens (the weekly threshold). Before the first run on GitHub the status file has no entry for `ecb-fx`: the staleness
check says nothing about it and the About window has no row for it until it has a record.

**The rates come last, and the data file heals.** `main()` fetches the Pink Sheet, the EIA daily series and the three freight sources, rebuilds `data/prices`, checks the late series and
records those sources first; only then does it read the rates, and `ecb-fx` is the last record before the job ends. A step stopped by its time limit (or a runner lost) while the rates
are read therefore leaves every other source recorded as it was; the finish action records `ecb-fx` alone as failed (`status.py interrupted` leaves a source recorded since the start
as it is). A step stopped earlier, in the freight fetch, leaves the cache and the data file of the rates as they were, and the finish action records every source not yet recorded,
`ecb-fx` included (a failure of the step, not of the ECB). The two files of the rates are written one right after the other, and put back together when the second write fails or the step
is cut there; a runner lost between the two writes (a few milliseconds) would leave the cache ahead of the data file, and the Python tests then fail (the file is no longer what the
cache gives), so the site is not republished for that run. The next run heals it, whatever the ECB answers ("up to date", "not yet", a refusal and a failed download included): when the data
file is missing, cannot be read or is not, byte for byte, what the cache gives (`fx.data_is_current()`), the job builds it again from the cache, with no request.

**The ECB may refuse GitHub's runners.** Its front is a distribution-protection service. As for the CEPII refusal (see "A site that refuses the downloader"), this is not
worked around: the source fails and, after three runs, the issue opens. The update then becomes a step done by hand: download `eurofxref-hist.zip` in a browser, then, from
the repository root,

```bash
.venv/bin/python -I pipeline/prices/fx.py --from-zip <the downloaded file> --last-modified "<the Last-Modified header, if the browser shows it>"
node web/scripts/validate-data.mjs
git add pipeline/cache/fx data/price-tools
git commit -m "data: ECB exchange rates"
git push
```

(`--read YYYY-MM-DD` gives the day the file was downloaded, the UTC day by default.) The command checks the file as the job does, writes the cache and then the data file, and
says "not yet" when the file holds no complete month after the cache's own. `fx.py --build` rebuilds the data file from the cache alone, with no file and no request. Until a
person does it, the status row of `ecb-fx` stays failing and the site keeps its last rates. The two files are committed together: the validator and a test compare the data file
with what the cache gives.

**First dates.** The cache was seeded from the file of 30 November 2026 and ends at October 2026. The first request is the first weekly run after the job that reads the ECB
is published: it finds the cache a month short, downloads the file and, when the file holds a rate of December (from 1 December on), adds November; the first Wednesday run of
January 2027 (the 6th: the 1st is a closed day) adds December. After a run, `data/_status/updates.json` holds `ecb-fx` with `data_to` the last complete month, or a failure
with the downloader's words. That first request is the one thing only a real run answers (see "Only confirmed by a real run on GitHub").

### US export inspections (the weekly step, the first load by hand)

The grain pages show the weekly inspections for export of wheat, corn, soybeans and sorghum, from the yearly files `CY<year>.csv` of the Federal Grain Inspection Service
(registry entry `usda-fgis`; METHODOLOGY, section 23, says what the counts are). `pipeline/season/fgis.py` reduces the files to three caches, `pipeline/cache/fgis_weekly.csv`,
`fgis_monthly.csv` and `fgis_meta.json`, and `pipeline/season/pace.py` builds the four pace files `data/commodities/pace/{wheat,corn,soybeans,sorghum}.json` from them alone.

**The step.** The prices job has a step `season` ("Read the season sources (US export inspections)"), after the price step and before the digest of what changed. It runs
`pipeline/season/fetch_season.py`, which runs the readers of its list `READERS` one after the other (one line today) and records each source in `data/_status/updates.json`. The
step is `continue-on-error`, has a limit of its own, and the script exits 0 whatever happens; the limit of the job is the sum of the limits of its steps plus 15 minutes (a test
checks it). A reader that fails never stops the next one. `fetch_season.py --dry-run` prints what each reader would ask for (the most requests it can make, the pause between them) and asks
for nothing. No workflow, no schedule and no input was added for it: it runs on the two runs of the week (the Wednesday evening one and the Thursday morning one).

**What it asks for.** One request, for the listing page `https://fgisonline.ams.usda.gov/ExportGrainReport/`, through `common/fetch.py` (the same plain identification as every other source, at
least three seconds between two requests, one retry after a refusal). The page gives, for each year, a "last updated" text with no time zone; the meta file keeps the text it saw when it last
read each year, and the two are compared for equality only, never converted to a date. The step then asks for the file of a year when

- the text the listing gives for a year of the cache differs from the one the meta file holds (the host rewrote the file: the current year every week it publishes, an older year when
  the host revises it); or
- the listing names a year after the cache's latest (a new calendar year: the file of the new year); a file that the host does not have yet answers 404, which is "nothing new" and not a failure.

A year of the listing that the cache does not hold (the listing goes back many years before the files the atlas reads) is never asked for. When no text changed the run is one request, writes no byte,
and records a success, "unchanged", with the figures it had. The robots file is not asked for by the step: it is asked for once, by the first load, and the host had none (an answer 404, on the two days the pages were read, as the registry entry says). The two runs of
the week are therefore one request each in most weeks, and a few more (at most the number the dry run prints) in a week the host rewrote a file. The six files read so far weigh between ten and twelve and a half megabytes each; the file of a new calendar year is small at first (it holds a few days of certificates) and grows through the year. A file is saved in a
temporary folder of the run that is gone when it ends.

**What it writes, and what it refuses.** Every file asked for is read and checked, and only when all of them passed are the three caches and the four pace files written, together: each changed file
is written next to its place under a temporary name and then moved into place, and when anything fails during the moving the files as they were are put back (a stopped step may leave a `.tmp`
file; the next run removes it). A refusal keeps all seven files byte for byte and is recorded as a failure of `usda-fgis` with its reason:

- the host refuses, resets the connection after the retry, or answers with something else than the listing (a page with no link of the form `CY<year>.csv`); the listing names a year that skips one after the cache's latest;
- the file lacks a named column, or is a web page saved as a file, or its tonnes disagree with its pounds beyond the tolerance written next to the constants of `fgis.py`;
- the file holds fewer than half the weekly rows the cache holds for the same year, or its latest Thursday is older than the cache's, or it holds a certificate dated in another calendar year than its own;
- the caches are empty (the first load has not been made);
- a write that fails (the files are put back).

Three failures in a row (the Wednesday run, the Thursday run, the next Wednesday's) open "Data update failing: usda-fgis", the weekly rule (a run whose update was dropped as a whole is not counted). A source that is not updated without failing
(the host never changes its listing text, or answers 404 for every file it lists) shows in the freshness table of the About window, in the family "Season and climate", as late when the latest
Thursday (`data_to`) is older than the limit of `pipeline/common/staleness.py`, and in the weekly staleness check.

**The first load, by hand.** Only when the caches are empty or have to be built again (a file of a year in the past that the host revised more than the step may take, a refusal that lasts):

```bash
.venv/bin/python -I pipeline/season/fgis.py --first-load --read YYYY-MM-DD     # the robots file, the listing, six files (about eight requests, five seconds apart), then the caches
.venv/bin/python -I pipeline/season/pace.py                                    # the four pace files, from the caches
node web/scripts/validate-data.mjs
```

(`--read` is the day of the reading, recorded in the meta file: no clock is read. `fgis.py --from-dir <folder>` builds the caches from files saved by hand under their names, with a `listing.html` beside
them, and asks for nothing.) The files stay under `raw/fgis/`, outside the repository, apart from what the tests read: a part of the listing page and rows cut from two of the files (`pipeline/tests/fixtures/fgis_listing.html` and `fgis_sample.csv`). The first run of the step on GitHub is the one thing only a real run answers (see "Only confirmed by a real run on GitHub").

**If the host changes its files.** A new address, a renamed column, another unit or another listing page makes the step fail each week with a reason, and the caches keep what they hold. A person reads
the pages again (the listing page and one file), then changes, by hand, the files that type what changed, and each of them is read whole by a test:

- `pipeline/season/fgis.py`: the address (`HOST`, `LISTING`, `FILE_URL`), the pattern of a link and its "last updated" text (`LISTING_PATTERN`), the names of the columns it needs (`REQUIRED`), the
  tolerances and their measures (written next to the constants), the default years of the first load;
- `data/sources.json` (the entry `usda-fgis`: the address, the licence sentences with the days the pages were read) and its mirror `pipeline/freight/sources_season.json` (the same object; a test compares them);
- `NOTICE.md` (two bullets of the entry, typed by hand; its lists are written by `.venv/bin/python -I pipeline/common/notice_lists.py`, then `--check`) and section 23 of `METHODOLOGY.md`;
- `pipeline/tests/fixtures/season_sources_quotations.json` (the sentences and addresses of the pages as read, with the day) and the test that compares them with the registry (`test_season_sources.py`), and `web/scripts/licence.test.mjs` (the licence rule applied to the entry, which says no download of these figures is offered: `node --test web/scripts/licence.test.mjs`);
- `pipeline/tests/fixtures/fgis_listing.html` (a part of the listing page, as the host answered it) and `fgis_sample.csv` (rows of two files, some of their columns), read by `test_season_fgis.py`, `test_season_step.py` (through `test_season_fgis.py`), `test_season_sources.py` and `test_fixtures_notice.py`. The count of rows of the sample is typed in `NOTICE.md` (two places), in section 23 of `METHODOLOGY.md`, in `access` of the registry entry and its mirror (then `sources_table.py` writes `DATA_SOURCES.md`) and in `PROGRESS.md` (the bullet on the pace of the season among the choices made without the owner); the count of columns is typed in the `NOTICE.md` entry of the service, in section 23, in that bullet and, as a word, in `test_season_sources.py`. `test_season_sources.py` and `test_fixtures_notice.py` compare these counts with the file; no test compares those of `PROGRESS.md`.

`DATA_SOURCES.md` is written by `.venv/bin/python -I pipeline/common/sources_table.py` from the registry (then `--check`), not by hand. The pace files are never edited by hand: `pipeline/season/pace.py` writes them from
the caches, and the guard refuses a file that got shorter. The three caches are written by `fgis.py`, never by hand. The commands run from the repository root, with their interpreter, as above. A later reader of
the season (a weather or a river source) is added by one line of `READERS` in `fetch_season.py`, an entry of its own in `data/sources.json` and its mirror, a line in `pipeline/common/staleness.py`
(`TRACKED`), in `web/src/lib/status.ts` and in the family list of `web/src/components/AboutFresh.tsx`, the source's id in the `sources:` and `steps:` of the step in `update-prices.yml` and in `JOBS` of
`pipeline/common/changes.py`, and, for a source whose files only grow, a line in the table `GROWING` of `web/scripts/guard-data.mjs`.

### Latest months of trade: the monthly customs step

A step of the annual job (`update-annual.yml`, "Read the monthly customs statistics", after the update of the other sources and before the digest
of what changed) reads Eurostat's monthly imports and the US Census Bureau's monthly export and import files again and rebuilds
`data/freight/lanes-monthly`. It is not a workflow of its own and has no cron
line: it runs where the job runs, the 15th at 22:17 UTC (GitHub may start it on the 16th, or later still: it has started scheduled jobs up to 24 hours 53 minutes after their set times). A month that
Eurostat publishes after the run is read at the next one. The first scheduled reading is the run of the 15th that follows the step's arrival on
`main`; the step ran once before it, in a run started by hand (`PROGRESS.md`, "After the publication, the monthly job", gives the day).

**What it reads, and from where.** From the US Census Bureau, the monthly files that the section "Latest months of trade: the US Census Bureau's
monthly export files and import files" describes below. From Eurostat, Comext, dataset DS-045409, through the dissemination API of `ec.europa.eu`,
with no account and no key: one
request for each code of the groups in scope (`monthly_codes.py`, `scope()`), with every reporter (the Union as a bloc, and the member states that
are the destination of a lane of the group) and every partner, for the whole window from the first month of the cache. The dataset revises what it
published, so the window is read again in full each time and replaces the rows of that code, and of no other. Every request goes through
`pipeline/common/fetch.py` at least 3 seconds after the previous one, one at a time, with two attempts and the downloader's client name (no
project name, no address); the robots file of the host is read first and a path it disallows is not requested.

**How many requests.** The plan counts them, so no number is written here: `.venv/bin/python -I pipeline/trade/update_monthly_trade.py --dry-run`
prints the count (one request for each code, after the robots file), the pause, the earliest end and the codes; it asks for nothing and writes
nothing. A refresh asks for every code of the groups in scope; the first load of the codes that the cache lacks is `fetch_comext.py --only-missing`
(see "CEPII BACI" above). A code that answers with no value in the base year is asked once more as its heading, where the heading holds no code
outside the group, and the plan does not count those retries (at most `MAX_RETRIES`). The step stops asking after 30 minutes, and the codes it
did not ask keep their rows; the step's own limit in the workflow is 40.

**What the checks refuse.** Each answer goes through the checks of `fetch_comext.py` before it replaces the rows of its code; each threshold is an
assumption of the atlas, named at the top of that file. A code that fails one keeps its previous rows and the others are replaced:
- shape: an answer that is not the JSON-stat table that was asked for (the dimensions, the sizes, the product, the unit, a date in `updated`);
- empty: a code that had values and answers none;
- behind: an answer whose latest month with a value is earlier than the cache's (the source is behind, or lost months);
- fewer series: an answer that has lost more than a tenth of the series of the cache that are of a few kilotonnes or more;
- unit trap: a total over the months that both readings hold that changed by more than a factor of two either way (a unit read wrong is a factor of
  10, 100 or 1,000);
- base year: an answer with no value in the base year of the lane file of its group.
The host is stopped for the run, and nothing more is asked, by an answer of HTTP 403 or 429 (the site refuses the client: it is not worked around), by a robots file that
disallows the path or cannot be read, and by three codes in a row that were not accepted. The step records the failure of `customs-comext` with a
short message that names the first code and its check, how many of the planned codes were read, how many more were refused and how many were not asked, and **returns 0**: the job stays
green, and "Data update failing: customs-comext" opens after two failed runs in a row (a run whose update was dropped as a whole is not counted). The failure is recorded after the build, so `data_to` and `records` say what the tree holds: they move with the codes that passed (and stay where they were when a failed build set the reading aside).

**The build.** When the cache changed, or when the last build failed, the step copies `data/freight/lanes-monthly` and
`pipeline/cache/monthly_trade_checks.json` aside, runs `build_lanes_monthly.py`, then `node web/scripts/validate-freight.mjs`, then `node web/scripts/guard-data.mjs data/freight/lanes-monthly` (the step runs the
before-and-after guard on its own files before the finish action does, with the `DATA_GUARD` setting that the finish step has); if any of them fails it puts the copies back, one file at a time, each through a temporary file and a replacement, and records the failure
of `build-customs-monthly` (an issue at once, as for every build step). `validate-freight.mjs` refuses a file of the folder over 250,000 bytes
(`MAX_FILE_BYTES`: the number is an assumption of the Atlas, written where it is defined, with the size of the largest file on the day it was measured). The day a file reaches that size the validator refuses it, the step puts its build back and records the failure of
`build-customs-monthly`, with the readings of the two sources set aside, and it does so at every run until the file is under the ceiling again. A person looks first
at why the file grew: a file gains one month of values at a run, so a fault of the build is likelier than growth. If the growth is real, the person raises
`MAX_FILE_BYTES` in `web/scripts/validate-freight.mjs`, with the size beside it, commits the new ceiling and starts the job by hand. The step also puts back the four
files of the two caches (`monthly_comext.csv.gz` and its meta, `monthly_census.csv.gz` and its meta), each to the bytes it had before the step wrote
it, so that the tree after a failed build is the tree before the step and the rebuild check passes on it; the finish action commits nothing but the
status files. The two sources are recorded as ones that answered (`last_success` is the day of the run, no failure is counted for them, so no issue
"failing" opens on their account), with the end of the data of the cache that is in the tree and `state.set_aside`, the day of the reading that was set
aside; the next success of the source takes the mark off. A reading that had got only a part is not recorded so (it stays one failure, with the records and the latest month of the cache in the tree). The next run reads again and builds again, even if the reading is the same bytes as the
cache. A step stopped by the limit of the workflow leaves the tree it found: the first SIGINT or SIGTERM is turned into an exception that puts the monthly files,
the comparison file and the four cache files back, one file at a time, each through a temporary file and a replacement; a later signal does nothing, so it
cannot cut the put-back short, and a stop while the copies are being taken changes nothing. The builder writes each of its files the same way (whole,
through a temporary file whose name does not end in `.json`, the index last), so that a stop at any point leaves every `.json` file whole. A stopped step
records nothing itself: the sources it began and did not end (`customs-comext`, `customs-census` and `build-customs-monthly`) are recorded as failed by the finish action,
and the next run reads and builds again. A step ended by a SIGKILL, which cannot be caught, between two replacements leaves files that are each whole, and rows newer than
their meta, which the next run reads again. A SIGKILL in the builder can also leave the monthly folder with groups of the new reading and groups of the old one, beside
the new caches: the data checks accept that and the rebuild check does not, until the next monthly run builds again (the failure recorded for `build-customs-monthly`
makes it build), and a temporary file left in the folder is removed by that build. Rebuild by hand with
`build_lanes_monthly.py`, which needs no network. The cache is a gzip file written with no time
stamp and sorted rows, so that an unchanged reading is the same bytes; a refresh rewrites it, and each rewrite adds the size of the file (`ls -l`
gives it) to the repository's history: accepted, and stated here.

**When `build-customs-monthly` fails.** The issue "Data update failing: build-customs-monthly" opens at the first failure, with the message of the
step: `builder exit <n>: <last line>` (the builder refused a group or a file), `validate-freight.mjs exit 1: <first error>` (the monthly files
failed their own validation: the first error it lists, never a warning, which it prints after the errors), `guard-data.mjs exit 1: <first finding>`
(the guard refused a move of the files: see "What a refusal by the checks of the finish action costs" below), or `... timed out after <n> s`, each followed by "the new reading is set aside". Nothing is broken on the site: the
monthly files and the caches are the ones of the last good run, and `data_to` of `customs-comext` and `customs-census` in
`data/_status/updates.json` stays on the month they hold. The next run reads the sources again and builds again. When it fails a second time with
the same message, the reading is the cause, not a hiccup: look at the message of the first run and at `data/_status/log.jsonl` (the lines of
`build-customs-monthly`), then rebuild from the answers by hand on a machine with the repository's environment, where the failure shows in full.
Write the answers into the caches with the readers, which do not build: `.venv/bin/python -I pipeline/trade/fetch_comext.py --live --groups <group>`
(or `--from-file <folder>` for answers saved as `<folder>/<code>.json`) and, for the Census files, `fetch_census_monthly.py --live` (or `--from-zip <file>`).
Then `.venv/bin/python -I pipeline/freight/build_lanes_monthly.py` and `node web/scripts/validate-freight.mjs data` print the error. Do not use
`update_monthly_trade.py --from-file <folder>` for this: it runs the whole step, puts the four caches back when its build fails, as a run of the job does,
and prints one line of the failure (the last of the builder, the first of the two node scripts), so a builder run afterwards is on the old caches and shows nothing. Correct the cause (a code that moved in the source's nomenclature, a layout the reader refuses, a file that lost a lane series) and commit `pipeline/cache` and
`data/freight/lanes-monthly` together: a cache committed without the files built from it makes the rebuild check fail.

**The band and the groups outside it.** The band of the comparison with the yearly flows is derived again at each build, from the pairs of that
build, and the member states revise the months of the base year (the Census Bureau posts the file of December of the base year again at its annual
revision, and each reading takes them again), so a scheduled reading can move a group across the limit of the band. That never fails the build or a test:
`pipeline/cache/monthly_trade_checks.json` gives a group outside the band, or without a ratio, the reason of its row in `EXCEPTIONS`
(`pipeline/trade/monthly_codes.py`) when the table has one (`"named": true`), and otherwise the general statement for its side of the band
(`"named": false`), which says what was compared and that the atlas does not establish why. The builder prints the groups that carry the general
statement at the end of its run, and the note of the success of `build-customs-monthly` in `data/_status/log.jsonl` (and `state.unnamed` of that source in
`data/_status/updates.json`) names them. They are in those two files only: the build succeeded, so no issue opens, and `data/_status/changes.json` leaves
out the `build-` sources. When a note names a group, look at the pair ratios of that group in the checks file: a ratio of a factor of
10, 100 or 1,000 against the yearly flow is a unit or a code read wrong, and the reading is to be corrected by hand (see "Reading a code again by
hand"). When the ratios are of the order of the others, nothing is wrong with the reading; add a row to `EXCEPTIONS` (the source, `"group"`, the group, a
sentence that names the fact read and claims no cause) only to say more than the general statement does, and rebuild with `build_lanes_monthly.py`. A row
of the table must name a group of the scope of its source and types no figure of the data (a figure typed in a reason goes stale with the next reading or the next base
year); the checks hold nothing more than that about the table. A row for a group that is inside the band is no failure but is stale: remove it. The Census Bureau's
exports and imports share one band, so a group of either flow is inside or outside the same limits. A pair is tested when the larger of its two sides reaches `PAIR_KT`;
a pair that "is not in the atlas's extract" is one that the extract leaves out because it holds under 1,000 tonnes and under USD 1 million of its group and year; it is not
a pair without trade (METHODOLOGY, "The band and the exceptions").

**When the base year moves.** The base year is the `y` of each lane file, and no reader holds it: `fetch_comext.base_years`, `monthly_codes.census_base_years` and
`fetch_comtrade.base_year` read it from the lane files, so a refresh of CEPII BACI that moves it changes nothing in a reader. What each reader holds as a constant is
the first month of its window, `WINDOW_FROM` in `fetch_comext.py`, in `fetch_census_monthly.py` and in `fetch_comtrade.py`, never derived from the base year; a new base year
needs no edit while each window begins no later than the first month of the new year, and a base year that fell before the first month of a window needs that window moved
first and its codes read again (`fetch_comext.py --live --groups <group>`, a sitting of `fetch_comtrade.py --by-hand`, `fetch_census_monthly.py --load`). The thresholds
that decide which groups are read (`MIN_LANES`, `MIN_LANES_US`, `MIN_LANES_IND` in `pipeline/trade/monthly_codes.py`) are applied again to the new lane files, so a group can
enter or leave a scope at the same time (see "the cache of the monthly reading" above for the first load of a group that enters). The steps, in order:

1. `.venv/bin/python pipeline/annual/update_annual.py --only baci` rebuilds the lane files and then `build-customs-monthly` (`build_lanes_monthly.py`) from the caches as they
   are, and puts the previous monthly files back if the step fails. Eurostat's and UN Comtrade's base-year figures are the twelve months of the new year in their caches, so those
   series are rebuilt with no new reading. The Bureau's base-year figures are those of the file of December of the new base year, whose year-to-date fields give the
   calendar year as the Bureau declares it.
2. That file is read as a month of the window long before it is a base year, without the base-year sums, and the reader finds it current and does not ask for it again. Until it
   is read for the base year, the builder leaves the groups that only the Bureau's files speak for out of the monthly files, and the build goes on: `census` and
   `census_imports` in `pipeline/cache/monthly_trade_checks.json` give each such group with the reason "the cache holds no figure of the file of December for the base year" and
   the year, and `git status` shows its monthly file deleted. Read that list before committing.
3. To bring them back, download `EXDB<yy>12.ZIP` and `IMDB<yy>12.ZIP` of the new base year by hand (the addresses are in the reader: `FILE_URL` and `IMPORT_FILE_URL`) into a
   folder outside the repository, note the `Last-Modified` header of each, and read each with
   `.venv/bin/python -I pipeline/trade/fetch_census_monthly.py --from-zip <folder>/EXDB<yy>12.ZIP --last-modified "<the header>"` (and the same for `IMDB<yy>12.ZIP`): the
   reader marks the file as a base file and keeps the year's sums. A scheduled run reads that file again by itself only when the Bureau posts it again, as it does after its
   annual revision.
4. Nothing is scheduled for UN Comtrade: the series of India are rebuilt in step 5 from the months of the new year that the cache holds, a month the cache lacks is "no figure",
   and the next sitting by hand reads each group against the new base year (a group is replaced only when each of its codes has a value in that year).
5. `.venv/bin/python -I pipeline/freight/build_lanes_monthly.py`, then `node web/scripts/validate-freight.mjs data`, then `git add pipeline/cache data DATA_SOURCES.md pipeline/freight/QA_routes.md pipeline/commodities/QA.md`. The test
   `test_a_rebuild_for_a_new_base_year_of_the_lane_files_passes_the_guard` holds that the guard lets `base` move; `validate-freight.mjs` fails a commit whose monthly files
   keep the old `base`.

Nothing is committed before step 5. Between steps 1 and 3 the monthly files lack the groups that only the Census Bureau's files speak for, so the tests that hold the
United States' series fail on that tree and the checks would refuse the site. The scheduled job never makes that state: it only checks CEPII BACI
(`update_annual.py --baci-check-only`), and a base year moves by hand.

A group that the new base year puts outside the band of the comparison with the yearly flows is not a failure: see "The band and the groups outside it" above.

**What the pages show when a month is revised or missing.** A revised month replaces the earlier figure with no trace (the guard does not refuse a revised value). A month with no
figure is `null` in the series; it adds nothing to a sum and is never a zero. The page prints the sum of the months that have a figure with the number of its twelve
months that have a figure under it where fewer than twelve do (in the table of a commodity page without the word "months"), and "none recorded" where no month has one, with no
count under it in that table (a volume that the atlas converts says "no figure" there, because a month can lack a density while the Bureau recorded a quantity). A reporter's `to` is the latest month it reported (see METHODOLOGY, "The latest month of a reporter"), so a series can end before it and
the months after its end are months with no figure; the validator accepts a series shorter than the window of its reporter and refuses one that is longer.

**When the source is late.** `pipeline/common/staleness.py` and `web/src/lib/status.ts` date the source by the kind `month-lag4`: the row is
late from 00:00 UTC of the 18th of the fourth month after the latest month, one month later than the other monthly series (`month`, for series that
are read every week: late from 00:00 UTC of the 25th of the second month after the latest month, which is the 15th plus `WEEKLY_READ_DAYS`, the seven days that a
month posted just after a weekly read waits for the next one, plus the same `READ_MARGIN_DAYS`; the issue says "the month after it should have been published by the 15th of <month> and read by the 25th", and the row of the table
"A newer month should have been published by the 15th of <month> and read by the 25th": the check that was made on the 15th called a series late that had been
read the week before with its latest month and was read with the next month two days later). Eurostat publishes a month's figures well after the month ends and the job reads on the 15th,
so month M is on the site from the run of the 15th of M+2 or of M+3. The job is scheduled for 22:17 UTC on the 15th, and the new month is on the site only
after the job's commit and the publication that follows it, so the source is on time through the 15th, the 16th and the 17th: `READ_MARGIN_DAYS`, an Atlas assumption
defined in both files, is the three days from 00:00 UTC of the 15th that the job has to read the source and republish the site. GitHub starts scheduled jobs of this
repository many hours after their set times, and a job that starts that late ends close to 00:00 UTC of the 17th: the margin is wide enough that the row of a source
that was read in time does not say otherwise meanwhile. The weekly check (Mondays at 13:37 UTC)
on a Monday that is the 15th comes before the reading and must not call the source late; on a Monday that is the 16th it comes 15 hours 20 minutes after the
scheduled start of the job, and on a Monday that is the 17th it comes 39 hours 20 minutes after the scheduled start of the job; neither calls it late. The 18th at 00:00 UTC is 49 hours 43 minutes after the scheduled start of the job, and a check on a
Monday that is the 18th comes 63 hours 20 minutes after the scheduled start of the job: if the job has not committed by then, the check would call the source late, "Data stale: <source>"
would open, and it would close at the next weekly check that finds the source read. If the job started so late that the site is republished after 00:00 UTC of the
18th, the row of the table would say "A newer month should have been published by now." from that moment until the publication that follows the job's commit, and would
then show the month that was read. That needs a start more than 44 hours 58 minutes late even if the job ran to its limit of 285 minutes; the late starts seen so far,
up to 24 hours 53 minutes after the set time, stay inside that bound (`PROGRESS.md`, "Known limits", gives the weeks and the
delays). A second kind, `month-lag3`, exists for a source that is read a month sooner (the Census Bureau's files) and is late from the 18th as well.
One table of cases, `pipeline/tests/fixtures/month_lag_cases.json`, which holds the 15th, the 16th, the 17th and the 18th for each kind and the Mondays that are the 15th, the 16th, the 17th and the 18th, is read by `test_update_jobs.py` for the
first file and by `status-freshness.test.mjs` for the second, so that the two never disagree.

**What a refusal by the checks of the finish action costs.** `validate-data.mjs` and `guard-data.mjs` run after the step, in the finish action.
(A data job installs none of the site's packages: its `validate-data.mjs` cannot read the country outlines and skips one check, that a point of
the infrastructure layer lies inside its country, with a warning. The checks before a publication install them and run it.)
If either refuses a file, the action discards every path the job owns (`data/commodities`, `data/freight`, `data/prices`, `pipeline/cache`, ...) and
records a failure for every source of the job: the update of the other sources of the run goes with it, and one issue, "Data update discarded by
the data checks", opens. Those failures are counted apart (`discards`): they do not count towards the "Data update failing" issue of a source. That is what happens
today for any file refused there (the port step of the weekly job is the precedent), and it is why the update step before this one has each source
judged by itself ("The monthly job takes its sources one at a time") and why the monthly step validates its own files first, runs the same guard on its own
files (`guard-data.mjs data/freight/lanes-monthly`, with the same `DATA_GUARD` as the finish step), and puts the previous files back when either refuses: the
finish action should never meet a file of this step that the step itself would refuse. The guard's rule for the monthly files holds the lane series, the first
month and the last month (see "The before-and-after guard"); a refusal by the step is the failure of `build-customs-monthly`, with the first finding in its
message, and nothing else of the job is touched. A real move the guard refuses is accepted by running the workflow by hand with "accept large moves", which sets
`DATA_GUARD=off` for the update step, for this step and for the finish step: the box accepts every finding of the guard at once, those of the other sources of
the run too, so read the list of findings in the log first.

**Reading a code again by hand.** From a machine with the repository's environment, one request at a time and slowly:
`.venv/bin/python -I pipeline/trade/fetch_comext.py --live --groups <group>` reads the codes of a group again (`--dry-run` shows what it would
ask), then `.venv/bin/python -I pipeline/freight/build_lanes_monthly.py` and `node web/scripts/validate-freight.mjs`, then commit
`pipeline/cache` and `data/freight/lanes-monthly`. `update_monthly_trade.py --from-file <folder>` runs the step on answers saved as
`<folder>/<code>.json`, with no request and no status recorded.

**The first reading on a runner.** The step first ran on a GitHub runner in a run of `update-annual.yml` started by hand ("Run workflow") after the
step reached `main`: Eurostat answered for every code, and no file of the Bureau was newer than those read, so none was downloaded (`PROGRESS.md`,
"After the publication, the monthly job", gives the day and the figures). A run that downloads files of the Bureau had not been seen on a runner
at the time of that first run: after the first one that does, read `customs-comext`, `customs-census` and `build-customs-monthly` in
`data/_status/updates.json` and the log of the step. A refusal by the site (403, 429) ends the host for the run and is recorded: it is not worked
around, and the source then becomes a step done by hand.

### Latest months of trade: the US Census Bureau's monthly export files and import files (by hand, a sitting)

`pipeline/trade/fetch_census_monthly.py` reads the Bureau's monthly files of merchandise exports (`EXDB<yy><mm>.ZIP`, no key) and of merchandise imports
(`IMDB<yy><mm>.ZIP`, no key) into a tracked cache of the atlas's own sums by group, country and month, in whole kilograms, and the sums of the base year
(`pipeline/cache/monthly_census.csv.gz`, whose column `f` is `X` for an export and `M` for an import, and `monthly_census_meta.json`). `--flow exports|imports|both`
(default: exports, as before) says which files `--live`, `--load` and `--dry-run` ask for; the step of the job asks for both.
The first load is a sitting by hand (`--load`); after it the monthly customs step of the annual job (`update_monthly_trade.py`, source `customs-census`) keeps the cache up,
with no new workflow and no new cron line.

- **The first load.** `--load` is `--live` with every file the cache lacks: the files of the window and the file of December of each base year (the lane files' year;
  its year-to-date fields give the base year as the Bureau declares it, and none of its months is kept). The cache and its meta are written after each file that was
  read, so a load that is stopped (a refusal, the disk, the machine) is started again with the same command and asks for nothing it has: a second `--load` makes the HEAD
  requests only. Use `--workdir` for a folder outside the tree (the default is a temporary folder, removed at the end); the ZIP is deleted as soon as it was read and
  none is ever kept. The groups read are the output of a rule on the lane files (`monthly_codes.census_scope`: the groups with at least `MIN_LANES_US` main lanes that
  start in the United States, with a code in kilograms or tonnes, a code in the file for each prefix and no code in another unit); a group with a code in another unit
  is not read (`census_unbuilt` says which units: barrels and cubic metres are a volume, content kilograms and grams are not net mass). The run prints a table of its requests (status, size, seconds) and the free disk before each file. The exports of crude oil, LNG and LPG are also read, in the file's own unit (`monthly_codes.census_volume_plan`), and the builder converts those of the groups it publishes (`PUBLISHED_VOLUME_GROUPS` of `monthly_codes.py`: crude oil and LNG) to tonnes as an "Atlas estimate", and leaves LPG out of the monthly files with the reason it states in the comparison file (METHODOLOGY, "Volume units"): a file read before they were asked for is read again for them by a hand reading (`--live` or `--load`, status `volume`), not by the monthly step of the job, so the first load of a tree whose cache has no volume rows asks for every file once more, and the month a step reads is read with them.
- **Leaving a volume group out of the files.** `PUBLISHED_VOLUME_GROUPS` in `pipeline/trade/monthly_codes.py` (beside `PUBLISHED_REPORTERS`) names the volume groups whose series `build_lanes_monthly.py` writes (crude oil and LNG); a group it does not name is left out of the builder's scope, with its reason (`VOLUME_NOT_PUBLISHED`, else a general one) in the comparison file, while the reader (`census_volume_plan`) goes on reading all three, so no file has to be read again to name a group. LPG is left out because one of its codes has the vessel rows that give a density in a few months of the window only (METHODOLOGY, "Volume units"); add it to the list when `monthly_codes.MIN_VESSEL_ROWS` is met in every month for every code of the group, and rebuild.
- **Domestic exports only.** The Bureau marks each export record as a domestic export (`DF` 1) or a foreign export (`DF` 2, goods of foreign origin that leave again). The reader adds only the domestic exports, to the months, to the base year, to the volume groups and to their vessel rows; the foreign exports are totalled apart by group and kept in the file's meta (`foreign`, `foreign_volume`, and for the file of December `year_foreign`, `year_foreign_volume`). For a group whose foreign exports are at least 1 % of the Bureau's exports of the base year (`FOREIGN_SHARE` in `build_lanes_monthly.py`) the builder writes the two totals of the base year, to all destinations, in the monthly file (`foreign` on the reporter of the United States' exports: `b` the foreign exports, `d` the domestic ones, in thousand tonnes). They come from `year_foreign` of the file of December and from the cache's base-year rows, so they move only when that file is read again, and no reading of their own is needed. A mark that is neither 1 nor 2 refuses the file. A file of exports whose meta lacks `domestic` was read when both kinds were added: a hand reading (`--live` or `--load`, status `domestic`) reads it again after the files the cache lacks and the files posted again, oldest first with the files of status `volume`, four files a run, and the monthly step of the job does not (it reads the files it reads anyway, which carry the mark). The imports have no such mark and are not read again. A cache that still holds an export file without the mark gives no export series of the United States: the builder leaves the groups out with that reason, lists the files in the comparison file (`census.not_domestic`) and succeeds, the note of the success of `build-customs-monthly` and `state.not_domestic` of that source name them, and the guard of the finish action keeps the previous series (it refuses a series that disappears); read the files again by hand.
- **The imports.** The import file is another layout, not the exports': `IMP_DETL.txt` has records of a different length, the commodity is a ten-digit code of the
  Harmonized Tariff Schedule (not Schedule B), the country is the country of origin, and each record has the quantity of general imports and the quantity of imports
  for consumption. The reader takes the layout from `IMP_DETL.STR` inside each ZIP and refuses the file when it does not give the positions `IMPORT_FIELDS` names
  (`fetch_census_monthly.py` prints them in its docstring); the positions of the exports are never assumed for it. The quantity read is the first quantity of
  general imports (`GEN_QY1`), not of imports for consumption (`CON_QY1`): an assumption of the atlas, listed in PROGRESS.md for the owner. The units are the ones of the
  import file's own `CONCORD.txt`, kept in `pipeline/cache/census_hts.csv` (the Tariff Schedule's codes and units differ from Schedule B's); KG and T only, every other unit
  is left out and counted. The Bureau's country codes of the two files differ in a few codes, so `census_country_iso.csv` is the union of both. The base year of the imports
  is read from the year-to-date fields of `IMDB<yy>12.ZIP` of the base year, as for the exports. One run asks the robots file and the listing once, then the HEADs and the
  downloads of the exports and then those of the imports; the limit of downloads is the limit of each flow, and the time of the step is shared by the two.
- **Revisions, four files a run, `stale`.** Each run asks a HEAD of every file of the window and of the file of December. A file whose `Last-Modified` is not the recorded
  one is read again, at most four files of each flow a run (`MAX_DOWNLOADS`), the newest month first; the files posted again that a run does not read are listed in `stale` in the
  meta, their months keep the figures of the file read before, and the group file says so on the lane page (the source line gives "figures of the file read on" the
  date). The next run reads the next four. After the Bureau's annual revision the window is read again over several runs. The Bureau was seen posting again
  every file of the year with a release: if it does so with each release, a run reads the new month and three files posted again for each flow, and the list
  stays as long as the releases of the year go on (at most the months of the year so far less four), then shrinks by four a run after the last release of the
  year. A model of twelve runs that also has the Bureau post again, in June, the twelve months of the year before (an assumption, not an observation) adds
  those twelve to the list, and they are never read while newer files of the current year are posted again: with four downloads a flow the list holds 2 to 8
  months of each flow until the spring and then 12 to 17 (with six downloads a flow, 0 to 6 and then 9 to 12; with eight, 0 to 4 and then 2 to 8), so it does not clear. The page says so for the months that wait ("figures of the file read on" a date), which stays true. Four files a run is what the time of the step allows
  with room to spare at the speed of the first load, which is not known for a runner: the run started by hand on 4 December 2026 had no file to
  download, and the log of the first run that downloads one shows it.
- **The step of the job.** `update_monthly_trade.py` reads the files of the Census after Comext, in the same step and under the same time (`READ_MINUTES`): a HEAD pass of
  about as many requests as the two windows have files, three seconds apart, then at most four downloads of each flow; a file that gets a 404 is asked for once more ("A file that gets a
  404", below). `customs-census` is recorded for the step (a success when no file was
  refused and the host answered; its state names the files read, the files still `stale` and the files asked for twice, `asked_twice`), alerts after two failed runs (one whose update was dropped as a whole is not counted) and is judged late from the 18th of the third month
  after its latest month. `--dry-run` prints its plan. The finish action's `sources` and `steps` lists name it; `build-customs-monthly` rebuilds the files when either cache changed.
  On a runner the downloads take as long as the runner's link makes them: the log of a run that downloads shows it (the run started by hand on
  4 December 2026 had none to make).

- **The plan.** `.venv/bin/python -I pipeline/trade/fetch_census_monthly.py --dry-run --latest YYYY-MM` prints the requests and asks for nothing: the robots file
  of the host (once), the listing page `https://www.census.gov/foreign-trade/data/dataproducts.html` (once: the files it links name the latest month; a link inside
  an HTML comment is a month not posted yet), a HEAD of each file from the first month of the window to that month for its `Last-Modified`, and at most
  `--max-downloads` downloads (`--only YYYY-MM` for one). Every request goes through `pipeline/common/fetch.py`, at least three seconds after the one before it,
  with two attempts, one at a time, with the helper's own client name. The robots file and the listing page are read through the downloader and the paths
  are checked with `urllib.robotparser`; an answer to the robots file other than 200 or 404 stops the host, as does an answer of 403 or 429 to any request, and
  three files in a row that were refused or failed, not counting a 404 for a file that the host has (the next point).
- **A file that gets a 404.** On 30 December 2026 the host answered 404 and 200 in turn for the same file. A file that the listing page names, or that the cache has read
  before, and that gets a 404 is therefore asked for once more in the same run, with the same pause: after the other HEADs of its flow, or after its other downloads, the newest months
  first, at most ten in each pass (`MAX_SECOND_REQUESTS`). Such a 404 is not one of the three failures in a row, so the run goes on to its end however many files get one. A file
  that still fails keeps the figures read before, and the run is recorded as a failure of `customs-census` whose message says how many files were asked for twice. A second
  request often gets the answer of the first: on that day the cache in front of the site (`cf-cache-status: HIT`) had held the 404 of twenty files for three minutes to more than
  sixteen hours. While that lasts a run reads the files that answer, "Data update failing: customs-census" stays open, and the repair is the Bureau's to make.
- **A file.** `--live` downloads a ZIP into a temporary folder (never the tree), reads its members by streaming, and deletes it as soon as it was read
  (whatever came of the reading). The disk is checked before each file and a file is not asked for under three gigabytes free. The layout is read from the
  `.STR` inside the ZIP and checked against the positions the reader uses; the file is refused when it is not a ZIP, has no `EXP_DETL.txt` (`IMP_DETL.txt` for imports), has a layout that
  differs, has rows of another month, has a unit table for the codes of the crosswalk that is not the previous file's (exports), has a code that the tracked
  table of imports has with another unit (imports: see below), or has under half the previous month's rows. A refused file keeps the rows the cache had and the others are read. The files the cache lacks are read first (oldest first), then the files whose
  `Last-Modified` is not the recorded one (newest first): the Bureau posts a file again after its annual revision.
- **The reference tables.** `pipeline/cache/census_schedule_b.csv` (the ten-digit codes of the groups with their units, from `CONCORD.txt`) and
  `pipeline/cache/census_hts.csv` (the same for the imports, from the import file's `CONCORD.txt`; `--write-reference <ZIP> --flow imports` writes it),
  `pipeline/cache/census_country_iso.csv` (the Bureau's country codes with the atlas's ISO3, from `COUNTRY.txt`) and `pipeline/cache/census_reference_meta.json`
  (the file they were read from, with its `Last-Modified` and the date read) were written once by `--write-reference <ZIP> --last-modified "<header>"` and
  `census_countries.py --countries COUNTRY.txt`. A new Schedule B each January changes the unit table: the first file of the year is then refused ("the unit table
  is not the previous file's"), which is the signal to read the table again by hand with `--write-reference` from that file, look at what changed in
  `git diff pipeline/cache/census_schedule_b.csv`, and commit it; the tests that follow (`test_monthly_trade.py`, `test_census_countries.py`) say what else
  moved. The import files are not refused for that: the Tariff Schedule gains and loses statistical suffixes from one edition and one revision to the next, so each file of
  imports is read with its own `CONCORD.txt` (its codes and its units), and the codes it has that the tracked table lacks and the other way round are counted
  in the cache's meta (`codes_added`, `codes_retired`). Only a code that both tables have with another unit is refused. A country code that a later file adds and the table does not list has no atlas code: to extend the table, run
  `census_countries.py` on that file's `COUNTRY.txt`, which stops on a name it cannot place (add the name to its tables of exceptions or of codes that name no country by hand).
- **Reading a ZIP already on disk.** `--from-zip FILE --last-modified "<the header's value>"` reads it (the file is not deleted) and writes the cache given by `--cache` and `--meta`, recording that `Last-Modified` as the posting the file is (so that a run on the network finds it current, and `--read YYYY-MM-DD` the day of the reading); without `--last-modified` the file has no posting recorded and the next run on the network reads it again. Use a temporary copy of the cache unless the reading is meant to replace it. To read the files of a window again, for example after a change of what the reader keeps, read the December file of the base year first and then the months oldest first.

### Latest months of trade: UN Comtrade, India (by hand, nothing scheduled)

`pipeline/trade/fetch_comtrade.py` reads India's monthly imports from UN Comtrade (reporter 699, HS, all partners, `partner2Code=0`, `motCode=0`, `customsCode=C00`, twelve months in one
request) into `pipeline/cache/monthly_comtrade.csv.gz` (the atlas's sums: kilograms of net weight by group, month and partner, and, in a seventh column `est`, the kilograms of them that Comtrade marks as estimated; under 20,000 rows) and `monthly_comtrade_meta.json`.
No workflow, cron line, status source or staleness rule exists for it. A free UN Comtrade account is needed for a reading by hand; the key is kept outside the repository and written in no file,
and no script, log or command prints it; a job on GitHub has none. A reading is done by hand, on a machine that holds the key:

- **Before.** Save the availability list (`https://comtradeapi.un.org/data/v1/getDa/C/M/HS?reporterCode=699`) as `raw/comtrade-monthly/availability_699.json` (the reader asks for it
  never; the periods to read are those of the saved copy from the first month of the base year to its last month). `--dry-run` prints the plan, the pace and the earliest end, asks for nothing and writes nothing.
- **The command.** `.venv/bin/python -I pipeline/trade/fetch_comtrade.py --by-hand` reads the energy groups (`--groups all` reads every group of the scope, `--groups crude-oil,coal` the
  ones named). It refuses to run without `--by-hand` and refuses when `GITHUB_ACTIONS` is set. It prints a table of its requests (address, status, rows, seconds, never a header) and the
  number made.
- **The pace.** One request at a time, at least ten seconds apart, two attempts at most for each, **a capped number of requests in a sitting** (`MAX_REQUESTS` in the reader; `--max-requests` can lower it, never raise it;
  `--dry-run` prints the number the plan needs). A refusal (401, 403, 429) or an answer that is not JSON ends the sitting at once; nothing is asked again and nothing is worked around. A run with no key
  is refused by the service (401) at its first request and stops there.
- **What is written.** A group is replaced in the cache only when each of its codes was read and has a value in the base year; the cache is written after each group, deterministically
  (sorted, no time stamp). A partner Comtrade numbers 490 ("Other Asia, nes") is Taiwan, as CEPII BACI's S19 is for the atlas (`clean.CODE_FIX`). A cache of six columns, from before the column `est`, is still read, and a group read again gets the column. The answers as received are kept under `raw/comtrade-monthly/` (git ignores it) and never committed.
- **After.** `.venv/bin/python -I pipeline/freight/build_lanes_monthly.py` writes the lanes' monthly files and the comparison file from the cache (it reads no `raw/`);
  `--check` confirms the tracked files are what a rebuild gives. The site's source line says "read by hand on" and the date of the reading.
- **The next sitting.** The groups of the scope that are not read yet are listed in `monthly_trade_checks.json` under `comtrade`, with the reason ("not read yet"); a later sitting
  reads them with `--groups`. The atlas reads the months of India alone: it holds no monthly availability list for any other importer. UN Comtrade releases the months of a reporter in no fixed order:
  the list read on 3 December 2026 gives 18 September 2026 for July 2026 and 30 October 2026 for August 2026, and 10 February 2026 for the months of July and August 2025
  (`released` in `pipeline/cache/monthly_comtrade_meta.json` keeps the dates of the list that the last sitting saved), so a sitting is worth making when the saved list
  gives a month that the cache lacks.

### What importers and exporters declare for a year: UN Comtrade (by hand, after a new CEPII BACI)

`pipeline/trade/fetch_comtrade_mirror.py` reads what each country declares for one year at UN Comtrade, by partner, for the cargoes of the lanes, into `pipeline/cache/comtrade_mirror.json` (the
atlas's sums, in thousand tonnes). Checks K15 and K16 (`pipeline/trade/checks.py`) and the warnings on a cargo counted twice (`pipeline/trade/caveats.py`) read that file. Nothing is scheduled. The rules of a
sitting are those of the subsection above, and the script holds them: one request at a time, at least ten seconds apart, at most `MAX_REQUESTS` in a sitting, no key in any file, a refusal ends it.

- **When.** Once CEPII BACI has a new latest year and the first command of "CEPII BACI" has rebuilt the lanes. The cargoes to compare are the ones that rise in the customs file, so the new
  customs file must be there first.
- **The plan.** `.venv/bin/python -I pipeline/trade/fetch_comtrade_mirror.py --dry-run --year 2025` prints the requests and asks for nothing: 24 for 2024. They are one for the list of the
  datasets, 16 for the declarations, one for the six-digit codes of the cargoes that those read by heading and that check K16 looks at (`SIX_DIGITS`), two for the customs procedures and, for each country of `REVIEWED` in `pipeline/trade/comtrade_mirror.py`, one for each side (what Morocco imports, what
  it exports), one for what its partners declare under the headings of the cargoes (some give no finer code) and one for its total of all goods.
- **The reading.** The same command with `--by-hand` in place of `--dry-run`. The answers stay in `raw/comtrade-mirror/` (about 330 MB for 2024, not in git). An answer on disk is not asked
  again, so a sitting that was cut short goes on with the next one; an answer that cannot be used (an error, a list that was cut) ends the sitting and is not kept. The year is added to the
  cache and the other years stay: the marks of 2024 under the charts come from there. `--from-file DIR` writes the cache again from the answers, with no request.
- **The findings.** Run `build_lanes.py` and `build_commodities.py`, then read "K15" in `pipeline/commodities/QA.md`. "flag" is a cargo whose total holds the same tonnes under two customs procedures;
  "watch" is a gap between two declarations and proves no double count. "K16" beside it lists the pairs that the customs file holds well above both of their declarations, or as their sum, with the
  code that each side uses; "flag" there means that the two codes are the cause. Show both lists to the owner before a new case goes on the pages. The pairs of K16 are compared with the customs file of
  the day: after a new CEPII BACI the build says that the file is another one, and `--from-file` finds the new pairs in the answers on disk, with no request.
- **A case for the pages.** Add the country, the side (`imports` or `exports`) and the cargoes to `REVIEWED` and run the reading again: one request for each side that is new and, for a new
  country, the two others of the plan. For a cargo added to a side already read, first move `detail_<year>_<country>_<M or X>.json` (and `headings_<year>_<country>.json` when its heading is new) out
  of `raw/comtrade-mirror/`: an answer on disk is not asked again, and a cargo without its partners gets no warning. A cargo read under a six-digit code needs its heading in `HEADINGS` of the reading
  program. `caveats.py` then makes the warning of each cargo of
  `REVIEWED` that the check finds "flag", with a sentence for each partner whose figure is too high or is its own declaration, and the one note of the country's page that names them all. A country whose two
  procedures are others needs their words in `PROCEDURE_WORDS` of `caveats.py` first. The figures of the national publications beside it are
  in `pipeline/cache/morocco_statements.json`, for the imports and the exports, with the page, the table and the cell of each (the sentence, for the sulphur of OCP S.A.), and are printed for the year of that file only: for a new year,
  read the next annual report of the Office des Changes and the next reference document of OCP S.A. (the addresses are in the file) and replace the figures, or leave the file and the texts
  go without them.
- **After.** Run the builders in the order that `bash pipeline/bootstrap.sh --dry-run` prints, from `build_lanes.py` on. Change the year and the day of the reading in the registry entry `comtrade-mirror` (its
  `name` and its `update`, in `update_sources()` of `pipeline/commodities/build_commodities.py`), and the editions of the two Moroccan publications in theirs, with the year and the cargoes in their `use` and `licence`, run
  `pipeline/common/sources_table.py`, and correct the paragraph "A cargo counted twice" of section 1 of METHODOLOGY. The same figures and dates are typed in NOTICE.md (the two entries), METHODOLOGY.md
  (row K15, the kinds of caveats, the monthly reading, the static pages), DATA_SOURCES.md (the readings by hand), ADDING_A_COMMODITY.md (the number of entries) and at the top of this file.
- **If the declaration is corrected.** Morocco may correct its data of 2024 at UN Comtrade, and a later version of CEPII BACI may hold the correction. The warning and the marks of a cargo
  then go by themselves, because the customs file holds less than a fifth of its second count (`HELD` in `caveats.py`). The finding stays in `QA.md` until 2024 is read again (`--year 2024`,
  with the answers of 2024 moved out of `raw/comtrade-mirror/`). Read 2024 again only once the customs file holds the corrected figures: read before, the check finds nothing and the warnings go while
  the figures are still too high.
- **When 2025 is the latest year.** The warnings are about the latest year only. The tables of 2024 that a reader then chooses in History keep 12.8 Mt of sulphur and 3.56 Mt of ammonia for
  Morocco, and five of the six cargoes that it exports (the tables of sugar are USDA's), with no warning under them; the marks under the charts of the lanes and the note of the lanes' total of 2024
  stay, and the largest changes of a page and the note of check K8 on a pair say that a fall may be the end of the second count. If these tables should say
  so too, it is a change of the program, not of a file: tell the owner when the new file is loaded.

### LNG terminals of Global Energy Monitor (by hand, when a newer release is downloaded)

Global Energy Monitor publishes the Global Gas Infrastructure Tracker in releases; the atlas reads the workbook of its LNG terminals, one row per unit, into the four capacity tables of
the LNG page and the "capacity" lines of the country pages. Nothing is scheduled and nothing is fetched by a script: the project page
(`https://globalenergymonitor.org/projects/global-gas-infrastructure-tracker`) gives the workbook behind a download form, and **the owner opens it and fills the form in person; no script and no tool fills it**.
`pipeline/common/release_watch.json` holds no entry for Global Energy Monitor (the site refuses scripts), so no watcher tells anyone that a release is out, and the page says "Oct 2026"
until the workbook of a newer release is downloaded and the steps below are done. The workbook's licence is CC BY 4.0 (the sentence of its About sheet): the atlas's tables are adapted material and say so.

- **Save the file.** Put the workbook in `raw/gem/<day>/` (a folder named by the day it was downloaded, `YYYY-MM-DD`; `raw/` is not committed). The reader takes the newest
  `raw/gem/*/GEM-GGIT-LNG-Terminals-*.xlsx`; a folder not named by a day needs `--downloaded YYYY-MM-DD`, and `--from-file PATH` names another file.
- **The command.** `.venv/bin/python -I pipeline/infrastructure/gem_lng.py` reads the workbook and writes the tracked extract (`pipeline/cache/gem_lng_units.csv.gz`, 21 columns, every status, no owner
  and no contact; `pipeline/cache/gem_lng_meta.json`). The same workbook gives the same bytes; a file already equal is not rewritten.
- **What it refuses.** It prints "refused, nothing written" and writes nothing when the About sheet no longer holds the licence sentence (Creative Commons Attribution 4.0 International) or the
  recommended citation, or no longer gives the file creation date; when either sentence names a release other than `EXPECTED_RELEASE` of `gem_lng.py`; when a column of the extract is not in the
  header row or holds a value of the wrong kind (text where a number is). A country of a unit that a table counts and that is neither in the atlas's list, nor in `ALIAS`, nor in `OUTSIDE` of
  `gem_lng.py` is not refused by the reader but stops `build_commodities.py`, with the name, so that no country is lost silently. So does a `FIDStatus` other than FID, Pre-FID or an empty cell on a unit of a construction table, with the value, because the table's note has no words for it. A newer release is therefore a decision made on
  purpose: read the new About sheet and the licence page again before changing `EXPECTED_RELEASE`.
- **After.** Rebuild the pages and the files that read the extract, in this order:
  `.venv/bin/python -I pipeline/commodities/build_commodities.py`, `.venv/bin/python -I pipeline/commodities/build_profiles.py`, `.venv/bin/python -I pipeline/commodities/build_coverage.py`
  and `build_coverage.py --raise-floor` of the same folder, and `.venv/bin/python -I pipeline/common/sources_table.py`
  (the last writes `DATA_SOURCES.md`; `.venv/bin/python -I pipeline/common/notice_lists.py --check` and `.venv/bin/python -I pipeline/common/sources_table.py --check` confirm it).
  The title, the year printed on the tables ("Oct 2026"), the world totals of the page's notes, the file date and the damaged or suspended assets named in the notes are read from the extract, the meta
  file and `data/infrastructure/lng.geojson` by these builders: they are never typed.
- **Typed by hand, to read again whole at each release.**
  - `data/sources.json` and `pipeline/freight/sources_gaslng.json`: the registry entry `gem-ggit-lng` (the same object in both files; its name gives the release and the date of the workbook, its text quotes
    the About sheet's sentences and the licence page's sentence with the days they were read). `pipeline/tests/test_gas_sources.py` fails when the two copies differ.
  - `pipeline/tests/fixtures/gem_lng_quotations.json`: the sentences of the About sheet and of the licence page, typed once; the registry text must hold them (`test_gas_sources.py`,
    `web/scripts/licence.test.mjs`). The citation names the release.
  - `pipeline/infrastructure/gem_lng.py`: `EXPECTED_RELEASE`, `ALIAS` and `OUTSIDE`.
  - `NOTICE.md`: the bullet "LNG capacity by country" (the release, the file's date, the sentences it quotes).
  - `METHODOLOGY.md`, sections 10 ("LNG capacity by country") and 11 ("LNG terminals of Global Energy Monitor: the tracked extract"): the release, the file's date, the day it was downloaded, the world
    totals of the four tables, the numbers of countries and the numbers of units that give no capacity figure. These are counted from the extract by hand: read them against
    `data/commodities/lng.json` after the rebuild.
  - `pipeline/tests/test_gem_lng.py` builds its own small workbooks and types the release in them, and reads `EXPECTED_RELEASE` for the tracked extract. Some of its tests of the tracked extract and of the
    served files also type what the October 2026 release and the atlas's layer of LNG terminals hold, and fail when they hold something else: in exactly one table, a construction table, more than one country without a row because of units with no figure,
    each with one unit; in exactly one table, a construction table, a single country without a row, whose only unit has a capacity that the Mtpa column gives as 0; no such country in an operating table; at most three Pre-FID units in a
    table; the Pre-FID units on the lines of Indonesia (Abadi LNG Terminal) and Viet Nam (Son My LNG Terminal, after the count of its one unit with no figure); at least one row that is a floor in the
    operating regasification table; and at least one damaged or suspended asset of the layer in a country with an operating row. Read them against the rebuilt files and change those that no longer hold.
  - `web/scripts/country-capacity.test.mjs` types that Qatar and the United States each have a liquefaction line in operation and one under construction, and that Ras Laffan LNG is damaged on Qatar's
    operating line: change it when the rebuilt profiles no longer say so. `web/scripts/ranked-floor.test.mjs` needs at least one row that is a floor, and at least one row with a note that is not one.
- **Written by the builders, not by hand:** `pipeline/cache/gem_lng_units.csv.gz` and `gem_lng_meta.json` (the reader), `data/commodities/lng.json`, `pipeline/commodities/QA.md`, the "capacity" lines of
  `data/countries/profiles/*.json`, and `DATA_SOURCES.md`.
- **The tests.** `.venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_gem_lng.py"` (and `test_gas_sources.py`, `test_lng_reference.py`, `test_profiles.py`), and
  `node --test web/scripts/licence.test.mjs web/scripts/country-capacity.test.mjs web/scripts/ranked-floor.test.mjs web/scripts/status-vintages.test.mjs`
  (the last one compares the month and year the About window gives the tracker with the release that `gem_lng_meta.json` records).

## Releasing

A release is a state of the code and of the hand-made layers that the owner decides to number. The weekly and monthly
data updates are not releases. The release shown in the About window ("Release N, date") is not the date of the data:
the dates of the data updates, which the window shows apart, are the sources'. No git tag and no GitHub release is made.
What a release does today, in this order:

1. **`CHANGELOG.md`.** One entry at the top, `## Release <N> (<YYYY-MM-DD>)`, in the words of a visitor (what one sees added,
   changed or corrected on the site), with `### Added`, `### Changed` and `### Corrected` as needed. A figure goes in only if the
   site shows it as such: check it in `data/`.
2. **`PROGRESS.md`.** It stays on one page. Its second line takes the date and the number of the release, and its three parts (done,
   open, where to resume) are brought up to date. What leaves the page stays in the git history; how the work was done and checked
   goes in the commit messages.
3. **`release.json`.** The change that publishes a release bumps it: `{ "release": <N>, "date": "<YYYY-MM-DD>" }`, the
   same number and date as the entry. Rebuild `data/coverage.json` after the bump (`pipeline/commodities/build_coverage.py`):
   it carries the release number. `web/vite.config.ts` reads it at build and the About window shows the number
   and date with a link to `CHANGELOG.md`. `pipeline/tests/test_governance.py` fails when the file, the changelog and
   `PROGRESS.md` do not agree, and when `PROGRESS.md` grows past one page.
4. **The routes and lanes that stay.** Once the site is published, `pipeline/freight/release_ids.py` writes
   `pipeline/freight/released_ids.json` (the section "At each release" above gives the command).
5. **The checks.** `.github/workflows/ci.yml` runs the type check, the node tests, `node web/scripts/validate-data.mjs`,
   the Python unit suite, the production build, `npm run check-size` and `node scripts/validate-pages.mjs dist` (the static pages the
   build wrote: "What the build also writes" below says what it requires); `deploy.yml` calls it and publishes nothing
   unless all pass. Two of the checks guard "every figure with its source and its year". `validate-data.mjs` refuses a figure
   `{v, s}` whose year is `null` or a text that names no year (`undated`, `n/a`; a quarter such as `2Q26`, a half, a fiscal year or
   `28 days to <date>` pass), a figure of the atlas (`s: "atlas"`) with neither a note `n` nor a `basis`, and a registry entry whose
   `released`, `pageUpdated` or `published` is not a real ISO day or whose `version` is empty. `web/scripts/source-lines.test.mjs`
   (part of `npm test`) reads the text of the views and refuses a tile (`<Kpi>`) with neither `f=` nor both `s=` and `y=`, a
   `<SourceLine>` with no `y=`, a `<PageLine>` (the line of a figure's own page, in the vessel-class view) with neither `y=` nor `read=`, a
   `<PagesLine>` with no `pages=`, a `<SourcesLine>` whose `items=` names a source with no year, a line written inline with the class
   `src-line` whose code names no year or date, an attribute written as nothing (`y={undefined}`, `y={null}`, `s=""`, `{...{}}`: it is
   read as missing), the sentences found on the pages of the ninth release, and a
   reading year typed in a string or a template, and a distance in nautical miles (`<number> nm`) printed in a block that does not name the
   routing edition (its `<Section>` or `<Kpi>`, else its function, must call `editionText`, `routingSub`, `routingTitle` or `distancesNote`, hold a
   `<DistancesNote />` or carry `s="eurostat-searoute"`). A tile that is a calculation or one attribute of a record, and not a figure of a
   source, and a distance left without the edition on purpose (kind `distance`), is listed in `web/scripts/provenance-allow.json` with its reason. The list is strict: a tile that is not in it fails, and an
   entry that matches no tile fails too, so a tile that was fixed must leave the list. The scan reads the source, not the page: a `y=`
   that comes out undefined when the page runs is not seen by it, so the rendered pages are looked at before a release:

   **Before a release**, run `web/scripts/check-provenance.mjs`. It is not part of `npm test` or of any workflow (the repository has
   no browser dependency); Playwright must be installed where it runs (`NODE_PATH` if it is not found, exit code 2 if it is not).
   - `BASE=<address of the built site, with the slash> node web/scripts/check-provenance.mjs` (default `http://localhost:4173/`, the
     preview of the build). It opens a page of each kind (lanes, vessel classes, chokepoints, routes, commodity, country, event,
     assets, the Route finder; every id is read from `data/`, and the commodity pages are the richest of each family: a metal, an
     energy commodity, a crop, with more until each source of a reserves or capacity table is on one; the countries are the first of
     the index and the one with the most capacity lines) at 1440x900 and 390x844 and checks that every tile and every source
     line holds a year, a date, a quarter, a half or a fiscal year (a number such as `1850 nm` or `2026 TEU` is not a year, and the
     word `read` alone is not a date), that tiles carry `data-src` and `data-y`, that nothing scrolls sideways, that nothing is
     stored in the browser and that the address keeps the page. A full run takes about twelve minutes (201 pages at two widths: 701 s on four cores).
   - `PAGES=quick` runs a tenth of the pages of each kind, for a look after a change. `DATA=<folder>` is the data folder of the site
     at `BASE` when it is not this repository's; `DETAIL=1` lists every failing element; `SHOTS=<folder>` photographs the first page
     of each kind.
   - Exit code 0: nothing failed. Exit code 1: a rule failed, or an entry of `provenance-allow.json` of kind `page` excuses nothing
     any more (a full run only): fix the page, or remove the entry; add one only with a reason. Exit code 2: Playwright or the site
     could not be reached.

   **What assistive technology gets** is checked in the same way, by hand, because GitHub's checks hold no browser: the source
   tests of `web/scripts/a11y-source.test.mjs` and the unit tests of `chart-text.test.mjs` and `announce.test.mjs` run in
   `npm test`, and `BASE=<address of a dev server or of the built site, with the slash> node web/scripts/a11y-run.cjs` is the
   run of a release (it is not a job, and it asserts nothing). For a lane page, a route page, a passage page, a port page, the
   copper page, the passages board and the home page, at 1440x900, 820x1180 and 390x844, it prints the role and name of every
   chart with the paragraph and the table that follow it, the name and description of the map's canvas, the first 24 stops of the
   Tab walk, the focus and the status line after a colour measure, a family header and a vessel class, the focus after Prices and
   History open and after Escape, the live regions that hold text, and the console errors. What to look at: every chart is one
   image with a name and its paragraph right after it, an annual chart has its table, the canvas is "Map view" with a description,
   the focus is never on the page body after a choice, and the console is empty. The numbers it prints move with the data. It is
   Chromium only: it shows what the browser exposes, not what a screen reader says, and no screen reader is part of the
   release. `WIDTHS`, `PAGES` and `DETAIL=1` narrow or widen it; section 17 of `METHODOLOGY.md` says what it does not claim.

   **Before a release**, also run `web/scripts/guide-run.cjs`, the hand run of the Guide (the second tab of the About window). GitHub's
   checks hold no browser, so nothing in them can tell that a sentence of the Guide is still true: `web/scripts/guide.test.mjs`,
   `web/scripts/guide-keys.test.mjs`, `web/scripts/legend-text.test.mjs`, `web/scripts/scope.test.mjs`, `web/scripts/about-tab.test.mjs`
   and `web/scripts/no-storage.test.mjs` run in `npm test` and show that a control (those of the two "Latest months" blocks in
   `web/src/components/MonthlyTrade.tsx` included), a legend entry, a unit or a key handler has an
   entry, not that the entry still describes what it does. Like `check-provenance.mjs`, it is not part of `npm test` or of any workflow,
   and Playwright must be installed where it runs (`NODE_PATH` if it is not found, exit code 2 if it is not).
   - `BASE=<address of a dev server, with the slash> node web/scripts/guide-run.cjs` (default `http://localhost:5173/`; start the server
     with `cd web && npx vite --port <port> --strictPort`: the script reads the map's own handlers and the Guide's module from it, which a
     built folder does not serve). Every host but `BASE` is refused, and nothing is written. A full run took 52 minutes on a busy machine (2 December 2026): allow an hour. `ONLY=<word>`
     runs the groups whose name holds the word (`about`, `screen`, `controls`, `map`, `pages`, `prices`, `phone`, `keys`, `legend`,
     `escape`); `LEGEND_REF=<folder>` compares the legend's markup in its twenty-two states with files of an earlier run.
   - It prints one line for each behaviour the Guide describes: the id of the entry of `web/src/lib/guide.ts` it reads against, what was
     done and what was seen. Read the output against the Guide, entry by entry, as a visitor would: the Escape cases against the entry
     "Escape", the Tab stops against "Tab", the map's numbers against "Rotation and tilt". A line that starts with `!!` is a case where
     the sentence of the Guide, or what the script expects from it, no longer holds: correct the sentence in `web/src/lib/guide.ts`
     (or the interface, if the interface is wrong) and run again. A new entry of the Guide that no line names is listed at the end.
   - Exit code 0: no line starts with `!!`, every entry has a line and no page error was raised. Exit code 1: one of them did not hold.
     Exit code 2: Playwright or the server could not be reached.

   **The icons and the share image.** `web/scripts/make-icons.mjs` writes the six small files of `web/public` and, with `--og`, `og.png`.
   Run it by hand after a change of the mark (`web/src/lib/brandMark.ts`), of the brand colours or of the look of the world view (`BASE=... node web/scripts/make-icons.mjs --og`
   on a served build); Playwright must resolve; no check runs it. `web/scripts/shell-files.test.mjs` reads the pixel sizes and the
   weights of the PNG files and the colours of `favicon.svg`, and `web/scripts/brand-mark.test.mjs` reads the pixels of the icons (the ground, the
   room around the mark, its light edge, the pin, the feet, the arc); no check looks inside `og.png`, so open it after writing it.
6. **The push.** A push to `main` runs `deploy.yml`, which builds the site and publishes it on GitHub Pages.

### What the build also writes

The build makes files that are not in the repository and writes them into the build folder only, so a data update has nothing to do for them.

- `data/freight/lanes-overview.json`: the largest lanes of the ten groups that the map draws in its first view (`OVERVIEW` in
  `web/src/lib/laneOverview.ts`), with the scale they are drawn at, in one small file. `web/scripts/site-build.mjs` makes it from the lane files
  of the commit it publishes (`data/freight/lanes/<group>.json`), once Vite has copied `public/` into the build folder, so it cannot
  disagree with them. It reads no `raw/`, no `pipeline/cache/` and no network, and it never writes under `data/` of the repository.
  If a lane file changes shape (a renamed field, a missing file, a group with no lane to draw), the build prints
  `::warning::lanes overview: <reason>`, writes no overview file and goes on: the app then loads the full lane files, as it did
  before. `web/scripts/lane-overview.test.mjs` fails in a pull request in that case and names the field.
- `data/freight/search.json`: every lane that has a page, with its tonnage, and the tonnage of the commodities, the countries and the ports: what the search orders
  its results by (METHODOLOGY section 18, "The order of the search"), and the words it knows besides the names of the site. `web/scripts/search-file.mjs` makes it, with the rules of `web/src/lib/searchTonnage.ts`, from the
  lane files, the pairs files, the commodity files, the profile of the European Union, the weekly traffic of the ports and the table of the units
  (`data/price-tools/units.json`) of the commit it publishes. If one of them is missing or has changed shape, the build prints `::warning::search file: <reason>`,
  writes no such file and goes on: the search then has no lanes and no French names, and its commodities and countries stand in the order of their own lists.
  `web/scripts/search-tonnage.test.mjs` fails in a pull request in that case. The words (the French names, the trade words with no page) are written
  by hand in `web/src/lib/searchWords.ts`: `web/scripts/search-words.test.mjs` names the commodity, passage, kind of ship, type of asset or shipping list that has
  no French name, and the word with no page that has become the name of a page.
- `commodity/<slug>/`, `passage/<slug>/`, `vessel-class/<slug>/`, `route/<slug>/`, `event/<slug>/` and `country/<slug>/` (one `index.html` each), the lists `routes/`, `countries/` and `events/`,
  `pages.css` and `sitemap.xml` (it replaces the copy of
  `web/public`, which stays as the fallback): the static pages a search engine can read. `web/scripts/pages.mjs` makes them from the tracked data of
  the commit it publishes (the registry, the commodity files, the lists of passages, vessel classes, routes and events, the index of countries and the profile of
  each country in it, with the page's own `index.html` and `tokens.css`), once when the build starts, and writes them after the overview file. An event whose source is on a host the atlas does not quote has no page
  (`left out: its source is on <host>`, one line each), and neither has one whose text names a source the licence rule leaves out; a route that rests on the Baltic
  Exchange, its circulars or a press item is written without its notes (one deliberate line each). A country page prints, in each of its exports, imports and
  production blocks, the first five lines of the country's profile that pass the licence rule: a line the rule leaves out is dropped and the next printable
  line takes its place, and the page's one line says how many it dropped (`figures left out: held back (<source id>) <number>`); a country whose profile says the
  atlas has no data for it, or has no line that passes, has no page. A data update needs nothing: the deploy builds the pages from the
  data of the commit it publishes. A page whose data lost what its kind needs (a description, a file) is not written, and a figure the pages leave out
  (the licence rule) is left off its page; each is one line, `::warning::static pages: <kind> <id> left out: <reason>`, in the build step of the log,
  with `figures left out: <why> (<source id>) <number>` for a page that lost figures. A reason that names the licence rule (`no permission`,
  `held back`, `link only`) is deliberate and lasts until the registry changes; any other reason is a loss to look at. In a pull request the tests of
  the pages (`web/scripts/static-pages.test.mjs`, `page-facts.test.mjs`) fail on a lost page; in a scheduled update, which `ci.yml` calls with `soft`,
  `PAGES_CHECKS=warn` makes the same findings warnings. If the pages cannot be made the build prints `::warning::static pages: ...`, leaves the build
  as Vite made it and goes on: the root document then has no list of links and the sitemap is the root address alone. The size of the pages is the
  `pages` and `pageFile` lines of `web/scripts/check-size.mjs`, set from the build that holds every kind of page plus a fifth of room, rounded up: a
  new route, event or country page, or a longer list, raises the total, and a jump past the budget is a page to look at (the budget is changed
  there, with the reason, when the growth is wanted).
- The opening, in the root document itself: the cover with the mark, its style and its small script (`web/scripts/opening.mjs`; what it does is in METHODOLOGY.md,
  section 18). If a part of the page that it needs is missing (the element of the app, the name, a colour of `tokens.css`), the build prints
  `::warning::opening: <reason>` and the atlas opens without it. `web/scripts/opening.test.mjs` makes the same page from the same files and fails in a pull request in that case.

The build itself never fails for any of this: its plugins catch everything and print a warning. What catches a page that was lost is
`web/scripts/validate-pages.mjs <build folder>`, which `ci.yml` runs in the step "Production build and size budget", after `npm run check-size`. It
reads files only. It requires that every address of `sitemap.xml` is a file of the build folder and every page of the folder is in the sitemap; that
each page has one canonical address, equal to its sitemap entry and to no other page's, a title, a description of 50 to 200 characters and one `<h1>`; that
each page gives a shared link its preview (the `og:image` and `twitter:` tags of the root document), whose picture is a file of the folder with the type, the width and the
height that the page states; that no page
holds a script but its JSON-LD block; that every relative link and source of a page and of the root document resolves to a file of the folder; that the root document
still holds `<div id="app"></div>`, the app's module script and the links to the pages; and that `data/freight/lanes-overview.json`, when it is there, is a
non-empty array and, when the lane files of the commit can give one, is there and is what they give. It then runs the page generator in memory on the data of the commit and requires that every file the generator writes is in the folder with
the same bytes (a stale or half-written folder fails) and that no other page is there. Last, for each kind of page, it counts the entries that have no
page for a reason other than the licence rule and an event's host (a missing field, a renamed field, a file that cannot be read, a description out of bounds)
and fails when they are more than a tenth of the kind's entries; the entries left out by the rule or the host are listed and not counted.

`PAGES_CHECKS` decides what a finding is, in the node tests (the step "Node tests") and in the validator (the step "Production build and size budget"):
`ci.yml` sets it to `warn` when it is called with `soft`, as a scheduled data update does, and to `fail` otherwise. In a scheduled update a page lost to a
change of the data is a line `::warning::static pages: <what>: <the first things found>` in the run and the update is published: one odd record
must not keep a weekly or monthly update from being published. In a pull request or a push, where somebody is looking, the same finding fails the step. A rule
of the code itself (a test on a made input) fails in both. The size budget is not softened: the `pages` and `pageFile` lines fail the step in either case, as
the `data` line does.

Reading the warning lines of a run. A build prints one `::warning::static pages: <kind> <id> left out: <reason>` for each page it did not write and for each
page that lost figures. A reason that names the licence rule or an event's host (`no permission`, `held back`, `link only`, `names a source the rule leaves out`,
`derived from a source the rule leaves out`, `its source is on <host>`) is deliberate and lasts until the registry or the list of hosts changes. Any other reason (a field
that is not there, a file that cannot be read, a profile or an event with nothing to describe it, a description that does not fit its bounds, a template that threw) is a
loss: look at the file the reason names; the validator's summary lists each kind's lost entries with their code (`missing-field`, `unreadable`, `no-description`,
`bounds`, `template`). A country whose profile says the atlas has no data for it is left out on purpose, but it carries the code `no-description` and the validator counts
it with the losses of its kind: the countries stay under a tenth only while few profiles say so. The validator's lines say what the folder lacks: a sitemap entry with no file, a page that is not what the
generator writes now (the folder is stale, or the build did not write the pages: look for `::warning::static pages: nothing written` above it), an overview
file that cannot be made from the lane files (it names the group and the field), or a kind that lost more than a tenth of its entries, with the first ids and
their reasons. The usual cause of a loss is a lane file or an events file that changed
shape: a renamed field in a lane file leaves out the overview file (`::warning::lanes overview: <reason>`, which names the group and the field; the app then loads the full lane files)
and fails `web/scripts/lane-overview.test.mjs` in a pull request; an events file whose records lost their `summary` or `src` leaves the event pages out one
by one, and the validator fails when more than a tenth of them are gone. Run `node web/scripts/validate-pages.mjs <build folder>` on a build to see the
whole list.

## A site that refuses the downloader

The downloader (`pipeline/common/fetch.py`) identifies itself plainly, with the one constant `USER_AGENT`
(`data-update-script/1.0 (python-requests)`): no browser name, no project or personal name, no address. Every update
script downloads through it. If a site refuses it, it is not worked around: the source fails, the issue opens, and
its update becomes a step done by hand (download the file in a browser into `raw/`, then run the script, which uses a
complete file already on disk where it can). Of the sources that the jobs read, one is read by another program: the EIA's
programmatic interface, which `pipeline/common/eia_api.py` reads with curl under curl's own name (next section); a refusal of
curl is not worked around either. (The SEC's filings, which no job reads, are read by hand with a program of their own,
`pipeline/companies/sec_get.py`.)

## The EIA interface and its key

On 22 December 2026 the EIA's site (`www.eia.gov`) began to answer 403 to the update jobs' client. The edge of the EIA's
programmatic interface (`api.eia.gov`) refused that client name too, and accepts curl. The twelve EIA daily spot series are now
read through the interface, by `pipeline/common/eia_api.py`, the one program of the repository that starts curl; the weekly job
(`pipeline/prices/fetch_prices.py`) is the one job that switches it on.

**What the reader does.** It calls curl, which names itself: the atlas sends no client name of its own, never another program's or
a browser's, and no other client name is ever tried. The key travels in one header that curl is given on its standard input: it is
never in an address, a command line, a file or a log. The reader waits 6 seconds between the end of a request and the start of the
next, asks once more, 30 seconds later, after a server fault or no answer, and never asks again after a refusal.

**How much it asks.** The weekly job makes two requests a run: one for the eleven petroleum series, one for Henry Hub (a window of
35 days is far under the 5,000 rows of a page), at most one more for each after a server fault or no answer; two runs a week. The
monthly job and the release watcher ask the interface nothing, and no job asks `www.eia.gov`. The 6 seconds, the time limits (120
seconds for an answer, 150 for the curl process), the one retry and the 35 days are the atlas's own choices and not limits that
the EIA publishes: no page or answer read gives a figure.

**Why it is that careful.** The EIA's API Terms of Service Agreement (https://www.eia.gov/opendata/terms-of-service.php), read by
the owner in a browser on 22 December 2026, says "If the EIA reasonably believes that you have attempted to exceed or circumvent
these limits, your ability to use the API may be temporarily or permanently blocked." The agreement also asks that the EIA be
named as the source, that its names not be used to suggest that it endorses or approves anything, that its logo not be used, and
that no changed content be presented as the EIA's; its sentences are quoted in the registry entry `eia-spot`. The agreement binds
whoever uses the interface, here the owner,
who registered the key, so nobody else's key is ever put in the secret. The EIA can change the agreement: whoever renews the key
or changes the reader reads it again and gives the new day in the registry. That day is typed in `data/sources.json` (the `licence`
of `eia-spot`; `DATA_SOURCES.md` is then written again by `.venv/bin/python -I pipeline/common/sources_table.py`), in this section,
in the EIA row of `NOTICE.md`, in `pipeline/tests/fixtures/eia_api_terms_quotations.json` (`read` and `about`; `digest` and the
quotations too when the text has changed) and in the two tests that hold these texts to it, `pipeline/tests/test_eia_api_terms.py`
and `web/scripts/licence.test.mjs`. The new text of the agreement is saved first, in a folder outside the repository, under the name
that the fixture gives (`saved`: `eia_api_terms.txt`). Then
`SAVED_PAGES=<that folder> .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_eia_api_terms.py"`
and `node --test web/scripts/licence.test.mjs` say what was missed, and `.venv/bin/python -I pipeline/common/sources_table.py --check`
says whether `DATA_SOURCES.md` was written again; without the variable the first command skips the comparison of the quotations
with the saved text, and says so.

**The secret `EIA_API_KEY`.** The owner creates the key on the registration page that the interface's own answer names
(`https://www.eia.gov/opendata/register.php`) and stores it as the repository's Actions secret `EIA_API_KEY`; of the jobs, only the
step "Fetch prices and rebuild data/prices" of `update-prices.yml` receives it. Nobody else needs it, and it is never pasted in an
issue, a commit or a command.

**What each failure text means.** Each is recorded for `eia-spot` in `data/_status/updates.json`, after "<n> of 12 series refused",
and printed in the log of the step; the run stays green.

- `API_KEY_MISSING: ...`: the interface received no key. The secret is not set, is empty, or the step no longer passes it:
  create or restore the secret. The run asks nothing more after this answer.
- `API_KEY_INVALID: ...`: the interface refused the key of the secret. The owner registers a new key and replaces the secret.
- "HTTP 403 for api.eia.gov/... (Access Denied page)": the edge of the interface refused curl from the machine of the job. The
  run asks nothing more, the series keep the days they have, and nothing works around the refusal (below).
- "curl is not installed": the machine of the job has no curl. The series keep the days they have until the machine has it.
- "rows do not match the served series": the rows that came under the name of a series are not that series (fewer than half of
  the served days of the window were found, or fewer than half of those carry the served value). That series alone is refused
  and keeps its file; compare its id in the table `EIA` of `pipeline/prices/build_prices.py` with what the interface gives. A
  correction by the EIA of more than half of the served days of the window gives the same text, and gives it again at every run:
  the served file does not move, so the same days are compared again, and nothing in the code accepts such a correction. A
  maintainer then compares the rows of the interface with the served file (no program of the repository saves or prints the
  rows of a refused series) and decides what the file must hold: the series is taken again at the first run whose rows pass
  both of these counts and the reader's other checks.
- "no served series to extend": the table `EIA` names a series whose file in `data/prices` is missing or cannot be used (not
  JSON, no days, or not one value for each day). The reader asks nothing for it and writes no window for it, and without a
  window the builder skips it: the present code reads only the recent days of a series that is already served, and no program
  of the repository reads the history of a daily series from the interface. A new EIA daily series therefore cannot be added
  by a line of that table alone.
- "EIA_API_KEY is not usable: unexpected characters": the secret holds a character that cannot stand in the header line (a space,
  a double quotation mark, a backslash, a control character such as a line break, or a character outside ASCII). Nothing is
  asked; the owner stores the key again, with nothing around it.
- "HTTP 5xx for api.eia.gov/... after 2 attempts" (the status in full, 500 to 599) and "no answer from api.eia.gov/... (<reason>)
  after 2 attempts" (the reason is "curl exit <code>", "process limit" or "no status"): the interface failed or did not answer,
  twice, 30 seconds apart. The series of that request keep the days they have, the other request is still made, and the next run
  asks again.

**Seeing what would be asked, without asking.** `.venv/bin/python -I pipeline/common/eia_api.py --dry-run v2/natural-gas/pri/fut/data
frequency=daily data=value facets.series=RNGWHHD start=2026-11-10` prints the address and the text that curl would be given (with
`EIA_API_KEY` set, the header as `header = "X-Api-Key: <EIA_API_KEY>"`; without it, a line saying that no key header would be sent),
and sends nothing.

**A run by hand** needs the variable `EIA_API_KEY` in the environment of that one process, and no command with a key is ever
written down. Without the variable (a fresh clone, `bash pipeline/bootstrap.sh`) the EIA daily prices keep the committed files
and `eia-spot` is recorded as failed.

**How the use of curl was settled.** Asked on 22 December 2026 whether the reader may call curl under its own name, the owner left
the choice to what is best for the project, and curl was kept (PROGRESS.md, "Decisions of the owner"). If the interface's edge
ever refuses curl, the job records the failure and nothing works around it; the use of curl is withdrawn at the first objection
of the EIA.

## Rebuilding everything from a fresh clone

`raw/` (the downloads) is not in git. `bash pipeline/bootstrap.sh` creates the Python environment, installs the
exact versions, downloads the scheduled sources, rebuilds every builder in order and runs the checks
(`--dry-run` prints the steps; `--with-baci` also downloads BACI). But since 22 December 2026 no program downloads
the EIA's international file (`raw/eia/INTL.txt`), which `build_commodities.py` reads: where the file is not there,
as on a fresh clone, the script stops at the step "commodity pages", and the committed commodity pages stay as they
are; the steps that follow it in the script are then not run. Versions: Python 3.12 in the workflows (3.11 or
later works; 3.13 is used locally), Node 22. Python packages: `pipeline/requirements-lock.txt` (exact versions;
`requirements.txt` names the direct dependencies); the actions are pinned to commit SHAs. Dependabot's monthly
pull requests are configured but switched off (`open-pull-requests-limit: 0` in `.github/dependabot.yml`: each pull
request would send an e-mail); set the three limits to 3 to turn them on.

The builders follow three rules so that the order of the rows of a generated file does not depend on the processor or on the hash seed of
the machine that builds it. Every sort that pandas runs for a builder names `kind="stable"`: rows with equal sort values keep the order they
came in. The main flows, the fine-metal totals and the tables of exporters and importers that `Baci.ranked` builds from the customs data
sort by the tonnes, then the larger declared value, then the country codes, so that their order is total; the lanes, the HS4 baskets and the
ports of the country profiles sort by their figure, then by their codes. Every other ranked table (the record of the sixteenth release, in
`PROGRESS.md`, names them) keeps, for equal figures, the order in which it is read. A listing of a directory is sorted wherever its order
reaches an output. `pipeline/tests/test_sort_order.py` refuses a pandas sort without `kind="stable"`, `nlargest` and `nsmallest`, a sort of
numpy, and a listing of a directory that is neither sorted nor counted in its table of the listings whose order reaches nothing. "Known
limits" in `PROGRESS.md` says what no rule fixes (a sum of floats against the processor, the pairs listed under a passage).

The monthly customs files (`data/freight/lanes-monthly`) and the cache they are built from (`pipeline/cache/monthly_comext.csv.gz`) are tracked,
and their reader needs the network: `bootstrap.sh` does not run the step. `build_lanes_monthly.py` rebuilds the files from the tracked cache
alone, with no network and no `raw/`; the reading of Eurostat is `pipeline/trade/update_monthly_trade.py` (see "Latest months of trade").

The annual job keeps its downloads (`raw/usda`, `raw/eia`, `raw/usgs`) between runs as the workflow artifact
`raw-annual`: uploaded at the end of every run, kept 90 days, restored at the start of the next run by
`pipeline/annual/restore_raw.py` (the Actions cache would not do: an entry not read for seven days is evicted, and the
job runs monthly). What that gives, step by step:

- with the artifact restored, a source whose download fails, or whose file fails its checks, keeps its previous file
  in `raw/` (a new file replaces it only after the checks), and the builders that run read that previous file. A source
  whose new file was installed and then refused, by the data checks or by a builder that failed on it, has its previous
  file back before the next source is read (see "The monthly job takes its sources one at a time"), and a run whose whole
  update was dropped puts back the previous files of every source just before the upload: the artifact holds the
  files that the published data were built from;
- a source is recognised as unchanged only when the file just downloaded has the digest recorded in the status file
  and the same digest as the file in `raw/` (an artifact can be older than the last recorded download, when an upload
  failed); otherwise it is installed again and the builders run;
- with no artifact (the first run, a restore that failed, or no upload for 90 days), `raw/` is empty: every source
  that downloads counts as changed, the sources are taken together (there is no previous file to go back to, so a
  refusal by the final check drops the whole update), and a source that fails leaves its builder without input. The
  builder that reads it (`build-commodities`) then fails, its previous outputs are restored, so the site keeps the previous commodity
  pages, and "Data update failing: build-commodities" opens at once. The next run tries again.
  It does not bring the EIA's international file back once such a run has uploaded its downloads: the job no longer
  downloads that file (the EIA's site refuses the update jobs since 22 December 2026), so the artifact holds no
  `raw/eia`, every later run restores the newest artifact, which lacks the file too, and `build-commodities` keeps
  failing. To recover while an older artifact still holds `raw/eia` (an artifact expires 90 days after its upload),
  delete every `raw-annual` artifact uploaded after the last one that holds it, then start "Update annual sources" by
  hand (Actions tab, "Run workflow") before that older artifact expires: that run restores it. Do not wait for the
  run of the 15th, which can come after the expiry.
  The restore step of a run prints the folders it took and the artifact they came from (`restore: {'usda': <files>,
  'eia': <files>, 'usgs': <files>} from artifact <id> made <time>`): an artifact for which that line names no `'eia'`
  lacks the file.

## Only confirmed by a real run on GitHub

The workflows cannot be run outside GitHub. Tested locally: the status module (failures recorded for a step that did
not finish, the merge of two jobs' status files, the thresholds), `push.sh` in throwaway repositories (two jobs
pushing at once, with and without the merge driver; a conflicting hand edit, whose failure record is then pushed; a
push refused every time), the discard of the finish action (path by path, and nothing committed when the checks still
fail), the issue scripts (data update alerts, "Site not republished", "Watcher failing") against a mock of the GitHub
API, the verdict steps of `ci.yml` and `deploy.yml`, the restore of `raw-annual` with a mocked `gh`, the guard
replayed over the published history, the validators, the staleness check and the watcher on saved pages, the turns of the
monthly job (in a throwaway repository with stand-in sources and builders, then offline on the whole tree, with edited
copies of the USDA's, the USGS's and the FAO's files). Untested
until a real run: the turns of the monthly job on a runner (how long the copies, the builders and the checks of a turn
take there, and whether a step stopped at its time limit leaves the program the time to put the source in progress
back), the expressions of the workflows (step outcomes, `inputs` and outputs of a called workflow, job
results under `!cancelled()`, the concurrency group across three workflows), the monthly customs step on a runner (Eurostat's answers to the
downloader from GitHub's machines, and how long its requests take), the upload and listing of the
`raw-annual` artifact (its size, about 350 MB before compression), the nested call deploy -> ci with `soft` and the
`issues: write` permission it is granted, the issue calls with the real API and permissions, the runner's Python with
`setup-python` in the watchers, whether commits made with the workflow token keep the schedules alive, and the
downloads from GitHub's runners with the new identification (checked from a development machine only), and the first request to the ECB for the exchange rates (the first
weekly prices run after the step that reads them is published; the ECB's front may turn the runners away, see "Exchange rates"). So is the reading of the World Nuclear Association's page with the files of its chart (`hub.world-nuclear.info`), done on 29 December 2026 from a development machine only. The weekly season step is confirmed only by a real run as well: the listing page and the file of a year, asked for from GitHub's runners (a host may turn them away; see "US export inspections"), the time a year's file takes, and whether the host rewrites the current year's file every week as its listing says. In the log of the first weekly prices run after the release, step "Read the season sources (US export inspections)": the line `GET https://fgisonline.ams.usda.gov/ExportGrainReport/ -> ok ...`, then a line `usda-fgis: unchanged ...` or `usda-fgis: updated ...` and `done`; and in `data/_status/updates.json` an entry `usda-fgis` with `consecutive_failures` 0 and `data_to` the latest Thursday. Also only confirmed by a real run, in its time: the first weekly
prices run after the release that added them downloaded the four additional EIA spot files (Gulf Coast gasoline and ultra-low sulphur diesel, Los Angeles RBOB gasoline and CARB diesel)
from GitHub's runners for the first time, so that the weekly job read twelve of them; they had been downloaded once, from a development machine, on 2 December 2026. The twelve series
are now read through the EIA's programmatic interface ("The EIA interface and its key"): a series that is refused is a failure of the source `eia-spot`, and its error is
"<n> of 12 series refused (<the first reason>): <the file codes, comma separated>", of which the status file keeps 300 characters, the reason whole and the codes cut at a comma.
The first weekly prices run after the release that brings that reader is confirmed only by a real run as well: that the secret `EIA_API_KEY` exists and holds a key the EIA accepts,
that the interface's edge answers GitHub's runners when they call curl (it was seen from a development machine only), that curl is on the runner (if not, the error says so),
the HTTP status of a key error, and any limit on the requests. In the log of that run, step "Fetch prices and rebuild data/prices": the line
`EIA api.eia.gov/v2/petroleum/pri/spt/data offset 0: HTTP 200, <rows> rows of <total>`, then eleven lines `EIA <file code> <latest day> <observations>`,
then the line `EIA api.eia.gov/v2/natural-gas/pri/fut/data offset 0: HTTP 200, <rows> rows of <total>` and the line `EIA RNGWHHDd <latest day> <observations>`;
and in `data/_status/updates.json` the entry `eia-spot` with `consecutive_failures` 0. No run reads the IMF: the four IMF series stand at the month of the last answer read into the cache and
are marked late by the page from the 15th of the second month after it (see "IMF Primary Commodity Prices"). The BLS series of steel mill products (WPU1017) was asked for once, on
2 December 2026, and the service refused the request for the quota of its address; it is not read by any job, and the weekly job reads the one BLS series of the freight indicators.
