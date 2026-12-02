# Commodity Flows Atlas: progress

_Last updated: 2026-12-02, after the twelfth release of audit fixes_

Live site: https://nathancouturier.github.io/commodity-flows-atlas/

## Where the project stands

The atlas was built, reviewed with the owner (interface), then audited in full on 22 November 2026.
The audit lists 344 points: 144 corrections, 122 completions and 78 additions. They are being
fixed in waves, the most important and most visible first. Every package of work is implemented,
checked by its implementer, reviewed by an independent reviewer and corrected before it is
released. This file is updated at each release.

| Wave | Scope | Status |
|---|---|---|
| 1 | Visible defects of the site and quick data fixes | done, released on 22 November |
| 2 | Trade-flow engine: sea or land rule, lane selection, typical ports, routing, chokepoint shares, Route finder | done, released on 23 November |
| 3 | Wrong figures per commodity (gas, LNG, copper, precious metals, lithium, nickel, steel, fertilisers, cocoa) | corrections done, released on 23 November; the points that needed a new source (LPG from the United States to Mexico, tin ores from Myanmar, the steel and LNG cross-checks, metallurgical coal by pair of countries) in the seventh release, on 25 November. Left: the lanes and route shares of metallurgical coal, thermal coal by destination |
| 4 | Data already downloaded and unused | done, released on 23 November in the third and fourth releases. Left: cocoa and coffee product tables (the customs groups exist now), proved oil and gas reserves and refining capacity (not in the EIA file on disk), metals history before 2024 |
| 5 | Hand-curated layers | infrastructure, events (23 November); Baltic benchmark routes, vessel classes, ports and terminals, companies (fifth release, 24 November). Left: a page per index, refineries, pipelines, fields and processing plants still a sample, a page per company |
| 6 | Additions | search, lists by kind, CSV downloads, copy link and citation (fourth release); two long freight indicators and the freight series under its own name (fifth release). 12 commodity pages and 29 customs groups with sea lanes from data on disk (sixth release). A release number with release notes, a way to report an error, a coverage table of the commodity pages, a voyage calculator on the route pages and port facts from the World Port Index (eighth release, 25 November). Weekly traffic per port from IMF PortWatch, loaded little by little and slowly as the owner decided on 25 November, shown on the port pages and read each week by the PortWatch job (ninth release, 25 November). A page on the state of the freight market, as far as free and republishable data go (tenth release, 26 November). Left: freight rates in USD per tonne (for none of the sources it has read has the atlas established that the rates may be republished), forecasts, the other commodities the audit names (cement, petroleum coke, salt, wood, methanol, palm kernel and coconut oils, critical minerals) |
| 7 | The map and the screens it is read on | names on the map (countries, seas, ports and assets), the whole trading world on a phone's first view, a "Reset view" button, a scale bar, particles on both sides of the Pacific, the system's reduced-motion setting followed by the camera, a notice on the boundaries the map draws, a layout for tablets, a dash pattern per vessel class on the freight routes and other cues that do not rest on colour (eleventh release, 1 December). Left: the disputed areas are not drawn in any way of their own, a globe or a view centred on the Pacific, what the owner decides on the questions the release raises |
| all | Update jobs, validator, tests before publication, documentation | fifth release: no silent failure, a staleness check, one writer at a time, a before-and-after guard, the checks run before every publication, 1,077 unit tests; 1,403 unit tests and 50 web tests at the sixth release, 1,562 and 75 at the seventh, 1,899 and 138 at the eighth, 2,018 and 165 at the ninth, 2,121 and 207 at the tenth, 2,252 and 410 at the eleventh, 2,446 and 504 at the twelfth, which all pass without the raw downloads, as on GitHub. The checks ran on GitHub for the first time when the fifth release was pushed (all green, about three minutes, then build and deployment). The two weekly update jobs ran on GitHub in their new form for the first time on 25 November 2026 and ended green; they were started by hand, because GitHub had not started the scheduled run an hour after its time (see the ninth release). GitHub then started both scheduled runs by itself, about seven and six hours after their times, in the night of 25 to 26 November; both ended green (see the tenth release). Every figure of the lane, route, vessel-class and passage pages shows its source and its year, guarded by a scan of the views and a check of the rendered pages (twelfth release, 2 December) |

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
  wider halo. An ocean name or a name of the largest class of countries is left out, not cut, when it would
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
  Controls button, closing it gives them back unless the visitor had folded them himself, and the fold is decided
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
  request's header, as the SEC asks of automated tools: the owner agreed on 24 November that his address goes to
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
- The checks send no request to GitHub. The owner tried the button himself on 25 November 2026 and reports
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
    boxed cargoes), 14 with a standard vessel, each with the world fleet of its ship type.
  - 301 routes: 90 Baltic benchmarks (85 active, 5 ended) with their definition, 43 heavy
    non-benchmark routes written by hand and 168 Atlas corridors generated from customs pairs. 255 have
    a corridor share of seaborne trade and 261 a 2005 to 2024 volume history; the others say why.
  - 71 customs groups with seaborne lanes on real sea routes: 3,735 main lanes, 57 mixed lanes,
    572 history-only lanes; a table of 36,072 recorded pairs (25,923 by sea, 2,725 through a transit
    port, 108 mixed, 7,316 overland). Two ports up a river (Rouen, Bremen) carry a river leg.
  - Metallurgical coal by pair of countries from the exporters' own statistics (Queensland and the United
    States, 63 flows of 2024), beside the customs flows of all coal.
  - A route finder for every recorded pair, and a voyage calculator on the 259 routes that are laden voyages
    (freight that covers a typed hire, time-charter equivalent of a typed freight; no rate is printed).
  - 30 chokepoint pages: the 28 passages counted by IMF PortWatch (weekly series since 2019,
    vessels and estimated cargo tonnes), plus the Singapore Strait and Cape Horn; 20 of them carry
    Atlas estimates of the cargo that has to cross or may cross (967 estimates), compared with
    IMF PortWatch's volume once per ship type; a status board of all passages.
  - 80 disruption events from 2008 to 2026, each text read against the pages it cites, linked to
    commodities, countries and assets, and three alert banners whose severity and lists follow the
    data.
  - 31 shipping companies by segment.
- **51 commodities**: production and reserves (USGS, EIA), agriculture (USDA PSD, FAOSTAT), trade
  and flows (CEPII BACI 2024), every country in every table, series by country and year, monthly
  energy series, crop balances, metals consumption estimates, 435 company entries (120 with a dated figure).
  Energy (7): Crude oil, Refined products, LNG, Natural gas, LPG, Thermal coal, Uranium.
  Metals and minerals (23): Iron ore, Metallurgical coal, Steel, Ferrous scrap, Pig iron & DRI, Copper,
  Aluminium, Bauxite & alumina, Nickel, Zinc, Lead, Tin, Lithium, Cobalt, Rare earths, Manganese, Chromium,
  Ferro-alloys, Molybdenum, Graphite, Gold, Silver, Platinum group metals.
  Agriculture and fertilisers (21): Wheat, Corn, Barley, Sorghum, Soybeans, Soybean meal, Soybean oil, Rice,
  Pulses, Sugar, Coffee, Cocoa, Cotton, Palm oil, Sunflower, Rapeseed & canola, Potash, Phosphate, Urea &
  nitrogen, Sulphur, NPK fertilisers.
- **657 infrastructure assets**: 190 ports, 175 mines, 108 LNG terminals, 68 refineries, 44 smelters,
  39 fields, 31 pipelines, 2 storage hubs. 138 ports carry the facts of their World Port Index entry (depths,
  maximum vessel, harbour, tide, pilotage) beside the limits of the page they cite, and 163 ports their weekly
  traffic as IMF PortWatch counts it (port calls and estimated tonnes by ship type since 2019, read each week).
- **Country pages** for 239 countries and territories and for the European Union (227 with figures).
- **Prices**: 154 series (World Bank monthly since 1960, annual averages and annual real prices, World
  Bank price indices, EIA daily, USGS annual, three freight indicators), a price board, lookup by date.
- **Search** over every kind of page, companies included, with trade names and abbreviations; CSV
  downloads with source and licence on each row, copy link and copy citation.
- **History**: a 2005 to 2024 timeline of flows, with events to 2026.
- **65 registered third-party sources**: every figure shown comes from one that is free to read, and two of
  them (the Shanghai Shipping Exchange, the USDA Agricultural Marketing Service) are only linked, with no value
  shown; plus the atlas's own entry for its estimates and conversions.
- **A release number and release notes** in the About window, a "Report an error" button on every page, and
  a "Quality" tab that shows which blocks each commodity page holds (362 of the 448 that apply).
- **The map**: names of 239 countries, of 68 oceans, seas, bays and gulfs and, from zoom 4.2, of the 626 point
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
- Three visual style proposals were sent as images; the site style is unchanged until one is chosen.
- 24 November 2026:
  - **Baltic Exchange.** The facts are kept as they are (route definitions, index weights, status and standard
    vessels stated in the atlas's own words, each with a link, no index value), with attribution and without
    asking the Baltic Exchange for written consent. The owner was told that the site and the repository are
    public today.
  - **Alerts.** Issues are enabled on the repository and the owner watches it, so a failing update reaches him
    as an issue.
  - **BLS.** The owner opened the BLS copyright page in a browser and reports "Public Domain: Citation
    Requested", the terms the registry already quoted from FRED's page of the series. A free BLS key is created
    only if the keyless quota fails on GitHub: it did not on 25 November 2026 (the BLS answered the job without
    a key), so none is asked for now.
  - **SEC EDGAR.** The owner accepts that a contact address is sent to the SEC, and to nobody else, when its
    filings are read. He set it himself as an environment variable (`SEC_CONTACT_EMAIL`) that the reading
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
  - **Two choices put to him.** Asked whether the voyage calculator may start from the speed and fuel of the
    Baltic standard vessels, and whether the port series that read very low (Odesa, Kharg Island) should stay
    on the pages, the owner answered with a question: why would they not be kept? He was then given the reasons
    against (the Baltic Exchange's terms restrict the reuse of its content; a visitor may take a low count for
    the port's real traffic) with the recommendation to keep both, and has not asked for a change since. Both
    stay as they are, with PortWatch's own warning under every series, and both stay listed among the choices
    to confirm.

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
     indexation) were removed; cobalt opens on the United States spot price of the USGS; a series the publisher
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
   - Ports are drawn at every zoom like every other asset: with 190 of them the world view is crowded,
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
   - **White country names over a colouring**, with a wider halo.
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

## Known limits

- Baltic Exchange index values are proprietary and are not shown.
- **GitHub starts the scheduled runs of this repository hours late.** The two weekly jobs of Wednesday 25
  November 2026 were started by GitHub about seven and six hours after their times (02:11 and 03:46 UTC on the
  26th, for 19:17 and 21:43 UTC), and ended green; nothing says that the delay will be the same every week.
  GitHub's documentation says that scheduled runs can be delayed at busy times and that some may be dropped: a
  week in which a run is dropped is caught by the freshness check (Monday, 13:37 UTC, itself scheduled, so late
  too) and can be started by hand. The yearly job (the 15th of the month) and the step of the freight market
  digest have not run on GitHub yet; they were tested with simulated repositories, a mocked GitHub and a fresh
  clone under Python 3.12.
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
  job has not run on GitHub.
- Freight market digest: a digest dated after one weekly file fails the checks by design (a weekly file that
  lost its last week, which the table kept between runs makes very unlikely).
- **Yearly PortWatch volumes.** The weekly job has not run on GitHub with the builder that writes the yearly
  volumes into the weekly files: the weekly rewriting is proved by simulation only (first run: Wednesday 2
  December 2026). Between a revision of PortWatch's table, which the weekly job picks up (the passage page's
  "Calendar years" then shows the revised figure), and the next yearly or full build, the notes and caps of the
  estimates keep the figure they were built from. If a revision leaves the year of the estimates with fewer than
  365 days at a passage that has a cap, the yearly build stops and the previous passage file stays until the
  table is whole again. The data checks discard a weekly update whose yearly block is missing or whose ship
  types differ from the total by more than 0.5% plus 0.01 Mt. The K9 table of `pipeline/commodities/QA.md` was
  put back to the tenth release's rows by a script; a full rebuild with the raw downloads has not confirmed it.
- The tests of the published alerts and of the freight market digest fail if the job's own alerts or digest step
  failed while the weekly files were committed: the week is then not republished, and an issue says so.
- Two tests of yearly price series carry a typed end year (the World Bank's barley and sorghum series in
  `test_fncc.py`) and will need it moved after the next yearly edition; no weekly run can trip them.
- With the price drawer open, the drawer covers the last rows of the search results (as at the tenth release on
  a desktop). On a phone a country name of the largest class can cross the zoom and "Reset view" buttons by a
  few pixels.
- A Tankers route and the only products pipeline (Colonial) share an amber and meet at Houston, where
  Tankers routes end beside the pipeline's end; elsewhere the pipeline is on land and the routes at sea, and
  the hover names each. A click on an icon that lies under a lane or a route opens the line, while the hover
  shows the icon; and where a sea lane and a freight route overlap, which of the two takes the hover and the
  click depends on which of their files arrived first (both as at the tenth release).
- **A source and a year on every figure (C-111): what is left.** The ports that say "no source page yet" (and the
  country pages' repeat of them), a reading year per port row, the vintage of the "typical vessels" rules, the
  block-level credit lines of the country, event and infrastructure pages (their rows carry their own dates),
  the page-level credit line of nine passage pages, the distances of the country pages' rows and of the passage
  pages' detours (no line of their block names the routing edition), and the registry texts "Public domain (US
  Government)" of the EIA entries that quote no page. The scan of the views reads source text and the browser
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
  no longer holds, the freight build stops and names the missing cell.
- The summaries of the passage pages say only what their source pages say: the cargoes that pass and the state
  of a passage are on the page in the lanes, the flows and the events, not in the summary.
- The statements of the vessel-class pages that rest on Wikipedia's articles share runs of 6 to 20 words with
  them in 16 places (each credited with its article, and listed in `NOTICE.md`); the rule of the passage pages
  (the facts restated, no run of more than five words shared) is not applied to them yet.
- The closing line of the Simandou route links only its news item; the article that its note names for the
  ship's arrival is linked from the event's page.
- The description of the "Physical flows" switch and the Method tab name the exception of metallurgical coal but
  not the few arcs that are Atlas estimates (rice, LPG), which the hover labels as such.
- **Company figures.** 315 of the 435 entries have no figure. The figures read on sec.gov are those of the
  latest annual reports as first filed: two amended filings (Mosaic's 10-K/A of March 2026, Cosan's
  20-F/A of October 2026) were not read. 13 of the 83 requests followed the previous answer by less than 3
  seconds (the pause was then counted from the start of a request; the program now counts it from the end). The
  older fleet figures of seven shipping companies cite documents that were not read again.
- IMF PortWatch's own total of a year's volume at a passage is not always the sum of its five ship types (the
  largest gap seen is 0.0008 Mt a year); the atlas keeps PortWatch's total.
- **The weekly PortWatch step has 25 minutes**: at its slowest pace that leaves room for a table of about
  107,000 rows, about 140 weekly runs from now (80,724 rows on 26 November 2026); a test warning says when the
  table passes it.
- `NOTICE.md` and the registry call the publications of the USGS and of the USDA "public domain" as they do
  the EIA's, and quote a page for the EIA only (its "Copyrights and Reuse" page). The USGS's page was read on 25
  November 2026 (https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits): "USGS-authored
  or produced data and information are considered to be in the U.S. Public Domain."; it asks that "proper credit
  be given" and says that some material on its sites is not in the public domain. The registry and the notice
  are to quote it. The site of the USDA Foreign Agricultural Service refused automated reading: its terms are
  still to be read, in a browser.
- Events: 37 of the 80 events still cite a Wikipedia article as one of their pages; one (the cobalt export
  suspension of the Democratic Republic of the Congo) rests on a trade-press page that asks for a free account
  after three articles.
- Infrastructure: 394 of 657 assets have no status (most of the new ports); 30 of the 190 ports have a figure and
  20 have limits; two storage hubs only; refineries, pipelines, fields, alumina refineries, steel plants and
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
- Trade flows are customs data for 2024; the 2026 disruptions appear in events, banners, monthly energy series
  and PortWatch traffic, not in the flows.
- Typical ports are assumptions: 22.5% of the pair-end tonnage still uses a port with no page
  read, the largest being Japanese and South Korean coal and ore ports, products at Houston and
  Singapore, and Chinese concentrates; 0.5% uses a port whose page names a plant and not the cargo.
- 61.2 Mt of 2024 seaborne tonnage is not routed: 40.6 Mt between a landlocked country without a sourced
  transit port and its overseas partners, 15.2 Mt with no sea route or one under 50 nm (mostly Malaysian
  refined products to Singapore), 5.5 Mt for which no page supports a port on the right coast.
- World Port Index: 52 of the 190 ports have no block (36 doubtful matches, 16 without an entry);
  7 of the doubtful have another entry of the country nearer than the matched one (Coveñas, Amsterdam, Lagos,
  Portland, Mumbai, Ain Sokhna, Arzew) and Rotterdam is refused for distance. Four of the depths are bands of the
  key of the 2017 edition; the edition of the file is not stated. Some rows are shown as the publication gives them
  although their own figures disagree with one another (a maximum draught above the deepest depth printed plus
  the tide, at Hay Point, Santos, Seria and Ust-Luga; a beam of 68 m for a length of 210 m at Ulsan; an
  anchorage of 54 m at Tema). A sure match is the same place, not always the same extent as the atlas's asset.
- Two port entries of the atlas disagree with the World Port Index and with IMF PortWatch about where or what
  they are, and are left as they are in this release: Pengerang carries the code of Penang in the freight engine
  (PortWatch's table gives MYPGG for Pengerang), which a rebuild of the lanes will correct; Ras Lanuf is drawn
  at the position of PortWatch's port "Ras Lanuf (Al Burayqah)", about 100 km east of the World Port Index's Ras
  Lanuf: its traffic block says so, and the asset, which no lane, route or event uses, is to be moved to Ras
  Lanuf's own position and unpaired.
- Voyage calculator: the laden distance has no year (the SeaRoute network gives none); no weather allowance and
  no commission; a number typed with a thousands comma shows the warning until its last three digits are typed; five eligible routes have no standard vessel, so the speed is the class's (an Atlas assumption)
  and the fuel is typed; a route with a status note on the Strait of Hormuz computes on its normal routing.
- Coverage table: no block is marked "not available for free" yet; aluminium, zinc, lead, tin, cobalt and rare
  earths show their routes as missing, because a named route is expected wherever lanes exist.
- "Report an error": the owner tried it and it works; the longest address GitHub's form accepts is not known
  (the atlas cuts the address at 2,000 characters).
- Weekly traffic per port: 27 ports have no PortWatch port (18 that the rule cannot pair, 9 without one within
  15 km). PortWatch's port is not always the asset (the source line of every series says so, and four pairings carry a
  sentence of their own). Some series read
  very low (2 calls in a year at Odesa, 3 at Chornomorsk, 5 at Pivdennyi, 23 at Jask, 41 at Kharg Island):
  PortWatch says that ships can switch their transponder off, and the atlas cannot tell that cause from a narrow
  port boundary or from little traffic. Revisions that PortWatch makes to weeks older than the
  year the job reads again are not seen (a port can be read again in full by hand). The weekly step has not run on
  GitHub yet (first run: Wednesday 2 December 2026); the freshness table shows the source from that run on.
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
- Proved oil and gas reserves and refining capacity are not in the atlas yet (the publishers whose tables are
  free to read do not allow them to be copied; another source is needed).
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
  its own in Natural Earth, is drawn as a country name; "São Tomé and Principe" lacks the accent of Príncipe.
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
- The Route finder scrolls smoothly to its result whatever the system's reduced-motion setting.
- **Boundaries.** The disputed areas are not drawn: Crimea reads and opens Russia, the Moroccan side of Western
  Sahara reads Morocco. A territory that the customs data have no code for has no customs trade flow under its
  own name.
- On a tablet whose screen is wider than the world at the lowest zoom (1,024 by 768 px), two passage markers
  (Tsugaru Strait, Torres Strait) are drawn on the other copy of the world after a page has been closed: the map
  is the same, the markers have moved from its east edge to its west edge.
- **Tablets.** An on-screen keyboard that shrinks the visible height under 501 px turns the layout into the
  phone's while it is shown (focus, text, the open page and the zoom are kept). At 768 px wide, with a page
  open, a hover card (280 px) is wider than the free strip and runs about 25 px under the page. The vertical
  position of the first view varies by up to about 19 px between loads, because the legend is still settling
  when the camera reads it. The price drawer covers the lower part of an open page, as on a phone. Under a touch screen some buttons are under 34 px tall on every
  layout (action buttons 29.4 px, section fold buttons 28 px).
- **Colours.** For a deuteranope Dry bulk and Container are one colour, and so are the Weather and Policy
  kinds of event: the dash and the word carry the difference. The land is 1.12:1 on the ocean and the outline of
  the countries 1.51:1 on the ocean and 1.35:1 on the land: only the data lines carry data (all 4.1:1 or more).
  The simulation is a model of the complete deficiencies, not a measure of anyone's sight. The dash patterns of
  the routes do not read on the trunk of the corridor from Hormuz to Bab el-Mandeb at zoom 3.6. The Container
  class is drawn on four routes and is not named in the legend. The tick of the History bar and the marker of
  the price drawer give the date and the title of an event, not its kind.
- The head of a route page is 7 px taller than before: the pattern of the vessel class takes a line of its own
  beside a long class name.
- The Sources tab of the About window shows the name, publisher, licence and update rhythm of a source, never
  what the atlas uses it for (that is in `DATA_SOURCES.md`).
- The note of the Ghawar field says "Arabian Gulf"; the map and the other texts of the site write "Persian Gulf".

## Open questions for the owner

Decisions that weigh most, first. (The questions on the Baltic Exchange's terms, on GitHub issues, on the BLS
copyright page and on SEC EDGAR were answered on 24 November 2026: see "Decisions of the owner".)

1. **The BLS key.** Answered by the run of 25 November 2026: the BLS answered the job without a key and the
   series advances, so no key is needed for the weekly update. Open: the years 1988 to 2023 still come through
   FRED (the keyless request for older years was not honoured); a free BLS registration key, which only the
   owner can create, may bring them from the BLS itself. Worth it?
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
5. **The map with 190 ports.** Every asset is drawn at every zoom and every type is on by default, as the owner
   decided; the world view is crowded, most of all on a phone. One option inside those decisions: draw the
   port icons smaller at the lowest zooms. Nothing was changed.
6. **Dependabot pull requests** are switched off (each one is a notification e-mail). Turn them on (one grouped
   pull request a month per ecosystem)? Branch protection of `main`, required checks and Dependabot security
   updates are repository settings only the owner can change.
7. **Identification of the scheduled downloads.** The downloader sends a plain client name. The audit (C-140)
   suggests naming the project with the repository address as a contact, which puts the owner's account name in
   every request: one line to change if wanted.
8. **Freight rates.** (a) USDA's grain ocean rates credit private firms (O'Neil Commodity Consulting; ESALQ/USP
   for Brazil; CFTS Kyiv for Ukraine) and carry no licence: ask USDA (GTRContactUs@usda.gov) whether they may be
   republished? (b) The Bank of Japan asks to be notified by e-mail of a service that uses its series: would the
   owner send that notice? (c) Realised time-charter earnings per day, published each quarter by listed
   shipowners, would give a rate history by class without any Baltic value, but only by hand: is a quarterly
   manual entry acceptable?
9. **Tables that need a publisher's written consent.** worldsteel (crude steel, pig iron and direct-reduced iron
   by country), GIIGNL and the IGU (LNG by country) publish tables that are free to read and that their terms
   forbid to copy. The atlas cites one total each beside its own customs table. A country table would need a
   written request from the owner to each publisher (addresses and wording are in the notes of the source
   scouts); nothing is asked unless the owner wants it.
10. **Free accounts and keys**, none needed today: UN Comtrade's public preview answers without a key (slowly,
    a few calls a minute), the US Census monthly export file is a free download, and the EIA bulk files cover
    what the API would. A free Comtrade key or EIA key would only make the downloads faster. The `FRED_API_KEY`
    secret is no longer read and can be deleted.
11. **Files the owner could download by hand**: Global Energy Monitor's inventories (CC BY 4.0, behind a form
    with an e-mail address) to move the infrastructure layer from a sample to an inventory; the Energy
    Institute's Statistical Review workbook and its terms of use (the site refuses automated readers), for
    reserves and LNG by country.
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
23. **A free UN Comtrade key**, if the owner creates one, would let the atlas read Myanmar's own declaration and
    China's of 2015, and check other flows the customs file may lack. The public data without a key answer a
    few calls a minute and refused 2015 twice.
24. **Sentences that tell the visitor what to do**, other than the lines under the charts, which stay: "Select a
    commodity to list its pairs" on the passage pages, "All types shown. Click a type to hide it." in the layer
    switches, "Hover the chart, or type a year ... to read the exact value" and "click to remove" in the price
    drawer, "choose All commodities to see them all" in the timeline. Keep them, or remove them as hint text?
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
    be withheld (the figures and their sources would stay on the page)?
28. **EIA daily spot prices** (answered on 25 November 2026: kept, with Refinitiv named as the source the EIA
    gives, and without download; see "Decisions of the owner"). Left open: asking the EIA whether its tables of
    spot prices may be redistributed, which is the only thing that would bring the CSV of these eight series
    back.
29. **The World Port Index.** The file is the Internet Archive's copy of 29 September 2026. The publisher's
    page was still in maintenance on 25 November 2026 and offers a link "World Port Index CSV" without terms of
    use or edition: would the owner download the file from that link, so that the publisher's own file replaces
    the archived copy? When the full page is back: what does it say of its terms of use (does it carry "NO
    COPYRIGHT CLAIMED UNDER TITLE 17 U.S.C." as the 2017 edition does), and which edition or date does it show?
    Until then the block is shown with credit and a link, without download. Should its source line give the
    date of the copy (the choice made) or the month the atlas read it? Should the maximum vessel held back for
    seven ports be printed as listed? Should the rows whose own figures disagree with one another be held back
    too?
30. **The voyage calculator and the Baltic Exchange.** May it start from the speed and fuel of the Baltic
    standard vessels that the class pages already state (the default followed), or should those fields start
    empty? Should the two canal authorities be asked for permission to link their tariff pages (not asked)?
31. **What a commodity page should hold** (audit point M-116). The Quality tab shows which of eleven blocks each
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
    sentence of their own, as four do, or does the line under every series suffice? (b) 27 ports have no series (18 that no rule can pair, 9 without a PortWatch port within 15 km): leave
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
36. **The terms of the USDA's and the USGS's publications.** The site of the USDA Foreign Agricultural Service
    (the source of the grain, oilseed, sugar, cotton and coffee balances) refuses automated reading. Would the
    owner open its page on policies or on the reuse of its data in a browser (from the foot of
    https://www.fas.usda.gov/) and report what it says, as he did for the BLS? Until then the registry keeps
    "Public domain (US Government)" for it, with no quoted page.
37. **GitHub's scheduled runs.** Answered by the facts: GitHub started both weekly jobs by itself, six to seven
    hours late (see the tenth release). The temporary workflow that was proposed to find out is no longer needed
    and was never added. Left to him: if he wants the weekly data earlier in the day, the times of the schedules
    can be moved earlier by the delay seen.
38. **Names on the map.** (a) Natural Earth's 68 sea names are drawn as published (among them Persian Gulf, Sea
    of Japan, South China Sea, Gulf of Mexico): keep them all, or strike some (one line of a file each)? (b)
    Spain and Norway are in the largest class of names because of the Canary Islands and Svalbard: leave the
    convention, or set these two by hand? (c) On a phone's first view the ocean names that would be cut by the
    edge are left out, and so is a name that a panel would cover in part (for example the North Pacific and the
    Arctic at 1,024 by 768 px, the North Pacific at 1,280 by 720, the Southern Ocean at 1,280 by 800): acceptable,
    or should such names be moved clear instead? Should the rule also look at the zoom and "Reset view" buttons,
    which a country name can cross by a few pixels on a phone? (d) Should the same rule cover the
    22 seas of the second rank (SEA OF OKHOTSK is cut at the right edge of a 1,920 by 1,080 first view)? (e) The
    note of the Ghawar field says "Arabian Gulf": should it follow the map's "Persian Gulf"?
39. **The map's first view and controls.** (a) A phone opens on the whole trading world, small: keep? (b) A
    globe or a view centred on the Pacific was studied and not built: wanted? (c) "Reset view" and the scale
    bar are two new controls: keep both? (d) Should a phone that was dragged, turned and turned back return to
    its earlier zoom? (e) A monitor turned upright opens on the whole frame with empty bands: acceptable? (f) A
    click on an icon that lies under a lane or a route opens the line, while the hover shows the icon: should
    the icon win the click too?
40. **Boundaries.** (a) The map keeps Natural Earth's default view and says so; the disputed areas are not
    drawn: is that the convention he wants? (b) METHODOLOGY names every area of Natural Earth's disputed layer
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
43. **Colours.** (a) A new violet for Container and for the Policy events, which a deuteranope cannot tell from
    Dry bulk and from Weather by colour? (b) A brighter outline of the countries (1.51:1 on the ocean today)?
    (c) Should the ticks of the History bar and the markers of the price drawer name the kind of an event in
    their hover?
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
    run of more than five words with it (passage pages): keep that rule and extend it to the vessel-class pages,
    or quote a short sentence with its article named?
47. The choices listed above, each reversible.

## Update jobs

- Prices (World Bank, EIA, the three freight indicators): Wednesdays at 21:43 UTC, after the EIA's weekly
  release, with a retry on Thursdays at 09:43 UTC. PortWatch: Wednesdays at 19:17 UTC. Yearly sources and the
  check of the CEPII BACI version: the 15th of each month at 22:17 UTC. Each job also writes the "What changed"
  digest and its Atom feed.
- Data freshness check: Mondays at 13:37 UTC. Watcher of the yearly pages read by hand: the 3rd of each month.
- The three update jobs share one queue and commit only the paths they write; the checks run before each
  publication; a data job always ends green.
- Signals, all as GitHub issues, never an e-mail from a failed run of a data job: "Data update failing: <source>"
  (after one, two or three runs according to the source), "Data update discarded by the data checks", "Data
  update not pushed", "Site not republished: a check failed", "Data stale: <source>", "Watcher failing:
  <workflow>", "New release available: <source>". A push to `main` whose checks or deployment fail is red and
  GitHub e-mails the person who pushed, as for any repository.
- `docs/UPDATING.md` describes each job, the yearly refresh of CEPII BACI by hand, and what to look at.
- If `main` is ever protected, GitHub Actions must be allowed to push to it.
