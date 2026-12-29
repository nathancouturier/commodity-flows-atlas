# Commodity Flows Atlas: progress

_Last updated: 2026-12-29, after the twenty-second release, the first six blocks of the corrections that follow the audit of the nineteenth release_

Live site: https://nathancouturier.github.io/commodity-flows-atlas/

## Where the project stands

The atlas was built, reviewed with the owner (interface), then audited in full on 22 November 2026. The audit lists
344 points: 144 corrections, 122 completions and 78 additions. They are being fixed in waves, the most important and
most visible first. Every package of work is implemented, checked by its implementer, reviewed by an independent
reviewer and corrected before it is released. This file is updated at each release.

| Wave | Scope | Status |
|---|---|---|
| 1 | Visible defects of the site and quick data fixes | done, released on 22 November |
| 2 | Trade-flow engine: sea or land rule, lane selection, typical ports, routing, chokepoint shares, Route finder | done, released on 23 November |
| 3 | Wrong figures per commodity (gas, LNG, copper, precious metals, lithium, nickel, steel, fertilisers, cocoa) | corrections done, released on 23 November; the points that needed a new source (LPG from the United States to Mexico, tin ores from Myanmar, the steel and LNG cross-checks, metallurgical coal by pair of countries) in the seventh release, on 25 November. Left: the lanes and route shares of metallurgical coal, and thermal coal by destination for the exporters other than Australia and the United States (the pair tables of the coal pages, released with the nineteenth release, cover those two) |
| 4 | Data already downloaded and unused | done, released on 23 November in the third and fourth releases. Left: cocoa and coffee product tables (the customs groups exist now), refining capacity (not in the EIA file on disk), metals history before 2024. The proved reserves of oil and gas came with the eighteenth release (8 December 2026), from Wikipedia's lists; three USGS tables that no page showed (smelter capacity of primary aluminium, ferrosilicon production, the molybdenum and graphite blocks of the United States) and the platinum-group production tables came with the nineteenth release (20 December 2026) |
| 5 | Hand-curated layers | infrastructure, events (23 November); Baltic benchmark routes, vessel classes, ports and terminals, companies (fifth release, 24 November). Left: a page per index, refineries, pipelines, fields and processing plants still a sample, a page per company |
| 6 | Additions | search, lists by kind, CSV downloads, copy link and citation (fourth release); two long freight indicators and the freight series under its own name (fifth release). 12 commodity pages and 29 customs groups with sea lanes from data on disk (sixth release). A release number with release notes, a way to report an error, a coverage table of the commodity pages, a voyage calculator on the route pages and port facts from the World Port Index (eighth release, 25 November). Weekly traffic per port from IMF PortWatch, loaded little by little and slowly as the owner decided on 25 November, shown on the port pages and read each week by the PortWatch job (ninth release, 25 November). A page on the state of the freight market, as far as free and republishable data go (tenth release, 26 November). Static pages that a search engine can read for every commodity and route and for 13 of the 30 passages, 18 of the 20 vessel classes, 43 of the 80 events and 223 of the 239 countries, a list of the routes, the events and the countries and a sitemap, built from the same data and the same figure rules as the application, closing with the citation that the FAO's, CEPII's and the EIA's terms ask for, and checked by a validator; an About window that opens on what the atlas is, a page title and description that say freight, and a Guide in its second tab (thirteenth release, 2 December 2026). A price explorer with a log scale, a unit written on each axis, the decimals each source publishes, units for 54 series (pounds, bushels, grams, barrels, tonnes, megawatt hours, US cents per pound) and a currency for 54 monthly series in dollars (euro, yuan, yen, rupee, Australian dollar, real, at the European Central Bank's monthly average rates), a 12-month average, a seasonal pattern and a volatility figure; ten new series (the IMF's monthly uranium, cobalt, palladium and molybdenum, four more daily EIA product prices, the USGS's annual index of steel mill products and the EIA's annual export unit value of metallurgical coal), the words that say whether a value is a price, a unit value or an index, and the place where a price is quoted for 11 series; the Guide describes the explorer (fourteenth release, 3 December 2026). The latest months of trade as the reporting countries declare them, month by month beside the yearly flows of 2024, on the lane pages (a block under the tiles) and on the commodity pages (a folded table of the largest partners): the importing member states of the European Union and the Union as a bloc (Eurostat Comext, 41 groups), the United States as exporter and as importer (the US Census Bureau, 35 groups; domestic exports only) and India as importer of five energy groups (UN Comtrade, read by hand); a figure is the sum of the months that have a record, with the count of its months, and says whether it was declared or estimated (the United States' crude oil and LNG are Atlas estimates, a share of India's weights is estimated by UN Comtrade); the figures are never added to the yearly flows and none is offered as a download; where the United States' exports leave out goods of foreign origin that reach 1 % of the Bureau's exports of a group (crude oil, direct reduced iron, monoammonium phosphate and potash), a sentence under the figures says so and gives the two totals; the yearly job of the 15th has a step that reads the two scheduled sources, judges its own files with the data guard and puts its files back when its build fails (fifteenth release, 4 December 2026). Proved reserves of crude oil and natural gas by country, with a "Reserves" colouring of the map (42 and 101 countries, one column of a Wikipedia list each); four tables of LNG capacity by country, in operation and under construction (Global Energy Monitor, October 2026 release); the demand for refined products by product for the 25 largest consumers and the world in 2025 (EIA), with the share of clean products against fuel oil (eighteenth release, 8 December 2026). Pages for 83 more of the ports that the lanes name, official notices on the Panama Canal and Suez Canal pages, the EIA's quarterly flows through eight passages, the share of the United States' exports by customs district, coal by type, pair, port and rank, the study groups' world totals of copper, lead and zinc, output against capacity for aluminium, and the pace of the weekly export inspections of wheat, corn, soybeans and sorghum (nineteenth release, 20 December 2026). Left: freight rates in USD per tonne (for none of the sources it has read has the atlas established that the rates may be republished), forecasts, the other commodities the audit names (cement, petroleum coke, salt, wood, methanol, palm kernel and coconut oils, critical minerals), a scheduled reading of the IMF's monthly series (waiting for the owner), a monthly steel index (the one request to the BLS, made without a key, was refused: the BLS answered that the daily threshold of requests had been reached), prices for crude oil, LNG, coal and refined products from the references that were read and could not be shown, a longer annual history, the monthly reading of China (UN Comtrade has no month of China after December 2024), Brazil (the licence of the ministry's statistics forbids derivatives and says nothing on a sum or a conversion), Japan, Korea, Canada, Australia and Argentina (nothing was found that can be read without an account), the monthly series of the United States' liquefied petroleum gas, a mark on the lanes that broke in 2025 and 2026 |
| 7 | The map and the screens it is read on | names on the map (countries, seas, ports and assets), the whole trading world on a phone's first view, a "Reset view" button, a scale bar, particles on both sides of the Pacific, the system's reduced-motion setting followed by the camera, a notice on the boundaries the map draws, a layout for tablets, a dash pattern per vessel class on the freight routes and other cues that do not rest on colour (eleventh release, 1 December). What a screen reader and the keyboard get (a text for every chart that draws a series, a table for every annual chart, a description of the map, a status line, the keyboard focus after a choice, a statement when a part of the atlas cannot be loaded) and what is loaded at the start (at the default start, one overview file of lanes instead of ten, asked for as soon as the page's script runs); six small defects of the map and the interface (an icon wins the click, the search above the drawers, passage markers on a tablet, reduced motion in the Route finder) (thirteenth release, 2 December 2026). Left: the disputed areas are not drawn in any way of their own, a globe or a view centred on the Pacific, a test with a screen reader, a visible Table button, what the owner decides on the questions the releases raise |
| all | Update jobs, validator, tests before publication, documentation | fifth release: no silent failure, a staleness check, one writer at a time, a before-and-after guard, the checks run before every publication, 1,077 unit tests; 1,403 unit tests and 50 web tests at the sixth release, 1,562 and 75 at the seventh, 1,899 and 138 at the eighth, 2,018 and 165 at the ninth, 2,121 and 207 at the tenth, 2,252 and 410 at the eleventh, 2,446 and 504 at the twelfth, 2,488 and 933 at the thirteenth, 2,874 and 1,134 at the fourteenth, 3,756 and 1,283 at the fifteenth (3,757 unit tests with a test added after it), 3,780 and 1,287 at the sixteenth, which all pass without the raw downloads, as on GitHub. The checks ran on GitHub for the first time when the fifth release was pushed (all green, about three minutes, then build and deployment). The two weekly update jobs ran on GitHub in their new form for the first time on 25 November 2026 and ended green; they were started by hand, because GitHub had not started the scheduled run an hour after its time (see the ninth release). GitHub then started both scheduled runs by itself, about seven and six hours after their times, in the night of 25 to 26 November; both ended green (see the tenth release). Every figure of the lane, route, vessel-class and passage pages shows its source and its year, guarded by a scan of the views and a check of the rendered pages (twelfth release, 2 December). The static pages are checked by a validator that fails a pull request and warns in a scheduled update, the script budget of the site is 700 kB, and the Guide has a hand run before a release (thirteenth release, 2 December 2026). The weekly prices job reads the ECB's reference rates when a new month is due, last and in the same step as the other prices, so that a fault in them costs one source and no price, and twelve EIA files instead of eight (fourteenth release, 3 December 2026). The monthly customs step of the yearly job judges its own files with the validator and the data guard, and puts its two caches, their meta files and the lane files back when its build fails or the guard refuses them, also when it is stopped by a signal; the checks of every commit give the Python unit suite 45 minutes and their job 60; the freshness table and the weekly check call the two customs sources late from 00:00 UTC of the 17th of the fourth month after their latest month for Eurostat and of the third for the Census Bureau; the rule that keeps repository paths and code names out of the published texts does not read the raw error of a failed run in the status file, which the site never prints; the tests of the monthly layer start from a state they build themselves and assert nothing that holds only in the committed one; the whole suites were run on the tree to be published, with and without the raw downloads (fifteenth release, 4 December 2026). The two customs sources are called late from 00:00 UTC of the 18th, a day later, GitHub having started scheduled jobs up to 24 hours 53 minutes after their set times; every sort that pandas runs for the builders is stable, and the rankings built from the customs data break their ties by stated keys, so that no ranking of the builders depends on the processor or on the hash seed of the machine that builds it (four whole rebuilds under three settings of numpy gave the same bytes), which a test holds by reading every sort and every directory listing and by running the rankings under those three settings; the digest of changes does not list a source that it reads for the first time, and keeps the print of a source that a reading does not find (sixteenth release, 4 December 2026). The site has one light style, and two test files hold its rules by reading the style sheets and the small files of the shell: every colour that is set as text reaches 4.5:1 on the grounds it is set on, no style sheet but the token file holds a colour, nothing glows and nothing blurs what is behind a panel, and the page, the manifest, the icons and the page for a missing address carry the colours of the tokens; the web suite has 1,313 tests (seventeenth release, 4 December 2026). The budget of the scripts of the site is 800 kB since the eighteenth release (they measured 702 kB then), and the web suite had 1,339 tests (eighteenth release, 8 December 2026). The weekly prices job reads the US grain export inspections in a step of its own, which can fail without failing the job, and the job's limit is 65 minutes; the before-and-after guard judges the histories inside the rows of the country profiles once over the folder; a monthly series that the weekly job reads is called late from the 25th of the second month after its latest month, not the 15th; the scripts measure 729 kB and the web suite had 1,438 tests (nineteenth release, 20 December 2026). The validator of the data refuses emptied tables and world totals whose source is not registered; the browser check of sources and years opens 201 pages and measures the gap between figures; the weekly freshness check also watches the two reserves lists read by hand; a run whose update is dropped as a whole no longer counts against its sources, and a refused update prints what the failed checks said; the scripts measure 733 kB and the web suite had 1,471 tests (twentieth release, 23 December 2026). The weekly prices job reads the EIA's daily spot series through the EIA's programmatic interface, with a key that one step receives, and no scheduled job asks the EIA's web site; a deployment in progress is no longer cancelled, and each deployment builds the commit that its checks ran on; the scripts measure 733 kB and the web suite has 1,471 tests (twenty-first release, 23 December 2026) |

## Work in progress: nine blocks after the audit of release 19 (started 29 December 2026)

The owner asked for nine blocks of corrections, committed in this order, one commit per block, on the branch
`claude/eager-johnson-tl8h4g`: release 22 after block 6, release 23 after block 9.

| Block | Subject | State |
|---|---|---|
| 1 | Hormuz: a count of ships seen on AIS is not the whole traffic | done |
| 2 | The author's name | done |
| 3 | Map: routes of the selected commodity, a lighter opening view (every layer again since, see below) | done |
| 4 | Price chart: a taller plot | done |
| 5 | Owners of the mines, refineries and fields, each with a year | done |
| 6 | Voyage calculator: the four Baltic speeds, a commission field | done |
| 7 | Ports of the lanes: a page that names the cargo, the customs districts of the United States, "Port not known" otherwise | done |
| 8 | Sea or land in Europe: Eurostat's port statistics split the trade between mainland countries of the EU, "sea or land not known" where they say nothing | done |
| 9 | Texts, search, companies, previews, this file cut to one page | next |

**The opening view draws every layer again.** After the twenty-second release the owner asked, on 29 December 2026, that
everything is shown by default. Done on the branch after block 6: the flows, the freight routes, the passages and the
infrastructure are on at the start. While nothing is selected, the names of the countries stand over the lines and the icons, so
that they can be read. The rest of block 3 stays: a commodity brings its own routes, "Show all routes" adds the others.

**Where to resume:** the first block above that is not done. A rebuild of the lanes needs the files of `raw/usda`, `raw/eia` and
`raw/usgs`: `python pipeline/annual/restore_raw.py` takes them from the artifact `raw-annual` of the monthly job (without them the
notes that compare a lane with the USDA's totals are lost).

## Twenty-second release (29 December 2026): what changed

The first six of the nine blocks of corrections that the owner listed after an audit of the nineteenth release. It adds no
commodity and no scheduled job. One source joins the registry, the Alberta Energy Regulator, for the operators of the oil
sands; the entry of the trade press names one more page, that of a shipbroker which quotes the Baltic Exchange's guide.

1. **Hormuz.** IMF PortWatch counts the ships that show on AIS. Every place that prints one of its counts says so, and the
   texts of Hormuz add that many ships cross with AIS off and are not counted. The alert is titled "Strait of Hormuz:
   traffic severely reduced" and prints the EIA's oil flow (9.1 mb/d in 3Q26, 21.6 mb/d in 4Q25) before the count. The Red
   Sea and Black Sea alerts follow the same order. The validator refuses an alert or a passage that leaves the sentence out.
2. **Author.** "Built by Nathan Couturier" stands on every page, with two links; the licence names the author.
3. **Map.** The opening view draws the largest seaborne lanes and the passages (this replaces the earlier choice of the
   owner of showing every layer); a commodity brings its own routes, and iron ore shows its 12 active routes and no tanker
   line. The opening view asks for 20 files instead of 29. (The owner asked for every layer again the same day: see above.)
4. **Price chart.** The plot is 252 px high at 1366 x 768 and 264 px at 1440 x 900; it was 72 px with one series.
5. **Owners.** Every asset that names an owner has the year of its page, or the month it was read, and the validator
   refuses one without. A new check refuses a company list and a site list that name different owners for the same mine.
   Each changed fact was read a second time by a reader who had not seen the first answer.
6. **Voyage calculator.** It opens at the speed of the route page: C3 opens at 11 knots with 84.4 days at sea and 2,194 t of
   fuel. A list offers the other speeds of the Baltic's standard vessel, and a commission in percent is taken off the freight.

Differences with the list of the owner, each from a page that was read: the Priolo refinery belongs to Ludoil since December
2026 (the list said GOI Energy, the owner from 2023); Wodgina is held 50% by Albemarle, 35% by Mineral Resources and 15% by
POSCO Holdings since December 2026.

Marked "To check" on the site or left out, because no page that opens settles it:

- Moatize: whether the State of Mozambique holds 5%.
- The Myanmar-China gas pipeline: the partners other than CNPC and MOGE.
- The bauxite mines of Boké: the capacity (10 Mt a year according to the USGS, while the company says it produced 55 Mt in
  2024).
- The standard Ultramax: its slower speeds. The Baltic's own page refuses automated reading, and no other page that opens
  gives them; the calculator offers one speed for the class.
- The Capesize at 13 knots in ballast and at 11 knots: the figures are the owner's reading of the Baltic's page.

**Published on 29 December 2026 at 12:05 UTC** (commit `518edee`; GitHub's checks and deployment green in 26 minutes).
Before the push the TypeScript check, 1,525 web tests (1,524 pass and 1 skipped), the validators, the build, the size
budget, the validator of the static pages and the whole unit suite (4,807 tests) ended with no failure, and so did the
provenance, Guide and assistive technology scripts on a served copy. On the public site the opening view, iron ore, Hormuz,
C3 with its calculator and the About window were opened at 1440 x 900 and at 412 x 915: they show release 22, and the data
files compared are those of the checked build, byte for byte. The list of released route and lane ids is renewed from the
published commit.

## Twenty-first release (23 December 2026): what changed

A release of the update jobs: it changes how they read one publisher, the U.S. Energy Information Administration (EIA),
whose web site has refused them since 22 December 2026 (HTTP 403). The daily spot prices are now asked of the EIA's
programmatic interface, and no scheduled job asks the EIA's web site. The release also changes the publication: a
deployment in progress is no longer cancelled, and each deployment builds the commit that its checks ran on.

What it does not do: it adds no commodity, no layer, no page and no source, no workflow, no job and no `cron` line, and
the files of the scheduled workflows gain no step; the checks job that runs before each publication, also after a data
update, gains one, which notes the commit that is checked. Of the requests that the scripts of the jobs make, it removes
those to the EIA's web site (the twelve spreadsheet files of each weekly run, the file of the international series each
month and the two pages that the release watcher asked) and adds those to one host, `api.eia.gov`: two a run of the
weekly prices job, and one more for each after a server fault or no answer. One step of that job receives a secret. It
reads no international series through the interface: that reader is the next piece of work on the EIA.

No page of the site changes but the licence text of one source in About > Sources, and no figure of the site changes
with this release. Not known when it was written, and shown only by the first run of the weekly prices job on GitHub:
that the secret is there and that the interface accepts it, that the interface answers GitHub's machines when curl calls
it, and that curl is on them.

- **The weekly reader of the daily spot prices.** `pipeline/prices/fetch_prices.py` reads the twelve series through
  `pipeline/common/eia_api.py`, on the routes `petroleum/pri/spt` and `natural-gas/pri/fut`: two requests a run, 6
  seconds apart, twice a week. The history on the site is kept: it comes from the EIA's spreadsheet files, last
  downloaded on 17 December 2026; at each run the interface's values replace those of the last 35 days of each series.
  Before a series is written, the rows are checked (the unit, one description, no day twice, a latest day not older than
  the one held, at least half of the served days of the window found again and at least half of those with the served
  value). A series that fails keeps its files, the source records “<n> of 12 series refused (<reason>): <codes>”, and
  the run stays green; after a key error or a refusal by the host nothing more is asked in that run.
- **The key.** The interface asks for a key registered with the EIA. It is the repository secret `EIA_API_KEY`, which
  only the step “Fetch prices and rebuild data/prices” of `update-prices.yml` receives; the reader hands it to curl on
  its standard input, as a header, never in an address, a command line, a file or a log. Should a text repeat the key
  (an answer of the interface could), one filter takes it out before the text is shortened: the client passes through it
  what it prints of a request and the text of the errors of its own classes, and the reader passes through it the reason
  that it records and prints for a refused series (a reason can quote fields of a row) and the description of a series,
  which the builder writes into `data/prices`. A run by hand needs the variable; without it, as on a fresh clone, the
  daily prices keep the committed files and `eia-spot` is recorded as failed.
- **The program that asks.** On 22 December 2026 the edge of the interface refused the client name that the update jobs
  send and accepted curl, so the reader calls curl, which names itself. It is the one exception to the rule that the
  update scripts download through `pipeline/common/fetch.py`, written in the docstring of that file and in
  `docs/UPDATING.md`; a refusal of curl is recorded and nothing works around it.
- **The release watcher and the monthly job.** The watcher no longer asks the two pages of the EIA's web site on its
  list (oil transit chokepoints, energy security data) and reports them as not asked. The monthly job asks nothing of
  the EIA: each month it records `eia-intl` as failed, with the reason that the file is not read, and the pages keep the
  last file read.
- **The registry.** The entry of the daily spot prices says how they are now read, and where the key is kept; its
  licence text quotes four passages of the EIA's API Terms of Service Agreement, which the owner read in a browser on 22
  December 2026. The entry of the international series says that its file is no longer read. The reservation on the
  prices stays: the EIA gives Refinitiv as their source and no page read says whether they may be redistributed, so they
  keep their credit and have no download.
- **The quotations.** The passages of the agreement that the registry and the update guide quote are kept in
  `pipeline/tests/fixtures/eia_api_terms_quotations.json`, and tests hold the texts that quote them to it.
- **The documents.** `docs/UPDATING.md` has a new section, “The EIA interface and its key” (what is asked and why with
  such care, the secret, the failure texts and what to do, a run that sends nothing); the methodology says how the daily
  series are now made and what such a reading does not pick up; the README says which program reads the interface and
  under which agreement, and `NOTICE.md` what the agreement asks of the atlas.
- **The publication.** `deploy.yml` no longer cancels a deployment in progress (`cancel-in-progress: false` for its
  group `pages`): a push that arrives while a data update is being published, or a data update that ends while a push is
  being published, waits for the deployment in progress. The deployment of a data update names the branch, not a commit:
  with that change alone, its build would have taken a commit pushed while its checks ran, before that run had checked
  it. So `ci.yml` notes the commit that it checked out (a new step and an output `commit`) and the build job of
  `deploy.yml` checks out that commit, not the tip that the branch has reached since. `docs/UPDATING.md`, “One writer at
  a time”, says what waits, what is published and what a build or deployment job that is run again alone publishes. The
  issue “Site not republished: a check failed” now says to start “Deploy site” by hand, not to re-run the failed jobs,
  and promises a new try only of a data update that pushes new data; the notice of a repository where Pages is not
  enabled sends to the same start by hand. Only a run on GitHub shows that the noted commit reaches the build: the first
  is this release's own publication (see the known limits).

### Checks

The whole web suite was run on the last commit of code (`9cd62f1`): 1,471 tests, 1,470 pass and 1 skipped, none fails;
the size check gives 733 kB for the other scripts (budget 800).

**Published on 23 December 2026 at 20:38 UTC** (commit `1e80bf2`; GitHub's checks and deployment green in 33 minutes).
Before the push the checks that GitHub runs on a commit were rehearsed on a fresh clone that holds that commit alone:
the TypeScript check, 1,471 web tests (1,470 pass and 1 skipped), the validator of the data, 4,797 unit tests (186
skipped), the build, the size budget and the validator of the static pages. None fails. In the work tree, which also
holds the files downloaded from the publishers, the whole unit suite passes (4,797 tests, 74 skipped), and the 25 unit
files and the 8 web files that hold the record to its rules pass (1,537 unit tests and 178 web tests) as the tree is and
with the variables of a machine of GitHub. The first step of the monthly update job was rehearsed on a fresh clone of
that commit with the downloads that job makes: every step ended without error and no data file changed outside the
status files (`usda-psd` answered: unchanged; `usgs-mcs` answered: unchanged; `baci` answered: no newer version;
`eia-intl` was recorded as failed with the reason that its file is not read, and the earlier files were kept (see Known
limits)). On a served copy of the build of that commit the four browser scripts of a release pass (126 checks), the
scripts of the fourteenth, of the fifteenth, of the eighteenth, of the nineteenth and of the twentieth release pass (52,
153, 96, 292 and 143 checks), the script of this release passes (52 checks), and so does the script that sets nothing
but the clock of the page (39 checks; the About window says release 21). On the public site the same scripts make the
same checks and none fails: 126 for the four, 52, 153, 96, 292 and 143 for those of the fourteenth, of the fifteenth, of
the eighteenth, of the nineteenth and of the twentieth release, 52 for that of this release and 39 for the clock. The
build of this publication was given, as the ref of its checkout, the full hash of the release commit (GitHub's run
51426299630, the log of its build job), while the checkout of the checks was given no ref: the commit that the checks
noted reached the build on the road of a push. The road of a data update, which calls the deployment from its own
workflow, is shown by the first data update that publishes. The list of released route and lane ids was renewed from
that commit (the same 168 generated routes and 3,792 main lanes of 71 groups).

## Twentieth release (23 December 2026): what changed

A release of corrections: it corrects what the site and its update jobs already do, and adds no subject. It takes the
points that the readings of the eighteenth and of the nineteenth release had left (the 19 small points of the eighteenth
among them), the limit of the nineteenth on texts that followed a page's wording, what the update runs of 22 December
2026 showed, and what a last reading of the joined corrections found.

What it does not do: it adds no commodity, no layer and no source, no workflow, no job, no `cron` line and no step of a
scheduled job, and no script of the repository asks an address that it did not ask before. Steps of the existing jobs
change what they do (the one that finishes a data job, the monthly customs step and the weekly check of freshness), and
the monthly job asks FAOSTAT and the World Nuclear Association again sooner after a failure.

The figures of the site were renewed by the two update jobs on 22 December 2026, both started by hand, before this
release and apart from it: the monthly sources (the USDA's crop balances of December and the United States' customs
months to October 2026 among them) and the week's export grain inspections, to 17 December 2026. What the jobs could not
read that day is still so: the EIA's site answered HTTP 403 for the international series and for the twelve files of
daily spot prices, and one code of the European customs data answered HTTP 500. This release changes no figure of a
source: the files that its corrections build again change marks, labels, notes, links and the order of lines, and four
tables of apparent consumption give their world total to three significant digits, where it was two.

It does not bring the EIA's daily spot prices back: a reader of them through the EIA's interface for programs is the
next piece of work, and a reader of the EIA's international series follows; nothing of it is in this release, no
workflow reads the secret `EIA_API_KEY`, and the two sources stay as they are until the reader is published.

- **Texts that followed a page's wording are restated.** Two statements of the vessel pages on the very large and
  mid-size gas carriers, two on the chemical and handy tankers, the size notes of the Newcastlemax and chemical tanker
  pages, the note of the Simandou route and the impact line of its event are now in the atlas's own words; no figure
  changed. Tests hold every text of the built vessel class file to runs of five words at most with the passages kept of
  its pages, the EIA's excepted, and every text of the Simandou route and event to the same length with the sentences
  kept of the two news articles on that cargo.
- **Vessel size ranges name the atlas's own ends.** Under the tile “Size range” of the Capesize and the LNG carrier the
  line now says “lower end: Atlas convention”, of the VLGC “upper end: Atlas convention”, and the Newcastlemax band as a
  whole reads “Atlas convention”, where a publisher was credited for both ends. The static pages of the Capesize, the
  LNG carrier and the Newcastlemax say the same, and the “Size band” fold of the Newcastlemax keeps the credit of the
  article that its note restates. No end of a band changed.
- **LNG capacity: floors are marked and missing countries are named.** A country total that leaves out units with no
  capacity figure is marked “≥” before the figure in the tables of the LNG page (8 rows, in three of the four tables);
  the count of the units left out stays in the row's note, which the CSV and the country page give. The notes of the two
  construction tables name the countries that have no row, because their units give no capacity figure or one that the
  workbook gives as 0, and count the units by final investment decision status.
- **LNG capacity on the country pages and the note on damaged plants.** The two liquefaction lines, and the two
  regasification lines, stand together, the operating one first; the operating lines of Qatar and Russia name the plants
  that the atlas's map of LNG terminals marks as damaged or suspended, with the date of the mark, and say that the
  figure counts the units that GEM lists as operating; the lines under construction name the units that GEM marks
  Pre-FID. The note of the LNG page names together the plants of one country that share a status and its date.
- **Refined products.** The sentence under Products by country says that its six products are built from seven EIA
  series, two of them added in the column jet fuel and kerosene; Germany's figure of that column says that it is jet
  fuel alone, in the cell's mouse-over and in the CSV note; naphtha is in neither the clean nor the dirty group, and the
  page says that EIA has no series for it, so that the table of products by country has no column for it.
- **Concentration rows and key-figure tiles.** On Metallurgical coal, Potash and Refined products, the rows of the
  Concentration block that carried the name of another row are told apart (the two coke tables, the two potassium
  sulphate tables, four tables of top consumers), and Potash's two production rows name their basis. A key-figure tile
  whose note is opened takes the whole row, shows its note whole and is scrolled into view.
- **World totals of the apparent consumption.** For alumina, copper, aluminium and steel the line under the table prints
  the world total to three significant digits, where it was rounded a second time, to two (alumina 142 Mt and not 140,
  steel 1,820 Mt and not 1,800), and says whether it is USGS's world total or the atlas's sum of USGS's lines (USGS
  publishes 1,880 Mt for steel); the World row of the CSV file gives the same figure under USGS's name, no longer marked
  as an Atlas estimate. The notes under steel and alumina gave the sum as the world production as USGS gives it; they
  now say that it is the sum of USGS's lines. USGS's total for steel is 3.6% more than its lines add to and its table
  gives no reason; for alumina the two print the same figure.
- **Data years and the IMF's prices.** About > Sources gives the year of the data of five more sources of gas figures.
  The IMF's four monthly series say the day they were fetched, 1 December 2026, under the chart, in the mouse-over of
  their late price on the Price board and in About, and once late that they have not been fetched again since that day;
  the register of sources and the documents say that they were fetched, and no longer that a person saved the answers.
- **Route ends.** “Tianjin” on routes that carry no LNG opens the port of Tianjin, which now lists those routes, and no
  longer an LNG terminal; the port of Lagos lists the routes that name Apapa, and the port of Samarinda those that name
  Samarinda, Kalimantan; on the LNG route from Western Australia, “Jurong” opens the Jurong Island LNG terminal.
- **Update jobs: a refusal says why.** When the data checks refuse an update, both checks are run, and the log of the
  run and the issue give the last 8 lines of each check that failed.
- **Update jobs: a dropped update no longer counts against its sources.** A run whose update was dropped as a whole,
  refused by the checks or not pushed, is counted apart from a source's own failures: it does not count towards “Data
  update failing”, “Check failing” or staleness. The issue of a dropped update is closed only once no source is still
  recorded as dropped.
- **Update jobs: partial readings and earlier retries.** FAOSTAT and the pages of the World Nuclear Association are read
  again at the next monthly run while their record carries a failure. A partial reading of the customs data, European or
  of the United States, stays one failure and records the latest month that the site holds; the European one also says
  how many codes were read; About > New data dates a customs source whose entry carries a failure by its last attempt.
- **Checks before and after a publication.** The validator of the data refuses an emptied reserves, capacity or products
  table, a products row without a total and a world total whose source is not registered. The browser check of sources
  and years opens the Natural gas, LNG, Uranium and Aluminium pages and Canada's country page too (201 pages in all) and
  measures the gap between the figures of the products table. The weekly freshness check opens an issue once the two
  reserves lists read by hand were read more than 396 days ago (they were read on 2 December 2026).
- **Tests and documents.** No test and no browser script names a path of one machine, and a test refuses one; saved
  copies of pages are found by their file names through `SAVED_PAGES`. The documents and this record name the owner and
  a visitor without a pronoun, the summary of the sanctions event of 6 April 2018 repeats a name where it used a
  pronoun, and a test fails on such a word in any text file of the repository. Five checks of the browser scripts of the
  eighteenth and of the nineteenth release asked for a form or a sentence that this release replaces, and were reworded
  to ask for the new one. This record counted the company entries of the two lists together (435, 120 with a dated
  figure) under the commodity pages: each list now has its own count, and the records of past releases keep theirs.

### Checks

The whole web suite was run on the last commit of code (`16a9a35`): 1,471 tests, 1,470 pass and 1 skipped, none fails;
the size check gives 733 kB for the other scripts (budget 800).

**Published on 23 December 2026 at 13:24 UTC** (commit `4289472`; GitHub's checks and deployment green in 34 minutes).
Before the push the checks that GitHub runs on a commit were rehearsed on a fresh clone that holds that commit alone:
the TypeScript check, 1,471 web tests (1,470 pass and 1 skipped), the validator of the data, 4,697 unit tests (185
skipped), the build, the size budget and the validator of the static pages. None fails. In the work tree, which also
holds the files downloaded from the publishers, the whole unit suite passes (4,697 tests, 73 skipped), and the 25 unit
files and the 8 web files that hold the record to its rules pass (1,520 unit tests and 178 web tests) as the tree is and
with the variables of a machine of GitHub. The first step of the monthly update job was rehearsed on a fresh clone of
that commit with the downloads that job makes: every step ended without error and no data file changed outside the
status files (`usda-psd` answered: unchanged; `usgs-mcs` answered: unchanged; `baci` answered: no newer version; the
file of `faostat-wna` was refused by its reader, which kept the earlier files (see Known limits)). On a served copy of
the build of that commit the four browser scripts of a release pass (126 checks), the scripts of the fourteenth, of the
fifteenth, of the eighteenth and of the nineteenth release pass (52, 153, 96 and 292 checks), the script of this release
passes (143 checks), and so does the script that sets nothing but the clock of the page (39 checks; the About window
says release 20). On the public site the same scripts make the same checks and none fails: 126 for the four, 52, 153, 96
and 292 for those of the fourteenth, of the fifteenth, of the eighteenth and of the nineteenth release, 143 for that of
this release and 39 for the clock. One of the four was run twice there: in its first run, a few minutes after the
deployment, one of the 163 requests of the script of the "Weekly port traffic" block for a port's traffic file was not
answered with the file and one check of 29 failed; asked again by hand, the file came with the bytes of the commit, and
the second run of the script, whose count is in the figures above, passed. In the rehearsal of the monthly job the
reader of `faostat-wna` stopped on the World Nuclear Association's page of uranium mine production, which was rebuilt on
8 December 2026 and holds no table any more: the uranium production figures of the site stay those read on 22 November
2026 until the reader is corrected, and FAOSTAT's files, which that reader asks after the page, are not read again
either. The list of released route and lane ids was renewed from that commit (the same 168 generated routes and 3,792
main lanes of 71 groups).

## Nineteenth release (20 December 2026): what changed

A release of freight, metals, energy and agriculture data. Freight: pages for 83 more ports, official notices on the
Panama Canal and Suez Canal pages, the EIA's quarterly flows through eight passages and the share of the United States'
exports by customs district. Metals: the study groups' totals for copper, lead and zinc, three USGS tables that no page
showed, platinum-group production and the output of aluminium against its capacity. Energy: coal by type, pair, port and
rank on the two coal pages (by rank on the Thermal coal page only), and notes on the Crude oil page. Agriculture: the
pace of the weekly export inspections of four grains. Every figure shows its source and its year. The pages keep their
earlier tables and figures, with two exceptions: the transit figure of the Panama Canal moves to the Authority's newer
fiscal year, and the platinum-group production table gains a second year and a line for the other countries. Some counts
move with the additions: the "Key infrastructure" block of 23 commodity pages counts the new ports (four of them,
chromium, sulphur, ferrous scrap and barley, had no such block before), the country pages list the new ports and the
lines of the new tables, the tile "World top-10 in" of Spain counts 17 commodities, not 16, and the block
"Concentration" of the aluminium, ferro-alloys and platinum-group pages gains a line for each of the new tables (smelter
capacity, ferrosilicon producers, platinum and palladium mine production). The notes that changed are named below.

What it does not do: it adds no commodity and no layer, no workflow, no job and no `cron` line, and no script of the
repository makes a new request but the one new step of the existing weekly prices job (the US grain export inspections:
one request for the listing page, and a file only when the listing says it changed). The same reader has a first load
that a maintainer runs by hand (`pipeline/season/fgis.py --first-load`: the robots file, the listing and the six yearly
files, about eight requests), and no job runs it. The other sources were read once, by hand or by a program, on the
dates that the source lines and the notes give. No step, job or outside request is added to the job of the 15th of each
month, which reads the yearly and the monthly sources: when it rebuilds the commodity pages and the freight files, its
builders also write the coal blocks, the new USGS tables and the passage notices again, from the files that the job
already downloads and from files kept in the repository. The port layer, the file of the customs districts and the file
of the study groups' figures are written by commands that a maintainer runs (`docs/UPDATING.md`), and the pace files by
the weekly step: the job of the 15th leaves them as they are.

The work on this release stopped on 9 December 2026 and was taken up again on 20 December 2026. The scheduled jobs went
on in between and their data are in the tree (the updates of 10, 11 and 17 December 2026): the transits of the passages
to 13 December, the weekly traffic of the ports to 11 December, the daily prices to 15 December and the monthly series
to November 2026. The weekly inspections did not move in those days: the step that reads them is new in this release and
no job has run it, so the pace files are those of the reading of 8 December 2026 and end with the week that ended on 3
December 2026. A week that the Service has published since then is expected to be read by the first run of the new step
once the release is published (the job runs on Wednesdays at 21:43 UTC and on Thursdays at 09:43 UTC, and can be started
by hand), and to be on the site once that run has committed it and the site has been published again. Three things went
wrong in those days, all faults of the atlas's own jobs and checks and not of the data, and all are corrected here: the
monthly update of 16 December 2026 was discarded whole for one row that had rightly left a country page; in the same run
the digest "What changed" could not be rebuilt, because the USDA's file, the one source that had new data, is dated by a
year alone; and the freshness check of 15 December opened two issues "Data stale" for series whose new month was read
two days later. A fourth fault of the same kind was found before it could happen, by rebuilding the discarded update
offline and running on it the checks that GitHub runs after a data update: two tests held figures of the November
edition of the USDA's file, one of them through a sentence of `METHODOLOGY.md`, so that the December figures would have
reached `main` without the site being republished. The tests and the sentence are corrected too. One more thing is not
the atlas's to correct: the EIA's international file, as the EIA served it on 20 December 2026 (its data file is dated
18 December), lacks two families of series that the pages read; no monthly update has met it yet, and the reader of that
update refuses such a file, so the next one is expected to keep the edition of 19 November 2026 (see Known limits).

Three issues that the jobs opened in those days were still open on 20 December 2026: "Data stale: bls" and "Data stale:
dallasfed" (15 December), expected to close at the next weekly check (Mondays at 13:37 UTC) now that both sources have
been read with November 2026 (on 17 December 2026), and "Data update discarded by the data checks" (16 December),
expected to close at the next monthly update that the checks accept. Until that update (the job scheduled for 15 January
2027, or a run started by hand before it) the site keeps the figures of the November edition of the USDA's file, and the
Data freshness tab says "The last check did not complete. The site keeps the last good data." under six rows, those of
the sources that the monthly job reads (the USGS, the USDA, the EIA's international data, FAOSTAT and the World Nuclear
Association, Eurostat and the Census Bureau). Seven sources of that job (those of these six rows and CEPII's BACI, whose
row reads "Checked by hand"), not only `eia-intl`, stand at one failure each: a failure of one of them at the next run
is its second in a row, the count from which an issue names it.

- **Freight: pages for the ports that the lanes name.** 83 ports were added to the port layer, which has 273 ports now:
  the ports of the lanes that had no asset and carry at least 10 Mt of pair-end tonnage (`THRESHOLD_KT`, an Atlas
  assumption), placed at the position of the IMF PortWatch ports table by `pipeline/infrastructure/lane_ports.py` (77 by
  its rule, 6 by the table of `lane_ports_review.json`; 6 aliases add the engine's code to an existing asset; 12 ports
  are held back, each with a sentence, and Gibraltar is undecided because its country is not in the country list). A new
  port shows the commodities of its largest customs groups (at most three, by the tonnage of the pairs whose typical
  port it is, so that a lane that names the port only among its options adds none: Huangpu lists two soybean lanes and
  Tianjin four LNG lanes without that commodity), its lanes and a note that says where its position comes from; 72 of
  them also carry a World Port Index block, which then has 210 ports. They have no PortWatch id on purpose, so no weekly
  series, and no figure of output or capacity and no limits of their own; their pages read "Status not stated". The
  share of the lanes' pair-end tonnage that ends at a port with a page goes from 72.94% to 94.12%, and the countries
  that have a lane and a port page from 55 to 83 of 146. The ends of the routes in `data/freight/routes.json` link to
  the new port assets where the route names one (82 ends of 71 routes do, and 20 ends carry no link; an LNG route whose
  end names an LNG terminal keeps the terminal, as the route from Qalhat does), with one exception: the 16 ends named
  Tianjin of routes that carry no LNG still open the page of the LNG terminal Tianjin LNG (Sinopec, Nangang) and not the
  new port page, by an entry of `ALIAS` in `pipeline/infrastructure/route_assets.py` that is older than this release
  (see Known limits). The country profiles list the new pages. For the maintainer, `docs/UPDATING.md` gives the steps,
  among them `lane_ports.py` and, after a block of the coverage matrix turns present, `build_coverage.py --raise-floor`.
- **Freight: official notices on the Panama Canal and Suez Canal pages.** Each page has a block "Official notices" made
  of dated notices, each of two sentences of the atlas about a page of the canal's own authority, with the page's
  address and the date it carries or the month it was read (`data/freight/passage-notices.json`, written by
  `pipeline/freight/build_passage_notices.py`): 4 for Panama (among them the advisory of 2 December 2026 on the maximum
  draft, and the results of the fiscal year) and 2 for Suez, both links. The Panama Canal Authority's terms restrict
  commercial copying, so the sentences are the atlas's own words, with no lake level and no toll; the registry entries
  `pca-stats`, `pca-notices` and `sca-notices` end "terms to be confirmed". The Suez Canal Authority's site refused the
  atlas's request for its circulars page on 8 December 2026 (HTTP 403), so no Suez circular and no rebate is printed.
  The transit figure of the Panama Canal page is the fiscal year 2026 count of the Authority (13,951 transits, 13,404
  the year before), with its tonnage (521 million PC/UMS tons) in the Authority's own unit. The note of that figure no
  longer gives the count of transits by set of locks, which it gave for the year before; the notice of the fiscal year
  gives the share of the tonnage that went through the Neopanamax locks.
- **Freight: the EIA's quarterly flows through eight passages.** The passage pages of Malacca, the Danish Straits, the
  Bosphorus (the Turkish Straits) and the Panama Canal show oil, and seven passages show LNG (Hormuz, Suez, Malacca, the
  Danish Straits, the Turkish Straits, Panama and the Cape), from the EIA's Global Energy Security Data of 16 November
  2026: 31 quarterly entries in all. The 22 new ones give the third quarter of 2026 beside the same quarter of the year
  before, so that the "Before" line compares like with like; the 9 oil entries that Hormuz, Suez, the Bab el-Mandeb and
  the Cape already showed keep their quarters (the second quarter of 2026 as "Before", and the fourth quarter of 2025
  for Hormuz). The Bab el-Mandeb has no LNG entry: its cells for the third quarters of 2026 and of 2025 are dashes, the
  EIA does not say whether a dash is zero or missing, and the atlas never reads a dash as zero. No world total, no
  series of quarters, no download and no conversion of billion cubic feet. The "Calendar years" lines of the passage
  pages carry a second line by ship type, from PortWatch's yearly volumes.
- **Freight: the United States by customs district.** `data/freight/port-split/usa-load.json` holds 12 groups: ten of
  the Census Bureau's export file of December 2024 (vessel shipping weight, by customs district and destination), coal
  from the EIA's file in tonnes, and crude oil from the Census Bureau's quantity in barrels, for all destinations only.
  It is written by `pipeline/freight/build_port_split.py` from tracked caches (the reader is
  `pipeline/trade/us_districts.py`). The block "Customs districts of export" on the lane pages and the line "Districts"
  in the folded section "Freight" of the country page (the five largest districts, with no "Other") are estimates of the
  atlas made from the Bureau's data and, for coal, from the EIA's file, with no CSV and no download; the gateway port
  stays the routing point of the lane. A Census group is built only if its vessel weight is between 0.5 and 2 times the
  tonnage of the group's main lanes; the groups of crude oil and coal come from their own sources, and no group by
  terminal is published. The line "Districts" names the basis of its shares in its own text (in barrels for crude oil,
  of the vessel shipping weight for the Census groups, of the tonnes for coal). The registry text of the Census file
  says that the site prints totals by product, country and customs district. On the lane pages that show the block, the
  sentence that said that no source splits the trade between ports gives way to one that says that the split is a
  statistic of the whole country's exports, not of the lane's cargo; the lanes that have no block (LNG among them) keep
  the earlier sentence.
- **Energy: coal by type, pair, port and rank.** New folded blocks on the two coal pages, three on both and a fourth on
  the Thermal coal page (`data/commodities/coal/blocks.json`, written inside the run of `build_commodities.py` by
  `pipeline/commodities/coal_blocks.py`): exports by type for 14 exporters (EIA, 2025), pairs in 3 groups, one for each
  source and never added (the table of Australia's Department of Industry, Science and Resources, the United States as
  declared, Queensland producers' sales; 2024), exports by port, and, on the Thermal coal page, production by rank for
  10 countries (EIA, 2025), with a line under it that names the two quoted grades (the Pink Sheet's Newcastle and
  Richards Bay coals, 2026). The Australian figures come from table 41 of the Department's workbook, downloaded by hand
  and read into `pipeline/cache/aus_req_coal.json` by `pipeline/trade/aus_req_coal.py`. The destinations of the United
  States and Queensland groups keep a floor of 0.5 Mt. The validator refuses a total across the groups. The coal blocks
  offer no CSV file.
- **Energy: notes of the Crude oil page.** The Malaysia note quotes the cause that the EIA states (Today in Energy); the
  Iran note cites the EIA's estimates of its exports beside the customs figures and keeps them out of every flow, lane
  and table; the importers table notes the imports of a country above 3 times its oil demand and above 10 Mt (Panama
  only, in 2024; the two thresholds are Atlas assumptions, `IMPORT_DEMAND_RATIO` and `IMPORT_DEMAND_MIN_MT` in
  `build_commodities.py`); the United States exports row gives the share by customs district. The CSV file of the
  exporters table no longer carries the Iran warning, so that the EIA's estimates of Iran's exports are in no cell of
  the file: a short warning, which names no country and sends to the notes of the commodity page, stands in the note of
  its total row (`csvCaveat` in `web/src/lib/rankedCsv.ts`). The same notes changed where the atlas repeats them: on the
  country pages of Iran, Malaysia, Panama and the United States, on the lane pages that carry the Malaysia warning and
  in the Route finder, which prints the Iran and the Malaysia warnings.
- **Metals: the study groups' totals.** The copper page shows three figures of the ICSG's press release of 23 November
  2026, marked preliminary; the lead and zinc pages show two figures each of the ILZSG's forecast of 19 October 2026,
  marked forecast, and the ratio of refined to mine lead supply (3.1) computed from them. The block is folded and
  disappears when its release is older than 75 days (copper) or 200 days (lead and zinc). The figures are kept in
  `pipeline/commodities/cited_totals.json` (the number as printed, found once in the quoted sentence), read by
  `pipeline/commodities/cited.py` and written to `data/reference/metals.json`. They rest on the groups' sentence that
  allows reasonable extracts to be quoted for comment; no file is offered and the bulletins that the groups sell are not
  used.
- **Metals: the USGS tables that no page showed.** Primary aluminium smelter capacity at year-end (12 countries, 2025,
  USGS estimates for the later year), ferrosilicon production (13 countries, 2025; the USGS world total excludes the
  United States and the note says so) and the molybdenum and natural graphite blocks of the United States. The apparent
  consumption of alumina by country (12 countries in 2024, with their shares of the world; the table's source line
  prints that world as 140 Mt and its note gives the USGS's figure, 142 Mt of alumina) is an estimate of the atlas built
  as copper's is: USGS alumina output plus imports minus exports; "Consumption" is a choice of "Colour countries by" on
  the bauxite and alumina page. The file's "NA" is no longer read as a blank: the notes of six pages (rare earths, tin,
  silver, zinc, lead and manganese) name the countries marked NA, in words that differ from those of a withheld figure
  ("W"), which the note of the ferro-alloys page now names. A statistic of the capacity and ferrosilicon tables that the
  USGS renames is a warning, not a stop, of the monthly rebuild (`USGS_EXTRA` in `pipeline/commodities/metals.py`),
  while a renamed statistic of the alumina estimate, or of the platinum or palladium mine production that the production
  table of the platinum-group page adds up, stops it; and the guard of the update refuses the whole update when a page
  loses a block of the coverage floor (ferro-alloys production, bauxite consumption).
- **Metals: platinum-group production and aluminium output against capacity.** Two tables of mine production in 2025,
  platinum and palladium (USGS, converted from kg), whose world lines are the sums of the USGS's lines (168.7 t and
  194.1 t; their notes give the USGS's rounded world totals, 170 t and 190 t), and a second year in the table of the
  metals together, with the line of the producers that the USGS does not name. The aluminium page has a folded block
  "Output against capacity": the USGS output divided by the USGS year-end capacity of the same year, for the 12
  countries that both tables list, with a world line of 93%. It is arithmetic of two USGS figures, not an estimate, and
  a ratio can exceed 100%.
- **Agriculture: the pace of the season on four pages.** The pages of wheat, corn, soybeans and sorghum have a folded
  block "US export inspections" (`web/src/components/PaceBlock.tsx`, `web/src/lib/pace.ts`): the cumulative weekly
  inspections of the marketing year against the year before, the average of up to five complete earlier years (three are
  needed, the atlas's own choice) and the USDA's forecast or estimate of the year's exports, and a strip of the share of
  each calendar month. The data are the four pace files of `data/commodities/pace/`, written from three caches
  (`pipeline/cache/fgis_weekly.csv`, `fgis_monthly.csv` and `fgis_meta.json`): the atlas keeps the sums of the weight by
  grain, week and month, never a destination or a port, and offers no download; the only rows of the files in the
  repository are the 112 of a test fixture (`pipeline/tests/fixtures/fgis_sample.csv`: 11 columns of each row, cut from
  the files of 2025 and 2026, with no destination and no port), which `NOTICE.md` names. The weeks run to the one that
  ended on 3 December 2026 (read on 8 December 2026). They are inspections, not sales and not customs exports. The
  coverage matrix has 12 blocks: the new one, "Pace", applies to the softs and agriculture family only, and its cell
  reads "Missing" on the pages of that family that have no pace file.
- **Agriculture: one new step of the weekly prices job.** `pipeline/season/fetch_season.py` reads the listing page of
  the Federal Grain Inspection Service on the two weekly runs of the job, and a year's file only when its "last updated"
  text changed. The step is no new workflow, no new job and no new `cron` line; it has a limit of 10 minutes of its own
  and can fail without failing the job, whose limit rises from 55 to 65 minutes. The Monday check watches the source by
  the rule of the daily data once the first run has recorded it (until then the check says nothing of it): it is late
  when its latest day is more than 21 days old. A refusal keeps the caches and the pace files and is a failure of the
  source `usda-fgis` only; the guard refuses a pace file whose weeks got shorter, whose last Thursday went back or whose
  marketing year is gone. The Data freshness tab tracks the source and has a family "Season and climate" for it, but
  both appear only when the site is next published after the first run of the step on the published code has written the
  entry of `usda-fgis` in `data/_status` (a run that changes nothing but the status files pushes them without publishing
  the site again); until then the tab shows no row for it and the block of each page gives the week of its last figure.
  The Data freshness tab of the About window and `DATA_SOURCES.md` name the weekly inspections among what the job reads.
  The first run on GitHub (what the runners are served, and how long the yearly files take) is confirmed only by a real
  run.
- **The update jobs, the Guide and the documents: corrections made on 20 December 2026.** (1) The before-and-after guard
  (`web/scripts/guard-data.mjs`) counts the entries of a list that sits inside the rows of a file as one sum over those
  rows, so that a row that leaves takes its whole history out of the sum. In `data/countries/profiles/ETH.json` the
  exports went from 11 rows to 10, under a tenth, and the histories inside them from 130 entries to 108, more than a
  tenth: the guard refused, and the job discarded the whole update. The row that left is Ethiopia's corn exports of
  2026/27: the December edition of the USDA's file sets them to zero, a row of zero is not listed, and the row held a
  history of 22 entries. In the country profiles the guard now judges such lists once over the folder
  (`compareProfileFolder`) and the lists of rows file by file as before; the other files keep the rule per file and per
  list. (2) The digest (`pipeline/common/changes.py`) dated a source's new data with a function that reads a day or a
  month; `usda-psd` and `usgs-mcs` record a year alone. `data_to_words` now writes the sentence for any value ("the 2026
  edition" for a source kept by edition, "new release" for another year alone), and the About window uses the same words
  (`dataToWords` in `web/src/lib/status.ts`). (3) The lateness of a monthly series that the weekly job reads: late from
  00:00 UTC of the 25th of the second month after its latest month, which is the 15th plus `WEEKLY_READ_DAYS` (7 days)
  plus `READ_MARGIN_DAYS` (3 days), in `pipeline/common/staleness.py` and its mirror `web/src/lib/status.ts`; the two
  customs sources keep their rule (late from the 18th), and the Price board, the price drawer and the line under the
  charts keep their own mark (`isLate` in `web/src/lib/prices.ts`: late from the 15th of the second month, which says
  that the atlas holds no newer value yet). (4) The Guide (`web/src/lib/guide.ts`) lists mb/d, bcf/d and the word
  "alumina" after a unit (its second list of units is headed "Symbols and words" for it), and its expression that splits
  a unit is made from the list of the base units, so that the two cannot drift apart. (5) The note of the alumina
  consumption table agrees with its count ("1 is left out", `left_out_words` in `pipeline/commodities/metals.py`). (6)
  The reader of the EIA's international file (`src_eia` in `pipeline/annual/update_annual.py`) names the families of
  series that a refused file lacks before it gives the count of series. (7) The checks that follow a data update include
  the whole unit suite, and two of its tests held figures of one edition of the USDA's file, which the USDA revises
  every month. One recomputed, from the tables of the day, the sentence of `METHODOLOGY.md` (bullet "Currencies") that
  gives the counts behind the choice of the six currencies: how many of the 102 import and export tables of the 51
  commodity files each country is among the three largest of. The other typed three shares of the wheat import tables.
  The sentence now says that the tables were counted as they stood on 1 December 2026 and that the count is not made
  again with them; the three largest of each table on that day are kept in
  `pipeline/tests/fixtures/commodity_top3_2026_12_01.json`, written from the commit that brought the sentence
  (`9df5e0d`) by the command that the file records, and the tests hold the sentence to that record
  (`pipeline/tests/test_ecb_sources.py`). The test of the wheat imports now compares the page's table with the history
  file: the same marketing year and the same world total, every row equal to the history's value for that year, no
  country left out and the largest first (`pipeline/tests/test_history.py`). A search for the same fault found the
  coffee production typed in `test_agri_pages.py`, the list of the USDA's tables that the out-of-line rule flags, typed
  in `test_history.py`, and figures and marketing years of the USDA typed in `test_agriculture_balance.py` and
  `test_clean.py`, whose tests of that file run only where the downloaded file is present; each now reads the files or
  states a rule. `docs/UPDATING.md` gives the rule: a test must not hold a value that a scheduled update moves. (8)
  `NOTICE.md` and `METHODOLOGY.md` said that no row of the grain inspection files is kept and that the files stay
  outside the repository. That is true of the caches and of the pages, not of the tests: two fixtures hold a part of the
  listing page (`pipeline/tests/fixtures/fgis_listing.html`) and 112 rows of the files of 2025 and 2026, cut to eleven
  columns, with no destination and no port (`pipeline/tests/fixtures/fgis_sample.csv`). `NOTICE.md` now names both and
  `METHODOLOGY.md` names the rows, and a test holds the sentence of `NOTICE.md` to the fixture
  (`pipeline/tests/test_season_sources.py`). A second reading, the same day, found the same in older sentences:
  `NOTICE.md` said of several sources that the atlas copies no text of their pages, and of the European Central Bank's
  file that the repository keeps no copy of it, while the files that the tests read (`pipeline/tests/fixtures/`) keep
  short passages of the cited pages, word for word, and cuts of a few publishers' files, pages and answers. `NOTICE.md`
  now has one entry, in its list of the data files kept in the repository, that says what the folder holds by kind
  (quotations, cuts of publishers' files, rows made up for the tests, the atlas's own records), that no page shows these
  files and that each keeps its publisher's terms; the sentences of `NOTICE.md` and of `METHODOLOGY.md` that said
  otherwise (on the Wikipedia passages, the European Central Bank's file, the unit definitions, the World Port Index,
  the Census Bureau's records, the press reports, the Panama Canal Authority's pages and the two sources that are only
  linked) say what the tests keep, and so does the field on access of two entries of the registry of sources
  (`usda-fgis`, `census-trade-monthly`). A new test holds the entry to the folder: every file is named, no name is
  without a file, and no file of the folder stands under `data/` or `web/public`
  (`pipeline/tests/test_fixtures_notice.py`). Independent readers of this record found both on 20 December 2026, and
  three more read the second correction before it was committed. What these three found is in it: the entry also says
  that four records hold the atlas's own route definitions in place of passages of a guide of the Baltic Exchange that
  was not saved, that the Wikipedia passages are kept with their spacing normalised and their footnote marks left out,
  and that seven of them also stand in two test scripts, which the test counts; the row of the press reports says what
  is shown of an article's own words (a title where it is the name of a source, and a run of six words and one of eight
  in two restated facts on the first Simandou cargo); the row of Wilhelmsen says that two statements of the vessel pages
  follow its page's wording closely, which is a known limit below; the registry says that the title of the Panama Canal
  Authority's release of 14 June 2021 is the name of its entry (`pca-vessel-requirements`), and that the concordance
  file kept with the Census records of the tests is a cut (`census-trade-monthly`). The registry's other sentence that
  the atlas copies no text of pages of the Authority (`pca-stats`) is unchanged: it is said of the atlas's own texts,
  which a test holds to that rule, and the new entry of `NOTICE.md` says so. Of what a page of the site shows, two
  sentences change with these two commits, both in the list of sources of the About window: the licence texts of
  `pca-vessel-requirements` and of `census-trade-monthly`. The field on access is served in `data/sources.json` and
  shown on no page.

### Checks

The whole web suite was run on the last commit of code (`9859990`): 1,438 tests, 1,437 pass and 1 skipped, none fails;
the size check gives 729 kB for the other scripts (budget 800).

On 9 December 2026 two independent readers who had built none of this release read the joined tree as it stood that day
(`1d0e1d3`): before the corrections that followed their reading, before the data updates of 10 to 17 December 2026 were
merged into it and before the corrections of 20 December 2026, none of which they read. One looked for what the joining
of the parts may have broken: the 5 merge commits against both of their sides (no added line lost), the registry of 79
entries against its mirror files (no difference), and every tracked file derived from the port layer or from the
registry, rebuilt by its builder on a scratch copy and compared byte for byte (the country profiles, the coverage file
and its floor, the World Port Index files, the port-split file, the price index, the routes: none stale). The other
looked at what a visitor sees, in a browser at three sizes (1440x900, 820x1180 and 390x844): about 60 views and the tabs
of the About window, with no console error, no failed request and no page or block overflowing; the CSV downloads of the
new tables were opened and read, search found the three new port pages that were tried (Trieste, Huangpu and Ras Laffan,
at two of the three sizes), and three older pages (Copper, the port of Rotterdam and the world view) were opened again
at the three sizes to see that nothing broke.

A third reader looked for what the two had left out and compared the printed figures of 6 blocks with the publishers'
saved files: the weekly inspections (every week of the four pace files re-summed from the 6 yearly files of the USDA, 24
marketing years, no mismatch), the 31 quarterly entries of the EIA's passage tables, coal by type and by rank for 8
countries and the world against the EIA's file (equal to within 0.001 Mt), the platinum and palladium rows and the 12
aluminium capacities against the USGS file, and the figures of the Panama Canal notices against the saved pages. The
yearly sums by ship type of the passage files were compared with the yearly totals of the same files, not with a
publisher's file: they agree to the rounding. No printed figure was found wrong. The readers found no blocking and no
serious point, and 4 small ones: 3 are corrected in this release (a sentence of METHODOLOGY.md on the section numbers
that are not in use; the paragraphs of METHODOLOGY.md that described LNG by terminal as if the pages showed it; the
basis of the shares on the "Districts" line of the country page of the United States), and the fourth is the missing row
of the Data freshness tab, under Known limits. Not compared with a saved publisher file by this reading: ferrosilicon,
the alumina consumption table, the totals of the study groups for copper, zinc and lead, the crude oil rows for Iran,
Malaysia and Panama, the Australian coal pairs and ports, the district shares (those of crude oil were checked only
against the total of the atlas's own cache of the Bureau's quantities, 1,497 million barrels), the positions and codes
of the 83 new ports, and the texts of the Suez Canal notices. Nor did these readers judge the drawing of the world map
with its 273 ports (density, overlap, names): the world view was opened only as one of the three older pages. The code
of the weekly step of the grain inspections was read by them and not run. Nor did they run the tests that this release
adds or changes (one test file of the data checks was started and not seen to its end) or try whether those tests can
fail: the whole suites are run apart from this reading, the web suite above and the unit suite after this record. The
corrections that followed (those of 9 December 2026 and the two sets of 20 December 2026) were each read against the
files, and their tests run and tried, by two or more readers who had not written them, before they were committed.

The discarded update was rebuilt offline, in clones of this tree, from the files that the job of 16 December 2026 had
saved (its artifact `raw-annual`). Before the correction the guard refuses the rebuilt files with two lines:
"countries/profiles/ETH.json: $.exports[].hv lost 22 of its 130 rows, more than a tenth", which is the line that the job
of 16 December 2026 wrote in the status file and in its issue (the job's log does not show the guard's output when the
guard refuses), and the same for `$.exports[].hr`; after it the guard accepts them (165 files change). The same rebuild
from the files of November changes no file. The checks that GitHub runs after a data update (the type check, the web
suite, the validator of the data, the unit suite in a clone without the downloaded files, the build) were then run on
the rebuilt December files: the unit suite failed on the two tests of part (7) above, and with their correction every
step passes. To look for other tests of that kind, the same was done on synthetic revisions of the USDA's file, which
are test inputs and are never committed: every non-zero figure of the marketing years from 2024/25 on, then of every
marketing year, multiplied by a factor between 0.93 and 1.07, and a third file with factors between 0.80 and 1.20,
rebuilt with the file itself in place so that the tests that need it run. Before the correction the first two failed the
two tests and the test of the coffee production, and nothing else; the third, made once those were corrected, failed
three more, among the tests that need the file. With the correction every step passes on the second of them, and the
tests that were changed pass on all three. The rebuilds and runs before the correction were made on the tree as it stood
before it (the commit `cd3d34f`), those with the correction on the tree of the commit `8a6cda8`, and those on the third
synthetic file in the working copy of the correction, before it was committed. The two commits that follow `8a6cda8` are
part (8) above: they change documents, test files and, in the registry of sources, texts of four entries (the field on
access of two, the licence of two), on which no figure of a data update depends; the tests that read these documents and
the web suite were run on the last of them, and the whole unit suite comes after this record, as said below.

**Published on 20 December 2026 at 21:13 UTC** (commit `56fb294`; GitHub's checks and deployment green in 32 minutes).
Before the push the checks that GitHub runs on a commit were rehearsed on a fresh clone that holds that commit alone:
the TypeScript check, 1,438 web tests (1,437 pass and 1 skipped), the validator of the data, 4,597 unit tests (162
skipped), the build, the size budget and the validator of the static pages. None fails. In the work tree, which also
holds the files downloaded from the publishers, the whole unit suite passes (4,597 tests, 22 skipped), and the 24 unit
files and the 8 web files that hold the record to its rules pass (1,482 unit tests and 178 web tests) as the tree is and
with the variables of a machine of GitHub. The first step of the monthly update job was rehearsed on a fresh clone of
that commit with the downloads that job makes: every step ended without error, and 168 data files changed outside the
status files, with three other files that the job rebuilds (`pipeline/cache/trade_checks.json`,
`pipeline/commodities/QA.md` and `web/public/changes.atom`); the validator and the guard of the data accepted them
(`usda-psd` delivered an updated file; `usgs-mcs` answered: unchanged; `baci` answered: no newer version; `faostat-wna`
was not asked (checked recently); the file of `eia-intl` was refused by its reader, which kept the earlier files (see
Known limits)). On a served copy of the build of that commit the four browser scripts of a release pass (126 checks),
the scripts of the fourteenth, of the fifteenth and of the eighteenth release pass (52, 153 and 96 checks), the script
of this release passes (292 checks), and so does the script that sets nothing but the clock of the page (33 checks; the
About window says release 19). On the public site the same scripts make the same checks and none fails: 126 for the
four, 52, 153 and 96 for those of the fourteenth, of the fifteenth and of the eighteenth release, 292 for that of this
release and 33 for the clock. The script of the Freight market now page was run twice on the public site: its first run,
two minutes after the deployment ended, failed one check and stopped, because the site did not answer one of its 28
requests for the weekly files of the passages with the file; the 28 files of the public site were then compared byte for
byte with those of the commit (no difference), and its second run, about twenty minutes later, passes in full. The list
of released route and lane ids was renewed from that commit (the same 168 generated routes and 3,792 main lanes of 71
groups).

## Eighteenth release (8 December 2026): what changed

A release of energy data. The Crude oil and Natural gas pages have a table of proved reserves by country, a key figure
and a "Reserves" colouring of the map; the LNG page has four tables of liquefaction and regasification capacity by
country, and the country pages a capacity line; the Refined products page has a table of demand by product for the
largest consumers and the world, with the share of clean products against fuel oil. Every figure shows its source and
its year. The tables and figures that these pages held before do not change; some of their notes do.

What it does not do: it adds no commodity and no layer, no workflow, no job and no `cron` line, and no script of the
repository makes a new request. The two articles of the reserves were fetched once, on 2 December 2026; the LNG workbook
was downloaded by hand through the publisher's form; the EIA's products come from the file that the monthly job already
downloads (the EIA's International Energy Data), so that the products table is the one part of this release that a
scheduled job builds again.

- **Proved reserves of crude oil and natural gas.** Each of the two pages has a table "Reserves", a key figure "World
  reserves" and a row of the concentration block, with the source and the year of every figure. The oil table has 42
  countries, 2024, in billion barrels (Gbbl): the column of OPEC's Annual Statistical Bulletin 2025 as Wikipedia's list
  of proven oil reserves gives it, in millions of barrels on the page (the division by 1,000 is a change of prefix, not
  an Atlas conversion), with a year inferred from the edition. That column leaves out oil sands, so Canada is not in the
  table; its world figure, 1,566.9 Gbbl, is the column's own line and leaves them out too, so that the shares are of a
  smaller total than other publishers' world, and the row "Not given by country" (32.0 Gbbl) holds the rest of that
  line, among it the 4.3 Gbbl that the column gives for Canada. The gas table has 101 countries, 2021, in billion cubic
  metres (bcm): the column headed "U.S. EIA (2021)" of Wikipedia's list of natural gas proven reserves; its world figure
  (212,227.2 bcm) is the sum of the rows, since the page's own world line is of another year and is never used.
  `pipeline/commodities/read_reserves.py` reads the two articles, as fetched once on 2 December 2026 (after the site's
  robots file had been read), into `pipeline/cache/reserves_oil_gas.json`; `build_commodities.py` reads the reserves
  from that cache and from nothing else, so that the reserves tables need neither the pages nor `raw/`. No scheduled job
  reads the articles, and a refresh starts from pages saved by hand (`docs/UPDATING.md`, "Proved reserves of oil and
  gas"). The registry entries `wikipedia-reserves-oil` and `wikipedia-reserves-gas` end "(terms to be confirmed)": the
  two tables have no CSV file and the static pages print no tile for them.
- **The Reserves colouring and the country pages.** "Reserves" is an available choice of "Colour countries by" on the
  two pages; on the Crude oil page Canada stays uncoloured, for the reason above, and on the Natural gas page it is
  coloured. 102 country pages carry a reserves line (value, unit, year, share of the world total and rank in its table);
  none carries years of production, because the reserves and the production of a page are of different publishers and
  years; the page of Canada has a natural gas line and no crude oil line.
- **LNG capacity by country.** Four folded tables on the LNG page, in million tonnes a year (Mtpa), Oct 2026:
  liquefaction in operation (527.43 Mtpa, 24 countries) and under construction (265.49, 14); regasification in operation
  (1,198.32, 50) and under construction (222.35, 21). They sum, by country, the unit rows of the LNG terminals workbook
  of Global Energy Monitor's Global Gas Infrastructure Tracker (October 2026 release, file of 25 November 2026, 1,273
  unit rows of every status, kept in the tracked extract `pipeline/cache/gem_lng_units.csv.gz` with its meta file), read
  by `pipeline/infrastructure/gem_lng.py`. The licence is CC BY 4.0 and the figures are marked as adapted (the registry
  entry `gem-ggit-lng`, its mirror and the bullet of `NOTICE.md`). The world figure of a table is the sum of its rows,
  not an industry total. 72 country pages gain a section "Capacity, share of world": the capacity of the country in each
  table where it has one, its share of the world total and its rank, under one source line that names Global Energy
  Monitor and says that the data are adapted. The concentration block of the page has four rows, one for each table. The
  note of the page says that customs tonnage is 91% of the 406 Mt that GIIGNL gives for 2024, and the notes of the
  tables say that a capacity is not output or exports and that the statuses are the workbook's own.
- **Products by country.** A folded table of the Refined products page gives the consumption of the 25 largest consumers
  and of the world in 2025, in thousand barrels a day (kb/d), from the EIA's International Energy Data (`eia-intl`):
  motor gasoline, jet fuel and kerosene, gas oil and diesel, fuel oil, LPG, other products and the total of all liquids.
  The countries are the 25 largest by total; the world row is the EIA's own figure of each series and not the sum of the
  rows; a row is kept only if its products add up to its total within 0.5%. Jet fuel and kerosene are two EIA series
  added together, a country that reports one of them only shows that one, and a product with no series for a country
  reads "no figure", never zero. Each row also gives the share of clean products against fuel oil: gasoline, jet fuel
  and kerosene, and gas oil and diesel, as a share of those and fuel oil (the world's: 91.2%, against 62.0% of all
  liquids). LPG, other products and naphtha (the EIA file has no series for it) are not in it. The grouping is the
  atlas's own ("Atlas grouping") and rests on no source; the text under the table says what the share is against, so
  that it is read at every width. `pipeline/commodities/oil_products.py` writes
  `data/commodities/products/refined-products.json`; run alone without `raw/` it keeps the block already written, and
  the monthly job, which downloads the EIA's file, builds the block again from it when one of its sources changed, so
  that the table follows the EIA's newest file. A CSV file holds the product figures and the total of each row with
  their source, licence and notes. The notes of the page now say that the product series add up to total oil demand and
  that HS 2710 is one customs code, so that a lane does not say whether it carries gasoline, diesel or fuel oil.
- **The Guide, the About window and the notes.** The Guide explains Gbbl (billion barrels) and Mtpa (million tonnes a
  year). The paragraph of the About window on Wikipedia lists the proved reserves of oil and gas among the figures
  credited to it. The notes of four pages change: the Crude oil and Natural gas pages say where their reserves table
  comes from; the Refined products page says that its product series add up to total oil demand; the LNG page says that
  its capacity tables are nameplate capacity, and that country pages show no world rank for LNG trade while their
  capacity lines show one (the notes said that country pages show no world rank for LNG, which the capacity lines made
  untrue). `docs/UPDATING.md` has a sub-section for the yearly reading of the two reserves lists and one for the reading
  of a newer Global Energy Monitor workbook, with the commands to run after each and the files where a value is typed by
  hand.
- **The budget of the scripts is 800 kB.** The scripts of the build, the map library apart, measure 702 kB; the budget
  of `web/scripts/check-size.mjs` goes from 700 kB to 800 kB, for the energy pages that follow (item 23 of the choices
  to confirm). The other budgets do not change.
- **What a visitor sees.** On the Crude oil and Natural gas pages a table of proved reserves, a key figure and a
  colouring of the map; on the LNG page four tables of capacity; on the Refined products page a table of demand by
  product with the share of clean products against fuel oil; on the country pages the reserves and the capacity of the
  country and its share of the world. Each figure shows its source and its year, and the Guide explains the new units.
- **The Guide's lists of units gain GW (gigawatts) and Fe (iron).** A table of the Uranium page and two of the Iron ore
  page already used them. The test of the Guide now reads the units of the tables of the commodity pages as well as
  those of the menu and of the tiles, which is how the two were found.

### Checks

The whole web suite was run on the last commit of code (`4b0e7dd`): 1,339 tests, 1,338 pass and 1 skipped, none fails;
the size check gives 702 kB for the other scripts (budget 800).

**Published on 8 December 2026 at 16:40 UTC** (commit `35f0465`; GitHub's checks and deployment green in 29 minutes).
Before the push the checks that GitHub runs on a commit were rehearsed on a fresh clone that holds that commit alone:
the TypeScript check, 1,339 web tests (1,338 pass and 1 skipped), the validator of the data, 3,918 unit tests (139
skipped), the build, the size budget and the validator of the static pages. None fails. In the work tree, which also
holds the files downloaded from the publishers, the whole unit suite passes (3,918 tests, 20 skipped), and the 18 unit
files and the 7 web files that hold the record to its rules pass (1,224 unit tests and 159 web tests) as the tree is and
with the variables of a machine of GitHub. The first step of the monthly update job was rehearsed on a fresh clone of
that commit with the downloads that job makes: every step ended without error and no data file changed outside the
status files (`usda-psd`, `usgs-mcs` and `eia-intl` delivered updated files; `baci` answered: no newer version;
`faostat-wna` was not asked (checked recently)). On a served copy of the build of that commit the four browser scripts
of a release pass (126 checks), the scripts of the fourteenth and of the fifteenth release pass (52 and 153 checks), the
script of this release passes (96 checks), and so does the script that sets nothing but the clock of the page (32
checks; the About window says release 18). Two of the 96 checks of the script of this release were reworded after a
first run on the served copy, in which they failed: each asked for the exact words of a sentence that the page gives in
other words (the note that the column "Clean" leaves naphtha out, and the sentence of the gas reserves entry on the
EIA's terms). The build was not changed, and on the build made before the corrections of this release the two reworded
checks fail, as they should. On the public site the same scripts make the same checks and none fails: 126 for the four,
52 and 153 for those of the fourteenth and of the fifteenth release, 96 for that of this release and 32 for the clock.
The list of released route and lane ids was renewed from that commit (the same 168 generated routes and 3,792 main lanes
of 71 groups).

## Seventeenth release (4 December 2026): what changed

A release of the look alone. On 4 December 2026 the owner chose the first of three visual styles that had been proposed
as images, "Nautical": a pale sea, a cream land, navy ink, titles and figures in a serif. The site now has that one
style, a light one; the dark style is gone and there is no switch between the two. The release closes and opens no point
of the audit, adds no block, and changes no figure, no text of a page, no layout and no behaviour.

How it was made. Three designers wrote the change row by row, each with the files in front of it (the style sheets; the
map, the palette and the charts; the rest: fonts, static pages, icons, tests, documents), and the points they left open
or disagreed on were settled in two lists of rulings, which win over the three specifications. Nine parts were then
built in separate work trees: the style sheets of the shell, the palette, the static pages with the files of the shell,
the map, the components and the charts, the style sheets of the views, those of the drawers and of the price board, the
icons, and last the tests and the documents. Each part was read by independent checkers before it was joined, and five
independent reviewers then read the assembled site, each with one lens ("Checks"); three of their points were corrected
before the publication.

- **One light style, written once.** `web/src/styles/tokens.css` holds the surfaces (the sea `#c9dbe6`, the land
  `#f6efdf`, the panel `#fdfbf5`, white for a raised card), four inks from navy `#14264a` to a slate, the accent
  `#0f6b7a`, the colours of the families, of the statuses and of the events, and for each colour that is also set as
  text a darker "ink" variant. Every other style sheet reads these tokens and holds no colour of its own; the code that
  draws (the map, the icons, the charts) reads the same values from `web/src/lib/palette.ts`, and a test compares the
  two. Panels, drawers and windows are opaque cream cards with a hairline and a soft shadow: nothing behind them shows
  through and nothing glows. A pressed chip is navy with white text; the focus ring is 2 px of the accent.
- **Type.** The titles and the figures are set in Source Serif 4 (a variable font, SIL Open Font License 1.1, served by
  the site itself and credited in the About window and in `THIRD-PARTY-NOTICES.md`); the interface stays in Inter Tight,
  and the names on the map in Inter Medium. IBM Plex Mono, the face of the figures until now, is gone from the site and
  from its dependencies. The rule is: the serif for titles and for figures, the sans for words. The static pages take a
  system serif stack for their titles and load no font file. The font files of the build weigh 404 kB (budget 500).
- **The map.** The sea and the land are the two pale grounds; the borders are a slate, navy while a country carries a
  colouring and the accent (1.5 px) on the selected country. A flow line or a pipeline is drawn opaque at rest over a
  white edge 3 px wider than the line, so that two crossing colours stay apart on the sea and on the land; a dimmed line
  is at 0.18 and has no edge. A line that has a pattern of its own (an alternative routing, a mixed lane, an overland
  arc, a pipeline that is not operating) has no edge either, and the edge of the freight routes, which overlap heavily
  at the first view, is faint up to zoom 2 and reaches its strength at zoom 3. The moving dots are dark beads on the
  lines (the colour of the line mixed with 60 percent of navy), where the dark style drew light sparks. The icons of the
  assets are navy discs whose glyph and ring take a light variant of the colour of the family, with a ring in the colour
  of the status when the asset is not operating; the opened asset has a halo ringed by 2 px of the accent. The names are
  a slate on the land and a blue on the sea, each with a halo in the colour of its ground; over a colouring the country
  names are navy with a white halo 2 px wide. The colouring of the countries is opaque: the colour of the family over
  white, at a weight that grows with the share from 0.30 to 1, with the share in a white pill.
- **The selected line has a navy edge.** In the dark style the selected lane or route was the one bright line. With
  every line at rest opaque, a larger width and a stronger white edge did not tell it: on a lane page it had to be
  searched for among the freight routes, which stay at full strength. The edge of the selected line (a lane, a route, a
  pipeline) is therefore navy and opaque, at every zoom; every other line keeps its white edge. A line that has no edge
  (above) has none when it is selected either ("Known limits"). This is a choice made without the owner (item 22 of the
  choices to confirm).
- **Charts.** The axes are drawn in the sans, in a slate that reaches 4.5:1 on the panel, over a fine navy grid; a chart
  whose font had not arrived at its first draw is drawn once more when it has. The points of a series are white with a
  ring of 2 px in the colour of the series; the dragged selection is in the accent. The series keep their colours and
  their dash patterns.
- **The shell and the pages.** `index.html` declares a light colour scheme and paints the sea before the style sheet
  arrives; the manifest, the page for a missing address and the static pages carry the colours of the tokens. A script
  run by hand (`web/scripts/make-icons.mjs`, which no check runs; the guide says when to run it) draws the favicon, the
  five icons and the share image from the palette and from the built site: the mark is a navy ring, a teal arc and an
  ochre dot on a cream tile, and the share image is the first view of the map under a card with the mark, the title and
  the subtitle.
- **The colours were measured again.** The hues of the families are a little darker than in the image the owner chose
  (energy `#ad6702` for `#c77700`, softs `#0d8a49` for `#2f9e5b`, freight `#01859c` for `#0a8fa8`), so that each reaches
  3:1 on the sea; the inks reach 4.5:1 on the panel, on white and on the land colour (the lowest is 4.80:1). The colour
  section of `METHODOLOGY.md` states the new figures, which its test computes and compares: the land is 1.24:1 on the
  ocean, the outline of the countries 4.56:1 on the ocean and 5.66:1 on the land, and the lowest data colour, the
  Freight family colour, 3.1:1 on the ocean and 3.8:1 on the land. The pairs that a deuteranope cannot tell by colour
  are the same as before (Dry bulk and Container, the Weather and Policy events): the hues moved in lightness, none
  changed in kind, and the dash and the word still carry the difference.
- **Two new test files hold the rules of the style.** `web/scripts/style-rules.test.mjs` (11 tests) reads the tokens and
  every style sheet: each ink reaches 4.5:1 on the grounds it is set on; no style sheet but the token file holds a
  colour, by hex, by function or by name; no backdrop is blurred, no scheme is dark, no shadow is a glow (a shadow with
  no offset and a blur), no font is set that is not a type token; `color-mix` stands in one file, on one variable.
  `web/scripts/shell-files.test.mjs` (8 tests) reads `index.html`, the manifest, the page for a missing address, the
  favicon and the icons: their colours are those of the tokens and of the mark, the first paint is light, the icons have
  the sizes the manifest declares and weigh what their caps allow, and the icon script is named by no check. Each rule
  carries a case it must refuse and one it must accept. The tests of the palette, of the colour screens and of the names
  were re-based on the new values. The web suite has 1,313 tests, where it had 1,287 at the sixteenth release.
- **What differs from the image the owner chose.** The owner was sent captures of the built site and this list before the
  publication. The colours of the flows are a little darker (above). The moving dots are dark beads, not white and
  yellow sparks, which were an effect of the dark style's blending. There are no white numbered discs: they were the
  clusters of the site of 22 November, which the site no longer draws. The lines are opaque with a white edge. And the
  map is denser than the image, which was drawn from fewer lines: every layer and every asset is on at the first view,
  by the owner's earlier decision ("Known limits").
- **What a visitor sees.** The same site, block for block and figure for figure, in light colours: a pale blue sea and a
  cream land, navy text, serif titles and figures, opaque cream panels. On the map the lines have a white edge and carry
  dark beads, the selected line a navy edge, the icons are navy discs. The About window credits Source Serif 4. The
  address of every view is unchanged.

### Checks

Each of the nine parts was read by checkers who had not built it. The palette, and the static pages with the files of
the shell, were each read by one, row by row and with the tests; the seven other parts by two, one against the rows the
part had to apply and one in a browser on captures of its own. Two parts had the verdict "merge" after one correction:
on a phone 390 px wide the name of the site wrapped to two lines in the top bar, where it held on one line before (it
does again), and a unit chip that is pressed and disabled read grey on navy (it is white on a muted navy). For the
components and the charts the point that remained was a test outside the part's files, which still named the chart's old
font constant; a test of the tablet style sheet, which counted the style sheets that the page imports, was in the same
case after the static pages. Both tests were corrected when the parts were joined. The other parts had "merge" at once.
The checkers' smaller points were applied or answered; one of them: a tag inside a section title had a weight that the
serif does not have, and is set in the sans.

The whole web suite was run on the joined commit (`c4e0cef`): 1,312 tests, 1,311 pass and 1 skipped, none fails; the
type check passes.

Five independent reviewers who had seen none of the work then read the assembled site on captures of thirty views and on
captures of their own, each with one lens: the fidelity to the image the owner chose, the map, the pages of the right
panel, the windows (the price drawer, the History bar, the About window, the search), and the small screens. They
returned 22 points, none blocking. Two were rated serious by their reviewer and were each tried by a sceptic, who rated
both minor: the world view reads heavier than the image (the cause is not a wrong colour but the stacking of opaque
lines, edges and beads on the trunks, with every layer on), and names of seas and of countries are crossed by lines and
icons (they were before the release, at the same places). Three points were corrected before the publication: the
selected line (above); the rows of the "World Port Index" block that hold words, which were set in the figure face and
are in the sans; and the sentences of the Data freshness tab, where the names of the sources stood in the figure face
with the dates and only the dates do now. Five of the other points were then measured on the site as published before
the release and are as they were (two labels of the price chart, three points of the layout on a phone 360 px wide), and
three more had been marked as already there by their reviewer. These and the remaining points are under "Known limits".

The three corrections were read by two further independent checkers, in the code and in a browser: both verdicts
"merge". The whole web suite was then run on the last commit of code (`7876898`): 1,313 tests, 1,312 pass and 1 skipped,
none fails; the type check and the build pass, and the size check gives 1054 kB for the map script (budget 1,300), 697
kB for the other scripts (budget 700), 183 kB of style sheets (budget 220) and 404 kB of fonts (budget 500).

**Published on 4 December 2026 at 21:02 UTC** (commit `eb1aea5`; GitHub's checks and deployment green in 25 minutes).
Before the push the checks that GitHub runs on a commit were rehearsed on a fresh clone that holds that commit alone:
the TypeScript check, 1,313 web tests (1,312 pass and 1 skipped), the validator of the data, 3,780 unit tests (133
skipped), the build, the size budget and the validator of the static pages. None fails. In the work tree, which also
holds the files downloaded from the publishers, the whole unit suite passes (3,780 tests, 18 skipped), and the nine unit
files and the web files that hold the record to its rules pass as the tree is and with the variables of a machine of
GitHub. On a served copy of the build of that commit the four browser scripts of a release pass (126 checks), the script
of the fifteenth release passes (153 checks), and the script of the fourteenth passes 50 of its 52 checks: the two
others read the page that GitHub serves for a missing address, which the local server does not serve. The script that
sets nothing but the clock of the page passes on that copy and on the public site (32 checks each time; the About window
says release 17). On the public site the four scripts pass (126 checks), and so do those of the fourteenth and of the
fifteenth release (52 and 153 checks), the two checks of the page for a missing address among them. One of the four was
run twice: a few minutes after the deployment its first run met one answer 503 (service unavailable) of GitHub's server
for a file of the page, which its check of the console counts as an error (49 of its 50 checks passed); run again alone,
it passes in full. The list of released route and lane ids was renewed from that commit (the same 168 generated routes
and 3,792 main lanes of 71 groups).

## Sixteenth release (4 December 2026): what changed

A release of corrections, made the day the fifteenth was published. It closes and opens no point of the audit, adds no
block to the site and changes no quantity and no value. It corrects three things that the first run of the monthly job
on GitHub and a week of GitHub's scheduler had shown (the day from which a customs source is called late, the order of
rows that carry equal figures, a digest that listed sources which had published nothing new) and five smaller points
that the record of the fifteenth release had left open. The work was made in three parts at the same time, in three work
trees: the late day; the order of equal values; the digest and the five smaller points. Each part was then read by an
independent reviewer, who read the whole diff, ran the tests and tried faults against them: three verdicts "good, with
minor points", and every minor point was applied or answered. The three parts were then joined and the generated files
rebuilt, and two more independent reviewers read the joined code and the rebuilt files: no blocking point, six minor
points, all applied. Two further reviewers read this record and the changelog against the evidence, and two more read
them again as rewritten ("Checks"). Of the points that the fifteenth release left "for the next release", this one takes
two (the order of equal values, the digest's first sighting); the others wait for a later release, and "Known limits",
the choices to confirm and the open questions now say "a later release". In this record "the machine of the work" is the
machine on which the releases are prepared and checked before GitHub runs them; its processor has AVX-512.

- **The two customs sources are called late from the 18th, not the 17th.** The freshness table of the site and the
  weekly check call Eurostat's and the Census Bureau's rows late from 00:00 UTC of the 18th of the fourth and of the
  third month after their latest month: the margin after the day of the reading (`READ_MARGIN_DAYS`, in
  `pipeline/common/staleness.py` and in `web/src/lib/status.ts`) is three days where the fifteenth release had two. The
  fifteenth release chose the 17th when the latest start seen of a scheduled job was about seven hours after its time.
  In the week of 30 November 2026 GitHub started the five scheduled runs of the repository 14 hours 35 minutes to 24
  hours 53 minutes late. The monthly job is set for 22:17 UTC on the 15th and may run 285 minutes: with the 17th, a job
  that started more than 20 hours 58 minutes late and ran to its limit would have committed after 00:00 UTC of the 17th,
  and the row of a source that was being read would have said "A newer month should have been published by now."; the
  latest start of that week passed that bound. With the 18th the bound is 44 hours 58 minutes (00:00 UTC of the 18th is
  49 hours 43 minutes after the scheduled start): a start 24 hours 53 minutes late begins at 23:10 UTC on the 16th and,
  run to its limit, commits at 03:55 UTC on the 17th, 20 hours 5 minutes before the 18th begins. The first scheduled run
  of the monthly job is that of 15 December 2026. The weekly check of a Monday that is the 16th or the 17th (15 hours 20
  minutes and 39 hours 20 minutes after the scheduled start) no longer finds a source late; that of a Monday the 18th
  comes 63 hours 20 minutes after it ("Known limits"). The sentence of the site, the reason the check gives and the rule
  of the other monthly series are unchanged. The table of cases that the two implementations are tested against holds 46
  cases where it held 37; the guide ("When the source is late") and `METHODOLOGY.md` say the 18th, and the tests derive
  the hours and minutes they state from the two workflow files. The reviewer of this part compared the rule in Python
  with the rule in TypeScript over 15,552 instants (the three kinds of monthly series, six latest months, the 14th to
  the 19th of every month of 2026 and 2027, six offsets around midnight): no difference. The day was moved without the
  owner (question 49 (y)).
- **Rows that carry equal figures keep one order on every machine.** On 4 December the monthly job had closed the list
  of the twenty main flows of the platinum-group metals with another flow on GitHub's machine than the machine of the
  work did (three flows stand at 13.0 t). The cause: where a builder sorted a table by one column, pandas gave the sort
  to numpy's default method, which does not keep equal values in the order they came in and whose code numpy picks by
  the instructions of the processor. The variable `NPY_DISABLE_CPU_FEATURES` takes levels of instructions away from
  numpy when it starts. With its AVX-512 levels taken away on the machine of the work, the builder of the commodity
  pages gave, from the published fifteenth release, exactly the files that GitHub's machine had committed; with numpy as
  it starts there, the twentieth flow of the platinum-group metals was Italy to Germany where GitHub's machine had put
  the United States to Germany. A probe sorted one table that has ties under three settings of the variable and got
  three orders, and one order with the stable method: numpy as it starts (it finds its AVX-512 levels), those levels
  taken away (it finds `X86_V3`, the level of its AVX2 paths), and `X86_V3` taken away as well (it finds no level beyond
  its baseline, though it still reports the AVX2 flag of the processor). Every sort that pandas runs for the builders
  now names the stable method: 38 calls in ten scripts, where the same ten scripts held 31 calls that named no method
  (the record of the fifteenth release counted thirty in nine, one short in each); the seven more are stable sorts of an
  index, each put before a sort by value. The rankings that tied have further keys. The two cuts of the twenty main
  flows, the ranked tables of exporters and importers that are built from the customs data (CEPII BACI) and the
  fine-metal totals rank by the tonnes, then by the declared value, larger first, then by the country codes; the HS4
  baskets and the ports of the country profiles, the lists of the checks and of the gaps in the customs record, and the
  flows and histories of the lanes break their ties by the codes. Where rows can still be equal on every key, the stable
  method keeps the order of the input, which is a sorted or a cached file. The rule has its limits, and this record
  states them rather than a rule for every list. Two rows that print the same rounded figure but differ before the
  rounding are no tie: they stand by their unrounded tonnes. The other ranked tables are ranked without a declared
  value: those from USDA, the EIA, the USGS, FAOSTAT, the World Nuclear Association, Australia's Resources and Energy
  Quarterly and UN Comtrade, the atlas's own estimates of consumption and its conversion of the potash figures, and two
  kinds of tables built from the customs data, those of the member states of the European Union and the tube exporters
  of the steel page. They are ranked by a sort of Python, stable on every machine and not changed by this release: their
  rows with equal figures keep the order in which they come to that sort, which is that of the file they are read from
  or, where the builder first groups or adds up by country (the tables of the member states, the estimates of
  consumption, the mine production of the platinum-group metals), the sorted order of the countries. The pair flows of
  the metallurgical-coal page are ranked the same way, by their rounded tonnage alone. The pairs listed under a passage
  are ranked by the rounded tonnage and by the mark "has to cross", and rows equal on both keep the order of the pair
  files they are read from ("Known limits"). A list that walked a Python set, whose order changes with the hash seed of
  each start, walks it sorted, and the files that hold the freight entries of the sources registry are read in sorted
  order. A new test file (`pipeline/tests/test_sort_order.py`) reads the source of every script of the pipeline and
  refuses a sort of pandas that does not name the stable method and the calls that rank without one (`nlargest`,
  `nsmallest`, numpy's own sorts). It counts, file by file, the directory listings that stand outside `sorted()`: 23 in
  eleven scripts, which only delete, copy, move or count files, sum their sizes, take a largest value, or fill a set or
  a table read by key; a new one fails the test until it is sorted, or counted with what it does. It also runs the real
  rankings of the commodity pages in four child processes, under the three settings of numpy, with four hash seeds and
  four orders of the same rows: the outputs must be the same bytes, and the tied rows must stand in the stated order.
  The guide states the rule for whoever adds a ranked table ("Rebuilding everything from a fresh clone").
- **The generated files were rebuilt, and only rows with equal values moved.** Every builder that asks nothing of the
  network (14 scripts, in the order of the bootstrap) was run on the joined commit four times, in four trees that hold
  the raw downloads: numpy as it starts and a hash seed drawn at each start; its AVX-512 levels taken away and seed 1;
  `X86_V3` taken away as well and seed 2; numpy as it starts and seed 3. Each run changed the same 95 files and gave
  each the same bytes (their SHA-256, compared across the four runs). They are five commodity pages (copper,
  platinum-group metals, silver, tin, urea) and one history file, fourteen country profiles, the file of the gaps in the
  customs record, three lane files, 54 files of port pairs, the file of the passages and its fifteen parts, and the list
  of the checks (`pipeline/commodities/QA.md`). A script compared each with the published file as structure, not as
  text, the rows of the port pairs with the codes of their ports in place of their numbers: in 93 lists, 2,106 places
  hold another row than before, in 925 runs of neighbouring places; in every run the same rows stand before and after,
  and the value the list is ranked by is the same at each place. No value changes and no list gains or loses a row. Two
  objects list their keys in another order, the rank of a country moves by one or two places in fourteen profiles, and
  in three files of port pairs two ports swap their numbers in the file's own table of ports, the rows following. On the
  page of the platinum-group metals the twenty flows are those the site shows since 4 December (the two that close the
  list are Germany to Switzerland and the United States to Germany, 13.0 t each; Italy to Germany, the third, has the
  smallest declared value), and two pairs change places: South Africa to Hong Kong (33.0 t, USD 1.22 bn) now stands
  before the United Kingdom to North Macedonia (33.0 t, USD 1.04 bn), and Belgium to Germany (20.0 t, USD 838.0 million)
  before Russia to Hong Kong (20.0 t, USD 815.8 million). The released ids of lanes and routes all remain. The script
  that reads the CEPII BACI archive for the HS4 tables, which runs only on a hand refresh and whose three sorts changed,
  was run on the archive that the machine of the work holds: its four files have the content of the cache, row for row.
- **The digest of changes says nothing of a source it reads for the first time.** On 4 December the first run of the
  customs step had listed Eurostat and the Census Bureau under "Sources that published new data" ("New data" in the
  About window), though neither had published a new month: a source that the stored prints did not hold was taken as
  changed. A first reading now stores the print of the source and lists nothing, and the source is listed from its next
  change on (`published()`, in `pipeline/common/changes.py`). The entry of 4 December stays in the published digest as
  it was written. The stored prints are kept for a source that a reading does not find in the status file (the source
  left it, its entry holds no success, or the file could not be read and gives no source at all): its change is listed
  when it comes back, and a reading that finds nothing forgets nothing. The guide says both rules.
- **Five smaller points.** Two sentences of the guide spoke of "the first scheduled run" of the weekly port step as of a
  run to come. They say what happened: the run by hand of 3 December 2026 at 08:23 UTC and the scheduled run that GitHub
  started that day at 20:10 UTC each read a table that ended on Friday 27 November and asked for 23 requests, and the
  status entry of the source had been written by the scheduled run that GitHub started on 26 November at 02:11 UTC. The
  test of the second sentence, which skipped itself once the entry existed, asserts it again. The check that the
  validator of a data job skips, that a point of the infrastructure layer lies inside its country, is held by two tests:
  no data job may commit a path in or above `data/infrastructure` or `data/geo`, the files that the skipped check reads,
  nor list anything but plain paths, a pattern such as `data/*` being refused (`pipeline/tests/test_data_job_paths.py`),
  and the skip itself is run in a child process that cannot find the missing package, which must end with success, the
  warning and the other checks done (`web/scripts/validate-skip.test.mjs`). The line that the monthly step prints for
  the Census Bureau gave the export and import rows (18,086 on 4 December) where the status entry records those and the
  volume rows (21,394): the count is made once, recorded and printed with its parts. A strict test compares the
  "Companies" block of the coverage matrix with the companies file, by the builder's rule written again: it fails when a
  commodity got its first company, or lost its last, and the matrix was not rebuilt; the hand procedure for a company
  entry has the step. `README.md` and the guide describe the status entry of CEPII BACI as it is (a `state` with the
  version read and the version available; no count of records and no end of data until a hand refresh).
- **What a visitor sees.** Nothing new. The Data freshness tab would call the row of the Census Bureau late from 18
  December 2026 and that of Eurostat from 18 January 2027, a day later than before, if no newer month were read by then
  (the latest month of both is September 2026). The list of main flows of the platinum-group metals, the ranked tables
  of the copper, silver, tin and urea pages far down, the ranks of fourteen country pages and the lists of lanes, port
  pairs and passages show rows with equal figures in another order. "What changed" keeps its entry of 4 December.

### Checks

The whole suites were run on the joined commit with the rebuilt files (`0753d55`), in a tree that holds the raw
downloads, as the tree is and again with the variables that a machine of GitHub sets: 3,773 unit tests each time (18
skipped), 1,287 web tests each time (1,286 pass and 1 skipped) and the TypeScript check. None fails. The implementer of
each part had run the test files that its changes reach and tried faults against every new or changed test, each fault
seen to fail and then put back, and each reviewer tried faults of its own.

Two independent reviewers who had seen none of the work then read the joined state, one the code and the tests, one the
95 rebuilt files. Both verdicts: "good, with minor points", no blocking point. The reviewer of the files wrote its own
comparison before it read ours and reached the same result: 93 lists whose rows change places among rows with equal
ranking values, two objects with their keys in another order, no value changed. It checked the 18,131 ranked entries of
the country profiles against the tables of the commodity pages (no mismatch), and found no code and no test that reads a
moved row by its position. The reviewer of the code compared the rule of the late day in Python and in TypeScript on
2,592 instants of its own choosing (no difference) and ran every new or changed test file with Python 3.12 and the
packages of the lock alone, as GitHub does. Their six minor points were applied (`6a99919`). The digest keeps the print
of a source that a reading does not find: before, a reading of a status file that could not be read emptied the stored
prints, and the next reading met every source as for the first time. A pattern among the paths of a data job is refused.
Every directory listing of the pipeline is inside `sorted()` or counted with what it does, and the one listing of which
the monthly job took the first element is sorted. The module's own statement of the days on time is held by its test.
The sixth point was the wording of this record and of the changelog on the lists that the rule of the order covers.
These corrections added 7 unit tests: the whole unit suite was run again on their commit, in a tree that holds the raw
downloads (3,780 tests, 18 skipped, none fails), and the twenty-one test files that they reach were run on the tree of
that commit, just before it was made, with Python 3.12, the packages of the lock alone and the variables of a machine of
GitHub.

Two further independent reviewers then read this record and the changelog against the evidence, one for the figures, one
for the rules of the documents. The first found every hour, date and count right, and the figures of the platinum-group
metals ("good, with minor points"). The second refused the record as it stood ("not good") for one sentence, which gave
the result of the whole unit suite on `6a99919` while that run had not ended; the run then ended with that result, and
the sentence above is written from its output. Their other points were applied. The record and the changelog name the
tables that the rule of the declared value covers and those it does not, say "no quantity and no value" where they said
"no figure", say what the three settings of numpy take away, and say that both whole runs of the suites were made with
the raw downloads. The two entries of the choices to confirm that gave the 17th point to the 18th, and the choices have
an item for this release. The guide has a paragraph on the rule of the order, and the test of the order a comment on the
third setting (`f939f4c`). The faults that had been tried against the tests added or changed by the minor points were
tried again on that commit, and their outputs kept: eight against the tests that follow the points of the first three
reviewers, seventeen against those that follow the two readings of the joined state. All twenty-five were caught, and
each file was put back as it was. The builder of the commodity pages was also run again on the published fifteenth
release with numpy's AVX-512 levels taken away and with numpy as it starts, which is where the sentences on the cause
come from.

The checks that GitHub runs on a commit were then rehearsed on a fresh clone that holds `f939f4c` alone, with Python
3.12, the packages of the lock alone and no raw downloads: the TypeScript check, 1,287 web tests (1,286 pass and 1
skipped), the validator of the data, 3,780 unit tests (133 skipped), the build, the size budget and the validator of the
static pages. None fails.

Two more independent reviewers, who had not read these texts before, then read the record as it was written after those
points (`6bb0036`), with the changelog and the paragraph of the guide. One took the fourteen points of the first two
readers one by one: twelve resolved, two in part. The other checked the new sentences against the code, the data and the
outputs of the runs, and traced each of the 351 ranked tables of the commodity pages to the sort that ranks it: none
stands in the wrong class. Both verdicts: "good, with minor points", no blocking point. Their points were applied to the
documents alone, the guide and this record. The guide names the tables that sort by the declared value, where it said
that the rankings built from the customs data sort by keys that no two rows share. "Known limits" says of GitHub's
machine only what was compared with it, the commodity pages. This record says what the 2,106 places and the 925 runs
count, that the count of the fifteenth release was one short, in which order the tables without a declared value come to
their sort, and that the twenty-one test files were run just before their commit was made. One point was left as it is:
a label of the test of the order still names AVX2 for the third setting, and the comment above it and this record say
what that setting takes away.

**Published on 4 December 2026 at 17:21 UTC** (commit `056e16c`; GitHub's checks and deployment green in 35 minutes).
Before the push the checks that GitHub runs on a commit were rehearsed on a fresh clone that holds that commit alone, as
they had been on `f939f4c`: the TypeScript check, 1,287 web tests (1,286 pass and 1 skipped), the validator of the data,
3,780 unit tests (133 skipped), the build, the size budget and the validator of the static pages. None fails. In a tree
at that commit the 29 unit test files and the 6 web test files that read the guide, the README or this record pass, and
the nine unit files and four web files that hold the record to its rules pass as the tree is and with the variables of a
machine of GitHub. A script that sets nothing but the clock of the page read a served copy of the build of that commit,
then the public site: at six instants around 00:00 UTC of 17 and 18 December 2026 and of 18 January 2027, the Data
freshness tab says "A newer month should have been published by now." of the Census Bureau's row from 18 December and of
Eurostat's from 18 January, and not before; the About window says release 16 and keeps its entry of 4 December under
"What changed"; the page of the platinum-group metals lists its twenty main flows in the stated order (32 checks each
time, all pass). On the public site the four scripts of a release pass (126 checks), and so do the scripts of the
fourteenth and of the fifteenth release that read what only the public site can show (52 and 153 checks). The list of
released route and lane ids was renewed from that commit (the same 168 generated routes and 3,792 main lanes of 71
groups).

## Fifteenth release (4 December 2026): what changed

Four points of the audit, which ask for one thing: M-078 (every flow of the atlas is a customs figure of 2024, and nothing
shows 2025 or the disruptions of 2026 that the atlas itself announces), M-079 (energy: no flow of 2025 or 2026, while the
importers' own monthly statistics could fill the gap), M-080 (metals: trade stops at 2024, and the bauxite and cobalt of
2025 and 2026 are described wrongly) and M-081 (agriculture: flows stop at 2024, and several large lanes changed in 2025
without a word). None of the four is closed. This release adds a second, fresher reading of trade, month by month to the
latest month and beside the yearly figure, for the reporters that could be read without paying (one of them with a
free account) on terms that the atlas reads as covering it and that stay "to be confirmed", and says on every block what
it is and what it leaves out.

A design of the layer was written and read by a critic before anything was built. The critic named six points that had to
change and fifteen more that should, and the decisions taken on the design and its critique fixed the rule of the whole
release: a monthly figure is what one reporting country declared, never a
reconciled flow of the world; it is shown beside the yearly CEPII BACI figure and never added to it, with its source
line, with the publisher's own wording where the publisher asks for one, and with no download. They also fixed which
sources were read. Three were: Eurostat's Comext database (the imports of the European Union and of its member states),
the US Census Bureau's monthly trade files (the exports and the imports of the United States) and, for India's imports
of five energy groups, UN Comtrade, read by hand. A fourth, the statistics of Brazil's ministry, was not read: its site
carries a licence that forbids derivatives, and neither the page nor the licence says whether a sum of rows or a
conversion of kilograms to tonnes is one (a question on the owner's list). The terms of the three sources read are
"terms to be confirmed" in the registry, and none of them is offered as a file.

Eleven pieces of work then built the layer, one after the other in a separate working tree, in two sequences that ran side by
side, each read by an independent checker before the next began. The first sequence built the half that
needs no account: the Eurostat reader with its registry text and the cache; the lane block "Latest months" for the lanes
that end in a member state of the Union; the 41 groups the rule of the layer reads; the folded table of the commodity page;
the monthly step of the yearly job; and the closing proof with the documents. The second built the other half: the
Census Bureau's reader and its tables of countries and units; the first load of the exports; the imports and the lane
that two reporters declare; the volume units of the energy exports of the United States; and India's imports from UN
Comtrade. Eurostat was asked on 2 December 2026 (72 requests in two readings; every one was answered except a request for the
dataset's own page, which was refused with an error 403), the Census Bureau's files on 2 and 3 December (the first
load of the exports alone was 122 requests and 26 downloads of 3.06 GB, none refused; the import files and the export
files read again for the volumes came after it) and UN Comtrade on 3 December (at least 32 requests, 31 of them answers
with data, one at a time, ten seconds or more apart).

The two sequences were merged with each other and with the fourteenth release as it was published. They touch the same
files (the status table, the freshness tab of the About window, the staleness check, the digest, the updating guide and
the methodology), and the whole suites run on the assembled state found two red tests of the unit suite (nine failures)
and, once the simulated states of a monthly run were tried on it, a third. One was a lead of the methodology that the
price tests read as the paragraph on units; one compared the daily prices' raw files with the data and failed where the
raw files were older than the prices; the third, a test of the Census step, was red in the state a month with files posted
again leaves. Three more points of the same assembled state were not tests: when the build of the monthly files failed the
step put the monthly files back and left the new reading in the caches, so that the published data and the cache
disagreed; a group that a later reading put outside the band of the comparison with the yearly flows, and that had no row
in the table of exceptions, turned a test red on the commit of a scheduled job; and the Guide had no entry for the two
blocks, while the chart that two countries declare had no text for a screen reader.

The assembled state was then read by three independent reviewers on a frozen copy, each on a part: the Eurostat figures,
the Census Bureau's and UN Comtrade's figures, and the documents with the terms of the three sources. The first two
recomputed the figures from the publishers' own files with code of their own, and every recomputed figure equalled its
file: all 156,726 rows of the Eurostat cache of that state (it holds more now: see the second reading) against the answers
as received and all 32,221 monthly values of the group files against the cache; the Census Bureau's September 2026 exports
(522 of 522 rows), imports (239 of 239) and base-year exports (1,167 of 1,167), the 431 Census series (6,941 months)
against the cache, and India's 61 series (1,556 months) and 3,508 rows against the saved answers. What they found was
about what the figures are called and what the page leaves out. They found ten important points and twenty-three minor
ones.

- On the Eurostat figures (three important points, seven minor): a reporter's latest month was taken from the last month
  of the series the file wrote, not from the last month it declared, so for 40 of the 314 reporters the page named a month
  too early and printed no sum of twelve months (Croatia's LNG was the case that showed it); the line under a table said
  that the pairs are a share of what "CEPII BACI records" for a group, while the total is the atlas's own yearly figure
  after its cleaning rules, which differs from the BACI total by more than 1% for 15 of the 41 groups; and the About
  window's list of limits still said "Trade statistics are annual and are published a year or more after the fact". The
  minor points were that each month was rounded to 0.1 kt (a group in Mt) or 0.01 kt before the page added twelve of them,
  so that a small series carried a sum that differs from the sum of the declared months and a positive record could print
  as zero; that the sentence on the ratio to CEPII BACI compares with the raw BACI figure of the pair while the yearly
  figure printed beside it can be the atlas's own estimate (for one series the two differ by a factor of 4.8); that the
  "raw" BACI figure of the comparison is the figure of an extract that leaves out pairs under 1,000 tonnes and USD 1
  million; that the cache keeps a series only if it totals at least 1 kt over the window or is the origin of a lane, which
  the methodology did not say (the floor was removed after the second reading, below); that "the answer holds zero for
  every month" is true of Finland's crude oil and France's LNG only (for Germany and Poland the answer holds no record at
  all); that no test compared the cache with an answer as received; and that the territories dropped on purpose (the
  Canary Islands, Ceuta and Melilla, the overseas departments of France, Antarctica, Svalbard, the regions of Oceania)
  were not named among what the series leave out.
- On the Census Bureau's and UN Comtrade's figures (four important points, six minor): 97.7% of the quantity shown as
  the United States' potash exports of 2024 was foreign exports, goods of foreign origin that leave the country again,
  which the Bureau marks apart in its export files and which nothing on the page said; the widest differences from the
  yearly figure carried no comparison at all, because the rule that picks the pairs to test looked at the BACI side only
  (the United States' potash to Brazil, 1,589 kt declared against 43.5 kt in BACI, 36.5 times, had none, and 32 published
  series of the United States lay outside the band with no comparison and at least 100 kt on one side); a month in which
  the Bureau records no export, or records zero, was labelled "no figure" and removed the sum of twelve months and the
  change from 219 of the 431 series, although the Bureau's files write explicit zeros and its own year-to-date field
  counts an absent month as nothing (soybeans to China in October 2025 and August 2026 are such months); and the block of
  India said "net weight of the declarations of India" while part of the weights are estimates that UN Comtrade makes and
  flags, which nothing the visitor reads said. The minor points were that the atlas reads UN Comtrade's code for "Other
  Asia, not elsewhere specified" as Taiwan everywhere but in the Census comparison, which matched Taiwan to nothing (corn
  1,661 kt, soybeans 1,324, scrap 1,155 and wheat 1,065 went to it), and that India's reader dropped that code (371 kt,
  0.92% of India's refined products); that the extract leaves out the BACI pairs under one tonne, so that a group's BACI sum
  is up to 1.44% below the raw one; that the 2026 files name code 6862 "NAOERO" where the table says Nauru, so that the
  table could not be rebuilt from a current file; that the list of reporter codes names codes the 2026 files no longer
  have, and that 18 group codes of the September 2026 import file are not in the table of import codes; that the band of
  the imports rested on exactly 10 pairs, so that groups at 1.022, 1.023 and 1.03 of BACI were listed "above the band"
  with a reason; and that no test compared the cache with a real file of the Bureau or India's cache with the saved
  answers.
- On the documents and the terms (three important points, ten minor): the documents described the conversion of the
  United States' exports of crude oil, LNG and LPG from barrels and cubic metres to tonnes, with its "Atlas estimate"
  label, as done and shown, while nothing of it was loaded in the state read; the committed digest of the yearly job did
  not list the two customs sources, so that the About window printed both as "By hand: No scheduled job" although the
  yearly job reads them on the 15th; and the public repository holds Eurostat's answers by month, reporter, code and
  partner as received (156,726 records then), which the documents did not say, while their own words say that the terms for
  a table by partner are not settled. The minor points were that the sentence "the repository keeps the sums only,
  never a record as received" is not true of the groups of one code, whose rows are each one record's net weight by
  partner and month; that the credit item of the About window named Eurostat only, while UN Comtrade's attribution is
  exactly "Source: UN Comtrade." and the India block printed another line, with an address that is the interface's;
  that several places called a reading "a choice made without the owner, listed in PROGRESS.md" while this file held none
  of them; that older sentences were false or incomplete (this file said no key is needed, the README's row for the yearly
  job omitted the new step, the freshness lead-in named the annual statistics only); that one paragraph gave more than
  it needed about the key; that tracked files named the folders and roles of the work that built them; that "about 46 days
  after the reference month" is said of Eurostat's news release and not of the dataset, and the Austrian sentence was
  quoted without its parenthesis; that timeless statements were true of the last months only; that the documents did
  not say that a group outside the band makes the step fail its build and put the files back, nor what a new base year
  asks of the Census and UN Comtrade readers; and that the dry run planned 60 codes where the cache held 59 (code 740312
  has no row).
- On the assembled state itself (six points, found by the whole suites and by simulations, told above): a Census test red
  after a month with files posted again; the failed build that left the caches ahead of the files; the group outside the
  band with no row; the two red tests; and the missing entry and text of the Guide.

They were corrected in eight steps, each built by one implementer and read by one independent checker, and repaired when
the checker found an important problem. Three of the eight were found not acceptable as they stood (the monthly step, the
builder of the monthly files and the documents), for five important points in all, and were repaired. Each is told with
what it changed.

- The ports. Pengerang, whose port code in the freight engine was Penang's, carries the code of IMF PortWatch's table
  everywhere, and São Tomé and Príncipe carries its accent in the builder's table, the country index and the map's glyph
  file (see the corrections of older defects below). The checker found one minor point.
- The monthly step of the yearly job. A failed build puts back the four cache files; a group outside the band no longer
  stops the build; the tests of the monthly layer build their own starting state; the Census backlog is described (see
  the monthly step below). The checker found it not acceptable as it stood, for two important points: five unit tests of
  the Census step were red when the two flows of the Bureau end on different months, a state that a run stopped between
  the flows leaves and that the job then commits; and the updating guide's advice for seeing a failed build by hand did
  not work, since the step run on saved answers puts the caches back and prints one line. Both were repaired, with six
  minor points: the order in which the caches go back (meta before rows) is tested, a build that raises an ordinary
  exception is set aside like one that fails, the guide says where the names of groups outside the band are recorded,
  the size the list of files posted again can reach is stated, a SIGINT is answered like a SIGTERM, and the tests of the
  table of exceptions check every row of it for words that claim a cause.
- The readers. The United States' exports are the domestic exports only, every export file was read again, and the foreign
  exports are totalled apart in the meta of each file; the series of crude oil and LNG appear, as Atlas estimates; the
  estimated part of India's weights is kept in a seventh column; UN Comtrade's code for "Other Asia, not elsewhere
  specified" is read as Taiwan; the table of Census countries accepts the 2026 name for Nauru. The checker found seven
  points, none important (among them that the potash reason typed two figures that no test tied to the meta, and that the documented
  way to switch the volume groups off left tests red).
- The Guide and the accessibility of the two blocks. The Guide describes them in three entries, the chart that two
  countries declare has a hidden text for each declaration, the table's structure was repaired for a screen reader, the
  keyboard and the focus were checked, and a group file of another shape no longer freezes the detail panel. The checker
  found six minor points.
- The page. One function sums a window and counts its months with a record; the lane block and the table print the
  count; the change is given when both windows hold a month; the sentences say what each figure is; the About window and
  the Guide were corrected (see what a visitor sees below). The checker found six minor points.
- The builder of the monthly files. A reporter's latest month is the latest month it reported; values are kept to the
  tonne; a pair is tested when the larger of its two sides reaches 500 kt; the Bureau's two flows share one band;
  Taiwan is read through the one mapping of the codes; India carries the share of its estimated weights. The checker
  found it not acceptable as it stood, for one important point: a web test of the base-year ratio was red in every state
  and failed again on the pair of the United States' LNG to Taiwan, because it read the extract without the mapping of
  Taiwan; it was rewritten. Seven minor points followed, among them that nothing pinned the floor at exactly 500 kt, the
  cap by the latest month over a group's codes or the window of a bloc, and that a sentence of the methodology wrongly
  said the Bureau's imports alone are too few to draw a band.
- The documents. One statement of what the repository keeps of each customs source is the same in the registry, the
  notice and the methodology; the meta file of Eurostat's cache names its source; the About freshness tab lists the monthly
  job before its first run; the registry entry of UN Comtrade states the licence agreement and the general terms of use as
  read on 3 December 2026; and a test fixture made of four real rows of a UN Comtrade answer was replaced by rows written
  for the test. The checker found it not acceptable as it stood, for two important points: a new test asserted that an
  entry of a customs source in the committed status file carries a date of success, which is false after a first run that
  fails; and a docstring of a test of the readers called the Bureau's files "in the public domain", which the repository's
  own rule refuses since no page read says so. Both were repaired, with six minor points (a dated sentence hid a count and
  an ISO month from a text test, the e-mail check looked at one domain only, a test pinned a cron line, among others).
- The join. The six pins of the text tests that the page's sentences had moved were brought to where each sentence now
  lives; the table of the commodity page was made denser (the count of a partial sum is "7 of 12", with "months" read
  aloud only, and nothing is printed under "none recorded"); a row whose base-year figure lies outside the band carries a
  visible mark and the table one footnote; the comparison sentence has one form; the Guide and the methodology were brought
  to what the page prints. The checker found four minor points and asked for no repair.

The whole unit and web suites were then run on the joined tree, in both modes, and found two red tests that the targeted
lists of checks had missed (3,565 unit tests, eight failures: six pins of the page that the join corrects, and these two).
One was a text that the site prints and that named paths of the repository, which the rule that keeps repository paths
out of the texts of the published data refuses; the registry's statement of what the repository keeps of Eurostat's
answers now says the same facts without paths, and the paths are in a field the site does not print. The other compared
the generated pairs of crude oil with the released ones and found 27 pairs into Malaysia whose port code had changed with
the correction of Pengerang; the test now compares a port by the code it had when the pairs were released, and a new test
shows that nothing else is forgiven. Four more things were corrected after the join: the registry, the notice and the
methodology named one of the two places where India's figures are shown, and the commodity page shows the same sums in
its table of India's origins (the four places now name that table, and a test ties the sentence to the title the page
prints); the footnote of the double dagger called the base-year figure "declared" under twelve rows of converted volumes
that are Atlas estimates (it now says neither); a web test that two corrections had each rewritten was merged by hand;
and the script that checks the public site was itself wrong in five places (it indexed a series from its reporter's first
month instead of the file's, knew neither "Atlas estimate" nor the two significant digits of a converted volume, expected
"Source:" where a block with two sources prints "Sources:", clicked the "Show all" of another table, and looked for the
About window by a role it does not carry), and was corrected and completed before it was trusted. The lesson is that the
whole suites run on every joined tree, in both modes, before a piece of work starts from it: a targeted list is a quick look,
not the proof.

The corrected state was frozen and read a second time by five independent readers, each on a part and each with code of
its own: the Census Bureau's files; Eurostat's figures and India's; the pages in a browser; the monthly step of the
scheduled job and the states it can leave; and the documents with the terms of the three sources. Every figure they
recomputed equalled its file or its cache, and none found a figure printed on a page that differs from its source. They
listed 34 points, seven of them important, 24 minor and three older than this release (the focus after a key on a button
that the next page replaces, the tin file and the fixture of the Bureau's own records, which is a choice made without the
owner and is listed with the others). Each was checked against the code and the files before it was decided what to do
with it; a reader's proposal was not taken as a specification.

- **The Census Bureau's files.** Held: every row of the cache for the 21 monthly export files of January 2025 to September
  2026 equals its recomputation with the reader's own parser (none differs, none is missing, none is extra); the base year
  taken from the year-to-date fields of the file of December 2024, domestic exports only, equals it row by row; the mark
  of domestic or foreign has two values in the 22 files and no third; the totals of foreign exports by group equal the meta of
  the cache; the imports of September 2026, the converted volumes, the series, the latest months and the ratios recomputed
  with no difference; 19 lanes and 80 rows of commodity tables read in a browser at two widths with no difference. The
  important point: the monthly block printed 0.2, 3.2 and 0.09 kt as the base-year figure under the three potash lanes that
  leave the United States, whose yearly CEPII BACI flows are 264, 102 and 98 kt, and nothing said why. The series are the
  domestic exports (a lane starts in the country of origin), and in 2024 the Bureau recorded 104.1 kt of domestic and
  4,330.1 kt of foreign potash exports, 97.65% foreign; the comparison sentence exists only for a pair of at least 500 kt.
  The minor points: the page called the crude oil factor EIA's, while it is the atlas's median of two EIA series, and the
  converted mass was measured about 5% above the shipping weight of the Bureau's vessel rows; a table of estimates was headed
  "2024 as declared"; the ratio of the comparison sentence printed as the file holds it ("3.2 times"); a small estimate
  printed as "0.0012 Mt"; the file of the base year has no saved header beside it; four overseas departments of France have no
  country of the atlas.
- **Eurostat's figures and India's.** Held: all 314 Eurostat reporters end in the month the rule gives; 1,017 series and
  26,951 values (in that state; the files hold 1,018 series now) equal the cache; the band of the comparison (278 pairs,
  292 tested in that state) and the 47 series with a ratio recomputed with no difference; the atlas's extract of CEPII
  BACI equals the full file of 2024 for every pair of at least 1,000 tonnes or a million dollars; India's cache rebuilt
  from the saved answers (3,540 rows, 179 with an estimated weight) and its 61 series and their shares of estimated weight
  equal; no row of UN Comtrade in the tree; 19 lanes and 13 commodity tables read in a browser at two widths with no
  difference. The important point: the reader's floor of 1 kt was applied by reporter, partner and code, not by partner,
  so a partner kept for one code of a group lost the rows of a small second code. The bloc's ferro-manganese from Brazil
  lacked code 720211 (6 months, 0.656 kt over the window) and the bloc's refined copper from Russia lacked code 740319 (18
  months, 0.825 kt), so that the page said "11 of 12 months" where the answers hold twelve; over all the pages 47 series
  of the bloc in 12 groups were short of Eurostat's answers. The minor points: two rules were weakly pinned by tests (the
  window of India's share of estimated weight, and a zero never written for a month with no record); the web test of the
  comparison had a slack that meant nothing; four reporters have no record of their own in a latest month for one group
  (the rule stays: a reporter's latest month is the latest month it reported anything); and one pair, Sweden's coal from
  the United States (504.9 kt in 2024), was listed with no ratio, which the reader put down to the floor and which was so
  through the rule of twelve months: its only record of November 2024 was a row of 4 kg under another code of the group,
  which the floor had cut. With every row kept the pair has a ratio of 0.984.
- **The pages, in a browser.** Held: all 855 lane pages at 1440 px (879 reporter rows, 2,637 cells, 879 lines of months with
  no quantity, 65 comparison sentences, 879 source lines) and 16 commodity pages (52 tables, about 1,070 rows, 126 marks)
  compared with the files; 1,066 chart readouts on 40 lanes; no sentence tells the visitor what to do; "none recorded" is
  printed on declared figures only and "no figure" on estimates only; the keyboard order, the fold, the chips and Escape;
  nothing stored in the browser; no sideways scroll at five widths; 20 lanes opened in a row with delayed files never show the
  block of another lane. No important point, seven minor: a sum under 0.05 kt in a group in kt printed as "0.0 kt" (a tin
  sum of 0.025 kt, beside a change of -85.7%); a tie at the last printed digit rounds down (0.0115 Mt prints 0.011; 4 of
  about 2,600 cells); the change of two estimates printed to 0.1% ("+334.4%" beside "3.3 Mt" and "0.75 Mt"); the monthly
  chart had a summary for assistive technology and no table of its points; a group file that fails to load left the block
  silently absent; after Enter on a button that the next page replaces, the opened page does not take the focus (older, on
  the published site too); and the lead of the section of the methodology named the lanes that end in the Union only.
- **The monthly step and the states a run can leave.** Held: the step run on a scratch tree with a blocked network and
  Eurostat's real answers through every ending it could build: the ordinary failures (a builder that fails, a validator that
  fails, a builder that passes its time) put the tree back byte for byte (3 of 3); a stop during the reading of Eurostat or of
  the Bureau leaves a consistent tree; of twelve states, the six that are states of next month pass the builder, the
  validator and the guard, and the other six are states of loss; the rule of lateness compared between its Python and
  TypeScript implementations on 20 edge cases, no difference; 54 monthly tests pass in the state of a revised base year; the
  forgiveness that the test of the routes gives to the corrected port code covers that code and nothing else. Three important
  points. A stop signal in the builder or in the validator left the monthly files half rebuilt while the four caches went
  back, and the job could commit them. The step did not run the guard: six damaged states passed the builder and the
  validator and were refused by the guard in the finish action, which then discards the whole job, the yearly sources
  included (one of the six can come from a real answer: one member state missing from one code stays under the tenth that
  Eurostat's reader tolerates). And both implementations called a source late from 00:00 UTC of the 15th, the day the job
  reads at 22:17, so that the weekly check of a Monday that is a 15th (15 February and 15 March 2027) would have opened
  "Data stale" for a source on time. The minor points: a monthly file of 3 MB passed both checks, and the reason of a failed
  validator was the first line of its error stream, which is a standing warning.
- **The documents and the terms.** Held: the 25 quotations of the publishers' pages are word for word; no sentence of the
  registry, the notice, the methodology, the guides or the page says or suggests that UN Comtrade, the United Nations or the
  owner permits the publication of India's series; Eurostat's working file equals the answers received; no real row of an
  answer of UN Comtrade is in the tree; the built site offers no download of the monthly figures. Two important points: the
  registry's entry for the Census Bureau's monthly files said that the United States' exports of liquefied petroleum gas are
  converted and shown as an Atlas estimate, while they give no monthly series; and two comments in the code of the UN
  Comtrade reader called its two limits (40 requests in a sitting, 20,000 rows in the tracked file) the owner's go, when the
  atlas set both itself. The minor points: several places said "at most four files a run" where the limit is four files of
  each flow; the Census entry did not say that the repository keeps a test fixture of 156 of the Bureau's own records; the
  methodology pointed at "the previous lead" without naming it; the updating guide described the monthly step as reading
  Eurostat only; the tracked tin file keeps more than "a few figures" (older than this release); and the line under the
  commodity tables did not name Eurostat's dataset as the lane page's line does.

What was decided is told with the corrections below. Four points were left as they are and are listed in the known limits:
the rule of the comparison (a pair is tested when the larger of its two sides reaches 500 kt, so a pair under it carries no
sentence however far apart its two figures are), the tie rounded down by the function that prints every figure of the site,
the focus after a key on a button that the opened page replaces, and the estimate of the crude oil exports with the one
density of the site.

Five packages corrected what was found, each built by one implementer in a separate working tree and read by one independent
checker; the orchestrator merged them one by one, rebuilt the generated files with their builders
and ran the three consistency checks and the two validators before each merge. Two of the five checks were "not
acceptable" and were repaired (the bloc's list of origins and the scheduled job, told below); the other three were "ok, with
minor points".

- **The exports of goods of foreign origin, and the factor of crude oil.** The monthly files of crude oil, direct reduced
  iron, monoammonium phosphate and potash now carry, on the reporter of the United States' exports, the Bureau's two
  totals of the base year to all destinations, the goods of foreign origin and the domestic exports, in thousand tonnes,
  where the foreign exports are at least 1% of the two together (the constant `FOREIGN_SHARE` of the builder; the other 50
  group files and the comparison file are unchanged). The series stay the domestic exports. Wherever the figures of such a
  reporter are printed, the page says what they leave out, once: "Not counted here: the exports of goods of foreign origin
  shipped out again, which the Census Bureau records apart. For potash they were 4.33 Mt in 2024, to all destinations,
  against 0.10 Mt of domestic exports." The two totals go through the function that prints every flow of the site, so in the
  unit of the file (the four files are in Mt); for crude oil both are estimates and say so ("they were an estimated 7.3 Mt
  in 2024, to all destinations, against an estimated 200 Mt of domestic exports"); on a lane that two countries declare the
  sentence is led by "Declared by United States:". The factor of crude oil is named for what it is: 7.33 barrels per tonne,
  the median, over 1980 to 1999, of the ratio of two EIA series of the United States' crude oil production in barrels and in
  tonnes (the EIA publishes no such factor, and it describes the production of those years, not the crude oil that the
  country exports now). The method does not change: one crude oil density on the site. One measurement, made once on
  the Bureau's file for September 2026, is stated in the methodology: 42 domestic export records of crude oil were wholly by
  vessel, held 97.3% of the month's 122,532,558 barrels and weighed 15,460 kt over 119,262,822 barrels, 7.71 barrels per
  tonne; the atlas's 7.33 puts the month's estimate 5.2% above the weight of those records. The checker reproduced every
  figure with a parser of its own and found four minor points, of which the orchestrator applied three (two tests that hold
  the reason for leaving the field out of a group, each proved with its fault; a test that asserted a premise of the tracked
  state, which now skips when the premise is absent; two lines of whitespace put back); the fourth, that the documents said
  "the page says" before the page did, is answered by the page below.
- **The reader of Eurostat keeps every row of a partner the table names.** Its floor of 1 kt is gone. A floor on the partner's
  total over the codes of its group was not chosen: the reader takes one code at a time and a refused code keeps its old
  rows, so such a rule breaks whenever the codes of a group are not all accepted in one reading. The working file was rebuilt
  from the answers saved on 2 December, with no request and with its read date unchanged: 248,784 rows where it had 156,726
  (1,575,554 bytes where it had 1,106,790), its meta byte for byte the same, and a second reading is byte for byte the same
  file. The group files and the comparison file were rebuilt: every Eurostat value equals the saved answers (0 differences on
  1,033 series and 32,772 values in the state of that package), the series of the lanes, of the Census Bureau and of UN
  Comtrade are unchanged, 99 series of the bloc changed, and the pair of Sweden's coal from the United States has its ratio.
  The documents say what the reader keeps; tests fix the windows of the two shares and the rule that a month with no record
  is never written as zero. The checker found five minor points, of which three were applied (the reader's docstring says
  what its check on lost series counts: the series of 5 kt or more, refused when more than a tenth of them is gone (the third
  reading and the documents' package below say that the check is made for each code on its own); a
  helper's docstring no longer names a floor; two imports back in their order), one answered by the merge and one left (three
  long lines of two documents).
- **The bloc's table of origins lists an origin from 1 kt over the whole window.** With every small row kept, origins of a few
  hundred kilograms took places among the bloc's twelve origins on a commodity page and pushed out real earlier suppliers
  (16 groups differed from the previous lists, 32 origins in and 16 out). The builder now lists an origin for the bloc only
  when the bloc's imports from it over the whole window, all the codes of the group together, reach 1 kt (`BLOC_MIN_KT`, an
  assumption of the atlas); the twelve are then ranked by their last twelve months as before, and a series with fewer than
  three months with a figure is still not written, so that an origin among the twelve with fewer than three months leaves
  its place empty (the rank comes before that rule). The floor decides what is listed, never what is counted: every sum, the
  comparison with the yearly flows and the lanes of the member states are unchanged. The lists equal the earlier ones in 40
  of the 41 groups that have a bloc reporter; iron ore also lists Argentina (79.761 kt over the window, in four months), and
  the 15 group files that changed lost 31 series of a few hundred kilograms and gained 16 against the state of the Eurostat
  package; 464 bloc series and 14,985 values equal the saved answers. The checker found this package not acceptable, for one
  important point: two faults that change which origins a visitor sees were caught by no test (the rule of three months
  applied before the ranking, and a ranking without the tie broken by code). Both are now caught, each by a test written for
  it that fails under the fault; two minor points followed (the guard refuses the package's files against its own parent,
  which is the transition out of a state that was never published, not a state a job can reach; and a docstring).
- **The monthly step leaves the tree it found, and judges its own files with the guard.** A step that is stopped or fails
  now puts back the monthly files and the comparison file as well as the four cache files, on every exit that is not a
  success, signals included; the builder writes each file whole through a temporary file, the index last. After the
  validator the step runs the before-and-after data guard on its own folder, with the same "accept large moves" setting as
  the finish step (one `env` line, no new step, job or cron line); a refusal is a failed build of the step, so that the
  yearly sources of the same run are not discarded with it. A failed validator names its first error, not the standing
  warning that it prints before it. The validator refuses a monthly file over 250,000 bytes. The two customs sources are
  no longer called late on the 15th itself, the day the job reads them, in both the Python and the TypeScript
  implementation, a table of cases being read by both (the day of the lateness was moved again after the third reading:
  see below). The documents say what a stop leaves, and what a kill that cannot be answered can leave. The checker found
  this package not acceptable, for three important points: a test pinned a comment to the size and the month count of
  today's largest file, and would have failed at the next monthly run; a test compared the file that defines the job with
  the last commit and failed as soon as the change was committed; and the fault "the build catches ordinary exceptions
  only" was caught by no test. All three were repaired, with five minor points (a test of the build on its own with a stop
  signal; a test that the put-back writes the index after its files; the documents name the three sources that a stopped
  step leaves begun and what a kill in the builder leaves; the table of failures names the guard; an assertion that always
  passed is deleted). The test of the Census step also needed the guard in its sandbox, which the repair and the merge
  preview each found. The repair refused one point: the new test file takes about four minutes (53 tests with the two
  added after the third reading), which is a known limit, with a package of the next release to bring it down.
- **The pages.** Besides the sentence on the exports of goods of foreign origin above: a table whose figures are estimates is
  headed "2024, same source" instead of "2024 as declared", every text of a row says "same source" and calls the figure an
  Atlas estimate, and the accessible name of the table ends with "Atlas estimate" (the tables of the other reporters keep
  "2024 as declared"); the ratio of the comparison sentence has two decimals, always ("0.50 times the 13.3 Mt"); a figure
  that is not zero is never printed as zero (a sum under 0.05 kt in a group in kt keeps two significant digits: 0.025); the
  change of two estimates is printed to two significant digits and its hover text says that it is computed before rounding;
  both monthly charts have a table of their points for a screen reader, with a note for a month with no figure; when the file
  of a group that the index lists cannot be loaded, the block says "The latest months could not be loaded." in a status
  region, and a group with no file prints nothing; the source line under a commodity table is the lane block's, so that the
  dataset is named the same way on both pages; the Guide and the methodology describe all of it. A commodity page whose
  groups have no monthly file keeps no empty status region once the load has ended. The size of the script went up by 3 kB
  (694 kB of its 700 kB budget when this package was built). The checker read it in a browser at three widths: the sentence
  once on each of the 20 lane pages of the four reporters that carry the field (11 of crude oil, 2 of direct reduced iron, 4
  of monoammonium phosphate, 3 of potash), each equal to the checker's own expectation, and none on 60 lane pages of
  reporters without it; about thirty faults put in a copy were each caught by a named test. The verdict was "ok, with minor
  points" (four), of which the orchestrator applied three: the empty status region above, the test of the figures in kt (it no
  longer asks that the published files hold a group in kt, which a state of the files without one would have turned red), and
  a comment and a message of that test reworded. The fourth was a statement of the builder's report
  on how many lane pages carry the sentence for crude oil; the pages were right and the report wrong: the sentence is on all 11
  crude oil lane pages that show the United States' figures.
- **What the orchestrator corrected by hand, and why.** The documents' second-reading points were corrected one by one, each
  with a new test seen to fail on the earlier text (eight of nine; the ninth, the line under the commodity table, went to
  the pages). The limits of the checks were raised, because the tests of the monthly customs layer rebuild their files many
  times: with the variables a GitHub machine sets, the Python unit suite of the fourteenth release took 4 minutes 1 second
  on GitHub and 246 seconds (217 of processor) on the machine of the work, while the preview of three merged packages took
  1,151 seconds there on a loaded machine (923 of processor), which is about 17 to 19 minutes expected on GitHub, over the old
  limit of 15; the suite now has 45 minutes (from 15) and the job of the checks 60 (from 25), with no new job, step or cron
  line. The checks are run once on GitHub, on the branch of the work, before the main branch is touched, and each step's
  duration is read there. The comment of the ceiling on a monthly file gives its measure with its day (on 4 December 2026 the
  largest file, that of crude oil, was 27,784 bytes for 33 months), and the test of the ceiling holds the comment to that dated
  shape and no longer asks that the ceiling be over twice the largest committed file, which a month more can cross; the test
  that compared the job's file with the last commit was deleted (it passed by construction on a clean checkout, and another test
  of its class holds the step's `env`).
- **The whole suites on the state that was read.** Before the corrections the whole unit and web suites were run on the state
  under review, in both modes: 3,572 unit tests (19 skipped) and 1,261 web tests (1,260 pass, 1 skipped), none failing, with
  the status files unchanged, and the types clean. After the five merges, the unit files of the monthly layer were green plain
  and with the variables a GitHub machine sets, the web files green and the types clean, and the script that checks the public
  site, after it learnt the two new rules of the pages (the change of two estimates to two significant digits and the sentence
  on the exports of foreign goods), passed 153 checks and failed none on its local copy. The published branch had moved (the
  two weekly jobs of the evening of 3 December wrote their times in the status files and nothing else) and was merged into the
  candidate. The final commit gets its own whole runs (see the checks).

The corrected state was frozen once more and read a third time by four independent readers, each on a frozen copy of the
candidate as it stood when it began, each with its own subject and each with code of its own: the data, from the
publishers' files up; the pages in a browser; the scheduled job and the states it can leave; and the documents with the
terms of the three sources. None found a figure printed on a page that differs from its source. They listed 27 points: four
important, 21 minor and two older than this release (two of the points were found by two readers). Each was checked against the
code and the files before it was decided what to do with it.

- **The data.** Held: with no difference, the totals of foreign exports of the four groups that carry the field,
  recomputed from the Bureau's file of December 2024; the 248,784 rows of Eurostat's working file on each side, read from
  the saved answers; the 1,018 series and 32,253 values of the Eurostat group files; the lists of origins of the bloc for
  every group that has a bloc reporter; the whole comparison file (declared sums, pairs, ratios, band); and the crude oil
  factor and its dated measurement. Eight changes put in copies, one at a time, were each caught by a named test. No
  important point, three minor: a test of the United States' series fails when the Census cache has no rows of the base
  year, a state that only a change of base year made by hand can produce (about 25 tests fail and the guard refuses 93
  changes); no document said what a person does when the guard refuses a `foreign` field that has vanished; and two faults
  were caught only by an older class of tests (nothing to do).
- **The scheduled job.** Held: the monthly step was stopped 119 times and killed three times; every time the tree was put
  back as it was found, the index of the monthly files last, and the step ended with success; the Python and the
  TypeScript implementations of the lateness of a source agreed on 2,016 generated cases. Two important points. First, a
  build that the validator or the guard refuses records its failure in the status file, a published file, with the
  checker's own first line, which holds the name of a script and a path under `data/`; the test that keeps repository
  paths and code names out of every published text reads the status file too, so on the commit that held such a failure
  the checks that precede the publication of the site would have failed, the site would not have been republished and an
  issue "Site not republished" would have opened, until the source succeeded again (a month for the monthly sources, and
  the weekly updates of the prices and the ports would have waited with it). The reader showed it on a scratch repository,
  and the orchestrator found that it is older than this release and wider: every job records the raw text of its failures,
  and the committed status file held one for CEPII BACI that passes only because its words are not on the list. Second,
  the two customs sources were called late from 00:00 UTC of the 16th, while the job that reads them starts at 22:17 UTC
  on the 15th and publishes after that: the page would have said "A newer month should have been published by now." of a
  source that is being read, from midnight until the publication that follows the job (two minutes for a job that starts
  on time and is published 1 hour 45 minutes later, hours for a job that GitHub starts late), every month for the Census
  Bureau's files in the reader's calendar of six months and in two months of seven for Eurostat's; and a job that GitHub
  started about fifteen hours late, less the time it takes to commit (the weekly jobs have started six to seven hours
  late), would have made the check of a Monday that is the 16th open "Data stale" for a source on time. Six minor points:
  the sentence of the documents on that Monday left out the time the job takes to commit; the guard of the step compares
  with the last commit, so that a difference the yearly step has left in the monthly files is blamed on the monthly
  reading (two alarms open, nothing is lost that was not lost already); a stop in the milliseconds between the record that
  the two sources answered and the record of the build leaves the status file saying the new month while the files are put
  back; two faults were caught by no test (a temporary file of a killed run taken for a monthly file, and the ceiling of a
  monthly file counted in characters instead of bytes); a crash of the guard is recorded by the first line of its error
  output, which is a place in the code, and a command ended alone by a signal by its negative exit code as it is; and the
  documents did not say what a person does the day a monthly file reaches the ceiling.
- **The documents.** About a hundred sentences were checked against the pages, the files and the code (14 figures
  recomputed). Held: the registry and the table generated from it; the licence test; the three entries "terms to be
  confirmed" with their terms; the sentence on the foreign exports, word for word, on the pages of potash and crude oil
  and in both commodity tables; the header "2024, same source"; the two-decimal ratio; the lists of the bloc on 41 groups;
  the rules of lateness in the documents, the Python module, the page's module and the table of cases. Two important
  points, both false sentences of `METHODOLOGY.md`: the series check of Eurostat's reader was said as refusing an answer
  with "fewer series than the cache holds", where the code refuses only an answer that has lost more than a tenth of the
  series of 5 kt or more (a smaller series that is gone is not noticed, and 70.6% of the series of the working file on 3
  December 2026 are smaller); and the paragraph on domestic and foreign exports said that the two totals "say why" a lane
  of the group lies far under the yearly CEPII BACI flow, a cause that the atlas does not establish. Eight minor points:
  the bullet "What the layer is" named the Union alone and said "never an estimate"; the rule of the bloc's list was
  worded twice and not at all in the Guide; two sentences called the crude oil factor "EIA's own ratio" (it is the atlas's
  median of two EIA series); a docstring and a sentence spoke of a floor of the reader that no published state had; the
  row of the monthly job in `docs/UPDATING.md` named Eurostat alone; the failure text, as above; the commit messages that
  say "now" and "no longer"; and the figure "about a ninth" of the ceiling, a typed figure with no test.
- **The pages, in a browser.** The reader worked at 1440, 390 and 360 px, on the frozen copy of the candidate against the copy
  of the state before the corrections. It read all 847 monthly blocks of the lane pages and 37 commodity pages (157
  snapshots: each reporter, list closed and open), recomputed about 46,000 figures from the files with its own code (no
  difference), and compared 387 lane blocks and 1,757 table rows text for text with the state before: every difference was of a
  kind that had been announced, none unclassified. It made the failure sentence appear in 64 runs (4 groups, lane page and
  commodity page, 8 ways for the file to fail); a malformed field of the foreign exports (six shapes) printed no sentence and
  left no empty element; the six lanes with no file asked for the index only; the citations were each once; nothing was stored in
  the browser, no request left the site, and the Tab order was as before. No important point. Four minor: the header "2024, same
  source" of a table of estimates takes three lines in its column at desktop width (the header row is 44 px high where it was
  30; nothing is cut); the fold's title "Latest months, as declared" stands over the tables of the United States' crude oil and
  LNG, which are Atlas estimates (the table's own label, header and notes say so); a stale comment in the code of the charts; and
  the wording of the crude oil phrase, which needed nothing. Two older observations: the product label of a lane page and of a
  commodity page differ ("Potash" and "Potassium chloride"), and on a phone the Legend is closed on load, as on the published
  site.

Two packages corrected what was found, each built by one implementer in a separate working tree and read by one independent
checker; the orchestrator merged them one after the other, rebuilt the generated files with their builders and ran the three
consistency checks and the two validators before each merge. Both checkers returned "ok, with minor points", and no repair was
needed.

- **The documents.** `METHODOLOGY.md` now says the series check of Eurostat's reader as the code has it: an answer is refused when
  it has lost more than a tenth of the series that the cache holds for its code and that total 5 kt or more over the window
  (two named constants of the reader), and the document says what the check does not notice, and what the before-and-after guard of
  the data files holds on top of it. The paragraph on domestic and foreign exports states the two totals and says that the atlas
  does not establish why a lane of the group shows a base-year figure far under the yearly CEPII BACI flow. The bullet "What the
  layer is" names the four kinds of reporter, imports or exports, and calls a converted volume an Atlas estimate. The ranking of
  the bloc's origins has one wording, and the rule of the three months is said where the list is. The crude oil factor is named as
  "Volume units" names it (the atlas's median, over 1980 to 1999, of the ratio of two EIA series of the United States' crude oil
  production, in barrels and in tonnes) in the row of the check K3 and in the paragraph of the conversions, and the LPG factor
  likewise. The reader's floor is no longer named where it has none. The row of the monthly job in `docs/UPDATING.md` names the
  Census Bureau's monthly files beside Eurostat's. The Guide's entry of the commodity table gained three sentences: the rule of
  the bloc's list, the line on goods of foreign origin, and the sentence of a failed load. The checker recomputed the bloc's list
  of all 41 group files from the cache with a function of its own (no difference), read the Guide's entry and three commodity
  pages in a browser, and put thirteen faults of its own in a copy beside the builder's fourteen: all were caught by a named test.
  Its four minor points: the orchestrator corrected three. Three new tests compared source text with its line breaks and
  spaces and now compare it folded; the series check is made for each code on its own, which the two sentences, the docstring and
  the tests now say, with a new test (two series gone from the answer for a code are refused when their whole total is in that
  code and pass when the same total is spread over two codes; proved by making the check over every code of the cache, which
  fails the test); and the test of the two commodity pages that asserted "Atlas conversion" on both now asserts it on a page
  that prints a barrels-per-tonne ratio and skips when none does. The fourth, section 10 of `METHODOLOGY.md` and one sentence of
  the LPG paragraph, which still say "the ratio of EIA's own series", is left for the next release, since the words are true and
  go with the generated texts of the two factors.
- **The scheduled job and the late day.** The rule against repository words in the published texts no longer reads the raw
  error of a failed run, which the status file keeps for the person who maintains the atlas and the issue "Data update
  failing" (the `last_error` of an entry of the sources, in that file and at that place only: the same text anywhere else
  in the status file, or in any other data file, still fails the rule). No failure text changes. A test holds that no file
  of the site's code, of its static page or of its build scripts names the field, so that the site never copies it. The
  decision is the orchestrator's and is listed with the choices made without the owner. The two customs sources are on
  time through the 15th and the 16th and late from 00:00 UTC of the 17th, of the fourth month after their latest month for
  Eurostat and of the third for the Census Bureau, by one named margin of two days (`READ_MARGIN_DAYS`), the same in the
  Python module of the weekly check and in the page's own code, with a test that the two are equal; the kind of the other
  monthly series is unchanged (late after the 15th of the second month). The day is a choice made without the owner,
  listed with the others. The 17th at 00:00 UTC is 25 hours 43 minutes after the scheduled start of the monthly job (the
  15th at 22:17 UTC); the weekly check of a Monday that is the 16th comes 15 hours 20 minutes after it and no longer calls
  the source late; on a Monday that is the 17th it comes 39 hours 20 minutes after it. For the page to say "A newer month
  should have been published by now." before the job has published, the job would have to start more than 20 hours 58
  minutes late, its limit of 285 minutes counted. The sentence of the weekly check ("should have been read by the 15th of
  ...") and the page's sentence stay true, since the 15th is the day of the reading. The two implementations were compared
  on a grid of 3,270 cases: no difference. The table of cases now holds 37, among them the 15th, the 16th and the 17th for
  each kind and the next Mondays that are a 15th, a 16th and a 17th. Two tests were added (a temporary file left by a
  killed run in the folder of the monthly files is not taken for a monthly file and is gone after a failed build; the
  ceiling of a monthly file is in bytes, not in characters), and three passages of `docs/UPDATING.md`: the day a monthly
  file reaches the ceiling (it is refused at every run until it is under the ceiling again; a fault of the build is
  likelier than growth; the person raises the ceiling with the size beside it), "When the base year moves" (nothing is
  committed before the last step, and the scheduled job never makes the state in between), and the guard, which stops a
  build in which the field of the foreign exports of a reporter is gone, and which a person who has checked accepts by a
  hand start with "accept large moves". The builder put eighteen faults in a copy, all caught by a named test, and ran the
  whole unit suite (3,735 tests) and the whole web suite (1,282 tests) on a scratch repository that holds the status
  entries of a refused build: the only failure was the label test told below. The checker read the whole diff (the
  builder's thirteen files and no other), recorded fourteen raw failure texts of its own the two ways the jobs record them
  (the rule passes), put each of them in twelve other places of the status file and in other data files (the rule fails
  every time), ran the two whole suites on a state of its own made by a real refused build, put thirty-five faults in a
  copy (the sixteen of the brief and nineteen of its own: all caught by a named test), compared the two implementations of
  the late day with a rule written from the document's words on 68,628 cases (no difference in either language),
  recomputed the 37 cases of the table and the four durations from the cron lines of the two workflows, and replayed the
  step on copies (a lowered ceiling is refused at each run and the files are put back; the base-year state; a removed
  field of the foreign exports stops the guard). Its five points: the label test (not from the package, already
  corrected); wrong changelog lines in the builder's report (not used: the lag kinds of the two customs sources are new in
  this release, so for a visitor nothing changed, and the day is said once, in the release's own line); gaps of the
  builder's report that the checker filled with its own measures (nothing in the tree); the raw text of a failed run,
  which is public in two files of the data folder: the `last_error` of the status file and the `note` of each failed line
  of the log, `data/_status/log.jsonl` (the rule never read the log, since it reads only the `.json` and `.geojson`
  files); the site shows neither, the log has carried that text since the first release, and no secret was found in such a
  text; and an older wording, one second off, for the kind of the other monthly series ("late from 00:00 UTC of the 15th"
  where the code is strictly after that instant), left for the wording of the next release.
- **What the orchestrator corrected by hand.** The whole unit suite on the merged candidate, before either package was
  merged (3,704 tests), failed one test: the test that the label "Atlas estimate" is written once in the page code counted
  the comments of the file too, and the page package had added two comments that name the label (neither its builder nor
  its checker had run that test file). The test now counts the label in the code with its comments removed and still fails
  when a second string of the code holds it (shown). The other three runs (the unit suite with the variables of a GitHub
  machine, and the web suite in both modes: 1,279 tests, 1,278 pass, 1 skipped) were green, and the types clean. The whole
  unit suite ran once more on the corrected candidate in a tree that holds the publishers' files on disk: 3,704 tests, no
  failure, 19 skipped, in 1,352 seconds on the shared machine (130 skipped without those files). The test of the tie, that
  the site never reads the raw error, was extended to the static page and the public files of the site; the test of the
  sentence on the ceiling now reads the number where the ceiling is defined instead of a typed figure; eight faults put in
  the tree and taken out again were all caught. A stale comment in the code of the charts, which the reader of the pages
  found, was corrected.

What was decided not to do in this release, and why, is listed in the known limits or put to the owner. The notes of the
check K3 and the commodity pages still word the two barrels-per-tonne factors as "the ratio of EIA's series", which is
true and short, and section 10 of `METHODOLOGY.md` likewise: they are rebuilt with the engine's texts in the next release.
The header "2024, same source" does not fit its column at any width that leaves room for the partner's name, so it needs
other words, which the Guide, `METHODOLOGY.md` and their tests pin. The fold's title is kept, since it names the layer for
a whole page. The guard of the step still compares with the last commit, the stop between the two records of the step is
not closed, and a crash is still recorded by one line of its output. No note was added under the commodity table for the
rule of the bloc's list (a question for the owner). The commit messages that say "now" and "no longer" were left as they
are, since a message describes a change between two commits and the commits are published as they are.

### What a visitor sees

- **The lane block "Latest months".** On the page of a lane whose reporter has a series, directly under the tiles, a block
  charts what the reporting country declared in its customs statistics, month by month to its own latest month. The
  reporter is the importing member state or the Union as a bloc (Eurostat), the United States as exporter or as importer
  (the Census Bureau) or India as importer (UN Comtrade). A lane that one country declares has bars. A lane that two
  declare, the United States as exporter and the importing country, has one chart with a line for the importer and a
  dashed line for the exporter, two source lines and one notice of Eurostat's. Under the chart, three cells for each
  reporter: the last twelve months, the base year as the same reporter declared it, and the change of the first against
  the second. A line under the chart (under each reporter's strip on a lane of two) names the months with no quantity
  recorded, a run of three months or more as a range with its count. Nothing is printed for a lane with no series or with
  fewer than three months with a figure. For the United States' exports of crude oil, direct reduced iron, monoammonium
  phosphate and potash, a sentence under the notes says what the series leave out (see the sentences below). The chart has a
  table of its points for a screen reader. When the file of a group that the index lists cannot be loaded, the block says
  "The latest months could not be loaded.". The block is never added to the yearly CEPII BACI figure of the lane, which the
  page prints as before.
- **The folded table of the commodity page.** On every commodity page whose customs groups have a monthly file, after
  "Seaborne lanes", a fold "Latest months, as declared" (closed when the page opens) holds one table for each group,
  headed by the group's name where the page has several groups or the group is not the page's own commodity (coal on the
  page of thermal coal). It gives the largest partners of the reporter: a line of the last two years, the last twelve
  months, the base year as the same reporter declared it, and the change. A group read from more than one reporter has a
  chip for each (a member state, the Union, the United States as exporter or as importer, India). The rows run from the
  largest sum down, rows with no month in the window after the others, and the table shows the first rows until "Show
  all", which counts the rows. The partners are never added together: no total is printed. A table whose figures are
  estimates is headed for what it is: its base-year column reads "2024, same source" where the tables of declared figures
  read "2024 as declared". The table of the bloc lists an origin only when the bloc imported at least 1 kt from it over the
  whole window read (what is counted does not change). Under the table a line says what share of the group's yearly flows
  the table speaks for, and, for the United States' exports of the four groups above, the sentence on the goods of foreign
  origin. The source line under a table is the one of the lane block.
- **What each cell is.** A figure is the sum of the months of its window that have a record, and the window is the twelve
  months that end with the reporter's own latest month. When a month of the window has no record the cell says how many
  have one ("9 of 12 months to Sep 2026" in the lane block, "9 of 12" in the table, with "months" read aloud), so that a
  sum of fewer months is never called a year's. A window with no month reads "none recorded", never a zero. The words "no
  figure" stay for what is truly absent for another reason: a month of a converted volume whose density the Bureau's files
  do not give, and a change that cannot be computed. The change is given when both windows hold at least one month and the
  base sum is above zero, as a percentage that says in its hover text how many months each side holds; for two estimates
  it is printed to two significant digits, worked out from the sums before they are rounded, and the hover text says so.
  The base year is the one the same reporter declared ("same source"), never BACI's. A figure that is not zero is never
  printed as zero: a sum under 0.05 kt in a group in kt keeps two significant digits (0.025 kt). A double dagger beside
  the base-year figure marks a pair whose base-year figure lies outside the usual range around the CEPII BACI figure of
  the pair; the table's footnote says so and that the atlas does not establish why; the sentence that names the BACI
  figure is the mark's hover text and its text for a screen reader, and is printed in full on the lane page. A dagger
  beside a partner of India marks net weights that UN Comtrade estimated in part. Below 480 px the table has no base-year
  column, so no double dagger and no footnote; the lane page prints the sentence at every width.
- **The sentences that say what a figure is.** The block says whether a figure was declared by a customs office or
  estimated. The importers' and the United States' figures are declarations ("Declared by Germany"). The United States'
  exports of crude oil and of LNG are "Atlas estimate": the Bureau gives barrels and cubic metres, and the atlas converts
  them to tonnes at 7.33 barrels per tonne for crude oil (the note names it as the median, over 1980 to 1999, of the ratio
  of two EIA series of the United States' crude oil production in barrels and in tonnes) and, for LNG, at the density of
  the Bureau's own vessel rows of the month, with two significant digits. The United States' exports are called domestic
  exports ("goods of foreign origin shipped out again are not counted"), and for the four groups in which those goods are
  at least 1% of the Bureau's exports of the base year (crude oil, direct reduced iron, monoammonium phosphate and potash)
  one sentence gives the two totals of that year: "Not counted here: the exports of goods of foreign origin shipped out
  again, which the Census Bureau records apart. For potash they were 4.33 Mt in 2024, to all destinations, against 0.10 Mt
  of domestic exports." The comparison sentence gives the ratio with two decimals ("0.50 times"). India's block says that
  the net weights are those UN Comtrade gives for India's declarations, "declared, or estimated by UN Comtrade where it
  says so", and gives the share of the mass that UN Comtrade estimated, for the last twelve months and for the base year
  (for refined products from the United States 54.8% and 78.4%; from Singapore 30.8% of the base year; read by hand on 3
  December 2026). The source line names the dataset, the latest month, the conversion and the date the source was read,
  and begins "Source: UN Comtrade." for India. Eurostat's block carries its notice: "Eurostat is not responsible for the
  figures as converted and summed by the atlas." The line under a table that speaks for the share of the yearly flows says
  "Pairs whose importer is India are 16.4 % of the 1,608.5 Mt of the atlas's yearly flows for coal (all types) in 2024
  (CEPII BACI with the atlas's corrections and estimates)" in that form, and says that the table covers no other pair.
- **The About window.** The Sources tab names Eurostat, the US Census Bureau and UN Comtrade for the latest months of
  trade, with the Bureau cited as the source of the original data only and the sums, the conversions and the estimates
  the atlas's. The list of limits says that the yearly flows are customs data of 2024 and that the blocks of the latest
  months are the monthly statistics of single reporters, about two months old when they are published. The freshness
  tab's lead-in says that the monthly customs statistics are read every month, and the tab lists the two customs sources
  before the monthly job has first run. The Method tab says how a sum, a count and a change are made.

### The three sources

- **Eurostat, Comext (imports).** Dataset DS-045409, asked by reporter, product and partner through its JSON-stat
  interface, which needs no key. The quantity is the net mass, all modes of transport, in hundreds of kilograms, converted
  to thousand tonnes; the partner of a record is the country of origin. The layer reads the 41 groups that have at least
  five main lanes into a member state of the Union from outside it (steel is left out: a prefix of more than a hundred
  codes). On 3 December 2026 it held 314 reporters (a reporter is one country or bloc for one flow of one group), 1,018
  series and a latest month of September 2026 for every reporter. These are declarations, and they are asked for the codes
  of each group's BACI definition; seven groups are asked at a heading where the dataset's codes were split or answer with
  no value in the base year. Eurostat's copyright page lists among its exceptions to free reuse "Data for countries other
  than" the Member States of the European Union and of the European Free Trade Association and the official acceding and
  candidate countries, with the United States, Japan and China as examples; the series are declarations of member states
  in which a non-European country is only the partner, and the atlas reads the exception as concerning those countries'
  own statistics, which no page settles (a choice made without the owner). The reader keeps every row of a partner that
  the table names, whatever the size of its series, and leaves out the aggregates of Eurostat's partner dimension and the
  partners the atlas cannot name. The repository keeps Eurostat's answers as received, with the source acknowledged
  (248,784 rows on 3 December 2026, 156,726 in the first state of the release): the owner decided this on 3 December (see
  "Decisions of the owner"). The registry says "terms to be confirmed" and the site offers no download of these series.
- **The US Census Bureau (exports and imports).** The Bureau's monthly files of merchandise exports and imports, one ZIP
  for each month, which need no key. The exports are read by Schedule B code and country of destination, the imports by
  the code of the import file and country of origin; both in net mass, converted from the unit of each ten-digit code
  (kilograms and tonnes). Only the domestic exports are added: foreign exports are totalled apart in the meta of each
  file, and for the four groups where they are at least 1% of the exports of the base year, on the reporter of the monthly
  file. The window starts in January 2025; the base year, 2024, is the year-to-date field of the file of December 2024. On
  3 December 2026 the layer held 36 reporters for 35 groups (20 of exports and 16 of imports), 470 series and a latest
  month of September 2026. The Bureau posts files again: on 2 December 2026 the files of 2025 carried the date of 30 June
  2026 and those of 2026 the date of 4 November 2026. The layer is read on the strength of the Bureau's statement for
  users who create their own estimates ("should cite the Census Bureau as the source of the original data only") and of
  its open-government page; no page of the foreign-trade section that was read names a licence for the trade files and the
  Bureau's question-and-answer site could not be reached, so the terms stay "to be confirmed" (a choice made without the
  owner, which stands for open question 27 as far as the monthly series go). The cache holds the atlas's own sums, never a
  record of the Bureau and no value in dollars.
- **UN Comtrade (India's imports, read by hand).** India's imports of crude oil, LNG, coal, LPG and refined products by
  partner, net weight, January 2024 to August 2026, read once, by hand, on 3 December 2026 through the interface that the
  key of a free account opens (at least 32 requests, 31 of them answers with data, one at a time, ten seconds or more
  apart, with at most 40 in a sitting; the key is kept outside the repository and written in no file). The cache holds the
  atlas's own sums by group, month and partner (3,540 rows on 3 December 2026, and a test fails at 20,000: that limit and
  the 40 requests are the atlas's own, not the publisher's); the answers as received stay in a folder that git ignores.
  Part of India's net weights are estimates that UN Comtrade makes and flags: the cache keeps those kilograms in a seventh
  column, and the page shows the share. The layer has five reporters and 61 series, 7 of them with a share of estimated
  weight. Nothing is scheduled: only a person reading again refreshes them. UN Comtrade's licence agreement, which the
  owner read on 3 December 2026 and the atlas could not itself, prohibits "any copying, automated browsing or downloading,
  redistribution, publication, or commercial exploitation" of its material "without the prior written permission of the
  United Nations"; UN Comtrade's own policy page on use and re-dissemination says that permission is not required for a
  free-of-charge data visualisation application and for limited amounts of data in a few tables and graphs, credited
  "Source: UN Comtrade.". The atlas relies on that page, which is its own reading; neither the agreement nor the United
  Nations' general terms of use grants the publication, no written permission was asked for or received, and the series
  stay "terms to be confirmed" with no download (see the choices, item 20, and "Decisions of the owner").

### The rules

- **A reading by reporter, not a reconciled flow.** Each series is what one reporting country declared as its imports from
  one origin, or as its exports to one destination. It is shown beside the yearly CEPII BACI figure and never summed with
  it, subtracted from it or shown as a share of it: the yearly figure is BACI's reading of both sides' declarations after
  the atlas's cleaning rules, the monthly one is one side's declaration.
- **The window and the sum.** Twelve months that end with the reporter's own latest month, not with the end of its longest
  series. A sum is of the months with a record; the count is shown; no zero is written for a month with no record; the
  change needs a month on both sides. A volume that the atlas converts has "no figure" where a month lacks a density.
- **Values to the tonne.** A file's `dec` is 3 and its unit the kilotonne, so a month is kept to the tonne and the page
  sums the months as declared.
- **The comparison with the yearly flows.** The base year as declared is compared with the atlas's extract of the BACI
  figure of the same pair, before the cleaning rules, for every pair whose larger side (the extract's or the declared)
  reaches 500 kt. The band is the 10th to the 90th percentile of the ratios of the pairs whose extract figure reaches
  500 kt: it is a detector of changes in the data, not a test against CEPII BACI. A pair under 500 kt a year is not tested
  and carries no comparison sentence, however far apart its two figures are. On 3 December 2026: Eurostat 279 pairs
  (293 tested), 0.732 to 1.166; the Census Bureau's exports and imports together, one shared band, 95 pairs (157 tested for
  the exports, 10 for the imports), 0.708 to 1.295; UN Comtrade 27 pairs, 0.984 to 1.02. A group outside the band
  carries the reason of its row in the table of exceptions, which only adds facts and claims no cause, or the general
  statement for its side of the band when it has no row. A pair outside the band carries a ratio, the CEPII BACI figure,
  and "the atlas does not establish why". 84 series carry such a ratio on 3 December 2026 (47 of Eurostat, 31 of the
  Census Bureau, 6 of India). Five groups of Eurostat lie outside the band (coke, LNG, manganese, phosphate rock, tin
  metal), two of the Census Bureau (corn above, potash below) and two of India (coal below, LNG above).
- **Domestic exports.** The Bureau marks each export record as domestic (grown, produced or manufactured in the United
  States) or foreign (goods of foreign origin that leave again). A lane of the atlas starts in the country of origin, so
  only domestic exports are added. Potash shows the difference: its 2024 base falls from 4,434.1 kt to 104.1 kt, because
  97.65% of what the Bureau recorded as potash exports was foreign (4,330 kt against 104 kt in the file of December 2024);
  the ratio to BACI is 0.126, below the band, and the row of the exceptions says the fact. The other groups whose foreign
  share of 2024 exceeds 1% are monoammonium phosphate (14.03%), crude oil (3.56%) and DRI (2.85%); every other group is
  under 0.5%. The reporter of each of these four groups carries the year's two totals, to all destinations, in thousand
  tonnes (the field is written only from 1% of the two together, `FOREIGN_SHARE`, an assumption of the atlas), and the page
  says them wherever the reporter's figures are printed. The page's sentence names the year and is printed whether or not
  the block prints the base-year cell.
- **Estimates and declarations.** The United States' crude oil and LNG are estimates of the atlas, from declared volumes
  (crude oil at 7.33 barrels per tonne, LNG at the density of the vessel rows of the same period, with at least ten
  vessel-only records for a code, never lent from one month to another, two significant digits). The factor of crude oil
  is the atlas's own median, over 1980 to 1999, of the ratio of two EIA series of the United States' crude oil production
  in barrels and in tonnes: it describes the production of those years, not the crude oil that the country exports now, and
  the Bureau's own vessel rows would give another density. One measurement, made once on the Bureau's file for September
  2026, puts the estimate of that month about 5% (5.2%) above the weight the Bureau records for the 42 records of crude oil
  wholly by vessel; the method is not changed, so that the site has one crude oil density. A share of India's net
  weights is estimated by UN Comtrade. Every other figure is declared.
- **Revisions and lag.** The Bureau posts a file again after its annual revision; each run asks the date of every file of
  the window and reads again the ones that changed, at most four a run for each flow, newest first; a month whose file was
  posted again and not read again says "figures of the file read on <date>". The latest month of the site is the latest
  that the publisher had released when the run of the 15th asked for it; the freshness table calls a source late only from
  00:00 UTC of the 17th of the fourth month after its latest month for Eurostat and of the third for the Census Bureau
  (the job reads on the evening of the 15th and GitHub may start it hours late, so a whole day of margin is kept: the
  source is on time through the 15th and the 16th; a choice made without the owner, listed with the others).
- **The bloc's table of origins.** On a commodity page the bloc's table lists at most twelve origins, ranked by their last
  twelve months, and only those from which the bloc imported at least 1 kt over the whole window read, all the codes of the
  group together (`BLOC_MIN_KT`, an assumption of the atlas). An origin among the twelve with fewer than three months with a
  figure leaves its place empty: the rank comes before the rule of three months. The least total decides what is listed,
  never what is counted. The commodity page does not say that smaller origins are left out.
- **A test that starts from committed data asserts only what holds in every state the jobs can leave.** A later reading
  can move a latest month, put a group outside the band, leave the two Census flows on different months or make the
  largest monthly file a month longer; a test of the monthly layer builds its own starting state and asserts nothing that
  holds only in the tracked one, neither the size of a file nor whether a change is committed.

### The monthly step of the scheduled job

- The yearly job (the 15th of each month, about 22:17 UTC, when GitHub starts it) has a step "Read the monthly customs
  statistics" after the yearly update. It reads Eurostat's Comext for every code of the groups in scope and the Bureau's
  files (a request for the date of each file of the window, and at most four downloads of each flow, newest first), checks
  each answer, writes the caches and rebuilds data/freight/lanes-monthly, then runs the validator of the freight files on
  its own monthly files and the before-and-after data guard on their folder, with the same "accept large moves" setting
  as the finish action of the job (one line of the step's environment; no new step, job or cron line). It stops asking
  after 30 minutes inside a limit of 40, stops a host for the run on an answer of 403 or 429, and exits with success
  whatever happens. A message of a failed validator names its first error, not the standing warning that it prints before
  it. The message of a failed run, which the status file keeps as `last_error` and which names scripts and files on purpose,
  is for the person who maintains the atlas and for the issue "Data update failing": the site never copies it, and the rule
  that keeps repository paths and code names out of the published texts does not read that one field (a choice made without the
  owner, listed with the others); the same text anywhere else in the status file or in another data file still fails the rule.
- When the build of the monthly files fails or raises, when the validator or the guard refuses the files, or when the step
  is stopped by a SIGTERM or a SIGINT (also inside the builder or the validator), the monthly files, the comparison file
  and the four cache files (the rows and the meta of Eurostat's cache and of the Bureau's) go back to their earlier bytes,
  one file at a time, each through a temporary file and a replacement, the index of the monthly files after the files it
  names and the meta of a cache before its rows; a later signal does nothing, so it cannot cut the put-back short. The
  builder writes each of its files whole through a temporary file, the index last, so that a stop at any point leaves
  every file whole. A stop in the middle of the caches leaves rows a month ahead of their meta, which the next run reads
  again. The two sources are recorded as having answered, with the end of the data the tree holds and a mark `set_aside`;
  only the build fails, and opens its issue at once, so that the yearly sources of the same run are not discarded with it.
  A step stopped by the limit of its job records nothing itself: the three sources it began and did not end (the two
  customs readings and the build) are recorded as failed by the finish action. A kill that cannot be answered (SIGKILL)
  leaves files that are each whole; after a kill in the builder the folder can hold groups of both readings, which the
  data checks accept and the rebuild check does not, until the next monthly run builds again. A source with a refused code
  fails after two monthly runs. The validator refuses a monthly file over 250,000 bytes (`MAX_FILE_BYTES`, an assumption
  of the atlas: on 4 December 2026 the largest file, that of crude oil, was 27,784 bytes for 33 months, about a ninth of
  the ceiling). A file that reaches it is refused at every run, with the readings set aside, until a person has looked at
  why it grew and raised the ceiling with its size beside it.
- A group that a reading puts outside the band, or leaves without a ratio, no longer stops the build or turns a test red:
  the comparison file gives it the general statement for its side. The status file and the log name such groups; no issue
  opens and the digest leaves them out. A person looks at the pair ratios for a factor of 10, 100 or 1,000 and adds a row
  when the difference is not one.
- The data guard holds the lane series of a monthly file (each must stay, with at least as many leading months), its
  first month and its last (which must not go back); the series of a bloc may change. The freshness table and the weekly
  staleness check date `customs-comext` as late from 00:00 UTC of the 17th of the fourth month after its latest month
  and `customs-census` from the 17th of the third (a margin of two days from the 15th, `READ_MARGIN_DAYS`), one table of
  37 cases being read by the Python and the TypeScript implementations. The 17th at 00:00 UTC is 25 hours 43 minutes
  after the scheduled start of the job; the weekly check of a Monday that is the 16th comes 15 hours 20 minutes after it
  and does not call the source late, and the check of a Monday that is the 17th comes 39 hours 20 minutes after it. The
  step first ran on a machine of GitHub on 4 December 2026, in a run started by hand after the publication (5 minutes 31
  seconds; see the checks); before the publication it had been tried on copies of the tree in the states a run can
  leave. The checks of every commit give the Python unit suite 45 minutes and their job 60.
- The Bureau's backlog: with four downloads a flow and a Bureau that posts the files of the year again with each release
  (observed once, in November 2026), the list of files posted again and not read again does not clear. In a model of twelve
  runs it holds 2 to 8 months of each flow until the spring and, if the Bureau also posts the year before again in June (an
  assumption), 12 to 17 after it. The page says "figures of the file read on <date>" for those months, which is true.
  `MAX_DOWNLOADS` stays 4: at the speed measured on the machine of the work, four files of a flow take 11 to 17 of the 30
  minutes.
- To see a failed build in full by hand, a person writes the answers into the caches with the readers that do not build
  and then runs the builder and the validator: the step run on saved answers puts the caches back and prints one line.

### The Guide, the keyboard and the text equivalents

- **The Guide** has three entries: the lane block, the commodity table and the country names in the two blocks. The entry of the
  commodity table says the rule of the bloc's list (at most twelve origins, from 1 kt over the months of the file), the line
  on goods of foreign origin and the sentence of a failed load. Tests
  read the source files and fail when a control, a column or a cell has no entry; three deliberate faults were each caught.
  Its sentences say what the page prints (the line of months with no quantity is under the chart on a lane of one reporter
  and under each reporter's strip on a lane of two; the dagger is beside a partner's name and the double dagger beside the
  base-year figure; a table of estimates is headed with the year and "same source"; the table of the chart, the sentence on
  the goods of foreign origin and the sentence for a block that cannot load are described).
- **Text for a screen reader.** The chart that two countries declare has one paragraph for each declaration, led by
  "Declared by <country>:", where it had one for the pair. Both monthly charts also have a table of their points for a
  screen reader (a caption that names the reporter and the unit, a row for each month, and a note for a month with none
  recorded or one that is an Atlas estimate), as the yearly chart of the same page has. The table's line of
  24 months and its header are hidden from readers, the Change cell says what it is against, and the "Show all" button is
  outside the table.
- **Keyboard and focus.** The keys, the focus and Escape were checked on both blocks at 1440 by 900 and at 390 by 844 with
  touch; three faults of the table's structure were corrected with tests. After Enter on a country name and after Back
  the focus is on the page body, as for the ranked rows of the other pages (the page-wide rule: the button that opened the
  page unmounts; the methodology says what happens, and it is a known limit).
- **Loading and failure.** A group file that is valid JSON of another shape is treated as no file, and no longer stops the
  detail panel from changing page. When the file of a group that the index lists cannot be loaded (the request aborted or
  answered with an error, a file cut short, a page of HTML), the lane page and the commodity page say "The latest months
  could not be loaded." in a status region and leave their other sections as they are; a group the index does not list
  makes no request and prints nothing, and a commodity page whose groups have no monthly file keeps no empty status region
  once the load has ended.

### Corrections of older defects

- **Pengerang.** The port of Pengerang, Malaysia, carried Penang's code (MYPEN) in the freight engine since the lanes
  were built. It carries MYPGG, the code of IMF PortWatch's ports table, in the engine, the lane, pair, port and zone
  files and the infrastructure port asset, and MYPEN is Penang again. Only the code changes in the data: 27 pairs of crude
  oil into Malaysia. A test now refuses a hand-defined port under a code of the routing network that belongs to another
  place (50 km). The World Port Index matching moves with it: 35 doubtful matches and 17 ports without an entry (36 and 16
  before), 52 ports without a block as before. One standing exception is named in the test: the Liza FPSOs stand under
  the code of Georgetown, 183 km away, a stand-in.
- **São Tomé and Príncipe.** The name carries the accent of Príncipe in the builder's table, the country index and the
  map's glyph file (rebuilt from a system copy of the font, because the font file the byte comparison uses is not in the
  repository), and a test keeps every corrected name equal to its entry of the index.
- **The About window's sentence on annual statistics.** It said that trade statistics are annual and published a year or
  more after the fact; it now says that this holds for the yearly flows and that the blocks of the latest months are
  monthly statistics of single reporters.
- **Texts of the documents.** A docstring called the Bureau's files "in the public domain": it now says that no licence
  for them is stated on the pages read. The documents and tests of the monthly layer no longer name the working folders of
  the build or hold a path outside the repository (pages saved outside it are found through one variable, and the tests
  skip when it is unset). The key of UN Comtrade is described in one sentence: a free account is needed for a reading by
  hand, and the key is kept outside the repository.
- **A fixture of real rows.** A test fixture made of four real rows of a UN Comtrade answer was replaced by rows written
  for the test, with the field names of the public interface and made-up values (no string of more than twelve characters
  is in common with the old one).

### Checks

- 3,756 unit tests when the release was published (2,874 at the fourteenth release; 3,757 with the test of the country
  profiles, added after it) and 1,283 web tests (1,134 at the fourteenth release; 1,282 pass and 1 skipped), all passing
  without the raw downloads and with the variables a GitHub machine sets; the unit suite passes with the raw downloads
  too. Of the unit tests, 130 skip on the machine of the work without the raw downloads and 19 with them; 134 skip there
  in a fresh clone that holds the last commit alone, with the locked requirements alone: the four more are three tests
  that read the workflow files with a YAML reader, which the requirements do not hold, and one that reads a commit of an
  earlier release. On a machine of GitHub 149 skip (the runs of the checks of 4 December 2026): the 15 more compare what
  the repository quotes of a publisher's page, or a cache, with the copy of the page or of the answer that the machine
  of the work keeps outside the repository, and each skips where the copy is absent. The script of the site stands at
  695 kB of its 700 kB (665 kB at the fourteenth release; the map library apart: 1,054 kB of 1,300), the styles at 183
  kB of 220, the pages at 3,808 of 4,300 kB, the data at 39,102 of 42,400 kB. The block code is in two lazy chunks that
  load when a lane or a commodity page opens; the smaller of the two, the shared logic, also loads with the About
  window, which quotes one of its sentences.
- The validators of the data (data, freight and infrastructure), the data guard (the data of this release compared with
  the public data of 3 December 2026: 64 files differ, 54 of them new, the status files apart, which the guard does not
  compare) and the validator of the static pages pass as they are and with the variables a GitHub machine sets: 964 data
  files; 652 static pages, 653 addresses of the sitemap and 10,159 relative links.
- The monthly step was tried on copies of the tree in seven states a scheduled run can leave: unchanged caches; a month
  more, with and without the volume rows of the Bureau; a revision of a month; a revision of the base year; the imports
  of the Bureau a month behind its exports, and the reverse; and, during the work, in a month less, which is not a state
  a job can leave (the guard refuses it, by design). The unit tests were run in each state and left no red test; several
  tests that had assumed the tracked state were corrected after the checks and the first simulations. The seven states
  were tried again on the final code: in each, the build of the monthly files, the validators and the guard ended
  without an error, and the tests that read the step, the readers, the monthly files and the documents (1,003 unit tests
  and 255 web tests) left no red test.
- The two blocks were tried in a browser at 1440 by 900 and 390 by 844 during the work: the work on the page recomputed
  22 cells of eight lanes and 444 rows of 36 views of three commodity pages from the group files with code of its own,
  no mismatch; the join recomputed 340 checks of 11 lanes and 5,206 of three commodity pages with every chip, the first
  rows and "Show all", all agreeing, with no error in the console and no sideways scroll at 390; the checker of the
  corrected pages read the production build at 1440, 390 and 360 px, with the sentence on the exports of foreign goods
  once on each of the 20 lane pages that should carry it and on none of 60 lane pages that should not. On the final
  state a script of 14 checks read the status region of the commodity page while the index of the monthly files is held,
  when a group file fails and when a request is aborted, none failing. No screen reader, Firefox or Safari was used.
- On the assembled state, built once and served as GitHub Pages serves it, the scripts that check a release pass on the
  frozen copy: the four check scripts (22, 50, 25 and 29 checks, at the root address and under the path of the public
  site); the script of what only the public site can show of the earlier releases, for 50 of its 52 checks (the two
  others read the page that GitHub Pages answers for an address that matches nothing, which a local copy does not
  serve); the script that checks the public site for this release, which reads the index and 12 monthly files as served
  and recomputes with arithmetic of its own the block of 15 lane pages and the table of three commodity pages (153
  checks, none failing), after it was corrected and completed (see the account above); the five browser suites; and the
  browser check of sources and years (193 pages at two widths, every excused line matched). The hand run of the Guide
  was run on the final state (60 entries, 181 lines; the Escape cases 39 of 39) and marked one line as false; the fault
  was in its script, not in the application: the script expected the column header "Last 12 months" in the table of the
  commodity page, where the table adds, for a screen reader, the month in which the twelve months end ("Last 12 months
  to Sep 2026"). The script now expects the header with its month; the group of the pages was run again with it (7
  lines, none marked as false), and a copy of the script that expects another year marked the line, as it should. This
  change of the script was read by no reviewer.
- 345 pages were read, one in four of each kind, none with an error or a missing value, and compared with the reading of
  the fourteenth release: 334 read the same and 11 differ (the 11 commodity pages of the sample that have a customs
  group in the monthly files, each by one line, the title of the closed fold "Latest months, as declared"; the two other
  commodity pages of the sample, cobalt and silver, have no such group and read the same). A lane page is not among the
  kinds that this reading opens: the script that checks the public site for this release reads the lane pages.
- Three independent reviewers read the assembled state and found 33 points, ten of them important, none a figure that
  differs from its file; the eight steps above were each read by an independent checker, who found three of the eight not
  acceptable as they stood, for five important points in all, all repaired; the whole suites then found two red tests, and
  a script of the checks was corrected (the account above).
- Five more independent readers read the corrected state on a frozen copy and listed 34 points, seven of them important,
  none a figure that differs from its file or its cache. Five packages of corrections were each read by an independent
  checker: three were "ok, with minor points" and two were not acceptable as they stood (the bloc's table of origins, for
  two faults that no test caught, and the monthly step, for three important points in its tests) and were repaired. The
  checks of every commit were given 45 minutes for the Python unit suite and 60 for their job, from 15 and 25 (the account
  above). The whole suites of the final commit are counted in the first line of these checks.
- Four more independent readers read the corrected state on a frozen copy and listed 27 points, four of them important, none a
  figure printed on a page that differs from its source. Two packages of corrections were each read by an independent checker
  and were "ok, with minor points". The whole unit suite on the merged candidate found one red test (the count of the label of
  an estimate, which counted comments), corrected before the two packages were merged, and then ran with no failure (3,704
  tests); the scheduled job's package ran the whole unit suite (3,735 tests) and the whole web suite (1,282 tests) on a state
  with the status entries of a refused build, with the same single failure (the account above).
- The checks of GitHub were then rehearsed on a fresh clone with the locked requirements alone, and the Python unit
  suite was red there: two test files written with the corrections of the monthly step read the workflow files with a
  YAML reader, which the machine of the work has and the locked requirements do not hold, so that the two files, and a
  third that imports one of them, did not load (95 tests were not run; the 3,656 others left no red test, and every
  other step was green). No suite run on the machine of the work could see it. The two files now read the schedule, the
  limit of the job and its steps as text, as the older tests of the jobs do, and one test in each compares that reading
  with a YAML reader where a machine has one; eleven faults put into the two workflow files each turned the tests red on
  a Python that has the locked requirements alone. A rule was added to the tests: no Python file of the pipeline imports
  a module that neither Python, nor the pipeline, nor the locked requirements provide, unless the import stands in a
  `try` that handles its absence; four faults each turned it red on both Pythons. Two independent checkers read the
  correction and both found it "ok, with minor points". The first tried 13 more changes of the workflow files and found
  none that changes what the job does and passes (a shape that the reading as text does not understand stops the tests
  with a clear error), and asked that three comments of the tests be made exact, which was done. The second ran the
  whole unit suite and the whole web suite in a clone that holds the last commit alone, with another time zone, another
  locale, no home folder and no settings of git, and found one test of an earlier release that compared a day of UTC
  with the date of the machine: it passes on GitHub, whose machines keep UTC, and fails for some hours of the day on a
  machine set west of UTC; it now compares the two days in UTC. The whole suites and the rehearsal on a fresh clone were
  run again on the corrected state, and are the ones counted in the first line of these checks.
- The unpublished history was rewritten before the publication so that no commit holds the test fixture that was made of
  four real rows of an answer of UN Comtrade; the tree of the published commit is the tree that was checked.
- **Published on 4 December 2026 at 09:27 UTC** (commit `06baa11`; GitHub's checks and deployment green in 27 minutes).
  The published commit differs from the state on which the browser checks above ran by this record, by the script of the
  Guide's hand run, by the four test files that the rehearsal on a fresh clone and its checkers had corrected, and by
  the two status files of the weekly price update of 4 December 2026, which GitHub's scheduled job had published at
  07:00 UTC and which was merged before the push: built in the same way, the published commit gives the same 1,694 files
  but for the time of the build, which one script holds, for the names of the script files that follow from it, and for
  those two status files. The checks of GitHub were rehearsed on a fresh clone that holds the last commit alone, and
  were then run on GitHub itself before the push, on a working branch that holds the same tree: green in 33 minutes of
  the job's 60 (the Python unit suite in 27 minutes of its 45, the web tests in 5); in the run of the publication the
  same checks took 26 minutes (the unit suite 21, the web tests 4). On the public site the four scripts pass (126
  checks), and what only the public site can show was read with the script of the fourteenth release (52 checks) and
  with the script of this release (153 checks). The first of the two failed one check on its first runs: it took a
  passing state of the price explorer's loading for the settled one (the Units button is offered before the unit table
  is read and, when the table is read before the series, disabled until the series is charted), on this release as on
  the fourteenth, whose two components are unchanged; it now waits for the series, and passes. The list of released
  route and lane ids was renewed from that commit (the same 168 generated routes and 3,792 main lanes of 71 groups).
- **After the publication, the monthly job.** The job has two steps that read sources: the yearly sources with their
  rebuilds, then the monthly customs statistics. The first was rehearsed on the machine of the work, in a clone that
  holds the published commit alone (`06baa11`), with none of the raw downloads and with the locked requirements alone,
  as a machine of GitHub starts it: three yearly sources were downloaded and read, a fourth had no newer version and the
  fifth was not due, and the prices, the commodity pages and the coverage came out with the same bytes (the step took
  455 seconds on that machine). Three country profiles did not (the United States, Israel, Bermuda). No profile file had
  changed since 25 November 2026, while the companies file took the figures of the eleventh release after it: the hand
  procedure for a company entry did not say to rebuild the profiles, and the monthly job, which rebuilds them when a
  yearly source has changed, had last run on 22 November. A profile lists the companies whose headquarters are in the
  country: of those lines, twelve lacked only the year their facts refer to, three gave a line read on Wikipedia where
  the companies file gives that of the company's filing with the SEC, and Bermuda lacked its one company. A visitor
  could see it only until the companies files arrive: the page of a country reads them and shows the profile's copy in
  the meantime. The whole checks of GitHub were then run on that clone, as the step leaves it (green), and every other
  builder that asks nothing of the network was run on the commit of the record (`a50b4fd`, which changes no file under
  `data/`) with the raw downloads: no other file changes. The job was then started by hand on GitHub on 4 December 2026
  at 10:48 UTC, on that commit, "accept large moves" off: the first run of its customs step on a machine of GitHub. Its
  data job took 10 minutes 28 seconds (4 minutes 15 seconds for the yearly sources and their rebuilds, 5 minutes 31
  seconds for the monthly customs statistics) and committed `db3d312`. It found no stored downloads to restore, none
  being listed, and stored its own at its end (20 files, 70 MB, kept 90 days): a run that restores them has not been
  seen. The yearly sources answered as in the rehearsal, CEPII too, which had refused a machine of GitHub on 22
  November, and the three profiles came out as in the rehearsal, byte for byte. Eurostat answered for its 60 codes
  (248,784 rows, latest month September 2026): no figure changed, and the 41 monthly files that have a reporter read at
  Eurostat carry the new date of reading. None of the Bureau's 44 files was newer than the reading the tree holds: 46
  requests, no download. The validator and the guard passed. A data job installs none of the site's packages, so its
  validator cannot read the country outlines and skips one check, that a point of the infrastructure layer lies inside
  its country, with a warning; the checks that every publication passes install them and run it. The two sources and
  three builds (the monthly customs files, the prices, the coverage) stand in the status file for the first time, and
  the digest of changes lists the two sources under "Sources that published new data", as it does for any source it
  meets for the first time, though neither had a new month: a wording of its own for a first sighting is for the next
  release. One file changed that the rehearsal had left alone. On the page of the platinum-group metals, three flows
  stand at 13.0 t (for each, the customs gross weight, which caps the estimate) and two of them close the list of the
  twenty main flows; the builder's sort does not fix the order of equal values, and it kept Italy to Germany on the
  machine of the work, as the page had it since 23 November, and the United States to Germany on the machine of GitHub.
  Each list is true to the data, but a ranking must not depend on the machine: the next release gives equal values a
  fixed order there, and reads the other sorts of the builders for the same fault (thirty calls in nine scripts sort
  with no rule for equal values; several of them sort on keys that cannot be equal). The checks and the deployment that
  the job calls passed (the checks in 26 minutes, the unit suite in 21): the site was republished at 11:25 UTC, and no
  issue was opened. A test now compares the companies of every profile with the companies file, by the builder's rule
  written again: on the published commit it fails and names the three profiles (3,757 unit tests with it). The procedure
  for a company entry has the step, which needs none of the raw downloads.

## Fourteenth release (3 December 2026): what changed

Nine points of the audit, in two groups. The first is the price explorer: A-057 (no conversion of units or currencies:
cents per pound, per bushel, per barrel, euros and other currencies) and A-058 (no log scale, seasonal view,
volatility or moving average, an axis with no unit, and a rounding that cut the third decimal of a price in dollars
per gallon). The second is the price series the atlas lacked and what a price is called: M-063 (eight commodities with
no price, and the IMF's monthly series), M-065 (metallurgical coal and steel, for which only labelled substitutes can
exist), M-072 (references for gas, LNG and coal), M-073 (refined products, LPG and bunker fuel), M-074 (references for
crude oil), A-048 (the places where prices are quoted) and A-059 (a longer annual history). A design was written for
each group and read by a critic before anything was built; the critics named six and four points that had to change,
and eleven more in each design that should. A scouting of sources on 1 December 2026 had read or saved the pages and
files that the new series come from. The explorer's tools were then built in eleven steps, one after the other, and
the series and the words for them in eight, on top of the assistive-technology work of the thirteenth release, while
that release was being finished. The last step of each group was a closing check in a browser; the last step of the
second group also wrote the unit groups of the new series and the documents.

The result was merged with the thirteenth release as it was published. The merge conflicted in three places (the
imports of the store, the registry of sources and the table generated from it), and when the two were assembled five
web tests and two unit tests failed: among them the Guide's check that every control has an entry, its entry on the
address, which did not name the new keys, and the rule that keeps held-back sources off the static pages, which did
not name the IMF; one test of the registry's writer ran without the facts of the citations, and one unit test waited
for a page note that only a rebuild of the commodity pages writes. One more step of work joined the two parts: it
wrote the Guide's account of the price explorer, fitted Escape, the keyboard focus and the status line to it, and
applied the licence rule of the static pages to the two new sources. The rebuild of the commodity pages, which reads
the raw downloads, was run by hand where those downloads are kept; it changed one note (molybdenum's).

The assembled release was then read by five independent reviewers, each on a part of it: units and currencies; what
the explorer computes and its interface; the ten new series against their sources and the words for what a price is;
the scheduled jobs; the join. None found a value of a published series that differs from its source. Every value of
the ten new series matched its publisher's file, and every factor, converted price, exchange rate and decimal count
that the first reviewer recomputed with code of their own agreed with its source or its data file, and every average,
seasonal index, volatility figure and window statistic that the second recomputed agreed with its stated method; one
figure that the atlas computes had no meaning, the seasonal index that the fold drew for the two deviation series (the
first point of the second bullet below). They found twelve important points, twenty-four minor ones and one older one.

- On units and currencies (four minor points): the Units window called the factor between a million Btu and a megawatt
  hour a "definition" and the bushel weights a "convention", while the methodology listed the common heating-value
  basis and the bushel among the atlas's assumptions; it named a page for the bushel and the two barrels-per-tonne
  ratios and for no definition (pound, tonne, troy ounce, barrel, short ton, megawatt hour); some tests asserted the
  published decimals of live series, which the weekly jobs rewrite; and one test file read a saved file at a path
  outside the repository.
- On what the explorer computes and its interface (two important points, two minor, one older): the Seasonal pattern
  fold was offered for the two deviation series (the Dallas Fed's global real economic activity index and the New York
  Fed's supply chain pressure index, which cross zero) and drew an index from a ratio to a moving average of a series
  that is mostly at or below zero, from the positive stretches only (on the first, 408 of 706 values are at or below
  zero); and the only sentence the fold had for an empty state, "Fewer than 3 years in view", was false whenever a
  calendar month lacked three usable values for another reason (5 years in view for phosphate rock, 5 and 20 years for
  the first deviation series, 28.7 years for the second). The minor points were that at a deep zoom on a log axis the
  labels were not the ticks (ticks 13,500 to 15,500 on copper read "14k 14k 15k 15k 16k"), and that nothing tested the
  base date of "Index to 100" or the sentence that names it. The older point is three sentences of the explorer that
  tell the visitor what to do ("Use "Add series" to chart another commodity.", "Not a date. Try 2008, Q3 2008, Mar
  2008 or 14 Mar 2008" and "Hover the chart, or type a year ... to read the exact value."), the same in the thirteenth
  release.
- On the new series and their words (three important points, six minor): the platinum-group page said that platinum is
  the only platinum-group price in the loaded sources, while the same page now draws the IMF's palladium series; the
  sulphur note, on the page and in the commodity file, called a unit value a price; and the registry, the notice and
  the methodology said that a choice is "listed in PROGRESS.md" when this file did not hold it yet. The minor points
  were that "Quoted at Los Angeles / Long Beach" names a place the EIA's own definition (any port city of southern
  California) does not name; that the IMF's credit line, said to be on every chart's source line, is only in the About
  window; that the heading "What the price measures" is the same for the steel index and the unit values; that the
  existing indices and deviation series carry no kind and read "monthly value", not "not a price in dollars"; that the
  London Metal Exchange's and Nuexco's rights over the values the IMF republishes are open; and that the status line
  under an open IMF series gives the dates of the Pink Sheet and the EIA only.
- On the scheduled jobs (four important points, six minor): the cache of the ECB's rates was written inside the step
  that fetches them and the data file only after the freight sources, so a step stopped between the two, by its
  25-minute limit or a killed runner, left the cache ahead of the data file, and the next run answered "up to date"
  and never built the file; a web test asserted that the converted copper series ends in the ECB's last month, which
  holds only while the ECB is not ahead of the Pink Sheet; and two unit test files asserted the state of the committed
  index (copper with exactly 802 values and the estimated months of the Japanese LNG price in one, a check of the
  digest that needs a deviation series in the newest month in the other), which break at the first new month of the
  Pink Sheet. The minor points were that the time limit of the ECB download could not work on a file of 0.6 MB (the
  clock is read once per megabyte), that the error text of the EIA step is cut at 200 characters and names two and a
  half of twelve refused files, that the methodology's paragraph on freshness said that every series whose last
  observation did not advance is recorded, which is false for the IMF's four, that the documents said "three failed
  weekly runs" for a job that runs twice a week, that the file's Last-Modified header was lost at the first update,
  and that a docstring carried an internal name of the work and tests held paths of the folders it was done in.
- On the join (three important points, six minor): the Units window took the keyboard focus when its tables arrived,
  also from a visitor who was typing in the Search; with the price board opened by a key, the Units window stayed open
  over the map, detached from any control; and one Escape closed the price explorer and the page together when both
  came from the address, where the Guide says one layer for each press (the same in the thirteenth release). The minor
  points were a README that still counted eight EIA files and did not list the ECB step, a Units button that looked
  enabled for a series with nothing to convert and greyed under the finger, Enter on a row of the price board closing
  the board and losing the focus, a Guide sentence that read as one flat mean for the 12-month average, two controls
  the Guide did not describe (the list of the series picker and its group "Spreads and ratios", and the readout of the
  seasonal fold), and the date "1 December 2026" of the question on the IMF, which the reviewer could not find in a
  file of the repository. The question has had no answer.

They were corrected in four steps. The first corrected the words of pages and the registry; the second the weekly
prices job; the third the Seasonal pattern fold, the Units window, the keyboard and the sentences; the fourth two
series that say something that is not so.

- The words of pages, the Units window and the tests: the platinum-group page now says that the flows are valued at
  the platinum price, which is the one price the atlas applies to every flow, and that palladium, rhodium and the
  other metals have prices of their own that the valuation does not use; the notes of sulphur, graphite, steel and
  metallurgical coal, on the pages and in the commodity files, say "unit value" or "index" where they said "price", a
  test refuses the word in the notes of every commodity whose series has a kind, and the explorer's block reads "What
  the series measures" when a charted series is a unit value or an index; the two Los Angeles series of the EIA no
  longer print "Quoted at Los Angeles / Long Beach" and the port page lists no price series; the Units window names
  the source of each factor (NIST, the EIA, Wikipedia, the USDA's handbook), prints the kind of the factor once, and
  says that the conversion to megawatt hours does not turn a gross heating value into a net one; the methodology's
  account of assumptions says that the two barrels-per-tonne ratios are the atlas's assumptions, the bushel weights
  conventions and the Btu a definition; the About window's paragraph on metallurgical coal calls the series a unit
  value; the tests that start from committed data pick their examples by property and no longer type a series, a
  decimal count or the last month, and the tests of the ECB's rates read a file of the repository instead of a path
  outside it; the methodology's paragraph on freshness is limited to the Pink Sheet, the EIA and the freight
  indicators and says that the IMF's four series are read by hand and that no job records them.
- The weekly prices job: the ECB's rates are read last, after the Pink Sheet, the EIA files and the freight sources
  have been fetched, rebuilt and recorded, so that a slow, silent or refusing ECB can cost the source `ecb-fx` only;
  the cache of the rates and their data file are written one right after the other, put back together if the second
  write fails or the step is cut there, and at every run the data file is made to match the cache again, whatever the
  ECB answered; the download is read in blocks of 16 KiB and stopped two minutes after it began, for each of two
  attempts, and the file's Last-Modified header is recorded in the cache; when EIA files are refused the error says
  how many and which ("4 of 12 files refused: ..."), and the status file keeps 300 characters of an error instead of
  200 for every source; the documents say that the prices job runs twice a week, so that a source of that job opens
  its issue at the third failed run, about seven days after the first.
- The Seasonal pattern fold, the Units window, the keyboard and the sentences: the fold draws nothing for a deviation
  series ("Not for a deviation from a trend or an average, which crosses zero"), for a window that holds a month at or
  below zero or lies within six months of one ("A monthly value in view or within six months of it is at or below
  zero"), or for a calendar month with fewer than three usable values ("A calendar month has fewer than 3 usable
  values in view"), and prints "Fewer than 3 years in view" only for a window shorter than three years; the Units
  window takes the focus only where nothing else holds it, closes when the price board opens or the explorer closes,
  and the tables of units and rates are asked for when the explorer opens, so that the Units button is grey from the
  start for a series with nothing to convert; Enter on a row of the price board gives the focus to the explorer; one
  Escape closes one layer when a page and the explorer are both in the address; the axis labels of the log and the
  linear scale are written with as many decimals as each label needs to be its own tick; the choice of the base of
  "Index to 100" and its sentence are one tested function; seventeen sentences of the explorer that told the visitor
  what to do (the three above and fourteen like them) are statements; the Guide describes the series picker, the group
  "Spreads and ratios", the readout of the fold and the 12-month average as it is drawn; the README names the twelve
  EIA files and the ECB's rates. The title of the port links of the route pages, which had the same fault, was
  corrected afterwards.
- Two series that say something that is not so, and the gaps of monthly charts: in a price column of the World Bank's
  workbook a zero is now a month without a quotation. Thai 25% rice, for which the workbook gives an error value for
  February 2008 and zero for March to June (then 700 in July), is stored with no value for those months and says so in
  its basis; the chart had shown a price of zero from March to June 2008 since the series was added, on 23 November
  2026. The basis now names every month the sheet leaves empty (August 1988, June 1989, June 1990 and February to June
  2008: four error values and four zeros), where the three earlier gaps had been unexplained; the Low, the volatility,
  the 12-month average and the log scale no longer meet a zero (the Low tile of 2007 to 2009 reads 286.6, January
  2007, where it read 0.0, March 2008); the index statistics of the series do not change. The rule is narrow: the
  World Bank's price columns only. A monthly series is now drawn with a gap over a month without a value, as a daily
  one is over more than seven days: the chart joined the two sides with a straight line, which for rice was a diagonal
  from January to July 2008 over five months with nothing; the Vietnamese 5% rice (11 months without a value) and
  sunflower oil (5) are drawn with gaps too. The data guard of the weekly job no longer counts a zero of a price
  series, other than a deviation series, that becomes a missing value as a lost value, so that the first weekly run on
  this code corrects the file even if the public one still holds the zeros. The metallurgical coal series is named
  "Metallurgical coal, US export unit value"; its basis quotes the EIA's own title, "Export price : metallurgical :
  total world : all terminals : annual", in quotation marks. The builder's mode that adds named series now reads the
  World Bank's monthly workbook too, and refuses a daily or monthly series whose input ends before the index's entry,
  so that a lagging workbook cannot overwrite published months.

The corrections were read by two more independent reviewers: one took the words, the data, the units and the weekly
job, the other the interface, the keyboard and the Guide. Each ran the first readers' scripts again, finding by
finding. Thirty-two of the thirty-seven points were closed at their cause. Four were left as they were, which the two
reviewers accepted: the existing indices and deviation series carry no word for their kind, the status line under an
open IMF series gives the dates of the Pink Sheet and of the EIA only (both under "Known limits"), the rights of the
London Metal Exchange and of Nuexco over the values that the IMF republishes are a question for the owner (question
48), and the date of the question put to the owner about the IMF is right. The thirty-seventh, the sentences that tell the
visitor what to do, was closed in part: the title of a row of the price board still said "Open <series> on the chart",
and the test written to hold the rule could not see it, because it read the files by regular expression and lost its
place after a template string. The title now says "Opens <series> on the chart"; the test reads the four files with
the TypeScript parser, checks the sentences of the texts that it keeps and what follows a middle dot, and has a test
of its own (two later readings found texts that it did not keep or did not split; what it reads now is under
"Sentences that told the visitor what to do" below). Three smaller points that the two reviewers found were corrected
with it. No test held the half percent that a label of the axis may stand from its tick (a change of the limit to
fifty percent passed every test; a test was added). The new rule of the data guard, which accepts a zero of a price
series that becomes a missing value, would also have let a series lose its last months had they been zeros, which no
series holds today: the rule now covers a zero only before the last value of the series that is not zero, and a test
holds it. Three tests of the published decimals and one of the validator named the series they read, where the weekly
job can change what a series holds: they choose their series by what the files hold. Two points were left, with the
reason written in the test files: a test of the cache of the ECB's rates asserts a file above 100,000 bytes, which the
real file exceeds several times over, and a few tests name folders of the machine the atlas is built on, where pages
were saved when they were read, and skip those comparisons where the folders are absent, as on GitHub's machines (see
"Known limits"). One more text was corrected that neither reviewer had named: the registry's text on the EIA's coal
file still said "export price" in the atlas's own words; it says "export unit value" and quotes the EIA's title. The
line under the explorer's chart, which had been reworded with the other sentences, was put back as the thirteenth
release shows it, since the owner's decision of 24 November keeps it. Neither reviewer found a wrong value. The first
read the Thai rice series again against the World Bank's workbook over its 490 months, compared the series files, the
commodity files, the table of units and the index with the state before the corrections, entry by entry, simulated the
weekly job in four states of its sources and in six faults (a cut in the freight sources, a cut in the ECB's download,
a kill between the two writes of the rates, an answer that is not a zip, a month not finished, four EIA files refused)
and ran the data guard on ten cases, six damaged files and four controls. The second recomputed the seasonal indices
of every monthly and daily series over four windows with code of their own, tried Escape in thirteen cases at two sizes
and five keyboard cases outside the explorer against the thirteenth release, and swept the axis labels of every series
(242 labels wrong with a plain formatter, none with the atlas's).

Five more independent reviewers then read the corrected state, each with one task. One read the corrections of the
code and of the tests and tried a monthly series with missing months in a browser; two read this record against the
files, half each; one read the choices made without the owner against the code, the workflows and the owner's
decisions; one read the table of what is done, "What the atlas contains today", the known limits, the questions, the
update jobs, the changelog and the counts. They found 57 points: 17 important, 38 minor and 2 older than this release.
None is a value of a published series that differs from its source. Nearly all are sentences of this record, of the
changelog, of the methodology or of the updating guide that said more than the files show, or something else; they are
corrected where they stood. Six are told here because they changed what the texts say of a third party or ask the
owner, something that the visitor reads, or what a test proves (the reviewers ranked the first three important and the
last three minor). Together the first three cover five of the seventeen important points: one on the IMF, two on the
ECB and two on the sentences.

- The record, the methodology, the updating guide and the registry said that no job asks the IMF for anything and that
  no script makes a request to an IMF host. That is true of the IMF's data service and of the four price series, and
  the texts now say it of them only: IMF PortWatch, a different service of the IMF, is read every week under the
  owner's decision of 25 November 2026.
- The weekly job's reading of the ECB's file, about once a month, is a request to a third party on a schedule that the
  owner had not been asked about. It was described as a detail of the conversion; it is now a choice of entry 19 with
  a question of its own (question 48 (q)). The record also said that the rates are read in a step of their own; they
  are read last, in the same step as the other prices.
- Two sentences of the explorer still told the visitor what to do, the nineteenth and the twentieth of the bullet
  below, and the test that holds the rule had blind spots that were reproduced: its rule was written twice, so that
  the test of the four files could be weakened with nothing failing, and it did not read a text in lower case, a part
  after a dash, or a first word followed by a comma. The rule was made one function: eighteen faults put into a copy
  of the rule of that time, one at a time, each made the test of the scan fail, and six texts of that kind put into a
  copy of a file of the explorer each made the test of the four files fail (the two readings that followed changed the
  rule again; the bullet below says what it reads now).
- The Units window credited the pound's 0.45359237 kg to NIST SP 811, which prints the pound to seven digits; the
  sentence now names the page that prints the eight, Wikipedia's article on the international yard and pound.
- The test of the label tolerance of the axis passed with the half percent changed to 0.4 percent, and with the rule
  that no two ticks share a label removed; it now has a case just inside and one just outside the tolerance on each
  side of a tick, and two ticks that would share a short label. Two contrived faults still pass it and are left: an
  inclusive comparison made strict (no case sits exactly on the limit), and a label compared with the one before it
  only.
- The four tests of the builder's mode that writes the decimals were skipped together when the published index lacked
  one of three kinds of series, so that a scheduled job could have published on a green suite with none of them run.
  Each rule is now tested on a series that the test writes itself, and on the published one of its kind when there is
  one; the class, which holds six tests now (two were added), fails when the index holds no visible series at all.

The twelve other important points were statements of the documents that were false of the files, corrected where they
stood: 6.5 barrels a tonne was said, in two places (two points), to be 12.8% below 7.33 (it is 11.3% below; 7.33 is
12.8% above 6.5); the count of the Quality tab in "What the atlas contains today" was the thirteenth release's (362 of
448; it is 365); the changelog listed seven empty months of Thai 25% rice where the series has eight; the
methodology's paragraph on volatility still said that the file of that series records months as zero; the list of the
series that refuse the log scale left out the ten differences of the group "Spreads and ratios"; the third failed run
of the weekly job was said to come about eight days after the first (it is seven); the closing line under a converted
chart was quoted with the words of the Units window; the size given for the table of units was its size before its
sentences were corrected; thirty-six of the thirty-seven points of the verification were said to be closed at their
cause (thirty-two were, four were left on purpose and one was closed in part); the Guide's entry on the address was
said to name the keys of the address, which it describes in words; and a known limit said that daily and annual series
have no choice of unit, when 22 of the 54 series with one are daily or annual.

What the reviewers named and the release leaves is under "Known limits" ("Smaller behaviours of the explorer that were
left as they are", among them the titles of the rows that open a page elsewhere in the atlas, which still begin with
the verb "Open") and in entry 19 of the choices (the thresholds of the tools).

The corrections of this last reading were then read by three more independent reviewers, each with one task: the code,
the tests and the explorer in a browser; the first part of this record; and the choices made without the owner, the
known limits, the questions, the methodology and the updating guide. They found 27 points: 9 important, 16 minor and 2
older than this release. None is a value of a published series that differs from its source. They are corrected where
they stood, or left with the reason; five are told here.

- The sentence that had replaced the nineteenth instruction was false: it said that the row under the chart names the
  band or the change of basis under the pointer. A label at the top of the chart does (read in a browser at two sizes,
  for an amber band, a grey band and the line of a change of basis; the readout names the two kinds of bands and no
  change of basis). The sentence was changed to end "a label at the top of the chart names the one under the pointer";
  since the check told below it ends "... names the one at the point being read".
- The test of the explorer's sentences did not read the end of a sentence that a value or a tag cuts off from its
  start: a message of the thirteenth release, "3 series max. Remove one of the series shown to add another.", put back
  after the number, passed. The test now reads such a text, and a sentence that begins in lower case after a full
  stop; fourteen verbs joined its lists; and a line under the chart that it lets pass is counted in the file whatever
  the quotes or the tags around it. Eighteen faults, a trial other than the one of the reading before, were put into
  the four files of the explorer, one at a time: the test as it stood let fifteen pass and now refuses the eighteen,
  and three true statements of the same shapes pass. This record said that the test reads every text and every
  sentence; it now says what the test reads.
- A sentence of the Units window printed a figure that no page prints: "1 short ton = 2,000 lb (NIST SP 811) =
  0.90718474 t", where the tonnes are the atlas's product of two factors. A sentence of the short ton and of the
  bushels now prints the factors that the pages give, each followed by its page, and no product of two (the megawatt
  hour's still printed a quotient: the check told below): "1 short ton = 2,000 lb (NIST SP 811); 1 lb = 0.45359237 kg
  (Wikipedia)", and the same for the three bushels, whose kilograms are no longer printed. No test held the credit of
  the pound to Wikipedia (returned to NIST in the script and in the file together, it passed every check); a test now
  holds it, and the sentences of Wikipedia's article, read again on 3 December 2026, are kept with the other
  quotations that the tests compare.
- Entry 19 said that a "no" to the opening of cobalt and molybdenum on the IMF's series is two entries of the table of
  opening series. It is not: a commodity that has a monthly series never opens on an annual one, whatever the table
  says. The entry now says what a "no" takes.
- Two known limits described a behaviour that is not the explorer's. A date looked up before the first month of a
  currency moves the window to the start of the converted series at every width, not on a narrow screen only. The 26
  stretches without a quote of Los Angeles CARB diesel are those of the thirty years of its file; the twenty years
  that the chart opens on hold one of them, and held the end of a second while the series ended on 24 November 2026:
  the line under the chart counts the whole series whatever the window.

The other points were, as before, sentences that said more than the files show, or something else, corrected where
they stood. The methodology still gave the uranium gap as 17 to 22 percent, which is the bound of the test, where the
four years measured stand between 18 and 21. This record said "package", "working tree" and "frozen copy" of the work
of this release, counted six tests of the decimals mode where the class held four when the reviewers read it, said
that seven points of the reading before mattered beyond their wording where the reviewers had ranked seventeen
important, named three lines as what the test of the sentences lets pass where it also lets pass nine names of
controls, and guessed at the reason of the BLS's refusal. A known limit said that the Units button stays greyed after
a table could not be loaded, which is true only of a chart with no series that has a currency alternative; the example
of gold on the axis gave figures that the chart does not show; and the list of the titles that still begin with "Open"
left out two. Question 48 (a) spoke of a package, and the header of the weekly workflow said that every run but one a
month makes no request to the ECB, where a run that finds no complete new month, or whose download fails, is followed
by a request at the next run. The cost given for the seasonal chart was 3.6 kB for 3.7; the sentence on the seeded
rates did not say why a file whose last rate is dated 30 November holds no complete November; the methodology's list
of the series that refuse the log scale had not been corrected with the record's; and an older question printed the
address of an agency's mailbox, which is removed. Two things are left as they are: the rule of the test knows the
verbs of its lists and no others ("Change", the label of a tile, is not one of them), and the sections of the earlier
releases keep the word "package", which the head of this record defines.

These corrections were read in their turn by two more independent reviewers, each with one task: the code, the tests
and the explorer in a browser; and this record with the other documents. They found 19 points: 2 important, 14 minor
and 3 older than this release (two were found by both). None is a value of a published series that differs from its
source. They are corrected where they stood; four are told here.

- A sentence of the Units window still printed a figure that no page prints, under the name of a page: "1 MWh = 3.4121
  million Btu (NIST SP 811)", where the 3.4121 is the atlas's quotient of two rows of NIST's table. The sentence now
  prints the two rows, "1 kWh = 3,600,000 J (NIST SP 811); 1 Btu (international table) = 1,055.056 J (NIST SP 811)",
  before its words on the heating value. Nothing held the source named in the other sentences either: a test now holds
  the exact text of each of the fourteen sentences of a definition or of a convention, written from the constants (the
  table holds sixteen; the two others are of an assumption). Eight faults were put into a copy of the script, one at a
  time (a second source after a factor, a factor credited to another page, the quotient or the tonnes printed again):
  each is refused, two of them by the new test alone. NIST's row for the short ton, "ton, short (2000 lb)", and the
  sentences of Wikipedia's articles on the short ton and on the troy ounce, read again on 3 December 2026, joined the
  quotations that the tests compare (the address of the troy ounce opens the article "Troy weight").
- No test read the texts that the explorer prints from the data files and that no code of the site holds. A test now
  reads the names and the units of the series, the names of the places and the sentences of the table of units against
  the rule of the explorer's sentences; the bullet below says what it leaves and why. A run of the rule by hand over
  every such text of the two files (896 texts: 371 that the test reads, none refused, and 525 that it leaves, four
  refused) found no instruction of the atlas: the four are the World Bank's "export price delivered at the US Gulf
  port" in the description of one wheat series and in a change of basis of another, a note that the EIA prints in its
  own words, and the words "read 2026-12-02" after a description.
- The sentence of the block that says what a series measures ended "a label at the top of the chart names the one
  under the pointer". That is true of a mouse and of a finger held on the chart; after a tap on a touch screen the
  label and the readout are gone within a tenth of a second. It now ends "names the one at the point being read", and
  the behaviour is under "Known limits".
- The test of the explorer's sentences did not read a verb that sits in a tag of its own ("3 series at most;
  <b>remove</b> one"), nor what follows a closing bracket, an ellipsis, a slash or one of the words "and", "then",
  "so", "but", "or" and "now". It now does. Of forty-two faults that a reviewer had put into the four files, one at a
  time, it refuses thirty-six; the six that pass are of the kinds that the bullet below names as not seen (two verbs
  on no list, an instruction after plain words, one after an opening bracket, one after a hyphen with no space, and
  "one can click"). The other way round, a part that begins with a noun spelled like a verb of the lists ("Share of
  the total") is refused though it tells the visitor nothing to do: no text of the explorer has one, and the bullet
  below says what is done the day one does.

The other points were sentences, corrected where they stood. The registry said that the ECB's file is read once a
month and left out the run that comes before the first rate of a new month, whose download fails or whose file the
script refuses, after which the next run asks again (the header of the workflow and the updating guide said it). The
account of the reading by five reviewers did not add up to its seventeen important points, and it called two different
trials "eighteen faults" without telling them apart. This record said "a copy" of the assembled state that the checks
read, which is the state itself, and gave the count of the tests of the decimals mode as of "the state read" where two
states had been read. Entry 19 called the removal of the IMF's two series "the no of the sub-point above", which takes
out four. The notice did not name Wikipedia's articles on the short ton and on the troy ounce, though entry 19 said
that it names every page: it names them now, the methodology gives the article of the troy ounce its title, and a test
holds that both documents name the page of every definition and convention of the table. A comment of the constants
named a package. The known limit on Los Angeles CARB diesel counted one stretch in the twenty years that the chart
opens on, where the end of a second, of November 2006, was inside that window while the series ended on 24 November
2026.

These corrections were read a last time by two independent reviewers, one for the code, the tests and the browser and
one for the documents. They found eight points, one of them important (both found it) and seven minor: none is a value
of a published series that differs from its source, and none is a text or a figure of the site. The important one was
a count of the account above, which said that the new test holds fifteen sentences of a definition or of a convention:
the table of units has fourteen (eleven of a definition, three of a convention) and two of an assumption. The count is
corrected. The two sentences of an assumption were held word for word by no test (a source renamed in one of them, or
its reservation dropped, passed every check): a test of their own now holds them. The test of the explorer's sentences
read a verb in a tag of its own only where the tag was one of nine inline tags, so that a verb alone in a block, in
another tag or between two components passed. The words of an element are now read as one text whatever the element
holds, a child that is not one of the nine tags being a break. Of twenty-eight texts that the reviewer had tried on
the four files, the test refused sixteen and now refuses twenty-one; the seven that pass are an instruction after a
plain word (five) and a verb written as a value of its own or with a character entity (two), which the bullet below
names. The forty-two faults of the reading before give the same thirty-six and six, and the eighteen faults and three
true statements of the reading before that are all judged as they should be. The five other points were sentences,
corrected where they stood: the words "the state read" in two sentences on Los Angeles CARB diesel, now dated; the
false alarm of a noun spelled like a verb, which the account above did not tell; the two wheat texts, of which one is
a description and one a change of basis; the inline tags, which this record called "tags of emphasis or links"; and
the methodology's sentence on what every sentence of the Units window prints, which left out the 100 US cents of the
dollar, credited to no page, and the two assumptions. The README and the methodology also said of the ECB's file "read
once a month" without the runs that ask again; they say it now. The corrections of this last check, and the sentences
of this record that were adapted to the data the release is published with, were read by no reviewer: the tests, the
fault trials told here and the checks below hold them.

### The price explorer: axes, decimals and the log scale

- **A log scale.** A switch "Log scale", the fourth of the switch row after "Index to 100", "Events" and "Real
  prices", draws the value axes in base 10, with ticks at 1, 2 and 5 times a power of ten (finer sets when fewer than
  four fall in the window, and evenly spaced ticks on a step of 1, 2 or 5 when a close zoom leaves fewer than two, so
  that the axis is never blank), padded by a factor of 1.08 each way. The switch is not available while a charted
  value is zero or negative: the rule reads the whole series, a series that is not drawn (the second deviation series
  of an indexed chart) is not counted, and the title of the disabled switch says why. Bars and stacked areas stay
  linear. The switch keeps the window in view when it is pressed. It works with "Index to 100", and the address
  carries it as `pf=l`. The series that it refuses today are the daily WTI spot series, which holds one negative price
  (20 April 2020), the two deviation series, which cross zero, and the ten differences of the picker's group "Spreads
  and ratios", which the atlas computes from two published series and which are each at or below zero in some period
  (the four ratios of that group take the log scale). It is offered again for Thai 25% rice, which held four months at
  zero (see "Corrections of older defects").
- **The unit on each axis.** Each vertical axis carries the unit of the series drawn against it, written along it
  (rotated, in the chart's 11 px monospace type, muted, in a strip 14 px wide); an indexed chart says "index (start =
  100)", and a deviation series kept on the right axis keeps its unit. It is drawn on the canvas, so assistive
  technology does not read it; the chart's name and the chips and tiles say the unit as before. The line of "Index to
  100" gives the base date or dates: one date when every rebased series starts on the same observation, else one date
  for each series, each at its own first observation on or after the start of the window.
- **Axis labels.** At a deep zoom each tick is labelled with as many decimals as it needs for every label to differ
  and to lie within 0.5% of its tick ("13.5k, 14k, 14.5k" where the numbers were rounded to "14k, 14k, 15k"); the
  linear axis uses the same writer.
- **Decimals.** A monthly or daily series is printed with the decimals its own file publishes: a new field `dp`,
  written by the builder as the largest number of decimals found in the series' file (counted after rounding to nine
  places; none when there are more than three), is read by the drawer, the price board with its 52-week range, the
  event pages' "Prices around this date" and the Freight market now page (aluminium 3,061 and not 3,061.00; propane
  1.019 and not 1.02; sugar 0.43 and not 0.430). An annual series keeps the decimals of each value. 158 of the 164
  entries of the index carry `dp`; the six without it are the two deviation indices, which publish six decimals, and
  the four IMF series, which keep the IMF's digits and are printed by magnitude (palladium 1,104.79, uranium 72.89,
  cobalt 36,288). A negative price is written with a true minus sign. A monthly series whose source drops trailing
  zeros prints the largest count of its file (Brent monthly reads 125.0 where the World Bank shows 125.00); the data
  cannot tell the two apart. The validator checks `dp` where it is present, and the weekly build writes it for every
  entry.

### Units and factors

- **The window.** A button "Units", after "CSV", opens one window with a section "Unit" for each charted series that
  has other units: the published unit first ("USD/t, as published"), then the alternatives (pounds, bushels, grams,
  barrels, tonnes, megawatt hours, US cents per pound). 54 series of the index in 14 groups have an alternative (47
  when the table was first written; the seven series of this release that joined a group brought it to 54): the base
  metals and the IMF's cobalt per pound, grains per bushel, the softs and soybean oil per tonne or in US cents per
  pound, the precious metals, the IMF's palladium and the USGS's annual palladium and rhodium per gram, crude oil per tonne, the eight refined-product prices
  and propane per barrel, propane per tonne, the gas prices per megawatt hour, and the USGS's ammonia and the EIA's
  metallurgical coal unit value from short tons to tonnes, the USGS's cobalt and ferrochromium from pounds to tonnes, and
  its 75% ferrosilicon from US cents per pound to tonnes. Under the unit chosen the window prints the sentence of the
  factor, the name of its source and its kind.
- **The factors, with their sources and their kinds.** Twelve constants of `pipeline/common/constants.py`, each with a
  page and the day it was read; no digit of a factor is typed in the site's code. Definitions: the international
  pound, 0.45359237 kg (Wikipedia's article on the international yard and pound, which the window credits; NIST SP
  811, the second page, prints the pound to seven digits), the tonne, the kilowatt hour and the Btu (NIST SP 811,
  Appendix B.8, read on 1 December 2026), the short ton (Wikipedia, NIST), the troy ounce (Wikipedia) and the barrel
  of 42 US gallons (the EIA's units page, NIST). NIST's page says "public information", never public domain, and its
  cell for the Btu is not in bold; the Btu is taken to the seven digits NIST prints and the EIA's 3,412 Btu per
  kilowatt hour agrees with it to 0.004%. Conventions: the bushel of 60 pounds for wheat and soybeans, 56 for maize
  and sorghum and 48 for barley (USDA Economic Research Service, Agricultural Handbook 697, read on 23 November 2026,
  and Wikipedia's article "Bushel", read on 2 December 2026; Wikipedia names no weight for sorghum, which rests on the
  handbook alone). Assumptions: 7.33 barrels per tonne for Brent, WTI, Dubai and the crude average (the EIA's data for
  United States crude oil, 1980 to 1999) and 11.60 barrels per tonne for Mont Belvieu propane (the EIA's data for
  United States LPG, 1980 to 2019), each labelled "Atlas conversion, assumption" with the data it rests on, and with
  "other crudes differ" for crude oil and "propane is one part of that mix" for propane. A search of 2 December 2026
  (the EIA, Wikipedia's articles "Barrel (unit)" and "Barrel of oil equivalent") found no ratio for a named crude or
  for propane with a source of its own.
- **What a conversion does.** A converted price is the published price times a constant, made in the browser; the
  chip, axis label, tiles, readout, lookup, statistics, source line and the chart's name follow it ("converted by the
  Atlas from USD/t (1 lb = 0.45359237 kg (Wikipedia))"). It is printed with at most four significant digits (two for
  an assumption) and no more decimals than the source's own last decimal allows once scaled, rounded once, at the
  decimals printed. It changes neither the percentage change, nor the index, nor the log scale, nor the volatility.
  The CSV keeps the published values and says so ("values as published, not indexed and not converted"). The choice is
  in the address as `pu=<series>.<unit>`, at most three pairs. The window is not available while "Real prices" is on,
  and its button is grey from the start for a series with no other unit or currency.
- **What has no unit alternative.** The IMF's uranium (its pound is not said to be of the oxide or of the uranium) and
  molybdenum (no page read quotes a roasted concentrate per pound), the steel index, refined products and LNG per
  tonne, iron ore per tonne of iron, manganese, the World Bank's fertilisers and coals (already per tonne), rice, the
  other vegetable oils, rare earths, bauxite, alumina, graphite and sulphur. Cents per bushel, a default unit per
  commodity and a download of converted values are not built.

### Currencies and the ECB's rates

- **The rates.** The European Central Bank's euro foreign exchange reference rates, as a monthly average of the daily
  rates (arithmetic mean, days with no rate left out, five significant digits in the data file) for six currencies:
  the US dollar, the Japanese yen, the Chinese yuan, the Indian rupee, the Australian dollar and the Brazilian real,
  from January 1999 (the yuan from April 2005, the real from January 2008, the rupee from January 2009). The six were
  chosen from the atlas's own commodity tables (counted on 1 December 2026: importers China 38, United States 17,
  India 14, Japan 13, EU 8, Korea 8; exporters Russia 14, United States 14, Australia 13, Brazil 11, Canada 9, China
  7); the Canadian dollar (9), the Korean won (8) and the Indonesian rupiah (7) come next, the pound sterling is among
  the three largest twice as importer and twice as exporter, and the ECB has published no rouble rate since 1 March
  2022, when it suspended the publication. The ECB's rates were taken and not the Federal Reserve's H.10: the page of
  its Data Download Program is to be removed on 1 July 2027, and its weekly release was not published from 22 May 2006
  to January 2009. The registry quotes the ECB's three sentences (read on 1 December 2026): the information may be
  freely used; the ECB must be cited as the source; a modification must be stated; and the rates page's sentence that
  the rates are for information only. The atlas cites the ECB and states its modification on every converted line, and
  offers no file of the rates.
- **The window.** A section "Currency" of the Units window (USD as published, EUR, CNY, JPY, INR, AUD, BRL) applies to
  a monthly series whose unit starts with USD/, after any unit chosen: 54 listed series (50 when the window was first
  checked, before the IMF's four monthly series joined the index). A price in euros is the price divided by the
  month's dollar rate; in another currency it is the price times the quotient of that currency's monthly mean over the
  dollar's monthly mean. That quotient of two monthly means is not the mean of the daily quotients, and differs from
  it by at most 0.21% on the file of 30 November 2026 (the Australian dollar in October 2008); it is an assumption,
  named as such. A month with no rate (before a currency's first month, or after the last month of the file) is not
  converted and nothing is carried forward; a series that ends up with no month is left out of the chart and keeps its
  chip, which reads "no rate" with the reason. Daily and annual series, series in US cents, indices, and series of
  another unit stay in dollars, and the window names each ("Not converted: ..."); a chart can hold dollars and euros
  on two axes. A closing line under the chart names the ECB, says that the rates are monthly averages of the daily
  rates, "modified by the Atlas", and gives the file's span; the Currency section of the window ends with the same
  span and "calculated by the Atlas"; the readout and the lookup give the month's rate or rates. The address carries
  `pc=` (one of the six codes); "Real prices" turns the currency off. The sheet is taller by 30 to 52 px at desktop
  width while the ECB line shows.
- **The rates' file.** `data/price-tools/fx-monthly.json` is built from a cache of the full-precision monthly means
  with the count of days behind each (`pipeline/cache/fx/ecb-monthly.json`); a test holds the file equal to what the
  build gives from the cache. The cache was seeded from the ECB's file of 30 November 2026, downloaded once on 1
  December 2026 when the ECB's pages were read; the weekly job has made no request yet, so the rates end in October
  2026 until it has read the file; the converted series end at the last month that has a rate. The job refuses a file
  in which a month of the cache is gone or has moved by more than 0.5%; that rests on the assumption that the ECB does
  not revise a published rate, which no page read says. The file is read when the price explorer opens, not at the
  first display of the atlas (the two tables are 7.7 kB and 13.4 kB, 2.0 kB and 5.0 kB compressed).

### What the explorer computes

- **A 12-month average.** The fifth switch of the row, "12-month average", draws a dashed line in each series' colour
  on its own axis: for a monthly series the mean of the twelve calendar months ending at each month, for a daily
  series the mean of the quotes of the 365 days ending at each date, where there are at least 200. It is not drawn
  where a month is missing (so there is none for the first eleven months, nor for any month whose twelve include a
  gap) and nothing is interpolated; an annual series has none. It is computed on the series as shown (converted,
  rebased when indexed), has no chip, tile, statistic, source line or CSV column, and gives a second row in the hover
  readout ("<series>, 12-month average · <date> <value> · computed by the Atlas from <source>"). One window was chosen
  for monthly and daily series in place of the audit's 50 and 200 days. The address carries `pf=a`; the flags of `pf`
  are written in the order i, r, l, a.
- **A seasonal pattern.** A closed fold "Seasonal pattern", in the side column after the statistics, draws 12 points
  (J to D) of the index of each calendar month against the year's level, with a dashed line at 100, for the focused
  chip's series as shown over the window in view. The method: a daily series is first reduced to monthly means over
  the months with at least 10 quotes; each month's value is divided by the centred average of the months around it
  (the months six before and six after at half weight and the eleven between at full weight: a 2 x 12-month average),
  read from the whole series even outside the window; a month is left out when one of its 13 values is missing or its year
  is one of the runs of identical values that the index marks as annual, and there is no pattern at all when a monthly
  value in the window, or within six months on either side of it, is at or below zero; the ratios of each
  calendar month are averaged and the twelve results scaled so that their mean is 100; at least three values are
  needed for every calendar month. The method assumes that the seasonal effect is stable over the window, and a
  pattern is not a forecast. The caption gives the series, the years, the first and last, and "computed by the Atlas
  from <source>"; pointer or touch reads one month. The fold's body is read only when the fold opens, its state is not
  stored and not in the address, and it says why it has nothing: an annual series, a deviation series, a month at or
  below zero near the window, a window under three years, or a calendar month with fewer than three usable values.
- **Volatility.** A fifth tile, "Volatility", after "High" in the statistics of a single series, gives the sample
  standard deviation of the log returns between consecutive observations in the visible window, times the square root
  of 12 for a monthly series or of 252 for a daily series (252 is a convention of the atlas), as a percent a year
  ("22% a year", under "monthly returns, Oct 2006 to Oct 2026"). A return is made only between consecutive calendar
  months, or between daily quotes at most seven days apart. There is no figure, and the tile says why, for an annual
  series, a deviation series, a window that holds a price at or below zero, or fewer than 12 returns. A monthly and a
  daily figure of one benchmark are not the same measure, since monthly averages are smoother; a unit conversion does
  not change the returns and a currency conversion does. The audit's 30-day volatility, a rolling line and a second
  percentage axis are not built.
- **Where they apply.** The average, the seasonal pattern, the volatility and the units are also given for the twelve
  daily EIA series, on screen only, and never exported. The CSV of those series is still withheld.

### New price series

Ten series are new, which brings the index to 164 entries (154 before): 116 listed and 48 hidden real-price twins.
They are built by the same builder, which has a mode that adds or refreshes named series from their own inputs and
changes nothing of any other entry but the two fields that the builder derives for every entry from its own tables
(the kind of a series and the place where it is quoted), so that the stale raw downloads of a machine cannot rewrite
what is published.

- **The IMF's monthly uranium, cobalt, palladium and molybdenum.** Publisher: the International Monetary Fund, Primary
  Commodity Price System (PCPS), world, US dollars, monthly, taken from four answers of the IMF's data service that a
  person saved on 1 December 2026 and read by `pipeline/prices/imf_pcps.py` into `pipeline/cache/imf/pcps.json`.
  "Uranium, NUEXCO restricted price", USD/lb; "Cobalt, LME spot price", USD/t; "Palladium, LME spot price", USD/troy
  oz; "Molybdenum, roasted concentrate, LME spot price", USD/t. Each runs from January 1992 to October 2026 (418
  months), molybdenum from May 2010 (198 months). They are market quotes, as the IMF describes them (the IMF's own
  words are quoted in the series' basis): a monthly average of weekly or daily values. The IMF's code for cobalt says
  dollars per pound and its description dollars per ton; the atlas reads US dollars per tonne, and a test holds that
  reading against the USGS's annual price of cobalt (the two agree to within 0.3% to 0.9% over 2021 to 2024).
  Molybdenum's last two months carry the same value in the IMF's answer, which the series' note says for as long as it
  is so. The uranium series is the Nuexco restricted price; against another published industry spot price it runs 18
  to 21% lower in 2022 to 2025 (18.1, 21.3, 18.1 and 19.8%), as the methodology records; a test holds the gap between
  17 and 22%. Credit: "Source: International Monetary Fund, Primary Commodity Price System (PCPS),
  https://data.imf.org/en/datasets/IMF.RES:PCPS", full in the About window, and the dataset's name on a chart's source
  line. Terms as the registry states them (read on 1 December 2026): the IMF allows the use of "Primary Commodity
  Prices" with attribution and a stated transformation, "prohibits bulk download of information by automated
  technology without explicit permission" and requires written permission for "copying or downloading IMF Content in
  any systematic way", does not define either phrase, and says that for material not attributed to the IMF the
  third-party holder's permission must be obtained; its documentation names the London Metal Exchange and Nuexco among
  its sources. No download is offered ("terms to be confirmed"). Uranium has a price on its page for the first time;
  cobalt and molybdenum open on these series, and palladium follows platinum.
- **The USGS's index of steel mill products.** "US steel mill products, producer price index (USGS table)", index
  (1982 = 100), annual, 2021 to 2025 (five values, the last estimated), from the USGS Mineral Commodity Summaries,
  whose table names the Bureau of Labor Statistics and the NAICS codes 331100 and 332100. Steel's page now shows
  "Annual value 2025", 290 index points, "not a price in dollars", change −0.3% on 2024. The CSV is offered, as for
  the USGS's other series. The sources the atlas reads give no price of steel in dollars, and the note under "Price
  history" says so.
- **The EIA's annual export unit value of metallurgical coal.** "Metallurgical coal, US export unit value" (the EIA's
  own title for the series is "Export price : metallurgical : total world : all terminals : annual", quoted in the
  basis), USD per short ton, annual, 2000 to 2025 (26 values, the last estimated because the EIA says the most recent
  periods are preliminary), from the EIA's bulk file COAL.zip, read by `pipeline/trade/extract_metcoal.py` into a
  tracked cache. The page shows "Annual value 2025 · Metallurgical coal, US export unit value", 132.3 USD/short ton,
  "not a market price", −22.0% on 2024. The EIA's one sentence on what the average price is, from the note under Table
  12 of its Quarterly Coal Report (read on 2 December 2026), is quoted in the series' basis: "Average price is based
  on the free alongside ship (f.a.s) value, including value for shipments of specialty coal not used as a fuel source
  (about 0.05 percent of all shipments)." It does not say "divided by a quantity"; that this is a unit value is the
  atlas's reading, and the methodology says so. It covers all destinations and terminals together, with no grade and
  no contract. Credit: "Source: U.S. Energy Information Administration (Oct 2026)"; terms: public domain (US
  Government), as the registry states for the EIA's coal file. The CSV is offered. The EIA's quarterly series and the
  Australian Resources and Energy Quarterly's premium hard coking coal series (monthly, ending in November 2023,
  third-party content) are not shown.
- **Four daily product prices of the EIA.** US Gulf Coast gasoline (from 2 June 1986) and ultra-low sulphur diesel
  (from 14 June 2006), Los Angeles reformulated RBOB gasoline (from 17 March 2003) and CARB diesel (from 17 April
  1996), USD/gal, daily to 1 December 2026 (9,251, 5,133, 5,659 and 6,751 values), from the EIA's spot price files,
  read for the first time on 2 December 2026 and again on 3 December 2026, when the release was built on the public
  data of that morning (four requests each time, all answered, none refused). They carry the credit and the
  reservation of the first eight: "EIA (source: Refinitiv)", no download, "terms to be confirmed". The owner decided
  on 25 November 2026 to keep the first eight series, saying where they come from; the four read since carry the same
  credit and reservation by a choice made without the owner (see "Choices made without the owner").
- **What a series row says.** Every new series has its source, unit, frequency and span on its source line and a basis
  that quotes its publisher's own definition. The page marks a monthly series that its source has not closed "late"
  from the 15th of the second month after its last value: the four IMF series, which end in October 2026, read "IMF ·
  Oct 2026 · monthly average · late" from 15 December 2026, until a person reads a newer answer. Nothing is recorded
  for them in the status file and no issue can open.
- **In the digest and on the board.** The price board gains eight rows (the four IMF series and the four new EIA
  series), and the weekly "What changed" digest names a new series when its move is among the five largest of the
  series that run to the latest day or month. Run read-only on the data of 24 November 2026, the weekly list held the
  Los Angeles gasoline (−8.6%) and the Gulf Coast diesel (−7.8%) among its five, and the monthly list to October held
  the IMF's palladium (−15.6%, first) and cobalt (−13.7%, second), printed with the word "IMF". Run again on the data
  that the release is published with (the EIA's days to 1 December 2026 and the World Bank's month of November), the
  weekly list holds the Los Angeles gasoline (+7.5%, first) and the Gulf Coast gasoline (+5.1%, fourth); the monthly
  list is of November and holds none of the IMF's four, which end in October and are read by hand: they are in it only
  while they run to the latest month of the monthly series. The digest that the weekly job writes after publication
  depends on the data it then reads.

### What a price is called

- **Three cases.** A quote, or an average of quotes, is a price. A unit value, a customs or survey value divided by a
  quantity, is not a quote and is called a value. An index with a base is not a price in dollars. The field `kind` of
  an index entry and of a figure (`unit-value` or `index`, absent for a quote, never null) carries it; the builder
  sets it by a rule (every USGS series whose statistic is an "average unit value", and the ids of a short table for
  the others) and the validator refuses it on a real-price twin, a hidden series and an atlas or freight index. Today
  seven series are unit values (the USGS's bauxite, alumina, three graphites and sulphur, and the EIA's metallurgical
  coal) and one is an index (the USGS's steel). The classification is the atlas's reading of what each source says its
  series is, not a statement about the quality of the source.
- **The words.** The key figure of a unit value reads "Annual value <year> · <name>" with the source line "<source> ·
  <year> · unit value, not a market price" (where the name already says "unit value", as the six USGS series' and the
  metallurgical coal series' do, "not a market price"); an index reads "Annual value" or "Latest value" and "not a
  price in dollars" (or "price index, not a price in dollars" where the name does not say it); the drawer calls a unit
  value "annual unit value". A quote reads as before. Nothing else on the pages changes, and the six USGS series keep
  their names. The existing indices (the World Bank's, the freight indicators, the two deviation series) carry no kind
  and read "monthly value". The explorer's block reads "What the series measures" when a charted series is a unit
  value or an index, "What the price measures" otherwise.
- **The notes under "Price history".** Four pages gain a note that states what the figure is: uranium ("Monthly price
  of uranium (IMF): the Nuexco restricted price."), cobalt, steel and metallurgical coal. The notes of three pages that
  had one are reworded for the series they now hold: the platinum-group metals (palladium monthly from the IMF,
  rhodium annual from the USGS), molybdenum (the IMF's monthly concentrate price and the USGS's annual oxide price)
  and sulphur (an annual unit value, not an annual average price). None says what the visitor should do, and none says
  that no other reference exists. The Sources tab of the About window gains the items "Monthly prices (IMF)." and the
  one on the metallurgical coal series, and the About tab's line on prices says that the weekly job reads the daily and
  monthly series except the IMF's, which are read by hand.

### Where a price is quoted

- **A line under the definition.** Under what a series measures, the explorer says "Quoted at <place>" and links the
  place to its asset page, where the series' own definition names a place and an asset of that name exists. The places
  are those that the hand-written `prices` lists of the assets name; the builder copies them into the field `at` at
  every build, at most two are printed, and a check reads the index and the lists against each other both ways. 11
  series have a place: the daily WTI (Cushing), Mont Belvieu propane, three New York Harbor products (New York / New
  Jersey), Australian thermal coal (Newcastle), South African thermal coal (Richards Bay Coal Terminal) and four
  Rotterdam series (rapeseed oil, soybean meal, sunflower oil, palm kernel oil). The two Los Angeles series do not,
  since the EIA defines Los Angeles as the delivery point in "any port city in southern California". Henry Hub, the
  Bangkok and Hanoi rice series, the Title Transfer Facility, the Gulf Coast series, Brent, Dubai, iron ore, silver,
  gold, potash, palm oil and the IMF, USGS and EIA coal series have none: their definition names no asset the atlas
  holds. The audit's forty places were not added, no asset type for pricing points was built, and the LME's warehouse
  list was not read.
- **What a click does.** The link opens the asset's page and leaves the explorer open; at 390 px the page opens under
  the explorer, so that the change shows after the explorer is closed. The link has the look of the route pages' port
  links, with its own rules, and its title states what it does ("Opens the asset page of <place>").

### The weekly prices job

- **What it reads now.** On Wednesdays at 21:43 UTC, with a retry on Thursdays at 09:43 UTC: the World Bank's Pink
  Sheet, twelve EIA spot files (eight before; the four new ones are read from GitHub's machines for the first time at
  the first run after publication), the Dallas Fed's and the New York Fed's indices and one BLS series (the deep-sea
  freight index, series PCU483111483111; no other BLS series is read), and, last, the ECB's file of reference rates,
  when a new month is due. It asks the ECB only when the cache lacks the month before the current one; otherwise it
  records "up to date" with no request. A file that holds no complete new month yet is "not yet" and a success, and
  the job asks again at its next run until the month's rates are in the file. The job
  writes `data/price-tools` and `pipeline/cache/fx` with the rest, and the About window's Data freshness table shows a
  row "Euro foreign exchange reference rates (ECB)" after the first record.
- **What a fault does.** A fault in the rates (a refusal, a file of another shape, a data file that cannot be built, a
  step cut or timed out) is recorded for `ecb-fx` only and never marks the Pink Sheet or any price source red; the
  rates are read after those are fetched, rebuilt and recorded. The cache and the data file are put back together or
  built again from the cache, so that the two never stay out of step. After three failed runs in a row, which at two
  runs a week is about seven days after the first, the job opens the issue "Data update failing: ecb-fx". The ECB's
  front is a protection service and may refuse GitHub's machines, as CEPII's does; if it does, nothing works around
  it: the update becomes `fx.py --from-zip <file>` by hand, as `docs/UPDATING.md` describes under "Exchange rates". A
  step cut before the ECB block still counts a failure for `ecb-fx`, which only a change to the workflow file could
  avoid.
- **What no job reads.** The IMF's four series (read by hand from a saved answer; no script makes a request to the
  IMF's data service or to any host of imf.org; no line in a workflow file, no status entry and no staleness entry, so
  nothing marks them stale or opens an issue), the BLS's monthly steel index (never built), the USGS's steel index and
  the EIA's metallurgical coal unit value (read by hand from the USGS file and the EIA's bulk file), and the table of
  units (written by `units.py` by hand when a constant or a unit changes). IMF PortWatch is not among them: it is a
  different service of the IMF, its data sit on the host of its map provider, and its own weekly job reads it under
  the owner's decision of 25 November 2026. The full mode of the weekly builder keeps `kind` and `at`.
- **The weekly job on a new month.** The job's own code was run against a simulated server in seven states (the Pink
  Sheet at November with the freight indicators at October, the indicators at November, five more days of the EIA's
  files, two more months, a new week of PortWatch, the yearly job's rows moved, and a second run; the new week of
  PortWatch was made by a script from the weekly files, since the service's daily table is not kept and may not be
  asked for again) and held in every one, with validate-data and the data guard at zero failures; the build and the
  page check were run in two of the seven states (the indicators at November, and two months more), at zero failures
  in both. Three tests of the published release that asserted the month in which the price series ended were corrected
  on the public branch on the evening of the thirteenth release (see its Checks); the three corrected tests pass in
  every one of the seven states.

### The join with the thirteenth release

- **The Guide.** The Guide describes the price explorer: its chips and the date lookup, the statistics and the
  readout, the switches (Index to 100 and its base date, Log scale, Real prices, 12-month average, Events), the Units
  window with units and currencies, the price board, the CSV and the states "CSV n of m" and "No download", what a
  series measures and where it is quoted, and a series marked late. Its entry on units explains the price units in a
  table "Prices per" (a barrel, a bushel, a megawatt hour and the others), and its entry on the address says in words
  what the address holds for the explorer: the series charted, the period in view, the date looked up, the four
  switches, the unit chosen for a series and the currency (the keys `p`, `pr`, `pd`, `pf`, `pu` and `pc`, which the
  entry does not print). A test reads the keys that the address writes and requires the entry to name what each of
  them holds.
- **Escape.** One press closes one layer, in the order: a Controls menu, the series picker, the Units window, the
  price board, the explorer, the page, History. The Units window and the picker leave the key to a Controls menu, to
  the Search or to the About window when the focus is in one of them: before, the Units window took the key in a menu
  or in the Search and closed with the picker in one press. When a page and the explorer are both in the address, one
  Escape closes one of them. Where Escape closes a layer, the focus goes back to the control that opened it.
- **The focus.** A price result chosen with Enter in the Search gives the focus to the explorer (the region named
  "Price explorer"), closed or already open on another series, under the rule of the pages; so does Enter on a row of
  the price board. A click on a row leaves the focus on the page body. The Units window takes the focus only where
  nothing else holds it. A price result no longer leaves the Search's wish for the focus pending for twenty seconds.
- **The status line and the live regions.** The status line says nothing of a choice made in the explorer (a series, a
  unit, a currency, a switch, a range, the board), and a test holds it. The explorer's live regions are the readout
  (polite: the hover or the date typed), the coverage note and the picker's message and the new message of a series
  that cannot be loaded (status), and the error of a date (alert).
- **The chart's name and its failure.** The price chart's accessible name says the series with their unit and currency
  as shown, "indexed" for a rebased series, and, only when they are on, the rebasing to 100, real prices, the log
  scale and the 12-month average, then the period. A series file that cannot be loaded gives "The price series could
  not be loaded." in a status region that is in the page, empty, before any failure, with no file path in it.
- **The static pages.** The IMF's source is held back from the pages by the licence rule (its registry text ends
  "terms to be confirmed", and the pattern of names that the rule holds back covers IMF, International Monetary Fund
  and PCPS); the ECB's is printable (its sentence allows free use with the ECB cited and the modification stated), but
  no static page prints a converted price. The pages of cobalt, molybdenum, uranium and the platinum-group metals
  print no IMF figure and no price.
- **The Sources tab and the About window.** The Sources tab credits the European Central Bank for the exchange rates,
  with the modification stated, and has the items on the IMF's series and the metallurgical coal series; the About
  tab's line on weekly checks is worded as above. Nothing is stored in the browser; the code of the site holds no
  call to a storage, a cookie or a cache.

### Corrections of older defects

- **A price of zero for Thai rice in 2008.** The World Bank's workbook holds an error value for Thai 25% rice in
  February 2008 and zero for March to June 2008, then 700 in July; the series file held a missing value for February
  and four zeros, which the thirteenth release draws as a fall to zero, counts as the low of the window and takes into
  the 12-month average and the volatility, and which disabled the log scale for the series. The rule is now that in a
  price column of the World Bank's workbook a zero is a month without a quotation, stored as a missing value and said
  in the basis of the series ("The World Bank's workbook gives no price for August 1988, June 1989, June 1990 and
  February to June 2008 (four error values and four zeros in its sheet): shown as no value.", written by the builder
  from what the sheet holds, the months being computed and not typed). It is narrow: no other series changes (the two
  deviation indices and the daily WTI price of 20 April 2020 are real values at or below zero), and a test of the real
  series holds that no World Bank price series holds a value at or below zero. The statistics of the series in the
  index do not change (on the data that the release is published with: last value 496.0 in November 2026, low 379,
  high 496 over the last 12 months, in the public file and in the corrected one), and no figure of a commodity page
  quotes the series.
- **A monthly series joined across a month with no value.** The chart drew a straight segment across a missing month;
  for Thai 25% rice that was a diagonal over five months with no value. A monthly series now breaks over a month
  without a value, as a daily one does over more than seven days (the Vietnamese 5% rice and sunflower oil too). The
  CSV of a series with missing months has no row for such a month and no column of notes, for any series, as before.
- **Escape with a page and the explorer in the address.** One Escape closed both together when both came from the
  address, because an explorer open at load registers its listener before the application's, which found the explorer
  already closed; the explorer's handler now closes it and the focus goes back, and the application closes the page
  with the next press. The thirteenth release's Guide and changelog said one layer for each press.
- **Sentences that told the visitor what to do.** Twenty sentences of the explorer are statements. Seventeen were
  corrected after the first reading: twelve that began with a verb addressed to the visitor (the three that the first
  reading named and nine like them, among them "Show statistics for this series", "Look up a date", "Rebase every
  series", "Pick a price series to begin." and "Click to remove from the chart"), four messages on the limit of three
  series ("3 series max: remove one first") and the heading "Shown now · click to remove". The verification found the
  eighteenth, the title of a row of the price board ("Open <series> on the chart", now "Opens ..."), and the last
  reading two more: the nineteenth, inside a sentence of the block that says what a series measures ("... amber bands
  months the source estimates: hover them", which now ends "a label at the top of the chart names the one at the point
  being read"), and the twentieth, the name that the sort button of the price board gives a screen reader, a state
  followed by an instruction ("Ascending: switch to descending" and "Descending: switch to ascending", now "Ascending
  order" and "Descending order"). A test reads the texts that the four files of the explorer print against the rule
  (their strings, their template strings, the text between their tags and, as one text, the words of an element that
  holds a text and a tag, so that a verb in a tag of its own is read with the words around it; in that text the words
  of the inline tags `b`, `i`, `em`, `strong`, `code`, `span`, `a`, `sub` and `sup` stand in their place, a value is
  one word, and any other child, a block, a component, a tag that closes itself or another tag, is a break, as a
  middle dot is): sentence by sentence, a sentence that begins in lower case after a full stop included, and inside a
  sentence part by part after a middle dot, a colon, a semicolon, a dash, a slash, a comma, a closing bracket or an
  ellipsis, and before the words "and", "then", "so", "but", "or" and "now". A text that begins with a capital word or
  with a sign is read whole. A text in lower case of two words or more is read when it begins with a verb of the
  test's lists and also, since it may be the end of a sentence that a value or a tag cuts off from its start ("3
  series max. Remove one ..." after the number), when one of its parts begins with such a verb or when it holds a
  second person or a phrase that the shared rules forbid; another text in lower case (a class name, an id, a unit) is
  not read. The rule is one function, which the test of the four files, the test of the scan itself and the test of
  the data texts all call, so that the rule cannot be weakened for the four files without the test of the scan
  failing; the test of the four files fails when a component of the explorer is not among those it reads. The rule
  knows the verbs of its lists and no others: a sentence that begins with another verb passes, and so does an
  instruction in the middle of a part (after a plain word, after an opening bracket, after a hyphen with no space) or
  one worded as a possibility ("one can remove a series"); a verb that the code holds as a value of its own, or writes
  with a character entity, is not read either. The other way round, a part that begins with a noun spelled like a verb
  of the lists ("Share of the total") is refused though it tells the visitor nothing to do: no text of the explorer
  has one, and the day one does it is reworded, or its exact text joins what the test lets pass. A second test reads
  against the same rule what the explorer prints from two data files and no code of the site holds: the name and the
  unit of every series, the names of the places where a price is quoted, and the units and the sentences of the table
  of units. It leaves the note of a series, the description of what its price is and its changes of basis, which are
  the sources' own words with the builder's around them and change with an update (read by hand, they hold no
  instruction of the atlas: the account above), and it reads no other data file (the titles of the events marked on
  the chart, for one). Three lines under the explorer's own chart are not among the twenty and read as in the
  thirteenth release: the line of the chart in its two forms ("Touch the chart to read values · the range buttons
  zoom", "Drag to zoom · double-click resets · Esc closes") and the end of the line that lists the kinds of events
  drawn on the chart ("click a marker to open the event"). The owner's decision of 24 November keeps the lines under
  the charts of the passage pages and of the price drawer, and the test lets these three pass, each for its exact
  text. It lets pass in the same way nine names of controls, which say what a control does and are not sentences:
  "Go", "Clear", "Add series", "Back to chart", "Sort by", "Close price explorer", "Close the price board", "Remove
  <series>" and "Search price series". The footers that the chart component prints under the other charts were not
  changed either, nor the words "· click to open" that it prints beside the name of the event under the pointer.
- **The title of the port links of the route pages.** It said "Open the asset page of <port>", a sentence that tells
  the visitor what to do; it says "Opens the asset page of <port>", as the link of the place where a price is quoted
  does.
- **What the About window said of the checks.** "Price series are daily or monthly and are checked every week" was not
  true of the annual series nor of the IMF's four, which a person reads; it is corrected as above.
- **The price chart's name and failure message,** left to this release by the thirteenth, are done (see the join).

### What was looked at and not built

The methodology records, with address, day and what each page said, the references that were read to find a free price
and are not shown: Japan's METI spot LNG statistics (its site refused a script; its copy in e-Stat ends in March
2021), JOGMEC's monthly spot LNG (its site policy forbids reuse beyond personal use), ACER's EU LNG assessment (its
legal notice both forbids and allows republication), Indonesia's coal reference price, the EIA's NYMEX futures
(stopped on 5 April 2024), the European Commission's Weekly Oil Bulletin (consumer prices, history file never read),
the USDA's daily bunker fuel prices (credited to Ship & Bunker, whose terms forbid reproduction: no value is stored),
the OPEC basket and Urals (their sites refused or restricted a script), the Indian basket (its history is behind a
sign-in), Alberta's Western Canadian Select (non-commercial copying), and the third-party series of the Resources and
Energy Quarterly. The atlas has looked at these references and has not looked at the world: no sentence says that no
other reference exists. Three long histories of annual unit values (USGS Data Series 140, a dataset of long commodity
price series, the USDA's NASS Quick Stats) could not be read by a script, and the methodology says what a hand
download would give. Not built, by a choice of this release and not of the owner: the audit's 50-day and 200-day
averages and 30-day volatility, a folded section "Other published references", an asset type for pricing hubs, a daily
or annual currency conversion, the Canadian dollar, the Korean won and the pound sterling, the IMF's lithium,
rare-earth carbonate and electrolytic manganese (the descriptions of the first two name no unit of quantity), the
IMF's barley and sorghum codes (not read), and the BLS's monthly index of steel mill products (series WPU1017): the
one request that was allowed, made on 2 December 2026 at 09:37 UTC, was answered "Request could not be serviced, as
the daily threshold for total number of requests allocated to the user with registration key has been reached" (the
request carried no key), and the series is not shown.

### Checks

- 2,874 unit tests (2,488 at the thirteenth release; 123 skip without the raw downloads) and 1,134 web tests (933 at
  the thirteenth release; 1,133 pass and 1 skipped), all passing without the raw downloads and with the variables a
  GitHub machine sets. The script of the site stands at 665 kB of its 700 kB (the map library apart: 1,054 kB), the
  styles at 181 kB, the pages at 3,808 of 4,300 kB with the largest file at 32 of 40 kB, the data at 38,666 of 42,400
  kB. The price explorer's tools cost the scripts about 23 kB at their closing check, against 12.1 kB estimated, and
  the series and the words about 3.1 kB (622 kB at the end of that work); after the merge with the thirteenth release
  the scripts stood at 653 kB, after the join at 662 kB, after the corrections of the sentences and the keyboard at
  664 kB, and at 665 kB at the end.
- The validators of the data (data, freight and infrastructure), the data guard (the data of this release compared
  with the public data of 3 December 2026: 21 files differ, 12 of them new) and the validator of the static pages pass
  as they are and with the variables a GitHub machine sets: 910 data files; 652 static pages, the 653 addresses of the
  sitemap and 10,159 relative links.
- The tools and the new series were tried in a browser at each step of the work and by two closing checks. The first,
  before the new series joined, opened the 14 groups of units in every alternative of a sample (24 series opened, 26
  alternatives chosen, 50 states read, none failing), 50 monthly dollar series in euros and six series in each of the
  other five currencies, all 106 series then listed alone at 390 px for the axis label, the eight daily EIA series
  then in the index for the log scale, the average, the units and the volatility, and 16 valid addresses and 12
  invalid ones reloaded. The second opened the 16 series of this release alone at 1440 and 390 px (32 loads), all 116
  listed series of the final index, twelve commodity pages at three widths, and the new series in euros, yen and the
  other currencies. All passed but one requirement of the second: four key-figure labels (molybdenum, steel, graphite
  flake and sulphur) run to four lines at 390 px, where three were asked. No screen reader, Firefox or Safari was
  used.
- On the assembled state, built once and served as GitHub Pages serves it (a missing file answers 404): the four check
  scripts of a release pass (22, 50, 25 and 29 checks, at the root address and under the path of the public site; one
  check of the third expected the BLS index with two decimals and was brought to the decimals of the series, which
  this release prints: 572.968), and so do the five browser suites and the browser check of sources and years (193
  pages at two widths, every excused line matched). The hand run of the Guide (57 entries, 178 lines; the Escape cases
  39 of 39) marked one line as false, and the fault was in its script, not in the application: the script expected the
  index of copper to start in October 2006, the month in which the 20-year window started while the series ended in
  October 2026, and the World Bank's month of November had moved the window by one month. Two more of its checks held
  a month of the data: the month of copper's last value, which the run found only because the high of the window is in
  October 2026, and the two clock dates of the late-series check, right for a series that ends in October 2026. The
  script now reads these months from the index of the prices that the site serves and from the address. The group of
  the price explorer was run again with it (26 lines, none marked as false), and a copy of the script with the months
  moved back by one and the second clock moved forward marked the three lines, as it should. This change of the script
  was read by no reviewer.
- 345 pages were read, one in four of each kind, none with an error or a missing value, and compared with the reading
  of the thirteenth release: 248 read the same; 97 differ. 82 of them differ by figures of the week alone, the reading
  of the thirteenth release having been made before the weekly updates of 3 December 2026: the PortWatch figures of 8
  passage pages and 41 port pages, the alerts that those figures feed on 9 country pages, 15 route pages and 4
  commodity pages, and the latest price of 8 commodity pages (the month of November, the day of 1 December). 15 differ
  by what this release adds or corrects: on 12 event pages the prices around the date are written with the decimals of
  their series (1,683 and not 1,683.00; 3.276 and not 3.28), and one of them gains a block of prices, the IMF's
  cobalt; the cobalt page's latest price is the IMF's monthly price where it was an annual average of the USGS; the
  metallurgical coal page shows the EIA's annual unit value where it had no series; the silver page writes its price
  with the one decimal of its series.
- The corrections were read by two independent reviewers, and what they found was corrected (see the account above).
  The corrected state was then read by five more, each with one task: 57 points, 17 of them important, none a value of
  a published series that differs from its source; they are corrected or listed (the same account). The corrections of
  that reading were read by three more: 27 points, 9 of them important, none a value of a published series that
  differs from its source; they are corrected or left with the reason (the same account). Those corrections were read
  by two more: 19 points, 2 of them important, none a value of a published series that differs from its source; they
  are corrected (the same account). These were read a last time by two more: eight points, one of them important (a
  count of this record), none a value of a published series that differs from its source and none a text of the site;
  they are corrected, and those corrections were read by no reviewer (the same account).
- **Published on 3 December 2026 at 10:44 UTC** (commit `41f3a29`; GitHub's checks and deployment green in eleven
  minutes). The published commit differs from the state on which the browser checks above ran by this record and by
  the script of the Guide's hand run alone: built in the same way, it gives the same 1,637 files but for the time of
  the build, which one script holds, and for the names of the script files that follow from it; the checks of GitHub
  were rehearsed on a fresh clone of it before the push. On the public site the four scripts pass (126 checks), and
  what only the public site can show was read (52 checks). The list of released route and lane ids was renewed from
  that commit (the same 168 generated routes and 3,792 main lanes of 71 groups). The first weekly run after
  publication is the first to read the ECB's file and the four new EIA files from GitHub's machines, and the first
  with the new series in its digest: it was started by hand the same day at 11:01 UTC, GitHub not having started the
  scheduled run of the morning, and ended green (the update in 79 seconds, the checks and the deployment that follow
  it in 13 minutes; commit `15eca3d`). The ECB's file answered, and the rates now run to November 2026 (335 months, as
  of 2 December 2026); the twelve EIA files were read, each to 1 December 2026; no price file changed, the release
  already holding these values. The digest names the ECB's rates among the sources that published new data, and two of
  the four new daily series are among the five moves of the week (Los Angeles RBOB gasoline, +7.5%, and US Gulf Coast
  gasoline, +5.1%). On the public site a dollar series shown in euros then ends in November 2026, and the lookup of
  that month gives a value.

## Thirteenth release (2 December 2026): what changed

Three groups of points of the audit. What a visitor who uses a screen reader or only the keyboard gets (M-103 and
M-110: charts and the map without a text equivalent, choices that change the map and its lists without a word; the
work also took in the keyboard focus, which fell back to the page body after a choice). What is loaded at the start and whether a search engine can find anything (M-109 and
A-073: a document that held an empty block and one line, every data file asked for at once, no page that a search
engine can index). What the first screen says the atlas is, and help for a dense interface (A-071 and A-076). A
design was written for each and read by a critic before anything was built; the critics asked for three, six and six
points to be changed. Packages then built each part one after the other in a separate working tree, the first group in one tree
and the other two in a second tree beside it, and the two were merged: seven packages for assistive technology,
eight for the loading and the static pages (a ninth, which loads the map engine after the panels, was built,
measured and not kept), seven for the first screen and the Guide. One more package corrected small points of the
twelfth release's texts and of the registry, and a last one six small defects of the map and the interface.

The assistive-technology work was read by two independent reviewers on a frozen copy, each on a part of it. They found
five important points and fourteen minor ones. The first reviewer found nothing that would publish a wrong figure,
one important point and eight minor ones: the tests would have passed a summary that ignored its window or the number
format of its chart, and three sentences of the methodology were not accurate. The second found four
important points and six minor ones, all in the status line and in the small corrections: the line announced a raw
identifier ("Opened: hormuz."), it announced the application's own default colouring when a key had been pressed
while the page loaded, its counts left out the overland and pipeline flows (Natural gas read "0 lanes shown" while 16
arcs were drawn), and two of the three kinds of monthly table still printed a bare percentage.

The loading and the static pages were read by three independent reviewers on a frozen copy. They found seven
important points, thirteen minor ones and two older ones. The first, on the path that loads the data and on the
document before the script runs, found no important point: an incomplete entry in the overview file would have left
the map without lanes, no test held the rules for using that file, a second switch could show the introduction on the
first screen, a sentence of the methodology described the measuring server wrongly, and a missing file was asked for
twice; the older point is that two vessel classes have no page. The second compared 618 figures printed on the
commodity, passage and vessel-class pages with the data and the application and found none that differs; its five
important points are that two converted figures were printed under the source's publisher without the note that says
the atlas converted them, that 17 passage pages had a false description and a first sentence naming IMF PortWatch, that
a test failed when no alert named Hormuz, that 31 estimated rows had no method, and that five vessel-class pages printed
a size range that contradicted the sentence above it. The third read the route, event and country pages (every printed
figure matched the data) and found two important points: country pages silently left out the lines of held-back
sources (272 lists of 145 countries, for example Argentina's exports without soymeal and China's production without
steel or aluminium) and seven event pages lacked the Wikipedia credit; its older point is a link in the 404 page that
leaves the site.

Five packages corrected them. Two corrected the accessibility work (tests and three sentences; the status line, the
monthly tables, the fold arrow, the focus ring, the weekly traffic message). Three corrected the static pages (the
commodity, passage and vessel-class pages; the route, event and country pages; the overview file, the document before
the script and the country lines). Two minor points were left for the next release because the price drawer is rebuilt
there: the price chart's name does not say that a series is indexed or real, and the drawer's failure message is a
node created with its text in and prints a file path. One point was recorded and left: 137 pixels at the corners of
the Controls rows differ at 1440 px (at most 12 of 255 levels), a difference that is real and not visible.

The assembled release was then read a last time by five independent reviewers on frozen copies, each on a part of it:
the corrections of the assistive-technology work and the small corrections of texts; the static pages after their
corrections; the first view's loading and the map; the first tab of the About window, the title, what the browser
stores and the legend's words; the Guide. None reported a wrong figure, and the Guide was found true as far as it
could be tried: of the 53 entries tried, each at the screen size it concerns (1440 by 900, 820 by 1180 and 390 by 844
px), 50 held as written and none was found false (the reviewer names two that say more than is so: the History line of
the legend, and the keys Page Up and Page Down).
They found nine important points, fourteen minor ones and two older ones.

- On the assistive-technology work (two important points, two minor, one older): the status line lost the sentence
  "Opened: <title>." for good when the title of a page arrived more than two seconds after the click, which a slowed
  connection showed (the line stayed empty for 12 seconds); and a click that no press of the pointer and no key came
  before, which is how a screen reader is expected to activate a control, was not counted as an act of the visitor, so
  the line stayed silent for it (the reviewer made such a click by script and could not try a screen reader). The
  minor points were four lines of the wiring of the chart summaries that no test caught when dropped, and a test of the
  Gulf's name that read few files; the older point is the hover title of the change cell of the stocks table, which
  named the stock of a year earlier while the cell is measured from December.
- On the static pages (four important points, four minor): two passage pages printed a summary without the pages it
  rests on (Cape Horn printed "8,000 miles" with no source, no date and no closing line; the text of the Singapore
  Strait was credited to the atlas); a note or a warning was dropped whole when one clause of it named a source the
  rule leaves out, so that 34 cocoa lines and the steel and cocoa production tiles lost their caveat; the FAO's terms,
  which the registry now quotes, say that the citation must follow a set form that the pages did not print (67 pages);
  and the page for a missing address still said that the atlas is a single page and told the visitor what to do. The
  minor points were the EIA's request for an acknowledgment that carries the publication date, pointers to the
  application's About window and notes kept in text copied onto pages that have no such place, vessel pages that quote
  Wikipedia (the reviewer named three; two of them closed with the atlas's credit alone) without its credit or a month
  of reading, and a page test that failed in the soft mode.
- On the first view and the map (one important point, two minor, one older): the check of the overview file still
  accepted a lane without its laden days (in a copy of the file made for the test), whose hover text then differed from
  the one the full lane files give. The minor points were that it also accepted an entry that lacked the port a lane
  passes through (read in the code, not run), and a test of the country notes that depended on the data. The older
  point is that 43 of the 50 lanes of the default view cannot be hovered or opened from the map because a freight route
  lies on them, as in the twelfth release in the usual order of arrival; the reviewer read that they are reached from
  the tables of the countries and the commodities and from the Search, and did not click them.
- On the first tab, the title, the stored state and the legend: no important point. One minor point: after a visitor
  had reloaded the page by hand and a new version was then published, a part of the atlas whose script could no longer
  be loaded left an empty panel without a word.
- On the Guide (two important points, five minor): two behaviours that the Guide described as they were are defects of
  the application: one Escape in a Controls dropdown also closed an open price explorer, and with the price board open
  one Escape closed the board and the explorer together. The minor points were a test of the keys that does not see
  several ways of handling them, the focus lost behind the About window after the keyboard follows its link to the
  Guide, the two sentences that say more than is so, four sentences that begin with the verb of a button, and the unit
  "tU" of uranium, which the units section does not explain.

The Guide had been written in a working tree that did not hold the assistive-technology work. When the two were
assembled four tests failed (three because two files that handle keys had no entry in the Guide, one because a test
looked for a word of the legend where it no longer lives), and every sentence of the Guide about the keyboard and the
focus was tried again in the assembled application: four sentences were corrected, an entry on the status line was
added, and four defects of the application came out (a move back or forward in the browser's history did not make the
status line speak; "Reset view" left a rotation on a tablet; Escape from a page opened from a map marker could give the
focus back to the control that had opened an earlier page; a view opened from the keyboard took the focus only if it
opened within a second and a half). All four were then corrected.

Five packages corrected the points of the first four reviewers and these defects: the static pages and the pages a
passage summary rests on, the citations that the terms of the FAO, CEPII and the EIA ask for, the check of the overview
file, the status line and the Guide fitted to the assistive-technology work, and the keyboard and the status line with a
statement when a part of the atlas cannot be loaded. The registry's entries of the FAO and of CEPII now carry the
citation their terms ask for, built from facts the repository records (CEPII's own page, saved on 22 November, gives the
date of the edition; the dates of the FAO's two files were read from the Last-Modified header of each on 2 December),
and the pages print it. A sixth package took the points of the reading of the Guide.

- One Escape pressed in a Controls dropdown now folds the dropdown and nothing else: an open price explorer and a page
  behind it stay open. With the price board open, one Escape closes the board and the focus returns to the "Price board"
  button (the board's own buttons go with it), and the next Escape closes the explorer. With a page open too, the order
  is the dropdown or the board, then the explorer, then the page. The drawer reads the state of its board from a class it
  sets itself, because it exports no signal for it.
- The "Guide" and "Sources" links of the About tab and the "Notices" link of the Credits paragraph (the reviewer named the
  Guide link and the older Sources link; the Notices link had the same defect) now give the focus to the tab they select,
  where it fell to the page behind the window and the next Tab went to the footer.
- The test of the keys sees more ways of handling a key: keyup and keypress handlers, an event name in a template literal,
  a switch on the key and lists tested with `includes`. Its header now says what it cannot see: keys that the browser
  gives to its own controls and keys that the map library handles are stated by the Guide and not checked against the
  library, and handlers written in a form its patterns do not read. On the tree it finds the same 11 files that handle
  keys.
- Sentences of the Guide: the History line of the legend is said to appear only while the Infrastructure layer is on;
  Page Down and Page Up on the Year slider "move by a larger step" (two years on the slider of 2005 to 2024); sentences
  that began with the name of a button (Close details, Add series, Play animation, Pause animation and others) now name
  it as their subject ("The Close details button closes the page"), and a test refuses a sentence that begins with a bare
  button verb; the units section says that uranium is written "tU", tonnes of uranium, with no space.
- The About tab's paragraph on freight says that the row for the Freight market now page sits just below the "Routes by
  vessel class" dropdown, not inside it, and the hover texts of the chips of the infrastructure types read "Hide LNG
  export" and "Show LNG import" where they read "lng".
- Left as they were: the sentences of the Guide that begin with the single-word control names Search, Prices, History,
  About and Controls (nouns that are the subject of their verb), and the sentence on Page Down and Page Up, which no test
  holds because the step is the browser's.

The corrections were then read by two independent reviewers on a frozen copy of the assembled state. Neither found a
wrong figure. The first, on the static pages, their citations and the overview file, found each of the eleven points
of the last reading closed at its cause, no important point and five minor ones: a page test that raised an error when
a later update of the data dropped a note; the test of the registry's citations, which compared the committed registry
with a status file that the jobs rewrite, and would have failed or raised an error after a download of the FAO's files
whose rebuild did not run; the registry, which quoted the EIA's request for a dated acknowledgment without saying
which entries print none; the closing line of the pages, which printed a citation that is a sentence of its own inside
the list ("Data: Source: ..." on 4 pages, "CC-BY-4.0.;" on 18); and the build's check of the overview file, weaker
than the page's own rule. The second, on the status line, the keyboard and the Guide, found two important points, six
minor ones and one older. The important ones: a page opened with Enter on a result of the Search took the keyboard
focus although the visitor had moved it elsewhere while the page loaded, and section 14 of the methodology still said
that Escape in a Controls dropdown also closes an open price explorer. The minor ones: the statement of a failed load
named a cause it does not know; the Guide said that the status line is silent for a close, and the closing of a
country's page says "All countries shown."; under load the status line could say "Natural gas: 0 seaborne lanes
shown." while the 16 overland flows were not counted yet; the test of the keys did not read two forms of key handling;
the test of the Gulf's name read folders that the scheduled jobs write, so that a publisher's label could fail the
build; and on a tablet the view that "Reset view" gives sits a few pixels from the first view, which is a stated limit
and was left. The older point: a sentence of the methodology and a comment of the code told how a limit had been found.

Two packages corrected them, one for each reviewer.

- The closing line of a static page prints a credit that is a sentence of its own (the FAO's citation, the EIA's
  "Source: U.S. Energy Information Administration (Mar 2026)") after the list of publishers, as its own sentence ending
  with one full stop; a page whose only credits are such sentences prints them without the label "Data:". 76 of the 652
  pages changed their line (66 country pages, 9 passage pages, 1 commodity page); the other 576 are byte for byte the
  same.
- The licence text of four EIA entries of the registry (the international data file, the storage capacity, natural gas
  and the refinery capacity) ends with a sentence that says that the acknowledgment with a publication date that the
  EIA asks for is not yet printed with their figures. The six other entries that quote the request give a date of the
  EIA's in their own text or in the note printed with their figures.
- The yearly job: when the FAO's files are unchanged but the date the FAO gives for them moved, or can no longer be
  read, the step that downloads them reports a change, so that the rebuild rewrites the registry's citation. The step
  is skipped until 80 days have passed since its last success (22 November 2026), so its first run that is not skipped,
  from 10 February 2027, reports that change once.
- Tests: the test of the committed registry's citations holds in every state a job can leave (it checks the form of
  each citation, and its words where the builder's text rests on the same facts), and a new test runs the registry's
  writer on copies of today's files; two page tests warn instead of failing, in the soft mode of a scheduled update,
  when an update of the data removes what they read; the test of the Gulf's name does the same for the folders that the
  jobs write and fails as before everywhere else; the test of the keys reads a comparison after a method call and a
  key between double quotes.
- The build checks the overview file of the first view with the page's own rule and writes none that the page would
  refuse; the real build makes the same file, byte for byte.
- A page opened with Enter on a result of the Search takes the focus only if the visitor has not moved it meanwhile
  (the focus is still in the Search, or on nothing), also when Enter was pressed before the Search's index had arrived.
  The focus held when a page is asked for is now recorded before the browser paints: a busy map could delay the record
  by about a second, so that it recorded where a Tab had already put the focus. Tried at 1440 by 900 and 390 by 844 px,
  with and without a slowed connection: with no Tab the heading takes the focus, with one or two Tabs the focus stays
  where they put it; a passage marker, Prices and History behave as before.
- The status line gives the counts of a sentence only when it knows them all, and the name of the choice alone
  otherwise ("Natural gas."). On twelve fresh loads with the processor slowed four times (Natural gas, Copper, Wheat
  and Crude oil, three each) no sentence gave a partial count.
- The statement of a failed load reads "This part of the atlas could not be loaded: its file did not arrive, or the
  site's files have changed since this page was opened."
- The Guide's entry on the status line says that the closing of a country's page is spoken and the closing of another
  page is not. Section 14 of the methodology no longer lists the Escape behaviour that this release corrected, and
  states the limit of the zoom and "Reset view" buttons as a fact.
- Left: the description of the map, read when the map takes the focus, can still give a count of seaborne lanes for a
  moment before the overland flows are counted; a press of the pointer on an empty part of the page after Enter in the
  Search does not end the Search's wish for the focus; comments of the pipeline's sources and tests still name
  packages of this work and its readings (their clean-up touches files that the two other lines of work change, and
  waits until those lines are merged).

### What assistive technology gets

The site did not change for a sighted visitor with a mouse, apart from the points named below. What changed is what a
screen reader and the keyboard get. Everything below was checked in Chromium's accessibility tree, in the DOM, in the
focus and in a live-region observer. No screen reader, no Firefox and no Safari was used: METHODOLOGY section 17, "What
assistive technology gets", says so and states what is claimed.

- **A paragraph under every chart.** Every chart that draws a series (the annual volume of a lane or a route, the
  weekly traffic of a passage or a port) is followed by a paragraph that only assistive technology reads, computed
  from the series the chart draws over the window it shows: the number of values, the first and last date, the latest
  value, the lowest and the highest, the total of a stacked chart with its parts, and how many values are Atlas
  estimates. The image is now the plot alone; the range buttons and the readout are ordinary content outside it. The
  weekly charts say "week of" and the Monday's date and keep the chart's own unit. The price chart has no paragraph
  (its series differ in unit and one holds up to 9,552 daily points): its name carries the window it shows, and the
  statistics block and the date lookup are its summary.
- **A table under every annual chart.** On the annual volume chart of lane and route pages, after the paragraph, a
  table that only assistive technology reads: the chart's name as caption, a Year column and a Volume, Mt column, one row per year, a
  dash for a year with no figure, and a Note column only when a year has a note (the hover list's own strings, and
  "Atlas estimate" for any other estimated year). No table is made above 160 rows; the longest history in the
  published files has 20. The weekly charts and the price chart have none. A visible "Table" button was not built.
- **The keyboard focus.** After a choice in the Controls (a colour, a family, a freight header, the "x" of a
  dropdown) the focus goes to the dropdown's summary and no longer falls to the page, after a click as after a key. The
  colour choice is a group of buttons, the current one pressed, not a radio group. A view opened with Enter or Space (a
  page opened from a passage marker or from a Search result, Prices, History) takes the focus when it arrives, within
  twenty seconds of the key, so that a slow first load does not lose it, unless the focus has moved elsewhere in the
  meantime, a pointer has been pressed, or the address has changed (a move back or forward in the history, an edited
  address); a click and a restored address never move it. One listener for the keyboard serves the pages and
  the drawers. The "Price history" button of a page used with Enter takes the focus into the price drawer; a price
  result chosen with Enter in the Search opens the drawer and leaves the focus on the page body (see the limits). Escape gives the
  focus back to the control that opened what it closes (the Prices or History button, the About button, the Search
  field for a page opened from a result, a passage marker for a page opened from it; the "Price board" button for the price board); a
  page opened by the address or by a click on the map has no opener, and the focus stays on the page body. One Escape
  closes one layer: with the focus in a Controls dropdown it folds that dropdown and leaves a price explorer or a page
  behind it open; elsewhere the price board closes before the explorer, and the explorer before the page. A drawer or
  bar opened from the keyboard shows a 2 px ring inside its box (none after a click). A page opened from the keyboard
  still takes the focus to its heading; a lane page and a page whose heading would be its raw identifier wait for
  their title first.
- **One polite status line.** A line only a screen reader hears says what a choice did: a vessel class, the classes
  cleared on the Freight view, a country isolated or released, the colouring, a commodity, a family, a page opened
  without the keyboard. A count in a sentence is the number of distinct lines the map drew for that very change, and
  it counts overland and pipeline flows with the seaborne lanes in the Legend's words ("seaborne lanes"); a count that
  has not arrived after 2 seconds is left out of the sentence, which is spoken without it. A page opened without the
  keyboard is announced 700 milliseconds later if the focus is outside the panel, and its sentence "Opened: <title>."
  waits up to ten seconds for the page's title, which on a slow connection can arrive more than two seconds after the
  click (the sentence is dropped if the title has not come by then, or if the visitor acts again); a page opened with
  Enter or Space is left to its heading. The line speaks only for a change made within 1.5 seconds of an act of the
  visitor: a key (Enter, Space, an arrow or Escape), a press of the pointer, a click that no press or key came before
  (how a screen reader activates a control), or a move back or forward in the history or an edited address. It never
  speaks for a hover, a loading state, a year or the application's own default colouring, never at load (24 loads, with
  a key, a press or a click before the first render, said nothing), and never a raw identifier. After a commodity is
  chosen the colouring that follows stays silent; the colouring is spoken when the visitor changes the measure. The
  Guide describes the line in an entry of its Keyboard section.
- **The map.** The canvas is named "Map view" and described by a paragraph that is read once, when the canvas takes the
  focus; the paragraph is built from the same facts and counts as the status line and recomputes with the year, the
  layers, the colouring and the isolated country. Of the three nested names, the main region reads "Map" and the
  application "World map of commodity flows". The 30 passage markers carry the figure of their hover card as a
  description (28 have a figure, Singapore Strait and Cape Horn have none, when they were counted); a marker's
  figure is not described until the registry has the name of its source. One sentence is added to "Known limits" in the About window: the lanes,
  routes, assets and country fills are drawn on a canvas and cannot be reached one by one, and the same lists are on
  the pages. The role "application" of the map is kept. A hover card announces nothing.
- **Small corrections.** The header cells of the port table are in a row; the 28 sparklines of the passages board are no
  longer announced (the row's button says the figures); the percentage of the monthly energy tables says what it
  is against (for example "against the 2025 average"), in three tables at first and in two more, the range tables and the stocks
  table, after the reading; folds and route groups are
  read without the name of their arrow, which keeps a fallback; the weekly port traffic message is a live region that
  exists before it fills. The hover title of the change cell of the stocks table named the stock of a year earlier
  while its figure, its header ("vs Dec 2025") and its hidden words are measured from December; it now names that
  month's stock ("Dec 2025: 4,068 Mbbl" for the OECD).
- **What was left.** The visible "Table" control; tables for the weekly and price charts (the CSV is beside them);
  a keyboard cursor on a chart; an announcement of hover cards, loading, years, the Search or the Route finder; a
  conformance claim; the message of the price drawer's load failure.
- **Documentation and checks.** METHODOLOGY section 17 states what each text is, where it is and what is not claimed; a
  test ties its names, roles and figures to the code. A paragraph of `docs/UPDATING.md` (the steps of a release) says
  to run `web/scripts/a11y-run.cjs` by hand: it takes about 8 minutes per width on a loaded machine and is not a job.
  The web tests of the item went from 487 to 579 before the corrections; after the last reading the tests that tie the
  status line and the focus to the code, the wiring of the chart summaries and the Gulf's name (every JSON file of the
  data and of the hand-kept files of the pipeline, not a few) were widened. The scripts of the site grew by 12,944
  bytes (583,242 to 596,186), 5.1 kB more than estimated, 5,886 bytes of it the status line.
- **Pixels.** Element screenshots of the chart blocks and of the pages before and after differ by at most 3 levels,
  as two builds of the same code do, except on the first view at 1440 px, where 137 pixels at the corners of the
  Controls rows differ by at most 12 of 255 levels. That difference comes from the hidden paragraph that describes
  the map (a build without it, or with it set to display: none, shows none) and is not visible.

### What is loaded at the start

The document and the first view were measured on a throttled connection (1.6 Mbit/s, 150 ms, a processor four times
slower), medians of three runs taken in turn before and after, from a local server that speaks HTTP/1.1 on a machine
shared with other work. The public site speaks HTTP/2 and caches data files for ten minutes, so the times that count
are those taken on the public site after publication; the list to read there is in the checks.

- **The first view asks for its files from the page's own script.** For the default start (no address, or an address
  that leaves the state at its default) the script asks, through the application's loader, for the country shapes, the
  sea names, the route lines, the overview file and the eight asset files, in that order, instead of waiting for the
  map. For every other starting address (a commodity, a family, a selection, a year, a vessel filter, a finder question,
  the price drawer) it asks for nothing early: the measure showed that a page opened from a link is delayed
  otherwise. With the first change alone the lanes and the last asset file arrived 1.3 to 1.7 s sooner on a desktop
  and 1.2 to 1.7 s sooner on a phone, the panels and the canvas within 0.2 s of before, and the country shapes 0.4 to
  0.7 s later.
- **One overview file instead of ten.** The build writes `data/freight/lanes-overview.json` into the build folder only
  (87,110 bytes, 18,735 gzipped, ten entries), from the lane files of the commit it publishes: the largest lanes of
  the ten groups the first view draws, with their ports and the scale. The first view asks for it in one request in
  place of ten lane files. It is used only for the default view (no commodity, no country, all families, no vessel
  filter, no selected lane, no past year in any group); every other state loads the full lane files as before. The
  file is accepted only when it is complete: every group once and, for every lane, every field that the map's hover
  text reads (the laden days, the share, the year, the source and the unit of the flow, the geometry as pairs of
  coordinates, the names the lane passes through, and, for a lane that passes a port, that port held by its group with
  its name); a missing, unusable, incomplete or failed file, or any failure while drawing from it, ends in the full
  lane files; a failed file is asked for once. The check was first looser: a copy of the file made for the last
  reading, with one lane lacking its laden days, was drawn from and its hover text read "— days" where the full files
  read "9.7 days". A test now removes each key of a made lane and of a made entry in turn and requires the file to be
  refused unless the key is on a short list of keys the map can do without, each with its reason; the file the build
  writes (55 lanes, ten entries) passes the stricter check.
  31 states of the map's lanes were compared with the file served and with its request aborted: no difference in lane
  identifiers, widths, labels, geometry or scale (before the check was made stricter; after it, the file as built still
  gave 55 lanes and the file with a lane lacking its laden days gave the same 55 lanes from the ten lane files, with the
  same labels). Because data files are cached for ten minutes, a visitor can hold an
  old overview next to new full files for up to ten minutes; the overview draws itself from its own content, so it
  never mixes lanes of two commits.
- **What the document says before the script runs.** The build writes the site's name, the sentences that say what the
  atlas is (one source, which the About window prints too) and the notice sentence into a `noscript` block of the
  served document, with the runs of links to the static pages. A visitor who runs scripts never sees it; a visitor without
  scripts and a crawler read a short page. A variant that shows the block while the application starts exists
  behind one constant and is off (see the questions). Before the runs of links were added, the block of sentences and
  notice added 1,283 bytes (495 gzipped) to the document and 97 bytes to the entry script.
- **The result.** At the default start the requests fell from 39 to 30 at 1440 by 900 px (38 to 29 at 390 by 844),
  the wire from 1,212 to 992 kB and the last lane from 5.9 s to 4.3 s, measured against the build that had the first
  change and the document block only; against the twelfth release the lanes of the default start arrive at 3.9 s where they arrived at 6.8 s
  (1440 by 900). The overview file did not delay the country shapes further; the routes catalogue
  (`freight/routes.json`) arrived about 2 s later in the measure of the first change alone, because it queues behind
  the prefetched files. The scripts of the site stand at 628 of their 700 kB (the budget was raised once, from
  600 kB, with the reason in `web/scripts/check-size.mjs`).
- **What the load still leaves.** `pairs/coal`, `caveats`, `alerts` and the whole of `routes.json` and `chokepoints.json`
  are still asked for at the start; a page opened from a link (a chokepoint, an event, a vessel class) still asks for
  the lane files and the assets only after the map's load event; nothing is stored in the browser and there is no
  service worker. METHODOLOGY section 18, "The first load and the pages a search engine can read", states these
  points and what is not claimed.

### Static pages for search engines

The build now writes static pages for six kinds of object (commodity, passage, vessel class, route, event and country; the counts are below), a list for three of them, a stylesheet and a
sitemap, and puts runs of links to them in the `noscript` block of the root document. Each page has a title, a
description, one first-level heading, its own sentences and figures with their publisher and year, a link to
`NOTICE.md`, a canonical address and a link "Open on the map" that opens the application on the same object. A page
that has sources ends with a closing line ("Data: ...") that names the publisher and licence of every source of its
figures, or the citation that the registry holds for a source whose terms ask for one (263 of the 301 route pages have
one and the 38 others print no figure; every page of the other five kinds has one, the Cape Horn page since the last
reading). Pages are made from the same data and the same figure functions as the application, and a comparison of
sampled pages with the application (32 pages, 293 figures) found none that is not in the application; after the
corrections of the last reading, 11 pages chosen for what had changed (125 figures) were compared again, and none was
missing from the application.

- **Pages written** on the data of 2 December 2026: 51 commodity pages (all), 13 passage pages (of 30), 18
  vessel-class pages (of 20), 301 route pages (all), 43 event pages (of 80) and 223 country pages (of 239), 649 in
  all, with the three lists `routes/`, `events/` and `countries/`; the sitemap holds 653 addresses, the root, the three lists and the 649 pages (counted in the build of the frozen
  copy, and again in the build after the citations: 652 pages and 653 addresses). The page tests read these counts from
  the data.
- **The rule that decides which figures a page prints.** A figure is printed only when its registry entry is not
  link-only, its licence text states a permission, the source is not held back, and the figure has a year and a number.
  A figure that fails is left out, never printed as a dash, and the build prints a warning line for the page. A figure that the
  atlas converted goes with the note that says so, and when that note names a source the rule leaves out the figure is
  printed alone. A sentence that names a source the rule leaves out stays off the page, a note or a warning is cut by
  clause (below), and an Atlas figure made from a source the rule leaves out stays off the page. Prose is quoted only from an English Wikipedia article (with "CC BY-SA 4.0" beside it) or from
  an EIA page. Rows the atlas estimated or converted carry their method, or "Atlas estimate".
- **Sources held back, and why.** `usda-psd`: the registry's text "Public domain (US Government)" has no sentence, no
  address and no date read; it returns when the registry quotes the page. IMF PortWatch (three entries): the IMF's terms
  name no PortWatch; the owner decided how the atlas reads it, not that its figures may be printed on pages that a
  search engine copies. The two USGS entries were held back until the registry quoted the USGS's own sentence with its
  address and the date it was read; it now does, so the pages print USGS figures (157 more figures on 24 commodity pages; on the country pages the USGS
  lines take their place in the profile's order). The registry's entries for CEPII BACI and the FAO now quote their licence pages, and carry the citation those terms ask
  for (next point).
- **The citation a publisher's terms ask for.** The FAO's Statistical Database Terms of Use (the registry quotes them;
  the page was saved on 1 December 2026) say that the citation must follow a format: "FAO. [YYYY (year of last
  update)]. [Name of database: Name of dataset]. [Accessed on [DD Month YYYY]]. [URL] Licence: CC-BY-4.0." A registry
  entry may now carry a field `cite`, written by the registry's writer from recorded facts and never typed into the
  registry. A page credits a source by its `cite` in place of the publisher and the licence; the Sources tab of the
  About window prints it as "Citation: ..." under the licence; `DATA_SOURCES.md` ends the licence cell with it. What
  `data/sources.json` holds today, word for word:
  - `faostat`: "FAO. 2025. FAOSTAT: Crops and livestock products. Accessed on 22 November 2026.
    https://www.fao.org/faostat/en/data/QCL Licence: CC-BY-4.0."
  - `faostat-rfb`: "FAO. 2026. FAOSTAT: Fertilizers by Product. Accessed on 22 November 2026.
    https://www.fao.org/faostat/en/data/RFB Licence: CC-BY-4.0."
  - `baci`: "CEPII, BACI, version 202601, last update 30 January 2026 (Etalab Open Licence 2.0)"
  - `eia-chokepoints`: "Source: U.S. Energy Information Administration (Mar 2026)", and `eia-coal`: "Source: U.S.
    Energy Information Administration (Oct 2026)". `eia-intl` has none.

  The facts they are built from are in `pipeline/cache/source_editions.json` (typed by hand from two readings, with
  how each was read) and in the status file of the update jobs. The year of an FAO citation is the year of the
  Last-Modified header of the bulk file, read on 2 December 2026: 31 December 2025 for the crops file, 5 October 2026
  for the fertiliser file; from the first download after that day the fetcher records the header itself. The FAO's terms
  do not say which date is the "year of last update"; the header is the only date the files carry (question 47 (v)).
  The day accessed is the day of the last download of the yearly job, 22 November 2026. The job downloads both files in
  one run and its log says "unchanged" for the whole script, which compares the hash of the fertiliser cache too; no
  header, meta file or fetcher record of the fertiliser file's own exists, so its day is an inference from that entry.
  CEPII's date is the one its page gives ("Last update: January 30, 2026 ... This is the 202601 version", page saved on
  22 November 2026). The EIA's date is printed only when the EIA gives one: the date its chokepoints page gives for
  itself (3 March 2026) and the Last-Modified date of its coal file as recorded at download (1 October 2026). For the
  EIA's international data file the repository records only the day the atlas read it, which is not a date the EIA
  gives, so it prints no citation; the other EIA entries print the publisher and the year of the data, not the
  publication date that the EIA's text asks an acknowledgment to carry. A recorded fact describes one edition only: for
  a new BACI version the citation is dropped until its date is entered by hand, and an FAO citation is dropped for a
  download later than the header read. The date a page prints moves when the registry's writer runs, not with every
  rewrite of the status file. When the FAO and CEPII citations were built, the closing line of 531 pages changed (counted
  by source, since a page can use several: CEPII's citation on 527 pages, the FAO's crops citation on 67, the fertiliser
  citation on 10, and 127 pages went back from an EIA date to the publisher and licence for the EIA's international
  file); the pages grew from 3,776 to 3,808 kB.
- **Printed nowhere.** The Baltic Exchange's definitions, parcels, notes and standard vessels, the distance and the
  laden days of a route (the registry says the network's terms are to be confirmed), the weekly traffic of
  PortWatch, and any source whose terms are in no registry entry. The pages carry no image for a link preview.
- **Notes and warnings by clause.** The application prints under a figure its note, the note of a conversion and the
  warning of its table, joined, and a clause of that text can name a source the rule leaves out (the ICCO's estimate of
  the cocoa crop, a legend of flags). Until the last reading the page dropped the whole text when one clause named such
  a source: 34 cocoa lines of country pages and the steel and cocoa production tiles lost their caveat. A note is now cut
  at "; ", at " · " and after a sentence-ending full stop outside brackets (decimals and "i.e.", "e.g.", "U.S.",
  "incl." stay whole); the clauses that name a source the rule leaves out are taken out and the rest is printed in the
  application's words; when a clause was taken out the note ends once with "One clause of this note cites a figure of
  another publisher and is not reprinted here."; a note of which every clause is taken out is that sentence alone
  (Cameroon's production of cocoa reads "6.1% of world. One clause of this note cites a figure of another publisher and
  is not reprinted here."). A bare letter flag ("FAO flag: X") is printed only beside a clause that says what it means;
  the application explains the flags only in the commodity's note, so on a country line the flag goes out. Read from the
  data: 903 notes are printed in full (773 country lines and 130 tiles), 4 in part, 34 as the sentence alone, 1,268 lines
  have no note; 36 rows carry the sentence. Pointers of the application to a place that a page does not have are cut
  from a note: "(method in the About window)" (43 notes), "(see the notes of the page)", "(see the notes on the
  commodity page)" (61 lines), "(see the notes)", and "which each row's note gives" on the tables of gold, silver and
  the platinum-group metals (33 rows; the application shows a row's note only as a hover title). "(see the LNG page)"
  (43 country lines) and "(see the lithium page)" (one route) stay, since those pages exist on the site.
- **Passage pages and the pages their summary rests on.** A passage page prints its summary with the line the
  application prints under it ("Sources: <page> · read <month> (<licence>) · ..."), and credits it to the pages it
  rests on, only when every one of those pages passes the rule; otherwise the summary is dropped whole. A page that rests
  on a Wikipedia article gets the row "Text adapted from Wikipedia (CC BY-SA 4.0)", as the event pages have. Cape Horn
  now reads "Sources: Wikipedia, Cape Horn · read November 2026 (CC BY-SA 4.0) · EIA, World Oil Transit Chokepoints ·
  updated 3 March 2026" and ends with a closing line; the Singapore Strait's closing line names Wikipedia's
  contributors and no longer the atlas. 13 passage pages are still written, and 2 of their 13 closing lines changed.
  The vessel-class pages whose printed words quote Wikipedia credit it in their closing line ("Wikipedia contributors
  (CC BY-SA 4.0)"): handy-tanker and lr2 now do; mr quotes nothing. No month of reading is printed for those quotations,
  because the data hold none.
- **The page for a missing address.** It said that the atlas is a single page and told the visitor what to do. It now
  says "This address does not match any page of Commodity Flows Atlas." and links to the atlas, with the text "Commodity
  Flows Atlas: the map", to the atlas's public address.
- **Pages not written.** 17 passage pages (their only sentence named IMF PortWatch with its count of passages, and
  links alone do not make a page); the vessel classes vlgc and mgc (no description the rule lets through); 37 event
  pages (33 whose source host is in no registry entry, 3 whose text names a source the rule leaves out, 1 whose title
  is over 80 characters); 16 country pages (13 profiles that say the atlas has no data, 3 with no line of exports,
  imports or production); and no page at all for lanes, assets, prices or the status board.
- **Route and event pages.** A route page prints its regions and ports, its vessel class, its cargoes and passages as links,
  its corridor shares, the first and last year of its volume history and the atlas's own notes (none for a route
  whose own source fails the rule). An event page prints its dates, kind, passages and countries, its text, the source
  and the line "Text checked against its source", with the Wikipedia credit whenever its main page, one of its other
  pages or its own words is Wikipedia. The note of a corridor share now reads "Routes that share a country pair show
  the same tonnes; the figures of such routes are not additive" (519 notes in 255 routes), in the application as on the
  pages.
- **Country pages.** A country page keeps the profile's own order and prints the first five lines of each list. A line
  whose figure the page may not print (597 lines of the USDA and 5 of the World Nuclear Association) keeps its place,
  printed by its name with "Figure not reprinted on this page"; a list of more than five lines ends with a line that
  says it goes on in the application and gives its length. The note and the warning that the application prints under a
  line are printed under it too, by clause (above); where a note ends with a full stop and a warning follows, the page
  and the application each print one full stop. The pages print 2,075 figures (2,504 before the profile's order was kept: a line held back no longer pushes a later
  line up); that is the cost of the decision that a list keeps the profile's order. The first five labels of 605 lists equal the application's.
- **Size.** The pages weigh 3,808 kB (budget 4,300 kB; 3,774 kB at the first reading and 3,776 kB after the corrections of
  the pages, the citations adding 32 kB) and
  the largest file, the list of routes, 32 kB (budget 40 kB); both budgets were set from a measured build plus a fifth, with the reason in `web/scripts/check-size.mjs`. A
  data update that adds routes, events or countries moves the total on its own.
- **A build printed 341 warning lines** when they were last counted, for omissions that are deliberate (the licence rule, an event host) and that
  can hide a real loss among them; the code field of each separates them and the validator lists the lost entries apart.

### The validator of the static pages

`web/scripts/validate-pages.mjs` is run by the checks of GitHub after the size step. It requires the sitemap and the
folder to agree; one canonical address, one title, a description of 50 to 200 characters and one first-level heading
per page; no script but the structured data; every relative link to resolve; the root document intact; and the folder
to equal what the generator writes now. More than a tenth of a kind lost to a missing field, a renamed field or an
unreadable file fails it. With the variable `PAGES_CHECKS=warn`, which the workflow sets when it is called by a
scheduled update, the validator and the page tests print warnings and exit 0, so that a weekly or yearly update that
changes the data does not fail on a page; a pull request or a push fails. The data validators and the size budgets are
not softened. The page tests that compare two data files (an event that a passage lists, a route that a vessel class lists, the
passages, routes and countries that an event page links to) warn in the soft mode and fail in a pull request or a push;
a test that names Hormuz or the Capesize class as a fixture still fails if that entry leaves its file, even in the soft
mode, because those two catalogues are written by hand. The validator caught a build folder that had been half written
by two builds into the same folder (671 unresolved links). Its loss detector counts the 16 countries without a printable profile as losses of
their kind, 6.7% against the limit of 10%.

### The first screen and the Guide

- **The About window opens on what the atlas is.** Its first paragraph says that the atlas is an interactive map of the
  world's raw-material trade and of the freight that moves it, who produces, exports and imports, and the vessel classes,
  routes and chokepoints that carry it, and that every figure shows its source and its year. A line of counts follows
  ("As of release N the atlas holds ... commodities, ... freight routes, ... vessel classes, ... chokepoints and ...
  infrastructure assets"), computed from the files the map loads and typed nowhere; the five discontinued routes are
  counted in the freight routes, as the Search counts them, and a noun is left out when its list has not loaded. A
  paragraph says where the freight is: under "Routes by vessel class" in the Controls (the sheet at the bottom of the
  screen on a phone), and in the Route finder. A fourth bullet in "What it does not do" says that the atlas prints no
  freight rate per tonne or per day. The release line and "What changed" come after "What it does not do". No line of
  counts was added to the opening screen itself, and the years of the flows and the dates of the prices stay in the
  Data freshness tab.
- **The page title and the description say freight.** The title reads "Commodity Flows Atlas: raw materials, trade and
  freight" and the description "Raw-material trade and freight on one map: routes, vessel classes, chokepoints and
  prices for energy, metals, crops and fertilisers. No live ship positions." (the same text in the page's meta tag, its
  structured data and the manifest). The label of the phone's sheet reads "Commodities, freight, route finder, map
  layers". The share cards' descriptions were not changed and say something different.
- **Nothing is stored in the browser.** The one use of the browser's storage that the code held, a flag set when a script
  chunk fails to load, is replaced by a guard that stores nothing (a reload only when the page's own navigation entry is
  not a reload, and none when the entry is absent); a test forbids any storage, cookie, cache, service worker or
  window name in the code and any use of the address outside `lib/store.ts`.
- **When a part of the atlas cannot be loaded.** After a new version is published, a tab that is open holds the names of
  script files that no longer exist. The guard reloads such a tab once; a tab whose own page was loaded by a reload gets
  no reload, and until the last reading it was left with an empty panel and no word (the About window did not open and
  said nothing). The atlas now says "This part of the atlas could not be loaded: its file did not arrive, or the site's
  files have changed since this page was opened." in the page's panel, or, where the About window never opened, on the
  map in the place of the map notice (the same words when the file is lost to the network, since the page cannot tell
  the two apart). It is a statement: no button, no instruction, nothing stored and no new request. A window or a page that loads
  clears it. A second page of the same kind keeps the statement until the visitor reloads, because the browser keeps a
  failed import for the document; a page of another kind, or the About window, loads and clears it. Tried on a build with
  the file made missing: the page, the About window, 1440 and 390 px, and the reload guard (a tab opened by navigation
  reloads once, then says the statement, and sends no further request).
- **The Guide.** The About window has a Guide tab, second in the row, and the About tab links to it. It describes, in
  the interface's own words and in nine sections, the screen, the Controls, the legend, the units, the map, the pages,
  Prices and History, the phone and the tablet, and the keyboard. Every sentence was tried in the browser when it was
  written; the sentences on the keyboard were tried on a copy that did not yet hold the accessibility work, and again on
  the assembled application (next point). The legend's
  words moved to one module that the legend and the Guide both print, and the legend is unchanged in the 22 states
  recorded. The units section explains the base (t, kt, Mt, kb/d, bcm) and the symbol (Cu, Ni, K2O ...) of every unit
  that the menu and the pages print, and says that uranium's "tU" is written with no space. The Guide states what was seen where the interface is not as one would expect:
  the map can be rotated and tilted with Shift and the arrow keys and by two fingers dragged vertically, and "Reset
  view" undoes a rotation but not a tilt; a double-click over a country opens its page as well as zooming; "Skip map
  markers" sits just before the map and only "Skip to controls" is the first stop of the Tab order. Two behaviours that
  the Guide first stated as they were (one Escape in a Controls dropdown also closing the price explorer, and one Escape
  with the price board open closing the board and the explorer together) were corrected in the application, and the Guide
  now states the corrected order of Escape. A test checks that every control, dropdown,
  legend word, unit and key handler of the code has an entry (the key handlers it reads are in more forms since the
  last reading); it does not check that a sentence is still true. The
  Guide grew the scripts of the site by about 20 kB (588 to 608 kB), nearly all of it in the About window's script,
  which is loaded only when that window opens; the first screen and the Guide together grew them by about 23 kB (585 to
  608 kB), all but 1 kB of it in that script.
- **The Guide tried again on the assembled application.** Every entry of the keyboard, the map, the pages, Prices and
  History and the phone and the tablet (and the entries of the screen and of the Controls that speak of a key or the
  focus) was tried again at 1440 by 900, 820 by 1180 and 390 by 844 px, with touch on the phone, on the tree that holds
  both the accessibility work and the Guide. Four sentences were corrected, saying only what was seen: "Reset view"
  removes a rotation on a desktop screen and on a phone and left one on a tablet (corrected since, see below); Enter and
  Space on a passage marker open its page and move the map to the passage, and Space does not scroll the screen; the
  Tab order takes in the labels of the shares between the markers and the zoom buttons when the countries are coloured;
  the page focus (the sentence was rewritten for what holds). An entry on the status line was added to the Keyboard
  section (the acts that make it speak, what it never speaks for). The tests of the Guide now know the two files that
  handle keys for the status line and the focus, and the test that ties the status line's words to the legend reads
  them from the module that holds them. Four defects of the application came out; all four were corrected, so that the
  Guide's sentences are simpler: the status line speaks after a move back or forward in the history (the store notes the
  act before it applies the address); "Reset view" on a tablet returns a rotation to north (its centre is not the first
  view's exact centre: the first load fits the world with 88.8 px of bottom padding, before the legend has its final
  height, and a later "Reset view" uses 107.2 px; at 820 by 1180 px that is a latitude of 3.66 where the first view's is
  7.96); Escape returns the
  focus to the control that opened the page, the passage marker included (before, a page opened from a marker ended on
  the page body, or on the control that had opened an earlier page); and a view opened with Enter or Space takes the
  focus when it arrives, within twenty seconds, unless the focus has moved, a pointer has been pressed or the address
  has changed (before, only when it arrived within a second and a half: with the processor four times slower and 400 ms
  of latency, Prices opened with Space and History opened with either key never took it; they now do, after 1.6 to
  2.3 s, and a page opened from a passage marker takes it after 12.5 to 15.3 s).
- **The hand run of the Guide.** The tests show that every control, dropdown, legend word, unit and key handler has an
  entry; they do not show that a sentence is still true. `web/scripts/guide-run.cjs` is run by hand against a dev
  server before a release (GitHub's checks hold no browser; it is not part of `npm test`): it prints one line per Guide
  entry, what was done and what was seen, a line starting "!!" means that a sentence or the script's expectation no
  longer holds, and it exits 1 on such a line, on an entry that has no line or on a page error. It refuses every host
  but the dev server, writes nothing and reads the Guide from the dev server. It was first run on a tree without the
  accessibility work: 136 lines for 47 entries, 2 "!!" which were faults of the script's probes under load (a lane count
  read too early, a click that timed out on "Pause animation") and were corrected, and the groups that had failed were
  run again with none; there was no single run with every line green, and the full run took 52 minutes on a machine
  with a load average above 20. The same run found on that tree the legend byte for byte as it was recorded in 22
  states, the first twelve stops of the Tab order identical to those of the document before the item at three sizes,
  the five counts of the About tab equal to the Search's "Browse by kind" and to the files, nothing stored, the address
  unchanged by opening, switching and closing the window, and the reload guard reloading once and not twice. In the
  About window, "What the atlas is" starts 24 px from the top of the body (22 at 390 px) and "What it does not do" at 414
  px (538 at 390 px), where they started at 901 and 1,099 px (1,145 and 1,406 at 390 px) before the item. Three Guide
  sentences were corrected from what the run saw: the "Freight market now" row is just below the "Routes by vessel
  class" dropdown and not inside it; a double-click over a country also opens its page; the citation copied from a page
  ends with the date of access. It rests on Chromium only; no assistive technology was tried. Its documents: a bullet
  "The Guide" at the end of METHODOLOGY section 14, a clause in the README, a paragraph in the releasing steps of
  `docs/UPDATING.md`. The hand run on the assembled application, after the last correction of the Guide: its ten groups (the About
  window, the screen, the Controls, the legend in its 22 states, the map, the pages, Prices and History, the phone and the
  tablet, the keys with the Tab order, and the Escape key in 31 lines) were run one after the other, 142 lines in all,
  none starting with "!!"; the legend of the 22 states was equal to its recording. The Controls group first stopped on a
  "!!" because the script looked for the colour options as radio buttons, which they no longer are (they are buttons
  in a group, one pressed); the script was corrected and the group run again, and the Escape group was run again after
  the last edit of the application. No single run of the ten groups at once was made. The Escape cases changed where
  the application was corrected (three were rewritten, three added) and the other 25 gave the same Escape sequences as
  before (one differed only in where the focus stood before the first press).
  Nothing was stored, no request left the dev server, and the script saw no page error.
- **What was not built.** The audit's proposals of a first-visit tour, of a sentence such as "pick a commodity, or open
  Freight" and of a stored preference would need hint text or storage, and the atlas stores nothing in the browser; they
  were not built, and neither were a "?" button, a "?" key and a visit counter, which are questions.

### Small corrections of the twelfth release's texts and of the registry

- **Vessel-class statements.** The 17 statements of the vessel-class pages that rest on a Wikipedia article now state its
  facts in the atlas's own words and share no run of more than five words with the article or with the passage kept for
  them (they shared runs of 6 to 20 words in 17 places). A test holds it and compares with the saved articles where they
  are on the machine. The statements that rest on the Baltic Exchange's pages keep its facts with attribution (the
  owner's decision of 24 November).
- **Licence texts of the registry.** The two USGS entries quote the USGS's sentence with its address and the date it was
  read, and the nine EIA entries that said only "Public domain (US Government)" carry the EIA's statement, as the entry
  for the EIA's rules does. The USGS page itself was not read again on 2 December (its site refused the atlas's tool on
  its robots file, twice, and the atlas stopped): the text is the one this file recorded on 25 November, and it asks
  the owner to confirm it in a browser (see the questions). The USDA's entry keeps its short text.
- **Persian Gulf.** The note of the field of Safaniya (it is Safaniya's, not Ghawar's) now says "Persian Gulf", the
  name the map and the other texts use; a test keeps the other name out of the data and of the site's texts.
- **Tests and a note.** The tests of the yearly price series read their end years from the published files; a test holds
  that every tile of the price figure carries its source and its year; the Suezmax standard vessel's note reads
  "(Suezmax, read in November 2026)" and a test refuses a bare year in brackets in the vessel-class file;
  `docs/UPDATING.md` says what the freight build does when the cache no longer holds a quarter that a passage row names;
  a test holds that where the flows of the metallurgical coal page cite a source other than BACI, the description of
  the root document's Dataset names the exception wherever it names BACI.

### The map and the interface: six small defects

- **What the pointer reaches.** Under the pointer an icon or a passage marker now wins the click as it won the hover:
  a click on an icon that lies under a sea lane or a freight route used to open the line while the hover showed the
  icon (at the port icon of Sidi Kerir a click opened a wheat lane or a wheat route; it opens the port). Where a sea
  lane and a freight route overlap, the route, drawn on top whatever file arrives first, takes the hover and the
  click; before, which of the two answered depended on which of their files had arrived first. That the icon wins
  the click is a choice made without the owner (question 39 (f) stays open with that default).
- **The search above the drawers.** With the price drawer or the History bar open, the last rows of the search
  results were covered (16 of 97 sampled points of the list at 1440 by 900 px, 30 of 93 at 1,024 by 768 px); the top
  bar now lies above the drawers and no row is covered.
- **Passage markers on a wide tablet.** On a screen wider than the world at the lowest zoom (1,024 by 768 px) the
  markers of the Tsugaru and Torres straits were drawn on the other copy of the world after a page had been closed (the
  reviewer who read the fix found more of them displaced in the twelfth release after Japan, Australia or the United
  States had been closed, among them Lombok, Taiwan, Korea and Makassar, and none in this one). When the camera comes to rest, each passage marker is put back where a fresh load shows it: at its own longitude
  while that point is on screen, else on the copy nearest to the centre.
- **Two functions that nothing called** (they showed and hid the particle overlay) are removed with their tests.
- **Reduced motion in the Route finder.** On a phone the Route finder scrolls to its answer at once when the system
  asks for reduced motion.
- **One full stop.** Under a line of a country's lists, a note that ended with a full stop was followed by a second
  one before the table's warning ("confirms the destination.. Customs tonnage"); the two texts are now joined as the
  static pages join them (16 of the 2,724 lines of the country profiles that carry a note or a warning change, among them the Netherlands,
  Venezuela and India).
- **What the pointer cannot reach.** In the default view, 43 of the 50 lanes that are drawn cannot be hovered or opened
  from the map at any zoom, because a freight route lies on them: the route takes the hover and the click, as in the
  twelfth release in the usual order of arrival (a click on 16 lanes in that release opened none of them as a lane). The
  7 lanes that have a point of their own are coal from Indonesia to India, bauxite from Guinea to China, coal from
  Australia to India, LNG from Qatar to China, refined products from Singapore to Malaysia and LPG from the United
  States to Korea and from the United Arab Emirates to China. The other lanes are reached from the tables of the
  countries and the commodities and from the Search. Whether a lane should win where a route lies on it is question
  39 (f).

### Measured and not kept: the map engine after the panels

A package built the loading of the map engine after the panels, and proved it correct: on 13 deep links at 1440 by 900
px (and 7 at 390 by 844 and at 820 by 1180), with the engine arriving at once or held for 5 seconds, the camera at rest
was the same as in the twelfth release to 0.000 px, the lane and route counts and the markers were the same, and the
console showed no error. It was not kept. Measured on 2 December 2026 on the throttled connection (1.6 Mbit/s, 150
ms, a processor four times slower), three runs in turn at eight starting addresses, the first panel text came 0.8 to
1.4 s sooner, but the map canvas came 0.9 to 1.5 s later (the bound was 0.3 s) and, at the three starts other than
the default, the country shapes and the asset files up to 0.9 s later: the first view is limited by the connection
(about 1,000 kB in 30 requests at 200 kB/s), and the same bytes arrive in another order. The one variant that
spares the connection until the engine is in (not asking for the first view's data meanwhile) still delayed the canvas
by 1.1 s, because the application's own first requests, about 190 kB, share the pipe. Only a measure on the public
site, over HTTP/2, could say whether stream priorities change this; the local server speaks HTTP/1.1. The code
was not merged: it is held as a patch outside the repository, which applies cleanly to this tree. The site is therefore as the twelfth release has it: the map
before the panels. It was noticed on the way that a map chunk that fails to load stops the whole page, because the
script imports it statically; this is unchanged.

### Checks

- 2,488 unit tests (2,446 at the twelfth release; 118 skip without the raw downloads) and 933 web
  tests (504 at the twelfth release; 932 pass and 1 is skipped, as before), all passing without the raw downloads and with the variables a GitHub machine sets. The script of the site stands at 628 of its 700 kB (the map
  library apart: 1,054 kB), the styles at 177 kB, the pages at 3,808 of 4,300 kB with the largest file at
  32 of 40 kB, the data at 38,278 of 42,400 kB.
- Static pages: the validator of the pages, the size step, the data validators and the page tests pass as they are and
  with the variables a GitHub machine sets. The soft mode of a scheduled update was proved on a damaged copy of the data.
- On a frozen copy of the assembled state, served as GitHub Pages serves it (a missing file answers 404): the four check
  scripts of a release pass (19, 50, 25 and 29 checks), and so do the five browser suites and the browser check of
  sources and years (193 pages at two widths, every excused line matched). The copy is the state before the last edits
  of this record, which changed one clause of the release notes that the About window shows, the record itself and one
  test; the four scripts were run again on the final state.
- 345 pages were read, one in four of the commodity, country, passage, route, vessel-class, event and asset pages, none
  with an error or a missing value, and compared with the reading of the twelfth release: 223 read the same; 121 differ
  by what this release adds or corrects (the text of a chart for a screen reader and the table of the annual chart on
  the route, passage and port pages, the reworded note of the corridor share, the restated statements of two vessel
  classes, a doubled full stop removed on four country pages); one pairs two assets that share an identifier (the port
  and the refinery of Mina Al-Ahmadi), so its difference says nothing. The lane pages were read by the check of sources
  and years.
- A last independent reviewer read the two packages of corrections and this record on that frozen copy: the thirteen
  points are closed (the tablet's view is left as a limit), no credit is lost or added on the pages, the status line
  gives no partial count and the focus is not taken back from a visitor who moved it. It found one statement of this
  record and of the changelog that the application does not hold: a price result chosen with Enter in the Search was
  said to take the focus into the price drawer, where the drawer opens and the focus stays on the page body. The
  statement was removed and the behaviour is listed as a limit. Its three minor points: the wording on the yearly job's
  first reported change (corrected above), a test that no longer noticed an EIA entry that had lost its citation
  (tightened), and the EIA named twice in the closing line of one page (kept, and listed with the choices).
- **Published on 2 December 2026 at 15:08 UTC** (commit `439640f`; GitHub's checks and deployment green in ten
  minutes). On the public site the same four scripts pass (123 checks), and what only the public site can show was
  read (44 checks): the root document with scripts off carries the name, the sentences, the notice and its 85 links,
  with no sideways scroll at 390 px; with scripts on the first view makes one request for
  `data/freight/lanes-overview.json` and none for the ten lane files (30 requests in all); the sitemap lists 653
  addresses; the three lists and one page of each kind answer 200 under their own canonical address and load
  `pages.css`, and so do 33 other addresses of the sitemap taken evenly; the "Open on the map" link of a commodity, a
  passage, a route and a country page opens the same page in the atlas; the overview file, a page and `pages.css` are
  served compressed (gzip) with `cache-control: max-age=600`; an unknown address under the site answers 404 with the
  sentence of the page and a link to the site's root. The list of released route and lane ids was renewed from that
  commit (the same 168 generated routes and 3,792 main lanes of 71 groups).
- The same evening three test files were corrected on the public branch, and nothing else: they asserted the month in
  which the price series ended when they were written (the two estimated months of the Japanese LNG price, the count of
  values of the monthly copper series, a check of the digest that held only while the Dallas Fed's and the New York
  Fed's indices ran to the newest month), and one reminder on the BLS's freight index failed where it should warn in a
  scheduled update. At the first new month of the World Bank's workbook the weekly prices job would have committed the
  data, skipped the publication and opened an issue. A reviewer of the next release found it; the states the jobs leave
  (a new month, the month after, a new week of daily prices, the freight indicators ahead or behind) were built on a
  copy with the project's own builders, and the checks of GitHub were rehearsed on the corrected tests before the push.

## Twelfth release (2 December 2026): what changed

One point of the audit, C-111: a figure of the atlas shows its source and its year, and on the freight pages many
did not. A reading of every page of the ninth release had counted them: the closing line of 211 route pages, 54
source lines of the vessel-class pages and 24 of the passage pages carried no year, nor did the Distance and
Laden days tiles of the lane pages; five passage figures cited a news site that repeated the EIA; the statements
on canal limits and on what constrains a vessel class cited "ship-size and strait articles" in general. A design
was written and read by a critic before anything was built (five points had to change); ten packages then built
it one after the other in a separate working tree while the eleventh release was being finished, and one more
package closed three known limits of the eleventh release.

The whole release was then read by five independent reviewers on frozen copies. None found a wrong figure:
every cell of the EIA's table and the 33 quotations of the passage blocks were compared with the saved pages, and
the lane files equal those of the eleventh release apart from one new field. They found seven important points
and about thirty minor ones. The important ones: the page of a ship manager shows "Updated 22. Feb 2024" and had
been treated as a page without a date; the statements on the Panama Canal gave as the width of the locks the
greatest width allowed to a ship; one sentence said that the Atlas compares a Q-Max with the Suez Canal's limit,
which no code does; the registry's licence text for the Panama Canal Authority's release ignored the terms that
METHODOLOGY quotes; the closing line of one route printed the day a ship arrived as the date of a page about its
departure; the "Routes served" rows of the vessel-class pages still printed distances without a source and a
year; and four vessel-class pages still printed a source line without a year while this file said that none was
left. Five packages corrected these and the minor points, and two reviewers then read the corrections on a new
frozen copy. Every point of the first reading was closed. They found five wordings that the corrections
themselves had brought and a few minor points: the new summaries of the passage pages reproduced sentences of
Wikipedia's articles; three vessel-class pages repeated a phrase of the Panama Canal Authority's release, of
which the registry said that no text is copied; a sentence of METHODOLOGY said that the owner had decided a
rule that is the atlas's; a note called a figure of the EIA "its own" where the EIA's page cites two outside
sources for it; and the changelog announced a change of "Copy citation" that had not happened. One last package
corrected them, and a last reader checked it: every point was closed, and what it found (two lines of the
changelog that said more than the pages show, one sentence on the depth of the Strait of Dover that had lost
its range, two tests to tighten) was corrected before publication.

### Distances and laden days say where they come from

- The registry entry of the sea-route network (`eurostat-searoute`) carries the version of the routing library
  the build used and the date its changelog gives for that version (1.6.0, 15 March 2026), written by
  `pipeline/freight/build_freight.py` from the installed library (`pipeline/freight/routing_edition.py`); the
  library states no date for the network itself. A version is never written beside a date that is not its own.
  The routing code and the route caches are untouched.
- On a lane or a route page the Distance tile reads "Atlas estimate · SeaRoute 1.6.0 · 2026" and the Laden days
  tile "at 12 kn · Atlas assumption · 2026" (the speed of the class and the year it was set), both read from the
  registry and from the class's record, none typed. The same edition is named in the alternative-routing box,
  under the lane table of a commodity page, under the "Routes served" rows of a vessel-class page and the lists
  of distances of the lane and route pages ("Distances: Atlas estimate · SeaRoute 1.6.0 · 2026"), in the Route
  finder (whose closing line gives the distances and the days each their own source and year) and in the hover
  labels of the map; the lane CSV has a new last column `distance_source` and, for a row with a distance, the
  licence text of the network.
- The Method tab and METHODOLOGY section 3 say what that year is (the date of the library's changelog, not a
  year of survey) and quote the library's own sentence "Not for routing purposes!...": the distances and the days
  are schematic and are not a transit time. METHODOLOGY also says that 12 kn is the speed of the two classes that
  have no speed of their own (chemical tankers, mid-size gas carriers).

### Route pages, ports and route notes

- The route pages without a Baltic definition (211 when the work was done; the yearly build changes their number)
  close with a year or a date: the customs year of the corridor's flows, the routing edition for two routes
  written by hand without a flow year, and, for the route whose source is a news item (the first shipment from
  Simandou), the date that the page itself carries, 3 December 2025: the page was read on 1 December 2026 (its
  robots file first: two requests) after a reviewer saw that the line printed the day of the ship's arrival.
- A lane page and the Route finder say once "Port pages read in November 2026" where at least one port names a
  page (`portsRead` in the header of every lane file), under the "Sea via" sentence on the six lanes whose only
  page is a transit port's. The ports with "no source page yet" are unchanged.
- Typed figures left the route notes (">100 Mt/yr", "400,000 dwt", "82 kdwt" in five Panamax notes, then, after
  the reading, draughts, a temperature and durations in eight notes); a test refuses in a hand-written note a
  rate, a flow, a draught, a temperature or a duration, and a size that the route's data do not hold.
- The package had run the lane builder in a tree without the raw downloads, which that builder reads quietly:
  seven files came out without the check notes it writes from the USDA and USGS files. They were rebuilt with the
  raw downloads; the lane files then equal those of the eleventh release apart from the new field.

### Passage pages

- The flows that cited "via Rigzone" are the EIA's own Table 2 (Global Energy Security Data, supplement of
  16 November 2026), read by hand by `pipeline/freight/read_eia_security.py`; the tracked cache keeps only the 13
  cells that the pages and the events use. Two values changed with the source: Hormuz in the second quarter of
  2026, 5.1 million barrels a day (4.9 before), and the Cape of Good Hope, 9.5 (9.4). After the reading the third
  quarter of 2026 was added to the four passages that showed the second (Hormuz 9.1, Suez with the SUMED pipeline
  7.1, Bab el-Mandeb 6.3, the Cape of Good Hope 8.7 million barrels a day), so that the quarter tagged "latest"
  is the latest of the table. The script has not been run against the site (the page had been saved on
  25 November); nothing is scheduled; the monthly watcher of releases follows the page.
- The ten "Physical limits" blocks print each page they rest on, linked at its own address, with the date the
  page carries (the EIA's chokepoints page: updated 3 March 2026; the Panama Canal Authority's release of
  14 June 2021, which gives the draught of 15.24 m in the Neopanamax locks) or the month it was read (Wikipedia
  articles: November or December 2026). Sentences that no page read supports are gone, among them the
  instruction "Check Suez Canal Authority for current limits"; the notes of the alternatives carry their pages,
  and the note of Hormuz says that the two capacity figures are different things (each pipeline's stated
  capacity; the EIA's own figure for the two together). Five Wikipedia articles were read on 1 December (five
  requests, one at a time).
- The opening summary of 16 of the 30 passage pages was rewritten from what the saved pages say (the EIA's
  chokepoints page in its own sentences; Wikipedia's articles restated in the atlas's words), with those pages
  printed under it; statements that no page read holds are gone, and three passages say only that IMF PortWatch
  counts them. On the passage pages a test refuses a text that shares a run of more than five words with the
  passage of the Wikipedia article quoted for it, and with the saved article where it is on the machine.

### Vessel-class pages

- 22 figures whose page carries no date read "read 2026" in place of a bare "2026" (nine size bands, eight
  typical sizes, five standard vessels), and the source line under them "read November 2026": among them the
  nine records of the Baltic Exchange's pages, whose saved copies show no date. The page of a ship manager
  (Wilhelmsen) shows its own date: its two size bands print 2024.
- The statements of the Constraints and Canals blocks each name the page they rest on, linked and dated, or say
  that they are an Atlas rule; four constraints were removed because no page read holds them; the statements on
  the Panama Canal speak of the greatest width, beam and draught of a ship, as the pages do, and a sentence
  labelled "Atlas rules" says only what the routing applies to the class. No source line of the 20 pages is
  without a year (54 at the ninth release). The Panama Canal Authority's release was read on 1 December (its
  robots file first: two requests); the registry quotes the terms of use of its site.

### The guard

- `web/scripts/validate-data.mjs` refuses a figure whose year is missing, "undated" or "n/a", an Atlas figure
  with neither a note nor a basis, and a registry date that is not a real day.
- A scan of the views, run with the web tests, refuses a tile or a source line without a source and a year (an
  attribute that is present and empty counts as missing) and a distance printed outside a block that names the
  routing edition; `web/scripts/provenance-allow.json` lists what is excused, each with its reason, and a stale
  entry fails.
- `web/scripts/check-provenance.mjs` reads the rendered pages in a browser (193 pages at two widths: one lane
  per customs group, 54 routes, every vessel class and passage, a commodity page of each family), run by hand
  before a release: it finds no page of the release without a source and a year outside the excused list, and
  it fails on the eleventh release and on the tenth (1,649 failures over 191 pages when the check was written).
  A number followed by a unit ("1850 nm") or the word "read" alone does not count as a year.

### Three known limits of the eleventh release closed

- The description of the "Physical flows" switch and the "Trade flows between countries" line of the Data
  freshness tab named customs data for every flow: both now say that the flows of metallurgical coal come from
  the EIA and the Queensland Government.
- The page of the platinum-group metals asked for a file of yearly tables that does not exist: the catalogue now
  says which commodities have one (the word `history`, written by the builder that writes the files), and the
  page asks only then.
- The test of the routes beside the products pipeline no longer requires of a corridor that the yearly build
  draws anything but to come near the line at one of its own ends; METHODOLOGY section 16 says the same.

### Checks

- 2,446 unit tests (2,252 at the eleventh release; 118 skip without the raw downloads) and 504 web tests
  (410), all passing without the raw downloads and with the variables a GitHub machine sets; the checks of GitHub
  rehearsed on a fresh clone. The script of the site stands at 584 of its 600 kB (the map library apart:
  1,054 kB), the styles at 176 kB, the data at 38,167 of 42,400 kB.
- On a frozen copy of the final state, served as GitHub Pages serves it (a missing file answers 404): the four
  check scripts of a release pass (19, 50, 25 and 29 checks: the first view and the main pages, the pages of the
  earlier releases, the freight-market page, the port blocks), and so do the five browser suites and the
  browser check of sources and years (193 pages at two widths, every excused line matched).
- 1,780 pages were read (every commodity, country, passage, route, vessel-class and event page, 402 lane pages
  and 655 asset pages; the passage and vessel-class pages and the two route pages that the last corrections
  changed were read again on the final copy) and the 1,396 that the reading of the eleventh release also holds
  were compared with it. The 240 country pages, the 271 asset pages, 79 of the 80 event pages, 14 of the 30 passage
  pages and 7 of the 51 commodity pages read the same. The others differ by what this release adds or
  rewrites: one line that names the routing edition under the lane table of 44 commodity pages; the tiles, the
  ports line and the closing lines of the 402 lane pages and the 301 route pages; the dates and the statements
  of the 20 vessel-class pages; the summaries, the limits and the rows of the third quarter on 16 passage pages;
  the date of the EIA's table on one event page.
- **Published on 2 December 2026 at 00:06 UTC** (commit `bde4520`; GitHub's checks and deployment green in ten
  minutes). On the public site the same four scripts pass (123 checks), and the page of the platinum-group
  metals makes no failed request.

## Eleventh release (1 December 2026): what changed

The map itself and the screens it is read on. The audit found the map bare (points M-099, M-107 and M-108: no
name on it, no scale, a phone that opened on a cut world, a camera that ignored the system's reduced-motion
setting), found no statement of which boundaries it draws (C-103), found that a tablet got the phone's layout
(M-104) and that several codes rested on colour alone (M-106). Four designs were written and read by critics
before anything was built; the work was then built in a separate working tree while the tenth release was being
corrected, and merged after it.

The map work (eight packages) was read by four reviewers on a frozen copy: four important defects (the "Reset
view" button did nothing once a passage page had been opened; at the first view of a phone the ocean names at the
left edge were cut into fragments; two sentences of the texts said of Natural Earth's page and files what they
do not say) and twenty-four minor or older points. Two packages corrected them. The boundaries work (two
packages) was read by one reviewer: four important defects, all in the words (among them: the notice said that Natural Earth
keeps disputed areas "inside the country that claims them", which is false for Crimea and eight other areas; the
table read as the whole of Natural Earth's layer and listed 26 of its 99 areas; a wrong cause given for a point
that falls outside every shape) and two minor ones. One package corrected them.

The whole release (those corrections, the tablet layout, the colour cues and seven older defects) was then
merged with the tenth release and read by seven independent reviewers on frozen copies: ten important defects and
about thirty minor or older points. The important ones: the notice on boundaries still said of every disputed
area what is true of some; its sentence on customs codes spoke of every trade figure; a click on the scale bar
selected the country under it; an ocean name was half hidden by a panel; the country names were drawn over the
overland flows; on a tablet the open page covered the search results; the fold of the controls ignored a change of
layout; the colour test said that a pipeline is on land, which nine of the 31 are not; the yearly PortWatch
volumes had two readings on the site; two tests were tied to files that the weekly job rewrites. Four packages
corrected them and most of the minor points, and four reviewers then read the corrections on a new frozen copy.
Two of them found nothing that blocks (the tablet layout and the colours). The others found four important
points: the sentence of the Method tab on customs codes was still false for the 63 flows of metallurgical coal,
which come from the EIA and the Queensland Government; a page opened on the Freight tab drew the sea lanes under
the icons and the names, where the tenth release draws them above; a test compared the size in bytes that
METHODOLOGY gives for the passage file with the file itself, whose headline figures the weekly job rewrites (the
same test is in the tenth release); another demanded that the full years of a passage have no gap, which a
revision of PortWatch's table can open. Two last packages corrected these and the minor points: the sentence
names the exception and a test recounts it; the lanes and routes are put back on top when the icons are added;
the two tests assert only what every weekly state allows; and the yearly build stops, with the previous files
kept, rather than publish a passage without its cap when PortWatch's table lacks the year of the estimates.

Three reviewers then read that final candidate (the two last packages, the last corrections of the company
figures, their merge into the release); each concluded that it could be published. Together they found two
important points and about fifteen minor or older ones: the first bullet of the Method tab still said that every
trade flow comes from CEPII BACI, one screen above the corrected sentence; and a new test counted exactly the
routes that end beside the products pipeline at Houston, five of which are corridors that the yearly build
redraws (a second test counted the Container routes, all four of them such corridors). Two small packages
corrected these and the minor points. One reader then checked those two packages: a product miswritten in a note
(8,077.7 for 8,077.5 t; the figure shown was right) was corrected, and two minor points are left for the next
release (see "Known limits").

### Names on the map

- **Countries**: 239 names, Natural Earth's except where the atlas writes the name itself, in four size classes
  by the area of the country's box (above 300 square degrees: 21 names, shown at every zoom; above 40: 65 names,
  from zoom 2.0; above 6: 62, from zoom 3.2; the 91 others from zoom 4.4).
- **Oceans, seas, bays and gulfs**: 68 names from Natural Earth's marine areas at 1:50m (version 5.1.0, read on
  25 November 2026), in capitals: the 7 oceans at every zoom, 22 names from zoom 1.8, 28 from zoom 3.0, 11 from
  zoom 4.2. Straits and channels are not named: the atlas draws its passages as markers.
- **Ports and other point assets**: the 626 point assets are named to the right of their icon from zoom 4.2.
  Pipelines are not named. Every icon is drawn at every zoom, as before: a name that would overlap another is
  left out at that zoom, never an icon.
- The names are drawn under the flows and the icons, in Inter Medium, from a glyph file that the site serves
  itself (45 kB, with the font's licence beside it): no outside host is asked. They take no click and no hover.
  A country name wins a collision with an asset name. With a colouring on, the country names are white with a
  wider halo (navy with a white halo since the seventeenth release).
  An ocean name or a name of the largest class of countries is left out, not cut, when it would
  cross an edge of the screen or when a panel would cover part of it, while the map is at rest; names of the
  smaller classes can be cut by an edge or half hidden by a panel.
- The About window credits the lettering (Inter, SIL Open Font License 1.1) and the place names (Natural Earth);
  `NOTICE.md` quotes Natural Earth's terms and `THIRD-PARTY-NOTICES.md` carries the font's licence.

### First view, "Reset view", scale bar, particles

- **A phone opens on the whole trading world**: the frame from 125 degrees west to 150 degrees east and from 45
  degrees south to 65 degrees north is in view at load (at 390 by 844 px the longitudes in view were 70.7 west
  to 95.7 east, so the Americas and East Asia were cut). The lowest zoom follows the width of the screen; a
  desktop's first view did not move (checked to the pixel at six sizes). Below zoom 0.5 the icons are drawn
  smaller, none is hidden.
- **"Reset view"**, a button under the zoom buttons: back to the first view, with the open page left open and
  the address unchanged. The view is clear of the open page where the lowest zoom of the map allows it (on a
  desktop window about 1,200 to 1,300 px wide the frame is wider than the free area and part of it lies under
  the page). Closing a passage page also returns to the first view now: it did not on
  the published site, because the flight to a passage left its padding on the camera.
- A resize fits the first view again while the camera is where the atlas put it, so a phone turned on its side
  and back opens on its first view again; once the visitor or a page moved the map, a resize leaves it.
- **A scale bar in nautical miles** from zoom 4 (below, a length on a world map means little). It is a control
  like the zoom buttons: it takes the pointer.
- **Particles on both sides of the Pacific**: they are drawn on every copy of the world that is in view (245 of
  the 3,792 main lanes and 27 of the 341 route lines, 301 routes and 40 alternative paths, cross the 180th
  meridian).
- **Reduced motion**: with the system's setting on, the camera moves in one step instead of flying and the
  particles stand still.

### Boundaries and territories

- The About window, the README and METHODOLOGY (section 15) carry one notice, the same words in the three
  places: the map draws Natural Earth's default view of the countries (version 5.1.1); Natural Earth does not
  apply one rule to every disputed or self-administered territory: it draws some as shapes of their own and
  keeps others inside the shape of a country, for most of them the country that claims them or the country that
  administers them, and some lie in no shape of the map; the atlas takes no position on the status of any
  territory. Nothing on the map changed: no tint, no claim line.
- METHODOLOGY lists every area of Natural Earth's layer of breakaway and disputed areas (99), each with Natural
  Earth's own note and the shape of the map that holds a point inside it; tests keep the table, the notice and
  the map in line. It also says that the shapes are Natural Earth's 1:50m shapes simplified by the atlas, and
  names the six tested points that the map holds in another shape than Natural Earth's own 1:50m file does.

### Tablets

- From 761 to 1,024 px wide and at least 501 px tall, the controls are a column of 276 px at the left and a page
  is a column of 350 to 372 px at the right, one at a time: opening a page folds the controls into their
  Controls button, closing it gives them back unless the visitor had folded them by hand, and the fold is decided
  again when the screen changes layout (a rotation, a resize). The legend lies along
  the bottom; the price drawer and the History bar sit right of the controls column. The phone layout (up to
  760 px wide, and any screen up to 1,024 px wide that is 500 px tall or less) and the desktop layout (1,025 px
  and wider) did not move (rectangles compared to the pixel).
- The camera of a tablet: a passage page frames the passage clear of the page; the first view of a portrait
  tablet, where the frame is wider than the free area, is centred on 12.5 degrees east, the middle longitude of the
  frame, and 10 degrees north (Europe, Africa, the Middle East and India in view); "Reset view" and the closing
  of a page give that view again, to within about 20 px of the view at load at 768 and 820 px wide (the legend
  is still taking its height when the first view is set). Under a touch
  screen the folded Controls button is 34 px tall.

### Colours, and cues that do not rest on colour

- **One module** holds every colour that carries a meaning (the families, the vessel segments, the statuses, the
  pipelines, the kinds of event, the chart series, the surfaces of the map), and a test fails when such a colour
  is typed anywhere else. No colour changed.
- **The legend's five status keys** are drawn as the map draws them, by the same function: Damaged a ring with a
  badge holding "!", Idle a ring with a badge holding two bars, Closed a ring with a badge holding a cross, Under
  construction a dashed ring, Planned a dotted ring.
- **A dash pattern for each vessel class on the freight routes**: Dry bulk long dashes, Tankers dash and dot, Gas
  carriers dots, Container sparse dashes. The selected route and every lane stay solid or keep the dash they
  had. The legend and the route and vessel-class pages show the same pattern beside the class's name. The audit's
  pairs (an Energy lane and a Tankers route, a Metals lane and a Dry bulk route, one hue each) are now told
  apart where a route is drawn alone, in the legend and on the pages; they are not on the trunk of the densest
  corridor (from Hormuz to Bab el-Mandeb at zoom 3.6), where routes of several classes lie on each other under
  the glow and the particles. Longer dashes were tried and did not help.
- **The Container series** of the weekly charts of the passages and of the ports has a dashed edge, and its dot
  in the readout is a short dashed line: with Dry bulk it is one colour for a deuteranope.
- **A test of the colours that share a screen**: their distance for unsimulated vision and under three simulated
  colour-vision deficiencies, with a second cue required (a dash, a glyph, a label, the place) for every pair
  under the thresholds, and the contrast of every data colour on the land and on the ocean. Nine of the 31
  pipelines of the data lie at sea, so a route and a gas pipeline are told apart by their dash, not by their
  place. METHODOLOGY (section
  16) gives the method, the thresholds, the pairs that stay close and what is not done: no alternative palette
  (it would be a setting to remember, and the site stores nothing), no new hue, the land and the outline of the
  countries as they were.

### Seven older defects

- **The yearly PortWatch volumes** that the passage pages print and compare the atlas's tonnages with have one
  reading on every machine. They depended on whether the building machine held PortWatch's daily table, so the
  next yearly run on GitHub would have moved them. The sums of the daily values, by ship type and for each full
  year, are now kept in the weekly files themselves (written by the weekly job, which reads the whole table),
  and the estimates, the checks and the passage pages read them there. No published figure moves.
- **A file of recorded lanes for every passage**: the pages of the ten passages without recorded lanes no longer
  ask for a file that does not exist and no longer download the whole table (1.8 MB) for nothing.
- **An unknown board** in the address shows "This board is not in the atlas catalogue." and no longer the heading
  of the status board.
- **The test of the PortWatch pace** no longer fails when the table grows: the texts give the rule (a page of
  2,000 rows at a time) and a dated count, and the test checks the rule.
- **The digest of the freight market**: its builder and its proof on the web side now refuse the same values (a
  weekly value with more decimals than the weekly files carry).
- Two points were checked and needed no change: the address that "Report an error" builds is not encoded twice
  (the form shows the address as the address bar has it); the port page of Seria is right (the crawl that flagged
  it tested for the word "Loading", which its World Port Index entry, "Seria Oil Loading Terminal", contains).

### Company figures read from annual reports filed with the SEC

- **25 company entries gained a figure** with its year, its basis and a link to the filing: the latest annual report
  of 37 companies was read on sec.gov (fiscal year 2025; fiscal year 2026 for BHP, CHS and Starbucks, whose year
  ends in June, August and September). Energy and shipping: the crude oil production of Chevron
  and ConocoPhillips, the refining capacity of Marathon Petroleum, Valero and Phillips 66, LNG at Cheniere and
  TotalEnergies, the gas of Expand Energy and EQT, the metallurgical coal of Alpha and Peabody, the fleets of
  CMB.TECH (dry bulk; tankers), Scorpio Tankers, Teekay and Navigator Gas. Metals and agriculture: the iron ore
  and the steel of Cleveland-Cliffs, Teck's lead, ADM's corn, the potash of Mosaic, Intrepid Potash and ICL, ICL's
  phosphate, Nutrien's urea. Nine more entries had their line of text corrected from the filing (Enterprise,
  Targa, Peabody's thermal coal, Kinder Morgan, Golar LNG, four of ADM). 120 of the 435 company entries now carry
  a figure (95 before); 315 have none: most of those companies file nothing with the SEC (state, private and
  foreign-listed companies), and where a report gives a figure only for several commodities together, or in a
  unit that it does not define, no figure was written.
- **How the SEC is read.** One program, `pipeline/companies/sec_get.py`, is the only one that talks to sec.gov:
  named documents only (no search, no crawl), one request at a time, a pause of at least 3 seconds counted from
  the end of the previous answer, the robots file honoured (only a 404 or a 410 means that there is none), no
  redirect followed, a stop for good at the first refusal, a budget of requests, and a contact address in the
  request's header, as the SEC asks of automated tools: the owner agreed on 24 November that the owner's address goes to
  the SEC and to nobody else; it is read from an environment variable and stands in no file. 83 requests were
  made in all, on 26 and 29 November 2026; none was refused. The program is run by hand and by no scheduled job.
  The registry quotes what sec.gov says of reuse.
- **Read twice.** A reviewer read the first set against the saved filings: three important defects (the program
  would have followed a redirect with the contact in its header; the fleets of Scorpio Tankers and Teekay, counted
  in March 2026, carried the year 2025; Golar LNG, which sold its last carrier in 2025, was still listed among
  the gas-carrier owners) and eleven minor or older points. A package corrected them. A second reviewer then read
  the second set and those corrections: no important defect, eight minor points (a segment not named, a
  conversion that showed more figures than the filing's table, a sales line not said to be one, a ship class
  missing, two failures that the program did not handle), corrected by a last package. A third reader checked that
  package and the merge on the final candidate: six minor points (three older figures that showed more figures
  than their filing states, a stale count, the wording of two rules), corrected too.

### Checks

- 2,252 unit tests (2,121 at the tenth release; 118 skip without the raw downloads) and 410 web tests (207), all passing without the raw
  downloads and with the variables a GitHub machine sets; the checks of GitHub rehearsed on a fresh clone. The
  script of the site stands at 578 of its 600 kB (the map library apart: 1,054 kB), the styles at 175 kB, the
  lettering of the map at 51 of its 60 kB, the data at 38,127 of 42,400 kB.
- On a frozen copy of the final state, served as GitHub Pages serves it (a missing file answers 404): the four
  check scripts (19, 50, 25 and 29 checks) and the five browser suites pass; 1,396 pages (every commodity,
  country, passage, route, vessel class, event and asset page, and 402 lane pages) were read and compared with the
  tenth release: 1,386 read the same, and the ten that differ do so through the company entries (the LNG page, the
  pages of Belgium, Bermuda, Canada and the United States, five tanker class pages).
- **Published on 1 December 2026 at 12:55 UTC** (commit `d6548c4`; GitHub's checks and deployment green in ten
  minutes). On the public site the same four scripts pass (123 checks), and a page opened on the Freight tab makes
  no failed request.

## Tenth release (26 November 2026): what changed

One addition of wave 6 (audit point A-028): a page that says what the atlas can say of the freight market today,
from data that are free and may be republished. Its design was read by a critic before anything was built (five
points of the critique changed it, the largest: the USDA's weekly count of grain vessels was wrongly said to
have no permission of reuse, see below). Four packages built it in one chain. Three independent reviewers then
read the candidate on a frozen copy. They found nothing wrong in the workflow or in the registry, two minor
points in the digest step of the weekly job (a series too short to be ranked stopped the digest; a series that
lags dated it without a word), three important defects on the page and in its texts (a test that would have held
back the weekly republication of the site whenever the digest step kept the file of the week before; the change
of the cargo in per cent computed on rounded figures, up to 0.2 point off; the rule that ranks the passages
described wrongly) and thirteen other points, one of them older than this release. Two packages corrected
seventeen of the eighteen; the older one (an unknown board id shows the heading of the status board, and the
address that "Report an error" builds encodes a colon twice) was left for a later package (the eleventh
release: the first is corrected, the second was checked and is not a defect).

A fourth reviewer then verified the corrections on a new frozen copy. The figures, the words and the digest of
changes held; three more important defects and nine minor points were found. Two of the three were of the same
kind as the first: checks that would have failed, and so held back a week's republication, on states that the
weekly job can really leave (a passage with no transit at all in the window, which a full closure of the Strait
of Hormuz would give; one series a week behind the others). The third was a contradiction between two tabs of the
About window on what "Atlas estimate" marks. A third package corrected the twelve points and proved the checks on
seventeen states built on copies by the builder itself; on the way it found two more tests of the same kind, in
the tests of the update jobs, which would have failed after the next weekly run. The checks also skip the
comparison when the digest's own step failed at its last run. A last reader verified these corrections on a
third frozen copy, built its own states (twenty and more, among them a year of zeros and files with a later week)
and found no defect in them: "ready to publish". It left four points: the opening of METHODOLOGY still said that
every figure the atlas computes is labelled "Atlas estimate" (corrected before publication); an older test of the
PortWatch pace compares a text with the size of the table and will fail when the table passes 82,000 rows, about
seven weekly runs from now; the web rebuild of the digest stops on a weekly value with more decimals than the
weekly files carry, where the builder would accept it; a digest dated after one weekly file fails the checks by
design. The last three are listed under the known limits and go into the next package.

### The page "Freight market now"

- It opens from one new row under "Routes by vessel class", while the Freight view is open
  (`#f=freight&sel=board:freight-now`). The Freight dropdown and "Routes by vessel class" are unchanged.
- **Two lists, tankers and dry bulk carriers**, each of five passages: the vessels that crossed the passage and
  PortWatch's estimate of their cargo over the last four complete weeks (28 days, to 22 November 2026 today)
  against the same four weeks a year earlier, with the change in per cent. The change is computed by the builder
  on the sums before any rounding and stored in the file; the page prints it and computes none. Today: tankers at the Strait of Hormuz, 22
  transits against 1,211 (down 98.2%); at the Luzon Strait, 953 against 566 (up 68.4%); dry bulk carriers at the
  Bohai Strait, 2,373 against 2,750 (down 13.7%). The figures are totals over the 28 days, the scale of the
  status board of the passages.
- The five passages of each list are those with the most estimated cargo of the ship type over the 52 weeks that
  end a year before the window: a rule of the atlas, not of PortWatch, ranked a year back so that a collapse this
  year (Hormuz) does not remove the passage that explains the market. A ship that crosses several passages is
  counted at each: the rows are not added and there is no world total.
- **Two indicators, neither a freight rate**, read from the price files the site already has: the Dallas Fed's
  index of global real economic activity (43.29% deviation from trend in October 2026; no change in percent is
  printed for a deviation from a trend) and the BLS producer price index of deep-sea freight, labelled for what it measures, the prices
  US-based deep-sea carriers receive (572.97 in October 2026, up 36.2% on the year). Each opens in the price drawer.
- **Five links, no value shown**: the Baltic Exchange's indices, the Shanghai Shipping Exchange's two indices of
  freight into China, and the USDA Agricultural Marketing Service's weekly count of grain vessels (its table "Weekly port
  region grain ocean vessel activity": the Gulf, the Pacific Northwest and Vancouver, B.C.) and grain ocean rates.
- What the page does not show, and says so: no freight rate, no Baltic value, no figure for gas carriers.
  The description of PortWatch's passage data that the atlas read lists five ship classes (container, dry bulk,
  general cargo, ro-ro and tanker) and does not say what each holds, so the atlas cannot say whether gas carriers
  are in its tanker class.
- When the digest cannot be read, one muted line replaces the two lists and the rest of the page stays.

### The digest and the weekly job

- The figures of the two lists are in one small file (`data/freight/market-now.json`, about 1 kB), built by
  `pipeline/freight/build_market_now.py` from the weekly passage files already in the repository: no request to
  PortWatch or to anyone. Weeks are taken by their dates, not by their position in a file, and a file with a
  week missing is refused.
- It is a build step of the weekly PortWatch job, after the alert banners and before the digest of changes. A
  series too short to be ranked (a passage mapped lately) is left out of the ranking and named in the output; a
  series that ends later than the others is said in the output and in the status record. A refusal (a series that does not hold together, fewer
  than five passages, a date earlier than the stored one, a value that is not a number) keeps the previous file,
  is recorded, and cannot turn the job red; an issue opens after three failed runs in a row, as for a weekly
  source. The validator checks the shape of the file only, so that no rule of the validator can refuse a
  digest that the builder can write.
- The checks that run before the site is republished compare the digest with the weekly files at the digest's
  own date, and skip, with the reason, when the builder would refuse a weekly file, when a file no longer holds
  the digest's window, or when the record of the step says that it failed at its last run: a digest that the step
  kept from the week before no longer holds back the week's republication. A digest dated later than the weekly
  files, or a row that differs from a recount while the step's last run succeeded, still fails. The rule behind
  it, written in the tests: a check that starts from the published state may assert only what holds for every
  state the weekly job can leave. It was proved on seventeen such states built on copies by the builder (a passage
  with no transit, nothing a year earlier, a cargo under 0.05 Mt, one series a week behind, every series ahead of
  a kept digest, a series too short to be ranked, a changed ranking, a status file as weekly runs leave it).

### Texts and terms

- METHODOLOGY (section 5) states every rule of the digest and of the page; `NOTICE.md` says what the page takes
  from IMF PortWatch (no new request; the transformation stated) and what it only links to.
- Two publishers enter the registry as links only, with the sentences read on their pages on 25 November 2026:
  the Shanghai Shipping Exchange (its pages say "All Rights Reserved" and state no licence) and the USDA
  Agricultural Marketing Service. The AMS says of its web site: "Information presented on the AMS web site is
  considered public information and may be distributed or copied. Use of appropriate byline/photo/image credits
  is requested." The design had concluded that no page allowed reuse; the critic found this page. The weekly
  count of grain vessels is also published as a file on that web site: a later release can show it, credited, from
  there. The grain ocean rates stay a link: the AMS credits them to a private firm.
- The registry entry of the Dallas Fed's index now starts with the Bank's name, so that "Copy citation", the
  source lines and the About window credit the Bank (its terms ask for the credit) without printing it twice. The
  head of `DATA_SOURCES.md` says that the two link-only entries show no value; that table and the Sources tab of
  the About window no longer repeat a publisher under a name that starts with it (nine entries). The About window says that sums
  and ratios of one source's own published figures are not labelled "Atlas estimate": they keep the source's
  credit and say "data adapted" (its Method tab and its Sources tab say the same; the Sources tab reads "Every
  figure the atlas shows comes from a free, public source" and counts the publishers that are only linked).
- The weekly digest of changes and its feed follow a source renamed in the registry: the names they had stored
  on 25 November (the Dallas Fed's index, and the EIA's spot prices, renamed at the ninth release after the
  prices job had run) are written again as the registry names them, by the script of the digest itself. The
  script follows a name from one run to the next and, for a job that runs in between (it happened on the night
  of the release), a short list of former names kept in the script; a test fails while a stored line starts with
  a name the registry no longer holds.
- Two older sentences of METHODOLOGY said more than the atlas had read ("no freight rate ... is both free and
  republishable"; several publishers' values called "proprietary"): they now say what the atlas read.

### GitHub started the scheduled runs by itself, hours late

- The two weekly jobs of Wednesday 25 November were started by GitHub's own schedule in the night that followed:
  the PortWatch job (set for 19:17 UTC) at 02:11 UTC on 26 November, about seven hours late, and the prices job
  (set for 21:43 UTC) at 03:46 UTC, about six hours late. Both ended green and committed to `main`; they are the
  first runs that GitHub has started by itself in this repository. The jobs started by hand on the evening of
  the 25th had already brought the data, so these two changed no data file, only the status files and the digest
  of changes.
- The PortWatch run was the first to carry the weekly step of the port series on GitHub: it checked the 163
  ports, found no week to add and ended in about eight minutes. The step of the freight market digest is not in
  that run (it enters `main` with this release) and will run for the first time with the next weekly run.
- These two commits were merged into the release before publication, and the digest of changes was rebuilt on
  top of them.

### Checks

- 2,121 unit tests (2,018 at the ninth release) and 207 web tests (165), all passing without the raw downloads
  and with the variables a GitHub machine sets; a second run of every builder changes no file; the checks of
  GitHub rehearsed on a fresh clone, a last time on the commit that holds the two scheduled runs of the night
  (the browser checks were run again on a frozen copy of that commit: 123 checks and the five older suites).
  The script of the site stands at 562 of its 600 kB (the page is a separate piece of 9 kB, loaded when it is
  opened).
- Published on 26 November 2026 at 06:25 UTC (commit `82a909b`): the checks and the deployment ran green on
  GitHub in nine minutes at the first push, then the 104 targeted checks and 19 general ones passed on the
  public site. The list of released route and lane ids was renewed from that commit (the same 168 generated
  routes and 3,792 main lanes).

## Ninth release (25 November 2026): what changed

Weekly traffic per port from IMF PortWatch (audit point A-036): the series are on the port pages and the weekly
job reads them. The groundwork was in the eighth release; three packages built the rest (the block of the port
pages, the weekly step of the job, the method text and the credits), and reviewers read a frozen copy before the publication (see "Checks").

### Weekly port traffic on the port pages

- A block "Weekly port traffic" on the page of each port that IMF PortWatch counts and the atlas could pair with
  it: 163 of the 190 ports. It draws the weekly series since January 2019 by ship type (tanker, dry bulk,
  container, other) for one of three measures (port calls; PortWatch's estimate of the tonnes exported; of the
  tonnes imported), gives the last 52 weeks beside the 52 before, and offers the series as a CSV with its source
  and licence. The figures are weekly sums, Monday to Sunday and complete weeks only, that the atlas makes from
  PortWatch's daily figures; no daily row is kept and nothing finer than a port's weekly sum is shown.
- The tonnes are PortWatch's estimates, from each ship's size and draught on entering and leaving the port: the
  block says so wherever they appear and never labels them an Atlas estimate, and it does not add them to, or
  compare them with, the port's own figure (throughput, capacity) or the World Port Index block of the same page.
- **A series can read far below the port's real traffic.** PortWatch counts ships from their AIS signals and
  says itself that "ships can turn off their AIS transponder to avoid being detected", which it calls "not common
  for container and other cargo ships" entering a port. The block prints both under every series and corrects
  nothing. The lowest series of the atlas, in the 52 weeks to
  15 November 2026: 2 calls at Odesa and at Surigao City, 3 at Chornomorsk, 5 at Pivdennyi, 23 at Jask, 33 at
  Sullom Voe, 41 at Kharg Island. The atlas cannot tell, port by port, whether ships that sent no signal, the
  boundary PortWatch draws for the port, or little traffic explains a low count.
- The series is that of PortWatch's port, which is not always the atlas's asset. The source line of every series
  says that a call is a ship entering PortWatch's own boundary of the port, which is not always the asset's; the
  block names PortWatch's port where its name differs; and four pairings carry a sentence typed for them, which
  claims only what a file supports: Rosario (the asset is the up-river complex, which its own note says is far
  larger than the municipal port), Richards Bay (the asset is the coal terminal) and Itaqui (Vale's Ponta da
  Madeira terminal sits next to the public port the asset describes) each say that no page read settles what
  PortWatch's port covers; Ras Lanuf gives two distances: PortWatch's port "Ras Lanuf (Al Burayqah)" stands 1.1 km from the
  World Port Index's entry "Al Burayqah" (also called Marsa Brega) and 99.6 km east of its entry "Ras Lanuf".
- 27 ports have no series: 18 that the pairing rule cannot pair and 9 with no PortWatch port within 15 km.

### The weekly step, and how PortWatch is read

- The PortWatch job (Wednesdays, 19:17 UTC) has a second step for the port series. Each week it reads the last
  six weeks of every port and, in turn, a year of one quarter of the ports, so that every port's last year is read
  again every four weeks: 23 requests in a normal week and never more than 42 (not counting a request repeated
  after an error), one at a time, 8 to 14 seconds apart (the script's reading of the owner's "slowly"): 4 to 6
  minutes in a normal week, and the script stops asking after 12. A request asks for 18 ports: the most whose
  six weeks fit one page of 1,000 rows, so that the window of a normal week is one page a request. A normal week
  is one in which PortWatch's table has gained one complete week since the run before; when it has gained two or
  more (the day it ends on moves past a Sunday, PortWatch skips a week, or a run was missed) the run asks for 29
  to 33 requests. The first scheduled run asks for 23 if the table then ends on or before Saturday 28 November,
  for 29 if it ends later. A run of the job waits
  one pause before its first request as well, because the chokepoint step before it asks the same host. The
  step may fail without costing the chokepoint update, and cannot turn the job red. Its first run is that of
  Wednesday 2 December 2026.
- The first load was made by hand on 25 November 2026, after a proof on five ports: twelve sittings of at most
  15 ports, twenty minutes apart or more, one request at a time (549 requests in all; the first fifteen ports
  were read twice, the rounding rule having changed in between). All 163 ports have a file of 410 weeks, from
  the week of 7 January 2019 to the week that ended on 15 November 2026; none returned no rows, and none has a
  week missing.
- A weekly file can only grow: the update guard refuses a port file that loses weeks, changes a week older than
  the year the job reads again, or disappears ("accept large moves" overrides it). A run that reaches nine tenths
  of the folder's size limit (3,500 kB; 2,679 kB today, about 6.5 kB more each week) says so long before the
  limit refuses it.
- The common downloader now waits out the delay a service names in a quota answer (the delay plus five seconds;
  the delay is read in the header of an HTTP 429, in its body, or in the error body of the service) and stops at
  a second such answer or at a delay of more than five minutes, for every script: the chokepoint script and the
  others no longer ask again 8 to 20 seconds after such an answer. The port script waits 65 seconds or the delay
  named plus five, whichever is longer, once per page.
- A weekly run that fails is recorded as a failure of the source as soon as the status file holds an entry of
  it; a port loaded by a weekly run and found to end weeks before the others is checked against the service in
  one request, counted by the plan, and its file is taken back when the check cannot be made.
- A source that has never succeeded and has failed fewer runs than its alert threshold carries a badge
  "Retrying" in the freshness table, not "Stale" and not "On time", and the weekly staleness check does not
  call it stale (a choice made without the owner; it applies to every tracked source).
- The registry entry of the port series says what the publisher gives and what the atlas does ("daily rows;
  rhythm not stated by the publisher; read weekly by the atlas"), its link opens PortWatch's site, and the
  About window carries the credit as the item recommends it. `NOTICE.md` still quotes the IMF's sentence on
  downloads by automated technology and the owner's decision.

### The EIA's daily spot prices

- The eight daily prices the atlas takes from the EIA (Brent, WTI, Henry Hub, New York Harbor gasoline, ULSD and
  heating oil, US Gulf Coast jet fuel, Mont Belvieu propane) were entered in the registry as "Public domain (US
  Government)" since the first release. The owner read the line under the EIA's table on 25 November 2026:
  "Source: Refinitiv"; the EIA's definitions page of the natural gas prices says "Spot Price: Refinitiv, an LSEG
  business." The EIA's page on reuse lets anyone "use and/or distribute any of our data" and says that "protected
  items" need "the written permission of the copyright owners"; no page read says to which of the two these
  prices belong.
- The owner decided the same day to keep the series, saying where they come from. They are now credited "EIA
  (source: Refinitiv)" wherever they appear (charts, key figures, price board, the weekly digest and its feed,
  the About window); the registry holds the quotations and says "terms to be confirmed"; no text calls them
  public domain; and their CSV is no longer offered: a daily series alone shows "No download", and a chart that
  mixes a daily series with a World Bank series offers a file of the World Bank series only. Their values are
  still published with the site, in the files the charts read, and `NOTICE.md` says so. No figure changed.
- The page's own description for search engines no longer calls the data "open": it says "Data compiled for the
  atlas", names the two price sources as above and says that the terms of some sources are still to be confirmed.

### Checks

- 2,018 unit tests (1,899 at the eighth release) and 165 web tests (138), all passing without the raw
  downloads; a second run of every builder changes no file; the checks of GitHub reproduced on a fresh clone;
  five browser suites on the production build; 79 targeted checks, in which every figure of the block is
  recounted from the files.
- Every page of the eighth release read again in a browser and compared with the candidate, 1,398 pages: 1,201
  are identical; 34 (four commodity pages and thirty events) differ only by the new credit of the EIA's daily
  prices; the 163 port pages that have a series differ only by the block added, in one piece, and no port
  without a series and no other asset shows it.
- Four reviewers read a frozen copy of the candidate before anything was published: 31 findings, 11 of them
  important, none on a figure of the data files (two minor ones were on how the readout of the port chart
  printed a zero and a week without data). The weekly step: the texts said 23 or 24 requests in a normal
  week where a chain of weekly runs would have asked for 29 or 30 (20 ports of a request made two pages); nothing
  paced its first request after the last request of the chokepoint step; its bound of 42 did not count one check;
  a quota answer given as HTTP 429 with its delay in the body was asked again within seconds. The block: two
  typed sentences said what PortWatch's port covers when no page read says it, and Itaqui needed one. The texts:
  `NOTICE.md` filed the EIA's daily prices under "cited, not redistributed" while their files are served; the
  page's description for search engines called the data open; the publication calendar still showed the port
  series as read by hand; this file held unfilled figures. Three correction packages followed, then a second
  review of the corrections by three reviewers, who found them sound and found one defect more that mattered:
  the rebuild of the weekly digest, which is run at each release and by each scheduled job, carried the lines of
  earlier entries over as they were stored, so the feed would have named the EIA's daily prices by the
  registry's id again, without the credit to Refinitiv; the rule that writes the words of a source now applies
  to the lines that are carried over. Seventeen smaller points were corrected with it, among them: the block
  quoted the first half of what PortWatch says of transponders and of a port call, and now gives both halves
  (PortWatch calls the switching-off "not common for container and other cargo ships" entering a port, and leaves
  out calls of less than five hours with no change of draught); an answer of the service that names a delay in
  other words than "quota" is waited out as a quota answer; no pause begins after the time limit of a run; the
  Dallas Fed index, a deviation from a trend, is no longer listed among the price moves with a percent change;
  the page's description for search engines no longer gives one licence for the whole of the data. A last
  reader then verified these corrections on a frozen copy: all fifteen held, and its three small remarks were
  applied (after a request that fails once the time limit has passed, no pause begins either; the block says of
  the calls PortWatch leaves out what PortWatch's own sentence says, a turnaround time of less than five hours
  and no change of draught between the port and the next; one sentence of this file).
- The quotations of the EIA's pages that the registry holds were read a second time on 25 November 2026, by a
  reader that had not seen the first reading: the five sentences of the definitions page, of "Copyrights and
  Reuse" and of the open-data page are word for word, and the terms of the EIA's interface name no third party.
  The two lines under the table of spot prices ("Source: Refinitiv", "Updates occur daily") do not come with
  the page's text to an automated reader: they rest on the owner's own reading in a browser.
- Published on 25 November 2026 at 21:30 UTC (commit `4361391`): the checks and the deployment ran green on
  GitHub in seven minutes at the second push (the first, commit `a0e040b`, failed one test there and was not
  deployed: see the slips below), then the 79 targeted checks and 19 general ones passed on the public site.
  The list of released route and lane ids was renewed from that commit (the same 168 generated routes and
  3,792 main lanes).
- Slips of the work, to know about. A sitting of the first load started in the minute in which a package had
  changed one of the two files of the download script and not yet the other: it stopped on an error before any
  request, nothing was written, and the remaining sittings were run with the script of the eighth release from a
  frozen copy. Two correction packages worked in the same tree at once although the brief of one said it was
  alone: neither undid the other's edits, and every check was run again on the whole afterwards. A command typed
  in an empty folder made the package runner download a build tool into the machine's own cache, outside the
  repository; nothing of it is in the repository or was run. The last reader, by a mistaken path, wrote for a
  few minutes in the working folder instead of its own copy (links, two copied folders, one changed line of a
  script) and undid it; the folder was then compared with the committed state and was identical, and the checks
  that count for publication run on a fresh clone of the commit. The first push of this release failed its
  checks on GitHub and was not deployed (the site stayed as it was): one test of the port script expected the
  size warning as it is printed outside GitHub ("WARNING: ..."), and on GitHub's machines the script prints it
  as an annotation ("::warning::..."), so the test passed everywhere but there. The test no longer depends on
  where it runs, and the fresh-clone rehearsal of the checks now sets the variables a GitHub machine sets. And
  the weekly step was built before the first
  scheduled run of the job in its present form (25 November, 19:17 UTC) had been seen: nothing of it was
  published before that run.
- **The two weekly jobs ran on GitHub for the first time in their reworked form on 25 November 2026**, on the
  code of the eighth release, and both ended green. GitHub had not started the scheduled run of the PortWatch job
  an hour after 19:17 UTC, and no scheduled run had ever started in this repository until then (GitHub started
  both about six to seven hours late, in the night: see the tenth release). Both
  jobs were therefore started by hand, PortWatch at 20:19 UTC and prices at 20:37 UTC. The PortWatch job, with
  no table from an earlier run, read the whole table again (80,724 rows in 7 minutes 39 seconds, one request at
  a time), wrote the week to 22 November, rebuilt the three alert banners, passed the checks and republished the
  site. The prices job brought the EIA's daily prices to 24 November and read the World Bank, the Dallas Fed and
  the New York Fed; the BLS answered without a key. No issue was opened. Both commits are in this release. The
  digest those runs wrote showed two defects that this release corrects (the Dallas Fed index among the monthly
  moves with a percent change; the registry's ids in the feed): they were on the public site between the runs
  and this release.

## Eighth release (25 November 2026): what changed

The first additions of wave 6 that were designed on 25 November: a release number with release notes, a way to
report an error and a coverage table of the commodity pages (audit points M-113 and M-116, each in part), a
voyage calculator on the route pages (A-027) and port facts from the World Port Index on the port pages (A-043,
in part). Each of the five designs was read by a critic before anything was built, and every design changed
(the largest change: the weekly traffic per port waited for the owner's decision on IMF PortWatch, taken the
same day). Seventeen packages were built in four chains. Four reviewers then read a frozen copy (28
findings, 10 of them important and none on a figure the atlas computes: a changelog that passed totals off as
additions, four texts that said a coverage table could never stop an update when one rule does, tests that did
not pin the ballast speed of the calculator, a draught as long as the ship printed from the publication's own
file, a terminal matched to a river port of the same name, a depth key applied to a column it does not cover,
documents that said the file came from the publisher when it came from the Internet Archive's copy, texts that
announced a weekly update that does not exist yet, a download script that asked again too soon after a quota
answer, and a status entry that would have turned "stale" if it were published before its weekly job). Three correction packages followed, then two reviewers on the corrections, on a second frozen copy (see "Checks").

### A release number, release notes and a way to report an error

- The About window opens with "Release 8, 25 November 2026 · Release notes". The link opens `CHANGELOG.md`:
  what a visitor sees added, changed and corrected at each release (eight entries, each figure checked against
  the data files). `release.json` holds the number and the date, and a test fails when that file, the changelog
  and the release sections of this file disagree. A release is not a data update: the dates of the data stay
  in the freshness table of the same window.
- "Report an error": a third button in the header of every detail page and two links in the About window open
  GitHub's new-issue form of the repository, filled in by the browser with the address of the page, what is
  selected on it, its heading and the release. Nothing is sent to GitHub before the click; a GitHub account is
  needed to submit; a report arrives as an ordinary issue, without a label, and no job reads it.
  `docs/UPDATING.md` says how reports are handled, and promises no delay.
- The checks send no request to GitHub. The owner tried the button in person on 25 November 2026 and reports
  that it works. Not tested: the longest address the form accepts (the address is cut at 2,000 characters, an
  Atlas assumption).

### What each commodity page holds

- A sixth tab of the About window, "Quality", shows which of eleven blocks each of the 51 commodity pages has:
  production, reserves, consumption, trade, lanes, routes, price, assets, companies, and for the families that
  have them the monthly series (energy) and the balance of stocks and use (crops). 362 of the 448 blocks
  that apply are present and 86 are missing; 39 cannot apply, each for one of ten reasons typed once
  with the place that supports it (a crop has no reserves; gold moves by air; gas goes by pipeline or as LNG;
  a fertiliser has no crop balance). A row opens its page.
- A commodity page says, in a folded section, which blocks it cannot have and why. The blocks that are missing
  are shown in the Quality tab only.
- The table is built from the data files by `pipeline/commodities/build_coverage.py`, rebuilt by the annual job
  after the pages, and checked: a page that loses a block it had at this release fails the checks of a push,
  and the next annual update, which rebuilds the table, is refused by its guard (the "accept large moves" box
  overrides it); a typed reason that the data contradict never stops an update, the data win and a warning
  says so.
- No reason of the kind "not available for free" is typed yet: none meets the rule of a publisher's page read
  plus the alternatives tried. The table therefore says "missing" where a later release may say "no free
  source" (audit point A-078).

### Voyage calculator on the route pages

- A folded block, "Voyage calculator", on 259 of the 301 routes: the laden voyages. Round voyages,
  time-charter trips, routes drawn as a laden leg, stand-in routes, ended benchmarks and container routes have
  none.
- It computes in the browser, from figures the visitor types: the freight in USD per tonne that covers a typed
  daily hire, and the time-charter equivalent in USD per day of a typed freight, with the days, the fuel and
  the bunker cost of the voyage. The method is in `METHODOLOGY.md` (section 3), formulas included.
- The only fields filled in at the start come from files the atlas already holds: the cargo size of the
  benchmark definition (53 routes), the sea distance of the route, and the speed and daily fuel of the class's
  standard vessel (254 routes; for the LNG carrier the speed only: its benchmarks are defined on LNG fuel and
  the atlas holds a fuel-oil figure only; on the five routes of the two classes without a standard vessel,
  the speed assumed for the class, labelled as an Atlas assumption, and no fuel). The ballast distance starts as the laden distance, labelled "Atlas
  estimate". Hire, freight, bunker price, port days, port costs, port fuel and canal tolls are typed: the atlas
  prints no rate, no bunker price and no canal tariff (the pages of the Panama and Suez canal authorities are
  linked). A weather allowance and commissions are not counted, and the page says so.
- Nothing typed is stored or put in the link, so a copied address never carries a figure that would pass for
  one the atlas published. The block ends with: "A calculation on the figures above, not a market rate or a
  quote, and not a Baltic Exchange assessment." On C5, whose definition allows two cargo sizes, the cargo
  starts from the smaller and the line says so.

### Port facts from the World Port Index

- A block "World Port Index" under "Limits" on 138 of the 190 ports: the entry's name and number, depths
  (channel, anchorage, cargo pier, oil terminal, LNG terminal), the maximum vessel (length, beam, draught, at
  the berths and offshore), tidal range, harbour size and type, and pilotage, as Publication 150 of the US
  National Geospatial-Intelligence Agency gives them. Four of the depths are printed as the bands of the
  publication's own key ("14.0 to 15.2 m", "23.2 m or more"); the LNG terminal depth, whose values in the
  file are, with one exception, not on the key's grid, is printed as given. The figures are the publication's, shown beside the limits of the page each
  port cites and never merged with them; "Largest class" is unchanged.
- A port has the block only when its entry is surely the same place: 115 by UN/LOCODE, 18 by name
  and country, 5 after a review written in the code. 36 doubtful matches and 16 ports without an
  entry have none: Rotterdam (the nearest entry is too far from the atlas's point), and Forcados, whose name is
  carried by two rows of the file, a river port and an oil terminal (a match by name is doubtful when a second
  row of the country has the same name within 60 km).
- The maximum vessel is held back where the publication's own figures cannot be a ship's: six ports for the
  beam (above 40% of the length or above 70 m, or given with no length) and Tema's offshore figures, a draught
  of 275 m for a length of 275 m (a draught above a quarter of the length is held back; the largest ratio among
  the other 845 pairs of the file is 0.18). Rows that pass these checks are shown as given, even where the
  figures of one entry disagree with one another (four ports by one stated rule: a maximum draught above the
  deepest depth printed plus the tidal range, at Hay Point, Santos, Seria and Ust-Luga).
- The file is the Internet Archive's copy, captured on 29 September 2026, of the publisher's download address:
  the owner took it by hand on 24 November 2026 because the publisher's site was in maintenance. The block
  says "Internet Archive copy of 29 Sep 2026" and links the publisher's page. The file carries no edition and
  no date inside. Its terms could not be read: the archived copies of the publisher's page hold no text. The
  registry quotes the title page of the 2017 edition ("NO COPYRIGHT CLAIMED UNDER TITLE 17 U.S.C.") as what was
  read, says "terms to be confirmed", claims no terms of the Internet Archive's, and no download of these
  figures is offered.

### PortWatch ports

- 32 more ports carry the id of their IMF PortWatch port (163 of 190), set by one tested rule: same country,
  the same UN/LOCODE or the same name, at most 15 km apart, and one PortWatch port for one asset. 18 ports
  cannot be paired by the rule and 9 have no PortWatch port within 15 km; none was paired by hand.
- Weekly traffic per port (audit point A-036) is prepared and not shown yet. The owner's rule of 25 November
  is applied: one request at a time, 8 to 14 seconds apart (the script's reading of "slowly"), a first load in
  sittings of at most 15 ports, one sitting at a time (the script enforces both), twenty minutes apart.
  The first load began on 25 November 2026: 90 of the 163 ports were read when this release was
  published, and the load goes on.
  The files hold the atlas's own weekly sums (port calls, estimated import and export tonnes, by ship type),
  never a daily row. No page reads them in this release and no scheduled job reads the table: the registry,
  the About window and the documents say so; the port pages and the weekly update come next, after the first
  scheduled PortWatch run has been seen.
- The script that reads the port table waits 65 seconds after a quota answer of the service and asks once
  more; a second refusal stops the run. The chokepoint script, older, still asks again 8 to 20 seconds after
  such an answer, up to three times: it makes one or two requests a week, and is corrected with the weekly
  step.

### Checks

- 1,899 unit tests (1,562 at the seventh release) and 138 web tests (75), all passing without the raw
  downloads; a second run of every builder changes no file; the checks of GitHub reproduced on a fresh clone;
  five browser suites on the production build; 41 targeted checks of the new blocks and of their
  corrections.
- A reading of 1,125 pages of the candidate (every commodity, country, passage, route, vessel class and event
  page and 402 lanes) against the released site: 292 pages differ, each by one of the two additions expected
  (the "Voyage calculator" block on 259 routes; the section "What does not apply here" on the 33 commodity
  pages that have a block that cannot apply), and the other 833 read the same. All 190 port pages and 83 other
  asset pages were read as well: none shows an error, the World Port Index block is on the 138 ports that have
  an entry and on no other, and of the 113 asset pages also read on the released site, 88 read the same and 25
  differ by that block alone.
- A second review, by two reviewers on a frozen copy of the corrected candidate: 12 findings, 2 of them
  important and neither on a figure (a sentence of the method said that the 2017 edition of the World Port
  Index has no LNG terminal depth, when its explanation of the columns names one and only its printed table
  lacks the column; the guard against a refresh with a forgotten date could be waved through). A last package
  corrected them with nine of the ten small points; the tenth was there before and is left for later (in the
  calculator, a number typed with a thousands comma shows the warning until its last three digits are
  typed). An independent verifier reproduced each correction, and the orchestrator read the diff line by
  line.
- Published on 25 November 2026 at 12:12 UTC (commit `ac994bb`): the checks and the deployment ran green on
  GitHub in eight minutes, then the 41 targeted checks and 19 general ones passed on the public site. The list
  of released route and lane ids was renewed from that commit (the same 168 generated routes and 3,792 main
  lanes).
- Two slips of the packages, to know about. The first browser run of the "Report an error" package let the
  tab opened by the click reach github.com: 14 requests to the repository's new-issue address, each answered by
  a redirect to GitHub's sign-in page; no issue was created, and each address carried a local test address, a
  page heading and the build, nothing else. The checks now block that host for the whole browser and count
  the attempts. The same package stopped its own unit run with a command that can also have stopped another
  package's run; every suite was run again on the integrated tree.
- One correction to what the documents of the candidate said, found by a reviewer in the owner's own record
  of the hand-over: the World Port Index file was not downloaded from the publisher's page but taken from the
  Internet Archive's copy of it. The registry, the notices, the method and the block now say so.

## Seventh release (25 November 2026): what changed

The five audit points left from wave 3, each of which needed a source that was not on disk (C-031, C-042, C-038,
C-023, M-004), and the small points left by the last review of the sixth release. Three packages, three
reviewers on frozen copies (20 findings, 5 of them important: all about what the pages said of the new figures,
none about the figures, which the reviewers recomputed from the raw files), two correction packages, then two
reviewers on the release candidate (17 findings, 7 of them important: a download that the released site had and
the candidate had lost, one rounding, and sentences that said more than the files; no wrong figure), a
correction package of twelve points, two reviewers on it (11 findings, 3 of them important: a label that said
"split not known" where the split is known, a note of the tin page that was wrong for five years, a comment in
the code that gave the Census file terms that no page states), a package of ten points, and one reviewer on
those (3 findings, 1 of them important: a text of the Route finder's list that was still cut at 1440 px),
corrected by the orchestrator and checked in the browser.

### LPG from the United States to Mexico

- The customs tonnage of this pair (9.33 Mt in 2024) is 1.5 to 1.9 times the tonnage that the United States' own
  export statistics give for 2021 to 2024, and 0.76 to 0.98 times their volume in cubic metres: a volume read
  as tonnes, for part or all of the declarations, is a plausible cause, not established. For these
  four years the atlas publishes its own estimate from the volume (EIA exports by destination for 2021 to
  2023, the US Census Bureau's export file for 2024) at the density of the file: 4.94, 5.31, 5.06 and 5.28 Mt
  (customs data: 7.44, 7.87, 9.74 and 9.33 Mt). Each year is marked "Atlas estimate", with both figures and its
  source; 2004 to 2020 stay as reported.
- For 2024 the Census file gives the part that left by vessel: 3.81 Mt, 72%. The lane is a sea lane of 3.81 Mt;
  the other 1.47 Mt is read as overland (the file does not name the modes of the remainder).
- What moved on pages already published: world LPG exports of 2024 from 144.8 to 140.8 Mt (2021 to 2023 move
  too); United States exports from 68.2 to 64.2 Mt; Mexico's imports from 9.8 to 5.7 Mt; seaborne LPG from
  125.8 to 129.7 Mt; the thirteen passage estimates of LPG keep their tonnes and lose up to one point of share
  (Hormuz 32.3% to 31.3%, Panama 33.1% to 32.1%); the shares of ten LPG routes; the LPG lines of 71 country
  pages.
- LPG from the United States to Canada shows the same signature from 2015 and stays as reported, with a
  sentence: the EIA's figures for Canada are too coarse to correct by.
- The flows of the LPG page still download as a CSV. The estimate has the Census Bureau's quantity among its
  inputs and the download rule asks for a stated permission for every input: the registry quotes the Census
  Bureau's Public-Use Statement (a user's own estimates from its data, with the Census Bureau cited as the
  source of the original data). The site publishes no row of the Census file and offers none for download: it
  prints its own estimate and a few totals of the file, each credited, and a test checks it.
- In the Main flows, the row of the United States to Mexico says its split (72% by sea in 2024); the other
  flows that go by sea and overland still say that their split is not known.
- On the country pages of the United States and Mexico, the freight block now counts the overland part of the
  pair in the Atlas estimate, as the balance block does: 6.56 Mt of the United States' 64.2 Mt of exports
  (5.28 Mt from a volume, 1.27 Mt from the declared value), 5.28 Mt of Mexico's 5.71 Mt of imports.

### Tin

- The flow of tin ores from Myanmar to China, nearly absent from the customs file (at most 1.6 kt a year), is
  added from China's own import declaration (UN Comtrade, public data, no key) for 2017 to 2024: 292.5 kt in
  2017, 76.5 kt in 2024. Every page that carries it says that it is not in the atlas's extract of CEPII BACI
  (which leaves out flows under 1,000 t and USD 1 million); it is an overland flow, counted in the all-modes
  total and not in the seaborne figure, with no lane and no passage. Each year's note gives what the extract
  holds for the pair that year (139 to 1,571 t in 2017 to 2020 and in 2023, no row in 2021, 2022 and 2024). The world total of tin ores of 2024 goes from 124 to 200 kt and Myanmar becomes
  the first exporter.
- A table of China's declared imports by origin (158.5 kt in 2024), with shares "of China's declared imports"
  and no download, as UN Comtrade's terms ask. The series breaks between 2016 and 2017: the declaration is
  loaded from 2017 (2015 was refused twice by the source; Myanmar's own declaration was not fetched).

### Steel, pig iron and LNG

- Steel: the world total cited from worldsteel is the later one, 1,848.9 Mt for 2025 (World Steel in Figures
  2026). Its country table is not reproduced: its terms of use do not allow it, and the page and the registry
  say so.
- LNG: two cross-check tables beside the customs tables, which do not change. Exports in the exporting
  country's own statistics for 2024: Australia 81.2 Mt (the Department's Resources and Energy Quarterly) and
  the United States 90.9 Mt (the EIA's volume, converted by the atlas), each with the customs figure beside it
  (78.7 and 73.3 Mt). Australia's exports by market: China 26.7, Japan 25.5, South Korea 11.6, Taiwan 8.1 Mt.
  The IGU's total is cited from its 2026 edition.

### Metallurgical coal by pair of countries (first part of M-004)

- The Main flows of the Metallurgical coal page are now 63 flows of 2024 from the exporters' own statistics
  (20 rows of all coal from customs data before): 31 from Queensland's coal sales (137.0 Mt in all: hard
  coking, semi-soft coking and PCI coal, Queensland's producers only) and 32 from the EIA's exports of rank
  metallurgical for the United States (51.3 Mt). Largest: Queensland to India 35.4 Mt, to Japan 29.7, to South
  Korea 18.3; United States to India 9.3 Mt.
- Each row carries its source, the two sources are not added to one another, and the definitions are printed
  under the block. The customs group of all coal is untouched (its lanes, passages, routes and the Thermal
  coal page are byte for byte the same): the two cannot be subtracted, because a destination of the exporter's
  statistics is not always the country where customs data record the coal (Queensland to Singapore: 1.66 Mt,
  against 0.14 Mt of all coal in customs data).
- The page says what the two sources cover (80% of Australia's metallurgical coal exports, all of the United
  States') and which exporters have no source by destination (Mongolia, Russia, Canada, Mozambique).
- Both files were downloaded by hand by the owner and are refreshed by hand; a guard stops the refresh when a
  definition changes, not when a figure is revised.
- Left: the lanes of the layer (the page still shows the customs lanes of all coal, so that a pair can show two
  figures, each labelled), the shares of the coal routes, thermal coal by destination.

### Routes and lanes of the last release stay

- A generated route or a main lane of the last release is no longer put out by a cap when another pair's
  tonnage changes: it stays while its corridor or pair still exists in the data, and new ones take the places
  left. The caps go back to what they were (120 generated routes for the earlier groups). The LPG correction
  had put out the sugar route within South-East Asia and the lane Qatar to the Philippines: both are back.
  301 routes, as in the sixth release; the list of released ids is renewed at each release.

### Small points

- Search: "sulfate" and "sulphate" open the same page again (the order of the fertiliser pages applies to
  "fertiliser" and "fertilizer" only).
- An open lane says when a coast rule of the atlas chose its principal port (181 lanes). The key figure of an
  annual price carries its year. The price board says that annual series and series their publisher stopped
  open from the search and from their commodity page. The Singapore Strait page no longer cites IMF PortWatch,
  which has no counter there. The hint sentence of the Crude oil page is gone.
- METHODOLOGY.md is in plain words: the names of work packages and reviews (216 places) and the figures of
  states that were never published are gone; a reviewer compared every rule before and after.
- Notes that denied what a page has (no lanes for tin and lead) are removed, and a test scans the pages for
  such notes.
- The parts of an estimated share are each rounded from their own value (LPG lanes: 4.2% of the 2024 seaborne
  tonnage is an Atlas estimate, 2.9% from a volume and 1.2% from the declared value, where 1.3% was printed).
- The recipe for adding a commodity (`docs/ADDING_A_COMMODITY.md`) names no work package any more.
- The weekly PortWatch download is slower: 8 to 14 seconds between two pages, and never less than 8 seconds
  between two requests, a repeated one included. The owner decided on 25 November 2026 that PortWatch is read
  slowly, in small pieces and one request at a time (see "Decisions of the owner"); the figures in seconds are
  the script's reading of it. `NOTICE.md` quotes what the IMF's terms page says of downloads by script.

### Checks

- 1,562 unit tests and 75 web tests, all passing without the raw downloads; a second run of every builder
  changes no file; the checks of GitHub reproduced on a fresh clone; five browser suites on the production
  build; a reading of 1,238 pages of the candidate with every fold open (every commodity, country, passage,
  route, vessel class and event page, 402 lanes and a sample of 113 assets) against the released site: 97 pages
  differ, each for a change listed above (the LPG, tin, metallurgical coal, LNG and steel pages, the year on
  thirteen annual price labels, 21 country pages, 5 passages, 10 LPG routes and 43 lanes), and the other 1,141
  read the same.
- One correction to the checks reported for the sixth release: one of the five browser suites (the regression
  suite, 16 checks) had run against an older local build, because the address of its server was written in the
  script. It was run again on a copy of the sixth release and on this one: 16 of 16 on both.
- The container that runs the work restarted once during the night: nothing was lost but a package four
  minutes old, which was started again.
- Published on 25 November 2026 at 07:41 UTC (commit `82db1e5`): the checks and the deployment ran green on
  GitHub in under five minutes, then 56 targeted checks and 19 general ones passed on the public site. The list
  of released route and lane ids was renewed from that commit (the same 168 generated routes and 3,792 main
  lanes).

## Sixth release (24 November 2026): what changed

Twelve commodity pages and 29 customs groups with sea lanes were added from data already on disk (audit points
M-022, M-023 and A-010), in three packages. The work went through five rounds of independent review on frozen
copies of the tree (28, 37, 13, 11 and 13 findings; 23 of the 102 important), nine fix packages and one
correction by the orchestrator. Every finding was decided: corrected, or listed below as left for later. In the
last round one reviewer found that the river leg given to Bremen was shorter than the straight line it is drawn
as (corrected), and two reviewers on the release candidate (one on the last package, one on the whole site: every
commodity page, 30 country pages, 30 passages, 60 routes and 60 lanes, 173 links followed) found nothing
important.

### New commodities

- **Fertilisers and sulphur** (M-022). Ammonia, ammonium nitrate, ammonium nitrate with limestone, UAN and
  ammonium sulphate join urea on "Urea & nitrogen"; MAP, superphosphates and phosphoric acid join phosphate rock
  and DAP on "Phosphate"; potassium sulphate joins potash. Two pages are new: Sulphur (with USGS production) and
  NPK fertilisers (compounds with three and with two nutrients). Each product has its exporters, importers and
  lanes, and the largest have a generated route.
- **Grains, oilseeds and pulses** (M-023). Four pages are new: Barley, Sorghum, Sunflower (seed, oil and meal)
  and Pulses. Rapeseed gains its oil and meal; wheat gains flour and corn its distillers' dregs (trade tables
  only). Left from the audit point: palm kernel and coconut oils, malt, oats, and a barley price after 2020
  other than the World Bank's annual average.
- **Metal bulks** (A-010). Six pages are new: Ferrous scrap, Pig iron & DRI, Chromium, Ferro-alloys
  (ferro-chromium, ferro-manganese, silico-manganese, ferro-silicon and the others), Molybdenum and Graphite.
  Coke is a product of the Metallurgical coal page. Molybdenum, graphite and the "other ferro-alloys" have
  tables and flows on the map but no sea lanes yet.
- Largest new seaborne groups in 2024 (customs data, the atlas's sea-or-land rule): ferrous scrap 67.6 Mt, sulphur 42.5 Mt, barley 29.5 Mt, coke and semi-coke 24.4 Mt, chromium ore (chromite) 18.8 Mt, pulses 18.5 Mt, ammonium sulphate 18.4 Mt, ammonia 15.9 Mt.
- A commodity is now added by following `docs/ADDING_A_COMMODITY.md`, written from these three packages and
  corrected after each review round.

### Prices

- 154 series (138 before). Barley and sorghum, whose monthly World Bank series stopped in August 2020, are shown
  to that date and continued by the World Bank's annual average.
- Ten annual prices of the USGS Mineral Commodity Summaries, each named for what the file says it is (United
  States, annual, the file's own unit and source): chromite ore, ferro-chromium, 75% ferrosilicon, heavy
  melting scrap, molybdenum (molybdic oxide), three kinds of natural graphite, sulphur and ammonia. A page no
  longer says that no free price exists when one of these is its product.

### Ports and routes

- **France has two seaboards.** Until now every French pair used Fos or Le Havre. Grain, oilseeds and meal now
  load at Rouen or La Pallice: Rouen for the eleven countries its page names and for the Channel, the North Sea
  and the Baltic, La Pallice for the other partners outside the Mediterranean, Fos for the Mediterranean and
  the Black Sea. No source gives the split, so the rule is an Atlas assumption and both ports are shown as
  options with their distances (in 2024 the rule puts 12.3 Mt of cereals at Rouen, 2.5 Mt at La Pallice and
  0.9 Mt at Fos). Fertilisers and general cargo take Le Havre on the Atlantic side and Fos on the Mediterranean
  side; ammonia lands at Montoir. Of the 25,847 pairs of the fifth release, 286 changed port, distance or
  class, all with France at one end, and 16 more changed passages only; no other pair of the earlier groups
  moved.
- **River legs.** A port far up a river gets the river added to its sea distance and days: Rouen (65 nm of the
  Seine, from the page of the port) and Bremen (30 nm, the straight line to Bremerhaven, an Atlas measure
  because no page read gives the river distance). The leg is drawn as one straight segment and the lane page
  says so.
- **A new port basis**, "page names the plant, not the cargo", for ports whose page names a steel works, a
  refinery or an alumina plant and not the cargo handled: the two Turkish steel-works ports, Vila do Conde for
  alumina and five refinery ports for the loading of refined products (Pengerang, Port Dickson, Mumbai, Vadinar,
  Siracha).
- **Turkey**: scrap, pig iron and direct-reduced iron use the ports of the two steel works a page names (Eregli
  for the Black Sea partners, Iskenderun for the others, with Izmir as an option).
- **Declarations by trading centres.** A pair that is most of a landlocked buyer's imports (sulphur from Qatar
  to Switzerland, 1.13 Mt; refined copper from Zambia to Switzerland; iron ore between Malaysia and
  Switzerland) carries a caveat that the cargo probably ends elsewhere, and no generated route is named after
  it.
- **Generated routes**: 168 (120 before). The earlier groups keep their own cap, raised from 120 to 122 so
  that the routes of the fifth release stay; the new groups have caps of their own (20, 10, 10 and 6). Of the
  253 routes of the fifth release, 251 keep their address; two ended with the French ports
  (`gen-steel-med-nw-europe`, `gen-wheat-med-waf`: their addresses open a page that says so, with a way back)
  and nine changed content. 301 routes in all; named routes cover 65.0% of seaborne tonnes.

### Figures and cleaning rules

- Mozambique's "coke" (1.63 Mt in 2024, mostly to India) is left out of the coke tables, lanes, passage
  estimates and history: the EIA series gives the country no coke production in any year since 1980 and
  6.5 Mt of metallurgical coal exports in 2025. The page says what was left out and why. Zimbabwe's (0.9 Mt)
  is kept, with a note that customs data and the EIA series disagree and that neither reading is established.
- A table that holds less than 97% of the customs file says so and names the cause (unwrought zinc: one row,
  Spain to Mexico, declared at 5 Mt for USD 61 million).
- Rows whose own price level explains a low or high unit value keep their reported tonnage (a reviewed list,
  each row with its reason); sunflower seed for sowing keeps its tonnage above the reference price only.
- Notes computed from the data, each marked "a possible reading, not established here": Mozambique's imports
  of chromium ore and ferro-chromium (transit from South Africa), Djibouti's imports of compound fertilisers
  (cargo for Ethiopia).

### Passage estimates

- 967 estimates at 20 passages (599 before). The comparison with IMF PortWatch is printed once per ship type
  above the list, no longer under every row (the file weighs 729 kB; it had grown to 883 kB).
- The cap of an "up to" figure now has three cases: where the atlas's "at least" tonnage of a ship type is at
  most 85% of PortWatch's volume, the cap is that volume less the other groups (as before); above 85%, the
  whole volume of the ship type; and where the atlas's tonnage exceeds PortWatch's volume and an alert explains
  it (the Red Sea), no cap, because the figures are tonnages of the normal route.
- Of the 599 estimates of the fifth release, 42 "at least" figures moved (the French ports: Gibraltar,
  Dover, the Danish Straits) and 89 "up to" figures (the new cap, and the new groups counted before it).
  The largest: Makassar iron ore up to 1,085 Mt (896), Hormuz crude oil up to 751 Mt or 40.1% (601 Mt, 32.1%),
  Panama crude oil up to 43.8 Mt (7.3), and Suez and Bab el-Mandeb, whose "up to" figures are printed again
  (crude oil at Bab el-Mandeb up to 223 Mt).

### Pages and search

- A cargo chip names the product when its page holds several (a route of ammonia reads "Ammonia", not "Urea &
  nitrogen"); vessel class pages list every commodity typed in the class.
- Search: trade names and abbreviations (DRI, HMS, FeCr, SiMn, AN, UAN, MAP, SOP, canola oil, sulfur and
  sulphur); a whole word in a name ranks before the beginning of another word; "fertiliser" and "fertilizer"
  give the five fertiliser pages in the order of the tonnage traded.
- The page of an address that does not exist offers a way back (routes, lanes, commodities, passages, vessel
  classes). The price window is kept when switching between nominal and real prices. A share that rounds to
  nothing reads "<0.1%", not "0.0%". Country pages say what the percentage after a port is: an allocation by
  the atlas's rules, not a count of what the port handles.

### Checks

- 1,403 unit tests (1,077 at the fifth release) and 50 web tests (9); the whole suite passes on a copy
  without the raw downloads, as on GitHub. Five browser suites pass on the production build, and the checks of
  GitHub were reproduced on a fresh clone before the push.
- Two slips of the source scouts of the next round, to know about: one request was sent to an address of
  worldsteel after its robots file had been read as disallowing everything (only a login redirect came back),
  and two PDF reports of the EIA were read under a path its robots file disallows (their figures are not
  used). The rule is in every brief: a disallowed path is not read, even once.

## Fifth release (24 November 2026): what changed

Six packages, six independent reviews (65 findings, 22 of them important), six fix packages and one more for a
source whose terms forbid its use, then a rebuild of everything together and a review of the site on the
production build (10 findings, three of them important: an internal remark shown in the Sources window, the
largest class of three ports, pages that had grown too long; all corrected, then checked by a second reviewer,
whose five remaining minor points were corrected before publication).

### Baltic benchmark routes

- 90 benchmark routes (60 before), each compared with the Baltic Exchange's Guide to Market Benchmarks (version
  7.09) and its circulars: 85 active, 5 ended. The ports of 14 routes were wrong and are corrected; 30 routes were
  missing, among them the two grain routes, all the Supramax routes of the time-charter average, the 182,000 dwt
  Capesize routes and four routes in service since January 2026.
- Each benchmark page has a definition table (vessel, cargo and quantity, load and discharge, duration, index and
  weight, status with its date and document). An ended route says when it ended and links to its successor.
- A definition says only what its document says: for 19 dirty-tanker routes the document gives a tonnage and no
  cargo, and the page says so; crude oil is the atlas's reading.
- Port names that were resolved to the wrong place are corrected and no line crosses land where one did (TD6
  across the Corinth isthmus). A line still starts at a node of the sea-lane network, up to about 90 km from
  its port.
- 253 routes in all: 90 benchmarks, 43 other routes written by hand, 120 generated corridors (their ids did not
  change). 207 have a corridor share and 213 a history; named routes cover 66.2% of seaborne tonnes.

### Vessel classes

- 20 classes (a chemical tanker class for vegetable oils). 14 have a standard vessel with its source and year:
  four dry classes from the Baltic Exchange's dry page, nine tanker and gas classes from the guide, one from
  Wikipedia. Speed and fuel a day, laden and in ballast, where the document gives them.
- A "World fleet" block per class: ships, deadweight and average age of the ship type (UNCTADstat, CC BY 3.0
  IGO), with the sentence that the fleet of a commercial class is not published for free.
- Size bands of a segment no longer overlap or leave a hole; every size has a page or is marked as an Atlas
  convention. Wherever a lane or a non-benchmark route shows a class, it says "typical".

### Ports, terminals, storage

- 190 ports (36 before) and a new type, storage hub (Cushing, Mont Belvieu). 172 of the 214 ports named by the
  routes are assets and can be clicked from the route page; most of the others open the largest lane through
  them, and a few stay plain text.
- 20 ports have published limits; 9 of them have a "largest class", derived by the atlas only when the page
  gives a dimension of a ship (never from a depth alone), and labelled as a derivation. It never contradicts the
  limit printed above it: where deadweight and draught point to different classes, both are shown.
- A commodity tag on a port rests on a page or on the atlas's own routes and lanes; 8 ports whose cargo no page
  supported were removed.

### Companies

- 403 entries for 269 companies (247 entries before), 88 with a dated figure read on the company's own report
  or filing (3 before), 357 with ownership; the year shown is the year of the fact and the month of reading is
  apart. 32 shipping companies on the class pages. No superlative without a figure; a sanction only from an
  official notice read, with its date.
- Companies are in the search. A company links to the assets it operates.

### Freight indicators

- The US series is named for what it is (a producer price index of the BLS, not a freight rate) and is fetched
  from the BLS, without a key. Two long indicators were added, each labelled "not a freight rate": the Dallas Fed
  index of global real economic activity (monthly since 1968) and the New York Fed Global Supply Chain Pressure
  Index (since 1998).
- No ocean freight rate in USD per tonne is stored: each USDA dataset credits a private firm and carries no
  licence. The four grain routes link to them. Every route page says that Baltic values are proprietary.

### Update jobs and checks

- A step that times out, crashes or is cancelled is recorded as a failure; a weekly check opens an issue for a
  source that went stale without failing; the three jobs can no longer overwrite each other's status; a refused
  push, a discarded update and a site that was not republished each open one issue.
- A guard compares each update with the last commit (a price ten times too large, a table that lost a tenth of
  its rows); replayed over 69,629 real updates it refuses five.
- The checks (type check, tests, validators, build and size) run before every publication. They do not run on a
  push to a working branch, and Dependabot pull requests are switched off, so that no e-mail is sent for work in
  progress.

## Fourth release (23 November 2026): what changed

Seven packages, seven independent reviews (85 findings, 29 of them important), seven fix packages, then a package
that put the commodity page back in order, a review of the data as a whole (two important findings, both fixed),
a review of the site on the production build (13 findings, two of them important: country pages far too tall on
a desktop, a search that accepted unrelated words; all corrected) and a second reviewer who checked those
corrections on the final build.

### Country pages

- A page for each of the 239 countries and territories of the index and one for the European Union, built from
  the full tables: every line a country has in any table, with its rank, its share and its series by year. One
  file per country, loaded when the page opens; 224 pages have figures, 16 say that no table names the country.
- Two figures that say what they are: the largest export of all goods (from an extract of the CEPII BACI archive at
  four-digit headings) and the largest raw-material export among the atlas's commodities.
- Net position, first three customers and suppliers and a concentration index per commodity; imports over
  consumption where a published consumption figure of the same unit and year exists.
- A freight block: tonnes by mode, typical ports with their basis, and the share of the country's seaborne trade
  that has to cross each passage, capped as the chokepoint pages are.
- The ten largest exports and imports of all goods. Heading names come from the six-digit descriptions of the
  CEPII BACI product list (the official heading texts of UN Comtrade may not be redistributed).
- The European Union has a page that lists its members, and each member links to it.

### Commodity pages

- **One order for every commodity.** Key figures, price and alerts; the core tables, open (production,
  consumption, exports, imports, reserves); main flows and seaborne lanes; then every other block folded to one
  line. A default page is now 0.60 to 0.89 times as tall as in the third release (ten pages measured by the
  release reviewer: copper 0.60, LNG 0.61, crude oil 0.64, sugar 0.68, cocoa 0.71, wheat and lithium 0.73, steel
  0.78, tin 0.84, LPG 0.89).
- **Energy.** Monthly crude production by producer to mid-2026 with the lowest month of 2026 against the 2025
  average, OECD imports by origin, petroleum stocks with days of cover, oil demand by month, from the EIA file. A
  month without a figure in the file is shown as "no figure", never as zero. LPG consumption includes the United
  States, converted from EIA's own series in barrels per day and labelled "Atlas conversion" wherever it is
  printed.
- **Agriculture.** USDA's 2026/27 forecast beside its 2025/26 estimate, with the month of the report; a balance
  per crop (area, yield, stocks, stocks-to-use, world excluding China); production of the 27 EU member states
  (FAOSTAT) and their customs trade split inside and outside the EU; a gap note for Russian grain that separates
  what customs data record from what the atlas estimated.
- **Metals.** Apparent consumption of refined copper, primary aluminium and crude steel (Atlas estimates, shown
  without ranks, with the large importers that have no production line named in the note); the two USGS years
  side by side; customs value and unit value; concentration figures; United States net import reliance (USGS).
- **Lanes for eight more customs groups**: lead concentrate, unwrought lead, unwrought zinc, tin metal and ore,
  cobalt, lithium, rare earths. Groups under 1 Mt a year are shown in kt everywhere. Gold, silver and
  platinum-group metals are not drawn (they move mostly by air) and the map says so.

### Engine

- 42 customs groups, 2,617 main lanes, 35 mixed, 271 history-only; 25,847 recorded pairs; main lanes carry 85.5%
  of the 7,923 Mt of 2024 seaborne trade.
- Transit rows follow their page cargo by cargo and buyer by buyer (Kazakh coal through Ust-Luga for Morocco and
  the EU only; Paraguayan soybeans and corn through Nueva Palmira, meal and oil through Rosario). No lane is drawn
  from the wrong coast of a country for the new groups. Seaborne tonnage not routed: 48.5 Mt (64.2 Mt before).
- One cleaning rule for lithium rows declared at the price of an ore, read by every file.
- 120 Atlas corridors chosen by tonnes: named routes cover 66.0% of seaborne tonnes (59.9% in the third release).
- One module holds every physical constant with the page read that gives it.

### Search, downloads, events

- A search field in the top bar (a button on a phone) over commodities, countries, routes, chokepoints, vessel
  classes, assets, ports, events and price series, with lists by kind that work from the keyboard.
- CSV downloads on tables, flows, price selections, chokepoint series and monthly series, each row with its
  source and licence; no download where the terms of a source are not confirmed (the uranium table of the World
  Nuclear Association). Copy link and Copy citation on every page; the Prices selection is in the address.
- 80 events (33 added: agricultural export restrictions, energy episodes, metals trade measures, freight
  milestones), every text read against the pages it cites; an events section per page; an alert can point to
  several events.

## Third release (23 November 2026): what changed

Every package below was implemented, reviewed by an independent reviewer who recomputed its figures from the raw
files, corrected, and rebuilt. The six reviews produced 71 findings, 27 of them important. They were fixed before the
release, except one that is outside this wave (event texts that their cited page does not support) and a few fixed
in part, all listed under "Known limits".

### Tables and history (wave 4)

- **Every country in every table.** A table shows its first 10 rows, a line "Rest of world" (with the number of
  countries it holds) so that the shares add up to 100%, the USGS "Other countries" line where the source has one,
  and "Show all (N)". The map colours every country that has a value. The 20 stored flows can all be shown.
- **History by country and year.** 38 history files hold the series behind the tables: CEPII BACI exports and
  imports 2005 to 2024, EIA annual series, USDA marketing years 2005/06 onwards, and the two years of the USGS file.
  With a History year, tables and country colours show that year where a series exists and say so where none does
  ("2025: no series for 2010"). Each row has a trend line; each table has the world total by year.
- **Rules that keep the series honest.** A year without a figure is never read as zero. The USDA "European Union"
  row is labelled for what it holds each year (with the United Kingdom up to 2015/16) and its trend line breaks at
  the change. A figure far out of line with the years around it is shown in the note with its source and is not
  ranked (four values, among them United States LPG consumption of 2021: 148 Mt against 43 Mt the year before).
  Caveats stay on a past year. The spodumene estimate starts in 2021, as its lanes do.
- **Largest changes.** A block per commodity with the five largest increases and decreases of exporters and
  importers between two years, and a sortable "Change" column in the lane table.

### Prices (wave 4)

- 136 series instead of 45: 13 more World Bank columns, 16 World Bank price indices, 46 annual real-price series
  (constant 2010 dollars, the World Bank's own deflator) behind a "Real prices" switch, 14 annual USGS prices
  (lithium, manganese, rare earths, bauxite, alumina, cobalt, palladium, rhodium), iron ore split into its spot
  series (from 2006) and the earlier annual contract prices.
- What each price measures, and the dates its basis changed, are read from the source's own description sheet and
  drawn on the chart. Years of twelve identical values, gaps in daily series and the source's own estimates are
  marked. No basis note holds a remark that the source does not make.
- A price board (last value, changes over 1 week, 1 month, 3 months, year to date and 1 year, position in the
  52-week range), the latest price on each commodity page, 14 spreads and ratios.
- A unit test proves every series against its raw file by header text.
- The weekly job runs after the EIA release (Wednesday evening, retry on Thursday), refuses a workbook whose
  columns changed, records a late series, and closes a series the publisher stopped without raising an alert for
  ever.

### Freight (wave 4)

- **120 Atlas corridors** generated from the table of recorded pairs, beside the 103 hand-written routes: named
  routes now cover 59.9% of the 2024 seaborne tonnes (45.1% before). Steel, manganese, alumina, sugar, rice and
  rapeseed have routes. A generated route takes ports, class, distance and passages from its largest pair, so the
  route page and the Route finder agree; it is drawn thinner, has its legend entry and never carries a benchmark
  code. Coverage per group is written to `pipeline/freight/QA_routes.md` at each build.
- **Chokepoint status board**: every passage with its transits and estimated tonnes over the last 28 days against
  its 2023 average (opened from any chokepoint page). A CSV of every flow that crosses a passage.
- Route pages say what the Route finder gives for the same corridor; the two stand-in Capesize traces say that
  their distance is not theirs.

### Alerts and events (wave 4)

- **Alert banners follow the data.** Severity comes from IMF PortWatch (28-day transits against the 2023 average:
  high from 60% below, medium from 25% below). Commodities and countries come from the chokepoint estimates and the
  pairs tables, with a stated addition where customs data cannot name a country (Iran, Yemen). On a commodity page
  the banner gives the share of that commodity's seaborne trade through the passage. Banners are compact; the
  detail is behind "Details".
- **Texts checked against their source.** The three alert texts and the three events they point to were read
  against the pages they cite on 23 November 2026 and rewritten where the page did not support them; a text that
  was not checked carries no date.
- **Events are linked** to commodities, countries and assets by a tested rule, listed in an "Events" section on
  commodity, country and route pages, and filtered on the timeline by the chosen commodity (general shipping events
  always stay). An event page shows the price of its commodities one and three months later.
- **PortWatch update**: only the days after the last one stored are downloaded; the daily table is a working file
  kept outside the repository. The About window has "What changed" (with an Atom feed), the freshness of each data
  family and the publication calendar of the sources.

### Infrastructure (wave 5)

- 207 assets added, 501 in all: 35 refineries, 12 fields, 28 LNG import terminals, 1 LNG export plant, 2 pipelines,
  104 mines and 25 smelters. Each figure was read on a page and re-read by a reviewer; most mines and smelters come
  from the USGS Minerals Yearbook country reports (public domain).
- 251 operating, 6 damaged, 6 suspended, 238 "not stated" (no page read says whether the asset runs).
- The trade engine reads the new LNG terminals: six countries have a sourced LNG discharge port.
- The lists of the notices that follow the data (assets adapted from Wikipedia, articles cited, points taken from
  OpenStreetMap) are generated by `pipeline/common/notice_lists.py` and checked by a test.

## Second release (23 November 2026): what changed

### Trade-flow engine (wave 2)

- **Sea, land or both.** One rule decides the mode of every recorded pair, by cargo family: sea,
  sea through a sourced port of another country (landlocked ends), mixed sea and overland (the
  split is not known: Russia to China crude and coal, for example), or overland. Mixed pairs are
  drawn dashed and stay out of seaborne totals and chokepoint shares.
- **Lanes chosen from the latest year.** 2,400 main seaborne lanes (1,334 before), 35 mixed lanes
  and 182 history-only lanes, in 34 customs groups. Main lanes carry 85.4% of the 2024 seaborne
  tonnes (63.4% before); the rest is listed per exporter as "Other destinations".
- **A table of every recorded pair.** 23,853 pairs of 2024 with mode, ports, class, distance and
  passages. The Route finder answers for any of them and says plainly when a flow is overland,
  mixed, not routed or not recorded; it can start from the destination and keeps its question in
  the link.
- **Typical ports with their basis.** Ports are given per cargo family, role and coast, each with
  the basis the reader can see: 69.7% of the pair-end tonnage rests on a page that names the cargo
  at the port, 22.4% still on the port used before with no page read ("no source page yet"), the
  rest on a general port of the country or the nearest seaport. Wrong ports were replaced (food no
  longer lands at oil terminals; Libyan crude at Ras Lanuf, Indonesian coal at Tanjung Bara,
  Mozambican coal at Beira and Nacala, United States imports at the ports of entry of the EIA file).
- **Routing.** Passages after the antimeridian are detected; draught limits apply by class; no
  routing along 50 S; Cape Horn only for the South Pacific; the Johor and Kanmon straits are closed
  to through routing. Parallel passages (Sunda, Malacca with Singapore, Lombok with Makassar;
  Taiwan Strait, Luzon) are shown as "One of"; 29 lanes whose main port option avoids such a group
  print "May also cross" for the option that does not.
- **Chokepoint shares as "at least" and "up to"**, over every recorded pair and every group (490
  estimates on 20 of the 30 chokepoint pages, 77 before), capped by IMF PortWatch volume where it
  applies, with a note where the atlas figure exceeds the traffic PortWatch counted that year. An
  estimate is kept when the figure the page prints reaches 2% of the seaborne trade or 1 Mt.
  Hormuz crude reads at least 27.2%, up to 32.1% (21.2% before); refined products 20.7% (2.4%
  before).
- **Customs data.** Iranian crude moved out of "Other Asia"; duplicated Qatari LPG rows dropped;
  isolated unit-value anomalies of bulk cargoes re-estimated from the declared value and labelled
  "Atlas estimate" (bauxite from Guinea to China in 2023, for example); twelve checks against EIA,
  USGS and USDA written to the QA file; caveats for origins that customs data record badly, worded
  as hypotheses.
- **Site.** Lane page with ports, sources, coast options, passages and alternatives; sortable lane
  table with CSV download; Suppliers and Customers tables on country pages; estimates printed
  with two significant digits and their mark.

### Commodity pages (wave 3)

- Natural gas is ranked on EIA volumes in bcm, no longer on customs tonnes.
- LNG shows the GIIGNL world total beside the customs total; LNG tables carry no world rank.
- Crude oil, gas and LNG key figures carry a second unit, labelled "Atlas conversion" with its
  factor.
- Chilean copper concentrate, declared in contained copper in some years, is re-estimated at
  Peru's unit value times the median ratio of Chile's own unit value to Peru's in its regular
  years: Chile is the first exporter (12.4 Mt in the file, printed "12 Mt, Atlas estimate")
  instead of the second.
- Gold, silver and PGM are shown in fine-metal equivalent (declared value over the annual average
  price), with the customs gross weight beside it.
- Lithium has a spodumene table (Australia, Zimbabwe, Brazil to China, Atlas estimate) and lanes;
  nickel has a ferro-nickel table and lanes, and laterite ore is no longer flagged as a misreport.
- Steel and gold tables keep the USGS "Other countries" line; cobalt is no longer labelled ore;
  bauxite and tin state their known gaps; urea production is in product tonnes (FAOSTAT) and
  potash production is converted to the unit of its trade; cocoa cites the ICCO total beside
  FAOSTAT; coffee, cocoa and cotton are in Mt everywhere.
- 17 USGS tables whose country lines sum above the published world total (rounding, or a total
  the publisher rounds down) compute their shares on the sum of the lines; the published total
  stays printed.

### Infrastructure layer (first part of wave 5)

- 294 assets on a new schema: nameplate capacity apart from dated production, exports or
  throughput, each figure with its own year ("year not stated" when the source gives none); the
  month a page was read is never shown as the year of a figure.
- A status on every asset: 212 operating, 6 damaged, 5 suspended, 71 "not stated" (no page read
  says whether the asset runs: nothing is assumed).
- Corrected at their source: seven United States refineries (EIA Refinery Capacity Report), three
  Kuwaiti refineries, LNG plants and their phases, twelve LNG export plants added, Druzhba and
  Keystone redrawn, several coordinates, operators and commodity tags.
- History mode dims an asset that was not yet open in the selected year (it stays drawn).
- A validator for the layer and its documentation in `pipeline/infrastructure/README.md`.

## First release (22 November 2026)

Price explorer (date lookup inside a month, no Brent fallback, three series); History (events to
2026, one lane width scale per commodity, pages follow the year); links, tab titles and keyboard;
About window with sources and licences; phone and tablet layouts; chokepoint pages for the 28
IMF PortWatch passages with vessels and tonnes; class shares only where their basis holds; "all
coal" wording; licence files (MIT for code, CC BY 4.0 for the atlas's own figures).

## What the atlas contains today

- **Freight (the core)**
  - 20 vessel classes (dry bulk, tankers, gas carriers, and one container class for the bagged and
    boxed cargoes), 14 with a standard vessel, 16 with the world fleet of their ship type (the chemical tanker and
    the three gas carrier classes have none).
  - 301 routes: 90 Baltic benchmarks (85 active, 5 ended) with their definition, 43 heavy
    non-benchmark routes written by hand and 168 Atlas corridors generated from customs pairs. 255 have
    a corridor share of seaborne trade and 261 a 2005 to 2024 volume history; the others say why.
  - 71 customs groups with seaborne lanes on real sea routes: 3,735 main lanes, 57 mixed lanes,
    572 history-only lanes; a table of 36,072 recorded pairs (25,923 by sea, 2,725 through a transit
    port, 108 mixed, 7,316 overland). Two ports up a river (Rouen, Bremen) carry a river leg.
  - Metallurgical coal by pair of countries from the exporters' own statistics (Queensland and the United
    States, 63 flows of 2024), beside the customs flows of all coal.
  - The latest months of trade as the reporting countries declare them: 53 group files, 355 reporters and 1,557 series on 8 December
    2026 (Eurostat Comext 314 reporters and 1,018 series, the US Census Bureau 36 and 478, UN Comtrade 5 and 61), the latest month
    being September 2026 (October 2026 for the United States, August 2026 for India), a block on the lane pages and a folded table
    on the commodity pages, beside the yearly flows and never added to them, with the comparison with the yearly figure of the pair
    where it lies outside the usual range.
  - A route finder for every recorded pair, and a voyage calculator on the 259 routes that are laden voyages
    (freight that covers a typed hire, time-charter equivalent of a typed freight; no rate is printed).
  - 30 chokepoint pages: the 28 passages counted by IMF PortWatch (weekly series since 2019,
    vessels and estimated cargo tonnes), plus the Singapore Strait and Cape Horn; 20 of them carry
    Atlas estimates of the cargo that has to cross or may cross (967 estimates), compared with
    IMF PortWatch's volume once per ship type; a status board of all passages.
  - 80 disruption events from 2008 to 2026, each text read against the pages it cites, linked to
    commodities, countries and assets, and three alert banners whose severity and lists follow the
    data.
  - 31 shipping companies by segment (12 with a dated figure).
  - The shares of the largest customs districts of export on the lane pages of the United States' exports, for 12
    customs groups (a statistic of the country's exports, not of the lane's cargo); official notices on the Panama
    Canal and Suez Canal pages; the EIA's quarterly flows through eight passages.
- **51 commodities**: production and reserves (USGS, EIA), agriculture (USDA PSD, FAOSTAT), trade
  and flows (CEPII BACI 2024, and the latest months as declared), every country in every table, series by country and year, monthly
  energy series, crop balances, metals consumption estimates, 404 company entries (108 with a dated figure; a
company listed on several pages counts once on each).
  On their pages since the nineteenth release: coal by type, by pair and by port on the two coal pages and production
  by rank on the Thermal coal page, the pace of the weekly US export inspections of wheat, corn, soybeans and sorghum,
  the study groups' seven world figures of copper, lead and zinc, and output against capacity for aluminium.
  Energy (7): Crude oil, Refined products, LNG, Natural gas, LPG, Thermal coal, Uranium.
  Metals and minerals (23): Iron ore, Metallurgical coal, Steel, Ferrous scrap, Pig iron & DRI, Copper,
  Aluminium, Bauxite & alumina, Nickel, Zinc, Lead, Tin, Lithium, Cobalt, Rare earths, Manganese, Chromium,
  Ferro-alloys, Molybdenum, Graphite, Gold, Silver, Platinum group metals.
  Agriculture and fertilisers (21): Wheat, Corn, Barley, Sorghum, Soybeans, Soybean meal, Soybean oil, Rice,
  Pulses, Sugar, Coffee, Cocoa, Cotton, Palm oil, Sunflower, Rapeseed & canola, Potash, Phosphate, Urea &
  nitrogen, Sulphur, NPK fertilisers.
- **740 infrastructure assets**: 273 ports, 175 mines, 108 LNG terminals, 68 refineries, 44 smelters, 39 fields, 31
  pipelines, 2 storage hubs. 210 ports carry the facts of their World Port Index entry (depths, maximum vessel,
  harbour, tide, pilotage) beside the limits of the page they cite, and 163 ports their weekly traffic as IMF
  PortWatch counts it (port calls and estimated tonnes by ship type since 2019, read each week). The 83 ports added
  for the lanes have a page, a position and commodities, 72 of them the facts of their World Port Index entry, and no
  figure of output or capacity, no status and no weekly series.
- **Country pages** for 239 countries and territories and for the European Union (of these 240 pages, 227 with
  data, 226 of them with a figure).
- **Prices**: 164 series, 116 of them listed (World Bank monthly since 1960, annual averages and annual
  real prices, World Bank price indices, EIA daily (twelve series), the IMF's monthly uranium, cobalt,
  palladium and molybdenum, USGS annual (among them an index of steel mill products), the EIA's annual
  export unit value of metallurgical coal, three freight indicators), a price board of 84 series, lookup
  by date; an explorer with a log scale, units for 54 series, a currency for 54 monthly series, a 12-month
  average, a seasonal pattern and a volatility tile, and a place where a price is quoted for 11 series.
- **Search** over every kind of page, companies included, with trade names and abbreviations; CSV
  downloads with source and licence on each row, copy link and copy citation.
- **History**: a 2005 to 2024 timeline of flows, with events to 2026.
- **78 registered third-party sources**: every figure shown comes from one that is free to read, and two of
  them (the Shanghai Shipping Exchange, the Grain Transportation Report datasets of the USDA Agricultural Marketing
  Service) are only linked, with no value shown; plus the atlas's own entry for its estimates and conversions. The
  three of the latest months of trade (Eurostat Comext, the US Census Bureau's monthly files and UN Comtrade's monthly
  imports of India) keep "terms to be confirmed" and no download.
  The two lists of proved reserves of oil and gas (Wikipedia's lists, read since the eighteenth release) carry the
  same mark and have no download. So do the weekly grain export inspections of the USDA, and the pages of the Panama
  Canal Authority and the Suez Canal Authority that the passage pages cite; of these, the two entries of the pages
  that the atlas links and describes in its own words (Panama's lake and tolls pages, Suez's circulars and statistics
  pages) show no value of those pages either: counted with the two named above, four entries are linked with no value
  shown. The study groups' press releases (ICSG, ILZSG) are shown as reasonable extracts, each marked preliminary or
  forecast, and offer no download.
- **A release number and release notes** in the About window, a "Report an error" button on every page, and a
  "Quality" tab that shows which blocks each commodity page holds (377 of the 469 that apply).
- **The map**: names of 239 countries, of 68 oceans, seas, bays and gulfs and, from zoom 4.2, of the 709 point
  assets; a "Reset view" button; a scale bar in nautical miles from zoom 4; particles on every copy of the
  world in view; three layouts (phone, tablet from 761 to 1,024 px wide, desktop); a notice on the boundaries
  the map draws.

## Decisions of the owner

- Interface: all layers and all infrastructure types on by default; every asset drawn at every
  zoom, icons may overlap; Freight under "Routes by vessel class"; Controls and Legend open on
  load, each behind a button that stays in its corner; clicking a country isolates it; compact
  layout; no attribution box on the map (credits are in the About window).
- 22 November 2026: Wikipedia is an accepted source for now. When truly no free source gives a
  figure, the atlas may publish its own estimate, labelled "Atlas estimate" with its method.
  Code under MIT; the atlas's own derived figures under CC BY 4.0.
- Three visual style proposals were sent as images. The owner chose the first, "Nautical", on 4 December 2026, and the
  seventeenth release built it (see that date below).
- 24 November 2026:
  - **Baltic Exchange.** The facts are kept as they are (route definitions, index weights, status and standard
    vessels stated in the atlas's own words, each with a link, no index value), with attribution and without
    asking the Baltic Exchange for written consent. The owner was told that the site and the repository are
    public today.
  - **Alerts.** Issues are enabled on the repository and the owner watches it, so a failing update reaches the owner
    as an issue.
  - **BLS.** The owner opened the BLS copyright page in a browser and reports "Public Domain: Citation
    Requested", the terms the registry already quoted from FRED's page of the series. A free BLS key is created
    only if the keyless quota fails on GitHub: it did not on 25 November 2026 (the BLS answered the job without
    a key), so none is asked for now.
  - **SEC EDGAR.** The owner accepts that a contact address is sent to the SEC, and to nobody else, when its
    filings are read. The owner set it in person as an environment variable (`SEC_CONTACT_EMAIL`) that the reading
    script takes its `User-Agent` from; the address is written in no file of the repository. The company
    entries without a figure will be read on sec.gov under these rules in a later round.
  - **Pace.** Several packages may run at the same time.
  - **Lines under the charts.** "Drag to zoom · double-click to reset" and the like stay under the charts of the
    passage pages and of the price drawer: the rule against hint text does not cover them.
  - The owner downloaded by hand and handed over four files that the machine could not fetch: Queensland's coal
    sales and coal production workbooks, the historical tables of Australia's Resources and Energy Quarterly
    (all CC BY 4.0) and the World Port Index of the US National Geospatial-Intelligence Agency, taken from the
    Internet Archive's copy of 29 September 2026 of the publisher's download address because the publisher's
    site was in maintenance (its terms could not be read: the registry says "terms to be confirmed").
    They fed the metallurgical coal by pair (seventh release) and the port facts (eighth release).
- 25 November 2026: **IMF PortWatch.** The IMF's terms page (read again that day) allows the reuse of its
  statistical data with attribution and also says that the IMF "prohibits bulk download of information by
  automated technology without explicit permission"; no page read says whether PortWatch's public data service
  comes with such a permission. Asked, the owner decided: keep reading PortWatch as a person would, in small
  pieces, one request at a time and slowly, and credit it. What was done with it, the figures being the
  script's and not the owner's: since the seventh release the update script waits 8 to 14 seconds between two
  pages and never less than 8 seconds between two requests (a test keeps it from being made faster), NOTICE.md
  quotes the terms and the decision, and the weekly traffic per port will be loaded the same way, a few ports
  at a time.
- 25 November 2026, four answers:
  - **EIA daily spot prices.** The owner opened the EIA's table of petroleum spot prices in a browser and read
    the line under it: "Source: Refinitiv". The EIA's definitions page of the natural gas prices gives "Spot
    Price: Refinitiv, an LSEG business." No page read says whether prices credited to Refinitiv may be
    redistributed (the EIA's "Copyrights and Reuse" page lets anyone "use and/or distribute any of our data" and
    says that "protected items" need "the written permission of the copyright owners"). Asked whether to keep the
    eight daily series, credited to the EIA with Refinitiv named as its source and without their CSV download,
    or to remove them, the owner answered: keep them, saying where they come from. Done in the ninth release;
    the registry says "terms to be confirmed" and no text calls these series public domain any more.
  - **"Report an error".** The owner tried the button and reports that it works.
  - **The World Port Index's page.** The owner opened the publisher's page again on 25 November 2026 and sent
    what it shows: "MSI IS CURRENTLY UNDER MAINTENANCE", with "Please take advantage of the helpful resources
    linked here", among them a link "World Port Index CSV"; no terms of use, no copyright notice and no edition
    are on the page. The terms of the file therefore stay "to be confirmed". The link did not give the file when
    the owner tried it, and the Wayback Machine's availability service, asked the same day, names the capture of
    29 September 2026 as the closest to that day: the atlas already uses the latest archived copy.
  - **Two choices put to the owner.** Asked whether the voyage calculator may start from the speed and fuel of the
    Baltic standard vessels, and whether the port series that read very low (Odesa, Kharg Island) should stay
    on the pages, the owner answered with a question: why would they not be kept? The owner was then given the reasons
    against (the Baltic Exchange's terms restrict the reuse of its content; a visitor may take a low count for
    the port's real traffic) with the recommendation to keep both, and has not asked for a change since. Both
    stay as they are, with PortWatch's own warning under every series, and both stay listed among the choices
    to confirm.

- 3 December 2026:
  - **Eurostat.** The repository keeps Eurostat's answers of the monthly reading as received (the working file
    `pipeline/cache/monthly_comext.csv.gz`: by month, reporter, product code and partner, in hundreds of kilograms), with the
    source acknowledged (the registry, `NOTICE.md` and the meta file beside the cache). The alternative that was put to the owner,
    keeping only the atlas's sums by group, was not chosen. The owner's words, translated: "Eurostat: we keep it, with the source
    mentioned." The site still offers no download of these series.
  - **UN Comtrade's licence agreement and the United Nations' terms of use.** The atlas's own requests to the agreement's page
    had been refused. The owner opened it, logged in with a free account, and handed over a copy of the page (seven pages,
    saved on 3 December 2026); the registry, `NOTICE.md` and `METHODOLOGY.md` now quote it. The owner also saved the United Nations'
    general terms of use (`https://www.un.org/en/about-us/terms-of-use`), which the licence agreement says apply in addition and
    which the atlas could not read itself (the site refused its request for the robots file twice). These are readings that
    the owner made possible, not a decision on what the atlas may publish: see the choice on India's monthly series.
  - **UN Comtrade: no written permission is asked for.** Told that only an answer in writing from the United Nations Statistics
    Division would settle whether the atlas's use needs a permission, and offered a draft of the message, the owner decided not to
    ask. The owner's words, translated: "we are not going to ask them."
- 4 December 2026:
  - **The visual style.** Of the three proposals put forward as images, the owner chose the first, "Nautical". The words,
    translated: "the 1 is great!!!", then "for the visual style". The seventeenth release built it. That evening, sent captures of
    the built site, the owner asked when the style would be on the site and was told: this evening, once the checks pass; the
    owner was also told where the built site differs from the image (the section of that release).
  - **The questions of the thematic releases.** Asked the list of questions that the designs of the next releases had left open,
    the owner gave one answer for all of them. The words, translated: "for the questions do everything for the best, where we can
    have the most data; make it so that for each question we take the solution that adds information (without making the map
    unreadable: one must click on the button on which one wants more information when it is too niche), provided that we send no
    e-mail or anything; we take as much data as possible without contacting anyone, and give me the links for the things I must
    download by hand". And on where new things go: "if they are visuals, do the most relevant: one more button to hide them? one
    more line in the left tab? if it is detailed information, put tabs in the right tab when one clicks on something, like 'news'
    that unfolds when one clicks on it; do the most relevant for the user's ergonomics, with a maximum of data all the same". Read
    as: for every open question the option that adds information; the map stays readable, the niche detail one click away; no
    message and no request is sent to anyone; what only a person can download, the owner downloads by hand from a link. The files the
    owner downloaded that day are kept outside the repository, each with a note of where it came from, and serve the later releases;
    none is read by this one.
- 8 December 2026:
  - **Global Energy Monitor's download form.** The workbooks of Global Energy Monitor are downloaded through a form. Asked whether
    the form sets a condition beyond the CC BY 4.0 licence of the workbooks, the owner answered "Non" (no). The extracts kept from
    the workbooks stay as they are: the source is named and the figures are marked "data adapted" where the atlas sums or selects.
    Nothing is narrowed by this answer; the capacity tables of the LNG page rest on it.
  - **The repository secret for the weekly reading of gas storage.** The owner created the repository secret `GIE_API_KEY`, for a
    weekly reading of gas storage that no release has built yet: no step of the update jobs reads it. The list of secrets cannot
    be read from here, so this is the owner's word.
  - **The study groups' disclaimer pages.** The site of the copper study group refused the atlas's request for its robots file on
    8 December 2026 (HTTP 403, twice), and nothing was read from it by another route. The owner then saved, in a browser,
    the disclaimer pages of the copper group and of the lead and zinc group, and handed them over as files. Neither page holds a
    sentence on reuse: each disclaims warranty and liability. They restrict nothing that the groups' copyright pages allow
    (reasonable extracts for the purpose of comment, the group acknowledged as the source), and the figures of the study groups
    that this release shows stand on that permission. These are readings that the owner made possible, not a decision on what the
    atlas may publish: see the choice on the study groups' figures.
- 9 December 2026:
  - **What this release holds.** The owner said how far the work should go. The words, translated: "you can finish freight,
    agriculture, the nineteenth release and the final tidying that was missing; in short, carry on where you were, just enough to
    put the nineteenth release online; for the rest we will take everything up again later". It was read as follows. The release
    holds the work of the freight and agriculture lines that the owner names and the work of the metals and energy lines that was
    already finished, all of it joined, with the corrections that the reading of the joined tree asked for; no further piece of
    those lines is begun for it. The tidying that the owner names is of working notes kept outside the repository. The rest waits
    for the owner's word. The owner did not name the small points that the reading of the eighteenth release left: leaving them
    for later is a choice made without the owner (see the choices of this release).
- 20 December 2026:
  - **The work is taken up again.** The work on the atlas had stopped on 9 December 2026. On 20 December 2026 the owner wrote,
    translated: "you can pick up where you were and continue", and, a few minutes later, asked that nothing that had happened
    between the two days be forgotten. It was read as follows. This release comes first, with what those days ask of it: the data
    updates of 10 to 17 December are joined to it, the three faults that they showed are corrected, and the EIA's changed file is
    recorded under Known limits. Then the work that waited for the owner's word since 9 December goes on. The owner may read
    these words otherwise.
- 22 December 2026:
  - **The EIA's key and its agreement.** The owner created the key of the EIA's interface for programs and says it is stored as
    the repository secret `EIA_API_KEY`. The owner handed over the text of the EIA's Application Programming Interface Terms of
    Service Agreement, read in a browser that day, and confirmed that it was copied from the page that the register of sources
    has cited since 25 November 2026 (https://www.eia.gov/opendata/terms-of-service.php, read by the owner in a browser on 22
    December 2026). No program asks that page, and nobody compared the page with the text: this rests on the owner's word.
  - **The program that reads the interface.** The owner was asked whether the reader may call the program curl under its own
    name, since the edge of the EIA's interface refuses the client name that the update jobs send and accepts curl, and left the
    choice to the orchestrator (the owner's answer, translated: “do what is best for the project”), which kept curl: it is the
    EIA's own interface for programs, used with the key that the owner registered, and its terms allow a service that retrieves
    and displays EIA data; curl names itself truthfully and no other name is ever tried; the load is two requests a run, spaced,
    with no retry of a refusal; without it no scheduled job can read the EIA and the daily prices would stay frozen. With it go
    these limits: a refusal of curl is recorded and nothing works around it; the exception to the rule of the downloader is
    written in the open, in the docstring of `pipeline/common/fetch.py` and in `docs/UPDATING.md` ("A site that refuses
    the downloader"); it is withdrawn at the first objection of the EIA.

## Choices made without the owner, to confirm

These were needed to finish the work; each is reversible.

1. Publishers whose tables are free to read but not free to copy (GIIGNL, IGU, worldsteel, World
   Gold Council, ICCO): one headline figure each is cited with publisher, year and link; no table
   is copied.
2. A refinery named by the EIA or by Wikipedia at a coastal place counts as a page for the crude
   discharge port of that country (South Korea, Japan, the Netherlands, Spain, Italy, Indonesia,
   Malaysia, Thailand).
3. Saudi crude: Yanbu, on the Red Sea, is a load option only for buyers reached westbound (Europe,
   the Mediterranean, the Atlantic side of the Americas), from the EIA country brief (a record
   18% of Saudi seaborne crude exports loaded at Yanbu in 2024). Hormuz crude therefore reads "at
   least 27.2%".
4. A passage is "may cross" only inside the listed groups of parallel passages, when only some
   port options cross it, and at the Korea Strait (south of Japan is a real choice). Elsewhere the
   shortest route under the class limits counts; the pages of Lombok, Makassar, Dover, Singapore,
   Ombai and Luzon name the route of similar length that is not counted.
5. Infrastructure: "operating" needs a page that describes the asset as running; otherwise the
   status is "not stated". In History mode an asset not yet open is dimmed, not hidden.
6. A few coordinates come from OpenStreetMap (attribution in the notices); the terms of the
   Norwegian Offshore Directorate could not be read and are recorded as "terms not read".
7. Smaller rules set during the last review, each one line to change:
   - a USGS table computes its shares on the sum of its lines only when that sum exceeds the
     published world total by more than 0.05%;
   - the floor of a chokepoint estimate (2% or 1 Mt) is tested on the figure printed after the
     PortWatch cap, which drops four small entries (soybeans at Suez and Bab el-Mandeb, soybean
     meal at Bab el-Mandeb, palm oil at Torres);
   - the container class is given a band of 0 to 24,000 TEU and a typical ship of 12,000 TEU, an
     Atlas convention (no free source gives a typical size per cargo);
   - the spodumene load ports cite a company filing (Bunbury) and trade-press pages (Esperance,
     Port Hedland, Vitoria); Beira, for Zimbabwe, is the general port of the country;
   - when the freight step of the annual job fails after a new CEPII BACI file was installed, the
     old cache is restored and the next monthly run downloads the file again (2.4 GB).
8. Third release, each reversible:
   - Generated corridors: at most 120, 12 per customs group, aiming at 70% of each group's seaborne tonnes; an end
     is named after a country when it carries 80% of the tonnes of that end.
   - Alerts: severity against the 2023 average of IMF PortWatch (high from 60% below, medium from 25% below); a
     commodity is listed from a 10% share or 50 Mt through the passage, a country from 15% of one commodity or 20 Mt
     of cargo; Iran (Hormuz) and Yemen (Red Sea) are added by hand with the reason shown. No GitHub issue is opened
     when a threshold is crossed.
   - The daily IMF PortWatch table is a working file of the weekly job, kept for 90 days as a workflow artifact and
     not in the repository (a signed-in GitHub user can download an artifact of a public repository; NOTICE.md says
     so). The alternative is to download the whole table every week, as before.
   - History: a figure far out of line with both neighbouring years is not ranked and is quoted in the note; in
     that year the shares are computed on the world total without it.
   - Prices: the two remarks that no page of the source supports (Brent before the mid-1980s, Japanese LNG
     indexation) were removed; cobalt opens on the IMF's monthly series (see entry 19); a series the publisher
     stopped is closed without an alert; overlapping dates in the source's description (Richards Bay coal) are
     quoted, not resolved.
   - Infrastructure: capacities of the USGS Minerals Yearbook are labelled "basis not stated" (the reports do not
     say whether a figure is the facility's total or an owner's share) and are ranked apart; an LNG terminal listed
     in the GIIGNL annual report is "operating" at the date of the report; two floating terminals at Port Qasim are
     drawn about 1 km apart because no page gives their positions.
   - Gold, silver and platinum-group metals move mostly by air: no air arc is drawn. Russian wheat, which customs
     data understate, gets a gap note and no fitted estimate. Every freight route stays drawn when a commodity is
     chosen.
9. Fourth release, each reversible:
   - Constants (densities, energy contents, conversion factors) live in one module, each with the page read that
     gives it. One has no page yet: 111.2 km per degree of latitude, used to measure distances.
   - Belarusian potash to China is counted as seaborne with a caveat that part of it moves by rail. A pair whose
     port no page supports is "not routed" and is not drawn (Kazakh coal to Turkey and India, 3.7 Mt).
   - A lane of the boxed cargoes and of lead concentrate may not leave from the wrong coast of a country: a pair is
     not routed when its sea route is more than 1.8 times the straight distance between its two ports, the port of
     one end has no page that names the cargo, and another port of that country reaches the other end in under 60%
     of the distance (or the port is only the country's nearest seaport).
   - Generated corridors are ranked by tonnes after each group named in the audit has its first one. Aluminium,
     refined copper, zinc concentrate, nickel intermediates and the minor metals have no generated corridor
     under the cap of 120.
   - A member state of the European Union keeps USDA's figure for the EU on agricultural trade maps (USDA does not
     publish the members); the EU page and the member tables come from FAOSTAT and customs data.
   - A month missing in the EIA import series is shown as "no figure", not as zero. The fall of Kuwaiti crude
     output in 2026 is a note on the series, not an event.
   - LPG consumption: the United States is added by converting EIA's series (barrels per day) with the density of
     propane; the world total moves from 304 to 348 Mt and every figure that includes the conversion says so.
   - A lithium customs row declared under 1,500 USD per tonne is an ore, not a chemical, and is left out of the
     lithium tables, flows and history (this also removes Canada to China in 2018).
   - Stocks-to-use is ending stocks over domestic consumption plus exports; USDA's words "estimate" and
     "forecast" are used instead of its abbreviations.
   - Heading names of the all-goods tables are derived from the six-digit descriptions of the CEPII BACI product
     list; the official texts are not redistributed.
   - Page order: consumption before exports on every commodity page, the lanes table open, no "Key
     infrastructure" block when a commodity has no asset. On a country page exports, imports and production are
     open; consumption, reserves, stocks, capacity, the balance, the freight block, the list of all goods,
     operators and companies are folded to one line with their count.
   - Search sits in the top bar, left of Prices. A typed word is matched whole or as the beginning of a word
     first; a wrong letter is accepted only when no item has the word itself, the first letter is right and
     fewer than a third of the letters differ; a number is never matched loosely. A table is offered as a CSV
     download only when the registry records a licence that allows it.
   - A text already printed higher on a page is not printed again: the later place points to it. "Copy citation"
     lists the sources of the blocks open on the page.
   - A customs group under 1 Mt a year is printed in kt with one decimal on every page. A precious-metal flow
     estimated above its customs gross weight is printed as that weight (gold, Switzerland to China: 365 t).
   - The block of an event page is titled "Impact"; a sentence that is background and not a consequence sits in
     "What happened".
10. Fifth release, each reversible:
   - Benchmark definitions are taken from the Baltic Exchange's own guide and circulars, stated as facts in the
     atlas's words with a link, never an index value (kept as they are by the owner's decision of 24 November). The Veson
     page is no longer used or linked: its terms forbid both.
   - A benchmark that would have removed a generated corridor has no corridor of its own and links to that
     corridor (TC11, TC22); the grain route P8 counts soybeans only. This keeps the 120 generated ids stable.
   - The four routes of January 2026 are filed under Handy tanker although their parcels (12,500 to 15,000 t)
     are much smaller than that class's typical ship; two of them are drawn from a nearby port (Stavanger for
     Kaarsto, Le Havre for Port Jerome).
   - Vessel classes: one class added (chemical tanker); Handymax and post-Panamax are not classes of their own
     (the Supramax band starts at 40,000 dwt and the Capesize band at 85,000 dwt); the typical sizes of Panamax
     (74,000 dwt) and Supramax (58,000 dwt) are Atlas conventions. Laden days keep the atlas's assumed service
     speed, which is lower than the speed of the standard vessel, and the page says so.
   - Largest class of a port: derived only when the page gives a dimension of a ship, never from a depth alone.
     By deadweight it is the class whose size band holds the limit ("or larger" beyond the largest band: LOOP,
     Hound Point); by dimensions it is the largest class whose standard vessel fits the draught, length and beam
     given. When the two differ, the page shows both with their basis and no single class (Port Hedland, Taman).
     A class with no standard vessel that lies between the class found and the next one ruled out is named
     beside it, since nothing rules it out ("Ultramax or Panamax" at Taman, "Capesize or Newcastlemax" at Port
     Hedland).
     Six coal ports keep a coal tag although their page does not say thermal or metallurgical.
   - Route, class and port pages fold their secondary blocks to one line, as commodity and country pages do: the
     Baltic definition, the Route finder paragraph, the freight rate and the notes of a route; the size band, the
     standard vessel, the world fleet and the shipping companies of a class; the routes, lanes and price series
     of a port. A folded block is not part of "Copy citation". A class page lists the first eight of its routes,
     the rest behind "Show all (N)".
   - "Copy citation" reads the source of every key figure that is open, including those given as text (the
     standard parcel and the duration of a Baltic definition, the typical size and size band of a class, the
     distance computed on the SeaRoute network), and a source line whose link holds a name and a site is one
     source, with its address.
   - A port of a route that is not an asset links to the largest lane through it of a cargo the route carries,
     or stays plain text.
   - Ports are drawn at every zoom like every other asset: with 273 of them the world view is crowded,
     especially on a phone. Nothing was hidden or shrunk.
   - Companies: a figure covers one commodity only (a volume that covers several is in the text); a share in
     `parent` is the one the cited page states; a former owner is not matched to an asset. Sanction marks come
     from OFAC and UK notices only.
   - Freight indicators: the years 1988 to 2023 of the published BLS series are still the copy taken earlier
     through FRED, because the BLS refused every request on the days of the work (quota without a key) and did
     not give those years to the job of 25 November 2026; its note says so, and 2024 to 2026 come from the BLS.
   - Update jobs: the checks do not run on a push to a working branch; Dependabot pull requests are switched off
     (`open-pull-requests-limit: 0`); the downloader identifies itself as `data-update-script/1.0
     (python-requests)`; the yearly downloads are kept between runs as a workflow artifact for 90 days; the guard
     refuses a positive price that moves beyond its own largest past move (never wider than a factor of five) and
     checks a series that crosses zero on its shape only.

11. Sixth release, each reversible:
   - **French ports.** Grain, oilseeds and meal load at Rouen or La Pallice by partner: Rouen for the countries
     its page names (China, Morocco, Algeria and eight less usual destinations) and for the Channel, the North
     Sea and the Baltic; La Pallice for the other partners outside the Mediterranean; both ports are shown as
     options, and the percentages on the France page are an allocation by this rule, not a count. The rule
     puts 2.5 Mt of cereals at La Pallice in 2024, under the 3.0 to 3.5 Mt a year of its page, and 12.3 Mt at
     Rouen. Fertilisers and general cargo: Le Havre on the Atlantic side, Fos on the Mediterranean side. Oil,
     coal and ore are unchanged.
   - **Turkey.** Scrap, pig iron and direct-reduced iron: Eregli for the Black Sea partners, Iskenderun for the
     others, Izmir as an option, in both directions. The page read names the steel works, not the cargo, and the
     lane page says so.
   - **Russian, Saudi, Canadian and Indian fertilisers** of the new groups load at the port the earlier
     fertiliser groups already used (Ust-Luga, Jubail, Vancouver, Mundra), for every destination.
   - **A river leg** is added for a port more than 50 km from the sea network: from a page that gives the
     length by river (Rouen, 120 km to Honfleur) or, where no page read gives it, the straight line between the
     port and the river's mouth, labelled an Atlas measure (Bremen, 56 km). It is drawn as one straight segment.
     Ports between 20 and 50 km (Calcutta, Ho Chi Minh City, Campana, Yangon and others) have none.
   - **The cap of an "up to" figure at a passage** has three cases (the other groups' tonnage subtracted up to
     85% of IMF PortWatch's volume for the ship type; the whole volume above; no cap under an alert that
     explains an excess). The 85% is the atlas's own threshold.
   - **Mozambique's coke** is dropped as coal declared under the coke code (no coke production in the EIA series
     in any year since 1980); **Zimbabwe's** is kept with a note that customs data and the EIA series disagree.
   - **Rows kept as reported against the value rule**: a reviewed list (18 rows, each with its reason) of pairs
     whose own price level is steady and far from the group's; sunflower seed keeps its reported tonnage above
     the reference price only (seed for sowing); coke and sunflower oil are not treated as homogeneous groups.
   - **Declarations by trading centres**: four pairs with Switzerland carry a caveat and name no generated
     route; their tonnes are still counted at the passages of the route to the declared destination.
   - **Notes that offer a reading**, each marked as not established: Mozambique's imports of chromium ore and
     ferro-chromium (transit from South Africa), Djibouti's imports of compound fertilisers (cargo for
     Ethiopia).
   - **Generated routes.** The earlier groups keep their cap (122, 120 before; wheat may have a thirteenth
     corridor) so that the routes of the fifth release stay; the new groups have their own (20 for fertilisers
     and sulphur, 10 for grains and oilseeds, 10 for metal bulks, 6 for the two fertiliser groups added by the
     review). Two routes of the fifth release ended and nine changed content, all through the French ports.
   - **Prices.** A USGS annual price is published under the product, country, unit and source that the file
     gives, never as a market benchmark; the unit of the molybdenum price is quoted as the file gives it, which
     does not say whether the kilogram is of oxide or of contained metal. Barley and sorghum continue as annual
     averages after their monthly series stopped.
   - **Search and chips.** A whole word in a name, a code or a cargo name ranks before the beginning of another
     word; "fertiliser" and "fertilizer" give the five fertiliser pages in the order of the tonnage traded
     (Urea & nitrogen, Phosphate, Potash, Sulphur, NPK). A chip names the product when its page holds several,
     except on the two coal pages and "Rapeseed & canola".
   - **Vessel class pages** list a commodity when a main lane is typed in the class first; the classes that only
     serve a cargo second are not listed.
   - A port whose page names a plant and not the cargo keeps that port, under the basis "page names the plant,
     not the cargo" (eight rows: two steel works, an alumina plant, five refineries).

12. Seventh release, each reversible:
   - **LPG from the United States to Mexico.** The years 2021 to 2024 are replaced by the atlas's estimate from
     the United States' own volume at the density of the Census file (505.5 kg per cubic metre for propane);
     2004 to 2020 stay as reported because the two sources agree within 0.7 to 1.2 there. The 28% of 2024 that
     did not leave by vessel is read as overland. The same signature for Canada from 2015 is not corrected.
   - **A flow the importer declares and the customs file lacks** is added from UN Comtrade when the customs
     file holds under a tenth of the declared tonnage (one flow today: tin ores from Myanmar to China, 2017 to
     2024), flagged on every page; only the figures a page prints are kept in the repository.
   - **Metallurgical coal.** PCI coal is counted as metallurgical for Queensland (34.6 of 137.0 Mt in 2024), as
     the Queensland file does from 2022. The flows are those of 2024 beside tables of 2025. The page prints
     the share each source covers and no combined share of the world. A new customs year stops the build until
     the two files are refreshed by hand, rather than printing a stale layer.
   - **Routes and lanes of the last release** stay while their corridor or pair holds at least the floor
     (0.5 Mt for a route), and count against the caps; a new corridor enters only where a cap has room. The
     Mediterranean LPG corridor that the corrected total would have added has no place.
   - **LNG**: the row of the United States in the cross-check table is the EIA's volume converted by the atlas,
     credited to the EIA with the conversion marked.
   - **Singapore Strait**: the page-level source is the atlas (its figures are the atlas's estimates; IMF
     PortWatch has no counter there).
   - Two sentences without a source were removed rather than kept: that the customs district of Norfolk covers
     Hampton Roads, and a combined share of the world for the two coal sources.
   - **The U.S. Census Bureau's terms.** Two pages of census.gov were read on 25 November 2026 ("Citing our Data,
     Tools, Technical Documents and Research", revised 24 February 2026, and "Policies and Notices"): they
     state no copyright and no public domain. The first has a Public-Use Statement: "Data users who create their
     own estimates using data from disseminated tables and other data should cite the Census Bureau as the
     source of the original data only." The atlas reads it as the permission to publish, and to let a visitor
     download, its own estimate made from the Census quantity (LPG from the United States to Mexico), with the
     Census Bureau cited as the source of the original data; it publishes no row of the Census file. If the
     owner reads the statement otherwise, the permission is one line of `web/src/lib/licence.ts` and one text
     of the registry: without it the page keeps its figures and only the CSV of its Main flows is withheld.
   - **Rounding of the parts of an estimate.** Each percentage is the rounding of its own value, so the printed
     parts can differ from the printed total by one unit of the last digit (4.2% = 2.9% + 1.2%, from
     4.18 = 2.94 + 1.24).
   - **The Route finder's totals by origin and by destination** count all modes and name the part of a split
     pair read as overland (United States, LPG: 64.2 Mt, 1.47 Mt of it read as overland), so that they equal
     the exporters and importers tables.

13. Eighth release, each reversible:
   - **Release identity.** A release is a number and a date in `release.json`, shown in the About window with
     the release notes. No git tag, no GitHub release, no DOI and no citation file are made.
   - **Reports.** A report is a GitHub issue that the visitor opens through GitHub's own form (an account is
     needed), without a label; nobody promises a delay. The address that fills the form is cut at 2,000
     characters, an Atlas assumption: GitHub publishes no limit.
   - **Coverage.** The ten reasons why a block cannot apply to a page are the atlas's own reading of each
     commodity (a crop has no reserves, gold and the platinum metals move by air, gas goes by pipeline or as
     LNG, a fertiliser has no crop balance), each typed once in `pipeline/commodities/coverage_reasons.json`.
     "Routes" counts the generated corridors as well as the benchmark routes. A commodity page lists the
     blocks that cannot apply to it and not those that are missing (one constant, `SHOW_MISSING_ON_PAGES`,
     turns them on). A page that loses a block it had makes the update guard refuse the next annual update (the
     job that rebuilds the table), whichever job removed the block, until someone accepts it ("accept large
     moves") and lowers the floor by hand; a warning in place of the refusal is a one-line change.
   - **Voyage calculator.** It computes with the speed and fuel of the Baltic standard vessels that the class
     pages already state. The owner's decision of 24 November covers the facts shown on the site, not a
     calculation with them, and neither the Baltic Exchange's terms (clause 5.1) nor its Data Policy (clauses
     1.2 and 2.2.3), read on 25 November 2026, say whether the descriptions of the standard vessels are
     "Baltic Data". One line switches these defaults off (`standardVessel` in `web/src/lib/voyage.ts`); the
     registry entry `baltic` names the use. The bunker price is typed and never prefilled; the fuel of the LNG
     carrier starts empty; the ballast distance starts as the laden distance, labelled as an Atlas estimate;
     typed values are kept in memory only, never in the link. The tariff pages of the Panama and Suez canal
     authorities are linked and credited in `NOTICE.md` and `METHODOLOGY.md`; no tariff is copied and they are
     not entries of the registry, which lists the sources of figures.
   - **World Port Index.** Its figures are shown with the publication's name, the entry's name and number and
     a link, without download, on terms that could not be read (the registry says "terms to be confirmed").
     A port has the block only when its entry is surely the same place; five matches were accepted and two
     refused by a review written in the code, from the names, the positions and the atlas's own notes (no map
     was opened). The maximum vessel is held back where the publication's own figures cannot be a ship's (a beam
     above 40% of the length or above 70 m, a beam with no length, a draught above a quarter of the length);
     other rows are shown as given. The block's source line gives the date of the copy that was read
     ("Internet Archive copy of 29 Sep 2026") and not the month the atlas read it.
   - **PortWatch ports.** One PortWatch port for one asset: Ponta da Madeira (beside Itaqui), the CPC terminal
     (beside Novorossiysk) and Westridge (beside Vancouver) share none with their neighbour and will have no
     traffic series. The CSV of a port's weekly series will be offered as the CSV of a passage's is, the three
     PortWatch items carrying the same terms. The tonnes of the weekly files are rounded by the size of each
     value (whole kt from 100 kt, one decimal from 10 kt, two from 1 kt, the tonne below), which moves a
     52-week sum by 0.1% at most on the ports loaded so far.

14. Ninth release, each reversible:
   - **The CSV of a port's weekly series** is offered as the CSV of a passage's is: the three PortWatch items
     carry the same terms, and the owner was asked how PortWatch is read, not about the CSV.
   - **One PortWatch port for one asset.** Ponta da Madeira (beside Itaqui), the CPC terminal (beside
     Novorossiysk) and Westridge (beside Vancouver) share none with their neighbour and have no series.
   - **The rotation of the weekly reading**: the last six weeks of every port each week, and a year of one
     quarter of the ports in turn. The owner asked for small pieces, not for this rotation.
   - **The block** sits between "Note" and "Limits" on the port page, opens on the exports when they are at
     least the imports over the last 52 weeks, and prints one muted line when a file that should be there cannot
     be read. The weekly sums keep the source id of PortWatch's port table, not the atlas's. Four pairings carry
     a sentence of their own (Rosario, Richards Bay, Itaqui, Ras Lanuf); eight others where the two may not
     cover the same thing (Johor, Hay Point, Manzanillo, Guangzhou, Hampton Roads, Houston, Qingdao,
     Zhangjiagang) rely on the sentence that every series carries.
   - **"Retrying", not "stale"**, for a source that has never succeeded and has failed fewer runs than its
     alert threshold: the freshness table gives it a badge of that name, the weekly staleness check does not
     call it stale, and the rule applies to every tracked source.
   - **18 ports in one request** of the weekly reading: the most whose six weeks fit one page of 1,000 rows,
     which asks for the fewest requests (23 in a normal week). The owner asked for one request at a time and
     small pieces, not for this figure.
   - **What the registry says of the rhythm** of the port table: "daily rows; rhythm not stated by the
     publisher; read weekly by the atlas", because no page read states how often PortWatch updates it.
15. Tenth release, each reversible:
   - **The page and its entry**: a page of the detail panel, opened from one row under "Routes by vessel
     class", not a block inside the side panel.
   - **Five passages, four weeks, 52 weeks**, and the rule that ranks the passages (the estimated cargo of the
     ship type over the 52 weeks that end a year before the window).
   - **Totals over 28 days**, the scale of the status board of the passages, not vessels a day.
   - **The alert of the new build step after three failed runs**, as a weekly source, where the other build
     steps alert at their first failure.
   - **Links only** for the Shanghai Shipping Exchange, the USDA's grain ocean rates and, in this release, the
     USDA's weekly count of grain vessels (the AMS sentence would allow showing it from the AMS web site's file).
   - **Two older sentences of METHODOLOGY reworded** so that they speak of what the atlas read.
   - **How the small cases print**: a change that rounds to zero reads "0.0%"; a cargo under 0.05 Mt reads
     "under 0.05 Mt" and its change "down more than N%" (the words of the status board), not the stored change.
   - **The Dallas Fed's index renamed in the registry** so that its name starts with the Bank.
16. Eleventh release, each reversible:
   - **Names as Natural Earth publishes them**: the 68 names of oceans, seas, bays and gulfs (among them
     Persian Gulf, Sea of Japan, South China Sea, Gulf of Mexico) and the country names except those the atlas
     writes itself; deleting one line of `data/geo/seas.json` removes a sea name. The atlas takes no position
     on a naming dispute.
   - **The size classes and the zooms of the names** are Atlas conventions: countries by the area of their box
     (above 300, 40 and 6 square degrees), shown at every zoom for the largest class, then from zoom 2.0, 3.2
     and 4.4; seas of the second, third and fourth rank from zoom 1.8, 3.0 and 4.2. Spain and Norway fall in
     the largest class because their boxes include the Canary Islands and Svalbard.
   - **Asset names from zoom 4.2**, and the order in which the asset types win a place for their name: port,
     LNG export terminal, LNG import terminal, refinery, smelter, mine, field, store. **A country name wins over
     an asset name.**
   - **A name at the edge is left out, not moved**: on a phone's first view the Arctic and the two Pacific
     oceans carry no name. The rule covers the oceans and the largest class of countries only.
   - **White country names over a colouring**, with a wider halo. Replaced by the seventeenth release: on the light
     style the names over a colouring are navy with a white halo.
   - **The lettering is Inter Medium**, not the interface's Inter Tight, whose file format the glyph builder
     cannot open.
   - **The whole trading world on a phone's first view**, and on every narrow screen: a monitor turned upright
     or a narrow window of the desktop layout opens on the whole frame, with empty bands above and below. The
     icons are drawn smaller below zoom 0.5.
   - **Two new controls on the map**: "Reset view" and the scale bar (from zoom 4 only); each is one line to
     remove.
   - **Neither a globe nor a Pacific-centred view** was built.
   - **Boundaries**: Natural Earth's default view is kept and stated; the disputed areas are not drawn (no tint,
     no claim line, no status in the hover); no organisation is cited as an authority (the United Nations' pages
     could not be read: its site answered HTTP 403); METHODOLOGY carries the table of every area of Natural
     Earth's disputed layer with Natural Earth's own notes (the table and its test can be removed together).
   - **Tablet**: a page folds the controls at every width from 761 to 1,024 px, and a link that opens a page
     loads a tablet with the controls folded; the page column ends above the History bar; the first view of a
     portrait tablet is centred on 12.5 degrees east and 10 degrees north, so that the Pacific west of the
     Americas and Japan are cut equally.
   - **The legend's status keys are 20 px wide**, the size at which their badges can be told; the legend is
     about 5 px taller.
   - **A dash pattern per vessel class on the freight routes**, which changes the look of the default map; the
     four patterns, the rule that tells two patterns apart and the list of every dash the map draws are Atlas
     conventions, undone by setting the four patterns to solid in one object. The route and vessel-class pages
     show the class's pattern after its name. The legend does not name Container, as before.
   - **The Container series dashed** in the weekly charts of the passages and of the ports.
   - **The colour thresholds** (15 for unsimulated vision, 8 for each simulation, between 6 and 8 only with a
     second cue, 3.0 for contrast) are the atlas's own rule, taken from the constants of the tool that
     METHODOLOGY section 16 names, not a standard. **No alternative or high-contrast palette, no new hue, the
     outline of the countries not brightened.**
   - **The scale bar is a control like the zoom buttons**: a click or a hover on it does nothing, and a drag
     that starts on it does not move the map.
   - **A name that a panel covers in part is left out**, as at an edge of the map: for example, at the first view
     of a window of 1,024 by 768 px the North Pacific and Arctic oceans have no name while the Controls are open,
     at 1,280 by 720 the North Pacific, and at 1,280 by 800 the Southern Ocean (the Legend covers it). The rule
     does not look at the zoom and "Reset view" buttons.
   - **The yearly volumes of PortWatch are kept to the tonne** in the weekly files, by ship type, where the total
     is rounded to 0.1 Mt: the estimates, the checks and the passage pages then keep the tenth release's figures.
     A new tracked file, `pipeline/cache/eia_barrels_per_tonne.json`, keeps the EIA ratio that the conversion of
     crude oil uses.
   - **The yearly build stops** (a recorded failure, the previous files kept, no red job) rather than publish a
     passage without its cap when PortWatch's table lacks the year of the estimates for it.
   - **Company figures from SEC filings**: Golar LNG moved from the gas-carrier owners to the LNG producers as an
     "FLNG operator", with no figure; Teekay's fleet is dated 2026 (the filing counts it at 1 March 2026 and
     gives no count at the end of 2025); a fleet reported as "owned or sale and leaseback" (Scorpio Tankers) is
     ranked with the owned fleets, and rows are ordered within a block whatever their year; a converted figure
     keeps no more significant figures than the filing states (Cleveland-Cliffs' iron ore: 17 Mt for 17 million
     long tons), and three older figures were brought to the same rule (Cameco 8,080 t, Barrick 101 t, Albemarle
     220 kt); Nutrien's urea is its sales line "Urea and ESN", not the production table's urea liquor.

17. Twelfth release, each reversible:
   - **The year beside a distance** is the year of the date that the routing library's changelog gives for the
     version used (SeaRoute 1.6.0, 15 March 2026): no page gives a year of survey of the network. The tile says
     "Atlas estimate", the tooltip and the Method tab say what the year is. The year beside the laden days is
     the year the class's speed was set.
   - **SeaRoute's distances are kept**, and the days computed from them, although the library describes itself
     as a tool for drawing realistic routes and not for routing ships: the sentence is quoted in METHODOLOGY and
     in `NOTICE.md`, and the pages say "Not for navigation".
   - **The lane CSV keeps its distance** and now names its source with the licence text of the network, which the
     registry gives as "terms to be confirmed".
   - **The EIA's quarterly flows through four passages are kept**, credited to the EIA with the page's own words
     on what they rest on (Vortexa tanker tracking, Panama Canal Authority data), with no download; the third
     quarter of 2026 was added after the reading.
   - **The canal limits** rest on a 2014 article of the EIA, on Wikipedia's Suezmax and Panamax articles and on
     one release of the Panama Canal Authority (one figure, 15.24 m, cited as a fact with its address and date,
     on the vessel pages and on the Panama page): plain facts with page and date, nothing copied; the registry
     quotes the terms of use of the Authority's site, which forbid copying for commercial purposes. The registry
     text of the EIA's 2014 article now quotes the EIA's own sentence on the public domain; the article's graphic
     names third parties and the atlas copies no graphic.
   - **Sentences removed** from the passage and vessel-class pages because no page read supports them, the
     summaries of 16 passage pages rewritten from sentences of the pages they now name, "Largest bauxite flow"
     cut from a route note, and fifteen route notes reworded without a typed figure.
   - **Reading months**: the pages read on 1 December are dated "read December 2026" and those saved earlier
     "read November 2026"; the width of Bab el-Mandeb is the 26 km (14 nautical miles) of one sentence of
     Wikipedia's article, which gives two other figures elsewhere; the records of the Baltic Exchange's pages
     read "read 2026" like those of every page without a date (one date of a note, 2 January 2026, is kept
     because the route records hold it).
   - **Classes barred from the Panama Canal when laden by an Atlas rule** where no page read gives the class's
     laden draught (Newcastlemax and Suezmax): the text says "Does not transit laden (Atlas rule)" with the
     dimensions that the pages do hold, and the source line reads "Atlas rules"; the texts of the Capesize, the
     Valemax and the VLCC give the page's reason.
   - **The Simandou route**: its closing line carries the date of its page (3 December 2025); the day of the
     ship's arrival left its notes, because no page the atlas cites states it.
   - **Texts that rest on Wikipedia**: on the passage pages they state the article's facts in the atlas's words
     and share no run of more than five words with it; the statements of the vessel-class pages still follow
     their articles more closely, under the terms that `NOTICE.md` states for the material adapted from
     Wikipedia.
   - **What stays excused from "a source and a year"**: the tiles and lines that other audit entries own (the
     years of the infrastructure pages, the "World top-10 in" tile of a country page, the page-level credit
     line of nine passage pages, the two results of the voyage calculator) and the distances of the country
     pages' rows and of the passage pages' detours, each listed with its reason in
     `web/scripts/provenance-allow.json`.
   - **The Data freshness tab** gained one sentence on the flows of metallurgical coal, and the "Physical flows"
     switch a longer description.

18. Thirteenth release, each reversible:
   - **Texts that only assistive technology reads.** A paragraph under every chart, a table under every annual chart,
     a description of the map and of each passage marker, one polite status line, and the words "against the <year>
     average" before the percentages of the monthly energy tables are built. They are not shown, they tell nobody what
     to do and none contains a verb of instruction, so the rule against hint text was read as not covering them. A
     "no" removes the paragraph, the table, the descriptions, the status line and the words; each is one component and
     one test.
   - **No visible "Table" button.** The table under the annual chart is hidden text, with a guard of 160 rows (the
     longest history in the published files has 20); a visible button under the annual chart of every lane and route
     page is a new control and was left for the owner. A "yes" adds one button and its screenshots at three widths.
   - **One sentence in "Known limits" of the About window**: the lanes, routes, assets and country fills are drawn on a
     canvas and cannot be reached one by one, and the same lists are on the pages. It states a limit and tells nobody
     what to do. A "no" removes one list item.
   - **The map keeps the role "application".** Removing it could take the arrow keys from the people it serves, and
     whether it is why the arrows reach the canvas needs a person who uses a screen reader. A "no" removes the role
     and must be tried by such a person.
   - **A hover card announces nothing.** Its content is on the page the object opens and, for objects that take the
     focus, in their name or description; the map's description is read once, when the canvas takes the focus; a
     marker's figure is not described until the registry has the name of its source, so that a raw identifier is never
     read. A "no" needs a decision on what each hover card should say.
   - **Weekly charts and price chart.** A weekly summary says "week of <Monday>" and keeps the chart's own unit
     ("weekly average" is not added). The price chart has no paragraph and no table (different units, up to 9,552 daily
     points; its statistics block and date lookup serve) and the weekly charts have no table (about 157 points in a
     three-year window). A "no" adds a sentence on the unit, or tables of 156 to 9,552 rows each.
   - **The focus after a click in a dropdown** goes to the dropdown's summary, where it used to go to the page body: it
     is the hand-back that Escape already did. A "no" gives the page body back after a click.
   - **Keyboard focus into the drawers and the pages.** Prices and History take the focus when opened with Enter or
     Space, and the "Price history" button of a page used with Enter also takes the focus into the drawer, as a page
     opened from the Search takes it to its heading (a price result chosen with Enter in the Search does not: the
     drawer opens and the focus stays on the page body, see the limits). A drawer or
     bar opened from the keyboard shows a 2 px accent ring inside its box (none after a click). The ring was first left
     out, as the next Tab shows the first control's ring; a reviewer saw a focused element with nothing to show it, and
     the ring is a visible change for keyboard visitors. A "no" takes the ring out (one rule covers both boxes) and puts
     the Search's Enter back on the field.
   - **A key holds good for twenty seconds.** An Enter or Space on a page, on Prices, on History or on a passage marker
     now counts as a keyboard opening for twenty seconds (the bound the Search already used), where it counted for 1.5
     seconds: under a processor four times slower and 400 ms of latency a first lazy opening took longer, and Prices and
     History never took the focus. The key stops counting when the focus has moved elsewhere, when a pointer has been
     pressed, or when the address has changed (a move in the history, an edited address). A click made by a screen
     reader within twenty seconds of an unrelated Enter, with the focus unmoved, would count as a keyboard opening for
     the focus (the heading is still announced); this was not reproduced. A "no" puts the 1.5 seconds back, at the
     price of a focus that stays on the button on a slow machine (4 of 8 passes under load).
   - **A passage marker is the opener that Escape gives the focus back to.** The hook that remembers what opened a page
     left out everything inside the map; a page opened from a marker then ended on the page body, or on the control
     that had opened an earlier page. A marker is now remembered, and a page opened by the address or by a click on the
     map has no opener. A "no" is one condition in `web/src/lib/focusOpeners.ts` and the page opened from a marker
     returns the focus to the page body (the earlier opener is still dropped).
   - **The sentences and the timing of the status line.** The vessel classes are named as the Controls summary names
     them; an unknown country reads "Opened: Unknown country." and is not an isolation; "All countries shown." is said
     only when no page is left open; the colouring that follows a commodity choice is silent; a page opened with the
     keyboard is left to its heading and never announced by the line, so a reader can hear nothing for a page whose
     heading did not take the focus (the focus is taken within twenty seconds, unless it has moved); the sentence "Opened:
     <title>." of a page opened without the keyboard waits up to ten seconds for the title, and is dropped after that or
     when the visitor acts again; the line waits 2 seconds for a count and then speaks without it, announces a
     pointer-opened page 700 milliseconds later, and speaks only for a change within 1.5 seconds of an act of the
     visitor (Escape counts as an act). A "no" changes the sentences or the delays, which are constants of the code; on
     the slowest layer (all commodities' lanes) the count arrives in 1.4 to 1.7 s on a quiet machine, so on a slow
     connection many sentences go without one.
   - **A click and a move in the history are acts.** The status line speaks after a click that no press or key came
     before (it is how a screen reader activates a control, which was not tried with a real one: the click was made by
     script), and after a move back or forward in the browser's history or an edited address, which the store notes
     before it applies the address. Neither speaks at load (24 loads with a key, a press or a click before the first
     render said nothing). A "no" returns to the pointer and the keys only, and a screen reader's activation stays
     silent.
   - **"Seaborne lanes".** The lane count of every status sentence and of the map's description says "seaborne lanes",
     and the overland and pipeline flows are counted separately in the Legend's words, so that "Natural gas: 0 lanes
     shown" while 16 arcs are drawn cannot be said. The word is always there, even for a commodity with no overland
     flow. A "no" says "seaborne" only for the commodities that have such flows.
   - **A page waits for its title.** A page whose heading would be a raw identifier (a lane page, a passage, a route, a
     vessel class) is not announced and does not take the focus before its title arrives; on a copper lane page the
     focus lands at about 2.07 s instead of 1.89 s. A "no" announces and focuses at once and may read "hormuz".
   - **The check of the accessibility work is a hand run** of `web/scripts/a11y-run.cjs`, not a job: it needs a browser
     and about 8 minutes per width on a loaded machine. A "no" makes it a scheduled step with its own cost.
   - **The script budget is 800 kB** of `web/scripts/check-size.mjs`, raised from 600 kB to 700 kB before the work on this
     release began, with the reason in the file, and to 800 kB at the eighteenth release (item 23); the work of this release
     did not change it. The budget is the atlas's own guard. The
     assistive-technology work grew the scripts by 12,944 bytes (583,242 to 596,186), 5.1 kB more than estimated, the
     status line being 5,886 bytes of it; the Guide grew them by about 20 kB. A "no" lowers the budget and cuts what
     does not fit.
   - **The note of the field of Safaniya says "Persian Gulf"**, the name the map and the other texts of the site use; a
     test keeps the other name out. A "no" puts "Arabian Gulf" back; question 38 (e) stays open.
   - **The licence texts of the registry.** The two USGS entries quote the USGS's sentence, its address and the date it
     was read, 25 November 2026, typed from this file's record because the USGS's site refused the atlas's tool on its
     robots file on 2 December, and add "The atlas uses the USGS's own tables and figures."; the nine EIA entries that
     said only "Public domain (US Government)" carry the EIA's statement without its article-specific tail, as the
     entry for the EIA's rules does; the USDA entry keeps its short text. A "no" restores the short texts and puts the
     two USGS entries back among the held-back sources; until the owner has read the page in a browser the sentence
     stands on what this file recorded.
   - **Vessel-class statements in the atlas's own words.** The rule of the passage pages (the facts restated, no run of
     more than five words shared with the article) is extended to the 17 statements of the vessel-class pages that
     rest on a Wikipedia article, in place of crediting the article for longer runs; the statements that rest on the
     Baltic Exchange's pages keep its facts with attribution, under the owner's decision of 24 November. A "no" puts the
     older wording back, with its article credited in `NOTICE.md`. The Suezmax standard vessel's note reads "(Suezmax,
     read in November 2026)" and the record keeps its year, 2025.
   - **The first view asks for its files by starting state.** The default start asks, from the page's own script, for the
     country shapes, the sea names, the route lines, the overview file and the eight asset files; every other starting
     address asks for nothing early, because the measure showed a page opened from a link is delayed otherwise. In
     exchange for lanes 1.2 to 1.7 s sooner, the country shapes arrive 0.4 to 0.7 s later (above 0.5 s in two of six
     runs). A "no" asks early for the other starts too, at the price of a delayed page for a visitor who follows a
     link.
   - **The overview file and its fallbacks.** The build writes one file of the largest lanes of the ten groups and the
     default view reads it; a past year, a family tab, a commodity, a country, a vessel filter or a selected lane use the
     full lane files; a file that is absent, incomplete or unusable, or any failure while drawing from it, ends in the
     full files, and a failed file is not asked for again in the session. The file is stricter than the build's own check.
     A "no" reads the ten files again (9 requests and 220 kB more).
   - **The introduction is in the document, behind `noscript`.** The site's name, the sentences that say what the atlas
     is and the notice are read by a visitor without scripts and by crawlers; a visitor who runs scripts sees nothing
     of it, because showing text while the application starts is a sentence on the first screen. A "yes" is one word,
     `INTRO_WHILE_LOADING = true` in `web/scripts/site-build.mjs` (see the questions).
   - **The licence rule of the static pages.** A figure is printed only when its registry entry is not link-only, its
     licence text states a permission, the source is not held back and the figure has a year and a number. Held back:
     `usda-psd` (the registry text has no sentence, address or date read) and the three PortWatch entries (the IMF's terms
     name no PortWatch; how the atlas reads PortWatch is the owner's decision of 25 November, that its figures may be
     printed on pages a search engine copies is not). The USGS's two entries left the held-back list when the registry
     quoted the USGS's sentence: the pages print 157 more figures on 24 commodity pages and USGS lines on country pages.
     A "no" puts one or both back in one line each.
   - **Prose on the pages.** Prose is quoted only from an English Wikipedia article (with "CC BY-SA 4.0" beside it) or
     from an EIA page; a sentence that names a source the rule leaves out stays off the page, a note or a warning is cut by clause (next
     point), and an Atlas figure made from such a source stays off (potash from the USGS before the USGS was let in); a converted figure goes with the note
     that says so, and alone when that note names a source the rule leaves out (LNG and natural gas). A "no" prints
     more words and widens the risk the rule exists for.
   - **Pages not written.** 17 passage pages (their one sentence named IMF PortWatch with its count of passages, and
     links alone do not make a page), the vessel classes vlgc and mgc (no description the rule lets through), 37 event
     pages (a source host that no registry entry names, a title or text that names a source the rule leaves out, a title
     over 80 characters) and 16 country pages (a profile that says the atlas has no data, or has no line). No page for
     lanes, assets, prices or the status board. A "no" writes pages that hold a name and links only. The summary of a passage page is dropped as a whole when it names
     PortWatch or when a page it rests on fails the rule, not sentence by sentence.
   - **Route pages and event pages.** Route pages print no Baltic Exchange definition, parcel or duration, no distance and
     no laden days, and no note for a route whose own source fails the rule; the page's sentence is made of the route's
     class, cargoes and regions; the Baltic Sea and a generated corridor's "Baltic" region are not read as the Baltic
     Exchange. Event pages are written only for a source on English Wikipedia or the EIA, with the "checked" line
     without the application's 90-day clause, and carry the Wikipedia credit whenever Wikipedia is the main page, one of
     the other pages or the text's own words. A "no" brings the definitions, the distances or more events back, each
     under its own question.
   - **Country pages.** A page keeps the profile's own order and prints its first five lines of each list; a line whose
     figure the page may not print keeps its place by its name with "Figure not reprinted on this page", and a list of
     more than five lines ends with a line that says it goes on in the application. A page needs at least one figure
     among the first five lines of its lists to be written. The note and the warning that the application prints under
     a line are printed under it (where a note ends with a full stop and a warning follows, the page and the application each print one full
     stop; the application printed two until the last package corrected it); a line made by the atlas carries "Atlas
     estimate" or its method; the pointers of the application to a place a static page does not have ("see the notes
     of the page", "method in the About window") are trimmed from a note (question 47 (s)).
     A "no" to the order of the lines returns to "the first five printable lines", which showed 2,504 figures and skipped, without a word on the
     page, larger lines of many countries (272 lists in 145 countries when the pages were read).
   - **The note of the corridor shares is reworded** "Routes that share a country pair show the same tonnes; the figures
     of such routes are not additive" in place of "do not add them up", which was an instruction to the reader; it
     changes 519 notes in 255 routes in the application too. A "no" puts the old wording back and the instruction with it.
   - **Budgets and checks of the pages.** The budgets of the pages, 4,300 kB for all and 40 kB for the largest, are
     the measured size plus a fifth; the validator tolerates a tenth of a kind lost; in a scheduled update the validator
     and the page tests warn and do not fail, in a pull request or a push they fail. A "no" tightens or loosens the
     numbers or the mode; each is one line.
   - **The look of the pages.** The commodity kicker reads "Commodity · Energy" where the application's heading reads
     "Energy"; every page that has sources prints the licence short name of each source in a closing line, or the citation its registry
     entry carries; the structured data is a page
     and its breadcrumb only; no page has an image for a link preview; the root document links to the lists in a
     fourth run headed "Lists". A "no" is a change of one template.
   - **The registry quotes the CEPII and FAO pages.** The entry of CEPII BACI quotes its page ("Licence: Etalab 2.0", saved
     on 22 November 2026) and the two FAO entries quote the FAO's licensing sentence (saved on 1 December 2026; the
     dataset's own metadata page was not read). A "no" returns the short texts, which a review found without address or
     date.
   - **The map engine after the panels is not kept.** The map keeps its place; the panels do not come before it. A "no"
     applies the kept code: the first panel text 0.8 to 1.4 s sooner, the map 0.9 to 1.5 s later on a slow connection.
   - **The About window opens on what the atlas is.** The first paragraph names freight; the line of counts is in the
     About window only, with no years (the Data freshness tab prints them with their sources), and it counts the five
     discontinued routes among the freight routes because the Search does; a fourth bullet says that the atlas prints no
     freight rate. A "no" returns the release line to the top, or removes the sentence, the counts or the bullet (each
     is a paragraph); a count without the ended routes would make the About window and the Search differ.
   - **Title, description and sheet label.** The page title and description say freight, in the same words in the meta tag,
     the structured data and the manifest, with no number and no "free"; the phone sheet's label says "Commodities,
     freight, route finder, map layers". The share cards' descriptions were not changed. A "no" is three lines.
   - **The one use of the browser's storage is removed.** The flag that the code set when a script chunk fails to load is
     replaced by a guard that reloads only when the page's own navigation entry is not a reload, and not at all when the
     entry is absent; a test forbids any storage, cookie, cache, service worker or window name in the code. A tab loaded
     by a reload gets no automatic reload after a later deploy; it prints a statement (next point). A "no" puts the flag
     back.
   - **What the first screen does not get.** No scope line on the opening screen, no "?" button, no "?" key, no visit
     counter, no tour or banner, no stored preference, and the hint sentences that exist stay (question 24 asks about
     them); the Guide quotes none of them. A "yes" to any of them is one named change.
   - **The Guide.** It is the second tab of the About window, the About button's title reads "About, guide, sources and
     data freshness", and the About tab links to it; the legend's words moved to one module that the legend and the
     Guide print (unchanged on screen in 22 states); the units section explains the base and the symbol of every unit
     the menu and the pages print, and "thousand, million, billion" are the standard expansions of k, M and b; the
     sections follow the order screen, Controls, legend, units, map, pages, Prices and History, phone and tablet,
     keyboard; the Guide states what was seen where the interface is not as expected (the map can be rotated and
     tilted, Reset view does not undo a tilt, a double-click over a country opens its page as well as zooming, only "Skip
     to controls" is the first stop) rather than hide it, except where the behaviour was a defect: two cases of the
     Escape key were corrected in the application instead (next point); its sentences are indicative and every one was
     tried in Chromium. A "no" removes a section or an entry (each is one object in `web/src/lib/guide.ts` and one test
     row).
   - **Escape closes one layer for each press, the board before the explorer.** With the focus in a Controls dropdown,
     Escape folds that dropdown and leaves a price explorer or a page behind it open; with the price board open, the
     first Escape closes the board and sends the focus back to the "Price board" button (the board's own buttons go with
     it), the next closes the explorer, then the page. Before, one Escape closed the dropdown and the explorer, or the
     board and the explorer together, and the Guide had stated both as they were. It is a choice made without the
     owner, since a reviewer read the earlier behaviour as a defect. The drawer reads the board's state from a class it
     sets itself, because it exports no signal. A "no" puts the earlier behaviour back (a small change in `web/src/App.tsx` and
     one in the Escape handler of `web/src/components/PriceDrawer.tsx`) and the Guide's two sentences with it.
   - **The links of the About tab give the focus to the tab they select.** The "Guide" and "Sources" links, and the
     "Notices" link of the Credits, hand the focus to the tab they select, as the arrow keys of the tab row already do; it
     fell to the page behind the window, and the next Tab went to the footer. A "no" gives that loss of focus back.
   - **Small texts a reader found wrong.** The hover texts of the infrastructure chips keep an acronym ("Hide LNG
     export", "Show LNG import"); the About tab says that the row of the Freight market now page is just below the
     "Routes by vessel class" dropdown, not inside it; the Guide says that the History line of the legend needs the
     Infrastructure layer, that Page Down and Page Up move by a larger step, that uranium's "tU" has no space, and names
     a button as the subject of the sentences that began with its name. Each is one text. A "no" puts the old text back.
   - **The size of the Guide.** The About window's script grew by about 20 kB, above the estimates (4.5 kB for the first part of
     the Guide, 1.8 kB for the last) and above the sizes at which a cut was to be considered, because every entry is one
     that a test requires; the scripts of the site went from 588 to 608 kB of 700. A "no" cuts entries; the cuts that would go first are,
     in this order, the touch reading of a chart, the tablet columns, the sheets of the phone and the third sentence
     of the Prices entry.
   - **The icon wins the click.** On the map, an icon or a passage marker under a sea lane or a freight route takes the
     click as it took the hover (a click used to open the line), and where a sea lane and a freight route overlap the
     route, drawn on top in every order of arrival, takes both. It is the default of question 39 (f), followed without
     the owner. A "no" gives the click back to the line, as in the twelfth release, where the hover showed the icon and the
     click opened the line; the hover would then have to follow the click, or the two go on naming different objects.
   - **Passage markers go back where a fresh load shows them.** When the camera comes to rest, a marker stands at its own
     longitude while that point is on screen and on the copy nearest to the centre otherwise; the rule "the copy nearest
     to the centre" alone put the two markers at the west edge on a tablet, where a fresh load shows them at the east
     edge. A "no" is the twelfth release's drift of the markers after a page is closed.
   - **A note by clause, with one fixed sentence.** The static pages print a note or a warning clause by clause and say
     once, with "One clause of this note cites a figure of another publisher and is not reprinted here.", that a clause
     was taken out; a bare letter flag with no legend beside it goes out without a sentence of its own, and the row
     notes of gold, silver and the platinum-group metals (which the application shows as a hover title) are not printed.
     A "no" returns to dropping the whole text (34 cocoa lines and two tiles lose their caveat again) or prints the
     clause that names a source the rule leaves out.
   - **The summary of a passage page is printed with the pages it rests on, or not at all.** It carries the line the
     application prints under it and the credit of those pages (Wikipedia's when one of them is an article), and is
     dropped whole when one of the pages fails the rule. A vessel-class page whose printed words quote Wikipedia credits
     it, with no month of reading, since the data hold none. A "no" returns to crediting the summary to the passage's
     own source.
   - **The registry has an optional field `cite`, and the pages print it.** It is written by the registry's writer from
     recorded facts and never typed; a page credits a source by it in place of the publisher and the licence, the About
     window prints it under the licence, `DATA_SOURCES.md` ends the cell with it, and the validator refuses an empty one.
     It is there for the sources whose terms ask for a citation in a set form (the FAO's Statistical Database Terms of
     Use say it must follow one; CEPII asks that its reference be cited; the EIA asks for an acknowledgment with the
     publication date). What it prints today is in "Static pages for search engines". A "no" prints the publisher and the
     licence as before and leaves the field unused.
   - **The Last-Modified header of the FAO's bulk file is taken as the FAO's "year of last update".** The terms do not say
     which date they mean, and the header is the only date the files carry (31 December 2025 for the crops file, 5
     October 2026 for the fertiliser file, read on 2 December 2026; the fetcher records it from now on). A "no" removes
     the FAO citations (the pages return to the publisher's name and the data year) until another date is chosen.
   - **The access day of the fertiliser file is 22 November 2026, inferred.** The yearly job downloads both FAO files in one
     run, and the one record of that run is the status entry of the crops file; no header, meta file or fetcher record of
     the fertiliser file exists. A "no" removes the citation of `faostat-rfb`.
   - **CEPII's date is entered by hand at each new version of BACI.** CEPII refuses cloud runners, so no job reads its
     page; `pipeline/cache/source_editions.json` holds 30 January 2026 for version 202601, and a new version has no
     citation until someone enters its date (`docs/UPDATING.md` says so). A "no" makes the monthly check of the version
     read the "Last update" line of CEPII's page.
   - **The EIA's date is printed only when the EIA gives one.** The chokepoints page (3 March 2026) and the coal file
     (Last-Modified, 1 October 2026) carry it; the international data file prints publisher and licence, because the
     repository records only the day the atlas read it; the other EIA entries print the publisher and the year of the
     data. A "no" prints the month the atlas read each file as the publication date, which it is not.
   - **The statement when a part of the atlas cannot be loaded.** When the file of a part of the atlas does not arrive
     (the network, or a new version published after the page was opened, where the page did not reload itself), the
     page's panel, or the map where the About window did not open, says "This part of the atlas could not be loaded: its
     file did not arrive, or the site's files have changed since this page was opened." It is a statement, without button or
     instruction, and nothing is stored. A "no" returns the empty panel and the silent About button. A second page of the
     same kind does not retry (the browser keeps a failed import for the document), which a "yes" to a retry would
     change with a hand-written loader.
   - **"Reset view" on a tablet returns a rotation to north,** as on a desktop screen and on a phone. It does not land on
     the first view's exact centre (see the limits). A "no" is one word in `web/src/map/controller.ts` and a Guide
     sentence that names the tablet again.
   - **The Guide has a hand run.** `web/scripts/guide-run.cjs` is run by hand against a dev server before each release,
     not as a job: GitHub's checks hold no browser, and a full run took 52 minutes on a loaded machine. A "no" makes it a
     scheduled step with its own cost, or drops the claim that the Guide's sentences are still true at each release.
   - **The closing line of a page prints a citation that is a sentence after the list of publishers,** and a page
     whose only credits are such sentences carries no label "Data:". A publisher that two entries of the registry name
     is printed for each (on the page of the Suez Canal the EIA stands in the list with its licence and in the dated
     sentence), because each entry states something the other does not. A "no" returns one list joined by semicolons,
     which printed "Data: Source: ..." and "CC-BY-4.0.;".
   - **The status line names the choice alone when it does not know every count yet** ("Natural gas." where it could
     say "Natural gas: 0 seaborne lanes shown." before the overland flows were counted). A "no" returns the partial
     count.
   - **A page asked for by the Search does not take the focus from a visitor who has moved it.** A "no" lets the page
     of a Search result take the focus whenever it arrives, as until the verification reading.
   - **Question 39 (f) restated.** The icon wins the click (above); lanes that a route lies on are not reachable from the
     map (43 of the 50 of the default view). A "no" to the second is a thinner hit area for the route or a priority for
     the lane where they overlap.

19. Fourteenth release, each reversible:
   - **No scheduled request to the IMF's data service for the four price series, and no script that makes one.** The
     owner was asked on 1 December 2026 whether one request a month to the IMF's data service, credited, is acceptable
     and has not answered. The IMF's terms of use "prohibit bulk download of information by automated technology
     without explicit permission" and require written permission for "copying or downloading IMF Content in any
     systematic way", and no page read defines either phrase. Until the owner's answer is in "Decisions of the owner", no job
     asks the IMF's data service for these series: there is no workflow line, no status entry and no staleness entry
     for the four series, and no script of the repository makes a request to an IMF host (a host of imf.org). IMF
     PortWatch is another matter: it is a different service of the IMF, its data sit on the host of its map provider,
     and the weekly job reads it as the owner decided on 25 November 2026; that decision names PortWatch and no other
     service of the IMF. This is the choice that three texts call "listed in PROGRESS.md": the registry entry
     `imf-pcps` and the generated table of sources ("no scheduled job and no request by a script (a choice made
     without the owner, listed in PROGRESS.md)"), the methodology's paragraph on the IMF's monthly series ("a choice
     made without the owner, listed in `PROGRESS.md`, is that no job asks the IMF's data service for these series (no
     script of the repository makes a request to an IMF host; ...)") and the section of `docs/UPDATING.md` on the IMF
     ("A scheduled job is not built until the owner does (the choice is listed in `PROGRESS.md`)."). A "no" to this choice,
     which is a yes to the monthly request, is written in "Decisions of the owner", and the job is then built (a fetch
     step, a rule that asks at most when the cache lacks the month before the current one, its registration in the
     status, staleness and freshness tables and in the workflow, and the registry text); a test that fails when any of
     those is added without the owner's answer is changed then.
   - **The four more EIA daily series carry the credit and the reservation of the first eight.** US Gulf Coast
     gasoline and ultra-low sulphur diesel, Los Angeles reformulated RBOB gasoline and CARB diesel, read for the first
     time on 2 December 2026, are shown with "EIA (source: Refinitiv)", with no download and with the registry text
     "terms to be confirmed". The owner's decision of 25 November 2026 names "the eight daily series"; no page read
     says that the four differ. This is the choice that two texts call "listed in PROGRESS.md": the notice's paragraph
     on the EIA's spot prices ("the four read since (US Gulf Coast gasoline and ultra-low sulphur diesel, Los Angeles
     reformulated RBOB gasoline and CARB diesel) carry the same credit and the same reservation, a choice made without
     the owner, listed in PROGRESS.md") and the methodology's paragraph on the daily series ("carry the same credit
     and the same reservation: a choice made without the owner, listed in PROGRESS.md"). Of the twelve spot files,
     three gave "Source: U.S. Energy Information Administration" in their Contents sheet and nine left the cell
     empty; the registry counts them, and that changes nothing about the reservation. A "no" removes four entries of
     the EIA table of `build_prices.py` and their files (their rows on the board, in the picker and in the digest go
     with them) and the two lines in the registry, the notice and the methodology that name the four.
   - **The new visible controls of the price explorer.** A "Log scale" switch and a "12-month average" switch in the
     switch row, the unit written along each vertical axis (rotated, in the chart's 11 px monospace type, muted, in a
     strip 14 px wide, drawn on the canvas), the base date or dates on the "Index to 100" line, and a "Units" button
     after "CSV" with one window, a "Unit" section and a "Currency" section. The titles are statements, nothing tells
     the visitor what to do, nothing is stored (the state is in the address: `pf=l`, `pf=a`, `pu=`, `pc=`), and no
     page opens on load. A "no" removes each control (a switch is one line of the switch row and its title; the window
     is one file, `PriceUnits.tsx`, with its part of the drawer; the axis label is one option of the chart).
   - **The seasonal fold and the volatility tile are the first to drop.** A closed fold "Seasonal pattern" in the side
     column and a tile "Volatility" after "High" in the statistics of a single series were built last because the
     audit names both. A "no" deletes `SeasonalFold.tsx` and the block in `PriceDrawer.tsx` for the fold, and the tile
     with its `wide` and `title` options and its rule in `drawers.css` for the volatility, with their paragraphs of
     the methodology and their tests; the pure functions can stay. They are also given for the twelve daily EIA
     series, on screen only and never exported (as the units and the 12-month average are); a "no" to that part stops
     the explorer from offering them for those series.
   - **The switch row wraps.** With five switches the row wraps to a second row at 390 px (the tools block grows from
     120 to 149 px, the plot keeps its height) and its fifth switch has a row of its own at 820 px (+29 px of toolbar,
     the plot keeps its height); at 1440 px nothing moves. With the Units button, the toolbar of the daily EIA series
     gains a third row at 1440 px and the plot loses 18 of 90 px (measured on the eight series then in the index). A
     "no" moves the Units button into the switch row, which needs the visual order to differ from the tab order or the
     order of the page to change.
   - **The Units button is grey while "Real prices" is on,** with one title ("Real prices are in constant 2010
     dollars; units and currencies apply to nominal series"), where the first plan had the window open with both
     sections disabled. A "no" opens the window with its sections disabled.
   - **The rules of the log scale.** It is refused for a series that holds a value at or below zero anywhere (the rule
     reads the whole series, not the window), a series that is not drawn is not counted, the switch keeps the window
     in view when pressed, a close zoom gets evenly spaced ticks so that the axis is never blank, the range is padded
     by 1.08 each way, and a label is written with as few decimals as it takes for no two ticks to carry the same
     label and for none to stand more than half a percent from its tick. A "no" changes one rule each; the refusal is
     `canLog` in `web/src/lib/logAxis.ts`.
   - **Decimals.** A monthly or daily series prints exactly the decimals its file publishes (`dp`, the largest count
     in the file, none above three); an annual series keeps the decimals of each value; a series with no `dp` (the two
     deviation indices and the four IMF series) is printed by magnitude; a negative price uses a true minus sign. A
     monthly series whose source drops trailing zeros prints the file's largest count (Brent monthly reads 125.0 where
     the World Bank shows 125.00). A "no" returns the two or three decimals of the earlier format (`fmtPrice`) and
     removes `dp` from the two index files.
   - **The 12-month average.** One window for monthly and daily series (12 calendar months; the quotes of 365 days
     where there are at least 200), where the audit asked for 50 and 200 days; it is not drawn where a month is
     missing, and it is computed on the series as shown. The audit's 30-day volatility is not built either: one figure
     of the visible window. A "no" is one constant each (`AVG_MONTHS`, `AVG_DAYS`).
   - **The volatility convention.** A daily series is annualised by the square root of 252 and a monthly one by the
     square root of 12; 252 is the atlas's convention. A return is not made across more than seven days without a
     quote, and a window that holds a price at or below zero has no figure. A "no" changes `VOL_DAILY_PERIODS` and the
     breaks.
   - **The seasonal method.** The ratio of each month to a centred 2 x 12-month average, read from the whole series,
     with the window choosing which months are averaged, a month left out when one of its 13 values is missing or its
     year is an annual run, no pattern at all when a monthly value in the window or within six months of it is at or
     below zero, no pattern with fewer than three values for a calendar month, and a message that says which of the
     five reasons applies. The simple ratio to the calendar year's mean was not used because it mixes the year's trend
     into the pattern; the cost is six months of margin on each side. A "no" to the method is a new definition in
     `priceAnalysis.ts`.
   - **The thresholds of the tools.** A month of a daily series counts in the seasonal pattern when it holds at least
     10 quotes; a pattern needs the first day of 36 months in view and three usable values for every calendar month; a
     volatility needs 12 returns; "Index to 100" sets each series to 100 at its first observation in view that is
     neither missing nor zero. A "no" changes one constant each (`SEASON_MIN_QUOTES`, `SEASON_MIN_YEARS` and
     `VOL_MIN_RETURNS` in `web/src/lib/priceAnalysis.ts`) or the rule of `firstAtOrAfter` in
     `web/src/lib/priceBase.ts`.
   - **The unit definitions are credited inline.** The tonne, the short ton, the kilowatt hour and the Btu are
     credited in the window to NIST SP 811 Appendix B.8 (the terms page read on 1 December 2026 says "public
     information", never public domain), the barrel of 42 gallons to the EIA's units page, and the pound and the troy
     ounce to Wikipedia: NIST prints the pound to seven digits (4.535 924 E-01), and the eight digits the atlas uses,
     exact by the agreement of 1959, are on Wikipedia's page. The notice and the methodology name every page (a test
     holds it for every definition and convention of the table); no table is copied. The terms of the USDA's
     Agricultural Handbook 697 were not read (the Economic Research Service's page defers to usda.gov, whose robots
     file answered 403); the bushel weights (60, 56 and 48 pounds) rest on the handbook and on Wikipedia's article
     "Bushel", which names no weight for sorghum. The notice's line that USDA publications are public domain stays as
     it was. A "no" removes the three USD/bushel alternatives and leaves the others.
   - **The two barrels-per-tonne conversions.** 7.33 barrels per tonne for Brent, WTI, Dubai and the crude average,
     and 11.60 for Mont Belvieu propane, are ratios of United States data applied to other grades and to a part of a
     mix; they are labelled "Atlas conversion, assumption" (the word the commodity pages already use, not "Atlas
     estimate") and printed with two significant digits, where every other conversion has four. The search of 2
     December 2026 found no ratio for a named crude or for propane with a source of its own; Wikipedia's article
     "Barrel (unit)" says one tonne of crude "might occupy 6.5 barrels", which names no crude and is 11.3% below 7.33
     (7.33 is 12.8% above 6.5). A "no" removes the two alternatives, or replaces 7.33 by 6.5 (one constant) or the
     label by "Atlas estimate" (one word of `units.py`).
   - **Digits of a converted value.** At most four significant digits (two for an assumption) and no more decimals
     than the source's last decimal allows once scaled, rounded once at the decimals printed. The rule limits decimals
     and never integer digits, so a converted annual series from a whole-number source can show more integer digits
     than its source resolves (cobalt at 21 USD/lb reads 46,300 USD/t while the source's step is 1 USD/lb, about 2,200
     USD/t). A "no" is one function (`fmtSeriesValue`).
   - **Which series have a unit alternative.** 54 series in 14 groups, written by hand by `pipeline/prices/units.py`
     and never by a job: the IMF's cobalt per pound, the IMF's palladium per gram, the eight refined-product prices
     per barrel and the EIA's metallurgical coal unit value per tonne joined groups in this release; the IMF's uranium
     and molybdenum and the steel index have none, each for the reason the methodology gives. The group of the USGS's
     ammonia series, which now also holds the coal unit value, keeps its id `ammonia`. A "no" removes a series from a
     group (one id) and leaves a failing-id check in `units.py`.
   - **Six currencies.** The euro, yuan, yen, rupee, Australian dollar and real, chosen from the atlas's own commodity
     tables (counted on 1 December 2026), from the ECB's monthly average rates, not the Federal Reserve's H.10 (the
     page of its Data Download Program is to be removed on 1 July 2027, and its weekly release was not published from
     22 May 2006 to January 2009). The pound sterling is among the three largest twice as importer and twice as
     exporter, where the first count had found none. A "no" adds or removes a currency (about 2 kB of data each) or
     changes the source.
   - **How a currency is applied.** To monthly series whose unit starts with USD/ only, after any unit chosen; a price
     in a currency other than the euro is the price times the quotient of two monthly means, which differs from the
     mean of the daily quotients by at most 0.21% (an assumption, named as such); nothing is carried forward for a
     month with no rate and a currency is cut to its first month (the yuan April 2005, the real January 2008, the
     rupee January 2009); daily and annual series stay in dollars; the rates are never offered as a download; the
     ECB's own sentence that its rates are for information only means that a converted price is an indication and not
     a quotation. A "no" to the quotient is a daily rate file (about 50 kB a currency and a new weekly request); a
     "no" to the exclusion of daily series is that conversion.
   - **The rates are seeded from the ECB's file of 30 November 2026, downloaded once by hand on 1 December 2026.** The
     cache ends at October 2026: a month is kept only once the file holds a rate dated in a later month, and the last
     rate of that file is dated 30 November. So the converted series end at the last month that has a rate, up to a
     month before the prices, until the weekly job has read the file for the first time. The job refuses a file in
     which a month of the cache is gone or has moved by more than 0.5%; that rests on the assumption that the ECB does
     not revise a published rate. A "no" is one request to the ECB by hand (`fx.py --from-zip`).
   - **The IMF's four monthly series are read by hand from four saved answers,** with no CSV (the registry text ends
     "(terms to be confirmed)"): the IMF's page says that for material not attributed to the IMF permission must be
     obtained from the third-party holder, and its documentation names the London Metal Exchange and Nuexco among its
     sources. They end in October 2026 and read "late" from 15 December 2026 (the 15th of the second month after the
     last, the rule of the page) until a person reads a newer answer, with no status entry, no issue and no digest
     line for the lateness; a move of the series is in the monthly list of the digest, with the word "IMF", only while
     the series run to the latest month of the monthly series (palladium −15.6% and cobalt −13.7% in October, on the
     data of 24 November 2026), and it enters the feed only if it is there when the list of a new month is first
     written; the release is published with the World Bank's month of November, so the list can hold none of the four
     until a person reads the IMF's values of November. The unit of cobalt is read as US dollars per tonne (the IMF's
     code says per pound, its description says USD/ton; a test holds the reading against the USGS's annual LME cash
     price, +0.3% to +0.9% over 2021 to 2024). A "no" removes the four series, their notes, their About item and their
     registry entry; to bring the lateness forward, a person reads a newer answer (`docs/UPDATING.md`).
   - **Cobalt and molybdenum open on the IMF's monthly series,** which replaces the line of entry 8 (third release)
     "cobalt opens on the United States spot price of the USGS". The two USGS cobalt series follow, the London Metal
     Exchange cash one now before the cathode one (by id); molybdenum's page opens on the IMF's roasted concentrate, a
     different product from the USGS's molybdic oxide, which stays as the annual series. A "no" cannot be made in the
     table of opening series (`OPENS_ON`) alone: the table decides between series of the same frequency, and a
     commodity that has a monthly series never opens on an annual one (the order of the builder, which a test holds).
     Either the IMF's two series are taken out (as part of the "no" of the sub-point above, which takes out all four
     IMF series; cobalt's entry of the table then names the USGS's spot series again and molybdenum's entry is
     removed, a commodity with one series having none), or the order gets an exception for these two commodities, with
     its test.
   - **The words for what a value is.** "Annual value <year>", "unit value, not a market price" (the six USGS unit
     values print "not a market price" since their names say "unit value"), "annual unit value" in the drawer, "price
     index, not a price in dollars" and "What the series measures"; the six USGS series keep their names (their
     tooltips read ", annual average" beside "annual unit value"); the existing indices and deviation series are not
     tagged and keep "monthly value". The classification is the atlas's reading of what each source says its series
     is. A "no" is `priceWords.ts` and one rule of the builder; renaming the six series would also bring their
     key-figure labels from four lines to three at 390 px.
   - **The notes and the About items that state what a figure is.** Four new notes under "Price history" (uranium,
     cobalt, steel, metallurgical coal) and three reworded (the platinum-group metals, molybdenum, sulphur), the Sources
     tab's items for the IMF's monthly series and for the metallurgical coal series and its "Exchange rates." entry,
     and the About tab's sentence on the weekly checks. None tells the visitor what to do. A "no" removes a note or an item (one string or one list
     item each).
   - **Steel shows one series, the USGS's annual index of steel mill products** (its table calls it a "producer price
     index"), labelled "not a price in dollars"; the sources the atlas reads give no steel series in dollars, and the
     note says so. The BLS monthly index was asked for once on 2 December 2026, without a key, and refused (the BLS
     answered that the daily threshold of requests had been reached), so it is not shown and no About item for steel
     exists. A "no" to the index removes one series.
   - **Metallurgical coal shows the EIA's annual export value as a unit value.** The EIA's sentence found says the
     average price "is based on the free alongside ship (f.a.s) value" and does not say "divided by a quantity";
     calling it a unit value is the atlas's reading, said so in the methodology, and its last year is marked estimated
     because the EIA says the most recent periods are preliminary. The series is named "Metallurgical coal, US export
     unit value" and its basis quotes the EIA's own title, "Export price : metallurgical : total world : all terminals
     : annual", in quotation marks, and so does the registry's text for the EIA's coal file. A "no" shows the series with the EIA's words only (the change of one row of `priceWords.ts` and of its
     kind).
   - **"Quoted at <place>" for 11 series,** from the hand-typed `prices` lists of the assets, a fact about a figure
     and not an instruction. The two Los Angeles series have no place because the EIA defines Los Angeles as the
     delivery point in "any port city in southern California", narrower than the port the atlas holds; Henry Hub,
     Bangkok and Hanoi rice and the series whose definition names no asset have none; no asset type for pricing points
     and none of the audit's forty places were added. A click on a place opens the asset page and leaves the explorer
     open, so that at 390 px the page opens under the explorer. A "no" removes the line (one block of the drawer and
     the field `at`) or adds an asset type; closing the explorer first on a click is one handler.
   - **The weekly job reads the ECB's rates last, in the same step as the other prices** (a step of its own would be a
     new line of the workflow). This makes the European Central Bank a third party that a script of the atlas reads on
     a schedule: one file, `eurofxref-hist.zip` on www.ecb.europa.eu (644 kB on 1 December 2026), asked for at the
     first run after a month ends and again at each later run while the file holds no rate of the new month, so once a
     month as a rule; at least five seconds after another request to that host (the crawl delay of its robots file,
     which does not close the path); two attempts of at most two minutes each, checked every 16 KiB. The ECB's
     copyright page allows free use with the ECB cited and a modification stated (the registry quotes it); whether a
     scheduled job may read the file is the owner's to say (question 48 (q)). A run before the first rate of a month
     asks again at the next run (a file cannot be known to hold the month without being downloaded), the file's
     Last-Modified header is recorded, a fault counts only for the source `ecb-fx`, and the data file is made to match
     the cache at every run. A source of the prices job alerts at its third failed run, about seven days after the
     first. The error of the EIA step names how many series were refused, the first reason and as many of the file
     codes as fit, and the status file keeps 300 characters of an error for every source. A "no" to the scheduled
     reading removes the ECB block of
     `fetch_prices.py` and its paragraph of `docs/UPDATING.md`; the rates are then read by hand (`fx.py --from-zip`)
     and a currency ends at the last month read.
   - **Escape and the focus in the price explorer.** The order is a Controls menu, the series picker, the Units
     window, the price board, the explorer, the page, History; the Units window and the picker leave the key to a
     Controls menu, the Search or the About window; one Escape closes one of a page and an explorer that are both in
     the address (the thirteenth release closed both, and its Guide said one layer for each press). A price result
     chosen with Enter in the Search gives the focus to the explorer, closed or open on another series, and so does
     Enter on a row of the price board; the Units window does not take the focus from a visitor who moved it and
     closes with the price board. These are choices made without the owner, since the earlier behaviour was read as a
     defect. A "no" puts the earlier behaviour back (the handlers of `PriceDrawer.tsx` and `PriceUnits.tsx`,
     `holdsOwnEscape` in `web/src/lib/focusOpeners.ts`) and the Guide's sentences with it.
   - **Twenty sentences of the explorer are statements.** The rule against hint text was read to cover them: twelve
     that began with a verb addressed to the visitor ("Use "Add series" ...", "Not a date. Try ...", "Hover the chart
     ...", "Show statistics for this series", "Look up a date", "Rebase every series", "Pick a price series to begin",
     "Add this series to the chart", "Click to remove from the chart", "Choose price series", the placeholder "Search
     series" and the title of the link of the place where a price is quoted), four messages on the limit of three
     series, the heading "Shown now · click to remove", the title of a row of the price board ("Open <series> on the
     chart"), the end of the sentence on the bands of the chart ("hover them") and the name that the sort button of
     the price board gives a screen reader ("Ascending: switch to descending", now "Ascending order"). Question 24
     asked whether two of them stay ("Hover the chart ..." and "click to remove"); they were reworded before the owner's
     answer. Three lines under the explorer's own chart ("Touch the chart to read values · the range buttons zoom",
     "Drag to zoom · double-click resets · Esc closes" and, at the end of the line that lists the kinds of events,
     "click a marker to open the event") were left as they are, since the owner's decision of 24 November keeps the
     lines under the charts of the passage pages and of the price drawer; so were the footers that the chart component
     prints under the other charts and the words "· click to open" that it prints beside the name of the event under
     the pointer. A "no" returns the earlier sentences (21 strings: the name of the sort button has two forms).
   - **The chart's name, its failure message and the status line.** The price chart's name says the series, units and
     currency and the rebasing, real prices, log scale and average when they are on; a series file that cannot be
     loaded gives "The price series could not be loaded." in a status region, with no file path; the status line says
     nothing of a choice made in the explorer. The price chart still has no paragraph and no table. A "no" returns the
     name that carried the window only and the earlier message.
   - **The static pages and the new sources.** The IMF's source is held back from the pages by the licence rule (the
     registry text states no permission), and the pattern of held-back names covers IMF, International Monetary Fund
     and PCPS; the ECB's source is printable, and no page prints a converted price. The pages of cobalt, molybdenum,
     uranium and the platinum-group metals print no IMF figure. A "no" is one entry of the list of held-back sources
     or one line of the pattern.
   - **The platinum-group page's note.** It says that the flows are valued at the platinum price, the only one the
     atlas applies to every flow, and that palladium, rhodium and the other metals have prices of their own that the
     valuation does not use. A "no" is the builder's literal.
   - **The Guide's account of the price explorer.** Nine entries (the explorer, statistics, switches, Units, currency,
     board, CSV, what a series measures and where it is quoted, late series) and a table "Prices per" in the units
     section. A "no" removes an entry (one object of `web/src/lib/guide.ts` and one test row each); the hand run of
     the Guide still has to be made before a release.
   - **What the release adds to the scripts, under the 700 kB budget of entry 18.** A measurement and not a new
     choice: the price explorer's tools cost about 23 kB (12.1 kB estimated), the series and words about 3.1 kB, and
     the Guide and the join the rest; the scripts stand at 665 kB. If the budget were lowered, the seasonal fold, the
     volatility tile and the 12-month average would be the first to go (about 3.7, 1.5 and 2.5 kB).
   - **Four key-figure labels run to four lines at 390 px** (molybdenum, steel, graphite flake, sulphur; the tile is
     173 px wide), where three were asked, because the names are the cause and the decisions kept them. A "no"
     shortens the names.
   - **Thai 25% rice has no value for February to June 2008, and its basis names every empty month.** In a price
     column of the World Bank's workbook a zero is read as a month without a quotation (the workbook gives an error
     value for February 2008 and zero for March to June, then 700 in July), stored as a missing value and said in the
     basis ("The World Bank's workbook gives no price for August 1988, June 1989, June 1990 and February to June 2008
     (four error values and four zeros in its sheet): shown as no value."). The rule is narrow (the World Bank's price
     columns only; the two deviation indices and the daily WTI price of 20 April 2020 are real values at or below zero
     and are not touched). The data guard of the weekly job accepts a zero of a non-deviation price series that
     becomes a missing value, and still refuses a real value that goes missing and a deviation series' zero. A "no"
     puts the four zeros back as values, which disable the log scale and the volatility for every window that holds
     them, and the guard rule goes with it.
   - **A monthly series is drawn with a gap over a month without a value.** The chart used to join the two sides with
     a straight line; for Thai 25% rice that was a diagonal over five months with no value, which hid the gap the
     correction is about. The change also gives gaps to the Vietnamese 5% rice (11 months) and sunflower oil (5). The
     CSV of a series with missing months has no row for such a month and no note column, for any series, and was not
     changed. A "no" keeps the line joined and relies on the basis note (one option of the chart's gap rule for
     monthly series).
   - **The mode of the builder that adds named series reads the World Bank's workbook** and refuses a daily or monthly
     series whose input ends before the index's entry, so that a lagging workbook cannot overwrite published months;
     the public index's rice entry ended at November 2026 when the release was built, on 3 December 2026 (the weekly
     job of the public branch, started by hand that morning because GitHub had not started the scheduled run of the
     evening before, had read the World Bank's new workbook), and the call for rice would have refused the workbook of
     the building machine, which ended at October: the current workbook (803 months, to November 2026) was downloaded
     once, with the job's own function, and the series was rebuilt from it without its zeros. A "no" is the reader and
     its refusal in `build_prices.py`.

20. Fifteenth release, each reversible:
   - **The Eurostat exceptions.** Eurostat's copyright page lists among its exceptions to free reuse "Data for
     countries other than" the Member States of the European Union and of the European Free Trade Association and the
     official acceding and candidate countries, with the United States, Japan and China as examples. The series read are declarations of member states in
     which a non-European country is only the partner, and the atlas reads the exception as concerning the statistics of
     those countries that Eurostat holds; Austria's exception (data at the eight digits of the Combined Nomenclature, for
     sale) is read as concerning the eight-digit codes and selling, because the atlas reads six-digit codes and sells
     nothing. No page read settles either, and whether a table by partner as a whole may be offered as a file is not
     settled by the page. This is the choice that two texts call "listed in PROGRESS.md": `NOTICE.md` (the Eurostat
     bullet) and `METHODOLOGY.md` (the lead "Terms.") say "The reading of the exceptions is a choice made without the
     owner, listed in PROGRESS.md." A "no" stops the Eurostat layer: the Eurostat reporters of the monthly files, the cache
     and the block for lanes that end in a member state of the Union are removed, and the work that read them
     is undone (data files and one block); the Census and UN Comtrade readings do not depend on it.
   - **The Eurostat answers are kept as received.** The repository keeps the answers of the monthly reading by month,
     reporter, product code and partner, in hundreds of kilograms (`pipeline/cache/monthly_comext.csv.gz`, 248,784 rows on 3
     December 2026, 156,726 before the floor of the reader was removed), with the source acknowledged in the registry, `NOTICE.md` and the meta file beside the cache, and
     offers no download. The owner decided this on 3 December 2026 (see "Decisions of the owner"); the choice that remains
     is that the three places state it in one set of words, which a test holds equal, and that the working file leaves out
     the aggregates of Eurostat's partner dimension and the partners the atlas cannot name, and keeps every row of the
     others (see "The reader of Eurostat keeps every row of a partner the table names", below). A "no" to the wording is one statement in three places;
     the alternative the owner was offered and did not choose, keeping only the atlas's sums by group, would replace the
     cache's rows with those sums.
   - **The US Census Bureau's files are read on the strength of two pages.** The Bureau's statement for users who create
     their own estimates (citation page, revised 24 February 2026: "should cite the Census Bureau as the source of the
     original data only") and its open-government page (revised 8 July 2026: its data is "freely available for use and
     re-use by the public") were read on 1 December 2026. No page of the foreign-trade section that was read names a
     licence for the trade files, and the Bureau's question-and-answer site could not be reached on that day, so the
     registry says "terms to be confirmed" and offers no download. The atlas reads the statement as concerning estimates
     made from the data, which its monthly sums are; the cache holds those sums and no record of a file, and no value in
     dollars. It answers open question 27 by a page read, for the monthly series. This is the choice that two texts call
     "listed in PROGRESS.md": `METHODOLOGY.md` (the lead of the Bureau's bullet) and `NOTICE.md` (the bullet on the
     imports) say "This reading is a choice made without the owner, listed in PROGRESS.md." A "no" stops the Census layer:
     the 36 Census reporters, the cache and the 478 series are removed (the work that read the exports and the imports
     is undone); the Eurostat and UN Comtrade readings do not depend on it.
   - **A fixture of 156 records of the Bureau's own file stays in the tests.** Two ten-digit codes cut from the file of
     September 2026, with the Bureau's layout, concordance and country files, are kept for tests only, although the terms for
     republishing records of the trade files are not settled. This is the choice that `NOTICE.md` (the bullet on the
     Bureau's exports) calls "listed in PROGRESS.md": "For tests the repository also keeps a fixture of twenty synthetic
     rows of the layout of the file, with made-up codes, countries and quantities, none of them a row of a file of the
     Bureau, and a further fixture of 156 records of two ten-digit codes cut from the file of September 2026, with the
     Bureau's layout, concordance and country files (the Bureau's own records, kept for tests only; the terms for
     republishing records of the trade files are not settled, as said above: a choice made without the owner, listed in
     PROGRESS.md)." A "no" replaces the 156 records by synthetic rows and rewrites the tests that read them.
   - **The United States' exports are domestic exports, and every export file was read again.** The Bureau marks each export
     record as domestic or foreign (goods of foreign origin that leave again). A lane of the atlas starts in the country of
     origin, so only the domestic exports are added, to the sums of the months, of the base year, of the volume groups and
     of their vessel rows; the foreign exports are totalled apart in the meta of each file, and a mark that is neither of
     the two refuses the file. The 22 export files were read again from disk on 3 December 2026. Potash's 2024 base falls from
     4,434.1 kt to 104.1 kt, below the band, and two lane series lose months (potash from China, 33 months before and 25
     now; monoammonium phosphate from Australia, 17 and 15: months in which only foreign exports went to a country now have
     no figure). A "no" adds the foreign exports back, which makes potash's exports 97.65% foreign goods again, and needs a
     rewording of the sentence that says what the series are.
   - **The United States' crude oil and LNG are shown as Atlas estimates, converted from a declared volume.** Crude oil at
     7.33 barrels per tonne, the factor the commodity pages print (two decimals), which the note names for what it is, the
     atlas's median ratio of two EIA series (see "One density for crude oil", below); LNG at the density of the Bureau's own
     vessel rows of the period (the shipping weight divided by the quantity, over the records whose whole value went by
     vessel, at least ten records for a ten-digit code, `MIN_VESSEL_ROWS` being an assumption of the atlas), never lent
     from one month or file to another; labelled "Atlas estimate" with the method in the note, printed with two
     significant digits. Two LNG months give a density a little under the 420 kg per cubic metre that the design expected
     (417.1 in September 2025 and 410.7 in September 2026), used as the file gives them. This is the choice that
     `METHODOLOGY.md` (the lead "Volume units.") calls "listed in PROGRESS.md": "This reading of the owner's decision on
     estimates, for a volume converted by a density, is a choice made without the owner, listed in PROGRESS.md." (the
     owner's decision of 22 November 2026 allows an "Atlas estimate" when no free source gives the figure; whether a density
     taken from the Bureau's own vessel rows is such an estimate is the atlas's reading). A "no" removes the two groups from
     the monthly files (`PUBLISHED_VOLUME_GROUPS` in `pipeline/trade/monthly_codes.py` and a run of the builder; the reader
     keeps reading them) or changes the label to "Atlas conversion".
   - **The United States' liquefied petroleum gas is read and not shown.** One code of the group (2711120020) has fewer than
     ten domestic vessel rows in 18 of the 21 months, so a series would have a figure in 3 months and would say "no quantity
     recorded" where the Bureau recorded a volume, which is false; the group stays out of the monthly files until the atlas
     has a density it can state for every month, and the comparison file gives that reason. The base year is built. LPG's
     groups of the importers are shown. A "no" adds the group to `PUBLISHED_VOLUME_GROUPS` and removes its reason, which the
     tests then require, and publishes series that print "no quantity recorded" in months when the Bureau recorded a volume.
   - **Corn from the United States to Mexico.** The Bureau's file gives about 24.9 Mt for 2024 against 7.77 Mt in CEPII BACI
     (3.2 times), and the lane's own note says "56% below 2023". The BACI figure is not touched; the monthly block shows
     both, and the methodology names the pair. This is the choice that `METHODOLOGY.md` (the lead "Corn from the United
     States to Mexico.") calls "listed in PROGRESS.md": "This reading is a choice made without the owner, listed in
     PROGRESS.md." The atlas corrected the similar pair of LPG from the United States to Mexico in the seventh release, a choice made
     without the owner (item 12 above), and this one follows the same rule. A "no" corrects the BACI
     figure of the corn pair by the same rule, and the group's row of the exceptions then goes.
   - **The imports of the United States, and the lane that two reporters declare.** The import files are read by country of
     origin, in the first quantity of general imports (`GEN_QY1`), not of imports for consumption (`CON_QY1`), an assumption
     of the atlas. A lane that ends in the United States has one declaration, the importer's. A lane that starts in the United
     States and ends in a country that also declares it has one chart, the importer's line solid and the exporter's dashed,
     two source lines and one notice. The files of the two flows can stop at different months, each series ends where its own file does, and the
     job names the older of the two latest months as the latest month of the source. Two texts call this "listed in
     PROGRESS.md": `METHODOLOGY.md` (the lead "The imports of the United States, and the lane with two reporters.") says
     "This reading is a choice made without the owner, listed in PROGRESS.md." and `docs/UPDATING.md` (the section on the
     Census import files) says "The quantity read is the first quantity of general imports (`GEN_QY1`), not of imports for
     consumption (`CON_QY1`): an assumption of the atlas, listed in PROGRESS.md for the owner." A "no" changes the field the
     reader takes (one constant of the reader and a rebuild of the import cache from the files) or drops the imports (16
     reporters).
   - **India's monthly series are published although UN Comtrade's licence agreement asks for a written permission.** The
     licence agreement (read on 3 December 2026) prohibits "any copying, automated browsing or downloading, redistribution,
     publication, or commercial exploitation" of UN Comtrade's material "without the prior written permission of the United
     Nations", and counts the United Nations' policies on the use of UN Comtrade as part of the agreement. UN Comtrade's
     own policy page on use and re-dissemination says that permission is not required for a free-of-charge data
     visualisation application and for limited amounts of data in a few tables and graphs, credited "Source: UN Comtrade.".
     The atlas relies on that page: a chart and a short table on the lanes that end in India, the atlas's sums only, no
     download, nothing scheduled, a reading by hand through the interface that the key of a free account opens. The United
     Nations' general terms of use, which the licence says apply in addition, grant a permission for "personal,
     non-commercial use, without any right to resell or redistribute them or to compile or create derivative works
     therefrom": neither they nor the licence permit a publication, and that the policy page governs UN Comtrade's data is
     the atlas's reading, as is the reading that the monthly series are "limited amounts" (the cache holds 3,540 rows of the
     atlas's own sums, far under the 100,000 records the page names, and a test fails at 20,000, a limit that the atlas set
     itself). No written permission was
     asked for or received, and none will be (the owner's decision of 3 December 2026). The owner was told all of this on 3
     December 2026 and did not ask for the withdrawal of the series. This is the choice that two texts call "listed in
     PROGRESS.md": `METHODOLOGY.md` (the lead "UN Comtrade, India.") and `NOTICE.md` (the bullet on India's monthly
     imports) say "This reading is a choice made without the owner, listed in PROGRESS.md." A "no" withdraws India's series
     (the five India reporters and 61 series of the lane files, the table's rows of India's origins and the cache); the lane
     files of the other two sources do not depend on them.
   - **The few yearly figures of the tin page stay.** They were published since an earlier release from UN Comtrade's public
     preview, credited "Source: UN Comtrade."; the same reading of the policy page covers them, with the same reservation. The
     tracked file keeps, for each year read, China's declared total and the figures of Myanmar and of the five largest
     origins as UN Comtrade gives them, in tonnes and US dollars; the page prints fewer, and the documents now say what the file
     keeps. Default: kept. The owner may keep the file as it is, trim it to what the page prints, or withdraw it; a "no"
     to the use removes the figures from the tin page.
   - **UN Comtrade's estimated weights are kept apart and shown.** Part of India's net weights are estimates that UN Comtrade
     makes and flags; the cache keeps those kilograms in a seventh column, the lane page prints the share of the mass that was
     estimated (for the last twelve months and for the base year) and the table marks the partner with a dagger, with the
     shares in its hover text and its text for a screen reader and the fact in the footnote. A "no" prints the weights as
     UN Comtrade gives them, as declarations, which is what a reviewer found false.
   - **UN Comtrade's code for "Other Asia, not elsewhere specified" is read as Taiwan,** as the atlas reads it everywhere
     else (through the one mapping of the codes in `clean.py`): 32 rows, 371 kt of refined products. A "no" drops the code
     again from India's series and from the Census comparison.
   - **The reading of India is by hand, one request at a time.** Ten seconds or more apart, at most 40 requests in a sitting (a limit that the atlas set itself, as the 20,000 rows above),
     the answers kept under a folder that git ignores, the key in no file, nothing scheduled; India is the only reporter of
     this source (China has no month after December 2024 in UN Comtrade). A "no" is a scheduled reading, which the terms
     above do not support, or a different pace.
   - **Brazil's monthly exports are not read.** The ministry's page says its site's content is under "Creative Commons
     Atribuição-SemDerivações 3.0 Não Adaptada"; neither that page nor the licence text read says whether a sum of rows or a
     conversion of kilograms to tonnes is an adaptation. Default: not used. A "no" (a "yes" to the use) would add a reader
     of Comex Stat; if the answer is "unchanged cells only", a different design (a table of Brazil's own rows, with
     no sum and no conversion) would need its own work.
   - **The new visible blocks.** The lane block "Latest months" directly under the tiles and the commodity page's fold
     "Latest months, as declared" right after "Seaborne lanes", closed when the page opens, are of the kind the pages
     already hold (a chart and a table with a source and a period); the block carries the tag `latest` and no year tag;
     country names have no "the" in its sentences; the definition line and Eurostat's notice appear once for each block; a
     group's name heads its table when the page has several groups or when the group is not the page's own commodity; the
     Change column is not coloured; no sentence tells the visitor what to do; the About window has two new list items (the
     credit "Latest months of trade", and a Method item). A "no" removes a block (one component each, with its tests, its
     Guide entry and its methodology paragraph) or an item.
   - **A figure beside the base year is the sum of the reporter's twelve latest months.** It is set against the same
     reporter's own sum of the base year, never against the CEPII BACI figure. The first design printed a sum only when all
     twelve months have a figure; the reading of the Bureau's files (zeros and absent months are months with no recorded
     export) and the first reviewers' finding changed that: a sum is of the months that have a record, with the count in
     visible text, no zero written, "none recorded" when the count is zero, and the change given when both windows hold at
     least one month. For an estimate with no month in the window the cell reads "no figure", because a month of a
     converted volume can lack a density where the Bureau gave a quantity. A "no" is the first design (a sum only for a full
     year) or "none recorded" for an estimate too.
   - **A reporter's latest month is the latest month it reported.** Not the last month of its longest series: the window of
     twelve months ends there, and a reporter whose figures stop before the window shows "none recorded". A "no" returns
     the end of the longest series, which printed a month too early for 40 of 314 reporters.
   - **The comparison with the yearly flows.** The band (10th to 90th percentile of the ratios of the pairs whose extract
     figure reaches 500 kt) is derived from the data it then tests and is a detector of changes, not a test against CEPII
     BACI; a pair is tested when the larger of its two sides reaches 500 kt (the floor is the atlas's, as are `MIN_PAIRS` of
     10 and the percentiles); the Bureau's exports and imports share one band (95 pairs) so that they are judged by the same
     limits; a pair outside it prints its ratio and the CEPII BACI figure of the extract; a group outside it carries a row of
     `monthly_codes.EXCEPTIONS` that only adds a fact and claims no cause, or the general statement; where Taiwan's figures
     go the comparison reads them through the one mapping of the codes; a value that would round to zero has no `xk`; the
     potash row says that the Bureau's file of the base year also holds foreign exports of the group, which the atlas does not
     add and the meta of the cache gives, with no figure typed (4,330 kt foreign against 104 kt domestic, in the meta of the
     file of December 2024); the row of refined products
     for India's imports was removed because the group is now inside India's band. A "no" changes one rule each: the floor
     (`PAIR_KT`), the shared band (the basis of the Bureau's two flows in the builder) or a row of the exceptions.
   - **A group outside the band after a later reading does not stop the build.** The comparison file gives it the general
     statement for its side of the band, with no figure and no cause; the builder prints the groups and the status file and
     the log name them; no issue opens and the digest leaves them out. A person looks at the pair ratios for a factor of 10,
     100 or 1,000, which would be a unit read wrong, and adds a row when it is not one. A "no" makes such a group stop the
     build, as it did before this release, and a test red on the commit of a scheduled job.
   - **The monthly step.** An answer of HTTP 403 or 429 to a code stops that host for the run at once; the reading stops
     asking after 30 minutes; a run in which one code is refused is recorded as a failure of that source, the other codes
     being written, and an issue opens after two such months; the step has no cron line of its own (it follows the yearly
     update of the 15th); the repository's history grows by the size of the cache at each monthly rewrite (stated in
     `docs/UPDATING.md`); the sources and the build are named `customs-comext`, `customs-census` and
     `build-customs-monthly`; the step never reads old files again for volumes (only a hand load does); `MAX_DOWNLOADS`
     stays 4 files of each flow a run, so that the Bureau's backlog of files posted again does not clear (see the known
     limits). A "no" changes one rule each: the thresholds (named constants), a second cron date (which the round's rule
     forbids), or six downloads a flow (16 to 25 minutes of the 30, which would not clear the list either).
   - **When the build of the monthly files fails the step puts back the caches too.** The four cache files, the monthly
     files and the comparison file go back to their earlier bytes, the meta of a cache before its rows and the index of the
     monthly files after the files it names, also when the step is stopped by a signal (inside the builder and the validator
     too); the two sources are recorded as having answered with the mark `set_aside`; only the build fails and opens its
     issue. The alternative was to leave the new reading in the cache and put back the files alone, which leaves a test red
     on a checkout until the next run. A "no" is that alternative.
   - **The freshness tab does not print "reading set aside".** For the two customs sources, when a build failed, it shows the
     earlier end of data and the day of the run; the words are in the status file and the log. A line in the tab (read from the
     source's `set_aside`, with its test) is a change of the page, left to a later release. A "yes" is that line.
   - **The data guard stays strict for a source that withdraws months.** When a reporter's series come back shorter than in
     the last commit, or a group loses every series of one source, the guard, which the monthly step now runs on its own
     files, refuses them: the reading is set aside and the issue "Data update failing: build-customs-monthly" opens; a person
     starts the job by hand with the large moves accepted if the withdrawal is real. A "no" lets the guard accept a reporter
     that lags by a few months.
   - **The tests of the monthly layer start from a state they build themselves.** A test that starts from committed data
     asserts only what holds in every state the scheduled jobs can leave (the two Census flows on different months, a month
     more, a revision, a group outside the band); the tracked state alone is not the proof. A "no" lets a test assert the
     tracked state, which went red in several places in the simulations.
   - **The lag of four months for Eurostat and three for the Census Bureau.** The freshness table and the weekly staleness
     check call `customs-comext` late from 00:00 UTC of the 17th of the fourth month after its latest month (kind
     `month-lag4`) and `customs-census` from the 17th of the third (`month-lag3`), so that the 15th, the day the job reads,
     and the day after it do not flag a healthy source as stale for a month (see "The two customs sources are late from the
     17th", below). A "no" is one table of cases read by both implementations. The sixteenth release moved the day to the
     18th (three days from 00:00 UTC of the 15th; the table holds 46 cases): see item 21, question 49 (y) and "Known
     limits".
   - **The scope of the Eurostat layer is a rule, not a list.** A group is read when at least a stated number of its main
     lanes (`MIN_LANES`) end in a member state of the Union from outside it, which gives 41 groups on 3 December 2026; steel
     is left out (a prefix of more than a hundred codes); seven groups are asked at a heading (barley, pig iron and rapeseed
     oil, whose 1992 codes answer with no value in the base year; soybeans, wheat, rapeseed and refined products, whose codes
     were split); a record of zero net mass is "no figure" (Finland for crude oil, France for LNG); a partner whose total
     over the window is under 1 kt is not listed in the bloc's table of origins (below), and the reader keeps every row of a
     partner the table names. The Census groups are the output of a rule
     too (at least a stated number of main lanes that start in the United States and a code in kilograms or tonnes), so a
     group with a code in another unit is not read; five groups with a six-digit code that has no counterpart in Schedule B
     (cobalt, soluble coffee, rapeseed meal, sugar, superphosphates) are listed as incomplete and left out, and sorghum and
     sulphur are read as their heading. A "no" changes the rule's constants or a heading.
   - **The Census window starts in January 2025.** A constant of the reader, chosen after measuring the time one file takes
     to download (one file was 108 MB, read in 68 seconds): the exports are read in sittings by hand, at least three seconds apart; two
     `Last-Modified` dates less than 60 seconds apart are one posting; a January is judged against the January before; the
     unit fingerprint covers the groups read. A "no" moves the window, which changes the size of the first load.
   - **The country tables of the Census were built from the January 2025 file.** The file of December 2024 was not readable
     from the tree when they were built; the table has 238 codes, 230 matched, and a code that names no country of the atlas
     (an aggregate, an area, an overseas department) is counted and kept out. The 2026 name for Nauru (`NAOERO`) is accepted.
     The table of import codes (`pipeline/cache/census_hts.csv`) was not refreshed and lacks four codes of the newest files.
     A "no" rebuilds either table from a current file.
   - **The words of the page.** An estimate with a partial window reads "Atlas estimate, 11 of 12 months to Sep 2026"; a run
     of two months is "Mar 2025 to Apr 2025" with no count and a run of three or more carries "(N months)"; the table's visible
     count is "9 of 12" and the month is in the header's hidden text and in the source line; the change is shown as a plain
     percentage even where one window has fewer than twelve months (the counts are visible under the two sums and both are in
     the cell's title), to two significant digits, worked out from the sums before they are rounded, for two estimates;
     a table of estimates is headed "2024, same source" and the tables of declared figures "2024 as declared"; the ratio of
     the comparison sentence has two decimals; a figure that is not zero is never printed as zero; when the file of a group
     that the index lists cannot be loaded the block says "The latest months could not be loaded."; no count line is printed under "none recorded"; a row whose base-year figure lies outside the band
     carries a double dagger and one footnote, "The base-year figure lies outside the usual range around the CEPII BACI figure
     of the pair; the atlas does not establish why.", under every table, without the word "declared" or "estimate" (the
     mark's own sentence says which); India's shares of estimated weight are in the dagger's title and its hidden text, and
     in a visible line on the lane page; the table has no base-year column below 480 px (hence no double dagger and no
     footnote), while the lane page prints the sentence at every width. A "no" changes one text each (all are in
     `web/src/lib/monthlyTrade.ts` and the component).
   - **The wording of the coverage sentence, of the About sentences and of "the atlas's extract".** The coverage line says
     "Pairs whose importer is India are 16.4 % of the 1,608.5 Mt of the atlas's yearly flows for coal (all types) in 2024
     (CEPII BACI with the atlas's corrections and estimates)", because the total is the atlas's own, not what CEPII BACI
     records; the extract of BACI that the comparison reads leaves out pairs under 1,000 tonnes and USD 1 million of a group
     and a year, and the page calls it "the atlas's extract"; the About list of limits types the year 2024 (a test compares it
     with the `base` of the monthly files, so it cannot drift silently); the credit item names the three sources; the Method
     item and the freshness lead-in say what is read monthly. A "no" changes one sentence each.
   - **A UN Comtrade link and credit.** The source line of India's block begins "Source: UN Comtrade." and then the registry's
     name of the entry whole ("Monthly merchandise trade of India (HS, imports by partner)"); its link is the registry's
     address, which is the interface's, not a page of the UN Comtrade site. A "no" gives the registry a separate field for
     the link to the site.
   - **Reporters whose records hold a zero quantity are described by kind, not by name, in the documents,** since names go
     stale with the next reading. A "no" is a typed list of reporters in the methodology.
   - **The statements of what the repository keeps of each source.** One statement for each customs source, identical in the
     registry (and its mirror), `NOTICE.md` and `METHODOLOGY.md`, without a repository path in the text the site prints (the
     paths are in the entry's `access` field, which the site does not print); the registry's UN Comtrade entry quotes the
     licence agreement and the general terms of use as read on 3 December 2026, gives no address for them (neither page
     printed a date of revision, and the copy of the agreement carries no address), keeps "(terms to be confirmed)" and
     allows no download; the UN Comtrade key is described only as the key of a free account, kept outside the repository. A
     "no" changes the statement in three places and a test.
   - **Where the monthly blocks show India's figures.** The commodity page's table of India's origins under "Latest months,
     as declared" shows the same sums as the lane page, as sums of twelve months; the registry, `NOTICE.md` and
     `METHODOLOGY.md` name that table beside "a chart and a short table on a lane page" in the atlas's reading of the policy
     page, and a test ties the sentence to the title the page prints. A "no" withdraws the table's rows of India.
   - **The unpublished history was rewritten so that no commit holds four real rows of a UN Comtrade answer.** A test
     fixture made of them was replaced by rows written for the test; the publication is made from the rewritten line (the
     tree is unchanged). A "no" cannot be undone once published.
   - **The two limits of the reading of UN Comtrade by hand are the atlas's own.** A sitting asks at most 40 requests, the
     retries counted (`MAX_REQUESTS` in `pipeline/trade/fetch_comtrade.py`), and the tracked cache of India's sums may hold at
     most 20,000 rows (`MAX_CACHE_ROWS` in the same file, held by a test; the cache holds 3,540 rows on 3 December 2026).
     Neither is a number that the publisher states for the atlas's use: UN Comtrade's page on use and re-dissemination
     names 100,000 records as its threshold of a limited amount, and the 20,000 rows are a fifth of that that the atlas
     chose; the 40 requests are the size of a sitting that the atlas chose. Two comments of the reader had called both limits
     the owner's go, which was false, and a test now keeps the modules of the monthly layer from speaking for the owner. A
     "no" (a higher limit, a lower one) is one constant each with its test; no figure changes.
   - **The field of the exports of goods of foreign origin is written only when they reach 1 % of the Bureau's exports of the
     group in the base year.** The reporter of the United States' exports carries `foreign` (the year's two totals, to all
     destinations, in thousand tonnes: `b` the foreign exports, `d` the domestic ones) when `b` is at least `FOREIGN_SHARE`
     = 0.01 of `b` + `d` (`pipeline/freight/build_lanes_monthly.py`, an assumption of the atlas; the validator holds the
     same constant, `web/scripts/validate-freight.mjs`, and a test holds the two equal; `METHODOLOGY.md`, the paragraph on
     domestic and foreign exports, and the registry's `use` text state it). On 3 December 2026 four groups reach it: potash
     (97.65 %), monoammonium phosphate (14.03 %), crude oil (3.56 %) and direct reduced iron (2.85 %); every other group is
     under 0.5 %. The page prints the sentence "Not counted here: ..." wherever the figures of such a reporter are printed,
     and for no other. A "no" is another share (one constant in each of the two files and the tests that hold them equal,
     the field then being written for more groups, and the validator refusing a smaller one today), or no field and no
     sentence, which brings back lanes of potash that print 0.2 kt under yearly flows of 264 kt with nothing to say why.
   - **One density for crude oil on the whole site, although the Bureau's vessel rows give another.** The United States'
     crude oil exports are converted at 7.33 barrels per tonne, the factor of the atlas's table of units, which the
     reporter's note and the methodology name for what it is: the atlas's median, over 1980 to 1999, of the ratio of two EIA
     series of the United States' crude oil production in barrels and in tonnes (`pipeline/cache/eia_barrels_per_tonne.json`,
     `METHODOLOGY.md`, the paragraph on volume units). The Bureau's records wholly by vessel would give a density of the
     exports themselves, as they do for LNG, and the atlas does not use them: two of the three codes of crude oil have too
     few such rows for a density by code, and the site has one crude oil density. One measurement, made once on the Bureau's
     file for September 2026 and stated in the methodology as that: 42 domestic export records wholly by vessel, 97.3 % of
     the month's barrels, 7.71 barrels per tonne; the atlas's factor puts the estimate of that month 5.2 % above their
     weight. A "no" converts the monthly exports with the density of the vessel rows of each month, which gives no figure
     for a month where a code lacks the rows, or accepts the factor and says the 5 % in the notes of the pages; the figures
     of the crude oil series of the United States change in either case.
   - **The reader of Eurostat keeps every row of a partner the table names; its floor is removed.** The floor of 1 kt applied
     code by code left a partner kept for one code of a group without the rows of a small second code, so that 47 series of
     the bloc were short of Eurostat's answers. A floor on the partner's total over the codes of the group was not chosen
     (the reader takes one code at a time, and a refused code keeps its old rows). The working file grew from 156,726 rows
     (1,106,790 bytes) to 248,784 rows (1,575,554 bytes), counted on `pipeline/cache/monthly_comext.csv.gz` itself;
     `pipeline/cache/monthly_comext_meta.json` holds no row count, and it is
     byte for byte the same as before. The repository's history grows by the size of the file at each monthly rewrite. A
     "no" puts the floor back and shortens 47 series of the bloc, or chooses a floor on the partner's total (a rule that
     breaks when the codes of a group are not all accepted in one reading).
   - **An origin is listed in the bloc's table only from 1 kt over the whole window.** With every small row kept, origins of
     a few hundred kilograms took places among the twelve of the table on a commodity page. The builder lists an origin
     only when the bloc's imports from it over the whole window of the cache, all the codes of the group together, reach
     `BLOC_MIN_KT` = 1 (`pipeline/freight/build_lanes_monthly.py`, an assumption of the atlas; `METHODOLOGY.md` states the
     rule); the twelve are ranked by their last twelve months and an origin with fewer than three months with a figure
     leaves its place empty. What is counted does not change: every sum, the comparison with the yearly flows and the lanes
     hold every origin. Against the state with every row kept, 31 series of the bloc, all under 0.8 kt over the window, are no longer listed; the page does
     not say that origins under 1 kt are left out (see the open questions). A "no" is another least total, one constant, or
     none, which brings the crumbs back into a table of largest origins.
   - **The monthly step judges its own files with the data guard before it keeps them, and passes the job's "accept large
     moves" setting to it.** After the validator the step runs `web/scripts/guard-data.mjs` on `data/freight/lanes-monthly`;
     the step's `env` carries the same `DATA_GUARD` expression as the finish step of `.github/workflows/update-annual.yml`.
     A refusal is a failed build of the step: its files and caches go back and one failure is recorded for
     `build-customs-monthly`, so that the yearly sources of the same run are not discarded with it (before, the finish
     action discarded the whole job when the guard refused the monthly files). A person who ticks "accept large moves"
     accepts every finding of the guard at once, in the step and in the finish action: the documents say that the list is to
     be read first. A "no" takes the guard out of the step's commands (one line and its test), which brings back a refusal
     in the finish action that discards the whole job.
   - **A monthly file may not exceed 250,000 bytes.** `MAX_FILE_BYTES` in `web/scripts/validate-freight.mjs` (an assumption
     of the atlas, stated where it is defined, with its measure: on 4 December 2026 the largest file, that of crude oil, was
     27,784 bytes for 33 months, about a ninth of the ceiling; at the growth of a month the file stays under it for more
     than twenty years); `docs/UPDATING.md` says it. A file over it is a fault of the builder and the validator refuses it,
     which makes the step set its reading aside, at every run until a person has looked at why the file grew (a fault of the
     build is likelier than growth) and raised the ceiling with the size beside it; `docs/UPDATING.md` says so, and a test reads the
     number of the document from where the ceiling is defined. A "no" is another ceiling, one constant, the comment and the document.
   - **The two customs sources are late from the 17th of the month.** The job reads on the evening of the 15th (22:17 UTC,
     `.github/workflows/update-annual.yml`) and GitHub can start it many hours late (the weekly jobs started six to seven
     hours late in the week of 25 November 2026, and the scheduled runs of the week of 30 November 2026 14 hours 35 minutes
     to 24 hours 53 minutes late), and the new month is on the site only after the job's commit and the publication that
     follows, so a whole day of margin is kept after the day of the reading: `pipeline/common/staleness.py`
     (`READ_ON_THE_15TH`, `READ_MARGIN_DAYS`, an assumption of the atlas: two days from 00:00 UTC of the 15th) and
     `web/src/lib/status.ts` (the same two names, a test holding the two margins equal) call `customs-comext` (kind
     `month-lag4`) and `customs-census` (kind `month-lag3`) late from 00:00 UTC of the 17th of the fourth and of the third
     month after their latest month; a series read every week (kind `month`) keeps its rule, late from the 15th. The 17th at
     00:00 UTC is 25 hours 43 minutes after the scheduled start of the job, and the weekly check
     (`.github/workflows/check-staleness.yml`, Mondays at 13:37 UTC) of a Monday that is the 16th comes 15 hours 20 minutes
     after it, so it does not call the source late, while the check of a Monday that is the 17th comes 39 hours 20 minutes
     after it (both read from the cron lines of the two workflows). For the page to say "A newer month should have been
     published by now." before the job has published, the job would have to start more than 20 hours 58 minutes late, its
     limit of 285 minutes counted. The first rule of this release, the 16th, made the page call the Census Bureau's row late
     from midnight of the 16th until the publication that follows the job (two minutes for a job that starts on time, hours
     for one that GitHub starts late), every month in the calendar of six months that tried it, and Eurostat's in two of
     seven. Without any margin the weekly check of a Monday that is a 15th (15 February and 15 March 2027) would open "Data
     stale" for a source on time. `docs/UPDATING.md` ("When the source is late") says it, and
     `pipeline/tests/test_staleness_late_day.py` and `web/scripts/status-late-day.test.mjs` hold the instants, with one table
     of 37 cases (`pipeline/tests/fixtures/month_lag_cases.json`) that both implementations read. A "no" is another margin
     (one constant in each implementation and the table of cases): the 16th brings back the time of "should have been
     published" every month, and the 15th the issue on the Mondays that are a 15th. The sixteenth release moved the day to
     the 18th (three days from 00:00 UTC of the 15th; the table holds 46 cases): see item 21, question 49 (y) and "Known
     limits".
   - **The rule of the published texts does not read the raw error of the status file.** The test that no published text names a
     repository path or a code name (`NoRepositoryInTheTexts` in `pipeline/tests/test_final_fixes.py`, the function
     `published_text_problems`) reads every string of every `.json` and `.geojson` file under `data/`, except the `last_error`
     of an entry of `sources` in `data/_status/updates.json`: that key, in that file, at that place only (the same text anywhere
     else in the status file, or in any other data file, still fails the rule). The `last_error` is the raw error of a failed
     run: an exception's text, the first line of a checker's errors, the name of a script and the path of a file. It is for the
     person who maintains the atlas and for the issue "Data update failing: <source>", and the site never copies it (the head
     comment of `web/src/lib/status.ts` says so, and a test holds that no file of `web/src`, of the static page, of `web/public` or
     of the build scripts names the field). Without this a refused build of the monthly step records the checker's own line (a
     script name and a path under `data/`) in the committed status file, the checks that precede the publication then fail, the
     site is not republished and an issue "Site not republished" opens until a person edits the file or the source succeeds
     again (a month for the monthly sources, with the weekly updates waiting behind). The rule is stated in the docstring of
     `published_text_problems` and in `docs/UPDATING.md` (where the status file is described: "The last error is the raw message of
     the run, for the person who reads the issue"). Every job records raw
     texts, and the committed status file already held one for CEPII BACI, a host and a path, that passed only because its words
     are not on the rule's list. The raw text of a failed run is also the `note` of each failed line of the log
     (`data/_status/log.jsonl`), which the rule never read because it reads `.json` and `.geojson` files only; the log has
     carried it since the first release, the site shows neither, and no secret was found in such a text (the pipeline uses no
     key). No failure text changes. A "no" has the rule read the field again, and then every job has to record a failure in
     plain words instead of the checker's own line (a rewriting of each text, which has to foresee them all), or a person has to
     edit the status file after each refused build before the site can be republished.
   - **The sentence on the exports of goods of foreign origin prints its two totals in the file's unit.** The four files that
     carry the field are in Mt, so the sentence reads "4.33 Mt ... 0.10 Mt" for potash, not "4,330 kt ... 104 kt": both go
     through the function that prints every flow of the site (`foreignLine` in `web/src/lib/monthlyTrade.ts`), which prints
     a group in one unit on every page and an estimate to two significant digits. The first design of the page had written the
     figures in kt; the files' own unit was taken. A "no" is a sentence that converts its two figures to kt, which prints
     two units for one group on one page.
   - **The checks give the Python unit suite 45 minutes and their job 60.** `.github/workflows/ci.yml` (`timeout-minutes`:
     the step of the unit suite 45, from 15; the job 60, from 25). The tests of the monthly customs layer rebuild their files
     many times: the suite of the fourteenth release took 4 minutes 1 second on GitHub's machines, and the suite with three
     merged packages of this release took 1,151 seconds on a loaded machine of the work, which is about 17 to 19 minutes
     expected on GitHub, over the old limit (the four runs of 4 December 2026 on GitHub then took 21 to 27 minutes); a limit
     is not the time the suite takes, but a step stopped at its limit fails the checks whatever the tests would have said. No
     new workflow, job, step or cron line. A "no" is the earlier limits, which the unit suite of this release would exceed,
     or a package of a later release that brings the suite down first.

21. Sixteenth release, each reversible:
   - **The two customs sources are late from the 18th of the month.** The margin after the day of the reading is three days
     from 00:00 UTC of the 15th, where the fifteenth release had two (`READ_MARGIN_DAYS` in `pipeline/common/staleness.py`
     and in `web/src/lib/status.ts`; the table of cases that both implementations read holds 46 cases). GitHub started the
     scheduled runs of the week of 30 November 2026 up to 24 hours 53 minutes late, more than the 20 hours 58 minutes that
     the 17th left a job that runs to its limit of 285 minutes; the 18th leaves 44 hours 58 minutes. The price is that a
     source which publishes nothing is called late a day later: the row of the Census Bureau from 18 December 2026 and that
     of Eurostat from 18 January 2027, their latest month being September 2026. A "no" is another margin (one constant in
     each implementation and the table of cases): the 17th brings back the sentence "A newer month should have been published
     by now." for a source that is being read, when GitHub starts the job more than 20 hours 58 minutes late and the job runs
     to its limit (question 49 (y)).
   - **Rows with exactly equal quantities stand by the larger declared value, then by the country codes.** In the two cuts of
     the twenty main flows, in the ranked tables of exporters and importers built from the customs data and in the fine-metal
     totals (`pipeline/commodities/build_commodities.py`), the tonnes rank first, then the declared value, larger first, then
     the codes. With this order the page of the platinum-group metals keeps the twenty main flows that the site shows since 4
     December 2026: of the three flows at 13.0 t, Germany to Switzerland and the United States to Germany close the list, and
     Italy to Germany, which has the smallest declared value, is left out. The other ranked tables keep the order they are
     read in. A "no" is another key after the tonnes (the codes alone, or the smaller value first): one line in each of the
     four sorts, the expected order in `pipeline/tests/test_sort_order.py`, and a rebuild that moves only rows with equal
     quantities.
   - **The digest of changes says nothing of a first reading, and its entry of 4 December 2026 stays.** "What changed" lists
     a source under "New data" only from the first change that follows its first reading, and keeps the print of a source
     that a reading does not find, so that its next change is still listed (`published()` in `pipeline/common/changes.py`).
     The entry of 4 December 2026, which lists Eurostat and the US Census Bureau though neither had published a new month,
     stays in the published digest as it was written: the digest is a record of what the site said. A "no" is that entry
     taken out of `data/_status/changes.json` by hand, or a first reading listed as before (one condition in `published()`).

22. Seventeenth release, each reversible:
   - **Where the built style differs from the image the owner chose.** The colours of the flows are a little darker, so that
     each line reaches 3:1 on the sea (energy `#ad6702` for `#c77700`, softs `#0d8a49` for `#2f9e5b`, freight `#01859c` for
     `#0a8fa8`); the moving dots are dark beads, not light sparks; there are no white numbered discs; the lines are opaque
     with a white edge. The owner was sent captures of the built site and the list of these differences before the publication. A
     "no" to one of them is a value of the palette or of the map's paint (`web/src/lib/palette.ts`,
     `web/src/styles/tokens.css`, `web/src/map/controller.ts`), with the contrast figures of `METHODOLOGY.md` measured
     again.
   - **No dark style and no switch.** The site has the one style the owner chose. A switch would be a setting to remember, and
     nothing is stored in the browser; a dark style kept beside the light one would double every colour rule and every
     capture to check. A "no" is a second set of tokens and of palette values.
   - **Source Serif 4 for the titles and the figures, in place of IBM Plex Mono for the figures.** The image shows serif
     titles and serif figures. Source Serif 4 is a free serif (SIL Open Font License 1.1) with lining and tabular figures,
     in one variable file that the site serves itself. A "no" is another face in two tokens and in the font credits.
   - **The selected line has a navy edge.** Not in the image, and added after the independent reading of the built site:
     with every line opaque, the selected lane was hard to find among the freight routes. A "no" is the white edge again
     (two expressions of `web/src/map/controller.ts`, one of `web/src/map/modules/infrastructure.ts`, and their test), or
     another way to tell the selected line, such as dimming the freight routes while a lane is open.
   - **The density of the first view was not reduced.** With every layer and every asset on, as the owner decided earlier, the
     first view is denser than the image, which was drawn from fewer lines. Nothing was hidden or thinned to come nearer to
     the image: that would undo that decision or change the width scale of the flows. If the owner wants a lighter view, the lever
     is the range of the line widths (never the opacity, since the contrast figures are measured on the colours as typed).

23. Eighteenth release, each reversible:
   - **The two Wikipedia columns of reserves, and not the better table.** Wikipedia is an accepted source for now (the
     owner's decision of 22 November 2026), and each of the two lists has a column whose publisher its own reference names:
     OPEC's Annual Statistical Bulletin 2025 for oil, the EIA's International Energy Statistics for gas. BGR's table by
     country (the German Federal Institute for Geosciences and Natural Resources) is cleaner than these two columns, but
     its pages state no terms of reuse for the tables, and the atlas asks nobody for a permission (the owner's answer of 4
     December 2026: no message and no request is sent to anyone). A "no" is another source for either table:
     `pipeline/commodities/read_reserves.py` and `build_commodities.py`, the two registry entries and their mirror, and the
     notes.
   - **Canada is left out of the oil table, and uncoloured.** The OPEC column leaves out oil sands, so its 4.3 Gbbl for
     Canada is not Canada's reserves as the atlas would show them; leaving the row out says nothing false of the country,
     the note says why, and the figure stays in the cache and in the row "Not given by country". A "no" shows the row with
     a note (one entry of `LEFT_OUT` in `build_commodities.py`), or takes Canada's figure from another column (question 50
     (a)).
   - **The unit Gbbl and the two years.** Oil is shown in billion barrels (Gbbl), where the page gives millions of barrels:
     a change of prefix, not an Atlas conversion, and the Guide explains the unit. The year of the oil table, 2024, is
     inferred from the edition of the bulletin, since the column prints none; the year of the gas table, 2021, is the one
     in the heading of the column, although the article's reference for it was retrieved on 17 January 2019. A "no" is
     millions of barrels (the builder, the label and the tests) or another year in the cache.
   - **Global Energy Monitor's status words are taken as they are.** A unit counts as operating, or as under construction,
     as the workbook says; the atlas moves none to another status, and the notes name the assets that its own layer records
     as damaged or suspended without matching them to the workbook's units (damaged: Ras Laffan LNG (Qatargas / RasGas);
     suspended: Vysotsk LNG, Portovaya LNG). The place the workbook lists that is not in the atlas's list of countries (0.1
     Mtpa in Gibraltar) is left out of the regasification table and named in its note. One registry entry covers the
     tracker, and the extract keeps every unit and status. A "no" is a rule of the atlas applied to the units, in
     `pipeline/infrastructure/gem_lng.py` and the notes. The notes of the tables say where a country's sum is a floor: 1
     unit of the liquefaction table in operation, 11 units of the regasification table in operation, 5 units of the
     regasification table under construction.
   - **The grouping of clean products against fuel oil.** Gasoline, jet fuel and kerosene, and gas oil and diesel are clean
     products and fuel oil is the dirty one ("Atlas grouping"); LPG, other products and naphtha are in neither group, and
     naphtha has no EIA series and no column. The grouping rests on no source: none of the pages the atlas cites for tanker
     classes defines it. The share is taken against fuel oil only, and the text under the table says so. A figure of zero
     or less in an EIA series is no figure. A "no" is another grouping (`pipeline/commodities/oil_products.py` and
     `web/src/lib/products.ts`) or no share at all.
   - **The budget of the scripts is 800 kB.** The scripts of the build, the map library apart, measure 702 kB against a
     budget of 700 kB, and the energy pages that follow add scripts on purpose; the budget is set at 800 kB so that they
     fit, and the other budgets do not change. A "no" lowers it again and cuts what does not fit (one line of
     `web/scripts/check-size.mjs`).

24. Nineteenth release, each reversible:
   - **Ports that the lanes name get a page from 10 Mt of pair-end tonnage.** The threshold (`THRESHOLD_KT` in
     `pipeline/infrastructure/lane_ports.py`), the pairing with a PortWatch port within 15 km by UN/LOCODE or by name,
     the table of decisions made by hand (pairs, aliases and holds, each with a sentence) and the choice that a new port
     gets no PortWatch id, so no series, are the atlas's. A "no" to the threshold or to a pairing is one constant or one
     entry of `lane_ports_review.json`; as `lane_ports.py --apply` only adds ports, a port already added is then taken
     out of `data/infrastructure/ports.geojson` by hand, and the builders that read the port layer are run again.
   - **The Census shares of the United States are shown beside the gateway port, as estimates of the atlas.** A customs
     district is not a port and is never linked to a port asset; a group is built only if the Bureau's vessel weight is
     between 0.5 and 2 times the tonnage of the group's main lanes (the ten groups were between 0.80 and 1.28); only the
     vessel shipping weight is summed, never the containerised weight or the air weight; crude oil is for all
     destinations because the atlas's cache of that quantity is summed by district and keeps no destination; the shares
     are rounded to whole percent each, so that the printed parts can differ from 100 by one or two units; the line of
     the country page names the five largest districts and has no "Other"; no CSV and no download is offered and no
     value in dollars is published, but the file that the pages read (`data/freight/port-split/usa-load.json`) is served
     with the site and holds the atlas's sums in thousand units (at most six districts and the rest, for all
     destinations and for each destination of a lane). The line "Districts" on the country page can be cut first, with
     the block of the lane page staying. The Bureau's terms are the owner's open question 27 and the default followed
     offers no CSV.
   - **The Panama Canal and Suez Canal blocks state facts in the atlas's words.** The Panama Canal Authority's terms
     restrict commercial copying, so no text, no lake level and no toll value is printed, and every registry text ends
     "terms to be confirmed". A "no" is a longer block, once the terms are read.
   - **The EIA's quarterly rows show the latest quarter and the same quarter of the year before.** The four passages
     whose oil rows were shown first keep their own quarters; the Cape's LNG row is the table's own row "around the
     Cape", read under its own label; the Bab el-Mandeb has no LNG row. A "no" is one more quarter for each, in
     `pipeline/freight/chokepoints.json`.
   - **Coal: three groups, a floor and a tolerance.** The pairs of the three sources are never added and no total is
     stored; the Australian group is compared with the customs record of all coal for the same pair and a market counts
     as agreeing within 2% (`PAIR_TOLERANCE`, the atlas's own); the thermal coal of an exporter is the EIA's all coal
     minus its metallurgical coal, clamped at zero; the destinations of the United States and Queensland groups keep the
     floor of 0.5 Mt of a lane; Hay Point and Dalrymple Bay are two rows of the Queensland port table, as the source
     names them, and one port on the map; the port table of the coal pages shows no Newcastle figure, only a sentence
     and a link to the port's reports (the page of the port keeps its own figure). A "no" is one constant each.
   - **The notes of the Crude oil page.** The Malaysia caveat quotes the cause that the EIA states rather than a
     hypothesis of the atlas; the Iran estimates of the EIA stay out of every flow, lane and table because no page read
     allows a table or a file (the registry entry `eia-cab` reserves that use); the note on Panama's imports rests on
     two thresholds of the atlas. A "no" is one note each.
   - **The study groups' figures are 7 of the press releases that the groups publish free, as reasonable extracts.** The
     owner's general answer of 4 December 2026 (the option that adds information, and nothing sent to anyone) is the
     basis. Each figure has its period, its release date and its mark (preliminary or forecast), and more rows of a
     release are not part of the block (question 51 (b)). The bulletins that the groups sell are not used. A "no"
     removes the block or some of its figures (`cited_totals.json`).
   - **The USGS tables that no page showed, and the alumina estimate.** The tables follow the year of the USGS file. The
     alumina consumption is an estimate of the atlas (USGS output plus imports minus exports of alumina, in tonnes of
     alumina) built as copper's is; iron ore, chromite, graphite and bauxite itself were tried and not built
     (differences of large numbers on different bases), and pig iron was left out because its trade is under 1% of its
     production. The static page of the ferro-alloys prints the producers table without its note that the world total
     leaves out the United States. The sum of the lines of the capacity table (79,740 kt) is shown, with the published
     total (79,700 kt) in the source line. A "no" is one table or one estimate fewer.
   - **The aluminium fold divides two USGS figures and makes no estimate.** Output against capacity is shown for the 12
     countries that both tables list, with a world line of 93%; a ratio can exceed 100%. A "no" removes the fold.
   - **The pace of the season rests on the atlas's own reading of the AMS privacy sentence.** The sentence "Information
     presented on the AMS web site is considered public information and may be distributed or copied" names the AMS web
     site; the atlas reads it as covering the Federal Grain Inspection Service's files on a host of the AMS domain, and
     no page read confirms that. The listing page states no terms and the host has no robots file. The atlas keeps sums
     only on its pages and in its data files (its tests keep 112 rows of the files, cut to 11 columns, with no
     destination and no port), offers no download and ends the registry text with "terms to be confirmed". A "no"
     removes the four blocks and the weekly step (question 51 (a)).
   - **The average needs three complete years and uses at most five** (`MIN_AVERAGE_YEARS` and `AVERAGE_YEARS` in
     `web/src/lib/pace.ts`); the chart has no summary paragraph, a hidden table with the week number replaces it. A "no"
     is one constant each.
   - **The small points that the reading of the eighteenth release left are not corrected in this release.** There are
     19 of them, all small: on the LNG capacity tables (a sum that is only a floor says "at least" in a note that only a
     mouse-over shows; three countries with a terminal being built have no row; the construction tables count units that
     their source marks as not yet sanctioned; on a country page the line of the units being built comes before the line
     of the units in service; the lines of Qatar and Russia do not name the damaged or suspended plants), on the Refined
     products table (its sentence and its CSV button count the series differently; Germany's jet fuel and kerosene
     figure is jet fuel alone; a note lists naphtha among the clean products and then says that the column leaves it
     out), on other pages (several rows of the same name in a Concentration block; the tall tile "World reserves"; two
     rows of the Sources tab without a data year; the registry text on how the IMF's price answers were read) and in the
     checks (tests that hold too little or that depend on the layout or the bytes of a file, a data check that accepts
     an emptied table, a browser check that opens neither gas page, no reminder of the yearly reading of the two
     reserves lists). A few of them were already written under Known limits (among them the "at least" note and
     Germany's figure); the others are recorded here. The owner's word of 9 December 2026 (see the decisions) was read
     as leaving everything but the release for later. A "no" is a later release for them.
   - **The guard judges the histories inside the rows of the country profiles over the whole folder.** One row that
     leaves a country profile takes its history with it, and in a short list that is more than a tenth of the histories
     of the file: the rule per file refused a right update on 16 December 2026 and would have refused others. Over the
     folder a tenth is a loss that no revision of a source makes, and a builder that drops the histories is still
     caught. The lists of rows keep the rule per file, and so do all the other files. A "no" is `PROFILE_DIR` and
     `compareProfileFolder` in `web/scripts/guard-data.mjs`.
   - **A monthly series that the weekly job reads is late from the 25th of the second month after its latest month, not
     the 15th.** The publishers post the month by the 15th; the atlas reads once a week, so ten days are added: seven
     for the next weekly reading (`WEEKLY_READ_DAYS`) and three for a scheduled run that starts late
     (`READ_MARGIN_DAYS`). The cost is that a series that really stopped is called late ten days later, and that from
     the 15th to the 24th the Price board can mark late a series that the Data freshness tab calls on time: the board's
     mark was left as it is, because it says something else (no newer value on the site yet). A "no" is one constant in
     `pipeline/common/staleness.py` and its mirror in `web/src/lib/status.ts`.
   - **The reader keeps its rules, which refuse the EIA's changed file, and nothing is rebuilt from that file.** The
     reader could have been made to accept a file without the two families and with a fifth fewer records, with the two
     production tables kept at their last year or removed. Neither was done without the owner, because both change what
     the pages show (see Known limits and the open questions of this release).
   - **The count behind the six currencies is kept as a record of its day.** The sentence of `METHODOLOGY.md` could have
     been written again with the counts of each month, or its test left to warn. The count is the reason for a choice
     made on 1 December 2026, so it stays as it was made, with the three largest of each table on that day kept beside
     the tests. A look at today's tables remains, with a wide margin (each country of the sentence must still be among
     the three largest of at least half as many tables as on that day), and after a data update it only warns. The cost
     is that the sentence no longer follows the tables, which it says. A "no" is to count again and to choose again.
   - **The release carries the day of its publication.** It was first expected for 10 December 2026, the day after its
     parts were joined; the work stopped on 9 December 2026 and was taken up again on 20 December 2026. The release is
     dated 20 December 2026, the day it is published. A "no" is one date: in `release.json`, at the top of this file and
     in the headings of this release here and in `CHANGELOG.md`, and in the three rows of the first table of this file
     that date the release.

25. Twentieth release, each reversible:
   - **Vessel size ranges keep their figures.** The page says which end of a band is the atlas's own, and no other
     source was sought for it. A “no” is to find a publisher for the two ends, or to take the band off the page.
   - **The mark of a floor in the LNG capacity tables is “≥”** before the figure, with the count of the units with no
     figure left in the note of the row. A “no” is another mark, or words in the cell, which take width on a phone.
   - **A country whose only unit under construction has a capacity that GEM's Mtpa column gives as 0** (Antigua and
     Barbuda) is named in the note beside the countries whose units give no figure. A “no” is to name only the latter.
   - **The titles of the two construction tables keep “(construction)”**, although GEM's status includes units with no
     final investment decision; the notes say so. A “no” is another title.
   - **Germany's jet fuel and kerosene figure stays the jet fuel series alone**, and its cell now says so and gives the
     value that is left out; naphtha is in neither the clean nor the dirty group. A “no” is to add the negative value,
     or to name naphtha among the clean products again.
   - **An opened key-figure tile takes the whole row** and shows its note whole, and the page scrolls to it. A “no” is
     to keep the two columns and fold the note inside the narrow tile.
   - **The note under steel says that USGS's table gives no reason** for a world total 3.6% above its lines. A “no” is
     to state the two totals with nothing about a reason.
   - **No row of the Data freshness tab for the two reserves lists read by hand:** the weekly issue is the reminder. A
     “no” is a row in the table.
   - **No scheduled request to the IMF:** the page says the day the four series were fetched. A “no” is the scheduled
     request of question 48 (a).
   - **The documents and this record name the owner without a pronoun.** The owner's pronouns were never stated, so the
     texts say “the owner” and a test keeps them so; the owner may ask for another wording.

26. Twenty-first release, each reversible:
   - **The served history of the daily spot prices is kept.** The days published up to 15 December 2026 are kept; at
     each run only the last 35 days of each series are read again from the interface, whose values then replace the
     served ones of those days (at the first runs these reach back before 15 December 2026), and the fuller history
     that the interface carries is not adopted. A “no” reads the whole history from the interface in a later release,
     which adds days already past and can change published values.
   - **The measures of the reader are the atlas's own.** 6 seconds between two requests, a window of 35 days, 120
     seconds for an answer and 150 for the curl process, one new try 30 seconds after a server fault or no answer: no
     page or answer read gives an EIA figure for them. A “no” changes a constant of `pipeline/common/eia_api.py` or of
     `pipeline/prices/fetch_prices.py`, its test and the sentence of the update guide.
   - **No scheduled job asks the EIA's web site.** The release watcher no longer asks its two pages there and the
     monthly job no longer asks for the international file: a request that is known to be refused is not made. A “no”
     takes the host out of `NOT_ASKED` in `pipeline/common/watch_releases.py` and gives `update_annual.py` its download
     back, and each request is refused again for as long as the site refuses the jobs.
   - **A deployment in progress is no longer cancelled, and a deployment builds the commit that its checks ran on.**
     Until this release `deploy.yml` set `cancel-in-progress: true`: a deployment that started while another was in
     progress cancelled it, whether a data update ended during the publication of a push or a push arrived during the
     publication of a data update, and the run of the cancelled one showed as cancelled. Now the next one waits, and
     the build takes the commit that the checks ran on, not a newer one. A “no” sets `cancel-in-progress: true` again
     in `deploy.yml`, with its tests and the sentences of `docs/UPDATING.md` on what waits and on cancelled runs; the
     build can go on taking the commit that the checks ran on either way.

## Known limits

- Baltic Exchange index values are proprietary and are not shown.
- **GitHub starts the scheduled runs of this repository hours late.** The two weekly jobs of Wednesday 25
  November 2026 were started by GitHub about seven and six hours after their times (02:11 and 03:46 UTC on the
  26th, for 19:17 and 21:43 UTC), and ended green; nothing says that the delay will be the same every week.
  GitHub's documentation says that scheduled runs can be delayed at busy times and that some may be dropped: a
  week in which a run is dropped is caught by the freshness check (Monday, 13:37 UTC, itself scheduled, so late
  too) and can be started by hand. In the week of 30 November 2026 the delay was longer: the five scheduled
  runs of that week started 14 hours 35 minutes to 24 hours 53 minutes after their times (the weekly check of
  Monday 30 November, set for 13:37 UTC, started at 04:12 on the Tuesday; the PortWatch job of Wednesday 2
  December, set for 19:17, started at 20:10 on the Thursday), and ended green. The yearly job (the 15th of the
  month) had not started on its schedule by 4 December 2026: it ran on GitHub when started by hand (22 November
  and 4 December 2026). The step of the freight market digest ran there on 3 December 2026.
- The BLS answered the job of 25 November 2026 without a key, and the freight series now takes 2024 to 2026
  from the BLS itself. The older years were asked for and not given (asked for 1988 to 1997, the service
  returned 2024 to 2026: the script refused them): 1988 to 2023 are still the values retrieved through FRED,
  and the note of the series says so. Whether a free key, or another form of request, brings them from the BLS
  is to be looked at.
- No freight rate in USD per tonne and no Baltic value: the atlas has routes, definitions and two long
  indicators, not rates.
- Freight market now: the page gives activity at passages and two indicators, not rates; its five passages per
  ship type are a rule of the atlas and leave out a passage that carried little a year ago; a ship that crosses
  several passages is counted at each; no figure for gas carriers (the description of PortWatch's passage data
  that the atlas read does not say what each of its five ship classes holds); the weekly count of grain vessels
  of the USDA is linked, not shown yet. The new step of the PortWatch
  job ran on GitHub on 3 December 2026 (by hand, then on its schedule), green.
- Freight market digest: a digest dated after one weekly file fails the checks by design (a weekly file that
  lost its last week, which the table kept between runs makes very unlikely).
- **Yearly PortWatch volumes.** The weekly job ran on GitHub with the builder that writes the yearly volumes
  into the weekly files on 3 December 2026 (by hand, then on its schedule), and its files passed the data
  checks; before that the weekly rewriting was proved by simulation only. Between a revision of PortWatch's
  table, which the weekly job picks up (the passage page's "Calendar years" then shows the revised figure), and
  the next yearly or full build, the notes and caps of the estimates keep the figure they were built from. If a
  revision leaves the year of the estimates with fewer than 365 days at a passage that has a cap, the yearly
  build stops and the previous passage file stays until the table is whole again. The data checks discard a
  weekly update whose yearly block is missing or whose ship types differ from the total by more than 0.5% plus
  0.01 Mt. The K9 table of `pipeline/commodities/QA.md` was put back to the tenth release's rows by a script; a
  full rebuild with the raw downloads has not confirmed it.
- The tests of the published alerts and of the freight market digest fail if the job's own alerts or digest step
  failed while the weekly files were committed: the week is then not republished, and an issue says so.
- On a phone a country name of the largest class can cross the zoom and "Reset view" buttons by a few pixels.
- A Tankers route and the only products pipeline (Colonial) share an amber and meet at Houston, where
  Tankers routes end beside the pipeline's end; elsewhere the pipeline is on land and the routes at sea, and
  the hover names each. Under the pointer an icon or a passage marker wins the hover and the click; where a sea
  lane and a freight route overlap, the route, drawn on top in every order of arrival, takes both.
- **A source and a year on every figure (C-111): what is left.** The ports that say "no source page yet" (and the
  country pages' repeat of them), a reading year per port row, the vintage of the "typical vessels" rules, the
  block-level credit lines of the country, event and infrastructure pages (their rows carry their own dates),
  the page-level credit line of nine passage pages, the distances of the country pages' rows and of the passage
  pages' detours (no line of their block names the routing edition), the registry text "Public domain (US
  Government)" of the USDA entry, which quotes no page, and the short texts of three EIA entries that paraphrase the EIA's
  statement without its address or date. The scan of the views reads source text and the browser
  check opens a sample of the pages (one lane per customs group, 54 of the routes, every vessel class and every
  passage, a commodity page of each family): a figure without its year on a page that the sample does not open
  would pass both; the scan cannot see a list of sources passed by name or a line built in a string, and a
  number shaped like a year with no unit after it still counts as one.
- The comparison of the quotations of the passage and vessel-class pages with the pages they come from runs only
  on a machine that holds the saved pages; on GitHub's machines it is skipped. It is made by hand when the pages
  are read again.
- The EIA's table of flows through the passages is read by hand; its reader has not been run against the site
  (first reading after the EIA's outlook of 8 December 2026). The window of quarters then moves: the rows of the
  third quarter and the sentences of the events must be read again, and if a row names a quarter that the cache
  no longer holds, the freight build stops, names the passage, the share and the quarter, and keeps the previous
  files; `docs/UPDATING.md` ("When something fails") says that the row is then changed or removed by hand.
- The summaries of the passage pages say only what their source pages say: the cargoes that pass and the state
  of a passage are on the page in the lanes, the flows and the events, not in the summary.
- The statements of the vessel-class pages that rest on a Wikipedia article state its facts in the atlas's own
  words and share no run of more than five words with the article or with the passage kept for them (17
  statements restated; a test holds it and compares with the saved articles where they are on the machine, and
  skips where none is saved). `NOTICE.md` and METHODOLOGY state the rule for the passage pages only. The statements
  that rest on the Baltic Exchange's pages keep its facts with attribution (decision of 24 November).
- The closing line of the Simandou route links only its news item; the article that its note names for the
  ship's arrival is linked from the event's page.
- The description of the "Physical flows" switch and the Method tab name the exception of metallurgical coal but
  not the few arcs that are Atlas estimates (rice, LPG), which the hover labels as such.
- **Company figures.** 315 of the 435 entries of the two company lists have no figure (404 on the commodity pages, where
  a company listed on several pages counts once on each, and 31 on the vessel-class pages). The figures read on sec.gov
  are those of the latest annual reports as first filed: two amended filings (Mosaic's 10-K/A of March 2026, Cosan's
  20-F/A of October 2026) were not read. 13 of the 83 requests followed the previous answer by less than 3 seconds (the
  pause was then counted from the start of a request; the program now counts it from the end). The older fleet figures
  of seven shipping companies cite documents that were not read again.
- IMF PortWatch's own total of a year's volume at a passage is not always the sum of its five ship types (the
  largest gap seen is 0.0008 Mt a year); the atlas keeps PortWatch's total.
- **The weekly PortWatch step has 25 minutes**: at its slowest pace that leaves room for a table of about
  107,000 rows, about 140 weekly runs from now (80,724 rows on 26 November 2026); a test warning says when the
  table passes it.
- `NOTICE.md` and the registry call the publications of the USDA "public domain" as they do the EIA's, and quote a
  page for the EIA and for the USGS only. The registry's two USGS entries and the notice quote the USGS's page
  (https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits, read on 25 November 2026):
  "USGS-authored or produced data and information are considered to be in the U.S. Public Domain."; the page asks
  that "proper credit be given" and says that some material on its sites is not in the public domain. The text was
  typed from this file's record: the page itself was not read again on 2 December, its site having refused the
  atlas's tool on its robots file twice, and no copy of it is saved, so no test compares the registry with it; the
  owner is asked to confirm it in a browser (question 47, point k). The nine EIA entries that said only "Public
  domain (US Government)" now quote the EIA's statement. The site of the USDA Foreign Agricultural Service refused
  automated reading: its terms are still to be read, in a browser.
- Events: 37 of the 80 events still cite a Wikipedia article as one of their pages; one (the cobalt export
  suspension of the Democratic Republic of the Congo) rests on a trade-press page that asks for a free account
  after three articles.
- Infrastructure: 477 of 740 assets have no status (248 of the 273 ports, among them all 83 added for the lanes); 30
  of the 273 ports have a figure and 20 have limits; two storage hubs only; refineries, pipelines, fields, alumina refineries, steel plants and
  nitrogen plants remain a sample; 95 mines and smelters are placed on the nearest town.
- Benchmark routes: TD32 and TC24 are not in the atlas (their definition could not be read, or names no port);
  there is no page per index (the route page lists the index, its members and weights); a line starts up to
  about 90 km from its port; the shortest sea path between the Black Sea and the Ionian Sea still crosses the
  Corinth isthmus in the lanes and the Route finder (corrected on the benchmark line only).
- Vessel classes: six classes have no standard vessel (Newcastlemax, Panamax, Supramax, chemical tanker, mid-size
  gas carrier, container ship); the Bosporus and the Great Belt have no sourced limit; the fleet, age and
  orderbook of a commercial class are not published for free.
- Companies: shipping has 31 entries, 12 with a fleet figure, no container line and no Greek owner; there is no
  page per company.
- Metals production by year: the USGS file on disk holds two years only; earlier editions are not downloaded.
- Metals consumption is an Atlas estimate (production plus imports minus exports of the same product) for three
  metals only; a large importer with no production line is named in the note, not ranked.
- Monthly real prices are not built (no deflator among the downloaded files); crack spreads and the soybean crush
  margin are not built (they need a conversion factor or a yield).
- Trade flows are customs data for 2024 (CEPII BACI), published a year or more after the fact. For the lanes and the commodity
  pages that a monthly reading covers, a second reading as the reporting country declares it, month by month to its latest
  month, is shown beside the yearly figure and never added to it: the importing member states of the European Union and the
  Union (Eurostat Comext, 41 groups on 3 December 2026), the United States as exporter and as importer (the US Census Bureau,
  35 groups) and India as importer of five energy groups (UN Comtrade, read by hand). Nothing is read for China, Japan, Korea,
  Canada, Australia, Argentina, Brazil, Turkey or the exporters' own statistics other than the United States', and the 2026
  disruptions otherwise appear in events, banners, monthly energy series and PortWatch traffic.
- Typical ports are assumptions: 22.5% of the pair-end tonnage still uses a port with no page
  read, the largest being Japanese and South Korean coal and ore ports, products at Houston and
  Singapore, and Chinese concentrates; 0.5% uses a port whose page names a plant and not the cargo.
- 61.2 Mt of 2024 seaborne tonnage is not routed: 40.6 Mt between a landlocked country without a sourced
  transit port and its overseas partners, 15.2 Mt with no sea route or one under 50 nm (mostly Malaysian
  refined products to Singapore), 5.5 Mt for which no page supports a port on the right coast.
- World Port Index: 63 of the 273 ports have no block (42 doubtful matches, 21 without an entry); 10 of the
  doubtful have another entry of the country nearer than the matched one (Coveñas, Amsterdam, Lagos, Portland,
  Mumbai, Ain Sokhna, Arzew, Huangpu, Ho Chi Minh City and Cartagena) and Rotterdam is refused for distance. Four
  of the depths are bands of the
  key of the 2017 edition; the edition of the file is not stated. Some rows are shown as the publication gives them
  although their own figures disagree with one another (a maximum draught above the deepest depth printed plus
  the tide, at Aarhus, Coatzacoalcos, Gdansk, Hay Point, Santos, Seria and Ust-Luga; a beam of 68 m for a length of
  210 m at Ulsan; an anchorage of 54 m at Tema). A sure match is the same place, not always the same extent as
  the atlas's asset.
- One port entry of the atlas disagrees with the World Port Index and with IMF PortWatch about where it is, and is left as it
  is in this release: Ras Lanuf is drawn at the position of PortWatch's port "Ras Lanuf (Al Burayqah)", about 100 km east of
  the World Port Index's Ras Lanuf: its traffic block says so, and the asset, which no route or event uses and
  which the trade engine's code LYRLA names (the port index gives it to the lane port Ras Lanuf, and 6 lanes of
  crude oil from Libya load there), is to be moved to Ras Lanuf's own position and unpaired. Pengerang, which
  carried the code of Penang in the freight engine, carries
  MYPGG, the code of PortWatch's table, since the fifteenth release.
- Voyage calculator: the laden distance has no year (the SeaRoute network gives none); no weather allowance and
  no commission; a number typed with a thousands comma shows the warning until its last three digits are typed; five eligible routes have no standard vessel, so the speed is the class's (an Atlas assumption)
  and the fuel is typed; a route with a status note on the Strait of Hormuz computes on its normal routing.
- Coverage table: no block is marked "not available for free" yet; aluminium, zinc, lead, tin, cobalt and rare
  earths show their routes as missing, because a named route is expected wherever lanes exist.
- "Report an error": the owner tried it and it works; the longest address GitHub's form accepts is not known
  (the atlas cuts the address at 2,000 characters).
- Weekly traffic per port: 110 ports have no PortWatch port (101 that the rule cannot pair, of which 83 were added
  for the lanes and have none on purpose, and 9 without one within 15 km). PortWatch's port is not always the asset
  (the source line of every series says so, and four pairings carry a
  sentence of their own). Some series read
  very low (in the 52 weeks to 6 December 2026: 2 calls at Odesa, 3 at Chornomorsk, 5 at Pivdennyi, 24 at Jask, 42
  at Kharg Island; the counts move with each weekly reading):
  PortWatch says that ships can switch their transponder off, and the atlas cannot tell that cause from a narrow
  port boundary or from little traffic. Revisions that PortWatch makes to weeks older than the
  year the job reads again are not seen (a port can be read again in full by hand). The weekly step ran on GitHub
  on 3 December 2026 (by hand, then on its schedule), green, and the freshness table shows the source.
- The weekly PortWatch job still reads its whole chokepoint table again every four weeks (about 41 requests, 8 to
  14 seconds apart): reading it again in slices, a part each week, fits the owner's rule of small pieces better
  and is planned with the port traffic series.
- Named routes cover 65.0% of seaborne tonnes; ten of the 71 customs groups reach the 70% aimed at (LPG, whose
  corrected total is larger, is at 69.0%: the Mediterranean corridor that would take it past 70% has no place
  under the cap of generated routes).
- **The atlas's assumptions overstate two passages.** Its "at least" tonnage of dry bulk is above IMF PortWatch's
  whole dry bulk volume at Gibraltar (394 Mt against 384 Mt) and at the Bosphorus (207 Mt against 203 Mt), and the pages say so.
  The first suspects: ferrous scrap to Turkey, typed as dry bulk and sent through Gibraltar from the United
  States and north-west Europe; Moroccan sulphur and phosphate fertilisers; Black Sea barley and sunflower
  meal; Turkish chromium ore sent through Samsun.
- Russian fertilisers of every kind leave from Ust-Luga whatever the destination; French oil, coal and ore
  still use the general ports of the country; Trinidad's ammonia has no port page; a river leg exists for two
  ports only, Bremen's being a straight line because no page read gives the river distance.
- New pages without everything the others have: molybdenum, graphite and the "other ferro-alloys" have no sea
  lanes; wheat flour and distillers' dregs are trade tables only; NPK, pig iron and DRI, coke and the alloys
  other than ferro-chromium and ferrosilicon have no free price; the USGS prices are annual and for the United
  States.
- The sentence that defines "at least" is repeated under each of the 967 passage estimates.
- Metallurgical coal by pair covers Queensland and the United States only: no source by destination was found
  for Mongolia, Russia, Canada and Mozambique, nor for New South Wales. The Metallurgical coal page still shows
  the customs lanes of all coal, so that one pair can show two figures, each labelled with its source, and the
  shares of the coal routes are still those of all coal.
- The flow of tin ores from Myanmar to China starts in 2017, which breaks the series against 2016. LPG from
  the United States to Canada is probably overstated from 2015 and is left as reported. The Mediterranean LPG
  corridor that the corrected LPG total calls for has no place under the cap of generated routes.
- A few sentences of the site still tell the visitor what to do (see the open questions).
- No measured split of a country's trade between its coasts or ports, and none of a trade between
  vessel classes: these are options and typical classes, not shares.
- Refining capacity is not in the atlas yet (the publishers whose tables are free to read do not allow them to
  be copied; another source is needed).
- **Proved reserves are one column of one Wikipedia list for each fuel.** The oil table (42 countries, 2024 inferred
  from the edition, Gbbl) is the column of OPEC's bulletin, which leaves out oil sands: Canada is not in the table, is
  not coloured under "Reserves" and has no crude oil reserves line on its country page (the cache keeps the column's 4.3
  Gbbl for it); the world figure and the shares are of the column's own total, smaller than other publishers' world; the
  row "Not given by country" holds the rest of it, Canada's figure among it. The gas table (101 countries, bcm) is the
  column headed "U.S. EIA (2021)": its year is 2021, the heading's, although the article's reference for the column was
  retrieved on 17 January 2019; its world figure is the sum of the rows, and a country that the list does not give adds
  nothing. Years of production are not computed. The two tables have no CSV file and the static pages print no tile for
  them, because the publishers' terms for the figures are to be confirmed. A refresh is by hand, once a year.
- **LNG capacity is Global Energy Monitor's, of one release.** The four tables and the capacity lines of the country
  pages read the October 2026 release (file of 25 November 2026), downloaded by hand: they say "Oct 2026" until a newer
  workbook is downloaded, and no watcher tells anyone that a release is out, since the publisher's site refuses scripts.
  A figure is a nameplate capacity, not output or exports. A unit counts as operating as the workbook says, though it
  may be damaged or idle: the notes and the country pages name the plants that the atlas's map of LNG terminals marks as
  damaged or suspended (damaged: Ras Laffan LNG (Qatargas / RasGas); suspended: Vysotsk LNG, Portovaya LNG) and say that
  the atlas does not match the workbook's units to those terminals. A country's sum is a floor where units have no
  capacity figure in the workbook (1 unit of the liquefaction table in operation, 11 units of the regasification table
  in operation, 5 units of the regasification table under construction); its row is marked “≥”, while the “Rest of
  world” row of a collapsed table and the world total include such floors and are not marked. GEM's construction status
  includes units with no final investment decision information and units marked Pre-FID; both stay counted, and the
  notes count them. 0.1 Mtpa in Gibraltar, not in the atlas's list of countries, is left out of the regasification table
  and named in its note. The tables have no start year, no utilisation and no point on the map.
- **The products table is one year, 25 countries and the world, and its share is the atlas's own grouping.** It gives
  the EIA's consumption of 2025 as the series give it. A product with no series for a country is "no figure", and so is
  a figure of zero or less: the EIA's kerosene series for Germany is slightly negative in 2025, so the jet fuel and
  kerosene figure of Germany is the jet fuel series alone. A country that reports one of the two series only shows that
  one. The EIA does not say what "other products" holds and has no series for naphtha, which is in no column. The share
  of clean products against fuel oil is not the clean share of all demand (the world's is 91.2% against fuel oil and
  62.0% of all liquids), and it rests on no source. The table is demand, not trade: the lanes of the page carry one
  customs code, HS 2710, and do not split gasoline from diesel. The CSV file holds the product figures and the totals,
  not the share. The table follows the EIA's file, which the monthly job no longer downloads (the EIA's site has
  refused the update jobs since 22 December 2026): a monthly run that builds the commodity pages builds this table
  again from the last file read, so that its year and its figures stay.
- Cocoa and coffee have no product tables yet (beans, butter, powder, roasted), although the customs groups
  exist.
- CEPII BACI is refreshed by hand once a year: the publisher can refuse automated downloads; a monthly check
  opens an issue when a newer version exists.
- The country files weigh 9 MB in the repository (one per country, loaded one at a time by the site).
- Left from the review of the fourth release, all minor: the search for "iran war" finds two of the seven events
  of the 2026 war; a typo that fits two names equally lists them in alphabetical order; the long method sentence
  of the gold, silver and platinum tables is printed under the key figure and again under each table; the title
  of a selected event is cut beside an open panel at about 1,100 px (the full title is in the tooltip).
- **Names on the map.** They lie under the flows and the icons, so in the dense areas (Europe, the Gulf, East
  Asia) many are partly hidden. Names of the smaller classes can be cut by an edge of the screen (SEA OF OKHOTSK
  at the right edge of a first view of 1,920 by 1,080 px). An asset name that loses a collision is not drawn at
  that zoom (Ras Laffan LNG appears from zoom 5.8). Straits and channels are not named. If the glyph file fails
  to load, the names are drawn in a fallback font and the console holds one warning of the map library per
  character. What the names cost per frame could not be measured on a loaded machine.
- **The country index behind the names** (older than the names, seen through them): 15 of the 239 name points
  are not on the country's own land (New Zealand's name sits in the Tasman Sea); "Siachen Glacier", a shape of
  its own in Natural Earth, is drawn as a country name.
- **The first view.** A phone held sideways stays cut. A phone that was dragged, turned on its side and turned
  back stays at zoom 0.5 until "Reset view" is pressed. On a narrow screen the world can be zoomed out until it
  is shorter than the screen, and then panned until its centre is on a pole. Pinch and double tap were not
  tested on a device.
- **The scale bar** is true on the horizontal line through the middle of the map only (at zoom 4 a length
  differs by about 24% at the top and bottom of a 900 px map centred on 45 degrees, by about 6% at zoom 6); on a
  phone it reads the middle of the map, which is behind the sheet.
- **The Pacific.** A lane across the Pacific is still two stubs at the two edges of the first view; both now
  carry particles, nothing joins them. Particles never travel the last stretch of a lane that is shorter than
  their spacing, so a short stub can show none.
- **Boundaries.** The disputed areas are not drawn: Crimea reads and opens Russia, the Moroccan side of Western
  Sahara reads Morocco. A territory that the customs data have no code for has no customs trade flow under its
  own name.
- **Tablets.** An on-screen keyboard that shrinks the visible height under 501 px turns the layout into the
  phone's while it is shown (focus, text, the open page and the zoom are kept). At 768 px wide, with a page
  open, a hover card (280 px) is wider than the free strip and runs about 25 px under the page. The vertical
  position of the first view varies by up to about 19 px between loads, because the legend is still settling
  when the camera reads it. The price drawer covers the lower part of an open page, as on a phone. Under a touch screen some buttons are under 34 px tall on every
  layout (action buttons 29.4 px, section fold buttons 28 px).
- **Colours.** For a deuteranope Dry bulk and Container are one colour, and so are the Weather and Policy
  kinds of event: the dash and the word carry the difference. Since the seventeenth release the style is light:
  the land is 1.24:1 on the ocean and the outline of the countries 4.56:1 on the ocean and 5.66:1 on the land;
  every data colour reaches 3.0:1 on both (the lowest, the Freight family colour: 3.1:1 on the ocean, 3.8:1 on the land).
  The simulation is a model of the complete deficiencies, not a measure of anyone's sight. The dash patterns of
  the routes do not read on the trunk of the corridor from Hormuz to Bab el-Mandeb at zoom 3.6. The Container
  class is drawn on four routes and is not named in the legend. The tick of the History bar and the marker of
  the price drawer give the date and the title of an event, not its kind.
- The head of a route page is 7 px taller than before: the pattern of the vessel class takes a line of its own
  beside a long class name.
- The Sources tab of the About window shows the name, publisher, licence and update rhythm of a source, never
  what the atlas uses it for (that is in `DATA_SOURCES.md`).
- **What assistive technology gets: nothing was heard.** No screen reader, no Firefox and no Safari was used, so every
  statement in METHODOLOGY section 17 is about what Chromium exposes. A person who uses a screen reader is the best
  next check: whether the canvas description is read when the canvas takes the focus, whether the role "application"
  should stay, how the paragraph and the hidden table read in browse mode, whether "week of" and the status sentences
  are understood. The rows of the port table use `display: contents`, a weak point in Safari that was not measured,
  and the empty alternative text on the arrow of a fold is proved in Chromium only.
- **A key holds good for twenty seconds, and then the focus is not taken.** A page, Prices or History opened with Enter
  or Space takes the focus when it arrives if that is within twenty seconds of the key and the focus has not moved, no
  pointer has been pressed and the address has not changed; past that, or after any of those, the focus stays where it
  was. A click made by a screen reader within twenty seconds of an unrelated Enter, with the focus unmoved, would count
  as a keyboard opening for the focus (the heading is still announced); this was not reproduced. The status line is
  silent for a page opened with the keyboard, which is left to its heading, so a reader can hear nothing for such a
  page whose heading did not take the focus. The sentence "Opened: <title>." of a page opened without the keyboard is
  dropped when the title has not arrived after ten seconds. After Escape closes a page that was opened with Enter from
  the Search field, the focus returns to the Search field and its list opens again; a second Escape closes it; Escape
  from the Search field returns the focus to where it was before the field, which can be the Prices button.
- **The status line counts what the map drew within 2 seconds.** On the slowest layer (the lanes of all commodities)
  the count arrives in 1.4 to 1.7 s on a quiet machine, so on a loaded machine or a slow connection the sentence goes
  without it. It says nothing of a hover, a loading state, a year, the Search, the Route finder, the History caption,
  the price readout, the copy feedback or the map notice, and nothing when a measure has no table.
- **Charts without a text equivalent.** The price chart has a name and a statistics block and no paragraph or table; the
  weekly charts have a paragraph and no table; the shape of the small line charts has no text. The table of an annual
  chart is refused above 160 rows without a word (no history has more than 20 years today; a test fails if one ever
  passes the guard).
- **The first view at 1440 px differs from the twelfth release's by 137 pixels** at the corners of the Controls rows (at
  most 12 of 255 levels). It comes from the hidden paragraph that describes the map and is not visible; setting that
  paragraph to display: none removes it, and was not done.
- **The hover card of a chokepoint prints the source's raw identifier ("portwatch")** until the registry of sources has
  loaded. The new descriptions never do.
- **The axis labels of the charts** are drawn once, with the fallback monospace face on some page loads and with IBM
  Plex Mono on others, depending on whether the face has loaded when the chart draws (seen on lane pages, in the twelfth
  release too).
- **A few small defects of the interface, seen and not changed.** An address with a price series and a date lookup
  restores the same series and date but a range that starts one month earlier than the range shown when the link was
  made (-10.4% since October 2021 against -9.5% since November 2021 for a five-year range ending April 2023). A
  double-click on the price chart near an event marker opens that event's page; away from the markers, or with the
  Events switch off, it shows the whole series. A double-click over a country opens its page as well as zooming.
- **The map can be rotated and tilted.** Shift with the arrow keys rotates it by 15 degrees and tilts it by 10, two
  fingers dragged vertically tilt it (50 degrees seen, 60 at most), and "Reset view" returns the bearing to 0 on every layout (a tablet's, too) and
  leaves the tilt; two quick presses on the focused map moved it less than expected, which is the map library's
  keyboard handling and was not investigated. The Guide states all of it as it is.
- **Escape.** One press closes one layer, in the order the Guide gives. A page opened by the address or by a click on
  the map has no control to give the focus back to, so after Escape closes it the focus is on the page body. The first
  step of the application's Escape (an open menu button) is reached by nothing. The price board's state is read from a
  class the drawer sets (it exports no signal). The keys that the Guide states for the map (the arrows, "+" and "-",
  Shift with the arrows) and for the controls that the browser handles (the Year slider) are the map library's and the
  browser's own and are not checked against them: the test of the keys reads the application's own handlers, in the
  forms its patterns know (keydown, keyup and keypress listeners, `onKey` props, `key` comparisons, `switch` and
  `includes` on the key), and a handler written another way would pass it. The order of Escape, with the Units window,
  the series picker and a page and an explorer that are both in the address, was tried again on the assembled
  application in 39 cases after the last correction.
- **The Guide describes the interface as it stands.** A test shows that every control, dropdown, legend word, unit and
  key handler of the code has an entry, not that a sentence is still true; a later change to a control must update its
  entry, and `web/scripts/guide-run.cjs`, run by hand against a dev server before a release (a full run took 52
  minutes on a loaded machine; no single run had every line green, the two lines that failed being faults of the
  script's probes), is the check that its sentences hold. Its sentences were tried in Chromium only. It says nothing of which figure a unit chip belongs to (the chip
  differs from the page's production unit for 6 of the 51 commodities and 7 have no production figure). No state of the
  current data draws the "Sea and overland" title that combines lanes and arcs, nor the legend's "Width = volume": both
  are held by the unit test alone.
- **The About window's counts** are read from the files the map loads: a list that fails to load leaves its noun out of
  the line, and the infrastructure noun appears a moment after the others while its files arrive. The line counts the
  five discontinued routes among the freight routes, as the Search does, and gives no year; the years of the flows and
  the dates of the prices are in the Data freshness tab.
- **Descriptions.** The description of the page, of its structured data and of the manifest says freight; the share cards'
  descriptions (`og:description`, `twitter:description`) say something else and were not changed, and so does the
  description of `web/package.json`. On the home view with no page open the report link and the citation name the page
  "Commodity Flows Atlas". A tab whose own page was loaded by a reload gets no automatic reload after a later deploy: the part
  of the atlas it asked for does not load until the visitor reloads, and the atlas says so in a statement (see below).
- **What is still asked for at the start.** `pairs/coal`, `caveats`, `alerts` and the whole of `routes.json` and
  `chokepoints.json` (twelve readers need the full objects). A page opened from a link asks for nothing early, so a
  start on a chokepoint, an event or a vessel class loads the lane files and the assets only after the map's load event.
  The routes catalogue arrived about 2 s later at the default start in the measure of the first change, because it queues
  behind the prefetched files. A map chunk that fails to load stops the whole page, because the script imports it
  statically.
- **The measures of the load are local.** They were taken from a server that speaks HTTP/1.1, on a machine at load 2 to
  29 shared with other work, with a throttled connection; differences under 0.3 s are noise and the pairs, not the
  absolute times, are the result. The public site speaks HTTP/2 with ten minutes of cache; GitHub Pages was read
  compressing `.geojson` on 1 December 2026 (the eleventh release) and the headers of the new files (the overview file,
  a page, `pages.css`) are to be read after publication. Because of the cache a visitor can hold an old overview file
  next to new full lane files for up to ten minutes.
- **Whether a search engine reads the links of the `noscript` block, indexes the pages, or when, is not known.** The
  sitemap is found only if somebody submits it in a webmaster tool, which needs an account that only the owner can
  create; a project site cannot publish a `robots.txt` that crawlers read.
- **What the static pages do not hold.** No figure of the USDA, of IMF PortWatch, of the Baltic Exchange or of a source
  whose terms are in no registry entry; no distance and no laden days; no page for 17 of the 30 passages, for the
  vessel classes vlgc and mgc, for 37 of the 80 events (33 sources that no registry entry names, 3 texts that name a source
  the rule leaves out, 1 title over 80 characters) or for 16 of the 239 countries; none for the lanes, the 740 assets, the
  prices or the status board; no image for a link preview; no month of reading for the Wikipedia quotations of the handy-tanker and lr2 pages; the
  kicker of a passage page still reads "Chokepoint · cape" (an earlier point, left). A reader who wants more is sent to the application by the
  link "Open on the map".
- **Country pages are thinner than the application.** A line whose figure is held back is printed by its name only (597
  lines of the USDA and 5 of the World Nuclear Association on the pages); the customs gaps that the application prints
  after the Exports list, "World top-10 in N commodities" and "Largest raw-material export" are not on the pages; a
  country whose first five lines of every list were all held back would not be written (none today); the line of
  Armenia's thermal coal reads "incl. lignite. of which lignite 64 t (64%)" because the profile gives the note in
  lower case; the pointers "(see the LNG page)" of 43 country lines and "(see the lithium page)" of one route are printed as the application prints them, since those pages exist. The list of countries is one long column (about 7,700 px at 820 px wide).
- **A build printed 341 warning lines** when they were last counted, nearly all deliberate (the licence rule, an event host), which can hide a real
  loss among them. The loss detector of the validator counts the 16 countries without a printable profile as losses of
  their kind: 6.7% against its limit of 10%, which a data update that adds eight such profiles would fail in a pull request and
  report as a warning in a scheduled run. The pages stand at 3,808 of 4,300 kB after the citations and the largest file, the list of
  routes (301 links), at 32 of 40 kB.
- **A part of the atlas that cannot be loaded is said, not retried.** After a new version is published, a tab that is
  still open asks for script files that no longer exist; the atlas reloads such a tab once and, where it cannot, prints
  "This part of the atlas could not be loaded: its file did not arrive, or the site's files have changed since this
  page was opened." in the page's panel, or on the map where the About window did not open. A second page of the same kind stays failed until the
  visitor reloads, because the browser keeps a failed import for the document (a page of another kind, or the About
  window, loads and clears the statement); the first click on the About button after the automatic reload is lost,
  because the window is not reopened. A map chunk that fails to load still stops the whole page. Tried in Chromium on a
  build with the file made missing.
- **A tablet's "Reset view" does not land on the first view's exact centre.** It returns a rotation to north, as on the
  other layouts, but the first load fits the world with 88.8 px of bottom padding (the legend's dock is not yet at its
  final height) and a later "Reset view" with 107.2 px: at 820 by 1180 px the first view's latitude is 7.96 and the
  reset one's 3.66, with the same zoom.
- **43 of the 50 lanes of the default view cannot be hovered or opened from the map.** A freight route lies on them and
  takes the hover and the click, as in the twelfth release in the usual order of arrival; the 7 that have a point of
  their own are coal from Indonesia to India and from Australia to India, bauxite from Guinea to China, LNG from Qatar to
  China, refined products from Singapore to Malaysia and LPG from the United States to Korea and from the United Arab
  Emirates to China. The others are reached from the tables of the countries and the commodities and from the Search
  (read in the code, not clicked). Question 39 (f) restated asks whether a lane should win where a route lies on it.
- **Citations: what rests on a hand-typed or inferred fact.** `pipeline/cache/source_editions.json` is typed by hand
  from two readings (CEPII's page saved on 22 November, the FAO's headers read on 2 December) and is not rewritten by a
  job; from the first download after 2 December the fetcher records the FAO's Last-Modified header itself. CEPII's date
  is entered by hand at each new version of BACI, because CEPII refuses cloud runners: until then a new version has no
  citation and the registry says so. The FAO's "year of last update" is taken from the Last-Modified header of the bulk
  file, which the FAO's terms do not define, and the fertiliser file's day of access is inferred from the crops file's
  status entry. `eia-intl` has no citation: the repository records only the day the atlas read the file, which the EIA's
  text does not accept as a publication date, and the other EIA entries print the data year, not the date of
  publication. The date a page prints moves when the registry's writer runs (with the commodity files), not with a
  rewrite of the status file.
- **A few tests read the shape of the code.** The test of the top bar's z-index reads the rules of `.pd` and `.tl` by a
  pattern, so a new drawer-like element with another class name and a z-index of 14 or more would not be caught; the page
  tests that name Hormuz or the Capesize class as a fixture fail if that
  entry leaves its file, even in the soft mode (both catalogues are written by hand).
- **The description of the map can lag its lines.** The paragraph that a screen reader reads when the map takes the
  focus is recomputed with every change; for a moment after a choice it can give the count of seaborne lanes before the
  overland and pipeline flows are counted. The status line no longer does: it names the choice alone until it knows
  every count.
- **A click on an empty part of the page after Enter in the Search does not cancel the Search's wish for the focus.**
  The heading of the page then takes the focus when it arrives; a Tab cancels it.
- **The ECB's rates may not arrive from GitHub's machines, and they lag the prices.** The ECB's front is a protection
  service, as CEPII's is, and may refuse GitHub's runners; nothing works around it. At the first weekly run after
  publication, on 3 December 2026, it answered (the rates then ran to November 2026); whether it answers each month is
  not known. If it refuses, three failed runs (about seven days) open the issue "Data update failing: ecb-fx" and the
  update becomes `fx.py --from-zip <file>` by hand (`docs/UPDATING.md`, "Exchange rates"). The cache was seeded from
  the file of 30 November 2026 and ends at October 2026; a currency applies to the months that have a rate, so a
  converted series ends up to a month before its published series, and the words "no exchange rate after ..., the
  latest month of the ECB's average" appear where a date is later. A step cut before the ECB block still counts a
  failure for `ecb-fx` (only a line of the workflow could avoid it), a runner killed between the two writes of the
  rates leaves the cache ahead of the data file until the next run (the commit of that run then fails a test and the
  site is not republished), and a server that sends a byte every few seconds is stopped only by the step's 25 minutes,
  which costs `ecb-fx` alone because the rates are read last.
- **The IMF's four monthly series are read by hand.** They end in October 2026 and the page marks them "late" from 15
  December 2026 (the 15th of the second month after the last), until a newer answer of the IMF's data service is fetched
  by hand (`docs/UPDATING.md`); the page says the day they were fetched, 1 December 2026. Nothing is recorded for them
  in the status file, no issue opens and the freshness table has no row, although the Data freshness tab still opens on
  a sentence that says each source is read by one of the scheduled jobs. The Price board gives the day they were fetched
  only in the mouse-over of a late price, which a touch screen does not show. No download is offered: the IMF's page
  says that for material not attributed to the IMF permission must be obtained from the third-party holder, and its
  documentation names the London Metal Exchange and Nuexco among its sources, whose rights over the values are open. The
  chart's source line names the dataset ("IMF Primary Commodity Price System (PCPS)") and not "International Monetary
  Fund"; the full credit line is in the About window. The status line under an open IMF series gives the dates of the
  Pink Sheet and the EIA only. The uranium series is the Nuexco restricted price and runs 18 to 21% below another
  published industry spot price in 2022 to 2025 (18.1, 21.3, 18.1 and 19.8%; the methodology records the comparison);
  the unit of cobalt is the atlas's reading (dollars per tonne where the IMF's code says per pound); molybdenum's last
  two months carry the same value; the four series have no `dp` and are printed by magnitude.
- **Steel has five annual values and no monthly series.** The BLS monthly index of steel mill products was asked for
  once, on 2 December 2026 at 09:37 UTC, and refused (the BLS answered that the daily threshold of requests had been
  reached; the request carried no key), so it is not built; the keyless service gives the last three years only, and
  whether a free key gives more has not been tested. The USGS's index runs from 2021 to 2025, the last value
  estimated. The sources the atlas reads give no price of steel in dollars, and there is no About item for steel.
- **The coal export series is a unit value by the atlas's reading.** The EIA's sentence says only that the average
  price "is based on the free alongside ship (f.a.s) value"; the series is annual, 2000 to 2025, its last year
  estimated, read by hand from the EIA's bulk file and not watched for lateness; the EIA's quarterly series (to a
  later quarter) is not shown because the atlas has no quarterly frequency, and the premium hard coking coal series of
  the Resources and Energy Quarterly (monthly, ending in November 2023) is third-party content and is not shown.
- **The four EIA daily series added at the fourteenth release** carry the credit and the reservation of the first eight,
  and no CSV; while one of the twelve series has no recorded latest day, the source's `data_to` stays unset.
- **What has a unit or a currency.** 54 series have a unit alternative and 54 monthly series in dollars a currency. A
  currency is not offered for a daily or an annual series, a series in US cents, an index or a deviation; a unit
  alternative is offered for the 54 series that the table of units lists, daily and annual ones among them, and for no
  index and no series without a sound factor (see the choices); refined products and LNG have no price per tonne;
  cents per bushel is not offered; no download of converted values exists. A converted annual series from a
  whole-number source can show more integer digits than its source resolves (cobalt at 21 USD/lb reads 46,300 USD/t).
  The Method tab of the About window does not describe the conversions (the methodology does). The two
  barrels-per-tonne ratios are United States data applied to other crudes and to propane, and are printed with two
  digits.
- **The explorer's tools are checked in Chromium only.** No screen reader, no Firefox and no Safari was used, and the
  axis label with the unit and the dashed line of the average are drawn on the canvas, which assistive technology does
  not read (the chart's name, the chips and the tiles say the unit). Widths from 1025 to 1100 px were not checked for
  the toolbar.
- **The Seasonal pattern assumes a stable seasonal effect.** It needs three usable values for every calendar month, so
  a window of under three years, a series that runs through zero and a window within six months of a month at or below
  zero have no pattern; it is a description of the window and not a forecast; its centred average uses six months on
  each side, and the fold's open height is 123 to 166 px, not the 110 that was planned. The 12-month average has no
  value where a month is missing and none for a daily series with fewer than 200 quotes in 365 days, and its hover row
  appears only where the series itself has a quote at that date. The volatility of a monthly series and that of a
  daily series of the same benchmark are not the same measure. The audit's 50-day and 200-day averages and 30-day
  volatility are not built.
- **The price explorer is taller in places.** The toolbar of the daily EIA series has a third row at 1440 px (the plot
  loses 18 of 90 px), the fifth switch has a row of its own at 820 px (+29 px), the sheet is taller by 30 to 52 px
  while the ECB line shows, the Volatility tile adds 71 to 73 px to the statistics and the open fold 123 to 166 px; a
  press of "Units" in the instant after the explorer opens, before the two tables have arrived, can still see the
  button grey under the finger. A series file that fails to load empties the whole chart, as in the twelfth release,
  so the failing series cannot be removed from the drawer.
- **Where a price is quoted.** 11 series have a place; the others have none because their definition names no asset
  the atlas holds (Henry Hub, Bangkok and Hanoi, the Title Transfer Facility, the Gulf Coast, Brent, Dubai and the
  rest), and the two Los Angeles series have none because the EIA's Los Angeles is any port city of southern
  California. At 390 px a click on a place opens the asset page under the explorer, which stays open.
- **Four key-figure labels run to four lines at 390 px** (molybdenum, steel, graphite flake and sulphur; the tile is
  173 px wide). The six USGS unit values keep their names, so a tooltip reads ", annual average" beside "annual unit
  value", and the key figure of the existing indices and deviation series does not say "not a price in dollars" (they
  read "monthly value").
- **The CSV of a series with missing months** has no row for such a month and no column of notes, for any series (Thai
  25% rice has eight such months).
- **Smaller behaviours of the explorer that were left as they are.** A date looked up before the first month of a
  currency (the yuan starts in April 2005, the real in January 2008, the rupee in January 2009) moves the window to
  the start of the converted series, at every width (copper in yuan with 2002 looked up shows April 2005 to September
  2006). The Seasonal pattern fold describes the series of the chip pressed only, and stays open or closed when
  another chip is pressed. A table of units or of rates that could not be loaded is not asked for again until the page
  is reloaded: the Units button stays greyed when the chart holds no series with a currency alternative, and otherwise
  the window opens and says what could not be loaded. A daily series with many stretches of more than seven days
  without a quote says so under the chart, with the count of the whole series whatever the window shown: 26 such
  stretches for Los Angeles CARB diesel in the thirty years of its file (from April 1996); the two latest are those of
  20 to 28 November 2006 and of 13 to 23 September 2024, so that the twenty years that the chart opens on hold one of
  them, and the end of a second for as long as that window starts before 28 November 2006; the data are the EIA's. On
  a touch screen the readout of the chart and the label of a band or of a change of basis show while a finger is held
  on the chart, and are gone within a tenth of a second after a tap. The label of a change of basis is one line, cut
  with an ellipsis at the width of the chart: the one of aluminium in January 2005 needs 900 px and has 806 at 1440 px
  and 350 at 390 px. The word "coking" finds the commodity page of metallurgical coal in the Search and no series in
  the "Add series" list, since no series name says it. On the axis a value above a thousand has no separator where a
  tile has one (gold's axis reads 4000 where a tile would read 4,000; the axis keeps an older number format). Titles
  outside the explorer still begin with the verb "Open": those of the rows that open a page elsewhere in the atlas (a
  country, a lane, a passage, a page of the Quality tab), the title of a price row of the freight market page ("Open
  <series> in the price explorer") and the title of the link to the page read for an asset ("Open the page read"); the
  rule against a sentence that tells the visitor what to do was applied to the price explorer in this release.
- **The BLS reminder test warns, and does not fail, in a scheduled update.** When the BLS returns every older year of
  the freight index, five texts that say the older years came through FRED (the notice, the methodology, the table of
  sources, the About window and the registry entry of the BLS) must be rewritten; the test fails in every other run
  until then. Nothing of this changes what the site shows.
- **Comparisons with pages saved outside the repository run only where the copies are.** Several test files compare
  texts with pages or answers saved on the machine where the work was done (those of the chokepoint sources, the IMF's
  answers, the references looked at, the route notes and the vessel classes among them). They find the copies through
  `SAVED_PAGES` (the reserves notes through `RESERVES_SAVED_PAGES`) and skip where the files are absent, as on GitHub;
  they could be given fixtures. The site is not affected: these tests hold texts against the pages they quote.

- **What the monthly layer reaches.** The importing member states of the European Union and the Union as a bloc (Eurostat
  Comext, imports by country of origin, 41 groups, 314 reporters), the United States as exporter and as importer (the US Census
  Bureau, 35 groups, 20 reporters of exports and 16 of imports) and India as importer of crude oil, LNG, coal, LPG and refined
  products (UN Comtrade, 5 reporters), 1,557 series in 53 group files. Nothing is read for China (UN Comtrade has no month of
  China after December 2024 and its customs office is not read), Japan, Korea, Canada, Australia, Argentina, Brazil (the
  licence of the ministry's statistics forbids derivatives and says nothing on a sum or a conversion) or Turkey (not a Comext
  reporter), nor for the exporters' own statistics other than the United States'. The audit's claims on the bauxite of 2025,
  the cobalt quotas of the Democratic Republic of the Congo and Simandou are not reproduced, no lane is marked as broken,
  and soybeans from the United States to China and rapeseed from Canada to China stay without a note.
- **A monthly figure is one side's declaration, not a flow of the world.** Partner coverage mirrors what a reporter declares,
  not what moved: Eurostat's imports are by country of origin and the Census Bureau's exports by country of destination, and
  re-exports and transshipment (Rotterdam, Singapore) behave differently for the two sides; the series of a partner can lack a
  flow that the reporter keeps confidential, so the rows of a table can add up to less than the reporter declares, and no
  total is printed. Eurostat's total for LNG reads 0.70 of the yearly BACI figure of the same pairs, and the atlas does not
  establish why. Some reporters give a record and no net mass (zero for every month: Finland for crude oil and France for LNG;
  Germany and Poland give no record of LNG at all), so their lanes have no monthly series.
- **The band of the comparison is a detector of changes in the data, not a test against CEPII BACI.** A group or a pair
  outside it prints "the atlas does not establish why" and no cause. On 3 December 2026 five groups of Eurostat lie outside it
  (coke, LNG, manganese, phosphate rock, tin metal), two of the Census Bureau (corn above, potash below, whose 2024 base falls
  from 4,434.1 kt to 104.1 kt once the foreign exports are left out) and two of India (coal, LNG). The extract of CEPII BACI
  that the comparison reads leaves out the pairs of under 1,000 tonnes and USD 1 million of a group and a year, so the group
  totals of the comparison are up to 1.44% below the raw sums; a pair figure of at least 500 kt is exact. The Bureau's two flows
  share one band of 95 pairs, drawn from the groups read in a mass unit; it moves if a group enters or leaves that set (the
  groups converted from a volume are tested against it and do not draw it; corn and potash lie outside it, named).
- **The United States' liquefied petroleum gas is read and not shown.** One code of the group has too few vessel rows to give a
  density in 18 of 21 months; the exports of crude oil and of LNG are shown as Atlas estimates, and two LNG months have a
  density a little under 420 kg per cubic metre (417.1 and 410.7). Refined products, lead ore and zinc ore of the United States
  are not read (no factor, or a code in another unit).
- **India's series are read once, by hand, and nothing refreshes them.** January 2024 to August 2026, read on 3 December 2026
  from UN Comtrade; the page's source line carries the read date; India is the only reporter of this source. Part of India's net
  weights are estimates that UN Comtrade makes (for refined products from the United States 54.8% of the last twelve months and
  78.4% of 2024); the share moves only with a reading by hand. The two limits of the reading (at most 40 requests in a sitting, and a test that
  fails at 20,000 rows of the tracked file) are the atlas's own, not the publisher's.
- **The terms of the three sources are "to be confirmed".** None is offered as a file, a CSV or a static page. UN Comtrade's
  licence agreement and the United Nations' general terms of use permit no publication; that UN Comtrade's page on use and
  re-dissemination governs, and that India's series are "limited amounts", is the atlas's reading, and only a written answer of
  UN Comtrade would settle it (none was asked for). The Census Bureau names no licence for its trade files on any page read,
  and its question-and-answer site could not be reached. Eurostat's reading of its exception for data of other countries is the
  atlas's own.
- **The atlas itself read neither the licence agreement of UN Comtrade nor the United Nations' general terms of use**: its
  requests were refused, and a person read each page and saved it as images. Neither page prints a date of revision, and the
  copy of the licence agreement carries no address. The quotations were read twice, by eye and by a character-recognition
  program, and agree. The pages on UN Comtrade's subscription plans were not read.
- **The tracked tin file keeps more than the tin page prints** (older than this release). For each year read it keeps China's
  declared total and the figures of Myanmar and of the five largest origins, in tonnes and US dollars, as UN Comtrade's public
  preview gives them; the page prints a few of them, and the documents now say what the file keeps. Whether to keep it as it is,
  trim it or withdraw it is a question for the owner.
- **The Census Bureau posts the files of the year again with each monthly release** (observed once, in November 2026), and a run
  reads at most four files of each flow, newest first, after the files the cache lacks. If the Bureau does so with every
  release, the list of files posted again and not read again does not clear: in a model of twelve runs it holds 2 to 8 months of
  each flow until the spring and, if the Bureau also posts the year before again in June (an assumption, not an observation), 12
  to 17 after it. For those months the page prints "figures of the file read on <date>", which stays true. At the speed measured
  on one machine (2 MB per second) four files of a flow take 11 to 17 of the 30 minutes the step may read; the speed of a GitHub
  machine is not known: the step ran on one for the first time on 4 December 2026, started by hand, and had no file of the
  Bureau to download.
- **The base year of the Census Bureau is the one its file of December 2024 gave when it was read.** It is the revised one only if
  that file was posted again after the Bureau's annual revision; the months of the year after it are first releases until the
  next revision, so the change of the last twelve months against the base year can include the effect of a revision: it is a
  comparison of two sums of one reporter's declarations, not of two equally mature readings.
- **When a source withdraws months it had published** (a reporter's series come back shorter than in the last commit), or a group
  loses every series of one source, the data guard that the monthly step runs on its own files refuses them: the reading is set
  aside (its files and caches go back, the site keeps the last good run), the yearly sources of the same run are kept, and the
  issue "Data update failing: build-customs-monthly" opens. A person looks, and starts the job by hand with the large moves
  accepted if the withdrawal is real; that setting accepts every finding of the guard at once, so the list is to be read first.
  The guard's own rule is unchanged by this release; the case was simulated, not observed.
- **The freshness tab does not print "reading set aside"** for the two customs sources when a build failed: it shows the earlier
  end of data and the day of the run; the words are in the status file and the log. The names of the groups that a reading puts
  outside the band are in the status file and the log only: no issue opens and the digest leaves them out.
- **A kill that the process cannot answer** (a SIGKILL, after the SIGINT and the SIGTERM that the step turns into a put-back)
  can leave the tree half written. Between the two replacements of one cache (rows, then meta) it leaves rows a month ahead of
  their meta: the next run reads the month again and ends on the bytes of a clean run (tested for both caches). In the builder
  it can leave the monthly folder with groups of the new reading and groups of the old one beside the new caches: the data
  checks accept that and the rebuild check does not, and a commit made in that window would fail the rebuild check until the
  next monthly run builds again (the failure recorded for `build-customs-monthly` makes it build, and the build removes a
  leftover temporary file). Every file is whole in either case. The sequence of signals that a GitHub runner sends is an
  assumption, stated as one in the code and in `docs/UPDATING.md`; the step has run on a runner once (4 December 2026), to its
  end, so the assumption was not put to the test.
- **The table of import codes** (`pipeline/cache/census_hts.csv`) was not refreshed and lacks four codes of the newest import
  files (1801000010, 1801000090, 7202300060, 7202300090).
- **On a phone** (under 480 px) the table of the commodity page has no base-year column, hence no double dagger and no
  footnote; the lane page prints the sentence in full at every width. The names of the partners and of the reporters are
  buttons about 15 px high on a phone. After Enter on a country name inside the blocks, and after Back, the focus is on the page
  body (the page-wide rule: the opener unmounts). A failed group file is forgotten only for the next request and is not retried
  in place; a page open at load has no opener for Escape to give the focus to.
- **The shared fold button has no `aria-controls`** (a site-wide component); the Guide describes the state the button says.
- **Port entries.** The Liza FPSOs stand under the routing network's code of Georgetown, 183 km away, as a deliberate
  stand-in, excluded by name from the test that refuses a hand-defined port under another place's code. The map's glyph file for
  the accent of Príncipe was rebuilt from a system copy of the font, because the font file that the byte-for-byte comparison
  uses is not in the repository; the comparison runs where that file exists.
- **Two things of the monthly layer are untested.** The guard's behaviour on a deleted monthly file is untested, and the
  remedy `--from-zip` was run only as far as the month check on a copy.
- **A pair under 500 kt a year carries no comparison sentence**, however far apart its two figures are: a pair is tested when
  the larger of its two sides, the declared figure or the atlas's extract of CEPII BACI, reaches `PAIR_KT` (500 kt). Where the
  foreign exports of a group are large the page's sentence gives the two totals, and the atlas does not establish why a lane
  of the group shows a base-year figure far under the yearly flow; a lane under the floor still has no sentence of the comparison. The reader of the browser counted 17 lane
  pages whose ratio is outside the band and that carry none.
- **The estimate of the United States' crude oil exports is about 5 % above the weight the Bureau records for vessel cargo.**
  The factor is the atlas's own median, over 1980 to 1999, of the ratio of two EIA series of the United States' crude oil
  production, 7.33 barrels per tonne, which describes the production of those years; on the Bureau's file for September 2026
  the 42 records wholly by vessel, 97.3 % of the month's barrels, weigh 7.71 barrels per tonne, so that the estimate of that
  month is 5.2 % above their weight. The measure is of one month and of the records by vessel. The method is one density for
  crude oil on the whole site (a density by code, as for LNG, would give no figure: two of the three codes have too few
  vessel rows), and the question is on the owner's list.
- **A tie is rounded down** by the function that prints every figure of the site: 0.0115 Mt prints 0.011 (4 of about 2,600 cells
  of the lane pages, 2 of about 1,070 rows of the commodity tables and 1 of 1,066 chart readouts held such a tie). A change
  needs the comparison of every static page and is left to a later release.
- **After a key on a button that the next page replaces, the focus is not where a reader expects it.** After Enter on a
  button of a page that the opened page replaces (a country name, a row of a ranked table), the opened page does not take
  the focus: the button that held it is gone when the page arrives, and the focus is on the page body. The rule is shared by
  every page, has its own tests, and holds on the published site too; section 17 of `METHODOLOGY.md` says what happens. A
  change of the rule is left to a later release.
- **A monthly job that has not committed 63 hours 20 minutes after its scheduled start can make the weekly check of a Monday the
  18th call a source late.** The job is scheduled for 22:17 UTC on the 15th, and the two customs sources are on time through the
  15th, the 16th and the 17th and late from 00:00 UTC of the 18th, which is 49 hours 43 minutes after that start (three days
  after the day of the reading since the sixteenth release; the fifteenth had two, the 17th). The weekly check (Mondays, 13:37
  UTC) reads the committed status file: on a Monday that is the 18th (the next are 18 January and 18 October 2027) it comes 63
  hours 20 minutes after the scheduled start, and if the job has not committed by then, "Data stale: <source>" opens for a
  source that is being read, and closes at the next weekly check that finds it read. The Mondays that are a 15th, a 16th or a
  17th (in 2027: 15 February, 15 March and 15 November, 16 August, 17 May) come before the day of the lateness. The scheduled
  jobs of the earlier releases started six and seven hours late; in the week of 30 November 2026 the five scheduled runs started
  14 hours 35 minutes to 24 hours 53 minutes late. On the page the row would say "A newer month should have been published by
  now." only if the job started more than 44 hours 58 minutes late with its run counted to the limit of 285 minutes, from 00:00
  UTC of the 18th until the publication that follows its commit. The latest start seen is inside that bound: as late as that,
  the job of 15 December 2026 would start at 23:10 UTC on the 16th and, run to its limit, commit at 03:55 UTC on the 17th, 20
  hours 5 minutes before the 18th begins. The atlas knows no bound on a late start: a job that has not started on the 17th can
  be started by hand ("Run workflow" on `update-annual.yml`).
- **In the bloc's table an origin among the twelve largest that has fewer than three months with a figure leaves its place
  empty.** The rank comes before the rule of three months with a figure, so the table lists fewer than twelve origins and the
  place is not given to the thirteenth. An origin is listed at all only from 1 kt over the whole window (`BLOC_MIN_KT`), and
  the page does not say that smaller origins are left out; the sums count them. Three months first, then the rank, is for a
  later release.
- **The Python unit suite takes 21 to 27 minutes on GitHub's machines** (the four runs of 4 December 2026), where that
  of the fourteenth release took 4. The tests of the monthly customs layer rebuild its files many times (the file of the
  tests of the monthly step alone has 53 tests and takes about four minutes), so the checks give the suite 45 minutes
  and their job 60. Before the first run on GitHub the expectation was 17 to 19 minutes, from a measure on the machine
  of the work (a preview of three merged packages took 1,151 seconds there on a loaded machine). A package of a later
  release is to bring the suite down.

- **The guard of the monthly step compares with the last commit, not with the tree as the step found it.** When the yearly step
  of the same run has already left monthly files that differ from the last commit (a series that came back shorter, a last month
  that went back) and the guard refuses because of that difference, the monthly step blames its own reading: it puts its files
  back, records the failed build `build-customs-monthly` (an issue opens at once) and sets aside a valid Eurostat reading, and the
  finish action's guard on the whole tree then refuses the same difference and discards the job. Two alarms open and nothing is
  lost that was not lost already. The case was simulated, not observed.
- **A stop in the milliseconds between the two records of the step can leave the status file saying the new month while the files
  are put back.** The step records the two customs sources as having answered, then records its build; a stop that comes after the
  first record and before the end of the second puts the monthly files and the caches back to the old month, and the committed
  status file gives the end of the data of the new one for the source. The next run reads the month again. The window is of
  milliseconds; it was made by a script of the reader and was not observed.
- **A crash of a command is recorded by one line of its error output, and a command ended alone by a signal by its negative exit
  code.** The failure recorded in the status file for a refused build is the first line of the error output of the guard or of the
  validator and the last line of the builder's. For a refused finding that line says what is wrong; for a crash of the guard or a
  missing guard it is a place in the code ("node:internal/modules/cjs/loader:1433", or a file address with the path of the runner
  and a line number), and for a command that a signal ended alone it is "exit -15" with no cause ("?"). The visitor never sees it
  (the site does not read the field, and the rule on the published texts leaves it out); the person who reads the issue looks for the
  cause in the log of the run. Taking the cause out of a crash is left for a later release.
- **The raw text of a failed run is public in two files of the data folder.** The `last_error` of the status file and the `note`
  of each failed line of `data/_status/log.jsonl` name scripts and files, and the site shows neither. The rule on the published
  texts does not read the first and never read the second (it walks the `.json` and `.geojson` files). The log has carried such
  text since the first release; no secret was found in one, since the pipeline uses no key.
- **The crude oil and LPG factors are worded in three ways.** The documents of the monthly layer, the row of the check K3 and
  the paragraph of the conversions in `METHODOLOGY.md` call the crude oil factor the atlas's median, over 1980 to 1999, of the
  ratio of two EIA series of the United States' crude oil production, in barrels and in tonnes. The commodity pages say "the
  ratio of EIA's series ... (1980 to 1999)", the notes of the check K3 in `pipeline/commodities/QA.md` say "EIA's own ratio", and
  section 10 of `METHODOLOGY.md` and one sentence of its LPG paragraph say "the ratio of EIA's own series" for both barrels-per-tonne
  factors (crude oil, 7.33, and LPG, 11.60). The words are true, a ratio of two series of the EIA, and do not say that the EIA
  publishes the ratio; a reader of those pages does not see the word "median" or that the factor is the atlas's. They are rebuilt
  with the generated texts of the two factors in a later release.
- **The header "2024, same source" of a table of estimates takes three lines at desktop width.** In the 58 px column of the
  commodity page at 1440 px, the header row of the tables of the United States' crude oil and LNG exports is 44 px high where the
  tables of declared figures have one of 30; nothing is cut, and the column is not shown on a phone. "Same source" does not fit
  the column at any width that leaves room for the partner's name, so the correction is other words for the header, which the
  Guide, `METHODOLOGY.md` and their tests pin: a choice of wording for a later release.
- **No rule fixes a sum against the processor.** The fixed order of the sixteenth release covers the sorts of the builders.
  Their sums are made by numpy and pandas, which may add the same numbers in another order on a processor with other
  instructions, so that a last digit could differ from one machine to another. None did: the four rebuilds of the sixteenth
  release, under three settings of numpy, gave the same bytes, and the commodity pages that the monthly job rebuilt on GitHub's
  machine on 4 December 2026 were those of the machine of the work, byte for byte, but for the one list that tied. A difference
  would show as a changed file after a rebuild, and nowhere else.
- **The pairs listed under a passage have no key of their own for equal tonnages.** They are ranked by the tonnage, rounded as
  the file gives it, and by the mark "has to cross"; rows that are equal on both keep the order they are read in, which is that
  of the pair files (the groups by the name of their file, then the rows of each file as it ranks them). The order is the same
  on every machine and changes only with the pair files; a key of its own (group, origin, destination) would make it independent
  of them. Likewise the tables that are ranked without a declared value, which the record of the sixteenth release names, keep
  for equal figures the order they are read in.
- **The light style: what reads less well than the image the owner chose.** Read by five independent reviewers on the built site
  (seventeenth release); the figures below are theirs, sampled from pixels of the captures, and are approximate. The first view
  is dense: with every layer on, opaque lines, their white edges and the dark beads stack on the trunks (Suez and the Red Sea,
  Malacca, the Cape), which read darker and heavier than the image, drawn from fewer lines. The names of the seas and of the
  straits lie under the flows, as since the eleventh release, and an opaque line with its edge cuts a name more sharply than the
  glow did. On a colouring, an energy line over the darkest fills of an energy colouring is about 1.3:1 against the fill: there
  it is carried by its white edge and its beads, not by its colour; and the lightest step of a ramp is about 1.2:1 from the sea
  and 1.45:1 from the land without a colouring, so that "under 0.25%" and "no figure" differ little. A dashed line (a mixed
  lane, a pipeline that is not operating) has no edge, so that a selected dashed line is told by its width alone. The fills of
  the stacked charts of the ports and of the passages blend on the cream ground where two series overlap; the lines and the
  readout tell the series. A unit chip that is pressed and disabled is white on a muted navy (about 3.7:1), and the disabled
  options of "Colour countries by" are 2.14:1 (they were 2.66:1 on the dark style): disabled controls are outside the rule of
  4.5:1. The palest ink on a hovered row is 4.50:1, at the floor the style test holds. On a phone the name of the site in the
  top bar is set at 11 px under 390 px of width and at 10 px under 370 px, so that it holds on one line in the serif.
- **Smaller points seen when the light style was read, older than it and unchanged.** The first five were measured the same on
  the site as published before the release; the last three were marked as already there by the reviewer who saw them. The last
  label of the time axis of a price chart is cut at the one-month range ("1 De"), and at the range "All" with three series the
  lowest label of the value axis touches the first label of the time axis. On a phone 360 px wide the name of the row
  "Infrastructure types" is cut when some types are hidden (the list of the types takes the width, and is cut too), the tabs of
  the About window scroll sideways with no sign that more follow ("Quality" is cut at the edge and two tabs are out of view),
  and the name of a series in the chip of the price drawer is cut ("Brent crude, daily spot (FOB)" needs 154 px and has 140).
  The buttons of the top bar are 34 px on a phone, under the 44 px that touch guidelines ask for; the text of the legend is
  about 10 px; the share pills of a colouring pile on each other in Europe and in the Middle East.
- **The weekly inspections and the pace of the season.** Four grains only (wheat, corn, soybeans, sorghum); the other
  exporters have no pace: Canada's file ended early and the host reset the connection, the EU's weekly trade is a
  dashboard, Brazil's statistics are CC BY-ND, Malaysia's board reserves its rights, and Australia's statistics office
  was not reached. The codes of the service type (IW, I and PS, and the rarer OT and W) and BU and SA of the shipment
  type are defined on no page read. The weeks are inspections, not sales; the last week of a year is read when the
  service rewrites its file.
- **Ports added for the lanes are pages of a position and a name.** 12 ports above the threshold have no page: seven for
  want of a PortWatch port within 15 km of the point that the lanes use (Kuantan, Sohar, Cabinda, Mina Sulman, Beni Saf,
  Senj and Pepel) and five because the PortWatch rows near them carry another name, are held by another asset or are
  offshore vessels (Priolo, Siracha, Kwinana, the Liza FPSOs and Prigorodnoye); Gibraltar is undecided, and 146
  countries have a lane but only 83 a port page. The positions and codes of the 83 new ports were not compared with the
  PortWatch table by the independent readers.
- **The ends of the routes.** Where the route file names no asset for an end, the route page opens a lane through the
  port when it has one, and prints plain text where it has neither: Boke, Thames, Kaarsto, Immingham, Port Jerome, and
  Kwinana on the rapeseed route.
- **The split by customs district is of the United States only.** No other country has an equivalent file in the atlas.
  The lane is drawn through one gateway port, with one distance and one vessel class; the shares are a statistic of the
  whole country's exports for the group and destination, not of the lane's cargo, and a district groups several ports.
  Lanes of groups with no split, and two without weight to their destination in the file, have no block; Guadeloupe,
  Martinique and French Guiana are in no destination list, having no entry in the country list. The Census Bureau's
  terms are the owner's open question 27.
- **Passage notices and tables.** No Suez circular and no rebate rate is printed, because the Suez Canal Authority's
  server refused the request; the Panama Canal Authority asks for written consent before a copy of its lake indicators,
  so none is shown. The Bab el-Mandeb has no LNG row while the EIA's cells for the two quarters shown are dashes.
- **Coal.** No source read splits the coal of Russia, Canada, Mongolia, Mozambique or Colombia into thermal and
  metallurgical coal by destination (the customs data give their pairs for all coal); the types block gives only their
  own split. The port table of the coal pages has no Newcastle figure (the port's reports give no split by type and no
  terms of reuse were found); the page of the port keeps its own figure.
- **Metals.** The study groups' totals are seven preliminary or forecast figures, not a series; a fuller set would need
  the owner's reading of the groups' sentence on reasonable extracts (question 51 (b)). The static page of the
  ferro-alloys prints its producers table without the note about the United States. The USGS's own world total of the
  capacity table is rounded and smaller than the sum of its lines. The world lines of the platinum and palladium tables
  are the sums of the USGS's lines (168.7 t and 194.1 t), not its rounded world totals (170 t and 190 t).
- **The EIA's international file.** The file that the EIA served on 20 December 2026 (the data file inside its archive
  is dated 18 December 2026) holds 82,023 series where the file of 19 November 2026 held 104,434: 22,411 are gone and
  none is added. Two families of annual series that the pages read are among them: the production of refined petroleum
  products (`INTL.54-1-*-TBPD.A`, the production table of the Refined products page) and of liquefied petroleum gases
  (`INTL.67-1-*-TBPD.A`, the production table of the LPG page). Both tables are of 2014, the last year of the EIA's
  series, as their titles say ("Top producers — refined petroleum products, EIA 2014" and "Top producers — LPG, EIA
  2014"), and what keeping the older file holds back is whatever the newer one revises in the EIA's other figures. The
  atlas has not installed that file. The monthly job's checks for it are kept in `update_annual.py` and are not called
  while no file is downloaded: they refuse a file that lacks these families, and also one that holds fewer than nine
  tenths of the records of the last file accepted (105,082 records, 104,434 of them series; the file of 20 December
  holds 82,579, of which 82,023 series). On 22 December 2026 the monthly job was refused the file itself (HTTP 403), the
  second failure in a row of `eia-intl` (the first was the discarded update of 16 December 2026), and the job opened an
  issue “Data update failing: eia-intl”.
- **A source's own failure in a dropped run is not counted.** When the update of a run is dropped as a whole, the status
  file is put back, so a failure that a source had of its own in that run is not counted.
- **What is kept of a refusal is the last 8 lines of each failed check.** Where a check has few faults to print, these
  lines include warnings printed before them, and the status file names the first of them that holds a word the step
  searches for (such as “error” or “missing”), which may be a warning's and not the fault's.
- **Records made before the twentieth release keep their counts.** `customs-comext` and `eia-intl` show “Check failing”
  until their next success, the European customs data show September 2026 until the next run records the source, and
  `faostat-wna` keeps a count of one that a refused update made, so that one failure of its own would open its issue.
- **The issue of a dropped update can stay open long.** It is closed only once no source is still recorded as dropped,
  so, where the drop was recorded, it stays open as long as one source of that run has not succeeded again, also where
  that source then fails for a reason of its own. `eia-intl` cannot succeed until a reader of the international series
  exists: after a monthly run that was dropped as a whole and recorded, the issue of the dropped update, once open (the
  sources dropped by a refusal of the data checks open it, those of a run that was not pushed do not), stays open until
  a reader exists or it is closed by hand. Closed by hand after a recorded refusal of the monthly job opened it, before
  that job has run again, it is opened again by the next run of another update job (`docs/UPDATING.md`, “When something
  fails”).
- **What the wording rule covers.** Tests hold every text of the vessel class file, and the summaries, limits,
  alternatives' notes and official notices of the passage pages, to runs of five words at most with the passages kept of
  their pages, the EIA's excepted, and the texts of the Simandou route and event to the same length with the sentences
  kept of the two news articles on that cargo. A whole saved page is compared only where `SAVED_PAGES` names its folder,
  and the reserves notes of the crude oil and natural gas pages only with their two saved articles, where
  `RESERVES_SAVED_PAGES` names the folder. The route definitions of the Baltic's routes are not compared with the Baltic
  Exchange's guide, of which no copy is kept.
- **The EIA's web site refuses the update jobs.** Since 22 December 2026 it answers them HTTP 403, and nothing works
  around the refusal. No scheduled job asks it any more: the daily spot prices are asked of the EIA's programmatic
  interface, and the international series stay at the file whose newest series date is 19 November 2026. Each page shows
  the date of its last figure, and the Data freshness tab says so once its rules call a source late or failing.
- **An opened key-figure tile on a short phone.** With the details sheet at its lowest, an opened tile is taller than
  the visible list, and its note button can be out of sight until the list is scrolled.
- **The mouse-over of the tile “Size range”** names the source without saying which end of the band is the atlas's; the
  line under the figure says it.
- **One test types the month a Baltic reference ship was read** (`pipeline/tests/test_vessel_classes.py`): the January
  reading that `docs/UPDATING.md` asks for would fail it until the month is changed there too.
- **What only the first run on GitHub can show.** Not known when the reader of the EIA's interface was published: that
  the secret `EIA_API_KEY` exists and that the interface accepts it, that the edge of the interface answers GitHub's
  machines when they call curl (it was seen from a development machine only), and that curl is on them. A missing or
  refused key is recorded as `API_KEY_MISSING` or `API_KEY_INVALID`, a refusal of the edge as “HTTP 403 for
  api.eia.gov/... (Access Denied page)” and a missing program as “curl is not installed”; `docs/UPDATING.md`, “The EIA
  interface and its key”, says what to do.
- **What the reading of the daily spot prices does not pick up.** A correction by the EIA older than 35 days. A day that
  the interface carries and the EIA's files did not, before that window, is not added: between their first and last days
  the twelve series lack from 21 to 1,777 such days each, as the interface was read on 22 December 2026 (those of 2026
  are 3 July and 7 September, for Henry Hub and WTI). And the interface has lacked a few days that the files carried (up
  to nine a series, the latest 13 October 2025), so a later day can be missing in the same way.
- **Two things the reader of the daily spot prices cannot do.** A correction by the EIA of more than half of the served
  days of a series' window is refused at every run until a maintainer decides what the file must hold. A new EIA daily
  series cannot be added by a line of the builder's table alone: no program of the repository reads the history of a
  daily series from the interface.
- **The EIA's international series are not read.** Until a reader through the interface exists, the pages keep the last
  file read (newest series date 19 November 2026), the monthly job records `eia-intl` as failed each month, its issue
  “Data update failing” stays open, its row of Data freshness says “Check failing”, and the publication calendar of
  About > Data freshness still lists the source under the monthly job. Once its last successful check, of 8 December
  2026, is more than 64 days old, the weekly freshness check also opens “Data stale: eia-intl”: that is expected.
- **The release watcher no longer watches two pages of the EIA.** It does not ask the page on the oil transit
  chokepoints or that of the energy security data: nobody is told when a new edition is out, nor when the site takes the
  update jobs again. A maintainer opens them in a browser (`docs/UPDATING.md`), and an issue “New release available”
  still open for one of them is closed by hand.
- **Figures that the atlas computed stand beside the EIA's name** in six places with no words there to say that the
  atlas computed them: in the price explorer, the “Change” tile and column, the volatility tile and the year-on-year
  figure of a looked-up row; the figure “Change on one year” of a commodity page; the price lines of What changed; and
  those of its feed. The methodology and the licence text say that such figures are the atlas's arithmetic; a later
  release adds the words where the figures are shown.
- **The privacy statement and security policy that the EIA's agreement names were not read** for the atlas.
- **A rebuild from a fresh clone stops.** No program downloads the EIA's international file (`raw/eia/INTL.txt`) any
  more, and `pipeline/commodities/build_commodities.py` reads it: where it is not there, `bash pipeline/bootstrap.sh`
  stops at its step “commodity pages”, the steps after it are not run and the committed commodity pages stay as they
  are. README.md and `docs/UPDATING.md` say so; the header of `pipeline/bootstrap.sh` still presents the script as a
  rebuild from a fresh clone.
- **The monthly job can lose the EIA's file from its kept downloads.** After a run that could restore nothing, the job
  downloads its other sources but not this file, the downloads it then keeps hold no `raw/eia`, and in the runs that
  follow the step that builds the commodity pages keeps failing, the committed pages staying. While an older copy of the
  downloads (kept 90 days) still holds the file, delete the newer ones and start the monthly job by hand before the
  older one expires (`docs/UPDATING.md`, “Rebuilding everything from a fresh clone”).
- **The reader of the uranium production page stops.** The World Nuclear Association's page “World Uranium Mining
  Production” was rebuilt on 8 December 2026 and holds no table any more: a script of another host draws its charts in a
  browser. The reader takes the first table of the page, so the monthly job records `faostat-wna` as failed and keeps
  the earlier files; FAOSTAT's files, which the same reader asks after that page, are not read again while it fails. On
  the site the uranium production figures stay those read on 22 November 2026, with their source and year. At a second
  failure in a row (its record already counts one, from the update dropped on 16 December 2026), which the monthly run
  of January 2027 brings unless the reader is corrected before, the job opens “Data update failing” for the source and
  its row of Data freshness says “Check failing”. This release changes nothing about it.
- **A publication job that is run again alone publishes the commit that its run's checks ran on.** The build of “Deploy
  site” takes the commit that the checks of the run ran on: a build or a deployment job run again with “Re-run failed
  jobs” publishes that commit, also where `main` has moved on since, and the site can then show an older state than
  `main`, or than what was online, until the next deployment that publishes. Start “Deploy site” by hand instead, which
  checks and publishes the tip (`docs/UPDATING.md`, “One writer at a time”).
- **GitHub keeps one waiting deployment.** While a deployment is in progress the next one waits; a third one takes the
  place of the one that waits, which then shows as cancelled. Where the third comes from a later push, a later data
  update or a start by hand, its commit already contains that of the replaced deployment: nothing is lost once it
  publishes. A job that is run again alone is another matter: it publishes the commit of its own run, whatever has been
  published since (the entry above).
- **Not seen on GitHub when this was written: that the build receives the commit that the checks ran on.** Tests hold
  the two workflow files to each other (the step that notes the commit, the two outputs, the `ref` of the build), but
  only a run on GitHub shows that the noted commit reaches the build. The first one is this release's own publication, a
  push: the record of the publication, which is added to this release's checks once they have ended, is to say which ref
  its build was given. A data update calls the deployment from its own workflow, one level deeper: the first data update
  that publishes after this release shows that road. Should the output come empty, the build takes the ref that the
  workflow was given: for a push or a start by hand the commit of the event, which the checks ran on; for a data update
  the tip of the branch, which may then hold a commit that the checks did not run on.
- **A reader that is run by hand still asks the EIA's web site in its live mode.** Without `--from-file`,
  `pipeline/freight/read_eia_security.py` asks the EIA's web site (its robots file first) through the shared downloader,
  whose client that site has refused since 22 December 2026. Nothing schedules it; `docs/UPDATING.md` says to save the
  page from a browser and to give it with `--from-file`.

## Open questions for the owner

Decisions that weigh most, first. (The questions on the Baltic Exchange's terms, on GitHub issues, on the BLS
copyright page and on SEC EDGAR were answered on 24 November 2026: see "Decisions of the owner".)

1. **The BLS key.** Answered by the run of 25 November 2026: the BLS answered the job without a key and the series
   advances, so no key is needed for the weekly update. Open: the years 1988 to 2023 still come through FRED (the
   keyless request for older years was not honoured); a free BLS registration key, which only the owner can create,
   may bring them from the BLS itself. Worth it? On 2 December 2026 a keyless request for the BLS's monthly index of
   steel mill products was refused, the BLS answering that the daily threshold of requests had been reached (question
   48 (c)).
2. **Russian fertilisers leave from the Baltic for every destination.** Russian urea, DAP and potash of the
   earlier releases, and now ammonia, UAN, phosphoric acid and sulphur, load at Ust-Luga whatever the buyer
   (Russian sulphur to China is drawn round Europe and through Suez, 12,300 nm). A coast rule (Black Sea ports
   for the Mediterranean, Africa and Asia; Far East ports for China) needs pages that name the cargo at those
   ports and moves published lanes of three large groups. Do it next?
3. **French ports for oil, coal and ore** are still the country's general ports (Le Havre, Fos); grain,
   fertilisers and general cargo now follow a rule by partner. The same work for the three bulk families needs
   a page per terminal (Dunkirk, Fos, Le Havre, Donges).
4. **Zimbabwe's coke.** Customs data record 0.9 Mt of coke exported by Zimbabwe in 2024 while the EIA series
   of its coke production reads 399 kt in 2022, 5 kt in 2023 and nothing since. The tonnes are kept, with a
   note that the two sources disagree; Mozambique's, with no production in any year of the EIA series and
   large coal exports, were dropped as coal declared under the coke code. Keep the two treatments?
5. **The map with 273 ports.** Every asset is drawn at every zoom and every type is on by default, as the owner
   decided; the world view is crowded, most of all on a phone. One option inside those decisions: draw the
   port icons smaller at the lowest zooms. Nothing was changed.
6. **Dependabot pull requests** are switched off (each one is a notification e-mail). Turn them on (one grouped
   pull request a month per ecosystem)? Branch protection of `main`, required checks and Dependabot security
   updates are repository settings only the owner can change.
7. **Identification of the scheduled downloads.** The downloader sends a plain client name. The audit (C-140)
   suggests naming the project with the repository address as a contact, which puts the owner's account name in
   every request: one line to change if wanted.
8. **Freight rates.** (a) USDA's grain ocean rates credit private firms (O'Neil Commodity Consulting; ESALQ/USP for
   Brazil; CFTS Kyiv for Ukraine) and carry no licence: ask USDA, at the contact address that its report gives,
   whether they may be republished? (b) The Bank of Japan asks to be notified by e-mail of a service that uses its
   series: would the owner send that notice? (c) Realised time-charter earnings per day, published each quarter by
   listed shipowners, would give a rate history by class without any Baltic value, but only by hand: is a quarterly
   manual entry acceptable?
9. **Tables that need a publisher's written consent.** worldsteel (crude steel, pig iron and direct-reduced iron
   by country), GIIGNL and the IGU (LNG by country) publish tables that are free to read and that their terms
   forbid to copy. The atlas cites one total each beside its own customs table. A country table would need a
   written request from the owner to each publisher (addresses and wording are in the notes of the source
   scouts); nothing is asked unless the owner wants it.
10. **Free accounts and keys**: a free UN Comtrade account is needed for a reading by hand (India's monthly series); the key is
    kept outside the repository and written in no file. The few yearly figures of the tin page were read from UN Comtrade's public
    preview, which answers without a key, slowly. The US Census monthly files are free downloads. The EIA's programmatic
    interface is read with the key that the owner registered, kept as the repository secret `EIA_API_KEY`. The
    `FRED_API_KEY` secret is no longer read and can be deleted.
11. **Files the owner could download by hand**: Global Energy Monitor's other inventories (CC BY 4.0, behind
    a form with an e-mail address, a form that sets no condition beyond the licence) to move the
    infrastructure layer from a sample to an inventory (its LNG workbook has been read since the eighteenth
    release); the Energy Institute's Statistical Review workbook and its terms of use (the site refuses
    automated readers), for reserves and LNG by country, which the eighteenth release takes from Wikipedia's
    lists and from Global Energy Monitor's workbook.
12. The IMF PortWatch ports table (names, positions, codes of about 2,000 ports) is kept in the repository under
    the IMF's terms of use, with credit; commercial reuse would need the IMF's permission. Accept?
13. Benchmark routes: give TC11 and TC22 their own corridor (two generated corridors would disappear and their
    addresses with them)? Add TD32 and TC24 once their definition can be read? A page per index?
14. Companies: also show EU designations and OFAC's sectoral lists as sanction marks? Accept "cargoes" or "TBtu"
    as units (Cheniere and Venture Global publish LNG that way)? Ask Cochilco for its terms of reuse (one figure
    is cited with a link)?
15. Containers: still neither in scope nor declared out of scope (audit point C-056); the class page says what it
    is.
16. Licence of the documentation files (README, METHODOLOGY, DATA_SOURCES, NOTICE): not decided.
17. Where should a second entry point to the chokepoint status board go (it opens from any chokepoint page)?
18. Official names of the four-digit customs headings: the texts of UN Comtrade are for internal use only; the
    atlas derives its names from the CEPII BACI product list.
19. Should a commodity filter the freight routes drawn on the map (audit point A-070)? Every route stays drawn
    today, as the owner set it.
20. A new kind of event, "trade measure" (export bans, quotas, tariffs), would separate the 33 events added in
    the fourth release from the disruptions of passages.
21. **PCI coal.** Queensland counts pulverised coal for injection with metallurgical coal from 2022 and the atlas
    follows it (34.6 of 137.0 Mt in 2024). Right, or should the page show coking coal alone?
22. **LPG to Canada.** Customs data give 523 kt from the United States in 2024 against about 350 kt in the
    Census file, with the same signature as Mexico from 2015. Correct it by the same rule, although the EIA's
    figures for Canada are coarse?
23. **A free UN Comtrade key** is needed for a reading by hand, as for India's series, and would let the atlas read Myanmar's own
    declaration and China's of 2015, and check other flows the customs file may lack. The public data without a key refused 2015
    twice.
24. **Sentences that tell the visitor what to do**, other than the lines under the charts, which stay: "Select a
    commodity to list its pairs" on the passage pages, "All types shown. Click a type to hide it." in the layer
    switches, "Arrow keys step the year · ticks mark events" (hidden on a touch screen) and "choose All commodities to
    see them all" in the timeline. Keep them, or remove them as hint text? The Guide quotes none of them. The price
    explorer's own sentences of this kind (twenty) were reworded as statements in the fourteenth release, a choice
    made without the owner (entry 19 of the choices); the three lines under its chart, which the decision of 24
    November keeps, the footers of the other charts and the words "· click to open" beside the event under the pointer
    of a chart were not changed.
25. **Coal from the United States to Canada** is drawn as an overland flow, although part of it leaves by ports
    of the Great Lakes (Cleveland, Detroit, Buffalo); the EIA's file does not say by which mode. Leave the arc
    as it is, or look for a source?
26. **The cap of generated routes.** A route of the last release now stays while its corridor exists, and new
    corridors enter only where the cap (120 for the earlier groups) has room. With the corrected LPG total, a
    Mediterranean LPG corridor would qualify and has no place. Raise the cap by one, let a new corridor replace
    the smallest released route of its group, or leave it?
27. **The U.S. Census Bureau's terms.** The pages of census.gov that were read state no copyright and no public domain. The
    atlas relies on the Census Bureau's Public-Use Statement (a user's own estimates from its data, with the
    Census Bureau cited as the source of the original data) to publish its estimate of LPG from the United
    States to Mexico and to offer the CSV of that page's flows. Is that reading acceptable, or should the CSV
    be withheld (the figures and their sources would stay on the page)? The monthly series of the fifteenth release rest
    on the same statement and on the Bureau's open-government page, read on 1 December 2026 (question 49 (b)).
28. **EIA daily spot prices** (answered on 25 November 2026: kept, with Refinitiv named as the source the EIA
    gives, and without download; see "Decisions of the owner"). Left open: asking the EIA whether its tables of
    spot prices may be redistributed, which is the only thing that would bring the CSV of these twelve series
    back (the first eight by the decision of 25 November 2026, the four read since by a choice made without the owner:
    question 48 (e)).
29. **The World Port Index.** The file is the Internet Archive's copy of 29 September 2026. The publisher's
    page was still in maintenance on 25 November 2026 and offers a link "World Port Index CSV" without terms of
    use or edition: would the owner download the file from that link, so that the publisher's own file replaces
    the archived copy? When the full page is back: what does it say of its terms of use (does it carry "NO
    COPYRIGHT CLAIMED UNDER TITLE 17 U.S.C." as the 2017 edition does), and which edition or date does it show?
    Until then the block is shown with credit and a link, without download. Should its source line give the
    date of the copy (the choice made) or the month the atlas read it? Should the maximum vessel held back for
    eight ports be printed as listed? Should the rows whose own figures disagree with one another be held back
    too?
30. **The voyage calculator and the Baltic Exchange.** May it start from the speed and fuel of the Baltic
    standard vessels that the class pages already state (the default followed), or should those fields start
    empty? Should the two canal authorities be asked for permission to link their tariff pages (not asked)?
31. **What a commodity page should hold** (audit point M-116). The Quality tab shows which of twelve blocks each
    page has; which are the minimum for every page? Should a page also list its missing blocks (today only
    those that cannot apply)? Do the ten reasons read right?
32. **A page that loses a block** stops the next annual update (the one that rebuilds the table), whichever
    job removed the block, until someone accepts it. Keep the refusal, or publish the update and only warn?
33. **PortWatch ports.** May two assets share one PortWatch port (Ponta da Madeira with Itaqui, the CPC terminal
    with Novorossiysk, Westridge with Vancouver)? Is 8 to 14 seconds between two requests slow enough for the
    rule of 25 November?
34. **Weekly port traffic.** (a) Some series read very low (Odesa, Chornomorsk, Pivdennyi, Kharg Island, Jask);
    PortWatch warns that ships can switch their transponder off, and no page read says, port by port, why a
    series is low. Answered on 25 November 2026: they stay as PortWatch publishes them, with its warning (see
    the decisions). Still open: should eight pairings where PortWatch's port and the asset may not cover the same
    thing (Johor, Hay Point, Manzanillo, Guangzhou, Hampton Roads, Houston, Qingdao, Zhangjiagang) carry a
    sentence of their own, as four do, or does the line under every series suffice? (b) 110 ports have no series (101 that no rule can pair, of which 83 are the ports added for the lanes and have none on purpose, and 9 without a PortWatch port within 15 km): leave
    them so, or pair them by hand, port by port, from PortWatch's own pages? (c) The folder of the weekly files
    may not exceed 3,500 kB; at the growth measured it warns in 2028 and would stop in 2029: raise the limit when
    the warning comes, or now? (d) Is "retrying" the right word for a source whose first runs fail, before it is
    called stale?
35. **Freight market now.** (a) Show the USDA's weekly count of grain vessels (US Gulf, Pacific Northwest) on
    the page, taken from the file on the AMS web site and credited, on the AMS sentence quoted in the tenth
    release? (Planned as the next addition to the page unless the owner objects.) (b) "Copy citation" names the
    Dallas Fed's index by its registry name, which does not hold the Bank's name (the page and the About window
    do): rename the entry? (c) Rows per port (tanker and dry bulk cargo at a few named ports, from the weekly
    port series) on the same page?
36. **The terms of the USDA's publications.** The site of the USDA Foreign Agricultural Service
    (the source of the grain, oilseed, sugar, cotton and coffee balances) refuses automated reading. Would the
    owner open its page on policies or on the reuse of its data in a browser (from the foot of
    https://www.fas.usda.gov/) and report what it says, as was done for the BLS? Until then the registry keeps
    "Public domain (US Government)" for it, with no quoted page, and its figures are left off the static pages
    (47 (k)). The USGS's page is asked in 47 (k).
37. **GitHub's scheduled runs.** Answered by the facts: GitHub started both weekly jobs by itself, six to seven
    hours late (see the tenth release). The temporary workflow that was proposed to find out is no longer needed
    and was never added. Left to the owner: if the weekly data are wanted earlier in the day, the times of the schedules
    can be moved earlier by the delay seen. In the week of 30 November 2026 the five scheduled runs started 14
    hours 35 minutes to 24 hours 53 minutes late: the delay is not the same from week to week, and moving a time
    earlier by one week's delay would not fix the hour.
38. **Names on the map.** (a) Natural Earth's 68 sea names are drawn as published (among them Persian Gulf, Sea
    of Japan, South China Sea, Gulf of Mexico): keep them all, or strike some (one line of a file each)? (b)
    Spain and Norway are in the largest class of names because of the Canary Islands and Svalbard: leave the
    convention, or set these two by hand? (c) On a phone's first view the ocean names that would be cut by the
    edge are left out, and so is a name that a panel would cover in part (for example the North Pacific and the
    Arctic at 1,024 by 768 px, the North Pacific at 1,280 by 720, the Southern Ocean at 1,280 by 800): acceptable,
    or should such names be moved clear instead? Should the rule also look at the zoom and "Reset view" buttons,
    which a country name can cross by a few pixels on a phone? (d) Should the same rule cover the
    22 seas of the second rank (SEA OF OKHOTSK is cut at the right edge of a 1,920 by 1,080 first view)? (e) The
    note of the field of Safaniya (it was read as Ghawar's) said "Arabian Gulf" and now says "Persian Gulf", as the
    map does, by a choice made without the owner: keep, or give "Arabian Gulf" back?
39. **The map's first view and controls.** (a) A phone opens on the whole trading world, small: keep? (b) A
    globe or a view centred on the Pacific was studied and not built: wanted? (c) "Reset view" and the scale
    bar are two new controls: keep both? (d) Should a phone that was dragged, turned and turned back return to
    its earlier zoom? (e) A monitor turned upright opens on the whole frame with empty bands: acceptable? (f) The
    icon now wins the click as it wins the hover, and where a sea lane and a freight route overlap the route takes
    both (a choice made without the owner, the default of the design): keep? In the default view 43 of the 50 lanes
    cannot be hovered or opened from the map, because a freight route lies on them (as in the twelfth release in the
    usual order of arrival); they are reached from the tables and the Search. Should a lane win where a route lies
    on it, or the route's hit area be thinner than the lane's? Default: as built.
40. **Boundaries.** (a) The map keeps Natural Earth's default view and says so; the disputed areas are not
    drawn: is that the convention the owner wants? (b) METHODOLOGY names every area of Natural Earth's disputed layer
    in a table (Crimea, Taiwan, Kashmir, Gibraltar, the Falkland Islands among them), with Natural Earth's own
    notes: keep the table? (c) The wording of the notice. (d) The Method tab says that the trade flows between
    countries come from CEPII BACI, except those of metallurgical coal: should the pair United States to Mexico of
    LPG, an estimate that sets BACI's value against the Census Bureau's volume, be named too?
41. **Tablets.** (a) Should the controls stay open beside a page at 1,000 to 1,024 px, where both would fit?
    (b) On a portrait tablet the first view cuts the Pacific and Japan equally: or keep the Americas and cut
    East Asia? (c) The legend is about 5 px taller for status keys of 20 px: acceptable?
42. **Dash patterns on the freight routes.** They change the look of the default map and do not read on the
    densest corridor: keep them? If so, go further on the corridor (particles off on the routes, a thicker
    route, a lower glow under a patterned route)? Should the legend name Container, which four routes carry?
43. **Colours.** (a) A new hue for Container and for the Policy events, which a deuteranope cannot tell from Dry
    bulk and from Weather by colour? The light style of the seventeenth release moved every hue in lightness and
    changed none in kind, so the question stands. (b) Answered by the seventeenth release: the outline of the
    countries is dark on a pale land (4.56:1 on the ocean, where it was 1.51:1). (c) Should the ticks of the
    History bar and the markers of the price drawer name the kind of an event in their hover?
44. **PortWatch.** Should the limit of 25 minutes of the weekly step be raised before the table reaches about
    107,000 rows (about 2.7 years away)?
45. **Company figures from SEC filings.** (a) Golar LNG among the LNG producers as an "FLNG operator": accepted,
    another place, or none? (b) Teekay's fleet dated 2026 (a count at 1 March 2026): acceptable, or no figure
    until a year-end count can be read? (c) Nutrien's urea: the sales line "Urea and ESN" (3,099 kt, shown) or
    the production table's urea (4.14 Mt, urea liquor before the final upgrade)? (d) Kinder Morgan states its
    terminal capacity in barrels: add a barrel-to-cubic-metre factor to METHODOLOGY section 12 so that it becomes
    a figure? (e) May a company's figure be taken from the filing of its shareholder (Raízen's sugar in Cosan's
    20-F)? (f) May a company without a ticker (Pemex) be identified from the SEC's own page of its filings? (g)
    Older entries convert pounds and troy ounces with factors that section 12 does not list: add them? (h) Read
    the two amended filings (Mosaic, Cosan) under the same rules?
46. **A source and a year on every figure.** (a) The year beside a distance is the date of the routing library's
    changelog (2026): keep, or print no year there (an exception to the rule that only you can grant)? (b) Keep
    SeaRoute's distances and the laden days although the library says it is not made for routing ships? (c) Keep
    the distance in the lane CSV while the network's licence reads "terms to be confirmed"? (d) The EIA's
    quarterly flows rest on Vortexa's tanker tracking: keep them, credited to the EIA, without download? (e) The
    canal limits rest on the EIA, Wikipedia and one figure of the Panama Canal Authority, whose terms forbid
    copying for commercial purposes: keep the plain facts with page and date? (f) "read November 2026" and "read
    December 2026" month by month, or one "read 2026"? (g) Bab el-Mandeb's width: Wikipedia gives three figures;
    the page shows 26 km: another, or none? (h) The summaries of the passage pages now hold only what their
    source pages say: add an "Atlas note" written from the atlas's own lanes and events (which cargoes pass, what
    is closed)? (i) The classes barred from a canal by an Atlas rule without a page for their laden draught:
    keep? (j) Should the page-level credit line of nine passage pages carry a year, and which (the page's date or
    the years of the figures)? (k) Should the "Physical flows" description and the Method tab also say that a few
    arcs are Atlas estimates? (l) The registry text of the EIA's 2014 article on the Suez Canal quotes the EIA's
    sentence on the public domain although the article's graphic names third parties: keep, or "terms to be
    confirmed"? (m) The texts that rest on a Wikipedia article state its facts in the atlas's words and share no
    run of more than five words with it (passage pages). In the thirteenth release the rule was extended to the
    vessel-class pages, by a choice made without the owner: keep it, or quote a short sentence with its article named?
47. **The thirteenth release.** (a) **Text that only a screen reader reads**: a paragraph under every chart, a table
    under every annual chart, the descriptions of the map and of its 30 passage markers, one status line, and the words
    "against the 2025 average" before the percentages of the monthly energy tables. Is it acceptable next to the rule
    against hint text? None is shown and none contains an instruction. Default: built. If not, each is removed (one
    component and one test each). (b) A visible "Table" button under the annual volume chart of every lane and route page
    (it would be a new control)? Default: not built; the hidden table stays. (c) The sentence added to "Known limits"
    of the About window ("The lanes, routes, assets and country fills are drawn on a canvas and cannot be reached one
    by one ..."): keep? Default: added. (d) A page chosen with Enter in the Search takes the focus to its heading: should the Search keep
    the focus in its own field? A price result chosen the same way now takes the focus into the price explorer, as the
    "Price history" button of a page does, whether the explorer was closed or open on another series (a choice made
    without the owner in the fourteenth release): keep? Should the status line say something for a page
    opened with the keyboard whose heading did not take the focus (the focus is taken when the page arrives, within
    twenty seconds, unless it has moved), which today is silent? Is the colouring that follows a commodity choice allowed to stay silent (the
    alternative is one longer sentence that adds the colouring, its year and its source)? Default: the heading takes the focus, and the
    explorer will; silent; silent. (e) Is "seaborne lanes" acceptable in the status sentences and in the map's hidden
    description for every commodity, or should "seaborne" appear only when a commodity also has overland or pipeline
    flows? Is the ring inside the Prices drawer and the History bar, shown only when they are opened with the keyboard,
    acceptable as a visible change, or should the earlier behaviour (no ring) return? Default: always "seaborne"; the
    ring. (f) Can a person who uses a screen reader try the work? What to ask: whether the canvas description is read
    when the canvas takes the focus, whether the role "application" of the map should stay, how the chart paragraph and
    the hidden table read, whether "week of" and the status sentences are understood, and whether a screen reader's activation of a control reaches
    the page as a click (the status line counts such a click as an act; it was tried by script only). Default: nothing is
    claimed until then (METHODOLOGY section 17 says so). (g) **Search Console and Bing Webmaster Tools.** A search engine finds
    the sitemap only if somebody submits it, and a free account that only the owner can create is needed. Default: no
    account is assumed; the sitemap is published all the same and the root document's links carry the discovery.
    (h) **Text on the screen while the application starts** (the site's name and its sentences). Measured on a throttled
    connection (1.6 Mbit/s, 150 ms, a processor four times slower), the screen stays dark until about 2.8 s; with the
    text it would show from about 1.3 s (not 0.8 s: the half-second delay starts at the first paint) for about 1.5
    s and then change to the application; on a faster link (9 Mbit/s, 40 ms, a processor twice as slow) the
    application is up at about 0.8 s and the text would be seen for 16 to 100 ms in 4 of 6 runs (a flash) and never in 2.
    Default: not shown to a visitor who runs scripts; the same words are read with scripts off and by crawlers. To
    accept it: `INTRO_WHILE_LOADING = true` in `web/scripts/site-build.mjs`; the delay is one number in the same file.
    (i) **The map engine after the panels** was built and measured and is not kept: on a slow connection the first
    panel text comes 0.8 to 1.4 s sooner, but the map 0.9 to 1.5 s later (and, from the three starts other than the
    default, the country shapes and the asset files up to 0.9 s later). Is a panel about 1 s sooner worth a map 1 to 1.5 s
    later? Default: no, the map keeps its place; the code is kept and applies cleanly. Only a measure on the public site,
    over HTTP/2, can say whether the order of requests there changes the result. (j) **IMF PortWatch and the Baltic
    Exchange on the pages a search engine copies.** PortWatch figures: letting them in would put back the traffic of the
    passages, the impact and the PortWatch link of 5 events, and the sentence of the 17 passage pages that are not written
    (the credit "IMF PortWatch (IMF and University of Oxford), data adapted" and the statement that the weekly figures
    are the atlas's own averages would travel with each figure). Baltic Exchange facts: the owner's decision of 24
    November covers the site as it stood; on the pages they would be 90 route definitions, 59 parcels, the notes of 78 +
    11 + 1 routes, the cargo notes of 42 + 6 routes and 37 items on the vessel-class pages (counted when the pages were first
    built). Default: neither is printed. (k) **USGS and USDA figures on the pages.** The registry now quotes the USGS's
    sentence as this file recorded it on 25 November, and the pages print USGS figures (157 more figures on 24 commodity
    pages). The USGS's page could not be read by the atlas's tools on 2 December: would the owner open
    https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits in a browser and confirm that it
    says "USGS-authored or produced data and information are considered to be in the U.S. Public Domain.", that it asks
    that "proper credit be given", and that some material on its sites is not in the public domain? Until then the
    sentence stands on this file's record. The USDA's terms (see 36) are still unread: `usda-psd` stays held back, which
    leaves out 42 key figures and 210 rows on 14 commodity pages and prints 597 country lines by their name only. Default:
    USGS printed, USDA held back. (l) **The distance and the laden days of a route on the pages.** The routing network's
    licence reads "terms to be confirmed"; they are shown in the application and in the CSV and not printed on the pages.
    If the answer is yes, the registry text must be edited first. Default: not printed. (m) **Pages not written.** 17
    of the 30 passages, because the only sentence that remains names PortWatch; the vessel classes vlgc and mgc, which
    have no description the rule lets through; 37 of the 80 events (33 whose source's terms are in no registry entry,
    3 whose text names a source the rule leaves out, 1 whose title is over 80 characters); 16 of the 239 countries; and
    no page for the 740 assets, the lanes, the prices or the status board. Should a passage or a class with only a name and
    links be written? Should a country whose first five lines of every list were all held back (none today) be left out
    of the pages although a later line would pass? Default: left out. Should the four canal statements of vessel classes that read "No restriction applied by the
    Atlas rules" and have no page behind them be printed? Default: no page, nothing printed. (n) **The EIA's acknowledgement.**
    The EIA's sentence, quoted in the registry, says that a reuser "should use an acknowledgment, which includes the
    publication date, such as: "Source: U.S. Energy Information Administration (Oct 2008)."" The pages and the
    application print the year of the data ("U.S. Energy Information Administration · 2025": 541 lines on the pages at the
    first correction, 394 on the final build) and a closing line "Data: U.S. Energy Information Administration
    (Public domain)" on 168 pages at that time (the closing line of 140 pages names it on the final build); the publication date is not in the data files for most figures. The pages now print the date the EIA gives
    for its chokepoints page and its coal file (see (x)). Four other entries give a date of the EIA's in their own text
    or in the note printed with their figures (the brief on Russia, 24 July 2025; the drilling report, 13 May 2024; the
    exports by destination, 30 October 2026; a Today in Energy article, 5 December 2024) and could carry an
    acknowledgment built from it. Is the year enough for the other entries, or should the date be added where it
    exists? Default: the year. (o) **The first screen.** A scope line on the opening
    screen itself ("51 commodities · 301 freight routes · 30 chokepoints"): it adds a line to the compact block at 1440 px
    and has no room at 390 and 820. A "?" button in the top bar and a "?" key (a fifth button, and a second single-character
    shortcut that cannot be switched off). A visit counter (a third-party service and an account only the owner can
    create). The years of the flows and the dates of the prices in the About window's line of counts. Whether that
    line should say 301 routes, as the Search does, or leave out the five ended ones. Default: none of them; the scope is in
    the About window, in the Search's "Browse by kind" and in the page title and description; the report link exists.
    The hint sentences that exist stay (see 24). (p) **The map can be rotated and tilted, and a double-click over a country opens its page.** The atlas turns off
    dragging to rotate and the twist of two fingers, but two fingers dragged vertically still tilt the map (50 degrees
    seen) and Shift with the arrow keys rotates it by 15 degrees and tilts it by 10; "Reset view" returns a rotation to
    north on every layout and leaves a tilt; a double-click over a country opens its page as well as zooming. Keep the
    tilt, the Shift keys and the double-click as they are? Default: left as they are, and the Guide says so; to turn the
    tilt and the Shift keys off is three options of the map and a shorter Guide entry, and the double-click is one
    handler. (q) **Escape and the Tab order.** One Escape in a Controls dropdown used to close the dropdown and an open price
    explorer, and one Escape with the price board open closed the board and the explorer together; the Guide had stated
    both as they were, and a reviewer read them as defects. They were changed without the owner: the dropdown folds and
    the explorer stays, the board closes first and the focus returns to the "Price board" button. Keep? Default: as built;
    a "no" puts the earlier behaviour back (a small change in `web/src/App.tsx` and in the drawer's Escape handler)
    and the Guide's two sentences with it. In the fourteenth release the order became a Controls menu, the series
    picker, the Units window, the price board, the explorer, the page, History, and one Escape closes one of a page
    and an explorer that are both in the address (it closed both): keep? Default: as built. Should the first stop of
    the Tab order be both skip links or only "Skip to
    controls" as today? Default: as it is, and the Guide says so. (r) **The share cards.** The descriptions of the share cards say "An interactive map of
    who produces, ships and buys ..." while the page's description says "Raw-material trade and freight on one map ...":
    should they agree? Default: left as they are. (s) A row note of a country or commodity page that points to a
    place the static page does not have ("see the notes of the page", "method in the About window", "which each row's
    note gives") is trimmed on the page: keep it word for word, or answer the pointer another way? "(see the LNG page)"
    (43 country lines) and "(see the lithium page)" (one route) name pages that exist and stay. Default: trimmed, those
    two kept.
    (t) **A passage marker is the opener that Escape gives the focus back to, and a key holds good for twenty seconds.**
    The hook that remembers what opened a page had left out everything inside the map, so that a page opened from a
    marker ended on the page body, or on the control that had opened an earlier page. Is it right that Escape from a
    page opened on a chokepoint marker returns the focus to the marker? And is twenty seconds, the Search's own bound,
    the right time for an Enter or Space to count as a keyboard opening (it was 1.5 seconds, which a first lazy opening on
    a slow machine missed)? Default: yes to the marker and twenty seconds; "no" is one condition in
    `web/src/lib/focusOpeners.ts` and one constant in `web/src/lib/pageFocus.ts`. (u) **What the status line takes for an
    act, and "Reset view" on a tablet.** The line now speaks after a click that no press or key came before, after a move
    back or forward in the history and after an edited address; "Reset view" on a tablet returns a rotation to north.
    Keep? Default: yes, built; a "no" returns to the pointer and the keys, and the tablet's old behaviour (one word in
    `web/src/map/controller.ts`). (v) **The FAO's "year of last update".** The FAO's terms ask for a citation with the
    year of last update and do not say which date they mean. The pages take the Last-Modified header of the bulk file,
    read on 2 December 2026 (31 December 2025 for the crops file, 5 October 2026 for the fertiliser file) and recorded by
    the fetcher from the next download. Is that date acceptable, and is the day the fertiliser file was accessed
    (22 November 2026, inferred from the crops file's status entry, because the job downloads both in one run)
    acceptable? Default: yes; a "no" removes the FAO citations until another date is chosen. (w) **CEPII's date of last
    update.** CEPII refuses cloud runners, so the date of each new version of BACI (30 January 2026 for version 202601)
    is entered by hand in `pipeline/cache/source_editions.json`, and a new version has no citation until then. Acceptable,
    or should the monthly check of the version also read the "Last update" line of CEPII's page? Default: by hand.
    (x) **A date for the EIA's international data file.** The registry records only the day the atlas read it, which is
    not a publication date, so the pages print the publisher and the licence for it (127 pages went back to that).
    Should the job record the file's own Last-Modified date, so that it carries an acknowledgment again, or keep the
    publisher and the year of the data? Default: the publisher and the year. (y) **A retry of a view that failed to
    load.** After a new version is published the atlas says "This part of the atlas could not be loaded: the site's files
    have changed since this page was opened."; a second page of the same kind stays failed until the visitor reloads,
    because the browser keeps a failed import for the document. Should such a view retry its load (a hand-written loader
    with a fresh address)? Default: no, the statement tells the truth.

48. **The fourteenth release.** (a) **A scheduled monthly request to the IMF's data service for the four price
    series.** The IMF's terms of use "prohibit bulk download of information by automated technology without explicit
    permission" and require written permission for "copying or downloading IMF Content in any systematic way", and no
    page read defines either phrase. The owner was asked on 1 December 2026 whether one request a month, credited, is
    acceptable and has not answered; the owner's decision of 25 November 2026 on IMF PortWatch names that service and no
    other. Default: no scheduled request, no workflow line, no status or staleness entry; the four series (uranium,
    cobalt, palladium, molybdenum) are read by hand from a saved answer and read "late" from 15 December 2026 until a
    person reads a newer one. It holds back only the building of that job. A "yes" is written in "Decisions of the
    owner" and the job is built; if the answer is to ask the IMF first, the e-mail could also ask the unit of lithium
    metal and of rare-earth carbonate, whose descriptions in the IMF's code list name none. (b) **The prices that the
    IMF republishes.** The IMF's page says that for material not attributed to the IMF permission must be obtained
    from the third-party holder, and its documentation names the London Metal Exchange (cobalt, palladium, molybdenum)
    and Nuexco (uranium) among its sources. May the series stay drawn with the IMF's credit alone, and would a
    download ever be allowed? Default: drawn, with no file offered ("terms to be confirmed"); if the IMF's terms
    suffice, one sentence of the registry text goes and the CSV buttons come back. Should the source line of a chart
    carry the IMF's full credit line ("Source: International Monetary Fund, Primary Commodity Price System (PCPS),
    <link>") where it now names the dataset only (the full line is in the About window)? Default: as it is. (c) **The
    free BLS key, and the refused steel index.** The one keyless request for the BLS's monthly index of steel mill
    products, made on 2 December 2026 at 09:37 UTC, was refused (the BLS answered that the daily threshold of requests
    had been reached; the request carried no key), so steel has five annual values and no monthly series. A free key,
    which only the owner can create, may bring more years for this index and for the freight index (question 1);
    whether it does has not been tested. Default: no key; the keyless service is asked once more at a later hour. (d)
    **The name and the kind of the metallurgical coal series.** It is "Metallurgical coal, US export unit value" and
    the atlas calls it a unit value ("not a market price") by its own reading, because the one sentence the EIA gives
    says that its average price "is based on the free alongside ship (f.a.s) value" and does not say "divided by a
    quantity". Accept, or show it with the EIA's words only ("average price", "Export price")? Default: unit value,
    with the EIA's title quoted in the basis; a "no" changes the kind in the builder's table, one row of the words and
    the name. (e) **The four more EIA daily series** (US Gulf Coast gasoline and ultra-low sulphur diesel, Los Angeles
    RBOB gasoline and CARB diesel): does the decision of 25 November (keep the eight series, credited to the EIA with
    Refinitiv named, no download) extend to them? Default: yes, built as such. If not, four entries and their files
    go. (f) **The new visible controls of the price explorer** (a "Units" button and its window with a "Unit" and a
    "Currency" section, the "Log scale" and "12-month average" switches, the unit written on each axis, the base date
    on the "Index to 100" line), **the closed fold "Seasonal pattern" and the tile "Volatility".** Default: built,
    with titles that are statements; the fold and the tile are the first to drop (each is one file or block, listed in
    the choices). (g) **The third toolbar row of the daily EIA series at 1440 px** (the plot is 18 of 90 px shorter
    because the Units button takes the room the range buttons had): accept, or put the Units button in the switch row,
    which needs the visual order to differ from the tab order or the page order to change? Default: as built. (h)
    **The Units button while "Real prices" is on:** grey, with one title, as built, or open with both sections
    disabled? Default: grey. (i) **The barrels per tonne.** 7.33 for Brent, WTI, Dubai and the crude average and 11.60
    for propane are ratios of United States data, labelled "Atlas conversion, assumption" and printed with two digits.
    Wikipedia's article "Barrel (unit)" says one tonne of crude oil "might occupy 6.5 barrels", which names no crude
    and is 11.3% below 7.33: should 6.5 replace 7.33 for Brent, WTI and Dubai (your rule of 22 November prefers a
    sourced figure to an estimate)? Is "Atlas conversion" the right word, or "Atlas estimate"? Default: keep 7.33;
    "Atlas conversion". (j) **The USDA's terms for the bushel weights.** The terms of the Economic Research Service's
    handbook were not read (its page defers to usda.gov, whose robots file answered 403) and `NOTICE.md` says that the
    USDA's publications are public domain: should that line be reworded, and should the Units window print the second
    page of the bushel convention (Wikipedia, "Bushel")? Default: neither. (k) **More currencies, or a daily
    conversion.** The Canadian dollar, the Korean won and the Indonesian rupiah come after the six in the count of the
    atlas's own commodity tables (9, 8 and 7, counted on 1 December 2026); the pound sterling is among the three
    largest twice as importer and twice as exporter. Each is about 2 kB of data. A daily or annual series is not
    converted, because a monthly average rate applied to a daily price is wrong by the day's move; a daily rate would
    be about 50 kB a currency and a new weekly request. Default: none of them. (l) **Names and labels.** Four
    key-figure labels run to four lines at 390 px (molybdenum, the steel index, graphite flake, sulphur): shorten the
    four names? The group of the USGS's ammonia series, which also holds the coal unit value, keeps its id `ammonia`:
    give it a neutral id? Should the About window get an item for the steel index? Defaults: no, no, no. (m) **Where a
    price is quoted.** At 390 px a click on "Quoted at <place>" opens the asset page under the explorer, which stays
    open and covers it: close the explorer first? Should a new asset type hold the pricing points (Henry Hub,
    Bangkok), which the series' definitions name and the atlas has no asset for? Defaults: no, no. (n) **A monthly
    series drawn with a gap.** The chart used to join a monthly series across a missing month with a straight line (a
    diagonal from January to July 2008 for Thai 25% rice); it now breaks, as a daily series does, which also changes
    the Vietnamese 5% rice and sunflower oil. Accept? Should the CSV of a series with missing months list them as
    empty cells, or carry a column with the series' basis (today it has neither, for any series)? Defaults: accepted;
    the CSV as it is. (o) **References that no page settled.** ACER's EU LNG assessment (its legal notice both forbids
    and allows republication), Alberta's Western Canadian Select (its disclaimer allows copying for non-commercial
    use, against the atlas's CC BY 4.0 for its own derived figures) and the third-party series of the Resources and
    Energy Quarterly (premium hard coking coal, uranium industry spot, lithium): none is shown, and the methodology
    says what each page said. Should the owner write to any of them? Not built, with no default needed: a folded
    section "Other published references"; a century of annual unit values (the datasets could not be read by a script;
    the methodology says what a hand download would give). (p) **The reminder on the BLS's older years.** The test
    that fails once the BLS has returned every older year of the freight index (five texts then have to be rewritten)
    now only warns in the checks of a scheduled update and fails everywhere else. Should it stay so, or warn
    everywhere? Default: as it is. (q) **The monthly reading of the ECB's file by the weekly job.** The weekly prices
    job now reads one file of the European Central Bank, `eurofxref-hist.zip` (644 kB), once a month as a rule: at the
    first run after a month ends, and again at each later run while the file holds no rate of the new month, at least
    five seconds after another request to that host (the crawl delay of its robots file, which does not close the
    path), in two attempts of at most two minutes. The ECB's copyright page allows free use with the ECB cited and a
    modification stated. May the job read it on a schedule? Default: yes, as built; a "no" makes the reading a task
    done by hand (`fx.py --from-zip`), and a currency then ends at the last month read.

49. **The fifteenth release.** (a) **UN Comtrade's licence agreement and India's series: what remains to confirm.** The owner read
    UN Comtrade's licence agreement and the United Nations' terms of use in person on 3 December 2026, with a free account,
    handed both over as files, and decided that no written permission is asked from UN Comtrade (see "Decisions of the owner").
    The licence agreement (read on 3 December 2026) prohibits "any copying, automated browsing or downloading, redistribution, publication, or commercial
    exploitation" of UN Comtrade's material "without the prior written permission of the United Nations"; the United Nations'
    general terms of use grant only "personal, non-commercial use, without any right to resell or redistribute them or to compile
    or create derivative works therefrom"; UN Comtrade's own policy page on use and re-dissemination says that permission is not
    required for a free-of-charge data visualisation application and for limited amounts of data in a few tables and graphs,
    credited "Source: UN Comtrade.". India's monthly series (a chart and a short table, the atlas's sums only, no download,
    nothing scheduled) are published on the atlas's reading of the policy page, which neither the agreement nor the terms of
    use grants, and the owner did not ask for their withdrawal when told. What remains is that reading: that the policy page
    governs and that the series are "limited amounts". Does the owner confirm it? Default: kept, with "terms to be confirmed";
    revisit only if UN Comtrade answers or the policy page changes. A "no" withdraws India's five reporters and 61
    series (the other two sources do not depend on them), and the few yearly figures of the tin page, published since an
    earlier release on the same reading, would be the next question. (b) **The US Census Bureau's terms for a monthly series.**
    The statement for users who create their own estimates and the open-government page, both read on 1 December 2026, are
    the only pages that bear on the trade files; no page of the foreign-trade section names a licence and its question-and-
    answer site could not be reached. The atlas reads the statement as concerning its own monthly sums, cites the Bureau as the
    source of the original data only, and offers no download (question 27 stands for the monthly series as far as this reading goes: is it acceptable, and should the Bureau be asked
    in writing?). Default: kept, with "terms to be confirmed". May the
    fixture of 156 records of the Bureau's own file stay in the tests, since the terms for republishing its records are not
    settled? Default: yes, as `NOTICE.md` says. (c) **Eurostat's exception for data of other countries.** Eurostat's copyright
    page lists among its exceptions to free reuse "Data for countries other than" the Member States of the European Union and of
    the European Free Trade Association and the official acceding and candidate countries, with the United States, Japan and
    China as examples; the atlas reads it as concerning those countries' own statistics, not the declarations of member states
    in which they are the partner, and reads Austria's exception as concerning eight-digit codes and selling. Is that reading
    acceptable? (The owner decided on 3 December 2026 that the repository keeps Eurostat's answers as received, with the source
    mentioned; that is not the question.) Default: yes. A "no" to the reading stops the Eurostat layer. (d) **Brazil's monthly exports.** The ministry's page puts its
    site's content under a Creative Commons licence that forbids derivatives and says nothing on whether a sum of rows or a
    conversion of kilograms to tonnes is one. May the atlas show monthly tonnes by destination derived from Comex Stat? Default:
    not used. If the answer is "unchanged cells only", a table of Brazil's own rows with no sum and no conversion would need
    its own work. (e) **Corn from the United States to Mexico.** The Bureau's file gives about 24.9 Mt for 2024 against
    7.77 Mt in CEPII BACI, whose lane note says "56% below 2023": should the BACI figure be corrected by the rule used for
    liquefied petroleum gas from the United States to Mexico in the seventh release (a choice made without the owner)? Default: the BACI figure is untouched; the monthly block shows both and the
    methodology names the pair. (f) **The volume series of the United States.** Crude oil and LNG are published as Atlas estimates
    (crude oil at 7.33 barrels per tonne, the atlas's median ratio of two EIA series of the United States' production, LNG at the density of the Bureau's own vessel rows of each month, two significant
    digits; two LNG months give a density of 417.1 and 410.7 kg per cubic metre, a little under the 420 the design expected).
    Liquefied petroleum gas is read and not shown, because one code has too few vessel rows to give a density in 18 of 21 months
    and a series with a figure in 3 months would say "no quantity recorded" where the Bureau recorded a volume. Are both acceptable,
    and the word "Atlas estimate" for a figure converted at a constant factor, where the commodity pages say "Atlas
    conversion"? Default: as built. A "no" to the exclusion adds LPG to `PUBLISHED_VOLUME_GROUPS` and removes its reason; a "no" to
    the word changes one word of the builder. (g) **The potash of the United States.** Domestic exports only are added, so the
    2024 base falls from 4,434.1 kt to 104.1 kt, below the band, and two lane series lose months (potash from China 33 to 25,
    monoammonium phosphate from Australia 17 to 15). Default: built as such; the foreign exports are totalled apart in the meta
    of each file. (h) **The data guard and a source that withdraws months.** Should the guard accept by itself a reporter whose
    series come back shorter, or a group that loses every series of one source, instead of making the step set its reading
    aside and open "Data update failing: build-customs-monthly"? Default: no, a person looks. (i) **The freshness tab.** Should it print "reading
    set aside" for a customs source whose build failed, from the source's `set_aside` (a change of the page, with its test)?
    Default: not printed; the words are in the status file and the log. (j) **How the page words a figure.** For an estimate
    (the United States' crude oil and LNG) a sum with no month reads "no figure" and not "none recorded", because a month of a
    converted volume can lack a density where the Bureau gave a quantity; a change is shown as a plain percentage even when one
    window has fewer than twelve months (the counts are visible under the two sums); India's shares of estimated weight are in
    the dagger's hover text and its text for a screen reader in the table, and in a visible line on the lane page; the table has no
    base-year column below 480 px, hence neither the double dagger nor its footnote, while the lane page prints the sentence at
    every width; the About list of limits types the year 2024 (a test compares it with the monthly files' `base`; the alternative
    is to print it from the data); the link of the UN Comtrade source line is the registry's address, which is the interface's
    (the alternative is a separate registry field for a link to the site). Defaults: as built. (k) **Keyboard and size on a phone.**
    After Enter on a country name inside the blocks, and after Back, the focus is on the page body, as for the ranked rows; should
    it change on the whole site? The partner and reporter name buttons are about 15 px high on a phone (section 17 of the
    methodology has no size rule): leave them or give them more height? Should the shared fold button carry `aria-controls`
    (site-wide)? Defaults: as built, as built, no. (l) **The Census Bureau's backlog and the first monthly reading.** The Bureau
    posts the files of the year again with each release and a run reads four files of each flow, so the list of months that say
    "figures of the file read on <date>" does not clear; more downloads (six would take 16 to 25 of the 30 minutes and would not
    clear it either) or a second reading a month are the alternatives. The monthly step ran for the first time on a
    machine of GitHub on 4 December 2026, started by hand: 5 minutes 31 seconds, Eurostat's 60 codes read, and no file
    of the Bureau newer than those read, so none downloaded. A run that downloads files of the Bureau has not been seen
    on a machine of GitHub; the first scheduled run is that of 15 December 2026. Default: four, one reading a month, and
    a person reads `customs-comext`, `customs-census` and `build-customs-monthly` in `data/_status/updates.json` after
    the first scheduled run, as was done after this one. (m) **The table of import codes.** Refresh
    `pipeline/cache/census_hts.csv`
    from a current import file once the files of the other months are on disk (it lacks four codes of the newest files)?
    Default: not refreshed. (n) **Reporters whose records hold a zero quantity** are described by kind, not by name, in the
    documents (names go stale with the next reading). Default: by kind. (o) **What the layer leaves out, on purpose.** A CSV of
    the monthly series (the atlas's own rule on terms: no download of a figure whose terms are not settled), a column "latest 12 months" in
    the lane table, a mark on lanes that "broke" in 2025 and 2026 (an editorial act), an entry for the block in the coverage
    table, a layer on the map, a second cron date, and the lanes to China, Japan, Korea, Canada, Australia and Argentina (nothing
    keyless reaches them, or an account is needed). Default: none of them. A "yes" to any is a piece of work of its own.
    (p) **The tracked tin file.** It keeps, for each year read, China's declared total and the figures of Myanmar and of the five
    largest origins, in tonnes and US dollars, as UN Comtrade's public preview gives them; the tin page prints a few of them
    (older than this release; the documents now say what the file keeps). Keep it as it is, trim it to what the page prints, or
    withdraw it? Default: kept. A "no" to the use removes the figures from the tin page. (q) **One crude oil density, or the
    density of the Bureau's vessel rows.** The United States' crude oil exports are converted at 7.33 barrels per tonne, the
    atlas's median ratio of two EIA series of the country's production of 1980 to 1999; on the Bureau's file for September 2026 the
    records wholly by vessel give 7.71 barrels per tonne, which puts the atlas's estimate of that month 5.2 % above their
    weight. Keep one density on the whole site, or convert the monthly exports with the density of the vessel rows of each month
    (two of the three codes have too few such rows, so some months would have no figure)? Default: one density, said plainly in
    the note and the methodology. (r) **The phone layout.** Below 480 px the commodity table has no base-year column, hence
    neither the double dagger nor its footnote, while the lane page prints the sentence at every width. Keep the layout, or keep
    the column on a phone at the cost of the width? Default: no column below 480 px. (s) **The ceiling on a monthly file.** The
    validator refuses a monthly file over 250,000 bytes, about nine times the largest file on 4 December 2026 (27,784 bytes);
    at the growth of a month the file stays under it for more than twenty years. Is that the size wanted, or a tighter one?
    Default: 250,000. (t) **The exports of goods of foreign origin under 1 %.** The page says what the United States' exports
    leave out only for the four groups in which those goods reach 1 % of the Bureau's exports of the base year (potash,
    monoammonium phosphate, crude oil, direct reduced iron), and the validator refuses the field for a smaller share. Should it
    be said for a smaller share too (every other group is under 0.5 %)? Default: no. (u) **The header of the Bureau's base-year
    file.** The file of December 2024 has no saved `Last-Modified` header beside it (it was downloaded on 24 November and read
    again from disk on 3 December), so the posting date in the meta cannot be compared with a saved header. Should a later reading save the header
    beside the file, so that the date can be checked? Default: no change now. (v) **The bloc's table and the
    origins under 1 kt.** The table of the Union's origins lists an origin only from 1 kt over the whole window, and the commodity
    page does not say so (the methodology and the Guide's entry of the commodity table do). Should the page say it?
    Default: no. (w) **The unit of the sentence on the foreign exports.** The sentence prints its two totals in the file's unit, so
    4.33 Mt and 0.10 Mt for potash, where the first design of the page had 4,330 kt and 104 kt. Keep the file's unit, or print kt for
    this sentence (two units for one group on one page)? Default: the file's unit.
    (x) **The raw error of a failed run and the rule of the published texts.** The rule that keeps repository paths and code
    names out of the published texts does not read the raw error that the status file keeps for a failed run (`last_error`), which
    names a script and a file on purpose for the person who maintains the atlas; the site never prints it (a choice made
    without the owner, listed with the others). Should the rule read it after all? Then every job would have to record a failure
    in plain words instead of the checker's own line, or a person would have to edit the status file after each refused build
    before the site could be republished. Default built: the rule does not read it. A related point: the same raw text is the
    `note` of each failed line of the log (`data/_status/log.jsonl`), which no rule has read since the first release; no secret was
    found in such a text. Keep the log as it is, or have the same rule read it? Default: as it is.
    (y) **The late day of the two customs sources.** The freshness table and the weekly check call Eurostat's and the Census
    Bureau's rows late from 00:00 UTC of the 18th of the fourth and of the third month after the latest month, which is 49 hours
    43 minutes after the scheduled start of the monthly job. The fifteenth release had built the 17th, two days after the day of
    the reading; GitHub then started the scheduled jobs of the week of 30 November 2026 up to 24 hours 53 minutes late, more
    than the 20 hours 58 minutes that the 17th left a job that runs to its limit, and the sixteenth release moved the day to the
    18th, without the owner. Is a margin of three days from the 15th wanted, or two (the 17th), or one (the 16th, which makes
    the page say "A newer month should have been published by now." from midnight until the publication, every month for the
    Census Bureau's row), or none? Default built: the 18th.
    (z) **The title of the fold.** "Latest months, as declared" stands over the tables of the United States' crude oil and LNG
    exports, which are Atlas estimates; each table's own label, header and notes say so. Keep one title for the whole page, or
    a title without "as declared" for a page that holds an estimate? Default: one title.
    (aa) **The header of a table of estimates.** "2024, same source" takes three lines in its column at desktop width. Other
    words (which the Guide, `METHODOLOGY.md` and their tests pin) or the layout as it is? Default: as it is.
    (ab) **The Legend on a phone.** On a phone the Legend is closed on load, as on the published site; the rule "Controls and
    Legend open on load" is applied where there is room for them. Confirm? Default: as built.
    (ac) **The product label.** A lane page and a commodity page can name one product differently ("Potash" and "Potassium
    chloride"), which is older than this release. Settle one name in the wording pass of a later release? Default: no change now.
    (ad) **The Guide's opening for the commodity table.** It says "a table of the largest partners of the bloc" for every
    reporter, while a file of the United States or of India carries each lane partner and the twelve largest of the last twelve
    months, and only the bloc's list has the least total of 1 kt. Reword the opening for the reporters other than the bloc? Default: as
    it is (the entry says the rule of the bloc's list where it applies).
    (ae) **The size of the site's script.** The scripts of the production build, the map library apart, measure 729 kB at
    the nineteenth release, of a budget of 800 kB (raised from 700 kB with the eighteenth release): the margin is 71 kB, and
    the releases that add to the scripts will use it (a lighter component, or a larger budget, when it is gone). Default:
    the budget as it is.

50. **The eighteenth release.** (a) **Canada's oil reserves.** The oil table leaves Canada out because OPEC's column leaves
    out oil sands; the column gives 4.3 Gbbl for it. Should Canada be listed and coloured from another column of another
    publisher (one row, with its own year and terms)? Default: left out, as built. (b) **A CSV file and a tile for the two
    reserves tables.** The two registry entries end "(terms to be confirmed)": the terms of OPEC's bulletin and of the EIA's
    table of reserves were not read, and nobody is asked. So neither table has a download and the static pages print no
    tile. Would the owner read those terms in a browser, as was done for the BLS, so that either can be offered? Default:
    none. (c) **The year of the gas table.** The column is headed 2021 while the article's reference for it was retrieved on
    17 January 2019; the table says 2021. Keep the heading's year, or say the year of the retrieval beside it? Default:
    2021. (d) **The grouping of clean products.** Is the atlas's grouping (gasoline, jet fuel and kerosene, and gas oil and
    diesel as clean; fuel oil as dirty; LPG, other products and naphtha in neither) acceptable as its own, since no source
    defines it, with the share taken against fuel oil only and said so under the table? Default: as built. (e) **A figure of
    zero or less in an EIA series.** The table treats it as no figure (the EIA's kerosene series for Germany is slightly
    negative in 2025, so Germany's jet fuel and kerosene figure is the jet fuel series alone). Keep that, or show a negative
    figure as the EIA gives it? Default: no figure.
51. **The nineteenth release.** (a) **The AMS privacy sentence and the inspections.** Does the sentence cover the yearly
    files of the Federal Grain Inspection Service? The atlas reads it so (and says that no page confirms it), shows sums
    only and offers no download. A reply from the publisher, if the owner chooses to ask, would settle it. Default: as
    built. (b) **A fuller set of the study groups' figures.** May the atlas show more rows of each press release, not only
    the 7 now shown? They stand on the groups' sentence that allows reasonable extracts to be quoted for comment; a fuller
    set would need the owner's reading of that sentence. Default: 7. (c) **Guadeloupe, Martinique and French Guiana.** They
    have weight in the Census Bureau's file but no entry in the atlas's country list. Should they be listed as places of
    their own, or stay in "all destinations" only? Default: left out of the destination lists. (d) **The Suez Canal
    Authority's pages.** Its site refused the atlas's requests on 8 December 2026. The atlas does not ask again a site that
    refused it. Should the owner save the Authority's circulars page in a browser and hand it over, as was done for
    other pages that refused the atlas, or does the block stay as two links? Default: two links. (e) **The EIA's
    international file.** As the EIA served it on 20 December 2026 (its data file is dated 18 December), it lacks the
    production of refined petroleum products and of LPG by country, the series of two production tables that are both of
    2014. Should the atlas wait for the EIA to restore them (the pages keep the edition of 19 November 2026 and an issue is
    expected to stay open), read the new file and keep the two production tables at their last year with a note, or remove
    the two tables? Default: wait.
52. The choices listed above, each reversible.

## Update jobs

- Prices (World Bank, twelve EIA daily series read through the EIA's programmatic interface, the three freight
  indicators, and, when a new month is due, the ECB's reference rates, read last): Wednesdays at 21:43 UTC, after
  the EIA's weekly release, with a retry on
  Thursdays at 09:43 UTC; then, in a step of its own, the weekly export grain inspections of the USDA's
  Federal Grain Inspection Service (the listing page, and a year's file only when its "last updated" text
  changed; a refusal keeps the caches and is a failure of that source only). The IMF's four series, the USGS's
  steel index, the EIA's metallurgical coal unit value and the table of units are read by hand: no job reads
  them. PortWatch: Wednesdays at 19:17 UTC. Yearly sources (the file of the EIA's international series is no longer
  asked for) and the check of the CEPII BACI version: the 15th of each month at 22:17 UTC, followed by a step that
  reads Eurostat's monthly customs statistics and the US Census Bureau's monthly export and import files and rebuilds
  the monthly lane files
  (it reads for at most 30 minutes inside a limit of 40, ends with success whatever happens, checks its lane files with the
  validator and the data guard, and puts its two caches, their meta files and the lane files back when its build fails, when
  the guard refuses the files or when it is stopped by a signal; the freshness table calls these two sources late only from the 18th, three days after the
  day of the reading). India's monthly imports from UN Comtrade are read by hand: no job reads them. Each job also writes the "What
  changed" digest and its Atom feed.
- Data freshness check: Mondays at 13:37 UTC (a monthly series that the weekly job reads is late from the 25th of
  the second month after its latest month). It also opens an issue once the two reserves lists read by hand were
  read more than 396 days ago. Watcher of the yearly pages read by hand: the 3rd of each month (the
  two pages of the EIA's web site on its list are not asked).
- The three update jobs share one queue and commit only the paths they write; the checks run before each
  publication; a data job always ends green.
- Signals, all as GitHub issues, never an e-mail from a failed run of a data job: "Data update failing: <source>"
  (after one, two or three runs according to the source), "Data update discarded by the data checks", "Data
  update not pushed", "Site not republished: a check failed", "Data stale: <source>", "Watcher failing:
  <workflow>", "New release available: <source>". A push to `main` whose checks or deployment fail is red and
  GitHub e-mails the person who pushed, as for any repository.
- A run whose update is dropped as a whole, refused by the data checks or not pushed, is counted apart: it does not
  count towards a source's failures, and the issue of a dropped update is closed once no source is still recorded as
  dropped. FAOSTAT and the World Nuclear Association's pages, read about every 80 days, are read again at the next
  monthly run while their record carries a failure.
- `docs/UPDATING.md` describes each job, the monthly customs step and what to look at when its build fails, the yearly refresh of
  CEPII BACI by hand, and what to look at.
- If `main` is ever protected, GitHub Actions must be allowed to push to it.
