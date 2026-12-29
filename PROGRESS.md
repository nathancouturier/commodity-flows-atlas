# Commodity Flows Atlas: progress

_Last updated: 29 December 2026, release 22_

Live site: https://nathancouturier.github.io/commodity-flows-atlas/. One page: what is done, what is open, where to resume.
What each release changed for a visitor is in [`CHANGELOG.md`](CHANGELOG.md).

**The full record** (8,400 lines: every release, the owner's decisions, the choices made without the owner, the known limits, the
open questions) stays in the git history: [`PROGRESS.md` as it stood before release 23](https://github.com/nathancouturier/commodity-flows-atlas/blob/49850666aa65e37765dcaf0036be65360c790e0c/PROGRESS.md).
Where another document says "listed in PROGRESS.md", the list is there.

## Done

- The site: a map of the trade of 71 cargo groups by sea and overland, 2005 to 2024, with pages for commodities, countries, lanes,
  routes, passages, ports, companies and events, prices, a Route finder and a voyage calculator. Release 1 on 22 November 2026,
  release 22 on 29 December 2026.
- Three update jobs (sources, prices, ship counts), a freshness check and a watch on new editions run by themselves on GitHub, with
  checks before each publication ([`docs/UPDATING.md`](docs/UPDATING.md)).
- The nine blocks of corrections that followed the audit of release 19:

| Block | What it did | Release |
|---|---|---|
| 1 | Hormuz: a count of ships seen on AIS is never given as the whole traffic | 22 |
| 2 | The author's name on every page | 22 |
| 3 | Map: only the routes of the chosen commodity, percentages that do not overlap | 22 |
| 4 | Price chart: a plot of at least 240 px | 22 |
| 5 | A year beside every owner of a mine, a plant or a field | 22 |
| 6 | Voyage calculator: the Baltic speeds, a commission | 22 |
| 7 | Ports: each named by a page, or "Port not known" | 23 |
| 8 | Sea or land inside the European Union, from Eurostat's port statistics | 23 |
| 9 | Shorter pages, search by tonnage and in French, brokers and charterers, this page | 23 |

- Asked by the owner on 29 December 2026: every layer drawn when the site opens; a new logo and six animations follow.

## Open

**To check**, because no page that opens settles it:

- Moatize (Mozambique): whether the State still holds 5%.
- The gas pipeline from Myanmar to China: the partners other than its operator.
- Boké (Guinea): 10 Mt a year of capacity for the USGS, when one of its companies alone reports 55 Mt mined in 2024.
- Voyage calculator: the fuel of a Capesize at 13 knots in ballast and at 11 knots, read by the owner on the Baltic Exchange's page,
  which does not open to a program; the slower speeds of the Ultramax are not stored.
- BRS Group: the city of its head office. BRS, Gibson, MB Shipbrokers and Affinity: that they are private companies.
- Lavera (France): whether refined products are loaded or landed at its berths.
- Rice of the United States for Saudi Arabia: Freeport led its customs district in 2024, by a small margin; no page names the port.

**Left to do:**

- Ports: at 1.2% of the tonnes at the two ends of the lanes, no page names a port.
- Commodities without a page: cement, petroleum coke, salt, wood, methanol, palm kernel and coconut oils.
- The latest months of China, Brazil, Japan, Korea, Canada, Australia and Argentina: no free source allows it.
- Freight rates in dollars a tonne: no source read is known to let them be republished.
- A test with a screen reader, and with Firefox and Safari: the browser checks use Chromium only.
- Two sources fail in the monthly job: the EIA's international file (its site refuses the job since 22 December 2026) and one
  of the pages read with FAOSTAT.

**Waiting for the owner:** whether a job may ask the IMF for its four monthly series, which licence the documents carry, and the other
questions of the full record.

## Where to resume

1. Next, on the branch `claude/eager-johnson-tl8h4g`: the logo, the animations, release 23.
2. A rebuild of the lanes needs `raw/usda`, `raw/eia` and `raw/usgs`: `python pipeline/annual/restore_raw.py` takes them from the last
   monthly job. Without them, the notes that compare a lane with the USDA's totals are lost.
3. The next yearly file of CEPII is due in January 2027: "CEPII BACI (once a year, usually January)" in [`docs/UPDATING.md`](docs/UPDATING.md).
4. To publish a release: "Releasing" in the same file.
