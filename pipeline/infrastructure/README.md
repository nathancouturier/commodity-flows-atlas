# Infrastructure layer

`data/infrastructure/*.geojson` holds the mines, smelters, ports, storage hubs, oil and gas fields, refineries, LNG
terminals and pipelines that the atlas draws on the map and lists on commodity and country pages.

**This layer is a hand-curated sample, not an inventory.** Each asset was picked because it is large, well known or
needed to read a flow (an LNG terminal that the trade engine reads, a port that a lane starts from). The layer does not
list every mine, port or pipeline of a country, and an absent asset means nothing about whether it exists. Part of the
port layer is added by rule, not picked by hand: `pipeline/infrastructure/lane_ports.py` adds a port that the lanes name,
whose pair-end tonnage is at least `THRESHOLD_KT` and that the IMF PortWatch ports table places (see "Ports of the lanes"
below). Nothing rebuilds these files and no scheduled job touches them: they change only when a person edits them or runs
that command, and runs the check below. The atlas shows each figure with the source it came from and the year it refers to, as it does everywhere else.

## Files

| File | `type` values it holds |
|---|---|
| `fields.geojson` | `field` |
| `refineries.geojson` | `refinery` |
| `lng.geojson` | `lng-export`, `lng-import` |
| `pipelines.geojson` | `pipeline` (a line; every other type is a point) |
| `mines.geojson` | `mine` |
| `smelters.geojson` | `smelter` (smelters and metal refineries) |
| `ports.geojson` | `port` |
| `storage.geojson` | `storage` (an inland or coastal storage hub that is not a port: Cushing, Mont Belvieu) |
| `wpi.json` | not a feature file: the World Port Index entry of each port that has one, built from `pipeline/cache/` (see "World Port Index entries" below) |

The source ids these files use (`wikipedia`, `giignl-2026`, `eia-refinery-capacity`, `eia-dpr`, `eia-todayinenergy`, `operator-reports`, `port-authorities`,
`trade-press`, `usgs-myb`, `portwatch-ports`, `eia-storage-capacity`) are registered in `data/sources.json`, which is the one list of sources: the site reads it and
`DATA_SOURCES.md` is generated from it. There is no other source list in this folder. Three more ids register the
sources of a few coordinates and statuses that a note names: `openstreetmap` (ODbL; points looked up through Nominatim),
`wikidata` (CC0) and `norwegian-offshore-directorate` (its licence page could not be read, and the registry says
"terms not read"). The ids that stand for many publishers (`operator-reports`, `trade-press`, `port-authorities`)
link to this README: the page that was read is linked on each asset (its `url`).
`usgs-myb` stands for the USGS Minerals Yearbook area reports: the capacities of its table "Structure of the mineral
industry" are entered with `basis not stated` in `n`, because neither the heading nor the footnotes of any report read says
whether a capacity is the facility's total or an owner's share. A feature's `s` and `url` name the page that carries its
figures; what another page supplies (status, a production figure) is named in `note` or in that figure's `n`, and the page
that supplies the owners in `owner`.

## Properties of a feature

| Field | Type | Meaning |
|---|---|---|
| `id`, `name`, `type`, `c` | text | Never rename an id or delete a feature: routes, events and the trade engine refer to ids. `c` is the ISO3 code of the country. An asset is identified by its `type` and its `id` together (`type:id` is unique across the eight files; the page of an asset is `sel=infra:<id>:<type>`), so a refinery and a port may both be `ras-tanura`. |
| `k` | list of commodity ids | The commodities the asset handles, the main one first. Only ids of `data/commodities/index.json`. |
| `cs` | list of ISO3 | Pipelines: every country crossed, in order. |
| `operator` | text | Operator and owners as the source states them, without the year ("Elk Valley Resources (Glencore 77%, Nippon Steel 20%, POSCO 3%)"). Never "infobox" or "as stated in 2019". |
| `owner` | `{y?, read?, since?, s?, url?, check?}` | Required with `operator`, and only with it. `y` is the year for which the page states the owners; when it gives none, `read` (`"YYYY-MM"`, the month the page was read) and the site prints "read 2026". `since` (`"YYYY"` or `"YYYY-MM"`) when a page says since when they hold the asset. `s`, `url` and `read` when the owners come from another page than the figures. `check` says in a few words what could not be confirmed; the asset page prints it after "To check". `web/scripts/validate-owners.mjs` refuses a company list and a site list that name different owners for one site. |
| `opened` | number | Year of first operation. |
| `capacity` | `{v, u, y?, n?, orig?, planned?}` | Nameplate or design capacity only: what the asset can do per year or per day. `y` is the year the statement refers to, left out when the source does not say (the site then prints the year the page was read: "Wikipedia · read 2026"). `planned: true` marks a planned or target capacity that the asset has not reached (a capacity "after ramp-up", "at full production", a target for a later year): the asset page says "Planned capacity" and the lists rank it with the planned and under-construction assets, not with operating ones. |
| `output` | `{v, u, y, what, n?, orig?}` | A dated, measured figure. `what` is `production`, `exports` or `throughput` (port traffic, pipeline flow). `y` is required and is a number; a fiscal year takes the calendar year in which it ends, with the label in `n` ("FY2024-25"). |
| `status` | text | One of the values below. Required on every feature. |
| `statusAsOf` | `"YYYY"` or `"YYYY-MM"` | When the status was true according to the page read. Required unless the status is `not-stated`. |
| `statusNote` | text | Optional short reason a reader sees next to the status ("drone strike on 14 March 2026, two units shut"). A reason only: a remark about the source goes in `capacity.n` or `note`. |
| `s`, `url` | source id, page | `s` is an id of `data/sources.json`; `url` is the page that supports the figures of this feature. |
| `read` | `"YYYY-MM"` | The month the page was read. It is shown once, in the source line, and never as the year of a figure. There is no feature-level `y`. |
| `coord` | `"site"` or `"approx"` | See below. |
| `note` | text | Reader-facing text only: no working notes ("via search summary", "figures were stripped", "latest on page"). |
| `product`, `length_km` | text, number | Pipelines: what they carry and their length. The site shows both. |
| `locode` | text | Ports: the code of the place in the trade engine (`pipeline/freight/ports.py`, the key of its table): the UN/LOCODE without its space ("RUPRI"), or the engine's own code for a terminal that has none. A route port, a lane port and the asset are then one place: the route page links the port to the asset, the asset page lists the lanes of its code, and the search finds the place as the asset. Where the engine does not know the place, the UN/LOCODE of the PortWatch database. |
| `engine` | list of text | Ports: other codes of the trade engine that name this place (the same form as `locode`, five characters), for a lane port that is a part of the asset's place (Newark is a part of New York-New Jersey). `build_port_index.py` gives each of them the asset, after every `locode`: a code names one asset, never another asset's `locode` or `engine` code, and never the port's own `locode`. Written by `lane_ports.py` from its review file, not by hand. `validate-infra.mjs` checks the shape and the uniqueness across the file. |
| `portwatch` | text | Ports: the IMF PortWatch port id ("port1020"), the row of `pipeline/cache/portwatch_ports.csv` that is this port, for the join with PortWatch's port traffic. A port takes the position of its row (and has the id) when the table gave its position; for any other port `pipeline/infrastructure/portwatch_pairs.py` gives the id by one rule, never by hand: a row of the same country, at most 15 km from the point, whose UN/LOCODE equals the port's `locode` (the nearest where several share it) or, failing that, whose name equals the port's once accents, parentheses and the words port, terminal, harbor, oil, marine, of, de and international are removed. A nearer row of another name, or a name with a parenthesis in the table, pairs nothing. One PortWatch port serves one asset: where two assets would take the same row, neither new one takes it. `python pipeline/infrastructure/portwatch_pairs.py --report` prints the pair of every port, or why it has none (the ports it cannot pair, those with no row within 15 km); `--apply` inserts the ids the rule gives, as lines of the file. `validate-infra.mjs` checks that the id is a row of the table, in the port's country, used once. |
| `portwatchNote` | text | Ports that have a `portwatch` id, and only where the series of the PortWatch port is not quite the port's own (a port whose extent, against the asset's, no page read settles, a position that PortWatch and the World Port Index place differently): one sentence of at most 400 characters, each statement of it one a reader can check against the asset's own note, the PortWatch table or the World Port Index, or the statement that no page read settles a point, naming PortWatch's port as the table writes its name, typed once here. The port page prints it under the name of the PortWatch port, above the chart of the weekly port traffic. Four ports have one (the `rosario-up-river`, `richards-bay`, `ras-lanuf` and `itaqui` assets); none says what PortWatch's port covers, only what no page read settles or the distances the files give. `validate-infra.mjs` checks that it is text and that the port has the id. |
| `limits` | `{draught?, loa?, beam?, dwt?, depth?, seg?, cls?, at?, n, s, url, y?}` | Ports: what a page states as the largest ship or the deepest berth, in metres (draught, length overall, beam) and deadweight tonnes. `n` says which berth or channel and at which tide when stated, `s` and `url` the page, `y` the year of the statement when the page gives one. At least one of the four figures. A water depth is entered as `draught` with `depth: true` and `n` saying "depth" (the page then labels it "Depth"). Only the page's maximum is entered: a stated minimum (the least depth of a channel) is never a limit. `seg` (`dry`, `tanker` or `gas`) when the page states the limits for one kind of berth (an oil berth of a port that also loads grain); `cls`, a class id of `data/freight/vessel-classes.json`, when the page itself names the class the berths take ("for Capesize ships"); `at`, a short name of the berth or terminal when the limits are not the whole port's ("Jurong Port bulk berths"), shown on each tile. |
| `maxClass` | `{dry?, tanker?, gas?, n}`; each segment is `{classes: [{id, orLarger?, by, basis}]}` | Ports: the class of the atlas that each segment of the port can take by its `limits`, written by `pipeline/infrastructure/port_limits.py` (never by hand). An Atlas estimate, shown as "largest class by the published limits; derived by the atlas"; `n` gives the method. Two rules. **By deadweight**: the class whose size band (`size.min` to `size.max` of `pipeline/freight/vessel_classes.json`, in dwt) holds the deadweight limit, the upper edge in and the lower edge out; above the band of the largest class of the segment it is that class "or larger" (`orLarger`); not above the smallest band, no class at all. Where bands overlap (Newcastlemax across Capesize and VLOC; Aframax and LR2 on one band) the widest band is the class, so Newcastlemax is never chosen and, on a tie, the class listed first stands. A class measured in cbm or TEU has no deadweight band. **By dimensions**: when the page gives a draught, a length or a beam (a water depth, `depth`, counts only as an upper bound of the draught), the largest class of the segment whose standard vessel (`std`) is no larger in every one of those dimensions that both give; a class whose standard vessel has none of them is not compared and `n` names it. Both rules give the same class, or only one applies: one entry, with its basis (`by` "By deadweight", "By the 14 m draught", `basis` one sentence). They disagree: two entries and no single class (Taman: VLOC by deadweight, Ultramax by the 14 m draught). A class named by the page (`limits.cls`) overrides; `limits.seg` restricts the segment; no class from a depth or a draught alone (the page must give a deadweight, a length or a beam). |
| `prices` | list of ids | The price series of `data/prices/index.json` quoted at this place (Cushing: WTI), whatever their basis (FOB, CIF or spot at a hub): the page lists them under "Price series quoted at this place". |

`n` says in a few words what a figure counts ("iron ore", "copper in concentrate", "refined copper (cathode)",
"total cargo", "100% basis", "phase 1 of 2"). When a figure was converted, `orig` keeps the source's own figure and
unit ("1 billion lb Cu/y") and `v` is rounded to the precision of the original. The site prints `v u` and shows `orig`
beside it.

One basis per figure of a commodity. A figure is on a 100% basis: where a page gives an owner's share and the percentage, `v`
holds the 100% figure (the share divided by the percentage), `orig` keeps the reported share ("129,026 kt at BHP interest
85%") and `n` says "100% basis computed from BHP's 85% share". Where only a share is known, or the page does not say which
basis it uses, keep the figure and write "share only" or "basis not stated" in `n`: the lists rank such figures apart,
under "share or basis not stated", not with 100% figures. US "tons" are converted to tonnes (x 0.9072) only where a page of
the publisher or of the EIA says its figure is in short tons (`n` names that page), with the reported figure in `orig`;
otherwise the figure stays as reported and `n` says "tons as reported".

A figure that is the production, exports or traffic of a year goes in `output`, not in `capacity`. A feature may have
both. When the source does not let you tell which one a figure is, keep it as `capacity` without `y` and write "as
stated by the source" in `n`.

## Units

`capacity.u` and `output.u` take one of these eight values, nothing else:

| Unit | Used for | Conversion from the usual source units |
|---|---|---|
| `kb/d` | crude oil and products: fields, refineries, oil pipelines, oil terminals | 1 mb/d = 1,000 kb/d |
| `bcm/y` | natural gas: fields, gas pipelines | Bcf/d x 10.34 = bcm/y; MMcf/d x 0.01034 = bcm/y |
| `Mtpa` | LNG liquefaction and regasification (the `type` says which) | |
| `Mt/y` | ore, coal, bauxite, potash, concentrate, port cargo | million short tons x 0.9072 = Mt |
| `kt/y` | metal contained or refined metal, spodumene and other small concentrates | billion lb x 453.6 = kt; Mt x 1,000 = kt |
| `t/y` | gold, silver, platinum-group metals | koz x 0.0311 = t |
| `tU/y` | uranium | Mlb U3O8 x 384.6 = tU; t U3O8 x 0.848 = tU |
| `Mb` | storage capacity of crude oil, products and liquefied gases (a stock, not a flow): storage hubs and port tank farms | thousand barrels / 1,000 = Mb; `n` says working or shell capacity |

The site ranks assets of a commodity page only among figures of the same kind (capacity with capacity, production with
production), the same unit, the same commodity and the same form (ore, concentrate, metal), planned and under-construction
assets apart (a capacity flagged `planned` counts as planned), and figures of an unknown or partial basis apart. A figure that does not fit one of these units is not entered until the vocabulary is extended here, in
`web/scripts/validate-infra.mjs` and in `web/src/lib/capacity.ts`.

## Status

| Status | Use it when |
|---|---|
| `operating` | A dated page says the asset runs. The month the page was read is its date when the page describes the asset as running today. An asset that runs at a reduced rate after damage is `operating`, and `statusNote` says so ("operating at 80% after an attack"). |
| `damaged` | The asset is shut, or a substantial part of it is shut, because of damage (an attack, a fire, a storm) at the date given. A page that reports damage without saying that anything stopped does not make it `damaged`. |
| `suspended` | Work is stopped for a reason that is not damage (a strike, a licence, a sanction, force majeure). |
| `idle` | Built, able to run, and not running (care and maintenance, no supply). |
| `construction` | Being built. Put the expected year in `opened` only if the source gives one. |
| `planned` | Announced or approved and not yet being built. |
| `closed` | Permanently out of service. |
| `not-stated` | No page read says whether the asset runs. Never assume `operating`. |

`statusAsOf` is the date of the event for `damaged`, `suspended` and `closed`; for the other statuses it is the month the
page was read. The site shows it as "Damaged as of March 2026".

The History timeline reads two fields. An asset whose `opened` year is later than the selected year is drawn dimmed and
its tooltip says "opens in <year>" (it is never hidden). A status dated after the selected year is not applied: the
asset is drawn as operating, unless it was not open yet. `opened` is filled in from the article or report the asset
already cites, where it gives a start year. An asset without `opened` (the oil and gas basins, most ports and
smelters, and the assets whose page gives no start year) stays drawn as open at every year of the History timeline:
the atlas does not guess a year.

## Coordinates

`coord` is `site` when the point is the asset itself, and `approx` when it is a town, a centroid or a schematic
position. The
site prints "Approximate location" on those assets. A port is `site` only when it is one terminal (one loading or
discharging installation of one operator: an oil or bulk terminal, an island terminal, a mooring) and the point stands
on it. A port of several terminals, berths of several operators or port areas shown as one point is `approx`, whatever
the source of the point: a database point (the port's point in the IMF PortWatch ports database, or a town in
OpenStreetMap) stands for the whole port, not for a berth. A point is checked against the country `c`: it must lie inside the
country's polygon or within 60 km of it. A field, an LNG terminal or a port may stand at sea (an offshore field, a
floating plant such as Prelude, an island terminal such as Das Island or Halul Island, an offshore port such as LOOP):
it may lie up to 370 km (200 nautical miles) from `c`, provided no other country is nearer to the point, so a point in
the wrong country is still caught.

## Adding or changing an asset

1. Read the page that supports each figure, in this session. Never type a figure from memory.
2. Add the feature to the right file, following the table above. Use an existing `s`, or add the publisher to
   `data/sources.json` first (the label names the real publisher; the link a reader follows is the feature's `url`).
3. Keep each figure in the right field: capacity in `capacity`, a dated production, export or traffic figure in
   `output`, with its own year. Convert to the units above and keep the source's own figure in `orig`.
4. Give the status and its date. If the page does not say, use `not-stated`.
5. Run the check from the repository root:

   ```
   node web/scripts/validate-infra.mjs            # this layer alone
   node web/scripts/validate-data.mjs             # every data file, this layer included
   node web/scripts/validate-infra.test.mjs       # the tests of the validator
   ```

   `validate-infra.mjs` checks the required fields, the vocabularies (type, status, units, `output.what`), the numeric
   years (1800 to next year), the date formats, that `k` ids and `s` exist, that ids are unique across the eight files,
   that coordinates are in range and near the stated country, that `coord` is given, that a pipeline has `cs` starting with
   its country, that a feature sits in the file of its type and uses a unit that fits it (refinery kb/d, LNG Mtpa, ...), that a
   `not-stated` status has no `statusAsOf`, that `planned` is `true` on a capacity only, that a port's `locode`,
   `portwatch`, `engine`, `limits`, `maxClass` and `prices` have their shape (a class id of `data/freight/vessel-classes.json`, a
   price id of `data/prices/index.json`), and that no note, status note or `n`
   holds a working phrase ("via search summary", "could not be re-read"). Every finding is
   an error. Only `INFRA_OLD_SHAPE=1` turns the findings about a file that still has the old shape (a feature-level `y`)
   into warnings, for a migration that goes one file at a time.
6. `data/sources.json` feeds `DATA_SOURCES.md`; regenerate that table with `pipeline/common/sources_table.py` after
   changing the registry.
7. After changing a port's `limits`, or after a change of the standard vessels (`std`) or typical sizes
   (`size.typical`) of `pipeline/freight/vessel_classes.json`, run `python pipeline/infrastructure/port_limits.py`: it
   rewrites `maxClass`.
8. A port's commodities `k` rest on a page: the page of its `url`, or an article named in `note` ("Commodity:
   Wikipedia, Ras Tanura (the Ju'aymah crude terminal)"), or a route or a lane of the atlas that uses the port for that
   cargo (said in `note`). A database that gives a position (PortWatch, OpenStreetMap) states no cargo. A port whose
   cargo no page read states is not added.

## Ports and the freight routes

Most ports that the routes of `pipeline/freight/routes_def.json` name are assets; `route_assets.py` lists those that are
not (Boke, Guinea, names the river terminals of the Boke region rather than one port). `pipeline/infrastructure/route_assets.py` finds the asset of
each route port (same country, same name, or a name of its `ALIAS` table, which also holds the trade engine's spellings
that the generated routes use: "Pusan" is Busan; an entry that names an LNG terminal applies only to a route that carries LNG, so that "Tianjin" on any other route is the port; for a route that carries LNG, the LNG terminals of the country are tried first, so that the end "Qalhat"
of an LNG route is the terminal "Oman LNG (Qalhat)" and not the port of the same name); `build_freight.py` publishes it on each route (`from.assets`,
`to.assets`, "type:id" or null) and the route page links the port to its page. A port of a generated route that is not
an asset is a port of the lane index (`data/freight/ports.json`): the route page links it to the largest lane through it
of a customs group the route carries (a steel route never opens a coal lane; the index row lists the five largest lanes of
the port), or to the asset its index row names; a port in neither, or with no such lane, stays plain text. The search
still opens the largest lane through the port, whatever its commodity. No asset is added for a route port alone. Run `python pipeline/infrastructure/route_assets.py`
to list the route ports, of the hand-written and of the generated routes (the published `data/freight/routes.json`),
that are not assets. The index row of a port that is an asset lists in `aka` the other names the engine and the routes
give it, for the search.

Positions and UN/LOCODEs come from the IMF PortWatch ports database (`pipeline/cache/portwatch_ports.csv`, downloaded
once by `pipeline/infrastructure/fetch_portwatch_ports.py`; IMF terms, credited in NOTICE.md); a port that PortWatch
does not list takes its position from OpenStreetMap or from the Wikipedia article of the terminal, and its note says
which. The limits of a port (`limits`) come from the page its `limits.url` names; the World Port Index entry of a port is
a separate file, described next, and the two are never merged.

## Ports of the lanes (`lane_ports.py`)

A port of `data/freight/ports.json` (the ports of the lanes) that no asset holds, by `locode` or by `engine`, and whose pair-end tonnage (each row of the
pairs files counted at both ends) is at least `THRESHOLD_KT` (10 Mt, an assumption of the Atlas), becomes a `port` feature when the PortWatch ports table
holds a `port` row of its country that the pairing rule above gives it (R1 or R2, at most 15 km from the engine's point, one asset per row: a row that an asset holds by its `portwatch` id, or that a port added by this rule holds by the page in its `url`, is taken). The file
`lane_ports_review.json` holds the decisions of a person, each with a sentence: `pair` (a row the rule does not give), `alias` (an engine code that
becomes an `engine` code of an existing asset), `hold` (a port with no page, and why), `leave` (a port that no lane names any more and that may go, and why)
and `groups` (the commodity ids of each customs group, for `k`).
`python pipeline/infrastructure/lane_ports.py --report` prints the plan, the coverage before and after, and the ports left undecided (read each one: a
release step); `--apply` inserts the planned features at the end of `ports.geojson` and the `engine` arrays, changes no other byte and writes nothing when
anything is wrong, or while a port that no lane names any more has no line under `leave`: a main port of its country stays on the map (the owner's rule of
30 December 2026), and is then written by hand, with a page that names its cargo. The feature has the properties of the ports that PortWatch alone places and no figure: its `locode` is the engine's code, its position
and `url` those of the PortWatch row, its status `not-stated`.

**Warning: the ports added by rule have no `portwatch` id on purpose** (the weekly port-traffic job reads every port that has one, and a new series is a
decision of the owner). The same rule would pair them, so `portwatch_pairs.py` leaves out a port that `lane_ports.py` added (`is_lane_port`: the source
`portwatch-ports`, no `portwatch` id and the closing sentence of the note) and its `--apply` gives such a port no id; an id is given to one only by changing that
function, once the decision is made.

## World Port Index entries (`wpi.json`)

`data/infrastructure/wpi.json` holds, for each port asset that has a sure match, the entry of the World Port Index
(Publication 150 of the US National Geospatial-Intelligence Agency) that the port panel prints in a block of its own, beside
the limits of the page and under its own source. It is not a feature file: it is not one of the eight files above, the
infrastructure checks do not read it as one, and the map never loads it (the panel fetches it when a port opens). It is not
merged with `limits`, and no `maxClass` is derived from it.

| Step | What | Where |
|---|---|---|
| 1 | A person takes the CSV into `raw/nga/UpdatedPub150.csv` (`raw/` is not tracked): from the publisher's page, or, when its site does not answer, from the Internet Archive's copy of its download address. The file read so far is the archive's copy captured on 29 September 2026. The file holds no edition and no date inside it, so the day it was taken, the capture day and address of an archived copy and the edition, when the page states one, are typed in the extractor (`DOWNLOADED`, `CAPTURED`, `CAPTURED_FROM`, `EDITION`, `EDITION_PAGE`). | by hand, never by a scheduled job |
| 2 | `.venv/bin/python -I pipeline/infrastructure/extract_wpi.py` matches the atlas's ports to the rows of the file and keeps 23 of its 109 columns for the matching ports: `pipeline/cache/wpi_ports.csv` and `pipeline/cache/wpi_meta.json` (the file's hash, the rule with its numbers, the counts, the doubtful and absent ports with their reasons, the ports whose maximum vessel is held back, the terms found). It downloads nothing; without the raw file it prints one line and leaves the cache as it is. Before any other guard, and whatever `--accept` says, it stops when the file changed and `DOWNLOADED` (or `CAPTURED`) was not edited, and when the eight digits of `CAPTURED` are not in `CAPTURED_FROM` (or only one of the two is `None`). | needs `raw/` |
| 3 | `.venv/bin/python -I pipeline/infrastructure/wpi_limits.py` writes `data/infrastructure/wpi.json` from the two cache files alone (and the ids of `ports.geojson`). It names no path under `raw/`, stops without writing when the cache is not what the extractor writes, and gives the same bytes when run twice. | runs anywhere; `bootstrap.sh` runs it after `port_limits.py` |

The three files, the cache, the meta and `wpi.json`, are one unit: they are committed together, and a change of the terms
holds all three back, not `wpi.json` alone.

The file is `{s, read, captured?, edition, ports}`: `s` is the source id (`nga-wpi`), `read` the month the file was taken and
`captured` the day the Internet Archive captured the address the file is a copy of (absent for a file from the publisher itself; the file
has no date of its own), `edition` the text typed at the download or `null`, `ports` an object keyed by the port asset's id. An entry
has the publication's own `name` and number `n` for the place, its UN/LOCODE `lc` when the row has one, how the entry was
matched (`by`: `code`, `name` or `review`; `km`, the distance from the atlas point; `why`, a sentence, if and only if the
match was reviewed), and the columns read: `size` and `type` (the publication's classes for the harbour), `tide` (tidal range),
the depths `chan`, `anch`, `pier` and `oil` and `lng` (the LNG terminal), the maximum vessel `loa`, `beam`, `draft`, the same
for offshore berths `oloa`, `obeam`, `odraft`, and the flags `pilot` (pilotage compulsory) and `tideRes` (entrance restricted
by the tide), `Yes` or `No`. A figure is a positive number as the file gives it (the first four depths are one of the publication's bands and the
page prints them as bands, this file does not turn them into text; the LNG terminal depth is printed as given); one the file does not state is absent, never `0` or `null`; a
flag the file marks "Unknown" is absent. The keys `s`, `y` and `v` are not used on an entry: the data check reads them as a
source id and a figure. An entry has at least one depth or maximum-vessel figure, and a port whose match is doubtful, or has
no match, has no entry (the counts are in `pipeline/cache/wpi_meta.json`, not typed here).

The match rule is in the docstring and the constants of `extract_wpi.py` and is written to the meta. A match by UN/LOCODE or
by name is sure only if no other row of the same country lies nearer to the atlas point than the matched row by more than a
margin, or, for a match by name, if another row of the country carries an equal name within a stated distance; otherwise it is
doubtful. `REVIEW`, a short table of the extractor, promotes a doubtful match or holds a sure one,
each with a sentence written by a person who opened the two rows. A maximum vessel that is not plausible as a ship (a beam
above 40% of the length or above 70 m, a beam with no length, or a draught above 25% of the length) is left out of its port's entry and listed in the meta
(`held_vessel`); it is a check on the publication's figures, not an estimate. The match rule, the review table and the
equality of the cache with the raw file can only be tested where `raw/` exists; the other tests run without it.

`validate-infra.mjs` checks the shape of the file and that every entry is a port of `ports.geojson` (`validateWpi`, also
called by `validate-data.mjs`); a missing file is a warning, since the panel then shows no block.

The terms of use of the file are not settled: `NOTICE.md` says what was read (a statement on the 2017 edition of the
publication, not on the file, and the publisher's disclaimers of warranty and of endorsement), the registry text says "terms
to be confirmed", and the figures are shown with the publication's name and a link and offered for no download. The steps of
a refresh by hand, what a person types and what is committed, are in `docs/UPDATING.md`. `METHODOLOGY.md`, section 11, has the
match rule, the key to the depths, the assumptions and the counts; `Documents` of `pipeline/tests/test_wpi.py` ties its counts
to `pipeline/cache/wpi_meta.json`, and this file types none, so that the two cannot differ.

`gem_lng.py` reads Global Energy Monitor's workbook of LNG terminals (downloaded by hand, under CC BY 4.0) into a tracked extract, `pipeline/cache/gem_lng_units.csv.gz`
with its meta file, for the capacity tables of the LNG page. It writes no file of `data/infrastructure/` and does not touch the hand-made layers above: the extract keeps every unit and
every status, so that the terminals could be drawn from it. `METHODOLOGY.md`, section 11, describes the extract and `docs/UPDATING.md` the refresh by hand.

## What is not here

- No scheduled update. A job that rewrote this layer would overwrite hand-checked statuses and notes. Statuses that
  depend on events (damage, closures) are re-read by hand, and `statusAsOf` says how old each one is.
- No live data and no vessel positions.
- Pipeline lines are drawn by hand in a few points (a sketch for the map, not a survey). Replacing them with an open
  route dataset is a separate piece of work.
