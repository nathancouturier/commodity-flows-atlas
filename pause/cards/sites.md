In the Commodity Flows Atlas, 130 of the 240 country pages show no infrastructure at all and 29 show a single site. Some of these countries are real exporters. Give the exporters below their main mines, fields, plants, terminals and ports, as was done for Cuba on 30 December 2026.

## Before you start

- Start from the tip of `main`. Model to follow: commit 99586918 ("Cuba: its main mines, plants, refineries, oil fields and ports") and the corrections after it, 0d5773db, b8c62a5d and 8381349c. `git show --stat` of each gives the files that follow a new site.
- Read `pipeline/infrastructure/README.md` ("Properties of a feature", "Units", "Status", "Coordinates", "Adding or changing an asset"), METHODOLOGY.md section 11 as far as "Ports of the lanes", and "One writer at a time" and "Releasing" in docs/UPDATING.md. These documents are long: read those parts only.
- Look at the other `claude/*` branches first: one session at a time may change `data/infrastructure` and `data/countries`.

## The countries (counted on 30 December 2026: exports of 2024 in the atlas, million tonnes; in brackets the share of the world trade it holds, from 2% up)

**First lot, no site on the map:**
- Sierra Leone: iron ore 9.28, bauxite 0.5
- Chad: crude oil 5.50
- New Caledonia: nickel ore 4.26 (8%), nickel intermediates 0.09, ferro-nickel 0.18
- Laos: iron ore 4.10, potash 2.68 (4%), bauxite 1.5
- Liberia: iron ore 3.40
- Zimbabwe: chromium ore 1.31 (5%), spodumene 0.98 (19%), coke 0.89, ferro-chromium 0.42 (5%)
- Jamaica: bauxite 2.1, alumina 0.88
- Iceland: aluminium 0.86 (3%), ferro-silicon 0.10 (4%)
- Bolivia: zinc ore 0.65 (6%), lead ore 0.14 (5%)
- Eritrea: zinc ore 0.25 (2%)

**Second lot, one site, and the main export is not on the map:**
- Angola: crude oil 54.98 (its one site is the LNG plant)
- Ecuador: crude oil 27.37 (one port)
- Mauritania: iron ore 14.50 (one port)
- Cameroon: crude oil 4.59 (one floating LNG plant)
- Equatorial Guinea: crude oil 3.65 (one LNG plant)
- Tanzania: coal 3.49 (one port)
- Togo: phosphate rock 1.72 (5%); Senegal: phosphate rock 1.15 (3%), phosphoric acid 0.48 (7%), crude oil 1.7
- Zambia: refined copper 1.08 (9%), with one mine on the map; Côte d'Ivoire: nickel ore 1.18, crude oil 1.9
- Syria: phosphate rock 1.02 (3%); New Zealand: iron sand 3.14; Ireland: alumina 1.70 (5%)

## What to add

- For each country, its main sites only: about three to eight, enough to explain what it exports. Sites of the atlas's own commodities, and of the types that the layer has: mine, smelter, field, refinery, LNG terminal, pipeline, port, storage. No new type and no new commodity.
- The main ports of a country are kept on the map, whether or not a trade names them (the owner's rule).
- Each fact has its page: capacity or output with its own year, owners with a year, status with its date. What a page does not say is left out; the status is then "not-stated". Never type a figure from memory.
- Free sources only: the USGS Minerals Yearbook country chapters and Mineral Commodity Summaries, the EIA, the operators' reports, national agencies, dated press. If a page does not open, look for another; never work round a refusal.
- A second agent that has not seen the first answer reads each page again before the commit. Where the two disagree, the value is left out or marked "to check".
- A port with a PortWatch id gets its weekly traffic from the Wednesday job by itself, at most five new ports a run: list it as docs/UPDATING.md says ("Port traffic"), and do not ask the service in bulk.

## At the end

- Run the steps of `pipeline/infrastructure/README.md`, then correct the counts in METHODOLOGY.md, NOTICE.md and docs/UPDATING.md, and add a line to CHANGELOG.md. PROGRESS.md holds at most 750 words and 75 lines.
- Run the checks of README.md, the whole Python suite included. Open each country's page at 1440 x 900 and at 412 x 915 and look at it.
- One commit for each lot, on your own branch. Do not push to `main` without the owner's word.

**Done when** each country above shows the main sites behind its largest exports, each with its source and its year, or the summary says why a site is missing, and the validators and the tests pass.
